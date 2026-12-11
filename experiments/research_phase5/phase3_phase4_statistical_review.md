# Phase 3 and Phase 4 Statistical Review

**Baseline Commit:** `675b74e` (`main`)  
**Source Data:** [phase3_phase4_independent_recalculation.json](experiments/research_phase5/phase3_phase4_independent_recalculation.json)

## 1. Unit-of-Analysis Distinction (`n = 3` Trials vs. `n = 40` / `n = 120` Cases)

- **Trial-level intervals (`n = 3` trials, `df = 2`, `t_crit = 4.303`):** Measure only stochastic decoding/runtime variance across repeated runs on a fixed dataset. When a deterministic verifier produces identical trial totals (e.g., `Clean-Case FPR = 0.0417` in all 3 Phase 4 trials for `C_qwen_v2_5`), trial-level `std = 0.0` does **not** mean zero population uncertainty.
- **Case-level intervals (`n = 40` in Phase 3; `n = 120` in Phase 4):** Treat each distinct benchmark case as the independent unit of analysis. For binary case-level proportions (case recall, clean-case any-FP rate), **bounded Wilson 95% confidence intervals** are preferable to unbounded `t`-intervals, which can overshoot `[0, 1]` or collapse to `[0, 0]` when `k = 0` or `k = n`.

## 2. Case-Level Confidence Intervals (Bounded Wilson 95% CI vs. `t`-CI)

### Phase 3 (`n = 40`: 24 vulnerable, 16 clean)

| Config | Case Recall (k/24) | Wilson 95% CI | Clean Any-FP Rate | Clean Any-FP Wilson 95% CI | Per-Case Mean FP (t-CI) |
| --- | --- | --- | --- | --- | --- |
| `A_qwen_only` | `0.9167` | `[0.7415, 0.9768]` | `1.0000` | `[0.8064, 1.0000]` | `0.4583 [0.2901, 0.6266]` |
| `B_conventional_collab` | `0.9583` | `[0.7976, 0.9926]` | `1.0000` | `[0.8064, 1.0000]` | `0.6083 [0.3963, 0.8203]` |
| `C_evidence_v2_4` | `0.8333` | `[0.6415, 0.9332]` | `0.0000` | `[0.0000, 0.1936]` | `0.0417 [-0.0177, 0.1010]` |
| `D_evidence_v2_5` | `0.8750` | `[0.6900, 0.9566]` | `0.0000` | `[0.0000, 0.1936]` | `0.0417 [-0.0177, 0.1010]` |

### Phase 4 (`n = 120`: 72 vulnerable, 48 clean)

| Config | Case Recall (k/72) | Wilson 95% CI | Clean Any-FP Rate | Clean Any-FP Wilson 95% CI | Per-Case Mean FP (t-CI) |
| --- | --- | --- | --- | --- | --- |
| `A_qwen_only` | `0.9444` | `[0.8657, 0.9782]` | `1.0000` | `[0.9259, 1.0000]` | `0.4139 [0.3242, 0.5036]` |
| `B_conventional_collab` | `0.9583` | `[0.8845, 0.9857]` | `1.0000` | `[0.9259, 1.0000]` | `0.4944 [0.3914, 0.5975]` |
| `C_qwen_v2_5` | `0.8889` | `[0.7958, 0.9426]` | `0.0417` | `[0.0115, 0.1398]` | `0.0194 [-0.0044, 0.0433]` |

## 3. Exact Paired Sign Tests (Two-Sided, Case-Paired)

Comparing per-case mean FP count and per-case recall across identical benchmark cases:

### Phase 3 (`D_evidence_v2_5`, `n = 40` total / `24` vulnerable)
- **`D_evidence_v2_5` vs. `A_qwen_only`:**
  - FP reduction: `17` wins, `1` loss, `22` ties (`n_non_tied = 18`), `p = 0.000145` (`1.45e-4`)
  - Recall difference: `0` wins, `2` losses, `22` ties (`n_non_tied = 2`), `p = 0.5000`
- **`D_evidence_v2_5` vs. `B_conventional_collab`:**
  - FP reduction: `20` wins, `0` losses, `20` ties (`n_non_tied = 20`), `p = 1.91e-6`
  - Recall difference: `0` wins, `2` losses, `22` ties (`n_non_tied = 2`), `p = 0.5000`

### Phase 4 (`C_qwen_v2_5`, `n = 120` total / `72` vulnerable)
- **`C_qwen_v2_5` vs. `A_qwen_only`:**
  - FP reduction: `53` wins, `0` losses, `67` ties (`n_non_tied = 53`), `p = 2.22e-16`
  - Recall difference: `3` wins, `5` losses, `64` ties (`n_non_tied = 8`), `p = 0.7266`
- **`C_qwen_v2_5` vs. `B_conventional_collab`:**
  - FP reduction: `55` wins, `0` losses, `65` ties (`n_non_tied = 55`), `p = 5.55e-17`
  - Recall difference: `0` wins, `5` losses, `67` ties (`n_non_tied = 5`), `p = 0.0625`

## 4. Statistical Assumptions & Reporting Guidance

1. **Non-parametric exact paired tests** avoid normality assumptions on skewed per-case FP counts (which are zero-inflated under `v2.5`).
2. **Wilson score intervals** should be reported for all case-level rates (`clean_any_fp_wilson_ci`, `case_recall_wilson_ci`) instead of `t`-intervals, especially where clean FP counts are `0/16` (`[0.0000, 0.1936]`) or `2/48` (`[0.0115, 0.1398]`).
3. **Recall trade-off:** In both Phase 3 and Phase 4, false-positive reduction under `v2.5` is overwhelmingly statistically significant (`p <= 1.45e-4` in Phase 3; `p <= 2.22e-16` in Phase 4), while recall differences vs. `A_qwen_only` and `B_conventional_collab` are not statistically significant at `alpha = 0.05` (`p >= 0.0625`), though the `bandit_derived_only` subgroup drives `19/25` pooled FNs in Phase 4.
