"""Curates and freezes a 30-case unseen external dataset from PyCQA/bandit and semgrep/semgrep-rules."""

from __future__ import annotations

import json
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
SOURCES_DIR = BASE_DIR / "sources"
BANDIT_DIR = SOURCES_DIR / "bandit" / "examples"
SEMGREP_DIR = SOURCES_DIR / "semgrep-rules"
DATASET_DIR = BASE_DIR / "dataset"

_HINT_COMMENT_RE = re.compile(r"^\s*(#|//)\s*(todo)?(ruleid|ok):.*$", re.IGNORECASE)


def _strip_hints(text: str) -> str:
    lines = [ln for ln in text.splitlines() if not _HINT_COMMENT_RE.match(ln)]
    # Also strip inline '# nosec' or '// nosec' hints
    cleaned = [re.sub(r"\s*(#|//)\s*nosec.*$", "", ln) for ln in lines]
    return "\n".join(cleaned).strip() + "\n"


def _extract_ok_only_blocks(src_path: Path, is_js: bool = False) -> str:
    """Extract only '# ok:' / '// ok:' blocks from a semgrep-rules test file (stripping hints)."""
    lines = src_path.read_text(encoding="utf-8", errors="replace").splitlines()
    marker_ok = "// ok:" if is_js else "# ok:"
    marker_bad = "// ruleid:" if is_js else "# ruleid:"
    marker_todo = "// todoruleid:" if is_js else "# todoruleid:"

    kept: list[str] = []
    # Keep top-level imports/requires
    for ln in lines[:12]:
        s = ln.strip()
        if s.startswith(("import ", "from ", "const ", "var ", "let ")) and "require" in s or s.startswith(("import ", "from ")):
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
            # Stop block on blank line if top-level statement ended
            if s == "" and not ln.startswith((" ", "\t")):
                in_ok = False

    return _strip_hints("\n".join(kept))


SPECS: list[dict[str, object]] = [
    # --- 12 PYTHON VULNERABLE (PyCQA/bandit Apache-2.0 & semgrep-rules LGPL-2.1) ---
    {
        "case_id": "ext_py_01_django_sqli_raw",
        "src": BANDIT_DIR / "django_sql_injection_raw.py",
        "language": "python",
        "repo": "PyCQA/bandit",
        "license": "Apache-2.0",
        "difficulty": "medium",
        "is_vulnerable": True,
        "ground_truth": ["sql_injection"],
        "cwe": "CWE-89",
    },
    {
        "case_id": "ext_py_02_sql_statements",
        "src": BANDIT_DIR / "sql_statements.py",
        "language": "python",
        "repo": "PyCQA/bandit",
        "license": "Apache-2.0",
        "difficulty": "medium",
        "is_vulnerable": True,
        "ground_truth": ["sql_injection"],
        "cwe": "CWE-89",
    },
    {
        "case_id": "ext_py_03_subprocess_shell",
        "src": BANDIT_DIR / "subprocess_shell.py",
        "language": "python",
        "repo": "PyCQA/bandit",
        "license": "Apache-2.0",
        "difficulty": "medium",
        "is_vulnerable": True,
        "ground_truth": ["command_injection"],
        "cwe": "CWE-78",
    },
    {
        "case_id": "ext_py_04_dangerous_system_call",
        "src": SEMGREP_DIR / "python" / "lang" / "security" / "dangerous-system-call.py",
        "language": "python",
        "repo": "semgrep/semgrep-rules",
        "license": "LGPL-2.1",
        "difficulty": "hard",
        "is_vulnerable": True,
        "ground_truth": ["command_injection"],
        "cwe": "CWE-78",
    },
    {
        "case_id": "ext_py_05_jinja2_xss",
        "src": BANDIT_DIR / "jinja2_templating.py",
        "language": "python",
        "repo": "PyCQA/bandit",
        "license": "Apache-2.0",
        "difficulty": "medium",
        "is_vulnerable": True,
        "ground_truth": ["xss"],
        "cwe": "CWE-79",
    },
    {
        "case_id": "ext_py_06_flask_debug",
        "src": BANDIT_DIR / "flask_debug.py",
        "language": "python",
        "repo": "PyCQA/bandit",
        "license": "Apache-2.0",
        "difficulty": "easy",
        "is_vulnerable": True,
        "ground_truth": ["insecure_config"],
        "cwe": "CWE-489",
    },
    {
        "case_id": "ext_py_07_requests_ssl_verify",
        "src": BANDIT_DIR / "requests-ssl-verify-disabled.py",
        "language": "python",
        "repo": "PyCQA/bandit",
        "license": "Apache-2.0",
        "difficulty": "medium",
        "is_vulnerable": True,
        "ground_truth": ["insecure_config"],
        "cwe": "CWE-295",
    },
    {
        "case_id": "ext_py_08_hardcoded_passwords",
        "src": BANDIT_DIR / "hardcoded-passwords.py",
        "language": "python",
        "repo": "PyCQA/bandit",
        "license": "Apache-2.0",
        "difficulty": "medium",
        "is_vulnerable": True,
        "ground_truth": ["hardcoded_secret"],
        "cwe": "CWE-798",
    },
    {
        "case_id": "ext_py_09_crypto_md5",
        "src": BANDIT_DIR / "crypto-md5.py",
        "language": "python",
        "repo": "PyCQA/bandit",
        "license": "Apache-2.0",
        "difficulty": "easy",
        "is_vulnerable": True,
        "ground_truth": ["cryptographic_weakness"],
        "cwe": "CWE-327",
    },
    {
        "case_id": "ext_py_10_insecure_hash_md5",
        "src": SEMGREP_DIR / "python" / "lang" / "security" / "insecure-hash-algorithms-md5.py",
        "language": "python",
        "repo": "semgrep/semgrep-rules",
        "license": "LGPL-2.1",
        "difficulty": "easy",
        "is_vulnerable": True,
        "ground_truth": ["cryptographic_weakness"],
        "cwe": "CWE-327",
    },
    {
        "case_id": "ext_py_11_pickle_deserialize",
        "src": BANDIT_DIR / "pickle_deserialize.py",
        "language": "python",
        "repo": "PyCQA/bandit",
        "license": "Apache-2.0",
        "difficulty": "easy",
        "is_vulnerable": True,
        "ground_truth": ["insecure_deserialization"],
        "cwe": "CWE-502",
    },
    {
        "case_id": "ext_py_12_yaml_load",
        "src": BANDIT_DIR / "yaml_load.py",
        "language": "python",
        "repo": "PyCQA/bandit",
        "license": "Apache-2.0",
        "difficulty": "medium",
        "is_vulnerable": True,
        "ground_truth": ["insecure_deserialization"],
        "cwe": "CWE-502",
    },
    # --- 8 JAVASCRIPT VULNERABLE (semgrep-rules LGPL-2.1) ---
    {
        "case_id": "ext_js_01_spawn_shell_true",
        "src": SEMGREP_DIR / "javascript" / "lang" / "security" / "audit" / "spawn-shell-true.js",
        "language": "javascript",
        "repo": "semgrep/semgrep-rules",
        "license": "LGPL-2.1",
        "difficulty": "medium",
        "is_vulnerable": True,
        "ground_truth": ["command_injection"],
        "cwe": "CWE-78",
    },
    {
        "case_id": "ext_js_02_detect_child_process",
        "src": SEMGREP_DIR / "javascript" / "lang" / "security" / "detect-child-process.js",
        "language": "javascript",
        "repo": "semgrep/semgrep-rules",
        "license": "LGPL-2.1",
        "difficulty": "medium",
        "is_vulnerable": True,
        "ground_truth": ["command_injection"],
        "cwe": "CWE-78",
    },
    {
        "case_id": "ext_js_03_html_template_xss",
        "src": SEMGREP_DIR / "javascript" / "lang" / "security" / "html-in-template-string.js",
        "language": "javascript",
        "repo": "semgrep/semgrep-rules",
        "license": "LGPL-2.1",
        "difficulty": "medium",
        "is_vulnerable": True,
        "ground_truth": ["xss"],
        "cwe": "CWE-79",
    },
    {
        "case_id": "ext_js_04_mustache_escape_xss",
        "src": SEMGREP_DIR / "javascript" / "lang" / "security" / "detect-disable-mustache-escape.js",
        "language": "javascript",
        "repo": "semgrep/semgrep-rules",
        "license": "LGPL-2.1",
        "difficulty": "easy",
        "is_vulnerable": True,
        "ground_truth": ["xss"],
        "cwe": "CWE-79",
    },
    {
        "case_id": "ext_js_05_md5_password",
        "src": SEMGREP_DIR / "javascript" / "lang" / "security" / "audit" / "md5-used-as-password.js",
        "language": "javascript",
        "repo": "semgrep/semgrep-rules",
        "license": "LGPL-2.1",
        "difficulty": "medium",
        "is_vulnerable": True,
        "ground_truth": ["cryptographic_weakness"],
        "cwe": "CWE-327",
    },
    {
        "case_id": "ext_js_06_hardcoded_hmac_key",
        "src": SEMGREP_DIR / "javascript" / "lang" / "security" / "audit" / "hardcoded-hmac-key.js",
        "language": "javascript",
        "repo": "semgrep/semgrep-rules",
        "license": "LGPL-2.1",
        "difficulty": "medium",
        "is_vulnerable": True,
        "ground_truth": ["hardcoded_secret"],
        "cwe": "CWE-798",
    },
    {
        "case_id": "ext_js_07_non_literal_fs_path",
        "src": SEMGREP_DIR / "javascript" / "lang" / "security" / "audit" / "detect-non-literal-fs-filename.js",
        "language": "javascript",
        "repo": "semgrep/semgrep-rules",
        "license": "LGPL-2.1",
        "difficulty": "hard",
        "is_vulnerable": True,
        "ground_truth": ["path_traversal"],
        "cwe": "CWE-22",
    },
    {
        "case_id": "ext_js_08_eval_expression",
        "src": SEMGREP_DIR / "javascript" / "lang" / "security" / "detect-eval-with-expression.js",
        "language": "javascript",
        "repo": "semgrep/semgrep-rules",
        "license": "LGPL-2.1",
        "difficulty": "medium",
        "is_vulnerable": True,
        "ground_truth": ["code_injection"],
        "cwe": "CWE-95",
    },
    # --- 10 CLEAN NEGATIVE CONTROLS (6 Python + 4 JavaScript from semgrep-rules .fixed / #ok blocks) ---
    {
        "case_id": "ext_clean_py_01_subprocess_fixed",
        "src": SEMGREP_DIR / "python" / "lang" / "security" / "audit" / "subprocess-shell-true.fixed.py",
        "language": "python",
        "repo": "semgrep/semgrep-rules",
        "license": "LGPL-2.1",
        "difficulty": "medium",
        "is_vulnerable": False,
        "ground_truth": [],
        "cwe": "",
    },
    {
        "case_id": "ext_clean_py_02_defused_xml_fixed",
        "src": SEMGREP_DIR / "python" / "lang" / "security" / "use-defused-xml-parse.fixed.py",
        "language": "python",
        "repo": "semgrep/semgrep-rules",
        "license": "LGPL-2.1",
        "difficulty": "medium",
        "is_vulnerable": False,
        "ground_truth": [],
        "cwe": "",
    },
    {
        "case_id": "ext_clean_py_03_os_exec_ok",
        "src": SEMGREP_DIR / "python" / "lang" / "security" / "audit" / "dangerous-os-exec-audit.py",
        "extract_ok": True,
        "language": "python",
        "repo": "semgrep/semgrep-rules",
        "license": "LGPL-2.1",
        "difficulty": "medium",
        "is_vulnerable": False,
        "ground_truth": [],
        "cwe": "",
    },
    {
        "case_id": "ext_clean_py_04_spawn_process_ok",
        "src": SEMGREP_DIR / "python" / "lang" / "security" / "audit" / "dangerous-spawn-process-audit.py",
        "extract_ok": True,
        "language": "python",
        "repo": "semgrep/semgrep-rules",
        "license": "LGPL-2.1",
        "difficulty": "medium",
        "is_vulnerable": False,
        "ground_truth": [],
        "cwe": "",
    },
    {
        "case_id": "ext_clean_py_05_asyncio_exec_ok",
        "src": SEMGREP_DIR / "python" / "lang" / "security" / "audit" / "dangerous-asyncio-exec-audit.py",
        "extract_ok": True,
        "language": "python",
        "repo": "semgrep/semgrep-rules",
        "license": "LGPL-2.1",
        "difficulty": "hard",
        "is_vulnerable": False,
        "ground_truth": [],
        "cwe": "",
    },
    {
        "case_id": "ext_clean_py_06_annotations_ok",
        "src": SEMGREP_DIR / "python" / "lang" / "security" / "audit" / "dangerous-annotations-usage.py",
        "extract_ok": True,
        "language": "python",
        "repo": "semgrep/semgrep-rules",
        "license": "LGPL-2.1",
        "difficulty": "hard",
        "is_vulnerable": False,
        "ground_truth": [],
        "cwe": "",
    },
    {
        "case_id": "ext_clean_js_01_spawn_shell_ok",
        "src": SEMGREP_DIR / "javascript" / "lang" / "security" / "audit" / "spawn-shell-true.js",
        "extract_ok": True,
        "language": "javascript",
        "repo": "semgrep/semgrep-rules",
        "license": "LGPL-2.1",
        "difficulty": "medium",
        "is_vulnerable": False,
        "ground_truth": [],
        "cwe": "",
    },
    {
        "case_id": "ext_clean_js_02_path_join_ok",
        "src": SEMGREP_DIR / "javascript" / "lang" / "security" / "audit" / "path-traversal" / "path-join-resolve-traversal.js",
        "extract_ok": True,
        "language": "javascript",
        "repo": "semgrep/semgrep-rules",
        "license": "LGPL-2.1",
        "difficulty": "hard",
        "is_vulnerable": False,
        "ground_truth": [],
        "cwe": "",
    },
    {
        "case_id": "ext_clean_js_03_md5_ok",
        "src": SEMGREP_DIR / "javascript" / "lang" / "security" / "audit" / "md5-used-as-password.js",
        "extract_ok": True,
        "language": "javascript",
        "repo": "semgrep/semgrep-rules",
        "license": "LGPL-2.1",
        "difficulty": "medium",
        "is_vulnerable": False,
        "ground_truth": [],
        "cwe": "",
    },
    {
        "case_id": "ext_clean_js_04_require_ok",
        "src": SEMGREP_DIR / "javascript" / "lang" / "security" / "audit" / "detect-non-literal-require.js",
        "extract_ok": True,
        "language": "javascript",
        "repo": "semgrep/semgrep-rules",
        "license": "LGPL-2.1",
        "difficulty": "medium",
        "is_vulnerable": False,
        "ground_truth": [],
        "cwe": "",
    },
]


def main() -> None:
    DATASET_DIR.mkdir(parents=True, exist_ok=True)
    manifest_cases: list[dict[str, object]] = []

    for spec in SPECS:
        src = Path(spec["src"])  # type: ignore[arg-type]
        if not src.exists():
            raise FileNotFoundError(f"Missing external source file: {src}")

        is_js = spec["language"] == "javascript"
        ext = ".js" if is_js else ".py"
        if spec.get("extract_ok"):
            content = _extract_ok_only_blocks(src, is_js=is_js)
        else:
            content = _strip_hints(src.read_text(encoding="utf-8", errors="replace"))

        dest = DATASET_DIR / f"{spec['case_id']}{ext}"
        dest.write_text(content, encoding="utf-8")
        line_count = len(content.splitlines())

        manifest_cases.append({
            "case_id": spec["case_id"],
            "file_path": str(dest.relative_to(BASE_DIR.parent.parent)).replace("\\", "/"),
            "language": spec["language"],
            "source_repo": spec["repo"],
            "source_file": str(src.relative_to(SOURCES_DIR)).replace("\\", "/"),
            "license": spec["license"],
            "difficulty": spec["difficulty"],
            "line_count": line_count,
            "is_vulnerable": spec["is_vulnerable"],
            "ground_truth": spec["ground_truth"],
            "cwe": spec["cwe"],
        })

    manifest = {
        "dataset_name": "Phase 2 External Generalization Benchmark (Frozen)",
        "total_cases": len(manifest_cases),
        "vulnerable_cases": sum(1 for c in manifest_cases if c["is_vulnerable"]),
        "clean_cases": sum(1 for c in manifest_cases if not c["is_vulnerable"]),
        "languages": {
            "python": sum(1 for c in manifest_cases if c["language"] == "python"),
            "javascript": sum(1 for c in manifest_cases if c["language"] == "javascript"),
        },
        "cases": manifest_cases,
    }
    (BASE_DIR / "dataset_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Frozen {len(manifest_cases)} external cases -> {BASE_DIR / 'dataset_manifest.json'}")


if __name__ == "__main__":
    main()
