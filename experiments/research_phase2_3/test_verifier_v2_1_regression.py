"""Phase 2.3 Regression Test Suite for Verifier v2.1."""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from coordinator.schema import AgentFinding
from coordinator.verifier_v2_1 import LanguageAwareVerifierV2_1

P21_DATASET = PROJECT_ROOT / "experiments" / "research_phase2_1" / "dataset"
OUT_JSON = Path(__file__).resolve().parent / "regression_test_results.json"


def main() -> int:
    verifier = LanguageAwareVerifierV2_1(PROJECT_ROOT)

    # (test_id, group, rel_file, category, line, evidence, expected_confirmed: bool)
    cases = [
        # --- 2 Pure Verifier Failures ---
        ("reg_pure_js_01", "pure_verifier_failure", "p21_js_01_dangerous_spawn_shell.js", "command_injection", 6, "spawnSync(name, ['-c', userInput])", True),
        ("reg_pure_js_02", "pure_verifier_failure", "p21_js_02_path_traversal_real1.js", "path_traversal", 28, "pth.resolve(targetPath, maintainEntryPath ? entryName : pth.basename(entryName))", True),
        # --- 2 Mixed Failures ---
        ("reg_mixed_js_05", "mixed_failure", "p21_js_05_insecure_websocket.js", "insecure_config", 3, "new WebSocket(uri)", True),
        ("reg_mixed_js_08", "mixed_failure", "p21_js_08_postgres_sqli.js", "sql_injection", 6, "client.query(query)", True),
        # --- Remaining 8 Phase 2.1 Missed Vulnerable Cases (Model failures when tested with correct category) ---
        ("reg_miss_py_01", "p21_missed_vuln", "p21_py_01_sql_multiline.py", "sql_injection", 0, "execute", True),
        ("reg_miss_py_02", "p21_missed_vuln", "p21_py_02_django_sqli_extra.py", "sql_injection", 0, "extra", True),
        ("reg_miss_py_05", "p21_missed_vuln", "p21_py_05_dill_deser.py", "insecure_deserialization", 0, "dill.loads", True),
        ("reg_miss_py_06", "p21_missed_vuln", "p21_py_06_random_module.py", "cryptographic_weakness", 0, "random.", True),
        ("reg_miss_py_07", "p21_missed_vuln", "p21_py_07_xml_etree.py", "xml_vulnerability", 0, "ElementTree", True),
        ("reg_miss_py_08", "p21_missed_vuln", "p21_py_08_urlopen_ssrf.py", "ssrf", 0, "urlopen", True),
        ("reg_miss_js_04", "p21_missed_vuln", "p21_js_04_non_literal_regexp.js", "redos", 0, "RegExp", True),
        ("reg_miss_js_06", "p21_missed_vuln", "p21_js_06_pseudorandom_bytes.js", "cryptographic_weakness", 0, "pseudoRandomBytes", True),
        # --- Previously Successful Detections ---
        ("reg_prev_py_03", "prev_success", "p21_py_03_os_popen.py", "command_injection", 0, "os.popen", True),
        ("reg_prev_py_04", "prev_success", "p21_py_04_eval.py", "code_injection", 0, "eval", True),
        ("reg_prev_js_03", "prev_success", "p21_js_03_prototype_pollution.js", "prototype_pollution", 0, "obj[key]", True),
        ("reg_prev_js_07", "prev_success", "p21_js_07_script_tag_xss.js", "xss", 0, "<script", True),
        # --- Clean Negative Controls (must NOT be confirmed) ---
        ("reg_clean_py_01", "clean_control", "p21_clean_py_01_mark_safe_secure.py", "xss", 1, "mark_safe", False),
        ("reg_clean_py_02", "clean_control", "p21_clean_py_02_new_candidates_none.py", "sql_injection", 1, "SELECT", False),
        ("reg_clean_py_03", "clean_control", "p21_clean_py_03_subprocess_ok.py", "command_injection", 1, "subprocess", False),
        ("reg_clean_py_04", "clean_control", "p21_clean_py_04_hash_ok.py", "cryptographic_weakness", 1, "sha256", False),
        ("reg_clean_js_01", "clean_control", "p21_clean_js_01_postgres_sqli_ok.js", "sql_injection", 11, "client.query", False),
        ("reg_clean_js_02", "clean_control", "p21_clean_js_02_proto_poll_ok.js", "prototype_pollution", 1, "Object", False),
        ("reg_clean_js_03", "clean_control", "p21_clean_js_03_mysql_sqli_ok.js", "sql_injection", 1, "query", False),
        ("reg_clean_js_04", "clean_control", "p21_clean_js_04_spawn_shell_ok.js", "command_injection", 3, "spawn", False),
    ]

    results = []
    passed = 0
    for tid, group, fname, cat, line, ev, expect_confirmed in cases:
        fpath = P21_DATASET / fname
        finding = AgentFinding(
            title=tid,
            category=cat,
            severity="high",
            file_path=str(fpath.relative_to(PROJECT_ROOT)),
            line=line,
            evidence=ev,
        )
        res = verifier.verify_finding(finding, "regression_test", default_file=fpath)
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
        print(f"[{'PASS' if ok else 'FAIL'}] {tid:18s} | exp={'confirmed' if expect_confirmed else 'not_conf ':9s} | act={res.status:12s} | {res.reasons[0] if res.reasons else ''}")

    summary = {"total": len(results), "passed": passed, "failed": len(results) - passed, "results": results}
    OUT_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\nRegression Summary: {passed}/{len(results)} passed.")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
