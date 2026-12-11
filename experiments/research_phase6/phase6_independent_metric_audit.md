# Phase 6 Step 5 — Independent Metric Audit

**Recalculation Output:** [phase6_independent_metrics.json](experiments/research_phase6/phase6_independent_metrics.json)  
**Sources Audited:** [phase3_raw_results.json](experiments/research_phase3/phase3_raw_results.json), [phase4_raw_results.json](experiments/research_phase4/phase4_raw_results.json), [phase4_ablation_results.json](experiments/research_phase4/phase4_ablation_results.json)

## 1. Principal Metrics Recalculation (`n = 40` Phase 3, `n = 120` Phase 4)

All TP, FP, TN, FN, Precision, Recall, F1, and Clean-Case FPR values match the frozen raw records.

### Phase 4 (`n = 120`, 3 trials, 360 observations per config)

| Configuration | Trial-Mean Precision | Trial-Mean Recall (Unrounded) | Trial-Mean F1 | Clean-Case FPR | Pooled TP / FP / FN / TN |
| --- | ---: | ---: | ---: | ---: | --- |
| `A_qwen_only` | `0.5755` | `0.9352` | `0.7125` | `0.9167` | `202 / 149 / 14 / 12` |
| `B_conventional_collab` | `0.5355` *(pooled `0.5352`)* | `0.9491` | `0.6846` | `0.9583` | `205 / 178 / 11 / 6` |
| `C_qwen_v2_5` | `0.9646` | `0.8843` | `0.9227` | `0.0417` | `191 / 7 / 25 / 138` |

### Per-Language Breakdown (Phase 4 `C_qwen_v2_5`, Pooled 3 Trials)
- **JavaScript (`n = 60`):** `102 TP, 6 FP, 6 FN, 66 TN` (`F1 = 0.9444`, Clean-Case FPR `0.0833`).
- **Python (`n = 60`):** `89 TP, 1 FP, 19 FN, 72 TN` (`F1 = 0.8990`, Clean-Case FPR `0.0000`). *(Note: `18` of Python's `19` FNs and its `1` FP on a vulnerable case occur in the `12`-case `PyCQA/bandit` subset; `python_application_suite` `n = 48` achieves `1.0000` F1.)*

## 2. Explanation of `0.9490` vs. `0.9491` (`B_conventional_collab` Recall)

- **Origin of `0.9490`:** `phase4_aggregated_metrics.json` and `phase3_phase4_independent_recalculation.json` rounded each per-trial recall to 4 decimal places first (`0.9583`, `0.9444`, `0.9444`) and then averaged them: `(0.9583 + 0.9444 + 0.9444) / 3 = 0.949033... -> 0.9490`.
- **Origin of `0.9491`:** Computing the mean from unrounded trial fractions (`(69/72 + 68/72 + 68/72) / 3`) or pooling across all 3 trials (`205 / 216`) yields `0.949074... -> 0.9491`.
- **Recommended Convention:** Compute trial means from **unrounded** per-trial ratios (`0.9491`) and round only at presentation, updating `manuscript.md` and `table2_main_results.csv` consistently.

## 3. Phase 4 `n = 120` Ablation Verification ([phase4_ablation_results.json](experiments/research_phase4/phase4_ablation_results.json))

| Ablation Config | Precision | Recall | F1 | Clean-Case FPR | Delta F1 vs. `V2_5_full` |
| --- | ---: | ---: | ---: | ---: | ---: |
| `V2_5_full` | `0.9646` | `0.8843` | `0.9227` | `0.0417` | `0.0000` |
| `V2_5_ast_only` | `0.9620` | `0.8194` | `0.8850` | `0.0417` | `-0.0377` |
| `V2_5_bandit_only` | `0.9155` | `0.3009` | `0.4529` | `0.0417` | `-0.4698` |
| `V2_5_no_source_to_sink` | `0.9611` | `0.8009` | `0.8737` | `0.0417` | `-0.0490` |
| `V2_5_no_evidence_fallback` | `0.9646` | `0.8843` | `0.9227` | `0.0417` | `0.0000` |

**Integration Guidance:** Add this `n = 120` ablation alongside Phase 2.5/2.7 in `manuscript.md` §10 and `table5_ablation_study.csv`. Report honestly that (1) removing source-to-sink (`-0.0490` F1) and Bandit corroboration (`-0.0377` F1) materially hurts recall, (2) Bandit-only collapses recall to `0.3009`, and (3) `evidence_fallback` had **zero** measurable impact (`0.0000` delta) on Phase 4.

## 4. Failed Calls & Denominator Audit

- **Failed LLM calls:** `5` failed calls in Phase 3 and `24` failed calls in Phase 4 are preserved in raw JSON logs and included in denominators (`n = 40` / `24` vulnerable / `16` clean in P3; `n = 120` / `72` vulnerable / `48` clean in P4).
- **No silent dropping or denominator inflation:** Verified across all raw trial records.
