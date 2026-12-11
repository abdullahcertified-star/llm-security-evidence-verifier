# Methodology — Research Phase 2.1 (Fresh External Evaluation)

## Evaluation Protocol
- **Dataset:** 24 completely unseen external files (`12` Python, `12` JavaScript; `16` vulnerable, `8` clean negative controls; avg `38.4` lines/file), with **0 overlap** with Phase 1 (32 cases) and Phase 2 (30 cases).
- **Configurations:**
  - `A_qwen_only`: `Qwen3.5-4B-Uncensored` (`Q4_K_M`, `llama.cpp b13019`, `127.0.0.1:8080`, `n_ctx=8192`, `enable_thinking=false`, `temperature=0.2`).
  - `B_conventional_collab`: Two-pass `Qwen3.5-4B` union (`temp=0.2` + conservative `temp=0.6`), no verification.
  - `C_evidence_v1_1`: Frozen Phase 1.1 `EvidenceVerifierV1_1` + `Bandit`.
  - `D_evidence_v2`: Language-aware `LanguageAwareVerifier` (Python AST + severity-aware Bandit, JavaScript `esprima` AST).
- **Trials:** 3 repeated trials (`seeds = [42, 43, 44]`, `72` case-evaluations per configuration).
- **Statistical Analysis:** Case-level paired exact sign tests across the $n = 24$ independent files.
