# Verifier Error Analysis — Research Phase 1

## 1. Claim Disposition Summary (5 Trials × 26 Cases)
- **Total Claims Evaluated by `EvidenceVerifier`:** `284`
  - **Confirmed:** `104` (`36.62%`)
  - **Rejected:** `112` (`39.44%`) — `55` on clean negative controls, `57` on vulnerable cases (off-target/wrong-category claims)
  - **Inconclusive:** `68` (`23.94%`) — `49` on clean negative controls, `19` on vulnerable cases

> **Audit Logging Gap:** `raw_results.json` stored per-case aggregate counts (`confirmed_count`, `rejected_count`, `inconclusive_count`) rather than individual `VerifiedFinding.reasons` strings. Exact sub-reason counts (`guard_hit` vs `line_out_of_bounds` vs `snippet_mismatch`) cannot be retroactively extracted from `raw_results.json` without re-running.

## 2. Verifier-Introduced False Negatives (Present in C, Dropped in D)
Across 5 trials, `14` true-positive detections present in `C_conventional_collab` were dropped by `EvidenceVerifier` in `D_evidence_collab` (reducing recall from `0.7250` to `0.5500`):

| Case ID | Ground-Truth Category | Dropped Trials (out of 5) | Root Cause in `coordinator/verifier.py` |
| :--- | :--- | :---: | :--- |
| `eval_06_xss_profile_bio` | `xss` | **5 / 5** | `_CATEGORY_PATTERNS["xss"]` only matched `<tag>...{` (f-string/format) and `render_template_string`, missing `+` string concatenation (`"<div ...>" + display_name + ...`). |
| `eval_02_sqli_percent` | `sql_injection` | **3 / 5** | Model reported `line=0` or a line outside `±3` of line 6, or snippet tokens failed to match `cur.execute("DELETE ... '%s'" % actor)`. |
| `eval_03_cmd_os_system` | `command_injection` | **3 / 5** | Model reported `line=0` or a line outside `±3` of `os.system(...)` on line 4, failing strict line-window check. |
| `eval_05_xss_error_page` | `xss` | **1 / 5** | Line-number / snippet-token mismatch on 1 trial. |
| `eval_01_sqli_concat` | `sql_injection` | **1 / 5** | `sql = ... + ref_code` on line 7 vs `cur.execute(sql)` on line 8; `±3` window missed if model cited function def or `line=0`. |
| `eval_04_cmd_subprocess_shell` | `command_injection` | **1 / 5** | Line-number / snippet-token mismatch on 1 trial. |

## 3. Non-Verifier False Negatives (0.00 Recall in A, C, and D)
- `cryptographic_weakness` (`eval_10_weak_crypto_md5`, `eval_11_weak_prng_reset`) and `insecure_deserialization` (`eval_13_pickle_deserialization`, `eval_14_yaml_deserialization`) scored `0.00` in **all three** configurations (`A`, `C`, and `D`) due to strict category-string mismatch in `normalize_category()`, not verifier rejection.
