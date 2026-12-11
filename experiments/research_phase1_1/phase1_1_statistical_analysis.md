# Statistical Analysis — Research Phase 1.1

## 1. Unit of Analysis
All 5 trials (`seeds = 42..46`) evaluate the **same 26 frozen `eval` files**. Case-level inference uses **$n = 26$ independent cases** (averaging each case across the 5 trials) rather than `5 × 26 = 130`.

## 2. Case-Level Paired Exact Sign Tests ($n = 26$)

| Comparison | Metric | Non-Tied ($n$) | Wins / Losses / Ties | Exact Two-Sided $p$-value | Significant ($\alpha=0.05$)? |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **`D11` vs `C`** | FP reduction (`FP_C - FP_D11`) | 15 | 15 / 0 / 11 | **$p = 0.000061$** | **Yes** |
| **`D11` vs `A`** | FP reduction (`FP_A - FP_D11`) | 17 | 14 / 3 / 9 | **$p = 0.012726$** | **Yes** |
| **`D11` vs `C`** | TP loss (`TP_C - TP_D11`) | 5 | 5 / 0 / 21 | $p = 0.062500$ | No (borderline) |
| **`D11` vs `D1`** | FP improvement (`FP_D1 - FP_D11`) | 1 | 1 / 0 / 25 | $p = 1.000000$ | No |
| **`D11` vs `D1`** | TP improvement (`TP_D11 - TP_D1`) | 1 | 1 / 0 / 25 | $p = 1.000000$ | No |

## 3. Clean-Case FPR (`n = 10` Negative Controls, 5 Trials)
- `A_qwen_only`: `0.9400` (`[0.8720, 1.0000]`)
- `C_conventional_collab`: `0.9800` (`[0.9245, 1.0000]`)
- `D_evidence_collab_v1_1`: **`0.0400`** (`[0.0000, 0.1080]`; `2/50` clean-case evaluations had ≥1 FP)
