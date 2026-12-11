"""Automated Git-branch security remediation and verification workflow."""

from __future__ import annotations

import ast
import asyncio
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dashboard.generator import utc_now_iso, write_reports
from mcp_server.server import (
    explain_security_finding,
    review_patch,
    suggest_secure_fix,
)
from scanners.runner import scan_target

_CODE_BLOCK_RE = re.compile(r"```(?:python)?\s*\n(.*?)```", re.DOTALL | re.IGNORECASE)


def _extract_python_code(model_output: str) -> str:
    matches = _CODE_BLOCK_RE.findall(model_output)
    if not matches:
        raise ValueError("Model output did not contain a fenced Python code block.")
    candidate = max(matches, key=len).strip()
    ast.parse(candidate)
    return candidate + "\n"


def _run_git(args: list[str]) -> str:
    proc = subprocess.run(
        ["git", "-C", str(PROJECT_ROOT), *args],
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout.strip()


def _compare_findings(before: list[dict[str, Any]], after: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    def key(item: dict[str, Any]) -> tuple[str, str, str, int]:
        return (item["scanner"], item["rule_id"], item["file_path"], int(item["line"]))

    before_map = {key(f): f for f in before}
    after_map = {key(f): f for f in after}

    resolved = [f for k, f in before_map.items() if k not in after_map]
    remaining = [f for k, f in after_map.items() if k in before_map]
    new = [f for k, f in after_map.items() if k not in before_map]
    return {"resolved": resolved, "remaining": remaining, "new": new}


async def run_remediation(
    target_dir: Path,
    source_file: Path,
    test_module: str,
) -> dict[str, Any]:
    """Execute the full authorized remediation workflow on a separate Git branch."""
    if not target_dir.exists() or not source_file.exists():
        raise FileNotFoundError("Target directory or source file does not exist.")

    original_branch = _run_git(["rev-parse", "--abbrev-ref", "HEAD"])
    if _run_git(["status", "--porcelain"]):
        raise RuntimeError(
            "Working tree has uncommitted changes. Commit or stash before running automated remediation."
        )

    # 1-2. Scan authorized application & collect real findings
    before_report = scan_target(target_dir)
    code_findings = [
        f for f in before_report.findings
        if Path(f.file_path).resolve() == source_file.resolve()
    ]
    if not code_findings:
        raise RuntimeError(f"No scanner findings found in {source_file}")

    # 3-4. Explain findings and generate a proposed patch via local Ollama MCP tools
    summary_text = "\n".join(
        f"- [{f.scanner}] {f.rule_id} (line {f.line}, {f.severity}): {f.message}"
        for f in code_findings
    )
    ai_explanation = await explain_security_finding(
        finding=f"Multiple Bandit findings in {source_file.name}:\n{summary_text}",
        severity="high",
        cwe="CWE-89,CWE-78,CWE-798",
    )

    original_code = source_file.read_text(encoding="utf-8")
    fix_response = await suggest_secure_fix(
        code=original_code,
        vulnerability=(
            f"Fix all security issues reported by Bandit in this file while preserving "
            f"exact function signatures and unit test behavior:\n{summary_text}\n"
            f"Also escape HTML in render_greeting using html.escape, enforce ownership "
            f"in get_record_idor, and sanitize filename in save_uploaded_file with os.path.basename."
        ),
        language="python",
    )
    patched_code = _extract_python_code(fix_response)

    # 5. Independent patch review before committing to branch
    patch_review = await review_patch(
        original_code=original_code,
        patched_code=patched_code,
        vulnerability=summary_text,
        language="python",
    )

    # 6. Create separate Git branch and apply patch
    branch_name = f"remediation/{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    _run_git(["checkout", "-b", branch_name])
    try:
        source_file.write_text(patched_code, encoding="utf-8")

        # 7. Run unit tests and security scans again
        test_proc = subprocess.run(
            [sys.executable, "-m", "unittest", test_module],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
            timeout=60,
        )
        tests_passed = test_proc.returncode == 0
        after_report = scan_target(target_dir)

        _run_git(["add", str(source_file.relative_to(PROJECT_ROOT))])
        _run_git(["commit", "-m", f"Security remediation proposal for {source_file.name}"])
    finally:
        # Return to original branch so main stays untouched until human approval
        _run_git(["checkout", original_branch])

    # 8-9. Compare results and generate reports + dashboard
    before_dict = before_report.to_dict()
    after_dict = after_report.to_dict()
    comparison = _compare_findings(before_dict["findings"], after_dict["findings"])

    report_data: dict[str, Any] = {
        "timestamp": utc_now_iso(),
        "target": str(target_dir),
        "source_file": str(source_file),
        "branch_name": branch_name,
        "tests_passed": tests_passed,
        "test_output": (test_proc.stdout + "\n" + test_proc.stderr).strip(),
        "before_scan": before_dict,
        "after_scan": after_dict,
        "comparison": comparison,
        "ai_explanation": ai_explanation,
        "patch_review": patch_review,
    }
    outputs = write_reports(report_data, PROJECT_ROOT / "reports")
    report_data["report_files"] = {k: str(v) for k, v in outputs.items()}
    return report_data


def main() -> None:
    result = asyncio.run(
        run_remediation(
            target_dir=PROJECT_ROOT / "demo_app",
            source_file=PROJECT_ROOT / "demo_app" / "app.py",
            test_module="demo_app.test_app",
        )
    )
    print(f"Remediation branch: {result['branch_name']}")
    print(f"Unit tests passed: {result['tests_passed']}")
    print(
        f"Findings: before={result['before_scan']['total_findings']}, "
        f"after={result['after_scan']['total_findings']}, "
        f"resolved={len(result['comparison']['resolved'])}, "
        f"new={len(result['comparison']['new'])}"
    )
    print("Report files:", result["report_files"])
    print("HUMAN APPROVAL REQUIRED before merging into main.")


if __name__ == "__main__":
    main()
