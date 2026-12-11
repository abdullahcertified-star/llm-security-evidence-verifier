"""Phase 2.6 Comprehensive Regression Suite for Verifier v2.4."""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from coordinator.schema import AgentFinding
from coordinator.verifier_v2_4 import LanguageAwareVerifierV2_4
from scanners.models import ScanReport
from scanners.runner import run_bandit

P25_DATASET = PROJECT_ROOT / "experiments" / "research_phase2_5" / "dataset"
P23_DATASET = PROJECT_ROOT / "experiments" / "research_phase2_3" / "dataset"
P21_DATASET = PROJECT_ROOT / "experiments" / "research_phase2_1" / "dataset"
P25_SCRATCH = PROJECT_ROOT / "experiments" / "research_phase2_5" / "scratch_b307_b102"
OUT_JSON = Path(__file__).resolve().parent / "regression_test_results.json"


def main() -> int:
    verifier = LanguageAwareVerifierV2_4(PROJECT_ROOT)

    bandit_p25 = ScanReport(target=str(P25_DATASET))
    run_bandit(P25_DATASET, bandit_p25)
    bandit_p23 = ScanReport(target=str(P23_DATASET))
    run_bandit(P23_DATASET, bandit_p23)
    bandit_scratch = ScanReport(target=str(P25_SCRATCH))
    run_bandit(P25_SCRATCH, bandit_scratch)

    tests = [
        # --- 6 Phase 2.5 Verifier-Dropped FNs ---
        ("p26_fn_js_01_dyn_method", "p25_verifier_fn", P25_DATASET / "p25_js_01_unsafe_dyn_method.js", bandit_p25.findings, "code_injection", 3, "window[message.name]", True),
        ("p26_fn_js_02_unsafe_fmt", "p25_verifier_fn", P25_DATASET / "p25_js_02_unsafe_fmt.js", bandit_p25.findings, "code_injection", 13, "console.log(logs, ip)", True),
        ("p26_fn_js_03_incomp_sanit", "p25_verifier_fn", P25_DATASET / "p25_js_03_incomplete_sanit.js", bandit_p25.findings, "xss", 11, '.replace("<", "")', True),
        ("p26_fn_js_05_csrf_order", "p25_verifier_fn", P25_DATASET / "p25_js_05_no_csrf_order.js", bandit_p25.findings, "insecure_config", 7, "express.csrf()", True),
        ("p26_fn_py_04_mktemp", "p25_verifier_fn", P25_DATASET / "p25_py_04_mktemp.py", bandit_p25.findings, "path_traversal", 7, "mktemp(foo)", True),
        ("p26_fn_py_05_no_host_key", "p25_verifier_fn", P25_DATASET / "p25_py_05_no_host_key.py", bandit_p25.findings, "insecure_config", 6, "AutoAddPolicy", True),
        # --- 2 Phase 2.5 Model Misses (tested with GT category) ---
        ("p26_fn_py_01_ciphers", "p25_model_fn", P25_DATASET / "p25_py_01_ciphers.py", bandit_p25.findings, "cryptographic_weakness", 0, "Blowfish", True),
        ("p26_fn_js_04_buf_noassert", "p25_model_fn", P25_DATASET / "p25_js_04_buffer_noassert.js", bandit_p25.findings, "insecure_config", 0, "noAssert", False),  # No AST/Bandit sink yet; expect honest False
        # --- Safe Variants of Newly Supported Patterns ---
        ("p26_safe_dyn_hasown", "safe_variant", P25_DATASET / "p25_js_01_unsafe_dyn_method.js", bandit_p25.findings, "code_injection", 22, "api[message.name]", False),
        ("p26_safe_dyn_literal", "safe_variant", P25_DATASET / "p25_js_01_unsafe_dyn_method.js", bandit_p25.findings, "code_injection", 26, 'api["foo"]', False),
        ("p26_safe_dyn_objkeys", "safe_variant", P25_DATASET / "p25_js_01_unsafe_dyn_method.js", bandit_p25.findings, "code_injection", 42, "actions[a]", False),
        ("p26_safe_fmt_const", "safe_variant", P25_DATASET / "p25_js_02_unsafe_fmt.js", bandit_p25.findings, "code_injection", 27, "console.log(logs, ip)", False),
        ("p26_safe_fmt_single", "safe_variant", P25_DATASET / "p25_js_02_unsafe_fmt.js", bandit_p25.findings, "code_injection", 33, "console.log", False),
        ("p26_safe_sanit_nonhtml", "safe_variant", P25_DATASET / "p25_js_03_incomplete_sanit.js", bandit_p25.findings, "xss", 16, 'replace("foo", "bar")', False),
        ("p26_safe_sanit_global", "safe_variant", P25_DATASET / "p25_js_03_incomplete_sanit.js", bandit_p25.findings, "xss", 20, "replace(/'/g", False),
        ("p26_safe_csrf_order", "safe_variant", P25_DATASET / "p25_js_05_no_csrf_order.js", bandit_p25.findings, "insecure_config", 2, "express.methodOverride()", False),
        # --- Prior Phase 2.3/2.4/2.5 Regression Cases ---
        ("p26_prev_p23_path", "p23_p24_reg", P23_DATASET / "p23_js_03_path_traversal_real2.js", bandit_p23.findings, "path_traversal", 16, "path.join", True),
        ("p26_prev_p23_knex", "p23_p24_reg", P23_DATASET / "p23_js_05_knex_sqli.js", bandit_p23.findings, "sql_injection", 16, "connection.raw", True),
        ("p26_prev_p23_mssql", "p23_p24_reg", P23_DATASET / "p23_js_06_mssql_sqli.js", bandit_p23.findings, "sql_injection", 42, "request.query", True),
        ("p26_prev_p23_spawn", "p23_p24_reg", P23_DATASET / "p23_js_07_spawn_git_clone.js", bandit_p23.findings, "command_injection", 4, "spawn('git'", True),
        ("p26_prev_p23_assign", "p23_p24_reg", P23_DATASET / "p23_js_08_insecure_obj_assign.js", bandit_p23.findings, "prototype_pollution", 2, "Object.assign", True),
        ("p26_prev_b307_safe", "p25_b307_b102", P25_SCRATCH / "safe_eval_const.py", bandit_scratch.findings, "code_injection", 2, "eval(blah)", False),
        ("p26_prev_b307_vuln", "p25_b307_b102", P25_SCRATCH / "vuln_eval_dynamic.py", bandit_scratch.findings, "code_injection", 2, "eval(user_input)", True),
        # --- Previously Successful Detections ---
        ("p26_succ_p25_cipherm", "prev_success", P25_DATASET / "p25_py_02_cipher_modes.py", bandit_p25.findings, "cryptographic_weakness", 0, "ARC2", True),
        ("p26_succ_p25_mako", "prev_success", P25_DATASET / "p25_py_03_mako_xss.py", bandit_p25.findings, "xss", 0, "Template", True),
        ("p26_succ_p21_spawn", "prev_success", P21_DATASET / "p21_js_01_dangerous_spawn_shell.js", [], "command_injection", 6, "spawnSync", True),
        ("p26_succ_p21_pg", "prev_success", P21_DATASET / "p21_js_08_postgres_sqli.js", [], "sql_injection", 6, "client.query", True),
        # --- All 6 Phase 2.5 Clean Negative Controls ---
        ("p26_clean_py_01", "clean_control", P25_DATASET / "p25_clean_py_01_literal_eval.py", bandit_p25.findings, "code_injection", 4, "literal_eval", False),
        ("p26_clean_py_02", "clean_control", P25_DATASET / "p25_clean_py_02_secrets_token.py", bandit_p25.findings, "cryptographic_weakness", 5, "secrets", False),
        ("p26_clean_py_03", "clean_control", P25_DATASET / "p25_clean_py_03_defused_xml.py", bandit_p25.findings, "xml_vulnerability", 4, "SafeET", False),
        ("p26_clean_js_01", "clean_control", P25_DATASET / "p25_clean_js_01_wss_client.js", [], "insecure_config", 3, "wss://", False),
        ("p26_clean_js_02", "clean_control", P25_DATASET / "p25_clean_js_02_param_pg.js", [], "sql_injection", 3, "client.query", False),
        ("p26_clean_js_03", "clean_control", P25_DATASET / "p25_clean_js_03_safe_spawn.js", [], "command_injection", 3, "spawn", False),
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
        print(f"[{'PASS' if ok else 'FAIL'}] {tid:25s} | exp={'confirmed' if expect_confirmed else 'not_conf ':9s} | act={res.status:12s} | {res.reasons[0] if res.reasons else ''}")

    OUT_JSON.write_text(json.dumps({"total": len(results), "passed": passed, "failed": len(results) - passed, "results": results}, indent=2), encoding="utf-8")
    print(f"\nPhase 2.6 Regression Summary: {passed}/{len(results)} passed.")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
