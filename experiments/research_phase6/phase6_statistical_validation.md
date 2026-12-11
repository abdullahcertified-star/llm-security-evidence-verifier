# Phase 6 Step 5 — Statistical Validation Audit

**Audited Files:** [phase3_phase4_statistical_review.md](experiments/research_phase5/phase3_phase4_statistical_review.md), [phase3_phase4_independent_recalculation.json](experiments/research_phase5/phase3_phase4_independent_recalculation.json), [cross_phase_dataset_independence.json](experiments/research_phase5/cross_phase_dataset_independence.json)

## Eight-Point Statistical Checklist

1. **Are repeated trials treated as independent samples?**
   - **No (properly separated in Phase 5).** Trial-level `n = 3` standard deviations measure stochastic decoding variance only; inferential comparisons use `n = 40` (Phase 3) and `n = 120` (Phase 4) distinct cases.
2. **Is the independent unit the test case rather than repeated executions?**
   - **Yes.** Both case-level Wilson CIs and exact paired sign tests operate on per-case outcomes (`n = 40`, `n = 120`).
3. **Do paired sign tests use correct paired observations?**
   - **Yes.** Each case's 3-trial mean FP count and recall under `verifier_v2_5` is paired directly against the same case under `A_qwen_only` and `B_conventional_collab`:
     - Phase 3 FP reduction: `17` wins / `1` loss / `22` ties vs. `A` (`p = 1.45e-4`); `20` wins / `0` losses / `20` ties vs. `B` (`p = 1.91e-6`).
     - Phase 4 FP reduction: `53` wins / `0` losses / `67` ties vs. `A` (`p = 2.22e-16`); `55` wins / `0` losses / `65` ties vs. `B` (`p = 5.55e-17`).
4. **Do confidence intervals use appropriate methods?**
   - **Yes for case-level rates:** Bounded Wilson 95% CIs are used for case recall (`0.8889 [0.7958, 0.9426]`) and clean-case any-FP rate (`0.0417 [0.0115, 0.1398]` in P4; `0.0000 [0.0000, 0.1936]` in P3), avoiding `t`-CI boundary overshoot.
5. **Are all denominators correct?**
   - **Yes.** Phase 3: `24` vulnerable, `16` clean (`40` total). Phase 4: `72` vulnerable, `48` clean (`120` total).
6. **Is there data leakage or duplicate test cases?**
   - **No exact/normalized leakage.** Across `302` cases (`28` pairwise comparisons), there are `0` filename, `0` SHA-256, and `0` normalized-code overlaps, and `2` token-Jaccard near-duplicates (`>= 0.85`: `p21_py_08` vs. `p23_py_07` at `0.8627`; `p21_py_07` vs. `p4_py_11` at `0.9259`).
7. **Are failed model calls transparently accounted for?**
   - **Yes.** `5` failed calls (Phase 3) and `24` failed calls (Phase 4) remain in raw logs and denominators.
8. **Consistency across manuscript, README, CSVs, and JSONs:**
   - **Mostly consistent, with two items to fix in revision:** (a) add `phase4_ablation_results.json` (`n = 120`) to `manuscript.md` §10 and `table5_ablation_study.csv`, and (b) standardize `B_conventional_collab` Phase 4 recall to unrounded-mean `0.9491` (explaining `0.9490` rounded-trial-mean).
