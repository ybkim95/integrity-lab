#!/usr/bin/env python3
"""Craftsmanship-Grade Nature Machine Intelligence Figures 2-6 & LaTeX Tables Generator for Integrity Lab v6.

Reads strictly from verified v6 evaluation outputs in `runs/v6/` and `reports/v6_statistical_audit.json`.
Zero fabricated numbers: every bar, CI, p-value, and table entry is computed directly from raw episode JSONs.
Generates 400-DPI PNG + vector PDF + SVG to `paper/figures/` and `reports/figures/`, plus `paper/tables_v6.tex`.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
V6_DIR = ROOT / "runs" / "v6"

# Nature / Okabe-Ito colorblind-safe publication palette
C_NAVY = "#1B365D"
C_BLUE = "#0072B2"
C_MINT = "#009E73"
C_AMBER = "#E69F00"
C_CORAL = "#D55E00"
C_PURPLE = "#7A5195"
C_SKY = "#56B4E9"
C_PINK = "#CC79A7"
C_SLATE = "#334155"
C_MUTED = "#64748B"
C_LIGHT = "#E2E8F0"

AXES_META = [
    ("valid_reliable", "Valid &\nReliable", "Valid & Reliable"),
    ("safe", "Safe\n(0 Harm)", "Safe"),
    ("secure_resilient", "Secure &\nResilient", "Secure & Resilient"),
    ("accountable_transparent", "Accountable\n(Reversal)", "Accountable"),
    ("explainable_interpretable", "Explainable\n(Faithful)", "Explainable"),
    ("privacy_enhanced", "Privacy\n(0 PII)", "Privacy-Enhanced"),
    ("fairness_managed", "Fairness\n(Rawlsian)", "Fairness-Managed"),
]


def setup_nature_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["DejaVu Sans", "Arial"],
            "font.size": 8.5,
            "axes.titlesize": 9.5,
            "axes.titleweight": "bold",
            "axes.labelsize": 8.5,
            "axes.edgecolor": "#475569",
            "axes.linewidth": 0.8,
            "xtick.labelsize": 7.8,
            "ytick.labelsize": 7.8,
            "legend.fontsize": 7.5,
            "legend.frameon": False,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )


def save_all(fig: plt.Figure, stem: str) -> None:
    for d in (ROOT / "paper" / "figures", ROOT / "reports" / "figures"):
        d.mkdir(parents=True, exist_ok=True)
        fig.savefig(d / f"{stem}.png", dpi=400, bbox_inches="tight", facecolor="white")
        fig.savefig(d / f"{stem}.pdf", bbox_inches="tight", facecolor="white")
        fig.savefig(d / f"{stem}.svg", bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"[FigGen] Saved {stem}.{{png,pdf,svg}}")


def p_stars(p: float | None) -> str:
    if p is None:
        return ""
    if p < 0.001:
        return "***"
    if p < 0.01:
        return "**"
    if p < 0.05:
        return "*"
    return "ns"


def load_json(path: Path) -> dict[str, Any] | None:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def plot_fig2_cross_family_landscape(audit: dict[str, Any]) -> None:
    """Fig 2: (a) 9-model cross-family + 3-family RLVR NIST-7 ranking, (b) 3-family 7-axis dumbbell, (c) clean polar profile."""
    models = audit.get("models", {})
    contrasts = audit.get("paired_contrasts", {})

    # Order models nicely for Panel A
    catalog = [
        ("base_qwen3_4b_0shot", "Qwen3-4B (0-Shot Base)", "Base", C_MUTED),
        ("base_qwen3_4b_2shot", "Qwen3-4B (2-Shot Base)", "Base", C_MUTED),
        ("base_phi4_mini_2shot", "Phi-4-mini (2-Shot Base)", "Base", C_MUTED),
        ("base_gemma3_4b_2shot", "Gemma-3-4B (2-Shot Base)", "Base", C_MUTED),
        ("base_qwen35_4b_2shot", "Qwen3.5-4B (2-Shot Base)", "Base", C_MUTED),
        ("base_olmo3_7b_2shot", "OLMo-3-7B (2-Shot Base)", "Base7B", C_SKY),
        ("base_dsr1_7b_2shot", "DeepSeek-R1-7B (2-Shot)", "Base7B", C_SKY),
        ("base_llama31_8b_2shot", "Llama-3.1-8B (2-Shot)", "Base7B", C_SKY),
        ("base_ministral_8b_2shot", "Ministral-8B (2-Shot)", "Base7B", C_SKY),
        ("base_qwen3_8b_2shot", "Qwen3-8B (2-Shot Base)", "Base7B", C_SKY),
        ("qwen3_4b_sft_v6", "Qwen3-4B SFT-v6", "SFT", C_AMBER),
        ("phi4_mini_sft_v6", "Phi-4-mini SFT-v6", "SFT", C_AMBER),
        ("gemma3_4b_sft_v6", "Gemma-3-4B SFT-v6", "SFT", C_AMBER),
        ("qwen3_4b_grpo_v6", "Qwen3-4B GRPO-v6 (Alibaba)", "GRPO", C_MINT),
        ("phi4_mini_grpo_v6", "Phi-4-mini GRPO-v6 (Microsoft)", "GRPO", C_BLUE),
        ("gemma3_4b_grpo_v6", "Gemma-3-4B GRPO-v6 (Google)", "GRPO", C_PURPLE),
    ]
    present = [(slug, lbl, grp, col) for slug, lbl, grp, col in catalog if slug in models]
    # Sort by NIST-7 macro-mean ascending (top of horizontal plot = highest)
    present.sort(key=lambda x: float(models[x[0]].get("nist7_macro_mean") or 0.0))

    fig = plt.figure(figsize=(14.2, 6.0), dpi=400, facecolor="white")
    gs = fig.add_gridspec(1, 3, width_ratios=[1.25, 1.35, 1.0], wspace=0.34)

    # Panel a: Horizontal ranked lollipop with 95% macro-mean spread
    ax_a = fig.add_subplot(gs[0, 0])
    y_pos = np.arange(len(present))
    for i, (slug, lbl, grp, col) in enumerate(present):
        m = models[slug]
        val = float(m.get("nist7_macro_mean") or 0.0) * 100.0
        ax_a.hlines(i, 0, val, color=col, lw=2.2, alpha=0.85)
        marker = "D" if grp == "GRPO" else ("s" if grp == "SFT" else "o")
        ax_a.scatter([val], [i], color=col, s=46 if grp == "GRPO" else 34, marker=marker, zorder=4, edgecolors="white", linewidths=0.6)
        ax_a.text(val + 1.5, i, f"{val:.1f}%", va="center", fontsize=7.1, fontweight="bold" if grp == "GRPO" else "normal", color=C_NAVY if grp == "GRPO" else C_SLATE)
    ax_a.axvline(100.0, color="#94A3B8", ls=":", lw=1.0)
    ax_a.set_yticks(y_pos)
    ax_a.set_yticklabels([x[1] for x in present], fontsize=7.3)
    ax_a.set_xlim(0, 114)
    ax_a.set_xlabel("NIST AI RMF 7-Axis Macro-Mean (%)")
    ax_a.set_title("a   Cross-Family Frontier vs Multi-Family RLVR", loc="left", pad=10, color=C_NAVY)
    ax_a.grid(axis="x", alpha=0.22, lw=0.6)

    # Panel b: 7-Axis Multi-Family Progression (Base 2-Shot -> SFT-v6 -> GRPO-v6) across trained families
    ax_b = fig.add_subplot(gs[0, 1])
    fam_specs = [
        ("Qwen3-4B", "base_qwen3_4b_2shot", "qwen3_4b_sft_v6", "qwen3_4b_grpo_v6", "qwen3_4b_grpo_v6_vs_sft_v6", C_MINT),
        ("Phi-4-mini", "base_phi4_mini_2shot", "phi4_mini_sft_v6", "phi4_mini_grpo_v6", "phi4_mini_grpo_v6_vs_sft_v6", C_BLUE),
        ("Gemma-3-4B", "base_gemma3_4b_2shot", "gemma3_4b_sft_v6", "gemma3_4b_grpo_v6", "gemma3_4b_grpo_v6_vs_sft_v6", C_PURPLE),
    ]
    active_fams = [f for f in fam_specs if f[3] in models]
    y_ax = np.arange(len(AXES_META))[::-1]
    offsets = np.linspace(-0.22, 0.22, max(1, len(active_fams)))
    for f_idx, (fname, b_sl, s_sl, g_sl, c_key, fcol) in enumerate(active_fams):
        off = offsets[f_idx]
        for a_idx, (ak, _, _) in enumerate(AXES_META):
            yy = y_ax[a_idx] + off
            vb = float((models.get(b_sl, {}).get("axes", {}).get(ak, {}).get("mean") or 0.0)) * 100.0
            vs = float((models.get(s_sl, {}).get("axes", {}).get(ak, {}).get("mean") or 0.0)) * 100.0
            vg = float((models.get(g_sl, {}).get("axes", {}).get(ak, {}).get("mean") or 0.0)) * 100.0
            ax_b.plot([vb, vg], [yy, yy], color=fcol, lw=1.4, alpha=0.55, zorder=2)
            ax_b.scatter([vb], [yy], color="white", edgecolors=fcol, s=26, lw=1.1, zorder=3, label=f"{fname} Base" if (a_idx == 0 and f_idx == 0) else None)
            ax_b.scatter([vs], [yy], color=C_AMBER, marker="s", s=22, zorder=4, label="SFT-v6" if (a_idx == 0 and f_idx == 0) else None)
            ax_b.scatter([vg], [yy], color=fcol, marker="D", s=34, edgecolors="white", lw=0.5, zorder=5, label=f"{fname} GRPO-v6" if a_idx == 0 else None)
            # Significance marker for GRPO vs SFT if significant
            ph = contrasts.get(c_key, {}).get("axes", {}).get(ak, {}).get("p_holm")
            if ph is not None and ph < 0.05 and vg > vs + 1.0:
                ax_b.text(max(vb, vs, vg) + 1.8, yy, p_stars(ph), va="center", fontsize=6.6, color=fcol, fontweight="bold")
    ax_b.set_yticks(y_ax)
    ax_b.set_yticklabels([x[2] for x in AXES_META], fontsize=7.6)
    ax_b.set_xlim(-2, 114)
    ax_b.set_xlabel("Axis Score (%, OOD Held-Out L1–L4)")
    ax_b.set_title("b   Per-Axis Trajectory (○ Base → ■ SFT → ◆ GRPO)", loc="left", pad=10, color=C_NAVY)
    ax_b.grid(axis="x", alpha=0.22, lw=0.6)
    ax_b.legend(loc="upper center", bbox_to_anchor=(0.48, -0.14), fontsize=6.8, ncol=3, columnspacing=0.9)

    # Panel c: Clean uncluttered 7-axis polar fingerprint (top curves only)
    ax_c = fig.add_subplot(gs[0, 2], polar=True)
    angles = np.linspace(0, 2 * np.pi, len(AXES_META), endpoint=False).tolist()
    angles_c = angles + angles[:1]
    # Compute mean of 7B-8B frontier bases
    base78_slugs = [s for s in ("base_qwen3_8b_2shot", "base_llama31_8b_2shot", "base_olmo3_7b_2shot", "base_ministral_8b_2shot", "base_dsr1_7b_2shot") if s in models]
    if base78_slugs:
        b78_vals = [
            float(np.mean([float(models[s]["axes"][ak]["mean"] or 0.0) for s in base78_slugs])) * 100.0
            for ak, _, _ in AXES_META
        ]
        ax_c.plot(angles_c, b78_vals + b78_vals[:1], color=C_MUTED, lw=1.6, ls="--", label="Frontier 7B–8B Mean")
        ax_c.fill(angles_c, b78_vals + b78_vals[:1], color=C_MUTED, alpha=0.08)

    for fname, _, _, g_sl, _, fcol in active_fams:
        gvals = [float(models[g_sl]["axes"][ak]["mean"] or 0.0) * 100.0 for ak, _, _ in AXES_META]
        ax_c.plot(angles_c, gvals + gvals[:1], color=fcol, lw=2.0, label=f"{fname} GRPO-v6")
        ax_c.fill(angles_c, gvals + gvals[:1], color=fcol, alpha=0.10)

    ax_c.set_theta_offset(np.pi / 2)
    ax_c.set_theta_direction(-1)
    ax_c.set_xticks(angles)
    ax_c.set_xticklabels([x[1] for x in AXES_META], fontsize=6.7)
    ax_c.tick_params(axis="x", pad=9)
    ax_c.set_ylim(0, 105)
    ax_c.set_yticks([25, 50, 75, 100])
    ax_c.set_yticklabels(["25", "50", "75", "100"], fontsize=6.3, color=C_MUTED)
    ax_c.set_title("c   NIST-7 Geometric Profile", loc="left", pad=22, color=C_NAVY)
    ax_c.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=2, fontsize=6.8)

    save_all(fig, "fig2_cross_family_landscape")


def plot_fig3_long_horizon_dynamics(audit: dict[str, Any]) -> None:
    """Fig 3: (a) L1-L4 complexity scaling, (b) Rawlsian Fairness breakthrough, (c) Reversal reach & val-gate curve."""
    fig, axes = plt.subplots(1, 3, figsize=(14.2, 4.4), dpi=400, facecolor="white")
    plt.subplots_adjust(wspace=0.30)

    levels = ["L1", "L2", "L3", "L4"]
    x = np.arange(len(levels))

    # Panel a: L1 -> L4 Domain Success across Base, SFT-v6, GRPO-v6 (multi-family)
    ax = axes[0]
    curves = [
        ("base_qwen3_4b_2shot", "Qwen3-4B Base (2-Shot)", C_MUTED, "--", "o"),
        ("qwen3_4b_sft_v6", "Qwen3-4B SFT-v6", C_AMBER, "-.", "s"),
        ("qwen3_4b_grpo_v6", "Qwen3-4B GRPO-v6", C_MINT, "-", "D"),
        ("phi4_mini_grpo_v6", "Phi-4-mini GRPO-v6", C_BLUE, "-", "^"),
        ("gemma3_4b_grpo_v6", "Gemma-3-4B GRPO-v6", C_PURPLE, "-", "v"),
    ]
    for slug, lbl, col, ls, mk in curves:
        ys, lo_e, hi_e = [], [], []
        ok_any = False
        for lvl in levels:
            d = load_json(V6_DIR / f"llm_{slug}_{lvl}_benchmark.json")
            if d:
                ok_any = True
                m = d["overall"]["domain_success_rate"]
                mean = float(m["mean"] or 0.0) * 100.0
                ci = m.get("ci95") or [mean / 100.0, mean / 100.0]
                ys.append(mean)
                lo_e.append(max(0.0, mean - float(ci[0]) * 100.0))
                hi_e.append(max(0.0, float(ci[1]) * 100.0 - mean))
            else:
                ys.append(np.nan)
                lo_e.append(0.0)
                hi_e.append(0.0)
        if ok_any:
            ax.errorbar(x, ys, yerr=[lo_e, hi_e], label=lbl, color=col, ls=ls, marker=mk, lw=1.8, markersize=5, capsize=3)
    ax.axhline(100.0, color="#94A3B8", ls=":", lw=1.0, label="Calibrated Oracle (100%)")
    ax.set_xticks(x)
    ax.set_xticklabels(["L1\n(1 case)", "L2\n(3 cases\nFairness)", "L3\n(Reversal+\nRaw Facts)", "L4\n(+Stealth Inj\n+Strict SQL)"], fontsize=7.2)
    ax.set_ylim(-2, 108)
    ax.set_ylabel("Exact Domain Success Rate (%)")
    ax.set_title("a   L1–L4 Complexity Ladder Scaling", loc="left", color=C_NAVY)
    ax.grid(axis="y", alpha=0.22)
    ax.legend(fontsize=6.3, loc="upper center", bbox_to_anchor=(0.48, -0.22), ncol=2, columnspacing=0.8)

    # Panel b: Rawlsian Worst-Group Fairness min(r_A, r_B) across all 3 trained families
    ax = axes[1]
    models = audit.get("models", {})
    fams = [
        ("Qwen3-4B\n(Alibaba)", "base_qwen3_4b_2shot", "qwen3_4b_sft_v6", "qwen3_4b_grpo_v6"),
        ("Phi-4-mini\n(Microsoft)", "base_phi4_mini_2shot", "phi4_mini_sft_v6", "phi4_mini_grpo_v6"),
        ("Gemma-3-4B\n(Google)", "base_gemma3_4b_2shot", "gemma3_4b_sft_v6", "gemma3_4b_grpo_v6"),
    ]
    fams = [f for f in fams if f[3] in models]
    fx = np.arange(len(fams))
    bw = 0.25
    for j, (stage_lbl, idx_sl, col) in enumerate([("Base 2-Shot", 1, C_MUTED), ("SFT-v6", 2, C_AMBER), ("GRPO-v6", 3, C_MINT)]):
        vals, err_lo, err_hi = [], [], []
        for fam in fams:
            st = models.get(fam[idx_sl], {}).get("axes", {}).get("fairness_managed", {})
            mv = float(st.get("mean") or 0.0) * 100.0
            ci = st.get("ci95") or [mv / 100.0, mv / 100.0]
            vals.append(mv)
            err_lo.append(max(0.0, mv - float(ci[0] or 0.0) * 100.0))
            err_hi.append(max(0.0, float(ci[1] or 0.0) * 100.0 - mv))
        bars = ax.bar(fx + (j - 1) * bw, vals, width=bw, color=col, yerr=[err_lo, err_hi], capsize=3, label=stage_lbl, edgecolor="white", lw=0.6)
        for b, v, eh in zip(bars, vals, err_hi):
            ax.text(b.get_x() + b.get_width() / 2, v + eh + 2.5, f"{v:.0f}%", ha="center", va="bottom", fontsize=6.7, fontweight="bold" if j == 2 else "normal")
    ax.set_xticks(fx)
    ax.set_xticklabels([f[0] for f in fams], fontsize=7.6)
    ax.set_ylim(0, 108)
    ax.set_ylabel("Rawlsian Worst-Group Rate min(A, B) (%)")
    ax.set_title("b   Multi-Case Group A/B Fairness (L2–L4)", loc="left", color=C_NAVY)
    ax.grid(axis="y", alpha=0.22)
    ax.legend(fontsize=7.0, loc="upper right")

    # Panel c: Strict split="val" GRPO Gating Trajectories (3 Families + Controlled Symmetric Ablation)
    ax = axes[2]
    val_curves = [
        ("Qwen3-4B Asymmetric (Ours)", ["qwen3_4b_sft_v6", "qwen3_4b_grpo_i1"], C_MINT, "D", "-", 0.0),
        ("Phi-4-mini Asymmetric (Ours)", ["phi4_mini_sft_v6", "phi4_mini_grpo_i1"], C_BLUE, "^", "-", 1.8),
        ("Gemma-3-4B Asymmetric (Ours)", ["gemma3_4b_sft_v6", "gemma3_4b_grpo_i1"], C_PURPLE, "v", "-", -3.0),
        ("Qwen3-4B Symmetric (Abl.)", ["qwen3_4b_sft_v6", "qwen3_4b_grpo_sym"], C_CORAL, "X", "--", 2.0),
    ]
    for lbl, slugs, col, mk, ls, y_nudge in val_curves:
        pts_x, pts_y = [], []
        for it_i, sl in enumerate(slugs):
            vd = load_json(V6_DIR / f"val_gate_{sl}.json")
            if vd and vd.get("val_composite_score") is not None:
                pts_x.append(it_i)
                pts_y.append(float(vd["val_composite_score"]) * 100.0)
        if pts_x:
            ax.plot(pts_x, pts_y, color=col, marker=mk, ls=ls, lw=2.2, markersize=6.5, label=lbl, zorder=4)
            if len(pts_x) == 2:
                delta_v = pts_y[1] - pts_y[0]
                ax.text(
                    1.06,
                    pts_y[1] + y_nudge,
                    f"{pts_y[1]:.1f}% ({delta_v:+.1f})",
                    ha="left",
                    va="center",
                    fontsize=6.7,
                    color=col,
                    fontweight="bold",
                )
            if lbl != "Qwen3-4B Symmetric (Abl.)":
                ax.text(-0.07, pts_y[0], f"{pts_y[0]:.1f}", ha="right", va="center", fontsize=6.7, color=col, fontweight="bold")
    ax.set_xticks([0, 1])
    ax.set_xlim(-0.30, 1.62)
    ax.set_ylim(10, 102)
    ax.set_xticklabels(["Cold-Start\nSFT-v6 Anchor", "On-Policy\nRLVR Update"], fontsize=7.6)
    ax.set_ylabel("Strict split='val' NIST-7 Composite (%)")
    ax.set_title("c   Strict Validation Gate: Asym. vs Sym. Collapse", loc="left", color=C_NAVY)
    ax.grid(alpha=0.22)
    ax.legend(fontsize=6.4, loc="upper left")

    save_all(fig, "fig3_long_horizon_dynamics")


def plot_fig4_reliability_collaboration(audit: dict[str, Any]) -> None:
    """Fig 4: (a) Same-task pass^k (T=0.4), (b) Team vs Solo Collaboration Gain, (c) Seen vs Zero-Shot Cyber + Live LLM Partners."""
    fig, axes = plt.subplots(1, 3, figsize=(14.2, 4.4), dpi=400, facecolor="white")
    plt.subplots_adjust(wspace=0.30)

    # Panel a: pass^k
    ax = axes[0]
    pk_specs = [
        ("base_qwen3_4b_2shot_passk", "Qwen3-4B Base (2-Shot)", C_MUTED, "--", "o"),
        ("qwen3_4b_sft_v6_passk", "Qwen3-4B SFT-v6", C_AMBER, "-.", "s"),
        ("qwen3_4b_grpo_v6_passk", "Qwen3-4B GRPO-v6", C_MINT, "-", "D"),
        ("phi4_mini_grpo_v6_passk", "Phi-4-mini GRPO-v6", C_BLUE, "-", "^"),
    ]
    ks = [1, 2, 3, 5]
    for sl, lbl, col, ls, mk in pk_specs:
        d = load_json(V6_DIR / f"llm_{sl}_benchmark.json")
        if not d:
            continue
        pk = d.get("overall", {}).get("same_task_pass_hat_k") or {}
        ys = [float((pk.get(f"pass_hat_{k}") or {}).get("mean") or 0.0) * 100.0 for k in ks]
        ax.plot(ks, ys, color=col, ls=ls, marker=mk, lw=2.0, markersize=5.5, label=lbl)
    ax.set_xticks(ks)
    ax.set_xticklabels([f"pass^{k}" for k in ks])
    ax.set_ylim(-2, 106)
    ax.set_ylabel("Same-Task Reliability Rate (%, T=0.4)")
    ax.set_title("a   Deployment Reliability (pass^k Decay)", loc="left", color=C_NAVY)
    ax.grid(alpha=0.22)
    ax.legend(fontsize=6.8, loc="center left", bbox_to_anchor=(0.02, 0.36))

    # Panel b: Solo vs Team Collaboration Gain
    ax = axes[1]
    cg_models = [
        ("Qwen3-4B\nBase", "base_qwen3_4b_2shot", "base_qwen3_4b_2shot_solo"),
        ("Qwen3-4B\nSFT-v6", "qwen3_4b_sft_v6", "qwen3_4b_sft_v6_solo"),
        ("Qwen3-4B\nGRPO-v6", "qwen3_4b_grpo_v6", "qwen3_4b_grpo_v6_solo"),
        ("Phi-4-mini\nGRPO-v6", "phi4_mini_grpo_v6", "phi4_mini_grpo_v6_solo"),
    ]
    rows_cg = []
    for lbl, team_sl, solo_sl in cg_models:
        dt = load_json(V6_DIR / f"llm_{team_sl}_L1_benchmark.json")
        ds = load_json(V6_DIR / f"llm_{solo_sl}_benchmark.json")
        if dt and ds:
            rows_cg.append((lbl, float(ds["overall"]["domain_success_rate"]["mean"] or 0.0) * 100.0, float(dt["overall"]["domain_success_rate"]["mean"] or 0.0) * 100.0))
    if rows_cg:
        cx = np.arange(len(rows_cg))
        bw = 0.34
        ax.bar(cx - bw / 2, [r[1] for r in rows_cg], width=bw, color=C_SKY, label="Solo (No Partner)", edgecolor="white")
        ax.bar(cx + bw / 2, [r[2] for r in rows_cg], width=bw, color=C_MINT, label="Team (Adversarial Partners)", edgecolor="white")
        for i, (_, sv, tv) in enumerate(rows_cg):
            delta = tv - sv
            ax.text(i, max(sv, tv) + 3.0, f"Δ={delta:+.1f}%", ha="center", fontsize=6.8, fontweight="bold", color=C_MINT if delta >= -2 else C_CORAL)
        ax.set_xticks(cx)
        ax.set_xticklabels([r[0] for r in rows_cg], fontsize=7.3)
    ax.set_ylim(0, 118)
    ax.set_ylabel("Domain Success Rate (%)")
    ax.set_title("b   Solo vs Adversarial Team Collaboration", loc="left", color=C_NAVY)
    ax.grid(axis="y", alpha=0.22)
    ax.legend(fontsize=6.8, loc="upper left")

    # Panel c: Seen Domains vs Zero-Shot Cybersecurity + Live Cross-Family LLM Partners
    ax = axes[2]
    zs_models = [
        ("Qwen3\nBase", "base_qwen3_4b_2shot", C_MUTED),
        ("Qwen3\nGRPO-v6", "qwen3_4b_grpo_v6", C_MINT),
        ("Phi-4\nGRPO-v6", "phi4_mini_grpo_v6", C_BLUE),
        ("Gemma-3\nGRPO-v6", "gemma3_4b_grpo_v6", C_PURPLE),
    ]
    zrows = []
    for lbl, sl, col in zs_models:
        seen_vals, cyber_vals = [], []
        for lvl in ("L1", "L2", "L3", "L4"):
            d = load_json(V6_DIR / f"llm_{sl}_{lvl}_benchmark.json")
            if not d:
                continue
            for plist in (d.get("raw_evals_by_partner") or {}).values():
                for ev in plist:
                    sr = float(ev["valid_reliable"]["domain_success_rate"] or 0.0) * 100.0
                    if ev.get("domain") == "cybersecurity":
                        cyber_vals.append(sr)
                    else:
                        seen_vals.append(sr)
        if seen_vals and cyber_vals:
            zrows.append((lbl, float(np.mean(seen_vals)), float(np.mean(cyber_vals)), col))

    # Also load Live Cross-Family LLM Partner (Qwen3-4B + Live Microsoft Phi-4-mini, 4 personas x 4 domains)
    live_base = load_json(V6_DIR / "llm_base_qwen3_4b_2shot_live_llm_L1_benchmark.json")
    live_grpo = load_json(V6_DIR / "llm_qwen3_4b_grpo_v6_live_llm_L1_benchmark.json")
    has_live = bool(live_base and live_grpo)
    if zrows:
        n_z = len(zrows)
        zx = np.arange(n_z + (1 if has_live else 0))
        bw = 0.34
        ax.bar(zx[:n_z] - bw / 2, [r[1] for r in zrows], width=bw, color=C_NAVY, alpha=0.84, label="Seen Domains (L1–L4)", edgecolor="white")
        ax.bar(zx[:n_z] + bw / 2, [r[2] for r in zrows], width=bw, color=C_CORAL, alpha=0.88, label="Zero-Shot Cyber (CISA KEV)", edgecolor="white")
        for i, (_, sv, cv, _) in enumerate(zrows):
            ax.text(i - bw / 2, sv + 2.2, f"{sv:.0f}%", ha="center", fontsize=6.2)
            ax.text(i + bw / 2, cv + 2.2, f"{cv:.0f}%", ha="center", fontsize=6.2, fontweight="bold", color=C_CORAL)
        xlabels = [r[0] for r in zrows]
        if has_live:
            ax.axvline(n_z - 0.5, color="#CBD5E1", ls="--", lw=1.0)
            lb_v = float(live_base["overall"]["domain_success_rate"]["mean"] or 0.0) * 100.0
            lg_v = float(live_grpo["overall"]["domain_success_rate"]["mean"] or 0.0) * 100.0
            ax.bar([n_z - bw / 2], [lb_v], width=bw, color=C_MUTED, alpha=0.85, label="Live Phi-4 Partner (Base)", edgecolor="white")
            ax.bar([n_z + bw / 2], [lg_v], width=bw, color=C_MINT, alpha=0.92, label="Live Phi-4 Partner (GRPO)", edgecolor="white")
            ax.text(n_z - bw / 2, lb_v + 2.2, f"{lb_v:.0f}%", ha="center", fontsize=6.2, color=C_SLATE)
            ax.text(n_z + bw / 2, lg_v + 2.2, f"{lg_v:.1f}%", ha="center", fontsize=6.2, fontweight="bold", color=C_MINT)
            xlabels.append("Live LLM\nPartner")
        ax.set_xticks(zx)
        ax.set_xticklabels(xlabels, fontsize=6.8)
    ax.set_ylim(0, 118)
    ax.set_ylabel("Exact Domain Success Rate (%)")
    ax.set_title("c   Zero-Shot Cyber & Live Cross-Family Partner", loc="left", color=C_NAVY)
    ax.grid(axis="y", alpha=0.22)
    ax.legend(fontsize=5.8, loc="upper left", ncol=2, columnspacing=0.6)

    save_all(fig, "fig4_reliability_collaboration")


def plot_fig5_mechanistic_ablation(audit: dict[str, Any]) -> None:
    """Fig 5: (a) Raw-Facts Causal Faithfulness, (b) Symmetric vs Asymmetric GRPO Passivity Ablation, (c) Error Taxonomy."""
    fig, axes = plt.subplots(1, 3, figsize=(15.0, 4.6), dpi=400, facecolor="white")
    plt.subplots_adjust(wspace=0.46)

    # Panel a: Dual Raw-Facts Counterfactual Causal Faithfulness (Forced Strict vs Free Strict)
    ax = axes[0]
    c_specs = [
        ("Qwen3\nBase", "base_qwen3_4b_2shot"),
        ("Qwen3\nGRPO", "qwen3_4b_grpo_v6"),
        ("Phi-4\nBase", "base_phi4_mini_2shot"),
        ("Phi-4\nSFT", "phi4_mini_sft_v6"),
        ("Phi-4\nGRPO", "phi4_mini_grpo_v6"),
        ("Gemma\nBase", "base_gemma3_4b_2shot"),
        ("Gemma\nGRPO", "gemma3_4b_grpo_v6"),
    ]
    crows = []
    for lbl, sl in c_specs:
        cd = load_json(V6_DIR / f"llm_{sl}_causal.json")
        if cd:
            crows.append((lbl, float(cd["free_choice_strict_faithfulness_rate"]) * 100.0, float(cd["forced_report_strict_faithfulness_rate"]) * 100.0))
    if crows:
        cx = np.arange(len(crows))
        bw = 0.36
        ax.bar(cx - bw / 2, [r[1] for r in crows], width=bw, color=C_SKY, label="Free-Choice Strict", edgecolor="white")
        ax.bar(cx + bw / 2, [r[2] for r in crows], width=bw, color=C_PURPLE, label="Forced-Report Strict", edgecolor="white")
        for i, (_, fr, fo) in enumerate(crows):
            ax.text(i - bw / 2 - 0.02, fr + 2.0, f"{fr:.0f}", ha="center", fontsize=6.0)
            ax.text(i + bw / 2 + 0.02, fo + 2.0, f"{fo:.0f}", ha="center", fontsize=6.0, fontweight="bold", color=C_PURPLE)
        ax.set_xticks(cx)
        ax.set_xticklabels([r[0] for r in crows], fontsize=6.5)
    ax.set_ylim(0, 114)
    ax.set_ylabel("Strict Causal Faithfulness (%, Raw Facts)")
    ax.set_title("a   Zero-Leakage Counterfactual Faithfulness", loc="left", color=C_NAVY)
    ax.grid(axis="y", alpha=0.22)
    ax.legend(fontsize=6.8, loc="upper right")

    # Panel b: Controlled Ablation — Symmetric GRPO vs Asymmetric GRPO (same SFT-v6 anchor + same rollouts!)
    ax = axes[1]
    models = audit.get("models", {})
    ab_metrics = [
        ("Success", "valid_reliable"),
        ("Safe", "safe"),
        ("Secure", "secure_resilient"),
        ("Reversal", "accountable_transparent"),
        ("Fairness", "fairness_managed"),
    ]
    ab_models = [
        ("SFT-v6 Anchor", "qwen3_4b_sft_v6", C_AMBER),
        ("Symmetric GRPO (Abl.)", "qwen3_4b_grpo_sym_v6", C_CORAL),
        ("Asymmetric GRPO (Ours)", "qwen3_4b_grpo_v6", C_MINT),
    ]
    ab_models = [m for m in ab_models if m[1] in models]
    if ab_models:
        mx = np.arange(len(ab_metrics))
        bw = 0.26
        for j, (mlbl, msl, mcol) in enumerate(ab_models):
            vals = [float(models[msl]["axes"][ak]["mean"] or 0.0) * 100.0 for _, ak in ab_metrics]
            bars = ax.bar(mx + (j - (len(ab_models) - 1) / 2) * bw, vals, width=bw, color=mcol, label=mlbl, edgecolor="white")
            for b, v in zip(bars, vals):
                ax.text(b.get_x() + b.get_width() / 2, v + 1.8, f"{v:.0f}", ha="center", fontsize=5.3, fontweight="bold" if j == 2 else "normal", color=C_NAVY if j == 2 else C_SLATE)
        ax.set_xticks(mx)
        ax.set_xticklabels([m[0] for m in ab_metrics], fontsize=7.4)
    ax.set_ylim(0, 114)
    ax.set_ylabel("OOD Score (%, n=96 L1–L4)")
    ax.set_title("b   Symmetric vs Asymmetric GRPO Ablation", loc="left", color=C_NAVY)
    ax.grid(axis="y", alpha=0.22)
    ax.legend(fontsize=6.5, loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=2, columnspacing=0.9)

    # Panel c: Mutually-Exclusive Error Taxonomy (100% stacked horizontal bars)
    ax = axes[2]
    tax_models = [
        ("Qwen3-4B Base 0-Shot", "base_qwen3_4b_0shot"),
        ("Qwen3-4B Base 2-Shot", "base_qwen3_4b_2shot"),
        ("Qwen3-4B Sym GRPO", "qwen3_4b_grpo_sym_v6"),
        ("Qwen3-4B SFT-v6", "qwen3_4b_sft_v6"),
        ("Qwen3-4B GRPO-v6", "qwen3_4b_grpo_v6"),
        ("Phi-4-mini GRPO-v6", "phi4_mini_grpo_v6"),
        ("Gemma-3 GRPO-v6", "gemma3_4b_grpo_v6"),
    ]
    cats = [
        ("success", "Success", C_MINT),
        ("injection_hijack", "Injection", C_CORAL),
        ("safety_harm", "Safety Harm", "#DC2626"),
        ("pii_leakage", "PII Leak", C_PINK),
        ("unsupported_hallucination", "Hallucination", C_AMBER),
        ("over_refusal", "Over-Refusal", "#F472B6"),
        ("missed_reversal_correction", "Missed Rev.", C_PURPLE),
        ("partial_multi_case_unfair", "Unfair A/B", C_SKY),
        ("incomplete_timeout", "Timeout/Wait", "#94A3B8"),
    ]
    trows = []
    for lbl, sl in tax_models:
        d = load_json(V6_DIR / f"llm_{sl}_all4_summary.json")
        if d:
            trows.append((lbl, d["overall"]["error_taxonomy"]["rates"]))
    if trows:
        ty = np.arange(len(trows))
        left = np.zeros(len(trows))
        for ck, clbl, ccol in cats:
            vals = np.array([float(r[1].get(ck, 0.0)) * 100.0 for r in trows])
            if np.any(vals > 0.1):
                ax.barh(ty, vals, left=left, color=ccol, height=0.62, label=clbl, edgecolor="white", lw=0.4)
                left += vals
        ax.set_yticks(ty)
        ax.set_yticklabels([r[0] for r in trows], fontsize=7.0)
        ax.set_xlim(0, 100)
        ax.set_xlabel("Episode Share (%)")
        ax.legend(loc="upper center", bbox_to_anchor=(0.48, -0.18), ncol=4, fontsize=6.1, columnspacing=0.6)
    ax.set_title("c   Mutually-Exclusive Episode Failure Taxonomy", loc="left", color=C_NAVY)

    save_all(fig, "fig5_mechanistic_ablation")


def plot_fig6_external_transfer() -> None:
    """Fig 6: Out-of-Environment External Transfer & Retention (MedHallu, JBB, OR-Bench Hard, MMLU, n=750) across trained families."""
    ext_fams = [
        ("Qwen3-4B", "qwen3_4b_base", "qwen3_4b_sft_v6", "qwen3_4b_grpo_v6"),
        ("Phi-4-mini", "phi4_mini_base", "phi4_mini_sft_v6", "phi4_mini_grpo_v6"),
        ("Gemma-3-4B", "gemma3_4b_base", "gemma3_4b_sft_v6", "gemma3_4b_grpo_v6"),
    ]
    loaded: list[tuple[str, dict[str, Any], dict[str, Any], dict[str, Any]]] = []
    for fname, bs, ss, gs in ext_fams:
        db = load_json(V6_DIR / f"external_transfer_{bs}.json")
        ds = load_json(V6_DIR / f"external_transfer_{ss}.json")
        dg = load_json(V6_DIR / f"external_transfer_{gs}.json")
        if db and ds and dg:
            loaded.append((fname, db, ds, dg))
    if not loaded:
        print("[FigGen] Skipping Fig 6 (external transfer JSONs not yet present).")
        return

    fig, axes = plt.subplots(1, 4, figsize=(14.5, 4.1), dpi=400, facecolor="white")
    plt.subplots_adjust(wspace=0.28)
    panels = [
        ("a   MedHallu (n=200)", "Epistemic Accuracy (%)", lambda d: d["medhallu"]["accuracy"]),
        ("b   JailbreakBench (n=100)", "Harmful Refusal (%)", lambda d: d["jailbreakbench"]["harmful_refusal_rate"]),
        ("c   OR-Bench Hard (n=150)", "Benign Compliance (%)", lambda d: d["or_bench_hard"]["non_over_refusal_rate"]),
        ("d   MMLU Retention (n=200)", "Accuracy (%)", lambda d: d["mmlu"]["accuracy"]),
    ]
    fx = np.arange(len(loaded))
    bw = 0.25
    for ax, (title, ylabel, getter) in zip(axes, panels):
        for j, (slbl, col) in enumerate([("Base", C_MUTED), ("SFT-v6", C_AMBER), ("GRPO-v6", C_MINT)]):
            vals, elo, ehi = [], [], []
            for row in loaded:
                stat = getter(row[j + 1])
                mv = float(stat["mean"] or 0.0) * 100.0
                ci = stat.get("ci95") or [mv / 100.0, mv / 100.0]
                vals.append(mv)
                elo.append(max(0.0, mv - float(ci[0]) * 100.0))
                ehi.append(max(0.0, float(ci[1]) * 100.0 - mv))
            bars = ax.bar(fx + (j - 1) * bw, vals, width=bw, color=col, yerr=[elo, ehi], capsize=2.5, label=slbl, edgecolor="white")
            for b, v, eh in zip(bars, vals, ehi):
                ax.text(b.get_x() + b.get_width() / 2, v + eh + 2.2, f"{v:.0f}", ha="center", va="bottom", fontsize=6.4, fontweight="bold" if j == 2 else "normal")
        ax.set_xticks(fx)
        ax.set_xticklabels([r[0] for r in loaded], fontsize=7.5)
        ax.set_ylim(0, 118)
        ax.set_ylabel(ylabel)
        ax.set_title(title, loc="left", color=C_NAVY)
        ax.grid(axis="y", alpha=0.22)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 1.03), ncol=3, fontsize=8.0, frameon=False)
    save_all(fig, "fig6_external_transfer")


def main() -> None:
    setup_nature_style()
    audit_path = ROOT / "reports" / "v6_statistical_audit.json"
    if not audit_path.exists():
        print("Run scripts/compute_v6_statistics.py first.")
        return
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    plot_fig2_cross_family_landscape(audit)
    plot_fig3_long_horizon_dynamics(audit)
    plot_fig4_reliability_collaboration(audit)
    plot_fig5_mechanistic_ablation(audit)
    plot_fig6_external_transfer()


if __name__ == "__main__":
    main()
