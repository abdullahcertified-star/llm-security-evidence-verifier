# Phase 2.5 Preparation Report — Bandit Corroboration Review & Clean Dataset Freeze

## 1. Investigation of the Two Phase 2.4 Regression Failures

| Case ID | Bandit Rule & Line | Why Labeled Clean | Exploitable? | Source-to-Sink Evidence | Bandit Alone Caused Confirmation? | Ground-Truth Label Defensible? |
|---|---|---|---|---|---|---|
| `p24_clean_py_02` (`p23_clean_py_02_eval_ok.py`) | `B307` (`medium`) on lines 1, 3, 5, 7, 9, 11, 13, 15 | Extracted from Semgrep `eval-detected.py` `# ok:` blocks | Original had `blah = "import requests; ..."`; extracted file dropped `blah = ...`, leaving `eval(blah)` unbound | Line 1 (`eval("x = 1; ...")`) is constant; line 5 (`eval(blah)`) is an unbound variable | On line 5, both AST (`eval(var)`) and Bandit `B307` fired; on line 1 (`eval("...")`), Bandit `B307` alone fires because Bandit flags all `eval()` calls | **No.** Stripping `blah = "..."` created an ungrounded `eval(blah)` call; unsuitable as a clean control. |
| `p24_clean_py_03` (`p23_clean_py_03_exec_ok.py`) | `B102` (`medium`) on lines 1, 3, 5 | Extracted from Semgrep `exec-detected.py` `# ok:` blocks | Original had `blah = "import requests; ..."`; extracted file dropped `blah = ...`, leaving `exec(blah)` unbound | Line 1 (`exec("x = 1; ...")`) is constant; line 3 (`exec(blah)`) is an unbound variable | On line 3, both AST (`exec(var)`) and Bandit `B102` fired; on line 1 (`exec("...")`), Bandit `B102` alone fires because Bandit flags all `exec()` calls | **No.** Stripping `blah = "..."` created an ungrounded `exec(blah)` call; unsuitable as a clean control. |

---

## 2. Bandit Corroboration Review & Verifier v2.3 (`coordinator/verifier_v2_3/`)

In `verifier_v2_2/python_engine.py`, `if guard_near and not bandit_near:` allowed Bandit `B307`/`B102` (which fire at `medium` severity even on constant strings like `eval("1+2")`) to override AST safe-guards.

In `verifier_v2_3/python_engine.py` (without modifying frozen `verifier_v2_2/`):
- **Constant-string tracking (`const_str_vars`):** `eval(const_str)` and `exec(const_str)` (plus `ast.literal_eval(...)`) are recorded as AST safe-guards for `code_injection`.
- **Guard-aware Bandit corroboration:** `if guard_near:` rejects the finding even when Bandit `B102`/`B307` fires on the same constant-string line. Bandit `B102`/`B307` are **not** disabled or suppressed — they continue to corroborate dynamic `eval(user_input)` / `exec(f"...")` sinks whenever `guard_near` is `False`.

---

## 3. Phase 2.5 Regression Results (`14/14` Passed)

Executed via `.\.venv\Scripts\python.exe experiments\research_phase2_5\test_verifier_v2_3_regression.py` (`regression_test_results.json`):
- **5/5** `B307`/`B102` safe equivalents (`eval(blah)` with constant `blah`, `eval("3+4")`, `exec(stmt)` with constant `stmt`, `exec("y=2")`, `ast.literal_eval(u)`): `rejected` via AST safe-guard.
- **2/2** `B307`/`B102` dynamic vulnerable equivalents (`eval(user_input)`, `exec(f"x={user_input}")`): `confirmed` via Bandit + AST.
- **2/2** Phase 2.3 line-1 constant checks (`p23_clean_py_02` line 1, `p23_clean_py_03` line 1): `rejected` via AST safe-guard.
- **5/5** Phase 2.3 JS verifier fixes (`path_traversal`, `knex.raw`, `mssql`, `spawn('git', ...)`, `Object.assign`): `confirmed`.

---

## 4. Disjoint Independently Reviewed Dataset & Decision Gate

- **Frozen Manifest:** `experiments/research_phase2_5/dataset_manifest.json` (`16` cases: `8` Python, `8` JavaScript; `10` vulnerable from unused `PyCQA/bandit` & `semgrep/semgrep-rules`, `6` independently reviewed clean negative controls).
- **Zero-Overlap & Clean-Control Checks:** `0` filename/SHA-256 overlap with Phases 1–2.3; all `6` clean controls pass `ast.parse`/`esprima` and produce **`0` Bandit findings**.
- **Prepared Ablation Runner:** `run_phase2_5_ablation.py` implements `V2_1_baseline`, `V2_2_full`, `V2_2_no_es2020_fallback`, `V2_2_no_const_guard`, `V2_2_ast_only_no_bandit`, and `V2_3_bandit_guarded`.
- **Decision Gate:** **PASS (Ready for Evaluation)** — all clean controls are unambiguous, syntactically valid, and Bandit-clean; no held-out evaluation has been run yet.
