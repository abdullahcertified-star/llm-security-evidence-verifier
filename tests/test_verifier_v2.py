"""Regression tests for LanguageAwareVerifier (Phase 2.1)."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from coordinator.schema import AgentFinding
from coordinator.verifier_v2 import LanguageAwareVerifier
from scanners.models import Finding as ScannerFinding


class VerifierV2RegressionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.verifier = LanguageAwareVerifier(PROJECT_ROOT)

    def test_phase2_missed_javascript_cases_now_confirmed(self) -> None:
        js_cases = [
            ("experiments/research_phase2_external/dataset/ext_js_01_spawn_shell_true.js", "command_injection", 0, "spawn('cmd', args, { shell: true })"),
            ("experiments/research_phase2_external/dataset/ext_js_02_detect_child_process.js", "command_injection", 0, "exec(userInput)"),
            ("experiments/research_phase2_external/dataset/ext_js_04_mustache_escape_xss.js", "xss", 0, "Mustache.escape = function"),
            ("experiments/research_phase2_external/dataset/ext_js_06_hardcoded_hmac_key.js", "hardcoded_secret", 0, "createHmac"),
            ("experiments/research_phase2_external/dataset/ext_js_07_non_literal_fs_path.js", "path_traversal", 0, "readFile"),
            ("experiments/research_phase2_external/dataset/ext_js_08_eval_expression.js", "code_injection", 0, "eval("),
        ]
        for path, cat, line, ev in js_cases:
            f = AgentFinding(title=cat, category=cat, severity="high", file_path=path, line=line, evidence=ev)
            res = self.verifier.verify_finding(f, "js-regression")
            self.assertEqual(res.status, "confirmed", f"Failed JS case {path}: {res.reasons}")
            self.assertEqual(res.language, "javascript")

    def test_bandit_low_severity_does_not_corroborate_clean_python(self) -> None:
        clean_py = "experiments/research_phase2_external/dataset/ext_clean_py_01_subprocess_fixed.py"
        low_bandit = [
            ScannerFinding(scanner="bandit", rule_id="B404", severity="low", file_path=str(PROJECT_ROOT / clean_py), line=1, message="Consider subprocess"),
            ScannerFinding(scanner="bandit", rule_id="B603", severity="low", file_path=str(PROJECT_ROOT / clean_py), line=10, message="subprocess without shell=True"),
        ]
        f = AgentFinding(title="Command Injection", category="command_injection", severity="high", file_path=clean_py, line=10, evidence="subprocess.call")
        res = self.verifier.verify_finding(f, "bandit-fp-test", scanner_findings=low_bandit)
        self.assertEqual(res.status, "rejected", f"Expected rejected due to shell=False & low Bandit ignore, got: {res}")

    def test_safe_patterns_rejected_or_inconclusive(self) -> None:
        safe_cases = [
            ("experiments/research_phase1/dataset/eval/eval_17_clean_sqli_param.py", "sql_injection", 6, "cur.execute"),
            ("experiments/research_phase1/dataset/eval/eval_18_clean_subprocess.py", "command_injection", 6, "shell=False"),
            ("experiments/research_phase1/dataset/eval/eval_19_clean_xss_escape.py", "xss", 5, "html.escape"),
            ("experiments/research_phase2_external/dataset/ext_clean_js_01_spawn_shell_ok.js", "command_injection", 2, "spawn"),
        ]
        for path, cat, line, ev in safe_cases:
            f = AgentFinding(title=cat, category=cat, severity="high", file_path=path, line=line, evidence=ev)
            res = self.verifier.verify_finding(f, "safe-test")
            self.assertNotEqual(res.status, "confirmed", f"False positive on {path}: {res}")

    def test_multiline_and_oob_line_handling(self) -> None:
        # eval_01_sqli_concat has 9 lines; test OOB line=99 with matching AST sink
        f_oob = AgentFinding(
            title="SQLi", category="sql_injection", severity="high",
            file_path="experiments/research_phase1/dataset/eval/eval_01_sqli_concat.py",
            line=99, evidence="cur.execute(sql)",
        )
        res = self.verifier.verify_finding(f_oob, "oob-test")
        self.assertEqual(res.status, "confirmed")
        self.assertGreater(res.resolved_line, 0)

        # OOB line on clean file with no sink -> rejected
        f_oob_clean = AgentFinding(
            title="SQLi", category="sql_injection", severity="high",
            file_path="experiments/research_phase1/dataset/eval/eval_17_clean_sqli_param.py",
            line=99, evidence="cur.execute",
        )
        res_clean = self.verifier.verify_finding(f_oob_clean, "oob-clean")
        self.assertEqual(res_clean.status, "rejected")

    def test_unsupported_category_and_language(self) -> None:
        f_cat = AgentFinding(
            title="Custom", category="quantum_side_channel", severity="low",
            file_path="demo_app/app.py", line=10,
        )
        self.assertEqual(self.verifier.verify_finding(f_cat, "unsup").status, "unsupported")

        f_lang = AgentFinding(
            title="MD", category="xss", severity="low",
            file_path="README.md", line=1,
        )
        self.assertEqual(self.verifier.verify_finding(f_lang, "unsup").status, "unsupported")


if __name__ == "__main__":
    unittest.main(verbosity=2)
