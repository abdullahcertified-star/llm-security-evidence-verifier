# Phase 3 Error Analysis (`D_evidence_v2_5`)

## 1. Clean-Case False Positives (`0 / 16` Cases)
`D_evidence_v2_5` (and `C_evidence_v2_4`) produced **`0` false positives on all `16` clean negative controls across all `3` trials** (`0.0000` clean-case FPR), compared with `0.8958` for `A_qwen_only` and `0.9375` for `B_conventional_collab`.

---

## 2. Vulnerable-File Extra-Category False Positives (`2` Cases)

| Case ID | Language | Ground Truth | `D_evidence_v2_5` Extra Preds | Classification & Root Cause |
|---|---|---|---|---|
| `p3_py_01_os_chmod` | `python` | `["insecure_config"]` | `["path_traversal"]` (T1, T2) | **Dataset/AST multi-label mismatch:** `bandit/examples/os-chmod.py` contains `/tmp` or `open()` paths alongside `os.chmod(..., 0o777)`, which triggered `path_traversal` (`B108`/AST) while GT only listed `insecure_config`. |
| `p3_py_11_requests_ssrf` | `python` | `["ssrf"]` | `["insecure_config"]` (T1, T2, T3) | **Secondary real vulnerability / GT single-label:** `requests.get(callback_url, timeout=5, verify=False)` genuinely disables TLS verification (`verify=False`), which `v2.5` correctly flagged as `insecure_config`, but single-label GT only listed `ssrf`. |

---

## 3. False Negatives (`3 / 24` Vulnerable Cases)

| Case ID | Language | Ground Truth | Raw `B` Hits (`out of 3`) | `C_v2_4` / `D_v2_5` Hits | Classification & Root Cause |
|---|---|---|---|---|---|
| `p3_py_01_os_chmod` | `python` | `insecure_config` | `2 / 3` | `0 / 3` (`inconclusive`) | **Verifier failure (missing Bandit `B103` / AST `os.chmod`):** `os.chmod(..., 0o777)` (`B103`) was not in `_BANDIT_RULE_TO_CAT["insecure_config"]` or Python AST. Also 4 of the 5 `llm_call_failures` (JSON truncation) occurred on this file. |
| `p3_py_02_httpoxy_cgi` | `python` | `insecure_config` | `0 / 3` (`ssrf` 3/3) | `0 / 3` (`inconclusive`) | **Taxonomy mismatch + missing `httpoxy` rule:** Model classified Twisted `CGIHandler` `httpoxy` as `ssrf` in all 3 trials (`B` never emitted `insecure_config`). |
| `p3_py_12_timing_token_eq` | `python` | `timing_attack` | `3 / 3` (`timing_attack`) | `0 / 3` (`inconclusive`) | **Verifier failure (exact identifier match):** `visit_Compare` checked `src_names & {"token", ...}` (exact match), missing compound names `provided_token == expected_token`. |

---

## 4. `v2.4` vs. `v2.5` Differences & LLM Call Failures
- **Improvement (`v2.5 > v2.4`):** `p3_js_08_chained_replace_xss` improved from `0/3` (`C_evidence_v2_4`) to `3/3` (`D_evidence_v2_5`), raising JS recall to **`1.0000` (`12/12`)** and overall recall from `0.8333` to `0.8750`.
- **Regressions:** **`0`** regressions introduced by `v2.5`.
- **LLM Call Failures (`5 / 240` calls):** 4 JSON truncation errors on `p3_py_01_os_chmod` (T1 pass2, T2 pass1, T3 pass1 & pass2) and 1 missing `category` schema error on `p3_js_10_obj_assign_proto` (T3 pass2; T3 pass1 succeeded). All 5 are recorded in `phase3_raw_results.json`.
