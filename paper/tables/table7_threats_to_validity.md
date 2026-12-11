**Table 7: Threats to Validity and Mitigations**

| Validity Type | Threat | Mitigation / Explicit Boundary |
| --- | --- | --- |
| Construct | LLM failure handling & category mapping | Preserved all 5 (P3) and 24 (P4) failed calls in raw scoring; deterministic category-to-Bandit mapping |
| Internal | Post-hoc tuning / overfitting | Verifier v2.5 frozen at commit f475803 prior to Phase 3 & Phase 4 evaluation; 0 parameter edits |
| Internal | Repeated-trial non-independence | Separated n=3 trial std from n=40/n=120 case-level Wilson 95% CIs and exact paired sign tests |
| External | Single-file snippet scope | Benchmarks are 10-50 line single-file modules; multi-file/production generalization is NOT claimed |
| External | Single primary LLM family | Main runs evaluate local Qwen3.5-4B only; cross-model frontier generalization remains future work |
