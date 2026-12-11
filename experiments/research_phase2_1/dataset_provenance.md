# Dataset Provenance — Research Phase 2.1 (Fresh External Dataset)

All 24 files in `experiments/research_phase2_1/dataset/` are **0% overlapping** with Phase 1 and Phase 2:
- **10 Python files from `PyCQA/bandit` (`examples/`, Apache-2.0):** `sql_multiline_statements.py`, `django_sql_injection_extra.py`, `os-popen.py`, `eval.py`, `dill.py`, `random_module.py`, `xml_etree_elementtree.py`, `urlopen.py`, `mark_safe_secure.py` (clean), `new_candidates-none.py` (clean).
- **14 files from `semgrep/semgrep-rules` (`LGPL-2.1`):**
  - `8` vulnerable JavaScript files (`dangerous-spawn-shell.js`, `real-example1.js`, `prototype-pollution-assignment.js`, `detect-non-literal-regexp.js`, `detect-insecure-websocket.js`, `detect-pseudoRandomBytes.js`, `unknown-value-with-script-tag.js`, `node-postgres-sqli.js`).
  - `2` clean Python files (`# ok:` blocks from `dangerous-subprocess-use-audit.py`, `insecure-hash-function.py`).
  - `4` clean JavaScript files (`// ok:` blocks from `node-postgres-sqli.js`, `prototype-pollution-assignment.js`, `node-mysql-sqli.js`, `dangerous-spawn-shell.js`).

All `# ruleid:`, `// ruleid:`, `# ok:`, `// ok:`, and `# nosec` comments were stripped prior to freezing [dataset_manifest.json](experiments/research_phase2_1/dataset_manifest.json).
