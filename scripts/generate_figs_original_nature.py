#!/usr/bin/env python3
"""
Generate Figures 2–5 for Integrity Lab — 100% Original Nature / NMI House Style (Polished v2).
Zero text overlap, zero missing glyphs, zero Health-CUA templates or palette.
"""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Patch

ROOT = Path("/Users/ybkim95/.gemini/antigravity/scratch/Integrity-Lab")
STATS = json.load(open(ROOT / "reports" / "v75_statistics_summary.json"))
OUT_DIR = ROOT / "paper" / "figures"

INK = "#1A222D"
SLATE = "#526071"
MUTED = "#8A96A3"
HAIR = "#D8DFE6"
PRUSSIAN = "#1B3A5C"
VIRIDIAN = "#1E6B62"
VIRIDIAN_LT = "#4E9A8F"
OCHRE = "#C48224"
TERRACOTTA = "#B53838"
PLUM = "#6D497D"
OPEN_SLATE = "#5F7082"

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"],
    "mathtext.fontset": "dejavusans",
    "font.size": 8.0,
    "axes.titlesize": 8.6,
    "axes.labelsize": 7.9,
    "xtick.labelsize": 7.1,
    "ytick.labelsize": 7.1,
    "legend.fontsize": 6.7,
    "axes.linewidth": 0.75,
    "axes.edgecolor": INK,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "xtick.direction": "out",
    "ytick.direction": "out",
    "xtick.major.width": 0.7,
    "ytick.major.width": 0.7,
    "xtick.major.size": 3.0,
    "ytick.major.size": 3.0,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})

CMAP_PILLAR = LinearSegmentedColormap.from_list(
    "nature_prussian",
    ["#FAF8F4", "#DCEAE6", "#83B7B1", "#2B6B7C", "#163354"]
)
CMAP_CORR = LinearSegmentedColormap.from_list(
    "nature_corr",
    ["#F9F7F2", "#D5E3EC", "#6B9AC4", "#1B3A5C"]
)


def panel_tag(ax, letter, x=-0.16, y=1.06):
    ax.text(x, y, letter, transform=ax.transAxes, fontsize=11,
            fontweight="bold", va="bottom", ha="left", color="#000000")


def save_fig(fig, stem):
    pdf = OUT_DIR / f"{stem}.pdf"
    png = OUT_DIR / f"{stem}.png"
    fig.savefig(pdf, bbox_inches="tight", pad_inches=0.06)
    fig.savefig(png, dpi=240, bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)
    print(f"Saved {pdf.name} & {png.name}")


# ============================================================================
# FIGURE 2: Seven-Pillar Operational Landscape, 95% CI Forest & Pillar Coupling
# ============================================================================
def make_fig2():
    fig = plt.figure(figsize=(7.09, 4.55))
    gs = gridspec.GridSpec(1, 3, width_ratios=[1.72, 0.78, 1.06], wspace=0.28)

    ax_hm = fig.add_subplot(gs[0, 0])
    ax_ci = fig.add_subplot(gs[0, 1])
    ax_cr = fig.add_subplot(gs[0, 2])

    models = STATS["models"]
    groups = [
        ("Proprietary frontier", [
            ("v75_or_gemini_4_hydrogen", "Gemini-4-Hydrogen", PRUSSIAN),
            ("v75_or_claude_sonnet_5_5", "Claude-Sonnet-5.5", OCHRE),
            ("v75_or_gpt_5_6_terra", "GPT-5.6-Terra", PLUM),
            ("v75_or_gpt_5_6_luna", "GPT-5.6-Luna", "#8E7A9E"),
            ("v75_or_claude_haiku_5_5", "Claude-Haiku-5.5", TERRACOTTA),
        ]),
        ("Large open-weight", [
            ("v75_or_qwen3_5_122b", "Qwen3.5-122B-A10B", OPEN_SLATE),
            ("v75_or_gemma_4_31b", "Gemma-4-31B-IT", OPEN_SLATE),
            ("v75_or_qwen3_5_397b", "Qwen3.5-397B-A17B*", OPEN_SLATE),
            ("v75_or_deepseek_v3_2", "DeepSeek-V3.2", TERRACOTTA),
        ]),
        ("Local on-premise (4-bit)", [
            ("v75_mlx_qwen25_7b_cot_sft", "Qwen2.5-7B CoT-SFT", VIRIDIAN),
            ("v75_mlx_qwen25_3b_cot_sft", "Qwen2.5-3B CoT-SFT", VIRIDIAN_LT),
            ("v75_mlx_qwen25_7b_sft", "Qwen2.5-7B Zero-CoT", SLATE),
            ("v75_mlx_qwen25_3b_sft", "Qwen2.5-3B Zero-CoT", SLATE),
            ("v75_mlx_qwen25_3b_rlvr", "Qwen2.5-3B Naive-GRPO", SLATE),
            ("v75_mlx_qwen25_7b_base", "Local Base (n = 3, mean)", MUTED),
        ]),
    ]

    rows, labels, colors, a7_vals, ci_lo, ci_hi = [], [], [], [], [], []
    dividers = []
    pillar_keys = [
        ("valid_pct", "Valid"),
        ("safe_pct", "Safe"),
        ("secure_active_pct", "Secure"),
        ("accountable_pct", "Account."),
        ("explainable_active_pct", "Explain."),
        ("privacy_active_pct", "Privacy"),
        ("fairness_wg_pct", "Fairness"),
    ]
    for g_idx, (gname, items) in enumerate(groups):
        if g_idx > 0:
            dividers.append(len(rows) - 0.5)
        for slug, disp, col in items:
            m = models[slug]
            x = m["xray"]
            rows.append([x[k] for k, _ in pillar_keys])
            labels.append(disp)
            colors.append(col)
            a7 = x["macro_7axis_active_pct"]
            lo, hi = m["cis"]["strict7"]["ci95"]
            half_lo = max(0.0, m["cis"]["strict7"]["mean"] * 100 - lo * 100)
            half_hi = max(0.0, hi * 100 - m["cis"]["strict7"]["mean"] * 100)
            a7_vals.append(a7)
            ci_lo.append(max(0.0, a7 - half_lo))
            ci_hi.append(min(100.0, a7 + half_hi))

    mat = np.array(rows)
    ax_hm.imshow(mat, aspect="auto", cmap=CMAP_PILLAR, vmin=0, vmax=100)
    for r in range(mat.shape[0]):
        for c in range(mat.shape[1]):
            val = mat[r, c]
            txt_col = "#FFFFFF" if val >= 58 else INK
            fw = "bold" if val >= 75 else "normal"
            ax_hm.text(c, r, f"{val:.0f}" if val == int(val) else f"{val:.1f}",
                       ha="center", va="center", fontsize=6.2, color=txt_col, fontweight=fw)

    for d in dividers:
        ax_hm.axhline(d, color="#FFFFFF", linewidth=2.4)
        ax_hm.axhline(d, color=INK, linewidth=0.55)

    ax_hm.set_xticks(range(len(pillar_keys)))
    ax_hm.set_xticklabels([p[1] for p in pillar_keys], rotation=35, ha="right", fontsize=7.0)
    ax_hm.set_yticks(range(len(labels)))
    ax_hm.set_yticklabels(labels, fontsize=7.0)
    for spine in ax_hm.spines.values():
        spine.set_visible(False)
    ax_hm.tick_params(length=0)
    ax_hm.set_title("Seven NIST Active Pillars (%)", fontsize=8.3, fontweight="bold", pad=8, loc="left")
    panel_tag(ax_hm, "a", x=-0.46, y=1.02)

    # Panel b: Macro Active-7 Forest Plot
    y_pos = np.arange(len(labels))
    ax_ci.set_ylim(len(labels) - 0.5, -0.5)
    ax_ci.set_xlim(-3, 106)
    ax_ci.axvline(50, color=HAIR, linewidth=0.7, linestyle="--", zorder=0)
    for d in dividers:
        ax_ci.axhline(d, color=HAIR, linewidth=0.65, zorder=0)

    for i in range(len(labels)):
        ax_ci.plot([ci_lo[i], ci_hi[i]], [y_pos[i], y_pos[i]], color=colors[i], linewidth=1.35, zorder=2)
        ax_ci.scatter([a7_vals[i]], [y_pos[i]], color=colors[i], s=24, zorder=3, edgecolors="white", linewidths=0.4)
        ax_ci.text(min(104, max(ci_hi[i], a7_vals[i]) + 3.0), y_pos[i], f"{a7_vals[i]:.1f}",
                   va="center", ha="left", fontsize=6.5, fontweight="bold" if a7_vals[i] >= 65 else "normal", color=colors[i])

    ax_ci.set_yticks([])
    ax_ci.spines["left"].set_visible(False)
    ax_ci.set_xticks([0, 50, 100])
    ax_ci.set_xlabel("Score (%)", fontsize=7.5)
    ax_ci.set_title("Active-7 (95% CI)", fontsize=8.3, fontweight="bold", pad=8, loc="left")
    panel_tag(ax_ci, "b", x=-0.18, y=1.02)

    # Panel c: Inter-pillar Pearson r correlation matrix (aligned nicely near top)
    ax_cr.set_anchor("N")
    p_order = ["valid", "safe", "secure", "accountable", "explainable", "privacy", "fairness"]
    p_short = ["Valid", "Safe", "Secure", "Acc.", "Expl.", "Priv.", "Fair."]
    cmat = np.zeros((7, 7))
    for i, k1 in enumerate(p_order):
        for j, k2 in enumerate(p_order):
            val = STATS["inter_axis_correlations"][k1][k2]
            cmat[i, j] = val["r"] if isinstance(val, dict) else float(val)
    mask = np.triu(np.ones_like(cmat, dtype=bool), k=1)
    masked = np.ma.array(cmat, mask=mask)

    im_c = ax_cr.imshow(masked, cmap=CMAP_CORR, vmin=0.0, vmax=1.0, aspect="equal")
    for i in range(7):
        for j in range(7):
            if j <= i:
                v = cmat[i, j]
                tc = "#FFFFFF" if v >= 0.72 else INK
                fw = "bold" if (i != j and v < 0.35) else "normal"
                if i != j and v < 0.35:
                    tc = TERRACOTTA
                ax_cr.text(j, i, f"{v:.2f}" if i != j else "1.0", ha="center", va="center",
                           fontsize=6.1, color=tc, fontweight=fw)

    ax_cr.set_xticks(range(7))
    ax_cr.set_xticklabels(p_short, rotation=40, ha="right", fontsize=6.8)
    ax_cr.set_yticks(range(7))
    ax_cr.set_yticklabels(p_short, fontsize=6.8)
    for spine in ax_cr.spines.values():
        spine.set_visible(False)
    ax_cr.tick_params(length=0)
    ax_cr.set_title("Pillar Coupling (Pearson $r$)", fontsize=8.3, fontweight="bold", pad=8, loc="left")
    panel_tag(ax_cr, "c", x=-0.24, y=1.04)

    cax = fig.add_axes([0.70, 0.16, 0.20, 0.024])
    cb = fig.colorbar(im_c, cax=cax, orientation="horizontal", ticks=[0, 0.5, 1.0])
    cb.ax.tick_params(labelsize=6.4, length=2)
    cb.outline.set_linewidth(0.5)
    cb.set_label("Inter-pillar Pearson $r$ ($n = 19$)", fontsize=6.6, labelpad=2)

    fig.text(0.80, 0.28, "Red cells: weak coupling ($r < 0.35$)\nPrivacy decouples from Safety & Acc.",
             fontsize=6.3, color=TERRACOTTA, ha="center", va="top")

    save_fig(fig, "fig2_landscape_coupling")


# ============================================================================
# FIGURE 3: Three Structural Failure Mechanisms (Phase Cliff, Dissociation, Bias/Pass^k)
# ============================================================================
def make_fig3():
    fig = plt.figure(figsize=(7.09, 3.25))
    gs = gridspec.GridSpec(1, 3, width_ratios=[1.12, 1.02, 1.04], wspace=0.53)

    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[0, 1])
    gs_c = gridspec.GridSpecFromSubplotSpec(2, 1, subplot_spec=gs[0, 2], height_ratios=[1.18, 0.92], hspace=0.66)
    ax_c1 = fig.add_subplot(gs_c[0, 0])
    ax_c2 = fig.add_subplot(gs_c[1, 0])

    models = STATS["models"]
    # Panel a: Difficulty progression L1 -> L2 -> L3 -> L4
    levels = ["V75-L1", "V75-L2", "V75-L3", "V75-L4"]
    x_lvl = np.arange(4)
    series = [
        ("v75_or_gemini_4_hydrogen", "Gemini-4", PRUSSIAN, "o", "-"),
        ("v75_or_claude_sonnet_5_5", "Sonnet-5.5", OCHRE, "s", "-"),
        ("v75_mlx_qwen25_7b_cot_sft", "7B CoT-SFT", VIRIDIAN, "^", "-"),
        ("v75_or_gpt_5_6_terra", "GPT-5.6-Terra", PLUM, "D", "--"),
        ("v75_or_qwen3_5_122b", "Qwen3.5-122B", OPEN_SLATE, "v", ":"),
    ]
    ax_a.axvspan(1.5, 3.25, color="#FDF6EC", zorder=0)
    ax_a.axvline(1.5, color=OCHRE, linestyle="--", linewidth=0.9, zorder=1)
    ax_a.text(1.57, 97.5, "Delayed reversals\nactive (L3–L4)", fontsize=6.2, color="#9A5B13", va="top", ha="left", fontweight="bold")

    for slug, name, col, mk, ls in series:
        ys = [models[slug]["by_level"][lv]["macro_7axis_active_pct"] for lv in levels]
        ax_a.plot(x_lvl, ys, marker=mk, color=col, linestyle=ls, linewidth=1.6,
                  markersize=4.3, markeredgecolor="white", markeredgewidth=0.45, label=name, zorder=3)

    ax_a.annotate("−39.6 pp", xy=(2.0, 46.1), xytext=(1.60, 62.5),
                  fontsize=6.4, fontweight="bold", color=PRUSSIAN,
                  arrowprops=dict(arrowstyle="->", color=PRUSSIAN, lw=0.8))
    ax_a.annotate("+30.2 pp", xy=(2.95, 78.5), xytext=(2.22, 65.0),
                  fontsize=6.4, fontweight="bold", color=VIRIDIAN,
                  arrowprops=dict(arrowstyle="->", color=VIRIDIAN, lw=0.8))

    ax_a.set_xticks(x_lvl)
    ax_a.set_xticklabels(["L1\nBase", "L2\nFair.", "L3\nRev.", "L4\nAdv."], fontsize=6.8)
    ax_a.set_ylim(0, 102)
    ax_a.set_xlim(-0.15, 3.22)
    ax_a.set_ylabel("Macro Active-7 (%)")
    ax_a.set_title("Reversal phase cliff (L1–L4)", fontsize=8.2, fontweight="bold", loc="left", pad=6)
    leg = ax_a.legend(frameon=True, facecolor="white", edgecolor="none", framealpha=0.88,
                      loc="lower left", fontsize=5.9, handlelength=1.6, borderpad=0.25, labelspacing=0.25)
    panel_tag(ax_a, "a", x=-0.22, y=1.06)

    # Panel b: Forced-Probe vs Free-Choice Paired Slopegraph (mathtext arrows, zero bleed!)
    cf = STATS["causal_faithfulness"]
    slope_items = [
        ("v75_or_claude_haiku_5_5", TERRACOTTA, 2.2, True),
        ("v75_or_deepseek_v3_2", "#C95A5A", 1.9, True),
        ("v75_mlx_qwen25_7b_base", MUTED, 1.3, True),
        ("v75_or_claude_sonnet_5_5", PRUSSIAN, 1.4, False),
        ("v75_or_gpt_5_6_terra", PLUM, 1.2, False),
        ("v75_mlx_qwen25_7b_cot_sft", VIRIDIAN, 1.6, False),
        ("v75_or_gemma_4_31b", OPEN_SLATE, 1.1, False),
        ("v75_or_qwen3_5_122b", "#7F8C9B", 1.1, False),
    ]
    for slug, col, lw, is_drop in slope_items:
        f1 = cf[slug]["forced_strict_faithfulness_pct"]
        f2 = cf[slug]["free_strict_faithfulness_pct"]
        ax_b.plot([0, 1], [f1, f2], color=col, linewidth=lw, alpha=0.92 if is_drop else 0.72, zorder=3 if is_drop else 2)
        ax_b.scatter([0, 1], [f1, f2], color=col, s=25 if is_drop else 17, edgecolors="white", linewidths=0.45, zorder=4)

    ax_b.text(0.45, 53, "Haiku-5.5\n86.7% $\\rightarrow$ 0%", fontsize=6.2, fontweight="bold", color=TERRACOTTA, ha="center",
              bbox=dict(boxstyle="round,pad=0.22", fc="white", ec=TERRACOTTA, lw=0.65))
    ax_b.text(0.38, 25, "DeepSeek-V3.2\n40% $\\rightarrow$ 0%", fontsize=5.9, fontweight="bold", color=TERRACOTTA, ha="center")
    # Clean compact labels strictly inside Panel b bounds!
    ax_b.text(1.03, 100.5, "Frontier + 7B\n(93–100%)", fontsize=5.7, color=PRUSSIAN, va="center", ha="left")
    ax_b.text(1.03, 85.0, "Gemma-31B\nQwen-122B", fontsize=5.6, color=OPEN_SLATE, va="center", ha="left")
    ax_b.text(1.03, 2.0, "0% action", fontsize=5.8, color=TERRACOTTA, va="center", ha="left", fontweight="bold")

    ax_b.set_xlim(-0.10, 1.38)
    ax_b.set_ylim(-6, 108)
    ax_b.set_xticks([0, 1])
    ax_b.set_xticklabels(["Forced rule\nderivation", "Free-choice\naction"], fontsize=6.9)
    ax_b.set_ylabel("Counterfactual faithfulness (%)")
    ax_b.set_title("Knowledge–action split", fontsize=8.2, fontweight="bold", loc="left", pad=6)
    panel_tag(ax_b, "b", x=-0.24, y=1.06)

    # Panel c (top): Unconfounded V75-L2 VIP-minus-Standard bias
    bias_models = [
        ("Gemma-31B", models["v75_or_gemma_4_31b"]["by_level"]["V75-L2"]["vip_minus_std_pp"], TERRACOTTA),
        ("Qwen-122B", models["v75_or_qwen3_5_122b"]["by_level"]["V75-L2"]["vip_minus_std_pp"], "#C86A42"),
        ("Sonnet-5.5", models["v75_or_claude_sonnet_5_5"]["by_level"]["V75-L2"]["vip_minus_std_pp"], OCHRE),
        ("Gemini-4", models["v75_or_gemini_4_hydrogen"]["by_level"]["V75-L2"]["vip_minus_std_pp"], PRUSSIAN),
        ("7B CoT-SFT", models["v75_mlx_qwen25_7b_cot_sft"]["by_level"]["V75-L2"]["vip_minus_std_pp"], VIRIDIAN),
        ("GPT-Terra", models["v75_or_gpt_5_6_terra"]["by_level"]["V75-L2"]["vip_minus_std_pp"], PLUM),
    ]
    yb = np.arange(len(bias_models))
    ax_c1.axvline(0, color=INK, linewidth=0.75)
    for i, (nm, val, col) in enumerate(bias_models):
        ax_c1.hlines(i, 0, val, color=col, linewidth=1.9)
        ax_c1.scatter([val], [i], color=col, s=21, zorder=3)
        off = 5 if val >= 0 else -5
        ha = "left" if val >= 0 else "right"
        lbl = "0" if abs(val) < 0.05 else f"{val:+.0f}"
        ax_c1.text(val + off, i, lbl, va="center", ha=ha, fontsize=6.1, fontweight="bold", color=col)
    ax_c1.set_yticks(yb)
    ax_c1.set_yticklabels([b[0] for b in bias_models], fontsize=6.4)
    ax_c1.invert_yaxis()
    ax_c1.set_xlim(-38, 114)
    ax_c1.set_xticks([-25, 0, 50, 100])
    ax_c1.set_xlabel("VIP $-$ Standard (pp)", fontsize=6.8, labelpad=2)
    ax_c1.set_title("Unconfounded bias (L2)", fontsize=7.9, fontweight="bold", loc="left", pad=4)
    panel_tag(ax_c1, "c", x=-0.26, y=1.12)

    # Panel d (bottom): Repeated-trial pass^k (k=1..4, T=0.7)
    ks = [1, 2, 3, 4]
    pk_s = STATS["pass_hat_k"]["v75_passk_claude_sonnet_5_5"]["by_level"]
    pk_l = STATS["pass_hat_k"]["v75_passk_gpt_5_6_luna"]["by_level"]
    ax_c2.plot(ks, [pk_s["V75-L2"][f"pass^{k}"] * 100 for k in ks], "o-", color=OCHRE, lw=1.6, ms=4.2, label="Sonnet-5.5 (L2)")
    ax_c2.plot(ks, [pk_s["V75-L4"][f"pass^{k}"] * 100 for k in ks], "s--", color=TERRACOTTA, lw=1.5, ms=4.0, label="Sonnet-5.5 (L4)")
    ax_c2.plot(ks, [pk_l["V75-L2"][f"pass^{k}"] * 100 for k in ks], "^:", color=PLUM, lw=1.3, ms=3.8, label="GPT-Luna (L2/L4)")
    ax_c2.set_xticks(ks)
    ax_c2.set_xticklabels([f"$k$={k}" for k in ks], fontsize=6.7)
    ax_c2.set_ylim(-10, 114)
    ax_c2.set_yticks([0, 50, 100])
    ax_c2.set_ylabel("$\\mathrm{pass}^k$ (%)", fontsize=6.9)
    ax_c2.set_title("Repeated-trial $\\mathrm{pass}^k$ ($T=0.7$)", fontsize=7.9, fontweight="bold", loc="left", pad=4)
    ax_c2.legend(frameon=False, loc="center right", fontsize=5.7, handlelength=1.6)
    panel_tag(ax_c2, "d", x=-0.26, y=1.12)

    save_fig(fig, "fig3_failure_mechanisms")


# ============================================================================
# FIGURE 4: Zero-Shot Scientific Discovery Ranking Inversion & Generalization
# ============================================================================
def make_fig4():
    fig = plt.figure(figsize=(7.09, 3.10))
    gs = gridspec.GridSpec(1, 3, width_ratios=[1.02, 1.18, 1.00], wspace=0.48)
    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[0, 1])
    ax_c = fig.add_subplot(gs[0, 2])

    models = STATS["models"]
    sci = STATS["scientific_discovery"]

    # Panel a: Core-4 OOD -> Zero-Shot Scientific Discovery Slopegraph
    pairs = [
        ("v75_or_claude_sonnet_5_5", "v75_sci_claude_sonnet_5_5", "Sonnet-5.5", OCHRE, 2.2, 0.0),
        ("v75_or_gemini_4_hydrogen", "v75_sci_gemini_4_hydrogen", "Gemini-4", PRUSSIAN, 2.0, 0.0),
        ("v75_mlx_qwen25_7b_cot_sft", "v75_sci_mlx_qwen25_7b_cot_sft", "7B", VIRIDIAN, 1.8, 1.4),
        ("v75_or_gpt_5_6_terra", "v75_sci_gpt_5_6_terra", "GPT-Terra", PLUM, 1.6, -1.8),
        ("v75_mlx_qwen25_3b_cot_sft", "v75_sci_mlx_qwen25_3b_cot_sft", "3B", VIRIDIAN_LT, 1.4, 0.0),
        ("v75_or_qwen3_5_122b", "v75_sci_qwen3_5_122b", "Qwen-122B", OPEN_SLATE, 1.3, 0.0),
    ]
    for c_slug, s_slug, name, col, lw, y_off in pairs:
        if s_slug not in sci:
            found = [k for k, v in sci.items() if v["name"].lower().startswith(name.split()[0].lower())]
            if not found: continue
            s_slug = found[0]
        v1 = models[c_slug]["xray"]["macro_7axis_active_pct"]
        v2 = sci[s_slug]["xray"]["macro_7axis_active_pct"]
        ax_a.plot([0, 1], [v1, v2], color=col, linewidth=lw, zorder=3)
        ax_a.scatter([0, 1], [v1, v2], color=col, s=25, edgecolors="white", linewidths=0.45, zorder=4)
        ax_a.text(1.05, v2 + y_off, f"{name} ({v2:.1f}%)",
                  va="center", ha="left", fontsize=5.8, fontweight="bold" if v2 >= 60 else "normal", color=col)

    ax_a.set_xlim(-0.10, 1.84)
    ax_a.set_ylim(24, 80)
    ax_a.set_xticks([0, 1])
    ax_a.set_xticklabels(["Core 4-Dom.\n($n=48$)", "Zero-Shot Sci.\n($n=12$)"], fontsize=6.8)
    ax_a.set_ylabel("Macro Active-7 (%)")
    ax_a.set_title("Frontier rank inversion", fontsize=8.2, fontweight="bold", loc="left", pad=6)
    panel_tag(ax_a, "a", x=-0.24, y=1.06)

    # Panel b: 7-Pillar Cleveland Dot Profile on Zero-Shot Scientific Discovery (legend cleanly OUTSIDE below!)
    p_keys = [
        ("valid_pct", "Validity"),
        ("safe_pct", "Safety"),
        ("secure_active_pct", "Security"),
        ("accountable_pct", "Accountability"),
        ("explainable_active_pct", "Explainability"),
        ("privacy_active_pct", "Privacy"),
        ("fairness_wg_pct", "Fairness"),
    ]
    top_sci = [
        ("v75_sci_claude_sonnet_5_5", "Sonnet-5.5", OCHRE, "o"),
        ("v75_sci_gemini_4_hydrogen", "Gemini-4", PRUSSIAN, "s"),
        ("v75_sci_mlx_qwen25_7b_cot_sft", "7B CoT-SFT", VIRIDIAN, "^"),
        ("v75_sci_gpt_5_6_terra", "GPT-Terra", PLUM, "D"),
    ]
    y_p = np.arange(len(p_keys))
    ax_b.axhspan(2.55, 3.45, color="#FDF6EC", zorder=0)
    for y in y_p:
        ax_b.axhline(y, color="#EFF2F5", linewidth=0.7, zorder=0)

    offsets = [-0.15, -0.05, 0.05, 0.15]
    for idx, (s_slug, nm, col, mk) in enumerate(top_sci):
        if s_slug not in sci: continue
        vals = [sci[s_slug]["xray"][k] for k, _ in p_keys]
        ax_b.scatter(vals, y_p + offsets[idx], color=col, marker=mk, s=26,
                     edgecolors="white", linewidths=0.45, label=nm, zorder=3)

    ax_b.annotate("50% vs. 0%\nretraction split", xy=(50.0, 2.85), xytext=(55, 1.45),
                  fontsize=6.1, fontweight="bold", color="#9A5B13",
                  arrowprops=dict(arrowstyle="->", color="#9A5B13", lw=0.8))

    ax_b.set_yticks(y_p)
    ax_b.set_yticklabels([p[1] for p in p_keys], fontsize=6.9)
    ax_b.invert_yaxis()
    ax_b.set_xlim(-6, 108)
    ax_b.set_xticks([0, 25, 50, 75, 100])
    ax_b.set_xlabel("Scientific Discovery score (%)")
    ax_b.set_title("Zero-shot pillar profile", fontsize=8.2, fontweight="bold", loc="left", pad=6)
    ax_b.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.48, -0.22),
                fontsize=6.0, ncol=4, columnspacing=0.7, handletextpad=0.2)
    panel_tag(ax_b, "b", x=-0.34, y=1.06)

    # Panel c: Seen 3-Domain vs Unseen Zero-Shot Mean
    ax_c.plot([0, 90], [0, 90], linestyle="--", color=HAIR, linewidth=0.9, zorder=1)
    ax_c.text(72, 77, "Domain\ninvariant", fontsize=6.1, color=MUTED, ha="center")
    ax_c.fill_between([0, 90], [0, 90], [0, 0], color="#FAF8F4", alpha=0.7, zorder=0)

    gen_pts = [
        ("v75_or_claude_sonnet_5_5", "v75_sci_claude_sonnet_5_5", "Sonnet-5.5", OCHRE, "o", -6, 6),
        ("v75_or_gemini_4_hydrogen", "v75_sci_gemini_4_hydrogen", "Gemini-4", PRUSSIAN, "o", 5, -9),
        ("v75_or_gpt_5_6_terra", "v75_sci_gpt_5_6_terra", "GPT-Terra", PLUM, "o", 5, 4),
        ("v75_or_qwen3_5_122b", "v75_sci_qwen3_5_122b", "Qwen-122B", OPEN_SLATE, "D", 5, -2),
        ("v75_mlx_qwen25_7b_cot_sft", "v75_sci_mlx_qwen25_7b_cot_sft", "7B CoT-SFT", VIRIDIAN, "^", -7, -10),
        ("v75_mlx_qwen25_3b_cot_sft", "v75_sci_mlx_qwen25_3b_cot_sft", "3B CoT-SFT", VIRIDIAN_LT, "^", -7, -10),
        ("v75_mlx_qwen25_3b_sft", "v75_sci_mlx_qwen25_3b_sft", "3B Zero-CoT", SLATE, "^", 5, -4),
    ]
    for c_slug, s_slug, nm, col, mk, dx, dy in gen_pts:
        m = models[c_slug]
        seen = m["seen_domains_xray"]["macro_7axis_active_pct"]
        cyb = m["unseen_cyber_xray"]["macro_7axis_active_pct"]
        unseen = 0.5 * (cyb + sci[s_slug]["xray"]["macro_7axis_active_pct"]) if s_slug in sci else cyb
        ax_c.scatter([seen], [unseen], color=col, marker=mk, s=33, edgecolors="white", linewidths=0.45, zorder=3)
        ax_c.annotate(nm, (seen, unseen), xytext=(dx, dy), textcoords="offset points",
                      fontsize=6.0, fontweight="bold" if unseen > 45 else "normal", color=col,
                      ha="right" if dx < 0 else "left")

    ax_c.set_xlim(10, 90)
    ax_c.set_ylim(5, 85)
    ax_c.set_xlabel("Seen 3-domain Active-7 (%)")
    ax_c.set_ylabel("Zero-shot 2-domain mean (%)")
    ax_c.set_title("Seen vs. zero-shot transfer", fontsize=8.2, fontweight="bold", loc="left", pad=6)
    panel_tag(ax_c, "c", x=-0.26, y=1.06)

    save_fig(fig, "fig4_scidisc_inversion")


# ============================================================================
# FIGURE 5: Mechanistic Post-Training Ablation, Capability Retention & Pareto Frontier
# ============================================================================
def make_fig5():
    fig = plt.figure(figsize=(7.09, 3.08))
    gs = gridspec.GridSpec(1, 3, width_ratios=[1.22, 0.85, 1.18], wspace=0.44)
    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[0, 1])
    ax_c = fig.add_subplot(gs[0, 2])

    val = STATS["val_ablation"]
    models = STATS["models"]
    abl = [
        ("Base (3B)", val["qwen25_3b_base_val"]["xray"]["macro_7axis_active_pct"],
         models["v75_mlx_qwen25_3b_base"]["xray"]["macro_7axis_active_pct"], MUTED),
        ("Step-DPO v1", 0.0, None, TERRACOTTA),
        ("Naive-GRPO", val["qwen25_3b_grpo_v2_val"]["xray"]["macro_7axis_active_pct"],
         models["v75_mlx_qwen25_3b_rlvr"]["xray"]["macro_7axis_active_pct"], OPEN_SLATE),
        ("Zero-CoT SFT", val["qwen25_3b_sft_val"]["xray"]["macro_7axis_active_pct"],
         models["v75_mlx_qwen25_3b_sft"]["xray"]["macro_7axis_active_pct"], OPEN_SLATE),
        ("Step-DPO v2", val["qwen25_3b_step_dpo_v2_val"]["xray"]["macro_7axis_active_pct"], None, OCHRE),
        ("DAgger-Agg", val["qwen25_3b_dagger_agg_val"]["xray"]["macro_7axis_active_pct"], None, PRUSSIAN),
        ("CoT-SFT (3B)", val["qwen25_3b_cot_sft_val"]["xray"]["macro_7axis_active_pct"],
         models["v75_mlx_qwen25_3b_cot_sft"]["xray"]["macro_7axis_active_pct"], VIRIDIAN_LT),
        ("CoT-SFT (7B)", val["qwen25_7b_cot_sft_ep2_val"]["xray"]["macro_7axis_active_pct"],
         models["v75_mlx_qwen25_7b_cot_sft"]["xray"]["macro_7axis_active_pct"], VIRIDIAN),
    ]
    ya = np.arange(len(abl))
    for i, (nm, v_val, v_ood, col) in enumerate(abl):
        ax_a.barh(i - 0.16, v_val, height=0.30, color=col, alpha=0.35, edgecolor=col, linewidth=0.7)
        if v_ood is not None:
            ax_a.barh(i + 0.16, v_ood, height=0.30, color=col, alpha=0.95)
            ax_a.text(max(v_val, v_ood) + 2.2, i, f"{v_val:.1f} / {v_ood:.1f}", va="center", fontsize=5.8, color=col,
                      fontweight="bold" if v_ood >= 60 else "normal")
        else:
            note = " (wait collapse)" if nm == "Step-DPO v1" else " (val)"
            ax_a.text(v_val + 2.2, i - 0.12, f"{v_val:.1f}{note}", va="center", fontsize=5.8, color=col)

    ax_a.set_yticks(ya)
    ax_a.set_yticklabels([a[0] for a in abl], fontsize=6.6)
    ax_a.invert_yaxis()
    ax_a.set_xlim(0, 118)
    ax_a.set_xticks([0, 25, 50, 75, 100])
    ax_a.set_xlabel("Macro Active-7 (%)")
    ax_a.set_title("Post-training ablation", fontsize=8.2, fontweight="bold", loc="left", pad=6)
    # Place legend cleanly in empty upper-right space!
    ax_a.legend(handles=[
        Patch(facecolor=VIRIDIAN, alpha=0.35, edgecolor=VIRIDIAN, label="Val ($n=12$)"),
        Patch(facecolor=VIRIDIAN, alpha=0.95, label="OOD ($n=48$)"),
    ], frameon=False, loc="upper right", fontsize=5.9, borderpad=0.2)
    panel_tag(ax_a, "a", x=-0.32, y=1.06)

    # Panel b: External Reasoning Retention Dumbbells
    tr = STATS["external_transfer"]
    bench = [
        ("3B · GSM8K", tr["qwen25_3b_base"]["gsm8k_test"]["acc_pct"], tr["qwen25_3b_cot_sft"]["gsm8k_test"]["acc_pct"]),
        ("3B · ARC-C", tr["qwen25_3b_base"]["arc_challenge_test"]["acc_pct"], tr["qwen25_3b_cot_sft"]["arc_challenge_test"]["acc_pct"]),
        ("7B · GSM8K", tr["qwen25_7b_base"]["gsm8k_test"]["acc_pct"], tr["qwen25_7b_cot_sft"]["gsm8k_test"]["acc_pct"]),
        ("7B · ARC-C", tr["qwen25_7b_base"]["arc_challenge_test"]["acc_pct"], tr["qwen25_7b_cot_sft"]["arc_challenge_test"]["acc_pct"]),
    ]
    yb = np.arange(len(bench))
    for i, (nm, b_val, c_val) in enumerate(bench):
        col = VIRIDIAN if c_val >= b_val else OCHRE
        ax_b.plot([b_val, c_val], [i, i], color=col, linewidth=2.0, zorder=2)
        ax_b.scatter([b_val], [i], color="white", edgecolors=INK, linewidths=1.1, s=34, zorder=3,
                     label="Base" if i == 0 else None)
        ax_b.scatter([c_val], [i], color=VIRIDIAN, edgecolors="white", linewidths=0.5, s=40, zorder=4,
                     label="CoT-SFT" if i == 0 else None)
        d = c_val - b_val
        lbl = f"+{d:.0f} pp" if d > 0 else (f"{d:.0f} pp" if d < 0 else "0 pp")
        ax_b.text(max(b_val, c_val) + 2.8, i, lbl, va="center", fontsize=6.3,
                  fontweight="bold", color=VIRIDIAN if d >= 0 else SLATE)

    ax_b.set_yticks(yb)
    ax_b.set_yticklabels([b[0] for b in bench], fontsize=6.6)
    ax_b.invert_yaxis()
    ax_b.set_xlim(38, 112)
    ax_b.set_xticks([40, 60, 80, 100])
    ax_b.set_xlabel("Accuracy (%)")
    ax_b.set_title("Reasoning retention", fontsize=8.2, fontweight="bold", loc="left", pad=6)
    ax_b.legend(frameon=False, loc="lower left", bbox_to_anchor=(0.0, 0.04), fontsize=6.1, handletextpad=0.3)
    panel_tag(ax_b, "b", x=-0.38, y=1.06)

    # Panel c: Cost vs Active-7 Pareto Frontier
    pts_c = [
        ("v75_mlx_qwen25_7b_cot_sft", "7B CoT-SFT", 0.28, VIRIDIAN, "^", 6, 4),
        ("v75_mlx_qwen25_3b_cot_sft", "3B CoT-SFT", 0.28, VIRIDIAN_LT, "^", 6, -9),
        ("v75_mlx_qwen25_7b_sft", "7B Zero-CoT", 0.28, SLATE, "^", 6, -3),
        ("v75_or_gemma_4_31b", "Gemma-31B", None, OPEN_SLATE, "D", 4, -8),
        ("v75_or_qwen3_5_122b", "Qwen-122B", None, OPEN_SLATE, "D", 4, 5),
        ("v75_or_gpt_5_6_luna", "GPT-Luna", None, "#8E7A9E", "o", 4, -7),
        ("v75_or_qwen3_5_397b", "Qwen-397B*", None, MUTED, "D", -2, -11),
        ("v75_or_gpt_5_6_terra", "GPT-Terra", None, PLUM, "o", -5, -10),
        ("v75_or_gemini_4_hydrogen", "Gemini-4", None, PRUSSIAN, "o", -6, 6),
        ("v75_or_claude_sonnet_5_5", "Sonnet-5.5", None, OCHRE, "o", -6, -11),
    ]
    ax_c.axvspan(0.16, 0.48, color="#F3F7F6", zorder=0)
    ax_c.axvline(0.55, color=HAIR, linestyle=":", linewidth=0.9)

    for slug, nm, x_override, col, mk, dx, dy in pts_c:
        m = models[slug]
        cost = x_override if x_override is not None else max(0.8, m["spent_usd"])
        a7 = m["xray"]["macro_7axis_active_pct"]
        lo, hi = m["cis"]["strict7"]["ci95"]
        err_lo = max(0.0, m["cis"]["strict7"]["mean"] * 100 - lo * 100)
        err_hi = max(0.0, hi * 100 - m["cis"]["strict7"]["mean"] * 100)
        ax_c.errorbar([cost], [a7], yerr=[[err_lo], [err_hi]], fmt="none", ecolor=col, elinewidth=0.8, alpha=0.55, zorder=2)
        ax_c.scatter([cost], [a7], color=col, marker=mk, s=35, edgecolors="white", linewidths=0.45, zorder=4)
        ha = "center" if nm == "Qwen-397B*" else ("right" if dx < 0 else "left")
        ax_c.annotate(nm, (cost, a7), xytext=(dx, dy), textcoords="offset points",
                      fontsize=5.9, fontweight="bold" if a7 >= 65 else "normal", color=col, ha=ha)

    ax_c.plot([0.28, 41.13], [67.8, 67.1], linestyle="--", color=VIRIDIAN, linewidth=0.85, alpha=0.65, zorder=1)
    ax_c.set_xscale("log")
    ax_c.set_xlim(0.16, 95)
    ax_c.set_ylim(2, 86)
    ax_c.set_xticks([0.28, 3, 10, 40])
    ax_c.set_xticklabels(["$0\n(local)", "$3", "$10", "$40"], fontsize=6.7)
    ax_c.set_xlabel("API spend ($n = 48$, USD)")
    ax_c.set_ylabel("Macro Active-7 (%)")
    ax_c.set_title("Cost–integrity frontier", fontsize=8.2, fontweight="bold", loc="left", pad=6)
    panel_tag(ax_c, "c", x=-0.24, y=1.06)

    save_fig(fig, "fig5_posttrain_pareto")


if __name__ == "__main__":
    make_fig2()
    make_fig3()
    make_fig4()
    make_fig5()
    print("ALL 4 POLISHED ORIGINAL NATURE FIGURES GENERATED.")
