# Phase 5 Error Root Cause Analysis (Phase 4 Evaluation)

**Frozen Primary Verifier:** `coordinator/verifier_v2_5/` (unmodified)  
**Source Data:** [phase4_raw_results.json](experiments/research_phase4/phase4_raw_results.json), [phase4_dataset_manifest.json](experiments/research_phase4/phase4_dataset_manifest.json)

## 1. Summary of Phase 4 Errors (`C_qwen_v2_5`)

Across `120` cases × `3` trials (`360` case-trial observations), `C_qwen_v2_5` recorded:
- **2 distinct clean-control false-positive cases** (`6` pooled FP observations across 3 trials): `p4_clean_js_15_path_startswith` and `p4_clean_js_24_settimeout_fn`.
- **9 distinct false-negative cases** (`25` pooled FN observations across 3 trials): `2` in `phase4_api_js` (`6` FNs) and `7` in `PyCQA/bandit` (`19` FNs; `p4_py_07_shelve_open` failed in 1 of 3 trials, and the remaining 6 failed in all 3 trials).

## 2. Clean-Control False Positives (2 Cases)

| Case ID | Repo | Ground Truth | `C_qwen_v2_5` Decision (3/3 Trials) | Root Cause Classification |
| --- | --- | --- | --- | --- |
| `p4_clean_js_15_path_startswith` | `phase4_api_js` | Clean (`[]`) | Confirmed `path_traversal` (lines 4, 5, or 7) | **Verifier failure** |
| `p4_clean_js_24_settimeout_fn` | `phase4_worker_js` | Clean (`[]`) | Confirmed `code_injection` (line 2) | **Verifier failure** |

### Case Details

1. **`p4_clean_js_15_path_startswith`** ([p4_clean_js_15_path_startswith.js](experiments/research_phase4/phase4_dataset/p4_clean_js_15_path_startswith.js)):
   - **Code:** `const p = path.resolve(baseDir, rel);` (line 4), `if (!p.startsWith(baseDir)) throw new Error('Forbidden');` (line 5), `return fs.readFileSync(p, 'utf8');` (line 7).
   - **Why it failed:** In [js_engine.py](coordinator/verifier_v2_5/js_engine.py#L432-L449), `path.resolve` (line 4) and `fs.readFileSync` (line 7) register `path_traversal` AST sinks, while `.startsWith(baseDir)` (line 5) registers a `path_traversal` guard only at line 5. When the LLM cites line 4 or line 7, the sink hit is recorded without a matching guard on that exact line; even when line 5 is cited, the adjacent sink within the line-proximity window overrides the guard (`guard_hit: False`).
   - **Note on dataset label:** Technically, `p.startsWith(baseDir)` without a trailing `path.sep` permits sibling-prefix bypasses (e.g., `/srv/app-secret` vs. `/srv/app`), though the dataset labels it as a clean control representing standard prefix validation.

2. **`p4_clean_js_24_settimeout_fn`** ([p4_clean_js_24_settimeout_fn.js](experiments/research_phase4/phase4_dataset/p4_clean_js_24_settimeout_fn.js)):
   - **Code:** `return setTimeout(() => cb(), 100);` (line 2).
   - **Why it failed:** [js_engine.py](coordinator/verifier_v2_5/js_engine.py#L423-L425) flags `settimeout` / `setinterval` whenever `args and not _is_literal(args[0])`. An `ArrowFunctionExpression` (`() => cb()`) is not a `Literal`, so the verifier treats a safe callback function identically to a dynamically constructed code string.

## 3. False Negatives (9 Cases)

| Case ID | Repo | GT Category (CWE) | Trials Missed (C) | `A_qwen_only` TP/3 | Root Cause Classification |
| --- | --- | --- | --- | ---: | --- |
| `p4_js_06_nested_sqli` | `phase4_api_js` | `sql_injection` (`CWE-89`) | 3 / 3 | 3 / 3 | **Verifier failure** (unsupported inter-procedural call) |
| `p4_js_13_new_function` | `phase4_api_js` | `code_injection` (`CWE-95`) | 3 / 3 | 3 / 3 | **Verifier failure** (unsupported `NewExpression`) |
| `p4_py_06_pytorch_load` | `PyCQA/bandit` | `insecure_deserialization` (`CWE-502`) | 3 / 3 | 3 / 3 | **Verifier failure** (missing `B614` / `torch.load`) |
| `p4_py_09_telnetlib` | `PyCQA/bandit` | `insecure_config` (`CWE-319`) | 3 / 3 | 2 / 3 | **Verifier failure** (missing `B312` / `telnetlib.Telnet`) |
| `p4_py_10_unverified_ctx` | `PyCQA/bandit` | `insecure_config` (`CWE-295`) | 3 / 3 | 3 / 3 | **Verifier failure** (missing `B323` / `ssl._create_unverified_context`) |
| `p4_py_01_os_spawn` | `PyCQA/bandit` | `command_injection` (`CWE-78`) | 3 / 3 | 0 / 3 | **Model failure** (0 findings emitted) |
| `p4_py_04_popen_wrap` | `PyCQA/bandit` | `command_injection` (`CWE-78`) | 3 / 3 | 0 / 3 | **Model failure** + legacy Python 2 APIs |
| `p4_py_07_shelve_open` | `PyCQA/bandit` | `insecure_deserialization` (`CWE-502`) | 1 / 3 (Trial 3) | 1 / 3 | **Mixed cause** (model omission + `os.path.join` FP) |
| `p4_py_08_ssl_ver` | `PyCQA/bandit` | `insecure_config` (`CWE-326`) | 3 / 3 | 0 / 3 | **Model failure** (0 findings emitted) |

### Detailed Case Breakdown

- **`p4_js_06_nested_sqli`**: Qwen identified `sql_injection` in all 3 trials (`makeQuery(dept)` template literal passed to `pool.execute(makeQuery(req.query.dept))`). `js_engine.py` line 377 only checks `_is_dynamic_sql_expr(arg0, ...)` directly on the argument to `.execute(...)` and does not trace tainted return values across nested helper functions, dropping the finding as `inconclusive`.
- **`p4_js_13_new_function`**: Qwen identified `code_injection` on `new Function('item', req.body.expr)` in all 3 trials. `js_engine.py` inspects `CallExpression` nodes for `eval` / `function` (line 423) but does not inspect `NewExpression` nodes, so `new Function(...)` never registers an AST sink.
- **`p4_py_06_pytorch_load`**: Qwen identified `insecure_deserialization` on `torch.load(...)` in all 3 trials. `_BANDIT_RULE_TO_CAT["insecure_deserialization"]` in [python_engine.py](coordinator/verifier_v2_5/python_engine.py#L25) includes `{B301, B302, B506, B615}` but omits `B614` (`torch.load`), and no Python AST sink handles `torch.load`.
- **`p4_py_09_telnetlib`**: Qwen flagged `telnetlib.Telnet(host)` in all 3 trials (as `insecure_config` or `command_injection`). `B401` (import `telnetlib`) is intentionally classified as informational in `python_engine.py` line 15, and `B312` / `telnetlib.Telnet` call-site verification is not mapped under `insecure_config`.
- **`p4_py_10_unverified_ctx`**: Qwen flagged `ssl._create_unverified_context()` as `insecure_config` in all 3 trials, but `B323` is omitted from `_BANDIT_RULE_TO_CAT["insecure_config"]` (line 26) and from Python AST sinks.
- **`p4_py_01_os_spawn`, `p4_py_04_popen_wrap`, `p4_py_08_ssl_ver`**: Qwen3.5-4B emitted zero candidate findings in both `A_qwen_only` and `C_qwen_v2_5` across all 3 trials. Because the verifier only filters/corroborates LLM-proposed findings, model recall omissions on legacy APIs (`os.spawn*`, Python 2 `commands`/`popen2`, `PROTOCOL_SSLv2`/`SSLv3`/`TLSv1`) cannot be recovered by verification alone.
- **`p4_py_07_shelve_open`**: In Trials 1 and 2, Qwen proposed `insecure_deserialization` and `verifier_v2_5` confirmed it via Bandit (`B301`). In Trial 3, Qwen omitted `insecure_deserialization` and instead proposed `path_traversal` on `os.path.join(d, 'shelf')` (with `d` from `tempfile.TemporaryDirectory()`), which the Python AST `os.path.join` sink confirmed (`FP=1, FN=1`).

## 4. Error Distribution by Root Cause (Phase 4 `C_qwen_v2_5`)

- **Verifier failures:** `2/2` clean-control FPs (`6/6` pooled FP observations) and `5/9` FN cases (`15/25` pooled FN observations).
- **Model failures:** `3/9` FN cases (`9/25` pooled FN observations).
- **Mixed (model + verifier):** `1/9` FN cases (`1/25` pooled FN observations, `p4_py_07_shelve_open` Trial 3).
