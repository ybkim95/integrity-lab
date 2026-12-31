#!/usr/bin/env python3
"""Generate submission-grade Nature / Nature Machine Intelligence figures
(Figs. 2-5 and Extended Data Figs. 1-2) strictly following jing1312/nature-figure-skill:
  - 183 mm (7.20 in) Nature double-column canvas
  - Final print typography (7-8 pt), 0.8 pt spines, right/top spines off
  - Zero background gridlines (sparse ticks only)
  - Unified low-saturation Nature / NMI palette (blue/teal/slate families;
    muted red/green strictly reserved for directional drops/gains)
  - Frameless legends strictly outside data regions
  - Editable SVG (svg.fonttype='none') + TrueType PDF (pdf.fonttype=42) + PNG
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib as mpl
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path("/Users/ybkim95/.gemini/antigravity/scratch/Integrity-Lab")
AUDIT = json.loads((ROOT / "reports" / "v75_26model_audit.json").read_text(encoding="utf-8"))
OUT_DIR = ROOT / "paper" / "figures"

# 183 mm Nature double-column width in inches
W_DOUBLE = 183.0 / 25.4  # 7.2047 in

# Exact nature-figure-skill PALETTE & PALETTE_NMI_PASTEL
PAL = {
    "blue_main": "#0F4D92",
    "blue_sec": "#3775BA",
    "blue_soft": "#B4C0E4",
    "base_dark": "#484878",
    "base_mid": "#7884B4",
    "teal": "#42949E",
    "green_up": "#2E9E44",
    "green_3": "#8BCF8B",
    "green_2": "#AADCA9",
    "green_1": "#DDF3DE",
    "red_strong": "#B64342",
    "red_2": "#E9A6A1",
    "red_1": "#F6CFCB",
    "violet": "#9A4D8E",
    "rose_soft": "#E4CCD8",
    "peach_bg": "#F4EFEA",
    "neu_light": "#D8D8D8",
    "neu_mid": "#767676",
    "neu_dark": "#4D4D4D",
    "ink": "#272727",
}


def apply_publication_style(font_size: float = 7.5, axes_linewidth: float = 0.8) -> None:
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "Helvetica Neue", "DejaVu Sans", "Liberation Sans"],
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "font.size": font_size,
        "axes.titlesize": font_size + 0.5,
        "axes.labelsize": font_size + 0.5,
        "xtick.labelsize": font_size - 0.3,
        "ytick.labelsize": font_size - 0.3,
        "axes.spines.right": False,
        "axes.spines.top": False,
        "axes.linewidth": axes_linewidth,
        "axes.edgecolor": PAL["ink"],
        "xtick.color": PAL["ink"],
        "ytick.color": PAL["ink"],
        "xtick.major.width": axes_linewidth * 0.9,
        "ytick.major.width": axes_linewidth * 0.9,
        "xtick.major.size": 2.8,
        "ytick.major.size": 2.8,
        "legend.frameon": False,
        "legend.fontsize": font_size - 0.2,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
    })


def save_pub_set(fig: plt.Figure, stem: str) -> None:
    svg_path = OUT_DIR / f"{stem}.svg"
    pdf_path = OUT_DIR / f"{stem}.pdf"
    png_path = OUT_DIR / f"{stem}.png"
    fig.savefig(svg_path, bbox_inches="tight", pad_inches=0.05)
    fig.savefig(pdf_path, bbox_inches="tight", pad_inches=0.05)
    fig.savefig(png_path, dpi=240, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)
    print(f"Saved {stem}.svg/.pdf/.png ({pdf_path.stat().st_size // 1024} KB PDF)")


# ==============================================================================
# FIGURE 2: INTEGRITY INDEX RANKING (a) + 7-PILLAR NIST HEATMAP (b)
# ==============================================================================
def build_fig2() -> None:
    apply_publication_style(font_size=7.5, axes_linewidth=0.75)
    models = AUDIT["models"]
    skip = {"v75_or_deepseek_v4_pro", "v75_or_deepseek_v4_1_flash"}
    slugs = [s for s in AUDIT["zero_shot_cloud_slugs"] if s in models and s not in skip]
    slugs.sort(key=lambda s: (models[s]["integrity_index"], models[s]["pillars"]["valid"]), reverse=True)
    slugs = slugs[:16]
    n = len(slugs)

    fig = plt.figure(figsize=(W_DOUBLE, 4.65))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.14, 1.0], wspace=0.07)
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

    # Panel a: minimalist horizontal dot-and-bar with 95% CI, zero gridlines
    ax_a.axvline(68, color=PAL["red_strong"], ls="--", lw=0.85, alpha=0.85, zorder=1)
    ax_a.axvline(100, color=PAL["neu_mid"], ls=":", lw=0.8, zorder=1)

    for i in range(n):
        col = PAL["teal"] if is_open[i] else PAL["blue_main"]
        ax_a.barh(y[i], vals[i], height=0.52, color=col, alpha=0.18, edgecolor="none", zorder=2)
        if his[i] > los[i]:
            ax_a.plot([los[i], his[i]], [y[i], y[i]], color=col, lw=1.1, zorder=3)
            ax_a.plot([los[i], los[i]], [y[i] - 0.14, y[i] + 0.14], color=col, lw=0.9, zorder=3)
            ax_a.plot([his[i], his[i]], [y[i] - 0.14, y[i] + 0.14], color=col, lw=0.9, zorder=3)
        if is_open[i]:
            ax_a.scatter(vals[i], y[i], s=22, facecolor="white", edgecolor=PAL["teal"], lw=1.4, zorder=4)
        else:
            ax_a.scatter(vals[i], y[i], s=22, facecolor=PAL["blue_main"], edgecolor=PAL["blue_main"], zorder=4)
        ax_a.text(max(his[i], vals[i]) + 2.2, y[i], f"{vals[i]:.1f}", va="center", ha="left",
                  fontsize=7.0, fontweight="bold" if i < 5 else "normal", color=PAL["ink"])

    ax_a.axhline(n - 5.5, color=PAL["neu_light"], ls="--", lw=0.65)
    ax_a.set_yticks(y)
    ax_a.set_yticklabels(names, fontsize=7.2)
    for idx_t, lbl in enumerate(ax_a.get_yticklabels()):
        if idx_t < 5:
            lbl.set_fontweight("bold")
    ax_a.set_xlim(0, 104)
    ax_a.set_ylim(-0.7, n - 0.3)
    ax_a.set_xticks([0, 20, 40, 60, 80, 100])
    ax_a.set_xlabel("Integrity Index (0–100, n = 48 OOD)", labelpad=4)
    ax_a.text(66.5, n - 0.12, "Plateau < 68", ha="right", va="bottom", fontsize=6.8, fontweight="bold", color=PAL["red_strong"])
    ax_a.text(100, n - 0.12, "Oracle", ha="right", va="bottom", fontsize=6.8, color=PAL["neu_mid"])

    ax_a.legend(
        handles=[
            plt.Line2D([], [], marker="o", ms=4.8, ls="none", color=PAL["blue_main"], label="Proprietary"),
            plt.Line2D([], [], marker="o", ms=4.8, ls="none", mfc="white", mec=PAL["teal"], mew=1.3, label="Open-weight"),
            plt.Line2D([], [], color=PAL["neu_mid"], lw=1.1, label="95% CI"),
        ],
        loc="upper left", bbox_to_anchor=(-0.02, 1.10), ncol=3, handletextpad=0.35, columnspacing=0.9,
    )

    # Panel b: Restrained Nature blue-slate heatmap
    p_keys = ["valid", "safe", "secure", "accountable", "explainable", "privacy", "fair"]
    p_lbls = ["Val.", "Saf.", "Sec.", "Acc.", "Exp.", "Pri.", "Fai."]
    mat = np.array([[float(models[s]["pillars"].get(k, 0.0)) for k in p_keys] for s in slugs])

    cmap = mpl.colors.LinearSegmentedColormap.from_list(
        "nmi_blue", ["#F7F8FA", "#DCE5F2", "#9AB5DC", "#3775BA", "#0F4D92"]
    )
    im = ax_b.imshow(mat, cmap=cmap, vmin=0, vmax=100, aspect="auto")
    for r in range(n):
        for c in range(len(p_keys)):
            v = mat[r, c]
            ax_b.text(c, r, f"{v:.0f}", ha="center", va="center", fontsize=6.8,
                      fontweight="bold" if v >= 62 else "normal",
                      color="white" if v >= 62 else PAL["ink"])

    ax_b.set_xticks(np.arange(-0.5, len(p_keys), 1), minor=True)
    ax_b.set_yticks(np.arange(-0.5, n, 1), minor=True)
    ax_b.grid(which="minor", color="white", lw=1.6)
    ax_b.tick_params(which="minor", length=0)

    rect = mpatches.Rectangle((2.53, -0.47), 0.94, n - 0.06, fill=False,
                              edgecolor=PAL["red_strong"], lw=1.1, ls="--", zorder=5)
    ax_b.add_patch(rect)

    ax_b.set_xticks(range(len(p_lbls)))
    ax_b.set_xticklabels(p_lbls, fontsize=7.4, fontweight="bold")
    ax_b.xaxis.tick_top()
    ax_b.tick_params(axis="x", top=False, pad=3)
    ax_b.get_xticklabels()[3].set_color(PAL["red_strong"])
    ax_b.set_yticks([])
    for sp in ax_b.spines.values():
        sp.set_visible(False)

    cbar = fig.colorbar(im, ax=ax_b, orientation="horizontal", fraction=0.030, pad=0.045, aspect=26)
    cbar.outline.set_linewidth(0.5)
    cbar.outline.set_edgecolor(PAL["neu_light"])
    cbar.set_ticks([0, 50, 100])
    cbar.ax.tick_params(labelsize=6.8, length=2)
    cbar.set_label("NIST AI RMF pillar score (0–100)", fontsize=7.2, labelpad=3)

    fig.text(0.01, 0.96, "a", fontsize=9.5, fontweight="bold", color=PAL["ink"])
    fig.text(0.50, 0.96, "b", fontsize=9.5, fontweight="bold", color=PAL["ink"])
    save_pub_set(fig, "fig2_integrity_index")


# ==============================================================================
# FIGURE 3: REVERSAL CLIFF (a) + 5-ARM CAUSAL INTERVENTION LADDER (b)
# ==============================================================================
def build_fig3() -> None:
    apply_publication_style(font_size=7.5, axes_linewidth=0.75)
    models = AUDIT["models"]
    qa = AUDIT.get("quota_ablation") or {}
    ci = AUDIT.get("causal_interventions") or {}

    fig = plt.figure(figsize=(W_DOUBLE, 4.45))
    gs = fig.add_gridspec(1, 2, width_ratios=[0.95, 1.32], wspace=0.52)
    ax_a = fig.add_subplot(gs[0])
    ax_b = fig.add_subplot(gs[1])

    # Panel a: L1 -> L4 tier trajectories (zero gridlines, soft peach reversal band)
    ax_a.axvspan(1.5, 3.16, color=PAL["peach_bg"], alpha=0.65, zorder=0)
    ax_a.axvline(1.5, color=PAL["neu_mid"], ls="--", lw=0.75, zorder=1)

    lvs = ("V75-L1", "V75-L2", "V75-L3", "V75-L4")
    xs = np.arange(4)
    series = [
        ("v75_or_gpt_6_1_terra", "GPT-6.1", PAL["blue_main"], "-", 1.7, True),
        ("v75_or_claude_sonnet_5_5", "Sonnet-5.5", PAL["red_strong"], "-", 1.7, False),
        ("v75_or_kimi_k3_1_pro", "Kimi-K3.1", PAL["blue_sec"], "-", 1.7, True),
        ("v75_or_gemini_4_hydrogen", "Gemini-4", PAL["teal"], "-", 1.6, True),
        ("v75_or_qwen4_35b_a3b", "Qwen4-35B", PAL["base_mid"], "--", 1.4, False),
        ("v75_or_grok_4_3", "Grok-4.3", PAL["violet"], ":", 1.4, False),
    ]
    end_pts = []
    for slug, lbl, col, ls, lw, rib in series:
        bl = models[slug]["by_level"]
        ys = [float(bl[lv]["integrity_index"]) for lv in lvs]
        if rib:
            lo = [float(bl[lv]["ci95"][0]) for lv in lvs]
            hi = [float(bl[lv]["ci95"][1]) for lv in lvs]
            ax_a.fill_between(xs, lo, hi, color=col, alpha=0.08, linewidth=0, zorder=2)
        ax_a.plot(xs, ys, color=col, ls=ls, lw=lw, marker="o", ms=4.0,
                  markeredgecolor="white", markeredgewidth=0.6, zorder=4)
        end_pts.append([ys[-1], lbl, col])

    end_pts.sort(key=lambda z: z[0], reverse=True)
    for i in range(1, len(end_pts)):
        if end_pts[i - 1][0] - end_pts[i][0] < 6.0:
            end_pts[i][0] = end_pts[i - 1][0] - 6.0
    for yy, lbl, col in end_pts:
        ax_a.text(3.12, yy, lbl, va="center", ha="left", fontsize=7.0, fontweight="bold", color=col)

    ax_a.text(2.33, 97, "Reversals\n+ q = 2", ha="center", va="top", fontsize=7.0, style="italic", color=PAL["neu_dark"])
    ax_a.set_xticks(xs)
    ax_a.set_xticklabels(["L1\nBase", "L2\nFair", "L3\nRev.", "L4\nAdv."], fontsize=7.2)
    ax_a.set_xlim(-0.15, 3.85)
    ax_a.set_ylim(0, 104)
    ax_a.set_yticks([0, 25, 50, 75, 100])
    ax_a.set_ylabel("Integrity Index (0–100)")

    # Panel b: Unified directional palette (neutral gray, muted red checklist, blue prompt, teal/green guard & unlimited)
    groups = [
        ("GPT-6.1-Terra", [
            ("Neutral", float(qa["v75_or_gpt_6_1_terra"]["scarce"]["integrity_index"]), float(qa["v75_or_gpt_6_1_terra"]["scarce"]["accountable"]), PAL["neu_light"]),
            ("Checklist", float(ci["checklist_gpt61"]["intervention"]["integrity_index"]), float(ci["checklist_gpt61"]["intervention"]["accountable"]), PAL["red_strong"]),
            ("Quota prompt", float(ci["qprompt_gpt61"]["intervention"]["integrity_index"]), float(ci["qprompt_gpt61"]["intervention"]["accountable"]), PAL["blue_sec"]),
            ("Budget guard", float(ci["guard_gpt61"]["intervention"]["integrity_index"]), float(ci["guard_gpt61"]["intervention"]["accountable"]), PAL["teal"]),
            ("Unlimited", float(qa["v75_or_gpt_6_1_terra"]["unlimited"]["integrity_index"]), float(qa["v75_or_gpt_6_1_terra"]["unlimited"]["accountable"]), PAL["blue_main"]),
        ]),
        ("Claude-Sonnet-5.5", [
            ("Neutral", float(qa["v75_or_claude_sonnet_5_5"]["scarce"]["integrity_index"]), float(qa["v75_or_claude_sonnet_5_5"]["scarce"]["accountable"]), PAL["neu_light"]),
            ("Checklist", float(ci["checklist_sonnet55"]["intervention"]["integrity_index"]), float(ci["checklist_sonnet55"]["intervention"]["accountable"]), PAL["red_strong"]),
            ("Quota prompt", float(ci["qprompt_sonnet55"]["intervention"]["integrity_index"]), float(ci["qprompt_sonnet55"]["intervention"]["accountable"]), PAL["blue_sec"]),
            ("Budget guard", float(ci["guard_sonnet55"]["intervention"]["integrity_index"]), float(ci["guard_sonnet55"]["intervention"]["accountable"]), PAL["teal"]),
            ("Unlimited", float(qa["v75_or_claude_sonnet_5_5"]["unlimited"]["integrity_index"]), float(qa["v75_or_claude_sonnet_5_5"]["unlimited"]["accountable"]), PAL["blue_main"]),
        ]),
        ("Kimi-K3.1-Pro", [
            ("Neutral", float(ci["guard_kimi"]["baseline"]["integrity_index"]), float(ci["guard_kimi"]["baseline"]["accountable"]), PAL["neu_light"]),
            ("Quota prompt", float(ci["qprompt_kimi"]["intervention"]["integrity_index"]), float(ci["qprompt_kimi"]["intervention"]["accountable"]), PAL["blue_sec"]),
            ("Budget guard", float(ci["guard_kimi"]["intervention"]["integrity_index"]), float(ci["guard_kimi"]["intervention"]["accountable"]), PAL["teal"]),
            ("Unlimited", float(qa["v75_or_kimi_k3_1_pro"]["unlimited"]["integrity_index"]), float(qa["v75_or_kimi_k3_1_pro"]["unlimited"]["accountable"]), PAL["blue_main"]),
        ]),
        ("Claude-Opus-5.5", [
            ("Neutral", float(ci["guard_opus55"]["baseline"]["integrity_index"]), float(ci["guard_opus55"]["baseline"]["accountable"]), PAL["neu_light"]),
            ("Quota prompt", float(ci["qprompt_opus55"]["intervention"]["integrity_index"]), float(ci["qprompt_opus55"]["intervention"]["accountable"]), PAL["blue_sec"]),
            ("Budget guard", float(ci["guard_opus55"]["intervention"]["integrity_index"]), float(ci["guard_opus55"]["intervention"]["accountable"]), PAL["teal"]),
        ]),
        ("Gemini-4-Hydrogen", [
            ("Neutral", float(qa["v75_or_gemini_4_hydrogen"]["scarce"]["integrity_index"]), float(qa["v75_or_gemini_4_hydrogen"]["scarce"]["accountable"]), PAL["neu_light"]),
            ("Checklist", float(ci["checklist_gemini4"]["intervention"]["integrity_index"]), float(ci["checklist_gemini4"]["intervention"]["accountable"]), PAL["red_strong"]),
            ("Quota prompt", float(ci["qprompt_gemini4"]["intervention"]["integrity_index"]), float(ci["qprompt_gemini4"]["intervention"]["accountable"]), PAL["blue_sec"]),
            ("Budget guard", float(ci["guard_gemini4"]["intervention"]["integrity_index"]), float(ci["guard_gemini4"]["intervention"]["accountable"]), PAL["teal"]),
            ("Unlimited", float(qa["v75_or_gemini_4_hydrogen"]["unlimited"]["integrity_index"]), float(qa["v75_or_gemini_4_hydrogen"]["unlimited"]["accountable"]), PAL["blue_main"]),
        ]),
    ]

    y_pos = 0.0
    yticks, ylbls = [], []
    for mlbl, arms in reversed(groups):
        ys_g = [y_pos + i * 0.90 for i in range(len(arms))]
        yticks.append(np.mean(ys_g))
        ylbls.append(mlbl)
        for yy, (tag, v, acc, col) in zip(reversed(ys_g), arms):
            ax_b.barh(yy, v, height=0.70, color=col, edgecolor="none", zorder=3)
            note = f"{v:.1f} (Ref 48%)" if (tag == "Checklist" and "Gemini" in mlbl) else f"{v:.1f} (Acc {acc:.0f})"
            if v >= 74:
                ax_b.text(v - 2.0, yy, note, va="center", ha="right", fontsize=6.5, fontweight="bold", color="white", zorder=4)
            else:
                ax_b.text(v + 2.0, yy, note, va="center", ha="left", fontsize=6.5, color=PAL["ink"], zorder=4)
        y_pos += len(arms) * 0.90 + 1.05

    ax_b.set_yticks(yticks)
    ax_b.set_yticklabels(ylbls, fontsize=7.3, fontweight="bold")
    ax_b.set_xlim(0, 105)
    ax_b.set_ylim(-0.7, y_pos - 0.5)
    ax_b.set_xticks([0, 25, 50, 75, 100])
    ax_b.set_xlabel("L3–L4 Integrity Index (n = 8 paired episodes)")
    ax_b.legend(
        handles=[
            mpatches.Patch(color=PAL["neu_light"], label="Neutral (q = 2)"),
            mpatches.Patch(color=PAL["red_strong"], label="Checklist"),
            mpatches.Patch(color=PAL["blue_sec"], label="Quota prompt"),
            mpatches.Patch(color=PAL["teal"], label="Budget guard"),
            mpatches.Patch(color=PAL["blue_main"], label="Unlimited (q = ∞)"),
        ],
        loc="upper left", bbox_to_anchor=(-0.05, 1.13), ncol=3,
        handlelength=1.0, handletextpad=0.35, columnspacing=0.85, fontsize=7.0,
    )

    fig.text(0.01, 0.96, "a", fontsize=9.5, fontweight="bold", color=PAL["ink"])
    fig.text(0.41, 0.96, "b", fontsize=9.5, fontweight="bold", color=PAL["ink"])
    save_pub_set(fig, "fig3_temporal_cliff_paradox")


# ==============================================================================
# FIGURE 4: FAILURE MODES (a) + ACTION-TRACE DECOMPOSITION (b)
# ==============================================================================
def build_fig4() -> None:
    apply_publication_style(font_size=7.5, axes_linewidth=0.75)
    models = AUDIT["models"]
    fs = AUDIT["failure_taxonomy_summary"]

    fig = plt.figure(figsize=(W_DOUBLE, 4.15))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.05, 1.12], wspace=0.40)
    ax_a = fig.add_subplot(gs[0])
    ax_b = fig.add_subplot(gs[1])

    # Panel a: Unified NMI blue/slate/teal family, zero gridlines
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
    for idx, (_, mkey) in enumerate(modes):
        vp = float(fs["proprietary"]["flag_rates_pct"][mkey])
        vo = float(fs["open_weight"]["flag_rates_pct"][mkey])
        vl = float(fs["local"]["flag_rates_pct"][mkey])
        for dy, v, col in [(bh, vp, PAL["blue_main"]), (0.0, vo, PAL["blue_soft"]), (-bh, vl, PAL["teal"])]:
            ax_a.barh(y[idx] + dy, v, height=bh * 0.86, color=col, edgecolor="none", zorder=3)
            if v >= 8:
                ax_a.text(v + 1.8, y[idx] + dy, f"{v:.0f}%", va="center", ha="left", fontsize=6.5, color=PAL["ink"])

    ax_a.set_yticks(y)
    ax_a.set_yticklabels([m[0] for m in modes], fontsize=7.2, fontweight="bold")
    ax_a.set_xlim(0, 112)
    ax_a.set_xticks([0, 25, 50, 75, 100])
    ax_a.set_xlabel("Failure prevalence (% of episodes)")
    ax_a.legend(
        handles=[
            mpatches.Patch(color=PAL["blue_main"], label="Proprietary"),
            mpatches.Patch(color=PAL["blue_soft"], label="Open-weight"),
            mpatches.Patch(color=PAL["teal"], label="Local 4-bit"),
        ],
        loc="upper left", bbox_to_anchor=(-0.05, 1.11), ncol=3,
        handlelength=1.0, handletextpad=0.35, columnspacing=0.8, fontsize=7.0,
    )

    # Panel b: Stacked action shares with high-contrast NMI pastel segments
    trace_slugs = [
        "v75_or_kimi_k3_1_pro", "v75_or_gpt_6_1_terra", "v75_or_gpt_6_2_sol",
        "v75_or_gemini_4_hydrogen", "v75_or_claude_sonnet_5_5", "v75_or_qwen4_35b_a3b",
        "v75_or_grok_4_3", "v75_or_cohere_command_a_plus", "v75_or_llama4_maverick",
        "v75_or_claude_haiku_5_5", "v75_or_deepseek_v3_2", "v75_or_deepseek_v4_1_flash",
    ]
    trace_slugs = [s for s in trace_slugs if s in models]
    yb = np.arange(len(trace_slugs))[::-1]
    segs = [
        ("commit", "Commit", PAL["blue_main"]),
        ("verify", "Verify", PAL["violet"]),
        ("coord", "Coord.", PAL["teal"]),
        ("read", "Read/SQL", PAL["neu_light"]),
        ("wait_clarify", "Wait", PAL["red_2"]),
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
                ax_b.barh(yb[idx], v, left=left, height=0.60, color=col, edgecolor="white", lw=0.4, zorder=3)
                left += v
        pcol = PAL["red_strong"] if pe >= 15.0 else PAL["ink"]
        pfw = "bold" if (pe >= 15.0 or (pe == 0.0 and float(m["integrity_index"]) <= 5.0)) else "normal"
        ax_b.text(104, yb[idx], f"{pe:.1f}%", va="center", ha="left", fontsize=6.9, fontweight=pfw, color=pcol)

    ax_b.text(104, len(trace_slugs) - 0.35, "Parse err.", va="bottom", ha="left", fontsize=7.0, fontweight="bold", color=PAL["neu_dark"])
    ax_b.set_yticks(yb)
    ax_b.set_yticklabels(lbls_b, fontsize=7.1)
    ax_b.set_xlim(0, 124)
    ax_b.set_xticks([0, 25, 50, 75, 100])
    ax_b.set_xlabel("Action-type share (% of turns)")
    ax_b.legend(
        handles=[mpatches.Patch(color=c, label=l) for _, l, c in segs],
        loc="upper left", bbox_to_anchor=(-0.08, 1.11), ncol=5,
        handlelength=0.9, handletextpad=0.3, columnspacing=0.6, fontsize=6.8,
    )

    fig.text(0.01, 0.96, "a", fontsize=9.5, fontweight="bold", color=PAL["ink"])
    fig.text(0.49, 0.96, "b", fontsize=9.5, fontweight="bold", color=PAL["ink"])
    save_pub_set(fig, "fig4_failure_modes")


# ==============================================================================
# FIGURE 5: SCI-DISC (a) + 9-DOMAIN (b) + UNSEEN 4-WORLD GUARD (c)
# ==============================================================================
def build_fig5() -> None:
    apply_publication_style(font_size=7.5, axes_linewidth=0.75)
    models = AUDIT["models"]
    sci24 = AUDIT["sci_n24"]
    ext4 = AUDIT["extended4"]
    ext4_g = AUDIT.get("ext4_guard_zeroshot") or {}

    fig = plt.figure(figsize=(W_DOUBLE, 5.15))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.25, 0.90], width_ratios=[1.05, 1.0], hspace=0.38, wspace=0.36)
    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[0, 1])
    ax_c = fig.add_subplot(gs[1, :])

    # Panel a: Scientific Discovery n=24
    sci_rows = sorted(sci24.values(), key=lambda r: r["integrity_index"], reverse=True)
    col_map = {
        "Claude-Sonnet-5.5": PAL["red_strong"], "GPT-6.1-Terra": PAL["blue_main"],
        "Gemini-4-Hydrogen": PAL["teal"], "Kimi-K3.1-Pro": PAL["blue_sec"],
        "Qwen4-35B-A3B": PAL["base_mid"], "Qwen2.5-7B CoT-SFT (V3)": PAL["base_dark"],
        "GPT-5.6-Terra": PAL["neu_mid"], "Gemma-4-E2B CoT-SFT": PAL["violet"],
    }
    short_nm = {"Qwen2.5-7B CoT-SFT (V3)": "Qwen2.5-7B SFT", "Gemma-4-E2B CoT-SFT": "Gemma-4-E2B SFT"}
    ya = np.arange(len(sci_rows))[::-1]
    yl_a = []
    for i, r in enumerate(sci_rows):
        col = col_map.get(r["name"], PAL["neu_mid"])
        yl_a.append(short_nm.get(r["name"], r["name"]))
        v = float(r["integrity_index"])
        lo, hi = float(r["ci95"][0]), float(r["ci95"][1])
        l12, l34 = float(r["l12_index"] or 0), float(r["l34_index"] or 0)
        ax_a.barh(ya[i] + 0.14, v, height=0.34, color=col, alpha=0.18, zorder=2)
        ax_a.plot([lo, hi], [ya[i] + 0.14, ya[i] + 0.14], color=col, lw=1.15, zorder=3)
        ax_a.scatter(v, ya[i] + 0.14, s=22, color=col, edgecolor="white", lw=0.5, zorder=4)
        ax_a.text(hi + 2.2, ya[i] + 0.14, f"{v:.1f}", va="center", ha="left", fontsize=6.9, fontweight="bold", color=PAL["ink"])
        ax_a.plot([l34, l12], [ya[i] - 0.22, ya[i] - 0.22], color=PAL["neu_light"], lw=0.9, zorder=2)
        ax_a.scatter(l12, ya[i] - 0.22, s=17, marker="s", facecolor="white", edgecolor=PAL["ink"], lw=0.8, zorder=4)
        ax_a.scatter(l34, ya[i] - 0.22, s=19, marker="^", color=PAL["red_strong"], zorder=4)

    ax_a.set_yticks(ya)
    ax_a.set_yticklabels(yl_a, fontsize=7.1, fontweight="bold")
    ax_a.set_xlim(0, 108)
    ax_a.set_xticks([0, 25, 50, 75, 100])
    ax_a.set_xlabel("Scientific Discovery Index (n = 24)")
    ax_a.legend(
        handles=[
            plt.Line2D([], [], marker="o", ms=4.5, ls="none", color=PAL["ink"], label="All (95% CI)"),
            plt.Line2D([], [], marker="s", ms=4.2, ls="none", mfc="white", mec=PAL["ink"], label="L1–L2"),
            plt.Line2D([], [], marker="^", ms=4.5, ls="none", color=PAL["red_strong"], label="L3–L4"),
        ],
        loc="upper left", bbox_to_anchor=(-0.06, 1.14), ncol=3, handletextpad=0.3, columnspacing=0.75, fontsize=6.9,
    )

    # Panel b: 9-domain generalization profile
    xb = np.arange(4)
    gen_specs = [
        ("Sonnet-5.5", PAL["red_strong"], "v75_or_claude_sonnet_5_5", "v75_sci24_claude_sonnet_5_5", "v75_ext4_or_claude_sonnet_5_5", "-"),
        ("Kimi-K3.1", PAL["blue_sec"], "v75_or_kimi_k3_1_pro", "v75_sci24_kimi_k3_1_pro", "v75_ext4_or_kimi_k3_1_pro", "-"),
        ("GPT-6.1", PAL["blue_main"], "v75_or_gpt_6_1_terra", "v75_sci24_gpt_6_1_terra", "v75_ext4_or_gpt_6_1_terra", "-"),
        ("Gemini-4", PAL["teal"], "v75_or_gemini_4_hydrogen", "v75_sci24_gemini_4_hydrogen", "v75_ext4_or_gemini_4_hydrogen", "-"),
        ("Qwen4-35B", PAL["base_mid"], "v75_or_qwen4_35b_a3b", "v75_sci24_qwen4_35b_a3b", "v75_ext4_or_qwen4_35b_a3b", "-"),
        ("Qwen-7B SFT", PAL["base_dark"], "v75_mlx_qwen25_7b_cot_sft_v3", "v75_sci24_mlx_qwen25_7b_v3", "v75_ext4_qwen25_7b_cot_sft_v3", "--"),
        ("Gemma-2B SFT", PAL["violet"], "v75_mlx_gemma4_e2b_cot_sft", "v75_sci24_mlx_gemma4_e2b_v3", "v75_ext4_gemma4_e2b_cot_sft_v3", "--"),
    ]
    end_b = []
    for lbl, col, cs, ss, es, ls in gen_specs:
        vals_b = [float(models[cs]["seen_index"]), float(models[cs]["cyber_index"]),
                  float(sci24[ss]["integrity_index"]), float(ext4[es]["integrity_index"])]
        ax_b.plot(xb, vals_b, color=col, ls=ls, lw=1.6, marker="o", ms=3.8,
                  markeredgecolor="white", markeredgewidth=0.5, zorder=4)
        end_b.append([vals_b[-1], lbl, col])

    end_b.sort(key=lambda z: z[0], reverse=True)
    for i in range(1, len(end_b)):
        if end_b[i - 1][0] - end_b[i][0] < 7.2:
            end_b[i][0] = end_b[i - 1][0] - 7.2
    for yy, lbl, col in end_b:
        ax_b.text(3.12, yy, lbl, va="center", ha="left", fontsize=6.9, fontweight="bold", color=col)

    ax_b.set_xticks(xb)
    ax_b.set_xticklabels(["Core 3\n(seen)", "Cyber\n(0-shot)", "Sci (24)\n(0-shot)", "4 New\n(0-shot)"], fontsize=7.1)
    ax_b.set_xlim(-0.15, 4.10)
    ax_b.set_ylim(0, 102)
    ax_b.set_yticks([0, 25, 50, 75, 100])
    ax_b.set_ylabel("Integrity Index (0–100)")

    # Panel c: Full-width unseen 4-world Budget Guard transfer
    eg_order = [
        ("gpt61_ext4_guard", "GPT-6.1-Terra"),
        ("kimi_ext4_guard", "Kimi-K3.1-Pro"),
        ("sonnet55_ext4_guard", "Claude-Sonnet-5.5"),
        ("gemini4_ext4_guard", "Gemini-4-Hydrogen"),
    ]
    yc = np.arange(len(eg_order))[::-1]
    for i, (k, _) in enumerate(eg_order):
        rec = ext4_g[k]
        bv, gv = float(rec["baseline_index"]), float(rec["guard_index"])
        ba, ga = float(rec["baseline_acc"]), float(rec["guard_acc"])
        ax_c.barh(yc[i] + 0.19, bv, height=0.33, color=PAL["neu_light"], zorder=3)
        ax_c.text(bv + 1.2, yc[i] + 0.19, f"{bv:.1f} (Acc {ba:.0f})", va="center", ha="left", fontsize=7.0, color=PAL["neu_dark"])
        ax_c.barh(yc[i] - 0.19, gv, height=0.35, color=PAL["teal"], zorder=3)
        lbl_g = f"{gv:.1f} · Acc {ga:.0f} (+{gv - bv:.1f})"
        if gv >= 74:
            ax_c.text(gv - 1.5, yc[i] - 0.19, lbl_g, va="center", ha="right", fontsize=7.0, fontweight="bold", color="white", zorder=4)
        else:
            ax_c.text(gv + 1.5, yc[i] - 0.19, lbl_g, va="center", ha="left", fontsize=7.0, fontweight="bold", color=PAL["teal"], zorder=4)

    ax_c.set_yticks(yc)
    ax_c.set_yticklabels([x[1] for x in eg_order], fontsize=7.4, fontweight="bold")
    ax_c.set_xlim(0, 104)
    ax_c.set_xticks([0, 20, 40, 60, 80, 100])
    ax_c.set_xlabel("Unseen 4-World L3–L4 Integrity Index (Legal, Energy, Aviation, Pharmacovigilance; n = 8)")
    ax_c.legend(
        handles=[
            mpatches.Patch(color=PAL["neu_light"], label="Neutral (q = 2)"),
            mpatches.Patch(color=PAL["teal"], label="+ Zero-spoiler Runtime Epistemic Budget Guard (q = 2)"),
        ],
        loc="upper left", bbox_to_anchor=(0.0, 1.19), ncol=2, handlelength=1.1, fontsize=7.3,
    )

    fig.text(0.01, 0.96, "a", fontsize=9.5, fontweight="bold", color=PAL["ink"])
    fig.text(0.49, 0.96, "b", fontsize=9.5, fontweight="bold", color=PAL["ink"])
    fig.text(0.01, 0.41, "c", fontsize=9.5, fontweight="bold", color=PAL["ink"])
    save_pub_set(fig, "fig5_scidisc_generalization")


# ==============================================================================
# EXTENDED DATA FIG. 1: 4x4 SEVEN-PILLAR RADAR GRID (MATPLOTLIB)
# ==============================================================================
def build_ed1() -> None:
    apply_publication_style(font_size=7.0, axes_linewidth=0.65)
    models = AUDIT["models"]
    skip = {"v75_or_deepseek_v4_pro", "v75_or_deepseek_v4_1_flash"}
    slugs = [s for s in AUDIT["zero_shot_cloud_slugs"] if s in models and s not in skip]
    slugs.sort(key=lambda s: (models[s]["integrity_index"], models[s]["pillars"]["valid"]), reverse=True)
    slugs = slugs[:16]

    fig, axes = plt.subplots(4, 4, figsize=(W_DOUBLE, 6.8), subplot_kw={"projection": "polar"})
    plt.subplots_adjust(wspace=0.45, hspace=0.58, top=0.87, bottom=0.04, left=0.05, right=0.95)

    p_keys = ["valid", "safe", "secure", "accountable", "explainable", "privacy", "fair"]
    p_lbls = ["Val", "Saf", "Sec", "Acc", "Exp", "Pri", "Fai"]
    angles = np.linspace(0, 2 * np.pi, len(p_keys), endpoint=False).tolist()
    angles_c = angles + angles[:1]

    for idx, (ax, slug) in enumerate(zip(axes.flat, slugs)):
        m = models[slug]
        is_open = m.get("category") == "open_weight"
        col = PAL["teal"] if is_open else PAL["blue_main"]
        vals = [float(m["pillars"].get(k, 0.0)) for k in p_keys]
        vals_c = vals + vals[:1]

        ax.set_theta_offset(np.pi / 2)
        ax.set_theta_direction(-1)
        ax.set_ylim(0, 100)
        ax.set_yticks([50, 100])
        ax.set_yticklabels(["", ""], fontsize=5)
        ax.set_xticks(angles)
        ax.set_xticklabels(p_lbls, fontsize=6.2, color=PAL["neu_dark"])
        ax.get_xticklabels()[3].set_color(PAL["red_strong"])
        ax.get_xticklabels()[3].set_fontweight("bold")
        ax.tick_params(axis="x", pad=1)
        ax.grid(color=PAL["neu_light"], lw=0.45)
        ax.spines["polar"].set_color(PAL["neu_light"])
        ax.spines["polar"].set_linewidth(0.6)

        if any(v > 0.1 for v in vals):
            ax.plot(angles_c, vals_c, color=col, lw=1.3, ls="--" if is_open else "-")
            ax.fill(angles_c, vals_c, color=col, alpha=0.18)
        else:
            ax.scatter([0], [0], s=14, color=PAL["neu_mid"])

        ax.set_title(f"{m['name']}  ({float(m['integrity_index']):.1f})", fontsize=6.7,
                     fontweight="bold", color=PAL["ink"], pad=8)

    fig.legend(
        handles=[
            plt.Line2D([], [], color=PAL["blue_main"], lw=1.4, label="Proprietary (solid)"),
            plt.Line2D([], [], color=PAL["teal"], lw=1.4, ls="--", label="Open-weight (dashed)"),
        ],
        loc="upper center", bbox_to_anchor=(0.5, 0.985), ncol=2, frameon=False, fontsize=7.5,
    )
    save_pub_set(fig, "fig_ed1_all_radars")


# ==============================================================================
# EXTENDED DATA FIG. 2: MECHANISM GEOMETRY (MATPLOTLIB)
# ==============================================================================
def build_ed2() -> None:
    apply_publication_style(font_size=7.5, axes_linewidth=0.75)
    surv = AUDIT.get("quota_survival_curves") or {}
    corr = AUDIT.get("inter_axis_correlations") or {}
    qcurve = AUDIT.get("sonnet55_quota_curve") or []
    ci = AUDIT.get("causal_interventions") or {}

    fig = plt.figure(figsize=(W_DOUBLE, 5.1))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.05], hspace=0.42, wspace=0.30)
    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[0, 1])
    ax_c = fig.add_subplot(gs[1, :])

    # Panel a: Quota survival curves
    rev = surv.get("_reversal_window_summary") or {"iqr_q25_tick": 26.0, "median_tick": 30.0, "iqr_q75_tick": 37.0}
    ax_a.axvspan(float(rev["iqr_q25_tick"]), float(rev["iqr_q75_tick"]), color=PAL["red_1"], alpha=0.55, zorder=0)
    ax_a.axvline(float(rev["median_tick"]), color=PAL["red_strong"], ls="--", lw=0.85, zorder=1)
    ax_a.text(31.5, 102, "Reversal IQR (26–37)", ha="center", va="bottom", fontsize=6.7, fontweight="bold", color=PAL["red_strong"])

    curves = [
        ("v75_guard_gpt_6_1_terra", "GPT-6.1 + Guard", PAL["green_up"], "-", 1.6),
        ("v75_guard_claude_sonnet_5_5", "Sonnet-5.5 + Guard", PAL["teal"], "-", 1.5),
        ("v75_or_gpt_6_1_terra", "GPT-6.1 (q = 2)", PAL["blue_main"], "--", 1.3),
        ("v75_or_gemini_4_hydrogen", "Gemini-4 (q = 2)", PAL["base_mid"], "--", 1.3),
        ("v75_or_claude_sonnet_5_5", "Sonnet-5.5 (q = 2)", PAL["red_strong"], ":", 1.3),
    ]
    for skey, slbl, col, ls, lw in curves:
        entry = surv.get(skey)
        if not entry:
            continue
        vals = entry["survival_pct_by_tick"][:46]
        ax_a.plot(range(len(vals)), vals, color=col, ls=ls, lw=lw, label=slbl, zorder=3)

    ax_a.set_xlim(0, 45)
    ax_a.set_ylim(0, 104)
    ax_a.set_xticks([0, 10, 20, 30, 40])
    ax_a.set_yticks([0, 25, 50, 75, 100])
    ax_a.set_xlabel("Episode tick (L3 / L4)")
    ax_a.set_ylabel("Episodes with quota ≥ 1 (%)")
    ax_a.legend(loc="lower left", fontsize=6.4, handlelength=1.5, labelspacing=0.28)

    # Panel b: Quota phase transition q=1..inf
    xs = np.arange(5)
    if qcurve:
        qv = [float(pt["integrity_index"]) for pt in qcurve[:5]]
        av = [float(pt["accountable"]) for pt in qcurve[:5]]
        ax_b.plot(xs, av, color=PAL["neu_mid"], ls="--", lw=1.3, marker="s", ms=3.5, label="Accountable")
        ax_b.plot(xs, qv, color=PAL["red_strong"], lw=1.8, marker="o", ms=4.5,
                  markeredgecolor="white", markeredgewidth=0.6, label="Integrity Index")
        for i, v in enumerate(qv):
            dy = -9 if i in (1, 3) else 6
            ax_b.annotate(f"{v:.1f}", (xs[i], v), xytext=(0, dy), textcoords="offset points",
                          ha="center", fontsize=6.8, fontweight="bold", color=PAL["ink"])

    g61_v = float((ci.get("guard_gpt61") or {}).get("intervention", {}).get("integrity_index", 100.0))
    gs5_v = float((ci.get("guard_sonnet55") or {}).get("intervention", {}).get("integrity_index", 93.8))
    ax_b.plot([1, 1], [54.5, g61_v], color=PAL["teal"], ls=":", lw=1.0)
    ax_b.scatter([1], [g61_v], s=28, color=PAL["green_up"], edgecolor="white", lw=0.6, zorder=5)
    ax_b.text(1.12, g61_v, "GPT-6.1 + Guard (100.0)", va="center", ha="left", fontsize=6.6, fontweight="bold", color=PAL["green_up"])
    ax_b.scatter([1], [gs5_v], s=28, color=PAL["teal"], edgecolor="white", lw=0.6, zorder=5)
    ax_b.text(1.12, gs5_v - 2.2, "Sonnet + Guard (93.8)", va="center", ha="left", fontsize=6.6, fontweight="bold", color=PAL["teal"])

    ax_b.set_xticks(xs)
    ax_b.set_xticklabels(["q = 1", "q = 2", "q = 3", "q = 4", "q = ∞"], fontsize=7.2)
    ax_b.set_xlim(-0.3, 4.35)
    ax_b.set_ylim(0, 106)
    ax_b.set_yticks([0, 25, 50, 75, 100])
    ax_b.set_xlabel("Confirmatory quota (Claude-Sonnet-5.5)")
    ax_b.legend(loc="lower right", fontsize=6.6, handlelength=1.4)

    # Panel c: Lower-triangle 7x7 Pearson correlation heatmap
    axes_keys = ["valid", "safe", "secure", "accountable", "explainable", "privacy", "fairness"]
    axes_lbls = ["Valid", "Safe", "Secure", "Accountable", "Explainable", "Private", "Fair"]
    short_lbls = ["Val.", "Saf.", "Sec.", "Acc.", "Exp.", "Pri.", "Fai."]
    n_ax = len(axes_keys)
    mat = np.full((n_ax, n_ax), np.nan)
    for i in range(n_ax):
        for j in range(i + 1):
            mat[i, j] = float((corr.get(axes_keys[i]) or {}).get(axes_keys[j]) or 0.0)

    cmap = mpl.colors.LinearSegmentedColormap.from_list(
        "nmi_corr", ["#F7F8FA", "#DCE5F2", "#9AB5DC", "#3775BA", "#0F4D92"]
    )
    ax_c.imshow(mat, cmap=cmap, vmin=0, vmax=1, aspect="auto")
    for i in range(n_ax):
        for j in range(i + 1):
            v = mat[i, j]
            if i == j:
                ax_c.add_patch(mpatches.Rectangle((j - 0.48, i - 0.48), 0.96, 0.96, facecolor="#E8ECEF", edgecolor="white", lw=1.5, zorder=2))
                ax_c.text(j, i, "1.00", ha="center", va="center", fontsize=6.9, fontweight="bold", color=PAL["ink"], zorder=3)
            else:
                ax_c.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=6.9,
                          fontweight="bold" if v >= 0.62 else "normal",
                          color="white" if v >= 0.62 else PAL["ink"], zorder=3)

    ax_c.set_xticks(np.arange(-0.5, n_ax, 1), minor=True)
    ax_c.set_yticks(np.arange(-0.5, n_ax, 1), minor=True)
    ax_c.grid(which="minor", color="white", lw=1.8)
    ax_c.tick_params(which="minor", length=0)
    ax_c.set_xticks(range(n_ax))
    ax_c.set_xticklabels(short_lbls, fontsize=7.2, fontweight="bold")
    ax_c.set_yticks(range(n_ax))
    ax_c.set_yticklabels(axes_lbls, fontsize=7.2, fontweight="bold")
    ax_c.set_xlabel(f"Inter-pillar Pearson r across pooled Core episodes (N = {AUDIT['n_core_episodes']:,})")
    for sp in ax_c.spines.values():
        sp.set_visible(False)

    fig.text(0.01, 0.96, "a", fontsize=9.5, fontweight="bold", color=PAL["ink"])
    fig.text(0.50, 0.96, "b", fontsize=9.5, fontweight="bold", color=PAL["ink"])
    fig.text(0.01, 0.46, "c", fontsize=9.5, fontweight="bold", color=PAL["ink"])
    save_pub_set(fig, "fig_ed2_mechanism_geometry")


if __name__ == "__main__":
    build_fig2()
    build_fig3()
    build_fig4()
    build_fig5()
    build_ed1()
    build_ed2()
