"""Phase 4 Evaluation & Ablation Runner (120 cases x 3 trials, frozen Verifier v2.5)."""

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
from coordinator.verifier_v2_5 import (
    TAXONOMY_GUIDANCE_V2_5,
    LanguageAwareVerifierV2_5,
    normalize_category_v2_5,
)
from coordinator.verifier_v2_5.python_engine import _BANDIT_RULE_TO_CAT, _INFORMATIONAL_BANDIT_RULES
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

P4_DIR = Path(__file__).resolve().parent
MANIFEST_PATH = P4_DIR / "phase4_dataset_manifest.json"
RUN_MANIFEST_PATH = P4_DIR / "phase4_run_manifest.json"
SEEDS = [42, 43, 44]


def _run_verifier(v: Any, raw_findings: list[AgentFinding], p1_len: int, abs_path: Path, sf: list[Any] | None) -> tuple[set[str], list[dict[str, Any]], dict[str, int]]:
    items = [v.verify_finding(f, "pass1" if i < p1_len else "pass2", default_file=abs_path, scanner_findings=sf) for i, f in enumerate(raw_findings)]
    preds = {normalize_category_v2_5(item.finding.category) for item in items if item.status == "confirmed"}
    return preds, [item.model_dump() for item in items], dict(Counter(item.status for item in items))


def _verify_bandit_only(raw_findings: list[AgentFinding], p1_len: int, abs_path: Path, bandit_findings: list[Any]) -> tuple[set[str], list[dict[str, Any]], dict[str, int]]:
    decisions: list[dict[str, Any]] = []
    confirmed: set[str] = set()
    counts: Counter[str] = Counter()
    lang = "python" if abs_path.suffix == ".py" else "javascript"
    for i, f in enumerate(raw_findings):
        nc = normalize_category_v2_5(f.category)
        if lang != "python":
            st, ln, rsn = "inconclusive", f.line, "Bandit-only: no JS rules."
        else:
            allowed = _BANDIT_RULE_TO_CAT.get(nc, set())
            hits = [s.line for s in bandit_findings if Path(s.file_path).resolve() == abs_path.resolve() and s.rule_id not in _INFORMATIONAL_BANDIT_RULES and s.severity in {"medium", "high", "critical"} and s.rule_id in allowed]
            if hits and (f.line == 0 or any(abs(h - f.line) <= 5 for h in hits)):
                st, ln, rsn = "confirmed", (f.line if f.line > 0 else hits[0]), "Confirmed via Bandit-only."
                confirmed.add(nc)
            else:
                st, ln, rsn = "inconclusive", f.line, "Bandit-only: no matching rule."
        counts[st] += 1
        decisions.append({"finding": f.model_dump(), "source_agent": "pass1" if i < p1_len else "pass2", "language": lang, "status": st, "resolved_line": ln, "reasons": [rsn]})
    return confirmed, decisions, dict(counts)


async def run_phase4() -> dict[str, Any]:
    rm = json.loads(RUN_MANIFEST_PATH.read_text(encoding="utf-8"))
    if not rm.get("preflight_passed"):
        raise RuntimeError("Preflight did not pass.")
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    cases = manifest["cases"]
    dataset_dir = P4_DIR / "phase4_dataset"

    bandit_report = ScanReport(target=str(dataset_dir))
    run_bandit(dataset_dir, bandit_report)

    v25_full = LanguageAwareVerifierV2_5(PROJECT_ROOT, enable_source_to_sink=True, enable_evidence_fallback=True)
    v25_nos2s = LanguageAwareVerifierV2_5(PROJECT_ROOT, enable_source_to_sink=False, enable_evidence_fallback=True)
    v25_noev = LanguageAwareVerifierV2_5(PROJECT_ROOT, enable_source_to_sink=True, enable_evidence_fallback=False)

    main_cfgs = ["A_qwen_only", "B_conventional_collab", "C_qwen_v2_5"]
    abl_cfgs = ["V2_5_full", "V2_5_ast_only", "V2_5_bandit_only", "V2_5_no_source_to_sink", "V2_5_no_evidence_fallback"]
    raw_trials: dict[str, list[dict[str, Any]]] = {c: [] for c in main_cfgs}
    abl_trials: dict[str, list[dict[str, Any]]] = {c: [] for c in abl_cfgs}
    llm_failures: list[dict[str, Any]] = []
    peak_vram = _get_vram_mb()

    async with httpx.AsyncClient(timeout=httpx.Timeout(90.0, connect=5.0)) as client:
        for t_idx, seed in enumerate(SEEDS, start=1):
            print(f"=== Phase 4 Trial {t_idx}/{len(SEEDS)} (seed={seed}) ===", flush=True)
            m_cases: dict[str, list[dict[str, Any]]] = {c: [] for c in main_cfgs}
            a_cases: dict[str, list[dict[str, Any]]] = {c: [] for c in abl_cfgs}

            for idx, case in enumerate(cases, start=1):
                if idx % 20 == 0:
                    print(f"  Trial {t_idx}: processed {idx}/{len(cases)} cases...", flush=True)
                cid = case["case_id"]
                lang = case["language"]
                repo = case["source_repo"]
                rel_path = case["file_path"]
                abs_path = PROJECT_ROOT / rel_path
                code = abs_path.read_text(encoding="utf-8")
                gt = {normalize_category_v2_5(g) for g in case["ground_truth"]}

                p1 = await _call_qwen35_lang(client, code, lang, rel_path, f"{cid}-t{t_idx}-p1", temperature=0.2, seed=seed, role_note=TAXONOMY_GUIDANCE_V2_5)
                p2 = await _call_qwen35_lang(client, code, lang, rel_path, f"{cid}-t{t_idx}-p2", temperature=0.6, seed=seed + 100, role_note=f"Independent second reviewer: be conservative and report only concrete vulnerabilities.\n{TAXONOMY_GUIDANCE_V2_5}")

                for pname, pres in (("pass1", p1), ("pass2", p2)):
                    if not pres.get("ok") or pres.get("refused"):
                        llm_failures.append({"trial": t_idx, "seed": seed, "case_id": cid, "pass": pname, "error": pres.get("error", ""), "refused": pres.get("refused", False)})

                raw_findings: list[AgentFinding] = []
                if p1["ok"]:
                    raw_findings.extend(p1["response"].findings)
                if p2["ok"]:
                    raw_findings.extend(p2["response"].findings)
                p1_len = len(p1["response"].findings) if p1["ok"] else 0

                # A
                a_pred = {normalize_category_v2_5(f.category) for f in p1["response"].findings} if p1["ok"] else set()
                tp, fp, fn, tn = _compute_case_confusion(a_pred, gt)
                m_cases["A_qwen_only"].append({"case_id": cid, "language": lang, "repo": repo, "pred": sorted(a_pred), "gt": sorted(gt), "tp": tp, "fp": fp, "fn": fn, "tn": tn, "raw_findings": [f.model_dump() for f in p1["response"].findings] if p1["ok"] else [], "elapsed": p1["elapsed"], "tokens": p1["tokens"]})

                # B
                b_pred = {normalize_category_v2_5(f.category) for f in raw_findings}
                tp, fp, fn, tn = _compute_case_confusion(b_pred, gt)
                m_cases["B_conventional_collab"].append({"case_id": cid, "language": lang, "repo": repo, "pred": sorted(b_pred), "gt": sorted(gt), "tp": tp, "fp": fp, "fn": fn, "tn": tn, "raw_findings": [f.model_dump() for f in raw_findings], "elapsed": p1["elapsed"] + p2["elapsed"], "tokens": p1["tokens"] + p2["tokens"]})

                # C: Qwen + Verifier v2.5
                tc0 = time.perf_counter()
                c_pred, c_decs, c_cnt = _run_verifier(v25_full, raw_findings, p1_len, abs_path, bandit_report.findings)
                tc_el = time.perf_counter() - tc0
                tp, fp, fn, tn = _compute_case_confusion(c_pred, gt)
                c_entry = {"case_id": cid, "language": lang, "repo": repo, "pred": sorted(c_pred), "gt": sorted(gt), "tp": tp, "fp": fp, "fn": fn, "tn": tn, "status_counts": c_cnt, "decisions": c_decs, "elapsed": p1["elapsed"] + p2["elapsed"] + tc_el, "tokens": p1["tokens"] + p2["tokens"]}
                m_cases["C_qwen_v2_5"].append(c_entry)
                a_cases["V2_5_full"].append(c_entry)

                # Remaining 4 ablations
                for ab_n, fn_call in (
                    ("V2_5_ast_only", lambda: _run_verifier(v25_full, raw_findings, p1_len, abs_path, None)),
                    ("V2_5_bandit_only", lambda: _verify_bandit_only(raw_findings, p1_len, abs_path, bandit_report.findings)),
                    ("V2_5_no_source_to_sink", lambda: _run_verifier(v25_nos2s, raw_findings, p1_len, abs_path, bandit_report.findings)),
                    ("V2_5_no_evidence_fallback", lambda: _run_verifier(v25_noev, raw_findings, p1_len, abs_path, bandit_report.findings)),
                ):
                    t0 = time.perf_counter()
                    ap, ad, ac = fn_call()
                    ae = time.perf_counter() - t0
                    tp, fp, fn, tn = _compute_case_confusion(ap, gt)
                    a_cases[ab_n].append({"case_id": cid, "language": lang, "repo": repo, "pred": sorted(ap), "gt": sorted(gt), "tp": tp, "fp": fp, "fn": fn, "tn": tn, "status_counts": ac, "decisions": ad, "elapsed": p1["elapsed"] + p2["elapsed"] + ae, "tokens": p1["tokens"] + p2["tokens"]})

            for cn in main_cfgs:
                raw_trials[cn].append({"trial": t_idx, "seed": seed, "summary": _summarize_trial(m_cases[cn]), "cases": m_cases[cn]})
            for an in abl_cfgs:
                abl_trials[an].append({"trial": t_idx, "seed": seed, "summary": _summarize_trial(a_cases[an]), "cases": a_cases[an]})

    (P4_DIR / "phase4_raw_results.json").write_text(json.dumps({"experiment": rm["phase"], "git_commits": rm["git_commits"], "model": rm["model"], "seeds": SEEDS, "peak_vram_mb": peak_vram, "ram_used_mb": _get_ram_mb(), "bandit_findings": len(bandit_report.findings), "llm_call_failures": llm_failures, "trials": raw_trials}, indent=2), encoding="utf-8")

    def _agg(tdict: dict[str, list[dict[str, Any]]]) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any]]:
        cfgs_o, lang_o, repo_o = {}, {}, {}
        cat_hits: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(list))
        for cn, trials in tdict.items():
            sums = [t["summary"] for t in trials]
            co: dict[str, Any] = {m: _ci95([float(s[m]) for s in sums], clamp_unit=(m != "avg_latency_sec")) for m in ("precision", "recall", "f1", "clean_case_fpr", "fnr", "avg_latency_sec")}
            co["avg_vuln_extra_fp_per_trial"] = round(statistics.mean(s["vuln_extra_fp"] for s in sums), 2)
            co["avg_total_tokens_per_trial"] = round(statistics.mean(s["total_tokens"] for s in sums), 1)
            cfgs_o[cn] = co
            lmap: dict[str, list[dict[str, Any]]] = defaultdict(list)
            rmap: dict[str, list[dict[str, Any]]] = defaultdict(list)
            for t in trials:
                for c in t["cases"]:
                    lmap[c["language"]].append(c)
                    rmap[c["repo"]].append(c)
                    for g in c["gt"]:
                        cat_hits[g][cn].append(1 if g in c["pred"] else 0)
            lang_o[cn] = {lg: {"precision": round(sum(c["tp"] for c in lst) / max(1, sum(c["tp"] + c["fp"] for c in lst)), 4), "recall": round(sum(c["tp"] for c in lst) / max(1, sum(c["tp"] + c["fn"] for c in lst)), 4), "clean_case_fpr": round(sum(1 for c in lst if not c["gt"] and c["fp"] > 0) / max(1, sum(1 for c in lst if not c["gt"])), 4)} for lg, lst in lmap.items()}
            repo_o[cn] = {rp: {"cases": len(lst) // 3, "precision": round(sum(c["tp"] for c in lst) / max(1, sum(c["tp"] + c["fp"] for c in lst)), 4), "recall": round(sum(c["tp"] for c in lst) / max(1, sum(c["tp"] + c["fn"] for c in lst)), 4), "clean_case_fpr": round(sum(1 for c in lst if not c["gt"] and c["fp"] > 0) / max(1, sum(1 for c in lst if not c["gt"])), 4)} for rp, lst in sorted(rmap.items())}
        cat_o = {cat: {cn: round(sum(v) / len(v), 4) for cn, v in m.items()} for cat, m in sorted(cat_hits.items())}
        return cfgs_o, lang_o, repo_o, cat_o

    ma, ml, mr, mc = _agg(raw_trials)
    (P4_DIR / "phase4_aggregated_metrics.json").write_text(json.dumps({"peak_vram_mb": peak_vram, "configs": ma}, indent=2), encoding="utf-8")
    (P4_DIR / "phase4_per_language_metrics.json").write_text(json.dumps(ml, indent=2), encoding="utf-8")
    (P4_DIR / "phase4_per_repository_metrics.json").write_text(json.dumps(mr, indent=2), encoding="utf-8")
    (P4_DIR / "phase4_per_category_metrics.json").write_text(json.dumps(mc, indent=2), encoding="utf-8")

    aa, al, ar, ac = _agg(abl_trials)
    (P4_DIR / "phase4_ablation_results.json").write_text(json.dumps({"configs": aa, "per_language": al, "per_category_recall": ac, "trials": abl_trials}, indent=2), encoding="utf-8")

    with (P4_DIR / "phase4_per_case_results.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["config", "trial", "seed", "case_id", "language", "repo", "gt", "pred", "tp", "fp", "fn", "tn", "elapsed_sec", "tokens"])
        for cn, trials in raw_trials.items():
            for t in trials:
                for c in t["cases"]:
                    w.writerow([cn, t["trial"], t["seed"], c["case_id"], c["language"], c["repo"], ";".join(c["gt"]), ";".join(c["pred"]), c["tp"], c["fp"], c["fn"], c["tn"], round(c["elapsed"], 3), c["tokens"]])

    print("Saved all Phase 4 outputs.", flush=True)
    return {"main_configs": ma, "ablation_configs": aa, "llm_failures": len(llm_failures)}


if __name__ == "__main__":
    print(json.dumps(asyncio.run(run_phase4()), indent=2))
