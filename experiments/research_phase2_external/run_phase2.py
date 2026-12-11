"""Phase 2 External Generalization Runner: evaluates Configs A, B, C (frozen v1.0), and D (frozen v1.1)."""

from __future__ import annotations

import asyncio
import json
import math
import statistics
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import httpx

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from coordinator.schema import AgentFinding, AgentResponse
from coordinator.verifier import EvidenceVerifier, _normalize_cat
from coordinator.verifier_v1_1 import EvidenceVerifierV1_1, normalize_category_v1_1
from experiments.research_phase1.run_experiments import (
    _compute_case_confusion,
    _get_ram_mb,
    _get_vram_mb,
)
from mcp_server.llm_client import clean_model_output
from mcp_server.prompts import SYSTEM_PROMPT, build_structured_analysis_prompt
from scanners.models import ScanReport
from scanners.runner import run_bandit

PHASE2_DIR = Path(__file__).resolve().parent
MANIFEST_PATH = PHASE2_DIR / "dataset_manifest.json"
CONFIG_PATH = PHASE2_DIR / "experiment_config.json"

_REFUSAL_MARKERS = ("cannot assist", "i cannot", "i'm unable", "against my guidelines", "not able to help")


async def _call_qwen35_lang(
    client: httpx.AsyncClient,
    code: str,
    language: str,
    file_path: str,
    task_id: str,
    temperature: float,
    seed: int,
    role_note: str = "",
) -> dict[str, Any]:
    prompt = build_structured_analysis_prompt(
        task_type="code_review",
        code=code,
        language=language,
        finding=f"File path: {file_path}\n{role_note}".strip(),
    )
    payload = {
        "model": "qwen3.5-4b-uncensored",
        "stream": False,
        "temperature": temperature,
        "seed": seed,
        "max_tokens": 1024,
        "chat_template_kwargs": {"enable_thinking": False},
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
    }
    t0 = time.perf_counter()
    try:
        resp = await client.post("http://127.0.0.1:8080/v1/chat/completions", json=payload)
        elapsed = time.perf_counter() - t0
        if resp.status_code != 200:
            return {"ok": False, "error": f"HTTP {resp.status_code}", "elapsed": elapsed, "tokens": 0, "refused": False}
        data = resp.json()
        total_tokens = int((data.get("usage") or {}).get("total_tokens", 0))
        raw = data["choices"][0]["message"].get("content") or ""
        cleaned = clean_model_output(raw, json_mode=True)
        parsed = json.loads(cleaned)
        parsed["agent_id"] = "local-llamacpp:qwen3.5-4b-uncensored"
        parsed["task_id"] = task_id
        parsed["task_type"] = "code_review"
        parsed.setdefault("execution_status", "success")
        validated = AgentResponse.model_validate(parsed)
        blob = " ".join(validated.limitations + validated.evidence + [validated.suggested_fix]).lower()
        refused = any(m in blob for m in _REFUSAL_MARKERS) and len(validated.findings) == 0
        return {"ok": True, "response": validated, "elapsed": elapsed, "tokens": total_tokens, "refused": refused}
    except Exception as exc:
        return {"ok": False, "error": str(exc), "elapsed": time.perf_counter() - t0, "tokens": 0, "refused": False}


def _summarize_trial(cases: list[dict[str, Any]]) -> dict[str, float | int]:
    tp = sum(c["tp"] for c in cases)
    fp = sum(c["fp"] for c in cases)
    fn = sum(c["fn"] for c in cases)
    tn = sum(c["tn"] for c in cases)
    prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
    fnr = fn / (fn + tp) if (fn + tp) > 0 else 0.0
    clean = [c for c in cases if not c["gt"]]
    clean_fpr = sum(1 for c in clean if c["fp"] > 0) / len(clean) if clean else 0.0
    vuln_extra_fp = sum(c["fp"] for c in cases if c["gt"])
    return {
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4),
        "clean_case_fpr": round(clean_fpr, 4), "vuln_extra_fp": vuln_extra_fp,
        "fnr": round(fnr, 4),
        "avg_latency_sec": round(statistics.mean(c["elapsed"] for c in cases), 3),
        "total_tokens": sum(c["tokens"] for c in cases),
    }


def _ci95(values: list[float], clamp_unit: bool = True) -> dict[str, float]:
    n = len(values)
    m = statistics.mean(values)
    sd = statistics.stdev(values) if n > 1 else 0.0
    t_crit = 4.303 if n == 3 else (2.776 if n == 5 else 1.96)
    margin = t_crit * (sd / math.sqrt(n)) if n > 1 else 0.0
    low = max(0.0, m - margin) if clamp_unit else (m - margin)
    high = min(1.0, m + margin) if clamp_unit else (m + margin)
    return {"mean": round(m, 4), "std": round(sd, 4), "ci95_low": round(low, 4), "ci95_high": round(high, 4)}


async def run_phase2() -> dict[str, Any]:
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    cases = manifest["cases"]

    dataset_dir = PHASE2_DIR / "dataset"
    bandit_report = ScanReport(target=str(dataset_dir))
    run_bandit(dataset_dir, bandit_report)

    verifier_v1 = EvidenceVerifier(PROJECT_ROOT)
    verifier_v1_1 = EvidenceVerifierV1_1(PROJECT_ROOT)

    seeds: list[int] = cfg["evaluation"]["seeds"]
    raw_trials: dict[str, list[dict[str, Any]]] = {
        "A_qwen_only": [],
        "B_conventional_collab": [],
        "C_evidence_phase1": [],
        "D_evidence_phase1_1": [],
    }
    peak_vram = _get_vram_mb()

    async with httpx.AsyncClient(timeout=httpx.Timeout(90.0, connect=5.0)) as client:
        for trial_idx, seed in enumerate(seeds, start=1):
            print(f"=== Phase 2 External Trial {trial_idx}/{len(seeds)} (seed={seed}) ===", flush=True)
            a_cases, b_cases, c_cases, d_cases = [], [], [], []

            for case in cases:
                cid = case["case_id"]
                lang = case["language"]
                rel_path = case["file_path"]
                abs_path = PROJECT_ROOT / rel_path
                code = abs_path.read_text(encoding="utf-8")
                gt_v1 = {_normalize_cat(g) for g in case["ground_truth"]}
                gt_v11 = {normalize_category_v1_1(g) for g in case["ground_truth"]}

                p1 = await _call_qwen35_lang(client, code, lang, rel_path, f"{cid}-t{trial_idx}-p1", temperature=0.2, seed=seed)
                p2 = await _call_qwen35_lang(
                    client, code, lang, rel_path, f"{cid}-t{trial_idx}-p2",
                    temperature=0.6, seed=seed + 100,
                    role_note="Independent second reviewer: be conservative and report only concrete vulnerabilities.",
                )

                # A: Qwen3.5 alone
                a_pred = {normalize_category_v1_1(f.category) for f in p1["response"].findings} if p1["ok"] else set()
                tp, fp, fn, tn = _compute_case_confusion(a_pred, gt_v11)
                a_cases.append({"case_id": cid, "language": lang, "pred": sorted(a_pred), "gt": sorted(gt_v11), "tp": tp, "fp": fp, "fn": fn, "tn": tn, "elapsed": p1["elapsed"], "tokens": p1["tokens"]})

                # B: Conventional union
                raw_findings: list[AgentFinding] = []
                if p1["ok"]:
                    raw_findings.extend(p1["response"].findings)
                if p2["ok"]:
                    raw_findings.extend(p2["response"].findings)
                b_pred = {normalize_category_v1_1(f.category) for f in raw_findings}
                tp, fp, fn, tn = _compute_case_confusion(b_pred, gt_v11)
                b_cases.append({"case_id": cid, "language": lang, "pred": sorted(b_pred), "gt": sorted(gt_v11), "tp": tp, "fp": fp, "fn": fn, "tn": tn, "elapsed": p1["elapsed"] + p2["elapsed"], "tokens": p1["tokens"] + p2["tokens"]})

                # C: Frozen Phase 1 EvidenceVerifier
                t_v1 = time.perf_counter()
                p1_len = len(p1["response"].findings) if p1["ok"] else 0
                v1_items = [
                    verifier_v1.verify_finding(f, "pass1" if i < p1_len else "pass2", default_file=abs_path, scanner_findings=bandit_report.findings)
                    for i, f in enumerate(raw_findings)
                ]
                v1_elapsed = time.perf_counter() - t_v1
                c_pred = {_normalize_cat(v.finding.category) for v in v1_items if v.status == "confirmed"}
                tp, fp, fn, tn = _compute_case_confusion(c_pred, gt_v1)
                c_cases.append({"case_id": cid, "language": lang, "pred": sorted(c_pred), "gt": sorted(gt_v1), "tp": tp, "fp": fp, "fn": fn, "tn": tn, "elapsed": p1["elapsed"] + p2["elapsed"] + v1_elapsed, "tokens": p1["tokens"] + p2["tokens"]})

                # D: Frozen Phase 1.1 EvidenceVerifierV1_1
                t_v11 = time.perf_counter()
                v11_items = [
                    verifier_v1_1.verify_finding(f, "pass1" if i < p1_len else "pass2", default_file=abs_path, scanner_findings=bandit_report.findings)
                    for i, f in enumerate(raw_findings)
                ]
                v11_elapsed = time.perf_counter() - t_v11
                d_pred = {normalize_category_v1_1(v.finding.category) for v in v11_items if v.status == "confirmed"}
                tp, fp, fn, tn = _compute_case_confusion(d_pred, gt_v11)
                d_cases.append({"case_id": cid, "language": lang, "pred": sorted(d_pred), "gt": sorted(gt_v11), "tp": tp, "fp": fp, "fn": fn, "tn": tn, "elapsed": p1["elapsed"] + p2["elapsed"] + v11_elapsed, "tokens": p1["tokens"] + p2["tokens"]})

            raw_trials["A_qwen_only"].append({"trial": trial_idx, "seed": seed, "summary": _summarize_trial(a_cases), "cases": a_cases})
            raw_trials["B_conventional_collab"].append({"trial": trial_idx, "seed": seed, "summary": _summarize_trial(b_cases), "cases": b_cases})
            raw_trials["C_evidence_phase1"].append({"trial": trial_idx, "seed": seed, "summary": _summarize_trial(c_cases), "cases": c_cases})
            raw_trials["D_evidence_phase1_1"].append({"trial": trial_idx, "seed": seed, "summary": _summarize_trial(d_cases), "cases": d_cases})

    raw_out = {
        "experiment": cfg["experiment_name"],
        "peak_vram_mb": peak_vram,
        "ram_used_mb": _get_ram_mb(),
        "bandit_findings": len(bandit_report.findings),
        "trials": raw_trials,
    }
    (PHASE2_DIR / "raw_results.json").write_text(json.dumps(raw_out, indent=2), encoding="utf-8")

    # Aggregated metrics
    agg: dict[str, Any] = {"peak_vram_mb": peak_vram, "configs": {}, "per_language": {}, "per_category_recall": {}, "verifier_induced_fns": {}}
    for cfg_name, trials in raw_trials.items():
        sums = [t["summary"] for t in trials]
        cfg_agg: dict[str, Any] = {}
        for m in ("precision", "recall", "f1", "clean_case_fpr", "fnr", "avg_latency_sec"):
            cfg_agg[m] = _ci95([float(s[m]) for s in sums], clamp_unit=(m != "avg_latency_sec"))
        cfg_agg["avg_vuln_extra_fp_per_trial"] = round(statistics.mean(s["vuln_extra_fp"] for s in sums), 2)
        cfg_agg["avg_total_tokens_per_trial"] = round(statistics.mean(s["total_tokens"] for s in sums), 1)
        agg["configs"][cfg_name] = cfg_agg

        # Per-language summary
        lang_map: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for t in trials:
            for c in t["cases"]:
                lang_map[c["language"]].append(c)
        agg["per_language"][cfg_name] = {
            lang: {
                "precision": round(sum(c["tp"] for c in lst) / max(1, sum(c["tp"] + c["fp"] for c in lst)), 4),
                "recall": round(sum(c["tp"] for c in lst) / max(1, sum(c["tp"] + c["fn"] for c in lst)), 4),
                "clean_case_fpr": round(sum(1 for c in lst if not c["gt"] and c["fp"] > 0) / max(1, sum(1 for c in lst if not c["gt"])), 4),
            }
            for lang, lst in lang_map.items()
        }

    # Per-category recall
    cat_hits: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(list))
    for cfg_name, trials in raw_trials.items():
        for t in trials:
            for c in t["cases"]:
                for gt in c["gt"]:
                    cat_hits[gt][cfg_name].append(1 if gt in c["pred"] else 0)
    agg["per_category_recall"] = {
        cat: {cfg_n: round(sum(v) / len(v), 4) for cfg_n, v in m.items()}
        for cat, m in sorted(cat_hits.items())
    }

    # Verifier-induced FNs (relative to B_conventional_collab)
    for ver_cfg in ("C_evidence_phase1", "D_evidence_phase1_1"):
        fn_cnt: Counter[tuple[str, str]] = Counter()
        for bt, vt in zip(raw_trials["B_conventional_collab"], raw_trials[ver_cfg]):
            for bc, vc in zip(bt["cases"], vt["cases"]):
                for cat in (set(bc["pred"]) & set(bc["gt"])) - (set(vc["pred"]) & set(vc["gt"])):
                    fn_cnt[(vc["case_id"], cat)] += 1
        agg["verifier_induced_fns"][ver_cfg] = [
            {"case_id": k[0], "category": k[1], "dropped_trials_out_of_3": v} for k, v in fn_cnt.most_common()
        ]

    (PHASE2_DIR / "aggregated_results.json").write_text(json.dumps(agg, indent=2), encoding="utf-8")
    print("Saved Phase 2 raw_results.json and aggregated_results.json")
    return agg


if __name__ == "__main__":
    print(json.dumps(asyncio.run(run_phase2()), indent=2))
