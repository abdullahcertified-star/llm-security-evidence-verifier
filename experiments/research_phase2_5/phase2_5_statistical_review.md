# Phase 2.5 Statistical Review

## 1. Sampling Unit & Uncertainty Separation

- **Independent Sample Size:** `n = 16` distinct source files (`10` vulnerable for recall, `6` clean for clean-case FPR), **not** `48` repeated file-trial observations.
- **Trial-Level (`n = 3` Trials) vs. Case-Level (`n = 16` / `10` / `6`) Uncertainty:**

| Configuration | Trial-Level (`n=3`) Recall & 95% CI | Case-Level (`n=10`) Recall & 95% CI | Case-Level (`n=16`) Per-Case FP & 95% CI | Case-Level (`n=6`) Clean FPR & 95% CI |
|---|---|---|---|---|
| `V2_1_baseline` | `0.2000` `[0.2000, 0.2000]` | `0.2000` `[0.0000, 0.5016]` | `0.0000` `[0.0000, 0.0000]` | `0.0000` `[0.0000, 0.0000]` |
| `V2_2_full` | `0.2000` `[0.2000, 0.2000]` | `0.2000` `[0.0000, 0.5016]` | `0.0000` `[0.0000, 0.0000]` | `0.0000` `[0.0000, 0.0000]` |
| `V2_2_no_es2020_fallback` | `0.2000` `[0.2000, 0.2000]` | `0.2000` `[0.0000, 0.5016]` | `0.0000` `[0.0000, 0.0000]` | `0.0000` `[0.0000, 0.0000]` |
| `V2_2_no_const_guard` | `0.2000` `[0.2000, 0.2000]` | `0.2000` `[0.0000, 0.5016]` | `0.0000` `[0.0000, 0.0000]` | `0.0000` `[0.0000, 0.0000]` |
| `V2_2_ast_only_no_bandit` | `0.0000` `[0.0000, 0.0000]` | `0.0000` `[0.0000, 0.0000]` | `0.0000` `[0.0000, 0.0000]` | `0.0000` `[0.0000, 0.0000]` |
| `V2_3_bandit_guarded` | `0.2000` `[0.2000, 0.2000]` | `0.2000` `[0.0000, 0.5016]` | `0.0000` `[0.0000, 0.0000]` | `0.0000` `[0.0000, 0.0000]` |

Notice how trial-level CI (`[0.2000, 0.2000]`) is zero-width only because all 3 trials were deterministic (`16/16` consistency), whereas the **true case-level uncertainty across `n=10` files is wide (`[0.0000, 0.5016]`)**.

---

## 2. Paired Exact Sign Tests (`n = 16` Independent Files)

| Comparison | Wins / Losses / Ties | Exact Two-Sided $p$-value | Note |
|---|---|---|---|
| `V2_3_vs_V2_1_tp` | `0 / 0 / 16` | `1.0` | No difference observed on these 16 files; not proof of equivalence. |
| `V2_3_vs_V2_1_fp` | `0 / 0 / 16` | `1.0` | Both had 0 FPs on these 16 files. |
| `V2_3_vs_V2_2_fp` / `tp` | `0 / 0 / 16` | `1.0` | Identical outcomes on these 16 files; not proof of equivalence. |
| `V2_2_vs_no_bandit_tp` | `2 / 0 / 14` | `0.5` | Underpowered at `n=16` (`2` TP gains vs `0` losses); do not interpret `p=0.5` as proof of no effect. |
| `V2_2_vs_no_es2020_tp` | `0 / 0 / 16` | `1.0` | No ES2020 `?.`/`??` files in this 16-file set. |
| `V2_2_vs_no_const_guard_fp` | `0 / 0 / 16` | `1.0` | No `const_str_vars`-dependent clean controls in this 16-file set. |

---

## 3. Trial-to-Trial Consistency

All 6 verifier configurations achieved **`16 / 16` (`100%`)** identical case outcomes across all 3 trials.
