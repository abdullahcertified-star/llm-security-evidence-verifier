# Phase 4 Statistical Analysis (`n = 120` Independent Cases)

## 1. Sampling Unit & Uncertainty Separation

- **Independent Sample Size:** `n = 120` distinct source files (`72` vulnerable for recall, `48` clean for clean-case FPR), **not** `360` repeated trial observations.
- **Repeated Trials:** `3` fixed seeds (`[42, 43, 44]`) measure stochastic variance across runs.
- **Second Model Family Limitation:** Configurations D and E were not executed because only `qwen3.5-4b-uncensored` is installed locally (`<local-models-dir>`) on the AMD RX 580 8GB GPU and Antigravity has no programmatic self-call API.

---

## 2. Trial-Level (`n = 3`) vs. Case-Level (`n = 120` / `72` / `48`) Metrics

### A. Trial-Level Means & 95% $t$-CIs (`n = 3`, `df = 2`)

| Configuration | Precision | Recall | F1 | Clean-Case FPR | FNR | Latency (s) | Tokens / Trial |
|---|---|---|---|---|---|---|---|
| `A_qwen_only` | `0.5755` `[0.5666, 0.5844]` | `0.9352` `[0.9154, 0.9550]` | `0.7125` `[0.7114, 0.7137]` | `0.9167` `[0.9167, 0.9167]` | `0.0648` | `32.20` | `123,852.3` |
| `B_conventional_collab` | `0.5354` `[0.5070, 0.5639]` | `0.9490` `[0.9291, 0.9690]` | `0.6846` `[0.6645, 0.7046]` | `0.9583` `[0.9065, 1.0000]` | `0.0510` | `64.03` | `246,932.3` |
| `C_qwen_v2_5` | `0.9646` `[0.9428, 0.9864]` | `0.8843` `[0.8643, 0.9042]` | `0.9227` `[0.9019, 0.9435]` | `0.0417` `[0.0417, 0.0417]` | `0.1157` | `64.07` | `246,932.3` |

### B. Case-Level 95% $t$-CIs (`n = 120` / `72` / `48`) & Trial Consistency

| Configuration | Per-Case FP (`n=120`) | Per-Case Recall (`n=72`) | Clean-Case Any-FP (`n=48`) | Identical Across All 3 Trials (`n=120`) |
|---|---|---|---|---|
| `A_qwen_only` | `0.4139` `[0.3242, 0.5036]` | `0.9352` `[0.8836, 0.9868]` | `0.9167` `[0.8623, 0.9710]` | `98 / 120` (`81.7%`) |
| `B_conventional_collab` | `0.4944` `[0.3914, 0.5975]` | `0.9491` `[0.9008, 0.9973]` | `0.9583` `[0.9205, 0.9961]` | `87 / 120` (`72.5%`) |
| `C_qwen_v2_5` | `0.0194` `[-0.0044, 0.0433]` | `0.8843` `[0.8102, 0.9583]` | `0.0417` `[0.0000, 0.1000]` | `119 / 120` (`99.2%`) |

---

## 3. Paired Exact Two-Sided Sign Tests (`n = 120` Distinct Cases)

| Comparison | Wins / Losses / Ties | Exact $p$-value | Conclusion |
|---|---|---|---|
| `C_v2_5_vs_B_fp_reduction` | `55 / 0 / 65` | `< 1e-8` (`0.0`) | **Highly significant** FP reduction (`C` beats `B` on 55 files, 0 regressions). |
| `C_v2_5_vs_A_fp_reduction` | `53 / 0 / 67` | `< 1e-8` (`0.0`) | **Highly significant** FP reduction (`C` beats `A` on 53 files, 0 regressions). |
| `C_v2_5_vs_B_tp_change` | `0 / 5 / 115` | `0.0625` | `5` TP drops relative to `B`, borderline non-significant at `n=120`. |
| `V2_5_vs_bandit_only_tp` | `42 / 0 / 78` | `< 1e-8` (`0.0`) | **Highly significant** recall superiority of full `v2.5` over Bandit-only. |
| `V2_5_vs_no_s2s_tp` | `6 / 0 / 114` | `0.03125` | **Statistically significant** recall gain from source-to-sink tracking (`+6` cases). |
| `V2_5_vs_ast_only_tp` | `5 / 0 / 115` | `0.0625` | `+5` TP gains from Bandit corroboration (`0.8843` vs. `0.8194` recall). |
| `V2_5_vs_no_ev_tp` | `0 / 0 / 120` | `1.0` | Identical outcomes on this dataset. |

Note on repository clustering: Performance across the 8 multi-repo application suites (`phase4_auth_py`, `phase4_cli_py`, `phase4_config_js`, `phase4_data_py`, `phase4_dom_js`, `phase4_web_py`, `phase4_worker_js`, `phase4_api_js`) was `0.9091–1.0000` precision and `0.8750–1.0000` recall, whereas the 12-case `PyCQA/bandit` cluster had `0.4722` recall due to missing Bandit rule IDs (`B614`, `B312`, `B323`).
