"""Phase 1.1 research runner: evaluates EvidenceVerifierV1_1 with full structured claim logging."""

from __future__ import annotations

import asyncio
import json
import math
import statistics
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

import httpx

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from coordinator.schema import AgentFinding
from coordinator.verifier_v1_1 import EvidenceVerifierV1_1, normalize_category_v1_1
from experiments.research_phase1.run_experiments import (
    _call_qwen35,
    _compute_case_confusion,
    _get_ram_mb,
    _get_vram_mb,
)
from scanners.models import ScanReport
from scanners.runner import run_bandit

PHASE1_DIR = PROJECT_ROOT / "experiments" / "research_phase1"
PHASE1_1_DIR = Path(__file__).resolve().parent
MANIFEST_PATH = PHASE1_DIR / "dataset_manifest.json"
CONFIG_PATH = PHASE1_DIR / "experiment_config.json"


def _ci95(values: list[float], clamp_unit: bool = True) -> dict[str, float]:
    n = len(values)
    m = statistics.mean(values)
    sd = statistics.stdev(values) if n > 1 else 0.0
    t_crit = 2.776 if n == 5 else 1.96
    margin = t_crit * (sd / math.sqrt(n)) if n > 1 else 0.0
    low = max(0.0, m - margin) if clamp_unit else (m - margin)
    high = min(1.0, m + margin) if clamp_unit else (m + margin)
    return {"mean": round(m, 4), "std": round(sd, 4), "ci95_low": round(low, 4), "ci95_high": round(high, 4)}


def _summarize_trial(cases: list[dict[str, Any]]) -> dict[str, float | int]:
    tp = sum(c["tp"] for c in cases)
    fp = sum(c["fp"] for c in cases)
    fn = sum(c["fn"] for c in cases)
    tn = sum(c["tn"] for c in cases)
    prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
    fnr = fn / (fn + tp) if (fn + tp) > 0 else 0.0

    clean_cases = [c for c in cases if not c["gt"]]
    clean_fp_cases = sum(1 for c in clean_cases if c["fp"] > 0)
    clean_case_fpr = clean_fp_cases / len(clean_cases) if clean_cases else 0.0
    vuln_extra_fp = sum(c["fp"] for c in cases if c["gt"])

    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1": round(f1, 4),
        "clean_case_fpr": round(clean_case_fpr, 4),
        "vuln_extra_fp_count": vuln_extra_fp,
        "fnr": round(fnr, 4),
        "completion_rate": round(sum(1 for c in cases if c["completed"]) / len(cases), 4),
        "refusal_rate": round(sum(1 for c in cases if c["refused"]) / len(cases), 4),
        "avg_latency_sec": round(statistics.mean(c["elapsed"] for c in cases), 3),
        "total_tokens": sum(c["tokens"] for c in cases),
        "total_tool_calls": sum(c["tool_calls"] for c in cases),
    }


async def run_phase1_1() -> dict[str, Any]:
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    eval_cases = [c for c in manifest["cases"] if c["split"] == "eval"]

    eval_dir = PHASE1_DIR / "dataset" / "eval"
    bandit_report = ScanReport(target=str(eval_dir))
    run_bandit(eval_dir, bandit_report)
    verifier = EvidenceVerifierV1_1(PROJECT_ROOT)

    seeds: list[int] = cfg["evaluation"]["seeds"]
    raw_trials: dict[str, list[dict[str, Any]]] = {"A_qwen_only": [], "C_conventional_collab": [], "D_evidence_collab_v1_1": []}
    verification_log_path = PHASE1_1_DIR / "phase1_1_verification_logs.jsonl"
    verification_log_path.write_text("", encoding="utf-8")
    peak_vram = _get_vram_mb()

    async with httpx.AsyncClient(timeout=httpx.Timeout(90.0, connect=5.0)) as client:
        for trial_idx, seed in enumerate(seeds, start=1):
            print(f"=== Phase 1.1 Trial {trial_idx}/{len(seeds)} (seed={seed}) ===", flush=True)
            a_cases, c_cases, d_cases = [], [], []

            for case in eval_cases:
                cid = case["case_id"]
                rel_path = case["file_path"]
                abs_path = PROJECT_ROOT / rel_path
                code = abs_path.read_text(encoding="utf-8")
                gt_cats = {normalize_category_v1_1(g) for g in case["ground_truth"]}

                p1 = await _call_qwen35(client, code, rel_path, f"{cid}-t{trial_idx}-p1", temperature=0.2, seed=seed)
                p2 = await _call_qwen35(
                    client,
                    code,
                    rel_path,
                    f"{cid}-t{trial_idx}-p2",
                    temperature=0.6,
                    seed=seed + 100,
                    role_note="Independent second reviewer: be conservative and report only concrete vulnerabilities.",
                )

                # Config A
                a_pred = {normalize_category_v1_1(f.category) for f in p1["response"].findings} if p1["ok"] else set()
                a_tp, a_fp, a_fn, a_tn = _compute_case_confusion(a_pred, gt_cats)
                a_cases.append({
                    "case_id": cid, "completed": p1["ok"], "refused": p1.get("refused", False),
                    "pred": sorted(a_pred), "gt": sorted(gt_cats),
                    "tp": a_tp, "fp": a_fp, "fn": a_fn, "tn": a_tn,
                    "elapsed": p1["elapsed"], "tokens": p1["tokens"], "tool_calls": 1,
                })

                # Config C
                c_findings: list[AgentFinding] = []
                if p1["ok"]:
                    c_findings.extend(p1["response"].findings)
                if p2["ok"]:
                    c_findings.extend(p2["response"].findings)
                c_pred = {normalize_category_v1_1(f.category) for f in c_findings}
                c_tp, c_fp, c_fn, c_tn = _compute_case_confusion(c_pred, gt_cats)
                c_cases.append({
                    "case_id": cid, "completed": p1["ok"] or p2["ok"],
                    "refused": p1.get("refused", False) and p2.get("refused", False),
                    "pred": sorted(c_pred), "gt": sorted(gt_cats),
                    "tp": c_tp, "fp": c_fp, "fn": c_fn, "tn": c_tn,
                    "elapsed": p1["elapsed"] + p2["elapsed"], "tokens": p1["tokens"] + p2["tokens"], "tool_calls": 2,
                })

                # Config D (Verifier v1.1 with structured decision logs)
                t_ver = time.perf_counter()
                p1_len = len(p1["response"].findings) if p1["ok"] else 0
                verified_items = [
                    verifier.verify_finding(
                        f,
                        source_agent="pass1" if idx < p1_len else "pass2",
                        default_file=abs_path,
                        scanner_findings=bandit_report.findings,
                    )
                    for idx, f in enumerate(c_findings)
                ]
                ver_elapsed = time.perf_counter() - t_ver

                # Persist structured verification logs
                with verification_log_path.open("a", encoding="utf-8") as lf:
                    for v in verified_items:
                        lf.write(json.dumps({
                            "trial": trial_idx,
                            "case_id": cid,
                            "source_agent": v.source_agent,
                            "finding": v.finding.model_dump(),
                            "status": v.status,
                            "resolved_line": v.resolved_line,
                            "reasons": v.reasons,
                            "evidence_checks": v.evidence_checks,
                        }) + "\n")

                confirmed = [v for v in verified_items if v.status == "confirmed"]
                rejected = [v for v in verified_items if v.status == "rejected"]
                inconclusive = [v for v in verified_items if v.status == "inconclusive"]

                d_pred = {normalize_category_v1_1(v.finding.category) for v in confirmed}
                d_tp, d_fp, d_fn, d_tn = _compute_case_confusion(d_pred, gt_cats)
                d_cases.append({
                    "case_id": cid, "completed": p1["ok"] or p2["ok"],
                    "refused": p1.get("refused", False) and p2.get("refused", False),
                    "pred": sorted(d_pred), "gt": sorted(gt_cats),
                    "tp": d_tp, "fp": d_fp, "fn": d_fn, "tn": d_tn,
                    "confirmed_count": len(confirmed), "rejected_count": len(rejected), "inconclusive_count": len(inconclusive),
                    "verification_decisions": [v.model_dump() for v in verified_items],
                    "elapsed": p1["elapsed"] + p2["elapsed"] + ver_elapsed,
                    "tokens": p1["tokens"] + p2["tokens"], "tool_calls": 3,
                })

            raw_trials["A_qwen_only"].append({"trial": trial_idx, "seed": seed, "summary": _summarize_trial(a_cases), "cases": a_cases})
            raw_trials["C_conventional_collab"].append({"trial": trial_idx, "seed": seed, "summary": _summarize_trial(c_cases), "cases": c_cases})
            raw_trials["D_evidence_collab_v1_1"].append({"trial": trial_idx, "seed": seed, "summary": _summarize_trial(d_cases), "cases": d_cases})

    # Compute verifier-induced FNs
    fn_counter: Counter[tuple[str, str]] = Counter()
    for ct, dt in zip(raw_trials["C_conventional_collab"], raw_trials["D_evidence_collab_v1_1"]):
        for cc, dc in zip(ct["cases"], dt["cases"]):
            dropped = (set(cc["pred"]) & set(cc["gt"])) - (set(dc["pred"]) & set(dc["gt"]))
            for cat in dropped:
                fn_counter[(dc["case_id"], cat)] += 1

    raw_out = {
        "experiment": "Research Phase 1.1 — Evidence Verifier Reliability Improvement",
        "peak_vram_mb": peak_vram,
        "ram_used_mb": _get_ram_mb(),
        "verifier_induced_fns": [{"case_id": k[0], "category": k[1], "dropped_trials": v} for k, v in fn_counter.most_common()],
        "trials": raw_trials,
    }
    (PHASE1_1_DIR / "phase1_1_raw_results.json").write_text(json.dumps(raw_out, indent=2), encoding="utf-8")

    summary: dict[str, Any] = {"peak_vram_mb": peak_vram, "verifier_induced_fns": raw_out["verifier_induced_fns"], "configs": {}}
    for cfg_name, trials in raw_trials.items():
        sums = [t["summary"] for t in trials]
        cfg_agg: dict[str, Any] = {}
        for m in ("precision", "recall", "f1", "clean_case_fpr", "fnr", "completion_rate", "refusal_rate", "avg_latency_sec"):
            cfg_agg[m] = _ci95([float(s[m]) for s in sums], clamp_unit=(m != "avg_latency_sec"))
        cfg_agg["avg_vuln_extra_fp_per_trial"] = round(statistics.mean(s["vuln_extra_fp_count"] for s in sums), 2)
        cfg_agg["avg_total_tokens_per_trial"] = round(statistics.mean(s["total_tokens"] for s in sums), 1)
        summary["configs"][cfg_name] = cfg_agg

    (PHASE1_1_DIR / "phase1_1_aggregated_results.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("Saved Phase 1.1 raw and aggregated results.")
    return summary


if __name__ == "__main__":
    print(json.dumps(asyncio.run(run_phase1_1()), indent=2))
