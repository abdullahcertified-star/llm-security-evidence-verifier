# Verifier v2.2 Controlled Ablation Plan

Before running any new held-out evaluation, `verifier_v2_2` and its regression suite are frozen. The next external evaluation must run on a **fresh, disjoint dataset** (zero overlap with Phases 1, 1.1, 2, 2.1, and 2.3) using the following controlled ablation protocol:

## 1. Ablation Matrix

| Variant | Configuration | Purpose |
|---|---|---|
| `V2_1_baseline` | Frozen `LanguageAwareVerifierV2_1` | Direct baseline to measure recall gain and FP delta on identical raw LLM predictions. |
| `V2_2_full` | Frozen `LanguageAwareVerifierV2_2` | Full proposed verifier with all 5 JS AST enhancements + Python additions. |
| `V2_2_no_es2020_fallback` | `V2_2_full` without `?.`/`??` parser fallback | Isolates the recall contribution of modern JS syntax parsing vs. sink rules. |
| `V2_2_no_const_guard` | `V2_2_full` without `const_str_vars` / `JSON.parse(const)` guards | Measures the exact false-positive cost of omitting safe-code constant tracking on `spawn` and `Object.assign`. |
| `V2_2_ast_only_no_bandit` | `V2_2_full` with `scanner_findings=None` | Isolates pure AST verification vs. Bandit corroboration on Python. |

## 2. Experimental Controls & Decision Criteria
- **Paired Raw Inputs:** Run all verifier ablations on the exact same `B_conventional_collab` raw LLM findings across 3 trials so differences are 100% attributable to verification logic.
- **File-Level Statistics (`n=N_files`):** Report case-level 95% $t$-CIs, paired exact sign tests, and trial-to-trial consistency alongside trial-level means.
- **Advancement Gate:** Only proceed to large-scale evaluation if `V2_2_full` improves recall over `V2_1_baseline` on the fresh held-out set while keeping clean-case FPR `<= 0.15` and maintaining statistically significant FP reduction (`p < 0.05`) vs. `B_conventional_collab`.
