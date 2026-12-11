# Reproducibility Package — Evidence-Grounded Verification for LLM Vulnerability Detection

This directory documents how to reproduce all Phase 5 audits, metric recalculations, statistical analyses, figures, and tables from the frozen Phase 1–4 artifacts without modifying historical inputs.

## 1. Environment and Dependency Versions

Verified in the repository virtual environment (`.venv`):

- **Python:** `3.14.7`
- **Core Verifier & Experiment Dependencies:**
  - `bandit==1.9.4` (Python static security analyzer)
  - `esprima==4.0.1` (JavaScript AST parser)
  - `httpx==0.29.0` (local LLM endpoint client)
  - `pydantic==2.14.4` (structured finding & verifier schemas)
- **Phase 5 Audit & Figure/Table Generation:** Uses Python standard library only (`json`, `csv`, `math`, `statistics`, `pathlib`, `xml.sax.saxutils`). No external plotting packages are required.

## 2. Model and Verifier Configuration

- **Primary Evaluated LLM:** Local `Qwen3.5-4B` (accessed via local inference server; no external API keys or credentials stored in the repository).
- **Frozen Primary Verifier:** `coordinator/verifier_v2_5/` (frozen at commit `f475803` prior to Phase 3 and Phase 4).
  - Python engine (`coordinator/verifier_v2_5/python_engine.py`): Python `ast` sink/guard checks + category-mapped, guard-aware `Bandit` corroboration excluding informational rules (`B101`, `B401`–`B408`, `B410`, `B603`).
  - JavaScript engine (`coordinator/verifier_v2_5/js_engine.py`): `esprima` AST parsing with ES2020 fallback, sink/guard checks, and lightweight source-to-sink variable tracking.

## 3. Dataset Manifests and Licensing

All source datasets remain frozen in their respective phase directories:

- **Phase 3 (`n = 40`):** `experiments/research_phase2_8/phase3_dataset_manifest.json` (`38` `MIT`, `2` `Apache-2.0` from `PyCQA/bandit`).
- **Phase 4 (`n = 120`):** `experiments/research_phase4/phase4_dataset_manifest.json` (`108` `MIT`, `12` `Apache-2.0` from `PyCQA/bandit`).
- **Prior Phases (1–2.7):** Preserved under `experiments/research_phase1/` through `experiments/research_phase2_7/`.
- **Redistribution & Privacy:** Third-party `Apache-2.0` (`PyCQA/bandit`) and `MIT` suite files retain their original license attribution in the manifests. No secrets, API keys, credentials, or private user paths are included in this package.

## 4. Audit, Metric Recalculation, and Figure/Table Reproduction Commands

Run all commands from the repository root:

```powershell
# 1. Cross-phase dataset independence audit (302 cases, 28 pairwise comparisons)
.\.venv\Scripts\python.exe experiments\research_phase5\audit_cross_phase_datasets.py

# 2. Independent Phase 3 & Phase 4 recalculation, Wilson 95% CIs, and subgroup breakdown
.\.venv\Scripts\python.exe experiments\research_phase5\audit_phase3_phase4.py

# 3. Regenerate all 7 SVG figures and 7 CSV/Markdown tables in paper/
.\.venv\Scripts\python.exe paper\scripts\generate_figures_and_tables.py
```

Expected outputs:
- `experiments/research_phase5/cross_phase_dataset_independence.json` (`0` exact filename, SHA-256, or normalized-code overlaps).
- `experiments/research_phase5/phase3_phase4_independent_recalculation.json` (`p3_discrepancies: []`, `p4_discrepancies: []`).
- `paper/figures/*.svg` (7 valid SVG files) and `paper/tables/*.{csv,md}` (14 files).

## 5. Experiment Runners (Historical Reference)

Original Phase 3 and Phase 4 evaluation runs are recorded in:
- `experiments/research_phase3/` (`phase3_raw_results.json`, `phase3_run_manifest.json`)
- `experiments/research_phase4/` (`phase4_raw_results.json`)

All failed LLM calls (`5` in Phase 3; `24` in Phase 4) are preserved in raw logs and scored under the frozen protocol.

## 6. Limitations and Known Failures

- **Single-file scope:** Evaluated benchmarks consist of self-contained Python/JavaScript modules (`10–50` lines), not multi-file production repositories.
- **Single primary model:** Main Phase 3 and Phase 4 evaluations test local `Qwen3.5-4B` only.
- **Known `verifier_v2_5` failures (frozen, unpatched):** `2` clean-control JavaScript FPs (`p4_clean_js_15_path_startswith`, `p4_clean_js_24_settimeout_fn`) and `5` verifier-dropped FN cases (`p4_js_06_nested_sqli`, `p4_js_13_new_function`, `p4_py_06_pytorch_load`, `p4_py_09_telnetlib`, `p4_py_10_unverified_ctx`), alongside `3` LLM recall omissions (`p4_py_01_os_spawn`, `p4_py_04_popen_wrap`, `p4_py_08_ssl_ver`) and `1` mixed case (`p4_py_07_shelve_open`).
