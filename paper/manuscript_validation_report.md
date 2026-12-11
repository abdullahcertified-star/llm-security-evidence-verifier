# Manuscript Validation Report (Stage 5C QA)

**Validated Manuscript:** [manuscript.md](paper/manuscript.md)  
**Bibliography:** [references.bib](paper/references.bib)  
**Generator Script:** [generate_figures_and_tables.py](paper/scripts/generate_figures_and_tables.py)

## 1. Structural & Content Checklist

- **All 17 required sections present:** Abstract, Keywords, Introduction, Background and Related Work, Research Questions and Hypotheses, Methodology, Experimental Setup, Results, Statistical Analysis, Ablation Study, Error and Root-Cause Analysis, Generalization and Robustness, Threats to Validity, Discussion, Limitations, Conclusion, References.
- **Research freeze preserved:** `coordinator/verifier_v2_5/` and all Phase 1–4 datasets, raw logs, and audit reports remain untouched from `e98442dd075846e89b511f7af520b6df07596202`.
- **Scope discipline verified:** Explicitly states single-file (`10–50` line) benchmark scope and single primary model (`Qwen3.5-4B`); makes zero claims of production readiness, multi-model generalization, multi-file repository validation, or priority ("first of its kind").

## 2. Numerical Cross-Check Summary

- **Phase 3 (`n = 40`):** `D_evidence_v2_5` Precision `0.9268 ± 0.0240`, Recall `0.8750 ± 0.0000`, F1 `0.9001 ± 0.0112`, Clean FPR `0.0000` (Wilson CI `[0.0000, 0.1936]`), paired FP sign test `p = 1.45e-4` vs. `A`, `p = 1.91e-6` vs. `B` — matches `phase3_phase4_independent_recalculation.json` and `table2_main_results.csv` / `table3_statistical_comparisons.csv`.
- **Phase 4 (`n = 120`):** `C_qwen_v2_5` Precision `0.9646 ± 0.0088`, Recall `0.8843 ± 0.0080`, F1 `0.9227 ± 0.0084`, Clean FPR `0.0417` (Wilson CI `[0.0115, 0.1398]`), consistency `119/120`, paired FP sign test `p = 2.22e-16` vs. `A`, `p = 5.55e-17` vs. `B` — matches `phase3_phase4_independent_recalculation.json`.
- **Phase 4 Subgroups (`C_qwen_v2_5`):** `application_suite_only` (`n = 108`, F1 `0.9667`, Clean FPR `0.0417`) vs. `bandit_derived_only` (`n = 12`, Recall `0.4722`, F1 `0.6296`) — matches `table4_phase4_subgroups.csv`.
- **Ablations (Phases 2.5 & 2.7):** `V2_2_ast_only_no_bandit` (`F1 = 0.0`), `V2_4_bandit_only` (`F1 = 0.3077, Clean FPR = 0.1667`), `V2_4_no_source_to_sink` (`F1 = 0.6667`), `V2_4_full` (`F1 = 0.7500`) — matches `table5_ablation_study.csv`.

## 3. Claim-to-Evidence Cross-Check (C1–C7)

| Claim ID | Manuscript Section(s) | Supporting Table / Figure | Committed Evidence Status |
| --- | --- | --- | --- |
| `C1` (Dataset independence) | §7.1 | `table1_dataset_composition`, `fig2_phase_progression` | Verified (`0` exact/normalized overlaps) |
| `C2` (Unverified FP amplification) | §3, §8 | `table2_main_results`, `fig3_p3_vs_p4_performance` | Verified (`0.9375` P3, `0.9583` P4) |
| `C3` (`v2.5` FP reduction & F1 gain) | §8, §9 | `table2_main_results`, `table3_statistical_comparisons`, `fig4` | Verified (`p <= 1.45e-4`, `p <= 2.22e-16`) |
| `C4` (Trial consistency) | §8, §12 | `phase3_phase4_metrics_audit.md` | Verified (`119/120` in Phase 4) |
| `C5` (Recall difference significance) | §9, §15 | `table3_statistical_comparisons` | Verified (`p >= 0.0625`) |
| `C6` (Subgroup split) | §8.1, §12 | `table4_phase4_subgroups`, `fig5_p4_subgroup_performance` | Verified (`0.9667` vs. `0.6296` F1) |
| `C7` (Error root causes) | §11 | `table6_error_analysis`, `fig6_p4_error_breakdown` | Verified (2 FPs, 9 FN cases) |

## 4. Citation & Script Verification

- All 13 BibTeX keys in `paper/references.bib` (11 from Stage 5B + `sun2024gptscan` + `murali2024fuzzslice`) are cited in `paper/manuscript.md` with verified metadata and DOIs.
- Re-running `paper/scripts/generate_figures_and_tables.py` deterministically regenerates all 7 SVG figures and 14 table files (7 CSV + 7 MD).
