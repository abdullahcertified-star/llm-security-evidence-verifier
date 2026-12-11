"""Unit tests for the EvidenceVerifier mechanism."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from coordinator.schema import AgentFinding
from coordinator.verifier import EvidenceVerifier
from scanners.models import ScanReport
from scanners.runner import run_bandit


class EvidenceVerifierTests(unittest.TestCase):
    def setUp(self) -> None:
        self.verifier = EvidenceVerifier(PROJECT_ROOT)
        self.app_path = PROJECT_ROOT / "demo_app" / "app.py"
        report = ScanReport(target=str(self.app_path))
        run_bandit(self.app_path, report)
        self.bandit_findings = report.findings

    def test_confirmed_real_sqli(self) -> None:
        f = AgentFinding(
            title="SQL Injection",
            category="sql_injection",
            severity="high",
            file_path="demo_app/app.py",
            line=31,
            evidence="cur.execute(query)",
        )
        res = self.verifier.verify_finding(f, "test-agent", scanner_findings=self.bandit_findings)
        self.assertEqual(res.status, "confirmed")
        self.assertTrue(res.evidence_checks["corroborated"])

    def test_rejected_missing_file(self) -> None:
        f = AgentFinding(
            title="SQLi",
            category="sql_injection",
            severity="high",
            file_path="demo_app/does_not_exist.py",
            line=10,
        )
        res = self.verifier.verify_finding(f, "test-agent")
        self.assertEqual(res.status, "rejected")
        self.assertFalse(res.evidence_checks["file_exists"])

    def test_rejected_out_of_bounds_line(self) -> None:
        f = AgentFinding(
            title="XSS",
            category="xss",
            severity="medium",
            file_path="demo_app/app.py",
            line=9999,
        )
        res = self.verifier.verify_finding(f, "test-agent")
        self.assertEqual(res.status, "rejected")
        self.assertFalse(res.evidence_checks["line_valid"])

    def test_rejected_safe_parameterized_guard(self) -> None:
        # Line 47 in demo_app/app.py uses parameterized '?' query
        f = AgentFinding(
            title="False Positive SQLi",
            category="sql_injection",
            severity="high",
            file_path="demo_app/app.py",
            line=47,
            evidence="cur.execute('SELECT id, username, role, owner_id FROM users WHERE id = ?', (record_id,))",
        )
        res = self.verifier.verify_finding(f, "test-agent", scanner_findings=self.bandit_findings)
        self.assertEqual(res.status, "rejected")
        self.assertTrue(res.evidence_checks["guard_hit"])

    def test_inconclusive_valid_line_no_pattern(self) -> None:
        f = AgentFinding(
            title="Unconfirmed Logic Issue",
            category="business_logic_flaw",
            severity="low",
            file_path="demo_app/app.py",
            line=14,
            evidence="def init_db(db_path: str)",
        )
        res = self.verifier.verify_finding(f, "test-agent")
        self.assertEqual(res.status, "inconclusive")


if __name__ == "__main__":
    unittest.main(verbosity=2)
