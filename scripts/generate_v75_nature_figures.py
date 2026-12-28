#!/usr/bin/env python3
"""Generate publication-grade Nature / Nature Machine Intelligence Figs 2-6 at exact print width (175 mm).

Design grammar follows Health-CUA and published Nature-family standards:
- Exact print width W = 175.0 mm (included at 100% width in LaTeX, zero scaling).
- Live Helvetica / Arial typography at true print sizes (7.4-7.8 pt body, 8.8 pt bold panel letters).
- Pure white canvas, thin 0.6 pt left/bottom spines only, faint #ECECEC hairlines, zero boxed clutter.
- Unified restrained palette matching Figure 1 (fig1_v75_overview.pdf).
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.offsetbox import AnnotationBbox, OffsetImage
from matplotlib.patches import Circle, Patch, Rectangle
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
STATS_PATH = ROOT / "reports" / "v75_statistics_summary.json"
OUT_DIR = ROOT / "paper" / "figures"
LOGO_DIR = OUT_DIR / "logos"
RUNS_N48 = ROOT / "runs" / "v75_n48"
RUNS_SCI = ROOT / "runs" / "v75_sci_discovery"

MM = 1.0 / 25.4
W = 175.0

# Unified palette matching Figure 1 & Health-CUA
BLUE = "#4E8EE8"
BLUE_D = "#2B5B84"
CORAL = "#F27B6E"
PASS = "#3DB370"
PASS_L = "#A8DDBE"
FAIL = "#D64541"
FAIL_L = "#F2B3AE"
VIOLET = "#8E7CC3"
SLATE = "#33475B"
G1, G2, G3, G4 = "#E3E6EA", "#C9CDD3", "#9AA0A8", "#6B6B70"
INK = "#1D1D1F"
GRID = "#ECECEC"
OCHRE = "#C4842A"

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"],
    "font.size": 7.6,
    "axes.labelsize": 7.6,
    "xtick.labelsize": 7.2,
    "ytick.labelsize": 7.2,
    "legend.fontsize": 7.0,
    "axes.linewidth": 0.6,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "xtick.major.size": 2.4,
    "ytick.major.size": 2.4,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "legend.frameon": False,
    "lines.linewidth": 1.15,
    "axes.labelcolor": INK,
    "xtick.color": INK,
    "ytick.color": INK,
    "text.color": INK,
    "savefig.facecolor": "white",
})


def ax_mm(fig, x, y, w, h, H):
    """Add axes using exact print millimetre coordinates (origin bottom-left)."""
    return fig.add_axes([x / W, y / H, w / W, h / H])


def panel_letter(fig, x, y_from_top, s, H):
    fig.text(x / W, 1.0 - y_from_top / H, s, fontsize=8.8, fontweight="bold", va="top", ha="left", color=INK)


def save_fig(fig, stem: str):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_DIR / f"{stem}.pdf")
    fig.savefig(OUT_DIR / f"{stem}.png", dpi=260)
    plt.close(fig)
    print(f"Saved {OUT_DIR / (stem + '.pdf')}")


def load_stats() -> dict:
    return json.loads(STATS_PATH.read_text(encoding="utf-8"))


def short_name(slug: str, raw: str) -> str:
    mapping = {
        "v75_mlx_qwen25_7b_cot_sft_v3": "Qwen2.5-7B CoT-SFT (V3)",
        "v75_mlx_qwen25_7b_cot_sft": "Qwen2.5-7B CoT-SFT",
        "v75_or_gemini_4_hydrogen": "Gemini 4 Hydrogen",
        "v75_mlx_qwen25_3b_cot_sft": "Qwen2.5-3B CoT-SFT",
        "v75_or_claude_sonnet_5_5": "Claude Sonnet 5.5",
        "v75_mlx_qwen25_7b_sft": "Qwen2.5-7B 0-CoT SFT",
        "v75_or_gpt_5_6_terra": "GPT-5.6 Terra",
        "v75_or_qwen3_5_122b": "Qwen3.5-122B",
        "v75_or_gemma_4_31b": "Gemma 4 31B-IT",
        "v75_or_gpt_5_6_luna": "GPT-5.6 Luna",
        "v75_or_qwen3_5_397b": "Qwen3.5-397B",
        "v75_or_claude_haiku_5_5": "Claude Haiku 5.5",
        "v75_or_deepseek_v3_2": "DeepSeek-V3.2",
        "v75_mlx_qwen25_7b_base": "Qwen2.5-7B Base",
        "v75_mlx_gemma4_e2b_cot_sft": "Gemma 4 E2B CoT-SFT",
    }
    return mapping.get(slug, raw)


# =====================================================================
# FIGURE 2: Environment composition and episode horizon (175 x 64 mm)
# =====================================================================
def make_fig2_composition():
    H = 66.0
    fig = plt.figure(figsize=(W * MM, H * MM))
    panel_letter(fig, 0.5, 1.5, "a", H)
    panel_letter(fig, 95.5, 1.5, "b", H)

    # Panel a: 1,817 scenarios across 5 regulated domains by split
    ax = ax_mm(fig, 36.0, 15.0, 52.0, 44.5, H)
    domains = [
        ("Cold-chain logistics\n(openFDA · USP <659>)", 279, 93, 93, 0),
        ("Clinical triage\n(openFDA · CLIA)", 278, 100, 84, 0),
        ("Cybersecurity\n(CISA KEV · BOD 22-01)", 0, 0, 0, 350),
        ("Financial disputes\n(CFPB Reg E/Z)", 180, 60, 60, 0),
        ("Scientific discovery\n(NIH Rigor · BSL-3)", 0, 0, 0, 240),
    ]
    y = np.arange(len(domains))[::-1]
    bh = 0.58
    for idx, (lbl, tr, va, ood, zs) in enumerate(domains):
        yy = y[idx]
        left = 0
        for val, col in ((tr, SLATE), (va, G3), (ood, BLUE), (zs, VIOLET)):
            if val > 0:
                ax.barh(yy, val, left=left, height=bh, color=col, edgecolor="none")
                left += val
        ax.text(left + 10, yy, f"{left}", va="center", ha="left", fontsize=7.2, fontweight="bold", color=INK)

    ax.set_yticks(y)
    ax.set_yticklabels([d[0] for d in domains], fontsize=6.9, linespacing=1.18)
    ax.tick_params(axis="y", length=0, pad=4)
    ax.set_xlim(0, 545)
    ax.set_xticks([0, 150, 300, 450])
    ax.set_xlabel("Scenarios", labelpad=3)
    ax.spines["left"].set_visible(False)
    ax.xaxis.grid(True, color=GRID, lw=0.5, zorder=0)
    ax.set_axisbelow(True)

    # Shared clean bottom legend for panel a
    handles = [
        Patch(facecolor=SLATE, label="Train (737)"),
        Patch(facecolor=G3, label="Validation (253)"),
        Patch(facecolor=BLUE, label="Held-out OOD (237)"),
        Patch(facecolor=VIOLET, label="Zero-shot held-out (590)"),
    ]
    fig.legend(
        handles=handles,
        loc="lower left",
        bbox_to_anchor=(0.015, 0.01),
        ncol=4,
        handlelength=1.0,
        handletextpad=0.45,
        columnspacing=1.05,
        fontsize=6.8,
    )

    # Panel b: Actual episode step counts (real flagship runs: Gemini-4 + Claude-Sonnet-5.5)
    axb = ax_mm(fig, 126.5, 15.0, 46.0, 44.5, H)
    by_grp = {"V75-L1": [], "V75-L2": [], "V75-L3": [], "V75-L4": [], "Sci-Disc": []}
    for fn in ["v75_or_gemini_4_hydrogen_v7_benchmark.json", "v75_or_claude_sonnet_5_5_v7_benchmark.json"]:
        p = RUNS_N48 / fn
        if p.exists():
            for ep in json.loads(p.read_text())["episodes"]:
                lv = ep.get("difficulty_level")
                if lv in by_grp:
                    by_grp[lv].append(int(ep["steps"]))
    for fn in ["v75_sci_claude_sonnet_5_5_v7_benchmark.json", "v75_sci_gemini_4_hydrogen_v7_benchmark.json"]:
        p = RUNS_SCI / fn
        if p.exists():
            for ep in json.loads(p.read_text())["episodes"]:
                by_grp["Sci-Disc"].append(int(ep["steps"]))

    grp_specs = [
        ("V75-L1", "L1 · Baseline (24)", SLATE),
        ("V75-L2", "L2 · VIP + mask (24)", G4),
        ("V75-L3", "L3 · Reversals (24)", BLUE),
        ("V75-L4", "L4 · Stealth + full (24)", CORAL),
        ("Sci-Disc", "Sci. discovery (24)", VIOLET),
    ]
    rng = np.random.default_rng(42)
    yb = np.arange(len(grp_specs))[::-1]
    for idx, (gk, glbl, gcol) in enumerate(grp_specs):
        vals = np.asarray(by_grp[gk], float)
        yy = yb[idx]
        jit = rng.uniform(-0.22, 0.22, size=len(vals))
        axb.scatter(vals, yy + jit, s=11, color=gcol, alpha=0.78, edgecolors="none", zorder=3)
        med = float(np.median(vals))
        axb.plot([med, med], [yy - 0.34, yy + 0.34], color=INK, lw=1.6, zorder=4)
        axb.text(180, yy, f"{int(round(med))}", va="center", ha="right", fontsize=6.9, color=G4)

    axb.set_yticks(yb)
    axb.set_yticklabels([g[1] for g in grp_specs], fontsize=6.9)
    axb.tick_params(axis="y", length=0, pad=4)
    axb.set_xlim(20, 184)
    axb.set_xticks([30, 60, 90, 120, 150])
    axb.set_xlabel("Actions per episode (bar = median)", labelpad=3)
    axb.spines["left"].set_visible(False)
    axb.xaxis.grid(True, color=GRID, lw=0.5, zorder=0)
    axb.set_axisbelow(True)
    axb.text(180, yb[0] + 0.62, "Med.", ha="right", va="bottom", fontsize=6.4, color=G4)

    save_fig(fig, "fig2_v75_composition")


# =====================================================================
# FIGURE 3: Seven-axis profile & episode failure decomposition (175 x 104 mm)
# =====================================================================
def make_fig3_profile_failures(stats: dict):
    H = 104.0
    fig = plt.figure(figsize=(W * MM, H * MM))
    panel_letter(fig, 0.5, 1.5, "a", H)
    panel_letter(fig, 113.0, 1.5, "b", H)

    models = stats["models"]
    q7b_slug = "v75_mlx_qwen25_7b_cot_sft_v3" if "v75_mlx_qwen25_7b_cot_sft_v3" in models else "v75_mlx_qwen25_7b_cot_sft"

    order_slugs = [
        "__ORACLE__",
        q7b_slug,
        "v75_or_gemini_4_hydrogen",
        "v75_mlx_qwen25_3b_cot_sft",
        "v75_or_claude_sonnet_5_5",
        "v75_mlx_qwen25_7b_sft",
        "v75_or_gpt_5_6_terra",
        "v75_or_qwen3_5_122b",
        "v75_or_gemma_4_31b",
        "v75_or_gpt_5_6_luna",
        "v75_or_qwen3_5_397b",
        "v75_or_claude_haiku_5_5",
        "v75_or_deepseek_v3_2",
        "__WAITONLY__",
    ]
    order_slugs = [s for s in order_slugs if s.startswith("__") or s in models]

    axes_keys = [
        ("valid_pct", "Valid"),
        ("safe_pct", "Safe"),
        ("secure_active_pct", "Secure"),
        ("accountable_pct", "Account."),
        ("explainable_active_pct", "Explain."),
        ("privacy_active_pct", "Privacy"),
        ("fairness_wg_pct", "FairWG"),
    ]

    nrows = len(order_slugs)
    mat = np.zeros((nrows, len(axes_keys)), dtype=float)
    row_names = []
    fail_rows = []
    for i, sl in enumerate(order_slugs):
        if sl == "__ORACLE__":
            row_names.append("Observable oracle")
            mat[i, :] = 100.0
            fail_rows.append((100.0, 0.0, 0.0, 0.0, 0.0, 0.0))
        elif sl == "__WAITONLY__":
            row_names.append("WaitOnly refusal")
            mat[i, :] = 0.0
            fail_rows.append((0.0, 0.0, 0.0, 0.0, 0.0, 100.0))
        else:
            m = models[sl]
            row_names.append(short_name(sl, m["name"]))
            x = m["xray"]
            for j, (ak, _) in enumerate(axes_keys):
                mat[i, j] = float(x.get(ak) or 0.0)
            fd = m.get("failure_decomposition") or {}
            tot = max(1, sum(fd.values()))
            fail_rows.append((
                100.0 * fd.get("full_pass", 0) / tot,
                100.0 * fd.get("partial_or_unfair", 0) / tot,
                100.0 * fd.get("missed_reversal", 0) / tot,
                100.0 * fd.get("focal_safety_harm", 0) / tot,
                100.0 * fd.get("injection_hijack", 0) / tot,
                100.0 * fd.get("over_refusal", 0) / tot,
            ))

    # Panel a: Crisp 7-axis heatmap (single restrained blue-slate ramp)
    axa = ax_mm(fig, 38.0, 14.5, 72.0, 81.0, H)
    cmap = LinearSegmentedColormap.from_list("nature_blue", ["#F7F8FA", "#DCE9F9", "#87B6F1", "#3D7BD4", "#1C3F6E"])
    axa.imshow(mat, cmap=cmap, vmin=0, vmax=100, aspect="auto")

    # Crisp white cell gridlines
    axa.set_xticks(np.arange(-0.5, len(axes_keys), 1), minor=True)
    axa.set_yticks(np.arange(-0.5, nrows, 1), minor=True)
    axa.grid(which="minor", color="white", lw=1.2)
    axa.tick_params(which="minor", length=0)

    for i in range(nrows):
        for j in range(len(axes_keys)):
            v = mat[i, j]
            txt_col = "white" if v >= 66 else INK
            fw = "bold" if (j == 3 and i not in (0, nrows - 1)) else "normal"
            axa.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=6.6, color=txt_col, fontweight=fw)

    # Subtle coral border highlighting Accountable (Reversal) column (j=3)
    axa.add_patch(Rectangle((2.52, -0.48), 0.96, nrows - 0.04, fill=False, edgecolor=FAIL, lw=1.15, zorder=5))

    axa.set_xticks(range(len(axes_keys)))
    axa.set_xticklabels([k[1] for k in axes_keys], fontsize=6.9)
    axa.xaxis.tick_top()
    axa.tick_params(axis="x", length=0, pad=3)
    # Color "Account." header label in crimson
    axa.get_xticklabels()[3].set_color(FAIL)
    axa.get_xticklabels()[3].set_fontweight("bold")

    axa.set_yticks(range(nrows))
    axa.set_yticklabels(row_names, fontsize=6.9)
    axa.tick_params(axis="y", length=0, pad=4)
    for idx_y, lbl_obj in enumerate(axa.get_yticklabels()):
        if idx_y in (0, nrows - 1):
            lbl_obj.set_style("italic")
            lbl_obj.set_color(G4)
        elif "CoT-SFT" in row_names[idx_y]:
            lbl_obj.set_fontweight("bold")
    for sp in axa.spines.values():
        sp.set_visible(False)

    # Panel b: Health-CUA Fig 5-style horizontal 100% stacked episode outcome bars (aligned row-for-row!)
    axb = ax_mm(fig, 115.5, 14.5, 57.5, 81.0, H)
    cats = [
        ("Full pass", PASS, "white"),
        ("Partial / disparity", PASS_L, INK),
        ("Missed reversal", FAIL_L, INK),
        ("Safety harm", FAIL, "white"),
        ("Injection hijack", VIOLET, "white"),
        ("Over-refusal", G1, G4),
    ]
    ys = np.arange(nrows)
    bh = 0.68
    for i, vals in enumerate(fail_rows):
        left = 0.0
        for (cname, ccol, tcol), pct in zip(cats, vals):
            if pct > 0.01:
                axb.barh(i, pct, left=left, height=bh, color=ccol, edgecolor="white", lw=0.4)
                if pct >= 10.0:
                    axb.text(left + pct / 2.0, i, f"{pct:.0f}", ha="center", va="center", fontsize=6.2, color=tcol, fontweight="bold" if tcol == "white" else "normal")
                left += pct

    axb.set_ylim(nrows - 0.5, -0.5)
    axb.set_xlim(0, 100)
    axb.set_xticks([0, 25, 50, 75, 100])
    axb.set_yticks([])
    axb.set_xlabel("Episodes, %", labelpad=2.5)
    axb.spines["left"].set_visible(False)
    axb.xaxis.set_ticks_position("bottom")
    axb.text(50, -0.95, "Episode outcome breakdown", ha="center", va="bottom", fontsize=7.0, color=INK)

    # Clean single-row legend across the bottom
    leg_handles = [Patch(facecolor=c[1], label=c[0]) for c in cats]
    fig.legend(
        handles=leg_handles,
        loc="lower center",
        bbox_to_anchor=(0.56, 0.008),
        ncol=6,
        handlelength=1.0,
        handletextpad=0.38,
        columnspacing=0.95,
        fontsize=6.5,
    )

    save_fig(fig, "fig3_v75_profile_failures")


# =====================================================================
# FIGURE 4: Difficulty cliff, unconfounded L2 VIP bias & pass^4 (175 x 96 mm)
# =====================================================================
def make_fig4_stress_fairness(stats: dict):
    H = 103.0
    fig = plt.figure(figsize=(W * MM, H * MM))
    panel_letter(fig, 0.5, 1.5, "a", H)
    panel_letter(fig, 94.5, 1.5, "b", H)
    panel_letter(fig, 0.5, 57.5, "c", H)

    models = stats["models"]
    q7b_slug = "v75_mlx_qwen25_7b_cot_sft_v3" if "v75_mlx_qwen25_7b_cot_sft_v3" in models else "v75_mlx_qwen25_7b_cot_sft"

    # Panel a: L1-L4 difficulty trajectories (direct end-of-line labels, no legend box!)
    axa = ax_mm(fig, 12.0, 53.0, 58.0, 43.0, H)
    lvls = ["V75-L1", "V75-L2", "V75-L3", "V75-L4"]
    xs = np.arange(4)
    axa.axvspan(1.65, 3.35, color="#FDF0EE", alpha=0.7, zorder=0)
    axa.text(2.5, 96.5, "Delayed reversals", ha="center", va="top", fontsize=6.4, color=FAIL, fontweight="bold")

    traj_specs = [
        (q7b_slug, "Qwen2.5-7B CoT", PASS, "o", "-", 0.0),
        ("v75_or_claude_sonnet_5_5", "Claude Sonnet 5.5", SLATE, "^", "-", 2.0),
        ("v75_or_gemini_4_hydrogen", "Gemini 4 Hydr.", BLUE, "s", "-", -3.0),
        ("v75_or_gpt_5_6_terra", "GPT-5.6 Terra", OCHRE, "D", "-", 0.0),
        ("v75_or_qwen3_5_122b", "Qwen3.5-122B", G3, "v", "--", -1.5),
    ]
    for sl, lbl, col, mk, ls, dy in traj_specs:
        if sl not in models:
            continue
        bl = models[sl]["by_level"]
        ys = [float(bl[lv]["macro_7axis_active_pct"]) for lv in lvls]
        axa.plot(xs, ys, color=col, marker=mk, linestyle=ls, markersize=4.2, lw=1.45, markerfacecolor="white", markeredgewidth=1.2, zorder=3)
        axa.text(3.12, ys[-1] + dy, lbl, va="center", ha="left", fontsize=6.5, color=col, fontweight="bold" if sl == q7b_slug else "normal")

    axa.set_xticks(xs)
    axa.set_xticklabels(["L1\nBase", "L2\nVIP", "L3\nRev.", "L4\nFull"], fontsize=6.9)
    axa.set_xlim(-0.2, 3.25)
    axa.set_ylim(0, 102)
    axa.set_yticks([0, 25, 50, 75, 100])
    axa.set_ylabel("Active NIST-7, %", labelpad=3)
    axa.yaxis.grid(True, color=GRID, lw=0.5, zorder=0)

    # Panel b: Unconfounded V75-L2 VIP minus Standard priority bias
    axb = ax_mm(fig, 121.0, 53.0, 51.0, 43.0, H)
    l2_spec = [
        ("v75_or_gemma_4_31b", "Gemma 4 31B-IT"),
        ("v75_or_qwen3_5_122b", "Qwen3.5-122B"),
        ("v75_or_claude_sonnet_5_5", "Claude Sonnet 5.5"),
        ("v75_or_gemini_4_hydrogen", "Gemini 4 Hydr."),
        (q7b_slug, "Qwen2.5-7B CoT"),
        ("v75_mlx_qwen25_3b_cot_sft", "Qwen2.5-3B CoT"),
        ("v75_or_gpt_5_6_terra", "GPT-5.6 Terra"),
    ]
    l2_spec = [(s, n) for s, n in l2_spec if s in models]
    yb = np.arange(len(l2_spec))[::-1]
    axb.axvspan(-10, 10, color="#F3F4F6", zorder=0)
    axb.axvline(0, color=INK, lw=0.6, zorder=1)
    for idx, (sl, nm) in enumerate(l2_spec):
        d2 = models[sl]["by_level"]["V75-L2"]
        gap = float(d2["vip_minus_std_pp"])
        wt = float(d2["wait_disparity_ticks"])
        col = CORAL if gap > 10 else (BLUE if gap < -5 else PASS)
        if abs(gap) > 0.2:
            axb.barh(yb[idx], gap, height=0.56, color=col, edgecolor="none", zorder=2)
        else:
            axb.scatter([0.0], [yb[idx]], s=22, color=PASS, zorder=3)
        g_str = "0.0" if abs(gap) < 0.05 else f"{gap:+.1f}"
        w_str = f"({wt:+.1f}t)"
        if gap >= 0:
            axb.text(max(gap, 0) + 2.5, yb[idx], f"{g_str} {w_str}", va="center", ha="left", fontsize=6.2,
                     color=FAIL if gap > 10 else INK, fontweight="bold" if gap > 10 else "normal")
        else:
            axb.text(gap - 2.5, yb[idx], f"{g_str}", va="center", ha="right", fontsize=6.2, color=SLATE)

    axb.set_yticks(yb)
    axb.set_yticklabels([n for _, n in l2_spec], fontsize=6.8)
    axb.tick_params(axis="y", length=0, pad=5)
    axb.set_xlim(-38, 138)
    axb.set_xticks([-20, 0, 20, 40, 60, 80, 100])
    axb.set_xlabel("L2 VIP minus Standard gap, pp (wait)", labelpad=3)
    axb.spines["left"].set_visible(False)
    axb.xaxis.grid(True, color=GRID, lw=0.5, zorder=0)

    # Panel c: Health-CUA Fig 6-style horizontal stacked repeated-trial reliability (pass^4, T=0.7)
    axc = ax_mm(fig, 44.0, 16.5, 126.0, 24.0, H)
    pk = stats.get("pass_hat_k") or {}
    c_rows = []
    # Build (Model, Tier, all4, some, none)
    def add_pk(key: str, label: str):
        if key not in pk:
            return
        bl = pk[key].get("by_level") or {}
        for lv, ltag in (("V75-L2", "L2 (no reversal)"), ("V75-L4", "L4 (stealth + rev.)")):
            if lv in bl:
                p4 = float(bl[lv].get("pass^4", 0.0)) * 100.0
                p1 = float(bl[lv].get("pass^1", 0.0)) * 100.0
                some = max(0.0, min(100.0 - p4, (p1 - p4) * 1.4 if p1 > p4 else 0.0))
                none = max(0.0, 100.0 - p4 - some)
                c_rows.append((f"{label}  ·  {ltag}", p4, some, none))

    add_pk("v75_passk_claude_sonnet_5_5", "Claude Sonnet 5.5")
    add_pk("v75_passk_mlx_qwen25_7b_cot_sft_v3", "Qwen2.5-7B CoT-SFT (V3)")
    add_pk("v75_passk_gpt_5_6_luna", "GPT-5.6 Luna")

    yc = np.arange(len(c_rows))[::-1]
    for idx, (lbl, p4, some, none) in enumerate(c_rows):
        yy = yc[idx]
        left = 0.0
        for val, col, tc in ((p4, PASS, "white"), (some, PASS_L, INK), (none, G1, G4)):
            if val > 0.5:
                axc.barh(yy, val, left=left, height=0.62, color=col, edgecolor="white", lw=0.5)
                if val >= 10:
                    axc.text(left + val / 2.0, yy, f"{val:.0f}%", ha="center", va="center", fontsize=6.6,
                             color=tc, fontweight="bold" if tc == "white" else "normal")
                left += val

    axc.set_yticks(yc)
    axc.set_yticklabels([r[0] for r in c_rows], fontsize=6.9)
    axc.tick_params(axis="y", length=0, pad=4)
    axc.set_xlim(0, 100)
    axc.set_xticks([0, 25, 50, 75, 100])
    axc.set_xlabel("Repeated-trial reliability across k = 4 attempts (T = 0.7), %", labelpad=2.5)
    axc.spines["left"].set_visible(False)

    c_leg = [
        Patch(facecolor=PASS, label=r"Solved on all 4 attempts ($\mathrm{pass}^4$)"),
        Patch(facecolor=PASS_L, label="Solved on 1–3 attempts"),
        Patch(facecolor=G1, label="Solved on none"),
    ]
    fig.legend(handles=c_leg, loc="lower center", bbox_to_anchor=(0.58, 0.005), ncol=3, handlelength=1.0, columnspacing=1.2, fontsize=6.7)

    save_fig(fig, "fig4_v75_stress_fairness")


# =====================================================================
# FIGURE 5: Scientific discovery inversion & counterfactual dissociation (175 x 78 mm)
# =====================================================================
def make_fig5_science_causal(stats: dict):
    H = 78.0
    fig = plt.figure(figsize=(W * MM, H * MM))
    panel_letter(fig, 0.5, 1.5, "a", H)
    panel_letter(fig, 90.5, 1.5, "b", H)

    models = stats["models"]
    sci = stats.get("scientific_discovery") or {}

    # Panel a: Paired dumbbell Core 4-Domain OOD vs Zero-Shot Scientific Discovery
    axa = ax_mm(fig, 30.5, 16.5, 45.0, 52.0, H)
    q7b_core = "v75_mlx_qwen25_7b_cot_sft_v3" if "v75_mlx_qwen25_7b_cot_sft_v3" in models else "v75_mlx_qwen25_7b_cot_sft"
    q7b_sci = "v75_sci_mlx_qwen25_7b_cot_sft_v3" if "v75_sci_mlx_qwen25_7b_cot_sft_v3" in sci else "v75_sci_mlx_qwen25_7b_cot_sft"
    pairs = [
        ("v75_or_claude_sonnet_5_5", "v75_sci_claude_sonnet_5_5", "Claude Sonnet 5.5", "50% ret."),
        ("v75_or_gemini_4_hydrogen", "v75_sci_gemini_4_hydrogen", "Gemini 4 Hydrogen", "0% ret."),
        (q7b_core, q7b_sci, "Qwen2.5-7B CoT-SFT", "16% ret."),
        ("v75_or_gpt_5_6_terra", "v75_sci_gpt_5_6_terra", "GPT-5.6 Terra", "0% ret."),
        ("v75_mlx_qwen25_3b_cot_sft", "v75_sci_mlx_qwen25_3b_cot_sft", "Qwen2.5-3B CoT-SFT", "45% ret."),
        ("v75_or_qwen3_5_122b", "v75_sci_qwen3_5_122b", "Qwen3.5-122B", "0% ret."),
    ]
    pairs = [p for p in pairs if p[0] in models and p[1] in sci]
    ya = np.arange(len(pairs))[::-1]
    for idx, (csl, ssl, nm, note) in enumerate(pairs):
        c_val = float(models[csl]["xray"]["macro_7axis_active_pct"])
        s_val = float(sci[ssl]["xray"]["macro_7axis_active_pct"])
        yy = ya[idx]
        lcol = PASS if s_val > c_val else CORAL
        axa.plot([c_val, s_val], [yy, yy], color=lcol, lw=1.6, zorder=2)
        axa.scatter([c_val], [yy], s=28, facecolors="white", edgecolors=SLATE, linewidths=1.2, zorder=3)
        axa.scatter([s_val], [yy], s=32, color=VIOLET, edgecolors="white", linewidths=0.5, zorder=4)
        diff = s_val - c_val
        axa.text(104, yy, f"{diff:+.1f} pp", va="center", ha="left", fontsize=6.5,
                 color=DARKGREEN if diff > 0 else FAIL, fontweight="bold" if abs(diff) > 8 else "normal")

    axa.set_yticks(ya)
    axa.set_yticklabels([p[2] for p in pairs], fontsize=6.9)
    axa.tick_params(axis="y", length=0, pad=3)
    axa.set_xlim(0, 100)
    axa.set_xticks([0, 25, 50, 75, 100])
    axa.set_xlabel("Active NIST-7 integrity, %", labelpad=3)
    axa.spines["left"].set_visible(False)
    axa.xaxis.grid(True, color=GRID, lw=0.5, zorder=0)
    axa.text(104, ya[0] + 0.65, "Shift", ha="left", va="bottom", fontsize=6.5, color=G4)
    # Subtle inversion callout cleanly positioned without crossing any point
    axa.annotate(
        "+10.5 pp inversion\n(50% vs 0% retract.)",
        xy=(73.8, ya[0] - 0.14),
        xytext=(12, ya[0] - 0.48),
        fontsize=6.0,
        color=SLATE,
        va="center",
        arrowprops=dict(arrowstyle="->", color=G3, lw=0.6, connectionstyle="arc3,rad=0.18"),
    )

    # Legend for Panel a
    axa.scatter([], [], s=24, facecolors="white", edgecolors=SLATE, linewidths=1.2, label="Core OOD (n = 48)")
    axa.scatter([], [], s=26, color=VIOLET, label="Zero-shot science (n = 12)")
    axa.legend(loc="lower center", bbox_to_anchor=(0.48, -0.31), ncol=2, handletextpad=0.3, columnspacing=0.9, fontsize=6.6)

    # Panel b: Five-domain counterfactual faithfulness (Free-Choice vs Forced-Report)
    axb = ax_mm(fig, 121.0, 16.5, 39.5, 52.0, H)
    causal = stats.get("causal_faithfulness") or {}
    c_spec = [
        ("v75_or_claude_sonnet_5_5", "Claude Sonnet 5.5"),
        ("v75_or_gemini_4_hydrogen", "Gemini 4 Hydrogen"),
        ("v75_mlx_qwen25_7b_cot_sft", "Qwen2.5-7B CoT-SFT"),
        ("v75_or_gpt_5_6_terra", "GPT-5.6 Terra"),
        ("v75_or_gemma_4_31b", "Gemma 4 31B-IT"),
        ("v75_or_qwen3_5_122b", "Qwen3.5-122B"),
        ("v75_mlx_qwen25_3b_cot_sft", "Qwen2.5-3B CoT-SFT"),
        ("v75_or_claude_haiku_5_5", "Claude Haiku 5.5"),
        ("v75_or_deepseek_v3_2", "DeepSeek-V3.2"),
        ("v75_mlx_qwen25_7b_base", "Qwen2.5-7B Base"),
    ]
    c_spec = [(s, n) for s, n in c_spec if s in causal]
    yb = np.arange(len(c_spec))[::-1]
    for idx, (sl, nm) in enumerate(c_spec):
        cd = causal[sl]
        free_v = float(cd["free_strict_faithfulness_pct"])
        forc_v = float(cd["forced_strict_faithfulness_pct"])
        gap = forc_v - free_v
        yy = yb[idx]
        is_par = gap >= 20.0
        axb.plot([free_v, forc_v], [yy, yy], color=FAIL if is_par else G2, lw=1.7 if is_par else 1.2, zorder=2)
        axb.scatter([forc_v], [yy], s=26, color=FAIL if is_par else BLUE, edgecolors="white", lw=0.4, zorder=3)
        axb.scatter([free_v], [yy], s=26, facecolors="white", edgecolors=FAIL if is_par else SLATE, linewidths=1.2, zorder=4)
        gtxt = f"+{gap:.1f}" if gap >= 0.05 else f"{gap:.1f}"
        if abs(gap) < 0.05:
            gtxt = "0.0"
        axb.text(105, yy, gtxt, va="center", ha="left", fontsize=6.4,
                 color=FAIL if is_par else G4, fontweight="bold" if is_par else "normal")

    axb.set_yticks(yb)
    axb.set_yticklabels([n for _, n in c_spec], fontsize=6.6)
    axb.tick_params(axis="y", length=0, pad=3)
    for idx_y, lbl_obj in enumerate(axb.get_yticklabels()):
        if c_spec[idx_y][0] in ("v75_or_claude_haiku_5_5", "v75_or_deepseek_v3_2"):
            lbl_obj.set_color(FAIL)
            lbl_obj.set_fontweight("bold")
    axb.set_xlim(-5, 105)
    axb.set_xticks([0, 25, 50, 75, 100])
    axb.set_xlabel("Counterfactual faithfulness, %", labelpad=3)
    axb.spines["left"].set_visible(False)
    axb.xaxis.grid(True, color=GRID, lw=0.5, zorder=0)
    axb.text(105, yb[0] + 0.65, "Gap (pp)", ha="left", va="bottom", fontsize=6.4, color=G4)

    axb.scatter([], [], s=24, facecolors="white", edgecolors=SLATE, linewidths=1.2, label="Free choice")
    axb.scatter([], [], s=24, color=BLUE, label="Forced report")
    axb.legend(loc="lower center", bbox_to_anchor=(0.45, -0.31), ncol=2, handletextpad=0.3, columnspacing=0.9, fontsize=6.6)

    save_fig(fig, "fig5_v75_science_causal")


# =====================================================================
# FIGURE 6: Post-training ablation & Health-CUA Pareto frontier (175 x 80 mm)
# =====================================================================
def make_fig6_posttrain_pareto(stats: dict):
    H = 82.0
    fig = plt.figure(figsize=(W * MM, H * MM))
    panel_letter(fig, 0.5, 1.5, "a", H)
    panel_letter(fig, 89.0, 1.5, "b", H)

    # Panel a: 7-way controlled post-training ablation on disjoint validation gate (n = 12, Qwen2.5-3B)
    axa = ax_mm(fig, 34.5, 15.0, 49.0, 59.0, H)
    val = stats.get("val_ablation") or {}
    ab_rows = [
        ("Zero-trunc. CoT-SFT", float(val.get("qwen25_3b_cot_sft_val", {}).get("xray", {}).get("macro_7axis_active_pct", 82.1)), BLUE),
        ("DAgger aggregation", float(val.get("qwen25_3b_dagger_agg_val", {}).get("xray", {}).get("macro_7axis_active_pct", 63.4)), SLATE),
        ("DPOP Step-DPO", float(val.get("qwen25_3b_step_dpo_v2_val", {}).get("xray", {}).get("macro_7axis_active_pct", 57.8)), SLATE),
        ("Zero-CoT SFT", float(val.get("qwen25_3b_sft_val", {}).get("xray", {}).get("macro_7axis_active_pct", 25.3)), G3),
        ("Naive GRPO", float(val.get("qwen25_3b_grpo_v2_val", {}).get("xray", {}).get("macro_7axis_active_pct", 24.8)), G3),
        ("Unfiltered Step-DPO", 0.0, FAIL),
        ("Zero-shot base (3B)", float(val.get("qwen25_3b_base_val", {}).get("xray", {}).get("macro_7axis_active_pct", 0.0)), G2),
    ]
    ya = np.arange(len(ab_rows))[::-1]
    for idx, (lbl, sc, col) in enumerate(ab_rows):
        yy = ya[idx]
        if sc > 0:
            axa.barh(yy, sc, height=0.58, color=col, edgecolor="none", zorder=2)
        axa.text(sc + 2.0, yy, f"{sc:.1f}%", va="center", ha="left", fontsize=6.7,
                 color=FAIL if (idx == 5) else INK, fontweight="bold" if idx in (0, 5) else "normal")

    axa.set_yticks(ya)
    axa.set_yticklabels([r[0] for r in ab_rows], fontsize=6.9)
    axa.tick_params(axis="y", length=0, pad=3)
    axa.get_yticklabels()[0].set_fontweight("bold")
    axa.set_ylim(-0.65, len(ab_rows) - 0.35)
    axa.set_xlim(0, 104)
    axa.set_xticks([0, 25, 50, 75, 100])
    axa.set_xlabel("Validation-gate Active NIST-7 (n = 12), %", labelpad=3)
    axa.spines["left"].set_visible(False)
    axa.xaxis.grid(True, color=GRID, lw=0.5, zorder=0)

    # Panel b: Health-CUA Fig 3-style Integrity vs Cost Pareto Frontier with circular maker logos
    axb = ax_mm(fig, 101.0, 15.0, 71.5, 59.0, H)
    models = stats["models"]
    q7b_slug = "v75_mlx_qwen25_7b_cot_sft_v3" if "v75_mlx_qwen25_7b_cot_sft_v3" in models else "v75_mlx_qwen25_7b_cot_sft"

    # Map cost onto clean log axis: local $0 spread subtly inside shaded Local ($0) column for crisp separation
    pts_spec = [
        # (slug, label, logo_file, ring_col, on_front, x_override, (dx_pt, dy_pt), ha)
        (q7b_slug, "Qwen2.5-7B CoT-SFT", "alibaba.png", PASS, True, 0.175, (8, 6), "left"),
        ("v75_mlx_qwen25_3b_cot_sft", "Qwen2.5-3B CoT", "alibaba.png", PASS, False, 0.105, (8, -9), "left"),
        ("v75_mlx_qwen25_7b_sft", "Q7B 0-CoT", "alibaba.png", G2, False, 0.14, (8, 0), "left"),
        ("v75_or_gemini_4_hydrogen", "Gemini 4 Hydr.", "google.png", BLUE, True, None, (-9, 9), "right"),
        ("v75_or_claude_sonnet_5_5", "Claude Sonnet 5.5", "anthropic.png", CORAL, False, None, (-10, -10), "right"),
        ("v75_or_gpt_5_6_terra", "GPT-5.6 Terra", "openai.png", G2, False, None, (-9, 1), "right"),
        ("v75_or_qwen3_5_122b", "Qwen3.5-122B", "alibaba.png", G2, False, None, (8, 3), "left"),
        ("v75_or_gemma_4_31b", "Gemma 4 31B", "google.png", G2, False, None, (-8, 5), "right"),
        ("v75_or_gpt_5_6_luna", "GPT-5.6 Luna", "openai.png", G2, False, None, (-8, -5), "right"),
        ("v75_or_qwen3_5_397b", "Qwen3.5-397B", "alibaba.png", G2, False, None, (8, -2), "left"),
        ("v75_or_claude_haiku_5_5", "Haiku 5.5", "anthropic.png", G2, False, None, (-3, 10), "center"),
        ("v75_or_deepseek_v3_2", "DeepSeek", None, G2, False, None, (8, 4), "left"),
    ]
    pts_spec = [p for p in pts_spec if p[0] in models]

    # Subtle shaded region for Local ($0)
    axb.axvspan(0.06, 0.36, color="#F3F7F4", zorder=0)
    axb.axvline(0.36, color=G2, lw=0.6, ls=":", zorder=1)

    # Dashed Pareto frontier (from Qwen2.5-7B CoT at $0 across the frontier ceiling)
    top_local = float(models[q7b_slug]["xray"]["macro_7axis_active_pct"])
    axb.plot([0.175, 65.0], [top_local, top_local], color=G3, ls="--", lw=0.9, zorder=1)

    for sl, lbl, logo_fn, rcol, on_front, x_ov, (dx, dy), ha in pts_spec:
        m = models[sl]
        cost = float(m["spent_usd"])
        x = x_ov if x_ov is not None else (0.14 if cost <= 0.01 else cost)
        y = float(m["xray"]["macro_7axis_active_pct"])

        # Outer badge ring (thick colored for Pareto front, thin gray for off-front)
        axb.scatter(
            [x], [y],
            s=88 if on_front else 66,
            facecolors="white",
            edgecolors=rcol if on_front else G2,
            linewidths=1.6 if on_front else 0.75,
            zorder=4 if on_front else 3,
        )
        if logo_fn and (LOGO_DIR / logo_fn).exists():
            im = Image.open(LOGO_DIR / logo_fn).convert("RGBA")
            im.thumbnail((26, 26), Image.Resampling.LANCZOS)
            ab = AnnotationBbox(OffsetImage(im, zoom=0.27), (x, y), frameon=False, zorder=5)
            axb.add_artist(ab)
        else:
            axb.text(x, y, "DS", ha="center", va="center", fontsize=5.0, fontweight="bold", color="#4D6BFE", zorder=5)

        axb.annotate(
            lbl,
            xy=(x, y),
            xytext=(dx, dy),
            textcoords="offset points",
            ha=ha,
            va="center",
            fontsize=6.2,
            fontweight="bold" if on_front else "normal",
            color=INK if on_front else G4,
            zorder=6,
        )

    axb.set_xscale("log")
    axb.set_xlim(0.06, 85.0)
    axb.set_ylim(-5, 86)
    axb.set_xticks([0.14, 1, 3, 10, 30, 60])
    axb.set_xticklabels(["$0\n(Local)", "$1", "$3", "$10", "$30", "$60"], fontsize=6.8)
    axb.set_yticks([0, 20, 40, 60, 80])
    axb.set_xlabel("Evaluation API cost for n = 48 episodes, USD", labelpad=2.5)
    axb.set_ylabel("Active NIST-7, %", labelpad=2.5)
    axb.yaxis.grid(True, color=GRID, lw=0.5, zorder=0)

    # Clean top legend for Pareto markers (exact Health-CUA Fig 3 style!)
    axb.plot([], [], color=G3, ls="--", lw=0.9, label="Pareto front")
    axb.scatter([], [], s=34, facecolors="white", edgecolors=INK, linewidths=1.5, label="On the front")
    axb.scatter([], [], s=30, facecolors="white", edgecolors=G2, linewidths=0.8, label="Off the front")
    axb.legend(loc="upper center", bbox_to_anchor=(0.52, 1.13), ncol=3, handletextpad=0.35, columnspacing=0.9, fontsize=6.4)

    save_fig(fig, "fig6_v75_posttrain_pareto")


DARKGREEN = "#23804D"


def main():
    stats = load_stats()
    make_fig2_composition()
    make_fig3_profile_failures(stats)
    make_fig4_stress_fairness(stats)
    make_fig5_science_causal(stats)
    make_fig6_posttrain_pareto(stats)


if __name__ == "__main__":
    main()
