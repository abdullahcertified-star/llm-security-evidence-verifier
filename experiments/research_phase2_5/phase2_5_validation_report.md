# Phase 2.5 Validation Report — Independent Evaluation of Verifier v2.3

## 1. Experimental Integrity & Setup

- **Frozen Artifacts:** All Phase 1 through Phase 2.5 preparation implementations (`verifier_v2_1/`, `verifier_v2_2/`, `verifier_v2_3/`) and `dataset_manifest.json` remained unmodified.
- **Dataset:** `16` disjoint files (`8` Python, `8` JavaScript; `10` vulnerable, `6` independently reviewed clean negative controls). All 16 SHA-256 hashes were verified against `dataset_manifest.json` prior to evaluation.
- **Model & Trials:** `qwen3.5-4b-uncensored` (`Q4_K_M`, `llama.cpp` Vulkan), `3` trials (`seeds = [42, 43, 44]`).
- **Audit Reconciliation:** Independent recalculation via `audit_phase2_5.py` against `phase2_5_aggregated_results.json` yielded **`0` discrepancies** (`discrepancies: []`).

---

## 2. Overall Results Across Six Configurations (`n=3` Trials)

| Configuration | Precision | Recall | F1 | Clean-Case FPR | FNR | Avg Latency (s) | Tokens / Trial |
|---|---|---|---|---|---|---|---|
| `Raw B_conventional_collab` (Ref.) | `0.3684–0.4118` | `0.6000–0.7000` | `0.4800–0.5185` | `1.0000` (`6/6`) | `0.3000–0.4000` | — | `34,415.3` |
| `V2_1_baseline` | `1.0000` | `0.2000` | `0.3333` | `0.0000` (`0/6`) | `0.8000` | `99.02` | `34,415.3` |
| `V2_2_full` | `1.0000` | `0.2000` | `0.3333` | `0.0000` (`0/6`) | `0.8000` | `99.01` | `34,415.3` |
| `V2_2_no_es2020_fallback` | `1.0000` | `0.2000` | `0.3333` | `0.0000` (`0/6`) | `0.8000` | `99.01` | `34,415.3` |
| `V2_2_no_const_guard` | `1.0000` | `0.2000` | `0.3333` | `0.0000` (`0/6`) | `0.8000` | `99.01` | `34,415.3` |
| `V2_2_ast_only_no_bandit` | `0.0000` | `0.0000` | `0.0000` | `0.0000` (`0/6`) | `1.0000` | `98.99` | `34,415.3` |
| `V2_3_bandit_guarded` | `1.0000` | `0.2000` | `0.3333` | `0.0000` (`0/6`) | `0.8000` | `99.01` | `34,415.3` |

---

## 3. Per-Language & Per-Category Breakdown (`V2_3_bandit_guarded`)

- **Python (`8` cases: `5` vuln, `3` clean):** Precision `1.0000`, Recall `0.4000` (`2/5`), Clean-Case FPR `0.0000` (`0/3`).
- **JavaScript (`8` cases: `5` vuln, `3` clean):** Precision `0.0000` (no confirmed findings), Recall `0.0000` (`0/5`), Clean-Case FPR `0.0000` (`0/3`).
- **Per-Category Recall (`V2_3_bandit_guarded`):**
  - `cryptographic_weakness`: `0.5000` (`p25_py_02_cipher_modes` confirmed; `p25_py_01_ciphers` missed by model)
  - `xss`: `0.5000` (`p25_py_03_mako_xss` confirmed; `p25_js_03_incomplete_sanit` inconclusive)
  - `code_injection`: `0.0000` (`p25_js_01_unsafe_dyn_method`, `p25_js_02_unsafe_fmt` inconclusive)
  - `insecure_config`: `0.0000` (`p25_py_05_no_host_key`, `p25_js_05_no_csrf_order` inconclusive; `p25_js_04_buffer_noassert` missed by model)
  - `path_traversal`: `0.0000` (`p25_py_04_mktemp` inconclusive/rejected)

---

## 4. False Positives & False Negatives (`V2_3_bandit_guarded`)

- **False Positives:** `0` (`[]` across all `16` files × `3` trials = `48` evaluations).
- **False Negatives (`8` of `10` vulnerable cases):**
  - **2 Model Misses (`0/3` raw predictions):** `p25_py_01_ciphers`, `p25_js_04_buffer_noassert`.
  - **6 Verifier `inconclusive`/`rejected` Drops:** `p25_js_01_unsafe_dyn_method`, `p25_js_02_unsafe_fmt`, `p25_js_03_incomplete_sanit`, `p25_js_05_no_csrf_order`, `p25_py_04_mktemp`, `p25_py_05_no_host_key`.
