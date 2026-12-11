"""Phase 3 Preflight Verification: hashes, overlap, clean-control Bandit check, and git provenance."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from coordinator.verifier_v2_5.python_engine import _INFORMATIONAL_BANDIT_RULES
from scanners.models import ScanReport
from scanners.runner import run_bandit

P2_8_DIR = PROJECT_ROOT / "experiments" / "research_phase2_8"
P3_DIR = Path(__file__).resolve().parent
MANIFEST_PATH = P2_8_DIR / "phase3_dataset_manifest.json"


def _git_last_commit(rel_path: str) -> str:
    return subprocess.check_output(
        ["git", "-C", str(PROJECT_ROOT), "log", "-n", "1", "--format=%H", "--", rel_path],
        text=True,
    ).strip()


def main() -> int:
    P3_DIR.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    cases = manifest["cases"]

    assert len(cases) == 40, f"Expected 40 cases, got {len(cases)}"
    vuln_n = sum(1 for c in cases if c["is_vulnerable"])
    clean_n = sum(1 for c in cases if not c["is_vulnerable"])
    py_n = sum(1 for c in cases if c["language"] == "python")
    js_n = sum(1 for c in cases if c["language"] == "javascript")
    assert vuln_n == 24 and clean_n == 16 and py_n == 20 and js_n == 20

    # Prior datasets overlap check
    prior_hashes: set[str] = set()
    prior_names: set[str] = set()
    for pdir in [
        PROJECT_ROOT / "experiments" / "eval_cases",
        PROJECT_ROOT / "experiments" / "research_phase2_external" / "dataset",
        PROJECT_ROOT / "experiments" / "research_phase2_1" / "dataset",
        PROJECT_ROOT / "experiments" / "research_phase2_3" / "dataset",
        PROJECT_ROOT / "experiments" / "research_phase2_5" / "dataset",
        PROJECT_ROOT / "experiments" / "research_phase2_6" / "dataset",
    ]:
        if pdir.exists():
            for f in pdir.rglob("*"):
                if f.is_file() and f.suffix in {".py", ".js"}:
                    prior_names.add(f.name)
                    prior_hashes.add(hashlib.sha256(f.read_text(encoding="utf-8", errors="replace").encode("utf-8")).hexdigest())

    hash_mismatches = []
    name_overlaps = []
    hash_overlaps = []
    missing_prov = []

    for c in cases:
        abs_path = PROJECT_ROOT / c["file_path"]
        text = abs_path.read_text(encoding="utf-8")
        actual_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
        if actual_hash != c["sha256"]:
            hash_mismatches.append(c["case_id"])
        if abs_path.name in prior_names:
            name_overlaps.append(c["case_id"])
        if actual_hash in prior_hashes:
            hash_overlaps.append(c["case_id"])
        for req_k in ("source_repo", "source_url", "license", "source_commit", "gt_evidence"):
            if not c.get(req_k):
                missing_prov.append((c["case_id"], req_k))

    # Bandit check on clean controls
    dataset_dir = P2_8_DIR / "phase3_dataset"
    bandit_report = ScanReport(target=str(dataset_dir))
    run_bandit(dataset_dir, bandit_report)
    clean_bandit_hits = [
        {
            "file": Path(sf.file_path).name,
            "rule_id": sf.rule_id,
            "severity": sf.severity,
            "line": sf.line,
            "message": sf.message,
        }
        for sf in bandit_report.findings
        if "clean_" in sf.file_path
        and sf.rule_id not in _INFORMATIONAL_BANDIT_RULES
        and sf.severity in {"medium", "high", "critical"}
    ]

    git_commits = {
        "HEAD": subprocess.check_output(["git", "-C", str(PROJECT_ROOT), "rev-parse", "HEAD"], text=True).strip(),
        "verifier_v2_5": _git_last_commit("coordinator/verifier_v2_5"),
        "verifier_v2_4": _git_last_commit("coordinator/verifier_v2_4"),
        "coordinator": _git_last_commit("coordinator"),
        "prompts": _git_last_commit("mcp_server/prompts.py"),
        "phase3_dataset_manifest": _git_last_commit("experiments/research_phase2_8/phase3_dataset_manifest.json"),
    }

    preflight_ok = not (hash_mismatches or name_overlaps or hash_overlaps or missing_prov or clean_bandit_hits)

    run_manifest = {
        "phase": "Phase 3 — Independent Multi-Repository Evaluation",
        "preflight_passed": preflight_ok,
        "dataset_manifest": "experiments/research_phase2_8/phase3_dataset_manifest.json",
        "counts": {"total": len(cases), "python": py_n, "javascript": js_n, "vulnerable": vuln_n, "clean": clean_n},
        "hash_mismatches": hash_mismatches,
        "name_overlaps": name_overlaps,
        "hash_overlaps": hash_overlaps,
        "missing_provenance": missing_prov,
        "clean_non_informational_bandit_hits": clean_bandit_hits,
        "total_bandit_findings_on_dataset": len(bandit_report.findings),
        "git_commits": git_commits,
        "model": {
            "name": "HauhauCS/Qwen3.5-4B-Uncensored-HauhauCS-Aggressive",
            "quantization": "Q4_K_M",
            "alias": "qwen3.5-4b-uncensored",
            "endpoint": "http://127.0.0.1:8080/v1/chat/completions",
            "context_length": 8192,
            "max_tokens": 1024,
            "enable_thinking": False,
        },
        "configurations": [
            "A_qwen_only",
            "B_conventional_collab",
            "C_evidence_v2_4",
            "D_evidence_v2_5",
        ],
        "ablation_configurations": [
            "V2_4_frozen",
            "V2_5_full",
            "V2_5_ast_only",
            "V2_5_no_source_to_sink",
            "V2_5_no_evidence_fallback",
        ],
        "seeds": [42, 43, 44],
        "timeout_sec": 90.0,
    }
    (P3_DIR / "phase3_run_manifest.json").write_text(json.dumps(run_manifest, indent=2), encoding="utf-8")

    md = f"""# Phase 3 Preflight Verification Report

- **Status:** **{'PASS' if preflight_ok else 'FAIL'}**
- **Dataset:** `experiments/research_phase2_8/phase3_dataset_manifest.json` (`40` cases: `{py_n}` Python, `{js_n}` JavaScript; `{vuln_n}` vulnerable, `{clean_n}` clean controls)
- **SHA-256 Hash Mismatches:** `{len(hash_mismatches)}`
- **Filename Overlaps (Phases 1–2.6):** `{len(name_overlaps)}`
- **Content-Hash Overlaps (Phases 1–2.6):** `{len(hash_overlaps)}`
- **Missing Provenance Fields:** `{len(missing_prov)}`
- **Clean-Control Non-Informational Bandit Hits (`medium`/`high`):** `{len(clean_bandit_hits)}` (total Bandit findings on dataset: `{len(bandit_report.findings)}`)

## Recorded Git Commit Hashes
- `HEAD`: `{git_commits['HEAD']}`
- `coordinator/verifier_v2_5`: `{git_commits['verifier_v2_5']}`
- `coordinator/verifier_v2_4`: `{git_commits['verifier_v2_4']}`
- `coordinator`: `{git_commits['coordinator']}`
- `mcp_server/prompts.py`: `{git_commits['prompts']}`
- `experiments/research_phase2_8/phase3_dataset_manifest.json`: `{git_commits['phase3_dataset_manifest']}`
"""
    (P3_DIR / "phase3_preflight_report.md").write_text(md, encoding="utf-8")
    print(f"Preflight {'PASS' if preflight_ok else 'FAIL'}: total={len(cases)}, mismatches={len(hash_mismatches)}, overlaps={len(name_overlaps)+len(hash_overlaps)}, clean_bandit_hits={len(clean_bandit_hits)}")
    return 0 if preflight_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
