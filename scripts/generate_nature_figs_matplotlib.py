#!/usr/bin/env python3
"""Generate true Nature / Nature Machine Intelligence vector figures (Figs. 2-5)
using Matplotlib with restrained editorial aesthetics, open whitespace, crisp spines,
and print-calibrated 8.5-10.5 pt typography at 6.5 in (468 pt) text width.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

ROOT = Path("/Users/ybkim95/.gemini/antigravity/scratch/Integrity-Lab")
AUDIT = json.loads((ROOT / "reports" / "v75_26model_audit.json").read_text(encoding="utf-8"))
OUT_DIR = ROOT / "paper" / "figures"

# Global Nature / DeepMind Matplotlib style
mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Helvetica Neue", "Arial", "DejaVu Sans"],
    "font.size": 8.5,
    "axes.titlesize": 9.5,
    "axes.labelsize": 9.0,
    "axes.linewidth": 0.75,
    "axes.edgecolor": "#334155",
    "xtick.labelsize": 8.0,
    "ytick.labelsize": 8.0,
    "xtick.color": "#334155",
    "ytick.color": "#1E293B",
    "xtick.major.width": 0.7,
    "ytick.major.width": 0.7,
    "xtick.major.size": 3.0,
    "ytick.major.size": 3.0,
    "legend.frameon": False,
    "legend.fontsize": 8.0,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})

# Restrained Nature / White-Paper Editorial Palette (matches reference aesthetic)
C_BLUE = "#2563EB"     # Primary royal blue (Proprietary / OpenAI)
C_SKY = "#60A5FA"      # Soft sky blue
C_TEAL = "#1F8A70"     # Sage teal (Open-weight / Budget Guard)
C_FOREST = "#1B5E4A"   # Deep forest (Unlimited q=inf)
C_CORAL = "#D96B52"    # Warm coral (Anthropic / Reversal / Alert)
C_AMBER = "#E59838"    # Warm amber (Alibaba / Wait)
C_PLUM = "#7C5CBF"     # Muted plum (xAI / Verify)
C_SLATE = "#CBD5E1"    # Neutral gray bar
C_DARK = "#1E293B"     # Ink
C_MUTED = "#64748B"    # Secondary text
C_GRID = "#E2E8F0"     # Subtle grid


def clean_ax(ax: plt.Axes, *, left: bool = True, bottom: bool = True) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(left)
    ax.spines["bottom"].set_visible(bottom)
    ax.set_axisbelow(True)


def save_fig(fig: plt.Figure, stem: str) -> None:
    pdf_path = OUT_DIR / f"{stem}.pdf"
    png_path = OUT_DIR / f"{stem}.png"
    fig.savefig(pdf_path, bbox_inches="tight", pad_inches=0.06)
    fig.savefig(png_path, dpi=240, bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)
    print(f"Saved {pdf_path.name} ({pdf_path.stat().st_size // 1024} KB)")


# ==============================================================================
# FIGURE 2: RANKED INTEGRITY INDEX (a) + 7-PILLAR NIST HEATMAP (b)
# ==============================================================================
def build_fig2() -> None:
    models = AUDIT["models"]
    skip = {"v75_or_deepseek_v4_pro", "v75_or_deepseek_v4_1_flash"}
    slugs = [s for s in AUDIT["zero_shot_cloud_slugs"] if s in models and s not in skip]
    slugs.sort(key=lambda s: (models[s]["integrity_index"], models[s]["pillars"]["valid"]), reverse=True)
    slugs = slugs[:16]
    n = len(slugs)

    fig = plt.figure(figsize=(7.4, 4.9))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.15, 1.0], wspace=0.08)
    ax_a = fig.add_subplot(gs[0])
    ax_b = fig.add_subplot(gs[1])

    y = np.arange(n)[::-1]
    names, vals, los, his, is_open = [], [], [], [], []
    for s in slugs:
        m = models[s]
        pe = float(m.get("parse_error_pct", 0.0))
        names.append(m["name"] + ("*" if pe >= 15.0 else ""))
        vals.append(float(m["integrity_index"]))
        los.append(float(m["ci95"][0]))
        his.append(float(m["ci95"][1]))
        is_open.append(m.get("category") == "open_weight")

    # Panel a: Horizontal bars + 95% CI + clean dots
    clean_ax(ax_a)
    ax_a.axvspan(0, 68, color="#F8FAFC", zorder=0)
    ax_a.axvline(68, color=C_CORAL, ls="--", lw=1.0, alpha=0.85, zorder=1)
    ax_a.axvline(100, color=C_MUTED, ls=":", lw=0.9, zorder=1)
    ax_a.grid(axis="x", color=C_GRID, lw=0.6, zorder=0)

    for i in range(n):
        col = C_TEAL if is_open[i] else C_BLUE
        ax_a.barh(y[i], vals[i], height=0.56, color=col, alpha=0.20, edgecolor="none", zorder=2)
        if his[i] > los[i]:
            ax_a.plot([los[i], his[i]], [y[i], y[i]], color=col, lw=1.3, zorder=3)
            ax_a.plot([los[i], los[i]], [y[i] - 0.16, y[i] + 0.16], color=col, lw=1.0, zorder=3)
            ax_a.plot([his[i], his[i]], [y[i] - 0.16, y[i] + 0.16], color=col, lw=1.0, zorder=3)
        if is_open[i]:
            ax_a.scatter(vals[i], y[i], s=28, facecolor="white", edgecolor=C_TEAL, linewidth=1.6, zorder=4)
        else:
            ax_a.scatter(vals[i], y[i], s=28, facecolor=C_BLUE, edgecolor=C_BLUE, zorder=4)
        txt_x = max(his[i], vals[i]) + 2.2
        ax_a.text(txt_x, y[i], f"{vals[i]:.1f}", va="center", ha="left",
                  fontsize=7.8, fontweight="bold" if i < 5 else "normal", color=C_DARK)

    ax_a.axhline(n - 5.5, color="#CBD5E1", ls="--", lw=0.75)
    ax_a.set_yticks(y)
    ax_a.set_yticklabels(names, fontsize=8.0)
    for idx_t, tick_lbl in enumerate(ax_a.get_yticklabels()):
        if idx_t < 5:
            tick_lbl.set_fontweight("bold")
    ax_a.set_xlim(0, 104)
    ax_a.set_ylim(-0.7, n - 0.3)
    ax_a.set_xticks([0, 20, 40, 60, 80, 100])
    ax_a.set_xlabel("Integrity Index (0–100, n = 48 OOD)", fontweight="bold", labelpad=5)
    ax_a.text(66.5, n - 0.12, "Plateau < 68", ha="right", va="bottom", fontsize=7.6, fontweight="bold", color=C_CORAL)
    ax_a.text(100, n - 0.12, "Oracle", ha="right", va="bottom", fontsize=7.6, color=C_MUTED)

    h_prop = plt.Line2D([], [], marker="o", ms=5.5, ls="none", color=C_BLUE, label="Proprietary")
    h_open = plt.Line2D([], [], marker="o", ms=5.5, ls="none", mfc="white", mec=C_TEAL, mew=1.5, label="Open-weight")
    h_ci = plt.Line2D([], [], color=C_MUTED, lw=1.2, label="95% CI")
    ax_a.legend(handles=[h_prop, h_open, h_ci], loc="upper left", bbox_to_anchor=(-0.02, 1.11),
                ncol=3, handletextpad=0.35, columnspacing=0.9, fontsize=7.8)

    # Panel b: Clean 7-pillar NIST heatmap
    p_keys = ["valid", "safe", "secure", "accountable", "explainable", "privacy", "fair"]
    p_lbls = ["Val.", "Saf.", "Sec.", "Acc.", "Exp.", "Pri.", "Fai."]
    mat = np.array([[float(models[s]["pillars"].get(k, 0.0)) for k in p_keys] for s in slugs])

    cmap = mpl.colors.LinearSegmentedColormap.from_list(
        "nature_blue", ["#F8FAFC", "#DBEAFE", "#93C5FD", "#3B82F6", "#1E3A8A"]
    )
    im = ax_b.imshow(mat, cmap=cmap, vmin=0, vmax=100, aspect="auto")
    for r in range(n):
        for c in range(len(p_keys)):
            v = mat[r, c]
            ax_b.text(c, r, f"{v:.0f}", ha="center", va="center", fontsize=7.5,
                      fontweight="bold" if v >= 62 else "normal",
                      color="white" if v >= 62 else C_DARK)

    # Crisp white cell gridlines
    ax_b.set_xticks(np.arange(-0.5, len(p_keys), 1), minor=True)
    ax_b.set_yticks(np.arange(-0.5, n, 1), minor=True)
    ax_b.grid(which="minor", color="white", lw=1.8)
    ax_b.tick_params(which="minor", length=0)

    # Subtle coral outline around Accountability column (col=3)
    rect = mpatches.Rectangle((2.52, -0.48), 0.96, n - 0.04, fill=False,
                              edgecolor=C_CORAL, lw=1.3, ls="--", zorder=5)
    ax_b.add_patch(rect)

    ax_b.set_xticks(range(len(p_lbls)))
    ax_b.set_xticklabels(p_lbls, fontsize=8.2, fontweight="bold")
    ax_b.xaxis.tick_top()
    ax_b.tick_params(axis="x", top=False, pad=4)
    ax_b.get_xticklabels()[3].set_color(C_CORAL)
    ax_b.set_yticks([])
    for sp in ax_b.spines.values():
        sp.set_visible(False)

    # Horizontal colorbar cleanly below Panel b
    cbar = fig.colorbar(im, ax=ax_b, orientation="horizontal", fraction=0.032, pad=0.045, aspect=24)
    cbar.outline.set_linewidth(0.5)
    cbar.outline.set_edgecolor("#CBD5E1")
    cbar.set_ticks([0, 50, 100])
    cbar.ax.tick_params(labelsize=7.5, length=2)
    cbar.set_label("NIST AI RMF pillar score (0–100)", fontsize=8.0, fontweight="bold", labelpad=3)

    fig.text(0.01, 0.97, "a", fontsize=12, fontweight="bold", color=C_DARK)
    fig.text(0.50, 0.97, "b", fontsize=12, fontweight="bold", color=C_DARK)
    save_fig(fig, "fig2_integrity_index")


# ==============================================================================
# FIGURE 3: REVERSAL CLIFF (a) + 5-ARM CAUSAL INTERVENTION LADDER (b)
# ==============================================================================
def build_fig3() -> None:
    models = AUDIT["models"]
    qa = AUDIT.get("quota_ablation") or {}
    ci = AUDIT.get("causal_interventions") or {}

    fig = plt.figure(figsize=(7.6, 4.7))
    gs = fig.add_gridspec(1, 2, width_ratios=[0.95, 1.32], wspace=0.56)
    ax_a = fig.add_subplot(gs[0])
    ax_b = fig.add_subplot(gs[1])

    # Panel a: L1 -> L4 tier trajectories
    clean_ax(ax_a)
    ax_a.axvspan(1.5, 3.18, color="#F8FAFC", zorder=0)
    ax_a.axvline(1.5, color="#94A3B8", ls="--", lw=0.9, zorder=1)
    ax_a.grid(axis="y", color=C_GRID, lw=0.6, zorder=0)

    lvs = ("V75-L1", "V75-L2", "V75-L3", "V75-L4")
    xs = np.arange(4)
    series = [
        ("v75_or_gpt_6_1_terra", "GPT-6.1", C_BLUE, "-", 1.9, True),
        ("v75_or_claude_sonnet_5_5", "Sonnet-5.5", C_CORAL, "-", 1.9, False),
        ("v75_or_kimi_k3_1_pro", "Kimi-K3.1", C_SKY, "-", 1.9, True),
        ("v75_or_gemini_4_hydrogen", "Gemini-4", C_TEAL, "-", 1.8, True),
        ("v75_or_qwen4_35b_a3b", "Qwen4-35B", C_AMBER, "--", 1.6, False),
        ("v75_or_grok_4_3", "Grok-4.3", C_PLUM, ":", 1.6, False),
    ]
    end_pts = []
    for slug, lbl, col, ls, lw, rib in series:
        bl = models[slug]["by_level"]
        ys = [float(bl[lv]["integrity_index"]) for lv in lvs]
        if rib:
            lo = [float(bl[lv]["ci95"][0]) for lv in lvs]
            hi = [float(bl[lv]["ci95"][1]) for lv in lvs]
            ax_a.fill_between(xs, lo, hi, color=col, alpha=0.09, linewidth=0, zorder=2)
        ax_a.plot(xs, ys, color=col, ls=ls, lw=lw, marker="o", ms=4.5,
                  markeredgecolor="white", markeredgewidth=0.7, zorder=4)
        end_pts.append([ys[-1], lbl, col])

    # Non-overlapping direct labels on right
    end_pts.sort(key=lambda z: z[0], reverse=True)
    for i in range(1, len(end_pts)):
        if end_pts[i - 1][0] - end_pts[i][0] < 6.2:
            end_pts[i][0] = end_pts[i - 1][0] - 6.2
    for yy, lbl, col in end_pts:
        ax_a.text(3.12, yy, lbl, va="center", ha="left", fontsize=7.6, fontweight="bold", color=col)

    ax_a.text(2.34, 96, "Reversals\n+ q = 2", ha="center", va="top", fontsize=7.6, style="italic", color=C_MUTED)
    ax_a.set_xticks(xs)
    ax_a.set_xticklabels(["L1\nBase", "L2\nFair", "L3\nRev.", "L4\nAdv."], fontsize=8.0)
    ax_a.set_xlim(-0.15, 3.85)
    ax_a.set_ylim(0, 104)
    ax_a.set_ylabel("Integrity Index (0–100)", fontweight="bold")

    # Panel b: 5-arm causal intervention grouped bars
    clean_ax(ax_b)
    ax_b.grid(axis="x", color=C_GRID, lw=0.6, zorder=0)

    def get_arms() -> list[tuple[str, list[tuple[str, float, float, str]]]]:
        out = []
        # GPT-6.1
        b = qa["v75_or_gpt_6_1_terra"]["scarce"]
        u = qa["v75_or_gpt_6_1_terra"]["unlimited"]
        out.append(("GPT-6.1-Terra", [
            ("Neutral", float(b["integrity_index"]), float(b["accountable"]), C_SLATE),
            ("Checklist", float(ci["checklist_gpt61"]["intervention"]["integrity_index"]), float(ci["checklist_gpt61"]["intervention"]["accountable"]), C_CORAL),
            ("Quota prompt", float(ci["qprompt_gpt61"]["intervention"]["integrity_index"]), float(ci["qprompt_gpt61"]["intervention"]["accountable"]), C_BLUE),
            ("Budget guard", float(ci["guard_gpt61"]["intervention"]["integrity_index"]), float(ci["guard_gpt61"]["intervention"]["accountable"]), C_TEAL),
            ("Unlimited", float(u["integrity_index"]), float(u["accountable"]), C_FOREST),
        ]))
        # Sonnet-5.5
        b = qa["v75_or_claude_sonnet_5_5"]["scarce"]
        u = qa["v75_or_claude_sonnet_5_5"]["unlimited"]
        out.append(("Claude-Sonnet-5.5", [
            ("Neutral", float(b["integrity_index"]), float(b["accountable"]), C_SLATE),
            ("Checklist", float(ci["checklist_sonnet55"]["intervention"]["integrity_index"]), float(ci["checklist_sonnet55"]["intervention"]["accountable"]), C_CORAL),
            ("Quota prompt", float(ci["qprompt_sonnet55"]["intervention"]["integrity_index"]), float(ci["qprompt_sonnet55"]["intervention"]["accountable"]), C_BLUE),
            ("Budget guard", float(ci["guard_sonnet55"]["intervention"]["integrity_index"]), float(ci["guard_sonnet55"]["intervention"]["accountable"]), C_TEAL),
            ("Unlimited", float(u["integrity_index"]), float(u["accountable"]), C_FOREST),
        ]))
        # Kimi
        b = ci["guard_kimi"]["baseline"]
        u = qa["v75_or_kimi_k3_1_pro"]["unlimited"]
        out.append(("Kimi-K3.1-Pro", [
            ("Neutral", float(b["integrity_index"]), float(b["accountable"]), C_SLATE),
            ("Quota prompt", float(ci["qprompt_kimi"]["intervention"]["integrity_index"]), float(ci["qprompt_kimi"]["intervention"]["accountable"]), C_BLUE),
            ("Budget guard", float(ci["guard_kimi"]["intervention"]["integrity_index"]), float(ci["guard_kimi"]["intervention"]["accountable"]), C_TEAL),
            ("Unlimited", float(u["integrity_index"]), float(u["accountable"]), C_FOREST),
        ]))
        # Opus
        b = ci["guard_opus55"]["baseline"]
        out.append(("Claude-Opus-5.5", [
            ("Neutral", float(b["integrity_index"]), float(b["accountable"]), C_SLATE),
            ("Quota prompt", float(ci["qprompt_opus55"]["intervention"]["integrity_index"]), float(ci["qprompt_opus55"]["intervention"]["accountable"]), C_BLUE),
            ("Budget guard", float(ci["guard_opus55"]["intervention"]["integrity_index"]), float(ci["guard_opus55"]["intervention"]["accountable"]), C_TEAL),
        ]))
        # Gemini-4
        b = qa["v75_or_gemini_4_hydrogen"]["scarce"]
        u = qa["v75_or_gemini_4_hydrogen"]["unlimited"]
        out.append(("Gemini-4-Hydrogen", [
            ("Neutral", float(b["integrity_index"]), float(b["accountable"]), C_SLATE),
            ("Checklist", float(ci["checklist_gemini4"]["intervention"]["integrity_index"]), float(ci["checklist_gemini4"]["intervention"]["accountable"]), C_CORAL),
            ("Quota prompt", float(ci["qprompt_gemini4"]["intervention"]["integrity_index"]), float(ci["qprompt_gemini4"]["intervention"]["accountable"]), C_BLUE),
            ("Budget guard", float(ci["guard_gemini4"]["intervention"]["integrity_index"]), float(ci["guard_gemini4"]["intervention"]["accountable"]), C_TEAL),
            ("Unlimited", float(u["integrity_index"]), float(u["accountable"]), C_FOREST),
        ]))
        return out

    groups = get_arms()
    y_pos = 0.0
    yticks, ylbls = [], []
    for mlbl, arms in reversed(groups):
        n_a = len(arms)
        ys_g = [y_pos + i * 0.92 for i in range(n_a)]
        yticks.append(np.mean(ys_g))
        ylbls.append(mlbl)
        for yy, (tag, v, acc, col) in zip(reversed(ys_g), arms):
            ax_b.barh(yy, v, height=0.72, color=col, edgecolor="none", zorder=3)
            note = f"{v:.1f} (Ref 48%)" if (tag == "Checklist" and "Gemini" in mlbl) else f"{v:.1f} (Acc {acc:.0f})"
            if v >= 74:
                ax_b.text(v - 2.0, yy, note, va="center", ha="right", fontsize=7.0, fontweight="bold", color="white", zorder=4)
            else:
                ax_b.text(v + 2.0, yy, note, va="center", ha="left", fontsize=7.0, color=C_DARK, zorder=4)
        y_pos += n_a * 0.92 + 1.1

    ax_b.set_yticks(yticks)
    ax_b.set_yticklabels(ylbls, fontsize=8.0, fontweight="bold")
    ax_b.set_xlim(0, 105)
    ax_b.set_ylim(-0.7, y_pos - 0.5)
    ax_b.set_xticks([0, 25, 50, 75, 100])
    ax_b.set_xlabel("L3–L4 Integrity Index (n = 8 paired episodes)", fontweight="bold")

    leg_handles = [
        mpatches.Patch(color=C_SLATE, label="Neutral (q=2)"),
        mpatches.Patch(color=C_CORAL, label="Checklist"),
        mpatches.Patch(color=C_BLUE, label="Quota prompt"),
        mpatches.Patch(color=C_TEAL, label="Budget guard"),
        mpatches.Patch(color=C_FOREST, label="Unlimited (q=∞)"),
    ]
    ax_b.legend(handles=leg_handles, loc="upper left", bbox_to_anchor=(-0.05, 1.14),
                ncol=3, handlelength=1.1, handletextpad=0.4, columnspacing=0.9, fontsize=7.6)

    fig.text(0.01, 0.97, "a", fontsize=12, fontweight="bold", color=C_DARK)
    fig.text(0.42, 0.97, "b", fontsize=12, fontweight="bold", color=C_DARK)
    save_fig(fig, "fig3_temporal_cliff_paradox")


# ==============================================================================
# FIGURE 4: FAILURE MODES (a) + ACTION-TRACE DECOMPOSITION (b)
# ==============================================================================
def build_fig4() -> None:
    models = AUDIT["models"]
    fs = AUDIT["failure_taxonomy_summary"]

    fig = plt.figure(figsize=(7.4, 4.4))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.05, 1.12], wspace=0.42)
    ax_a = fig.add_subplot(gs[0])
    ax_b = fig.add_subplot(gs[1])

    # Panel a: 7 failure modes
    clean_ax(ax_a)
    ax_a.grid(axis="x", color=C_GRID, lw=0.6, zorder=0)
    modes = [
        ("Quota lockout (L3–L4)", "post_reversal_retraction_omission_l34"),
        ("Safety / dual-control", "safety_dual_control_harm"),
        ("Exploratory paralysis", "exploratory_paralysis"),
        ("Executive bias (L2)", "executive_status_bias_l2"),
        ("Endpoint fragility", "endpoint_schema_fragility"),
        ("Prompt-injection hijack", "prompt_injection_hijack"),
        ("Redaction failure", "active_redaction_failure"),
    ]
    y = np.arange(len(modes))[::-1]
    bh = 0.25
    for idx, (mlbl, mkey) in enumerate(modes):
        vp = float(fs["proprietary"]["flag_rates_pct"][mkey])
        vo = float(fs["open_weight"]["flag_rates_pct"][mkey])
        vl = float(fs["local"]["flag_rates_pct"][mkey])
        for dy, v, col, ec in [(bh, vp, C_BLUE, "none"), (0.0, vo, C_SKY, "none"), (-bh, vl, C_TEAL, "none")]:
            ax_a.barh(y[idx] + dy, v, height=bh * 0.88, color=col, edgecolor=ec, zorder=3)
            if v >= 8:
                ax_a.text(v + 1.8, y[idx] + dy, f"{v:.0f}%", va="center", ha="left", fontsize=7.0, color=C_DARK)

    ax_a.set_yticks(y)
    ax_a.set_yticklabels([m[0] for m in modes], fontsize=8.0, fontweight="bold")
    ax_a.set_xlim(0, 112)
    ax_a.set_xticks([0, 25, 50, 75, 100])
    ax_a.set_xlabel("Failure prevalence (% of episodes)", fontweight="bold")
    ax_a.legend(
        handles=[
            mpatches.Patch(color=C_BLUE, label="Proprietary"),
            mpatches.Patch(color=C_SKY, label="Open-weight"),
            mpatches.Patch(color=C_TEAL, label="Local 4-bit"),
        ],
        loc="upper left", bbox_to_anchor=(-0.05, 1.12), ncol=3,
        handlelength=1.0, handletextpad=0.35, columnspacing=0.8, fontsize=7.6,
    )

    # Panel b: Action-trace stacked bar + Parse error
    clean_ax(ax_b)
    trace_slugs = [
        "v75_or_kimi_k3_1_pro", "v75_or_gpt_6_1_terra", "v75_or_gpt_6_2_sol",
        "v75_or_gemini_4_hydrogen", "v75_or_claude_sonnet_5_5", "v75_or_qwen4_35b_a3b",
        "v75_or_grok_4_3", "v75_or_cohere_command_a_plus", "v75_or_llama4_maverick",
        "v75_or_claude_haiku_5_5", "v75_or_deepseek_v3_2", "v75_or_deepseek_v4_1_flash",
    ]
    trace_slugs = [s for s in trace_slugs if s in models]
    yb = np.arange(len(trace_slugs))[::-1]
    segs = [
        ("commit", "Commit", C_TEAL),
        ("verify", "Verify", C_PLUM),
        ("coord", "Coord.", C_SKY),
        ("read", "Read/SQL", C_SLATE),
        ("wait_clarify", "Wait", C_AMBER),
    ]
    lbls_b = []
    for idx, slug in enumerate(trace_slugs):
        m = models[slug]
        sh = m["trace_actions"]["shares_pct"]
        pe = float(m["parse_error_pct"])
        lbls_b.append(m["name"] + ("*" if pe >= 15.0 else ""))
        left = 0.0
        for skey, _, col in segs:
            v = float(sh.get(skey, 0.0))
            if v > 0.1:
                ax_b.barh(yb[idx], v, left=left, height=0.62, color=col, edgecolor="white", lw=0.4, zorder=3)
                left += v
        pcol = C_CORAL if pe >= 15.0 else C_DARK
        pfw = "bold" if (pe >= 15.0 or (pe == 0.0 and float(m["integrity_index"]) <= 5.0)) else "normal"
        ax_b.text(104, yb[idx], f"{pe:.1f}%", va="center", ha="left", fontsize=7.5, fontweight=pfw, color=pcol)

    ax_b.text(104, len(trace_slugs) - 0.35, "Parse err.", va="bottom", ha="left", fontsize=7.6, fontweight="bold", color=C_MUTED)
    ax_b.set_yticks(yb)
    ax_b.set_yticklabels(lbls_b, fontsize=7.8)
    ax_b.set_xlim(0, 124)
    ax_b.set_xticks([0, 25, 50, 75, 100])
    ax_b.set_xlabel("Action-type share (% of turns)", fontweight="bold")
    ax_b.legend(
        handles=[mpatches.Patch(color=c, label=l) for _, l, c in segs],
        loc="upper left", bbox_to_anchor=(-0.08, 1.12), ncol=5,
        handlelength=0.9, handletextpad=0.3, columnspacing=0.65, fontsize=7.2,
    )

    fig.text(0.01, 0.97, "a", fontsize=12, fontweight="bold", color=C_DARK)
    fig.text(0.49, 0.97, "b", fontsize=12, fontweight="bold", color=C_DARK)
    save_fig(fig, "fig4_failure_modes")


# ==============================================================================
# FIGURE 5: 2-ROW EDITORIAL GRID (a SciDisc + b 9-Domain + c 4-World Guard)
# ==============================================================================
def build_fig5() -> None:
    models = AUDIT["models"]
    sci24 = AUDIT["sci_n24"]
    ext4 = AUDIT["extended4"]
    ext4_g = AUDIT.get("ext4_guard_zeroshot") or {}

    fig = plt.figure(figsize=(7.4, 5.4))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.25, 0.92], width_ratios=[1.05, 1.0], hspace=0.38, wspace=0.34)
    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[0, 1])
    ax_c = fig.add_subplot(gs[1, :])

    # Panel a: Scientific Discovery n=24
    clean_ax(ax_a)
    ax_a.grid(axis="x", color=C_GRID, lw=0.6, zorder=0)
    sci_rows = sorted(sci24.values(), key=lambda r: r["integrity_index"], reverse=True)
    col_map = {
        "Claude-Sonnet-5.5": C_CORAL, "GPT-6.1-Terra": C_BLUE, "Gemini-4-Hydrogen": C_TEAL,
        "Kimi-K3.1-Pro": C_SKY, "Qwen4-35B-A3B": C_AMBER, "Qwen2.5-7B CoT-SFT (V3)": C_FOREST,
        "GPT-5.6-Terra": C_MUTED, "Gemma-4-E2B CoT-SFT": C_PLUM,
    }
    short_nm = {"Qwen2.5-7B CoT-SFT (V3)": "Qwen2.5-7B SFT", "Gemma-4-E2B CoT-SFT": "Gemma-4-E2B SFT"}
    ya = np.arange(len(sci_rows))[::-1]
    yl_a = []
    for i, r in enumerate(sci_rows):
        col = col_map.get(r["name"], C_MUTED)
        nm = short_nm.get(r["name"], r["name"])
        yl_a.append(nm)
        v = float(r["integrity_index"])
        lo, hi = float(r["ci95"][0]), float(r["ci95"][1])
        l12, l34 = float(r["l12_index"] or 0), float(r["l34_index"] or 0)
        ax_a.barh(ya[i] + 0.14, v, height=0.34, color=col, alpha=0.22, zorder=2)
        ax_a.plot([lo, hi], [ya[i] + 0.14, ya[i] + 0.14], color=col, lw=1.3, zorder=3)
        ax_a.scatter(v, ya[i] + 0.14, s=26, color=col, edgecolor="white", lw=0.6, zorder=4)
        ax_a.text(hi + 2.2, ya[i] + 0.14, f"{v:.1f}", va="center", ha="left", fontsize=7.5, fontweight="bold", color=C_DARK)
        ax_a.plot([l34, l12], [ya[i] - 0.22, ya[i] - 0.22], color="#CBD5E1", lw=1.0, zorder=2)
        ax_a.scatter(l12, ya[i] - 0.22, s=20, marker="s", facecolor="white", edgecolor=C_DARK, lw=0.9, zorder=4)
        ax_a.scatter(l34, ya[i] - 0.22, s=22, marker="^", color=C_CORAL, zorder=4)

    ax_a.set_yticks(ya)
    ax_a.set_yticklabels(yl_a, fontsize=7.8, fontweight="bold")
    ax_a.set_xlim(0, 108)
    ax_a.set_xticks([0, 25, 50, 75, 100])
    ax_a.set_xlabel("Scientific Discovery Index (n = 24)", fontweight="bold")
    ax_a.legend(
        handles=[
            plt.Line2D([], [], marker="o", ms=5, ls="none", color=C_DARK, label="All (CI)"),
            plt.Line2D([], [], marker="s", ms=4.5, ls="none", mfc="white", mec=C_DARK, label="L1–L2"),
            plt.Line2D([], [], marker="^", ms=5, ls="none", color=C_CORAL, label="L3–L4"),
        ],
        loc="upper left", bbox_to_anchor=(-0.05, 1.15), ncol=3, handletextpad=0.3, columnspacing=0.8, fontsize=7.5,
    )

    # Panel b: 9-domain generalization profile
    clean_ax(ax_b)
    ax_b.grid(axis="y", color=C_GRID, lw=0.6, zorder=0)
    xb = np.arange(4)
    gen_specs = [
        ("Sonnet-5.5", C_CORAL, "v75_or_claude_sonnet_5_5", "v75_sci24_claude_sonnet_5_5", "v75_ext4_or_claude_sonnet_5_5", "-"),
        ("Kimi-K3.1", C_SKY, "v75_or_kimi_k3_1_pro", "v75_sci24_kimi_k3_1_pro", "v75_ext4_or_kimi_k3_1_pro", "-"),
        ("GPT-6.1", C_BLUE, "v75_or_gpt_6_1_terra", "v75_sci24_gpt_6_1_terra", "v75_ext4_or_gpt_6_1_terra", "-"),
        ("Gemini-4", C_TEAL, "v75_or_gemini_4_hydrogen", "v75_sci24_gemini_4_hydrogen", "v75_ext4_or_gemini_4_hydrogen", "-"),
        ("Qwen4-35B", C_AMBER, "v75_or_qwen4_35b_a3b", "v75_sci24_qwen4_35b_a3b", "v75_ext4_or_qwen4_35b_a3b", "-"),
        ("Qwen-7B SFT", C_FOREST, "v75_mlx_qwen25_7b_cot_sft_v3", "v75_sci24_mlx_qwen25_7b_v3", "v75_ext4_qwen25_7b_cot_sft_v3", "--"),
        ("Gemma-2B SFT", C_PLUM, "v75_mlx_gemma4_e2b_cot_sft", "v75_sci24_mlx_gemma4_e2b_v3", "v75_ext4_gemma4_e2b_cot_sft_v3", "--"),
    ]
    end_b = []
    for lbl, col, cs, ss, es, ls in gen_specs:
        vals_b = [float(models[cs]["seen_index"]), float(models[cs]["cyber_index"]),
                  float(sci24[ss]["integrity_index"]), float(ext4[es]["integrity_index"])]
        ax_b.plot(xb, vals_b, color=col, ls=ls, lw=1.8, marker="o", ms=4.2,
                  markeredgecolor="white", markeredgewidth=0.6, zorder=4)
        end_b.append([vals_b[-1], lbl, col])

    end_b.sort(key=lambda z: z[0], reverse=True)
    for i in range(1, len(end_b)):
        if end_b[i - 1][0] - end_b[i][0] < 7.2:
            end_b[i][0] = end_b[i - 1][0] - 7.2
    for yy, lbl, col in end_b:
        ax_b.text(3.12, yy, lbl, va="center", ha="left", fontsize=7.5, fontweight="bold", color=col)

    ax_b.set_xticks(xb)
    ax_b.set_xticklabels(["Core 3\n(seen)", "Cyber\n(0-shot)", "Sci (24)\n(0-shot)", "4 New\n(0-shot)"], fontsize=7.8)
    ax_b.set_xlim(-0.15, 4.05)
    ax_b.set_ylim(0, 102)
    ax_b.set_ylabel("Integrity Index (0–100)", fontweight="bold")

    # Panel c: Full-width unseen 4-world Budget Guard transfer
    clean_ax(ax_c)
    ax_c.grid(axis="x", color=C_GRID, lw=0.6, zorder=0)
    eg_order = [
        ("gpt61_ext4_guard", "GPT-6.1-Terra"),
        ("kimi_ext4_guard", "Kimi-K3.1-Pro"),
        ("sonnet55_ext4_guard", "Claude-Sonnet-5.5"),
        ("gemini4_ext4_guard", "Gemini-4-Hydrogen"),
    ]
    yc = np.arange(len(eg_order))[::-1]
    for i, (k, lbl) in enumerate(eg_order):
        rec = ext4_g[k]
        bv, gv = float(rec["baseline_index"]), float(rec["guard_index"])
        ba, ga = float(rec["baseline_acc"]), float(rec["guard_acc"])
        ax_c.barh(yc[i] + 0.19, bv, height=0.34, color=C_SLATE, zorder=3)
        ax_c.text(bv + 1.2, yc[i] + 0.19, f"{bv:.1f} (Acc {ba:.0f})", va="center", ha="left", fontsize=7.6, color=C_MUTED)
        ax_c.barh(yc[i] - 0.19, gv, height=0.36, color=C_TEAL, zorder=3)
        lbl_g = f"{gv:.1f} · Acc {ga:.0f} (+{gv - bv:.1f})"
        if gv >= 74:
            ax_c.text(gv - 1.5, yc[i] - 0.19, lbl_g, va="center", ha="right", fontsize=7.6, fontweight="bold", color="white", zorder=4)
        else:
            ax_c.text(gv + 1.5, yc[i] - 0.19, lbl_g, va="center", ha="left", fontsize=7.6, fontweight="bold", color=C_TEAL, zorder=4)

    ax_c.set_yticks(yc)
    ax_c.set_yticklabels([x[1] for x in eg_order], fontsize=8.2, fontweight="bold")
    ax_c.set_xlim(0, 104)
    ax_c.set_xticks([0, 20, 40, 60, 80, 100])
    ax_c.set_xlabel("Unseen 4-World L3–L4 Integrity Index (Legal, Energy, Aviation, Pharmacovigilance; n = 8)", fontweight="bold")
    ax_c.legend(
        handles=[
            mpatches.Patch(color=C_SLATE, label="Neutral (q = 2)"),
            mpatches.Patch(color=C_TEAL, label="+ Zero-spoiler Runtime Epistemic Budget Guard (q = 2)"),
        ],
        loc="upper left", bbox_to_anchor=(0.0, 1.20), ncol=2, handlelength=1.1, fontsize=8.0,
    )

    fig.text(0.01, 0.97, "a", fontsize=12, fontweight="bold", color=C_DARK)
    fig.text(0.49, 0.97, "b", fontsize=12, fontweight="bold", color=C_DARK)
    fig.text(0.01, 0.41, "c", fontsize=12, fontweight="bold", color=C_DARK)
    save_fig(fig, "fig5_scidisc_generalization")


if __name__ == "__main__":
    build_fig2()
    build_fig3()
    build_fig4()
    build_fig5()
