# Phase 2.8 Validation Report (`23/23` Regression Tests Passed)

Executed via `.\.venv\Scripts\python.exe experiments\research_phase2_8\test_verifier_v2_5_regression.py` (`regression_test_results.json`):

| Group | Passed / Total | Outcome Summary |
|---|---|---|
| Phase 2.7 False Negatives (`p26_js_04`, `p26_py_01`, `p26_py_05`, `p26_py_03`) | `4 / 4` | All 4 `confirmed` when given GT category (`p26_py_03` corroborated by Bandit `B615`). |
| Safe Equivalents (`FTP_TLS`, `import ftplib` only, chained `/g` `.replace()`, `dictConfig`) | `4 / 4` | `FTP_TLS` and chained `/g` `.replace()` `rejected` via AST guard; import-only and `dictConfig` `inconclusive` (`0` FPs). |
| Prior Phase 2.3–2.7 Regression & Success Cases | `9 / 9` | All 9 `confirmed`. |
| Phase 2.6 Clean Negative Controls | `6 / 6` | All 6 `rejected` via safe-guard (`0` FPs). |
| **Total** | **`23 / 23`** | **100% pass rate, 0 false positives.** |
