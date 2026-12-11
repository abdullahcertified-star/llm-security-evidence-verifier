# Phase 7 Controlled Manuscript Revision Report

**Repository:** `https://github.com/abdullahcertified-star/evidence-grounded-vulnerability-detection`  
**Base Commit:** `d96a410` (`main`) — *(no commits or pushes performed in Phase 7)*  
**Integrity Record:** [phase7_file_integrity_report.json](experiments/research_phase7/phase7_file_integrity_report.json)

## 1. Summary of Manuscript Changes
Implemented all approved revisions from [phase6_manuscript_revision_plan.md](experiments/research_phase6/phase6_manuscript_revision_plan.md) in [manuscript.md](paper/manuscript.md) and [references.bib](paper/references.bib):
- Reframed §1, §3, and §4 to explicitly acknowledge that hybrid LLM + static verification is established (*GPTScan*, *LLift*, *IRIS*, *RepoAudit*, *LATTE*, *FuzzSlice*) and anchored our contribution on multi-agent FP amplification + zero-LLM deterministic gating over a quantized 4B local model (`Qwen3.5-4B` `Q4_K_M`).
- Added exact hardware/quantization/seed details (`AMD Radeon RX 580 8GB`, `llama.cpp b13019` Vulkan, `Q4_K_M`, `context_length: 8192`, `max_tokens: 1024`, `seeds=[42,43,44]`, `second_model_family.available: False`) and prototype/post-hoc boundaries in §6.1, §7.2, and §15.
- Integrated the `n = 120` 5-configuration Phase 4 ablation in §10 and Phase 4 per-language totals in §8.

## 2. Modified Files (`paper/` only)
- `paper/manuscript.md`
- `paper/references.bib`
- `paper/scripts/generate_figures_and_tables.py`
- `paper/tables/table2_main_results.csv` and `paper/tables/table2_main_results.md`
- `paper/tables/table5_ablation_study.csv` and `paper/tables/table5_ablation_study.md`
- `paper/figures/fig7_ablation_results.svg`

## 3. Generated / Regenerated Figures and Tables
Re-ran `.\.venv\Scripts\python.exe paper\scripts\generate_figures_and_tables.py` (exit code `0`), regenerating all 7 SVG figures and 7 CSV/Markdown tables. Only `table2_main_results.{csv,md}`, `table5_ablation_study.{csv,md}`, and `fig7_ablation_results.svg` changed relative to `d96a410`.

## 4. Phase 4 Ablation Integration (`n = 120`, [phase4_ablation_results.json](experiments/research_phase4/phase4_ablation_results.json))
All 5 configurations (`3` trials each) are now integrated into §10, `table5_ablation_study`, and `fig7_ablation_results.svg`:
- `V2_5_full`: `P=0.9646, R=0.8843, F1=0.9227, Clean-FPR=0.0417`
- `V2_5_ast_only`: `P=0.9620, R=0.8194, F1=0.8850, Clean-FPR=0.0417` (`-0.0377` F1)
- `V2_5_bandit_only`: `P=0.9155, R=0.3009, F1=0.4529, Clean-FPR=0.0417` (`-0.4698` F1)
- `V2_5_no_source_to_sink`: `P=0.9611, R=0.8009, F1=0.8737, Clean-FPR=0.0417` (`-0.0490` F1)
- `V2_5_no_evidence_fallback`: `P=0.9646, R=0.8843, F1=0.9227, Clean-FPR=0.0417` (`0.0000` delta)

## 5. Recall Correction Details
Standardized `B_conventional_collab` Phase 4 recall to **`0.9491`** (unrounded trial-mean `(69/72 + 68/72 + 68/72)/3 = 0.949074...` and pooled `205/216 = 0.9491`) and precision to `0.5355 ± 0.0114` (pooled `0.5352`) in §8 and `table2_main_results.{csv,md}`, documenting the earlier `0.9490` rounded-trial-mean discrepancy.

## 6. New and Corrected References
- **Added (verified):** `li2024llift` (`10.1145/3649828`), `siddiq2024sallm` (`10.1145/3691621.3694934`), `guo2025repoaudit` (`arXiv:2501.18160`), `liu2025latte` (`10.1145/3711816`).
- **Corrected (verified):** `harnessing2025llm` updated with authors `Karl Tamberg` and `Hayretdin Bahşi`, *IEEE Access*, Vol. 13, pp. 29698–29717 (`10.1109/ACCESS.2025.3541146`).

## 7. Statistical Consistency Checks
- Independent units remain `n = 40` (Phase 3) and `n = 120` (Phase 4) distinct cases; all `5` (P3) and `24` (P4) failed LLM calls remain in denominators; case-level Wilson 95% CIs and exact paired sign tests are unchanged.

## 8. Reproducibility Validation
- `generate_figures_and_tables.py` exited `0`; `7` SVGs parsed as valid XML; `17` BibTeX keys matched `17` cited keys (`0` missing, `0` uncited); all `7` tables and `7` figures are referenced in `manuscript.md`.

## 9. Git Status and Protected-File Integrity Checks
- All `16` snapshotted protected files (`verifier_v2_5/`, Phase 3–4 raw/aggregated/ablation/manifest JSONs, Phase 5–6 JSONs/plans) have identical before/after SHA-256 hashes (`protected_files_modified: []`).
- `git status --short` shows only approved `paper/` modifications alongside untracked `experiments/research_phase6/` and `experiments/research_phase7/`.

## 10. Remaining Issues Before Publication Formatting
- Formatting `paper/manuscript.md` into the target venue's LaTeX/PDF template (e.g., `IEEEtran` for **LLM4Code** or ACM `sigconf` for **ASE NIER**) and verifying the active CFP deadline.

---

## Final Decision
**`PASS`** — All approved revisions completed and validated with zero modifications to protected research artifacts.
