"""Generates JSON, Markdown, and HTML security dashboards from remediation runs."""

from __future__ import annotations

import html
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _badge_color(severity: str) -> str:
    return {
        "critical": "#dc2626",
        "high": "#ea580c",
        "medium": "#d97706",
        "low": "#2563eb",
    }.get(severity.lower(), "#6b7280")


def write_reports(report_data: dict[str, Any], output_dir: Path) -> dict[str, Path]:
    """Write JSON, Markdown, and HTML dashboard files into output_dir."""
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "remediation_report.json"
    md_path = output_dir / "remediation_report.md"
    html_path = output_dir / "dashboard.html"

    json_path.write_text(json.dumps(report_data, indent=2), encoding="utf-8")

    before_count = report_data["before_scan"]["total_findings"]
    after_count = report_data["after_scan"]["total_findings"]
    resolved_count = len(report_data["comparison"]["resolved"])
    remaining_count = len(report_data["comparison"]["remaining"])
    tests_ok = report_data["tests_passed"]
    branch = report_data["branch_name"]
    collab = report_data.get("collaboration") or {}
    telemetry = report_data.get("telemetry") or {}

    md_lines = [
        "# Security Remediation Report",
        "",
        f"- **Generated:** {report_data['timestamp']}",
        f"- **Target:** `{report_data['target']}`",
        f"- **Git Branch (unmerged):** `{branch}`",
        f"- **Approval Status:** `PENDING HUMAN APPROVAL`",
        f"- **Unit Tests:** `{'PASSED' if tests_ok else 'FAILED'}`",
        f"- **Findings Before:** {before_count}",
        f"- **Findings After:** {after_count}",
        f"- **Resolved Findings:** {resolved_count}",
        f"- **Remaining Findings:** {remaining_count}",
        "",
        "## Scanners Executed",
        "",
        f"- Executed: {', '.join(report_data['before_scan']['scanners_executed'])}",
    ]
    if report_data["before_scan"]["scanners_unavailable"]:
        for name, reason in report_data["before_scan"]["scanners_unavailable"].items():
            md_lines.append(f"- Unavailable (`{name}`): {reason}")

    md_lines.extend(["", "## AI Vulnerability Explanation", "", report_data["ai_explanation"], ""])
    md_lines.extend(["## Independent Patch Review", "", report_data["patch_review"], ""])
    md_lines.extend([
        "## Next Step (Human Approval Required)",
        "",
        f"Review changes on branch `{branch}` (`git diff main..{branch}`) and merge only if approved:",
        "",
        "```powershell",
        f"git checkout main",
        f"git merge --no-ff {branch}",
        "```",
    ])
    md_path.write_text("\n".join(md_lines), encoding="utf-8")

    # Build HTML rows
    before_keys = {
        (f["scanner"], f["rule_id"], f["file_path"], f["line"])
        for f in report_data["before_scan"]["findings"]
    }
    after_keys = {
        (f["scanner"], f["rule_id"], f["file_path"], f["line"])
        for f in report_data["after_scan"]["findings"]
    }

    rows_html = []
    for f in report_data["before_scan"]["findings"]:
        key = (f["scanner"], f["rule_id"], f["file_path"], f["line"])
        status = "RESOLVED" if key not in after_keys else "REMAINING"
        status_bg = "#16a34a" if status == "RESOLVED" else "#64748b"
        sev = str(f["severity"]).upper()
        rows_html.append(
            "<tr>"
            f"<td>{html.escape(f['scanner'])}</td>"
            f"<td><code>{html.escape(f['rule_id'])}</code></td>"
            f"<td><span class='badge' style='background:{_badge_color(sev)}'>{html.escape(sev)}</span></td>"
            f"<td><code>{html.escape(Path(f['file_path']).name)}:{f['line']}</code></td>"
            f"<td>{html.escape(f['message'])}</td>"
            f"<td><span class='badge' style='background:{status_bg}'>{status}</span></td>"
            "</tr>"
        )

    for f in report_data["after_scan"]["findings"]:
        key = (f["scanner"], f["rule_id"], f["file_path"], f["line"])
        if key not in before_keys:
            sev = str(f["severity"]).upper()
            rows_html.append(
                "<tr>"
                f"<td>{html.escape(f['scanner'])}</td>"
                f"<td><code>{html.escape(f['rule_id'])}</code></td>"
                f"<td><span class='badge' style='background:{_badge_color(sev)}'>{html.escape(sev)}</span></td>"
                f"<td><code>{html.escape(Path(f['file_path']).name)}:{f['line']}</code></td>"
                f"<td>{html.escape(f['message'])}</td>"
                "<td><span class='badge' style='background:#dc2626'>NEW</span></td>"
                "</tr>"
            )

    collab_section = ""
    if collab or telemetry:
        routing_cat = html.escape(str(collab.get("routing_category", "N/A")))
        a1_cnt = html.escape(str(collab.get("agent_1_findings", "N/A")))
        a2_cnt = html.escape(str(collab.get("agent_2_findings", "N/A")))
        agreed = html.escape(", ".join(collab.get("agreed_categories", [])) or "none")
        disagree = html.escape("; ".join(collab.get("disagreements", [])) or "none")
        elapsed = html.escape(str(telemetry.get("execution_time_sec", "N/A")))
        ram_used = html.escape(str(telemetry.get("ram_used_mb", "N/A")))
        vram_used = html.escape(str(telemetry.get("vram_mb", "N/A")))
        collab_section = f"""
    <h2>Two-Agent Collaboration &amp; Telemetry <span class='badge' style='background:#7c3aed'>MODEL CLAIMS</span></h2>
    <div class="cards">
      <div class="card"><div class="label">Routing Category</div><div class="val">{routing_cat}</div></div>
      <div class="card"><div class="label">Agent 1 / Agent 2 Findings</div><div class="val">{a1_cnt} / {a2_cnt}</div></div>
      <div class="card"><div class="label">Execution Time</div><div class="val">{elapsed}s</div></div>
      <div class="card"><div class="label">RAM / VRAM (MB)</div><div class="val">{ram_used} / {vram_used}</div></div>
    </div>
    <p><strong>Agreed Categories:</strong> {agreed}<br/><strong>Disagreements:</strong> {disagree}</p>
"""

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>Local AI Cybersecurity Dashboard</title>
  <style>
    body {{ font-family: system-ui, -apple-system, sans-serif; background: #0f172a; color: #e2e8f0; margin: 0; padding: 24px; }}
    .container {{ max-width: 1120px; margin: 0 auto; }}
    h1, h2 {{ color: #f8fafc; }}
    .cards {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 12px; margin: 16px 0 24px; }}
    .card {{ background: #1e293b; border: 1px solid #334155; border-radius: 10px; padding: 16px; }}
    .card .label {{ font-size: 12px; color: #94a3b8; text-transform: uppercase; }}
    .card .val {{ font-size: 26px; font-weight: 700; margin-top: 6px; }}
    .banner {{ background: #422006; border: 1px solid #f59e0b; color: #fde68a; padding: 14px 18px; border-radius: 8px; margin-bottom: 20px; }}
    table {{ width: 100%; border-collapse: collapse; background: #1e293b; border-radius: 8px; overflow: hidden; }}
    th, td {{ text-align: left; padding: 10px 12px; border-bottom: 1px solid #334155; font-size: 14px; vertical-align: top; }}
    th {{ background: #0f172a; color: #94a3b8; font-weight: 600; }}
    .badge {{ display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 700; color: #fff; }}
    pre {{ background: #020617; border: 1px solid #334155; border-radius: 8px; padding: 14px; white-space: pre-wrap; font-size: 13px; line-height: 1.5; }}
  </style>
</head>
<body>
  <div class="container">
    <h1>Local AI Cybersecurity Dashboard</h1>
    <p>Target: <code>{html.escape(report_data['target'])}</code> · Branch: <code>{html.escape(branch)}</code> · Generated: {html.escape(report_data['timestamp'])}</p>

    <div class="banner">
      <strong>Human Approval Required:</strong> Changes are isolated on branch <code>{html.escape(branch)}</code>. Inspect <code>git diff main..{html.escape(branch)}</code> before merging.
    </div>

    <div class="cards">
      <div class="card"><div class="label">Findings Before</div><div class="val">{before_count}</div></div>
      <div class="card"><div class="label">Findings After</div><div class="val">{after_count}</div></div>
      <div class="card"><div class="label">Resolved</div><div class="val" style="color:#4ade80">{resolved_count}</div></div>
      <div class="card"><div class="label">Unit Tests</div><div class="val" style="color:{'#4ade80' if tests_ok else '#f87171'}">{'PASS' if tests_ok else 'FAIL'}</div></div>
    </div>

    <h2>Scanner Findings (Before vs. After) <span class='badge' style='background:#059669'>VERIFIED SCANNERS</span></h2>
    <table>
      <thead>
        <tr><th>Scanner</th><th>Rule</th><th>Severity</th><th>Location</th><th>Message</th><th>Status</th></tr>
      </thead>
      <tbody>
        {''.join(rows_html)}
      </tbody>
    </table>

    {collab_section}

    <h2>AI Vulnerability Explanation (qwen2.5-coder:3b) <span class='badge' style='background:#7c3aed'>MODEL CLAIM</span></h2>
    <pre>{html.escape(report_data['ai_explanation'])}</pre>

    <h2>Independent Patch Review <span class='badge' style='background:#7c3aed'>MODEL CLAIM</span></h2>
    <pre>{html.escape(report_data['patch_review'])}</pre>
  </div>
</body>
</html>
"""
    html_path.write_text(html_doc, encoding="utf-8")

    return {"json": json_path, "markdown": md_path, "html": html_path}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
