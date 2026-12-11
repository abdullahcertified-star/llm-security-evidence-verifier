# Verifier v2.4 Design & Regression Report

## 1. Architecture & Isolation

Verifier v2.4 (`coordinator/verifier_v2_4/`) extends `verifier_v2_3/` without modifying any Phase 1–2.5 code, manifests, or results.
Exports: `LanguageAwareVerifierV2_4`, `VerifiedFindingV2_4`, `normalize_category_v2_4`, `TAXONOMY_GUIDANCE_V2_4`.

---

## 2. Key Improvements in Verifier v2.4

1. **Per-Scope JavaScript Variable Tracking (`js_engine.py`):**
   `_analyze_unit` resets unit-scoped variable sets (`const_str_vars`, `dynamic_fmt_vars`, `tainted_sql_vars`, `tainted_json_vars`, `dyn_method_vars`, `has_own_prop_objs`, `object_keys_params`) for each top-level function/statement, preventing same-named locals in safe functions (e.g., `const logs = ...`) from polluting or masking vulnerable functions.
2. **JavaScript Recall Recovery Rules (With Safe-Code Guards):**
   - **Dynamic Method Invocation (`code_injection`):** Flags computed `obj[non_literal_key](...)` and assigned `dyn_method_vars(...)`, while guarding literal keys (`api["foo"]`, `actions[1]`), `.hasOwnProperty(...)` checks, and `Object.keys(...).forEach(...)` iterators.
   - **Format-String Injection (`code_injection`):** Flags multi-arg `console.log`/`warn`/`error`/`util.format` with dynamic format strings, while guarding 1-arg calls and constant format strings.
   - **Incomplete XSS Sanitization (`xss`):** Flags non-global `.replace(lit, ...)` on `< > ' " &`, while guarding global `/g` regexes and non-HTML tokens.
   - **Express CSRF Middleware Order (`insecure_config`):** Tracks intra-function call order (`csrf < methodOverride` -> sink; `methodOverride < csrf` -> guard).
3. **Python Bandit & AST Additions (`python_engine.py`):**
   - Added `B306` (`mktemp`) to `path_traversal` and `B507` (Paramiko host key policy) to `insecure_config`.
   - Added AST tracking for `tempfile.mktemp` aliases (guarding `NamedTemporaryFile`) and `set_missing_host_key_policy(AutoAddPolicy/WarningPolicy)` (guarding `RejectPolicy`).
4. **Ablation Switches:** Added `enable_source_to_sink` and `enable_evidence_fallback` flags on `LanguageAwareVerifierV2_4` for controlled ablations.

---

## 3. Regression Suite Results (`33/33` Passed)

Executed via `.\.venv\Scripts\python.exe experiments\research_phase2_6\test_verifier_v2_4_regression.py` (`regression_test_results.json`):
- **6/6** Phase 2.5 verifier-dropped FNs (`p25_js_01`, `02`, `03`, `05`, `p25_py_04`, `05`): `confirmed`.
- **2/2** Phase 2.5 model misses (`p25_py_01_ciphers` `confirmed` via Bandit; `p25_js_04_buffer_noassert` `rejected` honestly as unsupported pattern).
- **8/8** Safe variants of newly supported patterns (`hasOwnProperty`, literal key, `Object.keys`, constant format, 1-arg `console.log`, non-HTML `.replace`, `/g` `.replace`, `methodOverride` before `csrf`): `rejected` via safe-guard.
- **7/7** Prior Phase 2.3/2.4/2.5 regression cases (`p23_js_03..08`, `eval_const`, `eval_dynamic`): passed.
- **4/4** Prior successes (`p25_py_02`, `p25_py_03`, `p21_js_01`, `p21_js_08`): `confirmed`.
- **6/6** Phase 2.5 clean negative controls: `rejected`/`inconclusive` (0 FPs).
