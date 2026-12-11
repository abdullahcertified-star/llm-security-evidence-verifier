**Table 6: Phase 4 Error and Root-Cause Summary (C_qwen_v2_5)**

| Case ID | Error (Trials) | GT Category | Root Cause | Mechanism |
| --- | --- | --- | --- | --- |
| p4_clean_js_15_path_startswith | FP (3/3) | Clean | Verifier failure | Adjacent path.resolve/readFileSync sinks override .startsWith guard |
| p4_clean_js_24_settimeout_fn | FP (3/3) | Clean | Verifier failure | ArrowFunctionExpression triggers not _is_literal(args[0]) on setTimeout |
| p4_js_06_nested_sqli | FN (3/3) | sql_injection | Verifier failure | Inter-procedural makeQuery(dept) return not tracked by JS AST sink |
| p4_js_13_new_function | FN (3/3) | code_injection | Verifier failure | NewExpression for new Function(...) not visited by js_engine.py |
| p4_py_06_pytorch_load | FN (3/3) | insecure_deserialization | Verifier failure | Bandit B614 (torch.load) missing from _BANDIT_RULE_TO_CAT |
| p4_py_09_telnetlib | FN (3/3) | insecure_config | Verifier failure | Bandit B312 (telnetlib.Telnet) missing; B401 is informational |
| p4_py_10_unverified_ctx | FN (3/3) | insecure_config | Verifier failure | Bandit B323 (ssl._create_unverified_context) missing from rule map |
| p4_py_01_os_spawn | FN (3/3) | command_injection | Model failure | Qwen3.5-4B emitted 0 findings in all 3 trials |
| p4_py_04_popen_wrap | FN (3/3) | command_injection | Model failure | Qwen3.5-4B emitted 0 findings on deprecated Python 2 APIs |
| p4_py_07_shelve_open | FN (1/3) | insecure_deserialization | Mixed cause | Trial 3 model omission + os.path.join FP on TemporaryDirectory |
| p4_py_08_ssl_ver | FN (3/3) | insecure_config | Model failure | Qwen3.5-4B emitted 0 findings in all 3 trials |
