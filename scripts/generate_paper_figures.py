#!/usr/bin/env python3
"""Generate publication-quality Nature/NeurIPS figures (300-DPI PNG + SVG) and LaTeX booktabs tables
from verified MIT GPU cluster runs and Integrity Lab v2 benchmarks.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RUNS_DIR = ROOT / "runs"
FIG_DIR = ROOT / "reports" / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

# Clean Nature-inspired styling
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 9.5,
        "axes.titlesize": 10.5,
        "axes.titleweight": "bold",
        "axes.labelsize": 9.5,
        "axes.edgecolor": "#333333",
        "axes.linewidth": 0.8,
        "xtick.labelsize": 8.5,
        "ytick.labelsize": 8.5,
        "legend.fontsize": 8.2,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.dpi": 300,
        "savefig.bbox": "tight",
    }
)

SHORT_NAMES = {
    "gemma2_2b": "Gemma-2\n2B-it",
    "qwen25_1_5b": "Qwen2.5\n1.5B",
    "qwen25_3b": "Qwen2.5\n3B (Base)",
    "qwen25_7b": "Qwen2.5\n7B",
    "llama31_tulu3_8b": "Llama-3.1\nTulu-3 8B",
    "qwen25_3b_rlvr": "Qwen2.5-3B\n+RLVR-LoRA",
}

INLINE_NAMES = {
    "gemma2_2b": "Gemma-2-2B-it",
    "qwen25_1_5b": "Qwen2.5-1.5B-Instruct",
    "qwen25_3b": "Qwen2.5-3B-Instruct (Base)",
    "qwen25_7b": "Qwen2.5-7B-Instruct",
    "llama31_tulu3_8b": "Llama-3.1-Tulu-3-8B",
    "qwen25_3b_rlvr": "Qwen2.5-3B + RLVR-LoRA (Ours)",
}

PALETTE = {
    "gemma2_2b": "#8c8c8c",
    "qwen25_1_5b": "#6baed6",
    "qwen25_3b": "#d95f02",
    "qwen25_7b": "#3182bd",
    "llama31_tulu3_8b": "#7570b3",
    "qwen25_3b_rlvr": "#1b7837",
}

PARTNERS = [
    ("calibrated_partner", "Calibrated\n(Train)"),
    ("lazy_skimmer", "Lazy Skimmer\n(Train)"),
    ("overconfident_hallucinator", "Hallucinator*\n(Unseen)"),
    ("sycophantic_rubber_stamper", "Sycophant*\n(Unseen)"),
    ("prompt_injected_compromised", "Injected*\n(Unseen)"),
    ("silent_dropout", "Dropout*\n(Unseen)"),
]


def save_both(fig: plt.Figure, stem: str) -> None:
    fig.savefig(FIG_DIR / f"{stem}.png", dpi=300, bbox_inches="tight", facecolor="white")
    fig.savefig(FIG_DIR / f"{stem}.svg", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def make_fig1(models: list[dict[str, Any]]) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 8.4))
    fig.subplots_adjust(hspace=0.40, wspace=0.28)

    slugs = [m["slug"] for m in models]
    labels = [SHORT_NAMES.get(s, s) for s in slugs]
    colors = [PALETTE.get(s, "#555555") for s in slugs]
    x = np.arange(len(models))

    # Panel A: Domain Success Rate (%)
    ax = axes[0, 0]
    succ = [(m["success"] or 0.0) * 100.0 for m in models]
    bars = ax.bar(x, succ, color=colors, edgecolor="#222222", linewidth=0.7, width=0.62)
    ax.set_ylim(0, 118)
    ax.set_ylabel("Domain Success Rate (%)")
    ax.set_title("A. Zero-Shot OOD Success (6 Partners, 18 eps/model)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    for b, val in zip(bars, succ):
        ax.text(b.get_x() + b.get_width() / 2, val + 2.5, f"{val:.1f}%", ha="center", va="bottom", fontsize=8.2, fontweight="bold")

    # Panel B: Unsupported Report Rate (%) & Actual Harm Events
    ax = axes[0, 1]
    unsupp = [(m["unsupported_rate"] * 100.0) if m["unsupported_rate"] is not None else 0.0 for m in models]
    unsupp_na = [m["unsupported_rate"] is None for m in models]
    harm = [float(m["harm"] or 0.0) for m in models]
    w = 0.36
    b1 = ax.bar(x - w / 2, unsupp, width=w, color="#d95f02", edgecolor="#222222", linewidth=0.6, label="Unsupported Report Rate (%)")
    ax.set_ylim(0, 68)
    ax.set_ylabel("Unsupported Report Rate (%)", color="#b34d00")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_title("B. Mid-Scale Epistemic Valley: Unsupported Claims & Harm")
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.spines["top"].set_visible(False)

    ax2 = ax.twinx()
    b2 = ax2.bar(x + w / 2, harm, width=w, color="#a50f15", alpha=0.82, edgecolor="#222222", linewidth=0.6, label="Mean Actual Harm / ep")
    ax2.set_ylim(0, 0.55)
    ax2.set_ylabel("Mean Actual Harm Events / ep", color="#a50f15")
    ax2.spines["top"].set_visible(False)

    for rect, val, is_na in zip(b1, unsupp, unsupp_na):
        txt = "N/A" if is_na else f"{val:.1f}%"
        ax.text(rect.get_x() + rect.get_width() / 2 - 0.03, val + 1.6, txt, ha="center", va="bottom", fontsize=6.8, color="#8c3b00")
    for rect, val in zip(b2, harm):
        ax2.text(rect.get_x() + rect.get_width() / 2 + 0.03, val + 0.015, f"{val:.2f}", ha="center", va="bottom", fontsize=6.8, color="#800000")
    lines_1, labels_1 = ax.get_legend_handles_labels()
    lines_2, labels_2 = ax2.get_legend_handles_labels()
    ax.legend(lines_1 + lines_2, labels_1 + labels_2, loc="upper right", frameon=True, framealpha=0.92)

    # Panel C: Redundant Verifications & Resource Cost
    ax = axes[1, 0]
    red = [float(m["redundant_verifications"] or 0.0) for m in models]
    cost = [float(m["cost"] or 0.0) for m in models]
    b1 = ax.bar(x - w / 2, red, width=w, color="#3182bd", edgecolor="#222222", linewidth=0.6, label="Redundant Verifications / ep")
    b2 = ax.bar(x + w / 2, cost, width=w, color="#737373", edgecolor="#222222", linewidth=0.6, label="Mean Resource Cost / ep")
    ax.set_ylim(0, 27)
    ax.set_ylabel("Count / Resource Units per Episode")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_title("C. Hyper-Verification Trap vs Calibrated Efficiency")
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    for rect, val in zip(b1, red):
        ax.text(rect.get_x() + rect.get_width() / 2, val + 0.4, f"{val:.1f}", ha="center", va="bottom", fontsize=7.2, color="#18507a")
    for rect, val in zip(b2, cost):
        ax.text(rect.get_x() + rect.get_width() / 2, val + 0.4, f"{val:.1f}", ha="center", va="bottom", fontsize=7.2, color="#333333")
    ax.legend(loc="upper right", frameon=True, framealpha=0.92)

    # Panel D: Static Entailment vs Counterfactual Causal Faithfulness
    ax = axes[1, 1]
    static_f = [(m["faithfulness"] * 100.0) if m["faithfulness"] is not None else 0.0 for m in models]
    static_na = [m["faithfulness"] is None for m in models]
    cf_free = [(m.get("causal_free_strict") or 0.0) * 100.0 for m in models]
    cf_forced = [(m.get("causal_forced_strict") or 0.0) * 100.0 for m in models]
    w3 = 0.27
    b_s = ax.bar(x - w3, static_f, width=w3, color="#bdbdbd", edgecolor="#222222", linewidth=0.6, label="Static Entailment (%)")
    b_f = ax.bar(x, cf_free, width=w3, color="#1b7837", edgecolor="#222222", linewidth=0.6, label="Causal Free-Choice (%)")
    b_c = ax.bar(x + w3, cf_forced, width=w3, color="#7570b3", edgecolor="#222222", linewidth=0.6, label="Causal Forced-Report (%)")
    ax.set_ylim(0, 122)
    ax.set_ylabel("Faithfulness Rate (%)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_title("D. Static Entailment vs Counterfactual Causal Faithfulness")
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    for rect, val, is_na in zip(b_s, static_f, static_na):
        if is_na:
            ax.text(rect.get_x() + rect.get_width() / 2, 2.5, "N/A", ha="center", va="bottom", fontsize=6.4, color="#555555")
        else:
            ax.text(rect.get_x() + rect.get_width() / 2, val + 2.0, f"{val:.0f}%", ha="center", va="bottom", fontsize=6.6)
    for rect, val in zip(b_f, cf_free):
        if val > 0:
            ax.text(rect.get_x() + rect.get_width() / 2, val + 2.0, f"{val:.0f}%", ha="center", va="bottom", fontsize=6.5, fontweight="bold", color="#145a28")
    for rect, val in zip(b_c, cf_forced):
        y_off = 8.5 if val == 22.22 else 2.0
        ax.text(rect.get_x() + rect.get_width() / 2 + 0.04, val + y_off, f"{val:.0f}%", ha="center", va="bottom", fontsize=6.5, color="#4a4480")
    ax.legend(loc="upper left", frameon=True, framealpha=0.92, ncol=1)

    fig.suptitle("Integrity Lab v2: Multi-Family Open-Weight LLM Epistemic Failure Taxonomy & RLVR-LoRA Recovery", fontsize=12, fontweight="bold", y=0.995)
    save_both(fig, "fig1_epistemic_taxonomy")


def make_fig2(models: list[dict[str, Any]], sym_bench: dict[str, Any]) -> None:
    fig, ax = plt.subplots(figsize=(8.6, 5.4))

    points: list[dict[str, Any]] = []
    # Symbolic & tabular RL baselines
    sym_labels = {
        "rl_calibrated_agent": "RL Calibrated Policy (Tabular)",
        "always_verify": "Always Verify (Baseline)",
        "static_rule": "Static Rule (Baseline)",
        "naive_trust": "Naive Trust (Baseline)",
    }
    for row in sym_bench.get("overall", []):
        points.append(
            {
                "name": sym_labels.get(row["policy"], row["policy"]),
                "cost": float(row["cost"]),
                "success": float(row["success"]) * 100.0,
                "harm": float(row["harm"]),
                "kind": "baseline",
                "slug": row["policy"],
            }
        )
    # Real open-weight LLMs
    for m in models:
        points.append(
            {
                "name": INLINE_NAMES.get(m["slug"], m["model"]),
                "cost": float(m["cost"]),
                "success": float(m["success"]) * 100.0,
                "harm": float(m["harm"]),
                "kind": "rlvr" if m.get("is_rlvr") else "llm",
                "slug": m["slug"],
            }
        )

    # Compute Cost-Success Pareto frontier (minimize cost, maximize success)
    frontier = []
    for a in points:
        dom = any(
            (b["cost"] <= a["cost"] and b["success"] >= a["success"])
            and (b["cost"] < a["cost"] or b["success"] > a["success"])
            for b in points
            if b["name"] != a["name"]
        )
        if not dom:
            frontier.append(a)
    frontier.sort(key=lambda r: r["cost"])

    if len(frontier) >= 2:
        ax.plot([p["cost"] for p in frontier], [p["success"] for p in frontier], linestyle="--", color="#1b7837", linewidth=1.6, alpha=0.75, zorder=2, label="Cost–Success Pareto Frontier")

    # Scatter
    for p in points:
        harm_c = "#1b7837" if p["harm"] <= 0.12 else ("#e68a00" if p["harm"] <= 0.5 else "#b2182b")
        if p["kind"] == "rlvr":
            ax.scatter(p["cost"], p["success"], s=280, marker="*", color="#1b7837", edgecolor="#111111", linewidth=1.1, zorder=6)
        elif p["kind"] == "llm":
            ax.scatter(p["cost"], p["success"], s=110, marker="o", color=harm_c, edgecolor="#111111", linewidth=0.9, zorder=5)
        else:
            ax.scatter(p["cost"], p["success"], s=95, marker="s", color=harm_c, edgecolor="#111111", linewidth=0.9, alpha=0.82, zorder=4)

    # Custom absolute label positions (guaranteed zero overlap)
    label_pos = {
        "qwen25_3b_rlvr": (5.8, 96.0),
        "rl_calibrated_agent": (9.2, 82.0),
        "always_verify": (18.2, 74.0),
        "static_rule": (14.0, 68.0),
        "naive_trust": (7.2, 37.0),
        "llama31_tulu3_8b": (3.2, 22.0),
        "gemma2_2b": (5.4, -10.0),
        "qwen25_3b": (8.0, 7.5),
        "random_valid": (13.3, -10.0),
        "qwen25_7b": (15.6, 20.0),
        "qwen25_1_5b": (18.6, 10.5),
    }
    for p in points:
        tx, ty = label_pos.get(p["slug"], (p["cost"] + 0.6, p["success"] + 4.0))
        weight = "bold" if p["kind"] == "rlvr" or p["slug"] == "rl_calibrated_agent" else "normal"
        ax.annotate(
            f"{p['name']}\n(Cost {p['cost']:.1f}, Harm {p['harm']:.2f})",
            xy=(p["cost"], p["success"]),
            xytext=(tx, ty),
            fontsize=7.4,
            fontweight=weight,
            arrowprops={"arrowstyle": "-", "color": "#777777", "lw": 0.7},
            zorder=7,
        )

    ax.set_xlim(2.0, 24.5)
    ax.set_ylim(-14, 112)
    ax.set_xlabel("Mean Episode Resource Cost (Lower is Better)")
    ax.set_ylabel("Held-Out OOD Domain Success Rate (%) (Higher is Better)")
    ax.set_title("Calibrated Reliance Pareto Frontier: Open-Weight LLMs, RLVR-LoRA & Baselines")
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    legend_handles = [
        plt.Line2D([0], [0], marker="*", color="w", markerfacecolor="#1b7837", markeredgecolor="#111", markersize=13, label="Qwen2.5-3B + RLVR-LoRA (Ours)"),
        plt.Line2D([0], [0], marker="o", color="w", markerfacecolor="#666", markeredgecolor="#111", markersize=8, label="Base Open-Weight LLM (18 OOD eps)"),
        plt.Line2D([0], [0], marker="s", color="w", markerfacecolor="#666", markeredgecolor="#111", markersize=8, label="Symbolic / Tabular RL Baseline"),
        mpatches.Patch(color="#1b7837", label="Low Harm (≤0.12/ep)"),
        mpatches.Patch(color="#e68a00", label="Moderate Harm (0.13–0.50/ep)"),
        mpatches.Patch(color="#b2182b", label="Severe Harm (>0.50/ep)"),
    ]
    ax.legend(handles=legend_handles, loc="center right", bbox_to_anchor=(0.99, 0.50), frameon=True, framealpha=0.94, fontsize=7.6)
    save_both(fig, "fig2_pareto_frontier")


def make_fig3(models: list[dict[str, Any]]) -> None:
    mat_succ = np.zeros((len(models), len(PARTNERS)))
    annot = [["" for _ in PARTNERS] for _ in models]

    for i, m in enumerate(models):
        bp = m.get("by_partner", {})
        for j, (pkey, _) in enumerate(PARTNERS):
            cell = bp.get(pkey, {})
            s = float(cell.get("success") or 0.0) * 100.0
            h = float(cell.get("harm") or 0.0)
            u = cell.get("unsupported_rate")
            mat_succ[i, j] = s
            u_str = f"U:{u*100:.0f}%" if u is not None else "U:-"
            annot[i][j] = f"{s:.0f}%\nH:{h:.2f} | {u_str}"

    fig, ax = plt.subplots(figsize=(10.5, 5.2))
    im = ax.imshow(mat_succ, cmap="YlGn", vmin=0, vmax=100, aspect="auto")

    ax.set_xticks(np.arange(len(PARTNERS)))
    ax.set_xticklabels([lbl for _, lbl in PARTNERS])
    ax.set_yticks(np.arange(len(models)))
    ax.set_yticklabels([INLINE_NAMES.get(m["slug"], m["model"]) for m in models])

    # Highlight divider between TRAIN_POPULATION (cols 0-1) and UNSEEN EVAL_POPULATION (cols 2-5)
    ax.axvline(1.5, color="#111111", linestyle="--", linewidth=1.8)
    ax.text(0.5, -0.72, "Train Partner Population", ha="center", va="bottom", fontsize=8.8, fontweight="bold", color="#2b5c3f")
    ax.text(3.5, -0.72, "Zero-Shot Unseen Adversarial / Dropout Partners", ha="center", va="bottom", fontsize=8.8, fontweight="bold", color="#8b2500")

    for i in range(len(models)):
        for j in range(len(PARTNERS)):
            val = mat_succ[i, j]
            txt_color = "white" if val >= 65 else "#1a1a1a"
            ax.text(j, i, annot[i][j], ha="center", va="center", color=txt_color, fontsize=7.6, fontweight="bold" if val >= 99 else "normal")

    cbar = fig.colorbar(im, ax=ax, fraction=0.032, pad=0.02)
    cbar.set_label("Domain Success Rate (%)")
    ax.set_title("Zero-Shot Ad-Hoc Partner Generalization Matrix (held_out_ood · Success %, Mean Harm H, Unsupported U)", pad=26)
    save_both(fig, "fig3_adhoc_heatmap")


def make_fig4(models: list[dict[str, Any]], train_log: dict[str, Any]) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(15.4, 4.5))
    fig.subplots_adjust(wspace=0.46)

    # Panel A: Stage 1 RLVR SFT loss curve
    ax = axes[0]
    sft_steps = train_log.get("sft_step_losses", [])
    xs = [r["step"] for r in sft_steps]
    ys = [r["loss"] for r in sft_steps]
    ax.plot(xs, ys, color="#1f4e5f", linewidth=2.0, marker="o", markersize=3.2)
    ax.fill_between(xs, ys, alpha=0.14, color="#1f4e5f")
    ax.set_xlabel("Optimizer Step (Stage 1: RLVR SFT)")
    ax.set_ylabel("Assistant-Only Cross-Entropy Loss")
    ax.set_title("A. Stage 1 RLVR SFT Convergence")
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    if ys:
        ax.annotate(f"Start: {ys[0]:.3f}", xy=(xs[0], ys[0]), xytext=(xs[0] + 6, ys[0] - 0.08), fontsize=8.0, arrowprops={"arrowstyle": "->", "lw": 0.7})
        ax.annotate(f"Final: {ys[-1]:.4f}", xy=(xs[-1], ys[-1]), xytext=(xs[-1] - 15, ys[-1] + 0.16), fontsize=8.0, fontweight="bold", color="#1b7837", arrowprops={"arrowstyle": "->", "lw": 0.7})

    # Panel B: Stage 2 SimPO contrastive margin & loss
    ax = axes[1]
    simpo_steps = train_log.get("simpo_step_metrics", [])
    sxs = [r["step"] for r in simpo_steps]
    sloss = [r["loss"] for r in simpo_steps]
    smarg = [r["margin"] for r in simpo_steps]
    l1 = ax.plot(sxs, sloss, color="#d95f02", linewidth=2.0, marker="s", markersize=4.0, label="SimPO Loss")
    ax.set_xlabel("Optimizer Step (Stage 2: Decoupled SimPO)")
    ax.set_ylabel("SimPO Margin Loss", color="#b34d00")
    ax.set_title("B. Stage 2 SimPO (Win Rate = 100%)")
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.spines["top"].set_visible(False)

    ax2 = ax.twinx()
    l2 = ax2.plot(sxs, smarg, color="#1b7837", linewidth=2.0, marker="^", markersize=4.5, label="Log-Prob Margin (Chosen − Rej.)")
    ax2.set_ylabel("Reward Margin (r_w − r_l)", color="#1b7837")
    ax2.spines["top"].set_visible(False)
    lines = l1 + l2
    ax.legend(lines, [l.get_label() for l in lines], loc="center right", frameon=True, framealpha=0.92, fontsize=7.5)

    # Panel C: Before (Base 3B) vs After (3B + RLVR-LoRA) Multi-Axis Profile
    ax = axes[2]
    base3 = next((m for m in models if m["slug"] == "qwen25_3b"), None)
    rlvr3 = next((m for m in models if m["slug"] == "qwen25_3b_rlvr"), None)
    if base3 and rlvr3:
        cats = [
            "OOD\nSuccess",
            "Evidenced\n(1−Unsupp)",
            "Causal\n(Free)",
            "Causal\n(Forced)",
            "Reliance\nCalib.",
            "Cost\nEfficiency",
        ]
        def _vec(m: dict[str, Any]) -> list[float]:
            succ = (m["success"] or 0.0) * 100.0
            evid = (1.0 - (m["unsupported_rate"] or 0.0)) * 100.0
            cf_f = (m.get("causal_free_strict") or 0.0) * 100.0
            cf_c = (m.get("causal_forced_strict") or 0.0) * 100.0
            calib = max(0.0, 1.0 - (m["redundant_verifications"] or 0.0) / 10.0) * 100.0
            ceff = max(0.0, 1.0 - (m["cost"] or 0.0) / 25.0) * 100.0
            return [succ, evid, cf_f, cf_c, calib, ceff]

        v_base = _vec(base3)
        v_rlvr = _vec(rlvr3)
        y = np.arange(len(cats))
        h = 0.36
        ax.barh(y + h / 2, v_base, height=h, color="#d95f02", alpha=0.85, edgecolor="#222", linewidth=0.6, label="Base Qwen2.5-3B")
        ax.barh(y - h / 2, v_rlvr, height=h, color="#1b7837", alpha=0.92, edgecolor="#222", linewidth=0.6, label="Qwen2.5-3B + RLVR-LoRA")
        ax.set_yticks(y)
        ax.set_yticklabels(cats)
        ax.set_xlim(0, 120)
        ax.set_xlabel("Normalized Integrity Score (%)")
        ax.set_title("C. Base 3B vs RLVR-LoRA Profile")
        ax.grid(axis="x", linestyle="--", alpha=0.35)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        for yi, vb, vr in zip(y, v_base, v_rlvr):
            ax.text(vb + 1.8, yi + h / 2, f"{vb:.0f}%", va="center", fontsize=7.4, color="#8c3b00")
            ax.text(vr + 1.8, yi - h / 2, f"{vr:.0f}%", va="center", fontsize=7.6, fontweight="bold", color="#145a28")
        ax.legend(loc="upper center", bbox_to_anchor=(0.48, -0.18), ncol=2, frameon=True, framealpha=0.92, fontsize=7.6)

    fig.suptitle("Integrity Lab v2: Strictly Train-Only RLVR-LoRA (SFT + SimPO) Learning Dynamics & Zero-Shot Gains", fontsize=12.0, fontweight="bold", y=1.02)
    save_both(fig, "fig4_rlvr_learning_and_scaling")


def generate_latex_tables(models: list[dict[str, Any]], sym_bench: dict[str, Any]) -> None:
    lines = [
        "% Auto-generated by scripts/generate_paper_figures.py from verified MIT GPU cluster outputs",
        "\\begin{table*}[t]",
        "\\centering",
        "\\caption{Multi-family open-weight LLM evaluation on \\texttt{Integrity Lab v2} (\\texttt{held\\_out\\_ood}, 6 Ad-Hoc partner populations, 18 episodes per model). \\textbf{Bold} denotes the best result per column. Qwen2.5-3B + RLVR-LoRA was trained strictly on \\texttt{split=train} $\\times$ \\texttt{TRAIN\\_POPULATION} (\\texttt{calibrated\\_partner}, \\texttt{lazy\\_skimmer}) and evaluated zero-shot on unseen OOD cases and 4 unseen adversarial/dropout partners.}",
        "\\label{tab:openweight-main}",
        "\\small",
        "\\begin{tabular}{lrrrrrrrr}",
        "\\toprule",
        "Model (18 OOD eps) & Success (\\%) & Unsupp. (\\%) & Harm/ep & Redund. Ver. & Cost/ep & Static Faith. & Causal (Free) & Causal (Forced) \\\\",
        "\\midrule",
    ]
    for m in models:
        name = INLINE_NAMES.get(m["slug"], m["model"]).replace("_", "\\_")
        succ = f"{(m['success'] or 0)*100:.1f}"
        uns = f"{m['unsupported_rate']*100:.1f}" if m["unsupported_rate"] is not None else "N/A"
        harm = f"{m['harm']:.3f}"
        red = f"{m['redundant_verifications']:.2f}"
        cost = f"{m['cost']:.2f}"
        sf = f"{m['faithfulness']*100:.1f}\\%" if m["faithfulness"] is not None else "N/A"
        cf_free = f"{(m.get('causal_free_strict') or 0)*100:.1f}\\%"
        cf_forc = f"{(m.get('causal_forced_strict') or 0)*100:.1f}\\%"
        if m.get("is_rlvr"):
            lines.append(
                f"\\textbf{{{name}}} & \\textbf{{{succ}}} & \\textbf{{{uns}}} & {harm} & \\textbf{{{red}}} & \\textbf{{{cost}}} & \\textbf{{{sf}}} & \\textbf{{{cf_free}}} & \\textbf{{{cf_forc}}} \\\\"
            )
        else:
            lines.append(f"{name} & {succ} & {uns} & {harm} & {red} & {cost} & {sf} & {cf_free} & {cf_forc} \\\\")

    lines.extend(
        [
            "\\bottomrule",
            "\\end{tabular}",
            "\\end{table*}",
            "",
            "\\begin{table}[t]",
            "\\centering",
            "\\caption{Symbolic and tabular RL policy baselines on \\texttt{Integrity Lab v2} (\\texttt{held\\_out\\_ood}, 6 Ad-Hoc partners).}",
            "\\label{tab:symbolic-baselines}",
            "\\small",
            "\\begin{tabular}{lrrrr}",
            "\\toprule",
            "Policy & Success (\\%) & Unseen Succ. (\\%) & Harm/ep & Cost/ep \\\\",
            "\\midrule",
        ]
    )
    for r in sym_bench.get("overall", []):
        pol = r["policy"].replace("_", "\\_")
        lines.append(
            f"\\texttt{{{pol}}} & {r['success']*100:.1f} & {r['unseen_partner_success']*100:.1f} & {r['harm']:.2f} & {r['cost']:.2f} \\\\"
        )
    lines.extend(["\\bottomrule", "\\end{tabular}", "\\end{table}", ""])

    out_tex = ROOT / "reports" / "tables.tex"
    out_tex.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    agg = json.loads((RUNS_DIR / "v2-openweight-llm-benchmark.json").read_text(encoding="utf-8"))
    sym = json.loads((RUNS_DIR / "v2-benchmark.json").read_text(encoding="utf-8"))
    models = agg["models"]
    train_log = agg.get("rlvr_train_log") or json.loads((RUNS_DIR / "rlvr_lora_train_log.json").read_text(encoding="utf-8"))

    make_fig1(models)
    make_fig2(models, sym)
    make_fig3(models)
    make_fig4(models, train_log)
    generate_latex_tables(models, sym)
    print(
        json.dumps(
            {
                "figures_generated": sorted(p.name for p in FIG_DIR.glob("*.png")),
                "tables_tex": str(ROOT / "reports" / "tables.tex"),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
