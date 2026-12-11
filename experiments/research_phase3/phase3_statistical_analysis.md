# Phase 3 Statistical Analysis (`n = 40` Independent Cases)

## 1. Independent Sample Size & Uncertainty Separation

- **Independent Unit of Inference:** `n = 40` distinct source files (`24` vulnerable for recall, `16` clean for clean-case FPR), **not** `120` repeated trial observations.
- **Repeated Measurements:** `3` trials (`seeds = [42, 43, 44]`) per file measure stochastic model stability.

### A. Trial-Level Means & 95% $t$-CIs (`n = 3`, `df = 2`)

| Configuration | Precision | Recall | F1 | Clean-Case FPR | FNR | Latency (s) | Tokens / Trial |
|---|---|---|---|---|---|---|---|
| `A_qwen_only` | `0.5503` `[0.4909, 0.6097]` | `0.9306` `[0.8709, 0.9902]` | `0.6911` `[0.6597, 0.7225]` | `0.8958` `[0.6587, 1.0000]` | `0.0694` | `21.28` | `41,904.0` |
| `B_conventional_collab` | `0.4831` `[0.4188, 0.5475]` | `0.9444` `[0.8848, 1.0000]` | `0.6390` `[0.5787, 0.6993]` | `0.9375` `[0.7822, 1.0000]` | `0.0556` | `42.55` | `83,891.0` |
| `C_evidence_v2_4` | `0.9235` `[0.8614, 0.9856]` | `0.8333` `[0.8333, 0.8333]` | `0.8760` `[0.8484, 0.9037]` | `0.0000` `[0.0000, 0.0000]` | `0.1667` | `42.56` | `83,891.0` |
| `D_evidence_v2_5` | `0.9268` `[0.8673, 0.9864]` | `0.8750` `[0.8750, 0.8750]` | `0.9001` `[0.8722, 0.9279]` | `0.0000` `[0.0000, 0.0000]` | `0.1250` | `42.56` | `83,891.0` |

### B. Case-Level 95% $t$-CIs (`n = 40` / `24` / `16` Independent Files) & Consistency

| Configuration | Per-Case FP (`n=40`) | Per-Case Recall (`n=24`) | Clean-Case Any-FP (`n=16`) | Identical Across All 3 Trials (`n=40`) |
|---|---|---|---|---|
| `A_qwen_only` | `0.4583` `[0.2881, 0.6285]` | `0.9306` `[0.8290, 1.0000]` | `0.8958` `[0.8108, 0.9808]` | `32 / 40` (`80.0%`) |
| `B_conventional_collab` | `0.6083` `[0.3939, 0.8228]` | `0.9444` `[0.8548, 1.0000]` | `0.9375` `[0.8659, 1.0000]` | `26 / 40` (`65.0%`) |
| `C_evidence_v2_4` | `0.0417` `[-0.0184, 0.1017]` | `0.8333` `[0.6726, 0.9941]` | `0.0000` `[0.0000, 0.0000]` | `39 / 40` (`97.5%`) |
| `D_evidence_v2_5` | `0.0417` `[-0.0184, 0.1017]` | `0.8750` `[0.7323, 1.0000]` | `0.0000` `[0.0000, 0.0000]` | `39 / 40` (`97.5%`) |

---

## 2. Paired Exact Two-Sided Sign Tests (`n = 40` Files)

| Comparison | Wins / Losses / Ties | Exact $p$-value | Conclusion |
|---|---|---|---|
| `D_v2_5_vs_B_fp_reduction` | `20 / 0 / 20` | `0.000002` | **Statistically significant** FP reduction (`D` beats `B` on 20 files, 0 regressions). |
| `D_v2_5_vs_A_fp_reduction` | `17 / 1 / 22` | `0.000145` | **Statistically significant** FP reduction (`D` beats `A` on 17 files, 1 loss). |
| `D_v2_5_vs_B_tp_change` | `0 / 2 / 38` | `0.5` | Not statistically significant (`D` lost TPs on 2 cases vs. `B`). |
| `D_v2_5_vs_C_v2_4_tp` | `1 / 0 / 39` | `1.0` | `+1` TP gain (`p3_js_08_chained_replace_xss`); single-case diff is underpowered at `n=40`. |
| `V2_5_vs_no_s2s_tp` | `3 / 0 / 37` | `0.25` | `+3` TP gains (`0.8750` vs. `0.7500` recall); directional improvement, not significant at `n=40`. |
