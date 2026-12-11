# Phase 2 vs. Phase 2.1 Comparison

| Metric | Phase 2 (`v1.1`, 30 ext) | Phase 2.1 (`v1.1`, 24 fresh) | Phase 2.1 (`v2`, 24 fresh) | Delta (`v2` vs `v1.1` on Phase 2.1) |
| :--- | ---: | ---: | ---: | ---: |
| **Precision** | 0.2952 | 0.3990 | **0.8381** | +0.4391 |
| **Recall** | 0.2333 | 0.2708 | **0.3750** | +0.1042 |
| **F1 Score** | 0.2599 | 0.3222 | **0.5088** | +0.1866 |
| **Clean-Case FPR** | 0.4000 | 0.2083 | **0.0833** | -0.1250 |

## Key Findings
- **`VerifierV2` beats all baselines on F1 (`0.5088`):** Outperforms `A_qwen_only` (`0.3339`), `B_conventional_collab` (`0.3833`), and frozen `C_evidence_v1_1` (`0.3222`) on the fresh 24-case external dataset.
- **JavaScript AST + Python severity-aware Bandit worked as designed:** Python clean-case FPR dropped from `0.4167` (`v1.1`) to `0.1667` (`v2`), and JavaScript recall rose from `0.0833` (`v1.1`) to `0.2917` (`v2`) with `0.0000` JS clean-case FPR.
- **Remaining gaps:** JS recall still trails `B_conventional_collab` (`0.2917` vs `0.6667`) due to complex multi-line/callback patterns in `dangerous-spawn-shell.js`, `real-example1.js`, and `node-postgres-sqli.js`.
