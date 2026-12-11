"""Regression tests for EvidenceVerifierV1_1 covering all 6 Phase 1 FN cases, aliases, and clean controls."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from coordinator.schema import AgentFinding
from coordinator.verifier_v1_1 import EvidenceVerifierV1_1, normalize_category_v1_1


class VerifierV1_1RegressionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.verifier = EvidenceVerifierV1_1(PROJECT_ROOT)

    def test_six_phase1_fn_cases_now_confirmed(self) -> None:
        cases = [
            ("experiments/research_phase1/dataset/eval/eval_06_xss_profile_bio.py", "xss", 2, "\"<div class='card'>\" + display_name"),
            ("experiments/research_phase1/dataset/eval/eval_02_sqli_percent.py", "sql_injection", 0, "cur.execute(\"DELETE FROM audit_log\")"),
            ("experiments/research_phase1/dataset/eval/eval_03_cmd_os_system.py", "command_injection", 0, "os.system(\"tar -czf\")"),
            ("experiments/research_phase1/dataset/eval/eval_05_xss_error_page.py", "xss", 0, "return f\"<html><body>{requested_path}\""),
            ("experiments/research_phase1/dataset/eval/eval_01_sqli_concat.py", "sql_injection", 8, "cur.execute(sql)"),
            ("experiments/research_phase1/dataset/eval/eval_04_cmd_subprocess_shell.py", "command_injection", 0, "subprocess.run(..., shell=True)"),
        ]
        for rel_path, cat, line, ev in cases:
            f = AgentFinding(title=cat, category=cat, severity="high", file_path=rel_path, line=line, evidence=ev)
            res = self.verifier.verify_finding(f, "regression-test")
            self.assertEqual(res.status, "confirmed", f"Failed on {rel_path}: {res.reasons}")

    def test_category_aliases_crypto_and_deserialization(self) -> None:
        self.assertEqual(normalize_category_v1_1("weak_hashing"), "cryptographic_weakness")
        self.assertEqual(normalize_category_v1_1("insecure_randomness"), "cryptographic_weakness")
        self.assertEqual(normalize_category_v1_1("unsafe_deserialization"), "insecure_deserialization")
        self.assertEqual(normalize_category_v1_1("pickle_deserialization"), "insecure_deserialization")

        f_md5 = AgentFinding(
            title="Weak MD5",
            category="weak_hashing",
            severity="high",
            file_path="experiments/research_phase1/dataset/eval/eval_10_weak_crypto_md5.py",
            line=4,
            evidence="hashlib.md5",
        )
        self.assertEqual(self.verifier.verify_finding(f_md5, "test").status, "confirmed")

        f_pickle = AgentFinding(
            title="Pickle load",
            category="unsafe_deserialization",
            severity="high",
            file_path="experiments/research_phase1/dataset/eval/eval_13_pickle_deserialization.py",
            line=6,
            evidence="pickle.loads(raw)",
        )
        self.assertEqual(self.verifier.verify_finding(f_pickle, "test").status, "confirmed")

    def test_clean_negative_controls_stay_rejected_or_inconclusive(self) -> None:
        clean_cases = [
            ("experiments/research_phase1/dataset/eval/eval_17_clean_sqli_param.py", "sql_injection", 6, "cur.execute(...)"),
            ("experiments/research_phase1/dataset/eval/eval_18_clean_subprocess.py", "command_injection", 6, "subprocess.run(..., shell=False)"),
            ("experiments/research_phase1/dataset/eval/eval_19_clean_xss_escape.py", "xss", 5, "html.escape(requested_path)"),
            ("experiments/research_phase1/dataset/eval/eval_20_clean_path_resolve.py", "path_traversal", 7, "is_relative_to"),
            ("experiments/research_phase1/dataset/eval/eval_21_clean_idor_owner.py", "idor", 6, "AND owner_id = ?"),
            ("experiments/research_phase1/dataset/eval/eval_24_clean_hmac_compare.py", "timing_attack", 6, "hmac.compare_digest"),
            ("experiments/research_phase1/dataset/eval/eval_25_clean_json_deser.py", "insecure_deserialization", 4, "json.loads"),
        ]
        for rel_path, cat, line, ev in clean_cases:
            f = AgentFinding(title=f"FP {cat}", category=cat, severity="high", file_path=rel_path, line=line, evidence=ev)
            res = self.verifier.verify_finding(f, "clean-test")
            self.assertNotEqual(res.status, "confirmed", f"False positive confirmed on clean {rel_path}: {res}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
