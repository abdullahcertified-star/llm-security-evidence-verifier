"""Phase 2.2 Independent Audit, Recall Error Analysis, and Controlled Ablation (strictly read-only)."""

from __future__ import annotations

import json
import math
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
P1_MAN = ROOT / "experiments" / "research_phase1" / "dataset_manifest.json"
P2_MAN = ROOT / "experiments" / "research_phase2_external" / "dataset_manifest.json"
P2_1_DIR = Path(__file__).resolve().parent


def _ci95_t(values: list[float], clamp_unit: bool = True) -> dict[str, float]:
    n = len(values)
    m = statistics.mean(values)
    sd = statistics.stdev(values) if n > 1 else 0.0
    t_map = {3: 4.303, 5: 2.776, 8: 2.365, 16: 2.131, 24: 2.069}
    t_crit = t_map.get(n, 1.96)
    margin = t_crit * (sd / math.sqrt(n)) if n > 1 else 0.0
    low = max(0.0, m - margin) if clamp_unit else (m - margin)
    high = min(1.0, m + margin) if clamp_unit else (m + margin)
    return {"mean": round(m, 4), "std": round(sd, 4), "ci95_low": round(low, 4), "ci95_high": round(high, 4)}


def _exact_sign_test(diffs: list[float]) -> dict[str, object]:
    pos = sum(1 for x in diffs if x > 1e-9)
    neg = sum(1 for x in diffs if x < -1e-9)
    ties = len(diffs) - pos - neg
    n = pos + neg
    p_two = 1.0 if n == 0 else min(1.0, 2.0 * sum(math.comb(n, i) for i in range(min(pos, neg) + 1)) / (2 ** n))
    return {"n_nonzero": n, "pos": pos, "neg": neg, "ties": ties, "exact_two_sided_p": round(p_two, 6)}


def main() -> None:
    raw = json.loads((P2_1_DIR / "raw_results.json").read_text(encoding="utf-8"))
    agg = json.loads((P2_1_DIR / "aggregated_results.json").read_text(encoding="utf-8"))
    p1_m = json.loads(P1_MAN.read_text(encoding="utf-8"))
    p2_m = json.loads(P2_MAN.read_text(encoding="utf-8"))
    p21_m = json.loads((P2_1_DIR / "dataset_manifest.json").read_text(encoding="utf-8"))

    out: dict[str, object] = {
        "discrepancies": [],
        "overlap_check": {},
        "trial_level_recalc": {},
        "case_level_n24_ci": {},
        "trial_consistency": {},
        "missed_vulnerabilities": [],
        "controlled_ablation": {},
    }

    # 1. Zero-overlap check
    p1_files = {c["file_path"] for c in p1_m["cases"]}
    p2_src = {c["source_file"] for c in p2_m["cases"] if not c["case_id"].startswith("ext_clean_")}
    p21_src = {c["source_file"] for c in p21_m["cases"] if not c["case_id"].startswith("p21_clean_")}
    out["overlap_check"] = {
        "p1_vs_p21_files": sorted(p1_files & {c["file_path"] for c in p21_m["cases"]}),
        "p2_vs_p21_vuln_sources": sorted(p2_src & p21_src),
    }

    # 2. Recalculate trial-level and case-level metrics
    for cfg_name, trials in raw["trials"].items():
        per_trial = []
        case_fp_map: dict[str, list[float]] = defaultdict(list)
        case_tp_map: dict[str, list[float]] = defaultdict(list)
        case_pred_sets: dict[str, list[tuple[str, ...]]] = defaultdict(list)

        for t in trials:
            cases = t["cases"]
            tp = sum(c["tp"] for c in cases)
            fp = sum(c["fp"] for c in cases)
            fn = sum(c["fn"] for c in cases)
            tn = sum(c["tn"] for c in cases)
            prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
            rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
            f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
            fnr = fn / (fn + tp) if (fn + tp) > 0 else 0.0
            clean = [c for c in cases if not c["gt"]]
            clean_fp_num = sum(1 for c in clean if c["fp"] > 0)
            clean_fpr = clean_fp_num / len(clean)
            per_trial.append({
                "trial": t["trial"], "tp": tp, "fp": fp, "fn": fn, "tn": tn,
                "precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4),
                "clean_fp_num": clean_fp_num, "clean_den": len(clean), "clean_case_fpr": round(clean_fpr, 4),
                "fnr": round(fnr, 4), "avg_latency_sec": round(statistics.mean(c["elapsed"] for c in cases), 4),
                "total_tokens": sum(c["tokens"] for c in cases),
            })
            for c in cases:
                case_fp_map[c["case_id"]].append(c["fp"])
                case_tp_map[c["case_id"]].append(c["tp"])
                case_pred_sets[c["case_id"]].append(tuple(c["pred"]))

        out["trial_level_recalc"][cfg_name] = {
            "per_trial": per_trial,
            "precision": _ci95_t([m["precision"] for m in per_trial]),
            "recall": _ci95_t([m["recall"] for m in per_trial]),
            "f1": _ci95_t([m["f1"] for m in per_trial]),
            "clean_case_fpr": _ci95_t([m["clean_case_fpr"] for m in per_trial]),
        }
        for k in ("precision", "recall", "f1", "clean_case_fpr"):
            if abs(out["trial_level_recalc"][cfg_name][k]["mean"] - agg["configs"][cfg_name][k]["mean"]) > 1e-4:
                out["discrepancies"].append(f"{cfg_name} {k} mismatch")

        # Case-level CIs (n=24 independent files; n=16 vuln recall; n=8 clean FPR)
        case_mean_fp = [statistics.mean(case_fp_map[cid]) for cid in sorted(case_fp_map)]
        vuln_cids = [c["case_id"] for c in p21_m["cases"] if c["is_vulnerable"]]
        clean_cids = [c["case_id"] for c in p21_m["cases"] if not c["is_vulnerable"]]
        case_mean_tp = [statistics.mean(case_tp_map[cid]) for cid in vuln_cids]
        case_mean_clean_fpr = [1.0 if statistics.mean(case_fp_map[cid]) > 0 else 0.0 for cid in clean_cids]
        exact_3of3 = sum(1 for cid, sets in case_pred_sets.items() if len(set(sets)) == 1)

        out["case_level_n24_ci"][cfg_name] = {
            "per_case_fp_n24": _ci95_t(case_mean_fp, clamp_unit=False),
            "per_case_recall_n16": _ci95_t(case_mean_tp),
            "clean_case_any_fp_n8": _ci95_t([statistics.mean([1 if x > 0 else 0 for x in case_fp_map[cid]]) for cid in clean_cids]),
        }
        out["trial_consistency"][cfg_name] = {"identical_across_all_3_trials_cases": exact_3of3, "total_cases": len(case_pred_sets)}

    # 3. Recall Error Analysis: inspect every missed vulnerable case in D_evidence_v2
    b_trials = raw["trials"]["B_conventional_collab"]
    d_trials = raw["trials"]["D_evidence_v2"]
    for c_meta in [c for c in p21_m["cases"] if c["is_vulnerable"]]:
        cid = c_meta["case_id"]
        gt = c_meta["ground_truth"][0]
        b_hits, d_hits = 0, 0
        sample_decisions = []
        for bt, dt in zip(b_trials, d_trials):
            bc = next(x for x in bt["cases"] if x["case_id"] == cid)
            dc = next(x for x in dt["cases"] if x["case_id"] == cid)
            if gt in bc["pred"]:
                b_hits += 1
            if gt in dc["pred"]:
                d_hits += 1
            if gt not in dc["pred"]:
                for dec in dc.get("decisions", []):
                    sample_decisions.append({
                        "trial": dt["trial"],
                        "cat": dec["finding"]["category"],
                        "line": dec["finding"]["line"],
                        "resolved_line": dec["resolved_line"],
                        "status": dec["status"],
                        "reasons": dec["reasons"],
                        "checks": dec["evidence_checks"],
                    })
        if d_hits < 3:
            failure_source = "model_failure" if b_hits == 0 else ("mixed" if b_hits < 3 and d_hits < b_hits else ("verifier_failure" if d_hits < b_hits else "model_failure"))
            out["missed_vulnerabilities"].append({
                "case_id": cid,
                "language": c_meta["language"],
                "ground_truth": gt,
                "line_count": c_meta["line_count"],
                "b_hits_of_3": b_hits,
                "d_hits_of_3": d_hits,
                "failure_source": failure_source,
                "sample_decisions": sample_decisions[:4],
            })

    # 4. Controlled Ablation using recorded evidence_checks in D_evidence_v2
    ablation_modes = ("full_v2", "no_bandit_ast_only", "bandit_only_no_ast", "no_safeguard", "python_only_no_js_ast")
    abl_results: dict[str, list[dict[str, float]]] = defaultdict(list)

    for dt in d_trials:
        for mode in ablation_modes:
            tp_s, fp_s, fn_s, clean_fp_c, clean_tot = 0, 0, 0, 0, 0
            for dc in dt["cases"]:
                gt_set = set(dc["gt"])
                lang = dc["language"]
                pred_set: set[str] = set()
                for dec in dc.get("decisions", []):
                    chk = dec.get("evidence_checks", {})
                    cat = dec["finding"]["category"].strip().lower().replace("-", "_").replace(" ", "_")
                    # Use normalized category from D's pred logic via status or raw
                    from coordinator.verifier_v2 import normalize_category_v2
                    ncat = normalize_category_v2(cat)

                    if mode == "full_v2":
                        keep = dec["status"] == "confirmed"
                    elif mode == "no_bandit_ast_only":
                        keep = bool(chk.get("ast_sink_hit")) and not bool(chk.get("guard_hit"))
                    elif mode == "bandit_only_no_ast":
                        keep = bool(chk.get("bandit_corroborated")) and not bool(chk.get("guard_hit"))
                    elif mode == "no_safeguard":
                        keep = bool(chk.get("ast_sink_hit") or chk.get("bandit_corroborated"))
                    elif mode == "python_only_no_js_ast":
                        keep = (dec["status"] == "confirmed") and (lang == "python")
                    else:
                        keep = False
                    if keep:
                        pred_set.add(ncat)

                if not gt_set:
                    clean_tot += 1
                    if pred_set:
                        clean_fp_c += 1
                        fp_s += len(pred_set)
                else:
                    tp_s += len(pred_set & gt_set)
                    fp_s += len(pred_set - gt_set)
                    fn_s += len(gt_set - pred_set)

            p = tp_s / (tp_s + fp_s) if (tp_s + fp_s) > 0 else 0.0
            r = tp_s / (tp_s + fn_s) if (tp_s + fn_s) > 0 else 0.0
            f1 = (2 * p * r / (p + r)) if (p + r) > 0 else 0.0
            abl_results[mode].append({"precision": p, "recall": r, "f1": f1, "clean_case_fpr": clean_fp_c / clean_tot})

    out["controlled_ablation"] = {
        mode: {
            m: round(statistics.mean(t[m] for t in trials_m), 4)
            for m in ("precision", "recall", "f1", "clean_case_fpr")
        }
        for mode, trials_m in abl_results.items()
    }

    (P2_1_DIR / "phase2_1_metric_recalculation.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps({
        "discrepancies": out["discrepancies"],
        "overlap_check": out["overlap_check"],
        "trial_consistency": out["trial_consistency"],
        "controlled_ablation": out["controlled_ablation"],
        "missed_count": len(out["missed_vulnerabilities"]),
    }, indent=2))


if __name__ == "__main__":
    main()
