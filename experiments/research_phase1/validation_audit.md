# Independent Scientific Validation Audit — Research Phase 1

**Audit Scope:** Read-only inspection of `raw_results.json`, `aggregated_results.json`, `dataset_manifest.json`, `run_experiments.py`, and `coordinator/verifier.py`. No original experiment data or criteria were modified.

---

## 1 & 2. FPR Calculation Audit & Why Baseline FPR Was ~97–99%

1. **Exact Formula Used in `run_experiments.py`:**
   `fpr = fp / (fp + tn)`, where:
   - On **clean negative controls** (`gt == []`): `tn = 1` only if `pred == []`; otherwise `fp = len(pred)` (per-category count) and `tn = 0`.
   - On **vulnerable cases** (`gt != []`): `fp = len(pred - gt)` (extra ungrounded categories) and `tn = 0`.
   - **Audit Finding:** This is a **hybrid metric**, not standard case-level FPR. Because `tn` is capped at `<= 10` (clean cases only) while `fp` accumulates multiple false-positive categories across all `26` cases, a model predicting ~1–2 extra categories per case drives `fp / (fp + tn)` toward `0.97–0.99`.
2. **Recalculated Standard Case-Level FPR on Clean Negative Controls (`n = 10`):**
   - `A_qwen_only`: **0.9400** (95% CI: `[0.8720, 1.0000]`) — 94% of clean files received ≥1 false positive.
   - `C_conventional_collab`: **0.9800** (95% CI: `[0.9245, 1.0000]`) — 98% of clean files received ≥1 false positive.
   - `D_evidence_collab`: **0.1200** (95% CI: `[0.0645, 0.1755]`) — only 12% of clean files received a false positive.
3. **Why Baseline FPR Was So High:**
   `Qwen3.5-4B-Uncensored` (prompted for security code review) frequently emitted speculative/precautionary findings on safe code (e.g., parameterized SQL, `shell=False`, `html.escape`, `verify=True`), and Configuration C's union aggregation amplified those false positives.

## 3. Independent Metric Recalculation (`metric_recalculation.json`)
- **Arithmetic Discrepancies:** `0` (`discrepancies: []`). All precision, recall, F1, original FPR, FNR, latency, and token means in `aggregated_results.json` match independent recalculation from `raw_results.json`.

## 4. Statistical Independence Across 5 Trials
- The 5 trials (`seeds = 42..46`) are **not** 130 independent case samples—they are **repeated measurements on the same 26 fixed `eval` files**, varying only LLM sampling. Full analysis is in [statistical_analysis.md](experiments/research_phase1/statistical_analysis.md).

## 5, 6 & 7. Recall Drop (72.5% → 55.0%), Rejected/Inconclusive Claims, & Verifier FNs
- `EvidenceVerifier` processed `284` total claims across 5 trials: `104` confirmed, `112` rejected (`55` on clean cases, `57` on vulnerable cases), and `68` inconclusive (`49` on clean cases, `19` on vulnerable cases).
- All `14` verifier-introduced false negatives came from `6` cases (`eval_06_xss_profile_bio` 5/5, `eval_02_sqli_percent` 3/5, `eval_03_cmd_os_system` 3/5, plus 1/5 each on `eval_01`, `eval_04`, `eval_05`), caused by narrow XSS regexes (missing `+` concatenation) and strict line-window/snippet matching. See [verifier_error_analysis.md](experiments/research_phase1/verifier_error_analysis.md).

## 8 & 9. Data Leakage & Ground-Truth Consistency
- **Zero Split Overlap:** `dev_eval_overlap = []`, `cal_eval_overlap = []`, `dev_cal_overlap = []`.
- **Ground-Truth Quality:** All 26 `eval` cases are distinct, self-contained functions with clear CWE labels and 10 matched safe negative controls.
- **Labeling Caveat:** `cryptographic_weakness` and `insecure_deserialization` scored `0.00` in A, C, and D due to uncalibrated LLM category-name mismatch with `normalize_category()` rather than verifier failure.

## 10. Latency & Token Comparability
- All configs ran under identical conditions (`127.0.0.1:8080`, `llama.cpp b13019`, `n_ctx=8192`, `enable_thinking=false`, `max_tokens=1024`, `90s` timeout).
- Config A (`20.50s`, `18,526` tokens/trial) vs Config C (`41.34s`, `37,090.6` tokens/trial) vs Config D (`41.35s`, `37,090.6` tokens/trial; `+0.008s` deterministic verifier overhead).

---

## Conclusion: Does Phase 1 Support the Hypothesis?
**Partially — with clear evidence of a Precision/FPR breakthrough and clear engineering gaps to fix before publication:**
- **Supported:** Evidence verification (`D`) dramatically reduces false positives compared to both single-agent (`A`) and conventional union collaboration (`C`)—cutting clean-case FPR from `98.0%` (`C`) and `94.0%` (`A`) down to `12.0%` (`D`, $p = 0.000061$ on paired case-level sign test) while improving F1 (`0.5732` vs `0.4461` and `0.5111`).
- **Not Yet Publication-Ready Until Fixed:**
  1. Fix `run_experiments.py` FPR to report standard clean-case FPR separately from per-finding extra FPs on vulnerable cases.
  2. Persist per-claim `VerifiedFinding.reasons` in `raw_results.json` for full claim-level auditability.
  3. Expand `EvidenceVerifier` AST/regex patterns (e.g., `+` string concatenation for XSS/SQLi) and fallback line matching to recover the `17.5%` recall drop.
  4. Expand category-alias normalization (on `calibration` split only!) for `cryptographic_weakness` and `insecure_deserialization`, and evaluate a genuine cross-architecture primary agent if an API-accessible baseline is used.
