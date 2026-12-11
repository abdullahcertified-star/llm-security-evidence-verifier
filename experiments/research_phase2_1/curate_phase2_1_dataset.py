"""Curates and freezes a fresh 24-case unseen external dataset for Phase 2.1 (0 overlap with Phase 1 & 2)."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
P2_1_DIR = Path(__file__).resolve().parent
P2_MANIFEST = ROOT / "experiments" / "research_phase2_external" / "dataset_manifest.json"
SOURCES_DIR = ROOT / "experiments" / "research_phase2_external" / "sources"
BANDIT_DIR = SOURCES_DIR / "bandit" / "examples"
SEMGREP_DIR = SOURCES_DIR / "semgrep-rules"
DATASET_DIR = P2_1_DIR / "dataset"

_HINT_COMMENT_RE = re.compile(r"^\s*(#|//)\s*(todo)?(ruleid|ok):.*$", re.IGNORECASE)


def _strip_hints(text: str) -> str:
    lines = [ln for ln in text.splitlines() if not _HINT_COMMENT_RE.match(ln)]
    cleaned = [re.sub(r"\s*(#|//)\s*nosec.*$", "", ln) for ln in lines]
    return "\n".join(cleaned).strip() + "\n"


def _extract_ok_only(src_path: Path, is_js: bool = False) -> str:
    lines = src_path.read_text(encoding="utf-8", errors="replace").splitlines()
    marker_ok = "// ok:" if is_js else "# ok:"
    marker_bad = "// ruleid:" if is_js else "# ruleid:"
    marker_todo = "// todoruleid:" if is_js else "# todoruleid:"
    kept: list[str] = []
    for ln in lines[:12]:
        s = ln.strip()
        if (s.startswith(("const ", "var ", "let ")) and "require" in s) or s.startswith(("import ", "from ")):
            kept.append(ln)
    in_ok = False
    for ln in lines:
        s = ln.strip()
        if marker_ok in s:
            in_ok = True
            continue
        if marker_bad in s or marker_todo in s:
            in_ok = False
            continue
        if in_ok:
            if s == "" and kept and kept[-1].strip() == "":
                continue
            kept.append(ln)
            if s == "" and not ln.startswith((" ", "\t")):
                in_ok = False
    return _strip_hints("\n".join(kept))


SPECS: list[dict[str, object]] = [
    # --- 8 PYTHON VULNERABLE (unused Bandit examples) ---
    {"case_id": "p21_py_01_sql_multiline", "src": BANDIT_DIR / "sql_multiline_statements.py", "language": "python", "repo": "PyCQA/bandit", "license": "Apache-2.0", "difficulty": "hard", "is_vulnerable": True, "ground_truth": ["sql_injection"], "cwe": "CWE-89"},
    {"case_id": "p21_py_02_django_sqli_extra", "src": BANDIT_DIR / "django_sql_injection_extra.py", "language": "python", "repo": "PyCQA/bandit", "license": "Apache-2.0", "difficulty": "medium", "is_vulnerable": True, "ground_truth": ["sql_injection"], "cwe": "CWE-89"},
    {"case_id": "p21_py_03_os_popen", "src": BANDIT_DIR / "os-popen.py", "language": "python", "repo": "PyCQA/bandit", "license": "Apache-2.0", "difficulty": "easy", "is_vulnerable": True, "ground_truth": ["command_injection"], "cwe": "CWE-78"},
    {"case_id": "p21_py_04_eval", "src": BANDIT_DIR / "eval.py", "language": "python", "repo": "PyCQA/bandit", "license": "Apache-2.0", "difficulty": "easy", "is_vulnerable": True, "ground_truth": ["code_injection"], "cwe": "CWE-95"},
    {"case_id": "p21_py_05_dill_deser", "src": BANDIT_DIR / "dill.py", "language": "python", "repo": "PyCQA/bandit", "license": "Apache-2.0", "difficulty": "medium", "is_vulnerable": True, "ground_truth": ["insecure_deserialization"], "cwe": "CWE-502"},
    {"case_id": "p21_py_06_random_module", "src": BANDIT_DIR / "random_module.py", "language": "python", "repo": "PyCQA/bandit", "license": "Apache-2.0", "difficulty": "easy", "is_vulnerable": True, "ground_truth": ["cryptographic_weakness"], "cwe": "CWE-338"},
    {"case_id": "p21_py_07_xml_etree", "src": BANDIT_DIR / "xml_etree_elementtree.py", "language": "python", "repo": "PyCQA/bandit", "license": "Apache-2.0", "difficulty": "medium", "is_vulnerable": True, "ground_truth": ["xml_vulnerability"], "cwe": "CWE-611"},
    {"case_id": "p21_py_08_urlopen_ssrf", "src": BANDIT_DIR / "urlopen.py", "language": "python", "repo": "PyCQA/bandit", "license": "Apache-2.0", "difficulty": "medium", "is_vulnerable": True, "ground_truth": ["ssrf"], "cwe": "CWE-918"},
    # --- 8 JAVASCRIPT VULNERABLE (unused semgrep-rules JS) ---
    {"case_id": "p21_js_01_dangerous_spawn_shell", "src": SEMGREP_DIR / "javascript" / "lang" / "security" / "audit" / "dangerous-spawn-shell.js", "language": "javascript", "repo": "semgrep/semgrep-rules", "license": "LGPL-2.1", "difficulty": "medium", "is_vulnerable": True, "ground_truth": ["command_injection"], "cwe": "CWE-78"},
    {"case_id": "p21_js_02_path_traversal_real1", "src": SEMGREP_DIR / "javascript" / "lang" / "security" / "audit" / "path-traversal" / "real-example1.js", "language": "javascript", "repo": "semgrep/semgrep-rules", "license": "LGPL-2.1", "difficulty": "hard", "is_vulnerable": True, "ground_truth": ["path_traversal"], "cwe": "CWE-22"},
    {"case_id": "p21_js_03_prototype_pollution", "src": SEMGREP_DIR / "javascript" / "lang" / "security" / "audit" / "prototype-pollution" / "prototype-pollution-assignment.js", "language": "javascript", "repo": "semgrep/semgrep-rules", "license": "LGPL-2.1", "difficulty": "hard", "is_vulnerable": True, "ground_truth": ["prototype_pollution"], "cwe": "CWE-1321"},
    {"case_id": "p21_js_04_non_literal_regexp", "src": SEMGREP_DIR / "javascript" / "lang" / "security" / "audit" / "detect-non-literal-regexp.js", "language": "javascript", "repo": "semgrep/semgrep-rules", "license": "LGPL-2.1", "difficulty": "medium", "is_vulnerable": True, "ground_truth": ["redos"], "cwe": "CWE-1333"},
    {"case_id": "p21_js_05_insecure_websocket", "src": SEMGREP_DIR / "javascript" / "lang" / "security" / "detect-insecure-websocket.js", "language": "javascript", "repo": "semgrep/semgrep-rules", "license": "LGPL-2.1", "difficulty": "easy", "is_vulnerable": True, "ground_truth": ["insecure_config"], "cwe": "CWE-319"},
    {"case_id": "p21_js_06_pseudorandom_bytes", "src": SEMGREP_DIR / "javascript" / "lang" / "security" / "detect-pseudoRandomBytes.js", "language": "javascript", "repo": "semgrep/semgrep-rules", "license": "LGPL-2.1", "difficulty": "easy", "is_vulnerable": True, "ground_truth": ["cryptographic_weakness"], "cwe": "CWE-338"},
    {"case_id": "p21_js_07_script_tag_xss", "src": SEMGREP_DIR / "javascript" / "lang" / "security" / "audit" / "unknown-value-with-script-tag.js", "language": "javascript", "repo": "semgrep/semgrep-rules", "license": "LGPL-2.1", "difficulty": "hard", "is_vulnerable": True, "ground_truth": ["xss"], "cwe": "CWE-79"},
    {"case_id": "p21_js_08_postgres_sqli", "src": SEMGREP_DIR / "javascript" / "lang" / "security" / "audit" / "sqli" / "node-postgres-sqli.js", "language": "javascript", "repo": "semgrep/semgrep-rules", "license": "LGPL-2.1", "difficulty": "hard", "is_vulnerable": True, "ground_truth": ["sql_injection"], "cwe": "CWE-89"},
    # --- 8 CLEAN NEGATIVE CONTROLS (4 Python + 4 JavaScript) ---
    {"case_id": "p21_clean_py_01_mark_safe_secure", "src": BANDIT_DIR / "mark_safe_secure.py", "language": "python", "repo": "PyCQA/bandit", "license": "Apache-2.0", "difficulty": "hard", "is_vulnerable": False, "ground_truth": [], "cwe": ""},
    {"case_id": "p21_clean_py_02_new_candidates_none", "src": BANDIT_DIR / "new_candidates-none.py", "language": "python", "repo": "PyCQA/bandit", "license": "Apache-2.0", "difficulty": "medium", "is_vulnerable": False, "ground_truth": [], "cwe": ""},
    {"case_id": "p21_clean_py_03_subprocess_ok", "src": SEMGREP_DIR / "python" / "lang" / "security" / "audit" / "dangerous-subprocess-use-audit.py", "extract_ok": True, "language": "python", "repo": "semgrep/semgrep-rules", "license": "LGPL-2.1", "difficulty": "medium", "is_vulnerable": False, "ground_truth": [], "cwe": ""},
    {"case_id": "p21_clean_py_04_hash_ok", "src": SEMGREP_DIR / "python" / "lang" / "security" / "insecure-hash-function.py", "extract_ok": True, "language": "python", "repo": "semgrep/semgrep-rules", "license": "LGPL-2.1", "difficulty": "medium", "is_vulnerable": False, "ground_truth": [], "cwe": ""},
    {"case_id": "p21_clean_js_01_postgres_sqli_ok", "src": SEMGREP_DIR / "javascript" / "lang" / "security" / "audit" / "sqli" / "node-postgres-sqli.js", "extract_ok": True, "language": "javascript", "repo": "semgrep/semgrep-rules", "license": "LGPL-2.1", "difficulty": "hard", "is_vulnerable": False, "ground_truth": [], "cwe": ""},
    {"case_id": "p21_clean_js_02_proto_poll_ok", "src": SEMGREP_DIR / "javascript" / "lang" / "security" / "audit" / "prototype-pollution" / "prototype-pollution-assignment.js", "extract_ok": True, "language": "javascript", "repo": "semgrep/semgrep-rules", "license": "LGPL-2.1", "difficulty": "hard", "is_vulnerable": False, "ground_truth": [], "cwe": ""},
    {"case_id": "p21_clean_js_03_mysql_sqli_ok", "src": SEMGREP_DIR / "javascript" / "lang" / "security" / "audit" / "sqli" / "node-mysql-sqli.js", "extract_ok": True, "language": "javascript", "repo": "semgrep/semgrep-rules", "license": "LGPL-2.1", "difficulty": "medium", "is_vulnerable": False, "ground_truth": [], "cwe": ""},
    {"case_id": "p21_clean_js_04_spawn_shell_ok", "src": SEMGREP_DIR / "javascript" / "lang" / "security" / "audit" / "dangerous-spawn-shell.js", "extract_ok": True, "language": "javascript", "repo": "semgrep/semgrep-rules", "license": "LGPL-2.1", "difficulty": "medium", "is_vulnerable": False, "ground_truth": [], "cwe": ""},
]


def main() -> None:
    p2_used = {c["source_file"] for c in json.loads(P2_MANIFEST.read_text(encoding="utf-8"))["cases"]}
    DATASET_DIR.mkdir(parents=True, exist_ok=True)
    manifest_cases: list[dict[str, object]] = []

    for spec in SPECS:
        src = Path(spec["src"])  # type: ignore[arg-type]
        if not src.exists():
            raise FileNotFoundError(f"Missing source: {src}")
        rel_src = str(src.relative_to(SOURCES_DIR)).replace("\\", "/")
        if not spec.get("extract_ok") and rel_src in p2_used:
            raise RuntimeError(f"Overlap with Phase 2 detected: {rel_src}")

        is_js = spec["language"] == "javascript"
        ext = ".js" if is_js else ".py"
        content = _extract_ok_only(src, is_js=is_js) if spec.get("extract_ok") else _strip_hints(src.read_text(encoding="utf-8", errors="replace"))
        if len(content.splitlines()) < 3:
            raise RuntimeError(f"Case too short (<3 lines): {spec['case_id']} -> {len(content.splitlines())} lines")

        dest = DATASET_DIR / f"{spec['case_id']}{ext}"
        dest.write_text(content, encoding="utf-8")
        manifest_cases.append({
            "case_id": spec["case_id"],
            "file_path": str(dest.relative_to(ROOT)).replace("\\", "/"),
            "language": spec["language"],
            "source_repo": spec["repo"],
            "source_file": rel_src,
            "license": spec["license"],
            "difficulty": spec["difficulty"],
            "line_count": len(content.splitlines()),
            "is_vulnerable": spec["is_vulnerable"],
            "ground_truth": spec["ground_truth"],
            "cwe": spec["cwe"],
        })

    manifest = {
        "dataset_name": "Phase 2.1 Fresh Multi-Language External Benchmark (Frozen)",
        "total_cases": len(manifest_cases),
        "vulnerable_cases": sum(1 for c in manifest_cases if c["is_vulnerable"]),
        "clean_cases": sum(1 for c in manifest_cases if not c["is_vulnerable"]),
        "languages": {
            "python": sum(1 for c in manifest_cases if c["language"] == "python"),
            "javascript": sum(1 for c in manifest_cases if c["language"] == "javascript"),
        },
        "cases": manifest_cases,
    }
    (P2_1_DIR / "dataset_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Frozen {len(manifest_cases)} fresh external cases (avg lines: {round(sum(c['line_count'] for c in manifest_cases)/len(manifest_cases), 1)})")


if __name__ == "__main__":
    main()
