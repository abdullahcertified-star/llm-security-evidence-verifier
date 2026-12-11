# Phase 2.2 Controlled Ablation Results & Experiment Plan

## 1. Measured Controlled Ablation on Phase 2.1 (`evidence_checks`)

Using the persisted per-finding `evidence_checks` in `raw_results.json`, `run_phase2_2_audit.py` reconstructed five controlled verifier configurations on the exact same raw multi-agent findings (`B_conventional_collab`), without re-running the LLM or modifying `verifier_v2`:

| Ablation Variant | Precision | Recall | F1 | Clean-Case FPR | Delta Recall vs. `full_v2` | Delta F1 vs. `full_v2` |
|---|---|---|---|---|---|---|
| `full_v2` (Baseline) | `0.8381` | `0.3750` | `0.5088` | `0.0833` | `0.0000` | `0.0000` |
| `no_bandit_ast_only` (Disable Bandit) | `0.8333` | `0.2917` | `0.4315` | `0.0417` | `-0.0833` | `-0.0773` |
| `bandit_only_no_ast` (Disable AST) | `0.9444` | `0.2292` | `0.3620` | `0.0417` | `-0.1458` | `-0.1468` |
| `no_safeguard` (Disable safeguard check) | `0.8381` | `0.3750` | `0.5088` | `0.0833` | `0.0000` | `0.0000` |
| `python_only_no_js_ast` (Disable JS AST) | `0.8611` | `0.2292` | `0.3568` | `0.0833` | `-0.1458` | `-0.1520` |

### Key Conclusions from Measured Ablations
1. **Both AST and Bandit are essential and complementary:**
   - Removing Bandit (`no_bandit_ast_only`) drops recall by `-8.33` percentage points (`0.3750 -> 0.2917`) and F1 by `-0.0773` (`0.5088 -> 0.4315`).
   - Removing AST (`bandit_only_no_ast`) drops recall by `-14.58` percentage points (`0.3750 -> 0.2292`) and F1 by `-0.1468` (`0.5088 -> 0.3620`).
2. **JavaScript AST is the primary driver of cross-language recall recovery:**
   - Disabling JS AST (`python_only_no_js_ast`) cuts recall by `-14.58` percentage points (`0.3750 -> 0.2292`) and F1 by `-0.1520` (`0.5088 -> 0.3568`), confirming that JS AST support is responsible for all non-Bandit recall gains over Python-only verification.
3. **Safeguard rejection had zero net impact on Phase 2.1:**
   - `no_safeguard` produced identical metrics (`precision=0.8381, recall=0.3750, f1=0.5088, clean_case_fpr=0.0833`) to `full_v2`, indicating that none of the Phase 2.1 candidate findings triggered a safeguard rejection override.

---

## 2. Controlled Ablation Plan for Next Verifier Iteration (`verifier_v2_1`)

Before scaling to a larger external benchmark, any improvements made in `verifier_v2_1` must be evaluated on a **fresh, held-out external dataset** (disjoint from the 24 Phase 2.1 files) using the following controlled ablation matrix:

| Factor | Control Condition | Treatment Condition | Primary Hypothesis & Metrics |
|---|---|---|---|
| **1. JS Sink & Category Coverage** | Frozen `verifier_v2` | `verifier_v2_1` with JS `sql_injection`, `spawn({shell:true})`, `path_traversal`, and `ws://` | Increases JS recall without raising clean-case FPR above `0.10`. |
| **2. Source-to-Sink Taint vs. Syntactic Matching** | Syntactic call/sink matching only | Intra-procedural / multiline source-to-sink taint tracking | Reduces false positives on sanitized/constant inputs while recovering multiline SQLi/path-traversal recall. |
| **3. Severity-Aware vs. Naive Bandit Corroboration** | Naive Bandit corroboration (accept `LOW` severity/confidence) | Severity-aware Bandit corroboration (require `MEDIUM`/`HIGH` or AST confirmation) | Prevents clean-case FPR inflation from informational Bandit findings (regression check against Phase 2 failure mode). |
| **4. Prompt Category Taxonomy Alignment** | Phase 2.1 prompt | Taxonomy-aligned prompt (explicit `cryptographic_weakness`, `xml_vulnerability`, `redos`, `insecure_deserialization` guidance) | Reduces model-side category mislabeling (`insecure_config`/`xss` confusion) on raw `B` predictions. |

### Experimental Controls
- **Zero Tuning Leakage:** Keep the 24 Phase 2.1 files strictly frozen; use them only as a historical regression check, never as the validation set for `verifier_v2_1` claims.
- **Paired Trial Design:** Run all ablation configurations on the exact same raw LLM outputs per trial (`B` outputs) for deterministic verifier ablations, and run paired trials with identical seeds/temperatures when testing prompt changes.
- **File-Level Inference:** Report `n=N_files` case-level 95% confidence intervals and paired exact sign tests alongside trial-level means.
