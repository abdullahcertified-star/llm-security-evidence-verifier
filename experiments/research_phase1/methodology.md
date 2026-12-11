# Methodology — Research Phase 1

## Research Objective
Evaluate whether an **evidence-verification mechanism** (`EvidenceVerifier`) improves cybersecurity vulnerability detection precision and reduces false positives compared with a single local LLM (`A`) and conventional two-agent union/agreement collaboration (`C`), without fabricating baselines or conflating model agreement with verified evidence.

## Dataset Design (`dataset_manifest.json`)
- **Total cases:** 32 manually verified Python test cases.
- **Development split (`dev`, 3 cases):** `demo_app/app.py`, `demo_app/ctf_challenge.py`, and `dev_03_clean_math.py`.
- **Calibration split (`calibration`, 3 cases):** Used to verify prompt formatting and category normalization (`cal_01`–`cal_03`), excluded from held-out evaluation.
- **Held-out evaluation split (`eval`, 26 cases):**
  - **16 vulnerable cases** spanning 10 distinct CWE/vulnerability categories (`sql_injection`, `command_injection`, `xss`, `path_traversal`, `idor`, `hardcoded_secret`, `cryptographic_weakness`, `timing_attack`, `insecure_deserialization`, `ssrf`, `insecure_config`), each with distinct application logic.
  - **10 clean negative control cases** implementing safe patterns (parameterized SQL, `shell=False`, `html.escape`, `Path.resolve().is_relative_to()`, `owner_id` scoping, env-var secrets, `secrets.token_urlsafe`, `hmac.compare_digest`, `json.loads`, `verify=True` + host allowlist).

## Experimental Configurations
- **Configuration A (`A_qwen_only`):** Single local `Qwen3.5-4B-Uncensored` (`Q4_K_M`, `llama.cpp b13019` Vulkan, `127.0.0.1:8080`, `n_ctx=8192`, `enable_thinking=false`, `temperature=0.2`).
- **Configuration B (`B_antigravity_interactive`):** Antigravity has no programmatic self-call API; kept strictly as a non-programmatic interactive baseline and excluded from automated batch loops.
- **Configuration C (`C_conventional_collab`):** Two independent `Qwen3.5-4B` passes (Pass 1 `temp=0.2` + Pass 2 conservative reviewer `temp=0.6`) aggregated via conventional union/agreement without deterministic verification.
- **Configuration D (`D_evidence_collab`):** Identical Pass 1 + Pass 2 proposals filtered through `coordinator/verifier.py` (`EvidenceVerifier`), which checks file existence, line bounds, code snippet overlap, deterministic AST/pattern rules, safe-guard patterns, and Bandit scanner corroboration. Model agreement never counts as evidence.

## Execution Protocol
- **Trials:** 5 independent trials (`seeds = [42, 43, 44, 45, 46]`) over all 26 `eval` cases under identical timeouts (`90s`) and hardware conditions.
- **Metrics:** Precision, Recall, F1, FPR, FNR, completion rate, refusal rate, latency, token usage, tool-call count, and peak dedicated VRAM, with 95% t-distribution confidence intervals across the 5 trials (`df=4`, `t=2.776`).
