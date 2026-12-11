"""Comprehensive tests for two-agent routing, delegation, failure modes, and audit logging."""

from __future__ import annotations

import asyncio
import json
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from coordinator.audit import AuditLogger
from coordinator.engine import TwoAgentCoordinator, compare_agent_responses
from coordinator.router import route_task
from coordinator.schema import AgentFinding, AgentResponse, RoutingCategory, TaskRequest
from mcp_server.config import Settings
from mcp_server.ollama_client import OllamaClient, OllamaError
from mcp_server.server import check_local_agent_status, mcp, structured_security_analysis
from scanners.runner import scan_target
from workflow.remediate import _extract_python_code


class CoordinatorTests(unittest.TestCase):
    def test_routing_categories_a_to_e(self) -> None:
        # E: Unauthorized / external target
        t_e = TaskRequest(
            task_id="t-e",
            task_type="code_review",
            target_path="https://example.com/api",
            authorized_scope=False,
            target_is_local=False,
        )
        self.assertEqual(route_task(t_e).category, RoutingCategory.E_REJECTED_UNAUTHORIZED)

        # A: Antigravity alone
        t_a = TaskRequest(
            task_id="t-a",
            task_type="general_coding",
            target_path="demo_app/app.py",
            authorized_scope=True,
            target_is_local=True,
            complexity="low",
            prefer_local_specialist=False,
        )
        d_a = route_task(t_a)
        self.assertEqual(d_a.category, RoutingCategory.A_ANTIGRAVITY_ONLY)
        self.assertFalse(d_a.invoke_agent_2)

        # B: Qwen supplementary
        t_b = TaskRequest(
            task_id="t-b",
            task_type="code_review",
            target_path="demo_app/app.py",
            authorized_scope=True,
            target_is_local=True,
            complexity="medium",
        )
        self.assertEqual(route_task(t_b).category, RoutingCategory.B_QWEN_SUPPLEMENTARY)

        # C: Independent Qwen review
        t_c = TaskRequest(
            task_id="t-c",
            task_type="patch_review",
            target_path="demo_app/app.py",
            authorized_scope=True,
            target_is_local=True,
        )
        d_c = route_task(t_c)
        self.assertEqual(d_c.category, RoutingCategory.C_QWEN_INDEPENDENT_REVIEW)
        self.assertTrue(d_c.require_human_approval)

        # D: Dual independent
        t_d = TaskRequest(
            task_id="t-d",
            task_type="vulnerability_analysis",
            target_path="demo_app/app.py",
            authorized_scope=True,
            target_is_local=True,
            complexity="high",
        )
        d_d = route_task(t_d)
        self.assertEqual(d_d.category, RoutingCategory.D_DUAL_INDEPENDENT)
        self.assertTrue(d_d.require_human_approval)

    def test_invalid_model_response_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            audit = AuditLogger(Path(tmp) / "audit.jsonl")

            async def bad_agent_2(_task: TaskRequest) -> str:
                return "{not valid json!!!"

            coord = TwoAgentCoordinator(audit_logger=audit, agent_2_caller=bad_agent_2)
            task = TaskRequest(
                task_id="t-bad-json",
                task_type="code_review",
                target_path="demo_app/app.py",
                authorized_scope=True,
                code="x = 1",
            )
            res = asyncio.run(coord.execute(task))
            self.assertEqual(res.status, "failed")
            self.assertIsNotNone(res.agent_2_response)
            self.assertEqual(res.agent_2_response.execution_status, "failed")
            self.assertTrue((Path(tmp) / "audit.jsonl").exists())

    def test_disagreement_and_clarification(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            audit = AuditLogger(Path(tmp) / "audit.jsonl")
            calls = {"n": 0}

            async def mock_qwen(task: TaskRequest) -> str:
                calls["n"] += 1
                findings = [
                    AgentFinding(title="XSS", category="xss", severity="medium", line=10),
                ]
                if calls["n"] >= 2:
                    findings.append(AgentFinding(title="SQLi", category="sql_injection", severity="high", line=5))
                return AgentResponse(
                    agent_id="local-qwen:test",
                    task_id=task.task_id,
                    task_type=task.task_type,
                    findings=findings,
                    severity="high" if calls["n"] >= 2 else "medium",
                    confidence=0.75,
                    execution_status="success",
                ).model_dump_json()

            a1 = AgentResponse(
                agent_id="antigravity-primary",
                task_id="t-disagree",
                task_type="code_review",
                findings=[AgentFinding(title="SQLi", category="sql_injection", severity="high", line=5)],
                severity="high",
                confidence=0.90,
                execution_status="success",
            )
            task = TaskRequest(
                task_id="t-disagree",
                task_type="code_review",
                target_path="demo_app/app.py",
                authorized_scope=True,
                requires_dual_analysis=True,
                code="cur.execute(f'SELECT {x}')",
            )
            coord = TwoAgentCoordinator(audit_logger=audit, agent_2_caller=mock_qwen)
            res = asyncio.run(coord.execute(task, agent_1_response=a1, clarify_on_disagreement=True))
            self.assertEqual(calls["n"], 2)
            self.assertIsNotNone(res.comparison)
            self.assertTrue(res.comparison.clarification_requested)
            self.assertIn("sql_injection", res.comparison.agreed_categories)
            self.assertTrue(res.human_approval_required)

    def test_three_agent_collaboration(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            audit = AuditLogger(Path(tmp) / "audit.jsonl")

            async def mock_multi_local(task: TaskRequest) -> str:
                cat = "sql_injection" if task.local_model == "qwen2.5-coder:3b" else "idor"
                return AgentResponse(
                    agent_id=f"local-ollama:{task.local_model}",
                    task_id=task.task_id,
                    task_type=task.task_type,
                    findings=[AgentFinding(title=cat, category=cat, severity="high", line=5)],
                    severity="high",
                    confidence=0.8,
                    execution_status="success",
                ).model_dump_json()

            a1 = AgentResponse(
                agent_id="antigravity-primary",
                task_id="t-3agent",
                task_type="code_review",
                findings=[AgentFinding(title="xss", category="xss", severity="medium", line=9)],
                severity="medium",
                confidence=0.9,
                execution_status="success",
            )
            task = TaskRequest(
                task_id="t-3agent",
                task_type="code_review",
                target_path="demo_app/app.py",
                authorized_scope=True,
                requires_dual_analysis=True,
                code="x = 1",
                local_model="qwen2.5-coder:3b",
                secondary_local_model="dolphin3:8b",
            )
            coord = TwoAgentCoordinator(audit_logger=audit, agent_2_caller=mock_multi_local)
            res = asyncio.run(coord.execute(task, agent_1_response=a1, clarify_on_disagreement=False))
            self.assertIsNotNone(res.agent_3_response)
            cats = {f.category for f in res.combined_findings}
            self.assertEqual(cats, {"xss", "sql_injection", "idor"})

    def test_ollama_unavailable_and_timeout(self) -> None:
        import logging

        logger = logging.getLogger("test_ollama")
        bad_settings = Settings(
            ollama_base_url="http://127.0.0.1:19999",
            ollama_model="qwen2.5-coder:3b",
            request_timeout_sec=1.0,
            connect_timeout_sec=0.5,
            max_code_chars=32000,
            max_text_chars=12000,
        )
        client = OllamaClient(bad_settings, logger)
        health = asyncio.run(client.check_health())
        self.assertFalse(health["available"])
        with self.assertRaises(OllamaError):
            asyncio.run(client.chat("sys", "usr"))

    def test_scanner_failure_and_patch_validation(self) -> None:
        with self.assertRaises(FileNotFoundError):
            scan_target(PROJECT_ROOT / "nonexistent_dir_12345")

        with self.assertRaises((ValueError, SyntaxError)):
            _extract_python_code("```python\ndef broken(:\n```")

    def test_live_mcp_and_qwen_delegation(self) -> None:
        tools = asyncio.run(mcp.list_tools())
        names = {t.name for t in tools}
        self.assertIn("structured_security_analysis", names)
        self.assertIn("check_local_agent_status", names)

        health = json.loads(asyncio.run(check_local_agent_status()))
        self.assertTrue(health["available"], f"Ollama unavailable: {health}")
        self.assertTrue(health["model_loaded"], f"Model not loaded: {health}")

        raw = asyncio.run(
            structured_security_analysis(
                task_id="live-mcp-01",
                task_type="code_review",
                code="import sqlite3\ndef q(c, u): return c.execute(f'SELECT * FROM users WHERE name={u}')",
                language="python",
            )
        )
        parsed = AgentResponse.model_validate_json(raw)
        self.assertEqual(parsed.execution_status, "success")
        self.assertEqual(parsed.task_id, "live-mcp-01")


if __name__ == "__main__":
    unittest.main(verbosity=2)
