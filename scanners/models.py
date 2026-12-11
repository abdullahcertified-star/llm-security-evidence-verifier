"""Normalized data models for security scanner findings."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class Finding:
    """A single evidence-backed finding from a real security scanner."""

    scanner: str
    rule_id: str
    severity: str
    file_path: str
    line: int
    message: str
    cwe: str = ""
    code_snippet: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ScanReport:
    """Aggregated output of running one or more security scanners."""

    target: str
    findings: list[Finding] = field(default_factory=list)
    scanners_executed: list[str] = field(default_factory=list)
    scanners_unavailable: dict[str, str] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "target": self.target,
            "total_findings": len(self.findings),
            "scanners_executed": self.scanners_executed,
            "scanners_unavailable": self.scanners_unavailable,
            "errors": self.errors,
            "findings": [f.to_dict() for f in self.findings],
        }
