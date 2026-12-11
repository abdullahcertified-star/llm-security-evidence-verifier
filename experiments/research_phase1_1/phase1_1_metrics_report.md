# Research Phase 1.1 — Metrics Report

## 1. Summary Table (5 Trials × 26 Held-Out `eval` Cases)

| Configuration | Precision (95% CI) | Recall (95% CI) | F1 (95% CI) | Clean-Case FPR (95% CI) | Vuln Extra FP/Trial | FNR | Latency (s) | Tokens / Trial |
| :--- | :--- | :--- | :--- | :--- | ---: | ---: | :--- | ---: |
| **A (`qwen_only`)** | 0.3990 [0.3676, 0.4304] | 0.7125 [0.6431, 0.7819] | 0.5111 [0.4723, 0.5499] | 0.9400 [0.8720, 1.0000] | 6.0 | 0.2875 | 20.35 | 18526.0 |
| **C (`conventional_collab`)** | 0.3222 [0.3071, 0.3372] | 0.7250 [0.6825, 0.7675] | 0.4461 [0.4240, 0.4681] | 0.9800 [0.9245, 1.0000] | 8.6 | 0.2750 | 41.06 | 37090.6 |
| **D (`evidence_collab_v1_1`)** | **0.6607** [0.5910, 0.7304] | **0.6125** [0.5113, 0.7137] | **0.6350** [0.5515, 0.7185] | **0.0400** [0.0000, 0.1080] | **4.2** | **0.3875** | 41.07 | 37090.6 |

- **Peak Dedicated VRAM:** `4226.2 MB` · **Refusal Rate:** `0.0000`

## 2. Structured Verification Decision Breakdown (`phase1_1_verification_logs.jsonl`)

- Total claims logged: `284` (`confirmed=108`, `rejected=108`, `inconclusive=68`)

| Decision Reason Category | Count |
| :--- | ---: |
| Confirmed via deterministic scanner/pattern | 108 |
| Rejected: line out of bounds | 80 |
| Inconclusive: valid location, no deterministic rule match | 68 |
| Rejected: safe guard detected | 26 |
| Rejected: insufficient evidence / no corroboration | 2 |

## 3. Remaining Verifier-Induced False Negatives

| Case ID | Category | Dropped Trials (out of 5) |
| :--- | :--- | :---: |
| `eval_02_sqli_percent` | `sql_injection` | 3 |
| `eval_03_cmd_os_system` | `command_injection` | 3 |
| `eval_05_xss_error_page` | `xss` | 1 |
| `eval_01_sqli_concat` | `sql_injection` | 1 |
| `eval_04_cmd_subprocess_shell` | `command_injection` | 1 |
