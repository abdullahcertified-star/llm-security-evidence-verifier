# Phase 2.6 False Negative Analysis (All 8 Phase 2.5 FNs)

## 1. Overview

Across the 10 vulnerable files in Phase 2.5 (`V2_3_bandit_guarded`), 8 cases resulted in false negatives:
- **6 Verifier-Dropped Cases** (`B` / raw model detected them in 2–3 trials, `V2_3` returned `inconclusive` or `rejected`)
- **2 Model Recall Failures** (`0/3` raw model detections)

---

## 2. Case-by-Case Investigation

| Case ID | Ground Truth | Model Pred (T1/T2/T3) | Model Evidence Sample | Verifier Decision & Reason | Missing Source-to-Sink / Root Cause | Classification | Proposed Correction |
|---|---|---|---|---|---|---|---|
| `p25_js_01_unsafe_dyn_method` | `code_injection` | `code_injection` (3/3) | `window[message.name](message.payload);` | `inconclusive` (lines 1–30: no JS AST sink confirmed `code_injection`) | Computed member call `obj[non_literal_key](...)` was not a `code_injection` sink in `js_engine.py` | **Missing sink coverage** | Add computed member call sink in `verifier_v2_4/js_engine.py` while guarding literal keys, `.hasOwnProperty(...)`, and `Object.keys(...)`. |
| `p25_js_02_unsafe_fmt` | `code_injection` (CWE-134) | `command_injection` (T1, T2), `[]` (T3) | `console.log(logs, ip);` / `util.format(logs, ip);` | `inconclusive` (lines 4–26: no JS AST sink confirmed `command_injection`) | Model mapped format-string injection to `command_injection`, AND `js_engine.py` lacked multi-arg dynamic format-string sink | **Prompt/category mapping failure + Missing sink coverage** | Map `format_string_injection` -> `code_injection` in `TAXONOMY_GUIDANCE_V2_4`; add multi-arg dynamic `console.*`/`util.format` sink with constant/1-arg guards. |
| `p25_js_03_incomplete_sanit` | `xss` | `xss` (3/3) | `escapeHtml` removes `<` and `>` via `.replace("<", "")` | `inconclusive` (lines 4–19: no JS AST sink confirmed `xss`) | Non-global string `.replace('<', '')` / `.replace('>', '')` was not in `js_engine.py` | **Missing sink coverage** | Detect non-global `.replace(lit, ...)` on `< > ' " &` as `xss` sink while guarding `/g` regexes and non-HTML tokens. |
| `p25_js_04_buffer_noassert` | `insecure_config` | `[]` (0/3) | None | No candidate findings | Qwen3.5-4B failed to detect `Buffer(..., true)` `noAssert` | **Model recall failure** | No verifier hack; documented honestly as model recall limit. |
| `p25_js_05_no_csrf_order` | `insecure_config` | `insecure_config` (3/3) | `express.csrf() called after/before express.methodOverride()` | `inconclusive` (lines 1–8: no JS AST sink confirmed `insecure_config`) | Intra-function call-order relationship (`csrf` before `methodOverride`) was not tracked | **Missing sink coverage (call-order)** | Track per-function `express.csrf` vs `express.methodOverride` line order (`csrf < methodOverride` -> sink; `methodOverride < csrf` -> guard). |
| `p25_py_01_ciphers` | `cryptographic_weakness` | `[]` (0/3) | None | No candidate findings | Qwen3.5-4B failed to emit findings for `Crypto.Cipher.Blowfish` / `ARC2` | **Model recall failure** | No verifier change needed (`Bandit B304` already corroborates when detected). |
| `p25_py_04_mktemp` | `path_traversal` (CWE-377) | `path_traversal` (T1), `insecure_config` (T1–T3) | `mktemp(foo)`, `tempfile.mktemp('foo')` | `inconclusive` / `rejected` (out-of-bounds line 11–14) | Bandit `B306` was omitted from `_BANDIT_RULE_TO_CAT`, and `mktemp` aliases were not in Python AST | **Missing sink coverage + Missing Bandit rule mapping** | Add `B306` to `_BANDIT_RULE_TO_CAT["path_traversal"]` and track `tempfile.mktemp` aliases in `python_engine.py` (guard `NamedTemporaryFile`). |
| `p25_py_05_no_host_key` | `insecure_config` (CWE-295) | `insecure_config` (3/3) | `ssh_client.set_missing_host_key_policy(client.AutoAddPolicy)` | `inconclusive` (lines 4–13: no Python AST or Bandit rule confirmed) | Bandit `B507` (`high`) was omitted from `_BANDIT_RULE_TO_CAT["insecure_config"]`, and `set_missing_host_key_policy` was not in Python AST | **Missing sink coverage + Missing Bandit rule mapping** | Add `B507` to `_BANDIT_RULE_TO_CAT["insecure_config"]` and AST check for `AutoAddPolicy`/`WarningPolicy` (guard `RejectPolicy`). |
