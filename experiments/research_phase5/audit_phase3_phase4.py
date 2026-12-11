"""Phase 5 Independent Recalculation & Subgroup Audit for Phase 3 (n=40) and Phase 4 (n=120)."""

from __future__ import annotations

import json
import math
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent.parent
P3_DIR = ROOT / "experiments" / "research_phase3"
P4_DIR = ROOT / "experiments" / "research_phase4"
P5_DIR = Path(__file__).resolve().parent


def _wilson_ci95(k: int, n: int) -> dict[str, float]:
    if n == 0:
        return {"rate": 0.0, "ci95_low": 0.0, "ci95_high": 0.0}
    z = 1.959964
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return {"rate": round(p, 4), "ci95_low": round(max(0.0, center - half), 4), "ci95_high": round(min(1.0, center + half), 4)}


def _tcrit_95(df: int) -> float:
    if df <= 1:
        return 12.706
    if df == 2:
        return 4.303
    if df <= 10:
        return {3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228}[df]
    if df <= 30:
        return 2.042
    if df <= 60:
        return 2.000
    return 1.980


def _t_ci95(vals: list[float], clamp_unit: bool = True) -> dict[str, float]:
    n = len(vals)
    mean = statistics.mean(vals)
    std = statistics.stdev(vals) if n > 1 else 0.0
    half = _tcrit_95(n - 1) * std / math.sqrt(n) if n > 1 else 0.0
    lo, hi = mean - half, mean + half
    if clamp_unit:
        lo, hi = max(0.0, lo), min(1.0, hi)
    return {"mean": round(mean, 4), "std": round(std, 4), "ci95_low": round(lo, 4), "ci95_high": round(hi, 4)}


def _exact_sign_test(wins: int, losses: int) -> float:
    n = wins + losses
    if n == 0:
        return 1.0
    k = min(wins, losses)
    p_one = sum(math.comb(n, i) for i in range(k + 1)) * (0.5 ** n)
    return round(min(1.0, 2.0 * p_one), 8)


def _recalc_phase(raw_path: Path, agg_path: Path, n_cases: int) -> dict[str, Any]:
    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    agg = json.loads(agg_path.read_text(encoding="utf-8"))
    discrepancies: list[str] = []
    configs_out: dict[str, Any] = {}
    case_cis: dict[str, Any] = {}
    consistency: dict[str, int] = {}

    for cn, trials in raw["trials"].items():
        pt = []
        for t in trials:
            cases = t["cases"]
            tp = sum(c["tp"] for c in cases)
            fp = sum(c["fp"] for c in cases)
            fn = sum(c["fn"] for c in cases)
            tn = sum(c["tn"] for c in cases)
            prec = tp / max(1, tp + fp)
            rec = tp / max(1, tp + fn)
            f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
            cc = [c for c in cases if not c["gt"]]
            cfp = sum(1 for c in cc if c["fp"] > 0)
            pt.append({"trial": t["trial"], "tp": tp, "fp": fp, "fn": fn, "tn": tn, "precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4), "clean_case_fpr": round(cfp / max(1, len(cc)), 4), "fnr": round(fn / max(1, tp + fn), 4)})
        rc = {m: _t_ci95([x[m] for x in pt]) for m in ("precision", "recall", "f1", "clean_case_fpr", "fnr")}
        rc["per_trial"] = pt
        configs_out[cn] = rc
        for m in ("precision", "recall", "f1", "clean_case_fpr", "fnr"):
            if abs(rc[m]["mean"] - agg["configs"][cn][m]["mean"]) > 0.0002:
                discrepancies.append(f"{cn}.{m}: {rc[m]['mean']} vs {agg['configs'][cn][m]['mean']}")

        by_c: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for t in trials:
            for c in t["cases"]:
                by_c[c["case_id"]].append(c)

        vuln_hits = sum(1 for lst in by_c.values() if lst[0]["gt"] and statistics.mean(c["tp"] / max(1, c["tp"] + c["fn"]) for c in lst) >= 0.5)
        vuln_n = sum(1 for lst in by_c.values() if lst[0]["gt"])
        clean_any_fp = sum(1 for lst in by_c.values() if not lst[0]["gt"] and any(c["fp"] > 0 for c in lst))
        clean_n = sum(1 for lst in by_c.values() if not lst[0]["gt"])
        case_cis[cn] = {
            "per_case_fp": _t_ci95([statistics.mean(c["fp"] for c in lst) for lst in by_c.values()], clamp_unit=False),
            "per_case_recall_t_ci": _t_ci95([statistics.mean(c["tp"] / max(1, c["tp"] + c["fn"]) for c in lst) for lst in by_c.values() if lst[0]["gt"]], clamp_unit=True),
            "case_recall_wilson_ci": _wilson_ci95(vuln_hits, vuln_n),
            "clean_any_fp_t_ci": _t_ci95([statistics.mean(1.0 if c["fp"] > 0 else 0.0 for c in lst) for lst in by_c.values() if not lst[0]["gt"]], clamp_unit=True),
            "clean_any_fp_wilson_ci": _wilson_ci95(clean_any_fp, clean_n),
        }
        consistency[cn] = sum(1 for lst in by_c.values() if len({(c["tp"], c["fp"], c["fn"], c["tn"]) for c in lst}) == 1)

    return {
        "n_cases": n_cases,
        "discrepancies": discrepancies,
        "llm_failures": len(raw.get("llm_call_failures", [])),
        "trial_level": configs_out,
        "case_level_cis": case_cis,
        "consistency": consistency,
    }


def _subgroup_metrics(trials: list[dict[str, Any]], pred_fn: Any) -> dict[str, Any]:
    tp = fp = fn = tn = clean_fp = clean_tot = 0
    case_ids = set()
    for t in trials:
        for c in t["cases"]:
            if not pred_fn(c):
                continue
            case_ids.add(c["case_id"])
            tp += c["tp"]
            fp += c["fp"]
            fn += c["fn"]
            tn += c["tn"]
            if not c["gt"]:
                clean_tot += 1
                if c["fp"] > 0:
                    clean_fp += 1
    prec = tp / max(1, tp + fp)
    rec = tp / max(1, tp + fn)
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
    return {
        "distinct_cases": len(case_ids),
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1": round(f1, 4),
        "clean_case_fpr": round(clean_fp / max(1, clean_tot), 4) if clean_tot else None,
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
    }


def main() -> int:
    p3 = _recalc_phase(P3_DIR / "phase3_raw_results.json", P3_DIR / "phase3_aggregated_metrics.json", 40)
    p4 = _recalc_phase(P4_DIR / "phase4_raw_results.json", P4_DIR / "phase4_aggregated_metrics.json", 120)

    p4_raw = json.loads((P4_DIR / "phase4_raw_results.json").read_text(encoding="utf-8"))
    subgroups = {}
    for cn in ("A_qwen_only", "B_conventional_collab", "C_qwen_v2_5"):
        tr = p4_raw["trials"][cn]
        subgroups[cn] = {
            "application_suite_only": _subgroup_metrics(tr, lambda c: c["repo"] != "PyCQA/bandit"),
            "bandit_derived_only": _subgroup_metrics(tr, lambda c: c["repo"] == "PyCQA/bandit"),
            "python_application_suite": _subgroup_metrics(tr, lambda c: c["language"] == "python" and c["repo"] != "PyCQA/bandit"),
            "javascript_application_suite": _subgroup_metrics(tr, lambda c: c["language"] == "javascript" and c["repo"] != "PyCQA/bandit"),
            "clean_controls_only": _subgroup_metrics(tr, lambda c: not c["gt"]),
        }

    out = {"phase3": p3, "phase4": p4, "phase4_subgroups": subgroups}
    (P5_DIR / "phase3_phase4_independent_recalculation.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps({
        "p3_discrepancies": p3["discrepancies"],
        "p4_discrepancies": p4["discrepancies"],
        "p4_subgroups_C": subgroups["C_qwen_v2_5"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
