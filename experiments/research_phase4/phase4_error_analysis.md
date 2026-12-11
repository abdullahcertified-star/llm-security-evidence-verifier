# Phase 4 Error Analysis & Robustness Findings (`C_qwen_v2_5`)

## 1. Clean-Case False Positives (`2 / 48` Clean Controls, `4.17%`)

| Case ID | Language | Repo | Root Cause & Future Proposal |
|---|---|---|---|
| `p4_clean_js_15_path_startswith` | `javascript` | `phase4_api_js` | **Guard-near proximity override:** `path.resolve` (line 4) and `fs.readFileSync` (line 6) are `±1` line from `if (!p.startsWith(baseDir))` (line 5), so `not any(abs(sl - line) <= 1)` negated the `.startsWith` safe-guard. *Future v2.6 proposal:* allow `.startsWith` path-containment guards to override adjacent `path.resolve`/`readFileSync` sinks within the same function. |
| `p4_clean_js_24_settimeout_fn` | `javascript` | `phase4_worker_js` | **Function callback misclassified as string arg:** `setTimeout(() => cb(), 100)` passed an `ArrowFunctionExpression`, which failed `_is_literal(args[0])`. *Future v2.6 proposal:* treat `ArrowFunctionExpression` / `FunctionExpression` / `Identifier` callbacks in `setTimeout`/`setInterval` as safe unless a string/template/concatenation is passed. |

*(Note: Both `p4_clean_py_17_eval_const` and `p4_clean_py_18_exec_const`, which triggered Bandit `B307`/`B102`, were correctly **rejected** by `v2.5`'s AST safe-guard precedence!)*

---

## 2. Vulnerable-File Extra-Category FP (`1` Case)
- `p4_py_07_shelve_open` (T3): `B` emitted `['idor', 'path_traversal']` in T3 and `v2.5` confirmed `path_traversal` because `shelve.open(...)` matched `.open` / file path.

---

## 3. False Negatives (`9 / 72` Vulnerable Cases)

| Case ID | Language | Repo | Ground Truth | `B` Hits | `C` Hits | Classification & Root Cause |
|---|---|---|---|---|---|---|
| `p4_js_06_nested_sqli` | `javascript` | `phase4_api_js` | `sql_injection` | `3/3` | `0/3` | **Verifier limitation (nested call return):** `pool.execute(makeQuery(req.query.dept))` passes a `CallExpression`, not a tracked `tainted_sql_vars` identifier. |
| `p4_js_13_new_function` | `javascript` | `phase4_api_js` | `code_injection` | `3/3` | `0/3` | **Verifier limitation (`new Function` body arg):** `new Function('item', req.body.expr)` has literal `'item'` as `args[0]` and tainted body as `args[1]`, whereas `v2.5` only checked `args[0]`. |
| `p4_py_06_pytorch_load` | `python` | `PyCQA/bandit` | `insecure_deserialization` | `3/3` | `0/3` | **Missing Bandit rule mapping:** `B614` (`pytorch_load`) omitted from `_BANDIT_RULE_TO_CAT["insecure_deserialization"]`. |
| `p4_py_09_telnetlib` | `python` | `PyCQA/bandit` | `insecure_config` | `2/3` | `0/3` | **Missing Bandit rule mapping:** `B312` (`telnetlib`) omitted from `_BANDIT_RULE_TO_CAT["insecure_config"]`. |
| `p4_py_10_unverified_ctx` | `python` | `PyCQA/bandit` | `insecure_config` | `3/3` | `0/3` | **Missing Bandit rule mapping:** `B323` (`unverified_context`) omitted from `_BANDIT_RULE_TO_CAT["insecure_config"]`. |
| `p4_py_01_os_spawn` | `python` | `PyCQA/bandit` | `command_injection` | `0/3` | `0/3` | **Model failure:** Qwen missed `os.spawn*` in all 3 trials. |
| `p4_py_04_popen_wrap` | `python` | `PyCQA/bandit` | `command_injection` | `0/3` | `0/3` | **Model failure:** Qwen missed `popen2`/`platform.popen` in all 3 trials. |
| `p4_py_08_ssl_ver` | `python` | `PyCQA/bandit` | `insecure_config` | `0/3` | `0/3` | **Model failure:** Qwen missed deprecated SSL protocol constants in all 3 trials. |
| `p4_py_07_shelve_open` | `python` | `PyCQA/bandit` | `insecure_deserialization` | `2/3` | `2/3` | **Model variance:** Qwen emitted `['idor', 'path_traversal']` instead of `insecure_deserialization` in T3. |
