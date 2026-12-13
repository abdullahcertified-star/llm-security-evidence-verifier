"""Phase 23 Step 1: Confidence-Interval & Repeated-Trial Dependence Audit.

Audits all CIs across Phase 3 (n=40, 3 trials = 120 obs) and Phase 4 (n=120, 3 trials = 360 obs):
1. Trial-level t-CIs (n=3 seeds, df=2) -> captures seed/sampling variance only, NOT case-sampling variance.
2. Pooled observation-level Wilson CIs (3*N file-trials) -> violates independence across 3 trials of same file.
3. Unique-file Wilson CIs (N unique files, under majority >=2/3 and any-trial >=1/3 rules) -> valid file-level inference.
4. Unique-file t-CIs on per-file 3-trial means (N unique files) -> valid file-level inference for continuous trial-mean metrics.
"""

from __future__ import annotations

import json
import math
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent.parent
P3_RAW = ROOT / "experiments" / "research_phase3" / "phase3_raw_results.json"
P4_RAW = ROOT / "experiments" / "research_phase4" / "phase4_raw_results.json"
P4_ABL = ROOT / "experiments" / "research_phase4" / "phase4_ablation_results.json"
OUT_JSON = ROOT / "experiments" / "research_phase23" / "phase23_ci_audit.json"


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float, float]:
    if n == 0:
        return (0.0, 0.0, 0.0)
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return (round(p, 4), round(max(0.0, center - half), 4), round(min(1.0, center + half), 4))


def t_ci95(vals: list[float], clamp_unit: bool = True) -> dict[str, float]:
    n = len(vals)
    m = statistics.mean(vals)
    sd = statistics.stdev(vals) if n > 1 else 0.0
    if n == 3:
        t_crit = 4.30265
    elif n <= 30:
        t_crit = 2.045
    elif n <= 60:
        t_crit = 2.000
    elif n <= 120:
        t_crit = 1.980
    else:
        t_crit = 1.960
    half = t_crit * sd / math.sqrt(n) if n > 1 else 0.0
    lo, hi = m - half, m + half
    if clamp_unit:
        lo, hi = max(0.0, lo), min(1.0, hi)
    return {"mean": round(m, 4), "std": round(sd, 4), "ci95_low": round(lo, 4), "ci95_high": round(hi, 4)}


def audit_trials(trials_dict: dict[str, list[dict[str, Any]]], label: str) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for cfg, trials in trials_dict.items():
        by_case: dict[str, list[dict[str, Any]]] = defaultdict(list)
        trial_metrics: list[dict[str, float]] = []
        tot_tp = tot_fp = tot_fn = tot_clean_fp_obs = tot_clean_obs = 0
        for t in trials:
            cases = t["cases"]
            tp = sum(c["tp"] for c in cases)
            fp = sum(c["fp"] for c in cases)
            fn = sum(c["fn"] for c in cases)
            clean = [c for c in cases if not c["gt"]]
            cfp = sum(1 for c in clean if c["fp"] > 0)
            tot_tp += tp
            tot_fp += fp
            tot_fn += fn
            tot_clean_fp_obs += cfp
            tot_clean_obs += len(clean)
            prec = tp / max(1, tp + fp)
            rec = tp / max(1, tp + fn)
            f1 = 2 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0.0
            trial_metrics.append({
                "precision": prec,
                "recall": rec,
                "f1": f1,
                "clean_case_fpr": cfp / max(1, len(clean)),
            })
            for c in cases:
                by_case[c["case_id"]].append(c)

        # Unique-file binary rules (majority >=2/3 and any-trial >=1/3)
        clean_cases = {cid: lst for cid, lst in by_case.items() if not lst[0]["gt"]}
        vuln_cases = {cid: lst for cid, lst in by_case.items() if lst[0]["gt"]}

        clean_any = sum(1 for lst in clean_cases.values() if any(c["fp"] > 0 for c in lst))
        clean_maj = sum(1 for lst in clean_cases.values() if sum(1 for c in lst if c["fp"] > 0) >= 2)

        vuln_any = sum(1 for lst in vuln_cases.values() if any(c["tp"] > 0 for c in lst))
        vuln_maj = sum(1 for lst in vuln_cases.values() if sum(1 for c in lst if c["tp"] > 0) >= 2)

        # Unique-file t-CI on 3-trial means
        file_rec_means = [statistics.mean(c["tp"] / max(1, c["tp"] + c["fn"]) for c in lst) for lst in vuln_cases.values()]
        file_clean_fp_means = [statistics.mean(1.0 if c["fp"] > 0 else 0.0 for c in lst) for lst in clean_cases.values()]

        out[cfg] = {
            "trial_level_t_ci_n3_seed_only": {
                k: t_ci95([tm[k] for tm in trial_metrics]) for k in ("precision", "recall", "f1", "clean_case_fpr")
            },
            "pooled_obs_wilson_INDEPENDENT_VIOLATION": {
                "precision": wilson_ci(tot_tp, tot_tp + tot_fp),
                "recall": wilson_ci(tot_tp, tot_tp + tot_fn),
                "clean_case_fpr": wilson_ci(tot_clean_fp_obs, tot_clean_obs),
            },
            "unique_file_wilson_valid": {
                "clean_any_fp": {"k": clean_any, "n": len(clean_cases), "wilson": wilson_ci(clean_any, len(clean_cases))},
                "clean_maj2of3_fp": {"k": clean_maj, "n": len(clean_cases), "wilson": wilson_ci(clean_maj, len(clean_cases))},
                "vuln_any_tp": {"k": vuln_any, "n": len(vuln_cases), "wilson": wilson_ci(vuln_any, len(vuln_cases))},
                "vuln_maj2of3_tp": {"k": vuln_maj, "n": len(vuln_cases), "wilson": wilson_ci(vuln_maj, len(vuln_cases))},
            },
            "unique_file_mean_t_ci_valid": {
                "vuln_recall_n": len(vuln_cases),
                "vuln_recall": t_ci95(file_rec_means),
                "clean_fp_n": len(clean_cases),
                "clean_fp": t_ci95(file_clean_fp_means),
            },
        }
    return out


def main() -> None:
    p3 = json.loads(P3_RAW.read_text(encoding="utf-8"))
    p4 = json.loads(P4_RAW.read_text(encoding="utf-8"))
    p4_abl = json.loads(P4_ABL.read_text(encoding="utf-8"))

    res = {
        "phase3_main": audit_trials(p3["trials"], "phase3"),
        "phase4_main": audit_trials(p4["trials"], "phase4"),
        "phase4_ablation": audit_trials(p4_abl["trials"], "phase4_ablation"),
    }
    OUT_JSON.write_text(json.dumps(res, indent=2), encoding="utf-8")

    print("=== PHASE 23 CI & REPEATED-TRIAL DEPENDENCE AUDIT ===")
    for phase_name, pdata in res.items():
        print(f"\n--- {phase_name} ---")
        for cfg, d in pdata.items():
            tl = d["trial_level_t_ci_n3_seed_only"]
            uf = d["unique_file_wilson_valid"]
            um = d["unique_file_mean_t_ci_valid"]
            print(
                f"  {cfg}: "
                f"Trial-level(n=3) F1={tl['f1']['mean']} [{tl['f1']['ci95_low']}, {tl['f1']['ci95_high']}] "
                f"P={tl['precision']['mean']} [{tl['precision']['ci95_low']}, {tl['precision']['ci95_high']}] "
                f"R={tl['recall']['mean']} [{tl['recall']['ci95_low']}, {tl['recall']['ci95_high']}] "
                f"CleanFPR={tl['clean_case_fpr']['mean']} [{tl['clean_case_fpr']['ci95_low']}, {tl['clean_case_fpr']['ci95_high']}]"
            )
            print(
                f"    Unique-file Wilson: "
                f"CleanAnyFP={uf['clean_any_fp']['k']}/{uf['clean_any_fp']['n']} {uf['clean_any_fp']['wilson']}, "
                f"CleanMajFP={uf['clean_maj2of3_fp']['k']}/{uf['clean_maj2of3_fp']['n']} {uf['clean_maj2of3_fp']['wilson']}, "
                f"VulnMajTP={uf['vuln_maj2of3_tp']['k']}/{uf['vuln_maj2of3_tp']['n']} {uf['vuln_maj2of3_tp']['wilson']}"
            )
            print(
                f"    Unique-file Mean t-CI: "
                f"VulnRecall(n={um['vuln_recall_n']})={um['vuln_recall']['mean']} [{um['vuln_recall']['ci95_low']}, {um['vuln_recall']['ci95_high']}], "
                f"CleanFP(n={um['clean_fp_n']})={um['clean_fp']['mean']} [{um['clean_fp']['ci95_low']}, {um['clean_fp']['ci95_high']}]"
            )


if __name__ == "__main__":
    main()
