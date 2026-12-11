# Phase 6 (Steps 7–9) Final Report

**Repository:** `https://github.com/abdullahcertified-star/evidence-grounded-vulnerability-detection`  
**Audited Baseline:** `d96a410` (`main`), `coordinator/verifier_v2_5/` (`f475803`)

## 1. Recommended Publication Target and Alternatives
- **Primary Target:** **LLM4Code Workshop (co-located with ICSE)** (or **IEEE/ACM ASE — NIER Track**).
- **Alternative 1 (Journal, No New Experiments):** **Information and Software Technology (IST) — Short Communications** (Elsevier).
- **Alternative 2 (Stretch Target Requiring Expansion):** **Empirical Software Engineering (EMSE)** (Springer), only if expanded with a second LLM family and multi-file repositories.

## 2. Venue-Fit Reasoning
- **Strong fit (`LLM4Code`, `ASE NIER`, `SANER/MSR Workshops`):** Explicitly welcome focused empirical studies, emerging results, and diagnostic/negative findings (multi-agent FP amplification; `evidence_fallback` null delta) in 4–8 page formats without requiring multi-year multi-repository infrastructure.
- **Possible fit (`IST Short Communications`, `IEEE Access`):** Viable if single-model/single-file boundaries are framed transparently and publisher templates/disclosures are satisfied.
- **Poor fit (`ICSE / IEEE S&P / USENIX Security Main Tracks`):** Not competitive without multi-file repository evaluation and multiple model families.

## 3. Manuscript Changes Required Before Submission
Tracked in [phase6_manuscript_revision_plan.md](experiments/research_phase6/phase6_manuscript_revision_plan.md):
1. **Critical:** Integrate the omitted `n = 120` Phase 4 5-config ablation ([phase4_ablation_results.json](experiments/research_phase4/phase4_ablation_results.json)) into §10, `table5_ablation_study`, and `fig7_ablation_results.svg` (explicitly reporting `evidence_fallback` `0.0000` delta).
2. **Major:** Standardize `B_conventional_collab` Phase 4 recall to unrounded-mean/pooled `0.9491` (from `0.9490`).
3. **Major:** Add *LLift*, *RepoAudit*, *LATTE*, and *SALLM* to §4 and `references.bib`, populate `harnessing2025llm` authors, and explicitly frame hybrid LLM+static verification as established in §3.
4. **Moderate/Minor:** Document `Q4_K_M` quantization, `AMD RX 580` hardware, `second_model_family` omission (`available: False`), Phase 4 per-language totals, and prototype/two-language limits in §7.2, §8, §13, and §15.

## 4. Final Novelty Assessment & Strongest Defensible Contribution Statement
- Hybrid LLM + static verification is established (*GPTScan*, *LLift*, *IRIS*, *RepoAudit*).
- **Strongest Defensible Contribution:** Empirical isolation of **multi-agent false-positive amplification** (`0.9375–0.9583` clean-case FPR) and its suppression via **zero-LLM deterministic post-hoc gating** on a **quantized 4B local LLM** (`Qwen3.5-4B`), backed by `n = 160` held-out single-file cases, `n = 120` component ablations, and `n = 108` vs. `n = 12` subgroup separation.

## 5. Remaining Blockers & Readiness for Manuscript Revision
- **Blockers before submission:** Applying the revision plan above to `paper/manuscript.md`, regenerating `table2`/`table5`/`fig7`, and rendering the final LaTeX/PDF in the chosen venue's template.
- **Ready for manuscript revision?** **Yes** — all audits, verifications, and venue checks are complete.

## 6. Final Decision

**`CONDITIONAL PASS`** — The project is scientifically publishable **after** executing the specified manuscript revisions (integrating the `n = 120` Phase 4 ablation, standardizing `0.9491`, crediting *LLift*/*RepoAudit*/*LATTE*/*SALLM*, and targeting a scope-appropriate venue such as **LLM4Code** or **ASE NIER**). No core redesign is required, and no new experiments are strictly required for those target tracks.
