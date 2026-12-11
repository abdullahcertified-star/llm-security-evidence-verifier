"""Milestone 5 & 6 verification: run real scanners on demo_app and analyze findings via MCP tools."""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from mcp_server.server import analyze_vulnerability, review_code
from scanners.runner import scan_target


async def main() -> None:
    demo_dir = PROJECT_ROOT / "demo_app"
    print(f"Scanning {demo_dir}...")
    report = scan_target(demo_dir)

    print("Scanners executed:", report.scanners_executed)
    print("Scanners unavailable:", report.scanners_unavailable)
    print("Errors:", report.errors)
    print(f"Total findings: {len(report.findings)}")

    assert "bandit" in report.scanners_executed, "Bandit did not execute"
    assert "trivy" in report.scanners_executed, "Trivy did not execute"
    assert "pip-audit" in report.scanners_executed, "pip-audit did not execute"
    assert len(report.findings) > 0, "Expected real scanner findings on demo_app"

    for f in report.findings[:8]:
        print(f"  - [{f.scanner}] ({f.severity}) {f.rule_id} @ {Path(f.file_path).name}:{f.line} -> {f.message[:100]}")

    app_code = (demo_dir / "app.py").read_text(encoding="utf-8")

    print("\n--- Milestone 5: MCP review_code on demo_app/app.py ---")
    review = await review_code(code=app_code, language="python", context="Local demo_app security review")
    assert not review.startswith("[ERROR]") and not review.startswith("[VALIDATION_ERROR]"), review
    print(review[:600], "...\n")

    bandit_findings = [f for f in report.findings if f.scanner == "bandit"]
    assert bandit_findings, "Expected Bandit findings on demo_app/app.py"
    first = bandit_findings[0]
    print(f"--- Milestone 5/6: MCP analyze_vulnerability on {first.rule_id} ---")
    analysis = await analyze_vulnerability(
        code=app_code,
        finding=json.dumps(first.to_dict(), indent=2),
        scanner=first.scanner,
        file_path="demo_app/app.py",
    )
    assert not analysis.startswith("[ERROR]") and not analysis.startswith("[VALIDATION_ERROR]"), analysis
    print(analysis[:600], "...\n")
    print("[MILESTONE 5 & 6 TESTS PASSED]")


if __name__ == "__main__":
    asyncio.run(main())
