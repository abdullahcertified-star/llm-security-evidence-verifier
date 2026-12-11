# Phase 2.2 Statistical Review

## 1. Sampling Unit & Independence Assumptions

Phase 2.1 evaluates 4 configurations across 3 repeated stochastic LLM trials on the same **24 independent source files** (16 vulnerable, 8 clean; 12 Python, 12 JavaScript), yielding `72` total file-trial evaluations per configuration.

- **Why `n=72` pooled inference is invalid:** Repeating the same 24 files across 3 trials introduces within-file correlation; treating 72 file-trials as independent artificially shrinks standard errors.
- **Why `n=3` trial-level inference is conservative but underpowered:** Averaging across 24 files first and computing `t`-intervals with `df=2` (`t_0.975,2 = 4.303`) produces very wide intervals (e.g., `D_evidence_v2` Precision `[0.4739, 1.0000]`).
- **Recommended primary unit (`n=24` independent files):** Averaging each file's outcome across the 3 trials yields 24 independent case-level observations (`n=16` for vulnerable-file recall, `n=8` for clean-case FPR, `n=24` for per-case FP count and paired sign tests).

---

## 2. Comparison of Trial-Level (`n=3`) vs. Case-Level (`n=24` / `16` / `8`) Confidence Intervals

### A. Trial-Level 95% $t$-CIs (`n=3`, `df=2`)

| Configuration | Precision | Recall | F1 | Clean-Case FPR |
|---|---|---|---|---|
| `A_qwen_only` | `0.2787` `[0.1940, 0.3633]` | `0.4167` `[0.3270, 0.5063]` | `0.3339` `[0.2446, 0.4232]` | `0.9583` `[0.7790, 1.0000]` |
| `B_conventional_collab` | `0.2909` `[0.1994, 0.3824]` | `0.5625` `[0.4072, 0.7178]` | `0.3833` `[0.2699, 0.4967]` | `0.9583` `[0.7790, 1.0000]` |
| `C_evidence_v1_1` | `0.3990` `[0.1784, 0.6196]` | `0.2708` `[0.1812, 0.3605]` | `0.3222` `[0.1873, 0.4571]` | `0.2083` `[0.0290, 0.3876]` |
| `D_evidence_v2` | `0.8381` `[0.4739, 1.0000]` | `0.3750` `[0.1061, 0.6439]` | `0.5088` `[0.2738, 0.7438]` | `0.0833` `[0.0000, 0.2626]` |

### B. Case-Level 95% $t$-CIs (`n=24` / `n=16` / `n=8`)

| Configuration | Per-Case FP (`n=24`, `mean`, `std`, 95% CI) | Per-Case Recall (`n=16`, `mean`, 95% CI) | Clean-Case Any-FP (`n=8`, `mean`, 95% CI) |
|---|---|---|---|
| `A_qwen_only` | `0.7222` (`0.7399`) `[0.4097, 1.0347]` | `0.4167` `[0.1784, 0.6549]` | `0.9583` `[0.8598, 1.0000]` |
| `B_conventional_collab` | `0.9167` (`0.8239`) `[0.5687, 1.2646]` | `0.5625` `[0.3405, 0.7845]` | `0.9583` `[0.8598, 1.0000]` |
| `C_evidence_v1_1` | `0.2778` (`0.5618`) `[0.0405, 0.5150]` | `0.2708` `[0.0635, 0.4781]` | `0.2083` `[0.0000, 0.5394]` |
| `D_evidence_v2` | `0.0556` (`0.1882`) `[-0.0239, 0.1350]` | `0.3750` `[0.1423, 0.6077]` | `0.0833` `[0.0000, 0.2804]` |

Note: At the case level (`n=24` and `n=8`), `D_evidence_v2` shows complete separation from `A_qwen_only` and `B_conventional_collab` on both per-case FP count (`[-0.0239, 0.1350]` vs. `[0.5687, 1.2646]`) and clean-case FPR (`[0.0000, 0.2804]` vs. `[0.8598, 1.0000]`).

---

## 3. Paired Exact Sign Tests (`n=24` Files)

Because each of the 24 files is evaluated under all four configurations on the same underlying code (and `C`/`D` share the exact raw LLM predictions of `B`), **paired exact two-sided sign tests** on the 24 file-level differences (`wins / losses / ties`) are appropriate and free of normality assumptions:

| Comparison | Wins / Losses / Ties (`n=24`) | Exact Two-Sided $p$-value | Interpretation |
|---|---|---|---|
| `D_vs_B_fp_reduction` | `18 / 0 / 6` | `0.000008` | Highly significant FP reduction (`D` beats `B` on 18 files, 0 regressions) |
| `D_vs_A_fp_reduction` | `16 / 0 / 8` | `0.000031` | Highly significant FP reduction (`D` beats `A` on 16 files, 0 regressions) |
| `D_vs_C_fp_reduction` | `6 / 1 / 17` | `0.125` | Directional FP improvement over `C`, not statistically significant at `n=24` |
| `D_vs_B_tp_loss` | `4 / 0 / 20` | `0.125` | `D` lost TPs relative to `B` on 4 files (`p21_js_01`, `p21_js_02`, `p21_js_05`, `p21_js_08`), not significant at `n=24` but practically important |
| `D_vs_C_tp_gain` | `3 / 1 / 20` | `0.625` | `D` recovered TPs relative to `C` on 3 files (1 loss), not significant at `n=24` |

---

## 4. Trial-to-Trial Consistency

Counting how many of the 24 files produced identical classification outcomes (same TP/FP/FN/TN) across all 3 trials:

| Configuration | Identical Across All 3 Trials (`n=24`) | Consistency Rate |
|---|---|---|
| `A_qwen_only` | `10 / 24` | `41.7%` |
| `B_conventional_collab` | `4 / 24` | `16.7%` |
| `C_evidence_v1_1` | `15 / 24` | `62.5%` |
| `D_evidence_v2` | `18 / 24` | `75.0%` |

Multi-agent debate without verification (`B_conventional_collab`) has the lowest trial-to-trial consistency (`4/24`, `16.7%`) because stochastic agent agreement amplifies variance across runs. Adding deterministic language-aware verification (`D_evidence_v2`) increases consistency to `18/24` (`75.0%`).
