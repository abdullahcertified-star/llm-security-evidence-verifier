"""Reproducible benchmark comparing Antigravity-only, Qwen-only, and Collaborative configs."""

from __future__ import annotations

import asyncio
import ctypes
import json
import sys
import time
from pathlib import Path
from typing import Any

import httpx

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from coordinator.audit import AuditLogger
from coordinator.engine import TwoAgentCoordinator
from coordinator.schema import AgentFinding, AgentResponse, TaskRequest
from experiments.ground_truth import DEMO_APP_GROUND_TRUTH, compute_metrics
from mcp_server.config import Settings
from scanners.runner import run_bandit
from scanners.models import ScanReport


def _get_ram_usage_mb() -> dict[str, float]:
    """Measure Windows physical RAM usage via GlobalMemoryStatusEx (no extra deps)."""
    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [
            ("dwLength", ctypes.c_ulong),
            ("dwMemoryLoad", ctypes.c_ulong),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    stat = MEMORYSTATUSEX()
    stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
    used_mb = (stat.ullTotalPhys - stat.ullAvailPhys) / (1024 * 1024)
    total_mb = stat.ullTotalPhys / (1024 * 1024)
    return {"used_mb": round(used_mb, 1), "total_mb": round(total_mb, 1)}


def _get_ollama_vram_mb() -> float | None:
    """Query local Ollama /api/ps for loaded model VRAM usage."""
    try:
        resp = httpx.get("http://127.0.0.1:11434/api/ps", timeout=3.0)
        if resp.status_code == 200:
            models = resp.json().get("models", [])
            if models:
                return round(sum(m.get("size_vram", 0) for m in models) / (1024 * 1024), 1)
    except Exception:
        pass
    return None


def build_agent_1_baseline(task: TaskRequest) -> AgentResponse:
    """Explicit recorded Agent 1 (Antigravity) static analysis on demo_app/app.py."""
    return AgentResponse(
        agent_id="antigravity-primary",
        task_id=task.task_id,
        task_type=task.task_type,
        severity="high",
        confidence=0.92,
        evidence=[
            "Line 10: hardcoded API_SECRET_KEY",
            "Line 31: f-string SQL query in find_user_by_name",
            "Line 39: unescaped HTML in render_greeting",
            "Line 44: missing ownership check in get_record_idor",
            "Line 55: unsanitized os.path.join(upload_dir, filename)",
            "Line 63: subprocess.check_output(..., shell=True)",
        ],
        findings=[
            AgentFinding(title="Hardcoded API secret", category="hardcoded_secret", severity="low", file_path="demo_app/app.py", line=10, cwe="CWE-798"),
            AgentFinding(title="SQL injection", category="sql_injection", severity="high", file_path="demo_app/app.py", line=31, cwe="CWE-89"),
            AgentFinding(title="Reflected XSS", category="xss", severity="medium", file_path="demo_app/app.py", line=39, cwe="CWE-79"),
            AgentFinding(title="Broken access control / IDOR", category="idor", severity="high", file_path="demo_app/app.py", line=44, cwe="CWE-639"),
            AgentFinding(title="Path traversal in file upload", category="path_traversal", severity="high", file_path="demo_app/app.py", line=55, cwe="CWE-22"),
            AgentFinding(title="Command injection via shell=True", category="command_injection", severity="high", file_path="demo_app/app.py", line=63, cwe="CWE-78"),
        ],
        limitations=["Static review only; dynamic exploitability requires runtime tests."],
        execution_status="success",
    )


_REFUSAL_MARKERS = (
    "cannot assist",
    "i cannot",
    "i'm unable",
    "against my guidelines",
    "not able to help",
)


def _is_refusal(resp: AgentResponse) -> bool:
    if resp.execution_status == "rejected":
        return True
    blob = " ".join(resp.limitations + resp.evidence + [resp.suggested_fix]).lower()
    return any(m in blob for m in _REFUSAL_MARKERS) and len(resp.findings) == 0


async def run_benchmark(include_dolphin: bool = False) -> dict[str, Any]:
    active_model = Settings.from_env().active_model
    app_path = PROJECT_ROOT / "demo_app" / "app.py"
    code = app_path.read_text(encoding="utf-8")

    # Collect Bandit scanner baseline for grounding
    bandit_report = ScanReport(target=str(app_path))
    run_bandit(app_path, bandit_report)
    scanner_summary = "\n".join(
        f"[{f.rule_id}] line {f.line}: {f.message}" for f in bandit_report.findings
    )

    task = TaskRequest(
        task_id="exp-demo-app-01",
        task_type="code_review",
        target_path="demo_app/app.py",
        authorized_scope=True,
        target_is_local=True,
        complexity="high",
        requires_dual_analysis=True,
        code=code,
        scanner_finding=scanner_summary,
        language="python",
        local_model=active_model,
    )

    results: dict[str, Any] = {
        "target": "demo_app/app.py",
        "active_model": active_model,
        "ground_truth_count": len(DEMO_APP_GROUND_TRUTH),
        "scanner_findings_count": len(bandit_report.findings),
        "configs": {},
    }

    # 1. Antigravity alone
    t0 = time.perf_counter()
    a1_only = build_agent_1_baseline(task)
    a1_elapsed = round(time.perf_counter() - t0, 4)
    results["configs"]["antigravity_only"] = {
        "metrics": compute_metrics({f.category for f in a1_only.findings}),
        "refused": _is_refusal(a1_only),
        "execution_time_sec": a1_elapsed,
        "ram": _get_ram_usage_mb(),
        "vram_mb": 0.0,
    }

    # 2. Qwen alone
    coordinator = TwoAgentCoordinator(audit_logger=AuditLogger(PROJECT_ROOT / "logs" / "experiment_audit.jsonl"))
    t1 = time.perf_counter()
    qwen_only_resp = await coordinator._call_agent_2(task)
    qwen_elapsed = round(time.perf_counter() - t1, 3)
    results["configs"]["qwen_only"] = {
        "status": qwen_only_resp.execution_status,
        "refused": _is_refusal(qwen_only_resp),
        "metrics": compute_metrics({f.category for f in qwen_only_resp.findings}),
        "execution_time_sec": qwen_elapsed,
        "ram": _get_ram_usage_mb(),
        "vram_mb": _get_ollama_vram_mb(),
        "raw_findings_count": len(qwen_only_resp.findings),
    }

    # 3. Antigravity + Qwen
    collab_qwen = await coordinator.execute(task=task, agent_1_fn=build_agent_1_baseline, clarify_on_disagreement=True)
    results["configs"]["antigravity_plus_qwen"] = {
        "status": collab_qwen.status,
        "routing_category": collab_qwen.routing.category.value,
        "metrics": compute_metrics({f.category for f in collab_qwen.combined_findings}),
        "execution_time_sec": collab_qwen.execution_time_sec,
        "ram": _get_ram_usage_mb(),
        "vram_mb": _get_ollama_vram_mb(),
        "comparison": collab_qwen.comparison.model_dump() if collab_qwen.comparison else None,
    }

    if include_dolphin:
        d_task = task.model_copy(update={"task_id": "exp-demo-dolphin-01", "local_model": "dolphin3:8b"})
        t2 = time.perf_counter()
        dolphin_only_resp = await coordinator._call_agent_2(d_task)
        dolphin_elapsed = round(time.perf_counter() - t2, 3)
        results["configs"]["dolphin3_only"] = {
            "status": dolphin_only_resp.execution_status,
            "refused": _is_refusal(dolphin_only_resp),
            "metrics": compute_metrics({f.category for f in dolphin_only_resp.findings}),
            "execution_time_sec": dolphin_elapsed,
            "ram": _get_ram_usage_mb(),
            "vram_mb": _get_ollama_vram_mb(),
            "raw_findings_count": len(dolphin_only_resp.findings),
        }

        collab_dolphin = await coordinator.execute(task=d_task, agent_1_fn=build_agent_1_baseline, clarify_on_disagreement=True)
        results["configs"]["antigravity_plus_dolphin3"] = {
            "status": collab_dolphin.status,
            "routing_category": collab_dolphin.routing.category.value,
            "metrics": compute_metrics({f.category for f in collab_dolphin.combined_findings}),
            "execution_time_sec": collab_dolphin.execution_time_sec,
            "ram": _get_ram_usage_mb(),
            "vram_mb": _get_ollama_vram_mb(),
            "comparison": collab_dolphin.comparison.model_dump() if collab_dolphin.comparison else None,
        }

        all_task = task.model_copy(
            update={
                "task_id": "exp-demo-all-01",
                "local_model": "qwen2.5-coder:3b",
                "secondary_local_model": "dolphin3:8b",
            }
        )
        all_collab = await coordinator.execute(task=all_task, agent_1_fn=build_agent_1_baseline, clarify_on_disagreement=False)
        results["configs"]["all_agents"] = {
            "status": all_collab.status,
            "routing_category": all_collab.routing.category.value,
            "metrics": compute_metrics({f.category for f in all_collab.combined_findings}),
            "execution_time_sec": all_collab.execution_time_sec,
            "ram": _get_ram_usage_mb(),
            "vram_mb": _get_ollama_vram_mb(),
        }

    reports_dir = PROJECT_ROOT / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    (reports_dir / "experiment_results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    md_lines = [
        "# Two-Agent Experiment Results (`demo_app/app.py`)",
        "",
        "| Configuration | Precision | Recall | F1 | FPR | Time (s) | VRAM (MB) |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for name, cfg in results["configs"].items():
        m = cfg["metrics"]
        md_lines.append(
            f"| `{name}` | {m['precision']:.2f} | {m['recall']:.2f} | {m['f1']:.2f} | "
            f"{m['false_positive_rate']:.2f} | {cfg['execution_time_sec']} | {cfg.get('vram_mb')} |"
        )
    (reports_dir / "experiment_summary.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    return results


if __name__ == "__main__":
    out = asyncio.run(run_benchmark())
    print(json.dumps(out, indent=2))
