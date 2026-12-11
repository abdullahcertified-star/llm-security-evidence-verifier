# Phase 5 Generalization Assessment

**Baseline Commit:** `675b74e` (`main`)  
**Evidence Sources:** [cross_phase_dataset_audit.md](experiments/research_phase5/cross_phase_dataset_audit.md), [phase3_phase4_metrics_audit.md](experiments/research_phase5/phase3_phase4_metrics_audit.md), [phase3_phase4_statistical_review.md](experiments/research_phase5/phase3_phase4_statistical_review.md), [phase5_error_root_cause_analysis.md](experiments/research_phase5/phase5_error_root_cause_analysis.md)

## 1. Generalization Across Independent Files

- **Assessment: Strong.**
- Across `302` cases spanning Phases 1–4 (`28` pairwise dataset comparisons), there are **0** exact filename overlaps, **0** SHA-256 overlaps, and **0** normalized-code overlaps. Only `2` token-Jaccard near-duplicates (`>= 0.85`) exist across all 8 datasets (`p21_py_08` vs. `p23_py_07` at `0.8627`; `p21_py_07` vs. `p4_py_11` at `0.9259`).
- Crucially, `verifier_v2_5/` was frozen after Phase 2.8 (`f475803`) and evaluated without tuning on both Phase 3 (`n = 40`) and Phase 4 (`n = 120`). Precision remained high (`0.9268` in Phase 3; `0.9646` in Phase 4), and clean-case FPR dropped from `0.8958–0.9583` (unverified baselines) to `0.0000` (Phase 3) and `0.0417` (Phase 4).

## 2. Generalization Across Repositories & Dataset Subgroups

- **Assessment: Strong on application suites; weaker on legacy scanner-derived Python snippets.**
- In Phase 4 (`C_qwen_v2_5`, pooled across 3 trials):
  - **Independent Application Suites (`n = 108` cases across 8 suites):** Precision `0.9667`, Recall `0.9667`, F1 `0.9667`, Clean-Case FPR `0.0417`. Excluding `PyCQA/bandit`-derived cases **strengthens** the primary conclusion.
  - **`PyCQA/bandit`-Derived Subset (`n = 12` cases):** Precision `0.9444`, Recall `0.4722`, F1 `0.6296`. This small subset accounts for `19` of the `25` pooled false negatives (`76%` of all FNs), driven by unmapped Bandit rules (`B614`, `B312`, `B323`) and legacy Python 2 / deprecated APIs (`os.spawn*`, `commands`/`popen2`, `PROTOCOL_SSLv2`) missed by Qwen3.5-4B.

## 3. Generalization Across Python and JavaScript

- **Assessment: Strong in both languages, with higher clean-control precision in Python.**
- On the Phase 4 independent application suites (`C_qwen_v2_5`):
  - **Python Application Suite (`n = 48`):** `1.0000` Precision, `1.0000` Recall, `1.0000` F1, `0.0000` Clean-Case FPR (`72 TP, 0 FP, 0 FN, 72 TN`).
  - **JavaScript Application Suite (`n = 60`):** `0.9444` Precision, `0.9444` Recall, `0.9444` F1, `0.0833` Clean-Case FPR (`102 TP, 6 FP, 6 FN, 66 TN`).
- All `6` pooled clean-control FPs in Phase 4 came from 2 JavaScript control cases (`p4_clean_js_15_path_startswith` and `p4_clean_js_24_settimeout_fn`).

## 4. Clean Controls vs. Vulnerable Cases & Multi-Agent Baseline

- **False-Positive Amplification Confirmed:** In both Phase 3 and Phase 4, adding unverified multi-agent collaboration (`B_conventional_collab`) **worsened** clean-case FPR compared to `A_qwen_only` (`0.9375` vs. `0.8958` in Phase 3; `0.9583` vs. `0.9167` in Phase 4) and reduced F1 (`0.6390` vs. `0.6911` in Phase 3; `0.6846` vs. `0.7125` in Phase 4).
- **Deterministic Verification Effect:** `verifier_v2_5` reduced clean-case FPR to `0.0000` (Phase 3) and `0.0417` (Phase 4) with `p <= 1.45e-4` (Phase 3) and `p <= 2.22e-16` (Phase 4) on exact paired sign tests, while increasing 3-trial exact consistency to `119 / 120` cases in Phase 4 (vs. `98 / 120` for `A` and `87 / 120` for `B`).

## 5. Limitations & Threats to Validity

1. **Single Primary LLM Family in Main Runs:** Phase 3 and Phase 4 main evaluations use `Qwen3.5-4B` locally; cross-model generalization to larger or closed-weight models is not established by these main tables alone.
2. **Snippet-Level / Single-File Scope:** Benchmark cases are self-contained single-file modules (`10–50` lines), not full multi-file enterprise repositories with complex build graphs.
3. **Verifier Recall Ceiling:** Because `verifier_v2_5` only corroborates LLM-proposed findings, it cannot recover vulnerabilities that the LLM fails to propose (`p4_py_01`, `p4_py_04`, `p4_py_08`), and unmapped SAST rules (`B614`, `B312`, `B323`) or inter-procedural JS helpers (`p4_js_06`) are dropped as inconclusive.
4. **Statistical Power on Recall Differences:** While FP reduction is overwhelmingly significant, case-level recall differences (`0.8889` vs. `0.9444`/`0.9583` in Phase 4) are not statistically significant at `alpha = 0.05` (`p = 0.7266` vs. `A`; `p = 0.0625` vs. `B`) due to few non-tied cases (`n = 8` and `n = 5`).
