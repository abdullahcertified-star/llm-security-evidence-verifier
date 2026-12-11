# Phase 1 vs. Phase 1.1 Comparison

| Metric (Config D: Evidence-Based) | Phase 1 (`EvidenceVerifier`) | Phase 1.1 (`EvidenceVerifierV1_1`) | Delta |
| :--- | ---: | ---: | ---: |
| **Precision** | 0.6006 | **0.6607** | +0.0601 |
| **Recall** | 0.5500 | **0.6125** | +0.0625 |
| **F1 Score** | 0.5732 | **0.6350** | +0.0618 |
| **Clean-Case FPR (`n=10`)** | 0.1200 | **0.0400** | -0.0800 |
| **FNR** | 0.4500 | **0.3875** | -0.0625 |
| **Verifier-Induced FNs (5 trials)** | 14 | **9** | -5 |
| **Avg Latency / Case (s)** | 41.35 | 41.07 | -0.28 |
| **Tokens / Trial** | 37090.6 | 37090.6 | 0.0 |

## Key Takeaways
- **`eval_06_xss_profile_bio` completely resolved:** Dropped from `5/5` verifier-induced FNs in Phase 1 to **`0/5`** in Phase 1.1.
- **Precision, Recall, and F1 all improved simultaneously** (`F1: 0.5732 -> 0.6350`) while **clean-case FPR dropped even further** (`12.0% -> 4.0%`).
- **Remaining 9 verifier-induced FNs:** Occurred when the model reported an out-of-window non-zero line (`eval_02` 3/5, `eval_03` 3/5, `eval_01`/`eval_04`/`eval_05` 1/5 each) because `_locate_best_line` only fell back when `reported_line == 0`.
