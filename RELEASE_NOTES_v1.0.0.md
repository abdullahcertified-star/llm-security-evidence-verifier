# Release Notes — `v1.0.0` (Prepared Draft)

**Published Baseline Commit:** `65f0b177ae40f12bf58157c35a4375106718935c` (`main`, `554` files)  
**Repository:** `https://github.com/abdullahcertified-star/llm-security-evidence-verifier`  
**Author:** Muhammad Abdullah Rashid (`Independent Researcher, Faisalabad, Pakistan`; ORCID: `https://orcid.org/0009-0000-7692-7150`)  
**License:** `Apache-2.0` (`LICENSE`, `NOTICE`) with preserved `MIT` (`163` dataset files) and `PyCQA/bandit` `Apache-2.0` (`51` dataset files) terms ([`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md))

---

## 1. Research Objective

Large Language Models (LLMs) achieve high recall on vulnerability detection while generating high false-positive rates on benign code (`0.8958` in Phase 3; `0.9167` in Phase 4 for single-pass `Qwen3.5-4B`), and unverified multi-agent collaboration (`B_conventional_collab`) **amplifies false positives** (`0.9375` in Phase 3; `0.9583` in Phase 4). This release provides the frozen deterministic evidence-verification framework, audited experimental artifacts, and manuscript sources evaluating whether post-hoc verification suppresses false positives while preserving useful recall.

## 2. Architecture & `EvidenceVerifier v2.5`

- **Detection Model Under Study:** Local quantized `HauhauCS/Qwen3.5-4B-Uncensored-HauhauCS-Aggressive` (`Q4_K_M`, `llama.cpp b13019`).
- **Deterministic Post-Hoc Gate (`coordinator/verifier_v2_5/`):** Zero-LLM verifier supporting **Python** (`ast` + category-matched non-informational `Bandit`) and **JavaScript** (`esprima` with ES2020 fallback + lightweight source-to-sink tracking).
- **Decision Mechanism:** Candidate LLM alerts pass workspace bounds, syntax parsing, category normalization, safe-code guard suppression (`guard_hit`), and positive AST/Bandit corroboration before confirmation; uncorroborated alerts are dropped as `inconclusive`.

## 3. Experimental Scope & Verified Results

- **Phase 3 (`n = 40` held-out cases; 3 trials, seeds `42, 43, 44`):** Clean-case FPR drops from `0.8958` (`A_qwen_only`) and `0.9375` (`B_conventional_collab`) to **`0.0000`** (`D_evidence_v2_5`; exact paired sign test `p = 1.45e-4` vs. single model, `p = 1.91e-6` vs. multi-agent), raising F1 from `0.6911`/`0.6390` to **`0.9001`** (`Recall 0.8750`, `Precision 0.9268`).
- **Phase 4 (`n = 120` held-out cases; 3 trials, seeds `42, 43, 44`):** Clean-case FPR drops from `0.9167` (`A`) and `0.9583` (`B`) to **`0.0417`** (`C_qwen_v2_5`; `p = 2.22e-16` and `p = 5.55e-17`), reaching **`0.9227`** F1 (`Precision 0.9646`, `Recall 0.8843`, `119 / 120` exact 3-trial consistency).
- **Phase 4 Five-Configuration Ablation (`n = 120`):** `V2_5_full` F1 `0.9227`, `V2_5_ast_only` `0.8850`, `V2_5_no_source_to_sink` `0.8737`, `V2_5_bandit_only` `0.4529`, `V2_5_no_evidence_fallback` `0.9227`.
- **Phase 4 Subgroup Split:** Independent single-file application suites (`n = 108`) achieve F1 **`0.9667`** (`1.0000` Python, `0.9444` JS), while `PyCQA/bandit` snippets (`n = 12`) yield **`0.4722`** recall (`19` of `25` pooled FNs).

## 4. Explicit Limitations

- Research prototype only; not production-ready and performs **no runtime exploit validation**.
- Evaluates one quantized local 4B model (`Qwen3.5-4B Q4_K_M`) on single-file Python/JS modules (`10–50` lines).
- Post-hoc gating **cannot recover vulnerabilities omitted by the LLM**; human security review remains mandatory.

## 5. Datasets, Licensing & Reproduction

- **Included Publicly:** `248` benchmark/demo files (`163` curated `MIT` cases including 100% of Phase 3 & Phase 4; `51` `PyCQA/bandit` `Apache-2.0` examples with inline §4(b) headers on `4` modified export files; `34` author-confirmed Phase 1/`demo_app` files under `Apache-2.0`).
- **Excluded:** `56` historical `semgrep/semgrep-rules` extracts (`Semgrep Rules License v1.0`) and `44` confidential submission-admin files remain private.
- **Reproduce Audits & Figures:**
  ```powershell
  python -m venv .venv
  .\.venv\Scripts\pip.exe install -r requirements.txt
  .\.venv\Scripts\python.exe experiments\research_phase5\audit_phase3_phase4.py
  .\.venv\Scripts\python.exe paper\scripts\generate_figures_and_tables.py
  .\.venv\Scripts\python.exe -m unittest tests.test_verifier tests.test_verifier_v1_1 demo_app.test_app -v
  ```
- **Manuscript Source:** [`paper/manuscript.md`](paper/manuscript.md) (author-prepared manuscript; no journal acceptance or DOI claimed prior to archiving).
