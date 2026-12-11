# Reproducibility Notes (Stage 5C Publication Package)

**Baseline Commit:** `e98442dd075846e89b511f7af520b6df07596202` (`main`)  
**Frozen Verifier Commit:** `f475803` (`coordinator/verifier_v2_5/`)

## 1. Environment & Dependencies

- **Python Environment:** `.\.venv\Scripts\python.exe` (standard library only required for Phase 5 audit scripts and `paper/scripts/generate_figures_and_tables.py`: `json`, `csv`, `math`, `statistics`, `pathlib`, `xml.sax.saxutils`).
- **No external plotting libraries required:** All 7 figures in `paper/figures/` are deterministic vector SVGs generated directly from committed JSON results.

## 2. Reproducing Audits, Figures, and Tables

Run the following commands from the repository root (`<repo-root>`):

```powershell
# 1. Cross-phase dataset independence audit (302 cases, 28 pairs)
.\.venv\Scripts\python.exe experiments\research_phase5\audit_cross_phase_datasets.py

# 2. Phase 3 & Phase 4 independent recalculation + subgroup audit
.\.venv\Scripts\python.exe experiments\research_phase5\audit_phase3_phase4.py

# 3. Regenerate all 7 SVG figures and 7 CSV/Markdown tables
.\.venv\Scripts\python.exe paper\scripts\generate_figures_and_tables.py
```

## 3. Source Data Provenance

| Output Directory | Source Committed Artifacts |
| --- | --- |
| `paper/figures/` | `cross_phase_dataset_independence.json`, `phase3_phase4_independent_recalculation.json`, `phase2_5_aggregated_results.json`, `phase2_7_aggregated_results.json` |
| `paper/tables/` | Same committed JSONs + `phase5_error_root_cause_analysis.md` |
| `paper/manuscript.md` | Grounded exclusively in Stage 5A (`b60b884`), Stage 5B (`246c512`, `e98442d`), and frozen Phase 2.5–4 JSONs |
