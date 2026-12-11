# Future Verifier Improvements (Post-Phase 5 Roadmap)

**Important:** In accordance with Phase 5 scientific freeze rules, `coordinator/verifier_v2_5/` was **not** modified during Phase 5. The improvements below are proposed for a future `verifier_v2_6` / `v3.0` release based on the Phase 4 error analysis in [phase5_error_root_cause_analysis.md](experiments/research_phase5/phase5_error_root_cause_analysis.md).

## 1. Eliminate Observed Clean-Control False Positives

1. **Function-Scoped Guard Dominance for Path Traversal (`js_engine.py`):**
   - Currently, `path.resolve` / `fs.readFileSync` sinks override `.startsWith(...)` guards when the LLM cites the resolve/read line rather than the guard line.
   - **Fix:** Track guarded path variables per function scope (e.g., `p` validated by `p.startsWith(baseDir)` before `fs.readFileSync(p)`) and suppress `path_traversal` sinks on the guarded variable within the same function, while optionally distinguishing strict `baseDir + path.sep` checks from bare `.startsWith(baseDir)`.
2. **Callback-Type Check for `setTimeout` / `setInterval` (`js_engine.py`):**
   - Currently, `clow in {"settimeout", "setinterval"} and args and not _is_literal(args[0])` flags `ArrowFunctionExpression` and `FunctionExpression` callbacks.
   - **Fix:** Only treat `setTimeout` / `setInterval` as a `code_injection` sink when `args[0]` is a string-typed dynamic expression (non-literal `TemplateLiteral`, `BinaryExpression`, `Identifier` holding dynamic string, or `CallExpression`), explicitly excluding `ArrowFunctionExpression` and `FunctionExpression`.

## 2. Recover Verifier-Dropped True Positives

3. **Support `NewExpression` for `new Function(...)` (`js_engine.py`):**
   - Extend the JS AST visitor to inspect `NewExpression` nodes where `callee.name == "Function"` and `args` contains a non-literal expression (`p4_js_13_new_function`).
4. **Intra-Procedural / Helper Return Taint Propagation (`js_engine.py`):**
   - Track local helper functions whose return expression embeds a dynamic template literal or concatenation of parameters (e.g., `makeQuery(dept)` in `p4_js_06_nested_sqli`) and propagate taint when passed into `.query` / `.execute` / `.raw`.
5. **Expand Python Bandit Rule Mapping & AST Sinks (`python_engine.py`):**
   - Add `B614` (`torch.load` without `weights_only=True`) under `insecure_deserialization`, preserving safe-guard recognition for `weights_only=True` (`p4_py_06_pytorch_load`).
   - Add `B312` (`telnetlib.Telnet`) and `B323` (`ssl._create_unverified_context`) under `insecure_config` (`p4_py_09_telnetlib`, `p4_py_10_unverified_ctx`).
   - Exclude `tempfile.TemporaryDirectory()`-rooted `os.path.join` calls from triggering `path_traversal` (`p4_py_07_shelve_open`).

## 3. Address Model-Side Recall Gaps (Architecture-Level)

- Cases where Qwen3.5-4B emitted zero findings (`p4_py_01_os_spawn`, `p4_py_04_popen_wrap`, `p4_py_08_ssl_ver`) cannot be recovered by post-hoc LLM verification alone.
- **Fix:** Pair the LLM+verifier pipeline with deterministic SAST pre-seeding (running Bandit/Semgrep rules as candidate generators for legacy/deprecated APIs alongside LLM proposals, rather than only as post-hoc corroborators).
