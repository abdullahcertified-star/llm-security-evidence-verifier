"""Inspects all 8 Phase 2.5 false-negative cases from frozen phase2_5_raw_results.json."""

import json
from pathlib import Path

raw = json.loads(Path(__file__).resolve().parent.parent / "research_phase2_5" / "phase2_5_raw_results.json".read_text(encoding="utf-8"))
fn_ids = [
    "p25_js_01_unsafe_dyn_method", "p25_js_02_unsafe_fmt", "p25_js_03_incomplete_sanit",
    "p25_js_04_buffer_noassert", "p25_js_05_no_csrf_order", "p25_py_01_ciphers",
    "p25_py_04_mktemp", "p25_py_05_no_host_key",
]

for cid in fn_ids:
    print("====================================")
    print("CASE:", cid)
    for ti in range(3):
        rm = next(c for c in raw["raw_model_trials"][ti]["cases"] if c["case_id"] == cid)
        vd = next(c for c in raw["trials"]["V2_3_bandit_guarded"][ti]["cases"] if c["case_id"] == cid)
        print(f"  T{ti+1} raw_cats={rm['b_union_cats']}")
        for dec in vd.get("decisions", []):
            f = dec["finding"]
            print(f"    [{dec['status']}] cat={f['category']} line={f['line']}->{dec['resolved_line']} ev={f['evidence'][:70]!r} | {dec['reasons'][0]}")
