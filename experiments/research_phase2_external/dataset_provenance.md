# Dataset Provenance — Research Phase 2 (External Generalization)

All 30 evaluation files in `experiments/research_phase2_external/dataset/` are **completely unseen** relative to Phase 1 and Phase 1.1 (0 overlap with the original 32 cases) and were sourced directly from two public open-source repositories:

1. **`PyCQA/bandit` (`examples/`)**
   - **Repository:** `https://github.com/PyCQA/bandit`
   - **License:** Apache License 2.0
   - **Usage:** 10 vulnerable Python files (`ext_py_01`–`03`, `05`–`09`, `11`–`12`), stripped of `# nosec` hints.

2. **`semgrep/semgrep-rules` (`python/lang/security/`, `javascript/lang/security/`)**
   - **Repository:** `https://github.com/semgrep/semgrep-rules`
   - **License:** LGPL-2.1 (Semgrep Rules License)
   - **Usage:**
     - 2 vulnerable Python files (`ext_py_04`, `ext_py_10`) and 8 vulnerable JavaScript files (`ext_js_01`–`08`), stripped of `# ruleid:` / `// ruleid:` / `# ok:` / `// ok:` label comments so no ground-truth hints appear in prompts.
     - 10 clean negative controls (`6` Python from `.fixed.py` and `# ok:`-only blocks; `4` JavaScript from `// ok:`-only blocks).

Full per-file metadata (`case_id`, `language`, `source_repo`, `source_file`, `license`, `difficulty`, `line_count`, `ground_truth`, `cwe`) is frozen in [dataset_manifest.json](experiments/research_phase2_external/dataset_manifest.json).
