"""Independent Metric Recalculation & Statistical Audit for Phase 2.3."""

from __future__ import annotations

import json
import math
import statistics
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent.parent
P2_3_DIR = Path(__file__).resolve().parent
RAW_PATH = P2_3_DIR / "raw_results.json"
AGG_PATH = P2_3_DIR / "aggregated_results.json"
MANIFEST_PATH = P2_3_DIR / "dataset_manifest.json"
OUT_PATH = P2_3_DIR / "phase2_3_metric_recalculation.json"

# t_0.975 critical values for df = 1..30
_T975 = {
    1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365,
    8: 2.306, 9: 2.262, 10: 2.228, 11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145,
    15: 2.131, 16: 2.120, 17: 2.110, 18: 2.101, 19: 2.093, 20: 2.086,
    21: 2.080, 22: 2.074, 23: 2.069, 24: 2.064,
}


def _t_ci95(vals: list[float], clamp_unit: bool = True) -> dict[str, float]:
    n = len(vals)
    mean = statistics.mean(vals)
    std = statistics.stdev(vals) if n > 1 else 0.0
    tcrit = _T975.get(n - 1, 1.96)
    half = tcrit * std / math.sqrt(n) if n > 1 else 0.0
    lo, hi = mean - half, mean + half
    if clamp_unit:
        lo = max(0.0, lo)
        hi = min(1.0, hi)
    return {"mean": round(mean, 4), "std": round(std, 4), "ci95_low": round(lo, 4), "ci95_high": round(hi, 4)}


def _exact_sign_test(wins: int, losses: int) -> float:
    n = wins + losses
    if n == 0:
        return 1.0
    k = min(wins, losses)
    p_one = sum(math.comb(n, i) for i in range(k + 1)) * (0.5 ** n)
    return round(min(1.0, 2.0 * p_one), 6)


def main() -> int:
    raw = json.loads(RAW_PATH.read_text(encoding="utf-8"))
    agg = json.loads(AGG_PATH.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    discrepancies: list[str] = []
    trial_recalc: dict[str, Any] = {}
    case_level_cis: dict[str, Any] = {}
    consistency: dict[str, int] = {}

    for cfg_name, trials in raw["trials"].items():
        per_trial = []
        for t in trials:
            cases = t["cases"]
            tp = sum(c["tp"] for c in cases)
            fp = sum(c["fp"] for c in cases)
            fn = sum(c["fn"] for c in cases)
            tn = sum(c["tn"] for c in cases)
            prec = tp / max(1, tp + fp)
            rec = tp / max(1, tp + fn)
            f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
            clean_cases = [c for c in cases if not c["gt"]]
            clean_fp = sum(1 for c in clean_cases if c["fp"] > 0)
            clean_fpr = clean_fp / max(1, len(clean_cases))
            fnr = fn / max(1, tp + fn)
            lat = statistics.mean(c["elapsed"] for c in cases)
            toks = sum(c["tokens"] for c in cases)
            per_trial.append({
                "trial": t["trial"], "tp": tp, "fp": fp, "fn": fn, "tn": tn,
                "precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4),
                "clean_fp_num": clean_fp, "clean_den": len(clean_cases),
                "clean_case_fpr": round(clean_fpr, 4), "fnr": round(fnr, 4),
                "avg_latency_sec": round(lat, 4), "total_tokens": toks,
            })

        recalc_cfg = {
            "per_trial": per_trial,
            "precision": _t_ci95([x["precision"] for x in per_trial]),
            "recall": _t_ci95([x["recall"] for x in per_trial]),
            "f1": _t_ci95([x["f1"] for x in per_trial]),
            "clean_case_fpr": _t_ci95([x["clean_case_fpr"] for x in per_trial]),
            "fnr": _t_ci95([x["fnr"] for x in per_trial]),
            "avg_latency_sec": _t_ci95([x["avg_latency_sec"] for x in per_trial], clamp_unit=False),
            "avg_total_tokens_per_trial": round(statistics.mean(x["total_tokens"] for x in per_trial), 1),
        }
        trial_recalc[cfg_name] = recalc_cfg

        for m in ("precision", "recall", "f1", "clean_case_fpr", "fnr"):
            if abs(recalc_cfg[m]["mean"] - agg["configs"][cfg_name][m]["mean"]) > 0.0002:
                discrepancies.append(f"{cfg_name}.{m}: recalc={recalc_cfg[m]['mean']} vs agg={agg['configs'][cfg_name][m]['mean']}")

        # Case-level (n=24)
        by_case: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for t in trials:
            for c in t["cases"]:
                by_case[c["case_id"]].append(c)

        fp_per_case = [statistics.mean(c["fp"] for c in lst) for lst in by_case.values()]
        vuln_rec_per_case = [
            statistics.mean(c["tp"] / max(1, c["tp"] + c["fn"]) for c in lst)
            for lst in by_case.values() if lst[0]["gt"]
        ]
        clean_fpr_per_case = [
            statistics.mean(1.0 if c["fp"] > 0 else 0.0 for c in lst)
            for lst in by_case.values() if not lst[0]["gt"]
        ]
        case_level_cis[cfg_name] = {
            "per_case_fp_n24": _t_ci95(fp_per_case, clamp_unit=False),
            "per_case_recall_n16": _t_ci95(vuln_rec_per_case, clamp_unit=True),
            "clean_case_any_fp_n8": _t_ci95(clean_fpr_per_case, clamp_unit=True),
        }

        ident = sum(
            1 for lst in by_case.values()
            if len({(c["tp"], c["fp"], c["fn"], c["tn"]) for c in lst}) == 1
        )
        consistency[cfg_name] = ident

    # Paired exact sign tests (n=24)
    def _case_means(cfg_name: str, key: str) -> dict[str, float]:
        by_c: dict[str, list[float]] = defaultdict(list)
        for t in raw["trials"][cfg_name]:
            for c in t["cases"]:
                by_c[c["case_id"]].append(float(c[key]))
        return {k: statistics.mean(v) for k, v in by_c.items()}

    fp_a, fp_b, fp_c, fp_d = (_case_means(k, "fp") for k in ("A_qwen_only", "B_conventional_collab", "C_evidence_v1_1", "D_evidence_v2_1"))
    tp_b, tp_c, tp_d = (_case_means(k, "tp") for k in ("B_conventional_collab", "C_evidence_v1_1", "D_evidence_v2_1"))
    cids = sorted(fp_d.keys())

    def _pair_cmp(m1: dict[str, float], m2: dict[str, float], higher_is_win: bool = False) -> dict[str, Any]:
        wins = losses = ties = 0
        for cid in cids:
            diff = m1[cid] - m2[cid]
            if abs(diff) < 1e-9:
                ties += 1
            elif (diff > 0) == higher_is_win:
                wins += 1
            else:
                losses += 1
        return {"wins": wins, "losses": losses, "ties": ties, "p_value": _exact_sign_test(wins, losses)}

    paired_tests = {
        "D_vs_B_fp_reduction": _pair_cmp(fp_d, fp_b, higher_is_win=False),
        "D_vs_A_fp_reduction": _pair_cmp(fp_d, fp_a, higher_is_win=False),
        "D_vs_C_fp_reduction": _pair_cmp(fp_d, fp_c, higher_is_win=False),
        "D_vs_B_tp_change": _pair_cmp(tp_d, tp_b, higher_is_win=True),
        "D_vs_C_tp_gain": _pair_cmp(tp_d, tp_c, higher_is_win=True),
    }

    # False positive and false negative lists for D_evidence_v2_1
    fp_cases_d: list[dict[str, Any]] = []
    fn_cases_d: list[dict[str, Any]] = []
    by_c_d: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_c_b: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for t in raw["trials"]["D_evidence_v2_1"]:
        for c in t["cases"]:
            by_c_d[c["case_id"]].append(c)
    for t in raw["trials"]["B_conventional_collab"]:
        for c in t["cases"]:
            by_c_b[c["case_id"]].append(c)

    for cid in cids:
        dlst = by_c_d[cid]
        blst = by_c_b[cid]
        total_fp = sum(c["fp"] for c in dlst)
        total_fn = sum(c["fn"] for c in dlst)
        if total_fp > 0:
            fp_cases_d.append({
                "case_id": cid, "language": dlst[0]["language"], "gt": dlst[0]["gt"],
                "fp_trials_sum": total_fp, "preds_per_trial": [c["pred"] for c in dlst],
            })
        if total_fn > 0:
            fn_cases_d.append({
                "case_id": cid, "language": dlst[0]["language"], "gt": dlst[0]["gt"],
                "b_hits_out_of_3": sum(1 for c in blst if c["tp"] > 0),
                "d_hits_out_of_3": sum(1 for c in dlst if c["tp"] > 0),
                "b_preds": [c["pred"] for c in blst],
                "d_statuses": [c.get("status_counts", {}) for c in dlst],
            })

    out = {
        "discrepancies": discrepancies,
        "dataset_summary": {
            "total_cases": manifest["total_cases"],
            "python_cases": manifest["python_cases"],
            "javascript_cases": manifest["javascript_cases"],
            "vulnerable_cases": manifest["vulnerable_cases"],
            "clean_cases": manifest["clean_cases"],
            "zero_overlap_verified": manifest["zero_overlap_verified"],
        },
        "trial_level_recalc": trial_recalc,
        "case_level_cis": case_level_cis,
        "trial_consistency_out_of_24": consistency,
        "paired_exact_sign_tests_n24": paired_tests,
        "d_false_positive_cases": fp_cases_d,
        "d_false_negative_cases": fn_cases_d,
    }
    OUT_PATH.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps({"discrepancies": discrepancies, "consistency": consistency, "paired_tests": paired_tests}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
