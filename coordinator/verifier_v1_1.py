"""Evidence-verification mechanism v1.1 for cybersecurity findings.

Improvements over v1.0 (addressing Phase 1 validation audit):
1. Supports HTML concatenation (+, %, .format) in XSS deterministic patterns.
2. Supports multi-line SQL variable construction and % formatting in SQLi patterns.
3. Adds line-location fallback via evidence token matching when line==0 or off-window,
   still requiring deterministic pattern or scanner corroboration.
4. Expands category aliases for cryptographic_weakness and insecure_deserialization.
5. Preserves all safe-guard rejections and records structured verification logs.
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


class VerifiedFindingV1_1(BaseModel):
    """Structured verification record with full auditability."""

    finding: AgentFinding
    source_agent: str
    status: VerificationStatus
    resolved_line: int = 0
    reasons: list[str] = Field(default_factory=list)
    evidence_checks: dict[str, bool] = Field(default_factory=dict)


_CATEGORY_PATTERNS: dict[str, list[re.Pattern[str]]] = {
    "sql_injection": [
        re.compile(r"\.execute\s*\(\s*(f['\"]|['\"].*%|\.format|\w+\s*\+)", re.IGNORECASE),
        re.compile(r"(SELECT|INSERT|UPDATE|DELETE)\b.*(\{|%s|\+\s*\w+|\.format\s*\()", re.IGNORECASE),
        re.compile(r"\b(sql|query)\s*=\s*.*(\+|f['\"]|%|\.format)", re.IGNORECASE),
    ],
    "command_injection": [
        re.compile(r"subprocess\.\w+\(.*shell\s*=\s*True", re.IGNORECASE),
        re.compile(r"\bos\.system\s*\(", re.IGNORECASE),
        re.compile(r"\bos\.popen\s*\(", re.IGNORECASE),
    ],
    "xss": [
        re.compile(r"<\s*(html|body|h[1-6]|div|p|script|span)[^>]*>.*(\{|\+\s*\w+|%|\.format)", re.IGNORECASE),
        re.compile(r"['\"]<\w+[^>]*>['\"]\s*\+\s*\w+", re.IGNORECASE),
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
    "idor": [re.compile(r"AND\s+owner_id\s*=\s*\?", re.IGNORECASE)],
}

_CATEGORY_ALIASES: dict[str, str] = {
    "sqli": "sql_injection",
    "sql": "sql_injection",
    "cross_site_scripting": "xss",
    "reflected_xss": "xss",
    "stored_xss": "xss",
    "broken_access_control": "idor",
    "insecure_direct_object_reference": "idor",
    "arbitrary_file_upload": "path_traversal",
    "insecure_file_upload": "path_traversal",
    "os_command_injection": "command_injection",
    "shell_injection": "command_injection",
    "sensitive_information_exposure": "hardcoded_secret",
    "hardcoded_password": "hardcoded_secret",
    "hardcoded_credentials": "hardcoded_secret",
    "security_misconfiguration": "insecure_config",
    "weak_hash": "cryptographic_weakness",
    "weak_hashing": "cryptographic_weakness",
    "insecure_hashing": "cryptographic_weakness",
    "weak_cryptography": "cryptographic_weakness",
    "weak_crypto": "cryptographic_weakness",
    "weak_prng": "cryptographic_weakness",
    "insecure_randomness": "cryptographic_weakness",
    "predictable_random": "cryptographic_weakness",
    "hashing": "cryptographic_weakness",
    "string_comparison": "timing_attack",
    "deserialization": "insecure_deserialization",
    "unsafe_deserialization": "insecure_deserialization",
    "pickle_deserialization": "insecure_deserialization",
    "yaml_deserialization": "insecure_deserialization",
}


def normalize_category_v1_1(cat: str) -> str:
    s = cat.strip().lower().replace("-", "_").replace(" ", "_")
    return _CATEGORY_ALIASES.get(s, s)


class EvidenceVerifierV1_1:
    """Independently verifies AI-claimed findings with improved pattern & line-window matching."""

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

    def _locate_best_line(
        self,
        lines: list[str],
        reported_line: int,
        evidence: str,
        patterns: list[re.Pattern[str]],
    ) -> int:
        """If reported_line is 0 or off-window, locate matching evidence/pattern line."""
        if 1 <= reported_line <= len(lines):
            return reported_line
        tokens = [t for t in re.findall(r"[A-Za-z_][A-Za-z0-9_]{2,}", evidence) if len(t) >= 3]
        for idx, line_text in enumerate(lines, start=1):
            if any(p.search(line_text) for p in patterns):
                return idx
        if tokens:
            for idx, line_text in enumerate(lines, start=1):
                if any(t in line_text for t in tokens):
                    return idx
        return 0

    def verify_finding(
        self,
        finding: AgentFinding,
        source_agent: str,
        default_file: Path | None = None,
        scanner_findings: list[ScannerFinding] | None = None,
        safe_test_fn: Callable[[], bool] | None = None,
    ) -> VerifiedFindingV1_1:
        reasons: list[str] = []
        target = self._resolve_file(finding.file_path, default_file=default_file)
        if target is None:
            return VerifiedFindingV1_1(
                finding=finding,
                source_agent=source_agent,
                status="rejected",
                resolved_line=0,
                reasons=[f"Reported file does not exist within workspace: '{finding.file_path}'"],
                evidence_checks={"file_exists": False, "line_valid": False, "snippet_matched": False, "corroborated": False},
            )

        lines = target.read_text(encoding="utf-8", errors="replace").splitlines()
        num_lines = len(lines)
        if finding.line < 0 or finding.line > num_lines:
            return VerifiedFindingV1_1(
                finding=finding,
                source_agent=source_agent,
                status="rejected",
                resolved_line=0,
                reasons=[f"Line {finding.line} is out of bounds (file has {num_lines} lines)."],
                evidence_checks={"file_exists": True, "line_valid": False, "snippet_matched": False, "corroborated": False},
            )

        cat = normalize_category_v1_1(finding.category)
        patterns = _CATEGORY_PATTERNS.get(cat, [])
        guards = _SAFE_GUARD_PATTERNS.get(cat, [])

        resolved_line = self._locate_best_line(lines, finding.line, finding.evidence, patterns)
        line_valid = resolved_line > 0
        window = "\n".join(
            lines[max(0, resolved_line - 4) : min(num_lines, resolved_line + 4)] if line_valid else lines
        )

        # Snippet matching (window-level, or fallback to file-level if pattern matches)
        snippet_matched = False
        if finding.evidence.strip():
            tokens = [t for t in re.findall(r"[A-Za-z_][A-Za-z0-9_]{2,}", finding.evidence) if len(t) >= 3]
            if tokens:
                hits = sum(1 for t in tokens if t in window)
                snippet_matched = hits >= 1
        elif line_valid and lines[resolved_line - 1].strip():
            snippet_matched = True

        pattern_hit = any(p.search(window) for p in patterns)
        guard_hit = any(g.search(window) for g in guards)

        scanner_hit = False
        if scanner_findings:
            for sf in scanner_findings:
                if Path(sf.file_path).resolve() == target.resolve():
                    if resolved_line == 0 or abs(sf.line - resolved_line) <= 4:
                        scanner_hit = True
                        break

        safe_test_passed: bool | None = None
        if safe_test_fn is not None:
            safe_test_passed = bool(safe_test_fn())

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
            "file_exists": True,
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
            reasons.append(f"Confirmed via deterministic {'scanner' if scanner_hit else 'pattern/test'} evidence at line {resolved_line}.")
            status = "confirmed"
        elif line_valid and snippet_matched:
            reasons.append("Code location exists, but deterministic rules/scanners did not confirm the vulnerability.")
            status = "inconclusive"
        else:
            reasons.append("Insufficient evidence: snippet/line not matched and no deterministic corroboration.")
            status = "rejected"

        return VerifiedFindingV1_1(
            finding=finding,
            source_agent=source_agent,
            status=status,
            resolved_line=resolved_line,
            reasons=reasons,
            evidence_checks=checks,
        )
