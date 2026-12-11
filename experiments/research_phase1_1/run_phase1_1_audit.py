"""Independent scientific validation audit of Research Phase 1.1 (strictly read-only on original data)."""

from __future__ import annotations

import json
import math
import statistics
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
P1_DIR = ROOT / "experiments" / "research_phase1"
P1_1_DIR = Path(__file__).resolve().parent


def _ci95(values: list[float], clamp_unit: bool = True) -> dict[str, float]:
    n = len(values)
    m = statistics.mean(values)
    sd = statistics.stdev(values) if n > 1 else 0.0
    t_crit = 2.776 if n == 5 else 1.96
    margin = t_crit * (sd / math.sqrt(n)) if n > 1 else 0.0
    low = max(0.0, m - margin) if clamp_unit else (m - margin)
    high = min(1.0, m + margin) if clamp_unit else (m + margin)
    return {"mean": round(m, 4), "std": round(sd, 4), "ci95_low": round(low, 4), "ci95_high": round(high, 4)}


def _exact_sign_test(diffs: list[float]) -> dict[str, object]:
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


def main() -> None:
    p1_raw = json.loads((P1_DIR / "raw_results.json").read_text(encoding="utf-8"))
    p1_1_raw = json.loads((P1_1_DIR / "phase1_1_raw_results.json").read_text(encoding="utf-8"))
    p1_1_agg = json.loads((P1_1_DIR / "phase1_1_aggregated_results.json").read_text(encoding="utf-8"))
    manifest = json.loads((P1_DIR / "dataset_manifest.json").read_text(encoding="utf-8"))
    gt_by_case = {c["case_id"]: set(c["ground_truth"]) for c in manifest["cases"] if c["split"] == "eval"}
    file_lines_by_case = {
        c["case_id"]: len((ROOT / c["file_path"]).read_text(encoding="utf-8").splitlines())
        for c in manifest["cases"]
        if c["split"] == "eval"
    }

    out: dict[str, object] = {"discrepancies": [], "configs": {}, "log_reconciliation": {}, "oob_analysis": {}, "fallback_analysis": {}, "remaining_fn_logs": [], "paired_tests_n26": {}, "per_category_recall": {}}

    # 1. Independent metric recalculation
    for cfg_name, trials in p1_1_raw["trials"].items():
        per_trial = []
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
            clean_fpr = sum(1 for c in clean if c["fp"] > 0) / len(clean)
            vuln_extra_fp = sum(c["fp"] for c in cases if c["gt"])
            lat = statistics.mean(c["elapsed"] for c in cases)
            toks = sum(c["tokens"] for c in cases)
            per_trial.append({
                "trial": t["trial"], "tp": tp, "fp": fp, "fn": fn, "tn": tn,
                "precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4),
                "clean_case_fpr": round(clean_fpr, 4), "vuln_extra_fp": vuln_extra_fp,
                "fnr": round(fnr, 4), "avg_latency_sec": round(lat, 4), "total_tokens": toks,
            })

        cfg_res = {
            "per_trial": per_trial,
            "precision": _ci95([m["precision"] for m in per_trial]),
            "recall": _ci95([m["recall"] for m in per_trial]),
            "f1": _ci95([m["f1"] for m in per_trial]),
            "clean_case_fpr": _ci95([m["clean_case_fpr"] for m in per_trial]),
            "fnr": _ci95([m["fnr"] for m in per_trial]),
            "avg_latency_sec": _ci95([m["avg_latency_sec"] for m in per_trial], clamp_unit=False),
            "avg_tokens": round(statistics.mean(m["total_tokens"] for m in per_trial), 1),
        }
        out["configs"][cfg_name] = cfg_res
        for k in ("precision", "recall", "f1", "clean_case_fpr", "fnr"):
            if abs(cfg_res[k]["mean"] - p1_1_agg["configs"][cfg_name][k]["mean"]) > 1e-4:
                out["discrepancies"].append(f"{cfg_name} {k} mismatch")

    # 2. Reconcile structured logs with raw_results.json
    logs = [json.loads(line) for line in (P1_1_DIR / "phase1_1_verification_logs.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    raw_claim_counts = Counter()
    for t in p1_1_raw["trials"]["D_evidence_collab_v1_1"]:
        for c in t["cases"]:
            raw_claim_counts["confirmed"] += c["confirmed_count"]
            raw_claim_counts["rejected"] += c["rejected_count"]
            raw_claim_counts["inconclusive"] += c["inconclusive_count"]
    log_claim_counts = Counter(row["status"] for row in logs)
    out["log_reconciliation"] = {
        "total_logged": len(logs),
        "log_counts": dict(log_claim_counts),
        "raw_counts": dict(raw_claim_counts),
        "exact_match": dict(log_claim_counts) == dict(raw_claim_counts),
    }

    # 3. Inspect all 80 line-out-of-bounds rejections
    oob_rows = [r for r in logs if any(msg.startswith("Line ") and "out of bounds" in msg for msg in r["reasons"])]
    oob_by_split = Counter("vulnerable" if gt_by_case[r["case_id"]] else "clean" for r in oob_rows)
    oob_lines = Counter(r["finding"]["line"] for r in oob_rows)
    oob_cases = Counter(r["case_id"] for r in oob_rows)
    oob_gt_match = sum(1 for r in oob_rows if r["finding"]["category"] in gt_by_case[r["case_id"]])
    out["oob_analysis"] = {
        "total_oob": len(oob_rows),
        "by_split": dict(oob_by_split),
        "reported_line_values_top5": oob_lines.most_common(5),
        "top_cases": oob_cases.most_common(8),
        "claims_matching_ground_truth_category": oob_gt_match,
    }

    # 4. Inspect fallback line location (finding.line == 0 -> resolved_line > 0)
    fb_rows = [r for r in logs if r["finding"]["line"] == 0 and r["resolved_line"] > 0]
    fb_status = Counter(r["status"] for r in fb_rows)
    fb_clean_confirmed = [r for r in fb_rows if not gt_by_case[r["case_id"]] and r["status"] == "confirmed"]
    out["fallback_analysis"] = {
        "total_fallback_triggered": len(fb_rows),
        "status_breakdown": dict(fb_status),
        "clean_cases_confirmed_via_fallback": len(fb_clean_confirmed),
    }

    # 5. Inspect exact log records for the 9 remaining verifier-induced FNs
    fn_pairs = {(x["case_id"], x["category"]) for x in p1_1_raw["verifier_induced_fns"]}
    for r in logs:
        if r["case_id"] in {x[0] for x in fn_pairs} and r["status"] != "confirmed":
            out["remaining_fn_logs"].append({
                "trial": r["trial"],
                "case_id": r["case_id"],
                "reported_cat": r["finding"]["category"],
                "reported_line": r["finding"]["line"],
                "file_lines": file_lines_by_case[r["case_id"]],
                "resolved_line": r["resolved_line"],
                "status": r["status"],
                "reasons": r["reasons"],
            })

    # 6. Case-level N=26 paired statistical tests (Phase 1.1 D vs C, D vs A, and Phase 1.1 D vs Phase 1 D)
    def collect_case_means(trials_list):
        fp_map, tp_map = defaultdict(list), defaultdict(list)
        for t in trials_list:
            for c in t["cases"]:
                fp_map[c["case_id"]].append(c["fp"])
                tp_map[c["case_id"]].append(c["tp"])
        return {k: statistics.mean(v) for k, v in fp_map.items()}, {k: statistics.mean(v) for k, v in tp_map.items()}

    fp_a, tp_a = collect_case_means(p1_1_raw["trials"]["A_qwen_only"])
    fp_c, tp_c = collect_case_means(p1_1_raw["trials"]["C_conventional_collab"])
    fp_d11, tp_d11 = collect_case_means(p1_1_raw["trials"]["D_evidence_collab_v1_1"])
    fp_d1, tp_d1 = collect_case_means(p1_raw["trials"]["D_evidence_collab"])
    cids = sorted(fp_d11.keys())

    out["paired_tests_n26"] = {
        "D11_vs_C_fp_reduction": _exact_sign_test([fp_c[k] - fp_d11[k] for k in cids]),
        "D11_vs_A_fp_reduction": _exact_sign_test([fp_a[k] - fp_d11[k] for k in cids]),
        "D11_vs_C_tp_loss": _exact_sign_test([tp_c[k] - tp_d11[k] for k in cids]),
        "D11_vs_D1_fp_improvement": _exact_sign_test([fp_d1[k] - fp_d11[k] for k in cids]),
        "D11_vs_D1_tp_improvement": _exact_sign_test([tp_d11[k] - tp_d1[k] for k in cids]),
    }

    # 7. Per-category recall across A, C, D_v1_1
    cat_hits: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(list))
    for cfg_name, trials in p1_1_raw["trials"].items():
        for t in trials:
            for c in t["cases"]:
                for gt in c["gt"]:
                    cat_hits[gt][cfg_name].append(1 if gt in c["pred"] else 0)
    out["per_category_recall"] = {
        cat: {cfg: round(sum(vals) / len(vals), 4) for cfg, vals in m.items()}
        for cat, m in sorted(cat_hits.items())
    }

    (P1_1_DIR / "phase1_1_independent_metrics.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps({
        "discrepancies": out["discrepancies"],
        "log_reconciliation": out["log_reconciliation"],
        "oob_analysis": out["oob_analysis"],
        "fallback_analysis": out["fallback_analysis"],
        "paired_tests_n26": out["paired_tests_n26"],
        "per_category_recall": out["per_category_recall"],
    }, indent=2))


if __name__ == "__main__":
    main()
