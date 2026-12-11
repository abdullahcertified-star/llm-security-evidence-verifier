"""Language-aware verification coordinator v2.3 (Phase 2.5)."""

from __future__ import annotations

from pathlib import Path

from coordinator.schema import AgentFinding
from coordinator.verifier_v2_2.js_engine import JavaScriptVerificationEngineV2_2
from coordinator.verifier_v2_2.router import TAXONOMY_GUIDANCE_V2_2, normalize_category_v2_2
from scanners.models import Finding as ScannerFinding

from .models import VerifiedFindingV2_3
from .python_engine import PythonVerificationEngineV2_3

TAXONOMY_GUIDANCE_V2_3 = TAXONOMY_GUIDANCE_V2_2
normalize_category_v2_3 = normalize_category_v2_2


class LanguageAwareVerifierV2_3:
    """Routes findings to language-specific AST/scanner verification engines (v2.3)."""

    def __init__(self, workspace_root: Path) -> None:
        self.workspace_root = workspace_root.resolve()
        self.python_engine = PythonVerificationEngineV2_3()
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
    ) -> VerifiedFindingV2_3:
        target = self._resolve_file(finding.file_path, default_file=default_file)
        if target is None:
            return VerifiedFindingV2_3(
                finding=finding,
                source_agent=source_agent,
                language="unknown",
                status="rejected",
                resolved_line=0,
                reasons=[f"Reported file does not exist within workspace: '{finding.file_path}'"],
                evidence_checks={"file_exists": False},
            )

        ext = target.suffix.lower()
        norm_cat = normalize_category_v2_3(finding.category)
        if ext == ".py":
            return self.python_engine.verify(finding, norm_cat, target, source_agent, scanner_findings)
        if ext in {".js", ".mjs", ".cjs"}:
            v22 = self.js_engine.verify(finding, norm_cat, target, source_agent, scanner_findings)
            return VerifiedFindingV2_3(**v22.model_dump())

        return VerifiedFindingV2_3(
            finding=finding,
            source_agent=source_agent,
            language=ext.lstrip(".") or "unknown",
            status="unsupported",
            resolved_line=finding.line,
            reasons=[f"Unsupported source language '{ext}' for verification."],
            evidence_checks={"file_exists": True, "supported_language": False},
        )
