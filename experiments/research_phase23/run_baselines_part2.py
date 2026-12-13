"""Part 2: Standalone and mitigated baselines on frozen Phase 3 (n=40) and Phase 4 (n=120) datasets.

Does NOT modify verifier_v2_5 or any frozen dataset/raw result.
Includes:
- Standalone Bandit (Python files, mapped via verifier_v2_5 non-informational B-rule map)
- Standalone verifier_v2_5 AST sink/guard rules without LLM (Python + JS)
- Mitigated LLM self-consistency baseline (>= 2 of 3 trials) for A_qwen_only and B_conventional_collab
- Reports Wilson 95% CIs for Precision, Recall, Clean FPR, and Clean Any-FP alongside A, B, and C/D.
Note: Semgrep is not installed in this environment and is reported as unavailable.
"""

from __future__ import annotations

import ast
import json
import math
import os
import sys
from collections import Counter, defaultdict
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


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> list[float]:
    if n == 0:
        return [0.0, 0.0]
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return [round(max(0.0, center - half), 4), round(min(1.0, center + half), 4)]


def eval_predictions(cases: list[dict], pred_map: dict[str, set[str]]) -> dict:
    """Evaluate single-pass case-level predictions using category-level TP/FP/FN/TN."""
    tp = fp = fn = tn = clean_fp_cases = clean_cases = vuln_hits = vuln_cases = 0
    for c in cases:
        cid = c["case_id"]
        raw_gt = c.get("ground_truth", c.get("gt", []))
        gt = set(raw_gt) if isinstance(raw_gt, list) else (set() if raw_gt in ("clean", None, "") else {raw_gt})
        preds = pred_map.get(cid, set())
        if not gt:
            clean_cases += 1
            if preds:
                fp += len(preds)
                clean_fp_cases += 1
            else:
                tn += 1
        else:
            vuln_cases += 1
            c_tp = len(gt & preds)
            c_fp = len(preds - gt)
            c_fn = len(gt - preds)
            tp += c_tp
            fp += c_fp
            fn += c_fn
            if c_tp > 0:
                vuln_hits += 1
    p = tp / (tp + fp) if (tp + fp) else None
    r = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * p * r / (p + r)) if (p is not None and (p + r) > 0) else 0.0
    return {
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "precision": round(p, 4) if p is not None else "undefined",
        "precision_wilson95": wilson_ci(tp, tp + fp) if (tp + fp) else None,
        "recall": round(r, 4),
        "recall_wilson95": wilson_ci(tp, tp + fn),
        "f1": round(f1, 4),
        "clean_any_fp_k_n": [clean_fp_cases, clean_cases],
        "clean_any_fp": round(clean_fp_cases / clean_cases, 4) if clean_cases else 0.0,
        "clean_any_fp_wilson95": wilson_ci(clean_fp_cases, clean_cases),
        "case_recall_k_n": [vuln_hits, vuln_cases],
    }


def run_ast_only_no_llm(cases: list[dict]) -> dict[str, set[str]]:
    preds: dict[str, set[str]] = {}
    for c in cases:
        fp = PRIV / c["file_path"]
        src = fp.read_text(encoding="utf-8", errors="ignore")
        if c["language"] == "python":
            tree = ast.parse(src)
            v = _PythonSecurityVisitorV2_5()
            v.visit(tree)
            preds[c["case_id"]] = {cat for cat, lines in v.sinks.items() if lines and not v.guards.get(cat)}
        else:
            tree = _parse_js_with_fallbacks(src)
            v = _JsAstAnalyzerV2_5()
            v.analyze(tree)
            preds[c["case_id"]] = {cat for cat, lines in v.sinks.items() if lines and not v.guards.get(cat)}
    return preds


def run_bandit_standalone(cases: list[dict], target_dir: Path) -> dict[str, set[str]]:
    report = ScanReport(target=str(target_dir))
    run_bandit(target_dir, report)
    # Reverse map rule_id -> categories
    rule_to_cats: dict[str, set[str]] = defaultdict(set)
    for cat, rules in _BANDIT_RULE_TO_CAT.items():
        for r in rules:
            rule_to_cats[r].add(cat)
    by_path: dict[Path, set[str]] = defaultdict(set)
    for f in report.findings:
        if f.rule_id in _INFORMATIONAL_BANDIT_RULES or f.severity not in {"medium", "high", "critical"}:
            continue
        p = Path(f.file_path).resolve()
        for cat in rule_to_cats.get(f.rule_id, set()):
            by_path[p].add(cat)
    return {c["case_id"]: by_path.get((PRIV / c["file_path"]).resolve(), set()) for c in cases}


def run_majority_vote(raw_path: Path, cfg: str, min_votes: int = 2) -> dict[str, set[str]]:
    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    counts: dict[str, Counter] = defaultdict(Counter)
    for t in raw["trials"][cfg]:
        for c in t["cases"]:
            for p in c["pred"]:
                counts[c["case_id"]][p] += 1
    return {cid: {cat for cat, n in cnt.items() if n >= min_votes} for cid, cnt in counts.items()}


def main() -> None:
    p3_man = json.loads((PRIV / "experiments" / "research_phase2_8" / "phase3_dataset_manifest.json").read_text(encoding="utf-8"))["cases"]
    p4_man = json.loads((PRIV / "experiments" / "research_phase4" / "phase4_dataset_manifest.json").read_text(encoding="utf-8"))["cases"]

    p3_raw_p = PRIV / "experiments" / "research_phase3" / "phase3_raw_results.json"
    p4_raw_p = PRIV / "experiments" / "research_phase4" / "phase4_raw_results.json"

    p3_bandit = run_bandit_standalone(p3_man, PRIV / "experiments" / "research_phase2_8" / "phase3_dataset")
    p4_bandit = run_bandit_standalone(p4_man, PRIV / "experiments" / "research_phase4" / "phase4_dataset")

    p3_ast = run_ast_only_no_llm(p3_man)
    p4_ast = run_ast_only_no_llm(p4_man)

    out = {
        "phase3_n40": {
            "standalone_bandit_all_files": eval_predictions(p3_man, p3_bandit),
            "standalone_bandit_python_only": eval_predictions([c for c in p3_man if c["language"] == "python"], p3_bandit),
            "standalone_v25_ast_no_llm": eval_predictions(p3_man, p3_ast),
            "mitigated_A_qwen_majority_2of3": eval_predictions(p3_man, run_majority_vote(p3_raw_p, "A_qwen_only", 2)),
            "mitigated_B_collab_majority_2of3": eval_predictions(p3_man, run_majority_vote(p3_raw_p, "B_conventional_collab", 2)),
        },
        "phase4_n120": {
            "standalone_bandit_all_files": eval_predictions(p4_man, p4_bandit),
            "standalone_bandit_python_only": eval_predictions([c for c in p4_man if c["language"] == "python"], p4_bandit),
            "standalone_v25_ast_no_llm": eval_predictions(p4_man, p4_ast),
            "mitigated_A_qwen_majority_2of3": eval_predictions(p4_man, run_majority_vote(p4_raw_p, "A_qwen_only", 2)),
            "mitigated_B_collab_majority_2of3": eval_predictions(p4_man, run_majority_vote(p4_raw_p, "B_conventional_collab", 2)),
        },
        "semgrep_status": "NOT INSTALLED (semgrep CLI not available in .venv or PATH)",
    }
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
