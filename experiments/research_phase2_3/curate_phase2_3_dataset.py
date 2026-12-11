"""Curates and freezes a fresh 24-case disjoint held-out dataset for Phase 2.3."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
P2_3_DIR = Path(__file__).resolve().parent
SOURCES_DIR = ROOT / "experiments" / "research_phase2_external" / "sources"
BANDIT_DIR = SOURCES_DIR / "bandit" / "examples"
SEMGREP_DIR = SOURCES_DIR / "semgrep-rules"
DATASET_DIR = P2_3_DIR / "dataset"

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


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _git_sha(repo_dir: Path) -> str:
    return subprocess.check_output(["git", "-C", str(repo_dir), "rev-parse", "HEAD"], text=True).strip()


def main() -> int:
    DATASET_DIR.mkdir(parents=True, exist_ok=True)
    bandit_sha = _git_sha(SOURCES_DIR / "bandit")
    semgrep_sha = _git_sha(SOURCES_DIR / "semgrep-rules")

    specs = [
        # --- 8 Python Vulnerable ---
        {"case_id": "p23_py_01_exec", "src": BANDIT_DIR / "exec.py", "language": "python", "repo": "PyCQA/bandit", "url": "https://github.com/PyCQA/bandit", "license": "Apache-2.0", "commit": bandit_sha, "is_vulnerable": True, "ground_truth": ["code_injection"], "cwe": "CWE-95"},
        {"case_id": "p23_py_02_hashlib_insecure", "src": BANDIT_DIR / "hashlib_new_insecure_functions.py", "language": "python", "repo": "PyCQA/bandit", "url": "https://github.com/PyCQA/bandit", "license": "Apache-2.0", "commit": bandit_sha, "is_vulnerable": True, "ground_truth": ["cryptographic_weakness"], "cwe": "CWE-327"},
        {"case_id": "p23_py_03_marshal_deser", "src": BANDIT_DIR / "marshal_deserialize.py", "language": "python", "repo": "PyCQA/bandit", "url": "https://github.com/PyCQA/bandit", "license": "Apache-2.0", "commit": bandit_sha, "is_vulnerable": True, "ground_truth": ["insecure_deserialization"], "cwe": "CWE-502"},
        {"case_id": "p23_py_04_mark_safe_xss", "src": BANDIT_DIR / "mark_safe_insecure.py", "language": "python", "repo": "PyCQA/bandit", "url": "https://github.com/PyCQA/bandit", "license": "Apache-2.0", "commit": bandit_sha, "is_vulnerable": True, "ground_truth": ["xss"], "cwe": "CWE-79"},
        {"case_id": "p23_py_05_binding_all_if", "src": BANDIT_DIR / "binding.py", "language": "python", "repo": "PyCQA/bandit", "url": "https://github.com/PyCQA/bandit", "license": "Apache-2.0", "commit": bandit_sha, "is_vulnerable": True, "ground_truth": ["insecure_config"], "cwe": "CWE-200"},
        {"case_id": "p23_py_06_os_exec", "src": BANDIT_DIR / "os-exec.py", "language": "python", "repo": "PyCQA/bandit", "url": "https://github.com/PyCQA/bandit", "license": "Apache-2.0", "commit": bandit_sha, "is_vulnerable": True, "ground_truth": ["command_injection"], "cwe": "CWE-78"},
        {"case_id": "p23_py_07_dynamic_urllib", "src": SEMGREP_DIR / "python/lang/security/audit/dynamic-urllib-use-detected.py", "language": "python", "repo": "semgrep/semgrep-rules", "url": "https://github.com/semgrep/semgrep-rules", "license": "LGPL-2.1", "commit": semgrep_sha, "is_vulnerable": True, "ground_truth": ["ssrf"], "cwe": "CWE-918"},
        {"case_id": "p23_py_08_system_call", "src": SEMGREP_DIR / "python/lang/security/audit/dangerous-system-call-audit.py", "language": "python", "repo": "semgrep/semgrep-rules", "url": "https://github.com/semgrep/semgrep-rules", "license": "LGPL-2.1", "commit": semgrep_sha, "is_vulnerable": True, "ground_truth": ["command_injection"], "cwe": "CWE-78"},
        # --- 8 JavaScript Vulnerable ---
        {"case_id": "p23_js_01_code_string_concat", "src": SEMGREP_DIR / "javascript/lang/security/audit/code-string-concat.js", "language": "javascript", "repo": "semgrep/semgrep-rules", "url": "https://github.com/semgrep/semgrep-rules", "license": "LGPL-2.1", "commit": semgrep_sha, "is_vulnerable": True, "ground_truth": ["code_injection"], "cwe": "CWE-95"},
        {"case_id": "p23_js_02_detect_redos", "src": SEMGREP_DIR / "javascript/lang/security/audit/detect-redos.js", "language": "javascript", "repo": "semgrep/semgrep-rules", "url": "https://github.com/semgrep/semgrep-rules", "license": "LGPL-2.1", "commit": semgrep_sha, "is_vulnerable": True, "ground_truth": ["redos"], "cwe": "CWE-1333"},
        {"case_id": "p23_js_03_path_traversal_real2", "src": SEMGREP_DIR / "javascript/lang/security/audit/path-traversal/real-example2.js", "language": "javascript", "repo": "semgrep/semgrep-rules", "url": "https://github.com/semgrep/semgrep-rules", "license": "LGPL-2.1", "commit": semgrep_sha, "is_vulnerable": True, "ground_truth": ["path_traversal"], "cwe": "CWE-22"},
        {"case_id": "p23_js_04_proto_poll_loop", "src": SEMGREP_DIR / "javascript/lang/security/audit/prototype-pollution/prototype-pollution-loop.js", "language": "javascript", "repo": "semgrep/semgrep-rules", "url": "https://github.com/semgrep/semgrep-rules", "license": "LGPL-2.1", "commit": semgrep_sha, "is_vulnerable": True, "ground_truth": ["prototype_pollution"], "cwe": "CWE-1321"},
        {"case_id": "p23_js_05_knex_sqli", "src": SEMGREP_DIR / "javascript/lang/security/audit/sqli/node-knex-sqli.js", "language": "javascript", "repo": "semgrep/semgrep-rules", "url": "https://github.com/semgrep/semgrep-rules", "license": "LGPL-2.1", "commit": semgrep_sha, "is_vulnerable": True, "ground_truth": ["sql_injection"], "cwe": "CWE-89"},
        {"case_id": "p23_js_06_mssql_sqli", "src": SEMGREP_DIR / "javascript/lang/security/audit/sqli/node-mssql-sqli.js", "language": "javascript", "repo": "semgrep/semgrep-rules", "url": "https://github.com/semgrep/semgrep-rules", "license": "LGPL-2.1", "commit": semgrep_sha, "is_vulnerable": True, "ground_truth": ["sql_injection"], "cwe": "CWE-89"},
        {"case_id": "p23_js_07_spawn_git_clone", "src": SEMGREP_DIR / "javascript/lang/security/spawn-git-clone.js", "language": "javascript", "repo": "semgrep/semgrep-rules", "url": "https://github.com/semgrep/semgrep-rules", "license": "LGPL-2.1", "commit": semgrep_sha, "is_vulnerable": True, "ground_truth": ["command_injection"], "cwe": "CWE-78"},
        {"case_id": "p23_js_08_insecure_obj_assign", "src": SEMGREP_DIR / "javascript/lang/security/insecure-object-assign.js", "language": "javascript", "repo": "semgrep/semgrep-rules", "url": "https://github.com/semgrep/semgrep-rules", "license": "LGPL-2.1", "commit": semgrep_sha, "is_vulnerable": True, "ground_truth": ["prototype_pollution"], "cwe": "CWE-1321"},
        # --- 4 Python Clean Negative Controls ---
        {"case_id": "p23_clean_py_01_okay", "src": BANDIT_DIR / "okay.py", "language": "python", "repo": "PyCQA/bandit", "url": "https://github.com/PyCQA/bandit", "license": "Apache-2.0", "commit": bandit_sha, "is_vulnerable": False, "ground_truth": [], "cwe": "None", "ok_only": False},
        {"case_id": "p23_clean_py_02_eval_ok", "src": SEMGREP_DIR / "python/lang/security/audit/eval-detected.py", "language": "python", "repo": "semgrep/semgrep-rules", "url": "https://github.com/semgrep/semgrep-rules", "license": "LGPL-2.1", "commit": semgrep_sha, "is_vulnerable": False, "ground_truth": [], "cwe": "None", "ok_only": True},
        {"case_id": "p23_clean_py_03_exec_ok", "src": SEMGREP_DIR / "python/lang/security/audit/exec-detected.py", "language": "python", "repo": "semgrep/semgrep-rules", "url": "https://github.com/semgrep/semgrep-rules", "license": "LGPL-2.1", "commit": semgrep_sha, "is_vulnerable": False, "ground_truth": [], "cwe": "None", "ok_only": True},
        {"case_id": "p23_clean_py_04_urllib_ok", "src": SEMGREP_DIR / "python/lang/security/audit/dynamic-urllib-use-detected.py", "language": "python", "repo": "semgrep/semgrep-rules", "url": "https://github.com/semgrep/semgrep-rules", "license": "LGPL-2.1", "commit": semgrep_sha, "is_vulnerable": False, "ground_truth": [], "cwe": "None", "ok_only": True},
        # --- 4 JavaScript Clean Negative Controls ---
        {"case_id": "p23_clean_js_01_knex_ok", "src": SEMGREP_DIR / "javascript/lang/security/audit/sqli/node-knex-sqli.js", "language": "javascript", "repo": "semgrep/semgrep-rules", "url": "https://github.com/semgrep/semgrep-rules", "license": "LGPL-2.1", "commit": semgrep_sha, "is_vulnerable": False, "ground_truth": [], "cwe": "None", "ok_only": True},
        {"case_id": "p23_clean_js_02_mssql_ok", "src": SEMGREP_DIR / "javascript/lang/security/audit/sqli/node-mssql-sqli.js", "language": "javascript", "repo": "semgrep/semgrep-rules", "url": "https://github.com/semgrep/semgrep-rules", "license": "LGPL-2.1", "commit": semgrep_sha, "is_vulnerable": False, "ground_truth": [], "cwe": "None", "ok_only": True},
        {"case_id": "p23_clean_js_03_spawn_ok", "src": SEMGREP_DIR / "javascript/lang/security/spawn-git-clone.js", "language": "javascript", "repo": "semgrep/semgrep-rules", "url": "https://github.com/semgrep/semgrep-rules", "license": "LGPL-2.1", "commit": semgrep_sha, "is_vulnerable": False, "ground_truth": [], "cwe": "None", "ok_only": True},
        {"case_id": "p23_clean_js_04_redos_ok", "src": SEMGREP_DIR / "javascript/lang/security/audit/detect-redos.js", "language": "javascript", "repo": "semgrep/semgrep-rules", "url": "https://github.com/semgrep/semgrep-rules", "license": "LGPL-2.1", "commit": semgrep_sha, "is_vulnerable": False, "ground_truth": [], "cwe": "None", "ok_only": True},
    ]

    # Collect all prior hashes & source paths for strict zero-overlap verification
    prior_hashes: set[str] = set()
    prior_names: set[str] = set()
    for pdir in [
        ROOT / "experiments" / "eval_cases",
        ROOT / "experiments" / "research_phase2_external" / "dataset",
        ROOT / "experiments" / "research_phase2_1" / "dataset",
    ]:
        if pdir.exists():
            for f in pdir.rglob("*"):
                if f.is_file() and f.suffix in {".py", ".js"}:
                    prior_names.add(f.name)
                    prior_hashes.add(_sha256(f.read_text(encoding="utf-8", errors="replace")))

    cases_out = []
    for sp in specs:
        src: Path = sp["src"]  # type: ignore[assignment]
        is_js = sp["language"] == "javascript"
        ext = ".js" if is_js else ".py"
        if sp.get("ok_only"):
            content = _extract_ok_only(src, is_js=is_js)
        else:
            content = _strip_hints(src.read_text(encoding="utf-8", errors="replace"))

        fhash = _sha256(content)
        out_name = f"{sp['case_id']}{ext}"
        assert out_name not in prior_names, f"Name overlap: {out_name}"
        assert fhash not in prior_hashes, f"Content hash overlap: {out_name}"

        out_path = DATASET_DIR / out_name
        out_path.write_text(content, encoding="utf-8")

        cases_out.append({
            "case_id": sp["case_id"],
            "language": sp["language"],
            "file_path": str(out_path.relative_to(ROOT)).replace("\\", "/"),
            "sha256": fhash,
            "is_vulnerable": sp["is_vulnerable"],
            "ground_truth": sp["ground_truth"],
            "cwe": sp["cwe"],
            "source_repo": sp["repo"],
            "source_url": sp["url"],
            "source_commit": sp["commit"],
            "source_file": str(src.relative_to(SOURCES_DIR)).replace("\\", "/"),
            "license": sp["license"],
            "line_count": len(content.splitlines()),
        })

    manifest = {
        "dataset_name": "phase2_3_fresh_heldout",
        "frozen": True,
        "total_cases": len(cases_out),
        "python_cases": sum(1 for c in cases_out if c["language"] == "python"),
        "javascript_cases": sum(1 for c in cases_out if c["language"] == "javascript"),
        "vulnerable_cases": sum(1 for c in cases_out if c["is_vulnerable"]),
        "clean_cases": sum(1 for c in cases_out if not c["is_vulnerable"]),
        "zero_overlap_verified": True,
        "cases": cases_out,
    }
    (P2_3_DIR / "dataset_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Frozen Phase 2.3 dataset: {len(cases_out)} cases (PY={manifest['python_cases']}, JS={manifest['javascript_cases']}, vuln={manifest['vulnerable_cases']}, clean={manifest['clean_cases']}), 0 overlap verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
