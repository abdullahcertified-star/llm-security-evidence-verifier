# Methodology — Research Phase 1.1 (Evidence Verifier Reliability Improvement)

## Scope & Integrity Controls
- **Frozen Evaluation Split:** Uses the exact same 26 held-out `eval` cases (`experiments/research_phase1/dataset_manifest.json`) without tuning on `eval` or modifying any Phase 1 files.
- **Identical Runtime Settings:** `Qwen3.5-4B-Uncensored` (`Q4_K_M`, `llama.cpp b13019` Vulkan, `127.0.0.1:8080`, `n_ctx=8192`, `enable_thinking=false`, `max_tokens=1024`, `90s` timeout, `seeds = [42, 43, 44, 45, 46]`).
- **Separated FPR Reporting:** Reports standard **clean-case FPR** (`n = 10` negative controls) separately from **extra per-finding FPs on vulnerable cases**.

## Targeted Improvements in `coordinator/verifier_v1_1.py`
1. **XSS Pattern Coverage:** Added HTML tag/attribute concatenation patterns (`+`, `%`, `.format`) while preserving `html.escape(...)` safe-guard rejection.
2. **SQLi Variable & `%` Coverage:** Added multi-line SQL variable construction (`sql = ... + var`) and `%` formatting patterns while preserving parameterized `?` safe-guard rejection.
3. **Evidence Line Fallback (`_locate_best_line`):** When `reported_line == 0`, locates matching deterministic pattern or evidence token lines in the file and verifies within a `±4` line window—without accepting uncorroborated claims.
4. **Category Aliases:** Expanded `normalize_category_v1_1` for `cryptographic_weakness` and `insecure_deserialization` variants.
5. **Structured Verification Logging:** Persists every `VerifiedFindingV1_1` decision (original finding, `resolved_line`, `status`, `reasons`, `evidence_checks`) into `phase1_1_raw_results.json` and `phase1_1_verification_logs.jsonl`.
