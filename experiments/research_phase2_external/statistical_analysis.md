# Statistical Analysis — Research Phase 2 (External Dataset, n = 30 Cases)

## 1. Unit of Analysis
All 3 trials (`seeds = 42, 43, 44`) evaluate the **same 30 frozen external files** (`90` case-runs/config). Paired tests use **$n = 30$ independent cases** (averaged across the 3 trials) to avoid pseudoreplication.

## 2. Case-Level Paired Exact Sign Tests ($n = 30$)

| Comparison | Metric | Non-Tied ($n$) | Wins / Losses / Ties | Exact Two-Sided $p$-value | Significant ($lpha=0.05$)? |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `D` (v1.1) vs `B` (Conv.) | FP reduction (`FP_B - FP_D`) | 11 | 11 / 0 / 19 | $p = 0.000977$ | **Yes** |
| `D` (v1.1) vs `A` (Qwen) | FP reduction (`FP_A - FP_D`) | 13 | 7 / 6 / 17 | $p = 1.000000$ | No |
| `D` (v1.1) vs `B` (Conv.) | TP loss (`TP_B - TP_D`) | 6 | 6 / 0 / 24 | $p = 0.031250$ | **Yes** |
| `D` (v1.1) vs `C` (v1.0) | FP diff (`FP_C - FP_D`) | 2 | 1 / 1 / 28 | $p = 1.000000$ | No |
| `D` (v1.1) vs `C` (v1.0) | TP gain (`TP_D - TP_C`) | 1 | 1 / 0 / 29 | $p = 1.000000$ | No |
