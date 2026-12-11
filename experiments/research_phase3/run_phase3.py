"""Phase 3 Independent Multi-Repository Evaluation Runner (4 configs + 5 ablations, 40 cases x 3 trials)."""

from __future__ import annotations

import asyncio
import csv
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
from coordinator.verifier_v2_4 import LanguageAwareVerifierV2_4, normalize_category_v2_4
from coordinator.verifier_v2_5 import (
    TAXONOMY_GUIDANCE_V2_5,
    LanguageAwareVerifierV2_5,
    normalize_category_v2_5,
)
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

P2_8_DIR = PROJECT_ROOT / "experiments" / "research_phase2_8"
P3_DIR = Path(__file__).resolve().parent
MANIFEST_PATH = P2_8_DIR / "phase3_dataset_manifest.json"
RUN_MANIFEST_PATH = P3_DIR / "phase3_run_manifest.json"
SEEDS = [42, 43, 44]


def _run_verifier(
    v: Any,
    norm_fn: Any,
    raw_findings: list[AgentFinding],
    p1_len: int,
    abs_path: Path,
    scanner_findings: list[Any] | None,
) -> tuple[set[str], list[dict[str, Any]], dict[str, int]]:
    items = [
        v.verify_finding(f, "pass1" if i < p1_len else "pass2", default_file=abs_path, scanner_findings=scanner_findings)
        for i, f in enumerate(raw_findings)
    ]
    preds = {norm_fn(item.finding.category) for item in items if item.status == "confirmed"}
    decisions = [item.model_dump() for item in items]
    return preds, decisions, dict(Counter(item.status for item in items))


async def run_phase3() -> dict[str, Any]:
    run_manifest = json.loads(RUN_MANIFEST_PATH.read_text(encoding="utf-8"))
    if not run_manifest.get("preflight_passed"):
        raise RuntimeError("Preflight did not pass; aborting Phase 3 evaluation.")

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    cases = manifest["cases"]
    dataset_dir = P2_8_DIR / "phase3_dataset"

    bandit_report = ScanReport(target=str(dataset_dir))
    run_bandit(dataset_dir, bandit_report)

    v24 = LanguageAwareVerifierV2_4(PROJECT_ROOT, enable_source_to_sink=True, enable_evidence_fallback=True)
    v25_full = LanguageAwareVerifierV2_5(PROJECT_ROOT, enable_source_to_sink=True, enable_evidence_fallback=True)
    v25_ast = LanguageAwareVerifierV2_5(PROJECT_ROOT, enable_source_to_sink=True, enable_evidence_fallback=True)
    v25_nos2s = LanguageAwareVerifierV2_5(PROJECT_ROOT, enable_source_to_sink=False, enable_evidence_fallback=True)
    v25_noev = LanguageAwareVerifierV2_5(PROJECT_ROOT, enable_source_to_sink=True, enable_evidence_fallback=False)

    main_cfgs = ["A_qwen_only", "B_conventional_collab", "C_evidence_v2_4", "D_evidence_v2_5"]
    ablation_cfgs = ["V2_4_frozen", "V2_5_full", "V2_5_ast_only", "V2_5_no_source_to_sink", "V2_5_no_evidence_fallback"]

    raw_trials: dict[str, list[dict[str, Any]]] = {c: [] for c in main_cfgs}
    abl_trials: dict[str, list[dict[str, Any]]] = {c: [] for c in ablation_cfgs}
    llm_call_failures: list[dict[str, Any]] = []
    peak_vram = _get_vram_mb()

    async with httpx.AsyncClient(timeout=httpx.Timeout(90.0, connect=5.0)) as client:
        for t_idx, seed in enumerate(SEEDS, start=1):
            print(f"=== Phase 3 Trial {t_idx}/{len(SEEDS)} (seed={seed}) ===", flush=True)
            main_cases: dict[str, list[dict[str, Any]]] = {c: [] for c in main_cfgs}
            abl_cases: dict[str, list[dict[str, Any]]] = {c: [] for c in ablation_cfgs}

            for case in cases:
                cid = case["case_id"]
                lang = case["language"]
                repo = case["source_repo"]
                rel_path = case["file_path"]
                abs_path = PROJECT_ROOT / rel_path
                code = abs_path.read_text(encoding="utf-8")
                gt = {normalize_category_v2_5(g) for g in case["ground_truth"]}

                p1 = await _call_qwen35_lang(
                    client, code, lang, rel_path, f"{cid}-t{t_idx}-p1",
                    temperature=0.2, seed=seed, role_note=TAXONOMY_GUIDANCE_V2_5,
                )
                p2 = await _call_qwen35_lang(
                    client, code, lang, rel_path, f"{cid}-t{t_idx}-p2",
                    temperature=0.6, seed=seed + 100,
                    role_note=f"Independent second reviewer: be conservative and report only concrete vulnerabilities.\n{TAXONOMY_GUIDANCE_V2_5}",
                )

                for pass_name, pres in (("pass1", p1), ("pass2", p2)):
                    if not pres.get("ok") or pres.get("refused"):
                        llm_call_failures.append({
                            "trial": t_idx, "seed": seed, "case_id": cid, "pass": pass_name,
                            "ok": pres.get("ok"), "error": pres.get("error", ""), "refused": pres.get("refused", False),
                        })

                raw_findings: list[AgentFinding] = []
                if p1["ok"]:
                    raw_findings.extend(p1["response"].findings)
                if p2["ok"]:
                    raw_findings.extend(p2["response"].findings)
                p1_len = len(p1["response"].findings) if p1["ok"] else 0

                # A: Qwen alone
                a_pred = {normalize_category_v2_5(f.category) for f in p1["response"].findings} if p1["ok"] else set()
                tp, fp, fn, tn = _compute_case_confusion(a_pred, gt)
                main_cases["A_qwen_only"].append({
                    "case_id": cid, "language": lang, "repo": repo, "pred": sorted(a_pred), "gt": sorted(gt),
                    "tp": tp, "fp": fp, "fn": fn, "tn": tn,
                    "raw_findings": [f.model_dump() for f in p1["response"].findings] if p1["ok"] else [],
                    "p1_ok": p1["ok"], "p1_error": p1.get("error", ""),
                    "elapsed": p1["elapsed"], "tokens": p1["tokens"],
                })

                # B: Conventional collaboration
                b_pred = {normalize_category_v2_5(f.category) for f in raw_findings}
                tp, fp, fn, tn = _compute_case_confusion(b_pred, gt)
                main_cases["B_conventional_collab"].append({
                    "case_id": cid, "language": lang, "repo": repo, "pred": sorted(b_pred), "gt": sorted(gt),
                    "tp": tp, "fp": fp, "fn": fn, "tn": tn,
                    "raw_findings": [f.model_dump() for f in raw_findings],
                    "p1_ok": p1["ok"], "p2_ok": p2["ok"],
                    "elapsed": p1["elapsed"] + p2["elapsed"], "tokens": p1["tokens"] + p2["tokens"],
                })

                # C: Evidence v2.4
                tc0 = time.perf_counter()
                c_pred, c_decs, c_cnt = _run_verifier(v24, normalize_category_v2_4, raw_findings, p1_len, abs_path, bandit_report.findings)
                tc_el = time.perf_counter() - tc0
                tp, fp, fn, tn = _compute_case_confusion(c_pred, gt)
                c_entry = {
                    "case_id": cid, "language": lang, "repo": repo, "pred": sorted(c_pred), "gt": sorted(gt),
                    "tp": tp, "fp": fp, "fn": fn, "tn": tn,
                    "status_counts": c_cnt, "decisions": c_decs,
                    "elapsed": p1["elapsed"] + p2["elapsed"] + tc_el, "tokens": p1["tokens"] + p2["tokens"],
                }
                main_cases["C_evidence_v2_4"].append(c_entry)
                abl_cases["V2_4_frozen"].append(c_entry)

                # D: Evidence v2.5
                td0 = time.perf_counter()
                d_pred, d_decs, d_cnt = _run_verifier(v25_full, normalize_category_v2_5, raw_findings, p1_len, abs_path, bandit_report.findings)
                td_el = time.perf_counter() - td0
                tp, fp, fn, tn = _compute_case_confusion(d_pred, gt)
                d_entry = {
                    "case_id": cid, "language": lang, "repo": repo, "pred": sorted(d_pred), "gt": sorted(gt),
                    "tp": tp, "fp": fp, "fn": fn, "tn": tn,
                    "status_counts": d_cnt, "decisions": d_decs,
                    "elapsed": p1["elapsed"] + p2["elapsed"] + td_el, "tokens": p1["tokens"] + p2["tokens"],
                }
                main_cases["D_evidence_v2_5"].append(d_entry)
                abl_cases["V2_5_full"].append(d_entry)

                # Remaining 3 Ablations
                for ab_name, ab_ver, ab_sf in (
                    ("V2_5_ast_only", v25_ast, None),
                    ("V2_5_no_source_to_sink", v25_nos2s, bandit_report.findings),
                    ("V2_5_no_evidence_fallback", v25_noev, bandit_report.findings),
                ):
                    ta0 = time.perf_counter()
                    ab_pred, ab_decs, ab_cnt = _run_verifier(ab_ver, normalize_category_v2_5, raw_findings, p1_len, abs_path, ab_sf)
                    ta_el = time.perf_counter() - ta0
                    tp, fp, fn, tn = _compute_case_confusion(ab_pred, gt)
                    abl_cases[ab_name].append({
                        "case_id": cid, "language": lang, "repo": repo, "pred": sorted(ab_pred), "gt": sorted(gt),
                        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
                        "status_counts": ab_cnt, "decisions": ab_decs,
                        "elapsed": p1["elapsed"] + p2["elapsed"] + ta_el, "tokens": p1["tokens"] + p2["tokens"],
                    })

            for cfg_n in main_cfgs:
                raw_trials[cfg_n].append({"trial": t_idx, "seed": seed, "summary": _summarize_trial(main_cases[cfg_n]), "cases": main_cases[cfg_n]})
            for ab_n in ablation_cfgs:
                abl_trials[ab_n].append({"trial": t_idx, "seed": seed, "summary": _summarize_trial(abl_cases[ab_n]), "cases": abl_cases[ab_n]})

    raw_payload = {
        "experiment": "Phase 3 — Independent Multi-Repository Evaluation",
        "git_commits": run_manifest["git_commits"],
        "model": run_manifest["model"],
        "seeds": SEEDS,
        "peak_vram_mb": peak_vram,
        "ram_used_mb": _get_ram_mb(),
        "bandit_findings": len(bandit_report.findings),
        "llm_call_failures": llm_call_failures,
        "trials": raw_trials,
    }
    (P3_DIR / "phase3_raw_results.json").write_text(json.dumps(raw_payload, indent=2), encoding="utf-8")

    def _agg_block(trials_dict: dict[str, list[dict[str, Any]]]) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
        cfgs_out: dict[str, Any] = {}
        lang_out: dict[str, Any] = {}
        cat_hits: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(list))
        for cfg_name, trials in trials_dict.items():
            sums = [t["summary"] for t in trials]
            c_agg: dict[str, Any] = {}
            for m in ("precision", "recall", "f1", "clean_case_fpr", "fnr", "avg_latency_sec"):
                c_agg[m] = _ci95([float(s[m]) for s in sums], clamp_unit=(m != "avg_latency_sec"))
            c_agg["avg_vuln_extra_fp_per_trial"] = round(statistics.mean(s["vuln_extra_fp"] for s in sums), 2)
            c_agg["avg_total_tokens_per_trial"] = round(statistics.mean(s["total_tokens"] for s in sums), 1)
            cfgs_out[cfg_name] = c_agg

            lang_map: dict[str, list[dict[str, Any]]] = defaultdict(list)
            for t in trials:
                for c in t["cases"]:
                    lang_map[c["language"]].append(c)
                    for g in c["gt"]:
                        cat_hits[g][cfg_name].append(1 if g in c["pred"] else 0)
            lang_out[cfg_name] = {
                lg: {
                    "precision": round(sum(c["tp"] for c in lst) / max(1, sum(c["tp"] + c["fp"] for c in lst)), 4),
                    "recall": round(sum(c["tp"] for c in lst) / max(1, sum(c["tp"] + c["fn"] for c in lst)), 4),
                    "clean_case_fpr": round(sum(1 for c in lst if not c["gt"] and c["fp"] > 0) / max(1, sum(1 for c in lst if not c["gt"])), 4),
                }
                for lg, lst in lang_map.items()
            }
        cat_out = {cat: {cn: round(sum(v) / len(v), 4) for cn, v in m.items()} for cat, m in sorted(cat_hits.items())}
        return cfgs_out, lang_out, cat_out

    main_agg, main_lang, main_cat = _agg_block(raw_trials)
    (P3_DIR / "phase3_aggregated_metrics.json").write_text(json.dumps({"peak_vram_mb": peak_vram, "configs": main_agg}, indent=2), encoding="utf-8")
    (P3_DIR / "phase3_per_language_metrics.json").write_text(json.dumps(main_lang, indent=2), encoding="utf-8")
    (P3_DIR / "phase3_per_category_metrics.json").write_text(json.dumps(main_cat, indent=2), encoding="utf-8")

    abl_agg, abl_lang, abl_cat = _agg_block(abl_trials)
    (P3_DIR / "phase3_ablation_results.json").write_text(json.dumps({"configs": abl_agg, "per_language": abl_lang, "per_category_recall": abl_cat, "trials": abl_trials}, indent=2), encoding="utf-8")

    with (P3_DIR / "phase3_per_case_results.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["config", "trial", "seed", "case_id", "language", "repo", "gt", "pred", "tp", "fp", "fn", "tn", "elapsed_sec", "tokens"])
        for cfg_name, trials in raw_trials.items():
            for t in trials:
                for c in t["cases"]:
                    w.writerow([cfg_name, t["trial"], t["seed"], c["case_id"], c["language"], c["repo"], ";".join(c["gt"]), ";".join(c["pred"]), c["tp"], c["fp"], c["fn"], c["tn"], round(c["elapsed"], 3), c["tokens"]])

    print("Saved Phase 3 raw, aggregated, per-case CSV, per-language, per-category, and ablation outputs.", flush=True)
    return {"main_configs": main_agg, "ablation_configs": abl_agg, "llm_call_failures": len(llm_call_failures)}


if __name__ == "__main__":
    print(json.dumps(asyncio.run(run_phase3()), indent=2))
