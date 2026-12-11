# Verifier v2.2 Design & Regression Report

## 1. Architecture & Isolation

Verifier v2.2 (`coordinator/verifier_v2_2/`) preserves the language-aware routing architecture of `verifier_v2` and `verifier_v2_1` while keeping all Phase 1 through Phase 2.3 code, datasets, manifests, and results strictly immutable.

Exports: `LanguageAwareVerifierV2_2`, `VerifiedFindingV2_2`, `normalize_category_v2_2`, `TAXONOMY_GUIDANCE_V2_2`.

---

## 2. Targeted AST Enhancements (With Safe-Guard Preservation)

1. **ES2020+ Fallback Parser (`js_engine.py`):**
   When `esprima.parseScript` and `esprima.parseModule` fail, `_parse_js_with_fallbacks` normalizes `?.` -> `.`, `??` -> `||`, and non-async `function ` -> `async function ` (using negative lookbehind `(?<!\basync\s)` so existing `async function` declarations are untouched). Line numbers are preserved 1:1.
2. **Knex / ORM `.raw` SQL Injection (`js_engine.py`):**
   Extends `.query` / `.execute` checks to `.raw`. Confirms dynamic template literals, `+`/`+=`, or `.concat(...)` expressions while explicitly recording a `sql_injection` safe-guard on constant-string `.raw('SELECT * FROM foobar')`.
3. **`spawn('git', ...)` Command Injection (`js_engine.py`):**
   Tracks `const_str_vars` (variables initialized to literal strings and never dynamically reassigned). Flags `spawn`/`spawnSync`/`execFile` for `git` (and shell binaries) only when `args[1]` contains non-constant/tainted arguments, while explicitly guarding `spawn('git', ['clone', 'https://...'])` and `const gitUrl = 'https://...'; spawn('git', ['clone', gitUrl])`.
4. **`Object.assign` Prototype Pollution (`js_engine.py`):**
   Tracks `tainted_json_vars` (`JSON.parse` on non-constant input). Confirms `Object.assign(target, ...sources)` when any source is untrusted `JSON.parse` or a tainted parameter/variable, while explicitly guarding `JSON.parse('{"one": 1}')` and preventing evidence-token fallback from overriding an already-matched safe-guard (`if not guard_near and not sink_near and sink_lines:`).
5. **JS Path Traversal (`js_engine.py`):**
   Detects dynamic `path.join` / `path.resolve` / `pth.join` / `pth.resolve` inside nested call/property expressions (not just `VariableDeclarator`), while continuing to exclude `path.basename(...)` and `.startsWith(...)` guards.
6. **Python AST Additions (`python_engine.py`):**
   Added `marshal.load`/`marshal.loads` (`insecure_deserialization`), dynamic `mark_safe` (`xss`), and `os.exec*`/`os.spawn*` (`command_injection`) so AST verification succeeds even without Bandit.

---

## 3. Regression Suite Results (`30/32` Passed, `2` Honest Failures)

Executed via `.\.venv\Scripts\python.exe experiments\research_phase2_4\test_verifier_v2_2_regression.py` with Bandit findings enabled (matching `run_phase2_3.py`). Full output in `regression_test_results.json`:

| Group | Passed / Total | Details |
|---|---|---|
| Phase 2.3 Verifier-Induced JS FNs (`p24_js_03`, `05`, `06`, `07`, `08`) | `5 / 5` | All 5 now `confirmed` at exact AST sink lines. |
| Phase 2.3 Model-Side FNs (tested with GT category) | `7 / 7` | All 7 `confirmed` when given the ground-truth category. |
| Safe-Code Variants (`knex`, `mssql`, `spawn_const`, `obj_assign`) | `4 / 4` | All 4 `rejected` via JS AST safe-guard at lines 26, 71, 47, 14. |
| Prior Successes (Phase 2.3 + Phase 2.1) | `8 / 8` | All 8 `confirmed` with zero regressions. |
| Clean Negative Controls (Phase 2.3) | `6 / 8` | 6 `inconclusive` (`not_confirmed`); **2 failures** (`p24_clean_py_02`, `p24_clean_py_03`). |

### Honest Failure Analysis (`p24_clean_py_02`, `p24_clean_py_03`)
`p23_clean_py_02_eval_ok.py` and `p23_clean_py_03_exec_ok.py` were extracted from Semgrep `# ok:` blocks containing `eval(blah)` and `exec(blah)` (considered safe only under Semgrep's narrower `eval(request...)` rule). Both Bandit (`B307` / `B102`, medium/high severity) and Python AST (`eval(var)` / `exec(var)`) flag dynamic `eval`/`exec` on an unvalidated identifier `blah`. Rather than weakening `eval`/`exec` detection or deleting these tests, both failures are reported honestly as ground-truth/tool-scope ambiguity.
