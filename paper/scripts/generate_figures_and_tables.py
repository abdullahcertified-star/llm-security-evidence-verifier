"""Generate publication-quality SVG figures and CSV/Markdown tables from committed Phase 2.5-5 artifacts."""

from __future__ import annotations

import csv
import json
import math
import statistics
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent.parent
PAPER_DIR = ROOT / "paper"
FIG_DIR = PAPER_DIR / "figures"
TAB_DIR = PAPER_DIR / "tables"

P5_INDEP = ROOT / "experiments" / "research_phase5" / "cross_phase_dataset_independence.json"
P5_RECALC = ROOT / "experiments" / "research_phase5" / "phase3_phase4_independent_recalculation.json"
P25_AGG = ROOT / "experiments" / "research_phase2_5" / "phase2_5_aggregated_results.json"
P27_AGG = ROOT / "experiments" / "research_phase2_7" / "phase2_7_aggregated_results.json"
P4_ABL = ROOT / "experiments" / "research_phase4" / "phase4_ablation_results.json"
P4_RAW = ROOT / "experiments" / "research_phase4" / "phase4_raw_results.json"


def _svg_header(w: int, h: int, title: str) -> list[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="Arial, Helvetica, sans-serif">',
        f'  <title>{escape(title)}</title>',
        f'  <rect x="0" y="0" width="{w}" height="{h}" fill="#ffffff"/>',
    ]


def _svg_footer() -> list[str]:
    return ["</svg>"]


def _write_csv_and_md(stem: str, headers: list[str], rows: list[list[str | int | float]], caption: str) -> None:
    csv_path = TAB_DIR / f"{stem}.csv"
    md_path = TAB_DIR / f"{stem}.md"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(headers)
        w.writerows(rows)

    lines = [f"**{caption}**", "", "| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    for r in rows:
        lines.append("| " + " | ".join(str(x) for x in r) + " |")
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def generate_fig1_architecture() -> None:
    w, h = 920, 360
    s = _svg_header(w, h, "Evidence-Grounded Verification Architecture")
    s.append('  <text x="460" y="30" text-anchor="middle" font-size="16" font-weight="bold" fill="#111827">Figure 1: System Architecture and Deterministic Evidence-Verification Workflow</text>')

    boxes = [
        (30, 80, 165, 90, "#eff6ff", "#2563eb", "1. Source Input", ["Single-file Python/JS", "Module (10-50 lines)"]),
        (235, 80, 185, 90, "#fef3c7", "#d97706", "2. Untrusted LLM Proposer", ["Qwen3.5-4B (local)", "Candidate findings + lines"]),
        (460, 60, 215, 130, "#ecfdf5", "#059669", "3. Deterministic Verifier v2.5", ["File & line validation", "Python/JS AST sink + guard", "Source-to-sink tracking", "Guarded Bandit (B-rule map)"]),
        (720, 60, 170, 55, "#dcfce7", "#16a34a", "Confirmed Finding", ["Corroborated & unguarded"]),
        (720, 135, 170, 55, "#f3f4f6", "#6b7280", "Rejected / Inconclusive", ["Guard hit or no sink/rule"]),
    ]
    for x, y, bw, bh, fill, stroke, title, sublines in boxes:
        s.append(f'  <rect x="{x}" y="{y}" width="{bw}" height="{bh}" rx="8" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
        s.append(f'  <text x="{x + bw/2}" y="{y + 24}" text-anchor="middle" font-size="12" font-weight="bold" fill="#111827">{escape(title)}</text>')
        for idx, line in enumerate(sublines):
            s.append(f'  <text x="{x + bw/2}" y="{y + 44 + idx*17}" text-anchor="middle" font-size="11" fill="#374151">{escape(line)}</text>')

    arrows = [
        (195, 125, 235, 125),
        (420, 125, 460, 125),
        (675, 95, 720, 88),
        (675, 155, 720, 162),
    ]
    s.append('  <defs><marker id="arr" markerWidth="8" markerHeight="8" refX="7" refY="3" orient="auto"><path d="M0,0 L8,3 L0,6 Z" fill="#374151"/></marker></defs>')
    for x1, y1, x2, y2 in arrows:
        s.append(f'  <line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#374151" stroke-width="2" marker-end="url(#arr)"/>')

    # Baseline comparison note
    s.append('  <rect x="30" y="225" width="860" height="105" rx="8" fill="#f9fafb" stroke="#d1d5db" stroke-width="1.5"/>')
    s.append('  <text x="50" y="250" font-size="12" font-weight="bold" fill="#111827">Baselines Compared Under Identical Inputs:</text>')
    s.append('  <text x="50" y="272" font-size="11" fill="#374151">• Config A (Qwen Only): Raw Qwen3.5-4B predictions scored directly without deterministic verification.</text>')
    s.append('  <text x="50" y="292" font-size="11" fill="#374151">• Config B (Conventional Multi-Agent Collab): Unverified multi-agent pass/review workflow (amplifies clean-case FPR to 0.9375-0.9583).</text>')
    s.append('  <text x="50" y="312" font-size="11" fill="#374151">• Config C/D (Evidence-Grounded v2.4 / v2.5): Frozen deterministic AST + Guard + Bandit gate (clean-case FPR 0.0000 in P3, 0.0417 in P4).</text>')
    s.extend(_svg_footer())
    (FIG_DIR / "fig1_architecture_workflow.svg").write_text("\n".join(s), encoding="utf-8")


def generate_fig2_progression(indep: dict) -> None:
    w, h = 920, 320
    s = _svg_header(w, h, "Phase-Wise Experimental Progression")
    s.append('  <text x="460" y="30" text-anchor="middle" font-size="16" font-weight="bold" fill="#111827">Figure 2: Phase-Wise Experimental Design and Dataset Progression (302 Total Cases)</text>')

    ps = indep["phase_summaries"]
    phases = [
        ("Phase 1", ps["Phase_1"]["total_cases"], "Baseline discovery"),
        ("Phase 2", ps["Phase_2"]["total_cases"], "v2.0-v2.1 dev"),
        ("Phase 2.1", ps["Phase_2_1"]["total_cases"], "v2.2 dev"),
        ("Phase 2.3", ps["Phase_2_3"]["total_cases"], "v2.2 reg. check"),
        ("Phase 2.5", ps["Phase_2_5"]["total_cases"], "v2.3 ablation"),
        ("Phase 2.6-2.7", ps["Phase_2_6_2_7"]["total_cases"], "v2.4 ablation"),
        ("Phase 2.8-3", ps["Phase_2_8_3"]["total_cases"], "Frozen v2.5 (n=40)"),
        ("Phase 4", ps["Phase_4"]["total_cases"], "Frozen v2.5 (n=120)"),
    ]
    max_n = 120
    base_y = 250
    bar_w = 72
    gap = 32
    start_x = 65
    for idx, (label, n, desc) in enumerate(phases):
        x = start_x + idx * (bar_w + gap)
        bh = int((n / max_n) * 165)
        y = base_y - bh
        color = "#059669" if idx >= 6 else "#3b82f6"
        s.append(f'  <rect x="{x}" y="{y}" width="{bar_w}" height="{bh}" rx="4" fill="{color}"/>')
        s.append(f'  <text x="{x + bar_w/2}" y="{y - 6}" text-anchor="middle" font-size="11" font-weight="bold" fill="#111827">n={n}</text>')
        s.append(f'  <text x="{x + bar_w/2}" y="{base_y + 18}" text-anchor="middle" font-size="11" font-weight="bold" fill="#111827">{escape(label)}</text>')
        s.append(f'  <text x="{x + bar_w/2}" y="{base_y + 34}" text-anchor="middle" font-size="9.5" fill="#4b5563">{escape(desc)}</text>')

    s.append(f'  <line x1="45" y1="{base_y}" x2="890" y2="{base_y}" stroke="#374151" stroke-width="1.5"/>')
    s.extend(_svg_footer())
    (FIG_DIR / "fig2_phase_progression.svg").write_text("\n".join(s), encoding="utf-8")


def _grouped_bar_chart(path: Path, title: str, groups: list[str], series: list[tuple[str, str, list[float]]], y_label: str = "Score (0.0 - 1.0)") -> None:
    w, h = 900, 400
    s = _svg_header(w, h, title)
    s.append(f'  <text x="450" y="30" text-anchor="middle" font-size="15" font-weight="bold" fill="#111827">{escape(title)}</text>')
    margin_l, margin_r, top_y, bot_y = 70, 30, 75, 325
    chart_h = bot_y - top_y
    chart_w = w - margin_l - margin_r

    for tick in [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]:
        yy = bot_y - int(tick * chart_h)
        s.append(f'  <line x1="{margin_l}" y1="{yy}" x2="{w - margin_r}" y2="{yy}" stroke="#e5e7eb" stroke-width="1"/>')
        s.append(f'  <text x="{margin_l - 8}" y="{yy + 4}" text-anchor="end" font-size="11" fill="#4b5563">{tick:.1f}</text>')
    s.append(f'  <line x1="{margin_l}" y1="{bot_y}" x2="{w - margin_r}" y2="{bot_y}" stroke="#374151" stroke-width="1.5"/>')
    s.append(f'  <text x="20" y="{(top_y+bot_y)/2}" text-anchor="middle" font-size="11" fill="#374151" transform="rotate(-90 20 {(top_y+bot_y)/2})">{escape(y_label)}</text>')

    ng = len(groups)
    ns = len(series)
    gw = chart_w / ng
    bw = min(32, (gw * 0.72) / ns)
    for gi, gname in enumerate(groups):
        gx = margin_l + gi * gw + (gw - ns * bw) / 2
        for si, (sname, color, vals) in enumerate(series):
            val = vals[gi]
            bx = gx + si * bw
            bh = int(val * chart_h)
            by = bot_y - bh
            s.append(f'  <rect x="{bx:.1f}" y="{by}" width="{bw-2:.1f}" height="{bh}" fill="{color}" rx="2"/>')
            s.append(f'  <text x="{bx + (bw-2)/2:.1f}" y="{by - 4}" text-anchor="middle" font-size="9" fill="#111827">{val:.2f}</text>')
        s.append(f'  <text x="{margin_l + (gi + 0.5)*gw:.1f}" y="{bot_y + 18}" text-anchor="middle" font-size="11" font-weight="bold" fill="#111827">{escape(gname)}</text>')

    # Legend
    lx = margin_l
    for si, (sname, color, _) in enumerate(series):
        s.append(f'  <rect x="{lx}" y="362" width="12" height="12" fill="{color}" rx="2"/>')
        s.append(f'  <text x="{lx + 16}" y="372" font-size="11" fill="#111827">{escape(sname)}</text>')
        lx += 160

    s.extend(_svg_footer())
    path.write_text("\n".join(s), encoding="utf-8")


def generate_fig3_p3_vs_p4(recalc: dict) -> None:
    p3 = recalc["phase3"]["trial_level"]
    p4 = recalc["phase4"]["trial_level"]
    groups = ["P3: Qwen Only", "P3: Conv Collab", "P3: v2.5", "P4: Qwen Only", "P4: Conv Collab", "P4: v2.5"]
    cfgs = [p3["A_qwen_only"], p3["B_conventional_collab"], p3["D_evidence_v2_5"], p4["A_qwen_only"], p4["B_conventional_collab"], p4["C_qwen_v2_5"]]
    series = [
        ("Precision", "#2563eb", [c["precision"]["mean"] for c in cfgs]),
        ("Recall", "#059669", [c["recall"]["mean"] for c in cfgs]),
        ("F1 Score", "#7c3aed", [c["f1"]["mean"] for c in cfgs]),
        ("Clean-Case FPR", "#dc2626", [c["clean_case_fpr"]["mean"] for c in cfgs]),
    ]
    _grouped_bar_chart(FIG_DIR / "fig3_p3_vs_p4_performance.svg", "Figure 3: Phase 3 (n=40) vs. Phase 4 (n=120) Performance Comparison", groups, series)


def generate_fig4_pr_tradeoff(recalc: dict) -> None:
    p3 = recalc["phase3"]["trial_level"]
    p4 = recalc["phase4"]["trial_level"]
    w, h = 760, 440
    s = _svg_header(w, h, "Precision-Recall Trade-off")
    s.append('  <text x="380" y="30" text-anchor="middle" font-size="15" font-weight="bold" fill="#111827">Figure 4: Precision vs. Recall Trade-Off (Bubble Fill Encodes Clean-Case FPR)</text>')
    ml, mr, ty, by = 80, 40, 65, 370
    cw, ch = w - ml - mr, by - ty

    for tick in [0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]:
        xx = ml + int(((tick - 0.4) / 0.6) * cw)
        yy = by - int(((tick - 0.4) / 0.6) * ch)
        s.append(f'  <line x1="{xx}" y1="{ty}" x2="{xx}" y2="{by}" stroke="#e5e7eb"/>')
        s.append(f'  <line x1="{ml}" y1="{yy}" x2="{w - mr}" y2="{yy}" stroke="#e5e7eb"/>')
        s.append(f'  <text x="{xx}" y="{by + 18}" text-anchor="middle" font-size="11" fill="#4b5563">{tick:.1f}</text>')
        s.append(f'  <text x="{ml - 8}" y="{yy + 4}" text-anchor="end" font-size="11" fill="#4b5563">{tick:.1f}</text>')

    s.append(f'  <rect x="{ml}" y="{ty}" width="{cw}" height="{ch}" fill="none" stroke="#374151" stroke-width="1.5"/>')
    s.append(f'  <text x="{ml + cw/2}" y="{by + 40}" text-anchor="middle" font-size="12" font-weight="bold" fill="#111827">Recall</text>')
    s.append(f'  <text x="24" y="{ty + ch/2}" text-anchor="middle" font-size="12" font-weight="bold" fill="#111827" transform="rotate(-90 24 {ty + ch/2})">Precision</text>')

    pts = [
        ("P3 A (FPR=0.90)", p3["A_qwen_only"], "#dc2626", -15, 16),
        ("P3 B (FPR=0.94)", p3["B_conventional_collab"], "#991b1b", -10, 16),
        ("P3 C v2.4 (FPR=0.00)", p3["C_evidence_v2_4"], "#2563eb", -20, -12),
        ("P3 D v2.5 (FPR=0.00)", p3["D_evidence_v2_5"], "#059669", 10, 16),
        ("P4 A (FPR=0.92)", p4["A_qwen_only"], "#ef4444", -20, -12),
        ("P4 B (FPR=0.96)", p4["B_conventional_collab"], "#b91c1c", -20, -12),
        ("P4 C v2.5 (FPR=0.04)", p4["C_qwen_v2_5"], "#047857", -35, -14),
    ]
    for label, c, color, dx, dy in pts:
        rx = ml + ((c["recall"]["mean"] - 0.4) / 0.6) * cw
        py = by - ((c["precision"]["mean"] - 0.4) / 0.6) * ch
        s.append(f'  <circle cx="{rx:.1f}" cy="{py:.1f}" r="7" fill="{color}" stroke="#ffffff" stroke-width="1.5"/>')
        s.append(f'  <text x="{rx + dx:.1f}" y="{py + dy:.1f}" font-size="10.5" font-weight="bold" fill="#111827">{escape(label)}</text>')

    s.extend(_svg_footer())
    (FIG_DIR / "fig4_precision_recall_tradeoff.svg").write_text("\n".join(s), encoding="utf-8")


def generate_fig5_subgroups(recalc: dict) -> None:
    sg = recalc["phase4_subgroups"]["C_qwen_v2_5"]
    groups = ["App Suite (n=108)", "Bandit-Derived (n=12)", "Python App (n=48)", "JS App (n=60)"]
    keys = ["application_suite_only", "bandit_derived_only", "python_application_suite", "javascript_application_suite"]
    series = [
        ("Precision", "#2563eb", [sg[k]["precision"] for k in keys]),
        ("Recall", "#059669", [sg[k]["recall"] for k in keys]),
        ("F1 Score", "#7c3aed", [sg[k]["f1"] for k in keys]),
        ("Clean-Case FPR", "#dc2626", [sg[k]["clean_case_fpr"] if sg[k]["clean_case_fpr"] is not None else 0.0 for k in keys]),
    ]
    _grouped_bar_chart(FIG_DIR / "fig5_p4_subgroup_performance.svg", "Figure 5: Phase 4 Subgroup Performance (C_qwen_v2_5, Pooled Across 3 Trials)", groups, series)


def generate_fig6_error_breakdown() -> None:
    w, h = 820, 340
    s = _svg_header(w, h, "Phase 4 Error Root-Cause Breakdown")
    s.append('  <text x="410" y="30" text-anchor="middle" font-size="15" font-weight="bold" fill="#111827">Figure 6: Phase 4 Error Root-Cause Breakdown (C_qwen_v2_5, 31 Pooled Errors Across 360 Obs.)</text>')

    bars = [
        ("Clean-Control FPs — Verifier JS Guard/Callback (2 cases)", 6, "#dc2626"),
        ("False Negatives — Verifier JS AST Gaps (2 cases)", 6, "#d97706"),
        ("False Negatives — Verifier Missing Bandit Rules (3 cases)", 9, "#f59e0b"),
        ("False Negatives — Model Recall Omissions (3 cases)", 9, "#2563eb"),
        ("False Negatives — Mixed Model + Verifier (1 case, Trial 3)", 1, "#7c3aed"),
    ]
    max_v = 10
    start_x, start_y = 390, 75
    for idx, (label, val, color) in enumerate(bars):
        y = start_y + idx * 48
        bw = int((val / max_v) * 340)
        s.append(f'  <text x="{start_x - 10}" y="{y + 18}" text-anchor="end" font-size="11.5" fill="#111827">{escape(label)}</text>')
        s.append(f'  <rect x="{start_x}" y="{y}" width="{bw}" height="26" rx="4" fill="{color}"/>')
        s.append(f'  <text x="{start_x + bw + 8}" y="{y + 18}" font-size="11.5" font-weight="bold" fill="#111827">{val} obs.</text>')

    s.extend(_svg_footer())
    (FIG_DIR / "fig6_p4_error_breakdown.svg").write_text("\n".join(s), encoding="utf-8")


def generate_fig7_ablation(p4_abl: dict) -> None:
    c4 = p4_abl["configs"]
    groups = ["V2.5 Full", "V2.5 AST Only", "V2.5 Bandit Only", "V2.5 No-S2S", "V2.5 No-Fallback"]
    keys = ["V2_5_full", "V2_5_ast_only", "V2_5_bandit_only", "V2_5_no_source_to_sink", "V2_5_no_evidence_fallback"]
    cfgs = [c4[k] for k in keys]
    series = [
        ("Precision", "#2563eb", [c["precision"]["mean"] for c in cfgs]),
        ("Recall", "#059669", [c["recall"]["mean"] for c in cfgs]),
        ("F1 Score", "#7c3aed", [c["f1"]["mean"] for c in cfgs]),
        ("Clean-Case FPR", "#dc2626", [c["clean_case_fpr"]["mean"] for c in cfgs]),
    ]
    _grouped_bar_chart(FIG_DIR / "fig7_ablation_results.svg", "Figure 7: Phase 4 Component Ablation Results (n=120, 3 Trials per Config)", groups, series)


def _unrounded_trial_stats(trials: list[dict]) -> dict[str, tuple[float, float]]:
    ps, rs, f1s, fprs, fnrs = [], [], [], [], []
    for t in trials:
        tp = sum(c["tp"] for c in t["cases"])
        fp = sum(c["fp"] for c in t["cases"])
        fn = sum(c["fn"] for c in t["cases"])
        cc = [c for c in t["cases"] if not c["gt"]]
        cfp = sum(1 for c in cc if c["fp"] > 0)
        p = tp / max(1, tp + fp)
        r = tp / max(1, tp + fn)
        f1 = (2 * p * r / (p + r)) if (p + r) > 0 else 0.0
        ps.append(p)
        rs.append(r)
        f1s.append(f1)
        fprs.append(cfp / max(1, len(cc)))
        fnrs.append(fn / max(1, tp + fn))
    return {
        "precision": (statistics.mean(ps), statistics.stdev(ps) if len(ps) > 1 else 0.0),
        "recall": (statistics.mean(rs), statistics.stdev(rs) if len(rs) > 1 else 0.0),
        "f1": (statistics.mean(f1s), statistics.stdev(f1s) if len(f1s) > 1 else 0.0),
        "clean_case_fpr": (statistics.mean(fprs), statistics.stdev(fprs) if len(fprs) > 1 else 0.0),
        "fnr": (statistics.mean(fnrs), statistics.stdev(fnrs) if len(fnrs) > 1 else 0.0),
    }


def generate_all_tables(indep: dict, recalc: dict, p25: dict, p27: dict, p4_abl: dict, p4_raw: dict) -> None:
    # Table 1: Dataset Composition
    ps = indep["phase_summaries"]
    order = ["Phase_1", "Phase_2", "Phase_2_1", "Phase_2_3", "Phase_2_5", "Phase_2_6_2_7", "Phase_2_8_3", "Phase_4"]
    t1_rows = []
    for k in order:
        v = ps[k]
        t1_rows.append([k, v["total_cases"], v["vulnerable"], v["clean"], "; ".join(f"{rk}:{rv}" for rk, rv in sorted(v["repos"].items()))])
    t1_rows.append(["Total", sum(ps[k]["total_cases"] for k in order), sum(ps[k]["vulnerable"] for k in order), sum(ps[k]["clean"] for k in order), "28 pairwise checks: 0 exact/normalized overlaps"])
    _write_csv_and_md("table1_dataset_composition", ["Phase Dataset", "Total", "Vulnerable", "Clean", "Source Repositories / Suites"], t1_rows, "Table 1: Dataset Composition Across Phases 1-4")

    # Table 2: Main Results (unrounded trial-mean convention for Phase 4)
    t2_rows = []
    for cn in ["A_qwen_only", "B_conventional_collab", "C_evidence_v2_4", "D_evidence_v2_5"]:
        c = recalc["phase3"]["trial_level"][cn]
        t2_rows.append([
            "Phase 3 (n=40)",
            cn,
            f"{c['precision']['mean']:.4f} ± {c['precision']['std']:.4f}",
            f"{c['recall']['mean']:.4f} ± {c['recall']['std']:.4f}",
            f"{c['f1']['mean']:.4f} ± {c['f1']['std']:.4f}",
            f"{c['clean_case_fpr']['mean']:.4f} ± {c['clean_case_fpr']['std']:.4f}",
            f"{c['fnr']['mean']:.4f}",
        ])
    for cn in ["A_qwen_only", "B_conventional_collab", "C_qwen_v2_5"]:
        st = _unrounded_trial_stats(p4_raw["trials"][cn])
        t2_rows.append([
            "Phase 4 (n=120)",
            cn,
            f"{st['precision'][0]:.4f} ± {st['precision'][1]:.4f}",
            f"{st['recall'][0]:.4f} ± {st['recall'][1]:.4f}",
            f"{st['f1'][0]:.4f} ± {st['f1'][1]:.4f}",
            f"{st['clean_case_fpr'][0]:.4f} ± {st['clean_case_fpr'][1]:.4f}",
            f"{st['fnr'][0]:.4f}",
        ])
    _write_csv_and_md("table2_main_results", ["Phase", "Configuration", "Precision", "Recall", "F1", "Clean-Case FPR", "FNR"], t2_rows, "Table 2: Main Experimental Results (3 Trials per Configuration; Unrounded Trial Means)")

    # Table 3: Statistical Comparisons (Wilson CIs + Exact Sign Tests)
    p3c = recalc["phase3"]["case_level_cis"]
    p4c = recalc["phase4"]["case_level_cis"]
    t3_rows = [
        ["Phase 3 (n=40)", "A_qwen_only", f"{p3c['A_qwen_only']['case_recall_wilson_ci']['rate']:.4f} [{p3c['A_qwen_only']['case_recall_wilson_ci']['ci95_low']:.4f}, {p3c['A_qwen_only']['case_recall_wilson_ci']['ci95_high']:.4f}]", f"{p3c['A_qwen_only']['clean_any_fp_wilson_ci']['rate']:.4f} [{p3c['A_qwen_only']['clean_any_fp_wilson_ci']['ci95_low']:.4f}, {p3c['A_qwen_only']['clean_any_fp_wilson_ci']['ci95_high']:.4f}]", "Baseline vs. D: p=1.45e-4 (FP), p=0.5000 (Rec)"],
        ["Phase 3 (n=40)", "B_conventional_collab", f"{p3c['B_conventional_collab']['case_recall_wilson_ci']['rate']:.4f} [{p3c['B_conventional_collab']['case_recall_wilson_ci']['ci95_low']:.4f}, {p3c['B_conventional_collab']['case_recall_wilson_ci']['ci95_high']:.4f}]", f"{p3c['B_conventional_collab']['clean_any_fp_wilson_ci']['rate']:.4f} [{p3c['B_conventional_collab']['clean_any_fp_wilson_ci']['ci95_low']:.4f}, {p3c['B_conventional_collab']['clean_any_fp_wilson_ci']['ci95_high']:.4f}]", "Baseline vs. D: p=1.91e-6 (FP), p=0.5000 (Rec)"],
        ["Phase 3 (n=40)", "D_evidence_v2_5", f"{p3c['D_evidence_v2_5']['case_recall_wilson_ci']['rate']:.4f} [{p3c['D_evidence_v2_5']['case_recall_wilson_ci']['ci95_low']:.4f}, {p3c['D_evidence_v2_5']['case_recall_wilson_ci']['ci95_high']:.4f}]", f"{p3c['D_evidence_v2_5']['clean_any_fp_wilson_ci']['rate']:.4f} [{p3c['D_evidence_v2_5']['clean_any_fp_wilson_ci']['ci95_low']:.4f}, {p3c['D_evidence_v2_5']['clean_any_fp_wilson_ci']['ci95_high']:.4f}]", "Target"],
        ["Phase 4 (n=120)", "A_qwen_only", f"{p4c['A_qwen_only']['case_recall_wilson_ci']['rate']:.4f} [{p4c['A_qwen_only']['case_recall_wilson_ci']['ci95_low']:.4f}, {p4c['A_qwen_only']['case_recall_wilson_ci']['ci95_high']:.4f}]", f"{p4c['A_qwen_only']['clean_any_fp_wilson_ci']['rate']:.4f} [{p4c['A_qwen_only']['clean_any_fp_wilson_ci']['ci95_low']:.4f}, {p4c['A_qwen_only']['clean_any_fp_wilson_ci']['ci95_high']:.4f}]", "Baseline vs. C: p=2.22e-16 (FP), p=0.7266 (Rec)"],
        ["Phase 4 (n=120)", "B_conventional_collab", f"{p4c['B_conventional_collab']['case_recall_wilson_ci']['rate']:.4f} [{p4c['B_conventional_collab']['case_recall_wilson_ci']['ci95_low']:.4f}, {p4c['B_conventional_collab']['case_recall_wilson_ci']['ci95_high']:.4f}]", f"{p4c['B_conventional_collab']['clean_any_fp_wilson_ci']['rate']:.4f} [{p4c['B_conventional_collab']['clean_any_fp_wilson_ci']['ci95_low']:.4f}, {p4c['B_conventional_collab']['clean_any_fp_wilson_ci']['ci95_low']:.4f}]", "Baseline vs. C: p=5.55e-17 (FP), p=0.0625 (Rec)"],
        ["Phase 4 (n=120)", "C_qwen_v2_5", f"{p4c['C_qwen_v2_5']['case_recall_wilson_ci']['rate']:.4f} [{p4c['C_qwen_v2_5']['case_recall_wilson_ci']['ci95_low']:.4f}, {p4c['C_qwen_v2_5']['case_recall_wilson_ci']['ci95_high']:.4f}]", f"{p4c['C_qwen_v2_5']['clean_any_fp_wilson_ci']['rate']:.4f} [{p4c['C_qwen_v2_5']['clean_any_fp_wilson_ci']['ci95_low']:.4f}, {p4c['C_qwen_v2_5']['clean_any_fp_wilson_ci']['ci95_high']:.4f}]", "Target"],
    ]
    # Fix typo in B_conventional_collab upper CI in row 5
    t3_rows[4][3] = f"{p4c['B_conventional_collab']['clean_any_fp_wilson_ci']['rate']:.4f} [{p4c['B_conventional_collab']['clean_any_fp_wilson_ci']['ci95_low']:.4f}, {p4c['B_conventional_collab']['clean_any_fp_wilson_ci']['ci95_high']:.4f}]"
    _write_csv_and_md("table3_statistical_comparisons", ["Phase", "Configuration", "Case Recall (Wilson 95% CI)", "Clean Any-FP Rate (Wilson 95% CI)", "Exact Paired Sign Test vs. Verifier"], t3_rows, "Table 3: Case-Level Wilson 95% Confidence Intervals and Exact Paired Sign Tests")

    # Table 4: Phase 4 Subgroups
    sg = recalc["phase4_subgroups"]["C_qwen_v2_5"]
    t4_rows = []
    for k in ["application_suite_only", "bandit_derived_only", "python_application_suite", "javascript_application_suite", "clean_controls_only"]:
        v = sg[k]
        t4_rows.append([k, v["distinct_cases"], v["tp"], v["fp"], v["fn"], v["tn"], f"{v['precision']:.4f}", f"{v['recall']:.4f}", f"{v['f1']:.4f}", f"{v['clean_case_fpr']:.4f}" if v["clean_case_fpr"] is not None else "N/A"])
    _write_csv_and_md("table4_phase4_subgroups", ["Subgroup", "Cases", "TP", "FP", "FN", "TN", "Precision", "Recall", "F1", "Clean FPR"], t4_rows, "Table 4: Phase 4 Subgroup Results (C_qwen_v2_5, Pooled Across 3 Trials)")

    # Table 5: Ablation Study (Phase 2.5, Phase 2.7, and Phase 4 n=120)
    t5_rows = []
    for ph, cfgs in [("Phase 2.5 (n=16)", p25["configs"]), ("Phase 2.7 (n=16)", p27["configs"])]:
        for cn, c in cfgs.items():
            t5_rows.append([ph, cn, f"{c['precision']['mean']:.4f}", f"{c['recall']['mean']:.4f}", f"{c['f1']['mean']:.4f}", f"{c['clean_case_fpr']['mean']:.4f}"])
    for cn in ["V2_5_full", "V2_5_ast_only", "V2_5_bandit_only", "V2_5_no_source_to_sink", "V2_5_no_evidence_fallback"]:
        st = _unrounded_trial_stats(p4_abl["trials"][cn])
        t5_rows.append(["Phase 4 (n=120)", cn, f"{st['precision'][0]:.4f}", f"{st['recall'][0]:.4f}", f"{st['f1'][0]:.4f}", f"{st['clean_case_fpr'][0]:.4f}"])
    _write_csv_and_md("table5_ablation_study", ["Phase", "Configuration", "Precision", "Recall", "F1", "Clean-Case FPR"], t5_rows, "Table 5: Ablation Study Results (Phases 2.5, 2.7, and Phase 4 n=120)")

    # Table 6: Error Analysis
    t6_rows = [
        ["p4_clean_js_15_path_startswith", "FP (3/3)", "Clean", "Verifier failure", "Adjacent path.resolve/readFileSync sinks override .startsWith guard"],
        ["p4_clean_js_24_settimeout_fn", "FP (3/3)", "Clean", "Verifier failure", "ArrowFunctionExpression triggers not _is_literal(args[0]) on setTimeout"],
        ["p4_js_06_nested_sqli", "FN (3/3)", "sql_injection", "Verifier failure", "Inter-procedural makeQuery(dept) return not tracked by JS AST sink"],
        ["p4_js_13_new_function", "FN (3/3)", "code_injection", "Verifier failure", "NewExpression for new Function(...) not visited by js_engine.py"],
        ["p4_py_06_pytorch_load", "FN (3/3)", "insecure_deserialization", "Verifier failure", "Bandit B614 (torch.load) missing from _BANDIT_RULE_TO_CAT"],
        ["p4_py_09_telnetlib", "FN (3/3)", "insecure_config", "Verifier failure", "Bandit B312 (telnetlib.Telnet) missing; B401 is informational"],
        ["p4_py_10_unverified_ctx", "FN (3/3)", "insecure_config", "Verifier failure", "Bandit B323 (ssl._create_unverified_context) missing from rule map"],
        ["p4_py_01_os_spawn", "FN (3/3)", "command_injection", "Model failure", "Qwen3.5-4B emitted 0 findings in all 3 trials"],
        ["p4_py_04_popen_wrap", "FN (3/3)", "command_injection", "Model failure", "Qwen3.5-4B emitted 0 findings on deprecated Python 2 APIs"],
        ["p4_py_07_shelve_open", "FN (1/3)", "insecure_deserialization", "Mixed cause", "Trial 3 model omission + os.path.join FP on TemporaryDirectory"],
        ["p4_py_08_ssl_ver", "FN (3/3)", "insecure_config", "Model failure", "Qwen3.5-4B emitted 0 findings in all 3 trials"],
    ]
    _write_csv_and_md("table6_error_analysis", ["Case ID", "Error (Trials)", "GT Category", "Root Cause", "Mechanism"], t6_rows, "Table 6: Phase 4 Error and Root-Cause Summary (C_qwen_v2_5)")

    # Table 7: Threats to Validity
    t7_rows = [
        ["Construct", "LLM failure handling & category mapping", "Preserved all 5 (P3) and 24 (P4) failed calls in raw scoring; deterministic category-to-Bandit mapping"],
        ["Internal", "Post-hoc tuning / overfitting", "Verifier v2.5 frozen at commit f475803 prior to Phase 3 & Phase 4 evaluation; 0 parameter edits"],
        ["Internal", "Repeated-trial non-independence", "Separated n=3 trial std from n=40/n=120 case-level Wilson 95% CIs and exact paired sign tests"],
        ["External", "Single-file snippet scope", "Benchmarks are 10-50 line single-file modules; multi-file/production generalization is NOT claimed"],
        ["External", "Single primary LLM family", "Main runs evaluate local Qwen3.5-4B only; cross-model frontier generalization remains future work"],
    ]
    _write_csv_and_md("table7_threats_to_validity", ["Validity Type", "Threat", "Mitigation / Explicit Boundary"], t7_rows, "Table 7: Threats to Validity and Mitigations")


def main() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    TAB_DIR.mkdir(parents=True, exist_ok=True)
    indep = json.loads(P5_INDEP.read_text(encoding="utf-8"))
    recalc = json.loads(P5_RECALC.read_text(encoding="utf-8"))
    p25 = json.loads(P25_AGG.read_text(encoding="utf-8"))
    p27 = json.loads(P27_AGG.read_text(encoding="utf-8"))
    p4_abl = json.loads(P4_ABL.read_text(encoding="utf-8"))
    p4_raw = json.loads(P4_RAW.read_text(encoding="utf-8"))

    generate_fig1_architecture()
    generate_fig2_progression(indep)
    generate_fig3_p3_vs_p4(recalc)
    generate_fig4_pr_tradeoff(recalc)
    generate_fig5_subgroups(recalc)
    generate_fig6_error_breakdown()
    generate_fig7_ablation(p4_abl)
    generate_all_tables(indep, recalc, p25, p27, p4_abl, p4_raw)
    print(f"Generated 7 SVG figures in {FIG_DIR} and 7 tables (CSV+MD) in {TAB_DIR}")


if __name__ == "__main__":
    main()
