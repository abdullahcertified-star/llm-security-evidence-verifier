"""Phase 2.8 Comprehensive Regression Suite for Verifier v2.5."""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from coordinator.schema import AgentFinding
from coordinator.verifier_v2_5 import LanguageAwareVerifierV2_5
from scanners.models import ScanReport
from scanners.runner import run_bandit

P26_DATASET = PROJECT_ROOT / "experiments" / "research_phase2_6" / "dataset"
P25_DATASET = PROJECT_ROOT / "experiments" / "research_phase2_5" / "dataset"
P23_DATASET = PROJECT_ROOT / "experiments" / "research_phase2_3" / "dataset"
OUT_JSON = Path(__file__).resolve().parent / "regression_test_results.json"


def main() -> int:
    verifier = LanguageAwareVerifierV2_5(PROJECT_ROOT)

    scratch = Path(__file__).resolve().parent / "scratch_safe_variants"
    scratch.mkdir(parents=True, exist_ok=True)
    safe_ftp_import_only = scratch / "safe_ftp_import_only.py"
    safe_ftp_import_only.write_text("import ftplib\n# no FTP() call made\n", encoding="utf-8")
    safe_chained_global = scratch / "safe_chained_global_replace.js"
    safe_chained_global.write_text("function clean(s) {\n  return String(s).replace(/</g, '').replace(/>/g, '');\n}\n", encoding="utf-8")
    safe_logging_dict = scratch / "safe_logging_dictconfig.py"
    safe_logging_dict.write_text("import logging.config\nlogging.config.dictConfig({'version': 1})\n", encoding="utf-8")

    bandit_p26 = ScanReport(target=str(P26_DATASET))
    run_bandit(P26_DATASET, bandit_p26)
    bandit_p25 = ScanReport(target=str(P25_DATASET))
    run_bandit(P25_DATASET, bandit_p25)
    bandit_p23 = ScanReport(target=str(P23_DATASET))
    run_bandit(P23_DATASET, bandit_p23)
    bandit_scr = ScanReport(target=str(scratch))
    run_bandit(scratch, bandit_scr)

    tests = [
        # --- 4 Phase 2.7 False Negatives ---
        ("p28_fn_js_04_chained_rep", "p27_fn", P26_DATASET / "p26_js_04_html_replace_xss.js", [], "xss", 2, ".replace('<', '')", True),
        ("p28_fn_py_01_ftplib", "p27_fn", P26_DATASET / "p26_py_01_ftplib.py", bandit_p26.findings, "insecure_config", 6, "FTP('ftp.debian.org')", True),
        ("p28_fn_py_05_log_listen", "p27_fn", P26_DATASET / "p26_py_05_logging_listen.py", bandit_p26.findings, "insecure_config", 3, "logging.config.listen", True),
        ("p28_fn_py_03_hf_model", "p27_model_fn", P26_DATASET / "p26_py_03_hf_download.py", bandit_p26.findings, "insecure_deserialization", 10, "from_pretrained", True),
        # --- Safe Variants of Newly Supported Patterns ---
        ("p28_safe_ftp_tls", "safe_variant", P26_DATASET / "p26_py_01_ftplib.py", bandit_p26.findings, "insecure_config", 15, "FTP_TLS", False),
        ("p28_safe_ftp_import_only", "safe_variant", safe_ftp_import_only, bandit_scr.findings, "insecure_config", 1, "import ftplib", False),
        ("p28_safe_chained_global", "safe_variant", safe_chained_global, [], "xss", 2, "replace(/</g", False),
        ("p28_safe_logging_dict", "safe_variant", safe_logging_dict, bandit_scr.findings, "insecure_config", 2, "dictConfig", False),
        # --- Prior Phase 2.3–2.7 Regression & Success Cases ---
        ("p28_prev_p26_knex", "prev_success", P26_DATASET / "p26_js_01_knex_raw_filter.js", [], "sql_injection", 3, "knex.raw", True),
        ("p28_prev_p26_dyn", "prev_success", P26_DATASET / "p26_js_02_dyn_dispatch.js", [], "code_injection", 4, "handlers[op]", True),
        ("p28_prev_p26_spawn", "prev_success", P26_DATASET / "p26_js_03_spawn_shell_opt.js", [], "command_injection", 4, "shell: true", True),
        ("p28_prev_p26_ws", "prev_success", P26_DATASET / "p26_js_05_ws_insecure_uri.js", [], "insecure_config", 3, "WebSocket", True),
        ("p28_prev_p26_tmp", "prev_success", P26_DATASET / "p26_py_02_hardcoded_tmp.py", bandit_p26.findings, "path_traversal", 0, "/tmp", True),
        ("p28_prev_p26_jpickle", "prev_success", P26_DATASET / "p26_py_04_jsonpickle.py", bandit_p26.findings, "insecure_deserialization", 0, "jsonpickle", True),
        ("p28_prev_p25_mktemp", "prev_reg", P25_DATASET / "p25_py_04_mktemp.py", bandit_p25.findings, "path_traversal", 7, "mktemp", True),
        ("p28_prev_p25_hostkey", "prev_reg", P25_DATASET / "p25_py_05_no_host_key.py", bandit_p25.findings, "insecure_config", 6, "AutoAddPolicy", True),
        ("p28_prev_p23_mssql", "prev_reg", P23_DATASET / "p23_js_06_mssql_sqli.js", [], "sql_injection", 42, "request.query", True),
        # --- All 6 Phase 2.6 Clean Negative Controls ---
        ("p28_clean_py_01", "clean_control", P26_DATASET / "p26_clean_py_01_tempfile_safe.py", bandit_p26.findings, "path_traversal", 4, "NamedTemporaryFile", False),
        ("p28_clean_py_02", "clean_control", P26_DATASET / "p26_clean_py_02_paramiko_reject.py", bandit_p26.findings, "insecure_config", 5, "RejectPolicy", False),
        ("p28_clean_py_03", "clean_control", P26_DATASET / "p26_clean_py_03_eval_const.py", bandit_p26.findings, "code_injection", 3, "eval(expr)", False),
        ("p28_clean_js_01", "clean_control", P26_DATASET / "p26_clean_js_01_hasown_dispatch.js", [], "code_injection", 5, "actions[key]", False),
        ("p28_clean_js_02", "clean_control", P26_DATASET / "p26_clean_js_02_global_replace.js", [], "xss", 2, "replace(/'/g", False),
        ("p28_clean_js_03", "clean_control", P26_DATASET / "p26_clean_js_03_csrf_order_ok.js", [], "insecure_config", 3, "express.csrf()", False),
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
    print(f"\nPhase 2.8 Regression Summary: {passed}/{len(results)} passed.")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
