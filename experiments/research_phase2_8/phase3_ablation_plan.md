# Phase 3 Controlled Ablation Plan (Frozen Before Evaluation)

In addition to Configurations A–D, Phase 3 will run paired ablations on the exact same raw `B` predictions (`n=40` cases × `3` trials):
1. `V2_4_frozen`: Frozen `LanguageAwareVerifierV2_4` baseline.
2. `V2_5_full`: Proposed `LanguageAwareVerifierV2_5`.
3. `V2_5_ast_only`: `LanguageAwareVerifierV2_5` with `scanner_findings=None` (isolates AST vs. Bandit).
4. `V2_5_no_source_to_sink`: `LanguageAwareVerifierV2_5(enable_source_to_sink=False)`.
5. `V2_5_no_evidence_fallback`: `LanguageAwareVerifierV2_5(enable_evidence_fallback=False)`.
