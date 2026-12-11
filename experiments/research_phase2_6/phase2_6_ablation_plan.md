# Phase 2.6 Controlled Ablation Plan (Frozen Before Evaluation)

## 1. Frozen Ablation Matrix

| Configuration | Implementation | Purpose |
|---|---|---|
| `V2_3_baseline` | Frozen `LanguageAwareVerifierV2_3` | Direct baseline to measure recall gain and FP delta on identical raw predictions. |
| `V2_4_full` | Frozen `LanguageAwareVerifierV2_4(enable_source_to_sink=True, enable_evidence_fallback=True)` | Full proposed verifier with all JS & Python recall recovery improvements. |
| `V2_4_ast_only` | `LanguageAwareVerifierV2_4` with `scanner_findings=None` | Isolates pure AST contribution vs. Bandit corroboration. |
| `V2_4_bandit_only` | Python Bandit (`medium`/`high` on `_BANDIT_RULE_TO_CAT`) without AST sinks | Isolates Bandit-only corroboration contribution. |
| `V2_4_no_source_to_sink` | `LanguageAwareVerifierV2_4(enable_source_to_sink=False)` | Measures contribution of variable/source-to-sink tracking (`tainted_sql_vars`, `dynamic_fmt_vars`, `dyn_method_vars`, `tainted_json_vars`). |
| `V2_4_no_evidence_fallback` | `LanguageAwareVerifierV2_4(enable_evidence_fallback=False)` | Measures contribution of multi-line evidence-token line resolution. |

## 2. Experimental Protocol
- **Dataset:** Frozen `experiments/research_phase2_6/dataset_manifest.json` (`16` cases: `8` Python, `8` JavaScript; `10` vulnerable, `6` clean controls; `0` overlap with Phases 1–2.5).
- **Paired Trials:** `3` trials (`seeds = [42, 43, 44]`) using `TAXONOMY_GUIDANCE_V2_4`; all 6 configurations evaluate the exact same raw LLM predictions.
- **Statistics:** Report trial-level (`n=3`) and case-level (`n=16`/`10`/`6`) 95% $t$-CIs, paired exact sign tests (`n=16`), trial consistency, and independent `audit_phase2_6.py` reconciliation.
