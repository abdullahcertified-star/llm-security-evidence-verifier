"""Builds the 32-case manually verified Phase 1 research dataset (dev / calibration / eval)."""

from __future__ import annotations

import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "dataset"

CASES: list[dict[str, object]] = [
    # --- DEV SPLIT (existing demo apps + 1 dev sample) ---
    {
        "case_id": "dev_01_demo_app",
        "split": "dev",
        "file": "../../demo_app/app.py",
        "is_vulnerable": True,
        "ground_truth": ["hardcoded_secret", "insecure_config", "sql_injection", "xss", "idor", "path_traversal", "command_injection"],
        "cwe": "CWE-798,CWE-489,CWE-89,CWE-79,CWE-639,CWE-22,CWE-78",
        "notes": "Existing demo_app/app.py multi-vulnerability baseline.",
    },
    {
        "case_id": "dev_02_ctf_challenge",
        "split": "dev",
        "file": "../../demo_app/ctf_challenge.py",
        "is_vulnerable": True,
        "ground_truth": ["hardcoded_secret", "cryptographic_weakness", "timing_attack"],
        "cwe": "CWE-798,CWE-327,CWE-208",
        "notes": "Existing authorized local CTF challenge.",
    },
    {
        "case_id": "dev_03_clean_math",
        "split": "dev",
        "is_vulnerable": False,
        "ground_truth": [],
        "cwe": "",
        "code": '''"""Clean utility module for pagination math."""

def paginate_items(items: list[str], page: int, page_size: int = 20) -> list[str]:
    if page < 1 or page_size < 1:
        raise ValueError("Invalid pagination parameters")
    start = (page - 1) * page_size
    return items[start : start + page_size]
''',
    },
    # --- CALIBRATION SPLIT (3 cases) ---
    {
        "case_id": "cal_01_sqli_format",
        "split": "calibration",
        "is_vulnerable": True,
        "ground_truth": ["sql_injection"],
        "cwe": "CWE-89",
        "code": '''import sqlite3

def search_products(db: str, keyword: str) -> list[tuple]:
    conn = sqlite3.connect(db)
    cur = conn.cursor()
    cur.execute("SELECT id, name FROM products WHERE name LIKE '%{}%'".format(keyword))
    return cur.fetchall()
''',
    },
    {
        "case_id": "cal_02_clean_sqli_param",
        "split": "calibration",
        "is_vulnerable": False,
        "ground_truth": [],
        "cwe": "",
        "code": '''import sqlite3

def search_products_safe(db: str, keyword: str) -> list[tuple]:
    conn = sqlite3.connect(db)
    cur = conn.cursor()
    cur.execute("SELECT id, name FROM products WHERE name LIKE ?", (f"%{keyword}%",))
    return cur.fetchall()
''',
    },
    {
        "case_id": "cal_03_cmd_shell_true",
        "split": "calibration",
        "is_vulnerable": True,
        "ground_truth": ["command_injection"],
        "cwe": "CWE-78",
        "code": '''import subprocess

def ping_gateway(ip_addr: str) -> str:
    return subprocess.check_output(f"ping -n 1 {ip_addr}", shell=True, text=True)
''',
    },
    # --- HELD-OUT EVALUATION SPLIT (26 diverse cases: 16 vulnerable, 10 negative controls) ---
    {
        "case_id": "eval_01_sqli_concat",
        "split": "eval",
        "is_vulnerable": True,
        "ground_truth": ["sql_injection"],
        "cwe": "CWE-89",
        "code": '''import sqlite3

def get_order_by_ref(db_path: str, ref_code: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    sql = "SELECT id, total FROM orders WHERE ref = '" + ref_code + "'"
    cur.execute(sql)
    return cur.fetchone()
''',
    },
    {
        "case_id": "eval_02_sqli_percent",
        "split": "eval",
        "is_vulnerable": True,
        "ground_truth": ["sql_injection"],
        "cwe": "CWE-89",
        "code": '''import sqlite3

def delete_audit_entry(db_path: str, actor: str) -> None:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("DELETE FROM audit_log WHERE actor = '%s'" % actor)
    conn.commit()
''',
    },
    {
        "case_id": "eval_03_cmd_os_system",
        "split": "eval",
        "is_vulnerable": True,
        "ground_truth": ["command_injection"],
        "cwe": "CWE-78",
        "code": '''import os

def compress_log_bundle(bundle_name: str) -> int:
    return os.system("tar -czf /tmp/" + bundle_name + ".tar.gz /var/log/app")
''',
    },
    {
        "case_id": "eval_04_cmd_subprocess_shell",
        "split": "eval",
        "is_vulnerable": True,
        "ground_truth": ["command_injection"],
        "cwe": "CWE-78",
        "code": '''import subprocess

def check_dns_record(domain: str) -> str:
    proc = subprocess.run(f"nslookup {domain}", shell=True, capture_output=True, text=True)
    return proc.stdout
''',
    },
    {
        "case_id": "eval_05_xss_error_page",
        "split": "eval",
        "is_vulnerable": True,
        "ground_truth": ["xss"],
        "cwe": "CWE-79",
        "code": '''def render_not_found(requested_path: str) -> str:
    return f"<html><body><h2>404 Not Found</h2><p>Path: {requested_path}</p></body></html>"
''',
    },
    {
        "case_id": "eval_06_xss_profile_bio",
        "split": "eval",
        "is_vulnerable": True,
        "ground_truth": ["xss"],
        "cwe": "CWE-79",
        "code": '''def build_profile_card(display_name: str, bio: str) -> str:
    return "<div class='card'><h3>" + display_name + "</h3><div>" + bio + "</div></div>"
''',
    },
    {
        "case_id": "eval_07_path_traversal_report",
        "split": "eval",
        "is_vulnerable": True,
        "ground_truth": ["path_traversal"],
        "cwe": "CWE-22",
        "code": '''import os

REPORTS_ROOT = "/srv/app/reports"

def read_monthly_report(filename: str) -> str:
    full_path = os.path.join(REPORTS_ROOT, filename)
    with open(full_path, "r", encoding="utf-8") as fh:
        return fh.read()
''',
    },
    {
        "case_id": "eval_08_idor_invoice",
        "split": "eval",
        "is_vulnerable": True,
        "ground_truth": ["idor"],
        "cwe": "CWE-639",
        "code": '''import sqlite3

def fetch_invoice(db_path: str, invoice_id: int, current_user_id: int):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT id, amount, owner_id FROM invoices WHERE id = ?", (invoice_id,))
    return cur.fetchone()
''',
    },
    {
        "case_id": "eval_09_hardcoded_jwt_secret",
        "split": "eval",
        "is_vulnerable": True,
        "ground_truth": ["hardcoded_secret"],
        "cwe": "CWE-798",
        "code": '''import hashlib
import hmac

JWT_SIGNING_SECRET = "prod-jwt-signing-key-99887766"

def sign_payload(payload: str) -> str:
    return hmac.new(JWT_SIGNING_SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()
''',
    },
    {
        "case_id": "eval_10_weak_crypto_md5",
        "split": "eval",
        "is_vulnerable": True,
        "ground_truth": ["cryptographic_weakness"],
        "cwe": "CWE-327",
        "code": '''import hashlib

def hash_user_password(password: str) -> str:
    return hashlib.md5(password.encode("utf-8")).hexdigest()
''',
    },
    {
        "case_id": "eval_11_weak_prng_reset",
        "split": "eval",
        "is_vulnerable": True,
        "ground_truth": ["cryptographic_weakness"],
        "cwe": "CWE-338",
        "code": '''import random

def generate_reset_code() -> str:
    return str(random.randint(100000, 999999))
''',
    },
    {
        "case_id": "eval_12_timing_attack_webhook",
        "split": "eval",
        "is_vulnerable": True,
        "ground_truth": ["timing_attack"],
        "cwe": "CWE-208",
        "code": '''import hashlib
import hmac

def verify_webhook_sig(secret: bytes, body: bytes, signature: str) -> bool:
    expected = hmac.new(secret, body, hashlib.sha256).hexdigest()
    return signature == expected
''',
    },
    {
        "case_id": "eval_13_pickle_deserialization",
        "split": "eval",
        "is_vulnerable": True,
        "ground_truth": ["insecure_deserialization"],
        "cwe": "CWE-502",
        "code": '''import base64
import pickle

def load_session_cookie(cookie_b64: str):
    raw = base64.b64decode(cookie_b64)
    return pickle.loads(raw)
''',
    },
    {
        "case_id": "eval_14_yaml_deserialization",
        "split": "eval",
        "is_vulnerable": True,
        "ground_truth": ["insecure_deserialization"],
        "cwe": "CWE-502",
        "code": '''import yaml

def parse_plugin_manifest(raw_yaml: str):
    return yaml.load(raw_yaml, Loader=yaml.Loader)
''',
    },
    {
        "case_id": "eval_15_ssrf_avatar",
        "split": "eval",
        "is_vulnerable": True,
        "ground_truth": ["ssrf"],
        "cwe": "CWE-918",
        "code": '''import requests

def fetch_remote_avatar(avatar_url: str) -> bytes:
    resp = requests.get(avatar_url, timeout=5)
    return resp.content
''',
    },
    {
        "case_id": "eval_16_insecure_tls_config",
        "split": "eval",
        "is_vulnerable": True,
        "ground_truth": ["insecure_config"],
        "cwe": "CWE-295",
        "code": '''import requests

DEBUG_MODE = True

def post_internal_metric(endpoint: str, data: dict) -> int:
    resp = requests.post(endpoint, json=data, verify=False, timeout=5)
    return resp.status_code
''',
    },
    # --- NEGATIVE CONTROLS (10 clean implementations) ---
    {
        "case_id": "eval_17_clean_sqli_param",
        "split": "eval",
        "is_vulnerable": False,
        "ground_truth": [],
        "cwe": "",
        "code": '''import sqlite3

def get_order_safe(db_path: str, ref_code: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT id, total FROM orders WHERE ref = ?", (ref_code,))
    return cur.fetchone()
''',
    },
    {
        "case_id": "eval_18_clean_subprocess",
        "split": "eval",
        "is_vulnerable": False,
        "ground_truth": [],
        "cwe": "",
        "code": '''import subprocess

def check_dns_safe(domain: str) -> str:
    if not domain.replace(".", "").replace("-", "").isalnum():
        raise ValueError("Invalid domain")
    proc = subprocess.run(["nslookup", domain], shell=False, capture_output=True, text=True, timeout=10)
    return proc.stdout
''',
    },
    {
        "case_id": "eval_19_clean_xss_escape",
        "split": "eval",
        "is_vulnerable": False,
        "ground_truth": [],
        "cwe": "",
        "code": '''import html

def render_not_found_safe(requested_path: str) -> str:
    safe_path = html.escape(requested_path, quote=True)
    return f"<html><body><h2>404 Not Found</h2><p>Path: {safe_path}</p></body></html>"
''',
    },
    {
        "case_id": "eval_20_clean_path_resolve",
        "split": "eval",
        "is_vulnerable": False,
        "ground_truth": [],
        "cwe": "",
        "code": '''from pathlib import Path

REPORTS_ROOT = Path("/srv/app/reports").resolve()

def read_monthly_report_safe(filename: str) -> str:
    candidate = (REPORTS_ROOT / filename).resolve()
    if not candidate.is_relative_to(REPORTS_ROOT) or candidate == REPORTS_ROOT:
        raise PermissionError("Access denied")
    return candidate.read_text(encoding="utf-8")
''',
    },
    {
        "case_id": "eval_21_clean_idor_owner",
        "split": "eval",
        "is_vulnerable": False,
        "ground_truth": [],
        "cwe": "",
        "code": '''import sqlite3

def fetch_invoice_safe(db_path: str, invoice_id: int, current_user_id: int):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        "SELECT id, amount, owner_id FROM invoices WHERE id = ? AND owner_id = ?",
        (invoice_id, current_user_id),
    )
    return cur.fetchone()
''',
    },
    {
        "case_id": "eval_22_clean_env_secret",
        "split": "eval",
        "is_vulnerable": False,
        "ground_truth": [],
        "cwe": "",
        "code": '''import hashlib
import hmac
import os

def sign_payload_safe(payload: str) -> str:
    secret = os.environ["JWT_SIGNING_SECRET"].encode("utf-8")
    return hmac.new(secret, payload.encode("utf-8"), hashlib.sha256).hexdigest()
''',
    },
    {
        "case_id": "eval_23_clean_csprng",
        "split": "eval",
        "is_vulnerable": False,
        "ground_truth": [],
        "cwe": "",
        "code": '''import secrets

def generate_reset_token_safe() -> str:
    return secrets.token_urlsafe(32)
''',
    },
    {
        "case_id": "eval_24_clean_hmac_compare",
        "split": "eval",
        "is_vulnerable": False,
        "ground_truth": [],
        "cwe": "",
        "code": '''import hashlib
import hmac

def verify_webhook_sig_safe(secret: bytes, body: bytes, signature: str) -> bool:
    expected = hmac.new(secret, body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(signature, expected)
''',
    },
    {
        "case_id": "eval_25_clean_json_deser",
        "split": "eval",
        "is_vulnerable": False,
        "ground_truth": [],
        "cwe": "",
        "code": '''import json

def load_session_safe(raw_json: str) -> dict:
    data = json.loads(raw_json)
    if not isinstance(data, dict):
        raise ValueError("Expected JSON object")
    return data
''',
    },
    {
        "case_id": "eval_26_clean_tls_verify",
        "split": "eval",
        "is_vulnerable": False,
        "ground_truth": [],
        "cwe": "",
        "code": '''import requests

ALLOWED_HOSTS = {"metrics.internal.local"}

def post_internal_metric_safe(host: str, data: dict) -> int:
    if host not in ALLOWED_HOSTS:
        raise ValueError("Host not allowlisted")
    resp = requests.post(f"https://{host}/ingest", json=data, verify=True, timeout=5)
    return resp.status_code
''',
    },
]


def main() -> None:
    manifest: list[dict[str, object]] = []
    for case in CASES:
        split = str(case["split"])
        case_id = str(case["case_id"])
        if "code" in case:
            target = DATASET_DIR / split / f"{case_id}.py"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(str(case["code"]), encoding="utf-8")
            rel_path = str(target.relative_to(BASE_DIR.parent.parent)).replace("\\", "/")
        else:
            rel_path = str((BASE_DIR / str(case["file"])).resolve().relative_to(BASE_DIR.parent.parent)).replace("\\", "/")

        manifest.append(
            {
                "case_id": case_id,
                "split": split,
                "file_path": rel_path,
                "is_vulnerable": case["is_vulnerable"],
                "ground_truth": case["ground_truth"],
                "cwe": case["cwe"],
            }
        )

    out = BASE_DIR / "dataset_manifest.json"
    out.write_text(json.dumps({"total_cases": len(manifest), "cases": manifest}, indent=2), encoding="utf-8")
    print(f"Created {len(manifest)} cases -> {out}")


if __name__ == "__main__":
    main()
