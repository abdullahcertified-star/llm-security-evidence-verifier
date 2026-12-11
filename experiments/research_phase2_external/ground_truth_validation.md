# Ground-Truth Validation — Research Phase 2 (External Generalization)

1. **Independent Upstream Labels:**
   - Every vulnerable file from `PyCQA/bandit/examples/` is an official Bandit regression/example target for its respective CWE (`B608`/`B610` SQLi, `B602` subprocess shell, `B701` Jinja2 XSS, `B201` Flask debug, `B501` SSL verify=False, `B105`/`B106` hardcoded passwords, `B324` MD5, `B301` pickle, `B506` yaml.load).
   - Every vulnerable and clean file from `semgrep/semgrep-rules` carries upstream `# ruleid:` / `// ruleid:` (vulnerable) and `# ok:` / `// ok:` / `.fixed.py` (clean) annotations authored independently by Semgrep rule maintainers.
2. **Independent Deterministic Verification:**
   - Running `Bandit 1.9.4` on the 12 vulnerable Python files (`ext_py_01`–`12`) confirmed hits on **12 / 12** files.
   - Running `Bandit 1.9.4` on the 6 clean Python controls (`ext_clean_py_01`–`06`) produced **0 high/medium vulnerability hits** (only low-severity `B404`/`B405`/`B603` import/safe-subprocess notices on `ext_clean_py_01`–`04`).
3. **Zero Label Leakage:** All `# ruleid:`, `// ruleid:`, `# ok:`, `// ok:`, and `# nosec` comments were stripped prior to freezing `dataset_manifest.json`.
