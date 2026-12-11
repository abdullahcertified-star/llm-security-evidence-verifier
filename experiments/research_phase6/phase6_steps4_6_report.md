# Phase 6 (Steps 4–6) Audit Report

**Repository:** `https://github.com/abdullahcertified-star/evidence-grounded-vulnerability-detection`  
**Audited Baseline:** `d96a410` (`main`), `coordinator/verifier_v2_5/` (`f475803`)

## 1. Research-Gap Assessment
- Hybrid LLM + static verification is established (*GPTScan*, *LLift*, *IRIS*, *RepoAudit*, *FuzzSlice*, *LATTE*), so post-hoc static verification itself cannot be claimed as a new paradigm.
- Our genuinely distinct contribution lies in **quantifying multi-agent false-positive amplification** (`B_conventional_collab`: clean-case FPR `0.9375` in P3, `0.9583` in P4) and evaluating **zero-LLM deterministic post-hoc gating** over a **quantized 4B local model** (`Qwen3.5-4B`) with `n = 120` component ablations and clean-control paired statistics. See [phase6_research_gap_analysis.md](experiments/research_phase6/phase6_research_gap_analysis.md).

## 2. Defensible Contribution Statements
1. **Empirical isolation of multi-agent FP amplification** on single-file Python/JS code (`0.9375–0.9583` clean-case FPR vs. `0.8958–0.9167` single-model).
2. **Statistically significant FP suppression via frozen deterministic verification** (`verifier_v2_5`: clean FPR `0.0000` in P3 `p <= 1.45e-4`, `0.0417` in P4 `p <= 2.22e-16`; F1 `0.9001` in P3, `0.9227` in P4; `119/120` 3-trial consistency).
3. **Component-level ablation (`n = 120`) & subgroup transparency** (`n = 108` application suites F1 `0.9667` vs. `n = 12` `PyCQA/bandit` F1 `0.6296`).

## 3. Independent Metric Validation Summary
- Independent recalculation ([phase6_independent_metrics.json](experiments/research_phase6/phase6_independent_metrics.json), [phase6_independent_metric_audit.md](experiments/research_phase6/phase6_independent_metric_audit.md)) confirms all Phase 3 (`n = 40`) and Phase 4 (`n = 120`) TP/FP/TN/FN, precision, recall, F1, clean FPR, and failed-call denominators (`5` in P3, `24` in P4).
- **Rounding reconciliation:** `B_conventional_collab` Phase 4 recall is `0.9491` when averaged from unrounded trial fractions or pooled (`205/216`), vs. `0.9490` when averaging pre-rounded 4-decimal trial recalls. Recommend standardizing on `0.9491`.

## 4. Statistical Validity Assessment
- Properly separates `n = 3` trial variance from `n = 40` / `n = 120` independent case units, uses bounded Wilson 95% CIs and exact case-paired sign tests, and shows `0` exact/normalized cross-phase overlaps across `302` cases ([phase6_statistical_validation.md](experiments/research_phase6/phase6_statistical_validation.md)).

## 5. Phase 4 Ablation Analysis (`n = 120`)
- Verified from [phase4_ablation_results.json](experiments/research_phase4/phase4_ablation_results.json): `V2_5_full` (`F1 = 0.9227`), `V2_5_ast_only` (`0.8850`), `V2_5_bandit_only` (`0.4529`), `V2_5_no_source_to_sink` (`0.8737`), `V2_5_no_evidence_fallback` (`0.9227`).
- Demonstrates that Bandit corroboration (`+0.0377` F1) and source-to-sink tracking (`+0.0490` F1) drive recall gains, whereas `evidence_fallback` had `0.0000` impact on Phase 4.

## 6. Scientific Limitations
- Two **Critical** limitations: single local LLM family (`Qwen3.5-4B`) and single-file snippet scope (`10–50` lines). See [phase6_scientific_limitations.md](experiments/research_phase6/phase6_scientific_limitations.md) for all 10 rated limitations.

## 7. Required Additional Experiments
- **For an empirical workshop / short-to-full SE paper scoped strictly to local 4B + single-file benchmarks:** **No new experiments are strictly required** if claims remain strictly scoped.
- **For top-tier security/SE venues (ICSE, S&P, FSE, USENIX Security):** Additional experiments with (a) a **second LLM family** (e.g., 7B–14B or frontier model) and (b) **multi-file repository benchmarks** would likely be expected.

## 8. Recommended Manuscript Corrections (For Steps 7–9 Revision Plan)
1. Integrate the `n = 120` Phase 4 ablation (`phase4_ablation_results.json`) into `manuscript.md` §10, `table5_ablation_study.csv`, and `fig7_ablation_results.svg` (explicitly noting `evidence_fallback` had `0.0000` delta).
2. Standardize `B_conventional_collab` Phase 4 recall to `0.9491` across `manuscript.md` and `table2_main_results.csv`.
3. Add *LLift* (`10.1145/3649828`), *RepoAudit* (`arXiv:2501.18160`), *LATTE* (`10.1145/3711816`), and *SALLM* (`10.1145/3691621.3694934`) to `paper/references.bib` and §4, and populate the missing `author` field in `harnessing2025llm`.
4. Ensure §3 and §4 frame our contribution around **multi-agent FP amplification control** and **lightweight deterministic gating of a 4B local model**, not hybrid LLM+SAST novelty in general.

## 9. Overall Readiness & Final Decision

**Final Decision:** **`CONDITIONAL PASS — Contribution is defensible after specified revisions.`**

**Evidence:** All core metrics, statistical tests, and dataset independence checks pass independent audit with zero fabrication or data leakage, and the multi-agent FP-amplification + `n = 120` deterministic gating findings support a solid empirical contribution once the omitted Phase 4 ablation (`phase4_ablation_results.json`), `0.9491` rounding standardization, updated related work (*LLift*, *RepoAudit*, *LATTE*, *SALLM*), and strict single-model/single-file scoping are incorporated in the manuscript revision.
