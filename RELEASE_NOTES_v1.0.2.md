# Release `v1.0.2` — Phase 23 Reconciliation, Deterministic Baselines & Corrected Manuscript

**Repository:** `https://github.com/abdullahcertified-star/llm-security-evidence-verifier`  
**Author:** Muhammad Abdullah Rashid (`Independent Researcher, Faisalabad, Pakistan`; ORCID: `https://orcid.org/0009-0000-7692-7150`)  
**Zenodo Concept & Version DOIs:** Concept DOI `10.5281/zenodo.25100488` (parent DOI for all versions); see the Zenodo version list under the concept record for the `v1.0.2` Version DOI. Prior snapshot `v1.0.1` (`10.5281/zenodo.25100489`, predating Phase 23 analyses) remains unchanged.  
**License:** `Apache-2.0` (`LICENSE`, `NOTICE`) with preserved `MIT` (`163` dataset files) and `PyCQA/bandit` `Apache-2.0` (`51` dataset files) terms ([`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)).

---

## Summary of `v1.0.2` Additions & Updates

All frozen `coordinator/verifier_v2_5/` code (`f475803`), Phase 1–4 datasets and raw experimental logs, historical `paper/` (`v1.0.0`/`v1.0.1`) files, and published `v1.0.1` materials remain untouched. Additions and updates in `v1.0.2` comprise:

1. **Phase 23 Statistical Reconciliation & CI Audit (`experiments/research_phase23/`):**
   - Unique-file two-sided exact binomial paired tests (`clean_any_fp`: Phase 3 `b = 16, c = 0, p = 3.05e-5`; Phase 4 `b = 46, c = 0, p = 2.84e-14`; `at-least-one-trial` vulnerable coverage: Phase 4 `b = 5, c = 0, p = 0.0625`).
   - Exact permutation Wilcoxon signed-rank FP-volume tests (`A` vs. `B` on unique clean files: Phase 3 exploratory `n_nonzero = 9, W+ = 45.0, p = 0.0039`; Phase 4 `n_nonzero = 20, W+ = 210.0, p = 1.91e-6`).
   - Phase 4 recall shift (`-0.0509`, 95% t-CI `[-0.1107, +0.0088]`, exact Wilcoxon `n_nonzero = 8, p = 0.0781`, non-significant) and separation of `n = 3` seed t-CIs from unique-file Wilson 95% CIs (`phase23_ci_audit.py`).

2. **Deterministic Analyzer Baselines & Subgroup Analysis:**
   - `Bandit` standalone (`[category]` `0.4742`, `[file]` `0.5200` on Phase 4 `n = 120`; `0.4304` on `n = 108` app-suite-only), `Semgrep 1.189.0 --config p/default` (`[file]`: `0.7692` Phase 3, `0.6842` Phase 4, `0.7010` Phase 4 app-suite-only), standalone `v2.5` AST without LLM (`[category]`: `0.9130` Phase 3, `0.8788` Phase 4 capturing `79.1%` of `C`'s F1 gain over `A`, below the pre-specified `80%` threshold; `0.9573` on `n = 108` app-suite-only), and `>= 2/3` majority-vote `A`/`B`.
   - Exact low-power paired binary comparisons between `C_qwen_v2_5` (`3`-trial pooled F1 `0.9667`) and standalone `v2.5` AST (single deterministic run F1 `0.9573`; different aggregation bases, not directly compared) on `n = 108` app-suite files (`coverage 58/60 vs 56/60, b = 2, c = 0, p = 0.5000`; `clean any-FP 2/48 vs 1/48, b = 1, c = 0, p = 1.0000`; low power, does not establish equivalence; undocumented suite-provenance caveat).

3. **Exploratory Second-Model Evaluation (`llama3.2:3b` via Ollama):**
   - Phase 4 evaluation (`n = 120`, seeds `[42, 43, 44]`) with frozen `verifier_v2_5`: all-call F1 shifts from `0.5569` (`A`, Pass 1 only; `29/360` fails kept) / `0.5200` (`B`, Pass 1 + Pass 2; `62/720` fails across `55/360` distinct file-trials kept) to `0.8284` (`C`, P1+P2; `clean_any_fp = 2/48`; `C` gained `18` Pass-2 TPs and lost `15` Pass-1 TPs; Pass-1-only gating check `TP = 138`; below standalone `v2.5` AST `0.8788`).

4. **Public Corrected Manuscript & Synchronized Docs (`paper_v1_0_2/`, `README.md`, `CITATION.cff`):**
   - Adds [`paper_v1_0_2/`](paper_v1_0_2/) containing the corrected manuscript source files (`manuscript.md`, `manuscript.tex`, `manuscript_ist.html`), final rebuilt 15-page PDF (`manuscript_final.pdf`), `highlights.txt`, `references.bib`, `README_SNAPSHOT_NOTE.md`, and updated `figures/`, leaving `paper/` (`v1.0.0`/`v1.0.1`) completely untouched.
   - Updates `README.md` and `CITATION.cff` (`version: "1.0.2"`, Concept DOI `10.5281/zenodo.25100488` retained; see the Zenodo version list for the `v1.0.2` Version DOI).
   - **Manuscript Data Availability Snapshot Note:** The Data Availability section in this snapshot's manuscript predates the `v1.0.2` Version DOI, because that DOI cannot exist before release. Cite the Concept DOI `10.5281/zenodo.25100488`, which always resolves to the latest version, and see the Zenodo version list for the `v1.0.2` Version DOI.

---

## Byte-Identical Archival Record & Machine-Specific Paths Note

The `16` scripts, outputs, and logs in [`experiments/research_phase23/`](experiments/research_phase23/) are included byte-for-byte identically to their original execution records (excluding `0`-byte `semgrep_p3.err` and `semgrep_p4.err`, `__pycache__/`, `backup_before_step3/`, and draft `v1.0.2_prep/`):
- **Machine-Specific Local Paths:** Hardcoded `D:\qwen` workspace paths appear in [`recompute_stats_part1.py`](experiments/research_phase23/recompute_stats_part1.py) (`line 29`), [`run_baselines_part2.py`](experiments/research_phase23/run_baselines_part2.py) (`line 22`), [`phase23_full_reconciliation.py`](experiments/research_phase23/phase23_full_reconciliation.py) (`line 40`), [`semgrep_p3.json`](experiments/research_phase23/semgrep_p3.json) (`27` result `"path"` entries), and [`semgrep_p4.json`](experiments/research_phase23/semgrep_p4.json) (`76` result `"path"` entries). These paths are preserved unmodified as exact records of the original local runs; update `PRIV` in those three Python scripts to point to your local checkout if re-running them outside the original machine.
