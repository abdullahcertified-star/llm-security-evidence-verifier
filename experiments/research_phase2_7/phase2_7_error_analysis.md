# Phase 2.7 Error Analysis (`V2_4_full`)

## 1. False Positives (`0` Cases)
`V2_4_full` produced **`0` false positives** across all `16` files × `3` trials (`0/6` clean controls, `0` extra FPs on vulnerable files).
By contrast, `V2_4_bandit_only` produced `1` clean-case FP (`p26_clean_py_03_eval_const`, Bandit `B307` on `eval(expr)` where `expr = '6 * 7'`), demonstrating the necessity of AST safe-guard precedence.

---

## 2. False Negatives (`4` of `10` Vulnerable Cases)

| Case ID | Language | Ground Truth | Raw `B` Hits (`out of 3`) | `V2_4_full` Hits | Root Cause |
|---|---|---|---|---|---|
| `p26_js_04_html_replace_xss` | `javascript` | `xss` | `3 / 3` (`xss`) | `0 / 3` (`inconclusive`) | **Chained `.replace()` callee naming:** `String(comment).replace('<', '').replace('>', '')` produced `_callee_name` `"replace"` (no leading dot) on the outer chained call, which missed `clow.endswith(".replace")`. |
| `p26_py_01_ftplib` | `python` | `insecure_config` | `3 / 3` (`insecure_config`) | `0 / 3` (`inconclusive`) | **Missing Bandit rule mapping:** Bandit `B321` (`ftplib`, `high` severity) was not in `_BANDIT_RULE_TO_CAT["insecure_config"]`. |
| `p26_py_03_hf_download` | `python` | `insecure_deserialization` | `0 / 3` (`[]`) | `0 / 3` | **Model recall failure:** Qwen3.5-4B emitted 0 findings in all 3 trials. |
| `p26_py_05_logging_listen` | `python` | `insecure_config` | `3 / 3` (`insecure_config`) | `0 / 3` (`inconclusive`) | **Missing Bandit rule mapping:** Bandit `B612` (`logging_config_insecure_listen`, `medium`) was not in `_BANDIT_RULE_TO_CAT["insecure_config"]`. |
