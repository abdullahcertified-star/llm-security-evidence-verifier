# Phase 2.7 Statistical Review

## 1. Independent Sample Size & Uncertainty Separation

- **Independent Sample Size:** `n = 16` distinct files (`10` vulnerable, `6` clean), **not** `48` repeated file-trial observations.
- **Trial-Level (`n = 3`) vs. Case-Level (`n = 16` / `10` / `6`) Uncertainty:**

| Configuration | Trial-Level (`n=3`) Recall | Case-Level (`n=10`) Recall & 95% $t$-CI | Case-Level (`n=16`) Per-Case FP & 95% CI | Case-Level (`n=6`) Clean FPR & 95% CI |
|---|---|---|---|---|
| `V2_3_baseline` | `0.5000` | `0.5000` `[0.1230, 0.8770]` | `0.0000` `[0.0000, 0.0000]` | `0.0000` `[0.0000, 0.0000]` |
| `V2_4_full` | `0.6000` | `0.6000` `[0.2306, 0.9694]` | `0.0000` `[0.0000, 0.0000]` | `0.0000` `[0.0000, 0.0000]` |
| `V2_4_ast_only` | `0.5000` | `0.5000` `[0.1230, 0.8770]` | `0.0000` `[0.0000, 0.0000]` | `0.0000` `[0.0000, 0.0000]` |
| `V2_4_bandit_only` | `0.2000` | `0.2000` `[0.0000, 0.5016]` | `0.0625` `[-0.0707, 0.1957]` | `0.1667` `[0.0000, 0.5952]` |
| `V2_4_no_source_to_sink` | `0.5000` | `0.5000` `[0.1230, 0.8770]` | `0.0000` `[0.0000, 0.0000]` | `0.0000` `[0.0000, 0.0000]` |
| `V2_4_no_evidence_fallback` | `0.6000` | `0.6000` `[0.2306, 0.9694]` | `0.0000` `[0.0000, 0.0000]` | `0.0000` `[0.0000, 0.0000]` |

---

## 2. Paired Exact Sign Tests (`n = 16` Independent Files)

| Comparison | Wins / Losses / Ties | Exact Two-Sided $p$-value | Interpretation |
|---|---|---|---|
| `V2_4_vs_V2_3_tp` | `1 / 0 / 15` | `1.0` | `+1` TP gain (`p26_js_02_dyn_dispatch`), underpowered at `n=16` (not proof of equivalence). |
| `V2_4_vs_V2_3_fp` | `0 / 0 / 16` | `1.0` | Both achieved `0` FPs. |
| `V2_4_vs_ast_only_tp` | `1 / 0 / 15` | `1.0` | `+1` TP gain (`p26_py_04_jsonpickle`) from Bandit corroboration. |
| `V2_4_vs_bandit_only_tp` | `4 / 0 / 12` | `0.125` | `4` TP gains vs. `0` losses (`V2_4_full` over `Bandit-only`); underpowered at `n=16`. |
| `V2_4_vs_no_s2s_tp` | `1 / 0 / 15` | `1.0` | `+1` TP gain (`p26_js_05_ws_insecure_uri`) from source-to-sink `ws_uri_vars`. |
| `V2_4_vs_no_ev_fallback_tp` | `0 / 0 / 16` | `1.0` | Identical outcomes on this 16-file set. |

---

## 3. Trial-to-Trial Consistency

All 6 verifier configurations achieved **`16 / 16` (`100%`)** identical outcomes across all 3 trials.
