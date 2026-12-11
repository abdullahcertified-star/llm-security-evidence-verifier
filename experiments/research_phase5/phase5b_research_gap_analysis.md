# Phase 5B Research Gap Analysis

**Reference Corpus:** [literature_review.md](experiments/research_phase5/literature_review.md), [references.bib](experiments/research_phase5/references.bib), [phase5b_literature_matrix.csv](experiments/research_phase5/phase5b_literature_matrix.csv)

## 1. Coverage Assessment of the 11 Verified References

All 11 entries in [references.bib](experiments/research_phase5/references.bib) have verified titles, venues, years, and DOIs/stable URLs (noting that `harnessing2025llm` omits an `author` field in `references.bib` because authors were not enumerated in the retrieved summary). Coverage across the eight required research areas is as follows:

| Required Research Area | Covered By (Verified Bib Keys) | Coverage Assessment |
| --- | --- | --- |
| LLM-based vulnerability detection | `chakraborty2022deep`, `pearce2023examining`, `ullah2024llms`, `zhou2024large`, `harnessing2025llm` | **Adequate** (spanning pre-LLM pitfalls, zero-shot LLMs, robustness benchmarks, and SAST comparisons) |
| Static application security testing (SAST) | `livshits2005finding`, `johnson2013why` | **Adequate** (foundational taint SAST and empirical developer adoption barriers) |
| AST-based vulnerability analysis | `yamaguchi2014modeling` | **Adequate** (Code Property Graphs unifying AST/CFG/PDG) |
| Source-to-sink and taint analysis | `livshits2005finding`, `li2025iris` | **Adequate** (classical points-to taint and LLM-assisted taint specification) |
| False-positive reduction | `johnson2013why`, `li2025iris`, `harnessing2025llm` | **Moderate-to-Adequate** (motivation + neuro-symbolic contrast; adjacent ICSE 2024 FP-pruning works such as *GPTScan* `10.1145/3597503.3639117` and *FuzzSlice* `10.1145/3597503.3623321` were identified as optional Stage 5C additions if desired) |
| AI-assisted software security | `pearce2023examining`, `ullah2024llms`, `li2025iris` | **Adequate** |
| Multi-agent software engineering | `qian2024chatdev`, `hong2024metagpt` | **Adequate** (canonical communicative and SOP-driven multi-agent frameworks) |
| Evidence-based program analysis | `yamaguchi2014modeling`, `li2025iris`, `livshits2005finding` | **Adequate** |

**Assessment Conclusion:** The 11 verified references adequately cover all eight required areas without padding. No weak references were added.

## 2. Research Gaps Identified in Prior Work

1. **Multi-Agent False-Positive Amplification in Security Auditing:** Multi-agent SE frameworks (`qian2024chatdev`, `hong2024metagpt`) improve task decomposition for code generation, but prior literature lacks controlled empirical evidence on whether multi-agent discussion without deterministic grounding **amplifies** false positives in security review.
2. **Lightweight Post-Hoc Deterministic Gating for Small Local LLMs:** Hybrid systems like *IRIS* (`li2025iris`) use LLMs to infer taint specs for heavyweight whole-program CodeQL analysis. Little work evaluates the inverse lightweight pattern: treating a small local LLM (`Qwen3.5-4B`) as an untrusted candidate proposer and gating its claims post-hoc via fast AST sink/guard checks and category-matched SAST (`Bandit`).
3. **Component-Level Attribution & Clean-Control Rigor:** Benchmark studies (`ullah2024llms`, `harnessing2025llm`) document high LLM false-positive rates, but rarely isolate the exact precision/recall contributions of AST fallback parsing, constant/guard suppression, source-to-sink tracking, and guarded SAST corroboration across independent clean controls.

## 3. Experimentally Demonstrated Contribution vs. Proposed Novelty

To maintain strict scientific precision, the manuscript must separate what our experiments **demonstrate** from what is **proposed architectural novelty** or **unvalidated scope**:

- **Experimentally Demonstrated Contribution (Phases 2.5–5):**
  1. **Conventional multi-agent collaboration amplifies clean-case FPs** on single-file Python/JS benchmarks (`0.9375` clean-case FPR in Phase 3; `0.9583` in Phase 4, vs. `0.8958` and `0.9167` for `Qwen3.5-4B` alone).
  2. **Deterministic evidence gating (`verifier_v2_5`) sharply reduces clean-case FPR and raises precision** without tuning on evaluation sets: Phase 3 clean-case FPR drops to `0.0000` (`p = 1.45e-4` vs. `A`, `p = 1.91e-6` vs. `B`; F1 `0.9001`), and Phase 4 clean-case FPR drops to `0.0417` (`p = 2.22e-16` vs. `A`, `p = 5.55e-17` vs. `B`; F1 `0.9227`, 3-trial exact consistency `119/120`).
  3. **Component-level ablation effects** (Phases 2.5 and 2.7) and **subgroup separation** (Phase 4: `n=108` single-file application-suite cases achieve `0.9667` F1 vs. `0.6296` F1 on `n=12` `PyCQA/bandit`-derived cases).
- **Proposed Novelty / Unvalidated Scope (Not Claimed as Proven):**
  1. **Multi-file / production-system generalization:** All evaluated benchmarks (`n=40` in Phase 3; `n=120` in Phase 4) are **self-contained single-file modules (`10–50` lines)** organized into domain-themed application suites (`phase4_api_js`, `phase4_auth_py`, etc.), **not** multi-file enterprise repositories or production systems.
  2. **Cross-model generality:** Main Phase 3 and Phase 4 evaluations test `Qwen3.5-4B` locally; effectiveness with other LLM families or larger frontier models is not established by the main Phase 3–4 tables.
  3. **Hybrid SAST pre-seeding (`verifier_v2_6` roadmap):** Recovering model-omission FNs (`p4_py_01`, `p4_py_04`, `p4_py_08`) via deterministic SAST candidate seeding is proposed in [future_verifier_improvements.md](experiments/research_phase5/future_verifier_improvements.md), not implemented or tested.
