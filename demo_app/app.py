"""Intentionally vulnerable local demo application for authorized defensive security testing."""

from __future__ import annotations

import os
import sqlite3
import subprocess

# Sensitive information exposure (hardcoded secret for scanner testing)
API_SECRET_KEY = "sk-demo-hardcoded-secret-key-12345"
DEBUG_MODE = True


def init_db(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        "CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, username TEXT, role TEXT, owner_id INTEGER)"
    )
    cur.execute("DELETE FROM users")
    cur.execute("INSERT INTO users (id, username, role, owner_id) VALUES (1, 'alice', 'user', 1)")
    cur.execute("INSERT INTO users (id, username, role, owner_id) VALUES (2, 'bob', 'admin', 2)")
    conn.commit()
    conn.close()


def find_user_by_name(db_path: str, username: str):
    """SQL injection vulnerability (string interpolation in SQLite query)."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    query = f"SELECT id, username, role FROM users WHERE username = '{username}'"
    cur.execute(query)
    row = cur.fetchone()
    conn.close()
    return row


def render_greeting(name: str) -> str:
    """Reflected XSS vulnerability (unescaped user input in HTML)."""
    return f"<html><body><h1>Hello, {name}!</h1></body></html>"


def get_record_idor(db_path: str, record_id: int, current_user_id: int):
    """Broken access control / IDOR (missing ownership check on current_user_id)."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT id, username, role, owner_id FROM users WHERE id = ?", (record_id,))
    row = cur.fetchone()
    conn.close()
    return row


def save_uploaded_file(upload_dir: str, filename: str, data: bytes) -> str:
    """Insecure file upload / path traversal (unsanitized filename)."""
    target = os.path.join(upload_dir, filename)
    with open(target, "wb") as f:
        f.write(data)
    return target


def run_diagnostic(host: str) -> str:
    """Command injection risk via shell=True."""
    out = subprocess.check_output(f"echo Checking {host}", shell=True, text=True)
    return out.strip()
