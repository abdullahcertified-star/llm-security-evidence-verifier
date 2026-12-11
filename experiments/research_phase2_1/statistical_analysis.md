# Statistical Analysis — Research Phase 2.1 (n = 24 Independent External Cases)

## 1. Case-Level Paired Exact Sign Tests ($n = 24$)

| Comparison | Metric | Non-Tied ($n$) | Wins / Losses / Ties | Exact Two-Sided $p$-value | Significant ($lpha=0.05$)? |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `D` (v2) vs `B` (Conv.) | FP reduction (`FP_B - FP_D`) | 18 | 18 / 0 / 6 | $p = 0.000008$ | **Yes** |
| `D` (v2) vs `A` (Qwen) | FP reduction (`FP_A - FP_D`) | 16 | 16 / 0 / 8 | $p = 0.000031$ | **Yes** |
| `D` (v2) vs `C` (v1.1) | FP reduction (`FP_C - FP_D`) | 7 | 6 / 1 / 17 | $p = 0.125000$ | No |
| `D` (v2) vs `B` (Conv.) | TP loss (`TP_B - TP_D`) | 4 | 4 / 0 / 20 | $p = 0.125000$ | No |
| `D` (v2) vs `C` (v1.1) | TP gain (`TP_D - TP_C`) | 4 | 3 / 1 / 20 | $p = 0.625000$ | No |
