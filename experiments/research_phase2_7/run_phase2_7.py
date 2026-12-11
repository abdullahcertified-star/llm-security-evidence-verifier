"""Phase 2.7 Independent Evaluation Runner for Verifier v2.4 (6 configs, 3 trials)."""

from __future__ import annotations

import asyncio
import hashlib
import json
import statistics
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import httpx

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from coordinator.schema import AgentFinding
from coordinator.verifier_v2_3 import LanguageAwareVerifierV2_3, normalize_category_v2_3
from coordinator.verifier_v2_4 import (
    TAXONOMY_GUIDANCE_V2_4,
    LanguageAwareVerifierV2_4,
    normalize_category_v2_4,
)
from coordinator.verifier_v2_4.python_engine import _BANDIT_RULE_TO_CAT, _INFORMATIONAL_BANDIT_RULES
from experiments.research_phase1.run_experiments import (
    _compute_case_confusion,
    _get_ram_mb,
    _get_vram_mb,
)
from experiments.research_phase2_external.run_phase2 import (
    _call_qwen35_lang,
    _ci95,
    _summarize_trial,
)
from scanners.models import ScanReport
from scanners.runner import run_bandit

P2_6_DIR = PROJECT_ROOT / "experiments" / "research_phase2_6"
P2_7_DIR = Path(__file__).resolve().parent
MANIFEST_PATH = P2_6_DIR / "dataset_manifest.json"
RAW_OUT_PATH = P2_7_DIR / "phase2_7_raw_results.json"
AGG_OUT_PATH = P2_7_DIR / "phase2_7_aggregated_results.json"
SEEDS = [42, 43, 44]


def _preflight_verify(manifest: dict[str, Any]) -> dict[str, Any]:
    cases = manifest["cases"]
    vuln_n = sum(1 for c in cases if c["is_vulnerable"])
    clean_n = sum(1 for c in cases if not c["is_vulnerable"])
    if len(cases) != 16 or vuln_n != 10 or clean_n != 6:
        raise RuntimeError(f"Unexpected manifest counts: total={len(cases)}, vuln={vuln_n}, clean={clean_n}")

    prior_hashes: set[str] = set()
    for pdir in [
        PROJECT_ROOT / "experiments" / "eval_cases",
        PROJECT_ROOT / "experiments" / "research_phase2_external" / "dataset",
        PROJECT_ROOT / "experiments" / "research_phase2_1" / "dataset",
        PROJECT_ROOT / "experiments" / "research_phase2_3" / "dataset",
        PROJECT_ROOT / "experiments" / "research_phase2_5" / "dataset",
    ]:
        if pdir.exists():
            for f in pdir.rglob("*"):
                if f.is_file() and f.suffix in {".py", ".js"}:
                    prior_hashes.add(hashlib.sha256(f.read_text(encoding="utf-8", errors="replace").encode("utf-8")).hexdigest())

    for c in cases:
        abs_path = PROJECT_ROOT / c["file_path"]
        actual = hashlib.sha256(abs_path.read_text(encoding="utf-8").encode("utf-8")).hexdigest()
        if actual != c["sha256"]:
            raise RuntimeError(f"SHA-256 mismatch for {c['case_id']}")
        if actual in prior_hashes:
            raise RuntimeError(f"Content hash overlap detected for {c['case_id']}")

    git_commit = subprocess.check_output(["git", "-C", str(PROJECT_ROOT), "rev-parse", "HEAD"], text=True).strip()
    return {"total_cases": len(cases), "vulnerable_cases": vuln_n, "clean_cases": clean_n, "zero_overlap": True, "git_commit": git_commit}


def _verify_bandit_only(
    raw_findings: list[AgentFinding],
    p1_len: int,
    abs_path: Path,
    bandit_findings: list[Any],
) -> tuple[set[str], list[dict[str, Any]], dict[str, int]]:
    decisions: list[dict[str, Any]] = []
    confirmed_cats: set[str] = set()
    counts: Counter[str] = Counter()
    lang = "python" if abs_path.suffix == ".py" else "javascript"

    for i, f in enumerate(raw_findings):
        norm_cat = normalize_category_v2_4(f.category)
        if lang != "python":
            status = "inconclusive"
            reason = "Bandit-only mode: no scanner rules for JavaScript."
            line = f.line
        else:
            allowed = _BANDIT_RULE_TO_CAT.get(norm_cat, set())
            hits = [
                sf.line for sf in bandit_findings
                if Path(sf.file_path).resolve() == abs_path.resolve()
                and sf.rule_id not in _INFORMATIONAL_BANDIT_RULES
                and sf.severity in {"medium", "high", "critical"}
                and sf.rule_id in allowed
            ]
            if hits and (f.line == 0 or any(abs(h - f.line) <= 5 for h in hits)):
                status = "confirmed"
                line = f.line if f.line > 0 else hits[0]
                reason = f"Confirmed via Bandit-only (medium/high) at line {line}."
                confirmed_cats.add(norm_cat)
            else:
                status = "inconclusive"
                line = f.line
                reason = "Bandit-only mode: no matching medium/high Bandit finding near reported line."
        counts[status] += 1
        decisions.append({
            "finding": f.model_dump(),
            "source_agent": "pass1" if i < p1_len else "pass2",
            "language": lang,
            "status": status,
            "resolved_line": line,
            "reasons": [reason],
            "evidence_checks": {"bandit_only": True},
        })
    return confirmed_cats, decisions, dict(counts)


def _run_config(
    cfg_name: str,
    raw_findings: list[AgentFinding],
    p1_len: int,
    abs_path: Path,
    bandit_findings: list[Any],
    verifiers: dict[str, Any],
) -> tuple[set[str], list[dict[str, Any]], dict[str, int]]:
    if cfg_name == "V2_4_bandit_only":
        return _verify_bandit_only(raw_findings, p1_len, abs_path, bandit_findings)

    v = verifiers[cfg_name]
    sfindings = None if cfg_name == "V2_4_ast_only" else bandit_findings
    norm_fn = normalize_category_v2_3 if cfg_name == "V2_3_baseline" else normalize_category_v2_4
    items = [
        v.verify_finding(f, "pass1" if i < p1_len else "pass2", default_file=abs_path, scanner_findings=sfindings)
        for i, f in enumerate(raw_findings)
    ]
    preds = {norm_fn(item.finding.category) for item in items if item.status == "confirmed"}
    return preds, [item.model_dump() for item in items], dict(Counter(item.status for item in items))


async def run_phase2_7() -> dict[str, Any]:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    preflight = _preflight_verify(manifest)
    print(f"Preflight PASS: {preflight}", flush=True)

    cases = manifest["cases"]
    dataset_dir = P2_6_DIR / "dataset"
    bandit_report = ScanReport(target=str(dataset_dir))
    run_bandit(dataset_dir, bandit_report)

    verifiers = {
        "V2_3_baseline": LanguageAwareVerifierV2_3(PROJECT_ROOT),
        "V2_4_full": LanguageAwareVerifierV2_4(PROJECT_ROOT, enable_source_to_sink=True, enable_evidence_fallback=True),
        "V2_4_ast_only": LanguageAwareVerifierV2_4(PROJECT_ROOT, enable_source_to_sink=True, enable_evidence_fallback=True),
        "V2_4_no_source_to_sink": LanguageAwareVerifierV2_4(PROJECT_ROOT, enable_source_to_sink=False, enable_evidence_fallback=True),
        "V2_4_no_evidence_fallback": LanguageAwareVerifierV2_4(PROJECT_ROOT, enable_source_to_sink=True, enable_evidence_fallback=False),
    }
    cfg_names = [
        "V2_3_baseline",
        "V2_4_full",
        "V2_4_ast_only",
        "V2_4_bandit_only",
        "V2_4_no_source_to_sink",
        "V2_4_no_evidence_fallback",
    ]
    trials_out: dict[str, list[dict[str, Any]]] = {c: [] for c in cfg_names}
    raw_model_trials: list[dict[str, Any]] = []
    peak_vram = _get_vram_mb()

    async with httpx.AsyncClient(timeout=httpx.Timeout(90.0, connect=5.0)) as client:
        for t_idx, seed in enumerate(SEEDS, start=1):
            print(f"=== Phase 2.7 Trial {t_idx}/{len(SEEDS)} (seed={seed}) ===", flush=True)
            per_cfg_cases: dict[str, list[dict[str, Any]]] = {c: [] for c in cfg_names}
            raw_cases_this_trial: list[dict[str, Any]] = []

            for case in cases:
                cid = case["case_id"]
                lang = case["language"]
                rel_path = case["file_path"]
                abs_path = PROJECT_ROOT / rel_path
                code = abs_path.read_text(encoding="utf-8")
                gt = {normalize_category_v2_4(g) for g in case["ground_truth"]}

                p1 = await _call_qwen35_lang(client, code, lang, rel_path, f"{cid}-t{t_idx}-p1", temperature=0.2, seed=seed, role_note=TAXONOMY_GUIDANCE_V2_4)
                p2 = await _call_qwen35_lang(client, code, lang, rel_path, f"{cid}-t{t_idx}-p2", temperature=0.6, seed=seed + 100, role_note=f"Independent second reviewer.\n{TAXONOMY_GUIDANCE_V2_4}")
                raw_findings: list[AgentFinding] = []
                if p1["ok"]:
                    raw_findings.extend(p1["response"].findings)
                if p2["ok"]:
                    raw_findings.extend(p2["response"].findings)
                p1_len = len(p1["response"].findings) if p1["ok"] else 0

                b_pred = {normalize_category_v2_4(f.category) for f in raw_findings}
                raw_cases_this_trial.append({
                    "case_id": cid, "language": lang, "gt": sorted(gt),
                    "p1_preds": [f.model_dump() for f in p1["response"].findings] if p1["ok"] else [],
                    "p2_preds": [f.model_dump() for f in p2["response"].findings] if p2["ok"] else [],
                    "b_union_cats": sorted(b_pred),
                    "elapsed": p1["elapsed"] + p2["elapsed"],
                    "tokens": p1["tokens"] + p2["tokens"],
                })

                for cfg_name in cfg_names:
                    t0 = time.perf_counter()
                    pred, decisions, status_counts = _run_config(
                        cfg_name, raw_findings, p1_len, abs_path, bandit_report.findings, verifiers
                    )
                    ver_el = time.perf_counter() - t0
                    tp, fp, fn, tn = _compute_case_confusion(pred, gt)
                    per_cfg_cases[cfg_name].append({
                        "case_id": cid, "language": lang, "pred": sorted(pred), "gt": sorted(gt),
                        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
                        "status_counts": status_counts,
                        "decisions": decisions,
                        "elapsed": p1["elapsed"] + p2["elapsed"] + ver_el,
                        "tokens": p1["tokens"] + p2["tokens"],
                    })

            raw_model_trials.append({"trial": t_idx, "seed": seed, "cases": raw_cases_this_trial})
            for cfg_name in cfg_names:
                trials_out[cfg_name].append({"trial": t_idx, "seed": seed, "summary": _summarize_trial(per_cfg_cases[cfg_name]), "cases": per_cfg_cases[cfg_name]})

    raw_payload = {
        "experiment": "Phase 2.7 — Independent Evaluation of Verifier v2.4",
        "preflight": preflight,
        "model": {"alias": "qwen3.5-4b-uncensored", "quantization": "Q4_K_M", "runtime": "llama.cpp Vulkan"},
        "dataset": manifest["dataset_name"],
        "seeds": SEEDS,
        "peak_vram_mb": peak_vram,
        "ram_used_mb": _get_ram_mb(),
        "bandit_findings": len(bandit_report.findings),
        "raw_model_trials": raw_model_trials,
        "trials": trials_out,
    }
    RAW_OUT_PATH.write_text(json.dumps(raw_payload, indent=2), encoding="utf-8")

    agg: dict[str, Any] = {"peak_vram_mb": peak_vram, "configs": {}, "per_language": {}, "per_category_recall": {}}
    for cfg_name, trials in trials_out.items():
        sums = [t["summary"] for t in trials]
        cfg_agg: dict[str, Any] = {}
        for m in ("precision", "recall", "f1", "clean_case_fpr", "fnr", "avg_latency_sec"):
            cfg_agg[m] = _ci95([float(s[m]) for s in sums], clamp_unit=(m != "avg_latency_sec"))
        cfg_agg["avg_vuln_extra_fp_per_trial"] = round(statistics.mean(s["vuln_extra_fp"] for s in sums), 2)
        cfg_agg["avg_total_tokens_per_trial"] = round(statistics.mean(s["total_tokens"] for s in sums), 1)
        agg["configs"][cfg_name] = cfg_agg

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

    cat_hits: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(list))
    for cfg_name, trials in trials_out.items():
        for t in trials:
            for c in t["cases"]:
                for gt_cat in c["gt"]:
                    cat_hits[gt_cat][cfg_name].append(1 if gt_cat in c["pred"] else 0)
    agg["per_category_recall"] = {
        cat: {cfg_n: round(sum(v) / len(v), 4) for cfg_n, v in m.items()}
        for cat, m in sorted(cat_hits.items())
    }

    AGG_OUT_PATH.write_text(json.dumps(agg, indent=2), encoding="utf-8")
    print("Saved phase2_7_raw_results.json and phase2_7_aggregated_results.json", flush=True)
    return agg


if __name__ == "__main__":
    print(json.dumps(asyncio.run(run_phase2_7()), indent=2))
