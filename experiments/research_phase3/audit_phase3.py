"""Independent Validation Audit & Statistical Recalculation for Phase 3 (n=40)."""

from __future__ import annotations

import hashlib
import json
import math
import statistics
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent.parent
P2_8_DIR = ROOT / "experiments" / "research_phase2_8"
P3_DIR = Path(__file__).resolve().parent

MANIFEST_PATH = P2_8_DIR / "phase3_dataset_manifest.json"
RUN_MANIFEST_PATH = P3_DIR / "phase3_run_manifest.json"
RAW_PATH = P3_DIR / "phase3_raw_results.json"
AGG_PATH = P3_DIR / "phase3_aggregated_metrics.json"
ABL_PATH = P3_DIR / "phase3_ablation_results.json"
OUT_PATH = P3_DIR / "phase3_metric_recalculation.json"

_T975 = {
    1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365,
    8: 2.306, 9: 2.262, 10: 2.228, 11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145,
    15: 2.131, 16: 2.120, 17: 2.110, 18: 2.101, 19: 2.093, 20: 2.086,
    21: 2.080, 22: 2.074, 23: 2.069, 24: 2.064, 25: 2.060, 30: 2.042,
    39: 2.023, 40: 2.021,
}


def _t_ci95(vals: list[float], clamp_unit: bool = True) -> dict[str, float]:
    n = len(vals)
    mean = statistics.mean(vals)
    std = statistics.stdev(vals) if n > 1 else 0.0
    df = n - 1
    tcrit = _T975.get(df, 2.023 if df >= 35 else 2.064)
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
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    raw = json.loads(RAW_PATH.read_text(encoding="utf-8"))
    agg = json.loads(AGG_PATH.read_text(encoding="utf-8"))
    abl = json.loads(ABL_PATH.read_text(encoding="utf-8"))

    # 1. Verify dataset SHA-256 hashes & manifest reconciliation
    hash_ok = True
    for c in manifest["cases"]:
        actual = hashlib.sha256((ROOT / c["file_path"]).read_text(encoding="utf-8").encode("utf-8")).hexdigest()
        if actual != c["sha256"]:
            hash_ok = False

    # 2. Check no ground_truth leaked into _call_qwen35_lang prompt calls
    runner_src = (P3_DIR / "run_phase3.py").read_text(encoding="utf-8")
    p1_block = runner_src.split("p1 = await _call_qwen35_lang(")[1].split(")")[0]
    p2_block = runner_src.split("p2 = await _call_qwen35_lang(")[1].split(")")[0]
    gt_leak_in_prompt = ("ground_truth" in p1_block or "gt" in p1_block or "ground_truth" in p2_block or "gt" in p2_block)

    # 3. Verify 480 observations (40 cases x 3 trials x 4 configs) & no duplicates
    manifest_ids = [c["case_id"] for c in manifest["cases"]]
    obs_count = 0
    missing_or_dup: list[str] = []
    for cfg_n, trials in raw["trials"].items():
        if len(trials) != 3:
            missing_or_dup.append(f"{cfg_n}: expected 3 trials, got {len(trials)}")
        for t in trials:
            cids = [c["case_id"] for c in t["cases"]]
            obs_count += len(cids)
            if sorted(cids) != sorted(manifest_ids):
                missing_or_dup.append(f"{cfg_n} trial {t['trial']}: case_id mismatch")

    discrepancies: list[str] = []
    trial_recalc: dict[str, Any] = {}
    case_level_cis: dict[str, Any] = {}
    consistency: dict[str, int] = {}
    per_repo: dict[str, Any] = {}

    for cfg_n, trials in raw["trials"].items():
        per_trial = []
        repo_map: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for t in trials:
            cases = t["cases"]
            tp = sum(c["tp"] for c in cases)
            fp = sum(c["fp"] for c in cases)
            fn = sum(c["fn"] for c in cases)
            tn = sum(c["tn"] for c in cases)
            prec = tp / max(1, tp + fp)
            rec = tp / max(1, tp + fn)
            f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
            clean_c = [c for c in cases if not c["gt"]]
            clean_fp = sum(1 for c in clean_c if c["fp"] > 0)
            clean_fpr = clean_fp / max(1, len(clean_c))
            fnr = fn / max(1, tp + fn)
            lat = statistics.mean(c["elapsed"] for c in cases)
            toks = sum(c["tokens"] for c in cases)
            per_trial.append({
                "trial": t["trial"], "tp": tp, "fp": fp, "fn": fn, "tn": tn,
                "precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4),
                "clean_fp_num": clean_fp, "clean_den": len(clean_c),
                "clean_case_fpr": round(clean_fpr, 4), "fnr": round(fnr, 4),
                "avg_latency_sec": round(lat, 4), "total_tokens": toks,
            })
            for c in cases:
                repo_map[c["repo"]].append(c)

        recalc = {
            "per_trial": per_trial,
            "precision": _t_ci95([x["precision"] for x in per_trial]),
            "recall": _t_ci95([x["recall"] for x in per_trial]),
            "f1": _t_ci95([x["f1"] for x in per_trial]),
            "clean_case_fpr": _t_ci95([x["clean_case_fpr"] for x in per_trial]),
            "fnr": _t_ci95([x["fnr"] for x in per_trial]),
            "avg_latency_sec": _t_ci95([x["avg_latency_sec"] for x in per_trial], clamp_unit=False),
            "avg_total_tokens_per_trial": round(statistics.mean(x["total_tokens"] for x in per_trial), 1),
        }
        trial_recalc[cfg_n] = recalc
        for m in ("precision", "recall", "f1", "clean_case_fpr", "fnr"):
            if abs(recalc[m]["mean"] - agg["configs"][cfg_n][m]["mean"]) > 0.0002:
                discrepancies.append(f"{cfg_n}.{m}: recalc={recalc[m]['mean']} vs agg={agg['configs'][cfg_n][m]['mean']}")

        per_repo[cfg_n] = {
            rp: {
                "cases": len(lst) // 3,
                "precision": round(sum(c["tp"] for c in lst) / max(1, sum(c["tp"] + c["fp"] for c in lst)), 4),
                "recall": round(sum(c["tp"] for c in lst) / max(1, sum(c["tp"] + c["fn"] for c in lst)), 4),
                "clean_case_fpr": round(sum(1 for c in lst if not c["gt"] and c["fp"] > 0) / max(1, sum(1 for c in lst if not c["gt"])), 4),
            }
            for rp, lst in sorted(repo_map.items())
        }

        by_c: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for t in trials:
            for c in t["cases"]:
                by_c[c["case_id"]].append(c)

        case_level_cis[cfg_n] = {
            "per_case_fp_n40": _t_ci95([statistics.mean(c["fp"] for c in lst) for lst in by_c.values()], clamp_unit=False),
            "per_case_recall_n24": _t_ci95([statistics.mean(c["tp"] / max(1, c["tp"] + c["fn"]) for c in lst) for lst in by_c.values() if lst[0]["gt"]], clamp_unit=True),
            "clean_case_any_fp_n16": _t_ci95([statistics.mean(1.0 if c["fp"] > 0 else 0.0 for c in lst) for lst in by_c.values() if not lst[0]["gt"]], clamp_unit=True),
        }
        consistency[cfg_n] = sum(1 for lst in by_c.values() if len({(c["tp"], c["fp"], c["fn"], c["tn"]) for c in lst}) == 1)

    # Paired exact sign tests (n=40)
    def _cmeans(src_trials: dict[str, Any], cfg: str, key: str) -> dict[str, float]:
        by_c: dict[str, list[float]] = defaultdict(list)
        for t in src_trials[cfg]:
            for c in t["cases"]:
                by_c[c["case_id"]].append(float(c[key]))
        return {k: statistics.mean(v) for k, v in by_c.items()}

    cids = sorted(manifest_ids)

    def _pair(t1: dict[str, Any], c1: str, t2: dict[str, Any], c2: str, key: str, higher_is_win: bool) -> dict[str, Any]:
        m1, m2 = _cmeans(t1, c1, key), _cmeans(t2, c2, key)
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
        "D_v2_5_vs_B_fp_reduction": _pair(raw["trials"], "D_evidence_v2_5", raw["trials"], "B_conventional_collab", "fp", False),
        "D_v2_5_vs_A_fp_reduction": _pair(raw["trials"], "D_evidence_v2_5", raw["trials"], "A_qwen_only", "fp", False),
        "D_v2_5_vs_B_tp_change": _pair(raw["trials"], "D_evidence_v2_5", raw["trials"], "B_conventional_collab", "tp", True),
        "D_v2_5_vs_C_v2_4_tp": _pair(raw["trials"], "D_evidence_v2_5", raw["trials"], "C_evidence_v2_4", "tp", True),
        "D_v2_5_vs_C_v2_4_fp": _pair(raw["trials"], "D_evidence_v2_5", raw["trials"], "C_evidence_v2_4", "fp", False),
        "V2_5_vs_ast_only_tp": _pair(abl["trials"], "V2_5_full", abl["trials"], "V2_5_ast_only", "tp", True),
        "V2_5_vs_no_s2s_tp": _pair(abl["trials"], "V2_5_full", abl["trials"], "V2_5_no_source_to_sink", "tp", True),
        "V2_5_vs_no_ev_tp": _pair(abl["trials"], "V2_5_full", abl["trials"], "V2_5_no_evidence_fallback", "tp", True),
    }

    # Error lists for D_evidence_v2_5 + v2.4 vs v2.5 diffs
    by_b = {cid: [next(c for c in t["cases"] if c["case_id"] == cid) for t in raw["trials"]["B_conventional_collab"]] for cid in cids}
    by_c = {cid: [next(c for c in t["cases"] if c["case_id"] == cid) for t in raw["trials"]["C_evidence_v2_4"]] for cid in cids}
    by_d = {cid: [next(c for c in t["cases"] if c["case_id"] == cid) for t in raw["trials"]["D_evidence_v2_5"]] for cid in cids}

    d_fps = [{"case_id": cid, "language": by_d[cid][0]["language"], "gt": by_d[cid][0]["gt"], "fp_sum": sum(c["fp"] for c in by_d[cid]), "preds": [c["pred"] for c in by_d[cid]]} for cid in cids if sum(c["fp"] for c in by_d[cid]) > 0]
    d_fns = [{"case_id": cid, "language": by_d[cid][0]["language"], "gt": by_d[cid][0]["gt"], "b_hits": sum(1 for c in by_b[cid] if c["tp"] > 0), "c_v24_hits": sum(1 for c in by_c[cid] if c["tp"] > 0), "d_v25_hits": sum(1 for c in by_d[cid] if c["tp"] > 0), "b_preds": [c["pred"] for c in by_b[cid]], "d_statuses": [c["status_counts"] for c in by_d[cid]]} for cid in cids if sum(c["fn"] for c in by_d[cid]) > 0]
    v24_vs_v25_diffs = [{"case_id": cid, "c_v24_tp": sum(c["tp"] for c in by_c[cid]), "d_v25_tp": sum(c["tp"] for c in by_d[cid]), "c_v24_fp": sum(c["fp"] for c in by_c[cid]), "d_v25_fp": sum(c["fp"] for c in by_d[cid])} for cid in cids if (sum(c["tp"] for c in by_c[cid]), sum(c["fp"] for c in by_c[cid])) != (sum(c["tp"] for c in by_d[cid]), sum(c["fp"] for c in by_d[cid]))]

    out = {
        "audit_checks": {
            "dataset_hashes_verified": hash_ok,
            "gt_leak_in_prompt": gt_leak_in_prompt,
            "expected_observations": 480,
            "observed_observations": obs_count,
            "missing_or_duplicate": missing_or_dup,
            "discrepancies": discrepancies,
            "llm_call_failures_count": len(raw["llm_call_failures"]),
        },
        "trial_level_recalc": trial_recalc,
        "case_level_cis": case_level_cis,
        "per_repository": per_repo,
        "trial_consistency_out_of_40": consistency,
        "paired_exact_sign_tests_n40": paired_tests,
        "d_false_positives": d_fps,
        "d_false_negatives": d_fns,
        "v24_vs_v25_case_diffs": v24_vs_v25_diffs,
    }
    OUT_PATH.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps({"audit_checks": out["audit_checks"], "consistency": consistency, "paired_tests": paired_tests, "v24_vs_v25_diffs": v24_vs_v25_diffs}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
