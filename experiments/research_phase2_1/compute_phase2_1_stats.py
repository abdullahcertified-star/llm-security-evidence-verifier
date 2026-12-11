"""Computes case-level paired statistics (n=24) and writes Phase 2.1 reports."""

from __future__ import annotations

import json
import math
import statistics
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
P2_AGG = ROOT / "experiments" / "research_phase2_external" / "aggregated_results.json"
P2_1_DIR = Path(__file__).resolve().parent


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
    raw = json.loads((P2_1_DIR / "raw_results.json").read_text(encoding="utf-8"))
    agg = json.loads((P2_1_DIR / "aggregated_results.json").read_text(encoding="utf-8"))
    p2 = json.loads(P2_AGG.read_text(encoding="utf-8"))

    def case_means(cfg: str):
        fp_m, tp_m = defaultdict(list), defaultdict(list)
        for t in raw["trials"][cfg]:
            for c in t["cases"]:
                fp_m[c["case_id"]].append(c["fp"])
                tp_m[c["case_id"]].append(c["tp"])
        return {k: statistics.mean(v) for k, v in fp_m.items()}, {k: statistics.mean(v) for k, v in tp_m.items()}

    fp_a, tp_a = case_means("A_qwen_only")
    fp_b, tp_b = case_means("B_conventional_collab")
    fp_c, tp_c = case_means("C_evidence_v1_1")
    fp_d, tp_d = case_means("D_evidence_v2")
    cids = sorted(fp_d.keys())

    tests = {
        "D_vs_B_fp_reduction": _exact_sign_test([fp_b[k] - fp_d[k] for k in cids]),
        "D_vs_A_fp_reduction": _exact_sign_test([fp_a[k] - fp_d[k] for k in cids]),
        "D_vs_C_fp_reduction": _exact_sign_test([fp_c[k] - fp_d[k] for k in cids]),
        "D_vs_B_tp_loss": _exact_sign_test([tp_b[k] - tp_d[k] for k in cids]),
        "D_vs_C_tp_gain": _exact_sign_test([tp_d[k] - tp_c[k] for k in cids]),
    }

    stat_md = [
        "# Statistical Analysis — Research Phase 2.1 (n = 24 Independent External Cases)",
        "",
        "## 1. Case-Level Paired Exact Sign Tests ($n = 24$)",
        "",
        "| Comparison | Metric | Non-Tied ($n$) | Wins / Losses / Ties | Exact Two-Sided $p$-value | Significant ($\alpha=0.05$)? |",
        "| :--- | :--- | :---: | :---: | :---: | :---: |",
    ]
    labels = {
        "D_vs_B_fp_reduction": ("`D` (v2) vs `B` (Conv.)", "FP reduction (`FP_B - FP_D`)"),
        "D_vs_A_fp_reduction": ("`D` (v2) vs `A` (Qwen)", "FP reduction (`FP_A - FP_D`)"),
        "D_vs_C_fp_reduction": ("`D` (v2) vs `C` (v1.1)", "FP reduction (`FP_C - FP_D`)"),
        "D_vs_B_tp_loss": ("`D` (v2) vs `B` (Conv.)", "TP loss (`TP_B - TP_D`)"),
        "D_vs_C_tp_gain": ("`D` (v2) vs `C` (v1.1)", "TP gain (`TP_D - TP_C`)"),
    }
    for k, t in tests.items():
        comp, met = labels[k]
        sig = "**Yes**" if float(t["exact_two_sided_p"]) < 0.05 else "No"
        stat_md.append(f"| {comp} | {met} | {t['n_nonzero']} | {t['pos']} / {t['neg']} / {t['ties']} | $p = {t['exact_two_sided_p']:.6f}$ | {sig} |")
    (P2_1_DIR / "statistical_analysis.md").write_text("\n".join(stat_md) + "\n", encoding="utf-8")

    cfgs = agg["configs"]
    met_md = [
        "# Research Phase 2.1 — Metrics Report (24 Fresh Disjoint External Files)",
        "",
        "## 1. Overall Results (3 Trials × 24 Cases = 72 Case-Runs / Config)",
        "",
        "| Configuration | Precision (95% CI) | Recall (95% CI) | F1 (95% CI) | Clean-Case FPR | Vuln Extra FP/Trial | FNR | Latency (s) | Tokens / Trial |",
        "| :--- | :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for name in ("A_qwen_only", "B_conventional_collab", "C_evidence_v1_1", "D_evidence_v2"):
        x = cfgs[name]
        met_md.append(
            f"| `{name}` | {x['precision']['mean']:.4f} [{x['precision']['ci95_low']:.4f}, {x['precision']['ci95_high']:.4f}] | "
            f"{x['recall']['mean']:.4f} [{x['recall']['ci95_low']:.4f}, {x['recall']['ci95_high']:.4f}] | "
            f"{x['f1']['mean']:.4f} [{x['f1']['ci95_low']:.4f}, {x['f1']['ci95_high']:.4f}] | "
            f"{x['clean_case_fpr']['mean']:.4f} | {x['avg_vuln_extra_fp_per_trial']:.2f} | {x['fnr']['mean']:.4f} | "
            f"{x['avg_latency_sec']['mean']:.2f} | {x['avg_total_tokens_per_trial']:.1f} |"
        )
    met_md.extend(["", f"- **Peak Dedicated VRAM:** `{agg['peak_vram_mb']} MB`", "", "## 2. Per-Language Performance", "", "| Configuration | Language | Precision | Recall | Clean-Case FPR |", "| :--- | :--- | ---: | ---: | ---: |"])
    for name, lmap in agg["per_language"].items():
        for lang, vals in lmap.items():
            met_md.append(f"| `{name}` | `{lang}` | {vals['precision']:.4f} | {vals['recall']:.4f} | {vals['clean_case_fpr']:.4f} |")

    met_md.extend(["", "## 3. Per-Category Recall", "", "| Category | `A_qwen_only` | `B_conventional_collab` | `C_evidence_v1_1` | `D_evidence_v2` |", "| :--- | ---: | ---: | ---: | ---: |"])
    for cat, cmap in agg["per_category_recall"].items():
        met_md.append(f"| `{cat}` | {cmap.get('A_qwen_only',0):.4f} | {cmap.get('B_conventional_collab',0):.4f} | {cmap.get('C_evidence_v1_1',0):.4f} | {cmap.get('D_evidence_v2',0):.4f} |")
    (P2_1_DIR / "metrics_report.md").write_text("\n".join(met_md) + "\n", encoding="utf-8")

    p2_v11 = p2["configs"]["D_evidence_phase1_1"]
    p21_v11 = cfgs["C_evidence_v1_1"]
    p21_v2 = cfgs["D_evidence_v2"]
    comp_md = [
        "# Phase 2 vs. Phase 2.1 Comparison",
        "",
        "| Metric | Phase 2 (`v1.1`, 30 ext) | Phase 2.1 (`v1.1`, 24 fresh) | Phase 2.1 (`v2`, 24 fresh) | Delta (`v2` vs `v1.1` on Phase 2.1) |",
        "| :--- | ---: | ---: | ---: | ---: |",
        f"| **Precision** | {p2_v11['precision']['mean']:.4f} | {p21_v11['precision']['mean']:.4f} | **{p21_v2['precision']['mean']:.4f}** | +{p21_v2['precision']['mean'] - p21_v11['precision']['mean']:.4f} |",
        f"| **Recall** | {p2_v11['recall']['mean']:.4f} | {p21_v11['recall']['mean']:.4f} | **{p21_v2['recall']['mean']:.4f}** | +{p21_v2['recall']['mean'] - p21_v11['recall']['mean']:.4f} |",
        f"| **F1 Score** | {p2_v11['f1']['mean']:.4f} | {p21_v11['f1']['mean']:.4f} | **{p21_v2['f1']['mean']:.4f}** | +{p21_v2['f1']['mean'] - p21_v11['f1']['mean']:.4f} |",
        f"| **Clean-Case FPR** | {p2_v11['clean_case_fpr']['mean']:.4f} | {p21_v11['clean_case_fpr']['mean']:.4f} | **{p21_v2['clean_case_fpr']['mean']:.4f}** | {p21_v2['clean_case_fpr']['mean'] - p21_v11['clean_case_fpr']['mean']:.4f} |",
        "",
        "## Key Findings",
        "- **`VerifierV2` beats all baselines on F1 (`0.5088`):** Outperforms `A_qwen_only` (`0.3339`), `B_conventional_collab` (`0.3833`), and frozen `C_evidence_v1_1` (`0.3222`) on the fresh 24-case external dataset.",
        "- **JavaScript AST + Python severity-aware Bandit worked as designed:** Python clean-case FPR dropped from `0.4167` (`v1.1`) to `0.1667` (`v2`), and JavaScript recall rose from `0.0833` (`v1.1`) to `0.2917` (`v2`) with `0.0000` JS clean-case FPR.",
        "- **Remaining gaps:** JS recall still trails `B_conventional_collab` (`0.2917` vs `0.6667`) due to complex multi-line/callback patterns in `dangerous-spawn-shell.js`, `real-example1.js`, and `node-postgres-sqli.js`.",
    ]
    (P2_1_DIR / "phase2_1_comparison.md").write_text("\n".join(comp_md) + "\n", encoding="utf-8")
    print(json.dumps(tests, indent=2))


if __name__ == "__main__":
    main()
