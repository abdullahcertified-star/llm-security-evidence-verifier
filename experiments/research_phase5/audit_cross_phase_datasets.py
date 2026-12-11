"""Phase 5 Cross-Phase Dataset Independence Audit (Phases 1 through 4)."""

from __future__ import annotations

import hashlib
import json
import re
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent.parent
P5_DIR = Path(__file__).resolve().parent

PHASE_DATASETS = [
    ("Phase_1", ROOT / "experiments" / "research_phase1" / "dataset_manifest.json", ROOT / "experiments" / "research_phase1" / "dataset"),
    ("Phase_2", ROOT / "experiments" / "research_phase2_external" / "dataset_manifest.json", ROOT / "experiments" / "research_phase2_external" / "dataset"),
    ("Phase_2_1", ROOT / "experiments" / "research_phase2_1" / "dataset_manifest.json", ROOT / "experiments" / "research_phase2_1" / "dataset"),
    ("Phase_2_3", ROOT / "experiments" / "research_phase2_3" / "dataset_manifest.json", ROOT / "experiments" / "research_phase2_3" / "dataset"),
    ("Phase_2_5", ROOT / "experiments" / "research_phase2_5" / "dataset_manifest.json", ROOT / "experiments" / "research_phase2_5" / "dataset"),
    ("Phase_2_6_2_7", ROOT / "experiments" / "research_phase2_6" / "dataset_manifest.json", ROOT / "experiments" / "research_phase2_6" / "dataset"),
    ("Phase_2_8_3", ROOT / "experiments" / "research_phase2_8" / "phase3_dataset_manifest.json", ROOT / "experiments" / "research_phase2_8" / "phase3_dataset"),
    ("Phase_4", ROOT / "experiments" / "research_phase4" / "phase4_dataset_manifest.json", ROOT / "experiments" / "research_phase4" / "phase4_dataset"),
]


def _norm_code(text: str) -> str:
    lines = []
    for ln in text.splitlines():
        s = ln.strip()
        if not s or s.startswith("#") or s.startswith("//"):
            continue
        lines.append(re.sub(r"\s+", " ", s))
    return "\n".join(lines)


def _tokens(text: str) -> set[str]:
    return set(re.findall(r"[A-Za-z_][A-Za-z0-9_]{2,}", text))


def _load_cases(phase_name: str, manifest_path: Path, dataset_dir: Path) -> list[dict[str, Any]]:
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    raw_cases = data.get("cases", data) if isinstance(data, dict) else data
    out = []
    for c in raw_cases:
        rel = c.get("file_path") or c.get("path") or ""
        p = ROOT / rel if rel else dataset_dir / f"{c['case_id']}.py"
        if not p.exists():
            # Fallback search in dataset_dir
            matches = list(dataset_dir.rglob(f"{c['case_id']}*"))
            p = matches[0] if matches else p
        txt = p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""
        sha = hashlib.sha256(txt.encode("utf-8")).hexdigest()
        norm = _norm_code(txt)
        out.append({
            "phase": phase_name,
            "case_id": c.get("case_id", p.stem),
            "filename": p.name,
            "sha256": sha,
            "norm_hash": hashlib.sha256(norm.encode("utf-8")).hexdigest(),
            "tokens": _tokens(norm),
            "line_count": len(txt.splitlines()),
            "source_repo": c.get("source_repo") or c.get("repo") or "unknown",
            "source_file": c.get("source_file") or "",
            "is_vulnerable": c.get("is_vulnerable", bool(c.get("ground_truth"))),
        })
    return out


def main() -> int:
    P5_DIR.mkdir(parents=True, exist_ok=True)
    all_by_phase: dict[str, list[dict[str, Any]]] = {}
    summary: dict[str, Any] = {}
    for pname, mpath, ddir in PHASE_DATASETS:
        cases = _load_cases(pname, mpath, ddir)
        all_by_phase[pname] = cases
        summary[pname] = {
            "total_cases": len(cases),
            "vulnerable": sum(1 for c in cases if c["is_vulnerable"]),
            "clean": sum(1 for c in cases if not c["is_vulnerable"]),
            "repos": dict(sorted(defaultdict(int, ((r, sum(1 for c in cases if c["source_repo"] == r)) for r in {c["source_repo"] for c in cases})).items())),
        }

    pairwise: dict[str, Any] = {}
    for p1, p2 in combinations(all_by_phase.keys(), 2):
        c1s, c2s = all_by_phase[p1], all_by_phase[p2]
        fn_ov = sorted({c["filename"] for c in c1s} & {c["filename"] for c in c2s})
        sha_ov = sorted({c["sha256"] for c in c1s} & {c["sha256"] for c in c2s})
        norm_ov = sorted({c["norm_hash"] for c in c1s} & {c["norm_hash"] for c in c2s})
        repo_ov = sorted(({c["source_repo"] for c in c1s} & {c["source_repo"] for c in c2s}) - {"unknown", ""})

        # Source_file reuse (distinguishing vuln vs extracted #ok clean control from same semgrep file)
        sf_ov = []
        s2_map = defaultdict(list)
        for c in c2s:
            if c["source_file"] and "independent_" not in c["source_file"] and "inline_" not in c["source_file"]:
                s2_map[c["source_file"]].append(c["case_id"])
        for c in c1s:
            if c["source_file"] in s2_map:
                sf_ov.append({"p1_case": c["case_id"], "p2_cases": s2_map[c["source_file"]], "source_file": c["source_file"]})

        # Near-duplicate token Jaccard >= 0.85 (excluding tiny <3 line files)
        near_dups = []
        for a in c1s:
            if a["line_count"] < 3 or len(a["tokens"]) < 4:
                continue
            for b in c2s:
                if b["line_count"] < 3 or len(b["tokens"]) < 4:
                    continue
                inter = len(a["tokens"] & b["tokens"])
                union = len(a["tokens"] | b["tokens"])
                jac = inter / union if union else 0.0
                if jac >= 0.85:
                    near_dups.append({"p1_case": a["case_id"], "p2_case": b["case_id"], "jaccard": round(jac, 4)})

        pairwise[f"{p1}__vs__{p2}"] = {
            "filename_overlaps": fn_ov,
            "sha256_overlaps": sha_ov,
            "normalized_code_overlaps": norm_ov,
            "near_duplicates_jaccard_ge_0_85": near_dups,
            "shared_repositories": repo_ov,
            "shared_source_files": sf_ov,
        }

    any_sha = sum(len(v["sha256_overlaps"]) for v in pairwise.values())
    any_norm = sum(len(v["normalized_code_overlaps"]) for v in pairwise.values())
    any_fn = sum(len(v["filename_overlaps"]) for v in pairwise.values())
    any_near = sum(len(v["near_duplicates_jaccard_ge_0_85"]) for v in pairwise.values())

    out = {
        "phase_summaries": summary,
        "global_totals": {
            "total_pairwise_comparisons": len(pairwise),
            "total_filename_overlaps": any_fn,
            "total_sha256_overlaps": any_sha,
            "total_normalized_code_overlaps": any_norm,
            "total_near_duplicates_ge_0_85": any_near,
        },
        "pairwise": pairwise,
    }
    (P5_DIR / "cross_phase_dataset_independence.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out["global_totals"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
