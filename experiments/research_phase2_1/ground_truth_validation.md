# Ground-Truth Validation — Research Phase 2.1

1. **Independent Upstream Labels:** All 16 vulnerable files come from official `PyCQA/bandit` and `semgrep/semgrep-rules` rule test targets; all 8 clean controls come from Bandit clean-test files (`mark_safe_secure.py`, `new_candidates-none.py`) and Semgrep `# ok:` / `// ok:`-only safe blocks.
2. **Zero Overlap Enforced:** `curate_phase2_1_dataset.py` programmatically verified that none of the vulnerable/full files appeared in Phase 2 (`dataset_manifest.json`) or Phase 1.
3. **Zero Label Leakage:** All hint comments were stripped before freezing.
