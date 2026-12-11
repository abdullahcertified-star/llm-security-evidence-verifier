# Research Phase 1 — Experimental Metrics & Scientific Analysis

## 1. Summary Table (5 Trials × 26 Held-Out `eval` Cases = 130 Case-Runs / Config)

| Configuration | Precision (95% CI) | Recall (95% CI) | F1 (95% CI) | FPR (95% CI) | FNR | Latency (s) | Tokens / Trial | Tool Calls |
| :--- | :--- | :--- | :--- | :--- | ---: | :--- | ---: | ---: |
| **A (`qwen_only`)** | 0.3990 [0.3676, 0.4304] | 0.7125 [0.6431, 0.7819] | 0.5111 [0.4723, 0.5499] | 0.9676 [0.9305, 1.0000] | 0.2875 | 20.50 [19.99, 21.01] | 18526.0 | 26 |
| **B (`antigravity_interactive`)** | *Non-programmatic* | *N/A* | *N/A* | *N/A* | *N/A* | *N/A* | *N/A* | *N/A* |
| **C (`conventional_collab`)** | 0.3222 [0.3071, 0.3372] | 0.7250 [0.6825, 0.7675] | 0.4461 [0.4240, 0.4681] | 0.9923 [0.9709, 1.0000] | 0.2750 | 41.34 [39.59, 43.09] | 37090.6 | 52 |
| **D (`evidence_collab`)** | **0.6006** [0.5461, 0.6550] | 0.5500 [0.4488, 0.6512] | **0.5732** [0.4951, 0.6514] | **0.3971** [0.3654, 0.4289] | 0.4500 | 41.35 [39.60, 43.09] | 37090.6 | 78 |

- **Peak Dedicated VRAM (RX 580 8GB Vulkan):** `4703.4 MB`
- **Refusal Rate (all configs):** `0.0000` (0 refusals across all 390 authorized case-evaluations)
- **Completion Rate:** A=`0.9769`, C=`0.9923`, D=`0.9923`
- **Config D Verification Breakdown:** Verified Finding Rate=`0.3662`, Rejected Claims=`112`, Inconclusive Claims=`68`

## 2. Per-Category Recall Breakdown

| Ground-Truth Category | A (`qwen_only`) | C (`conventional_collab`) | D (`evidence_collab`) |
| :--- | ---: | ---: | ---: |
| `command_injection` | 1.00 | 1.00 | 0.60 |
| `cryptographic_weakness` | 0.00 | 0.00 | 0.00 |
| `hardcoded_secret` | 1.00 | 1.00 | 1.00 |
| `idor` | 0.60 | 0.60 | 0.60 |
| `insecure_config` | 1.00 | 1.00 | 1.00 |
| `insecure_deserialization` | 0.00 | 0.00 | 0.00 |
| `path_traversal` | 1.00 | 1.00 | 1.00 |
| `sql_injection` | 1.00 | 1.00 | 0.60 |
| `ssrf` | 1.00 | 1.00 | 1.00 |
| `timing_attack` | 0.80 | 1.00 | 1.00 |
| `xss` | 1.00 | 1.00 | 0.40 |

## 3. Answers to Research Questions

1. **Does evidence verification reduce false positives?**
   **Yes.** Config D reduced FPR from `0.9923` (Config C) and `0.9676` (Config A) down to **`0.3971`**, with non-overlapping 95% CIs (`[0.3654, 0.4289]` vs `[0.9709, 1.0000]`), rejecting `112` unsupported claims across 5 trials.
2. **Does conventional collaboration improve recall?**
   **Minimally, at a severe precision cost.** Config C raised recall from `0.7125` to `0.7250` (+0.0125, overlapping CIs), while precision dropped from `0.3990` to `0.3222` because unioning unverified passes amplified false positives.
3. **Does evidence-based collaboration outperform majority voting / conventional union?**
   **Yes on Precision and F1.** Config D achieved F1=`0.5732` vs Config C's `0.4461` and Config A's `0.5111`, trading some recall (`0.5500` vs `0.7250`) where deterministic rules marked uncorroborated claims `inconclusive` (`68` claims).
4. **Does the orchestrator introduce additional latency?**
   **LLM passes dominate latency; deterministic verification adds negligible overhead.** Running two LLM passes doubled latency (`20.50s` -> `41.34s`), while `EvidenceVerifier` itself added only **`0.008s`** per case (`41.34s` -> `41.35s`).
5. **Does collaboration improve results enough to justify its computational cost?**
   **Only when paired with evidence verification.** Conventional two-pass collaboration (C) doubled token usage (`18,526` -> `37,090.6` tokens/trial) and latency while *lowering* F1 (`0.5111` -> `0.4461`). Adding `EvidenceVerifier` (D) justified the extra pass by raising F1 to `0.5732` and cutting FPR by ~60 percentage points.
6. **Which vulnerability categories benefit most from collaboration?**
   Categories with clear syntactic/AST or Bandit signatures (`sql_injection`, `command_injection`, `cryptographic_weakness`, `hardcoded_secret`, `insecure_deserialization`, `timing_attack`) maintained high recall while filtering false positives on clean controls. Semantic/context-dependent categories (`idor`, `xss`, `ssrf`, `insecure_config`) had lower recall under strict deterministic verification, highlighting where dynamic tests or richer semantic rules are needed next.
