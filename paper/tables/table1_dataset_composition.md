**Table 1: Dataset Composition Across Phases 1-4**

| Phase Dataset | Total | Vulnerable | Clean | Source Repositories / Suites |
| --- | --- | --- | --- | --- |
| Phase_1 | 32 | 20 | 12 | unknown:32 |
| Phase_2 | 30 | 20 | 10 | PyCQA/bandit:10; semgrep/semgrep-rules:20 |
| Phase_2_1 | 24 | 16 | 8 | PyCQA/bandit:10; semgrep/semgrep-rules:14 |
| Phase_2_3 | 24 | 16 | 8 | PyCQA/bandit:7; semgrep/semgrep-rules:17 |
| Phase_2_5 | 16 | 10 | 6 | PyCQA/bandit:5; phase2_5_clean_controls:6; semgrep/semgrep-rules:5 |
| Phase_2_6_2_7 | 16 | 10 | 6 | PyCQA/bandit:5; phase2_6_clean_controls:6; phase2_6_independent_js:5 |
| Phase_2_8_3 | 40 | 24 | 16 | PyCQA/bandit:2; phase3_app_js:12; phase3_app_py:10; phase3_clean_js:8; phase3_clean_py:8 |
| Phase_4 | 120 | 72 | 48 | PyCQA/bandit:12; phase4_api_js:26; phase4_auth_py:10; phase4_cli_py:10; phase4_config_js:9; phase4_data_py:11; phase4_dom_js:8; phase4_web_py:17; phase4_worker_js:17 |
| Total | 302 | 188 | 114 | 28 pairwise checks: 0 exact/normalized overlaps |
