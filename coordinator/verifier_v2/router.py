"""Language-aware verification coordinator routing Python & JavaScript findings."""

from __future__ import annotations

from pathlib import Path

from coordinator.schema import AgentFinding
from scanners.models import Finding as ScannerFinding

from .js_engine import JavaScriptVerificationEngine
from .models import VerifiedFindingV2
from .python_engine import PythonVerificationEngine

_CATEGORY_ALIASES_V2: dict[str, str] = {
    "sqli": "sql_injection",
    "sql": "sql_injection",
    "cross_site_scripting": "xss",
    "reflected_xss": "xss",
    "stored_xss": "xss",
    "template_injection": "xss",
    "ssti": "xss",
    "broken_access_control": "idor",
    "insecure_direct_object_reference": "idor",
    "arbitrary_file_upload": "path_traversal",
    "insecure_file_upload": "path_traversal",
    "directory_traversal": "path_traversal",
    "os_command_injection": "command_injection",
    "shell_injection": "command_injection",
    "arbitrary_code_execution": "code_injection",
    "remote_code_execution": "code_injection",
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
    "xxe": "xml_vulnerability",
    "xml_external_entity": "xml_vulnerability",
    "regular_expression_dos": "redos",
}


def normalize_category_v2(cat: str) -> str:
    s = cat.strip().lower().replace("-", "_").replace(" ", "_")
    return _CATEGORY_ALIASES_V2.get(s, s)


class LanguageAwareVerifier:
    """Routes findings to language-specific AST/scanner verification engines."""

    def __init__(self, workspace_root: Path) -> None:
        self.workspace_root = workspace_root.resolve()
        self.python_engine = PythonVerificationEngine()
        self.js_engine = JavaScriptVerificationEngine()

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
    ) -> VerifiedFindingV2:
        target = self._resolve_file(finding.file_path, default_file=default_file)
        if target is None:
            return VerifiedFindingV2(
                finding=finding,
                source_agent=source_agent,
                language="unknown",
                status="rejected",
                resolved_line=0,
                reasons=[f"Reported file does not exist within workspace: '{finding.file_path}'"],
                evidence_checks={"file_exists": False},
            )

        ext = target.suffix.lower()
        norm_cat = normalize_category_v2(finding.category)
        if ext == ".py":
            return self.python_engine.verify(finding, norm_cat, target, source_agent, scanner_findings)
        if ext in {".js", ".mjs", ".cjs"}:
            return self.js_engine.verify(finding, norm_cat, target, source_agent, scanner_findings)

        return VerifiedFindingV2(
            finding=finding,
            source_agent=source_agent,
            language=ext.lstrip(".") or "unknown",
            status="unsupported",
            resolved_line=finding.line,
            reasons=[f"Unsupported source language '{ext}' for verification."],
            evidence_checks={"file_exists": True, "supported_language": False},
        )
