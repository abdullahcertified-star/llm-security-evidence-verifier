# Error Analysis — Research Phase 1.1

## 1. Log Reconciliation (`284` Total Claims)
- `phase1_1_verification_logs.jsonl`: `108` confirmed, `108` rejected, `68` inconclusive (`total = 284`).
- Matches `phase1_1_raw_results.json` (`confirmed_count + rejected_count + inconclusive_count`) with **0 discrepancies**.

## 2. All 80 Line-Out-of-Bounds Rejections
- **Distribution:** `52` on vulnerable cases (`38` matching the ground-truth category), `28` on clean negative controls.
- **Cause:** `Qwen3.5-4B` frequently estimated small integer line numbers (`5, 6, 8, 9, 10`) that exceeded the actual line count of short 4–8 line synthetic `eval` files.
- **Top Affected Cases:** `eval_18_clean_subprocess` (`10`), `eval_26_clean_tls_verify` (`10`), `eval_14_yaml_deserialization` (`9`), `eval_02_sqli_percent` (`8`), `eval_03_cmd_os_system` (`8`).

## 3. Fallback Line-Location Mechanism (`_locate_best_line`)
- **Triggers Observed:** **`0 / 284`** (`clean_cases_confirmed_via_fallback = 0`).
- **Why:** `Qwen3.5-4B` never output `line == 0`, and `verify_finding` returned `rejected` for `finding.line > num_lines` *before* `_locate_best_line` was invoked.

## 4. Remaining 9 Verifier-Induced False Negatives
Every one of the 9 dropped TP instances (`eval_02_sqli_percent` 3/5, `eval_03_cmd_os_system` 3/5, `eval_01_sqli_concat` 1/5, `eval_04_cmd_subprocess_shell` 1/5, `eval_05_xss_error_page` 1/5) was rejected by the `finding.line > num_lines` check (e.g., reporting line `8` on a 7-line file or line `5` on a 4-line file).

## 5. Why `cryptographic_weakness` and `insecure_deserialization` Scored `0.00`
Inspection of `C_conventional_collab` raw predictions on `eval_10`, `eval_11`, `eval_13`, and `eval_14` shows `Qwen3.5-4B` emitted `hardcoded_secret`, `insecure_config`, `randomness_weakness`, `deserialization_injection`, and `code_injection`—primarily because `mcp_server/prompts.py` omitted `cryptographic_weakness` and `insecure_deserialization` from its JSON category hint list.
