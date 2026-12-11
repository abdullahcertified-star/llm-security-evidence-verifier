"""Independent Validation Audit & Statistical Recalculation for Phase 4 (n=120)."""

from __future__ import annotations

import hashlib
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent.parent
P4_DIR = Path(__file__).resolve().parent

MANIFEST_PATH = P4_DIR / "phase4_dataset_manifest.json"
RAW_PATH = P4_DIR / "phase4_raw_results.json"
AGG_PATH = P4_DIR / "phase4_aggregated_metrics.json"
ABL_PATH = P4_DIR / "phase4_ablation_results.json"
OUT_PATH = P4_DIR / "phase4_metric_recalculation.json"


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


def main() -> int:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    raw = json.loads(RAW_PATH.read_text(encoding="utf-8"))
    agg = json.loads(AGG_PATH.read_text(encoding="utf-8"))
    abl = json.loads(ABL_PATH.read_text(encoding="utf-8"))

    hash_ok = all(
        hashlib.sha256((ROOT / c["file_path"]).read_text(encoding="utf-8").encode("utf-8")).hexdigest() == c["sha256"]
        for c in manifest["cases"]
    )
    runner_src = (P4_DIR / "run_phase4.py").read_text(encoding="utf-8")
    p1_b = runner_src.split("p1 = await _call_qwen35_lang(")[1].split(")")[0]
    p2_b = runner_src.split("p2 = await _call_qwen35_lang(")[1].split(")")[0]
    gt_leak = any(tok in p1_b or tok in p2_b for tok in ("ground_truth", "gt"))

    manifest_ids = [c["case_id"] for c in manifest["cases"]]
    obs_count = 0
    missing_or_dup = []
    for cn, trials in raw["trials"].items():
        if len(trials) != 3:
            missing_or_dup.append(f"{cn}: {len(trials)} trials")
        for t in trials:
            cids = [c["case_id"] for c in t["cases"]]
            obs_count += len(cids)
            if sorted(cids) != sorted(manifest_ids):
                missing_or_dup.append(f"{cn} t{t['trial']}: mismatch")

    discrepancies: list[str] = []
    trial_recalc: dict[str, Any] = {}
    case_level_cis: dict[str, Any] = {}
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
            cfpr = cfp / max(1, len(cc))
            fnr = fn / max(1, tp + fn)
            pt.append({"trial": t["trial"], "tp": tp, "fp": fp, "fn": fn, "tn": tn, "precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4), "clean_fp_num": cfp, "clean_den": len(cc), "clean_case_fpr": round(cfpr, 4), "fnr": round(fnr, 4)})
        rc = {m: _t_ci95([x[m] for x in pt]) for m in ("precision", "recall", "f1", "clean_case_fpr", "fnr")}
        rc["per_trial"] = pt
        trial_recalc[cn] = rc
        for m in ("precision", "recall", "f1", "clean_case_fpr", "fnr"):
            if abs(rc[m]["mean"] - agg["configs"][cn][m]["mean"]) > 0.0002:
                discrepancies.append(f"{cn}.{m}: {rc[m]['mean']} vs {agg['configs'][cn][m]['mean']}")

        by_c: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for t in trials:
            for c in t["cases"]:
                by_c[c["case_id"]].append(c)
        case_level_cis[cn] = {
            "per_case_fp_n120": _t_ci95([statistics.mean(c["fp"] for c in lst) for lst in by_c.values()], clamp_unit=False),
            "per_case_recall_n72": _t_ci95([statistics.mean(c["tp"] / max(1, c["tp"] + c["fn"]) for c in lst) for lst in by_c.values() if lst[0]["gt"]], clamp_unit=True),
            "clean_case_any_fp_n48": _t_ci95([statistics.mean(1.0 if c["fp"] > 0 else 0.0 for c in lst) for lst in by_c.values() if not lst[0]["gt"]], clamp_unit=True),
        }
        consistency[cn] = sum(1 for lst in by_c.values() if len({(c["tp"], c["fp"], c["fn"], c["tn"]) for c in lst}) == 1)

    cids = sorted(manifest_ids)

    def _cmeans(td: dict[str, Any], cfg: str, key: str) -> dict[str, float]:
        by_c: dict[str, list[float]] = defaultdict(list)
        for t in td[cfg]:
            for c in t["cases"]:
                by_c[c["case_id"]].append(float(c[key]))
        return {k: statistics.mean(v) for k, v in by_c.items()}

    def _pair(t1: dict[str, Any], c1: str, t2: dict[str, Any], c2: str, key: str, higher_is_win: bool) -> dict[str, Any]:
        m1, m2 = _cmeans(t1, c1, key), _cmeans(t2, c2, key)
        w = l = ti = 0
        for cid in cids:
            d = m1[cid] - m2[cid]
            if abs(d) < 1e-9:
                ti += 1
            elif (d > 0) == higher_is_win:
                w += 1
            else:
                l += 1
        return {"wins": w, "losses": l, "ties": ti, "p_value": _exact_sign_test(w, l)}

    paired = {
        "C_v2_5_vs_B_fp_reduction": _pair(raw["trials"], "C_qwen_v2_5", raw["trials"], "B_conventional_collab", "fp", False),
        "C_v2_5_vs_A_fp_reduction": _pair(raw["trials"], "C_qwen_v2_5", raw["trials"], "A_qwen_only", "fp", False),
        "C_v2_5_vs_B_tp_change": _pair(raw["trials"], "C_qwen_v2_5", raw["trials"], "B_conventional_collab", "tp", True),
        "V2_5_vs_ast_only_tp": _pair(abl["trials"], "V2_5_full", abl["trials"], "V2_5_ast_only", "tp", True),
        "V2_5_vs_bandit_only_tp": _pair(abl["trials"], "V2_5_full", abl["trials"], "V2_5_bandit_only", "tp", True),
        "V2_5_vs_bandit_only_fp": _pair(abl["trials"], "V2_5_full", abl["trials"], "V2_5_bandit_only", "fp", False),
        "V2_5_vs_no_s2s_tp": _pair(abl["trials"], "V2_5_full", abl["trials"], "V2_5_no_source_to_sink", "tp", True),
        "V2_5_vs_no_ev_tp": _pair(abl["trials"], "V2_5_full", abl["trials"], "V2_5_no_evidence_fallback", "tp", True),
    }

    by_b = {cid: [next(c for c in t["cases"] if c["case_id"] == cid) for t in raw["trials"]["B_conventional_collab"]] for cid in cids}
    by_c = {cid: [next(c for c in t["cases"] if c["case_id"] == cid) for t in raw["trials"]["C_qwen_v2_5"]] for cid in cids}
    c_fps = [{"case_id": cid, "language": by_c[cid][0]["language"], "repo": by_c[cid][0]["repo"], "gt": by_c[cid][0]["gt"], "fp_sum": sum(c["fp"] for c in by_c[cid]), "preds": [c["pred"] for c in by_c[cid]]} for cid in cids if sum(c["fp"] for c in by_c[cid]) > 0]
    c_fns = [{"case_id": cid, "language": by_c[cid][0]["language"], "repo": by_c[cid][0]["repo"], "gt": by_c[cid][0]["gt"], "b_hits": sum(1 for c in by_b[cid] if c["tp"] > 0), "c_hits": sum(1 for c in by_c[cid] if c["tp"] > 0), "b_preds": [c["pred"] for c in by_b[cid]], "c_statuses": [c["status_counts"] for c in by_c[cid]]} for cid in cids if sum(c["fn"] for c in by_c[cid]) > 0]

    out = {
        "audit_checks": {"dataset_hashes_verified": hash_ok, "gt_leak_in_prompt": gt_leak, "expected_observations": 1080, "observed_observations": obs_count, "missing_or_duplicate": missing_or_dup, "discrepancies": discrepancies, "llm_failures_count": len(raw["llm_call_failures"])},
        "trial_level_recalc": trial_recalc,
        "case_level_cis": case_level_cis,
        "trial_consistency_out_of_120": consistency,
        "paired_exact_sign_tests_n120": paired,
        "c_false_positives": c_fps,
        "c_false_negatives": c_fns,
    }
    OUT_PATH.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps({"audit_checks": out["audit_checks"], "consistency": consistency, "paired_tests": paired, "fp_count": len(c_fps), "fn_count": len(c_fns)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
