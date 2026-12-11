# Statistical Analysis — Research Phase 1

## 1. Independence Assessment
- **Are the 5 trials independent?** **No at the case level.** All 5 trials (`seeds = 42, 43, 44, 45, 46`) evaluate the **exact same 26 held-out Python files**. Treating `5 × 26 = 130` case-runs as independent observations would constitute **pseudoreplication**.
- **Valid Units of Analysis:**
  1. **Trial-level summary ($n = 5$ paired trials):** Captures LLM sampling variance across seeds (reported with $t_{0.975, df=4} = 2.776$ 95% CIs).
  2. **Case-level paired comparison ($n = 26$ independent cases):** Aggregates each case's mean FP/TP across the 5 trials and applies non-parametric **exact two-sided paired sign tests** across the 26 distinct cases.

## 2. Case-Level Paired Exact Sign Tests ($n = 26$ Independent Cases)

| Comparison | Metric Tested | Non-Tied Cases ($n$) | Wins / Losses / Ties | Exact Two-Sided $p$-value | Interpretation |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **C vs D** (`FP_C - FP_D`) | False Positives per case | 15 | 15 / 0 / 11 | **$p = 0.000061$** | D had strictly fewer FPs on all 15 non-tied cases. |
| **A vs D** (`FP_A - FP_D`) | False Positives per case | 16 | 13 / 3 / 10 | **$p = 0.021271$** | D had fewer FPs on 13 of 16 non-tied cases. |
| **C vs D** (`TP_C - TP_D`) | True Positives per case | 6 | 6 / 0 / 20 | **$p = 0.031250$** | D lost TPs on 6 vulnerable cases due to strict verifier rules. |

## 3. Standard Clean-Case FPR ($n = 10$ Negative Controls, 5 Trials)
- **A (`qwen_only`):** `0.9400` (95% CI: `[0.8720, 1.0000]`)
- **C (`conventional_collab`):** `0.9800` (95% CI: `[0.9245, 1.0000]`)
- **D (`evidence_collab`):** `0.1200` (95% CI: `[0.0645, 0.1755]`)

*Note:* Non-overlapping 95% CIs and the $n=26$ exact paired sign test ($p = 0.000061$) support that `EvidenceVerifier` significantly reduces false positives on this 26-case benchmark, while introducing a statistically detectable recall trade-off ($p = 0.03125$) on 6 cases that must be addressed before publication.
