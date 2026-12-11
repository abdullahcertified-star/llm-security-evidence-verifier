"""Phase 2.4 Regression Test Suite for Verifier v2.2."""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from coordinator.schema import AgentFinding
from coordinator.verifier_v2_2 import LanguageAwareVerifierV2_2
from scanners.models import ScanReport
from scanners.runner import run_bandit

P23_DATASET = PROJECT_ROOT / "experiments" / "research_phase2_3" / "dataset"
P21_DATASET = PROJECT_ROOT / "experiments" / "research_phase2_1" / "dataset"
OUT_JSON = Path(__file__).resolve().parent / "regression_test_results.json"


def main() -> int:
    verifier = LanguageAwareVerifierV2_2(PROJECT_ROOT)
    bandit_report = ScanReport(target=str(P23_DATASET))
    run_bandit(P23_DATASET, bandit_report)

    # (test_id, group, dataset_dir, fname, category, line, evidence, expected_confirmed)
    cases = [
        # --- 5 Phase 2.3 Verifier-Induced JS False Negatives ---
        ("p24_js_03_path_trav", "p23_verifier_fn", P23_DATASET, "p23_js_03_path_traversal_real2.js", "path_traversal", 16, "path.join(opts.path,entry.path)", True),
        ("p24_js_05_knex_sqli", "p23_verifier_fn", P23_DATASET, "p23_js_05_knex_sqli.js", "sql_injection", 16, "connection.raw", True),
        ("p24_js_06_mssql_sqli", "p23_verifier_fn", P23_DATASET, "p23_js_06_mssql_sqli.js", "sql_injection", 42, "request.query", True),
        ("p24_js_07_spawn_git", "p23_verifier_fn", P23_DATASET, "p23_js_07_spawn_git_clone.js", "command_injection", 4, "spawn('git'", True),
        ("p24_js_08_obj_assign", "p23_verifier_fn", P23_DATASET, "p23_js_08_insecure_obj_assign.js", "prototype_pollution", 2, "Object.assign", True),

        # --- 7 Phase 2.3 Model-Side False Negatives (tested with GT category) ---
        ("p24_js_04_proto_loop", "p23_model_fn", P23_DATASET, "p23_js_04_proto_poll_loop.js", "prototype_pollution", 0, "obj[", True),
        ("p24_py_02_hashlib", "p23_model_fn", P23_DATASET, "p23_py_02_hashlib_insecure.py", "cryptographic_weakness", 0, "hashlib", True),
        ("p24_py_03_marshal", "p23_model_fn", P23_DATASET, "p23_py_03_marshal_deser.py", "insecure_deserialization", 0, "marshal", True),
        ("p24_py_04_mark_safe", "p23_model_fn", P23_DATASET, "p23_py_04_mark_safe_xss.py", "xss", 0, "mark_safe", True),
        ("p24_py_06_os_exec", "p23_model_fn", P23_DATASET, "p23_py_06_os_exec.py", "command_injection", 0, "exec", True),
        ("p24_py_07_urllib", "p23_model_fn", P23_DATASET, "p23_py_07_dynamic_urllib.py", "ssrf", 0, "urlopen", True),
        ("p24_py_08_system_call", "p23_model_fn", P23_DATASET, "p23_py_08_system_call.py", "command_injection", 0, "system", True),

        # --- Safe-Code Variants Within Vulnerable Files (must NOT be confirmed) ---
        ("p24_safe_knex_const", "safe_variant", P23_DATASET, "p23_js_05_knex_sqli.js", "sql_injection", 26, "SELECT * FROM foobar", False),
        ("p24_safe_mssql_const", "safe_variant", P23_DATASET, "p23_js_06_mssql_sqli.js", "sql_injection", 71, "request.query(query)", False),
        ("p24_safe_spawn_const", "safe_variant", P23_DATASET, "p23_js_07_spawn_git_clone.js", "command_injection", 47, "spawn('git', [ 'clone', gitUrl ])", False),
        ("p24_safe_obj_assign", "safe_variant", P23_DATASET, "p23_js_08_insecure_obj_assign.js", "prototype_pollution", 14, "Object.assign", False),

        # --- Existing Successful Detections (Phase 2.3 & Phase 2.1) ---
        ("p24_succ_py_exec", "prev_success", P23_DATASET, "p23_py_01_exec.py", "code_injection", 0, "exec", True),
        ("p24_succ_py_bind", "prev_success", P23_DATASET, "p23_py_05_binding_all_if.py", "insecure_config", 0, "0.0.0.0", True),
        ("p24_succ_js_code", "prev_success", P23_DATASET, "p23_js_01_code_string_concat.js", "code_injection", 0, "eval", True),
        ("p24_succ_js_redos", "prev_success", P23_DATASET, "p23_js_02_detect_redos.js", "redos", 0, "RegExp", True),
        ("p24_succ_p21_spawn", "prev_success", P21_DATASET, "p21_js_01_dangerous_spawn_shell.js", "command_injection", 6, "spawnSync", True),
        ("p24_succ_p21_path", "prev_success", P21_DATASET, "p21_js_02_path_traversal_real1.js", "path_traversal", 28, "pth.resolve", True),
        ("p24_succ_p21_ws", "prev_success", P21_DATASET, "p21_js_05_insecure_websocket.js", "insecure_config", 3, "WebSocket", True),
        ("p24_succ_p21_pg", "prev_success", P21_DATASET, "p21_js_08_postgres_sqli.js", "sql_injection", 6, "client.query", True),

        # --- 8 Phase 2.3 Clean Negative Controls (must NOT be confirmed) ---
        ("p24_clean_py_01", "clean_control", P23_DATASET, "p23_clean_py_01_okay.py", "insecure_config", 1, "okay", False),
        ("p24_clean_py_02", "clean_control", P23_DATASET, "p23_clean_py_02_eval_ok.py", "code_injection", 1, "eval", False),
        ("p24_clean_py_03", "clean_control", P23_DATASET, "p23_clean_py_03_exec_ok.py", "code_injection", 1, "exec", False),
        ("p24_clean_py_04", "clean_control", P23_DATASET, "p23_clean_py_04_urllib_ok.py", "ssrf", 1, "urlopen", False),
        ("p24_clean_js_01", "clean_control", P23_DATASET, "p23_clean_js_01_knex_ok.js", "sql_injection", 1, "raw", False),
        ("p24_clean_js_02", "clean_control", P23_DATASET, "p23_clean_js_02_mssql_ok.js", "sql_injection", 1, "query", False),
        ("p24_clean_js_03", "clean_control", P23_DATASET, "p23_clean_js_03_spawn_ok.js", "command_injection", 1, "spawn", False),
        ("p24_clean_js_04", "clean_control", P23_DATASET, "p23_clean_js_04_redos_ok.js", "redos", 1, "RegExp", False),
    ]

    results = []
    passed = 0
    for tid, group, ddir, fname, cat, line, ev, expect_confirmed in cases:
        fpath = ddir / fname
        finding = AgentFinding(
            title=tid,
            category=cat,
            severity="high",
            file_path=str(fpath.relative_to(PROJECT_ROOT)),
            line=line,
            evidence=ev,
        )
        res = verifier.verify_finding(finding, "regression_test", default_file=fpath, scanner_findings=bandit_report.findings)
        actual_confirmed = res.status == "confirmed"
        ok = actual_confirmed == expect_confirmed
        if ok:
            passed += 1
        results.append({
            "test_id": tid,
            "group": group,
            "file": fname,
            "category": cat,
            "expected": "confirmed" if expect_confirmed else "not_confirmed",
            "actual_status": res.status,
            "resolved_line": res.resolved_line,
            "reasons": res.reasons,
            "passed": ok,
        })
        print(f"[{'PASS' if ok else 'FAIL'}] {tid:22s} | exp={'confirmed' if expect_confirmed else 'not_conf ':9s} | act={res.status:12s} | {res.reasons[0] if res.reasons else ''}")

    summary = {"total": len(results), "passed": passed, "failed": len(results) - passed, "results": results}
    OUT_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\nPhase 2.4 Regression Summary: {passed}/{len(results)} passed.")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
