# Evidence-Grounded Verification for Reducing False Positives in LLM-Based Software Vulnerability Detection

**Repository:** `https://github.com/abdullahcertified-star/llm-security-evidence-verifier`  
**Author:** Muhammad Abdullah Rashid (`Independent Researcher, Faisalabad, Pakistan`) — **ORCID:** [0009-0000-7692-7150](https://orcid.org/0009-0000-7692-7150)  
**License:** Original research code, documentation, and confirmed Phase 1 / `demo_app` fixtures are licensed under **Apache License, Version 2.0** ([`LICENSE`](LICENSE), [`NOTICE`](NOTICE)); `163` curated benchmark files retain **`MIT`** terms and `51` `PyCQA/bandit` examples retain upstream **`Apache-2.0`** attribution ([`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)).

> **Research Prototype & Responsible-Use Boundaries:**
> - **Experimental Prototype:** This repository presents an empirical research prototype, not a production-ready security scanner.
> - **Single Evaluated LLM:** Main held-out evaluations test one local quantized model (`HauhauCS/Qwen3.5-4B-Uncensored-HauhauCS-Aggressive`, `Q4_K_M`). Cross-model generalization is not established.
> - **Post-Hoc Verification Boundary:** `EvidenceVerifier v2.5` ([`coordinator/verifier_v2_5/`](coordinator/verifier_v2_5/)) deterministically verifies LLM-proposed findings without invoking any LLM; it **cannot recover vulnerabilities that the detection model never proposes**.
> - **No Runtime Exploit Validation:** No dynamic exploitation, payload execution, or runtime confirmation is performed or claimed.
> - **Human Security Review Required:** Designed to support analyst triage; does **not** operate autonomously or replace human security review or standalone SAST analyzers.
> - **Public vs. Private Dataset Scope:** This clean public repository contains **`248`** included benchmark/demo source files (`163` curated `MIT`, `51` `PyCQA/bandit` `Apache-2.0`, and `34` author-confirmed Phase 1 / `demo_app` files — including **100%** of held-out **Phase 3 (`n = 40`)** and **Phase 4 (`n = 120`)** cases). It intentionally omits **`56`** historical third-party `semgrep/semgrep-rules` files (`Semgrep Rules License v1.0`), which remain preserved in the private archival research repository.

---

## 1. Research Objective & Questions

Large Language Models (LLMs) often emit high false-positive rates on clean code (`0.8958` in Phase 3; `0.9167` in Phase 4 for single-pass `Qwen3.5-4B`). Furthermore, unverified multi-agent collaboration (`B_conventional_collab`) **amplifies false positives** across review passes (`0.9375` in Phase 3; `0.9583` in Phase 4).

We evaluate whether frozen, deterministic, zero-LLM evidence gating (`EvidenceVerifier v2.5`) eliminates multi-agent FP amplification while preserving useful recall on single-file Python and JavaScript modules (`10–50` lines), addressing **RQ1–RQ6**: multi-agent FP amplification (`RQ1`), deterministic FPR suppression (`RQ2`), trial consistency (`RQ3`), ablation attribution (`RQ4`), application-suite vs. scanner-snippet subgroups (`RQ5`), and error root causes (`RQ6`).

---

## 2. System Architecture & `EvidenceVerifier v2.5`

![System Architecture and Deterministic Verification Workflow](paper/figures/fig1_architecture_workflow.svg)

Candidate JSON findings (`category`, `file_path`, `line`, `cwe`, `evidence`) from `Qwen3.5-4B` are routed through [`LanguageAwareVerifierV2_5`](coordinator/verifier_v2_5/router.py) to deterministic **Python** (`python_engine.py`, `ast`) and **JavaScript** (`js_engine.py`, `esprima` with ES2020 fallback) engines:
1. Workspace boundary & syntax validation.
2. Canonical category mapping (`normalize_category_v2_5`).
3. Recognized safe-code guard suppression (`guard_hit`: parameterized SQL, `weights_only=True`, global `/.../g` sanitization, `.startsWith` path constraints).
4. Positive corroboration via AST sink + intra-procedural source-to-sink tracking OR category-matched non-informational `Bandit` rules (excluding informational `B101`, `B401`–`B408`, `B410`, `B603`). Uncorroborated predictions are dropped as `inconclusive`.

---

## 3. Experimental Setup & Principal Results

- **Detected Model:** `HauhauCS/Qwen3.5-4B-Uncensored-HauhauCS-Aggressive` (`Q4_K_M`, local `llama.cpp b13019`, `context_length: 8192`, `max_tokens: 1024`, `enable_thinking: false`, three seeded trials `42, 43, 44`). All failed LLM calls (`5` in Phase 3; `24` in Phase 4) are preserved and scored.
- **Languages Supported:** Python and JavaScript (single-file modules, `10–50` lines).

| Benchmark & Configuration | Precision | Recall | F1 | Clean-Case FPR |
| --- | ---: | ---: | ---: | ---: |
| Phase 3 (`n = 40`) — `A_qwen_only` | `0.5503 ± 0.0239` | `0.9306 ± 0.0240` | `0.6911 ± 0.0126` | `0.8958 ± 0.0955` |
| Phase 3 (`n = 40`) — `B_conventional_collab` | `0.4831 ± 0.0259` | `0.9444 ± 0.0240` | `0.6390 ± 0.0243` | `0.9375 ± 0.0625` |
| Phase 3 (`n = 40`) — `D_evidence_v2_5` | `0.9268 ± 0.0240` | `0.8750 ± 0.0000` | `0.9001 ± 0.0112` | `0.0000 ± 0.0000` |
| Phase 4 (`n = 120`) — `A_qwen_only` | `0.5755 ± 0.0036` | `0.9352 ± 0.0080` | `0.7125 ± 0.0004` | `0.9167 ± 0.0000` |
| Phase 4 (`n = 120`) — `B_conventional_collab` | `0.5355 ± 0.0114` | `0.9491 ± 0.0080` | `0.6846 ± 0.0081` | `0.9583 ± 0.0208` |
| Phase 4 (`n = 120`) — `C_qwen_v2_5` | `0.9646 ± 0.0087` | `0.8843 ± 0.0080` | `0.9227 ± 0.0084` | `0.0417 ± 0.0000` |

- **Paired Sign Tests (Unique Case Units):** `p = 1.45e-4` vs. single model and `p = 1.91e-6` vs. multi-agent in Phase 3 (`n = 40`); `p = 2.22e-16` and `p = 5.55e-17` in Phase 4 (`n = 120`), with `119 / 120` exact 3-trial consistency.
- **Phase 4 Ablation (`n = 120`):** `V2_5_full` F1 `0.9227`, `V2_5_ast_only` `0.8850`, `V2_5_no_source_to_sink` `0.8737`, `V2_5_bandit_only` `0.4529`, `V2_5_no_evidence_fallback` `0.9227`.
- **Subgroup Split (`C_qwen_v2_5`):** Independent single-file application suites (`n = 108`) achieve F1 `0.9667` (`1.0000` Python, `0.9444` JS), whereas `PyCQA/bandit` snippets (`n = 12`) yield `0.4722` recall (`19` of `25` pooled FNs).

---

## 4. Known Limitations

1. Evaluates one quantized local 4B model (`Qwen3.5-4B Q4_K_M`) only.
2. Evaluates self-contained `10–50` line single-file Python/JS modules rather than multi-file repositories.
3. Post-hoc recall ceiling when `Qwen3.5-4B` fails to propose a vulnerability (`p4_py_01`, `p4_py_04`, `p4_py_08`).
4. Frozen prototype errors (`2` JS clean-control FPs, `5` verifier FN cases) remain unpatched in `verifier_v2_5/`.
5. Small non-tied vulnerable counts (`n = 2–8`) limit power on recall differences.

---

## 5. Reproduction & Verification

See [`PUBLIC_RELEASE_REPRODUCTION.md`](PUBLIC_RELEASE_REPRODUCTION.md) for complete instructions. Standalone offline verification from the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt

# 1. Independently recalculate Phase 3 & Phase 4 metrics, CIs, and subgroups
.\.venv\Scripts\python.exe experiments\research_phase5\audit_phase3_phase4.py

# 2. Regenerate all 7 SVG figures and 7 CSV/Markdown tables
.\.venv\Scripts\python.exe paper\scripts\generate_figures_and_tables.py

# 3. Run offline verifier and demo_app test suites
.\.venv\Scripts\python.exe -m unittest tests.test_verifier tests.test_verifier_v1_1 demo_app.test_app -v
```

- **Note on Excluded Phase 2 Archives:** Because `56` historical `semgrep/semgrep-rules` files are omitted under `Semgrep Rules License v1.0`, full `302`-case cross-phase disk hashing (`audit_cross_phase_datasets.py`) and `test_verifier_v2.py` require the private archive (the frozen Phase 5 output `cross_phase_dataset_independence.json` is preserved verbatim).

---

## 6. Licensing, Attributions & Citation

- **Original Research Code, Docs & Phase 1 / `demo_app` (`34` files):** `Apache-2.0` ([`LICENSE`](LICENSE), [`NOTICE`](NOTICE)) — `Copyright 2026 Muhammad Abdullah Rashid`.
- **Curated Benchmark Datasets (`163` files across Phases 2.5–4):** `MIT` License terms preserved ([`NOTICE`](NOTICE)).
- **`PyCQA/bandit` Examples (`51` files across Phases 2 External–4):** `Apache-2.0` (`PyCQA`, commit `cc4f8e86`); `4` files carry inline §4(b) modification headers in this public export ([`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md), [`notices/BANDIT_4B_MODIFICATION_NOTICES.txt`](notices/BANDIT_4B_MODIFICATION_NOTICES.txt)).
- **Excluded Files:** See [`PUBLIC_RELEASE_EXCLUSIONS.md`](PUBLIC_RELEASE_EXCLUSIONS.md).

### Citation & Zenodo Archival

- **GitHub Repository:** [https://github.com/abdullahcertified-star/llm-security-evidence-verifier](https://github.com/abdullahcertified-star/llm-security-evidence-verifier)
- **Latest Release (`v1.0.1`):** [https://github.com/abdullahcertified-star/llm-security-evidence-verifier/releases/tag/v1.0.1](https://github.com/abdullahcertified-star/llm-security-evidence-verifier/releases/tag/v1.0.1)
- **Zenodo Version Record (`v1.0.1`):** [https://zenodo.org/records/25100489](https://zenodo.org/records/25100489)
- **Concept DOI (all versions — recommended primary citation):** [`10.5281/zenodo.25100488`](https://doi.org/10.5281/zenodo.25100488) *(always resolves to the latest archived version)*
- **Version DOI (`v1.0.1` exact snapshot):** [`10.5281/zenodo.25100489`](https://doi.org/10.5281/zenodo.25100489) *(permanently resolves to the `v1.0.1` release snapshot)*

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
