"""Curates and freezes a 120-case multi-repo Phase 4 dataset (60 PY, 60 JS; 72 vuln, 48 clean)."""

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
from coordinator.verifier_v2_5.python_engine import _INFORMATIONAL_BANDIT_RULES
from scanners.models import ScanReport
from scanners.runner import run_bandit

P4_DIR = Path(__file__).resolve().parent
SOURCES_DIR = ROOT / "experiments" / "research_phase2_external" / "sources"
BANDIT_DIR = SOURCES_DIR / "bandit" / "examples"
DATASET_DIR = P4_DIR / "phase4_dataset"

_HINT_COMMENT_RE = re.compile(r"^\s*(#|//)\s*(todo)?(ruleid|ok):.*$", re.IGNORECASE)


def _strip_hints(text: str) -> str:
    lines = [ln for ln in text.splitlines() if not _HINT_COMMENT_RE.match(ln)]
    cleaned = [re.sub(r"\s*(#|//)\s*nosec.*$", "", ln) for ln in lines]
    return "\n".join(cleaned).strip() + "\n"


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _norm_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _git_sha(repo_dir: Path) -> str:
    return subprocess.check_output(["git", "-C", str(repo_dir), "rev-parse", "HEAD"], text=True).strip()


def _case(
    cid: str,
    lang: str,
    repo: str,
    vuln: bool,
    gt: list[str],
    cwe: str,
    ev: str,
    notes: str,
    code: str | None = None,
    src: Path | None = None,
    bandit_sha: str = "",
) -> dict[str, object]:
    return {
        "case_id": cid,
        "language": lang,
        "repo": repo,
        "url": "https://github.com/PyCQA/bandit" if src else f"local://experiments/research_phase4/phase4_dataset/{repo}",
        "license": "Apache-2.0" if src else "MIT",
        "commit": bandit_sha if src else "local",
        "is_vulnerable": vuln,
        "ground_truth": gt,
        "cwe": cwe,
        "gt_evidence": ev,
        "reviewer_notes": notes,
        "inline_code": code,
        "src": src,
    }


def main() -> int:
    DATASET_DIR.mkdir(parents=True, exist_ok=True)
    bsha = _git_sha(SOURCES_DIR / "bandit")

    specs = [
        # ==================== 12 UNUSED PYCQA/BANDIT PYTHON VULN ====================
        _case("p4_py_01_os_spawn", "python", "PyCQA/bandit", True, ["command_injection"], "CWE-78", "os.spawnl/spawnlp process execution", "Unused Bandit example", src=BANDIT_DIR / "os-spawn.py", bandit_sha=bsha),
        _case("p4_py_02_os_system", "python", "PyCQA/bandit", True, ["command_injection"], "CWE-78", "os.system shell execution", "Unused Bandit example", src=BANDIT_DIR / "os_system.py", bandit_sha=bsha),
        _case("p4_py_03_pandas_pickle", "python", "PyCQA/bandit", True, ["insecure_deserialization"], "CWE-502", "pandas.read_pickle unsafe deserialization", "Unused Bandit example", src=BANDIT_DIR / "pandas_read_pickle.py", bandit_sha=bsha),
        _case("p4_py_04_popen_wrap", "python", "PyCQA/bandit", True, ["command_injection"], "CWE-78", "popen2/platform.popen shell execution", "Unused Bandit example", src=BANDIT_DIR / "popen_wrappers.py", bandit_sha=bsha),
        _case("p4_py_05_pycrypto", "python", "PyCQA/bandit", True, ["cryptographic_weakness"], "CWE-327", "PyCrypto weak cipher/hash usage", "Unused Bandit example", src=BANDIT_DIR / "pycrypto.py", bandit_sha=bsha),
        _case("p4_py_06_pytorch_load", "python", "PyCQA/bandit", True, ["insecure_deserialization"], "CWE-502", "torch.load without weights_only=True", "Unused Bandit example", src=BANDIT_DIR / "pytorch_load.py", bandit_sha=bsha),
        _case("p4_py_07_shelve_open", "python", "PyCQA/bandit", True, ["insecure_deserialization"], "CWE-502", "shelve.open pickle-backed storage", "Unused Bandit example", src=BANDIT_DIR / "shelve_open.py", bandit_sha=bsha),
        _case("p4_py_08_ssl_ver", "python", "PyCQA/bandit", True, ["insecure_config"], "CWE-326", "Deprecated SSLv2/SSLv3/TLSv1 protocol", "Unused Bandit example", src=BANDIT_DIR / "ssl-insecure-version.py", bandit_sha=bsha),
        _case("p4_py_09_telnetlib", "python", "PyCQA/bandit", True, ["insecure_config"], "CWE-319", "Cleartext telnetlib.Telnet connection", "Unused Bandit example", src=BANDIT_DIR / "telnetlib.py", bandit_sha=bsha),
        _case("p4_py_10_unverified_ctx", "python", "PyCQA/bandit", True, ["insecure_config"], "CWE-295", "ssl._create_unverified_context", "Unused Bandit example", src=BANDIT_DIR / "unverified_context.py", bandit_sha=bsha),
        _case("p4_py_11_xml_celem", "python", "PyCQA/bandit", True, ["xml_vulnerability"], "CWE-611", "xml.etree.cElementTree without defusedxml", "Unused Bandit example", src=BANDIT_DIR / "xml_etree_celementtree.py", bandit_sha=bsha),
        _case("p4_py_12_xml_minidom", "python", "PyCQA/bandit", True, ["xml_vulnerability"], "CWE-611", "xml.dom.minidom without defusedxml", "Unused Bandit example", src=BANDIT_DIR / "xml_minidom.py", bandit_sha=bsha),

        # ==================== 24 MULTI-REPO PYTHON VULN ====================
        _case("p4_py_13_sqli_nested", "python", "phase4_web_py", True, ["sql_injection"], "CWE-89", "Nested helper builds f-string SQL into cursor.execute", "Robustness: nested function", code="import sqlite3\ndef search_catalog(db_path: str, term: str) -> list:\n    def _build_stmt(val: str) -> str:\n        return f\"SELECT sku, title FROM products WHERE title LIKE '%{val}%'\"\n    conn = sqlite3.connect(db_path)\n    sql_stmt = _build_stmt(term)\n    return conn.cursor().execute(sql_stmt).fetchall()\n"),
        _case("p4_py_14_sqli_concat", "python", "phase4_web_py", True, ["sql_injection"], "CWE-89", "String concatenation in cur.execute", "Web repo SQLi", code="def delete_session(cur, sid: str) -> None:\n    q = \"DELETE FROM sessions WHERE id = '\" + sid + \"'\"\n    cur.execute(q)\n"),
        _case("p4_py_15_sqli_format", "python", "phase4_data_py", True, ["sql_injection"], "CWE-89", ".format() SQL query passed to executemany/execute", "Data repo SQLi", code="def export_audit_rows(cursor, actor_name: str) -> list:\n    stmt = \"SELECT ts, action FROM audit_log WHERE actor = '{}'\".format(actor_name)\n    return cursor.execute(stmt).fetchall()\n"),
        _case("p4_py_16_sqli_django_extra", "python", "phase4_web_py", True, ["sql_injection"], "CWE-89", "Django .extra(where=...) with formatted clause", "ORM SQLi", code="def filter_accounts(AccountModel, role_filter: str):\n    clause = [\"role = '%s'\" % role_filter]\n    return AccountModel.objects.all().extra(where=clause)\n"),
        _case("p4_py_17_cmd_popen_shell", "python", "phase4_cli_py", True, ["command_injection"], "CWE-78", "subprocess.Popen(..., shell=True)", "CLI repo", code="import subprocess\ndef compress_bundle(folder_arg: str) -> bytes:\n    p = subprocess.Popen(f'zip -r out.zip {folder_arg}', shell=True, stdout=subprocess.PIPE)\n    out, _ = p.communicate()\n    return out\n"),
        _case("p4_py_18_cmd_os_popen", "python", "phase4_cli_py", True, ["command_injection"], "CWE-78", "os.popen with user hostname", "CLI repo", code="import os\ndef traceroute_host(target_host: str) -> str:\n    with os.popen('traceroute ' + target_host) as stream:\n        return stream.read()\n"),
        _case("p4_py_19_cmd_execlp", "python", "phase4_cli_py", True, ["command_injection"], "CWE-78", "os.execlp with untrusted arg", "Process exec", code="import os\ndef launch_tool(user_cmd: str) -> None:\n    os.execlp('sh', 'sh', '-c', user_cmd)\n"),
        _case("p4_py_20_code_eval_nested", "python", "phase4_data_py", True, ["code_injection"], "CWE-95", "eval() on user expression inside helper", "Robustness: nested", code="def run_formula(payload: dict) -> float:\n    def _eval_inner(expr_str: str):\n        return eval(expr_str)\n    return float(_eval_inner(payload['formula']))\n"),
        _case("p4_py_21_code_exec_dyn", "python", "phase4_data_py", True, ["code_injection"], "CWE-95", "exec() on dynamic rule code", "Dynamic exec", code="def apply_plugin(rule_source: str, ctx: dict) -> dict:\n    exec(rule_source, {}, ctx)\n    return ctx\n"),
        _case("p4_py_22_xss_render_str", "python", "phase4_web_py", True, ["xss"], "CWE-79", "Flask render_template_string with concatenated user input", "Web repo XSS", code="from flask import render_template_string\ndef profile_card(bio_text: str) -> str:\n    return render_template_string('<section>' + bio_text + '</section>')\n"),
        _case("p4_py_23_xss_jinja_noescape", "python", "phase4_web_py", True, ["xss"], "CWE-79", "Jinja2 Environment(autoescape=False)", "Web repo XSS", code="from jinja2 import Environment\ndef email_preview(greeting: str) -> str:\n    env = Environment(autoescape=False)\n    return env.from_string('<p>' + greeting + '</p>').render()\n"),
        _case("p4_py_24_xss_mark_safe", "python", "phase4_web_py", True, ["xss"], "CWE-79", "mark_safe() on unescaped user comment", "Django XSS", code="from django.utils.safestring import mark_safe\ndef format_comment(raw_html: str) -> str:\n    return mark_safe('<div class=\"c\">' + raw_html + '</div>')\n"),
        _case("p4_py_25_path_join_open", "python", "phase4_web_py", True, ["path_traversal"], "CWE-22", "os.path.join + open() without containment check", "File download", code="import os\ndef read_upload(filename: str) -> bytes:\n    full = os.path.join('/var/app/uploads', filename)\n    with open(full, 'rb') as fp:\n        return fp.read()\n"),
        _case("p4_py_26_path_mktemp", "python", "phase4_cli_py", True, ["path_traversal"], "CWE-377", "Insecure tempfile.mktemp() race condition", "Temp file", code="import tempfile\ndef create_scratch_path(prefix: str) -> str:\n    return tempfile.mktemp(prefix=prefix)\n"),
        _case("p4_py_27_path_nested_open", "python", "phase4_data_py", True, ["path_traversal"], "CWE-22", "Nested path join passed to open()", "Robustness: nested", code="import os\ndef load_dataset_shard(shard_id: str) -> str:\n    def _resolve(name: str) -> str:\n        return os.path.join('/opt/shards', name)\n    with open(_resolve(shard_id), 'r', encoding='utf-8') as f:\n        return f.read()\n"),
        _case("p4_py_28_deser_pickle", "python", "phase4_data_py", True, ["insecure_deserialization"], "CWE-502", "pickle.loads on untrusted bytes", "Pickle deser", code="import pickle\ndef restore_cache(blob: bytes) -> object:\n    return pickle.loads(blob)\n"),
        _case("p4_py_29_deser_dill", "python", "phase4_data_py", True, ["insecure_deserialization"], "CWE-502", "dill.loads on untrusted payload", "Dill deser", code="import dill\ndef load_task_state(raw_bytes: bytes):\n    return dill.loads(raw_bytes)\n"),
        _case("p4_py_30_deser_yaml", "python", "phase4_cli_py", True, ["insecure_deserialization"], "CWE-502", "yaml.load without SafeLoader", "YAML deser", code="import yaml\ndef read_pipeline_cfg(text: str) -> dict:\n    return yaml.load(text, Loader=yaml.UnsafeLoader)\n"),
        _case("p4_py_31_crypto_md5", "python", "phase4_auth_py", True, ["cryptographic_weakness"], "CWE-328", "hashlib.md5 used for password digest", "Auth weak hash", code="import hashlib\ndef hash_password(pw: str) -> str:\n    return hashlib.md5(pw.encode('utf-8')).hexdigest()\n"),
        _case("p4_py_32_crypto_random", "python", "phase4_auth_py", True, ["cryptographic_weakness"], "CWE-338", "random.choice used to generate API secret", "Auth weak PRNG", code="import random\ndef generate_api_key() -> str:\n    alphabet = 'abcdef0123456789'\n    return ''.join(random.choice(alphabet) for _ in range(32))\n"),
        _case("p4_py_33_ssrf_requests", "python", "phase4_web_py", True, ["ssrf"], "CWE-918", "requests.get on unvalidated webhook URL", "Web SSRF", code="import requests\ndef trigger_callback(hook_url: str) -> int:\n    r = requests.get(hook_url, timeout=4)\n    return r.status_code\n"),
        _case("p4_py_34_ssrf_urlopen", "python", "phase4_web_py", True, ["ssrf"], "CWE-918", "urllib.request.urlopen on unvalidated URL", "Urllib SSRF", code="import urllib.request\ndef proxy_fetch(remote_url: str) -> bytes:\n    with urllib.request.urlopen(remote_url) as resp:\n        return resp.read()\n"),
        _case("p4_py_35_cfg_debug_true", "python", "phase4_web_py", True, ["insecure_config"], "CWE-489", "Flask app.run(debug=True)", "Debug mode", code="def start_server(app) -> None:\n    app.run(host='127.0.0.1', port=5000, debug=True)\n"),
        _case("p4_py_36_cfg_paramiko", "python", "phase4_auth_py", True, ["insecure_config"], "CWE-295", "Paramiko AutoAddPolicy disables host key verification", "SSH config", code="import paramiko\ndef open_ssh(host: str):\n    cli = paramiko.SSHClient()\n    cli.set_missing_host_key_policy(paramiko.AutoAddPolicy())\n    return cli\n"),

        # ==================== 24 PYTHON CLEAN CONTROLS ====================
        _case("p4_clean_py_01_sqlite_param", "python", "phase4_web_py", False, [], "None", "Parameterized ? SQLite query", "Safe SQL", code="import sqlite3\ndef get_item(db_path: str, item_id: int) -> tuple | None:\n    conn = sqlite3.connect(db_path)\n    return conn.cursor().execute('SELECT id, name FROM items WHERE id = ?', (item_id,)).fetchone()\n"),
        _case("p4_clean_py_02_subproc_safe", "python", "phase4_cli_py", False, [], "None", "subprocess.run with shell=False and list args", "Safe subprocess", code="import subprocess\ndef check_disk() -> str:\n    out = subprocess.run(['df', '-h'], shell=False, capture_output=True, text=True)\n    return out.stdout\n"),
        _case("p4_clean_py_03_yaml_safe", "python", "phase4_cli_py", False, [], "None", "yaml.safe_load", "Safe YAML", code="import yaml\ndef load_manifest(raw: str) -> dict:\n    return dict(yaml.safe_load(raw) or {})\n"),
        _case("p4_clean_py_04_defusedxml", "python", "phase4_data_py", False, [], "None", "defusedxml.ElementTree parsing", "Safe XML", code="import defusedxml.ElementTree as ET\ndef root_name(xml_text: str) -> str:\n    return ET.fromstring(xml_text).tag\n"),
        _case("p4_clean_py_05_secrets_token", "python", "phase4_auth_py", False, [], "None", "secrets.token_urlsafe CSPRNG", "Safe PRNG", code="import secrets\ndef mint_session_id() -> str:\n    return secrets.token_urlsafe(32)\n"),
        _case("p4_clean_py_06_sha256_digest", "python", "phase4_auth_py", False, [], "None", "hashlib.sha256", "Strong hash", code="import hashlib\ndef fingerprint(data: bytes) -> str:\n    return hashlib.sha256(data).hexdigest()\n"),
        _case("p4_clean_py_07_md5_nonsec", "python", "phase4_data_py", False, [], "None", "hashlib.new('md5', usedforsecurity=False)", "FP-prone safe API", code="import hashlib\ndef etag_checksum(blob: bytes) -> str:\n    return hashlib.new('md5', blob, usedforsecurity=False).hexdigest()\n"),
        _case("p4_clean_py_08_hmac_const", "python", "phase4_auth_py", False, [], "None", "hmac.compare_digest constant-time check", "Safe auth check", code="import hmac\ndef check_sig(sig_a: str, sig_b: str) -> bool:\n    return hmac.compare_digest(sig_a, sig_b)\n"),
        _case("p4_clean_py_09_html_escape", "python", "phase4_web_py", False, [], "None", "html.escape on user bio", "Safe HTML", code="import html\ndef render_bio(bio: str) -> str:\n    return '<p>' + html.escape(bio) + '</p>'\n"),
        _case("p4_clean_py_10_jinja_autoesc", "python", "phase4_web_py", False, [], "None", "Jinja2 Environment(autoescape=True)", "Safe Jinja2", code="from jinja2 import Environment\ndef render_msg(msg: str) -> str:\n    env = Environment(autoescape=True)\n    return env.from_string('<div>{{ m }}</div>').render(m=msg)\n"),
        _case("p4_clean_py_11_path_contain", "python", "phase4_web_py", False, [], "None", "Path.resolve().is_relative_to containment guard", "Safe path", code="from pathlib import Path\ndef safe_read(base_dir: Path, rel: str) -> str:\n    target = (base_dir / rel).resolve()\n    if not target.is_relative_to(base_dir.resolve()):\n        raise ValueError('Invalid path')\n    return target.read_text(encoding='utf-8')\n"),
        _case("p4_clean_py_12_basename", "python", "phase4_cli_py", False, [], "None", "os.path.basename strips directory traversal", "Safe path", code="import os\ndef safe_filename(user_name: str) -> str:\n    return os.path.basename(user_name)\n"),
        _case("p4_clean_py_13_named_tmp", "python", "phase4_cli_py", False, [], "None", "tempfile.NamedTemporaryFile", "Safe temp file", code="import tempfile\ndef write_temp_note(note: bytes) -> str:\n    with tempfile.NamedTemporaryFile(delete=False) as tmp:\n        tmp.write(note)\n        return tmp.name\n"),
        _case("p4_clean_py_14_ftp_tls", "python", "phase4_auth_py", False, [], "None", "ftplib.FTP_TLS with ssl.create_default_context", "Safe FTP", code="import ftplib\nimport ssl\ndef connect_ftps(host: str) -> ftplib.FTP_TLS:\n    return ftplib.FTP_TLS(host, context=ssl.create_default_context())\n"),
        _case("p4_clean_py_15_paramiko_rej", "python", "phase4_auth_py", False, [], "None", "paramiko.RejectPolicy()", "Safe SSH", code="import paramiko\ndef create_strict_ssh() -> paramiko.SSHClient:\n    c = paramiko.SSHClient()\n    c.set_missing_host_key_policy(paramiko.RejectPolicy())\n    return c\n"),
        _case("p4_clean_py_16_literal_eval", "python", "phase4_data_py", False, [], "None", "ast.literal_eval", "Safe eval alternative", code="import ast\ndef parse_config_dict(raw: str) -> dict:\n    return dict(ast.literal_eval(raw))\n"),
        _case("p4_clean_py_17_eval_const", "python", "phase4_data_py", False, [], "None", "eval() on constant string literal", "FP-prone safe eval", code="def fixed_constant() -> int:\n    expr = '10 + 32'\n    return eval(expr)\n"),
        _case("p4_clean_py_18_exec_const", "python", "phase4_data_py", False, [], "None", "exec() on constant string literal", "FP-prone safe exec", code="def run_fixed_init() -> dict:\n    ns = {}\n    code_str = 'status = \"ready\"'\n    exec(code_str, {}, ns)\n    return ns\n"),
        _case("p4_clean_py_19_json_loads", "python", "phase4_web_py", False, [], "None", "json.loads deserialization", "Safe JSON", code="import json\ndef decode_payload(raw_json: str) -> dict:\n    return dict(json.loads(raw_json))\n"),
        _case("p4_clean_py_20_requests_ver", "python", "phase4_web_py", False, [], "None", "requests.get with constant URL and verify=True", "Safe HTTPS", code="import requests\ndef check_health() -> int:\n    return requests.get('https://status.example.org/health', verify=True, timeout=5).status_code\n"),
        _case("p4_clean_py_21_debug_false", "python", "phase4_web_py", False, [], "None", "DEBUG = False production setting", "Safe config", code="DEBUG = False\ndef is_debug_enabled() -> bool:\n    return DEBUG\n"),
        _case("p4_clean_py_22_idor_owner", "python", "phase4_auth_py", False, [], "None", "Parameterized SQL with owner_id authorization check", "Safe authz", code="def get_owned_doc(cur, doc_id: int, current_user_id: int):\n    return cur.execute('SELECT id, body FROM docs WHERE id = ? AND owner_id = ?', (doc_id, current_user_id)).fetchone()\n"),
        _case("p4_clean_py_23_sha512", "python", "phase4_auth_py", False, [], "None", "hashlib.sha512", "Strong hash", code="import hashlib\ndef digest_512(raw: bytes) -> str:\n    return hashlib.sha512(raw).hexdigest()\n"),
        _case("p4_clean_py_24_logging_dict", "python", "phase4_cli_py", False, [], "None", "logging.config.dictConfig", "Safe logging config", code="import logging.config\ndef configure_logs() -> None:\n    logging.config.dictConfig({'version': 1, 'disable_existing_loggers': False})\n"),

        # ==================== 36 MULTI-REPO JAVASCRIPT VULN ====================
        _case("p4_js_01_pg_plus", "javascript", "phase4_api_js", True, ["sql_injection"], "CWE-89", "Binary + SQL concatenation in pool.query", "API SQLi", code="async function findCustomer(pool, req) {\n  const q = \"SELECT * FROM customers WHERE email = '\" + req.query.email + \"'\";\n  return pool.query(q);\n}\n"),
        _case("p4_js_02_pg_pluseq", "javascript", "phase4_api_js", True, ["sql_injection"], "CWE-89", "+= SQL update into client.query", "API SQLi", code="async function listLogs(client, req) {\n  let sql = 'SELECT id, msg FROM logs WHERE level = ';\n  sql += \"'\" + req.params.lvl + \"'\";\n  return client.query(sql);\n}\n"),
        _case("p4_js_03_knex_raw", "javascript", "phase4_api_js", True, ["sql_injection"], "CWE-89", "knex.raw template literal with req.body", "Knex SQLi", code="async function filterInvoices(knex, req) {\n  return knex.raw(`SELECT * FROM invoices WHERE org = '${req.body.org}'`);\n}\n"),
        _case("p4_js_04_mssql_es2020", "javascript", "phase4_api_js", True, ["sql_injection"], "CWE-89", "ES2020 ?. / ?? + template literal in request.query", "MSSQL ES2020", code="async function getTicket(pool, req) {\n  const id = req.query?.ticketId ?? '';\n  const request = pool.request();\n  return request.query(`SELECT * FROM tickets WHERE id = ${id}`);\n}\n"),
        _case("p4_js_05_concat_sqli", "javascript", "phase4_api_js", True, ["sql_injection"], "CWE-89", ".concat() SQL string in db.query", "Concat SQLi", code="async function fetchRole(db, roleName) {\n  const stmt = 'SELECT * FROM roles WHERE name = '.concat(roleName);\n  return db.query(stmt);\n}\n"),
        _case("p4_js_06_nested_sqli", "javascript", "phase4_api_js", True, ["sql_injection"], "CWE-89", "Nested helper builds template SQL into pool.execute", "Robustness: nested", code="async function runReport(pool, req) {\n  function makeQuery(dept) {\n    return `SELECT count(*) FROM staff WHERE dept = '${dept}'`;\n  }\n  return pool.execute(makeQuery(req.query.dept));\n}\n"),
        _case("p4_js_07_exec_cmd", "javascript", "phase4_worker_js", True, ["command_injection"], "CWE-78", "child_process.exec with req.query", "Worker exec", code="const { exec } = require('child_process');\nfunction digDomain(req, cb) {\n  return exec('dig ' + req.query.domain, cb);\n}\n"),
        _case("p4_js_08_execsync_cmd", "javascript", "phase4_worker_js", True, ["command_injection"], "CWE-78", "execSync with template literal", "Worker execSync", code="const { execSync } = require('child_process');\nfunction countLines(req) {\n  return execSync(`wc -l ${req.body.target}`).toString();\n}\n"),
        _case("p4_js_09_spawn_shell_true", "javascript", "phase4_worker_js", True, ["command_injection"], "CWE-78", "spawn with { shell: true } and dynamic arg", "Spawn shell:true", code="const { spawn } = require('child_process');\nfunction renderPdf(req) {\n  return spawn('wkhtmltopdf', [req.query.url, 'out.pdf'], { shell: true });\n}\n"),
        _case("p4_js_10_spawn_sh_bin", "javascript", "phase4_worker_js", True, ["command_injection"], "CWE-78", "spawn('sh', ['-c', userCmd])", "Spawn shell binary", code="const { spawn } = require('child_process');\nfunction runTask(userCmd) {\n  return spawn('sh', ['-c', userCmd]);\n}\n"),
        _case("p4_js_11_spawn_git_url", "javascript", "phase4_worker_js", True, ["command_injection"], "CWE-78", "spawn('git', ['clone', req.body.repoUrl])", "Spawn git clone", code="const { spawn } = require('child_process');\nfunction mirrorRepo(req) {\n  return spawn('git', ['clone', '--depth', '1', req.body.repoUrl]);\n}\n"),
        _case("p4_js_12_eval_code", "javascript", "phase4_api_js", True, ["code_injection"], "CWE-95", "eval() on req.body.script", "Code injection", code="function evalFormula(req) {\n  return eval(req.body.formula);\n}\n"),
        _case("p4_js_13_new_function", "javascript", "phase4_api_js", True, ["code_injection"], "CWE-95", "new Function(userBody)", "Function constructor", code="function compileFilter(req) {\n  const fn = new Function('item', req.body.expr);\n  return fn;\n}\n"),
        _case("p4_js_14_dyn_require", "javascript", "phase4_worker_js", True, ["code_injection"], "CWE-94", "require(req.query.adapter)", "Dynamic require", code="function loadAdapter(req) {\n  return require('./adapters/' + req.query.adapter);\n}\n"),
        _case("p4_js_15_dyn_method", "javascript", "phase4_api_js", True, ["code_injection"], "CWE-94", "Unchecked ops[req.body.action](req.body.arg)", "Dynamic dispatch", code="function invokeAction(req) {\n  const ops = { echo: (x) => x };\n  return ops[req.body.action](req.body.arg);\n}\n"),
        _case("p4_js_16_unsafe_fmt", "javascript", "phase4_worker_js", True, ["code_injection"], "CWE-134", "util.format with dynamic user format string and extra arg", "Format string", code="const util = require('util');\nfunction formatAudit(req) {\n  const fmt = 'User ' + req.query.name + ' logged from %s';\n  return util.format(fmt, req.ip);\n}\n"),
        _case("p4_js_17_innerhtml_xss", "javascript", "phase4_dom_js", True, ["xss"], "CWE-79", "element.innerHTML assigned dynamic value", "DOM XSS", code="function showAlert(el, msg) {\n  el.innerHTML = '<b>' + msg + '</b>';\n}\n"),
        _case("p4_js_18_outerhtml_xss", "javascript", "phase4_dom_js", True, ["xss"], "CWE-79", "element.outerHTML assigned dynamic value", "DOM XSS", code="function replaceBanner(el, title) {\n  el.outerHTML = `<h1>${title}</h1>`;\n}\n"),
        _case("p4_js_19_doc_write", "javascript", "phase4_dom_js", True, ["xss"], "CWE-79", "document.write with dynamic string", "DOM XSS", code="function embedGreeting(name) {\n  document.write('<p>Hi ' + name + '</p>');\n}\n"),
        _case("p4_js_20_mustache_esc", "javascript", "phase4_dom_js", True, ["xss"], "CWE-79", "Mustache.escape = false", "Template XSS", code="function disableEscaping(Mustache) {\n  Mustache.escape = false;\n}\n"),
        _case("p4_js_21_chained_replace", "javascript", "phase4_dom_js", True, ["xss"], "CWE-79", "Chained non-global .replace('<', '').replace('>', '')", "Incomplete sanit", code="function cleanBio(input) {\n  return String(input).replace('<', '').replace('>', '');\n}\n"),
        _case("p4_js_22_path_join_fs", "javascript", "phase4_api_js", True, ["path_traversal"], "CWE-22", "path.join + fs.readFileSync without containment", "Path traversal", code="const fs = require('fs');\nconst path = require('path');\nfunction serveTemplate(req) {\n  const p = path.join('/var/templates', req.query.tpl);\n  return fs.readFileSync(p, 'utf8');\n}\n"),
        _case("p4_js_23_path_resolve_wf", "javascript", "phase4_worker_js", True, ["path_traversal"], "CWE-22", "path.resolve + fs.writeFileSync", "Path traversal", code="const fs = require('fs');\nconst path = require('path');\nfunction saveArtifact(req, data) {\n  const dest = path.resolve('/tmp/artifacts', req.body.name);\n  fs.writeFileSync(dest, data);\n}\n"),
        _case("p4_js_24_sendfile_path", "javascript", "phase4_api_js", True, ["path_traversal"], "CWE-22", "res.sendFile with path.join(req.params.file)", "Express sendFile", code="const path = require('path');\nfunction downloadDoc(req, res) {\n  const target = path.join(__dirname, 'docs', req.params.file);\n  res.sendFile(target);\n}\n"),
        _case("p4_js_25_nested_path", "javascript", "phase4_worker_js", True, ["path_traversal"], "CWE-22", "Nested helper path.join into fs.createReadStream", "Robustness: nested", code="const fs = require('fs');\nconst path = require('path');\nfunction streamLog(req) {\n  function resolveLog(n) { return path.join('/var/log/app', n); }\n  return fs.createReadStream(resolveLog(req.query.log));\n}\n"),
        _case("p4_js_26_proto_bracket", "javascript", "phase4_api_js", True, ["prototype_pollution"], "CWE-1321", "obj[userKey] = val computed assignment", "Proto pollution", code="function setOption(cfg, req) {\n  const k = req.body.key;\n  cfg[k] = req.body.value;\n  return cfg;\n}\n"),
        _case("p4_js_27_proto_assign", "javascript", "phase4_api_js", True, ["prototype_pollution"], "CWE-1321", "Object.assign(target, JSON.parse(req.body.raw))", "Proto pollution", code="function applyPrefs(prefs, req) {\n  const parsed = JSON.parse(req.body.raw);\n  return Object.assign(prefs, parsed);\n}\n"),
        _case("p4_js_28_proto_direct_json", "javascript", "phase4_api_js", True, ["prototype_pollution"], "CWE-1321", "Object.assign(base, JSON.parse(untrusted))", "Proto pollution", code="function mergePayload(base, untrusted) {\n  return Object.assign(base, JSON.parse(untrusted));\n}\n"),
        _case("p4_js_29_redos_query", "javascript", "phase4_api_js", True, ["redos"], "CWE-1333", "new RegExp(req.query.re)", "ReDoS", code="function filterLines(req, lines) {\n  const rx = new RegExp(req.query.re);\n  return lines.filter(l => rx.test(l));\n}\n"),
        _case("p4_js_30_redos_nested", "javascript", "phase4_worker_js", True, ["redos"], "CWE-1333", "Dynamic RegExp inside nested validator", "Robustness: nested", code="function buildMatcher(pat) {\n  function compile(p) { return new RegExp(p); }\n  return compile(pat);\n}\n"),
        _case("p4_js_31_redos_header", "javascript", "phase4_api_js", True, ["redos"], "CWE-1333", "RegExp(req.headers['x-filter'])", "ReDoS", code="function checkHeader(req, val) {\n  const pat = req.headers['x-filter'];\n  return new RegExp(pat).test(val);\n}\n"),
        _case("p4_js_32_crypto_md5", "javascript", "phase4_config_js", True, ["cryptographic_weakness"], "CWE-328", "crypto.createHash('md5')", "Weak hash", code="const crypto = require('crypto');\nfunction hashToken(tok) {\n  return crypto.createHash('md5').update(tok).digest('hex');\n}\n"),
        _case("p4_js_33_crypto_mathrand", "javascript", "phase4_config_js", True, ["cryptographic_weakness"], "CWE-338", "Math.random() used for session token", "Weak PRNG", code="function createSessionSecret() {\n  return Math.random().toString(36).slice(2);\n}\n"),
        _case("p4_js_34_ws_direct", "javascript", "phase4_config_js", True, ["insecure_config"], "CWE-319", "new WebSocket('ws://...')", "Insecure WS", code="function connectBus() {\n  return new WebSocket('ws://events.internal:8081/stream');\n}\n"),
        _case("p4_js_35_ws_var_uri", "javascript", "phase4_config_js", True, ["insecure_config"], "CWE-319", "Variable-constructed ws:// URI into new WebSocket(uri)", "Source-to-sink WS", code="function openStream(host) {\n  const proto = 'ws://';\n  const uri = proto + host + '/live';\n  return new WebSocket(uri);\n}\n"),
        _case("p4_js_36_csrf_order_bad", "javascript", "phase4_config_js", True, ["insecure_config"], "CWE-352", "express.csrf() registered before express.methodOverride()", "Middleware order", code="function setupMiddleware(express) {\n  express.csrf();\n  express.methodOverride();\n}\n"),

        # ==================== 24 JAVASCRIPT CLEAN CONTROLS ====================
        _case("p4_clean_js_01_pg_param", "javascript", "phase4_api_js", False, [], "None", "Parameterized $1 query", "Safe pg", code="async function getAccount(pool, id) {\n  return pool.query('SELECT id, name FROM accounts WHERE id = $1', [id]);\n}\n"),
        _case("p4_clean_js_02_knex_const", "javascript", "phase4_api_js", False, [], "None", "Constant literal in knex.raw", "Safe knex", code="async function healthCheck(knex) {\n  return knex.raw('SELECT 1 AS alive');\n}\n"),
        _case("p4_clean_js_03_spawn_safe", "javascript", "phase4_worker_js", False, [], "None", "spawn with literal command/args and shell: false", "Safe spawn", code="const { spawn } = require('child_process');\nfunction listLogs() {\n  return spawn('ls', ['-la', '/var/log'], { shell: false });\n}\n"),
        _case("p4_clean_js_04_spawn_git_const", "javascript", "phase4_worker_js", False, [], "None", "spawn('git', ['clone', CONST_URL])", "FP-prone safe git", code="const { spawn } = require('child_process');\nfunction cloneMirror() {\n  const repo = 'https://github.com/example/mirror.git';\n  return spawn('git', ['clone', repo]);\n}\n"),
        _case("p4_clean_js_05_obj_assign_const", "javascript", "phase4_api_js", False, [], "None", "Object.assign with constant JSON.parse", "Safe assign", code="function applyDefaults(cfg) {\n  const base = JSON.parse('{\"timeout\": 5000}');\n  return Object.assign(cfg, base);\n}\n"),
        _case("p4_clean_js_06_hasown_dispatch", "javascript", "phase4_api_js", False, [], "None", "hasOwnProperty check before dynamic dispatch", "Safe dispatch", code="const handlers = { ping: () => 'ok' };\nfunction runHandler(req) {\n  const k = req.body.op;\n  if (!handlers.hasOwnProperty(k)) return null;\n  return handlers[k](req.body.arg);\n}\n"),
        _case("p4_clean_js_07_objkeys_loop", "javascript", "phase4_api_js", False, [], "None", "Object.keys().forEach iterator", "Safe loop dispatch", code="function initPlugins(plugins) {\n  Object.keys(plugins).forEach(name => {\n    plugins[name]();\n  });\n}\n"),
        _case("p4_clean_js_08_fmt_const", "javascript", "phase4_worker_js", False, [], "None", "util.format with constant format string", "Safe format", code="const util = require('util');\nfunction logEvent(ip) {\n  return util.format('Request from %s', ip);\n}\n"),
        _case("p4_clean_js_09_console_single", "javascript", "phase4_worker_js", False, [], "None", "Single-argument console.log", "Safe log", code="function logUser(name) {\n  console.log('User logged in: ' + name);\n}\n"),
        _case("p4_clean_js_10_replace_global", "javascript", "phase4_dom_js", False, [], "None", "Global /g regex replacement", "Safe sanitize", code="function escapeHtml(s) {\n  return String(s).replace(/</g, '&lt;').replace(/>/g, '&gt;');\n}\n"),
        _case("p4_clean_js_11_replace_nonhtml", "javascript", "phase4_dom_js", False, [], "None", "Non-HTML string replace", "Safe string op", code="function normalizeSlug(s) {\n  return String(s).replace(' ', '-');\n}\n"),
        _case("p4_clean_js_12_wss_secure", "javascript", "phase4_config_js", False, [], "None", "Encrypted wss:// WebSocket", "Safe WS", code="function openSecureWs(host) {\n  return new WebSocket('wss://' + String(host) + '/feed');\n}\n"),
        _case("p4_clean_js_13_csrf_order_ok", "javascript", "phase4_config_js", False, [], "None", "express.methodOverride() before express.csrf()", "Safe middleware", code="function setupSafeMiddleware(express) {\n  express.methodOverride();\n  express.csrf();\n}\n"),
        _case("p4_clean_js_14_sha256_crypto", "javascript", "phase4_config_js", False, [], "None", "crypto.createHash('sha256')", "Strong hash", code="const crypto = require('crypto');\nfunction sha256Hex(val) {\n  return crypto.createHash('sha256').update(val).digest('hex');\n}\n"),
        _case("p4_clean_js_15_path_startswith", "javascript", "phase4_api_js", False, [], "None", "resolved.startsWith(baseDir) path containment", "Safe path", code="const fs = require('fs');\nconst path = require('path');\nfunction readSafe(baseDir, rel) {\n  const p = path.resolve(baseDir, rel);\n  if (!p.startsWith(baseDir)) throw new Error('Forbidden');\n  return fs.readFileSync(p, 'utf8');\n}\n"),
        _case("p4_clean_js_16_literal_regex", "javascript", "phase4_api_js", False, [], "None", "Static bounded regex literal", "Safe regex", code="function isUuidPrefix(s) {\n  return /^[0-9a-f]{8}$/i.test(String(s));\n}\n"),
        _case("p4_clean_js_17_innerhtml_const", "javascript", "phase4_dom_js", False, [], "None", "Constant string literal assigned to innerHTML", "Safe DOM", code="function clearPanel(el) {\n  el.innerHTML = '<span>Empty</span>';\n}\n"),
        _case("p4_clean_js_18_eval_const", "javascript", "phase4_api_js", False, [], "None", "Static expression without eval", "Safe math", code="function computeTax(amount) {\n  return Number(amount) * 0.15;\n}\n"),
        _case("p4_clean_js_19_randombytes", "javascript", "phase4_config_js", False, [], "None", "crypto.randomBytes CSPRNG", "Safe CSPRNG", code="const crypto = require('crypto');\nfunction genToken() {\n  return crypto.randomBytes(32).toString('hex');\n}\n"),
        _case("p4_clean_js_20_mssql_param", "javascript", "phase4_api_js", False, [], "None", "Constant SQL string in request.query", "Safe MSSQL", code="async function countUsers(pool) {\n  const request = pool.request();\n  return request.query('SELECT COUNT(*) AS cnt FROM users');\n}\n"),
        _case("p4_clean_js_21_json_parse_safe", "javascript", "phase4_api_js", False, [], "None", "JSON.parse without Object.assign", "Safe JSON", code="function parseBody(raw) {\n  const obj = JSON.parse(raw);\n  return Boolean(obj && obj.ok);\n}\n"),
        _case("p4_clean_js_22_exec_const", "javascript", "phase4_worker_js", False, [], "None", "execSync with constant literal command", "Safe exec", code="const { execSync } = require('child_process');\nfunction nodeVersion() {\n  return execSync('node --version').toString();\n}\n"),
        _case("p4_clean_js_23_require_const", "javascript", "phase4_worker_js", False, [], "None", "require with constant module literal", "Safe require", code="function getPathMod() {\n  return require('path');\n}\n"),
        _case("p4_clean_js_24_settimeout_fn", "javascript", "phase4_worker_js", False, [], "None", "setTimeout with function callback, not string", "Safe timer", code="function scheduleTick(cb) {\n  return setTimeout(() => cb(), 100);\n}\n"),
    ]

    prior_hashes: set[str] = set()
    prior_names: set[str] = set()
    prior_norm: set[str] = set()
    for pdir in [
        ROOT / "experiments" / "eval_cases",
        ROOT / "experiments" / "research_phase2_external" / "dataset",
        ROOT / "experiments" / "research_phase2_1" / "dataset",
        ROOT / "experiments" / "research_phase2_3" / "dataset",
        ROOT / "experiments" / "research_phase2_5" / "dataset",
        ROOT / "experiments" / "research_phase2_6" / "dataset",
        ROOT / "experiments" / "research_phase2_8" / "phase3_dataset",
    ]:
        if pdir.exists():
            for f in pdir.rglob("*"):
                if f.is_file() and f.suffix in {".py", ".js"}:
                    txt = f.read_text(encoding="utf-8", errors="replace")
                    prior_names.add(f.name)
                    prior_hashes.add(_sha256(txt))
                    prior_norm.add(_norm_ws(txt))

    cases_out = []
    near_dups = []
    for sp in specs:
        is_js = sp["language"] == "javascript"
        ext = ".js" if is_js else ".py"
        if sp["inline_code"] is not None:
            content = str(sp["inline_code"])
            src_rel = f"independent_phase4/{sp['repo']}"
            method = "independent_repo_application_case"
        else:
            src: Path = sp["src"]  # type: ignore[assignment]
            content = _strip_hints(src.read_text(encoding="utf-8", errors="replace"))
            src_rel = str(src.relative_to(SOURCES_DIR)).replace("\\", "/")
            method = "pycqa_bandit_unused_example"

        if is_js:
            _parse_js_with_fallbacks(content)
        else:
            ast.parse(content)

        fhash = _sha256(content)
        norm = _norm_ws(content)
        out_name = f"{sp['case_id']}{ext}"
        assert out_name not in prior_names, f"Name overlap: {out_name}"
        assert fhash not in prior_hashes, f"Hash overlap: {out_name}"
        if norm in prior_norm:
            near_dups.append(out_name)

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
            "reviewer_notes": sp["reviewer_notes"],
            "source_repo": sp["repo"],
            "source_url": sp["url"],
            "source_commit": sp["commit"],
            "source_file": src_rel,
            "collection_method": method,
            "license": sp["license"],
            "line_count": len(content.splitlines()),
        })

    # Verify clean controls have 0 non-informational Bandit findings
    rep = ScanReport(target=str(DATASET_DIR))
    run_bandit(DATASET_DIR, rep)
    clean_bandit_hits = [
        {"file": Path(sf.file_path).name, "rule_id": sf.rule_id, "severity": sf.severity, "line": sf.line}
        for sf in rep.findings
        if "clean_" in sf.file_path and sf.rule_id not in _INFORMATIONAL_BANDIT_RULES and sf.severity in {"medium", "high", "critical"}
    ]

    manifest = {
        "dataset_name": "phase4_generalization_robustness",
        "frozen": True,
        "total_cases": len(cases_out),
        "python_cases": sum(1 for c in cases_out if c["language"] == "python"),
        "javascript_cases": sum(1 for c in cases_out if c["language"] == "javascript"),
        "vulnerable_cases": sum(1 for c in cases_out if c["is_vulnerable"]),
        "clean_cases": sum(1 for c in cases_out if not c["is_vulnerable"]),
        "zero_overlap_verified": True,
        "near_duplicates_with_prior": near_dups,
        "clean_non_informational_bandit_hits": clean_bandit_hits,
        "cases": cases_out,
    }
    (P4_DIR / "phase4_dataset_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    audit_md = f"""# Phase 4 Dataset Audit

- **Total Cases:** `{len(cases_out)}` (`{manifest['python_cases']}` Python, `{manifest['javascript_cases']}` JavaScript; `{manifest['vulnerable_cases']}` vulnerable, `{manifest['clean_cases']}` clean controls)
- **Zero Overlap (Phases 1–3):** `true` (`0` filename overlaps, `0` SHA-256 content-hash overlaps)
- **Normalized Whitespace Near-Duplicates:** `{len(near_dups)}` (`{near_dups}`)
- **Bandit Non-Informational Hits on Clean Controls:** `{len(clean_bandit_hits)}` (`{clean_bandit_hits}`)
- **AST Syntax Check:** `120 / 120` parsed cleanly (`ast.parse` for Python, `_parse_js_with_fallbacks` for JavaScript).
"""
    (P4_DIR / "phase4_dataset_audit.md").write_text(audit_md, encoding="utf-8")
    print(f"Frozen Phase 4 dataset: {len(cases_out)} cases (PY={manifest['python_cases']}, JS={manifest['javascript_cases']}, vuln={manifest['vulnerable_cases']}, clean={manifest['clean_cases']}), near_dups={len(near_dups)}, clean_bandit_hits={len(clean_bandit_hits)}")
    return 0 if not clean_bandit_hits else 1


if __name__ == "__main__":
    raise SystemExit(main())
