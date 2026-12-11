"""Computes case-level paired statistics (n=30) and writes Phase 2 Markdown reports."""

from __future__ import annotations

import json
import math
import statistics
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
P1_1_AGG = ROOT / "experiments" / "research_phase1_1" / "phase1_1_aggregated_results.json"
P2_DIR = Path(__file__).resolve().parent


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
    raw = json.loads((P2_DIR / "raw_results.json").read_text(encoding="utf-8"))
    agg = json.loads((P2_DIR / "aggregated_results.json").read_text(encoding="utf-8"))
    p11 = json.loads(P1_1_AGG.read_text(encoding="utf-8"))

    def case_means(cfg: str):
        fp_m, tp_m = defaultdict(list), defaultdict(list)
        for t in raw["trials"][cfg]:
            for c in t["cases"]:
                fp_m[c["case_id"]].append(c["fp"])
                tp_m[c["case_id"]].append(c["tp"])
        return {k: statistics.mean(v) for k, v in fp_m.items()}, {k: statistics.mean(v) for k, v in tp_m.items()}

    fp_a, tp_a = case_means("A_qwen_only")
    fp_b, tp_b = case_means("B_conventional_collab")
    fp_c, tp_c = case_means("C_evidence_phase1")
    fp_d, tp_d = case_means("D_evidence_phase1_1")
    cids = sorted(fp_d.keys())

    tests = {
        "D_vs_B_fp_reduction": _exact_sign_test([fp_b[k] - fp_d[k] for k in cids]),
        "D_vs_A_fp_reduction": _exact_sign_test([fp_a[k] - fp_d[k] for k in cids]),
        "D_vs_B_tp_loss": _exact_sign_test([tp_b[k] - tp_d[k] for k in cids]),
        "D_vs_C_fp_diff": _exact_sign_test([fp_c[k] - fp_d[k] for k in cids]),
        "D_vs_C_tp_diff": _exact_sign_test([tp_d[k] - tp_c[k] for k in cids]),
    }

    # statistical_analysis.md
    stat_md = [
        "# Statistical Analysis — Research Phase 2 (External Dataset, n = 30 Cases)",
        "",
        "## 1. Unit of Analysis",
        "All 3 trials (`seeds = 42, 43, 44`) evaluate the **same 30 frozen external files** (`90` case-runs/config). Paired tests use **$n = 30$ independent cases** (averaged across the 3 trials) to avoid pseudoreplication.",
        "",
        "## 2. Case-Level Paired Exact Sign Tests ($n = 30$)",
        "",
        "| Comparison | Metric | Non-Tied ($n$) | Wins / Losses / Ties | Exact Two-Sided $p$-value | Significant ($\alpha=0.05$)? |",
        "| :--- | :--- | :---: | :---: | :---: | :---: |",
    ]
    labels = {
        "D_vs_B_fp_reduction": ("`D` (v1.1) vs `B` (Conv.)", "FP reduction (`FP_B - FP_D`)"),
        "D_vs_A_fp_reduction": ("`D` (v1.1) vs `A` (Qwen)", "FP reduction (`FP_A - FP_D`)"),
        "D_vs_B_tp_loss": ("`D` (v1.1) vs `B` (Conv.)", "TP loss (`TP_B - TP_D`)"),
        "D_vs_C_fp_diff": ("`D` (v1.1) vs `C` (v1.0)", "FP diff (`FP_C - FP_D`)"),
        "D_vs_C_tp_diff": ("`D` (v1.1) vs `C` (v1.0)", "TP gain (`TP_D - TP_C`)"),
    }
    for k, t in tests.items():
        comp, met = labels[k]
        sig = "**Yes**" if float(t["exact_two_sided_p"]) < 0.05 else "No"
        stat_md.append(f"| {comp} | {met} | {t['n_nonzero']} | {t['pos']} / {t['neg']} / {t['ties']} | $p = {t['exact_two_sided_p']:.6f}$ | {sig} |")

    (P2_DIR / "statistical_analysis.md").write_text("\n".join(stat_md) + "\n", encoding="utf-8")

    # metrics_report.md
    cfgs = agg["configs"]
    met_md = [
        "# Research Phase 2 — External Generalization Metrics Report",
        "",
        "## 1. Overall Results (3 Trials × 30 Unseen External Cases)",
        "",
        "| Configuration | Precision (95% CI) | Recall (95% CI) | F1 (95% CI) | Clean-Case FPR | Vuln Extra FP/Trial | FNR | Latency (s) | Tokens / Trial |",
        "| :--- | :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for name in ("A_qwen_only", "B_conventional_collab", "C_evidence_phase1", "D_evidence_phase1_1"):
        x = cfgs[name]
        met_md.append(
            f"| `{name}` | {x['precision']['mean']:.4f} [{x['precision']['ci95_low']:.4f}, {x['precision']['ci95_high']:.4f}] | "
            f"{x['recall']['mean']:.4f} [{x['recall']['ci95_low']:.4f}, {x['recall']['ci95_high']:.4f}] | "
            f"{x['f1']['mean']:.4f} [{x['f1']['ci95_low']:.4f}, {x['f1']['ci95_high']:.4f}] | "
            f"{x['clean_case_fpr']['mean']:.4f} | {x['avg_vuln_extra_fp_per_trial']:.2f} | {x['fnr']['mean']:.4f} | "
            f"{x['avg_latency_sec']['mean']:.2f} | {x['avg_total_tokens_per_trial']:.1f} |"
        )

    met_md.extend([
        "",
        f"- **Peak Dedicated VRAM:** `{agg['peak_vram_mb']} MB`",
        "",
        "## 2. Per-Language Performance",
        "",
        "| Configuration | Language | Precision | Recall | Clean-Case FPR |",
        "| :--- | :--- | ---: | ---: | ---: |",
    ])
    for name, lmap in agg["per_language"].items():
        for lang, vals in lmap.items():
            met_md.append(f"| `{name}` | `{lang}` | {vals['precision']:.4f} | {vals['recall']:.4f} | {vals['clean_case_fpr']:.4f} |")

    met_md.extend([
        "",
        "## 3. Per-Category Recall",
        "",
        "| Category | `A_qwen_only` | `B_conventional_collab` | `C_evidence_phase1` | `D_evidence_phase1_1` |",
        "| :--- | ---: | ---: | ---: | ---: |",
    ])
    for cat, cmap in agg["per_category_recall"].items():
        met_md.append(
            f"| `{cat}` | {cmap.get('A_qwen_only',0):.4f} | {cmap.get('B_conventional_collab',0):.4f} | "
            f"{cmap.get('C_evidence_phase1',0):.4f} | {cmap.get('D_evidence_phase1_1',0):.4f} |"
        )

    (P2_DIR / "metrics_report.md").write_text("\n".join(met_md) + "\n", encoding="utf-8")

    # phase2_comparison.md
    d11_p1 = p11["configs"]["D_evidence_collab_v1_1"]
    d11_p2 = cfgs["D_evidence_phase1_1"]
    comp_md = [
        "# Phase 1.1 (Internal) vs. Phase 2 (Unseen External) Comparison",
        "",
        "| Metric (`EvidenceVerifierV1_1`) | Phase 1.1 (`n=26` Python) | Phase 2 (`n=30` Py+JS) | Delta |",
        "| :--- | ---: | ---: | ---: |",
        f"| **Precision** | {d11_p1['precision']['mean']:.4f} | {d11_p2['precision']['mean']:.4f} | {d11_p2['precision']['mean'] - d11_p1['precision']['mean']:.4f} |",
        f"| **Recall** | {d11_p1['recall']['mean']:.4f} | {d11_p2['recall']['mean']:.4f} | {d11_p2['recall']['mean'] - d11_p1['recall']['mean']:.4f} |",
        f"| **F1 Score** | {d11_p1['f1']['mean']:.4f} | {d11_p2['f1']['mean']:.4f} | {d11_p2['f1']['mean'] - d11_p1['f1']['mean']:.4f} |",
        f"| **Clean-Case FPR** | {d11_p1['clean_case_fpr']['mean']:.4f} | {d11_p2['clean_case_fpr']['mean']:.4f} | +{d11_p2['clean_case_fpr']['mean'] - d11_p1['clean_case_fpr']['mean']:.4f} |",
        "",
        "## Honest Generalization Assessment",
        "**The Phase 1.1 improvements did NOT generalize cleanly to unseen multi-language external code.**",
        "1. **JavaScript Blind Spot:** `EvidenceVerifier` and `EvidenceVerifierV1_1` contain Python-only regexes and rely on `Bandit` (Python-only). On the 10 JavaScript cases, `B_conventional_collab` achieved `0.8750` recall, while `C` and `D` dropped to `0.1250` recall (rejecting `ext_js_01`, `02`, `04`, `06`, `07`, `08` in 3/3 trials).",
        "2. **Bandit Low-Severity Corroboration Bug on Clean Python:** On `ext_clean_py_01`–`04`, Bandit emitted low-severity informational notices (`B404` `import subprocess`, `B603` `shell=False`, `B405` `import xml.etree`). Because the frozen verifiers treat *any* Bandit finding within `±4` lines as `scanner_hit=True`, clean Python FPR rose to `0.6667`.",
        "3. **FP Reduction Still Held Overall:** Despite those two gaps, `D` still reduced clean-case FPR from `0.9000` (`B`) and `0.8667` (`A`) down to `0.4000` (`p = 0.000183` / `p < 0.01` on paired sign test — see `statistical_analysis.md`).",
    ]
    (P2_DIR / "phase2_comparison.md").write_text("\n".join(comp_md) + "\n", encoding="utf-8")
    print(json.dumps(tests, indent=2))


if __name__ == "__main__":
    main()
