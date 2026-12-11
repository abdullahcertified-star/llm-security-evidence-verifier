"""Phase 2.3 Fresh Held-Out Evaluation Runner (Configs A, B, C=v1.1, D=v2.1)."""

from __future__ import annotations

import asyncio
import json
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

from coordinator.schema import AgentFinding
from coordinator.verifier_v1_1 import EvidenceVerifierV1_1, normalize_category_v1_1
from coordinator.verifier_v2_1 import (
    TAXONOMY_GUIDANCE_V2_1,
    LanguageAwareVerifierV2_1,
    normalize_category_v2_1,
)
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

P2_3_DIR = Path(__file__).resolve().parent
MANIFEST_PATH = P2_3_DIR / "dataset_manifest.json"
CONFIG_PATH = P2_3_DIR / "experiment_config.json"


async def run_phase2_3() -> dict[str, Any]:
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    cases = manifest["cases"]

    dataset_dir = P2_3_DIR / "dataset"
    bandit_report = ScanReport(target=str(dataset_dir))
    run_bandit(dataset_dir, bandit_report)

    verifier_v1_1 = EvidenceVerifierV1_1(PROJECT_ROOT)
    verifier_v2_1 = LanguageAwareVerifierV2_1(PROJECT_ROOT)

    seeds: list[int] = cfg["evaluation"]["seeds"]
    raw_trials: dict[str, list[dict[str, Any]]] = {
        "A_qwen_only": [],
        "B_conventional_collab": [],
        "C_evidence_v1_1": [],
        "D_evidence_v2_1": [],
    }
    peak_vram = _get_vram_mb()

    async with httpx.AsyncClient(timeout=httpx.Timeout(90.0, connect=5.0)) as client:
        for trial_idx, seed in enumerate(seeds, start=1):
            print(f"=== Phase 2.3 Held-Out Trial {trial_idx}/{len(seeds)} (seed={seed}) ===", flush=True)
            a_cases, b_cases, c_cases, d_cases = [], [], [], []

            for case in cases:
                cid = case["case_id"]
                lang = case["language"]
                rel_path = case["file_path"]
                abs_path = PROJECT_ROOT / rel_path
                code = abs_path.read_text(encoding="utf-8")
                gt_v11 = {normalize_category_v1_1(g) for g in case["ground_truth"]}
                gt_v21 = {normalize_category_v2_1(g) for g in case["ground_truth"]}

                p1 = await _call_qwen35_lang(
                    client, code, lang, rel_path, f"{cid}-t{trial_idx}-p1",
                    temperature=0.2, seed=seed,
                    role_note=TAXONOMY_GUIDANCE_V2_1,
                )
                p2 = await _call_qwen35_lang(
                    client, code, lang, rel_path, f"{cid}-t{trial_idx}-p2",
                    temperature=0.6, seed=seed + 100,
                    role_note=f"Independent second reviewer: be conservative and report only concrete vulnerabilities.\n{TAXONOMY_GUIDANCE_V2_1}",
                )

                # A: Qwen alone
                a_pred = {normalize_category_v2_1(f.category) for f in p1["response"].findings} if p1["ok"] else set()
                tp, fp, fn, tn = _compute_case_confusion(a_pred, gt_v21)
                a_cases.append({"case_id": cid, "language": lang, "pred": sorted(a_pred), "gt": sorted(gt_v21), "tp": tp, "fp": fp, "fn": fn, "tn": tn, "elapsed": p1["elapsed"], "tokens": p1["tokens"]})

                # B: Conventional union
                raw_findings: list[AgentFinding] = []
                if p1["ok"]:
                    raw_findings.extend(p1["response"].findings)
                if p2["ok"]:
                    raw_findings.extend(p2["response"].findings)
                b_pred = {normalize_category_v2_1(f.category) for f in raw_findings}
                tp, fp, fn, tn = _compute_case_confusion(b_pred, gt_v21)
                b_cases.append({"case_id": cid, "language": lang, "pred": sorted(b_pred), "gt": sorted(gt_v21), "tp": tp, "fp": fp, "fn": fn, "tn": tn, "elapsed": p1["elapsed"] + p2["elapsed"], "tokens": p1["tokens"] + p2["tokens"]})

                # C: Frozen Phase 1.1 Verifier
                t_c = time.perf_counter()
                p1_len = len(p1["response"].findings) if p1["ok"] else 0
                c_items = [
                    verifier_v1_1.verify_finding(f, "pass1" if i < p1_len else "pass2", default_file=abs_path, scanner_findings=bandit_report.findings)
                    for i, f in enumerate(raw_findings)
                ]
                c_el = time.perf_counter() - t_c
                c_pred = {normalize_category_v1_1(v.finding.category) for v in c_items if v.status == "confirmed"}
                tp, fp, fn, tn = _compute_case_confusion(c_pred, gt_v11)
                c_cases.append({"case_id": cid, "language": lang, "pred": sorted(c_pred), "gt": sorted(gt_v11), "tp": tp, "fp": fp, "fn": fn, "tn": tn, "elapsed": p1["elapsed"] + p2["elapsed"] + c_el, "tokens": p1["tokens"] + p2["tokens"]})

                # D: Verifier v2.1
                t_d = time.perf_counter()
                d_items = [
                    verifier_v2_1.verify_finding(f, "pass1" if i < p1_len else "pass2", default_file=abs_path, scanner_findings=bandit_report.findings)
                    for i, f in enumerate(raw_findings)
                ]
                d_el = time.perf_counter() - t_d
                d_pred = {normalize_category_v2_1(v.finding.category) for v in d_items if v.status == "confirmed"}
                tp, fp, fn, tn = _compute_case_confusion(d_pred, gt_v21)
                d_cases.append({
                    "case_id": cid, "language": lang, "pred": sorted(d_pred), "gt": sorted(gt_v21),
                    "tp": tp, "fp": fp, "fn": fn, "tn": tn,
                    "status_counts": dict(Counter(v.status for v in d_items)),
                    "decisions": [v.model_dump() for v in d_items],
                    "elapsed": p1["elapsed"] + p2["elapsed"] + d_el, "tokens": p1["tokens"] + p2["tokens"],
                })

            raw_trials["A_qwen_only"].append({"trial": trial_idx, "seed": seed, "summary": _summarize_trial(a_cases), "cases": a_cases})
            raw_trials["B_conventional_collab"].append({"trial": trial_idx, "seed": seed, "summary": _summarize_trial(b_cases), "cases": b_cases})
            raw_trials["C_evidence_v1_1"].append({"trial": trial_idx, "seed": seed, "summary": _summarize_trial(c_cases), "cases": c_cases})
            raw_trials["D_evidence_v2_1"].append({"trial": trial_idx, "seed": seed, "summary": _summarize_trial(d_cases), "cases": d_cases})

    raw_out = {
        "experiment": cfg["experiment_name"],
        "peak_vram_mb": peak_vram,
        "ram_used_mb": _get_ram_mb(),
        "bandit_findings": len(bandit_report.findings),
        "trials": raw_trials,
    }
    (P2_3_DIR / "raw_results.json").write_text(json.dumps(raw_out, indent=2), encoding="utf-8")

    agg: dict[str, Any] = {"peak_vram_mb": peak_vram, "configs": {}, "per_language": {}, "per_category_recall": {}, "verifier_induced_fns": {}}
    for cfg_name, trials in raw_trials.items():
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
    for cfg_name, trials in raw_trials.items():
        for t in trials:
            for c in t["cases"]:
                for gt in c["gt"]:
                    cat_hits[gt][cfg_name].append(1 if gt in c["pred"] else 0)
    agg["per_category_recall"] = {
        cat: {cfg_n: round(sum(v) / len(v), 4) for cfg_n, v in m.items()}
        for cat, m in sorted(cat_hits.items())
    }

    for ver_cfg in ("C_evidence_v1_1", "D_evidence_v2_1"):
        fn_cnt: Counter[tuple[str, str]] = Counter()
        for bt, vt in zip(raw_trials["B_conventional_collab"], raw_trials[ver_cfg]):
            for bc, vc in zip(bt["cases"], vt["cases"]):
                for cat in (set(bc["pred"]) & set(bc["gt"])) - (set(vc["pred"]) & set(vc["gt"])):
                    fn_cnt[(vc["case_id"], cat)] += 1
        agg["verifier_induced_fns"][ver_cfg] = [
            {"case_id": k[0], "category": k[1], "dropped_trials_out_of_3": v} for k, v in fn_cnt.most_common()
        ]

    (P2_3_DIR / "aggregated_results.json").write_text(json.dumps(agg, indent=2), encoding="utf-8")
    print("Saved Phase 2.3 raw_results.json and aggregated_results.json")
    return agg


if __name__ == "__main__":
    print(json.dumps(asyncio.run(run_phase2_3()), indent=2))
