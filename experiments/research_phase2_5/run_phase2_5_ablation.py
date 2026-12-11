"""Phase 2.5 Independent Ablation Evaluation Runner (6 verifier configs + raw baselines)."""

from __future__ import annotations

import asyncio
import hashlib
import json
import statistics
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import httpx

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from coordinator.schema import AgentFinding
from coordinator.verifier_v2_1 import LanguageAwareVerifierV2_1, normalize_category_v2_1
from coordinator.verifier_v2_2 import (
    TAXONOMY_GUIDANCE_V2_2,
    LanguageAwareVerifierV2_2,
    normalize_category_v2_2,
)
from coordinator.verifier_v2_2 import js_engine as v22_js
from coordinator.verifier_v2_3 import LanguageAwareVerifierV2_3
from experiments.research_phase1.run_experiments import (
    _compute_case_confusion,
    _get_ram_mb,
    _get_vram_mb,
)
from experiments.research_phase2_external.run_phase2 import (
    _call_qwen35_lang,
    _ci95,
    _summarize_trial,
)
from scanners.models import ScanReport
from scanners.runner import run_bandit

P2_5_DIR = Path(__file__).resolve().parent
MANIFEST_PATH = P2_5_DIR / "dataset_manifest.json"
RAW_OUT_PATH = P2_5_DIR / "phase2_5_raw_results.json"
AGG_OUT_PATH = P2_5_DIR / "phase2_5_aggregated_results.json"
SEEDS = [42, 43, 44]


def _verify_manifest_hashes(manifest: dict[str, Any]) -> None:
    for case in manifest["cases"]:
        abs_path = PROJECT_ROOT / case["file_path"]
        actual = hashlib.sha256(abs_path.read_text(encoding="utf-8").encode("utf-8")).hexdigest()
        if actual != case["sha256"]:
            raise RuntimeError(f"SHA-256 mismatch for {case['case_id']}: expected {case['sha256']}, got {actual}")


def _verify_ablation_variant(
    variant: str,
    raw_findings: list[AgentFinding],
    p1_len: int,
    abs_path: Path,
    bandit_findings: list[Any],
    v21: LanguageAwareVerifierV2_1,
    v22: LanguageAwareVerifierV2_2,
    v23: LanguageAwareVerifierV2_3,
) -> tuple[set[str], list[dict[str, Any]], dict[str, int]]:
    if variant == "V2_1_baseline":
        items = [v21.verify_finding(f, "pass1" if i < p1_len else "pass2", default_file=abs_path, scanner_findings=bandit_findings) for i, f in enumerate(raw_findings)]
        norm = normalize_category_v2_1
    elif variant == "V2_2_full":
        items = [v22.verify_finding(f, "pass1" if i < p1_len else "pass2", default_file=abs_path, scanner_findings=bandit_findings) for i, f in enumerate(raw_findings)]
        norm = normalize_category_v2_2
    elif variant == "V2_2_ast_only_no_bandit":
        items = [v22.verify_finding(f, "pass1" if i < p1_len else "pass2", default_file=abs_path, scanner_findings=None) for i, f in enumerate(raw_findings)]
        norm = normalize_category_v2_2
    elif variant == "V2_2_no_es2020_fallback":
        orig_parse = v22_js._parse_js_with_fallbacks
        try:
            import esprima
            v22_js._parse_js_with_fallbacks = lambda txt: esprima.parseScript(txt, {"loc": True, "tolerant": True})  # type: ignore[assignment]
            items = [v22.verify_finding(f, "pass1" if i < p1_len else "pass2", default_file=abs_path, scanner_findings=bandit_findings) for i, f in enumerate(raw_findings)]
        finally:
            v22_js._parse_js_with_fallbacks = orig_parse
        norm = normalize_category_v2_2
    elif variant == "V2_2_no_const_guard":
        orig_fn = v22_js._is_const_or_const_var
        try:
            v22_js._is_const_or_const_var = lambda node, _: v22_js._is_literal(node)
            items = [v22.verify_finding(f, "pass1" if i < p1_len else "pass2", default_file=abs_path, scanner_findings=bandit_findings) for i, f in enumerate(raw_findings)]
        finally:
            v22_js._is_const_or_const_var = orig_fn
        norm = normalize_category_v2_2
    elif variant == "V2_3_bandit_guarded":
        items = [v23.verify_finding(f, "pass1" if i < p1_len else "pass2", default_file=abs_path, scanner_findings=bandit_findings) for i, f in enumerate(raw_findings)]
        norm = normalize_category_v2_2
    else:
        raise ValueError(f"Unknown variant: {variant}")

    preds = {norm(v.finding.category) for v in items if v.status == "confirmed"}
    decisions = [v.model_dump() for v in items]
    status_counts = dict(Counter(v.status for v in items))
    return preds, decisions, status_counts


async def run_ablation() -> dict[str, Any]:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    _verify_manifest_hashes(manifest)
    print(f"Verified SHA-256 hashes for all {len(manifest['cases'])} frozen Phase 2.5 cases.", flush=True)

    cases = manifest["cases"]
    dataset_dir = P2_5_DIR / "dataset"
    bandit_report = ScanReport(target=str(dataset_dir))
    run_bandit(dataset_dir, bandit_report)

    v21 = LanguageAwareVerifierV2_1(PROJECT_ROOT)
    v22 = LanguageAwareVerifierV2_2(PROJECT_ROOT)
    v23 = LanguageAwareVerifierV2_3(PROJECT_ROOT)

    variants = [
        "V2_1_baseline",
        "V2_2_full",
        "V2_2_no_es2020_fallback",
        "V2_2_no_const_guard",
        "V2_2_ast_only_no_bandit",
        "V2_3_bandit_guarded",
    ]
    trials_out: dict[str, list[dict[str, Any]]] = {v: [] for v in variants}
    raw_model_trials: list[dict[str, Any]] = []
    peak_vram = _get_vram_mb()

    async with httpx.AsyncClient(timeout=httpx.Timeout(90.0, connect=5.0)) as client:
        for t_idx, seed in enumerate(SEEDS, start=1):
            print(f"=== Phase 2.5 Ablation Trial {t_idx}/{len(SEEDS)} (seed={seed}) ===", flush=True)
            per_var_cases: dict[str, list[dict[str, Any]]] = {v: [] for v in variants}
            raw_cases_this_trial: list[dict[str, Any]] = []

            for case in cases:
                cid = case["case_id"]
                lang = case["language"]
                rel_path = case["file_path"]
                abs_path = PROJECT_ROOT / rel_path
                code = abs_path.read_text(encoding="utf-8")
                gt = {normalize_category_v2_2(g) for g in case["ground_truth"]}

                p1 = await _call_qwen35_lang(client, code, lang, rel_path, f"{cid}-t{t_idx}-p1", temperature=0.2, seed=seed, role_note=TAXONOMY_GUIDANCE_V2_2)
                p2 = await _call_qwen35_lang(client, code, lang, rel_path, f"{cid}-t{t_idx}-p2", temperature=0.6, seed=seed + 100, role_note=f"Independent second reviewer.\n{TAXONOMY_GUIDANCE_V2_2}")
                raw_findings: list[AgentFinding] = []
                if p1["ok"]:
                    raw_findings.extend(p1["response"].findings)
                if p2["ok"]:
                    raw_findings.extend(p2["response"].findings)
                p1_len = len(p1["response"].findings) if p1["ok"] else 0

                b_pred = {normalize_category_v2_2(f.category) for f in raw_findings}
                raw_cases_this_trial.append({
                    "case_id": cid, "language": lang, "gt": sorted(gt),
                    "p1_preds": [f.model_dump() for f in p1["response"].findings] if p1["ok"] else [],
                    "p2_preds": [f.model_dump() for f in p2["response"].findings] if p2["ok"] else [],
                    "b_union_cats": sorted(b_pred),
                    "elapsed": p1["elapsed"] + p2["elapsed"],
                    "tokens": p1["tokens"] + p2["tokens"],
                })

                for vname in variants:
                    t0 = time.perf_counter()
                    pred, decisions, status_counts = _verify_ablation_variant(
                        vname, raw_findings, p1_len, abs_path, bandit_report.findings, v21, v22, v23
                    )
                    ver_el = time.perf_counter() - t0
                    tp, fp, fn, tn = _compute_case_confusion(pred, gt)
                    per_var_cases[vname].append({
                        "case_id": cid, "language": lang, "pred": sorted(pred), "gt": sorted(gt),
                        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
                        "status_counts": status_counts,
                        "decisions": decisions,
                        "elapsed": p1["elapsed"] + p2["elapsed"] + ver_el,
                        "tokens": p1["tokens"] + p2["tokens"],
                    })

            raw_model_trials.append({"trial": t_idx, "seed": seed, "cases": raw_cases_this_trial})
            for vname in variants:
                trials_out[vname].append({"trial": t_idx, "seed": seed, "summary": _summarize_trial(per_var_cases[vname]), "cases": per_var_cases[vname]})

    raw_payload = {
        "experiment": "Phase 2.5 — Independent Ablation Evaluation",
        "model": {"alias": "qwen3.5-4b-uncensored", "quantization": "Q4_K_M", "runtime": "llama.cpp Vulkan"},
        "dataset": manifest["dataset_name"],
        "seeds": SEEDS,
        "peak_vram_mb": peak_vram,
        "ram_used_mb": _get_ram_mb(),
        "bandit_findings": len(bandit_report.findings),
        "raw_model_trials": raw_model_trials,
        "trials": trials_out,
    }
    RAW_OUT_PATH.write_text(json.dumps(raw_payload, indent=2), encoding="utf-8")

    agg: dict[str, Any] = {"peak_vram_mb": peak_vram, "configs": {}, "per_language": {}, "per_category_recall": {}}
    for cfg_name, trials in trials_out.items():
        sums = [t["summary"] for t in trials]
        cfg_agg: dict[str, Any] = {}
        for m in ("precision", "recall", "f1", "clean_case_fpr", "fnr", "avg_latency_sec"):
            cfg_agg[m] = _ci95([float(s[m]) for s in sums], clamp_unit=(m != "avg_latency_sec"))
        cfg_agg["avg_vuln_extra_fp_per_trial"] = round(statistics.mean(s["vuln_extra_fp"] for s in sums), 2)
        cfg_agg["avg_total_tokens_per_trial"] = round(statistics.mean(s["total_tokens"] for s in sums), 1)
        agg["configs"][cfg_name] = cfg_agg

        lang_map: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for t in trials:
            for c in t["cases"]:
                lang_map[c["language"]].append(c)
        agg["per_language"][cfg_name] = {
            lang: {
                "precision": round(sum(c["tp"] for c in lst) / max(1, sum(c["tp"] + c["fp"] for c in lst)), 4),
                "recall": round(sum(c["tp"] for c in lst) / max(1, sum(c["tp"] + c["fn"] for c in lst)), 4),
                "clean_case_fpr": round(sum(1 for c in lst if not c["gt"] and c["fp"] > 0) / max(1, sum(1 for c in lst if not c["gt"])), 4),
            }
            for lang, lst in lang_map.items()
        }

    cat_hits: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(list))
    for cfg_name, trials in trials_out.items():
        for t in trials:
            for c in t["cases"]:
                for gt_cat in c["gt"]:
                    cat_hits[gt_cat][cfg_name].append(1 if gt_cat in c["pred"] else 0)
    agg["per_category_recall"] = {
        cat: {cfg_n: round(sum(v) / len(v), 4) for cfg_n, v in m.items()}
        for cat, m in sorted(cat_hits.items())
    }

    AGG_OUT_PATH.write_text(json.dumps(agg, indent=2), encoding="utf-8")
    print("Saved phase2_5_raw_results.json and phase2_5_aggregated_results.json", flush=True)
    return agg


if __name__ == "__main__":
    print(json.dumps(asyncio.run(run_ablation()), indent=2))
