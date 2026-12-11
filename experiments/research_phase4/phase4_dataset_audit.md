# Phase 4 Dataset Audit

- **Total Cases:** `120` (`60` Python, `60` JavaScript; `72` vulnerable, `48` clean controls)
- **Zero Overlap (Phases 1–3):** `true` (`0` filename overlaps, `0` SHA-256 content-hash overlaps)
- **Normalized Whitespace Near-Duplicates:** `0` (`[]`)
- **Bandit Non-Informational Hits on Clean Controls:** `2` (`[{'file': 'p4_clean_py_17_eval_const.py', 'rule_id': 'B307', 'severity': 'medium', 'line': 3}, {'file': 'p4_clean_py_18_exec_const.py', 'rule_id': 'B102', 'severity': 'medium', 'line': 4}]`)
- **AST Syntax Check:** `120 / 120` parsed cleanly (`ast.parse` for Python, `_parse_js_with_fallbacks` for JavaScript).
