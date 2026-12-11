# Phase 8 Independent Scientific Manuscript Audit Report

**Repository:** `https://github.com/abdullahcertified-star/evidence-grounded-vulnerability-detection`  
**Audit Scope:** Audit-only verification of revised `paper/manuscript.md`, `paper/references.bib`, `paper/scripts/generate_figures_and_tables.py`, `paper/tables/`, and `paper/figures/` against frozen Phase 1–5 raw outputs.  
**Independent Verification Output:** [phase8_metric_verification.json](experiments/research_phase8/phase8_metric_verification.json)  
**Issue Register:** [phase8_issue_register.csv](experiments/research_phase8/phase8_issue_register.csv)

## 1. Executive Summary
An independent audit from raw per-trial records confirms **zero numerical discrepancies** across Phase 3 (`n = 40`: 20 Python, 20 JavaScript; 24 vulnerable, 16 clean; 3 trials), Phase 4 (`n = 120`: 60 Python, 60 JavaScript; 72 vulnerable, 48 clean; 3 trials), and the 5-configuration Phase 4 ablation (`n = 120`). All `17` BibTeX entries resolve cleanly with verified metadata, all `7` SVG figures are valid XML, and `0` protected Phase 1–6 files were modified (`protected_changed: []`). Only `2` Moderate and `2` Minor issues remain (`0` Critical, `0` Major).

## 2. Numerical Verification
Recalculated directly from `phase3_raw_results.json`, `phase4_raw_results.json`, `phase3_dataset_manifest.json`, and `phase4_dataset_manifest.json`:
- **Phase 3 (`n = 40`, 20 Py / 20 JS, 24 vuln / 16 clean, `5` failed calls preserved):** All values for `A_qwen_only`, `B_conventional_collab`, `C_evidence_v2_4`, and `D_evidence_v2_5` in `manuscript.md` §8 and `table2_main_results.md` match `phase8_metric_verification.json`.
- **Phase 4 (`n = 120`, 60 Py / 60 JS, 72 vuln / 48 clean, `24` failed calls preserved):**
  - `B_conventional_collab` unrounded trial-mean recall = **`0.9491`** (`± 0.0080`), pooled = `205/216 = 0.9491`, unrounded trial-mean precision = `0.5355` (`± 0.0114`, pooled `0.5352`), F1 = `0.6846` (`± 0.0081`), Clean FPR = `0.9583` (`± 0.0208`) — **exact match** with `manuscript.md` §8 and `table2_main_results.md`.
  - `C_qwen_v2_5` Precision = `0.9646`, Recall = `0.8843`, F1 = `0.9227`, Clean FPR = `0.0417`, exact 3-trial consistency = `119/120` (vs. `98/120` for `A`, `87/120` for `B`).

## 3. Statistical Methodology Audit
- Distinct files (`n = 40` in P3, `n = 120` in P4) are properly used as independent units for bounded Wilson 95% CIs (`D_evidence_v2_5` P3 recall `[0.6900, 0.9566]`, clean any-FP `[0.0000, 0.1936]`; `C_qwen_v2_5` P4 recall `[0.7958, 0.9426]`, clean any-FP `[0.0115, 0.1398]`) and exact two-sided paired sign tests (`p <= 1.45e-4` in P3, `p <= 2.22e-16` in P4).
- All failed LLM calls (`5` in P3, `24` in P4) are retained in denominators.

## 4. Ablation and Figure Audit
- All 5 configurations in `phase4_ablation_results.json` (`V2_5_full` F1 `0.9227`, `V2_5_ast_only` `0.8850`, `V2_5_bandit_only` `0.4529`, `V2_5_no_source_to_sink` `0.8737`, `V2_5_no_evidence_fallback` `0.9227`) appear accurately in `manuscript.md` §10, `table5_ablation_study.md`, and `fig7_ablation_results.svg`, with honest reporting of `evidence_fallback`'s `0.0000` delta.
- All `7` SVGs parse as valid XML with matching titles and captions (`P8-02` notes clarifying in §10 that Figure 7 plots Phase 4 `n = 120` only).

## 5. Literature and Citation Audit
- All `17` BibTeX entries in `paper/references.bib` (including *GPTScan*, *LLift*, *IRIS*, *RepoAudit*, *LATTE*, *SALLM*, *FuzzSlice*, *SecLLMHolmes*, and Tamberg & Bahşi `harnessing2025llm`) have verified authors, titles, venues, years, and DOIs/URLs, and every citation in `manuscript.md` resolves (`0` missing, `0` uncited).

## 6. Novelty and Contribution Assessment
- The manuscript explicitly credits prior hybrid LLM+static verifiers (*GPTScan*, *LLift*, *IRIS*, *RepoAudit*) and does **not** claim "first-of-its-kind", multi-file auditing, cross-model generalization, standalone SAST replacement, or production readiness.
- Defensible contribution remains accurately focused on multi-agent FP amplification + zero-LLM deterministic post-hoc gating of a quantized 4B local model (`Qwen3.5-4B` `Q4_K_M`).

## 7. Limitations & Methodology Audit
- Section 15 explicitly covers all required limitations (`Qwen3.5-4B Q4_K_M`, `10–50` line single-file snippets, Python/JS only, post-hoc recall ceiling, non-production prototype, small sample power).
- Minor methodology gap (`P8-01`): §6.1 should explicitly add one sentence stating that verified outputs pass to the developer/orchestration layer for **human review** and do **not** constitute runtime exploit validation.

## 8. Reproducibility and Integrity Assessment
- `protected_changed: []` across all `16` Phase 1–6 protected files.
- `git status --short` confirms only Phase 7's approved `paper/` edits and Phase 6–8 audit directories exist; nothing was committed or pushed.

## 9. Publication Risks & Venue Readiness
- **LLM4Code Workshop (ICSE):** Ready for venue formatting (`IEEEtran`, 4–8 pages).
- **ASE NIER Track:** Ready for venue formatting (ACM `sigconf`, 4 pages + 2 pages Data Availability/Refs).
- **Information and Software Technology (IST — Short Communications):** Viable journal option after Elsevier formatting (Highlights, Graphical Abstract, CRediT, Data Availability).
- *(No acceptance probability or guarantee is claimed for any venue.)*

## 10. Recommended Corrections (Prioritized)
1. **Moderate (`P8-01`):** Add explicit human-review and non-exploit-validation sentence in §6.1 during venue formatting.
2. **Moderate (`P8-02`):** Clarify in §10 prose that Figure 7 plots Phase 4 (`n = 120`) ablations.
3. **Minor (`P8-03`):** Sync `README.md` `B_conventional_collab` recall to `0.9491` when committing.
4. **Minor (`P8-04`):** Render into target venue LaTeX/PDF template and verify active CFP deadlines.

---

## 11. Final Decision
**`PASS`** — No critical or major scientific issues remain (`0` Critical, `0` Major, `2` Moderate, `2` Minor). The manuscript is scientifically consistent with all frozen experimental evidence and ready for venue-specific LaTeX/PDF formatting.
