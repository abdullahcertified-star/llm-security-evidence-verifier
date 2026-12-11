**Table 3: Case-Level Wilson 95% Confidence Intervals and Exact Paired Sign Tests**

| Phase | Configuration | Case Recall (Wilson 95% CI) | Clean Any-FP Rate (Wilson 95% CI) | Exact Paired Sign Test vs. Verifier |
| --- | --- | --- | --- | --- |
| Phase 3 (n=40) | A_qwen_only | 0.9167 [0.7415, 0.9768] | 1.0000 [0.8064, 1.0000] | Baseline vs. D: p=1.45e-4 (FP), p=0.5000 (Rec) |
| Phase 3 (n=40) | B_conventional_collab | 0.9583 [0.7976, 0.9926] | 1.0000 [0.8064, 1.0000] | Baseline vs. D: p=1.91e-6 (FP), p=0.5000 (Rec) |
| Phase 3 (n=40) | D_evidence_v2_5 | 0.8750 [0.6900, 0.9566] | 0.0000 [0.0000, 0.1936] | Target |
| Phase 4 (n=120) | A_qwen_only | 0.9444 [0.8657, 0.9782] | 1.0000 [0.9259, 1.0000] | Baseline vs. C: p=2.22e-16 (FP), p=0.7266 (Rec) |
| Phase 4 (n=120) | B_conventional_collab | 0.9583 [0.8845, 0.9857] | 1.0000 [0.9259, 1.0000] | Baseline vs. C: p=5.55e-17 (FP), p=0.0625 (Rec) |
| Phase 4 (n=120) | C_qwen_v2_5 | 0.8889 [0.7958, 0.9426] | 0.0417 [0.0115, 0.1398] | Target |
