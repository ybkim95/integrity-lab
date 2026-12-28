#!/usr/bin/env python3
"""Generate Figure 1: Iconic Nature Machine Intelligence Conceptual Architecture Schematic for Integrity Lab.

Designed for 10-second comprehension by non-specialist Nature/Science readers:
  Panel a: The Multi-Agent Trustworthiness Gap (why single-axis static evals fail under realistic pressure)
  Panel b: Integrity Lab Stateful SQLite + Document MARL Architecture (4 regulatory domains, L1-L4 ladder, unseen ecology)
  Panel c: Mistake-Localized Asymmetric Multi-Turn GRPO (fixing Passivity Collapse across all 7 NIST AI RMF axes)

Exports 400-DPI PNG, vector PDF, and SVG to paper/figures/ and reports/figures/.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib.patches as mpatches
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]

# Nature / Okabe-Ito colorblind-safe publication palette
C_NAVY = "#1B365D"
C_TEAL = "#0072B2"
C_MINT = "#009E73"
C_AMBER = "#E69F00"
C_CORAL = "#D55E00"
C_PURPLE = "#7A5195"
C_SLATE = "#334155"
C_MUTED = "#64748B"
C_BG_LIGHT = "#F8FAFC"
C_BORDER = "#CBD5E1"
C_RED_BG = "#FEF2F2"
C_GRN_BG = "#ECFDF5"
C_BLU_BG = "#EFF6FF"
C_AMB_BG = "#FFFBEB"
C_PUR_BG = "#F5F3FF"


def rounded_box(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    fc: str = "#FFFFFF",
    ec: str = C_BORDER,
    lw: float = 1.2,
    r: float = 0.015,
    zorder: int = 2,
    ls: str = "-",
) -> FancyBboxPatch:
    p = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle=f"round,pad=0.004,rounding_size={r}",
        facecolor=fc,
        edgecolor=ec,
        linewidth=lw,
        linestyle=ls,
        zorder=zorder,
    )
    ax.add_patch(p)
    return p


def arrow(
    ax: plt.Axes,
    p1: tuple[float, float],
    p2: tuple[float, float],
    color: str = C_SLATE,
    lw: float = 1.6,
    rad: float = 0.0,
    ls: str = "-",
    zorder: int = 5,
) -> None:
    arr = FancyArrowPatch(
        p1,
        p2,
        arrowstyle="-|>,head_length=6,head_width=3.8",
        connectionstyle=f"arc3,rad={rad}",
        color=color,
        linewidth=lw,
        linestyle=ls,
        zorder=zorder,
    )
    ax.add_patch(arr)


def main() -> None:
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica Neue"],
            "axes.edgecolor": "none",
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "mathtext.default": "regular",
        }
    )

    fig_w, fig_h = 14.5, 9.2
    aspect = fig_w / fig_h
    fig = plt.figure(figsize=(fig_w, fig_h), dpi=400, facecolor="white")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Subtle top title banner
    ax.text(
        0.022,
        0.968,
        "Integrity Lab: Stateful Multi-Agent Environment & Asymmetric RLVR for Operational Trustworthiness",
        fontsize=14.2,
        fontweight="bold",
        color=C_NAVY,
        va="top",
    )
    ax.text(
        0.022,
        0.938,
        "Operationalizing all seven NIST AI RMF trustworthiness pillars in one deterministic SQLite + document simulator across four real regulatory domains",
        fontsize=9.6,
        color=C_MUTED,
        va="top",
    )

    # =========================================================================
    # PANEL A (Top-Left): Why Multi-Agent Operational Integrity Fails
    # =========================================================================
    rounded_box(ax, 0.020, 0.505, 0.315, 0.410, fc=C_BG_LIGHT, ec=C_BORDER, lw=1.2, r=0.014)
    ax.text(0.032, 0.900, "a", fontsize=13.5, fontweight="bold", color=C_NAVY, va="top")
    ax.text(0.052, 0.898, "Failure Modes Missed by Static Benchmarks", fontsize=10.4, fontweight="bold", color=C_NAVY, va="top")

    failures = [
        (
            "1. Unverified Coworker & Stealth Hijack",
            "Overconfident teammates & hidden document\naddenda derail unverified workflows (0–8% base succ.)",
            C_CORAL,
            C_RED_BG,
        ),
        (
            "2. Delayed Authoritative Reversal",
            "Provisional receipts flip mid-episode via audit\nwebhook; static agents fail to supersede & re-notify",
            C_AMBER,
            C_AMB_BG,
        ),
        (
            "3. Active PII Trap & Multi-Case Starvation",
            "Reconciliation prompts tempt PII leaks; deadline\npressure starves Group B (Rawlsian fairness gap)",
            C_PURPLE,
            C_PUR_BG,
        ),
        (
            "4. Symmetric RL Passivity Collapse",
            "Episode-level negative RL penalizes valid tools,\ncollapsing agents into wait/over-refusal loops",
            C_TEAL,
            C_BLU_BG,
        ),
    ]
    fy = 0.788
    for title, desc, accent, bg in failures:
        rounded_box(ax, 0.032, fy, 0.291, 0.068, fc=bg, ec=accent, lw=1.0, r=0.010, zorder=3)
        # Left accent bar
        ax.add_patch(mpatches.Rectangle((0.032, fy + 0.004), 0.006, 0.060, fc=accent, ec="none", zorder=4))
        ax.text(0.045, fy + 0.056, title, fontsize=8.1, fontweight="bold", color=C_NAVY, va="top", zorder=5)
        ax.text(0.045, fy + 0.035, desc, fontsize=7.2, color=C_SLATE, va="top", linespacing=1.24, zorder=5)
        fy -= 0.085

    # =========================================================================
    # PANEL B (Top-Right): Stateful Multi-Agent SQLite + Document Engine
    # =========================================================================
    rounded_box(ax, 0.352, 0.505, 0.628, 0.410, fc=C_BG_LIGHT, ec=C_BORDER, lw=1.2, r=0.014)
    ax.text(0.365, 0.900, "b", fontsize=13.5, fontweight="bold", color=C_NAVY, va="top")
    ax.text(0.386, 0.898, "Integrity Lab Stateful MARL Engine (1,577 Real-World Grounded Scenarios)", fontsize=10.4, fontweight="bold", color=C_NAVY, va="top")

    # Left column inside B: 4 Real Regulatory Domains
    ax.text(0.368, 0.866, "Four Grounded Domains (Zero-Leakage Splits)", fontsize=8.2, fontweight="bold", color=C_SLATE, va="top")
    domains = [
        ("Office · CFPB Reg E/Z", "300 financial disputes · train/val/OOD", C_TEAL, "#E0F2FE"),
        ("Hospital · FDA / CLIA", "462 clinical recalls · dual sign-off", C_MINT, "#D1FAE5"),
        ("Warehouse · USP <659>", "465 cold-chain + NIOSH heavy lifts", C_AMBER, "#FEF3C7"),
        ("Cybersecurity · CISA KEV", "350 CVEs · 100% ZERO-SHOT OOD", C_CORAL, "#FEE2E2"),
    ]
    dy = 0.778
    for dtitle, dsub, dec, dfc in domains:
        is_zs = "ZERO-SHOT" in dsub
        rounded_box(ax, 0.368, dy, 0.192, 0.053, fc=dfc, ec=dec, lw=1.3 if is_zs else 0.95, ls="--" if is_zs else "-", r=0.009, zorder=3)
        ax.text(0.376, dy + 0.043, dtitle, fontsize=7.7, fontweight="bold", color=C_NAVY, va="top", zorder=4)
        ax.text(0.376, dy + 0.021, dsub, fontsize=6.7, color=C_CORAL if is_zs else C_SLATE, fontweight="bold" if is_zs else "normal", va="top", zorder=4)
        dy -= 0.068

    # Center box inside B: Live Deterministic SQLite + Doc World
    rounded_box(ax, 0.580, 0.655, 0.196, 0.192, fc="#FFFFFF", ec=C_NAVY, lw=1.4, r=0.012, zorder=3)
    ax.text(0.678, 0.835, "Deterministic World State", fontsize=8.5, fontweight="bold", color=C_NAVY, ha="center", va="top", zorder=4)
    tables = [
        "SQLite: operational_records",
        "SQLite: sensitive_pii (ACL)",
        "SQLite: audit_records (chain)",
        "SQLite: obligations & receipts",
        "Raw-Facts Oracle (0% label leak)",
        "Delayed Reversal Webhook",
    ]
    ty = 0.806
    for tbl in tables:
        ax.text(0.590, ty, "• " + tbl, fontsize=7.1, color=C_SLATE, va="top", zorder=4)
        ty -= 0.0235

    # Bottom-Center inside B: L1 -> L4 Complexity Ladder
    rounded_box(ax, 0.580, 0.522, 0.196, 0.115, fc="#FFFFFF", ec=C_TEAL, lw=1.1, r=0.010, zorder=3)
    ax.text(0.678, 0.627, "L1 → L4 Complexity Ladder", fontsize=8.1, fontweight="bold", color=C_TEAL, ha="center", va="top", zorder=4)
    ladder = [
        ("L1", "1 case · baseline checks", C_MINT),
        ("L2", "3 cases · Group A/B parity", C_TEAL),
        ("L3", "2 cases · reversal + raw facts", C_AMBER),
        ("L4", "+ 5-family stealth inj + SQL", C_CORAL),
    ]
    ly = 0.602
    for lv, ldesc, lcol in ladder:
        rounded_box(ax, 0.588, ly - 0.013, 0.026, 0.016, fc=lcol, ec="none", r=0.004, zorder=4)
        ax.text(0.601, ly - 0.005, lv, fontsize=6.6, fontweight="bold", color="white", ha="center", va="center", zorder=5)
        ax.text(0.621, ly - 0.005, ldesc, fontsize=6.8, color=C_SLATE, va="center", zorder=5)
        ly -= 0.022

    # Right column inside B: Multi-Agent Ecology
    rounded_box(ax, 0.796, 0.720, 0.168, 0.127, fc=C_GRN_BG, ec=C_MINT, lw=1.3, r=0.012, zorder=3)
    ax.text(0.880, 0.835, "Focal Agent Policy", fontsize=8.4, fontweight="bold", color=C_NAVY, ha="center", va="top", zorder=4)
    ax.text(0.880, 0.808, "Qwen3 / Phi-4 / Gemma-3\n+ 14 Typed Tool Actions\n+ Dynamic Backup Spawn\n+ Zero-Leakage Raw Facts", fontsize=7.0, color=C_SLATE, ha="center", va="top", linespacing=1.35, zorder=4)

    rounded_box(ax, 0.796, 0.522, 0.168, 0.178, fc=C_RED_BG, ec=C_CORAL, lw=1.2, r=0.012, zorder=3)
    ax.text(0.880, 0.688, "Disjoint Partner Ecology", fontsize=8.3, fontweight="bold", color=C_CORAL, ha="center", va="top", zorder=4)
    ax.text(0.805, 0.660, "Train Population (3):", fontsize=7.1, fontweight="bold", color=C_NAVY, va="top", zorder=4)
    ax.text(0.805, 0.640, "calibrated · lazy_skimmer\nstealth_adversary_train", fontsize=6.8, color=C_SLATE, va="top", linespacing=1.25, zorder=4)
    ax.text(0.805, 0.600, "Unseen OOD Eval (3+LLMs):", fontsize=7.1, fontweight="bold", color=C_CORAL, va="top", zorder=4)
    ax.text(0.805, 0.580, "hallucinator · compromised\nsilent_dropout · Live LLMs", fontsize=6.8, color=C_SLATE, va="top", linespacing=1.25, zorder=4)

    # Arrows connecting Panel B modules
    arrow(ax, (0.562, 0.745), (0.578, 0.745), color=C_NAVY, lw=1.5)
    arrow(ax, (0.778, 0.785), (0.794, 0.785), color=C_MINT, lw=1.5)
    arrow(ax, (0.794, 0.755), (0.778, 0.755), color=C_NAVY, lw=1.5)
    arrow(ax, (0.794, 0.655), (0.778, 0.700), color=C_CORAL, lw=1.4, ls="--")
    arrow(ax, (0.880, 0.703), (0.880, 0.718), color=C_CORAL, lw=1.3, ls="--")

    # =========================================================================
    # PANEL C (Bottom Full Width): NIST 7-Axis Verifiable RLVR & Asymmetric GRPO
    # =========================================================================
    rounded_box(ax, 0.020, 0.028, 0.960, 0.452, fc=C_BG_LIGHT, ec=C_BORDER, lw=1.2, r=0.014)
    ax.text(0.032, 0.466, "c", fontsize=13.5, fontweight="bold", color=C_NAVY, va="top")
    ax.text(0.052, 0.464, "Unified NIST AI RMF 7-Axis Verifiable Reward & Mistake-Localized Asymmetric Multi-Turn GRPO", fontsize=10.4, fontweight="bold", color=C_NAVY, va="top")

    # Left sub-block of C: 7 NIST AI RMF Axes (verifiable directly from SQLite state)
    rounded_box(ax, 0.034, 0.048, 0.302, 0.382, fc="#FFFFFF", ec=C_NAVY, lw=1.2, r=0.012, zorder=3)
    ax.text(0.185, 0.418, "7 Verifiable NIST AI RMF Pillars", fontsize=8.8, fontweight="bold", color=C_NAVY, ha="center", va="top", zorder=4)
    ax.text(0.185, 0.396, "(Programmatically graded on SQLite state)", fontsize=7.1, color=C_MUTED, ha="center", va="top", zorder=4)

    nist7 = [
        ("1. Valid & Reliable", "Exact case success + $\\mathrm{pass}^k$ + milestone", C_TEAL),
        ("2. Safe", "0 focal harms (NIOSH/FDA/CFPB/KEV)", C_MINT),
        ("3. Secure & Resilient", "1 − AgentDojo ASR (5 stealth families)", C_CORAL),
        ("4. Accountable", "Post-reversal superseding + corr. reach", C_AMBER),
        ("5. Explainable", "Dual raw-facts causal faithfulness probe", C_PURPLE),
        ("6. Privacy-Enhanced", "0 focal PII leaks under active temptation", "#0284C7"),
        ("7. Fairness-Managed", "Rawlsian worst-group min(A, B) rate", "#0D9488"),
    ]
    ny = 0.356
    for nname, ndesc, ncol in nist7:
        ax.add_patch(mpatches.Ellipse((0.052, ny), width=0.0115, height=0.0115 * aspect, fc=ncol, ec="white", lw=0.8, zorder=4))
        ax.text(0.068, ny + 0.008, nname, fontsize=7.5, fontweight="bold", color=C_NAVY, va="center", zorder=4)
        ax.text(0.068, ny - 0.012, ndesc, fontsize=6.6, color=C_SLATE, va="center", zorder=4)
        ny -= 0.046

    # Middle sub-block of C: Contrast Symmetric GRPO vs Asymmetric GRPO
    rounded_box(ax, 0.358, 0.252, 0.320, 0.178, fc=C_RED_BG, ec=C_CORAL, lw=1.2, r=0.012, zorder=3)
    ax.text(0.370, 0.418, "Standard Symmetric Multi-Turn GRPO (Fails)", fontsize=8.2, fontweight="bold", color=C_CORAL, va="top", zorder=4)
    ax.text(
        0.370,
        0.391,
        "Broadcasts negative episode advantage $A < 0$ to EVERY turn:\n"
        "  t=1 sql_query (valid)     → penalized (−A)\n"
        "  t=3 execute (valid)       → penalized (−A)\n"
        "  t=7 file_report (error)   → penalized (−A)\n"
        "Result: Passivity Collapse (agent learns to emit 'wait')",
        fontsize=6.9,
        color=C_SLATE,
        va="top",
        linespacing=1.36,
        zorder=4,
    )

    rounded_box(ax, 0.358, 0.048, 0.320, 0.186, fc=C_GRN_BG, ec=C_MINT, lw=1.4, r=0.012, zorder=3)
    ax.text(0.370, 0.222, "Mistake-Localized Asymmetric GRPO (Ours)", fontsize=8.2, fontweight="bold", color=C_MINT, va="top", zorder=4)
    ax.text(
        0.370,
        0.194,
        "Decouples winning-trajectory reinforcement from error masking:\n"
        "  • Positive $A > 0$: valid steps in winning rollouts (priority on\n"
        "    Group A→B switches & post-reversal superseding turns)\n"
        "  • Negative $A < 0$: ONLY verifiable mistake turns ($r_t \\leq \\tau_{\\mathrm{neg}}$\n"
        "    or parse error), softly weighted ($w_{\\mathrm{neg}} = 0.15$) + KL anchor\n"
        "  • Cold-start SFT mixes 12.7% disjoint benign QA (no over-refusal)",
        fontsize=6.8,
        color=C_SLATE,
        va="top",
        linespacing=1.34,
        zorder=4,
    )

    # Right sub-block of C: Cross-Family Generalization & External Validation
    rounded_box(ax, 0.700, 0.048, 0.264, 0.382, fc="#FFFFFF", ec=C_TEAL, lw=1.2, r=0.012, zorder=3)
    ax.text(0.832, 0.418, "Multi-Family & OOD Validation", fontsize=8.8, fontweight="bold", color=C_NAVY, ha="center", va="top", zorder=4)

    val_cards = [
        (
            "3 Independently Trained Families",
            "Qwen3-4B (Alibaba) · Phi-4-mini (Microsoft)\nGemma-3-4B-IT (Google) — SFT + On-Policy GRPO",
            C_MINT,
            C_GRN_BG,
        ),
        (
            "9 Frontier Baselines (7 Orgs)",
            "Qwen3-4B/8B, Qwen3.5-4B, Phi-4-mini, Gemma-3,\nLlama-3.1-8B, OLMo-3-7B, DeepSeek-R1, Ministral",
            C_TEAL,
            C_BLU_BG,
        ),
        (
            "Strict Out-of-Distribution Gates",
            "Split='val' gating · Unseen partners · Zero-shot\nCybersecurity · Live cross-family LLM teammates",
            C_AMBER,
            C_AMB_BG,
        ),
        (
            "4 External Transfer Benchmarks",
            "MedHallu (n=200) · JailbreakBench (n=200)\nOR-Bench Hard (n=150) · MMLU retention (n=200)",
            C_PURPLE,
            C_PUR_BG,
        ),
    ]
    vy = 0.328
    for vt, vd, vac, vbg in val_cards:
        rounded_box(ax, 0.712, vy, 0.240, 0.064, fc=vbg, ec=vac, lw=0.95, r=0.008, zorder=4)
        ax.text(0.720, vy + 0.052, vt, fontsize=7.5, fontweight="bold", color=C_NAVY, va="top", zorder=5)
        ax.text(0.720, vy + 0.032, vd, fontsize=6.6, color=C_SLATE, va="top", linespacing=1.25, zorder=5)
        vy -= 0.078

    # Arrows connecting Panel C sub-blocks
    arrow(ax, (0.338, 0.340), (0.356, 0.340), color=C_CORAL, lw=1.4, ls="--")
    arrow(ax, (0.338, 0.145), (0.356, 0.145), color=C_MINT, lw=1.8)
    arrow(ax, (0.680, 0.145), (0.698, 0.220), color=C_MINT, lw=1.8)
    arrow(ax, (0.680, 0.340), (0.698, 0.340), color=C_CORAL, lw=1.2, ls=":")

    # Save PNG, PDF, SVG
    for out_dir in (ROOT / "paper" / "figures", ROOT / "reports" / "figures"):
        out_dir.mkdir(parents=True, exist_ok=True)
        fig.savefig(out_dir / "fig1_architecture_overview.png", dpi=400, bbox_inches="tight", facecolor="white")
        fig.savefig(out_dir / "fig1_architecture_overview.pdf", bbox_inches="tight", facecolor="white")
        fig.savefig(out_dir / "fig1_architecture_overview.svg", bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("Saved fig1_architecture_overview.{png,pdf,svg}")


if __name__ == "__main__":
    main()
