# Release `v1.0.1` — Zenodo-Ready Citable Research Artifact

**Repository:** `https://github.com/abdullahcertified-star/llm-security-evidence-verifier`  
**Author:** Muhammad Abdullah Rashid (`Independent Researcher, Faisalabad, Pakistan`; ORCID: `https://orcid.org/0009-0000-7692-7150`)  
**Release Date:** `2026-12-11`  
**License:** `Apache-2.0` (`LICENSE`, `NOTICE`) with preserved `MIT` (`163` dataset files) and `PyCQA/bandit` `Apache-2.0` (`51` dataset files) terms ([`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md))

---

## Summary of `v1.0.1`

- Adds finalized `date-released: 2026-12-11` and `version: 1.0.1` in [`CITATION.cff`](CITATION.cff) and [`CITATION.bib`](CITATION.bib) for automated Zenodo DOI archiving.
- Preserves all **`554`** baseline research files, frozen `EvidenceVerifier v2.5` (`coordinator/verifier_v2_5/`), Phase 3 (`n = 40`) & Phase 4 (`n = 120`) datasets and raw logs, and Phase 5–8 independent audits completely unchanged from `v1.0.0`.

## Verified Experimental Highlights

- **Phase 3 (`n = 40`, 3 trials):** Clean-case FPR drops from `0.8958` (`A_qwen_only`) and `0.9375` (`B_conventional_collab`) to **`0.0000`** (`D_evidence_v2_5`, `p <= 1.45e-4`), reaching **`0.9001`** F1 (`Recall 0.8750`, `Precision 0.9268`).
- **Phase 4 (`n = 120`, 3 trials):** Clean-case FPR drops from `0.9167` (`A`) and `0.9583` (`B`) to **`0.0417`** (`C_qwen_v2_5`, `p <= 2.22e-16`), reaching **`0.9227`** F1 (`Precision 0.9646`, `Recall 0.8843`, `119 / 120` 3-trial consistency).
- **Phase 4 Ablation (`n = 120`):** `V2_5_full` `0.9227` F1 (`V2_5_ast_only` `0.8850`, `V2_5_no_source_to_sink` `0.8737`, `V2_5_bandit_only` `0.4529`).
- **Scope & Limitations:** Research prototype evaluating local `Qwen3.5-4B` (`Q4_K_M`) on single-file Python/JS snippets (`10–50` lines); post-hoc verification cannot recover LLM omissions, performs no runtime exploit validation, and requires human security review.
