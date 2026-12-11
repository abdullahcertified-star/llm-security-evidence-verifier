"""Evidence-verification mechanism for cybersecurity findings.

Model agreement never counts as evidence. Every claimed finding is checked
against actual workspace files, line numbers, code snippets, deterministic
AST/pattern rules, and scanner outputs (Bandit) to classify it as
'confirmed', 'rejected', or 'inconclusive'.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Callable, Literal

from pydantic import BaseModel, Field

from coordinator.schema import AgentFinding
from scanners.models import Finding as ScannerFinding

VerificationStatus = Literal["confirmed", "rejected", "inconclusive"]


class VerifiedFinding(BaseModel):
    """A finding annotated with independent verification results."""

    finding: AgentFinding
    source_agent: str
    status: VerificationStatus
    reasons: list[str] = Field(default_factory=list)
    evidence_checks: dict[str, bool] = Field(default_factory=dict)


_CATEGORY_PATTERNS: dict[str, list[re.Pattern[str]]] = {
    "sql_injection": [
        re.compile(r"\.execute\s*\(\s*(f['\"]|['\"].*%|\.format|\w+\s*\+)", re.IGNORECASE),
        re.compile(r"(SELECT|INSERT|UPDATE|DELETE)\b.*(\{|%s|\+\s*\w+)", re.IGNORECASE),
    ],
    "command_injection": [
        re.compile(r"subprocess\.\w+\(.*shell\s*=\s*True", re.IGNORECASE),
        re.compile(r"\bos\.system\s*\(", re.IGNORECASE),
        re.compile(r"\bos\.popen\s*\(", re.IGNORECASE),
    ],
    "xss": [
        re.compile(r"<\s*(html|body|h1|div|p|script|span)[^>]*>.*\{", re.IGNORECASE),
        re.compile(r"render_template_string\s*\(", re.IGNORECASE),
    ],
    "path_traversal": [
        re.compile(r"os\.path\.join\s*\(", re.IGNORECASE),
        re.compile(r"\bopen\s*\(", re.IGNORECASE),
    ],
    "hardcoded_secret": [
        re.compile(r"(SECRET|API_KEY|PASSWORD|TOKEN|PIN|SALT)\w*\s*=\s*['\"][^'\"]{3,}['\"]", re.IGNORECASE),
        re.compile(r"==\s*['\"][0-9a-zA-Z_-]{4,}['\"]"),
    ],
    "cryptographic_weakness": [
        re.compile(r"hashlib\.(md5|sha1)\s*\(", re.IGNORECASE),
        re.compile(r"\brandom\.(randint|choice|random)\s*\(", re.IGNORECASE),
    ],
    "timing_attack": [
        re.compile(r"\b(token|pin|secret|sig|signature|hmac|digest)\b.*==", re.IGNORECASE),
        re.compile(r"==.*\b(token|pin|secret|sig|signature|hmac|digest)\b", re.IGNORECASE),
    ],
    "insecure_deserialization": [
        re.compile(r"\bpickle\.loads?\s*\(", re.IGNORECASE),
        re.compile(r"\byaml\.load\s*\((?!.*Loader\s*=\s*yaml\.SafeLoader)", re.IGNORECASE),
    ],
    "ssrf": [
        re.compile(r"\brequests\.(get|post|request)\s*\(", re.IGNORECASE),
        re.compile(r"\burllib\.request\.urlopen\s*\(", re.IGNORECASE),
    ],
    "insecure_config": [
        re.compile(r"\bDEBUG(_MODE)?\s*=\s*True\b", re.IGNORECASE),
        re.compile(r"verify\s*=\s*False", re.IGNORECASE),
        re.compile(r"0\.0\.0\.0"),
    ],
    "idor": [
        re.compile(r"WHERE\s+id\s*=", re.IGNORECASE),
        re.compile(r"\b(user_id|record_id|account_id|owner_id)\b", re.IGNORECASE),
    ],
}

_SAFE_GUARD_PATTERNS: dict[str, list[re.Pattern[str]]] = {
    "sql_injection": [re.compile(r"\.execute\s*\(\s*['\"][^'\"]*\?[^'\"]*['\"]\s*,")],
    "command_injection": [re.compile(r"shell\s*=\s*False", re.IGNORECASE)],
    "xss": [re.compile(r"html\.escape\s*\(", re.IGNORECASE)],
    "path_traversal": [re.compile(r"(is_relative_to|os\.path\.basename)", re.IGNORECASE)],
    "timing_attack": [re.compile(r"hmac\.compare_digest\s*\(", re.IGNORECASE)],
    "insecure_deserialization": [re.compile(r"SafeLoader|safe_load|json\.loads", re.IGNORECASE)],
    "insecure_config": [re.compile(r"verify\s*=\s*True|\bDEBUG(_MODE)?\s*=\s*False\b", re.IGNORECASE)],
}


def _normalize_cat(cat: str) -> str:
    s = cat.strip().lower().replace("-", "_").replace(" ", "_")
    aliases = {
        "sqli": "sql_injection",
        "cross_site_scripting": "xss",
        "reflected_xss": "xss",
        "broken_access_control": "idor",
        "arbitrary_file_upload": "path_traversal",
        "os_command_injection": "command_injection",
        "sensitive_information_exposure": "hardcoded_secret",
        "hardcoded_password": "hardcoded_secret",
        "security_misconfiguration": "insecure_config",
        "weak_hash": "cryptographic_weakness",
        "hashing": "cryptographic_weakness",
        "string_comparison": "timing_attack",
    }
    return aliases.get(s, s)


class EvidenceVerifier:
    """Independently verifies AI-claimed findings against source code and deterministic tools."""

    def __init__(self, workspace_root: Path) -> None:
        self.workspace_root = workspace_root.resolve()

    def _resolve_file(self, file_path: str, default_file: Path | None = None) -> Path | None:
        if not file_path.strip():
            return default_file if (default_file and default_file.exists()) else None
        candidate = Path(file_path)
        if not candidate.is_absolute():
            candidate = (self.workspace_root / candidate).resolve()
        else:
            candidate = candidate.resolve()
        if not candidate.is_relative_to(self.workspace_root):
            return None
        return candidate if candidate.is_file() else None

    def verify_finding(
        self,
        finding: AgentFinding,
        source_agent: str,
        default_file: Path | None = None,
        scanner_findings: list[ScannerFinding] | None = None,
        safe_test_fn: Callable[[], bool] | None = None,
    ) -> VerifiedFinding:
        reasons: list[str] = []
        target = self._resolve_file(finding.file_path, default_file=default_file)
        file_exists = target is not None
        if not file_exists:
            return VerifiedFinding(
                finding=finding,
                source_agent=source_agent,
                status="rejected",
                reasons=[f"Reported file does not exist within workspace: '{finding.file_path}'"],
                evidence_checks={"file_exists": False, "line_valid": False, "snippet_matched": False, "corroborated": False},
            )

        lines = target.read_text(encoding="utf-8", errors="replace").splitlines()
        num_lines = len(lines)
        line_num = finding.line

        if line_num < 0 or line_num > num_lines:
            return VerifiedFinding(
                finding=finding,
                source_agent=source_agent,
                status="rejected",
                reasons=[f"Line {line_num} is out of bounds (file has {num_lines} lines)."],
                evidence_checks={"file_exists": True, "line_valid": False, "snippet_matched": False, "corroborated": False},
            )

        line_valid = line_num > 0
        window = "\n".join(
            lines[max(0, line_num - 3) : min(num_lines, line_num + 3)] if line_valid else lines
        )

        # Check snippet / identifier overlap
        snippet_matched = False
        if finding.evidence.strip():
            tokens = [t for t in re.findall(r"[A-Za-z_][A-Za-z0-9_]{2,}", finding.evidence) if len(t) >= 3]
            if tokens:
                hits = sum(1 for t in tokens if t in window)
                snippet_matched = hits >= max(1, min(2, len(tokens)))
        elif line_valid and lines[line_num - 1].strip():
            snippet_matched = True

        # Deterministic pattern + safe-guard check
        cat = _normalize_cat(finding.category)
        patterns = _CATEGORY_PATTERNS.get(cat, [])
        guards = _SAFE_GUARD_PATTERNS.get(cat, [])

        pattern_hit = any(p.search(window) for p in patterns)
        guard_hit = any(g.search(window) for g in guards)

        # Check Bandit scanner corroboration
        scanner_hit = False
        if scanner_findings:
            for sf in scanner_findings:
                if Path(sf.file_path).resolve() == target.resolve():
                    if line_num == 0 or abs(sf.line - line_num) <= 3:
                        scanner_hit = True
                        break

        # Optional safe reproducible test check
        safe_test_passed: bool | None = None
        if safe_test_fn is not None:
            safe_test_passed = bool(safe_test_fn())

        # Verify Python AST parses cleanly
        ast_valid = True
        if target.suffix == ".py":
            try:
                ast.parse("\n".join(lines))
            except SyntaxError:
                ast_valid = False

        corroborated = (pattern_hit and not guard_hit) or scanner_hit
        if safe_test_passed is True:
            corroborated = True

        checks = {
            "file_exists": file_exists,
            "line_valid": line_valid,
            "snippet_matched": snippet_matched,
            "pattern_hit": pattern_hit,
            "guard_hit": guard_hit,
            "scanner_hit": scanner_hit,
            "ast_valid": ast_valid,
            "corroborated": corroborated,
        }

        if guard_hit and not scanner_hit:
            reasons.append(f"Safe guard detected in code window for '{cat}'; rejecting claim.")
            status: VerificationStatus = "rejected"
        elif corroborated and (line_valid or snippet_matched):
            reasons.append(f"Confirmed via deterministic {'scanner' if scanner_hit else 'pattern/test'} evidence.")
            status = "confirmed"
        elif line_valid and snippet_matched:
            reasons.append("Code location exists, but deterministic rules/scanners did not confirm the vulnerability.")
            status = "inconclusive"
        else:
            reasons.append("Insufficient evidence: snippet/line not matched and no deterministic corroboration.")
            status = "rejected"

        return VerifiedFinding(
            finding=finding,
            source_agent=source_agent,
            status=status,
            reasons=reasons,
            evidence_checks=checks,
        )
