# Research Phase 2 — External Generalization Metrics Report

## 1. Overall Results (3 Trials × 30 Unseen External Cases)

| Configuration | Precision (95% CI) | Recall (95% CI) | F1 (95% CI) | Clean-Case FPR | Vuln Extra FP/Trial | FNR | Latency (s) | Tokens / Trial |
| :--- | :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `A_qwen_only` | 0.3556 [0.2291, 0.4821] | 0.4000 [0.2758, 0.5242] | 0.3755 [0.2611, 0.4898] | 0.8667 | 4.67 | 0.6000 | 42.56 | 21852.7 |
| `B_conventional_collab` | 0.3329 [0.2827, 0.3831] | 0.5333 [0.3899, 0.6768] | 0.4097 [0.3325, 0.4868] | 0.9000 | 9.00 | 0.4667 | 81.09 | 46704.7 |
| `C_evidence_phase1` | 0.2822 [0.2473, 0.3170] | 0.2167 [0.1450, 0.2884] | 0.2447 [0.1891, 0.3004] | 0.4000 | 5.67 | 0.7833 | 81.28 | 46704.7 |
| `D_evidence_phase1_1` | 0.2952 [0.2100, 0.3805] | 0.2333 [0.0899, 0.3768] | 0.2599 [0.1393, 0.3805] | 0.4000 | 5.67 | 0.7667 | 81.27 | 46704.7 |

- **Peak Dedicated VRAM:** `4608.1 MB`

## 2. Per-Language Performance

| Configuration | Language | Precision | Recall | Clean-Case FPR |
| :--- | :--- | ---: | ---: | ---: |
| `A_qwen_only` | `python` | 0.1892 | 0.1944 | 1.0000 |
| `A_qwen_only` | `javascript` | 0.5484 | 0.7083 | 0.6667 |
| `B_conventional_collab` | `python` | 0.2157 | 0.3056 | 1.0000 |
| `B_conventional_collab` | `javascript` | 0.4667 | 0.8750 | 0.7500 |
| `C_evidence_phase1` | `python` | 0.2326 | 0.2778 | 0.6667 |
| `C_evidence_phase1` | `javascript` | 1.0000 | 0.1250 | 0.0000 |
| `D_evidence_phase1_1` | `python` | 0.2500 | 0.3056 | 0.6667 |
| `D_evidence_phase1_1` | `javascript` | 1.0000 | 0.1250 | 0.0000 |

## 3. Per-Category Recall

| Category | `A_qwen_only` | `B_conventional_collab` | `C_evidence_phase1` | `D_evidence_phase1_1` |
| :--- | ---: | ---: | ---: | ---: |
| `code_injection` | 1.0000 | 1.0000 | 0.0000 | 0.0000 |
| `command_injection` | 0.5000 | 0.5000 | 0.0000 | 0.0000 |
| `cryptographic_weakness` | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| `hardcoded_secret` | 0.1667 | 0.6667 | 0.1667 | 0.1667 |
| `insecure_config` | 0.5000 | 0.6667 | 0.6667 | 0.6667 |
| `insecure_deserialization` | 0.0000 | 0.1667 | 0.0000 | 0.1667 |
| `path_traversal` | 0.6667 | 1.0000 | 0.0000 | 0.0000 |
| `sql_injection` | 0.5000 | 0.6667 | 0.6667 | 0.6667 |
| `xss` | 0.6667 | 0.7778 | 0.4444 | 0.4444 |
