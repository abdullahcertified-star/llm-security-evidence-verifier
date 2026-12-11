"""Language-aware verification coordinator v2.2 (Phase 2.4)."""

from __future__ import annotations

from pathlib import Path

from coordinator.schema import AgentFinding
from scanners.models import Finding as ScannerFinding

from .js_engine import JavaScriptVerificationEngineV2_2
from .models import VerifiedFindingV2_2
from .python_engine import PythonVerificationEngineV2_2

TAXONOMY_GUIDANCE_V2_2 = (
    "Use exact category names from this taxonomy (do NOT collapse distinct classes into 'insecure_config' or 'xss'):\n"
    "- 'sql_injection': dynamic/concatenated/f-string SQL passed to execute/query/raw/extra\n"
    "- 'command_injection': shell=True, os.system, os.popen, child_process.exec, spawn with shell/dynamic args\n"
    "- 'code_injection': eval, exec, Function, dynamic require\n"
    "- 'xss': unescaped HTML rendering, innerHTML, document.write, autoescape=False\n"
    "- 'path_traversal': unsanitized user paths in open/readFile/writeFile/path.join/path.resolve\n"
    "- 'hardcoded_secret': hardcoded passwords, API keys, tokens, HMAC secrets\n"
    "- 'cryptographic_weakness': weak hashes (md5/sha1), predictable PRNGs (random module, Math.random, crypto.pseudoRandomBytes)\n"
    "- 'insecure_deserialization': pickle, dill, marshal, yaml.load without SafeLoader\n"
    "- 'xml_vulnerability': xml.etree, minidom, pulldom, xml.sax without defusedxml\n"
    "- 'ssrf': unvalidated URLs passed to urlopen/requests/fetch\n"
    "- 'redos': non-literal/dynamic RegExp construction\n"
    "- 'prototype_pollution': dynamic object bracket assignment obj[key] = val or untrusted Object.assign\n"
    "- 'insecure_config': DEBUG=True, verify=False, unencrypted ws:// WebSocket URIs\n"
    "- 'timing_attack': non-constant-time == comparison on tokens/secrets/signatures\n"
    "- 'idor': missing authorization/ownership checks on object lookup"
)

_CATEGORY_ALIASES_V2_2: dict[str, str] = {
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
    "insecure_websocket": "insecure_config",
    "unencrypted_websocket": "insecure_config",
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
    "xml_injection": "xml_vulnerability",
    "regular_expression_dos": "redos",
}


def normalize_category_v2_2(cat: str) -> str:
    s = cat.strip().lower().replace("-", "_").replace(" ", "_")
    return _CATEGORY_ALIASES_V2_2.get(s, s)


class LanguageAwareVerifierV2_2:
    """Routes findings to language-specific AST/scanner verification engines (v2.2)."""

    def __init__(self, workspace_root: Path) -> None:
        self.workspace_root = workspace_root.resolve()
        self.python_engine = PythonVerificationEngineV2_2()
        self.js_engine = JavaScriptVerificationEngineV2_2()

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
    ) -> VerifiedFindingV2_2:
        target = self._resolve_file(finding.file_path, default_file=default_file)
        if target is None:
            return VerifiedFindingV2_2(
                finding=finding,
                source_agent=source_agent,
                language="unknown",
                status="rejected",
                resolved_line=0,
                reasons=[f"Reported file does not exist within workspace: '{finding.file_path}'"],
                evidence_checks={"file_exists": False},
            )

        ext = target.suffix.lower()
        norm_cat = normalize_category_v2_2(finding.category)
        if ext == ".py":
            return self.python_engine.verify(finding, norm_cat, target, source_agent, scanner_findings)
        if ext in {".js", ".mjs", ".cjs"}:
            return self.js_engine.verify(finding, norm_cat, target, source_agent, scanner_findings)

        return VerifiedFindingV2_2(
            finding=finding,
            source_agent=source_agent,
            language=ext.lstrip(".") or "unknown",
            status="unsupported",
            resolved_line=finding.line,
            reasons=[f"Unsupported source language '{ext}' for verification."],
            evidence_checks={"file_exists": True, "supported_language": False},
        )
