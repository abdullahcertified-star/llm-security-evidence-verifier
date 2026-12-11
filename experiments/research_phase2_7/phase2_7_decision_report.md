# Phase 2.7 Decision Report

## 1. Decision Gate Summary

| Criterion | Status | Evidence |
|---|---|---|
| Regression suite (`v2.4`) | **PASS** | `33/33` passed (`test_verifier_v2_4_regression.py`). |
| Pre-flight & audit reconciliation | **PASS** | `16` SHA-256 hashes verified, `0` overlap, `0` audit discrepancies. |
| Recall improvement over `v2.3` | **PASS** | Overall recall `0.5000 -> 0.6000`; JS recall `0.6000 -> 0.8000`; F1 `0.6667 -> 0.7500` (beating raw `B` F1 `0.6429–0.6667`). |
| Controlled false-positive rate | **PASS** | `1.0000` precision and `0.0000` clean-case FPR (`0/6` vs. `6/6` for raw `B` and `1/6` for `Bandit-only`). |
| Reproducibility | **PASS** | `16/16` (`100%`) trial-to-trial consistency across all 3 seeds. |

---

## 2. Decision: **CONDITIONAL ADVANCE (Proceed to Larger Evaluation After Minor Bugfix)**

`V2_4_full` demonstrates that evidence-grounded verification can achieve **higher F1 (`0.7500`) than conventional multi-agent collaboration (`0.6429–0.6667`)** while eliminating clean-case false positives (`0.0000` vs. `1.0000`).

However, because `n=16` is small (wide case-level recall CI `[0.2306, 0.9694]`) and 3 concrete verifier drops remain (`clow == "replace"` on chained JS `.replace()`, Bandit `B321` for `ftplib`, and Bandit `B612` for `logging.config.listen`), **do not claim broad generalization yet**. Next step: patch those 3 exact gaps in a `v2.4.1` / `v2.5` release and evaluate on a larger (`n >= 40`) multi-repository Phase 3 benchmark.
