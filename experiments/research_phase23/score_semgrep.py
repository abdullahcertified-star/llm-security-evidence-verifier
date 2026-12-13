"""Score Semgrep p/default results on Phase 3 (n=40) and Phase 4 (n=120)."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent.parent
P23_DIR = Path(__file__).resolve().parent


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> list[float]:
    if n == 0:
        return [0.0, 0.0, 0.0]
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return [round(p, 4), round(max(0.0, center - half), 4), round(min(1.0, center + half), 4)]


def score_phase(manifest_path: Path, semgrep_json: Path, label: str) -> dict[str, Any]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    sg = json.loads(semgrep_json.read_text(encoding="utf-16"))
    findings_by_path: dict[str, list[dict[str, Any]]] = {}
    for r in sg.get("results", []):
        p = Path(r["path"]).resolve()
        findings_by_path.setdefault(str(p), []).append(r)

    def _subset(cases: list[dict[str, Any]]) -> dict[str, Any]:
        tp = fp = fn = tn = 0
        raw_count = 0
        fp_files: list[str] = []
        for c in cases:
            abs_p = str((ROOT / c["file_path"]).resolve())
            hits = findings_by_path.get(abs_p, [])
            raw_count += len(hits)
            has_gt = bool(c["ground_truth"])
            has_hit = len(hits) > 0
            if has_gt:
                if has_hit:
                    tp += 1
                else:
                    fn += 1
            else:
                if has_hit:
                    fp += 1
                    fp_files.append(c["case_id"])
                else:
                    tn += 1
        prec = tp / max(1, tp + fp)
        rec = tp / max(1, tp + fn)
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0.0
        clean_n = fp + tn
        return {
            "n_files": len(cases),
            "raw_findings": raw_count,
            "tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "precision_wilson": wilson_ci(tp, tp + fp),
            "recall_wilson": wilson_ci(tp, tp + fn),
            "f1": round(f1, 4),
            "clean_any_fp_wilson": wilson_ci(fp, clean_n),
            "fp_files": fp_files,
        }

    cases = manifest["cases"]
    return {
        "label": label,
        "overall": _subset(cases),
        "python": _subset([c for c in cases if c["language"] == "python"]),
        "javascript": _subset([c for c in cases if c["language"] == "javascript"]),
    }


def main() -> None:
    p3 = score_phase(
        ROOT / "experiments" / "research_phase2_8" / "phase3_dataset_manifest.json",
        P23_DIR / "semgrep_p3.json",
        "Phase 3 (n=40)",
    )
    p4 = score_phase(
        ROOT / "experiments" / "research_phase4" / "phase4_dataset_manifest.json",
        P23_DIR / "semgrep_p4.json",
        "Phase 4 (n=120)",
    )
    out = {"phase3": p3, "phase4": p4}
    (P23_DIR / "semgrep_summary.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
