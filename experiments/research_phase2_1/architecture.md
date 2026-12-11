# Language-Aware Evidence Verification Architecture (Phase 2.1)

## Design Overview
`coordinator/verifier_v2/` replaces the single-language regex verifier with a modular, language-aware verification coordinator (`LanguageAwareVerifier`):

1. **Language Router (`router.py`):**
   - Inspects file extension and normalizes vulnerability categories (`normalize_category_v2`).
   - Routes `.py` to `PythonVerificationEngine`, `.js`/`.mjs`/`.cjs` to `JavaScriptVerificationEngine`, and returns `unsupported` for unrecognized languages or unsupported vulnerability categories.
2. **Python Verification Engine (`python_engine.py`):**
   - Uses Python `ast.NodeVisitor` to locate concrete dangerous sinks (dynamic SQL `execute`/`raw`, `subprocess(..., shell=True)`, `os.system`/`popen`, `eval`/`exec`, `jinja2`/`render_template_string`, `pickle`/`dill`/`yaml.load`, `hashlib.md5`/`sha1`, `random.*`, `xml.etree` without `defusedxml`, `requests(..., verify=False)`, `DEBUG=True`) and safe guards (`shell=False`, `html.escape`, `is_relative_to`, `hmac.compare_digest`, `yaml.safe_load`, parameterized SQL).
   - **Severity-Aware Bandit Corroboration:** Explicitly ignores low-severity informational Bandit rules (`B101`, `B401`, `B403`–`B408`, `B410`, `B603`) and only corroborates when `severity >= medium` **and** `rule_id` maps to the claimed category.
3. **JavaScript Verification Engine (`js_engine.py`):**
   - Uses `esprima` (`4.0.1`) ESTree AST parsing with source-to-sink taint tracking (`req.query`/`body`/`params`/function params → `exec`/`spawn({shell: true})`, `eval`/`Function`, `fs.*`, `TemplateLiteral`/`innerHTML`/`escapeMarkup=false`, `crypto.createHash('md5')`, `createHmac` literal key, `new RegExp(nonLiteral)`, `ws://`, prototype pollution bracket assignment).
4. **Four Explicit Outcomes (`models.py`):** `confirmed`, `rejected`, `inconclusive`, `unsupported`.
