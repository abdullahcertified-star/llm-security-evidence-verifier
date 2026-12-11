# Phase 1.1 (Internal) vs. Phase 2 (Unseen External) Comparison

| Metric (`EvidenceVerifierV1_1`) | Phase 1.1 (`n=26` Python) | Phase 2 (`n=30` Py+JS) | Delta |
| :--- | ---: | ---: | ---: |
| **Precision** | 0.6607 | 0.2952 | -0.3655 |
| **Recall** | 0.6125 | 0.2333 | -0.3792 |
| **F1 Score** | 0.6350 | 0.2599 | -0.3751 |
| **Clean-Case FPR** | 0.0400 | 0.4000 | +0.3600 |

## Honest Generalization Assessment
**The Phase 1.1 improvements did NOT generalize cleanly to unseen multi-language external code.**
1. **JavaScript Blind Spot:** `EvidenceVerifier` and `EvidenceVerifierV1_1` contain Python-only regexes and rely on `Bandit` (Python-only). On the 10 JavaScript cases, `B_conventional_collab` achieved `0.8750` recall, while `C` and `D` dropped to `0.1250` recall (rejecting `ext_js_01`, `02`, `04`, `06`, `07`, `08` in 3/3 trials).
2. **Bandit Low-Severity Corroboration Bug on Clean Python:** On `ext_clean_py_01`–`04`, Bandit emitted low-severity informational notices (`B404` `import subprocess`, `B603` `shell=False`, `B405` `import xml.etree`). Because the frozen verifiers treat *any* Bandit finding within `±4` lines as `scanner_hit=True`, clean Python FPR rose to `0.6667`.
3. **FP Reduction Still Held Overall:** Despite those two gaps, `D` still reduced clean-case FPR from `0.9000` (`B`) and `0.8667` (`A`) down to `0.4000` (`p = 0.000977`, `11/11` non-tied cases favoring `D` over `B` — see `statistical_analysis.md`).
