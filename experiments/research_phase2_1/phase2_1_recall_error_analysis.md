# Phase 2.2 Recall Error Analysis

## 1. Overview

In Phase 2.1, `D_evidence_v2` achieved a mean recall of `0.3750` (FNR `0.6250`) across the 16 vulnerable evaluation files (8 Python, 8 JavaScript) over 3 trials (`48` total vulnerable case-trials). By contrast, `B_conventional_collab` achieved `0.5625` recall (27/48 case-trials), and `C_evidence_v1_1` achieved `0.2708` (13/48).

Auditing all 16 vulnerable cases in `phase2_1_metric_recalculation.json` reveals **12 vulnerable cases** where `D_evidence_v2` missed at least one trial (`missed_count: 12`). Categorizing each failure by root cause separates **model/prompt failures** (where the raw multi-agent baseline `B_conventional_collab` failed to produce a valid finding or emitted the wrong category) from **verifier-induced failures** (where `B` detected the vulnerability, but `D_evidence_v2` rejected or marked it inconclusive/unsupported).

---

## 2. Failure Attribution Summary

| Attribution Category | Count (of 12) | Cases | Key Pattern |
|---|---|---|---|
| **Model Failure** (`B` missed or mislabeled, `D` did not drop `B`'s valid hits) | 8 | `p21_py_01`, `p21_py_02`, `p21_py_05`, `p21_py_06`, `p21_py_07`, `p21_py_08`, `p21_js_04`, `p21_js_06` | Model emitted wrong category (`insecure_config` or `xss`) or missed vulnerability in all/some trials |
| **Pure Verifier Failure** (`B = 3/3`, `D = 0/3`) | 2 | `p21_js_01_dangerous_spawn_shell`, `p21_js_02_path_traversal_real1` | JS AST engine returned `inconclusive` due to missing sink/construct coverage |
| **Mixed Failure** (`B` partial, `D = 0/3`) | 2 | `p21_js_05_insecure_websocket`, `p21_js_08_postgres_sqli` | Model missed some trials AND JS verifier returned `inconclusive` (`p21_js_05`) or `unsupported` (`p21_js_08`) |

---

## 3. Detailed Case-by-Case Breakdown

### A. Pure Verifier Failures (JavaScript AST Gaps)

1. **`p21_js_01_dangerous_spawn_shell`** (`javascript`, `command_injection`, `B=3/3`, `D=0/3`)
   - **Root Cause:** `JavaScriptVerificationEngine` AST sink matching failed to recognize `child_process.spawn(..., { shell: true })` (or equivalent `spawn` options object) as a `command_injection` sink, returning `status=inconclusive`.
   - **Category:** AST / unsupported construct (`options` object property `shell: true` on `spawn`).

2. **`p21_js_02_path_traversal_real1`** (`javascript`, `path_traversal`, `B=3/3`, `D=0/3`)
   - **Root Cause:** `JavaScriptVerificationEngine` returned `status=inconclusive` because no JS AST sink pattern confirmed `path_traversal` for the file's path-construction/file-serving sink.
   - **Category:** Source-to-sink tracking / sink coverage gap for JS `path_traversal`.

### B. Mixed Failures (Model Partial + Verifier Gap)

3. **`p21_js_08_postgres_sqli`** (`javascript`, `sql_injection`, `B=2/3`, `D=0/3`)
   - **Root Cause:** `JavaScriptVerificationEngine.SUPPORTED_CATEGORIES` omitted `sql_injection`, causing the verifier to return `status=unsupported` with reason `"Unsupported JavaScript vulnerability category: 'sql_injection'"`.
   - **Category:** Unsupported category in JS verification engine (high-priority bug).

4. **`p21_js_05_insecure_websocket`** (`javascript`, `insecure_config`, `B=1/3`, `D=0/3`)
   - **Root Cause:** Model only detected the issue in 1 of 3 trials, and on that hit the JS verifier returned `status=inconclusive` on line 2 (missing pattern for insecure `ws://` / WebSocket URI configuration).
   - **Category:** Model recall + JS `insecure_config` pattern gap.

### C. Model Failures (Python & JavaScript)

5. **`p21_py_01_sql_multiline`** (`python`, `sql_injection`, `B=0/3`, `D=0/3`) — Model failed to detect multiline SQL query construction in all 3 trials.
6. **`p21_py_02_django_sqli_extra`** (`python`, `sql_injection`, `B=1/3`, `D=1/3`) — Model only detected Django `.extra()` SQLi in 1 of 3 trials; when detected, `D_evidence_v2` confirmed it.
7. **`p21_py_05_dill_deser`** (`python`, `insecure_deserialization`, `B=2/3`, `D=2/3`) — Model emitted `insecure_config` in the missed trial instead of `insecure_deserialization`.
8. **`p21_py_06_random_module`** (`python`, `cryptographic_weakness`, `B=0/3`, `D=0/3`) — Model emitted `insecure_config` instead of `cryptographic_weakness` across all 3 trials.
9. **`p21_py_07_xml_etree`** (`python`, `xml_vulnerability`, `B=0/3`, `D=0/3`) — Model emitted `xss` instead of `xml_vulnerability` across all 3 trials.
10. **`p21_py_08_urlopen_ssrf`** (`python`, `ssrf`, `B=2/3`, `D=2/3`) — Model missed SSRF in 1 of 3 trials; `D_evidence_v2` confirmed both valid `B` hits.
11. **`p21_js_04_non_literal_regexp`** (`javascript`, `redos`, `B=1/3`, `D=1/3`) — Model emitted `xss` instead of `redos` in 2 of 3 trials; `D_evidence_v2` confirmed the 1 valid `redos` hit.
12. **`p21_js_06_pseudorandom_bytes`** (`javascript`, `cryptographic_weakness`, `B=0/3`, `D=0/3`) — Model emitted `insecure_config` instead of `cryptographic_weakness` across all 3 trials.

---

## 4. Prioritized List of Improvements

1. **P0 — Add `sql_injection` to `JavaScriptVerificationEngine.SUPPORTED_CATEGORIES` & JS SQLi AST rules:**
   Directly resolves `p21_js_08_postgres_sqli` (`status=unsupported`) by matching template-literal / string-concatenated SQL queries passed to `pool.query`, `client.query`, `db.query`, `sequelize.query`, etc.
2. **P0 — Expand JS AST sink rules for `command_injection` and `path_traversal`:**
   - Support `child_process.spawn` / `spawnSync` when `{ shell: true }` is passed in the options object (`p21_js_01_dangerous_spawn_shell`).
   - Support `path.join` / `path.resolve` flowing into `fs.*` or `res.sendFile` / `res.download` (`p21_js_02_path_traversal_real1`).
3. **P1 — Add JS `insecure_config` rules for insecure WebSocket (`ws://`) URIs:**
   Resolves the verifier side of `p21_js_05_insecure_websocket`.
4. **P1 — Tighten prompt category taxonomy & schema guidance for the local LLM:**
   Explicitly distinguish `cryptographic_weakness` (e.g., `random`, `pseudoRandomBytes`), `xml_vulnerability` (`xml.etree`), `redos` (non-literal `RegExp`), and `insecure_deserialization` (`dill`) from generic `insecure_config` or `xss` in the multi-agent prompt so valid detections are not mislabeled at the source.
5. **P2 — Cross-statement / multiline data-flow tracking (source-to-sink):**
   Track tainted variables across multiline assignments and helper expressions in both Python and JavaScript ASTs (e.g., multiline SQL string construction in `p21_py_01_sql_multiline` once detected by the model).
