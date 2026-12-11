# Phase 4 Research Plan — Expanded Generalization and Robustness Evaluation

## 1. Frozen Baseline & Commit Provenance
- **Frozen Commit:** `b5707a4a619b23195eb309db67736ccff7cf5104` (`main`, Phase 3 complete).
- **Frozen Verifier:** `coordinator/verifier_v2_5/` (`LanguageAwareVerifierV2_5`), unmodified from Phase 2.8/Phase 3.
- **Historical Preservation:** Phases 1 through 3 remain completely untouched.

---

## 2. Documented Phase 3 Limitations (Carried Forward Without Silent Fixes)
1. **Three Phase 3 False Negatives:**
   - `p3_py_01_os_chmod`: `os.chmod(..., 0o777)` (Bandit `B103` omitted from `_BANDIT_RULE_TO_CAT["insecure_config"]` and Python AST).
   - `p3_py_02_httpoxy_cgi`: Twisted `CGIHandler` `httpoxy` misclassified as `ssrf` by Qwen3.5-4B.
   - `p3_py_12_timing_token_eq`: `visit_Compare` exact-matched `"token"` and missed compound identifiers (`provided_token == expected_token`).
2. **Two Extra-Category False Positives:** `p3_py_01_os_chmod` (`path_traversal`) and `p3_py_11_requests_ssrf` (`insecure_config` alongside `ssrf` due to `verify=False` in single-label GT).
3. **Sample Size & Clean Controls:** Phase 3 used `40` cases (`16` clean controls); Phase 4 expands to **`120` cases (`48` clean controls)** across more repositories and coding styles.
4. **Python vs. JavaScript Gap:** In Phase 3, JS achieved `1.0000` recall while Python achieved `0.7500` recall (`0.8438` precision).
5. **Single Local Model Family Limitation:** Only `HauhauCS/Qwen3.5-4B-Uncensored-HauhauCS-Aggressive` (`Q4_K_M`, Vulkan on AMD RX 580 8GB) is installed in `<local-models-dir>`. No second independent local model family is available on this hardware, and Antigravity has no programmatic self-call API. Therefore, Configurations **D** and **E** (second model family) cannot be executed locally and are documented as a hardware/access limitation rather than fabricated.

---

## 3. Dataset Design (`120` Cases, `0` Overlap)
- **Composition:** `60` Python (`36` vulnerable, `24` clean) + `60` JavaScript (`36` vulnerable, `24` clean) = **`120` total cases**.
- **Sources:** Unused `PyCQA/bandit` (`Apache-2.0`) examples + independent multi-repository application modules (`phase4_web_py`, `phase4_cli_py`, `phase4_data_py`, `phase4_auth_py`, `phase4_api_js`, `phase4_dom_js`, `phase4_worker_js`, `phase4_config_js`).
- **Robustness Coverage:** Includes nested functions, renamed/obfuscated variable names, varied coding styles, safe API alternatives (`subprocess(..., shell=False)`, `yaml.safe_load`, `defusedxml`, `secrets`, `hmac.compare_digest`, `$1` parameterized SQL, `hasOwnProperty`, `wss://`, `/g` regexes), and false-positive-prone constructs (`eval` on constant string, `FTP_TLS`, `hashlib.new('md5', usedforsecurity=False)`).

---

## 4. Configurations, Trials & Ablation Plan
- **Evaluated Configurations:** `A_qwen_only`, `B_conventional_collab`, `C_qwen_v2_5` (`LanguageAwareVerifierV2_5`). (`D`/`E` second model family omitted due to single-model local hardware constraint.)
- **Trials:** `3` fixed trials (`seeds = [42, 43, 44]`) -> `120 × 3 × 3 = 360` main config-case-trial observations, plus **5-variant frozen ablation** on `B`'s raw outputs (`V2_5_full`, `V2_5_ast_only`, `V2_5_bandit_only`, `V2_5_no_source_to_sink`, `V2_5_no_evidence_fallback`).
- **Statistics:** Primary inference on `n = 120` independent cases (`n = 72` vulnerable, `n = 48` clean), case-level 95% $t$-CIs, paired exact sign tests, repository-level clustering breakdown, and independent recalculation via `audit_phase4.py`.
