**Table 5: Ablation Study Results (Phases 2.5, 2.7, and Phase 4 n=120)**

| Phase | Configuration | Precision | Recall | F1 | Clean-Case FPR |
| --- | --- | --- | --- | --- | --- |
| Phase 2.5 (n=16) | V2_1_baseline | 1.0000 | 0.2000 | 0.3333 | 0.0000 |
| Phase 2.5 (n=16) | V2_2_full | 1.0000 | 0.2000 | 0.3333 | 0.0000 |
| Phase 2.5 (n=16) | V2_2_no_es2020_fallback | 1.0000 | 0.2000 | 0.3333 | 0.0000 |
| Phase 2.5 (n=16) | V2_2_no_const_guard | 1.0000 | 0.2000 | 0.3333 | 0.0000 |
| Phase 2.5 (n=16) | V2_2_ast_only_no_bandit | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| Phase 2.5 (n=16) | V2_3_bandit_guarded | 1.0000 | 0.2000 | 0.3333 | 0.0000 |
| Phase 2.7 (n=16) | V2_3_baseline | 1.0000 | 0.5000 | 0.6667 | 0.0000 |
| Phase 2.7 (n=16) | V2_4_full | 1.0000 | 0.6000 | 0.7500 | 0.0000 |
| Phase 2.7 (n=16) | V2_4_ast_only | 1.0000 | 0.5000 | 0.6667 | 0.0000 |
| Phase 2.7 (n=16) | V2_4_bandit_only | 0.6667 | 0.2000 | 0.3077 | 0.1667 |
| Phase 2.7 (n=16) | V2_4_no_source_to_sink | 1.0000 | 0.5000 | 0.6667 | 0.0000 |
| Phase 2.7 (n=16) | V2_4_no_evidence_fallback | 1.0000 | 0.6000 | 0.7500 | 0.0000 |
| Phase 4 (n=120) | V2_5_full | 0.9646 | 0.8843 | 0.9227 | 0.0417 |
| Phase 4 (n=120) | V2_5_ast_only | 0.9620 | 0.8194 | 0.8850 | 0.0417 |
| Phase 4 (n=120) | V2_5_bandit_only | 0.9155 | 0.3009 | 0.4529 | 0.0417 |
| Phase 4 (n=120) | V2_5_no_source_to_sink | 0.9611 | 0.8009 | 0.8737 | 0.0417 |
| Phase 4 (n=120) | V2_5_no_evidence_fallback | 0.9646 | 0.8843 | 0.9227 | 0.0417 |
