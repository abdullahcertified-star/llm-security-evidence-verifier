"""Inspects all 12 Phase 2.3 false-negative cases from frozen raw_results.json."""

import json
from pathlib import Path

raw = json.loads(Path(__file__).resolve().parent.parent / "research_phase2_3" / "raw_results.json".read_text(encoding="utf-8"))
fn_ids = [
    "p23_js_03_path_traversal_real2", "p23_js_04_proto_poll_loop", "p23_js_05_knex_sqli",
    "p23_js_06_mssql_sqli", "p23_js_07_spawn_git_clone", "p23_js_08_insecure_obj_assign",
    "p23_py_02_hashlib_insecure", "p23_py_03_marshal_deser", "p23_py_04_mark_safe_xss",
    "p23_py_06_os_exec", "p23_py_07_dynamic_urllib", "p23_py_08_system_call",
]

for cid in fn_ids:
    print("====================================")
    print("CASE:", cid)
    for cfg in ("A_qwen_only", "B_conventional_collab", "D_evidence_v2_1"):
        t1 = next(c for c in raw["trials"][cfg][0]["cases"] if c["case_id"] == cid)
        t2 = next(c for c in raw["trials"][cfg][1]["cases"] if c["case_id"] == cid)
        t3 = next(c for c in raw["trials"][cfg][2]["cases"] if c["case_id"] == cid)
        print(f"  {cfg}: T1={t1['pred']} T2={t2['pred']} T3={t3['pred']}")
        if cfg == "D_evidence_v2_1":
            for ti, tc in enumerate([t1, t2, t3], 1):
                for dec in tc.get("decisions", []):
                    f = dec["finding"]
                    print(f"    T{ti} [{dec['status']}] cat={f['category']} line={f['line']}->{dec['resolved_line']} | {dec['reasons'][0] if dec['reasons'] else ''}")
