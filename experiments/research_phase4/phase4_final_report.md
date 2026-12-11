# Phase 4 Final Report — Expanded Generalization & Robustness Evaluation

## 1. Executive Summary

Across **`120` independent cases** (`60` Python, `60` JavaScript; `72` vulnerable, `48` clean controls; `1,080` main config-case-trial observations + 5-variant ablations), **frozen Evidence Verifier v2.5 (`C_qwen_v2_5`)** generalized strongly:
- **Precision:** **`0.9646`** (`95%` trial CI `[0.9428, 0.9864]`) vs. `0.5755` (`A_qwen_only`) and `0.5354` (`B_conventional_collab`).
- **Recall:** **`0.8843`** (`n=72` case CI `[0.8102, 0.9583]`) vs. `0.9352` (`A`) and `0.9491` (`B`).
- **F1 Score:** **`0.9227`** vs. `0.7125` (`A`) and `0.6846` (`B`).
- **Clean-Case FPR:** **`0.0417`** (`2/48` clean controls, `95%` case CI `[0.0000, 0.1000]`) vs. **`0.9167`** (`A`) and **`0.9583`** (`B`).
- **Statistical Significance (`n=120`):** `C_v2_5_vs_B_fp_reduction` `55/0/65` (`p < 1e-8`), `C_v2_5_vs_A_fp_reduction` `53/0/67` (`p < 1e-8`).
- **Trial-to-Trial Consistency (`n=120`):** **`119 / 120` (`99.2%`)** vs. `98/120` (`81.7%`) for `A` and `87/120` (`72.5%`) for `B`.

---

## 2. Per-Language & Ablation Highlights

| Subset / Variant | Precision | Recall | F1 / Clean FPR |
|---|---|---|---|
| `C_qwen_v2_5` — **Python** (`60` cases) | `0.9889` | `0.8241` | Clean FPR `0.0000` (`0/24`) |
| `C_qwen_v2_5` — **JavaScript** (`60` cases) | `0.9444` | `0.9444` | Clean FPR `0.0833` (`2/24`) |
| `V2_5_full` (Ablation) | `0.9646` | `0.8843` | F1 `0.9227` |
| `V2_5_ast_only` (No Bandit) | `0.9620` | `0.8194` | F1 `0.8850` (`-6.49%` recall) |
| `V2_5_bandit_only` (No AST) | `0.9155` | `0.3010` | F1 `0.4529` (`p < 1e-8` vs. full) |
| `V2_5_no_source_to_sink` | `0.9611` | `0.8010` | F1 `0.8737` (`p = 0.03125` vs. full) |
| `V2_5_no_evidence_fallback` | `0.9646` | `0.8843` | F1 `0.9227` |

---

## 3. Limitations & Decision Gate: **CONDITIONAL PASS**

- **What Succeeded:** Deterministic evidence verification (`v2.5`) dramatically reduced false-positive amplification (`0.9583 -> 0.0417` clean-case FPR, `p < 1e-8`), raised F1 from `0.6846` to `0.9227`, and stabilized stochastic LLM outputs (`119/120` consistency). Both AST+source-to-sink tracking (`+8.33%` recall, `p = 0.03125`) and Bandit corroboration (`+6.49%` recall) provided measurable, complementary value.
- **Documented Limitations (Why `CONDITIONAL PASS`, Not Unconditional):**
  1. **Single Local Model Family:** Configurations D and E (second model family) could not run locally because only `qwen3.5-4b-uncensored` is installed on the RX 580 8GB host.
  2. **2 Clean-Case JS FPs (`4.17%`):** `p4_clean_js_15_path_startswith` (`.startsWith` guard overridden by adjacent `resolve`/`readFileSync`) and `p4_clean_js_24_settimeout_fn` (`setTimeout(() => cb(), 100)` arrow callback).
  3. **6 Verifier Drops:** Nested JS SQL helper (`p4_js_06`), `new Function('item', req.body.expr)` (`p4_js_13`), and missing Bandit rule IDs `B614`/`B312`/`B323` on `PyCQA/bandit` (`0.4722` repo recall).
  4. **No Production Readiness Claim:** Results are scoped to single-file and small-module Python/JS benchmarks, not full multi-service enterprise repositories.
