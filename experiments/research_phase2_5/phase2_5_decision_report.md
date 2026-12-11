# Phase 2.5 Decision Report — Gate Assessment for Phase 3

## 1. Decision Gate Summary

| Criterion | Status | Evidence |
|---|---|---|
| Research integrity & frozen artifacts | **PASS** | Phases 1–2.5 prep untouched; SHA-256 hashes verified before run. |
| Regression tests (`v2.3`) | **PASS** | `14/14` passed (`test_verifier_v2_3_regression.py`). |
| Independent metric audit | **PASS** | `audit_phase2_5.py` confirmed `0` discrepancies (`discrepancies: []`). |
| Clean-case false-positive control | **PASS** | `0.0000` clean-case FPR (`0/6`) and `1.0000` precision for `V2_3_bandit_guarded` (vs. `1.0000` clean-case FPR for raw `B`). |
| Recall & cross-language readiness for Phase 3 | **FAIL / HOLD** | Recall on the 16-file unseen dataset was `0.2000` (`0.4000` Python, `0.0000` JavaScript), with `6` model-detected vulnerabilities dropped as `inconclusive`. |

---

## 2. Recommendation: **HOLD — Do NOT Advance `verifier_v2_3` to Phase 3 Yet**

1. **Do not claim broad generalization from 16 files.** While `V2_3_bandit_guarded` achieved perfect precision (`1.0000`), zero clean-case false positives (`0.0000`), and `16/16` trial-to-trial consistency, its recall on unseen vulnerability patterns was too low (`0.2000` overall; `0.0000` on JavaScript).
2. **Root Gap Exposed:** Deterministic AST verification currently covers only a fixed catalog of sinks (SQLi, `spawn`/`exec`, `eval`, `path.join`, `Object.assign`, `ws://`, `RegExp`). When evaluated on unseen categories or idioms (`tempfile.mktemp`, Paramiko `AutoAddPolicy`, dynamic bracket method calls `obj[method](arg)`, format-string injection, incomplete `.replace()`, Express middleware ordering), the verifier safely abstains (`inconclusive`) rather than hallucinating, which preserves precision (`1.0000`) at the expense of recall (`0.2000`).
3. **Next Step Before Phase 3:** Either (a) expand deterministic scanner/AST integration (e.g., integrating Semgrep rules or ESLint security rules alongside Bandit for JavaScript, rather than relying solely on hand-written `esprima` sink lists), or (b) explicitly scope Phase 3 claims to the supported CWE/sink taxonomy with `inconclusive` findings surfaced separately for human triage.
