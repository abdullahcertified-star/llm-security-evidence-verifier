# Phase 2.7 Ablation Analysis

## 1. Answers to All Nine Research Questions

1. **Does v2.4 improve recall over v2.3?**
   **Yes.** `V2_4_full` improves overall recall from `0.5000` to `0.6000` and F1 from `0.6667` to `0.7500` (surpassing raw `B_conventional_collab` F1 `0.6429–0.6667`) while keeping precision at `1.0000` and clean-case FPR at `0.0000`.
2. **Does JavaScript recall improve?**
   **Yes.** JavaScript recall rises from `0.6000` (`V2_3_baseline`) to `0.8000` (`V2_4_full`), driven by `p26_js_02_dyn_dispatch` (`code_injection` recall `0.0000 -> 1.0000`).
3. **Does Python recall improve?**
   On this 16-file set, Python recall remained `0.4000` for both `V2_3_baseline` and `V2_4_full` (`p26_py_02_hardcoded_tmp` and `p26_py_04_jsonpickle` confirmed; `ftplib`, `logging.config.listen`, and `hf_download` missed).
4. **Does AST-only verification retain meaningful detection capability?**
   **Yes.** `V2_4_ast_only` retains `0.5000` overall recall (`0.8000` JavaScript, `0.2000` Python) with `1.0000` precision and `0.0000` clean-case FPR.
5. **How much does Bandit contribute?**
   - Adding Bandit to AST (`V2_4_full` vs. `V2_4_ast_only`) recovers `+0.1000` overall recall (`+0.2000` Python recall, `0.20 -> 0.40`, specifically `p26_py_04_jsonpickle` `insecure_deserialization` `0.00 -> 0.50`).
   - Running Bandit **alone** (`V2_4_bandit_only`) drops precision to `0.6667`, drops recall to `0.2000`, and raises clean-case FPR to `0.1667` (`1/6`, flagging `p26_clean_py_03_eval_const` with `B307` because AST safe-guard precedence was absent).
6. **Does source-to-sink tracking improve detection?**
   **Yes.** Disabling source-to-sink tracking (`V2_4_no_source_to_sink`) drops recall from `0.6000` to `0.5000` (`insecure_config` recall drops `0.3333 -> 0.0000` because `ws_uri_vars` tracking in `p26_js_05_ws_insecure_uri` was disabled).
7. **Does evidence fallback recover valid findings?**
   On this 16-file dataset, `V2_4_no_evidence_fallback` matched `V2_4_full` (`0.6000` recall), because the model's reported line numbers were already within `±6` lines of the AST sinks.
8. **Do any improvements increase false positives?**
   **No.** All AST-enabled `v2.4` configurations achieved `0` false positives (`1.0000` precision, `0.0000` clean-case FPR across all 3 trials). Only `V2_4_bandit_only` (without AST) produced a false positive (`p26_clean_py_03_eval_const`).
9. **Which configuration provides the best precision-recall balance?**
   **`V2_4_full`** (and `V2_4_no_evidence_fallback`), achieving `1.0000` precision, `0.6000` recall, `0.7500` F1, and `0.0000` clean-case FPR.

---

## 2. Status of the Two Phase 2.5 Model-Recall Failures

- **Python cipher vulnerability (`p25_py_01_ciphers`):** Remains a **model-recall failure** (`0/3` raw detections in Phase 2.5); in Phase 2.6 unit regression (`test_verifier_v2_4_regression.py`), `verifier_v2_4` + Bandit `B304` confirms it when given the ground-truth category.
- **JavaScript Buffer assertion vulnerability (`p25_js_04_buffer_noassert`):** Remains **both** a model-recall failure (`0/3` raw detections in Phase 2.5) and an unsupported JS AST pattern (`rejected` honestly in Phase 2.6 regression).
