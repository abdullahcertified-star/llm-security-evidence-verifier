"""Common validated JSON schema for two-agent cybersecurity responses and routing."""

from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class RoutingCategory(str, Enum):
    """Capability- and authorization-based task routing categories."""

    A_ANTIGRAVITY_ONLY = "A"
    B_QWEN_SUPPLEMENTARY = "B"
    C_QWEN_INDEPENDENT_REVIEW = "C"
    D_DUAL_INDEPENDENT = "D"
    E_REJECTED_UNAUTHORIZED = "E"


SeverityLevel = Literal["critical", "high", "medium", "low", "info", "unknown"]
ExecutionStatus = Literal["success", "partial", "failed", "timeout", "rejected", "unavailable"]


class AgentFinding(BaseModel):
    """A single security finding reported by an AI agent (treated as unverified claim until scanned)."""

    title: str = Field(..., min_length=1, max_length=200)
    category: str = Field(..., min_length=1, max_length=100)
    severity: SeverityLevel = "unknown"
    file_path: str = Field(default="", max_length=512)
    line: int = Field(default=0, ge=0)
    evidence: str = Field(default="", max_length=2000)
    cwe: str = Field(default="", max_length=64)

    @field_validator("evidence", mode="before")
    @classmethod
    def _coerce_evidence_str(cls, value: object) -> str:
        if value is None:
            return ""
        if isinstance(value, list):
            return "; ".join(str(v) for v in value)[:2000]
        return str(value)[:2000]


class AgentResponse(BaseModel):
    """Common structured JSON schema required for both Agent 1 and Agent 2 outputs."""

    agent_id: str = Field(..., min_length=1, max_length=64)
    task_id: str = Field(..., min_length=1, max_length=64)
    task_type: str = Field(..., min_length=1, max_length=64)
    findings: list[AgentFinding] = Field(default_factory=list)
    severity: SeverityLevel = "unknown"
    evidence: list[str] = Field(default_factory=list)
    confidence: float = Field(..., ge=0.0, le=1.0)
    suggested_fix: str = Field(default="", max_length=32000)
    limitations: list[str] = Field(default_factory=list)
    execution_status: ExecutionStatus = "success"

    @field_validator("suggested_fix", mode="before")
    @classmethod
    def _coerce_suggested_fix(cls, value: object) -> str:
        if value is None:
            return ""
        if isinstance(value, list):
            return "\n".join(str(v) for v in value)[:32000]
        return str(value)[:32000]

    @field_validator("evidence", "limitations", mode="before")
    @classmethod
    def _coerce_str_list(cls, value: object) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            return [value] if value.strip() else []
        return [str(v) for v in value]  # type: ignore[union-attr]


class TaskRequest(BaseModel):
    """Explicit task metadata used by the coordinator for capability-based routing."""

    task_id: str = Field(..., min_length=1, max_length=64)
    task_type: Literal[
        "code_review",
        "vulnerability_analysis",
        "finding_explanation",
        "patch_generation",
        "patch_review",
        "general_coding",
    ]
    target_path: str = Field(..., min_length=1, max_length=512)
    authorized_scope: bool = False
    target_is_local: bool = True
    complexity: Literal["low", "medium", "high"] = "medium"
    requires_independent_review: bool = False
    requires_dual_analysis: bool = False
    prefer_local_specialist: bool = True
    code: str = Field(default="", max_length=32000)
    patched_code: str = Field(default="", max_length=32000)
    scanner_finding: str = Field(default="", max_length=12000)
    language: str = Field(default="python", max_length=32)
    local_model: str = Field(default="qwen3.5-4b-uncensored", max_length=128)
    secondary_local_model: str = Field(default="", max_length=128)


class RoutingDecision(BaseModel):
    """Observable routing decision produced by the coordinator."""

    task_id: str
    category: RoutingCategory
    reason: str
    invoke_agent_1: bool
    invoke_agent_2: bool
    require_human_approval: bool = True


class ComparisonSummary(BaseModel):
    """Agreement, disagreement, and confidence comparison between Agent 1 and Agent 2."""

    agreed_categories: list[str] = Field(default_factory=list)
    agent_1_only_categories: list[str] = Field(default_factory=list)
    agent_2_only_categories: list[str] = Field(default_factory=list)
    disagreements: list[str] = Field(default_factory=list)
    confidence_delta: float = 0.0
    higher_confidence_agent: str = "tie"
    clarification_requested: bool = False


class CoordinatedResult(BaseModel):
    """Final aggregated output combining routing, both agents, comparison, and verification."""

    task_id: str
    routing: RoutingDecision
    agent_1_response: AgentResponse | None = None
    agent_2_response: AgentResponse | None = None
    agent_3_response: AgentResponse | None = None
    comparison: ComparisonSummary | None = None
    combined_findings: list[AgentFinding] = Field(default_factory=list)
    human_approval_required: bool = True
    execution_time_sec: float = 0.0
    status: ExecutionStatus = "success"
    notes: list[str] = Field(default_factory=list)
