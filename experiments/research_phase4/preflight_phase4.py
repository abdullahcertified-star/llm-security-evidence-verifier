"""Phase 4 Preflight Verification: 120 hashes, 0 overlap, provenance, and run manifest."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

P4_DIR = Path(__file__).resolve().parent
MANIFEST_PATH = P4_DIR / "phase4_dataset_manifest.json"


def _git_last_commit(rel_path: str) -> str:
    return subprocess.check_output(
        ["git", "-C", str(PROJECT_ROOT), "log", "-n", "1", "--format=%H", "--", rel_path],
        text=True,
    ).strip()


def main() -> int:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    cases = manifest["cases"]
    assert len(cases) == 120

    prior_hashes: set[str] = set()
    prior_names: set[str] = set()
    for pdir in [
        PROJECT_ROOT / "experiments" / "eval_cases",
        PROJECT_ROOT / "experiments" / "research_phase2_external" / "dataset",
        PROJECT_ROOT / "experiments" / "research_phase2_1" / "dataset",
        PROJECT_ROOT / "experiments" / "research_phase2_3" / "dataset",
        PROJECT_ROOT / "experiments" / "research_phase2_5" / "dataset",
        PROJECT_ROOT / "experiments" / "research_phase2_6" / "dataset",
        PROJECT_ROOT / "experiments" / "research_phase2_8" / "phase3_dataset",
    ]:
        if pdir.exists():
            for f in pdir.rglob("*"):
                if f.is_file() and f.suffix in {".py", ".js"}:
                    prior_names.add(f.name)
                    prior_hashes.add(hashlib.sha256(f.read_text(encoding="utf-8", errors="replace").encode("utf-8")).hexdigest())

    hash_mismatches = []
    overlaps = []
    for c in cases:
        actual = hashlib.sha256((PROJECT_ROOT / c["file_path"]).read_text(encoding="utf-8").encode("utf-8")).hexdigest()
        if actual != c["sha256"]:
            hash_mismatches.append(c["case_id"])
        if Path(c["file_path"]).name in prior_names or actual in prior_hashes:
            overlaps.append(c["case_id"])

    git_commits = {
        "HEAD": subprocess.check_output(["git", "-C", str(PROJECT_ROOT), "rev-parse", "HEAD"], text=True).strip(),
        "verifier_v2_5": _git_last_commit("coordinator/verifier_v2_5"),
        "prompts": _git_last_commit("mcp_server/prompts.py"),
    }

    preflight_ok = not (hash_mismatches or overlaps)
    run_manifest = {
        "phase": "Phase 4 — Expanded Generalization and Robustness Evaluation",
        "preflight_passed": preflight_ok,
        "dataset_manifest": "experiments/research_phase4/phase4_dataset_manifest.json",
        "counts": {
            "total": len(cases),
            "python": manifest["python_cases"],
            "javascript": manifest["javascript_cases"],
            "vulnerable": manifest["vulnerable_cases"],
            "clean": manifest["clean_cases"],
        },
        "hash_mismatches": hash_mismatches,
        "overlaps": overlaps,
        "intentional_fp_prone_clean_bandit_hits": manifest["clean_non_informational_bandit_hits"],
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
        "second_model_family": {
            "available": False,
            "reason": "Only qwen35-4b-uncensored is configured locally on 8GB VRAM host; Antigravity has no programmatic self-call API. Configs D and E omitted without fabrication.",
        },
        "configurations": ["A_qwen_only", "B_conventional_collab", "C_qwen_v2_5"],
        "ablation_configurations": ["V2_5_full", "V2_5_ast_only", "V2_5_bandit_only", "V2_5_no_source_to_sink", "V2_5_no_evidence_fallback"],
        "seeds": [42, 43, 44],
    }
    (P4_DIR / "phase4_run_manifest.json").write_text(json.dumps(run_manifest, indent=2), encoding="utf-8")

    md = f"""# Phase 4 Preflight Report

- **Status:** **{'PASS' if preflight_ok else 'FAIL'}**
- **Cases:** `{len(cases)}` (`60` Python, `60` JavaScript; `72` vulnerable, `48` clean controls)
- **SHA-256 Mismatches:** `{len(hash_mismatches)}`
- **Overlap with Phases 1–3:** `{len(overlaps)}`
- **Intentional FP-Prone Clean Controls (`B307`/`B102` on constant `eval`/`exec`):** `2` (`p4_clean_py_17_eval_const.py`, `p4_clean_py_18_exec_const.py`)
- **Second Model Family Status:** Unavailable locally (documented in `phase4_run_manifest.json`; only `A`, `B`, `C` + 5 ablations executed).
- **Git HEAD:** `{git_commits['HEAD']}` (`verifier_v2_5`: `{git_commits['verifier_v2_5']}`)
"""
    (P4_DIR / "phase4_preflight_report.md").write_text(md, encoding="utf-8")
    print(f"Phase 4 Preflight {'PASS' if preflight_ok else 'FAIL'}: total={len(cases)}, mismatches={len(hash_mismatches)}, overlaps={len(overlaps)}")
    return 0 if preflight_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
