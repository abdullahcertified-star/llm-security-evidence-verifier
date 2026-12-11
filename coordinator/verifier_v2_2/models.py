"""Data models for language-aware evidence verification v2.2 (Phase 2.4)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from coordinator.schema import AgentFinding

VerificationStatus = Literal["confirmed", "rejected", "inconclusive", "unsupported"]


class VerifiedFindingV2_2(BaseModel):
    """Structured verification output with 4 explicit outcomes and AST/scanner provenance."""

    finding: AgentFinding
    source_agent: str
    language: str
    status: VerificationStatus
    resolved_line: int = 0
    reasons: list[str] = Field(default_factory=list)
    evidence_checks: dict[str, bool] = Field(default_factory=dict)
