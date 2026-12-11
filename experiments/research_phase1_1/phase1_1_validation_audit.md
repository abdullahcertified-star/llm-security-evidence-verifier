# Independent Validation Audit — Research Phase 1.1

**Audit Scope:** Read-only inspection of `phase1_1_raw_results.json`, `phase1_1_aggregated_results.json`, `phase1_1_verification_logs.jsonl`, `experiments/research_phase1/raw_results.json`, `experiments/research_phase1/dataset_manifest.json`, and `coordinator/verifier_v1_1.py`. No original Phase 1 or Phase 1.1 data was modified.

---

## 1 & 2. Independent Metric Recalculation & Formula Verification
- **Arithmetic Discrepancies:** `0` (`discrepancies: []` in [phase1_1_independent_metrics.json](experiments/research_phase1_1/phase1_1_independent_metrics.json)).
- **Formulas Verified:**
  - `precision = TP / (TP + FP)`, `recall = TP / (TP + FN)`, `F1 = 2 * P * R / (P + R)`, `FNR = FN / (FN + TP)` summed per trial across all 26 cases.
  - `clean_case_fpr = clean_cases_with_fp_gt_0 / 10` (strictly separated from `vuln_extra_fp_count`, which tracks extra wrong categories on the 16 vulnerable cases).

## 3. Exact Derivation of the 4.0% Clean-Case FPR & 95% CI
Across the 5 trials (`n = 10` clean negative controls per trial), `D_evidence_collab_v1_1` had `0, 0, 0, 1, 1` clean cases with ≥1 false positive (i.e., per-trial clean-case FPRs of `0.0, 0.0, 0.0, 0.1, 0.1`):
- **Mean:** `(0 + 0 + 0 + 0.1 + 0.1) / 5 = 0.0400` (`4.0%`)
- **Sample SD ($s$):** `0.0548`
- **95% $t$-CI ($df=4, t_{0.975}=2.776$):** `0.0400 ± 2.776 × (0.0548 / √5) = 0.0400 ± 0.0680` → clamped to `[0.0000, 0.1080]`.
- *(Note: On a 5-trial discrete sample of 0/10 and 1/10 counts, the symmetric $t$-interval is an approximation; across all 50 clean-case evaluations, 2/50 had false positives.)*

## 4, 5 & 6. Statistical Independence & Paired Tests ($n = 26$ Independent Cases)
- The 5 trials repeat the same `26` fixed `eval` files, so `n = 26` cases (not `130`) is the valid unit for cross-case inference. See [phase1_1_statistical_analysis.md](experiments/research_phase1_1/phase1_1_statistical_analysis.md).
- **`D11` vs `C` FP reduction:** `15/15` non-tied cases favored `D11` (**$p = 0.000061$**).
- **`D11` vs `D1` (Phase 1.1 vs Phase 1):** Only `1` non-tied case (`eval_06_xss_profile_bio`) for TP (`p = 1.0`) and `1` non-tied case for FP (`p = 1.0`). Thus, **Phase 1.1's improvement over Phase 1 is not statistically significant** at $n=26$ cases.

## 7, 8 & 9. Out-of-Bounds Rejections (80), Fallback Line Location (0), & Remaining FNs (9)
- **80 Line-Out-of-Bounds Rejections:** All 80 came from `Qwen3.5-4B` estimating line numbers slightly past the end of short 4–8 line files (e.g., reporting line `5`, `6`, `8`, `10`). `52` occurred on vulnerable cases (`38` matching the ground-truth category!) and `28` on clean cases.
- **Fallback Line Location (`_locate_best_line`):** **Triggered `0` times (`0/284` claims)** because `Qwen3.5-4B` never emitted `line == 0`, and `verify_finding` rejected `line > num_lines` *before* `_locate_best_line` was called. Consequently, fallback caused `0` false positives on clean code, but also failed to rescue any of the 9 remaining verifier-induced FNs (`eval_02` 3/5, `eval_03` 3/5, `eval_01` 1/5, `eval_04` 1/5, `eval_05` 1/5). See [phase1_1_error_analysis.md](experiments/research_phase1_1/phase1_1_error_analysis.md).

## 10. Log Reconciliation (284 Claims)
- `phase1_1_verification_logs.jsonl` (`284` rows: `108` confirmed, `108` rejected, `68` inconclusive) matches `phase1_1_raw_results.json` **100% exactly** (`exact_match: true`).

## 11. Held-Out Data Leakage Assessment
- **Files:** Held-out `eval` files were never edited.
- **Tuning Honesty:** The 6 FN fixes in `verifier_v1_1.py` were motivated by the Phase 1 audit of `eval` results (a form of post-hoc error analysis on `eval`), though implemented via general syntactic rules rather than case-specific hardcoding.

## 12. Robustness Across Vulnerability Categories
- **Strong (`0.90`–`1.00` recall in `D11`):** `xss` (`0.90`), `hardcoded_secret`, `insecure_config`, `path_traversal`, `ssrf`, `timing_attack` (`1.00`).
- **Moderate (`0.60`):** `sql_injection`, `command_injection` (hurt by OOB line rejections), `idor` (model recall limit).
- **`0.00` across A, C, and D11:** `cryptographic_weakness` and `insecure_deserialization` — `prompts.py` did not list those two category names in its JSON schema hint, so `Qwen3.5-4B` mapped them to `insecure_config`, `hardcoded_secret`, or `randomness_weakness` / `deserialization_injection`.

---

## Final Assessment: Ready for an Unseen External Dataset?
**Yes — with two mandatory caveats documented before running:**
1. Phase 1.1 is **mechanistically validated** (0 arithmetic discrepancies, 100% log reconciliation, 4% clean-case FPR vs 98% conventional, $p = 0.000061$), making an **unseen external dataset** the exact right next step to eliminate any post-hoc `eval` tuning bias.
2. Before trusting recall on unseen real-world files, note that (a) `build_structured_analysis_prompt` should list `cryptographic_weakness` and `insecure_deserialization` in its category examples, and (b) `verify_finding` currently rejects `line > num_lines` before snippet/pattern fallback (which only affected short 4–8 line synthetic files, but should be tracked on real multi-line files).
