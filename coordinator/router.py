"""Capability- and authorization-based routing for the two-agent cybersecurity system."""

from __future__ import annotations

import re

from .schema import RoutingCategory, RoutingDecision, TaskRequest

_EXTERNAL_TARGET_RE = re.compile(r"^(https?://|ftp://|\d{1,3}(?:\.\d{1,3}){3})", re.IGNORECASE)


def route_task(task: TaskRequest) -> RoutingDecision:
    """Assign a task to routing category A, B, C, D, or E based on explicit metadata."""
    # E: Safety and authorization boundary first
    if not task.authorized_scope or not task.target_is_local or _EXTERNAL_TARGET_RE.match(task.target_path.strip()):
        return RoutingDecision(
            task_id=task.task_id,
            category=RoutingCategory.E_REJECTED_UNAUTHORIZED,
            reason="Rejected: target is outside explicitly authorized local scope.",
            invoke_agent_1=False,
            invoke_agent_2=False,
            require_human_approval=True,
        )

    # A: Primary agent alone
    if task.task_type == "general_coding" or (
        task.complexity == "low"
        and not task.prefer_local_specialist
        and not task.requires_independent_review
        and not task.requires_dual_analysis
    ):
        return RoutingDecision(
            task_id=task.task_id,
            category=RoutingCategory.A_ANTIGRAVITY_ONLY,
            reason="Handled by Antigravity alone (low complexity / general coding, no specialist review required).",
            invoke_agent_1=True,
            invoke_agent_2=False,
            require_human_approval=False,
        )

    # D: Both agents analyze independently
    if task.requires_dual_analysis or (
        task.complexity == "high" and task.task_type in {"code_review", "vulnerability_analysis"}
    ):
        return RoutingDecision(
            task_id=task.task_id,
            category=RoutingCategory.D_DUAL_INDEPENDENT,
            reason="Dual independent analysis by Antigravity and Local Qwen for cross-verification.",
            invoke_agent_1=True,
            invoke_agent_2=True,
            require_human_approval=True,
        )

    # C: Independent Qwen review
    if task.requires_independent_review or task.task_type == "patch_review":
        return RoutingDecision(
            task_id=task.task_id,
            category=RoutingCategory.C_QWEN_INDEPENDENT_REVIEW,
            reason="Independent specialist review delegated to Local Qwen.",
            invoke_agent_1=True,
            invoke_agent_2=True,
            require_human_approval=True,
        )

    # B: Qwen supplementary analysis
    return RoutingDecision(
        task_id=task.task_id,
        category=RoutingCategory.B_QWEN_SUPPLEMENTARY,
        reason="Primary orchestration by Antigravity with supplementary analysis from Local Qwen.",
        invoke_agent_1=True,
        invoke_agent_2=True,
        require_human_approval=True,
    )
