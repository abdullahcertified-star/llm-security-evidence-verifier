# Phase 5 Cross-Phase Dataset Independence Audit

**Baseline Commit:** `675b74e` (`main`)  
**Audit Script:** [audit_cross_phase_datasets.py](experiments/research_phase5/audit_cross_phase_datasets.py)  
**Machine-Readable Output:** [cross_phase_dataset_independence.json](experiments/research_phase5/cross_phase_dataset_independence.json)

## 1. Executive Summary

An automated cross-phase audit across all 8 historical dataset snapshots from Phase 1 through Phase 4 (`302` total cases, `28` pairwise phase comparisons) confirms:

- **Zero exact filename overlaps** (`total_filename_overlaps: 0`)
- **Zero SHA-256 content-hash overlaps** (`total_sha256_overlaps: 0`)
- **Zero normalized-code overlaps** (`total_normalized_code_overlaps: 0`)
- **Two token-Jaccard near-duplicates (`>= 0.85`)** across all 28 phase pairs (`total_near_duplicates_ge_0_85: 2`), both involving small Python patterns in Phase 2.1 vs. Phase 2.3 and Phase 2.1 vs. Phase 4.

Repository provenance (`PyCQA/bandit` and `semgrep/semgrep-rules`) is shared across multiple early and later phases, but every case uses a distinct source file and distinct normalized code.

## 2. Phase-by-Phase Dataset Inventory

| Phase Dataset | Total Cases | Vulnerable | Clean | Provenance / Source Groups |
| --- | ---: | ---: | ---: | --- |
| `Phase_1` | 32 | 20 | 12 | `unknown: 32` |
| `Phase_2` | 30 | 20 | 10 | `PyCQA/bandit: 10`, `semgrep/semgrep-rules: 20` |
| `Phase_2_1` | 24 | 16 | 8 | `PyCQA/bandit: 10`, `semgrep/semgrep-rules: 14` |
| `Phase_2_3` | 24 | 16 | 8 | `PyCQA/bandit: 7`, `semgrep/semgrep-rules: 17` |
| `Phase_2_5` | 16 | 10 | 6 | `PyCQA/bandit: 5`, `phase2_5_clean_controls: 6`, `semgrep/semgrep-rules: 5` |
| `Phase_2_6_2_7` | 16 | 10 | 6 | `PyCQA/bandit: 5`, `phase2_6_clean_controls: 6`, `phase2_6_independent_js: 5` |
| `Phase_2_8_3` | 40 | 24 | 16 | `PyCQA/bandit: 2`, `phase3_app_js: 12`, `phase3_app_py: 10`, `phase3_clean_js: 8`, `phase3_clean_py: 8` |
| `Phase_4` | 120 | 72 | 48 | `PyCQA/bandit: 12`, `phase4_api_js: 26`, `phase4_auth_py: 10`, `phase4_cli_py: 10`, `phase4_config_js: 9`, `phase4_data_py: 11`, `phase4_dom_js: 8`, `phase4_web_py: 17`, `phase4_worker_js: 17` |
| **Total** | **302** | **188** | **114** | — |

## 3. Near-Duplicate Findings (`Jaccard >= 0.85`)

Across all `28` pairwise comparisons:

1. **`Phase_2_1` vs. `Phase_2_3`:** `p21_py_08_urlopen_ssrf` vs. `p23_py_07_dynamic_urllib` (token Jaccard `0.8627`)
2. **`Phase_2_1` vs. `Phase_4`:** `p21_py_07_xml_etree` vs. `p4_py_11_xml_celem` (token Jaccard `0.9259`)

Neither Phase 3 (`Phase_2_8_3`) nor Phase 4 (`Phase_4`) has any exact filename, SHA-256, or normalized-code overlap with any prior phase, and Phase 3 has zero near-duplicates (`>= 0.85`) with any other phase.

## 4. Repository vs. Case Independence

- **Case-level independence:** Verified across all 8 phases (0 exact or normalized duplicates; only 2 token-level near-duplicates out of 302 cases).
- **Repository-level independence:** Early phases (`Phase_2` through `Phase_2_6_2_7`) draw heavily from `PyCQA/bandit` and `semgrep/semgrep-rules`. By contrast, `Phase_2_8_3` (Phase 3) draws 38/40 cases from dedicated application/clean suites (`2/40` `PyCQA/bandit`), and `Phase_4` draws 108/120 cases from 8 independent application/clean suites (`12/120` `PyCQA/bandit`).
- **Implication for publication:** Main generalization claims should explicitly distinguish between the independent application suites (`n = 108` in Phase 4) and the `PyCQA/bandit`-derived subset (`n = 12` in Phase 4).
