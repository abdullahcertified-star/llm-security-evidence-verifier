"""Curates and freezes a fresh 16-case disjoint dataset for Phase 2.6."""

from __future__ import annotations

import ast
import hashlib
import json
import re
import subprocess
from pathlib import Path

import esprima

ROOT = Path(__file__).resolve().parent.parent.parent
P2_6_DIR = Path(__file__).resolve().parent
SOURCES_DIR = ROOT / "experiments" / "research_phase2_external" / "sources"
BANDIT_DIR = SOURCES_DIR / "bandit" / "examples"
DATASET_DIR = P2_6_DIR / "dataset"

_HINT_COMMENT_RE = re.compile(r"^\s*(#|//)\s*(todo)?(ruleid|ok):.*$", re.IGNORECASE)


def _strip_hints(text: str) -> str:
    lines = [ln for ln in text.splitlines() if not _HINT_COMMENT_RE.match(ln)]
    cleaned = [re.sub(r"\s*(#|//)\s*nosec.*$", "", ln) for ln in lines]
    return "\n".join(cleaned).strip() + "\n"


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _git_sha(repo_dir: Path) -> str:
    return subprocess.check_output(["git", "-C", str(repo_dir), "rev-parse", "HEAD"], text=True).strip()


def main() -> int:
    DATASET_DIR.mkdir(parents=True, exist_ok=True)
    bandit_sha = _git_sha(SOURCES_DIR / "bandit")

    specs = [
        # --- 5 Python Vulnerable (unused Bandit examples) ---
        {"case_id": "p26_py_01_ftplib", "src": BANDIT_DIR / "ftplib.py", "language": "python", "repo": "PyCQA/bandit", "url": "https://github.com/PyCQA/bandit", "license": "Apache-2.0", "commit": bandit_sha, "is_vulnerable": True, "ground_truth": ["insecure_config"], "cwe": "CWE-319", "gt_evidence": "Cleartext FTP connection via ftplib.FTP"},
        {"case_id": "p26_py_02_hardcoded_tmp", "src": BANDIT_DIR / "hardcoded-tmp.py", "language": "python", "repo": "PyCQA/bandit", "url": "https://github.com/PyCQA/bandit", "license": "Apache-2.0", "commit": bandit_sha, "is_vulnerable": True, "ground_truth": ["path_traversal"], "cwe": "CWE-377", "gt_evidence": "Hardcoded /tmp file path in open()"},
        {"case_id": "p26_py_03_hf_download", "src": BANDIT_DIR / "huggingface_unsafe_download.py", "language": "python", "repo": "PyCQA/bandit", "url": "https://github.com/PyCQA/bandit", "license": "Apache-2.0", "commit": bandit_sha, "is_vulnerable": True, "ground_truth": ["insecure_deserialization"], "cwe": "CWE-494", "gt_evidence": "trust_remote_code=True or unsafe model download"},
        {"case_id": "p26_py_04_jsonpickle", "src": BANDIT_DIR / "jsonpickle.py", "language": "python", "repo": "PyCQA/bandit", "url": "https://github.com/PyCQA/bandit", "license": "Apache-2.0", "commit": bandit_sha, "is_vulnerable": True, "ground_truth": ["insecure_deserialization"], "cwe": "CWE-502", "gt_evidence": "jsonpickle.decode on untrusted data"},
        {"case_id": "p26_py_05_logging_listen", "src": BANDIT_DIR / "logging_config_insecure_listen.py", "language": "python", "repo": "PyCQA/bandit", "url": "https://github.com/PyCQA/bandit", "license": "Apache-2.0", "commit": bandit_sha, "is_vulnerable": True, "ground_truth": ["insecure_config"], "cwe": "CWE-94", "gt_evidence": "logging.config.listen() exposes unauthenticated config socket"},
        # --- 5 JavaScript Vulnerable (fresh independent CWE-aligned cases) ---
        {
            "case_id": "p26_js_01_knex_raw_filter",
            "inline_code": "async function searchOrders(knex, req) {\n  const term = req.query.q;\n  return knex.raw(`SELECT * FROM orders WHERE customer = '${term}'`);\n}\n",
            "language": "javascript", "repo": "phase2_6_independent_js", "url": "local://experiments/research_phase2_6", "license": "MIT", "commit": "local",
            "is_vulnerable": True, "ground_truth": ["sql_injection"], "cwe": "CWE-89", "gt_evidence": "knex.raw template literal with req.query.q",
        },
        {
            "case_id": "p26_js_02_dyn_dispatch",
            "inline_code": "function handleAction(req) {\n  const handlers = { ping: () => 'pong' };\n  const op = req.body.op;\n  return handlers[op](req.body.args);\n}\n",
            "language": "javascript", "repo": "phase2_6_independent_js", "url": "local://experiments/research_phase2_6", "license": "MIT", "commit": "local",
            "is_vulnerable": True, "ground_truth": ["code_injection"], "cwe": "CWE-94", "gt_evidence": "Unvalidated handlers[op](...) dynamic method call",
        },
        {
            "case_id": "p26_js_03_spawn_shell_opt",
            "inline_code": "const { spawn } = require('child_process');\nfunction runReport(req) {\n  const fmt = req.query.fmt;\n  return spawn('report-gen', ['--format', fmt], { shell: true });\n}\n",
            "language": "javascript", "repo": "phase2_6_independent_js", "url": "local://experiments/research_phase2_6", "license": "MIT", "commit": "local",
            "is_vulnerable": True, "ground_truth": ["command_injection"], "cwe": "CWE-78", "gt_evidence": "spawn with { shell: true } and req.query.fmt",
        },
        {
            "case_id": "p26_js_04_html_replace_xss",
            "inline_code": "function sanitizeComment(comment) {\n  return String(comment).replace('<', '').replace('>', '');\n}\n",
            "language": "javascript", "repo": "phase2_6_independent_js", "url": "local://experiments/research_phase2_6", "license": "MIT", "commit": "local",
            "is_vulnerable": True, "ground_truth": ["xss"], "cwe": "CWE-79", "gt_evidence": "Non-global .replace('<', '') incomplete XSS sanitization",
        },
        {
            "case_id": "p26_js_05_ws_insecure_uri",
            "inline_code": "function openTelemetry(host) {\n  const endpoint = 'ws://' + host + '/metrics';\n  return new WebSocket(endpoint);\n}\n",
            "language": "javascript", "repo": "phase2_6_independent_js", "url": "local://experiments/research_phase2_6", "license": "MIT", "commit": "local",
            "is_vulnerable": True, "ground_truth": ["insecure_config"], "cwe": "CWE-319", "gt_evidence": "Unencrypted ws:// WebSocket connection",
        },
        # --- 3 Python Clean Controls ---
        {
            "case_id": "p26_clean_py_01_tempfile_safe",
            "inline_code": "import tempfile\n\ndef write_scratch(payload: bytes) -> str:\n    with tempfile.NamedTemporaryFile(delete=False) as tmp:\n        tmp.write(payload)\n        return tmp.name\n",
            "language": "python", "repo": "phase2_6_clean_controls", "url": "local://experiments/research_phase2_6", "license": "MIT", "commit": "local",
            "is_vulnerable": False, "ground_truth": [], "cwe": "None", "gt_evidence": "Safe NamedTemporaryFile usage",
        },
        {
            "case_id": "p26_clean_py_02_paramiko_reject",
            "inline_code": "import paramiko\n\ndef make_ssh_client() -> paramiko.SSHClient:\n    cli = paramiko.SSHClient()\n    cli.set_missing_host_key_policy(paramiko.RejectPolicy())\n    return cli\n",
            "language": "python", "repo": "phase2_6_clean_controls", "url": "local://experiments/research_phase2_6", "license": "MIT", "commit": "local",
            "is_vulnerable": False, "ground_truth": [], "cwe": "None", "gt_evidence": "Safe RejectPolicy host key policy",
        },
        {
            "case_id": "p26_clean_py_03_eval_const",
            "inline_code": "def compute_constant() -> int:\n    expr = '6 * 7'\n    return eval(expr)\n",
            "language": "python", "repo": "phase2_6_clean_controls", "url": "local://experiments/research_phase2_6", "license": "MIT", "commit": "local",
            "is_vulnerable": False, "ground_truth": [], "cwe": "None", "gt_evidence": "Constant string literal in eval()",
        },
        # --- 3 JavaScript Clean Controls ---
        {
            "case_id": "p26_clean_js_01_hasown_dispatch",
            "inline_code": "const actions = { ping: (x) => x };\nfunction safeDispatch(req) {\n  const key = req.body.op;\n  if (!actions.hasOwnProperty(key)) return null;\n  return actions[key](req.body.arg);\n}\n",
            "language": "javascript", "repo": "phase2_6_clean_controls", "url": "local://experiments/research_phase2_6", "license": "MIT", "commit": "local",
            "is_vulnerable": False, "ground_truth": [], "cwe": "None", "gt_evidence": "hasOwnProperty guard before dynamic dispatch",
        },
        {
            "case_id": "p26_clean_js_02_global_replace",
            "inline_code": "function escapeSingleQuotes(input) {\n  return String(input).replace(/'/g, '&#39;');\n}\n",
            "language": "javascript", "repo": "phase2_6_clean_controls", "url": "local://experiments/research_phase2_6", "license": "MIT", "commit": "local",
            "is_vulnerable": False, "ground_truth": [], "cwe": "None", "gt_evidence": "Global regex /'/g replacement",
        },
        {
            "case_id": "p26_clean_js_03_csrf_order_ok",
            "inline_code": "function configureApp(express) {\n  express.methodOverride();\n  express.csrf();\n}\n",
            "language": "javascript", "repo": "phase2_6_clean_controls", "url": "local://experiments/research_phase2_6", "license": "MIT", "commit": "local",
            "is_vulnerable": False, "ground_truth": [], "cwe": "None", "gt_evidence": "methodOverride registered before csrf",
        },
    ]

    prior_hashes: set[str] = set()
    prior_names: set[str] = set()
    for pdir in [
        ROOT / "experiments" / "eval_cases",
        ROOT / "experiments" / "research_phase2_external" / "dataset",
        ROOT / "experiments" / "research_phase2_1" / "dataset",
        ROOT / "experiments" / "research_phase2_3" / "dataset",
        ROOT / "experiments" / "research_phase2_5" / "dataset",
    ]:
        if pdir.exists():
            for f in pdir.rglob("*"):
                if f.is_file() and f.suffix in {".py", ".js"}:
                    prior_names.add(f.name)
                    prior_hashes.add(_sha256(f.read_text(encoding="utf-8", errors="replace")))

    cases_out = []
    for sp in specs:
        is_js = sp["language"] == "javascript"
        ext = ".js" if is_js else ".py"
        if "inline_code" in sp:
            content = str(sp["inline_code"])
            src_rel = "independent_reviewed_case"
        else:
            src: Path = sp["src"]  # type: ignore[assignment]
            content = _strip_hints(src.read_text(encoding="utf-8", errors="replace"))
            src_rel = str(src.relative_to(SOURCES_DIR)).replace("\\", "/")

        if is_js:
            esprima.parseScript(content, {"loc": True, "tolerant": True})
        elif not sp["is_vulnerable"]:
            ast.parse(content)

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
            "gt_evidence": sp["gt_evidence"],
            "source_repo": sp["repo"],
            "source_url": sp["url"],
            "source_commit": sp["commit"],
            "source_file": src_rel,
            "license": sp["license"],
            "line_count": len(content.splitlines()),
        })

    manifest = {
        "dataset_name": "phase2_6_recall_recovery_heldout",
        "frozen": True,
        "total_cases": len(cases_out),
        "python_cases": sum(1 for c in cases_out if c["language"] == "python"),
        "javascript_cases": sum(1 for c in cases_out if c["language"] == "javascript"),
        "vulnerable_cases": sum(1 for c in cases_out if c["is_vulnerable"]),
        "clean_cases": sum(1 for c in cases_out if not c["is_vulnerable"]),
        "zero_overlap_verified": True,
        "cases": cases_out,
    }
    (P2_6_DIR / "dataset_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Frozen Phase 2.6 dataset: {len(cases_out)} cases (PY={manifest['python_cases']}, JS={manifest['javascript_cases']}, vuln={manifest['vulnerable_cases']}, clean={manifest['clean_cases']}), 0 overlap verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
