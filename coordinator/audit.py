"""Structured JSONL audit logger for two-agent coordination events."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_AUDIT_LOG = Path(__file__).resolve().parent.parent / "logs" / "coordinator_audit.jsonl"


class AuditLogger:
    """Append-only JSONL audit logger for routing, delegation, errors, and approvals."""

    def __init__(self, log_path: Path | None = None) -> None:
        self.log_path = log_path or DEFAULT_AUDIT_LOG
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def log(self, event_type: str, task_id: str, details: dict[str, Any]) -> dict[str, Any]:
        entry = {
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "event_type": event_type,
            "task_id": task_id,
            "details": details,
        }
        with self.log_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return entry
