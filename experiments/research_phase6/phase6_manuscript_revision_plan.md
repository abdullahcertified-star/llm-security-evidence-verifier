# Phase 6 Step 8 — Manuscript Revision Plan

**Target File (Not Modified Yet):** [manuscript.md](file:///D:/qwen/paper/manuscript.md)  
**Supporting Artifacts:** [phase4_ablation_results.json](file:///D:/qwen/experiments/research_phase4/phase4_ablation_results.json), [phase6_independent_metrics.json](file:///D:/qwen/experiments/research_phase6/phase6_independent_metrics.json), [phase6_research_gap_analysis.md](file:///D:/qwen/experiments/research_phase6/phase6_research_gap_analysis.md)

## 1. Required Cross-Cutting Fixes

- **A. Phase 4 `n = 120` Ablation Integration:** Inspecting `phase4_ablation_results.json` confirms 5 configurations over all `120` Phase 4 cases (`3` trials each):
  - `V2_5_full`: `P=0.9646, R=0.8843, F1=0.9227, Clean-FPR=0.0417`
  - `V2_5_ast_only`: `P=0.9620, R=0.8194, F1=0.8850, Clean-FPR=0.0417`
  - `V2_5_bandit_only`: `P=0.9155, R=0.3009, F1=0.4529, Clean-FPR=0.0417`
  - `V2_5_no_source_to_sink`: `P=0.9611, R=0.8009, F1=0.8737, Clean-FPR=0.0417`
  - `V2_5_no_evidence_fallback`: `P=0.9646, R=0.8843, F1=0.9227, Clean-FPR=0.0417`
  - All 5 must be added to `manuscript.md` §10, `table5_ablation_study.csv`/`.md`, and `fig7_ablation_results.svg`, explicitly reporting that `evidence_fallback` yielded `0.0000` delta on Phase 4.
- **B. Standardize `B_conventional_collab` Phase 4 Recall to `0.9491`:**
  - `phase4_aggregated_metrics.json` averaged pre-rounded 4-decimal per-trial recalls (`(0.9583 + 0.9444 + 0.9444)/3 = 0.9490`), whereas unrounded trial fractions and pooled `205/216` equal `0.949074... -> 0.9491`.
  - Update `0.9490` to `0.9491` in `manuscript.md` §8 (line 76) and `paper/tables/table2_main_results.csv`/`.md`, with a one-sentence footnote explaining the unrounded-mean convention.
- **C. Novelty & Contribution Framing:** Explicitly state in §3 and §4 that hybrid LLM+static verification is established (*GPTScan*, *LLift*, *IRIS*, *RepoAudit*), and anchor our contribution on (1) measuring multi-agent FP amplification and (2) zero-LLM deterministic post-hoc gating on a quantized 4B local model.
- **D. Statistical Reporting:** Keep `n = 40` / `n = 120` distinct cases as the unit of analysis, preserve `5` (P3) and `24` (P4) failed LLM calls in denominators, and report bounded Wilson 95% CIs alongside exact paired sign tests.
- **E. Limitations:** Prominently state `Qwen3.5-4B` (`Q4_K_M`) single-model scope, `10–50` line single-file snippets, Python/JS only, post-hoc recall ceiling, non-production prototype status, and small non-tied sample power (`n = 2–8`).

## 2. Section-by-Section Revision Table

| Manuscript Location | Current Issue | Required Change | Evidence / Source | Priority |
| --- | --- | --- | --- | --- |
| §10 (`Ablation Study`), `table5_ablation_study`, `fig7` | Omits the complete `n = 120` Phase 4 5-config ablation; relies only on `n = 16` Phase 2.5/2.7 ablations. | Add all 5 Phase 4 ablation configs (`V2_5_full`, `V2_5_ast_only`, `V2_5_bandit_only`, `V2_5_no_source_to_sink`, `V2_5_no_evidence_fallback`) and state the `0.0000` delta for `evidence_fallback`. | [phase4_ablation_results.json](file:///D:/qwen/experiments/research_phase4/phase4_ablation_results.json), [phase6_independent_metric_audit.md](file:///D:/qwen/experiments/research_phase6/phase6_independent_metric_audit.md) | **Critical** |
| §8 (`Results`, line 76), `table2_main_results` | Reports `B_conventional_collab` Phase 4 recall as `0.9490` (pre-rounded trial mean) instead of unrounded-mean/pooled `0.9491`. | Standardize to `0.9491` (and `0.5355` unrounded trial-mean precision vs. `0.5352` pooled, documenting the rounding rule in §7.2). | [phase6_independent_metrics.json](file:///D:/qwen/experiments/research_phase6/phase6_independent_metrics.json) | **Major** |
| §4 (`Background and Related Work`) & §17 (`References`) | Missing *LLift*, *RepoAudit*, *LATTE*, and *SALLM*; `harnessing2025llm` lacks an `author` field in `references.bib`. | Add verified citations & technical comparisons for *LLift* (`10.1145/3649828`), *RepoAudit* (`arXiv:2501.18160`), *LATTE* (`10.1145/3711816`), and *SALLM* (`10.1145/3691621.3694934`); populate/verify `harnessing2025llm` authors. | Phase 6 Steps 2–3, [phase6_literature_comparison.csv](file:///D:/qwen/experiments/research_phase6/phase6_literature_comparison.csv) | **Major** |
| §3 (`Introduction`) | Mentions "lightweight coupling" without explicitly acknowledging that hybrid LLM+static verification is already established across *GPTScan*, *LLift*, *IRIS*, and *RepoAudit*. | Add explicit framing that hybrid LLM+static verification is established, narrowing our claimed novelty to multi-agent FP amplification + zero-LLM gating on a 4B local model. | [phase6_research_gap_analysis.md](file:///D:/qwen/experiments/research_phase6/phase6_research_gap_analysis.md) | **Major** |
| §7.2 (`Configurations, Model, and Scoring`) | Omits exact quantization (`Q4_K_M`), context/token limits (`8192` / `1024`), hardware (`AMD RX 580`, `llama.cpp` Vulkan), and why `second_model_family` was omitted (`available: False`). | Add exact `phase4_run_manifest.json` model/seed (`[42, 43, 44]`) details and state transparently that hardware VRAM prevented a second local model family. | [phase4_run_manifest.json](file:///D:/qwen/experiments/research_phase4/phase4_run_manifest.json) | **Moderate** |
| §8 (`Results`) & §9 (`Statistical Analysis`) | Per-language Phase 4 totals (`JS: 102/6/6/66, F1=0.9444`; `Py: 89/1/19/72, F1=0.8990`) are only implicit via app-suite subgroups. | Include explicit overall Phase 4 per-language metrics alongside app-suite vs. Bandit-derived subgroups. | [phase6_independent_metric_audit.md](file:///D:/qwen/experiments/research_phase6/phase6_independent_metric_audit.md) | **Moderate** |
| §1 (`Abstract`) & §16 (`Conclusion`) | Abstract/Conclusion should mirror standardized `0.9491` (if `B` recall is cited) and note `n = 120` ablation insight. | Check consistency after updating §8 and §10; keep strict single-file, single-model, non-production boundaries. | [phase6_steps4_6_report.md](file:///D:/qwen/experiments/research_phase6/phase6_steps4_6_report.md) | **Minor** |
| §13 (`Threats to Validity`) & §15 (`Limitations`) | Good coverage, but lacks explicit mention of `2`-language ceiling and prototype (non-SARIF/non-CI) status in §15. | Add explicit bullet items for Python/JS-only scope, `10–50` line snippet boundary, `Qwen3.5-4B Q4_K_M`, and non-production prototype status. | [phase6_scientific_limitations.md](file:///D:/qwen/experiments/research_phase6/phase6_scientific_limitations.md) | **Minor** |
