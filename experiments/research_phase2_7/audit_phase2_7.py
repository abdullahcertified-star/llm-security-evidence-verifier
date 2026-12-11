"""Independent Metric Recalculation & Statistical Audit for Phase 2.7 (n=16)."""

from __future__ import annotations

import json
import math
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any

P2_6_DIR = Path(__file__).resolve().parent.parent / "research_phase2_6"
P2_7_DIR = Path(__file__).resolve().parent
RAW_PATH = P2_7_DIR / "phase2_7_raw_results.json"
AGG_PATH = P2_7_DIR / "phase2_7_aggregated_results.json"
MANIFEST_PATH = P2_6_DIR / "dataset_manifest.json"
OUT_PATH = P2_7_DIR / "phase2_7_metric_recalculation.json"

_T975 = {
    1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365,
    8: 2.306, 9: 2.262, 10: 2.228, 11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145,
    15: 2.131, 16: 2.120,
}


def _t_ci95(vals: list[float], clamp_unit: bool = True) -> dict[str, float]:
    n = len(vals)
    mean = statistics.mean(vals)
    std = statistics.stdev(vals) if n > 1 else 0.0
    tcrit = _T975.get(n - 1, 1.96)
    half = tcrit * std / math.sqrt(n) if n > 1 else 0.0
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
    return round(min(1.0, 2.0 * p_one), 6)


def main() -> int:
    raw = json.loads(RAW_PATH.read_text(encoding="utf-8"))
    agg = json.loads(AGG_PATH.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    discrepancies: list[str] = []
    trial_recalc: dict[str, Any] = {}
    case_level_cis: dict[str, Any] = {}
    consistency: dict[str, int] = {}
    per_language: dict[str, Any] = {}
    per_category: dict[str, Any] = {}

    for cfg_name, trials in raw["trials"].items():
        per_trial = []
        lang_map: dict[str, list[dict[str, Any]]] = defaultdict(list)
        cat_map: dict[str, list[int]] = defaultdict(list)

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
            for c in cases:
                lang_map[c["language"]].append(c)
                for g in c["gt"]:
                    cat_map[g].append(1 if g in c["pred"] else 0)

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

        per_language[cfg_name] = {
            lang: {
                "precision": round(sum(c["tp"] for c in lst) / max(1, sum(c["tp"] + c["fp"] for c in lst)), 4),
                "recall": round(sum(c["tp"] for c in lst) / max(1, sum(c["tp"] + c["fn"] for c in lst)), 4),
                "clean_case_fpr": round(sum(1 for c in lst if not c["gt"] and c["fp"] > 0) / max(1, sum(1 for c in lst if not c["gt"])), 4),
            }
            for lang, lst in lang_map.items()
        }
        per_category[cfg_name] = {cat: round(sum(v) / len(v), 4) for cat, v in sorted(cat_map.items())}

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
            "per_case_fp_n16": _t_ci95(fp_per_case, clamp_unit=False),
            "per_case_recall_n10": _t_ci95(vuln_rec_per_case, clamp_unit=True),
            "clean_case_any_fp_n6": _t_ci95(clean_fpr_per_case, clamp_unit=True),
        }
        consistency[cfg_name] = sum(
            1 for lst in by_case.values()
            if len({(c["tp"], c["fp"], c["fn"], c["tn"]) for c in lst}) == 1
        )

    b_raw_trials = []
    for t in raw["raw_model_trials"]:
        tp = fp = fn = clean_fp = clean_n = 0
        for c in t["cases"]:
            pred = set(c["b_union_cats"])
            gt = set(c["gt"])
            if gt:
                tp += len(pred & gt)
                fp += len(pred - gt)
                fn += len(gt - pred)
            else:
                clean_n += 1
                fp += len(pred)
                if pred:
                    clean_fp += 1
        p = tp / max(1, tp + fp)
        r = tp / max(1, tp + fn)
        f1 = (2 * p * r / (p + r)) if (p + r) > 0 else 0.0
        b_raw_trials.append({"trial": t["trial"], "precision": round(p, 4), "recall": round(r, 4), "f1": round(f1, 4), "clean_case_fpr": round(clean_fp / max(1, clean_n), 4)})

    def _case_means(cfg_name: str, key: str) -> dict[str, float]:
        by_c: dict[str, list[float]] = defaultdict(list)
        for t in raw["trials"][cfg_name]:
            for c in t["cases"]:
                by_c[c["case_id"]].append(float(c[key]))
        return {k: statistics.mean(v) for k, v in by_c.items()}

    cids = sorted(c["case_id"] for c in manifest["cases"])

    def _pair(cfg1: str, cfg2: str, key: str, higher_is_win: bool) -> dict[str, Any]:
        m1, m2 = _case_means(cfg1, key), _case_means(cfg2, key)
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
        "V2_4_vs_V2_3_tp": _pair("V2_4_full", "V2_3_baseline", "tp", True),
        "V2_4_vs_V2_3_fp": _pair("V2_4_full", "V2_3_baseline", "fp", False),
        "V2_4_vs_ast_only_tp": _pair("V2_4_full", "V2_4_ast_only", "tp", True),
        "V2_4_vs_bandit_only_tp": _pair("V2_4_full", "V2_4_bandit_only", "tp", True),
        "V2_4_vs_no_s2s_tp": _pair("V2_4_full", "V2_4_no_source_to_sink", "tp", True),
        "V2_4_vs_no_ev_fallback_tp": _pair("V2_4_full", "V2_4_no_evidence_fallback", "tp", True),
    }

    by_c_v24: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_c_raw: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for t in raw["trials"]["V2_4_full"]:
        for c in t["cases"]:
            by_c_v24[c["case_id"]].append(c)
    for t in raw["raw_model_trials"]:
        for c in t["cases"]:
            by_c_raw[c["case_id"]].append(c)

    v24_fps = [
        {"case_id": cid, "language": by_c_v24[cid][0]["language"], "gt": by_c_v24[cid][0]["gt"], "fp_sum": sum(c["fp"] for c in by_c_v24[cid]), "preds": [c["pred"] for c in by_c_v24[cid]]}
        for cid in cids if sum(c["fp"] for c in by_c_v24[cid]) > 0
    ]
    v24_fns = [
        {
            "case_id": cid, "language": by_c_v24[cid][0]["language"], "gt": by_c_v24[cid][0]["gt"],
            "raw_b_hits_out_of_3": sum(1 for c in by_c_raw[cid] if set(by_c_v24[cid][0]["gt"]) & set(c["b_union_cats"])),
            "v24_hits_out_of_3": sum(1 for c in by_c_v24[cid] if c["tp"] > 0),
            "raw_b_cats": [c["b_union_cats"] for c in by_c_raw[cid]],
            "statuses": [c["status_counts"] for c in by_c_v24[cid]],
        }
        for cid in cids if sum(c["fn"] for c in by_c_v24[cid]) > 0
    ]

    out = {
        "discrepancies": discrepancies,
        "preflight": raw["preflight"],
        "raw_b_baseline_per_trial": b_raw_trials,
        "trial_level_recalc": trial_recalc,
        "case_level_cis": case_level_cis,
        "per_language": per_language,
        "per_category_recall": per_category,
        "trial_consistency_out_of_16": consistency,
        "paired_exact_sign_tests_n16": paired_tests,
        "v24_false_positives": v24_fps,
        "v24_false_negatives": v24_fns,
    }
    OUT_PATH.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps({"discrepancies": discrepancies, "consistency": consistency, "paired_tests": paired_tests}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
