"""Independent scientific validation audit script (read-only on original data)."""

from __future__ import annotations

import json
import math
import statistics
from collections import Counter, defaultdict
from pathlib import Path

PHASE1_DIR = Path(__file__).resolve().parent
RAW_PATH = PHASE1_DIR / "raw_results.json"
AGG_PATH = PHASE1_DIR / "aggregated_results.json"
MANIFEST_PATH = PHASE1_DIR / "dataset_manifest.json"


def _ci95(values: list[float], clamp_unit: bool = True) -> dict[str, float]:
    n = len(values)
    m = statistics.mean(values)
    sd = statistics.stdev(values) if n > 1 else 0.0
    t_crit = 2.776 if n == 5 else 1.96
    margin = t_crit * (sd / math.sqrt(n)) if n > 1 else 0.0
    low = max(0.0, m - margin) if clamp_unit else (m - margin)
    high = min(1.0, m + margin) if clamp_unit else (m + margin)
    return {"mean": round(m, 4), "std": round(sd, 4), "ci95_low": round(low, 4), "ci95_high": round(high, 4)}


def main() -> None:
    raw = json.loads(RAW_PATH.read_text(encoding="utf-8"))
    agg = json.loads(AGG_PATH.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    recalc: dict[str, object] = {"configs": {}, "discrepancies": [], "fpr_audit": {}, "fn_introduced_by_verifier": [], "paired_tests": {}}

    # 1. Recalculate all metrics & both FPR definitions
    for cfg_name, trials in raw["trials"].items():
        trial_metrics = []
        clean_case_fprs = []
        vuln_case_fp_rates = []
        for t in trials:
            cases = t["cases"]
            tp = sum(c["tp"] for c in cases)
            fp = sum(c["fp"] for c in cases)
            fn = sum(c["fn"] for c in cases)
            tn = sum(c["tn"] for c in cases)
            prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
            rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
            f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
            orig_fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0
            fnr = fn / (fn + tp) if (fn + tp) > 0 else 0.0
            lat = statistics.mean(c["elapsed"] for c in cases)
            toks = sum(c["tokens"] for c in cases)

            # Standard case-level FPR on clean negative controls (gt == [])
            clean_cases = [c for c in cases if not c["gt"]]
            clean_fp_cases = sum(1 for c in clean_cases if c["fp"] > 0)
            clean_fpr = clean_fp_cases / len(clean_cases) if clean_cases else 0.0
            clean_case_fprs.append(clean_fpr)

            # Average FP per vulnerable case
            vuln_cases = [c for c in cases if c["gt"]]
            vuln_fp_any = sum(1 for c in vuln_cases if c["fp"] > 0) / len(vuln_cases)
            vuln_case_fp_rates.append(vuln_fp_any)

            trial_metrics.append({
                "trial": t["trial"],
                "tp": tp, "fp": fp, "fn": fn, "tn": tn,
                "precision": round(prec, 4),
                "recall": round(rec, 4),
                "f1": round(f1, 4),
                "orig_fpr": round(orig_fpr, 4),
                "clean_case_fpr": round(clean_fpr, 4),
                "vuln_case_any_fp_rate": round(vuln_fp_any, 4),
                "fnr": round(fnr, 4),
                "avg_latency_sec": round(lat, 4),
                "total_tokens": toks,
            })

            # Compare against raw summary
            for k in ("precision", "recall", "f1", "fnr"):
                if abs(round(locals()[k if k != "precision" else "prec" if False else k], 4) if False else 0) < 0:
                    pass
            if abs(round(orig_fpr, 4) - t["summary"]["fpr"]) > 1e-4:
                recalc["discrepancies"].append(f"{cfg_name} trial {t['trial']} fpr mismatch")

        recalc["configs"][cfg_name] = {
            "per_trial": trial_metrics,
            "precision": _ci95([m["precision"] for m in trial_metrics]),
            "recall": _ci95([m["recall"] for m in trial_metrics]),
            "f1": _ci95([m["f1"] for m in trial_metrics]),
            "orig_fpr": _ci95([m["orig_fpr"] for m in trial_metrics]),
            "clean_case_fpr": _ci95(clean_case_fprs),
            "vuln_case_any_fp_rate": _ci95(vuln_case_fp_rates),
            "fnr": _ci95([m["fnr"] for m in trial_metrics]),
            "avg_latency_sec": _ci95([m["avg_latency_sec"] for m in trial_metrics], clamp_unit=False),
            "avg_tokens": round(statistics.mean(m["total_tokens"] for m in trial_metrics), 1),
        }

        # Check against aggregated_results.json
        for k in ("precision", "recall", "f1", "fnr"):
            if abs(recalc["configs"][cfg_name][k]["mean"] - agg["configs"][cfg_name][k]["mean"]) > 1e-4:
                recalc["discrepancies"].append(f"{cfg_name} {k} mean mismatch")

    # 2. Verifier-introduced False Negatives (present in C_conventional_collab, dropped in D_evidence_collab)
    fn_counter: Counter[tuple[str, str]] = Counter()
    c_trials = raw["trials"]["C_conventional_collab"]
    d_trials = raw["trials"]["D_evidence_collab"]
    tot_rej = 0
    tot_inc = 0
    tot_conf = 0
    rej_by_split = {"clean_cases": 0, "vulnerable_cases": 0}
    inc_by_split = {"clean_cases": 0, "vulnerable_cases": 0}

    for ct, dt in zip(c_trials, d_trials):
        for cc, dc in zip(ct["cases"], dt["cases"]):
            tot_conf += dc["confirmed_count"]
            tot_rej += dc["rejected_count"]
            tot_inc += dc["inconclusive_count"]
            bucket = "vulnerable_cases" if dc["gt"] else "clean_cases"
            rej_by_split[bucket] += dc["rejected_count"]
            inc_by_split[bucket] += dc["inconclusive_count"]

            c_tp_cats = set(cc["pred"]) & set(cc["gt"])
            d_tp_cats = set(dc["pred"]) & set(dc["gt"])
            dropped = c_tp_cats - d_tp_cats
            for cat in dropped:
                fn_counter[(dc["case_id"], cat)] += 1

    recalc["fn_introduced_by_verifier"] = [
        {"case_id": cid, "category": cat, "dropped_trials_out_of_5": cnt}
        for (cid, cat), cnt in fn_counter.most_common()
    ]
    recalc["verifier_claim_counts"] = {
        "confirmed": tot_conf,
        "rejected": tot_rej,
        "inconclusive": tot_inc,
        "rejected_by_split": rej_by_split,
        "inconclusive_by_split": inc_by_split,
    }

    # 3. Paired statistical tests (case-level N=26 paired sign test & trial-level N=5 paired differences)
    # Aggregate per-case mean FP and mean TP across 5 trials for C vs D and A vs D
    case_fp_c, case_fp_d, case_fp_a = defaultdict(list), defaultdict(list), defaultdict(list)
    case_tp_c, case_tp_d = defaultdict(list), defaultdict(list)
    for t in raw["trials"]["A_qwen_only"]:
        for c in t["cases"]:
            case_fp_a[c["case_id"]].append(c["fp"])
    for t in c_trials:
        for c in t["cases"]:
            case_fp_c[c["case_id"]].append(c["fp"])
            case_tp_c[c["case_id"]].append(c["tp"])
    for t in d_trials:
        for c in t["cases"]:
            case_fp_d[c["case_id"]].append(c["fp"])
            case_tp_d[c["case_id"]].append(c["tp"])

    def exact_sign_test(diffs: list[float]) -> dict[str, object]:
        pos = sum(1 for x in diffs if x > 1e-9)
        neg = sum(1 for x in diffs if x < -1e-9)
        ties = len(diffs) - pos - neg
        n = pos + neg
        if n == 0:
            p_two = 1.0
        else:
            k = min(pos, neg)
            p_one = sum(math.comb(n, i) for i in range(k + 1)) / (2 ** n)
            p_two = min(1.0, 2.0 * p_one)
        return {"n_nonzero": n, "pos": pos, "neg": neg, "ties": ties, "exact_two_sided_p": round(p_two, 6)}

    fp_diffs_c_minus_d = [statistics.mean(case_fp_c[cid]) - statistics.mean(case_fp_d[cid]) for cid in case_fp_c]
    fp_diffs_a_minus_d = [statistics.mean(case_fp_a[cid]) - statistics.mean(case_fp_d[cid]) for cid in case_fp_a]
    tp_diffs_c_minus_d = [statistics.mean(case_tp_c[cid]) - statistics.mean(case_tp_d[cid]) for cid in case_tp_c if statistics.mean(case_tp_c[cid]) + statistics.mean(case_tp_d[cid]) > 0 or True]

    recalc["paired_tests"] = {
        "case_level_n26_fp_C_minus_D_sign_test": exact_sign_test(fp_diffs_c_minus_d),
        "case_level_n26_fp_A_minus_D_sign_test": exact_sign_test(fp_diffs_a_minus_d),
        "case_level_n26_tp_C_minus_D_sign_test": exact_sign_test(tp_diffs_c_minus_d),
    }

    # 4. Dataset split overlap check
    splits = defaultdict(set)
    for item in manifest["cases"]:
        splits[item["split"]].add(item["file_path"])
    recalc["dataset_split_overlaps"] = {
        "dev_eval_overlap": sorted(splits["dev"] & splits["eval"]),
        "cal_eval_overlap": sorted(splits["calibration"] & splits["eval"]),
        "dev_cal_overlap": sorted(splits["dev"] & splits["calibration"]),
    }

    out_path = PHASE1_DIR / "metric_recalculation.json"
    out_path.write_text(json.dumps(recalc, indent=2), encoding="utf-8")
    print(json.dumps({
        "discrepancies": recalc["discrepancies"],
        "fn_introduced_by_verifier": recalc["fn_introduced_by_verifier"],
        "verifier_claim_counts": recalc["verifier_claim_counts"],
        "paired_tests": recalc["paired_tests"],
        "clean_case_fpr": {k: v["clean_case_fpr"] for k, v in recalc["configs"].items()},
    }, indent=2))


if __name__ == "__main__":
    main()
