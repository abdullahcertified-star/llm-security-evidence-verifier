"""Two-agent coordination engine: delegation, disagreement detection, aggregation, and audit logging."""

from __future__ import annotations

import json
import time
from collections.abc import Awaitable, Callable
from typing import Any

from mcp_server.server import structured_security_analysis
from .audit import AuditLogger
from .router import route_task
from .schema import (
    AgentFinding,
    AgentResponse,
    ComparisonSummary,
    CoordinatedResult,
    RoutingCategory,
    TaskRequest,
)

Agent1Fn = Callable[[TaskRequest], AgentResponse]
Agent2Fn = Callable[[TaskRequest], Awaitable[str]]


async def default_agent_2_caller(task: TaskRequest) -> str:
    """Invoke a local Ollama model via the structured MCP server tool."""
    return await structured_security_analysis(
        task_id=task.task_id,
        task_type=task.task_type,
        code=task.code or task.scanner_finding or "No code provided",
        language=task.language,
        finding=task.scanner_finding,
        patched_code=task.patched_code,
        model=task.local_model,
    )


def compare_agent_responses(
    r1: AgentResponse,
    r2: AgentResponse,
) -> ComparisonSummary:
    """Compare findings, severities, and confidence between Agent 1 and Agent 2."""
    cats_1 = {f.category.lower() for f in r1.findings}
    cats_2 = {f.category.lower() for f in r2.findings}

    agreed = sorted(cats_1 & cats_2)
    only_1 = sorted(cats_1 - cats_2)
    only_2 = sorted(cats_2 - cats_1)

    disagreements: list[str] = []
    if only_1:
        disagreements.append(f"Agent 1 reported categories not found by Agent 2: {only_1}")
    if only_2:
        disagreements.append(f"Agent 2 reported categories not found by Agent 1: {only_2}")
    if r1.severity != r2.severity and r1.severity != "unknown" and r2.severity != "unknown":
        disagreements.append(f"Severity mismatch: Agent 1={r1.severity} vs Agent 2={r2.severity}")

    delta = round(abs(r1.confidence - r2.confidence), 3)
    if abs(r1.confidence - r2.confidence) < 1e-6:
        higher = "tie"
    elif r1.confidence > r2.confidence:
        higher = r1.agent_id
    else:
        higher = r2.agent_id

    return ComparisonSummary(
        agreed_categories=agreed,
        agent_1_only_categories=only_1,
        agent_2_only_categories=only_2,
        disagreements=disagreements,
        confidence_delta=delta,
        higher_confidence_agent=higher,
    )


def _merge_findings(*responses: AgentResponse | None) -> list[AgentFinding]:
    merged: dict[tuple[str, int], AgentFinding] = {}
    for resp in responses:
        if not resp or resp.execution_status != "success":
            continue
        for f in resp.findings:
            key = (f.category.lower(), f.line)
            if key not in merged:
                merged[key] = f
    return list(merged.values())


class TwoAgentCoordinator:
    """Coordinates Antigravity (Agent 1) and Local Qwen (Agent 2) with full auditability."""

    def __init__(
        self,
        audit_logger: AuditLogger | None = None,
        agent_2_caller: Agent2Fn | None = None,
    ) -> None:
        self.audit = audit_logger or AuditLogger()
        self.agent_2_caller = agent_2_caller or default_agent_2_caller

    async def execute(
        self,
        task: TaskRequest,
        agent_1_response: AgentResponse | None = None,
        agent_1_fn: Agent1Fn | None = None,
        clarify_on_disagreement: bool = True,
    ) -> CoordinatedResult:
        start = time.perf_counter()
        decision = route_task(task)
        self.audit.log("routing_decision", task.task_id, decision.model_dump())

        if decision.category == RoutingCategory.E_REJECTED_UNAUTHORIZED:
            self.audit.log("task_rejected", task.task_id, {"reason": decision.reason})
            return CoordinatedResult(
                task_id=task.task_id,
                routing=decision,
                human_approval_required=True,
                execution_time_sec=round(time.perf_counter() - start, 3),
                status="rejected",
                notes=[decision.reason],
            )

        r1: AgentResponse | None = agent_1_response
        if decision.invoke_agent_1 and r1 is None and agent_1_fn is not None:
            r1 = agent_1_fn(task)
            self.audit.log("agent_1_result", task.task_id, {"status": r1.execution_status, "findings": len(r1.findings)})

        r2: AgentResponse | None = None
        notes: list[str] = []
        if decision.invoke_agent_2:
            r2 = await self._call_agent_2(task)
            self.audit.log(
                "agent_2_result",
                task.task_id,
                {"status": r2.execution_status, "findings": len(r2.findings), "confidence": r2.confidence},
            )
            if r2.execution_status != "success":
                notes.append(f"Agent 2 status={r2.execution_status}: {'; '.join(r2.limitations)}")

        comparison: ComparisonSummary | None = None
        if r1 is not None and r2 is not None and r2.execution_status == "success":
            comparison = compare_agent_responses(r1, r2)
            if comparison.disagreements and clarify_on_disagreement:
                self.audit.log(
                    "disagreement_detected",
                    task.task_id,
                    {"disagreements": comparison.disagreements},
                )
                clarify_task = task.model_copy(
                    update={
                        "scanner_finding": (
                            f"{task.scanner_finding}\nSecond-pass clarification requested due to disagreement: "
                            + "; ".join(comparison.disagreements)
                        ).strip()
                    }
                )
                r2_second = await self._call_agent_2(clarify_task)
                if r2_second.execution_status == "success":
                    r2 = r2_second
                    comparison = compare_agent_responses(r1, r2)
                    comparison.clarification_requested = True
                    self.audit.log("clarification_completed", task.task_id, {"findings": len(r2.findings)})

        r3: AgentResponse | None = None
        if decision.invoke_agent_2 and task.secondary_local_model.strip():
            sec_task = task.model_copy(update={"local_model": task.secondary_local_model.strip()})
            r3 = await self._call_agent_2(sec_task)
            self.audit.log(
                "agent_3_result",
                task.task_id,
                {"model": sec_task.local_model, "status": r3.execution_status, "findings": len(r3.findings)},
            )
            if r3.execution_status != "success":
                notes.append(f"Agent 3 status={r3.execution_status}: {'; '.join(r3.limitations)}")

        combined = _merge_findings(r1, r2, r3)
        overall_status = "success"
        if decision.invoke_agent_2 and r2 is not None and r2.execution_status != "success":
            overall_status = "partial" if r1 is not None else r2.execution_status

        elapsed = round(time.perf_counter() - start, 3)
        result = CoordinatedResult(
            task_id=task.task_id,
            routing=decision,
            agent_1_response=r1,
            agent_2_response=r2,
            agent_3_response=r3,
            comparison=comparison,
            combined_findings=combined,
            human_approval_required=decision.require_human_approval,
            execution_time_sec=elapsed,
            status=overall_status,  # type: ignore[arg-type]
            notes=notes,
        )
        self.audit.log(
            "coordination_complete",
            task.task_id,
            {
                "status": result.status,
                "combined_findings": len(combined),
                "elapsed_sec": elapsed,
            },
        )
        return result

    async def _call_agent_2(self, task: TaskRequest) -> AgentResponse:
        try:
            raw = await self.agent_2_caller(task)
            data: Any = json.loads(raw) if isinstance(raw, str) else raw
            return AgentResponse.model_validate(data)
        except Exception as exc:
            self.audit.log("agent_2_error", task.task_id, {"error": str(exc)})
            return AgentResponse(
                agent_id="local-qwen:unknown",
                task_id=task.task_id,
                task_type=task.task_type,
                confidence=0.0,
                limitations=[f"Coordinator rejected invalid/unreachable Agent 2 output: {exc}"],
                execution_status="failed",
            )
