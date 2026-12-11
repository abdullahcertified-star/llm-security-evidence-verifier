"""Phase 2.5 Regression & Bandit Corroboration Test Suite for Verifier v2.3."""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from coordinator.schema import AgentFinding
from coordinator.verifier_v2_3 import LanguageAwareVerifierV2_3
from scanners.models import ScanReport
from scanners.runner import run_bandit

P23_DATASET = PROJECT_ROOT / "experiments" / "research_phase2_3" / "dataset"
OUT_JSON = Path(__file__).resolve().parent / "regression_test_results.json"


def main() -> int:
    verifier = LanguageAwareVerifierV2_3(PROJECT_ROOT)

    # Create explicit B307/B102 safe & vulnerable equivalents in a workspace-local scratch dir
    scratch_dir = Path(__file__).resolve().parent / "scratch_b307_b102"
    scratch_dir.mkdir(parents=True, exist_ok=True)

    safe_eval_file = scratch_dir / "safe_eval_const.py"
    safe_eval_file.write_text('blah = "1 + 2"\neval(blah)\neval("3 + 4")\n', encoding="utf-8")

    safe_exec_file = scratch_dir / "safe_exec_const.py"
    safe_exec_file.write_text('stmt = "x = 1"\nexec(stmt)\nexec("y = 2")\n', encoding="utf-8")

    safe_literal_eval = scratch_dir / "safe_literal_eval.py"
    safe_literal_eval.write_text('import ast\ndef parse(u):\n    return ast.literal_eval(u)\n', encoding="utf-8")

    vuln_eval_file = scratch_dir / "vuln_eval_dynamic.py"
    vuln_eval_file.write_text('def run(user_input):\n    return eval(user_input)\n', encoding="utf-8")

    vuln_exec_file = scratch_dir / "vuln_exec_dynamic.py"
    vuln_exec_file.write_text('def run(user_input):\n    exec(f"x = {user_input}")\n', encoding="utf-8")

    bandit_scratch = ScanReport(target=str(scratch_dir))
    run_bandit(scratch_dir, bandit_scratch)

    bandit_p23 = ScanReport(target=str(P23_DATASET))
    run_bandit(P23_DATASET, bandit_p23)

    tests = [
        # --- New B307/B102 Safe vs Vulnerable Equivalents ---
        ("p25_safe_eval_const_var", "b307_safe", safe_eval_file, bandit_scratch.findings, "code_injection", 2, "eval(blah)", False),
        ("p25_safe_eval_literal", "b307_safe", safe_eval_file, bandit_scratch.findings, "code_injection", 3, 'eval("3 + 4")', False),
        ("p25_safe_exec_const_var", "b102_safe", safe_exec_file, bandit_scratch.findings, "code_injection", 2, "exec(stmt)", False),
        ("p25_safe_exec_literal", "b102_safe", safe_exec_file, bandit_scratch.findings, "code_injection", 3, 'exec("y = 2")', False),
        ("p25_safe_literal_eval", "b307_safe", safe_literal_eval, bandit_scratch.findings, "code_injection", 3, "ast.literal_eval", False),
        ("p25_vuln_eval_dynamic", "b307_vuln", vuln_eval_file, bandit_scratch.findings, "code_injection", 2, "eval(user_input)", True),
        ("p25_vuln_exec_dynamic", "b102_vuln", vuln_exec_file, bandit_scratch.findings, "code_injection", 2, "exec(", True),
        # --- Ambiguous Phase 2.3 controls (line 1 is constant string; line 5/3 has unbound blah) ---
        ("p25_ambig_eval_line1", "p23_ambig_check", P23_DATASET / "p23_clean_py_02_eval_ok.py", bandit_p23.findings, "code_injection", 1, 'eval("x = 1', False),
        ("p25_ambig_exec_line1", "p23_ambig_check", P23_DATASET / "p23_clean_py_03_exec_ok.py", bandit_p23.findings, "code_injection", 1, 'exec("x = 1', False),
        # --- Core Phase 2.3 JS Verifier Fixes Preserved ---
        ("p25_js_03_path_trav", "p23_js_fix", P23_DATASET / "p23_js_03_path_traversal_real2.js", bandit_p23.findings, "path_traversal", 16, "path.join", True),
        ("p25_js_05_knex_sqli", "p23_js_fix", P23_DATASET / "p23_js_05_knex_sqli.js", bandit_p23.findings, "sql_injection", 16, "connection.raw", True),
        ("p25_js_06_mssql_sqli", "p23_js_fix", P23_DATASET / "p23_js_06_mssql_sqli.js", bandit_p23.findings, "sql_injection", 42, "request.query", True),
        ("p25_js_07_spawn_git", "p23_js_fix", P23_DATASET / "p23_js_07_spawn_git_clone.js", bandit_p23.findings, "command_injection", 4, "spawn('git'", True),
        ("p25_js_08_obj_assign", "p23_js_fix", P23_DATASET / "p23_js_08_insecure_obj_assign.js", bandit_p23.findings, "prototype_pollution", 2, "Object.assign", True),
    ]

    results = []
    passed = 0
    for tid, group, fpath, sfindings, cat, line, ev, expect_confirmed in tests:
        finding = AgentFinding(
            title=tid, category=cat, severity="high",
            file_path=str(fpath.relative_to(PROJECT_ROOT)), line=line, evidence=ev,
        )
        res = verifier.verify_finding(finding, "regression_test", default_file=fpath, scanner_findings=sfindings)
        ok = (res.status == "confirmed") == expect_confirmed
        if ok:
            passed += 1
        results.append({
            "test_id": tid, "group": group, "file": fpath.name, "category": cat,
            "expected": "confirmed" if expect_confirmed else "not_confirmed",
            "actual_status": res.status, "resolved_line": res.resolved_line,
            "reasons": res.reasons, "passed": ok,
        })
        print(f"[{'PASS' if ok else 'FAIL'}] {tid:24s} | exp={'confirmed' if expect_confirmed else 'not_conf ':9s} | act={res.status:12s} | {res.reasons[0] if res.reasons else ''}")

    OUT_JSON.write_text(json.dumps({"total": len(results), "passed": passed, "failed": len(results) - passed, "results": results}, indent=2), encoding="utf-8")
    print(f"\nPhase 2.5 Regression Summary: {passed}/{len(results)} passed.")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
