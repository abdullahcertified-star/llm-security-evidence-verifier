"""Exploratory Second-Model Evaluation on Phase 4 (n=120 x 3 trials).

Runs llama3.2:3b (Q4, via Ollama 127.0.0.1:11434) using the exact same prompts,
seeds [42, 43, 44], and frozen Verifier v2.5 as Phase 4.
Reported separately as an EXPLORATORY cross-model generalization check.
"""

from __future__ import annotations

import asyncio
import json
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

import httpx

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from coordinator.schema import AgentFinding, AgentResponse
from coordinator.verifier_v2_5 import (
    TAXONOMY_GUIDANCE_V2_5,
    LanguageAwareVerifierV2_5,
    normalize_category_v2_5,
)
from experiments.research_phase1.run_experiments import _compute_case_confusion
from experiments.research_phase2_external.run_phase2 import _ci95, _summarize_trial
from experiments.research_phase4.run_phase4 import _run_verifier
from mcp_server.llm_client import clean_model_output
from mcp_server.prompts import SYSTEM_PROMPT, build_structured_analysis_prompt
from scanners.models import ScanReport
from scanners.runner import run_bandit

P4_DIR = PROJECT_ROOT / "experiments" / "research_phase4"
P23_DIR = Path(__file__).resolve().parent
MANIFEST_PATH = P4_DIR / "phase4_dataset_manifest.json"
RAW_OUT = P23_DIR / "exploratory_llama32_phase4_raw.json"
SUM_OUT = P23_DIR / "exploratory_llama32_phase4_summary.json"
SEEDS = [42, 43, 44]
OLLAMA_URL = "http://127.0.0.1:11434/v1/chat/completions"
MODEL_NAME = "llama3.2:3b"
_REFUSAL_MARKERS = ("cannot assist", "i cannot", "i'm unable", "against my guidelines", "not able to help")


async def _call_ollama(
    client: httpx.AsyncClient,
    code: str,
    language: str,
    file_path: str,
    task_id: str,
    temperature: float,
    seed: int,
    role_note: str = "",
) -> dict[str, Any]:
    prompt = build_structured_analysis_prompt(
        task_type="code_review",
        code=code,
        language=language,
        finding=f"File path: {file_path}\n{role_note}".strip(),
    )
    payload = {
        "model": MODEL_NAME,
        "stream": False,
        "temperature": temperature,
        "seed": seed,
        "max_tokens": 1024,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
    }
    t0 = time.perf_counter()
    try:
        resp = await client.post(OLLAMA_URL, json=payload)
        elapsed = time.perf_counter() - t0
        if resp.status_code != 200:
            return {"ok": False, "error": f"HTTP {resp.status_code}: {resp.text[:200]}", "elapsed": elapsed, "tokens": 0, "refused": False}
        data = resp.json()
        total_tokens = int((data.get("usage") or {}).get("total_tokens", 0))
        raw = data["choices"][0]["message"].get("content") or ""
        cleaned = clean_model_output(raw, json_mode=True)
        parsed = json.loads(cleaned)
        parsed["agent_id"] = f"ollama:{MODEL_NAME}"
        parsed["task_id"] = task_id
        parsed["task_type"] = "code_review"
        parsed.setdefault("execution_status", "success")
        cwe_coerced = 0
        for f in parsed.get("findings") or []:
            if isinstance(f, dict) and isinstance(f.get("cwe"), int):
                f["cwe"] = f"CWE-{f['cwe']}"
                cwe_coerced += 1
        validated = AgentResponse.model_validate(parsed)
        blob = " ".join(validated.limitations + validated.evidence + [validated.suggested_fix]).lower()
        refused = any(m in blob for m in _REFUSAL_MARKERS) and len(validated.findings) == 0
        return {"ok": True, "response": validated, "elapsed": elapsed, "tokens": total_tokens, "refused": refused, "cwe_coerced": cwe_coerced}
    except Exception as exc:
        return {"ok": False, "error": str(exc), "elapsed": time.perf_counter() - t0, "tokens": 0, "refused": False}


async def run_exploratory() -> dict[str, Any]:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    cases = manifest["cases"]
    dataset_dir = P4_DIR / "phase4_dataset"

    bandit_report = ScanReport(target=str(dataset_dir))
    run_bandit(dataset_dir, bandit_report)
    v25_full = LanguageAwareVerifierV2_5(PROJECT_ROOT, enable_source_to_sink=True, enable_evidence_fallback=True)

    cfgs = ["A_llama32_only", "B_llama32_conventional", "C_llama32_v2_5"]
    raw_trials: dict[str, list[dict[str, Any]]] = {c: [] for c in cfgs}
    llm_failures: list[dict[str, Any]] = []

    t_start = time.perf_counter()
    async with httpx.AsyncClient(timeout=httpx.Timeout(120.0, connect=5.0)) as client:
        for t_idx, seed in enumerate(SEEDS, start=1):
            print(f"=== Exploratory {MODEL_NAME} Trial {t_idx}/{len(SEEDS)} (seed={seed}) ===", flush=True)
            m_cases: dict[str, list[dict[str, Any]]] = {c: [] for c in cfgs}

            for idx, case in enumerate(cases, start=1):
                if idx % 20 == 0:
                    print(f"  Trial {t_idx}: processed {idx}/{len(cases)} cases ({time.perf_counter() - t_start:.1f}s elapsed)...", flush=True)
                cid = case["case_id"]
                lang = case["language"]
                repo = case["source_repo"]
                rel_path = case["file_path"]
                abs_path = PROJECT_ROOT / rel_path
                code = abs_path.read_text(encoding="utf-8")
                gt = {normalize_category_v2_5(g) for g in case["ground_truth"]}

                p1 = await _call_ollama(client, code, lang, rel_path, f"{cid}-t{t_idx}-p1", temperature=0.2, seed=seed, role_note=TAXONOMY_GUIDANCE_V2_5)
                p2 = await _call_ollama(client, code, lang, rel_path, f"{cid}-t{t_idx}-p2", temperature=0.6, seed=seed + 100, role_note=f"Independent second reviewer: be conservative and report only concrete vulnerabilities.\n{TAXONOMY_GUIDANCE_V2_5}")

                for pname, pres in (("pass1", p1), ("pass2", p2)):
                    if not pres.get("ok") or pres.get("refused"):
                        llm_failures.append({"trial": t_idx, "seed": seed, "case_id": cid, "pass": pname, "error": pres.get("error", ""), "refused": pres.get("refused", False)})

                raw_findings: list[AgentFinding] = []
                if p1["ok"]:
                    raw_findings.extend(p1["response"].findings)
                if p2["ok"]:
                    raw_findings.extend(p2["response"].findings)
                p1_len = len(p1["response"].findings) if p1["ok"] else 0

                a_pred = {normalize_category_v2_5(f.category) for f in p1["response"].findings} if p1["ok"] else set()
                tp, fp, fn, tn = _compute_case_confusion(a_pred, gt)
                m_cases["A_llama32_only"].append({"case_id": cid, "language": lang, "repo": repo, "pred": sorted(a_pred), "gt": sorted(gt), "tp": tp, "fp": fp, "fn": fn, "tn": tn, "raw_findings": [f.model_dump() for f in p1["response"].findings] if p1["ok"] else [], "elapsed": p1["elapsed"], "tokens": p1["tokens"]})

                b_pred = {normalize_category_v2_5(f.category) for f in raw_findings}
                tp, fp, fn, tn = _compute_case_confusion(b_pred, gt)
                m_cases["B_llama32_conventional"].append({"case_id": cid, "language": lang, "repo": repo, "pred": sorted(b_pred), "gt": sorted(gt), "tp": tp, "fp": fp, "fn": fn, "tn": tn, "raw_findings": [f.model_dump() for f in raw_findings], "elapsed": p1["elapsed"] + p2["elapsed"], "tokens": p1["tokens"] + p2["tokens"]})

                tc0 = time.perf_counter()
                c_pred, c_decs, c_cnt = _run_verifier(v25_full, raw_findings, p1_len, abs_path, bandit_report.findings)
                tc_el = time.perf_counter() - tc0
                tp, fp, fn, tn = _compute_case_confusion(c_pred, gt)
                m_cases["C_llama32_v2_5"].append({"case_id": cid, "language": lang, "repo": repo, "pred": sorted(c_pred), "gt": sorted(gt), "tp": tp, "fp": fp, "fn": fn, "tn": tn, "status_counts": c_cnt, "decisions": c_decs, "elapsed": p1["elapsed"] + p2["elapsed"] + tc_el, "tokens": p1["tokens"] + p2["tokens"]})

            for cn in cfgs:
                raw_trials[cn].append({"trial": t_idx, "seed": seed, "summary": _summarize_trial(m_cases[cn]), "cases": m_cases[cn]})
            RAW_OUT.write_text(json.dumps({"model": MODEL_NAME, "seeds": SEEDS, "completed_trials": t_idx, "llm_failures_count": len(llm_failures), "llm_failures": llm_failures, "trials": raw_trials}, indent=2), encoding="utf-8")

    raw_payload = {
        "model": MODEL_NAME,
        "seeds": SEEDS,
        "total_cases": len(cases),
        "total_wall_sec": round(time.perf_counter() - t_start, 2),
        "llm_failures_count": len(llm_failures),
        "llm_failures": llm_failures,
        "trials": raw_trials,
    }
    RAW_OUT.write_text(json.dumps(raw_payload, indent=2), encoding="utf-8")

    summary: dict[str, Any] = {"model": MODEL_NAME, "total_wall_sec": raw_payload["total_wall_sec"], "llm_failures_count": len(llm_failures), "configs": {}}
    for cn in cfgs:
        ts = [t["summary"] for t in raw_trials[cn]]
        by_case: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for t in raw_trials[cn]:
            for c in t["cases"]:
                by_case[c["case_id"]].append(c)
        clean_any = sum(1 for lst in by_case.values() if not lst[0]["gt"] and any(c["fp"] > 0 for c in lst))
        clean_n = sum(1 for lst in by_case.values() if not lst[0]["gt"])
        summary["configs"][cn] = {
            "precision": _ci95([x["precision"] for x in ts]),
            "recall": _ci95([x["recall"] for x in ts]),
            "f1": _ci95([x["f1"] for x in ts]),
            "clean_case_fpr": _ci95([x["clean_case_fpr"] for x in ts]),
            "clean_any_fp": f"{clean_any}/{clean_n} ({round(clean_any / max(1, clean_n), 4)})",
            "total_tp": sum(x["tp"] for x in ts),
            "total_fp": sum(x["fp"] for x in ts),
            "total_fn": sum(x["fn"] for x in ts),
            "total_tn": sum(x["tn"] for x in ts),
        }
    SUM_OUT.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("\n=== EXPLORATORY SUMMARY ===")
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    asyncio.run(run_exploratory())
