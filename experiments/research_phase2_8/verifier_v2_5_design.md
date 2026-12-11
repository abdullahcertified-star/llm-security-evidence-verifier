# Verifier v2.5 Design (`coordinator/verifier_v2_5/`)

Verifier v2.5 extends `verifier_v2_4/` without modifying any Phase 1–2.7 code, manifests, or results.

- **JavaScript (`js_engine.py`):** Fixes chained `.replace()` detection (`clow == "replace" or clow.endswith(".replace")`) while preserving `/g` global regex and non-HTML token guards.
- **Python (`python_engine.py`):**
  - Adds `B321` (`ftplib` call), `B612` (`logging.config.listen`), and `B615` (unpinned Hugging Face download) to `_BANDIT_RULE_TO_CAT`.
  - Adds `B402` (FTP import) to `_INFORMATIONAL_BANDIT_RULES` so bare `import ftplib` never confirms a vulnerability alone.
  - Adds Python AST sink `FTP(...)`/`ftplib.FTP(...)` vs. guard `FTP_TLS(...)`/`ftplib.FTP_TLS(...)`, and AST sink `logging.config.listen(...)`.
- **Preserved:** All Phase 2.4–2.6 AST rules, per-scope JS variable tracking, constant-string `eval`/`exec` guards, and ablation flags (`enable_source_to_sink`, `enable_evidence_fallback`).
