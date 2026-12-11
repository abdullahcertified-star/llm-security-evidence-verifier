# Research Phase 2.1 — Metrics Report (24 Fresh Disjoint External Files)

## 1. Overall Results (3 Trials × 24 Cases = 72 Case-Runs / Config)

| Configuration | Precision (95% CI) | Recall (95% CI) | F1 (95% CI) | Clean-Case FPR | Vuln Extra FP/Trial | FNR | Latency (s) | Tokens / Trial |
| :--- | :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `A_qwen_only` | 0.2787 [0.1940, 0.3633] | 0.4167 [0.3270, 0.5063] | 0.3339 [0.2446, 0.4232] | 0.9583 | 5.67 | 0.5833 | 41.84 | 21224.0 |
| `B_conventional_collab` | 0.2909 [0.1994, 0.3824] | 0.5625 [0.4072, 0.7178] | 0.3833 [0.2699, 0.4967] | 0.9583 | 8.33 | 0.4375 | 81.46 | 42814.0 |
| `C_evidence_v1_1` | 0.3990 [0.1784, 0.6196] | 0.2708 [0.1812, 0.3605] | 0.3222 [0.1873, 0.4571] | 0.2083 | 3.67 | 0.7292 | 81.61 | 42814.0 |
| `D_evidence_v2` | 0.8381 [0.4739, 1.0000] | 0.3750 [0.1061, 0.6439] | 0.5088 [0.2738, 0.7438] | 0.0833 | 0.67 | 0.6250 | 81.53 | 42814.0 |

- **Peak Dedicated VRAM:** `4396.0 MB`

## 2. Per-Language Performance

| Configuration | Language | Precision | Recall | Clean-Case FPR |
| :--- | :--- | ---: | ---: | ---: |
| `A_qwen_only` | `python` | 0.2571 | 0.3750 | 0.9167 |
| `A_qwen_only` | `javascript` | 0.2973 | 0.4583 | 1.0000 |
| `B_conventional_collab` | `python` | 0.2500 | 0.4583 | 0.9167 |
| `B_conventional_collab` | `javascript` | 0.3265 | 0.6667 | 1.0000 |
| `C_evidence_v1_1` | `python` | 0.3548 | 0.4583 | 0.4167 |
| `C_evidence_v1_1` | `javascript` | 1.0000 | 0.0833 | 0.0000 |
| `D_evidence_v2` | `python` | 0.8462 | 0.4583 | 0.1667 |
| `D_evidence_v2` | `javascript` | 0.7778 | 0.2917 | 0.0000 |

## 3. Per-Category Recall

| Category | `A_qwen_only` | `B_conventional_collab` | `C_evidence_v1_1` | `D_evidence_v2` |
| :--- | ---: | ---: | ---: | ---: |
| `code_injection` | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| `command_injection` | 1.0000 | 1.0000 | 0.5000 | 0.5000 |
| `cryptographic_weakness` | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| `insecure_config` | 0.3333 | 0.3333 | 0.0000 | 0.0000 |
| `insecure_deserialization` | 0.6667 | 0.6667 | 0.6667 | 0.6667 |
| `path_traversal` | 1.0000 | 1.0000 | 0.0000 | 0.0000 |
| `prototype_pollution` | 0.0000 | 1.0000 | 0.0000 | 1.0000 |
| `redos` | 0.0000 | 0.3333 | 0.0000 | 0.3333 |
| `sql_injection` | 0.1111 | 0.3333 | 0.3333 | 0.1111 |
| `ssrf` | 0.3333 | 0.6667 | 0.6667 | 0.6667 |
| `xml_vulnerability` | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| `xss` | 1.0000 | 1.0000 | 0.0000 | 1.0000 |
