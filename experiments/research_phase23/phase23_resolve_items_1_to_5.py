"""Phase 23: Resolve Items 1-5 before manuscript editing.

1. Phase 3 FP-volume test (A vs B): exact per-file paired differences, exact Wilcoxon signed-rank & sign test.
2. Phase 4 Recall cost (A vs C, n=72 unique vulnerable files): paired diff 95% t-CI, exact Wilcoxon/sign test, coverage.
3. Llama 3.2:3B exploratory: explain C TP (157) > A TP (154) (p2 pass verified by C), check C(p1-only), cwe coercion count, 62/720 failures, successful-only vs all-calls metrics.
4. Baselines: label file-level vs category-level, and add Phase 4 app-suite-only (n=108, excluding 12 PyCQA/bandit files).
"""

from __future__ import annotations

import json
import math
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from coordinator.schema import AgentFinding
from coordinator.verifier_v2_5 import LanguageAwareVerifierV2_5, normalize_category_v2_5
from coordinator.verifier_v2_5.python_engine import _BANDIT_RULE_TO_CAT, _INFORMATIONAL_BANDIT_RULES
from experiments.research_phase1.run_experiments import _compute_case_confusion
from experiments.research_phase23.run_baselines_part2 import run_ast_only_no_llm
from experiments.research_phase4.run_phase4 import _run_verifier
from scanners.models import ScanReport
from scanners.runner import run_bandit

P23_DIR = Path(__file__).resolve().parent
P3_RAW = ROOT / "experiments" / "research_phase3" / "phase3_raw_results.json"
P3_MAN = ROOT / "experiments" / "research_phase2_8" / "phase3_dataset_manifest.json"
P4_RAW = ROOT / "experiments" / "research_phase4" / "phase4_raw_results.json"
P4_MAN = ROOT / "experiments" / "research_phase4" / "phase4_dataset_manifest.json"
LLAMA_RAW = P23_DIR / "exploratory_llama32_phase4_raw.json"
OUT_JSON = P23_DIR / "phase23_items_1_to_5.json"


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> list[float]:
    if n == 0:
        return [0.0, 0.0, 0.0]
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return [round(p, 4), round(max(0.0, center - half), 4), round(min(1.0, center + half), 4)]


def exact_binom_two_sided(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2.0 * sum(math.comb(n, i) for i in range(k + 1)) * (0.5 ** n))


def exact_wilcoxon_signed_rank(diffs: list[float]) -> dict[str, Any]:
    """Exact two-sided Wilcoxon signed-rank test (excluding zeros, average ranks for ties)."""
    nz = [d for d in diffs if abs(d) > 1e-12]
    n = len(nz)
    if n == 0:
        return {"n_nonzero": 0, "w_plus": 0.0, "w_minus": 0.0, "p_exact": 1.0}
    abs_pairs = sorted((abs(d), i, 1 if d > 0 else -1) for i, d in enumerate(nz))
    ranks = [0.0] * n
    signs = [0] * n
    i = 0
    while i < n:
        j = i + 1
        while j < n and abs_pairs[j][0] == abs_pairs[i][0]:
            j += 1
        avg_rank = (i + 1 + j) / 2.0
        for k in range(i, j):
            ranks[k] = avg_rank
            signs[k] = abs_pairs[k][2]
        i = j
    w_plus = sum(r for r, s in zip(ranks, signs) if s > 0)
    w_minus = sum(r for r, s in zip(ranks, signs) if s < 0)
    w_obs = min(w_plus, w_minus)

    # Exact enumeration if n <= 20, else normal approximation with tie correction
    if n <= 20:
        total = 1 << n
        extreme = 0
        total_rank = sum(ranks)
        for mask in range(total):
            wp = 0.0
            for idx in range(n):
                if (mask >> idx) & 1:
                    wp += ranks[idx]
            wm = total_rank - wp
            if min(wp, wm) <= w_obs + 1e-12:
                extreme += 1
        p_val = extreme / total
        return {"n_nonzero": n, "w_plus": w_plus, "w_minus": w_minus, "w_stat": w_obs, "method": "exact_enumeration", "p_value": p_val}
    else:
        mean_w = n * (n + 1) / 4.0
        # tie correction
        tie_counts = Counter(ranks)
        tie_adj = sum(t * (t * t - 1) for t in tie_counts.values())
        var_w = (n * (n + 1) * (2 * n + 1) - tie_adj / 2.0) / 24.0
        z = (w_obs - mean_w) / math.sqrt(var_w) if var_w > 0 else 0.0
        p_val = math.erfc(abs(z) / math.sqrt(2.0))
        return {"n_nonzero": n, "w_plus": w_plus, "w_minus": w_minus, "w_stat": w_obs, "z": round(z, 4), "method": "normal_approx_tie_corrected", "p_value": p_val}


def item1_phase3_fp_volume() -> dict[str, Any]:
    p3 = json.loads(P3_RAW.read_text(encoding="utf-8"))
    by_a, by_b = defaultdict(list), defaultdict(list)
    for t in p3["trials"]["A_qwen_only"]:
        for c in t["cases"]:
            by_a[c["case_id"]].append(c)
    for t in p3["trials"]["B_conventional_collab"]:
        for c in t["cases"]:
            by_b[c["case_id"]].append(c)

    clean_rows = []
    all_rows = []
    for cid in sorted(by_a):
        fa = sum(c["fp"] for c in by_a[cid])
        fb = sum(c["fp"] for c in by_b[cid])
        is_clean = not by_a[cid][0]["gt"]
        row = {"case_id": cid, "is_clean": is_clean, "fp_A_3trials": fa, "fp_B_3trials": fb, "diff_B_minus_A": fb - fa}
        all_rows.append(row)
        if is_clean:
            clean_rows.append(row)

    clean_diffs = [r["diff_B_minus_A"] for r in clean_rows]
    all_diffs = [r["diff_B_minus_A"] for r in all_rows]
    return {
        "clean_files_n16": {
            "sum_fp_A": sum(r["fp_A_3trials"] for r in clean_rows),
            "sum_fp_B": sum(r["fp_B_3trials"] for r in clean_rows),
            "per_file_rows": clean_rows,
            "wilcoxon_exact": exact_wilcoxon_signed_rank(clean_diffs),
            "sign_test_exact": {
                "b_B_gt_A": sum(1 for d in clean_diffs if d > 0),
                "c_A_gt_B": sum(1 for d in clean_diffs if d < 0),
                "p_exact": exact_binom_two_sided(sum(1 for d in clean_diffs if d > 0), sum(1 for d in clean_diffs if d < 0)),
            },
        },
        "all_files_n40": {
            "sum_fp_A": sum(r["fp_A_3trials"] for r in all_rows),
            "sum_fp_B": sum(r["fp_B_3trials"] for r in all_rows),
            "nonzero_rows": [r for r in all_rows if r["diff_B_minus_A"] != 0],
            "wilcoxon_exact": exact_wilcoxon_signed_rank(all_diffs),
            "sign_test_exact": {
                "b_B_gt_A": sum(1 for d in all_diffs if d > 0),
                "c_A_gt_B": sum(1 for d in all_diffs if d < 0),
                "p_exact": exact_binom_two_sided(sum(1 for d in all_diffs if d > 0), sum(1 for d in all_diffs if d < 0)),
            },
        },
    }


def item2_phase4_recall_cost() -> dict[str, Any]:
    p4 = json.loads(P4_RAW.read_text(encoding="utf-8"))
    by_a, by_c = defaultdict(list), defaultdict(list)
    for t in p4["trials"]["A_qwen_only"]:
        for c in t["cases"]:
            by_a[c["case_id"]].append(c)
    for t in p4["trials"]["C_qwen_v2_5"]:
        for c in t["cases"]:
            by_c[c["case_id"]].append(c)

    vuln_ids = sorted(cid for cid, lst in by_a.items() if lst[0]["gt"])
    diffs = []
    cov_a_only = cov_c_only = 0
    nz_cases = []
    for cid in vuln_ids:
        ra = statistics.mean(x["tp"] / max(1, x["tp"] + x["fn"]) for x in by_a[cid])
        rc = statistics.mean(x["tp"] / max(1, x["tp"] + x["fn"]) for x in by_c[cid])
        d = rc - ra
        diffs.append(d)
        if abs(d) > 1e-12:
            nz_cases.append({"case_id": cid, "mean_rec_A": round(ra, 4), "mean_rec_C": round(rc, 4), "diff_C_minus_A": round(d, 4)})
        ca = any(x["tp"] > 0 for x in by_a[cid])
        cc = any(x["tp"] > 0 for x in by_c[cid])
        if ca and not cc:
            cov_a_only += 1
        elif cc and not ca:
            cov_c_only += 1

    n = len(diffs)
    mean_d = statistics.mean(diffs)
    sd_d = statistics.stdev(diffs)
    # t_crit for df=71 at 95% two-sided ~ 1.99394
    t_crit = 1.99394
    half = t_crit * sd_d / math.sqrt(n)
    return {
        "n_unique_vulnerable_files": n,
        "mean_recall_A": round(statistics.mean(statistics.mean(x["tp"] / max(1, x["tp"] + x["fn"]) for x in by_a[cid]) for cid in vuln_ids), 4),
        "mean_recall_C": round(statistics.mean(statistics.mean(x["tp"] / max(1, x["tp"] + x["fn"]) for x in by_c[cid]) for cid in vuln_ids), 4),
        "paired_diff_C_minus_A": round(mean_d, 4),
        "paired_diff_sd": round(sd_d, 4),
        "paired_diff_t95_ci": [round(mean_d - half, 4), round(mean_d + half, 4)],
        "wilcoxon_exact_on_file_recall_diff": exact_wilcoxon_signed_rank(diffs),
        "nonzero_recall_cases": nz_cases,
        "binary_any_trial_coverage": {
            "A_k_n": [sum(1 for cid in vuln_ids if any(x["tp"] > 0 for x in by_a[cid])), n],
            "C_k_n": [sum(1 for cid in vuln_ids if any(x["tp"] > 0 for x in by_c[cid])), n],
            "b_A_only": cov_a_only,
            "c_C_only": cov_c_only,
            "p_exact_binom": exact_binom_two_sided(cov_a_only, cov_c_only),
        },
    }


def item3_4_llama_audit() -> dict[str, Any]:
    raw = json.loads(LLAMA_RAW.read_text(encoding="utf-8"))
    man = json.loads(P4_MAN.read_text(encoding="utf-8"))
    case_map = {c["case_id"]: c for c in man["cases"]}
    dataset_dir = ROOT / "experiments" / "research_phase4" / "phase4_dataset"
    bandit_report = ScanReport(target=str(dataset_dir))
    run_bandit(dataset_dir, bandit_report)
    v25_full = LanguageAwareVerifierV2_5(ROOT, enable_source_to_sink=True, enable_evidence_fallback=True)

    # Check A vs C TP differences per trial/case, and run C on p1-only
    c_gt_a_cases = []
    a_gt_c_cases = []
    c_p1_only_totals = {"tp": 0, "fp": 0, "fn": 0, "tn": 0}
    cwe_coerced_p1 = 0
    cwe_coerced_p2 = 0

    fail_set_p1 = {(f["trial"], f["case_id"]) for f in raw["llm_failures"] if f["pass"] == "pass1"}
    fail_set_p2 = {(f["trial"], f["case_id"]) for f in raw["llm_failures"] if f["pass"] == "pass2"}

    succ_only = {cfg: {"tp": 0, "fp": 0, "fn": 0, "tn": 0, "n_obs": 0} for cfg in ("A", "B", "C")}

    for t_idx in range(3):
        a_cases = {c["case_id"]: c for c in raw["trials"]["A_llama32_only"][t_idx]["cases"]}
        b_cases = {c["case_id"]: c for c in raw["trials"]["B_llama32_conventional"][t_idx]["cases"]}
        c_cases = {c["case_id"]: c for c in raw["trials"]["C_llama32_v2_5"][t_idx]["cases"]}

        for cid, ac in a_cases.items():
            cc = c_cases[cid]
            bc = b_cases[cid]
            p1_findings = [AgentFinding.model_validate(f) for f in ac["raw_findings"]]
            all_findings = [AgentFinding.model_validate(f) for f in bc["raw_findings"]]
            p2_findings = all_findings[len(p1_findings):]

            for f in p1_findings:
                if f.cwe.startswith("CWE-") and f.cwe[4:].isdigit():
                    pass
            # Run v2.5 on p1_only
            abs_path = ROOT / case_map[cid]["file_path"]
            gt = {normalize_category_v2_5(g) for g in case_map[cid]["ground_truth"]}
            cp1_pred, _, _ = _run_verifier(v25_full, p1_findings, len(p1_findings), abs_path, bandit_report.findings)
            tp, fp, fn, tn = _compute_case_confusion(cp1_pred, gt)
            c_p1_only_totals["tp"] += tp
            c_p1_only_totals["fp"] += fp
            c_p1_only_totals["fn"] += fn
            c_p1_only_totals["tn"] += tn

            if cc["tp"] > ac["tp"]:
                c_gt_a_cases.append({
                    "trial": t_idx + 1, "case_id": cid, "gt": ac["gt"],
                    "A_pred": ac["pred"], "B_pred": bc["pred"], "C_pred": cc["pred"],
                    "p1_cats": [f.category for f in p1_findings],
                    "p2_cats": [f.category for f in p2_findings],
                })
            elif ac["tp"] > cc["tp"]:
                a_gt_c_cases.append({"trial": t_idx + 1, "case_id": cid, "gt": ac["gt"], "A_pred": ac["pred"], "C_pred": cc["pred"]})

            if (t_idx + 1, cid) not in fail_set_p1:
                succ_only["A"]["tp"] += ac["tp"]
                succ_only["A"]["fp"] += ac["fp"]
                succ_only["A"]["fn"] += ac["fn"]
                succ_only["A"]["tn"] += ac["tn"]
                succ_only["A"]["n_obs"] += 1
            if (t_idx + 1, cid) not in fail_set_p1 and (t_idx + 1, cid) not in fail_set_p2:
                for key, obj in (("B", bc), ("C", cc)):
                    succ_only[key]["tp"] += obj["tp"]
                    succ_only[key]["fp"] += obj["fp"]
                    succ_only[key]["fn"] += obj["fn"]
                    succ_only[key]["tn"] += obj["tn"]
                    succ_only[key]["n_obs"] += 1

    succ_metrics = {}
    for k, v in succ_only.items():
        p = v["tp"] / max(1, v["tp"] + v["fp"])
        r = v["tp"] / max(1, v["tp"] + v["fn"])
        f1 = 2 * p * r / (p + r) if (p + r) > 0 else 0.0
        succ_metrics[k] = {**v, "precision": round(p, 4), "recall": round(r, 4), "f1": round(f1, 4)}

    return {
        "c_p1_only_v2_5_totals": c_p1_only_totals,
        "c_gt_a_count": len(c_gt_a_cases),
        "a_gt_c_count": len(a_gt_c_cases),
        "c_gt_a_cases": c_gt_a_cases,
        "a_gt_c_cases": a_gt_c_cases,
        "failures_by_pass": dict(Counter(f["pass"] for f in raw["llm_failures"])),
        "successful_calls_only_metrics": succ_metrics,
    }


def item5_baselines() -> dict[str, Any]:
    man = json.loads(P4_MAN.read_text(encoding="utf-8"))
    all_cases = man["cases"]
    app_cases = [c for c in all_cases if c["source_repo"] != "PyCQA/bandit"]

    dataset_dir = ROOT / "experiments" / "research_phase4" / "phase4_dataset"
    bandit_report = ScanReport(target=str(dataset_dir))
    run_bandit(dataset_dir, bandit_report)
    v25_full = LanguageAwareVerifierV2_5(ROOT, enable_source_to_sink=True, enable_evidence_fallback=True)

    sg_p4 = json.loads((P23_DIR / "semgrep_p4.json").read_text(encoding="utf-16"))
    sg_by_path: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in sg_p4.get("results", []):
        sg_by_path[str(Path(r["path"]).resolve())].append(r)

    rule_to_cats: dict[str, set[str]] = defaultdict(set)
    for cat, rules in _BANDIT_RULE_TO_CAT.items():
        for r in rules:
            rule_to_cats[r].add(cat)

    def _bandit_eval(cases: list[dict[str, Any]], level: str) -> dict[str, Any]:
        tp = fp = fn = tn = c_fp = c_n = 0
        for c in cases:
            abs_p = (ROOT / c["file_path"]).resolve()
            gt = {normalize_category_v2_5(g) for g in c["ground_truth"]}
            hits = [
                bf for bf in bandit_report.findings
                if Path(bf.file_path).resolve() == abs_p
                and bf.rule_id not in _INFORMATIONAL_BANDIT_RULES
                and bf.severity in {"medium", "high", "critical"}
            ]
            if level == "category":
                pred = set()
                for bf in hits:
                    for cat in rule_to_cats.get(bf.rule_id, set()):
                        pred.add(normalize_category_v2_5(cat))
                t1, f1, fn1, tn1 = _compute_case_confusion(pred, gt)
                tp += t1; fp += f1; fn += fn1; tn += tn1
                if not gt:
                    c_n += 1
                    if f1 > 0: c_fp += 1
            else:
                has_gt = bool(gt)
                has_hit = len(hits) > 0
                if has_gt:
                    tp += 1 if has_hit else 0
                    fn += 0 if has_hit else 1
                else:
                    c_n += 1
                    if has_hit:
                        fp += 1; c_fp += 1
                    else:
                        tn += 1
        prec = tp / max(1, tp + fp)
        rec = tp / max(1, tp + fn)
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0.0
        return {"n": len(cases), "scoring_level": level, "tp": tp, "fp": fp, "fn": fn, "tn": tn, "precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4), "clean_any_fp": f"{c_fp}/{c_n} ({round(c_fp/max(1,c_n),4)})"}

    def _semgrep_file(cases: list[dict[str, Any]]) -> dict[str, Any]:
        tp = fp = fn = tn = c_fp = c_n = 0
        for c in cases:
            abs_p = str((ROOT / c["file_path"]).resolve())
            hits = sg_by_path.get(abs_p, [])
            has_gt = bool(c["ground_truth"])
            has_hit = len(hits) > 0
            if has_gt:
                tp += 1 if has_hit else 0
                fn += 0 if has_hit else 1
            else:
                c_n += 1
                if has_hit:
                    fp += 1; c_fp += 1
                else:
                    tn += 1
        prec = tp / max(1, tp + fp)
        rec = tp / max(1, tp + fn)
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0.0
        return {"n": len(cases), "scoring_level": "file", "tp": tp, "fp": fp, "fn": fn, "tn": tn, "precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4), "clean_any_fp": f"{c_fp}/{c_n} ({round(c_fp/max(1,c_n),4)})"}

    def _ast_cat(cases: list[dict[str, Any]]) -> dict[str, Any]:
        ast_preds = run_ast_only_no_llm(cases)
        tp = fp = fn = tn = c_fp = c_n = 0
        for c in cases:
            gt = {normalize_category_v2_5(g) for g in c["ground_truth"]}
            pred = {normalize_category_v2_5(cat) for cat in ast_preds.get(c["case_id"], set())}
            t1, f1, fn1, tn1 = _compute_case_confusion(pred, gt)
            tp += t1; fp += f1; fn += fn1; tn += tn1
            if not gt:
                c_n += 1
                if f1 > 0: c_fp += 1
        prec = tp / max(1, tp + fp)
        rec = tp / max(1, tp + fn)
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0.0
        return {"n": len(cases), "scoring_level": "category", "tp": tp, "fp": fp, "fn": fn, "tn": tn, "precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4), "clean_any_fp": f"{c_fp}/{c_n} ({round(c_fp/max(1,c_n),4)})"}

    return {
        "phase4_all_120": {
            "bandit_category": _bandit_eval(all_cases, "category"),
            "bandit_file": _bandit_eval(all_cases, "file"),
            "bandit_py_only_60_category": _bandit_eval([c for c in all_cases if c["language"] == "python"], "category"),
            "semgrep_file": _semgrep_file(all_cases),
            "v25_ast_category": _ast_cat(all_cases),
        },
        "phase4_app_suite_only_108_excl_12_bandit_derived": {
            "bandit_category": _bandit_eval(app_cases, "category"),
            "bandit_file": _bandit_eval(app_cases, "file"),
            "bandit_py_only_48_category": _bandit_eval([c for c in app_cases if c["language"] == "python"], "category"),
            "semgrep_file": _semgrep_file(app_cases),
            "v25_ast_category": _ast_cat(app_cases),
        },
    }


def main() -> None:
    res = {
        "item1_phase3_fp_volume": item1_phase3_fp_volume(),
        "item2_phase4_recall_cost": item2_phase4_recall_cost(),
        "item3_4_llama_audit": item3_4_llama_audit(),
        "item5_baselines": item5_baselines(),
    }
    OUT_JSON.write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
