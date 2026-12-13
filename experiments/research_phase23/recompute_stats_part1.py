"""Independent statistical recalculation for Phase 3 and Phase 4 raw per-trial records.

Metric & Unit Definitions:
- File-level unit (independent experimental unit):
  Each unique source file (n = 40 in Phase 3: 24 vulnerable, 16 clean;
  n = 120 in Phase 4: 72 vulnerable, 48 clean).
- case_recall (vulnerable files):
  Binary per-file indicator equal to 1 if the configuration detects the ground-truth
  vulnerability in >= 1 of the 3 seeded trials (pooled TP across 3 trials > 0), else 0.
- clean_any_fp (clean control files):
  Binary per-file indicator equal to 1 if the configuration emits >= 1 false positive
  in >= 1 of the 3 seeded trials (pooled FP across 3 trials > 0), else 0.
- per_file_fp_count (all files or clean files):
  Total false positives emitted on a given file summed across all 3 trials (0, 1, 2, ...).
- Observation vs. Event:
  - One "observation" = one (file, trial) evaluation (360 observations per config in Phase 4).
  - One "event" = one category-level TP, FP, FN, or TN outcome; a single observation can
    yield > 1 event if a vulnerable file misses its ground-truth category (FN=1) while also
    emitting a wrong-category confirmed finding (FP=1), e.g., p4_py_07_shelve_open Trial 3.
"""

from __future__ import annotations

import json
import math
import os
from collections import defaultdict

PRIV = r"D:\qwen"


def exact_binom_two_sided(k: int, n: int) -> float:
    """Exact two-sided binomial test p-value for p=0.5 (equivalent to scipy.stats.binomtest(k, n, 0.5))."""
    if n == 0:
        return 1.0
    m = min(k, n - k)
    tail = sum(math.comb(n, i) for i in range(0, m + 1))
    p = (2.0 * tail) / (2.0 ** n)
    return min(1.0, p)


def wilcoxon_signed_rank(diffs: list[float]) -> dict:
    """Two-sided Wilcoxon signed-rank test (normal approx with tie correction) on nonzero paired diffs."""
    nz = [d for d in diffs if d != 0]
    n = len(nz)
    if n == 0:
        return {"n_nonzero": 0, "w_plus": 0.0, "z": 0.0, "p_value_approx": 1.0}
    abs_sorted = sorted((abs(d), idx, d) for idx, d in enumerate(nz))
    ranks = [0.0] * n
    tie_counts = []
    i = 0
    while i < n:
        j = i
        while j < n and abs_sorted[j][0] == abs_sorted[i][0]:
            j += 1
        avg_rank = (i + 1 + j) / 2.0
        for t in range(i, j):
            ranks[abs_sorted[t][1]] = avg_rank
        if j - i > 1:
            tie_counts.append(j - i)
        i = j
    w_plus = sum(r for r, d in zip(ranks, nz) if d > 0)
    w_minus = sum(r for r, d in zip(ranks, nz) if d < 0)
    w_stat = min(w_plus, w_minus)
    mean_w = n * (n + 1) / 4.0
    tie_adj = sum(t ** 3 - t for t in tie_counts) / 48.0
    var_w = n * (n + 1) * (2 * n + 1) / 24.0 - tie_adj
    if var_w <= 0:
        return {"n_nonzero": n, "w_stat": w_stat, "z": 0.0, "p_value_approx": 1.0}
    z = (w_plus - mean_w) / math.sqrt(var_w)
    p = math.erfc(abs(z) / math.sqrt(2.0))
    return {"n_nonzero": n, "w_plus": w_plus, "w_minus": w_minus, "w_stat": w_stat, "z": round(z, 4), "p_value_approx": p}


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return (max(0.0, center - half), min(1.0, center + half))


def paired_binary_test(vec_a: list[int], vec_b: list[int]) -> dict:
    """Two-sided exact paired sign test (McNemar exact) via scipy.stats.binomtest."""
    assert len(vec_a) == len(vec_b)
    b = sum(1 for x, y in zip(vec_a, vec_b) if x == 1 and y == 0)  # A=1, B=0
    c = sum(1 for x, y in zip(vec_a, vec_b) if x == 0 and y == 1)  # A=0, B=1
    n_disc = b + c
    p_val = exact_binom_two_sided(b, n_disc) if n_disc > 0 else 1.0
    return {
        "n_total": len(vec_a),
        "b_first_only": b,
        "c_second_only": c,
        "n_discordant": n_disc,
        "p_value": p_val,
    }


def extract_case_vectors(raw_path: str) -> dict:
    raw = json.load(open(raw_path, encoding="utf-8"))
    out = {}
    for cfg, tlist in raw["trials"].items():
        by_case = defaultdict(list)
        for t in tlist:
            for c in t["cases"]:
                by_case[c["case_id"]].append(c)
        case_ids = sorted(by_case.keys())
        is_clean = lambda c: c["gt"] in ("clean", [], None)
        vuln_ids = [cid for cid in case_ids if not is_clean(by_case[cid][0])]
        clean_ids = [cid for cid in case_ids if is_clean(by_case[cid][0])]
        case_rec = [1 if sum(x["tp"] for x in by_case[cid]) > 0 else 0 for cid in vuln_ids]
        clean_any_fp = [1 if sum(x["fp"] for x in by_case[cid]) > 0 else 0 for cid in clean_ids]
        clean_fp_sum = [sum(x["fp"] for x in by_case[cid]) for cid in clean_ids]
        all_fp_sum = [sum(x["fp"] for x in by_case[cid]) for cid in case_ids]
        out[cfg] = {
            "case_ids": case_ids,
            "vuln_ids": vuln_ids,
            "clean_ids": clean_ids,
            "case_recall_vec": case_rec,
            "clean_any_fp_vec": clean_any_fp,
            "clean_fp_sum_vec": clean_fp_sum,
            "all_fp_sum_vec": all_fp_sum,
            "case_recall_k_n": (sum(case_rec), len(case_rec)),
            "clean_any_fp_k_n": (sum(clean_any_fp), len(clean_any_fp)),
        }
    return out


def main() -> None:
    p3 = extract_case_vectors(os.path.join(PRIV, "experiments", "research_phase3", "phase3_raw_results.json"))
    p4 = extract_case_vectors(os.path.join(PRIV, "experiments", "research_phase4", "phase4_raw_results.json"))

    results = {"phase3": {}, "phase4": {}}
    for label, data, pairs in [
        ("phase3", p3, [("A_qwen_only", "D_evidence_v2_5"), ("B_conventional_collab", "D_evidence_v2_5"), ("A_qwen_only", "B_conventional_collab")]),
        ("phase4", p4, [("A_qwen_only", "C_qwen_v2_5"), ("B_conventional_collab", "C_qwen_v2_5"), ("A_qwen_only", "B_conventional_collab")]),
    ]:
        results[label]["case_cis"] = {}
        for cfg, v in data.items():
            rk, rn = v["case_recall_k_n"]
            fk, fn = v["clean_any_fp_k_n"]
            results[label]["case_cis"][cfg] = {
                "case_recall": {"k": rk, "n": rn, "rate": round(rk/rn, 4), "wilson95": [round(x, 4) for x in wilson_ci(rk, rn)]},
                "clean_any_fp": {"k": fk, "n": fn, "rate": round(fk/fn, 4), "wilson95": [round(x, 4) for x in wilson_ci(fk, fn)]},
            }
        results[label]["paired_tests"] = {}
        for c1, c2 in pairs:
            key = f"{c1}__vs__{c2}"
            fp_test = paired_binary_test(data[c1]["clean_any_fp_vec"], data[c2]["clean_any_fp_vec"])
            rec_test = paired_binary_test(data[c1]["case_recall_vec"], data[c2]["case_recall_vec"])
            clean_fp_diffs = [a - b for a, b in zip(data[c1]["clean_fp_sum_vec"], data[c2]["clean_fp_sum_vec"]) if a != b]
            all_fp_diffs = [a - b for a, b in zip(data[c1]["all_fp_sum_vec"], data[c2]["all_fp_sum_vec"]) if a != b]
            w_clean = wilcoxon_signed_rank(clean_fp_diffs)
            w_all = wilcoxon_signed_rank(all_fp_diffs)
            all_fp_sign = paired_binary_test(
                [1 if a > b else 0 for a, b in zip(data[c1]["all_fp_sum_vec"], data[c2]["all_fp_sum_vec"]) if a != b],
                [0 if a > b else 1 for a, b in zip(data[c1]["all_fp_sum_vec"], data[c2]["all_fp_sum_vec"]) if a != b],
            )
            results[label]["paired_tests"][key] = {
                "clean_any_fp_exact_binom": fp_test,
                "case_recall_exact_binom": rec_test,
                "all_files_fp_count_sign_test_old_method": all_fp_sign,
                "clean_fp_count_wilcoxon": {
                    "sum_first": sum(data[c1]["clean_fp_sum_vec"]),
                    "sum_second": sum(data[c2]["clean_fp_sum_vec"]),
                    **w_clean,
                },
                "all_fp_count_wilcoxon": {
                    "sum_first": sum(data[c1]["all_fp_sum_vec"]),
                    "sum_second": sum(data[c2]["all_fp_sum_vec"]),
                    **w_all,
                },
            }
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
