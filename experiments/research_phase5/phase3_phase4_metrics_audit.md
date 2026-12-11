# Phase 3 and Phase 4 Independent Metrics & Subgroup Audit

**Baseline Commit:** `675b74e` (`main`)  
**Audit Script:** [audit_phase3_phase4.py](experiments/research_phase5/audit_phase3_phase4.py)  
**Machine-Readable Output:** [phase3_phase4_independent_recalculation.json](experiments/research_phase5/phase3_phase4_independent_recalculation.json)

## 1. Historical Git Commit Provenance (`main`)

| Phase | Commit | Summary |
| --- | --- | --- |
| Phase 1 / 1.1 | `78488d4`, `7fe9b28`, `300c59e`, `7455915` | Initial experiments & audits |
| Phase 2 / 2.1 / 2.2 | `183688d`, `7121464`, `e2c2186` | Verifier v2.0–v2.2 development |
| Phase 2.3 / 2.4 | `c335df0`, `df07f0d` | Verifier v2.2/v2.3 & regression checks |
| Phase 2.5 | `6aabf0c`, `251226d` | Verifier v2.3 preparation & ablation |
| Phase 2.6 / 2.7 | `2279c55`, `a1f70bb` | Verifier v2.4 development & ablation |
| Phase 2.8 | `f475803` | Verifier v2.5 development & Phase 3 prep |
| Phase 3 | `b5707a4` | 40-case multi-repository evaluation |
| Phase 4 | `675b74e` | 120-case expanded generalization evaluation |

## 2. Independent Recalculation Verification

Recalculation directly from raw per-trial case records matches all previously reported Phase 3 and Phase 4 aggregate tables with **zero discrepancies**:

- `p3_discrepancies: []` (`n = 40` cases, 3 trials)
- `p4_discrepancies: []` (`n = 120` cases, 3 trials)
- **LLM failure counts:** `5` failed calls in Phase 3; `24` failed calls in Phase 4.

## 3. Phase 3 Recalculated Results (`n = 40` cases, 3 trials)

| Config | Precision (mean ± std) | Recall (mean ± std) | F1 (mean ± std) | Clean-Case FPR | FNR |
| --- | --- | --- | --- | --- | --- |
| `A_qwen_only` | `0.5503 ± 0.0239` | `0.9306 ± 0.0240` | `0.6911 ± 0.0126` | `0.8958 ± 0.0955` | `0.0694` |
| `B_conventional_collab` | `0.4831 ± 0.0259` | `0.9444 ± 0.0240` | `0.6390 ± 0.0243` | `0.9375 ± 0.0625` | `0.0556` |
| `C_evidence_v2_4` | `0.9235 ± 0.0250` | `0.8333 ± 0.0000` | `0.8760 ± 0.0111` | `0.0000 ± 0.0000` | `0.1667` |
| `D_evidence_v2_5` | `0.9268 ± 0.0240` | `0.8750 ± 0.0000` | `0.9001 ± 0.0112` | `0.0000 ± 0.0000` | `0.1250` |

Per-trial totals for `D_evidence_v2_5`:
- Trial 1: `TP=21, FP=2, FN=3, TN=16` (`P=0.9130, R=0.8750, F1=0.8936, Clean-FPR=0.0000`)
- Trial 2: `TP=21, FP=2, FN=3, TN=16` (`P=0.9130, R=0.8750, F1=0.8936, Clean-FPR=0.0000`)
- Trial 3: `TP=21, FP=1, FN=3, TN=16` (`P=0.9545, R=0.8750, F1=0.9130, Clean-FPR=0.0000`)

## 4. Phase 4 Recalculated Results (`n = 120` cases, 3 trials)

| Config | Precision (mean ± std) | Recall (mean ± std) | F1 (mean ± std) | Clean-Case FPR | FNR | Exact 3-Trial Consistency |
| --- | --- | --- | --- | --- | --- | --- |
| `A_qwen_only` | `0.5755 ± 0.0036` | `0.9352 ± 0.0080` | `0.7125 ± 0.0005` | `0.9167 ± 0.0000` | `0.0648` | `98 / 120` |
| `B_conventional_collab` | `0.5354 ± 0.0115` | `0.9490 ± 0.0080` | `0.6846 ± 0.0081` | `0.9583 ± 0.0209` | `0.0510` | `87 / 120` |
| `C_qwen_v2_5` | `0.9646 ± 0.0088` | `0.8843 ± 0.0080` | `0.9227 ± 0.0084` | `0.0417 ± 0.0000` | `0.1157` | `119 / 120` |

Per-trial totals for `C_qwen_v2_5`:
- Trial 1: `TP=64, FP=2, FN=8, TN=46` (`P=0.9697, R=0.8889, F1=0.9275, Clean-FPR=0.0417`)
- Trial 2: `TP=64, FP=2, FN=8, TN=46` (`P=0.9697, R=0.8889, F1=0.9275, Clean-FPR=0.0417`)
- Trial 3: `TP=63, FP=3, FN=9, TN=46` (`P=0.9545, R=0.8750, F1=0.9130, Clean-FPR=0.0417`)

## 5. Phase 4 Subgroup Analysis (`C_qwen_v2_5`, Pooled Across 3 Trials)

| Subgroup | Distinct Cases | TP | FP | FN | TN | Precision | Recall | F1 | Clean-Case FPR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `application_suite_only` | 108 | 174 | 6 | 6 | 138 | `0.9667` | `0.9667` | `0.9667` | `0.0417` |
| `bandit_derived_only` | 12 | 17 | 1 | 19 | 0 | `0.9444` | `0.4722` | `0.6296` | `N/A` (0 clean) |
| `python_application_suite` | 48 | 72 | 0 | 0 | 72 | `1.0000` | `1.0000` | `1.0000` | `0.0000` |
| `javascript_application_suite` | 60 | 102 | 6 | 6 | 66 | `0.9444` | `0.9444` | `0.9444` | `0.0833` |
| `clean_controls_only` | 48 | 0 | 6 | 0 | 138 | `0.0000` | `0.0000` | `0.0000` | `0.0417` |

**Key Subgroup Finding:** `19` of the `25` pooled false negatives (`6` in `application_suite_only` + `19` in `bandit_derived_only`) occur in the `12`-case `bandit_derived_only` subset (`47.22%` recall), whereas the `108`-case independent application suite achieves `96.67%` precision, `96.67%` recall, and `0.9667` F1 (`100%` on Python application cases and `94.44%` on JavaScript application cases).
