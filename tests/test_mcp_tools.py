"""End-to-end verification tests for the Cybersecurity MCP server tools."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mcp_server.config import _validate_local_ollama_url
from mcp_server.server import (
    analyze_vulnerability,
    explain_security_finding,
    mcp,
    review_code,
    review_patch,
    suggest_secure_fix,
)

VULN_CODE = """\
import sqlite3

def get_user(db_path: str, username: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(f"SELECT id, role FROM users WHERE username = '{username}'")
    return cur.fetchone()
"""

PATCHED_CODE = """\
import sqlite3

def get_user(db_path: str, username: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT id, role FROM users WHERE username = ?", (username,))
    return cur.fetchone()
"""


def test_validation() -> None:
    try:
        _validate_local_ollama_url("http://example.com:11434")
        raise AssertionError("Non-local URL should have been rejected")
    except ValueError:
        pass

    res1 = asyncio.run(review_code(code="   ", language="python"))
    assert res1.startswith("[VALIDATION_ERROR]"), f"Expected validation error, got: {res1}"

    res2 = asyncio.run(explain_security_finding(finding="XSS", severity="superhigh"))
    assert res2.startswith("[VALIDATION_ERROR]"), f"Expected validation error, got: {res2}"

    res3 = asyncio.run(review_code(code="x = 1", language="python; rm -rf /"))
    assert res3.startswith("[VALIDATION_ERROR]"), f"Expected validation error, got: {res3}"
    print("[PASS] Input validation & localhost-only URL checks passed.")


async def test_mcp_registration_and_tools() -> None:
    tools = await mcp.list_tools()
    tool_names = sorted(t.name for t in tools)
    expected = sorted([
        "review_code",
        "analyze_vulnerability",
        "explain_security_finding",
        "suggest_secure_fix",
        "review_patch",
    ])
    assert set(expected).issubset(set(tool_names)), f"Missing tools from {expected} in {tool_names}"
    print(f"[PASS] Registered MCP tools: {tool_names}")

    r1 = await review_code(code=VULN_CODE, language="python", context="SQLite user lookup")
    assert not r1.startswith("[ERROR]") and not r1.startswith("[VALIDATION_ERROR]"), r1
    print(f"[PASS] review_code ({len(r1)} chars):\n{r1[:300]}...\n")

    r2 = await analyze_vulnerability(
        code=VULN_CODE,
        finding="Possible SQL injection via f-string in cursor.execute",
        scanner="bandit",
        file_path="app/db.py",
    )
    assert not r2.startswith("[ERROR]") and not r2.startswith("[VALIDATION_ERROR]"), r2
    print(f"[PASS] analyze_vulnerability ({len(r2)} chars):\n{r2[:300]}...\n")

    r3 = await explain_security_finding(
        finding="SQL Injection via string interpolation in SQLite query",
        severity="high",
        cwe="CWE-89",
    )
    assert not r3.startswith("[ERROR]") and not r3.startswith("[VALIDATION_ERROR]"), r3
    print(f"[PASS] explain_security_finding ({len(r3)} chars):\n{r3[:300]}...\n")

    r4 = await suggest_secure_fix(
        code=VULN_CODE,
        vulnerability="SQL injection in get_user()",
        language="python",
    )
    assert not r4.startswith("[ERROR]") and not r4.startswith("[VALIDATION_ERROR]"), r4
    print(f"[PASS] suggest_secure_fix ({len(r4)} chars):\n{r4[:300]}...\n")

    r5 = await review_patch(
        original_code=VULN_CODE,
        patched_code=PATCHED_CODE,
        vulnerability="SQL injection in get_user()",
        language="python",
    )
    assert not r5.startswith("[ERROR]") and not r5.startswith("[VALIDATION_ERROR]"), r5
    print(f"[PASS] review_patch ({len(r5)} chars):\n{r5[:300]}...\n")


if __name__ == "__main__":
    test_validation()
    asyncio.run(test_mcp_registration_and_tools())
    print("[ALL TESTS PASSED]")
