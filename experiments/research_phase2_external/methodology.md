# Methodology — Research Phase 2 (External Generalization)

## Objective
Test whether `EvidenceVerifier` (frozen Phase 1 `coordinator/verifier.py`) and `EvidenceVerifierV1_1` (frozen Phase 1.1 `coordinator/verifier_v1_1.py`) generalize to **30 completely unseen, multi-language (`20 Python`, `10 JavaScript`) public benchmark files** without modifying either verifier or tuning on the external dataset.

## Configurations Evaluated
- **A (`A_qwen_only`):** `Qwen3.5-4B-Uncensored` (`Q4_K_M`, `llama.cpp b13019`, `127.0.0.1:8080`, `n_ctx=8192`, `enable_thinking=false`, `temperature=0.2`).
- **B (`B_conventional_collab`):** Two-pass `Qwen3.5-4B` collaboration (Pass 1 `temp=0.2` + Pass 2 conservative reviewer `temp=0.6`) aggregated via conventional union without verification.
- **C (`C_evidence_phase1`):** Pass 1 + Pass 2 filtered through **frozen** `EvidenceVerifier` (`coordinator/verifier.py`) + `Bandit` (Python files).
- **D (`D_evidence_phase1_1`):** Pass 1 + Pass 2 filtered through **frozen** `EvidenceVerifierV1_1` (`coordinator/verifier_v1_1.py`) + `Bandit` (Python files).

## Protocol & Statistical Analysis
- **Trials:** 3 repeated trials (`seeds = [42, 43, 44]`) over all 30 frozen external cases (`90` case-evaluations per configuration).
- **Statistical Unit:** Case-level paired exact sign tests across the **$n = 30$ independent files** (averaging across the 3 trials per file) to avoid pseudoreplication.
