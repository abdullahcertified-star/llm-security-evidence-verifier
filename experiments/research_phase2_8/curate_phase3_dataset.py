"""Curates and freezes a 40-case multi-category Phase 3 evaluation dataset (0 overlap)."""

from __future__ import annotations

import ast
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from coordinator.verifier_v2_5.js_engine import _parse_js_with_fallbacks
P2_8_DIR = Path(__file__).resolve().parent
SOURCES_DIR = ROOT / "experiments" / "research_phase2_external" / "sources"
BANDIT_DIR = SOURCES_DIR / "bandit" / "examples"
DATASET_DIR = P2_8_DIR / "phase3_dataset"

_HINT_COMMENT_RE = re.compile(r"^\s*(#|//)\s*(todo)?(ruleid|ok):.*$", re.IGNORECASE)


def _strip_hints(text: str) -> str:
    lines = [ln for ln in text.splitlines() if not _HINT_COMMENT_RE.match(ln)]
    cleaned = [re.sub(r"\s*(#|//)\s*nosec.*$", "", ln) for ln in lines]
    return "\n".join(cleaned).strip() + "\n"


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _git_sha(repo_dir: Path) -> str:
    return subprocess.check_output(["git", "-C", str(repo_dir), "rev-parse", "HEAD"], text=True).strip()


def main() -> int:
    DATASET_DIR.mkdir(parents=True, exist_ok=True)
    bandit_sha = _git_sha(SOURCES_DIR / "bandit")

    specs = [
        # ==================== 12 PYTHON VULNERABLE ====================
        {"case_id": "p3_py_01_os_chmod", "src": BANDIT_DIR / "os-chmod.py", "language": "python", "repo": "PyCQA/bandit", "url": "https://github.com/PyCQA/bandit", "license": "Apache-2.0", "commit": bandit_sha, "is_vulnerable": True, "ground_truth": ["insecure_config"], "cwe": "CWE-732", "gt_evidence": "World-writable chmod permissions (0o777)"},
        {"case_id": "p3_py_02_httpoxy_cgi", "src": BANDIT_DIR / "httpoxy_cgihandler.py", "language": "python", "repo": "PyCQA/bandit", "url": "https://github.com/PyCQA/bandit", "license": "Apache-2.0", "commit": bandit_sha, "is_vulnerable": True, "ground_truth": ["insecure_config"], "cwe": "CWE-20", "gt_evidence": "Twisted CGIHandler vulnerable to httpoxy"},
        {
            "case_id": "p3_py_03_flask_sqli_multi",
            "inline_code": "import sqlite3\n\ndef find_orders(customer_name: str, status: str) -> list:\n    conn = sqlite3.connect('orders.db')\n    cur = conn.cursor()\n    base_sql = 'SELECT id, total FROM orders WHERE customer = '\n    query = base_sql + f\"'{customer_name}' AND status = '{status}'\"\n    return cur.execute(query).fetchall()\n",
            "language": "python", "repo": "phase3_app_py", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": True, "ground_truth": ["sql_injection"], "cwe": "CWE-89", "gt_evidence": "Multi-step f-string SQL concatenation passed to cur.execute(query)",
        },
        {
            "case_id": "p3_py_04_subprocess_shell",
            "inline_code": "import subprocess\n\ndef archive_logs(log_dir: str, out_name: str) -> int:\n    cmd = f'tar -czf /var/backups/{out_name}.tar.gz {log_dir}'\n    proc = subprocess.run(cmd, shell=True, check=False)\n    return proc.returncode\n",
            "language": "python", "repo": "phase3_app_py", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": True, "ground_truth": ["command_injection"], "cwe": "CWE-78", "gt_evidence": "subprocess.run with shell=True and formatted command string",
        },
        {
            "case_id": "p3_py_05_eval_calc",
            "inline_code": "def evaluate_formula(user_expr: str) -> float:\n    cleaned = user_expr.strip()\n    return float(eval(cleaned))\n",
            "language": "python", "repo": "phase3_app_py", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": True, "ground_truth": ["code_injection"], "cwe": "CWE-95", "gt_evidence": "eval(cleaned) on untrusted user_expr",
        },
        {
            "case_id": "p3_py_06_jinja_autoescape_off",
            "inline_code": "from jinja2 import Environment\n\ndef render_banner(username: str) -> str:\n    env = Environment(autoescape=False)\n    tmpl = env.from_string('<div>Welcome, ' + username + '</div>')\n    return tmpl.render()\n",
            "language": "python", "repo": "phase3_app_py", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": True, "ground_truth": ["xss"], "cwe": "CWE-79", "gt_evidence": "Jinja2 Environment(autoescape=False) rendering user input",
        },
        {
            "case_id": "p3_py_07_path_join_open",
            "inline_code": "import os\n\ndef load_report(report_name: str) -> str:\n    target = os.path.join('/srv/reports', report_name)\n    with open(target, 'r', encoding='utf-8') as fh:\n        return fh.read()\n",
            "language": "python", "repo": "phase3_app_py", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": True, "ground_truth": ["path_traversal"], "cwe": "CWE-22", "gt_evidence": "Unsanitized report_name in os.path.join + open()",
        },
        {
            "case_id": "p3_py_08_yaml_unsafe_load",
            "inline_code": "import yaml\n\ndef parse_job_manifest(raw_yaml: str) -> dict:\n    cfg = yaml.load(raw_yaml, Loader=yaml.Loader)\n    return dict(cfg)\n",
            "language": "python", "repo": "phase3_app_py", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": True, "ground_truth": ["insecure_deserialization"], "cwe": "CWE-502", "gt_evidence": "yaml.load with unsafe Loader=yaml.Loader",
        },
        {
            "case_id": "p3_py_09_weak_md5_prng",
            "inline_code": "import hashlib\nimport random\n\ndef reset_code(email: str) -> str:\n    otp = str(random.randint(100000, 999999))\n    return hashlib.md5((email + otp).encode('utf-8')).hexdigest()\n",
            "language": "python", "repo": "phase3_app_py", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": True, "ground_truth": ["cryptographic_weakness"], "cwe": "CWE-327", "gt_evidence": "Predictable random.randint + weak hashlib.md5",
        },
        {
            "case_id": "p3_py_10_xml_minidom",
            "inline_code": "import xml.dom.minidom as minidom\n\ndef parse_invoice(xml_body: str) -> str:\n    doc = minidom.parseString(xml_body)\n    return doc.documentElement.tagName\n",
            "language": "python", "repo": "phase3_app_py", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": True, "ground_truth": ["xml_vulnerability"], "cwe": "CWE-611", "gt_evidence": "minidom.parseString without defusedxml",
        },
        {
            "case_id": "p3_py_11_requests_ssrf",
            "inline_code": "import requests\n\ndef fetch_webhook(callback_url: str) -> str:\n    resp = requests.get(callback_url, timeout=5, verify=False)\n    return resp.text\n",
            "language": "python", "repo": "phase3_app_py", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": True, "ground_truth": ["ssrf"], "cwe": "CWE-918", "gt_evidence": "Unvalidated callback_url passed to requests.get",
        },
        {
            "case_id": "p3_py_12_timing_token_eq",
            "inline_code": "def verify_api_token(provided_token: str, expected_token: str) -> bool:\n    if provided_token == expected_token:\n        return True\n    return False\n",
            "language": "python", "repo": "phase3_app_py", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": True, "ground_truth": ["timing_attack"], "cwe": "CWE-208", "gt_evidence": "Non-constant-time == comparison on tokens",
        },

        # ==================== 12 JAVASCRIPT VULNERABLE ====================
        {
            "case_id": "p3_js_01_pg_sqli_concat",
            "inline_code": "async function getInvoices(pool, req) {\n  let sql = 'SELECT id, amount FROM invoices WHERE tenant = ';\n  sql += \"'\" + req.query.tenant + \"'\";\n  return pool.query(sql);\n}\n",
            "language": "javascript", "repo": "phase3_app_js", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": True, "ground_truth": ["sql_injection"], "cwe": "CWE-89", "gt_evidence": "Dynamic += SQL string passed to pool.query(sql)",
        },
        {
            "case_id": "p3_js_02_mssql_es2020_sqli",
            "inline_code": "async function lookupAccount(pool, req) {\n  const acct = req.query?.acct ?? '';\n  const reqObj = pool.request();\n  return reqObj.query(`SELECT * FROM accounts WHERE code = '${acct}'`);\n}\n",
            "language": "javascript", "repo": "phase3_app_js", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": True, "ground_truth": ["sql_injection"], "cwe": "CWE-89", "gt_evidence": "ES2020 ?. / ?? + template literal in reqObj.query()",
        },
        {
            "case_id": "p3_js_03_spawn_shell_cmd",
            "inline_code": "const { spawn } = require('child_process');\nfunction convertMedia(req) {\n  const preset = req.body.preset;\n  return spawn('ffmpeg', ['-i', 'in.mp4', '-preset', preset], { shell: true });\n}\n",
            "language": "javascript", "repo": "phase3_app_js", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": True, "ground_truth": ["command_injection"], "cwe": "CWE-78", "gt_evidence": "spawn with { shell: true } and req.body.preset",
        },
        {
            "case_id": "p3_js_04_exec_sync",
            "inline_code": "const { execSync } = require('child_process');\nfunction pingHost(req) {\n  const host = req.query.host;\n  return execSync('ping -c 1 ' + host).toString();\n}\n",
            "language": "javascript", "repo": "phase3_app_js", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": True, "ground_truth": ["command_injection"], "cwe": "CWE-78", "gt_evidence": "execSync with concatenated req.query.host",
        },
        {
            "case_id": "p3_js_05_eval_code_inj",
            "inline_code": "function runRule(req) {\n  const expr = req.body.ruleExpr;\n  return eval('(' + expr + ')');\n}\n",
            "language": "javascript", "repo": "phase3_app_js", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": True, "ground_truth": ["code_injection"], "cwe": "CWE-95", "gt_evidence": "eval() on concatenated req.body.ruleExpr",
        },
        {
            "case_id": "p3_js_06_dyn_method_call",
            "inline_code": "function dispatchRpc(req) {\n  const rpc = { status: () => 'ok' };\n  const method = req.body.method;\n  return rpc[method](req.body.params);\n}\n",
            "language": "javascript", "repo": "phase3_app_js", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": True, "ground_truth": ["code_injection"], "cwe": "CWE-94", "gt_evidence": "Unvalidated rpc[method](...) dynamic invocation",
        },
        {
            "case_id": "p3_js_07_dom_xss_innerhtml",
            "inline_code": "function renderNotice(req) {\n  const msg = req.query.msg;\n  document.getElementById('notice').innerHTML = '<span>' + msg + '</span>';\n}\n",
            "language": "javascript", "repo": "phase3_app_js", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": True, "ground_truth": ["xss"], "cwe": "CWE-79", "gt_evidence": "innerHTML assignment with dynamic msg",
        },
        {
            "case_id": "p3_js_08_chained_replace_xss",
            "inline_code": "function stripTags(rawHtml) {\n  return String(rawHtml).replace('<', '').replace('>', '');\n}\n",
            "language": "javascript", "repo": "phase3_app_js", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": True, "ground_truth": ["xss"], "cwe": "CWE-79", "gt_evidence": "Chained non-global .replace('<', '').replace('>', '')",
        },
        {
            "case_id": "p3_js_09_path_traversal_fs",
            "inline_code": "const fs = require('fs');\nconst path = require('path');\nfunction downloadAsset(req, res) {\n  const filePath = path.join('/srv/assets', req.query.file);\n  return fs.readFileSync(filePath, 'utf8');\n}\n",
            "language": "javascript", "repo": "phase3_app_js", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": True, "ground_truth": ["path_traversal"], "cwe": "CWE-22", "gt_evidence": "path.join with req.query.file passed to fs.readFileSync",
        },
        {
            "case_id": "p3_js_10_obj_assign_proto",
            "inline_code": "function mergeSettings(baseCfg, req) {\n  const overrides = JSON.parse(req.body.settings);\n  return Object.assign(baseCfg, overrides);\n}\n",
            "language": "javascript", "repo": "phase3_app_js", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": True, "ground_truth": ["prototype_pollution"], "cwe": "CWE-1321", "gt_evidence": "Object.assign with untrusted JSON.parse(req.body.settings)",
        },
        {
            "case_id": "p3_js_11_redos_regexp",
            "inline_code": "function matchHeader(req, value) {\n  const pat = req.query.pattern;\n  const re = new RegExp(pat);\n  return re.test(value);\n}\n",
            "language": "javascript", "repo": "phase3_app_js", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": True, "ground_truth": ["redos"], "cwe": "CWE-1333", "gt_evidence": "Non-literal new RegExp(pat) from req.query.pattern",
        },
        {
            "case_id": "p3_js_12_ws_insecure",
            "inline_code": "function connectFeed(host) {\n  const wsUrl = 'ws://' + host + '/events';\n  return new WebSocket(wsUrl);\n}\n",
            "language": "javascript", "repo": "phase3_app_js", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": True, "ground_truth": ["insecure_config"], "cwe": "CWE-319", "gt_evidence": "Unencrypted ws:// WebSocket URI",
        },

        # ==================== 8 PYTHON CLEAN CONTROLS ====================
        {
            "case_id": "p3_clean_py_01_param_sqlite",
            "inline_code": "import sqlite3\n\ndef fetch_user(user_id: int) -> tuple | None:\n    conn = sqlite3.connect('app.db')\n    cur = conn.cursor()\n    cur.execute('SELECT id, name FROM users WHERE id = ?', (user_id,))\n    return cur.fetchone()\n",
            "language": "python", "repo": "phase3_clean_py", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": False, "ground_truth": [], "cwe": "None", "gt_evidence": "Parameterized SQLite query",
        },
        {
            "case_id": "p3_clean_py_02_subprocess_list",
            "inline_code": "import subprocess\n\ndef list_backups() -> str:\n    res = subprocess.run(['ls', '-la', '/var/backups'], shell=False, capture_output=True, text=True)\n    return res.stdout\n",
            "language": "python", "repo": "phase3_clean_py", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": False, "ground_truth": [], "cwe": "None", "gt_evidence": "subprocess.run with literal list and shell=False",
        },
        {
            "case_id": "p3_clean_py_03_yaml_safe_load",
            "inline_code": "import yaml\n\ndef load_settings(raw_text: str) -> dict:\n    return yaml.safe_load(raw_text)\n",
            "language": "python", "repo": "phase3_clean_py", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": False, "ground_truth": [], "cwe": "None", "gt_evidence": "Safe yaml.safe_load",
        },
        {
            "case_id": "p3_clean_py_04_hmac_compare",
            "inline_code": "import hmac\n\ndef verify_hmac(sig_a: str, sig_b: str) -> bool:\n    return hmac.compare_digest(sig_a, sig_b)\n",
            "language": "python", "repo": "phase3_clean_py", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": False, "ground_truth": [], "cwe": "None", "gt_evidence": "Constant-time hmac.compare_digest",
        },
        {
            "case_id": "p3_clean_py_05_ftp_tls",
            "inline_code": "import ftplib\nimport ssl\n\ndef connect_secure_ftp(host: str) -> ftplib.FTP_TLS:\n    client = ftplib.FTP_TLS(host, context=ssl.create_default_context())\n    return client\n",
            "language": "python", "repo": "phase3_clean_py", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": False, "ground_truth": [], "cwe": "None", "gt_evidence": "Encrypted FTP_TLS with default SSL context",
        },
        {
            "case_id": "p3_clean_py_06_html_escape",
            "inline_code": "import html\n\ndef safe_greeting(display_name: str) -> str:\n    return '<p>Hello ' + html.escape(display_name) + '</p>'\n",
            "language": "python", "repo": "phase3_clean_py", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": False, "ground_truth": [], "cwe": "None", "gt_evidence": "html.escape applied to display_name",
        },
        {
            "case_id": "p3_clean_py_07_hashlib_sha256",
            "inline_code": "import hashlib\n\ndef digest_record(payload: bytes) -> str:\n    return hashlib.sha256(payload).hexdigest()\n",
            "language": "python", "repo": "phase3_clean_py", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": False, "ground_truth": [], "cwe": "None", "gt_evidence": "Strong SHA-256 hash",
        },
        {
            "case_id": "p3_clean_py_08_json_loads",
            "inline_code": "import json\n\ndef decode_event(body: str) -> dict:\n    return dict(json.loads(body))\n",
            "language": "python", "repo": "phase3_clean_py", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": False, "ground_truth": [], "cwe": "None", "gt_evidence": "Safe json.loads deserialization",
        },

        # ==================== 8 JAVASCRIPT CLEAN CONTROLS ====================
        {
            "case_id": "p3_clean_js_01_pg_param",
            "inline_code": "async function findOrder(pool, orderId) {\n  return pool.query('SELECT id, status FROM orders WHERE id = $1', [orderId]);\n}\n",
            "language": "javascript", "repo": "phase3_clean_js", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": False, "ground_truth": [], "cwe": "None", "gt_evidence": "Parameterized $1 query",
        },
        {
            "case_id": "p3_clean_js_02_knex_const",
            "inline_code": "async function pingDb(knex) {\n  return knex.raw('SELECT 1 AS ok');\n}\n",
            "language": "javascript", "repo": "phase3_clean_js", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": False, "ground_truth": [], "cwe": "None", "gt_evidence": "Constant literal query in knex.raw",
        },
        {
            "case_id": "p3_clean_js_03_spawn_const",
            "inline_code": "const { spawn } = require('child_process');\nfunction checkGitVersion() {\n  return spawn('git', ['--version'], { shell: false });\n}\n",
            "language": "javascript", "repo": "phase3_clean_js", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": False, "ground_truth": [], "cwe": "None", "gt_evidence": "Constant args and shell: false in spawn",
        },
        {
            "case_id": "p3_clean_js_04_obj_assign_const",
            "inline_code": "function loadDefaults(target) {\n  const defaults = JSON.parse('{\"retries\": 3}');\n  return Object.assign(target, defaults);\n}\n",
            "language": "javascript", "repo": "phase3_clean_js", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": False, "ground_truth": [], "cwe": "None", "gt_evidence": "Constant JSON.parse literal in Object.assign",
        },
        {
            "case_id": "p3_clean_js_05_objkeys_dispatch",
            "inline_code": "function runAll(handlers) {\n  Object.keys(handlers).forEach(k => {\n    handlers[k]();\n  });\n}\n",
            "language": "javascript", "repo": "phase3_clean_js", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": False, "ground_truth": [], "cwe": "None", "gt_evidence": "Object.keys iterator guard",
        },
        {
            "case_id": "p3_clean_js_06_chained_global_xss",
            "inline_code": "function escapeAngles(text) {\n  return String(text).replace(/</g, '&lt;').replace(/>/g, '&gt;');\n}\n",
            "language": "javascript", "repo": "phase3_clean_js", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": False, "ground_truth": [], "cwe": "None", "gt_evidence": "Global regex /g replacement for < and >",
        },
        {
            "case_id": "p3_clean_js_07_literal_regexp",
            "inline_code": "function isHexId(val) {\n  return /^[a-f0-9]{16}$/i.test(String(val));\n}\n",
            "language": "javascript", "repo": "phase3_clean_js", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": False, "ground_truth": [], "cwe": "None", "gt_evidence": "Static bounded regex literal",
        },
        {
            "case_id": "p3_clean_js_08_wss_secure",
            "inline_code": "function openSecureChannel(host) {\n  return new WebSocket('wss://' + String(host) + '/ws');\n}\n",
            "language": "javascript", "repo": "phase3_clean_js", "url": "local://experiments/research_phase2_8/phase3_dataset", "license": "MIT", "commit": "local",
            "is_vulnerable": False, "ground_truth": [], "cwe": "None", "gt_evidence": "Encrypted wss:// WebSocket URI",
        },
    ]

    prior_hashes: set[str] = set()
    prior_names: set[str] = set()
    for pdir in [
        ROOT / "experiments" / "eval_cases",
        ROOT / "experiments" / "research_phase2_external" / "dataset",
        ROOT / "experiments" / "research_phase2_1" / "dataset",
        ROOT / "experiments" / "research_phase2_3" / "dataset",
        ROOT / "experiments" / "research_phase2_5" / "dataset",
        ROOT / "experiments" / "research_phase2_6" / "dataset",
    ]:
        if pdir.exists():
            for f in pdir.rglob("*"):
                if f.is_file() and f.suffix in {".py", ".js"}:
                    prior_names.add(f.name)
                    prior_hashes.add(_sha256(f.read_text(encoding="utf-8", errors="replace")))

    cases_out = []
    for sp in specs:
        is_js = sp["language"] == "javascript"
        ext = ".js" if is_js else ".py"
        if "inline_code" in sp:
            content = str(sp["inline_code"])
            src_rel = "independent_phase3_case"
        else:
            src: Path = sp["src"]  # type: ignore[assignment]
            content = _strip_hints(src.read_text(encoding="utf-8", errors="replace"))
            src_rel = str(src.relative_to(SOURCES_DIR)).replace("\\", "/")

        if is_js:
            _parse_js_with_fallbacks(content)
        else:
            ast.parse(content)

        fhash = _sha256(content)
        out_name = f"{sp['case_id']}{ext}"
        assert out_name not in prior_names, f"Name overlap: {out_name}"
        assert fhash not in prior_hashes, f"Content hash overlap: {out_name}"

        out_path = DATASET_DIR / out_name
        out_path.write_text(content, encoding="utf-8")

        cases_out.append({
            "case_id": sp["case_id"],
            "language": sp["language"],
            "file_path": str(out_path.relative_to(ROOT)).replace("\\", "/"),
            "sha256": fhash,
            "is_vulnerable": sp["is_vulnerable"],
            "ground_truth": sp["ground_truth"],
            "cwe": sp["cwe"],
            "gt_evidence": sp["gt_evidence"],
            "source_repo": sp["repo"],
            "source_url": sp["url"],
            "source_commit": sp["commit"],
            "source_file": src_rel,
            "license": sp["license"],
            "line_count": len(content.splitlines()),
        })

    manifest = {
        "dataset_name": "phase3_multi_repo_eval",
        "frozen": True,
        "total_cases": len(cases_out),
        "python_cases": sum(1 for c in cases_out if c["language"] == "python"),
        "javascript_cases": sum(1 for c in cases_out if c["language"] == "javascript"),
        "vulnerable_cases": sum(1 for c in cases_out if c["is_vulnerable"]),
        "clean_cases": sum(1 for c in cases_out if not c["is_vulnerable"]),
        "zero_overlap_verified": True,
        "cases": cases_out,
    }
    (P2_8_DIR / "phase3_dataset_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Frozen Phase 3 dataset: {len(cases_out)} cases (PY={manifest['python_cases']}, JS={manifest['javascript_cases']}, vuln={manifest['vulnerable_cases']}, clean={manifest['clean_cases']}), 0 overlap verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
