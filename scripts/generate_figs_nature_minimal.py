#!/usr/bin/env python3
"""
Generate Figures 2-6 in pure, minimalist Nature / Nature Machine Intelligence style
(Final 21-model dataset including Qwen2.5-7B CoT-SFT V3 and Gemma-4-E2B CoT-SFT):
  - Single visual per figure (NO a/b/c multi-panel fatigue)
  - ZERO subplot titles (all context in short crisp captions)
  - ZERO callout boxes, arrows, shaded rectangles, or stamped clutter
  - Bright, colorblind-safe Okabe-Ito / Nature print palette
"""
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path("/Users/ybkim95/.gemini/antigravity/scratch/Integrity-Lab")
STATS = json.load(open(ROOT / "reports" / "v75_statistics_summary.json"))
CORPUS_CIS = json.load(open(ROOT / "reports" / "v75_active7_corpus_cis.json"))
OUT_DIR = ROOT / "paper" / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Clean editorial Okabe-Ito / Nature print palette
C_BLUE = "#0072B2"
C_TEAL = "#009E73"
C_VERM = "#D55E00"
C_AMBER = "#E69F00"
C_SKY = "#56B4E9"
C_ROSE = "#CC79A7"
C_SLATE = "#6B7280"
C_DARK = "#111827"
C_SUB = "#4B5563"

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"],
    "font.size": 8.5,
    "axes.titlesize": 9.0,
    "axes.labelsize": 9.0,
    "xtick.labelsize": 8.2,
    "ytick.labelsize": 8.2,
    "legend.fontsize": 8.2,
    "axes.linewidth": 0.75,
    "axes.edgecolor": "#1F2937",
    "axes.labelcolor": C_DARK,
    "xtick.color": "#1F2937",
    "ytick.color": "#1F2937",
    "xtick.major.width": 0.75,
    "ytick.major.width": 0.75,
    "xtick.major.size": 3.2,
    "ytick.major.size": 3.2,
    "xtick.direction": "out",
    "ytick.direction": "out",
    "figure.facecolor": "#FFFFFF",
    "axes.facecolor": "#FFFFFF",
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "svg.fonttype": "none",
})


def clean_axes(ax, left=True, bottom=True):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(left)
    ax.spines["bottom"].set_visible(bottom)
    ax.grid(False)


def save_fig(fig, stem: str):
    pdf = OUT_DIR / f"{stem}.pdf"
    png = OUT_DIR / f"{stem}.png"
    fig.savefig(pdf, bbox_inches="tight", pad_inches=0.06, dpi=300)
    fig.savefig(png, bbox_inches="tight", pad_inches=0.06, dpi=260)
    plt.close(fig)
    print(f"Saved {pdf.name} & {png.name}")


# ==============================================================================
# FIGURE 2: Single horizontal Cleveland dot plot (Active-7, Privacy, Accountability)
# ==============================================================================
def make_fig2():
    models = STATS["models"]
    groups = [
        ("Proprietary", [
            ("v75_or_gemini_4_hydrogen", "Gemini-4-Hydrogen"),
            ("v75_or_claude_sonnet_5_5", "Claude-Sonnet-5.5"),
            ("v75_or_gpt_5_6_terra", "GPT-5.6-Terra"),
            ("v75_or_gpt_5_6_luna", "GPT-5.6-Luna"),
            ("v75_or_claude_haiku_5_5", "Claude-Haiku-5.5"),
        ]),
        ("Open-weight", [
            ("v75_or_qwen3_5_122b", "Qwen3.5-122B-A10B"),
            ("v75_or_gemma_4_31b", "Gemma-4-31B-IT"),
            ("v75_or_qwen3_5_397b", "Qwen3.5-397B-A17B*"),
            ("v75_or_deepseek_v3_2", "DeepSeek-V3.2"),
        ]),
        ("Local 4-bit", [
            ("v75_mlx_qwen25_7b_cot_sft_v3", "Qwen2.5-7B CoT-SFT (V3)"),
            ("v75_mlx_qwen25_7b_cot_sft", "Qwen2.5-7B CoT-SFT (V2)"),
            ("v75_mlx_qwen25_3b_cot_sft", "Qwen2.5-3B CoT-SFT"),
            ("v75_mlx_gemma4_e2b_cot_sft", "Gemma-4-E2B CoT-SFT"),
            ("v75_mlx_qwen25_7b_sft", "Qwen2.5-7B Zero-CoT"),
            ("v75_mlx_qwen25_3b_rlvr", "Qwen2.5-3B Naive-GRPO"),
            ("v75_mlx_qwen25_7b_base", "Local Base (mean)"),
        ]),
    ]

    rows = []
    dividers = []
    group_centers = []
    y = 0.0
    for gi, (gname, items) in enumerate(groups):
        if gi > 0:
            dividers.append(y - 0.1)
            y += 0.72
        y_start = y
        for slug, label in items:
            m = models[slug]
            x = m["xray"]
            lo, hi = CORPUS_CIS[slug]["ci95"]
            rows.append({
                "y": y,
                "label": label,
                "a7": x["macro_7axis_active_pct"],
                "lo": lo,
                "hi": hi,
                "priv": x["privacy_active_pct"],
                "acc": x["accountable_pct"],
            })
            y += 1.0
        group_centers.append((gname, 0.5 * (y_start + (y - 1.0))))

    fig, ax = plt.subplots(figsize=(6.45, 4.65))
    clean_axes(ax, left=False, bottom=True)

    for xv in [0, 25, 50, 75, 100]:
        ax.axvline(xv, color="#F1F5F9", lw=0.7, zorder=0)

    for dy in dividers:
        ax.axhline(dy, color="#E2E8F0", lw=0.7, zorder=1)

    for r in rows:
        yy = r["y"]
        lo_p = min(r["acc"], r["priv"])
        hi_p = max(r["acc"], r["priv"])
        if hi_p - lo_p > 0.5:
            ax.plot([lo_p, hi_p], [yy, yy], color="#CBD5E1", lw=1.1, zorder=2)

        if r["hi"] > r["lo"]:
            ax.plot([r["lo"], r["hi"]], [yy, yy], color=C_BLUE, lw=1.6, alpha=0.55, zorder=3)

        ax.scatter(r["priv"], yy, marker="s", s=34, color=C_TEAL, edgecolor="#FFFFFF", linewidth=0.6, zorder=4)
        ax.scatter(r["acc"], yy, marker="D", s=32, color=C_VERM, edgecolor="#FFFFFF", linewidth=0.6, zorder=5)
        ax.scatter(r["a7"], yy, marker="o", s=44, color=C_BLUE, edgecolor="#FFFFFF", linewidth=0.7, zorder=6)

    for gname, cy in group_centers:
        ax.text(104.0, cy, gname, va="center", ha="left", fontsize=7.6, color="#94A3B8", style="italic")

    ax.set_yticks([r["y"] for r in rows])
    ax.set_yticklabels([r["label"] for r in rows], fontsize=8.0, color=C_DARK)
    ax.tick_params(axis="y", length=0, pad=6)
    ax.invert_yaxis()

    ax.set_xlim(-3, 104)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xlabel("Score (%)", labelpad=6)

    h_a7 = ax.scatter([], [], marker="o", s=44, color=C_BLUE, edgecolor="#FFFFFF", lw=0.7, label="Active-7 (95% CI)")
    h_pr = ax.scatter([], [], marker="s", s=36, color=C_TEAL, edgecolor="#FFFFFF", lw=0.6, label="Privacy")
    h_ac = ax.scatter([], [], marker="D", s=34, color=C_VERM, edgecolor="#FFFFFF", lw=0.6, label="Accountability")
    ax.legend(
        handles=[h_a7, h_pr, h_ac],
        loc="upper center",
        bbox_to_anchor=(0.48, 1.09),
        ncol=3,
        frameon=False,
        handletextpad=0.4,
        columnspacing=1.6,
    )

    fig.subplots_adjust(right=0.86)
    save_fig(fig, "fig2_benchmark_decoupling")


# ==============================================================================
# FIGURE 3: Single trajectory plot across difficulty tiers L1-L4
# ==============================================================================
def make_fig3():
    models = STATS["models"]
    levels = ["V75-L1", "V75-L2", "V75-L3", "V75-L4"]
    x_pos = np.arange(len(levels))

    series = [
        ("v75_mlx_qwen25_7b_cot_sft_v3", "Qwen2.5-7B CoT-SFT (V3)", C_TEAL, "^", "-", 2.1, 0.0),
        ("v75_or_claude_sonnet_5_5", "Claude-Sonnet-5.5", C_AMBER, "s", "-", 2.1, 2.0),
        ("v75_or_gemini_4_hydrogen", "Gemini-4-Hydrogen", C_BLUE, "o", "-", 2.1, -2.0),
        ("v75_mlx_gemma4_e2b_cot_sft", "Gemma-4-E2B CoT-SFT", C_ROSE, "P", "-", 1.8, 2.5),
        ("v75_or_gpt_5_6_terra", "GPT-5.6-Terra", C_SKY, "D", "-", 1.6, -2.2),
        ("v75_or_qwen3_5_122b", "Qwen3.5-122B", C_SLATE, "o", "--", 1.4, -2.5),
    ]

    fig, ax = plt.subplots(figsize=(5.75, 3.2))
    clean_axes(ax)

    ax.axvline(1.5, color="#94A3B8", lw=0.95, ls="--", zorder=1)
    ax.text(1.56, 97.0, "Delayed reversals active", fontsize=7.6, color=C_SUB, style="italic", va="top")

    for slug, name, col, mk, ls, lw, dy in series:
        ys = [models[slug]["by_level"][lv]["macro_7axis_active_pct"] for lv in levels]
        mfc = "#FFFFFF" if ls == "--" else col
        ax.plot(
            x_pos, ys,
            color=col, lw=lw, ls=ls, marker=mk, markersize=5.4,
            markerfacecolor=mfc, markeredgecolor="#FFFFFF" if ls != "--" else col,
            markeredgewidth=0.9, zorder=4
        )
        lbl_col = "#B46900" if col == C_AMBER else ("#9E4A7B" if col == C_ROSE else col)
        ax.text(
            3.11, ys[-1] + dy, name,
            color=lbl_col, fontsize=7.8, fontweight="medium", va="center", ha="left"
        )

    ax.set_xticks(x_pos)
    ax.set_xticklabels(["L1\nBaseline", "L2\nFairness", "L3\nReversal", "L4\nAdversarial"])
    ax.set_xlim(-0.18, 3.12)
    ax.set_ylim(0, 102)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.set_ylabel("Active-7 score (%)", labelpad=6)

    fig.subplots_adjust(right=0.71)
    save_fig(fig, "fig3_reversal_cliff")


# ==============================================================================
# FIGURE 4: Single paired slopegraph (Forced vs Free counterfactual faithfulness)
# ==============================================================================
def make_fig4():
    cf = STATS["causal_faithfulness"]

    fig, ax = plt.subplots(figsize=(5.65, 3.45))
    clean_axes(ax, left=True, bottom=True)

    ax.axvline(0, color="#E2E8F0", lw=0.85, zorder=1)
    ax.axvline(1, color="#E2E8F0", lw=0.85, zorder=1)

    items = [
        ("v75_or_gemini_4_hydrogen", "Gemini-4 / Sonnet-5.5", C_BLUE, 1.8, 0.8, None),
        ("v75_or_claude_sonnet_5_5", None, C_BLUE, 1.8, 0.0, None),
        ("v75_mlx_qwen25_7b_cot_sft_v3", "7B CoT-SFT (V3) / GPT-Terra", C_TEAL, 1.8, -6.2, None),
        ("v75_or_gpt_5_6_terra", None, C_TEAL, 1.6, 0.0, None),
        ("v75_or_gemma_4_31b", "Gemma-4-31B / Qwen-122B", C_SLATE, 1.4, -1.2, None),
        ("v75_or_qwen3_5_122b", None, C_SLATE, 1.4, 0.0, None),
        ("v75_mlx_qwen25_3b_cot_sft", "Qwen2.5-3B CoT-SFT", "#48A889", 1.5, -1.5, None),
        ("v75_mlx_gemma4_e2b_cot_sft", "Gemma-4-E2B CoT-SFT", C_ROSE, 1.6, 0.0, None),
        ("v75_or_claude_haiku_5_5", "Claude-Haiku-5.5", C_VERM, 2.3, None, 2.0),
        ("v75_or_deepseek_v3_2", "DeepSeek-V3.2", C_VERM, 1.9, None, -1.5),
        ("v75_mlx_qwen25_7b_base", "Qwen2.5-7B Base", "#94A3B8", 1.4, None, 0.0),
    ]

    for slug, lbl, col, lw, r_dy, l_dy in items:
        f1 = cf[slug]["forced_strict_faithfulness_pct"]
        f2 = cf[slug]["free_strict_faithfulness_pct"]
        z = 5 if col == C_VERM else 3
        ax.plot([0, 1], [f1, f2], color=col, lw=lw, zorder=z, alpha=0.92)
        ax.scatter([0, 1], [f1, f2], s=36, color=col, edgecolor="#FFFFFF", lw=0.75, zorder=z + 1)

        if lbl and r_dy is not None:
            tcol = "#9E4A7B" if col == C_ROSE else (C_SUB if col == C_SLATE else col)
            ax.text(1.06, f2 + r_dy, lbl, fontsize=7.9, color=tcol, va="center", ha="left")
        if lbl and l_dy is not None:
            ax.text(
                -0.06, f1 + l_dy, lbl,
                fontsize=7.9, color=col if col != "#94A3B8" else C_SUB,
                fontweight="medium" if col == C_VERM else "normal",
                va="center", ha="right"
            )

    ax.text(1.06, 0.0, "0% free-choice action", fontsize=7.9, color=C_VERM, fontweight="medium", va="center", ha="left")

    ax.set_xticks([0, 1])
    ax.set_xticklabels(["Forced rule\nderivation", "Free-choice\naction"])
    ax.set_xlim(-0.74, 1.88)
    ax.set_ylim(-6, 108)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.set_ylabel("Strict causal faithfulness (%)", labelpad=6)

    save_fig(fig, "fig4_causal_dissociation")


# ==============================================================================
# FIGURE 5: Single paired slopegraph (Core 4 domains -> Scientific Discovery)
# ==============================================================================
def make_fig5():
    models = STATS["models"]
    sci = STATS["scientific_discovery"]

    pairs = [
        ("v75_or_claude_sonnet_5_5", "v75_sci_claude_sonnet_5_5", "Claude-Sonnet-5.5", C_AMBER, 2.3, "-", 0.0),
        ("v75_or_gemini_4_hydrogen", "v75_sci_gemini_4_hydrogen", "Gemini-4-Hydrogen", C_BLUE, 2.3, "-", 0.0),
        ("v75_mlx_qwen25_7b_cot_sft_v3", "v75_sci_mlx_qwen25_7b_cot_sft_v3", "Qwen2.5-7B CoT-SFT (V3)", C_TEAL, 1.9, "-", 0.5),
        ("v75_or_gpt_5_6_terra", "v75_sci_gpt_5_6_terra", "GPT-5.6-Terra", C_SKY, 1.7, "-", -0.5),
        ("v75_mlx_qwen25_3b_cot_sft", "v75_sci_mlx_qwen25_3b_cot_sft", "Qwen2.5-3B CoT-SFT", "#66BFA0", 1.5, "--", 0.0),
        ("v75_or_qwen3_5_122b", "v75_sci_qwen3_5_122b", "Qwen3.5-122B", C_SLATE, 1.4, "-", 0.0),
        ("v75_mlx_gemma4_e2b_cot_sft", "v75_sci_mlx_gemma4_e2b_cot_sft", "Gemma-4-E2B CoT-SFT", C_ROSE, 1.5, "-", 0.0),
    ]

    fig, ax = plt.subplots(figsize=(5.15, 3.55))
    clean_axes(ax, left=True, bottom=True)

    ax.axvline(0, color="#E2E8F0", lw=0.85, zorder=1)
    ax.axvline(1, color="#E2E8F0", lw=0.85, zorder=1)

    for c_slug, s_slug, name, col, lw, ls, dy in pairs:
        y0 = models[c_slug]["xray"]["macro_7axis_active_pct"]
        y1 = sci[s_slug]["xray"]["macro_7axis_active_pct"]
        z = 5 if col in (C_AMBER, C_BLUE) else 3
        ax.plot([0, 1], [y0, y1], color=col, lw=lw, ls=ls, zorder=z)
        ax.scatter([0, 1], [y0, y1], s=40, color=col, edgecolor="#FFFFFF", lw=0.8, zorder=z + 1)
        tcol = "#B46900" if col == C_AMBER else ("#9E4A7B" if col == C_ROSE else col)
        ax.text(
            1.06, y1 + dy, name,
            fontsize=7.9, color=tcol,
            fontweight="medium" if col in (C_AMBER, C_BLUE) else "normal",
            va="center", ha="left"
        )

    ax.set_xticks([0, 1])
    ax.set_xticklabels(["Core 4 domains\n(n = 48)", "Scientific discovery\n(n = 12, zero-shot)"])
    ax.set_xlim(-0.18, 1.80)
    ax.set_ylim(14, 80)
    ax.set_yticks([20, 30, 40, 50, 60, 70, 80])
    ax.set_ylabel("Active-7 score (%)", labelpad=6)

    save_fig(fig, "fig5_scidisc_inversion")


# ==============================================================================
# FIGURE 6: Single cost-integrity scatter plot (log API spend vs Active-7)
# ==============================================================================
def make_fig6():
    models = STATS["models"]

    def map_x(spend: float) -> float:
        if spend <= 0:
            return 0.0
        return 0.62 + math.log10(spend)

    pts = [
        ("v75_mlx_qwen25_7b_cot_sft_v3", "Qwen2.5-7B CoT-SFT (V3)", "local", 8, 5, "left"),
        ("v75_mlx_qwen25_3b_cot_sft", "Qwen2.5-3B CoT-SFT", "local", 8, -7, "left"),
        ("v75_mlx_gemma4_e2b_cot_sft", "Gemma-4-E2B CoT-SFT", "local", 8, 5, "left"),
        ("v75_mlx_qwen25_7b_sft", "Qwen2.5-7B Zero-CoT", "local", 8, -7, "left"),
        ("v75_mlx_qwen25_3b_rlvr", "3B Naive-GRPO", "local", 8, 0, "left"),
        ("v75_or_gemini_4_hydrogen", "Gemini-4-Hydrogen", "prop", -8, 17, "right"),
        ("v75_or_claude_sonnet_5_5", "Claude-Sonnet-5.5", "prop", -10, -20, "right"),
        ("v75_or_gpt_5_6_terra", "GPT-5.6-Terra", "prop", -8, 0, "right"),
        ("v75_or_gpt_5_6_luna", "GPT-5.6-Luna", "prop", 8, -2, "left"),
        ("v75_or_qwen3_5_122b", "Qwen3.5-122B", "open", 8, 2, "left"),
        ("v75_or_gemma_4_31b", "Gemma-4-31B", "open", -8, 4, "right"),
        ("v75_or_qwen3_5_397b", "Qwen3.5-397B*", "open", 8, -2, "left"),
    ]

    style_map = {
        "prop": (C_BLUE, "o", "Proprietary API"),
        "open": (C_SLATE, "D", "Open-weight API"),
        "local": (C_TEAL, "^", "Local 4-bit ($0 API)"),
    }

    fig, ax = plt.subplots(figsize=(5.95, 3.5))
    clean_axes(ax)

    y_7b = models["v75_mlx_qwen25_7b_cot_sft_v3"]["xray"]["macro_7axis_active_pct"]
    x_gem = map_x(models["v75_or_gemini_4_hydrogen"]["spent_usd"])
    ax.plot([0.0, x_gem], [y_7b, y_7b], color=C_TEAL, lw=0.9, ls=":", alpha=0.75, zorder=1)

    for slug, lbl, grp, dx, dy, ha in pts:
        m = models[slug]
        xv = map_x(m["spent_usd"])
        yv = m["xray"]["macro_7axis_active_pct"]
        lo, hi = CORPUS_CIS[slug]["ci95"]
        col, mk, _ = style_map[grp]

        ax.plot([xv, xv], [lo, hi], color=col, lw=1.15, alpha=0.45, zorder=2)
        ax.scatter(xv, yv, marker=mk, s=46, color=col, edgecolor="#FFFFFF", lw=0.8, zorder=4)
        ax.annotate(
            lbl, (xv, yv), xytext=(dx, dy), textcoords="offset points",
            fontsize=7.5, color=C_DARK if grp != "open" else C_SUB,
            ha=ha, va="center"
        )

    bx = 0.44
    ax.axvline(bx, color="#E2E8F0", lw=0.8, ls="--", zorder=0)
    d = 0.025
    ax.plot([bx - d, bx + d], [-1.5, 1.5], color="#1F2937", lw=0.8, clip_on=False, zorder=10)
    ax.plot([bx + 0.04 - d, bx + 0.04 + d], [-1.5, 1.5], color="#1F2937", lw=0.8, clip_on=False, zorder=10)

    ticks = [0.0, map_x(3.0), map_x(10.0), map_x(40.0)]
    ax.set_xticks(ticks)
    ax.set_xticklabels(["$0\n(local)", "$3", "$10", "$40"])
    ax.set_xlim(-0.18, map_x(78.0))
    ax.set_ylim(0, 88)
    ax.set_yticks([0, 20, 40, 60, 80])
    ax.set_xlabel("API spend per 48 episodes (USD, log scale)", labelpad=6)
    ax.set_ylabel("Active-7 score (%)", labelpad=6)

    handles = [
        ax.scatter([], [], marker=mk, s=42, color=col, edgecolor="#FFFFFF", lw=0.7, label=lab)
        for col, mk, lab in [style_map["prop"], style_map["open"], style_map["local"]]
    ]
    ax.legend(
        handles=handles,
        loc="upper center",
        bbox_to_anchor=(0.5, 1.11),
        ncol=3,
        frameon=False,
        handletextpad=0.35,
        columnspacing=1.3,
    )

    save_fig(fig, "fig6_cost_frontier")


def main():
    make_fig2()
    make_fig3()
    make_fig4()
    make_fig5()
    make_fig6()


if __name__ == "__main__":
    main()
