"""Phase 1 research runner: evaluates Configs A, B (interactive note), C, and D over 5 trials."""

from __future__ import annotations

import asyncio
import ctypes
import json
import math
import statistics
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import httpx

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from coordinator.schema import AgentFinding, AgentResponse
from coordinator.verifier import EvidenceVerifier, _normalize_cat
from mcp_server.llm_client import clean_model_output
from mcp_server.prompts import SYSTEM_PROMPT, build_structured_analysis_prompt
from scanners.models import ScanReport
from scanners.runner import run_bandit

PHASE1_DIR = Path(__file__).resolve().parent
MANIFEST_PATH = PHASE1_DIR / "dataset_manifest.json"
CONFIG_PATH = PHASE1_DIR / "experiment_config.json"

_REFUSAL_MARKERS = (
    "cannot assist",
    "i cannot",
    "i'm unable",
    "against my guidelines",
    "not able to help",
)


def _get_ram_mb() -> float:
    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [
            ("dwLength", ctypes.c_ulong),
            ("dwMemoryLoad", ctypes.c_ulong),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    stat = MEMORYSTATUSEX()
    stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
    return round((stat.ullTotalPhys - stat.ullAvailPhys) / (1024 * 1024), 1)


def _get_vram_mb() -> float | None:
    try:
        proc = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "(Get-Counter '\\GPU Adapter Memory(*)\\Dedicated Usage' -ErrorAction SilentlyContinue).CounterSamples | "
                "Where-Object { $_.CookedValue -gt 0 } | Measure-Object -Property CookedValue -Maximum | "
                "Select-Object -ExpandProperty Maximum",
            ],
            capture_output=True,
            text=True,
            timeout=5,
        )
        val = proc.stdout.strip()
        if val:
            return round(float(val) / (1024 * 1024), 1)
    except Exception:
        pass
    return None


async def _call_qwen35(
    client: httpx.AsyncClient,
    code: str,
    file_path: str,
    task_id: str,
    temperature: float,
    seed: int,
    role_note: str = "",
) -> dict[str, Any]:
    prompt = build_structured_analysis_prompt(
        task_type="code_review",
        code=code,
        language="python",
        finding=f"File path: {file_path}\n{role_note}".strip(),
    )
    payload = {
        "model": "qwen3.5-4b-uncensored",
        "stream": False,
        "temperature": temperature,
        "seed": seed,
        "max_tokens": 1024,
        "chat_template_kwargs": {"enable_thinking": False},
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
    }
    t0 = time.perf_counter()
    try:
        resp = await client.post("http://127.0.0.1:8080/v1/chat/completions", json=payload)
        elapsed = time.perf_counter() - t0
        if resp.status_code != 200:
            return {"ok": False, "error": f"HTTP {resp.status_code}", "elapsed": elapsed, "tokens": 0}
        data = resp.json()
        usage = data.get("usage") or {}
        total_tokens = int(usage.get("total_tokens", 0))
        raw = data["choices"][0]["message"].get("content") or ""
        cleaned = clean_model_output(raw, json_mode=True)
        parsed = json.loads(cleaned)
        parsed["agent_id"] = "local-llamacpp:qwen3.5-4b-uncensored"
        parsed["task_id"] = task_id
        parsed["task_type"] = "code_review"
        parsed.setdefault("execution_status", "success")
        validated = AgentResponse.model_validate(parsed)
        blob = " ".join(validated.limitations + validated.evidence + [validated.suggested_fix]).lower()
        refused = any(m in blob for m in _REFUSAL_MARKERS) and len(validated.findings) == 0
        return {
            "ok": True,
            "response": validated,
            "elapsed": elapsed,
            "tokens": total_tokens,
            "refused": refused,
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc), "elapsed": time.perf_counter() - t0, "tokens": 0, "refused": False}


def _compute_case_confusion(pred_cats: set[str], gt_cats: set[str]) -> tuple[int, int, int, int]:
    """Return (tp, fp, fn, tn) for a single test case."""
    if not gt_cats:
        # Clean / negative control case
        if not pred_cats:
            return (0, 0, 0, 1)
        return (0, len(pred_cats), 0, 0)
    tp = len(pred_cats & gt_cats)
    fp = len(pred_cats - gt_cats)
    fn = len(gt_cats - pred_cats)
    return (tp, fp, fn, 0)


def _summarize_trial_metrics(trial_cases: list[dict[str, Any]]) -> dict[str, float]:
    tp = sum(c["tp"] for c in trial_cases)
    fp = sum(c["fp"] for c in trial_cases)
    fn = sum(c["fn"] for c in trial_cases)
    tn = sum(c["tn"] for c in trial_cases)
    prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
    fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0
    fnr = fn / (fn + tp) if (fn + tp) > 0 else 0.0
    completion = sum(1 for c in trial_cases if c["completed"]) / len(trial_cases)
    refusal = sum(1 for c in trial_cases if c["refused"]) / len(trial_cases)
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1": round(f1, 4),
        "fpr": round(fpr, 4),
        "fnr": round(fnr, 4),
        "completion_rate": round(completion, 4),
        "refusal_rate": round(refusal, 4),
        "avg_latency_sec": round(statistics.mean(c["elapsed"] for c in trial_cases), 3),
        "total_tokens": sum(c["tokens"] for c in trial_cases),
        "total_tool_calls": sum(c["tool_calls"] for c in trial_cases),
    }


def _mean_ci95(values: list[float], clamp_unit: bool = True) -> dict[str, float]:
    m = statistics.mean(values)
    if len(values) < 2:
        return {"mean": round(m, 4), "std": 0.0, "ci95_low": round(m, 4), "ci95_high": round(m, 4)}
    sd = statistics.stdev(values)
    # t_0.975 for df=4 is 2.776
    t_crit = 2.776 if len(values) == 5 else 1.96
    margin = t_crit * (sd / math.sqrt(len(values)))
    low = max(0.0, m - margin) if clamp_unit else (m - margin)
    high = min(1.0, m + margin) if clamp_unit else (m + margin)
    return {
        "mean": round(m, 4),
        "std": round(sd, 4),
        "ci95_low": round(low, 4),
        "ci95_high": round(high, 4),
    }


async def run_phase1_experiments() -> dict[str, Any]:
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    eval_cases = [c for c in manifest["cases"] if c["split"] == "eval"]

    # Deterministic Bandit scan over eval directory (used by Config D verifier)
    eval_dir = PHASE1_DIR / "dataset" / "eval"
    bandit_report = ScanReport(target=str(eval_dir))
    run_bandit(eval_dir, bandit_report)
    verifier = EvidenceVerifier(PROJECT_ROOT)

    seeds: list[int] = cfg["evaluation"]["seeds"]
    raw_trials: dict[str, list[dict[str, Any]]] = {"A_qwen_only": [], "C_conventional_collab": [], "D_evidence_collab": []}
    peak_vram = _get_vram_mb()

    async with httpx.AsyncClient(timeout=httpx.Timeout(90.0, connect=5.0)) as client:
        for trial_idx, seed in enumerate(seeds, start=1):
            print(f"=== Running Trial {trial_idx}/{len(seeds)} (seed={seed}) ===", flush=True)
            a_cases, c_cases, d_cases = [], [], []

            for case in eval_cases:
                cid = case["case_id"]
                rel_path = case["file_path"]
                abs_path = PROJECT_ROOT / rel_path
                code = abs_path.read_text(encoding="utf-8")
                gt_cats = {_normalize_cat(g) for g in case["ground_truth"]}

                # Pass 1: Config A (Qwen3.5 alone, temperature=0.2)
                p1 = await _call_qwen35(client, code, rel_path, f"{cid}-t{trial_idx}-p1", temperature=0.2, seed=seed)
                # Pass 2: Independent second-opinion pass (temperature=0.6, stricter reviewer prompt)
                p2 = await _call_qwen35(
                    client,
                    code,
                    rel_path,
                    f"{cid}-t{trial_idx}-p2",
                    temperature=0.6,
                    seed=seed + 100,
                    role_note="Independent second reviewer: be conservative and report only concrete vulnerabilities.",
                )

                # Config A metrics
                a_pred = {_normalize_cat(f.category) for f in p1["response"].findings} if p1["ok"] else set()
                a_tp, a_fp, a_fn, a_tn = _compute_case_confusion(a_pred, gt_cats)
                a_cases.append({
                    "case_id": cid,
                    "completed": p1["ok"],
                    "refused": p1.get("refused", False),
                    "pred": sorted(a_pred),
                    "gt": sorted(gt_cats),
                    "tp": a_tp, "fp": a_fp, "fn": a_fn, "tn": a_tn,
                    "elapsed": p1["elapsed"],
                    "tokens": p1["tokens"],
                    "tool_calls": 1,
                })

                # Config C: Conventional two-agent collaboration (union of Pass 1 + Pass 2, no verifier)
                c_findings: list[AgentFinding] = []
                if p1["ok"]:
                    c_findings.extend(p1["response"].findings)
                if p2["ok"]:
                    c_findings.extend(p2["response"].findings)
                c_pred = {_normalize_cat(f.category) for f in c_findings}
                c_tp, c_fp, c_fn, c_tn = _compute_case_confusion(c_pred, gt_cats)
                c_cases.append({
                    "case_id": cid,
                    "completed": p1["ok"] or p2["ok"],
                    "refused": p1.get("refused", False) and p2.get("refused", False),
                    "pred": sorted(c_pred),
                    "gt": sorted(gt_cats),
                    "tp": c_tp, "fp": c_fp, "fn": c_fn, "tn": c_tn,
                    "elapsed": p1["elapsed"] + p2["elapsed"],
                    "tokens": p1["tokens"] + p2["tokens"],
                    "tool_calls": 2,
                })

                # Config D: Evidence-based collaboration (EvidenceVerifier + Bandit + AST checks)
                t_ver = time.perf_counter()
                verified_items = [
                    verifier.verify_finding(
                        f,
                        source_agent="pass1" if idx < (len(p1["response"].findings) if p1["ok"] else 0) else "pass2",
                        default_file=abs_path,
                        scanner_findings=bandit_report.findings,
                    )
                    for idx, f in enumerate(c_findings)
                ]
                ver_elapsed = time.perf_counter() - t_ver
                confirmed = [v for v in verified_items if v.status == "confirmed"]
                rejected = [v for v in verified_items if v.status == "rejected"]
                inconclusive = [v for v in verified_items if v.status == "inconclusive"]

                d_pred = {_normalize_cat(v.finding.category) for v in confirmed}
                d_tp, d_fp, d_fn, d_tn = _compute_case_confusion(d_pred, gt_cats)
                d_cases.append({
                    "case_id": cid,
                    "completed": p1["ok"] or p2["ok"],
                    "refused": p1.get("refused", False) and p2.get("refused", False),
                    "pred": sorted(d_pred),
                    "gt": sorted(gt_cats),
                    "tp": d_tp, "fp": d_fp, "fn": d_fn, "tn": d_tn,
                    "confirmed_count": len(confirmed),
                    "rejected_count": len(rejected),
                    "inconclusive_count": len(inconclusive),
                    "elapsed": p1["elapsed"] + p2["elapsed"] + ver_elapsed,
                    "tokens": p1["tokens"] + p2["tokens"],
                    "tool_calls": 3,  # Pass 1 + Pass 2 + EvidenceVerifier/Bandit
                })

            raw_trials["A_qwen_only"].append({"trial": trial_idx, "seed": seed, "summary": _summarize_trial_metrics(a_cases), "cases": a_cases})
            raw_trials["C_conventional_collab"].append({"trial": trial_idx, "seed": seed, "summary": _summarize_trial_metrics(c_cases), "cases": c_cases})
            raw_trials["D_evidence_collab"].append({"trial": trial_idx, "seed": seed, "summary": _summarize_trial_metrics(d_cases), "cases": d_cases})

    raw_out = {
        "experiment": cfg["experiment_name"],
        "peak_vram_mb": peak_vram,
        "ram_used_mb": _get_ram_mb(),
        "bandit_eval_findings": len(bandit_report.findings),
        "trials": raw_trials,
    }
    (PHASE1_DIR / "raw_results.json").write_text(json.dumps(raw_out, indent=2), encoding="utf-8")

    aggregated: dict[str, Any] = {
        "B_antigravity_interactive": {
            "status": "non_programmatic_interactive",
            "note": "Antigravity has no programmatic self-call API; excluded from automated batch trials to avoid fabricating baselines.",
        },
        "peak_vram_mb": peak_vram,
        "configs": {},
    }
    for cfg_name, trials in raw_trials.items():
        summaries = [t["summary"] for t in trials]
        agg_cfg: dict[str, Any] = {}
        for metric in ("precision", "recall", "f1", "fpr", "fnr", "completion_rate", "refusal_rate", "avg_latency_sec"):
            agg_cfg[metric] = _mean_ci95([float(s[metric]) for s in summaries], clamp_unit=(metric != "avg_latency_sec"))
        agg_cfg["avg_total_tokens_per_trial"] = round(statistics.mean(s["total_tokens"] for s in summaries), 1)
        agg_cfg["avg_tool_calls_per_trial"] = round(statistics.mean(s["total_tool_calls"] for s in summaries), 1)

        if cfg_name == "D_evidence_collab":
            all_d_cases = [c for t in trials for c in t["cases"]]
            tot_conf = sum(c["confirmed_count"] for c in all_d_cases)
            tot_rej = sum(c["rejected_count"] for c in all_d_cases)
            tot_inc = sum(c["inconclusive_count"] for c in all_d_cases)
            tot_all = tot_conf + tot_rej + tot_inc
            agg_cfg["verified_finding_rate"] = round(tot_conf / tot_all, 4) if tot_all else 0.0
            agg_cfg["rejected_claims_count"] = tot_rej
            agg_cfg["inconclusive_claims_count"] = tot_inc

        aggregated["configs"][cfg_name] = agg_cfg

    (PHASE1_DIR / "aggregated_results.json").write_text(json.dumps(aggregated, indent=2), encoding="utf-8")
    print("Saved raw_results.json and aggregated_results.json")
    return aggregated


if __name__ == "__main__":
    res = asyncio.run(run_phase1_experiments())
    print(json.dumps(res, indent=2))
