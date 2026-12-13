# Evidence-Grounded Verification for Reducing False Positives in LLM-Based Software Vulnerability Detection

**Repository:** `https://github.com/abdullahcertified-star/llm-security-evidence-verifier`  
**Author:** Muhammad Abdullah Rashid (`Independent Researcher, Faisalabad, Pakistan`) — **ORCID:** [0009-0000-7692-7150](https://orcid.org/0009-0000-7692-7150)  
**License:** Original research code, documentation, and `demo_app` / Phase 1 repository files are distributed under **Apache License, Version 2.0** ([`LICENSE`](LICENSE), [`NOTICE`](NOTICE)); `163` curated benchmark files retain **`MIT`** terms and `51` `PyCQA/bandit` examples retain upstream **`Apache-2.0`** attribution ([`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)). Note: as documented in the manuscript, the `32` `Phase_1` cases (`unknown:32`) have unestablished source, authorship, and selection history.

> **Research Prototype & Responsible-Use Boundaries:**
> - **Experimental Prototype:** This repository presents an empirical research prototype, not a production-ready security scanner.
> - **Evaluated LLMs:** Primary evaluations test a local community `"Uncensored-Aggressive"` fine-tune of `Qwen3.5-4B` (`HauhauCS/Qwen3.5-4B-Uncensored-HauhauCS-Aggressive`, `Q4_K_M`), supplemented by a separately reported exploratory `llama3.2:3b` (`3B Q4` via Ollama) check on Phase 4. Cross-model generalization to larger or proprietary LLMs is not established.
> - **Post-Hoc Verification Boundary:** `EvidenceVerifier v2.5` ([`coordinator/verifier_v2_5/`](coordinator/verifier_v2_5/)) deterministically verifies LLM-proposed findings without invoking any LLM; it **cannot recover vulnerabilities that the detection model never proposes**, and standalone `v2.5` AST captures `79.1%` of `C`'s Phase 4 F1 gain over `A` (just under a pre-specified `80%` threshold) without an LLM.
> - **No Runtime Exploit Validation:** No dynamic exploitation, payload execution, or runtime confirmation is performed or claimed.
> - **Human Security Review Required:** Designed to support analyst triage; does **not** operate autonomously or replace human security review or standalone SAST analyzers.
> - **Public vs. Private Dataset Scope:** This clean public repository contains **`248`** included benchmark/demo source files (`163` curated `MIT`, `51` `PyCQA/bandit` `Apache-2.0`, and `34` `Phase 1` / `demo_app` repository files — including **100%** of **Phase 3 (`n = 40`)**, prepared in freeze commit `f475803`, and **Phase 4 (`n = 120`)**, evaluated after verifier freeze). The `32` `Phase_1` cases (`unknown:32`) have unestablished source, authorship, and selection history; for Phases 2–4 application suites and clean controls, suite authorship, label validation, and pre/post-verifier edit history are undocumented in available project records, and independent dataset construction is not claimed. It intentionally omits **`56`** historical third-party `semgrep/semgrep-rules` files (`Semgrep Rules License v1.0`), which remain preserved in the private archival research repository.

---

## 1. Research Objective & Questions

Large Language Models (LLMs) often emit high false-positive rates on clean code (`0.8958` in Phase 3; `0.9167` in Phase 4 for single-pass `Qwen3.5-4B`, where binary `clean_any_fp` is already `1.0000`). Unverified multi-agent collaboration (`B_conventional_collab`) further **amplifies clean-case false-positive volume** (`48 -> 62` in Phase 3; `139 -> 163` in Phase 4) and increases trial-mean clean-case FPR (`0.9375` in Phase 3; `0.9583` in Phase 4).

We evaluate whether frozen, deterministic, zero-LLM evidence gating (`EvidenceVerifier v2.5`) eliminates multi-agent FP volume amplification while preserving useful recall on single-file Python and JavaScript modules (`10–50` lines), addressing **RQ1–RQ6**: multi-agent FP volume amplification (`RQ1`), deterministic FPR suppression (`RQ2`), trial consistency (`RQ3`), ablation and deterministic-analyzer attribution (`RQ4`), application-suite vs. scanner-snippet subgroups (`RQ5`), and error root causes (`RQ6`).

---

## 2. System Architecture & `EvidenceVerifier v2.5`

![System Architecture and Deterministic Verification Workflow](paper/figures/fig1_architecture_workflow.svg)

Candidate JSON findings (`category`, `file_path`, `line`, `cwe`, `evidence`) from `Qwen3.5-4B` are routed through [`LanguageAwareVerifierV2_5`](coordinator/verifier_v2_5/router.py) to deterministic **Python** (`python_engine.py`, `ast`) and **JavaScript** (`js_engine.py`, `esprima` with ES2020 fallback) engines:
1. Workspace boundary & syntax validation.
2. Canonical category mapping (`normalize_category_v2_5`).
3. Recognized safe-code guard suppression (`guard_hit`: parameterized SQL, `weights_only=True`, global `/.../g` sanitization, `.startsWith` path constraints).
4. Positive corroboration via AST sink + intra-procedural source-to-sink tracking OR category-matched non-informational `Bandit` rules (excluding informational or low-signal rules `B101`, `B401`–`B408`, `B410`, `B603`). Uncorroborated predictions are dropped as `inconclusive`.

---

## 3. Experimental Setup, Principal Results & Phase 23 Extensions

- **Primary Model & Runtime:** `HauhauCS/Qwen3.5-4B-Uncensored-HauhauCS-Aggressive` (`Q4_K_M`, local `llama.cpp b13019` Vulkan on AMD Radeon RX 580 2048SP 8GB, `context_length: 8192`, `max_tokens: 1024`, `enable_thinking: false`, three seeded trials `42, 43, 44`). All failed LLM calls (`5` in Phase 3; `24` in Phase 4) are preserved and scored.
- **Languages & Scope:** Python and JavaScript single-file modules (`10–50` lines). Phases 1–4 (`302` total cases: `188` vulnerable, `114` clean) have `0` exact filename, SHA-256, or normalized-code overlaps across `28` pairwise checks.

| Benchmark & Configuration | Precision | Recall | F1 | Clean-Case FPR |
| --- | ---: | ---: | ---: | ---: |
| Phase 3 (`n = 40`) — `A_qwen_only` | `0.5503 ± 0.0239` | `0.9306 ± 0.0240` | `0.6911 ± 0.0126` | `0.8958 ± 0.0955` |
| Phase 3 (`n = 40`) — `B_conventional_collab` | `0.4831 ± 0.0259` | `0.9444 ± 0.0240` | `0.6390 ± 0.0243` | `0.9375 ± 0.0625` |
| Phase 3 (`n = 40`) — `D_evidence_v2_5` | `0.9268 ± 0.0240` | `0.8750 ± 0.0000` | `0.9001 ± 0.0112` | `0.0000 ± 0.0000` |
| Phase 4 (`n = 120`) — `A_qwen_only` | `0.5755 ± 0.0036` | `0.9352 ± 0.0080` | `0.7125 ± 0.0004` | `0.9167 ± 0.0000` |
| Phase 4 (`n = 120`) — `B_conventional_collab` | `0.5355 ± 0.0114` *(pooled `0.5352`)* | `0.9491 ± 0.0080` | `0.6846 ± 0.0081` | `0.9583 ± 0.0208` |
| Phase 4 (`n = 120`) — `C_qwen_v2_5` | `0.9646 ± 0.0087` | `0.8843 ± 0.0080` | `0.9227 ± 0.0084` | `0.0417 ± 0.0000` |

- **FP-Volume Amplification (`A` vs. `B` on Unique Clean Files):** Exact permutation Wilcoxon signed-rank tests confirm increased clean-code FP volume in Phase 3 (`48 -> 62`, exploratory `n_nonzero = 9`, `W+ = 45.0`, `p = 0.0039`) and Phase 4 (`139 -> 163`, `n_nonzero = 20`, `W+ = 210.0`, `p = 1.91e-6`), while binary `clean_any_fp` is already `1.0000` in single-model `A`.
- **Exact Paired Binomial Sign Tests (`clean_any_fp` on Unique Clean Files):** Phase 3 (`D_evidence_v2_5` vs. `A` and `B`, `n = 16`): `b = 16, c = 0, p = 3.05e-5`. Phase 4 (`C_qwen_v2_5` vs. `A` and `B`, `n = 48`): `b = 46, c = 0, p = 2.84e-14` (`p < 1e-10`). Note that standalone `v2.5` AST (`0/16` in Phase 3, `1/48` in Phase 4) achieves a comparable clean rate without an LLM, so these tests establish gating benefit over ungated LLM output, not over a standalone deterministic filter.
- **Recall Cost & Consistency (Phase 4):** Paired trial-mean recall shift (`A` vs. `C`, `n = 72` vulnerable files) is `-0.0509` (`95% CI [-0.1107, +0.0088]`, exact Wilcoxon `n_nonzero = 8`, `p = 0.0781`, non-significant; `at-least-one-trial` coverage `69/72` vs. `64/72`, `b = 5, c = 0, p = 0.0625`, borderline). `C_qwen_v2_5` achieves `119 / 120` identical 3-trial `(tp, fp, fn, tn)` case outcomes vs. `98 / 120` (`A`) and `87 / 120` (`B`) (failed calls retained as empty; `C` scores confirmed alerts while `A`/`B` score raw findings).
- **Phase 4 Controlled 5-Config Ablation (`n = 120`):** `V2_5_full` F1 `0.9227`, `V2_5_ast_only` `0.8850`, `V2_5_no_source_to_sink` `0.8737`, `V2_5_bandit_only` `0.4529`, `V2_5_no_evidence_fallback` `0.9227` (`0.0000` delta).
- **Subgroup Split (`C_qwen_v2_5`, Pooled 3 Trials):** Single-file application suites (`n = 108`, `MIT`, undocumented provenance — not claimed as an independent benchmark) reach F1 `0.9667` (`1.0000` Python, `0.9444` JS, clean FPR `0.0417`), whereas `PyCQA/bandit` snippets (`n = 12`) yield `0.4722` recall (`19` of `25` pooled FNs).
- **Deterministic Baselines & Exploratory `llama3.2:3b` (Phase 4, `n = 120`):** Standalone `Bandit` reaches `F1 = 0.4742` `[category]` (`0.5200` `[file]`; `0.4304` on `n = 108` app-suite-only); `Semgrep 1.189.0 --config p/default` reaches `F1 = 0.6842` `[file]` (`0.7010` on `n = 108` app-suite-only); standalone `v2.5` AST (no LLM) reaches `F1 = 0.8788` `[category]` (`79.1%` of `C`'s F1 gain over `A`, below the pre-specified `80%` threshold; Phase 4 coverage `58/72` vs `64/72`, `p = 0.0703`, not statistically significant at `0.05`). On the `108` application-suite files (undocumented provenance caveat), paired binary outcomes showed no statistically significant difference detected between `C_qwen_v2_5` (`3`-trial pooled `F1 = 0.9667`) and standalone `v2.5` AST (single-run `F1 = 0.9573`; F1 values use different aggregation bases and are not directly compared): coverage `58/60` vs `56/60`, `b=2, c=0, p=0.5000`; clean `any-FP` `2/48` vs `1/48`, `b=1, c=0, p=1.0000`; with so few discordant pairs, these tests have little power and do not establish equivalence. Exploratory `llama3.2:3b` (Ollama, `29/360` Pass-1 fails kept for `A`; `62/720` fails across `55/360` distinct file-trials kept for `B`/`C`, `n=305` unaffected file-trials) shifts all-call `F1` from `0.5569` (`A`, Pass 1 only) / `0.5200` (`B`, P1+P2) to `0.8284` (`C`, P1+P2; `clean_any_fp = 2/48`; `C` gained `18` Pass-2 TPs and lost `15` Pass-1 TPs; Pass-1-only gating check `TP = 138`; below standalone `v2.5` AST `0.8788`).

---

## 4. Known Limitations

1. Evaluates one primary quantized local 4B model (`Qwen3.5-4B Q4_K_M`), supplemented only by an exploratory `llama3.2:3b` check where `8.6%` (`62/720`) of calls failed schema validation and `C` F1 (`0.8284`) fell below standalone `v2.5` AST (`0.8788`).
2. Evaluates self-contained `10–50` line single-file Python/JS modules rather than multi-file repositories.
3. Python and JavaScript only.
4. Post-hoc recall ceiling when the LLM fails to propose a vulnerability (`p4_py_01`, `p4_py_04`, `p4_py_08`).
5. Frozen prototype errors (`2` JS clean-control FPs, `5` verifier FN cases) remain unpatched in `coordinator/verifier_v2_5/`.
6. Limited statistical power on small non-tied binary/paired counts (`b = 5` Phase 4 coverage; `n_nonzero = 8` per-file recall difference; `b = 2, c = 0` app-suite coverage; `b = 1, c = 0` app-suite clean `any-FP`).
7. Undocumented dataset provenance and label validation (whether suite authorship overlaps verifier authorship, whether any suite files were edited after seeing verifier output, and whether AI tools assisted suite creation are undetermined from available records); results should be read as an engineering evaluation on single-file snippets of incompletely documented provenance rather than as an independent benchmark.

---

## 5. Reproduction, Verification & Repository Layout

See [`PUBLIC_RELEASE_REPRODUCTION.md`](PUBLIC_RELEASE_REPRODUCTION.md) for standalone offline commands:

```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt

# 1. Independently recalculate Phase 3 & Phase 4 metrics, CIs, and subgroups
.\.venv\Scripts\python.exe experiments\research_phase5\audit_phase3_phase4.py

# 2. Regenerate historical v1.0.0/v1.0.1 SVG figures and CSV/Markdown tables
.\.venv\Scripts\python.exe paper\scripts\generate_figures_and_tables.py

# 3. Run offline verifier and demo_app test suites
.\.venv\Scripts\python.exe -m unittest tests.test_verifier tests.test_verifier_v1_1 demo_app.test_app -v
```

- **Phase 23 Reconciliation Materials (`experiments/research_phase23/`):** Contains all `16` audit scripts, baseline/Semgrep outputs, exploratory `llama3.2:3b` logs, and [`PHASE23_CHANGELOG.md`](experiments/research_phase23/PHASE23_CHANGELOG.md) added in `v1.0.2`.
  - **Machine-Specific Path Note:** To keep archival scripts and Semgrep JSON outputs byte-identical to the original runs, `recompute_stats_part1.py` (`line 29`), `run_baselines_part2.py` (`line 22`), `phase23_full_reconciliation.py` (`line 40`), `semgrep_p3.json`, and `semgrep_p4.json` retain `D:\qwen` workspace paths verbatim as machine-specific records of the original execution environment. Adjust `PRIV` in the three Python scripts to match your local checkout root if re-executing them externally.
- **Corrected Manuscript (`paper_v1_0_2/`):** Contains [`paper_v1_0_2/manuscript/manuscript.md`](paper_v1_0_2/manuscript/manuscript.md), [`manuscript.tex`](paper_v1_0_2/manuscript/manuscript.tex), [`manuscript_ist.html`](paper_v1_0_2/manuscript/manuscript_ist.html), [`manuscript_final.pdf`](paper_v1_0_2/manuscript/manuscript_final.pdf), [`highlights.txt`](paper_v1_0_2/manuscript/highlights.txt), [`references.bib`](paper_v1_0_2/references.bib), [`README_SNAPSHOT_NOTE.md`](paper_v1_0_2/README_SNAPSHOT_NOTE.md), and updated [`figures/`](paper_v1_0_2/figures/) aligned with Phase 23 results. Historical `v1.0.0`/`v1.0.1` files in [`paper/`](paper/) remain untouched; note that `paper\scripts\generate_figures_and_tables.py` regenerates the historical `v1.0.0`/`v1.0.1` figures in `paper/`, not the corrected figures in `paper_v1_0_2/figures/`.
- **Note on Excluded Phase 2 Archives:** Because `56` historical `semgrep/semgrep-rules` files are omitted under `Semgrep Rules License v1.0`, full `302`-case cross-phase disk hashing (`audit_cross_phase_datasets.py`) and `test_verifier_v2.py` require the private archive (frozen Phase 5 output `cross_phase_dataset_independence.json` is preserved verbatim).

---

## 6. Licensing, Attributions & Citation

- **Original Research Code, Docs, `demo_app` (`4` files) & Phase 1 Repository Files (`30` files):** `Apache-2.0` ([`LICENSE`](LICENSE), [`NOTICE`](NOTICE)) — `Copyright 2026 Muhammad Abdullah Rashid` (the `Phase_1` cases themselves have unestablished source provenance).
- **Curated Benchmark Datasets (`163` files across Phases 2.5–4):** `MIT` License terms preserved ([`NOTICE`](NOTICE)).
- **`PyCQA/bandit` Examples (`51` files across Phases 2 External–4):** `Apache-2.0` (`PyCQA`, commit `cc4f8e86`); `4` files carry inline §4(b) modification headers in this public export ([`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md), [`notices/BANDIT_4B_MODIFICATION_NOTICES.txt`](notices/BANDIT_4B_MODIFICATION_NOTICES.txt)).
- **Excluded Files:** See [`PUBLIC_RELEASE_EXCLUSIONS.md`](PUBLIC_RELEASE_EXCLUSIONS.md).

### Citation & Zenodo Archival

- **GitHub Repository:** [https://github.com/abdullahcertified-star/llm-security-evidence-verifier](https://github.com/abdullahcertified-star/llm-security-evidence-verifier)
- **Published `v1.0.1` Release (predates Phase 23 analyses, retained unchanged):** [https://github.com/abdullahcertified-star/llm-security-evidence-verifier/releases/tag/v1.0.1](https://github.com/abdullahcertified-star/llm-security-evidence-verifier/releases/tag/v1.0.1) — Zenodo Record: [https://zenodo.org/records/25100489](https://zenodo.org/records/25100489) (`Version DOI`: [`10.5281/zenodo.25100489`](https://doi.org/10.5281/zenodo.25100489))
- **Release `v1.0.2`:** Documented in [`RELEASE_NOTES_v1.0.2.md`](RELEASE_NOTES_v1.0.2.md) and [`V1_0_2_FILE_LIST.md`](V1_0_2_FILE_LIST.md); see the Zenodo version list under Concept DOI [`10.5281/zenodo.25100488`](https://doi.org/10.5281/zenodo.25100488) for the `v1.0.2` Version DOI.
- **Concept DOI (all versions — recommended primary citation):** [`10.5281/zenodo.25100488`](https://doi.org/10.5281/zenodo.25100488) *(always resolves to the latest archived version)*

See [`CITATION.cff`](CITATION.cff) and [`CITATION.bib`](CITATION.bib):

```bibtex
@software{rashid2026llm_security_evidence_verifier,
  author  = {Rashid, Muhammad Abdullah},
  title   = {Evidence-Grounded Verification for Reducing False Positives in LLM-Based Software Vulnerability Detection},
  version = {1.0.1},
  year    = {2026},
  url     = {https://github.com/abdullahcertified-star/llm-security-evidence-verifier},
  doi     = {10.5281/zenodo.25100488},
  license = {Apache-2.0},
  note    = {Concept DOI: https://doi.org/10.5281/zenodo.25100488; v1.0.1 Version DOI: https://doi.org/10.5281/zenodo.25100489; ORCID: https://orcid.org/0009-0000-7692-7150}
}
```
