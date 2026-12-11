# Phase 2.7 Validation Report — Independent Evaluation of Verifier v2.4

## 1. Experimental Integrity & Pre-Flight Checks

- **Frozen Artifacts:** Phases 1 through 2.6 (`verifier_v2_3/`, `verifier_v2_4/`, `research_phase2_6/dataset_manifest.json`) remained completely unmodified.
- **Pre-Flight Verification:** Verified all `16` SHA-256 hashes (`10` vulnerable, `6` clean controls), `0` overlap with Phases 1–2.5, and recorded Git commit `2279c55a3138b6e314b3329e535b9779e492c40a`.
- **Model & Trials:** `qwen3.5-4b-uncensored` (`Q4_K_M`, `llama.cpp` Vulkan), `3` trials (`seeds = [42, 43, 44]`).
- **Audit Reconciliation:** `audit_phase2_7.py` confirmed **`0` discrepancies** (`discrepancies: []`) between `phase2_7_raw_results.json` and `phase2_7_aggregated_results.json`.

---

## 2. Overall Results Across Six Configurations (`n=3` Trials)

| Configuration | Precision | Recall | F1 | Clean-Case FPR | FNR | Avg Latency (s) | Tokens / Trial |
|---|---|---|---|---|---|---|---|
| `Raw B_conventional_collab` (Ref.) | `0.5000–0.5294` | `0.9000` | `0.6429–0.6667` | `1.0000` (`6/6`) | `0.1000` | — | `33,340.7` |
| `V2_3_baseline` | `1.0000` | `0.5000` | `0.6667` | `0.0000` (`0/6`) | `0.5000` | `53.74` | `33,340.7` |
| `V2_4_full` | `1.0000` | `0.6000` | `0.7500` | `0.0000` (`0/6`) | `0.4000` | `53.74` | `33,340.7` |
| `V2_4_ast_only` | `1.0000` | `0.5000` | `0.6667` | `0.0000` (`0/6`) | `0.5000` | `53.73` | `33,340.7` |
| `V2_4_bandit_only` | `0.6667` | `0.2000` | `0.3077` | `0.1667` (`1/6`) | `0.8000` | `53.74` | `33,340.7` |
| `V2_4_no_source_to_sink` | `1.0000` | `0.5000` | `0.6667` | `0.0000` (`0/6`) | `0.5000` | `53.74` | `33,340.7` |
| `V2_4_no_evidence_fallback` | `1.0000` | `0.6000` | `0.7500` | `0.0000` (`0/6`) | `0.4000` | `53.74` | `33,340.7` |

---

## 3. Per-Language & Per-Category Breakdown (`V2_4_full` vs. `V2_3_baseline`)

| Metric | `V2_3_baseline` | `V2_4_full` | `V2_4_ast_only` | `V2_4_bandit_only` | `V2_4_no_source_to_sink` |
|---|---|---|---|---|---|
| **Python** (P / R / Clean FPR) | `1.00` / `0.40` / `0.00` | `1.00` / `0.40` / `0.00` | `1.00` / `0.20` / `0.00` | `0.6667` / `0.40` / `0.3333` | `1.00` / `0.40` / `0.00` |
| **JavaScript** (P / R / Clean FPR) | `1.00` / `0.60` / `0.00` | `1.00` / `0.80` / `0.00` | `1.00` / `0.80` / `0.00` | `0.00` / `0.00` / `0.00` | `1.00` / `0.60` / `0.00` |

Per-category recall (`V2_4_full`): `code_injection` (`1.0000`, up from `0.0000` in `V2_3_baseline`), `command_injection` (`1.0000`), `path_traversal` (`1.0000`), `sql_injection` (`1.0000`), `insecure_deserialization` (`0.5000`), `insecure_config` (`0.3333`), `xss` (`0.0000`).
