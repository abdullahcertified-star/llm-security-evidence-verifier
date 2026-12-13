"""Phase 23 Complete Statistical Reconciliation, CI Audit, and Pre-Specified AST-vs-Full Comparison.

Metric & Unit Definitions:
- File-level unit (independent experimental unit):
  Unique source files (Phase 3: n=40 [24 vulnerable, 16 clean]; Phase 4: n=120 [72 vulnerable, 48 clean]).
- at_least_one_trial_case_coverage (replaces "case recall"):
  Proportion of unique vulnerable files detected in >= 1 of 3 seeded trials (sum(tp) > 0).
  Note: More lenient than per-trial recall and distinct from majority-vote (>= 2/3 trials) detection.
- clean_any_fp:
  Proportion of unique clean control files emitting >= 1 false positive in >= 1 of 3 seeded trials (sum(fp) > 0).
- per_file_fp_count:
  Total false positives emitted on a file summed across 3 seeded trials (measures FP volume).
- Observation vs. Event:
  - Observation = 1 (file, trial) evaluation (Phase 3: 120/config; Phase 4: 360/config).
  - Event = 1 category-level TP, FP, FN, or TN outcome (one observation can yield >1 event,
    e.g., p4_py_07_shelve_open Trial 3 yields FN=1 + FP=1 = 2 events).

Pre-Specified Decision Rule (written BEFORE running comparison):
For the claim "the deterministic analyzer contributes most of the gain":
- Compare Standalone Verifier v2.5 AST-only (no LLM) vs. Full Pipeline (C_qwen_v2_5 / D_evidence_v2_5)
  on F1, per-trial/pooled recall, at-least-one-trial case coverage (paired exact binomial test),
  and clean any-FP (paired exact binomial test).
- Support the claim ONLY IF:
  (1) Standalone AST-only achieves >= 80% of the F1 improvement over A_qwen_only AND clean any-FP <= 0.05; AND
  (2) Full pipeline does NOT show a statistically significant improvement (p < 0.05) over Standalone AST-only
      on at-least-one-trial case coverage.
- Otherwise, reject the broad claim and report neutrally which component drives FP suppression vs. recall/coverage gain.
"""

from __future__ import annotations

import ast
import json
import math
import os
import sys
from collections import defaultdict
from pathlib import Path

PRIV = Path(r"D:\qwen")
if str(PRIV) not in sys.path:
    sys.path.insert(0, str(PRIV))

from coordinator.verifier_v2_5.python_engine import (
    _BANDIT_RULE_TO_CAT,
    _INFORMATIONAL_BANDIT_RULES,
    _PythonSecurityVisitorV2_5,
)
from coordinator.verifier_v2_5.js_engine import _JsAstAnalyzerV2_5, _parse_js_with_fallbacks
from scanners.models import ScanReport
from scanners.runner import run_bandit


def exact_binom_two_sided(k: int, n: int) -> float:
    if n == 0:
        return 1.0
    m = min(k, n - k)
    tail = sum(math.comb(n, i) for i in range(0, m + 1))
    return min(1.0, (2.0 * tail) / (2.0 ** n))


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> list[float]:
    if n == 0:
        return [0.0, 0.0]
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return [round(max(0.0, center - half), 4), round(min(1.0, center + half), 4)]


def paired_binom(vec_a: list[int], vec_b: list[int]) -> dict:
    assert len(vec_a) == len(vec_b)
    b = sum(1 for x, y in zip(vec_a, vec_b) if x == 1 and y == 0)
    c = sum(1 for x, y in zip(vec_a, vec_b) if x == 0 and y == 1)
    n_disc = b + c
    return {
        "n_total": len(vec_a),
        "b_first_only": b,
        "c_second_only": c,
        "n_discordant": n_disc,
        "p_value": exact_binom_two_sided(b, n_disc),
    }


def wilcoxon_signed_rank(diffs: list[float]) -> dict:
    nz = [d for d in diffs if d != 0]
    n = len(nz)
    if n == 0:
        return {"n_nonzero": 0, "w_stat": 0.0, "z": 0.0, "p_value_approx": 1.0}
    abs_sorted = sorted((abs(d), idx, d) for idx, d in enumerate(nz))
    ranks = [0.0] * n
    ties = []
    i = 0
    while i < n:
        j = i
        while j < n and abs_sorted[j][0] == abs_sorted[i][0]:
            j += 1
        avg_r = (i + 1 + j) / 2.0
        for t in range(i, j):
            ranks[abs_sorted[t][1]] = avg_r
        if j - i > 1:
            ties.append(j - i)
        i = j
    w_plus = sum(r for r, d in zip(ranks, nz) if d > 0)
    w_minus = sum(r for r, d in zip(ranks, nz) if d < 0)
    mean_w = n * (n + 1) / 4.0
    var_w = n * (n + 1) * (2 * n + 1) / 24.0 - sum(t ** 3 - t for t in ties) / 48.0
    z = (w_plus - mean_w) / math.sqrt(var_w) if var_w > 0 else 0.0
    return {"n_nonzero": n, "w_stat": min(w_plus, w_minus), "z": round(z, 4), "p_value_approx": math.erfc(abs(z) / math.sqrt(2.0))}


def run_ast_standalone(cases: list[dict]) -> dict[str, set[str]]:
    preds = {}
    for c in cases:
        src = (PRIV / c["file_path"]).read_text(encoding="utf-8", errors="ignore")
        if c["language"] == "python":
            v = _PythonSecurityVisitorV2_5()
            v.visit(ast.parse(src))
            preds[c["case_id"]] = {cat for cat, lines in v.sinks.items() if lines and not v.guards.get(cat)}
        else:
            v = _JsAstAnalyzerV2_5()
            v.analyze(_parse_js_with_fallbacks(src))
            preds[c["case_id"]] = {cat for cat, lines in v.sinks.items() if lines and not v.guards.get(cat)}
    return preds


def eval_phase(raw_path: Path, man_path: Path, target_cfg: str) -> dict:
    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    man = json.loads(man_path.read_text(encoding="utf-8"))["cases"]
    ast_preds = run_ast_standalone(man)

    by_cfg = {}
    for cfg, tlist in raw["trials"].items():
        by_c = defaultdict(list)
        for t in tlist:
            for c in t["cases"]:
                by_c[c["case_id"]].append(c)
        cids = sorted(by_c.keys())
        is_clean = lambda x: x["gt"] in ("clean", [], None)
        v_ids = [cid for cid in cids if not is_clean(by_c[cid][0])]
        cl_ids = [cid for cid in cids if is_clean(by_c[cid][0])]
        by_cfg[cfg] = {
            "v_ids": v_ids,
            "cl_ids": cl_ids,
            "cov_vec": [1 if sum(x["tp"] for x in by_c[cid]) > 0 else 0 for cid in v_ids],
            "any_fp_vec": [1 if sum(x["fp"] for x in by_c[cid]) > 0 else 0 for cid in cl_ids],
            "clean_fp_cnt": [sum(x["fp"] for x in by_c[cid]) for cid in cl_ids],
        }

    # Add standalone AST vectors on same sorted v_ids / cl_ids
    v_ids = by_cfg[target_cfg]["v_ids"]
    cl_ids = by_cfg[target_cfg]["cl_ids"]
    man_map = {c["case_id"]: c for c in man}
    ast_cov = []
    for cid in v_ids:
        gt = set(man_map[cid]["ground_truth"])
        ast_cov.append(1 if len(gt & ast_preds[cid]) > 0 else 0)
    ast_fp = [1 if len(ast_preds[cid]) > 0 else 0 for cid in cl_ids]

    # Paired tests: standalone AST vs target_cfg (C or D)
    ast_vs_full_cov = paired_binom(ast_cov, by_cfg[target_cfg]["cov_vec"])
    ast_vs_full_fp = paired_binom(ast_fp, by_cfg[target_cfg]["any_fp_vec"])

    return {
        "standalone_ast_coverage": {"k": sum(ast_cov), "n": len(ast_cov), "rate": round(sum(ast_cov)/len(ast_cov), 4), "wilson95": wilson_ci(sum(ast_cov), len(ast_cov))},
        "standalone_ast_clean_any_fp": {"k": sum(ast_fp), "n": len(ast_fp), "rate": round(sum(ast_fp)/len(ast_fp), 4), "wilson95": wilson_ci(sum(ast_fp), len(ast_fp))},
        "target_coverage": {"k": sum(by_cfg[target_cfg]["cov_vec"]), "n": len(v_ids), "rate": round(sum(by_cfg[target_cfg]["cov_vec"])/len(v_ids), 4), "wilson95": wilson_ci(sum(by_cfg[target_cfg]["cov_vec"]), len(v_ids))},
        "target_clean_any_fp": {"k": sum(by_cfg[target_cfg]["any_fp_vec"]), "n": len(cl_ids), "rate": round(sum(by_cfg[target_cfg]["any_fp_vec"])/len(cl_ids), 4), "wilson95": wilson_ci(sum(by_cfg[target_cfg]["any_fp_vec"]), len(cl_ids))},
        "ast_vs_target_coverage_binom": ast_vs_full_cov,
        "ast_vs_target_clean_any_fp_binom": ast_vs_full_fp,
    }


def main() -> None:
    p3_res = eval_phase(
        PRIV / "experiments" / "research_phase3" / "phase3_raw_results.json",
        PRIV / "experiments" / "research_phase2_8" / "phase3_dataset_manifest.json",
        "D_evidence_v2_5",
    )
    p4_res = eval_phase(
        PRIV / "experiments" / "research_phase4" / "phase4_raw_results.json",
        PRIV / "experiments" / "research_phase4" / "phase4_dataset_manifest.json",
        "C_qwen_v2_5",
    )

    # Raw Bandit findings on p4_clean_py_17_eval_const and p4_clean_py_18_exec_const
    p4_dir = PRIV / "experiments" / "research_phase4" / "phase4_dataset"
    rep = ScanReport(target=str(p4_dir))
    run_bandit(p4_dir, rep)
    bandit_clean_hits = [
        {"file": Path(f.file_path).name, "rule_id": f.rule_id, "severity": f.severity, "line": f.line, "message": f.message}
        for f in rep.findings
        if Path(f.file_path).name in {"p4_clean_py_17_eval_const.py", "p4_clean_py_18_exec_const.py"}
    ]

    print(json.dumps({
        "phase3_ast_vs_D": p3_res,
        "phase4_ast_vs_C": p4_res,
        "bandit_raw_findings_on_two_clean_py_cases": bandit_clean_hits,
    }, indent=2))


if __name__ == "__main__":
    main()
