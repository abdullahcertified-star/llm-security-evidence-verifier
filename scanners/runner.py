"""Unified runner for real local security scanners (Bandit, Trivy, pip-audit, Semgrep)."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from .models import Finding, ScanReport

PROJECT_ROOT = Path(__file__).resolve().parent.parent
VENV_SCRIPTS = PROJECT_ROOT / ".venv" / "Scripts"
TRIVY_BIN = PROJECT_ROOT / "tools" / "trivy" / "trivy.exe"
TRIVY_CACHE = PROJECT_ROOT / "tools" / "trivy" / ".cache"


def _resolve_tool(name: str, fallback: Path | None = None) -> str | None:
    if fallback and fallback.exists():
        return str(fallback)
    venv_exe = VENV_SCRIPTS / f"{name}.exe"
    if venv_exe.exists():
        return str(venv_exe)
    return shutil.which(name)


def run_bandit(target: Path, report: ScanReport) -> None:
    exe = _resolve_tool("bandit")
    if not exe:
        report.scanners_unavailable["bandit"] = "bandit executable not found"
        return

    proc = subprocess.run(
        [exe, "-r", str(target), "-f", "json", "-q"],
        capture_output=True,
        text=True,
        timeout=120,
    )
    # Bandit exits 0 (no issues) or 1 (issues found); >1 indicates error.
    if proc.returncode not in (0, 1):
        report.errors.append(f"bandit failed (rc={proc.returncode}): {proc.stderr.strip()}")
        return

    report.scanners_executed.append("bandit")
    if not proc.stdout.strip():
        return

    data = json.loads(proc.stdout)
    for item in data.get("results", []):
        cwe_id = item.get("issue_cwe", {}).get("id")
        report.findings.append(
            Finding(
                scanner="bandit",
                rule_id=str(item.get("test_id", "")),
                severity=str(item.get("issue_severity", "UNKNOWN")).lower(),
                file_path=str(item.get("filename", "")),
                line=int(item.get("line_number", 0)),
                message=str(item.get("issue_text", "")),
                cwe=f"CWE-{cwe_id}" if cwe_id else "",
                code_snippet=str(item.get("code", "")).strip(),
            )
        )


def run_trivy(target: Path, report: ScanReport) -> None:
    exe = _resolve_tool("trivy", TRIVY_BIN)
    if not exe:
        report.scanners_unavailable["trivy"] = "trivy executable not found"
        return

    TRIVY_CACHE.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [
            exe,
            "fs",
            "--format",
            "json",
            "--quiet",
            "--cache-dir",
            str(TRIVY_CACHE),
            "--scanners",
            "vuln,misconfig,secret",
            str(target),
        ],
        capture_output=True,
        text=True,
        timeout=300,
    )
    if proc.returncode != 0:
        report.errors.append(f"trivy failed (rc={proc.returncode}): {proc.stderr.strip()}")
        return

    report.scanners_executed.append("trivy")
    if not proc.stdout.strip():
        return

    data = json.loads(proc.stdout)
    for res in data.get("Results", []) or []:
        rel_target = str(res.get("Target", ""))
        for vuln in res.get("Vulnerabilities", []) or []:
            report.findings.append(
                Finding(
                    scanner="trivy",
                    rule_id=str(vuln.get("VulnerabilityID", "")),
                    severity=str(vuln.get("Severity", "UNKNOWN")).lower(),
                    file_path=rel_target,
                    line=0,
                    message=(
                        f"{vuln.get('PkgName')}=={vuln.get('InstalledVersion')}: "
                        f"{vuln.get('Title') or vuln.get('Description', '')[:160]}"
                    ),
                    cwe=",".join(vuln.get("CweIDs", []) or []),
                )
            )
        for sec in res.get("Secrets", []) or []:
            report.findings.append(
                Finding(
                    scanner="trivy",
                    rule_id=str(sec.get("RuleID", "secret")),
                    severity=str(sec.get("Severity", "high")).lower(),
                    file_path=rel_target,
                    line=int(sec.get("StartLine", 0)),
                    message=str(sec.get("Title", "Hardcoded secret detected")),
                )
            )
        for mis in res.get("Misconfigurations", []) or []:
            report.findings.append(
                Finding(
                    scanner="trivy",
                    rule_id=str(mis.get("ID", "")),
                    severity=str(mis.get("Severity", "UNKNOWN")).lower(),
                    file_path=rel_target,
                    line=0,
                    message=str(mis.get("Title", mis.get("Description", ""))),
                )
            )


def run_pip_audit(target: Path, report: ScanReport) -> None:
    exe = _resolve_tool("pip-audit")
    if not exe:
        report.scanners_unavailable["pip-audit"] = "pip-audit executable not found"
        return

    req_files = [target] if target.is_file() and target.name == "requirements.txt" else list(target.rglob("requirements.txt"))
    if not req_files:
        return

    report.scanners_executed.append("pip-audit")
    for req in req_files:
        proc = subprocess.run(
            [exe, "-r", str(req), "-f", "json", "--progress-spinner", "off"],
            capture_output=True,
            text=True,
            timeout=120,
        )
        if proc.returncode not in (0, 1):
            report.errors.append(f"pip-audit failed on {req} (rc={proc.returncode}): {proc.stderr.strip()}")
            continue
        if not proc.stdout.strip():
            continue
        data = json.loads(proc.stdout)
        for dep in data.get("dependencies", []):
            for vuln in dep.get("vulns", []):
                fix = ", ".join(vuln.get("fix_versions", []) or [])
                fix_note = f" (fix: {fix})" if fix else ""
                report.findings.append(
                    Finding(
                        scanner="pip-audit",
                        rule_id=str(vuln.get("id", "")),
                        severity="high",
                        file_path=str(req),
                        line=0,
                        message=f"{dep.get('name')}=={dep.get('version')}: {vuln.get('description', '')[:160]}{fix_note}",
                    )
                )


def run_semgrep(target: Path, report: ScanReport) -> None:
    exe = _resolve_tool("semgrep")
    if not exe:
        report.scanners_unavailable["semgrep"] = (
            "semgrep not installed (ruamel.yaml.clib does not build on Python 3.14 Windows)"
        )
        return

    proc = subprocess.run(
        [exe, "--config", "auto", "--json", "--quiet", str(target)],
        capture_output=True,
        text=True,
        timeout=180,
    )
    if proc.returncode not in (0, 1):
        report.errors.append(f"semgrep failed (rc={proc.returncode}): {proc.stderr.strip()}")
        return

    report.scanners_executed.append("semgrep")
    if not proc.stdout.strip():
        return
    data = json.loads(proc.stdout)
    for res in data.get("results", []):
        extra = res.get("extra", {})
        report.findings.append(
            Finding(
                scanner="semgrep",
                rule_id=str(res.get("check_id", "")),
                severity=str(extra.get("severity", "WARNING")).lower(),
                file_path=str(res.get("path", "")),
                line=int(res.get("start", {}).get("line", 0)),
                message=str(extra.get("message", "")),
            )
        )


def scan_target(target_path: str | Path) -> ScanReport:
    """Run all available local security scanners on target_path and return a ScanReport."""
    target = Path(target_path).resolve()
    if not target.exists():
        raise FileNotFoundError(f"Scan target does not exist: {target}")

    report = ScanReport(target=str(target))
    run_bandit(target, report)
    run_trivy(target, report)
    run_pip_audit(target, report)
    run_semgrep(target, report)
    return report
