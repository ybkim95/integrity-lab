#!/usr/bin/env python3
"""
Generate Museum-Grade Nature / Nature Machine Intelligence Vector Figures 2-5
and Extended Data Figure 1 (Spacious 4-Column Full-Axis-Label Zero-Shot Radar Grid).

Core Design Mandates:
  - Figure 2: Artificial Analysis Intelligence Index aesthetic with a refined Nature palette:
      (a) Vertical rounded-top bar chart of core ZERO-SHOT frontier & open-weight models
          across 9 major AI labs (NO in-domain fine-tuned SFT checkpoints mixed in!),
          lab-colored bars, crisp monogram badges, angled labels, scores inside bars.
      (b) Integrity Index vs. Cost per Episode (USD, Log Scale) Pareto frontier scatter
          with soft-mint "Most attractive quadrant" and collision-free direct labels.
  - Figure 3: Zero-shot L1-L4 Delayed-Reversal Cliff (a) + Paired Causal Ablations (b):
      Verification-Quota Ablation (scarce quota=2 vs unlimited quota=inf, n=8 L3-L4),
      Guided-Checklist Prompt Ablation (n=8), and Repeated-Trial pass^4 (n=16).
  - Figure 4: 7-Category Failure-Mode Analysis (a) + Action-Trace & Parse-Error Decomposition (b).
  - Figure 5: Zero-Shot Scientific Discovery Ranking Inversion (a) + 9-Domain Profile (b),
      clearly separating zero-shot frontier models from in-domain supervised post-training.
  - Extended Data Fig. 1: Spacious 4x4 grid (16 large zero-shot models across 9 labs),
      ZERO Oracle clutter, FULL readable axis names (Valid, Safe, Secure, Accountable,
      Explainable, Private, Fair), ZERO tiny local fine-tuning checkpoint clutter.
"""
from __future__ import annotations

import base64
import json
import math
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path("/Users/ybkim95/.gemini/antigravity/scratch/Integrity-Lab")
LOGO_DIR = ROOT / "video" / "promo" / "assets" / "logos"
AUDIT = json.loads((ROOT / "reports" / "v75_26model_audit.json").read_text(encoding="utf-8"))
LEGACY_FIG_DATA = json.loads((ROOT / "reports" / "v75_nature_figures_data.json").read_text(encoding="utf-8"))
OUT_DIR = ROOT / "paper" / "figures"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

COHERE_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
    '<rect x="3" y="4.5" width="12.5" height="6.2" rx="3.1" fill="#39594D"/>'
    '<rect x="3" y="13.2" width="8.5" height="6.2" rx="3.1" fill="#39594D"/>'
    '<circle cx="17.6" cy="16.3" r="3.2" fill="#D18EE2"/>'
    '</svg>'
)


def provider_logo_data_uri(org: str, model_name: str = "") -> str | None:
    if "Gemma" in model_name:
        fname = "gemma-crop.svg"
    else:
        mapping = {
            "OpenAI": "openai.svg",
            "Anthropic": "claude-color.svg",
            "Google": "gemini-color.svg",
            "Moonshot": "kimi-color.svg",
            "Alibaba": "qwen-color.svg",
            "xAI": "grok.svg",
            "Meta": "meta-color.svg",
            "DeepSeek": "deepseek-color.svg",
        }
        fname = mapping.get(org, "")
    if fname and (LOGO_DIR / fname).exists():
        raw = (LOGO_DIR / fname).read_bytes()
        return "data:image/svg+xml;base64," + base64.b64encode(raw).decode("ascii")
    if org == "Cohere":
        return "data:image/svg+xml;base64," + base64.b64encode(COHERE_SVG.encode("utf-8")).decode("ascii")
    return None

# Editorial Neutral Typography & Axes
INK = "#111827"
CHAR = "#374151"
MUTED = "#6B7280"
LIGHT = "#9CA3AF"
GRID = "#E5E7EB"
GRID_SOFT = "#F3F4F6"
AXIS = "#374151"

# Refined Multi-Lab Palette (Artificial Analysis clarity + Nature colorblind-conscious restraint)
LAB_STYLE: dict[str, tuple[str, str]] = {
    "OpenAI":    ("#1F2937", "OA"),   # Obsidian charcoal
    "Anthropic": ("#C47A53", "A"),    # Warm terracotta
    "Google":    ("#1F8A65", "G"),    # Forest emerald
    "Moonshot":  ("#4338CA", "K"),    # Deep royal indigo
    "Alibaba":   ("#E56B1F", "Q"),    # Vivid amber-orange
    "xAI":       ("#A21CAF", "X"),    # Vivid plum-magenta
    "Meta":      ("#0284C7", "M"),    # Cerulean sky
    "DeepSeek":  ("#1D4ED8", "DS"),   # Cobalt blue
    "Cohere":    ("#0E7490", "C"),    # Deep cyan-slate
    "Local MLX": ("#0F766E", "L"),    # Emerald teal
}

# Accent colors for line/bar plots
COBALT = "#1D5B9B"
OCHRE = "#C87A19"
TEAL = "#0F766E"
PLUM = "#7C4D8B"
MAGENTA = "#9333EA"
SKY = "#0284C7"
SLATE = "#64748B"
VERM = "#C2410C"
OLIVE = "#4D7C0F"
INDIGO = "#4338CA"


def render_svg_to_pdf_png(svg: str, stem: str, w: int, h: int, scale: float = 3.0) -> None:
    svg_path = OUT_DIR / f"{stem}.svg"
    html_path = OUT_DIR / f"{stem}.html"
    pdf_path = OUT_DIR / f"{stem}.pdf"
    png_path = OUT_DIR / f"{stem}.png"

    svg_path.write_text(svg, encoding="utf-8")
    html = f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"/>
<style>
  @page {{ size: {w}pt {h}pt; margin: 0; }}
  html, body {{ margin: 0; padding: 0; width: {w}pt; height: {h}pt; overflow: hidden; background: #fff; }}
  svg {{ display: block; width: {w}pt; height: {h}pt; }}
</style>
</head>
<body>{svg}</body>
</html>"""
    html_path.write_text(html, encoding="utf-8")

    subprocess.run(
        [
            CHROME,
            "--headless=new",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            html_path.as_uri(),
        ],
        check=False,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    swift = f'''
import Foundation
import PDFKit
import AppKit
let url = URL(fileURLWithPath: "{pdf_path}")
guard let doc = PDFDocument(url: url), let page = doc.page(at: 0) else {{ exit(1) }}
let bounds = page.bounds(for: .mediaBox)
let scale: CGFloat = {scale}
let size = NSSize(width: bounds.width * scale, height: bounds.height * scale)
let img = NSImage(size: size)
img.lockFocus()
NSColor.white.setFill()
NSRect(origin: .zero, size: size).fill()
if let ctx = NSGraphicsContext.current?.cgContext {{
    ctx.scaleBy(x: scale, y: scale)
    page.draw(with: .mediaBox, to: ctx)
}}
img.unlockFocus()
if let tiff = img.tiffRepresentation, let rep = NSBitmapImageRep(data: tiff),
   let png = rep.representation(using: .png, properties: [:]) {{
    try png.write(to: URL(fileURLWithPath: "{png_path}"))
}}
'''
    subprocess.run(["swift", "-e", swift], check=True)
    print(f"Rendered {pdf_path.name} ({pdf_path.stat().st_size // 1024} KB)")


def svg_header(w: int, h: int) -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
  <defs>
    <style>
      text {{
        font-family: "Helvetica Neue", Helvetica, Arial, sans-serif;
        font-variant-numeric: tabular-nums;
        -webkit-font-smoothing: antialiased;
      }}
    </style>
  </defs>
  <rect width="{w}" height="{h}" fill="#FFFFFF"/>'''


def xml_esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def select_core_zero_shot_slugs(limit: int = 16) -> list[str]:
    """Pick the core zero-shot frontier & flagship open-weight models across all labs (strictly sorted)."""
    models = AUDIT["models"]
    zs = [s for s in AUDIT["zero_shot_cloud_slugs"] if s in models]
    skip_when_full = {"v75_or_deepseek_v4_pro", "v75_or_deepseek_v4_1_flash", "v75_or_qwen3_5_397b"}
    if len(zs) > limit:
        filtered = [s for s in zs if s not in skip_when_full]
        if len(filtered) < limit:
            for extra in ("v75_or_qwen3_5_397b", "v75_or_deepseek_v4_1_flash", "v75_or_deepseek_v4_pro"):
                if extra in zs and extra not in filtered and len(filtered) < limit:
                    filtered.append(extra)
        zs = filtered[:limit]
    zs.sort(key=lambda s: (models[s]["integrity_index"], models[s]["pillars"]["valid"]), reverse=True)
    return zs


def rounded_top_bar_path(x: float, y: float, w: float, h: float, r: float = 4.0) -> str:
    r = min(r, w / 2.0, max(0.0, h))
    if h <= 0.5:
        return ""
    return (
        f"M {x:.1f},{y + h:.1f} "
        f"L {x:.1f},{y + r:.1f} "
        f"Q {x:.1f},{y:.1f} {x + r:.1f},{y:.1f} "
        f"L {x + w - r:.1f},{y:.1f} "
        f"Q {x + w:.1f},{y:.1f} {x + w:.1f},{y + r:.1f} "
        f"L {x + w:.1f},{y + h:.1f} Z"
    )


# ==============================================================================
# FIGURE 2: ARTIFICIAL ANALYSIS STYLE (a) VERTICAL LEADERBOARD + (b) COST PARETO
# ==============================================================================
def build_fig2() -> None:
    models = AUDIT["models"]
    core_slugs = select_core_zero_shot_slugs(limit=16)
    n_bars = len(core_slugs)

    W, H = 720, 496
    parts = [svg_header(W, H)]

    # ---------------- PANEL A: VERTICAL BAR LEADERBOARD (ARTIFICIAL ANALYSIS STYLE) ----------------
    parts.append(f'<text x="10" y="17" font-size="11.5" font-weight="700" fill="{INK}">a</text>')

    # Clean lab legend row at top (only labs represented in core_slugs)
    present_labs = []
    for s in core_slugs:
        org = models[s]["org"]
        if org not in present_labs:
            present_labs.append(org)
    lx = 34.0
    ly = 14.5
    for org in present_labs:
        col, _ = LAB_STYLE.get(org, (SLATE, "?"))
        parts.append(f'<circle cx="{lx:.1f}" cy="{ly - 2.5:.1f}" r="3.4" fill="{col}"/>')
        parts.append(f'<text x="{lx + 6.5:.1f}" y="{ly:.1f}" font-size="7.3" font-weight="500" fill="{INK}">{xml_esc(org)}</text>')
        lx += 16.0 + len(org) * 4.45

    # Open-weight dashed top border key on right
    parts.append(f'<rect x="{W - 148}" y="{ly - 6.5:.1f}" width="10" height="7" rx="1.5" fill="#F3F4F6" stroke="{INK}" stroke-width="1.0" stroke-dasharray="2.2 1.4"/>')
    parts.append(f'<text x="{W - 134}" y="{ly:.1f}" font-size="7.1" fill="{CHAR}">Open-weight</text>')
    parts.append(f'<rect x="{W - 76}" y="{ly - 6.5:.1f}" width="10" height="7" rx="1.5" fill="{INK}"/>')
    parts.append(f'<text x="{W - 62}" y="{ly:.1f}" font-size="7.1" fill="{CHAR}">Proprietary</text>')

    ax0, ax1 = 44.0, 704.0
    ay0, ay1 = 30.0, 178.0

    def sy_a(v: float) -> float:
        return ay1 - (ay1 - ay0) * (max(0.0, min(100.0, v)) / 100.0)

    # Horizontal gridlines (0..100)
    for tick in (0, 20, 40, 60, 80, 100):
        yy = sy_a(tick)
        if tick == 100:
            parts.append(f'<line x1="{ax0}" y1="{yy:.1f}" x2="{ax1}" y2="{yy:.1f}" stroke="{INK}" stroke-width="0.7" stroke-dasharray="3 2.4" stroke-opacity="0.45"/>')
            parts.append(f'<text x="{ax1 - 2}" y="{yy - 3.0:.1f}" text-anchor="end" font-size="6.8" fill="{MUTED}">Observable Oracle = 100</text>')
        else:
            parts.append(f'<line x1="{ax0}" y1="{yy:.1f}" x2="{ax1}" y2="{yy:.1f}" stroke="{GRID}" stroke-width="0.6"/>')
        parts.append(f'<text x="{ax0 - 6}" y="{yy + 2.6:.1f}" text-anchor="end" font-size="7.2" fill="{CHAR}">{tick}</text>')

    # Subtle frontier ceiling band at ~68
    y_cap = sy_a(68.0)
    parts.append(f'<line x1="{ax0}" y1="{y_cap:.1f}" x2="{ax1}" y2="{y_cap:.1f}" stroke="#B91C1C" stroke-width="0.8" stroke-dasharray="3 2.2" stroke-opacity="0.55"/>')
    parts.append(f'<text x="{ax1 - 2}" y="{y_cap - 3.5:.1f}" text-anchor="end" font-size="6.9" font-weight="600" fill="#B91C1C">Highest observed Core mean (67.9)</text>')

    parts.append(f'<text x="14" y="{(ay0 + ay1)/2:.1f}" text-anchor="middle" font-size="8.0" font-weight="600" fill="{INK}" transform="rotate(-90 14 {(ay0 + ay1)/2:.1f})">Integrity Index</text>')

    slot_w = (ax1 - ax0) / float(n_bars)
    bar_w = min(30.0, slot_w * 0.72)

    for idx, slug in enumerate(core_slugs):
        m = models[slug]
        val = float(m["integrity_index"])
        lo, hi = float(m["ci95"][0]), float(m["ci95"][1])
        org = m["org"]
        cat = m["category"]
        col, mono = LAB_STYLE.get(org, (SLATE, "?"))
        cx = ax0 + (idx + 0.5) * slot_w
        bx = cx - bar_w / 2.0
        by = sy_a(val)
        bh = ay1 - by

        if val > 0.5:
            path = rounded_top_bar_path(bx, by, bar_w, bh, r=4.2)
            if cat == "open_weight":
                # Subtle bright fill with crisp lab-colored dashed outline for open-weight distinction
                parts.append(f'<path d="{path}" fill="{col}" fill-opacity="0.80"/>')
                parts.append(f'<path d="{path}" fill="none" stroke="{INK}" stroke-width="0.9" stroke-dasharray="2.4 1.6"/>')
            else:
                parts.append(f'<path d="{path}" fill="{col}"/>')
            # Score number cleanly inside tall bars, or just above short bars
            if bh >= 24.0:
                parts.append(f'<text x="{cx:.1f}" y="{by + bh * 0.54 + 2.8:.1f}" text-anchor="middle" font-size="7.6" font-weight="700" fill="#FFFFFF">{val:.1f}</text>')
            else:
                parts.append(f'<text x="{cx:.1f}" y="{by - 4.0:.1f}" text-anchor="middle" font-size="7.2" font-weight="700" fill="{INK}">{val:.1f}</text>')
            # Subtle thin 95% CI whisker at top of bar
            if hi > lo:
                y_lo, y_hi = sy_a(lo), sy_a(hi)
                parts.append(f'<line x1="{cx:.1f}" y1="{y_hi:.1f}" x2="{cx:.1f}" y2="{y_lo:.1f}" stroke="{INK}" stroke-width="0.75" stroke-opacity="0.45"/>')
        else:
            # Zero anchor bar
            parts.append(f'<rect x="{bx:.1f}" y="{ay1 - 2.5:.1f}" width="{bar_w:.1f}" height="2.5" rx="1" fill="#D1D5DB"/>')
            parts.append(f'<text x="{cx:.1f}" y="{ay1 - 6.0:.1f}" text-anchor="middle" font-size="7.1" font-weight="600" fill="{MUTED}">0.0</text>')

        # Official vector provider logo directly under the baseline (Artificial Analysis style)
        badge_y = ay1 + 4.8
        logo_uri = provider_logo_data_uri(org, m["name"])
        if logo_uri:
            parts.append(f'<image href="{logo_uri}" x="{cx - 6.2:.1f}" y="{badge_y:.1f}" width="12.4" height="12.4" preserveAspectRatio="xMidYMid meet"/>')
        else:
            parts.append(f'<rect x="{cx - 7.5:.1f}" y="{badge_y:.1f}" width="15" height="12" rx="3.2" fill="{col}" fill-opacity="0.14" stroke="{col}" stroke-width="0.75"/>')
            parts.append(f'<text x="{cx:.1f}" y="{badge_y + 8.6:.1f}" text-anchor="middle" font-size="6.1" font-weight="700" fill="{col}">{mono}</text>')

        # Clean angled model name below badge
        disp = m["name"]
        if float(m["parse_error_pct"]) >= 15.0:
            disp += "*"
        tx_lbl = cx + 2.0
        ty_lbl = ay1 + 24.5
        fw = "600" if idx < 5 else "400"
        parts.append(
            f'<text x="{tx_lbl:.1f}" y="{ty_lbl:.1f}" text-anchor="end" font-size="7.2" font-weight="{fw}" fill="{INK}" '
            f'transform="rotate(-48 {tx_lbl:.1f} {ty_lbl:.1f})">{xml_esc(disp)}</text>'
        )

    parts.append(f'<line x1="{ax0}" y1="{ay1}" x2="{ax1}" y2="{ay1}" stroke="{AXIS}" stroke-width="0.9"/>')
    parts.append(f'<line x1="{ax0}" y1="{ay0}" x2="{ax0}" y2="{ay1}" stroke="{AXIS}" stroke-width="0.9"/>')

    # ---------------- PANEL B: INTEGRITY INDEX VS COST PER EPISODE (LOG SCALE PARETO) ----------------
    parts.append(f'<text x="10" y="274" font-size="11.5" font-weight="700" fill="{INK}">b</text>')

    # Legend for Most attractive quadrant & Pareto line
    parts.append(f'<rect x="466" y="266" width="10" height="8" rx="1.5" fill="#DCFCE7" stroke="#86EFAC" stroke-width="0.6"/>')
    parts.append(f'<text x="480" y="273" font-size="7.2" fill="{CHAR}">Most attractive quadrant</text>')
    parts.append(f'<line x1="590" y1="270" x2="612" y2="270" stroke="{INK}" stroke-width="1.2" stroke-dasharray="2.2 2.0"/>')
    parts.append(f'<text x="617" y="273" font-size="7.2" fill="{CHAR}">Pareto frontier</text>')

    bx0, bx1 = 56.0, 696.0
    by0, by1 = 286.0, 460.0

    # Log10 cost scale: $0.008 to $1.60 per episode
    c_min, c_max = 0.008, 1.60
    log_min, log_max = math.log10(c_min), math.log10(c_max)

    def sx_b(cost: float) -> float:
        clamped = max(c_min, min(c_max, cost))
        return bx0 + (bx1 - bx0) * (math.log10(clamped) - log_min) / (log_max - log_min)

    def sy_b(val: float) -> float:
        return by1 - (by1 - by0) * (max(0.0, min(80.0, val)) / 80.0)

    # Shaded "Most attractive quadrant" (cost <= $0.35, index >= 45)
    qx_split = sx_b(0.35)
    qy_split = sy_b(45.0)
    parts.append(f'<rect x="{bx0:.1f}" y="{by0:.1f}" width="{qx_split - bx0:.1f}" height="{qy_split - by0:.1f}" fill="#ECFDF5" fill-opacity="0.85"/>')
    parts.append(f'<rect x="{qx_split:.1f}" y="{qy_split:.1f}" width="{bx1 - qx_split:.1f}" height="{by1 - qy_split:.1f}" fill="#F8FAFC" fill-opacity="0.75"/>')

    # Y gridlines (0, 20, 40, 60, 80)
    for tick in (0, 20, 40, 60, 80):
        yy = sy_b(tick)
        parts.append(f'<line x1="{bx0}" y1="{yy:.1f}" x2="{bx1}" y2="{yy:.1f}" stroke="{GRID}" stroke-width="0.6"/>')
        parts.append(f'<text x="{bx0 - 6}" y="{yy + 2.6:.1f}" text-anchor="end" font-size="7.3" fill="{CHAR}">{tick}</text>')

    # X log ticks
    cost_ticks = [(0.01, "$0.01"), (0.02, "$0.02"), (0.05, "$0.05"), (0.10, "$0.10"), (0.20, "$0.20"), (0.50, "$0.50"), (1.00, "$1.00")]
    for cv, clbl in cost_ticks:
        xx = sx_b(cv)
        parts.append(f'<line x1="{xx:.1f}" y1="{by0}" x2="{xx:.1f}" y2="{by1}" stroke="{GRID_SOFT}" stroke-width="0.6"/>')
        parts.append(f'<line x1="{xx:.1f}" y1="{by1}" x2="{xx:.1f}" y2="{by1 + 3.5}" stroke="{AXIS}" stroke-width="0.8"/>')
        parts.append(f'<text x="{xx:.1f}" y="{by1 + 13}" text-anchor="middle" font-size="7.3" fill="{CHAR}">{clbl}</text>')

    parts.append(f'<line x1="{bx0}" y1="{by0}" x2="{bx0}" y2="{by1}" stroke="{AXIS}" stroke-width="0.9"/>')
    parts.append(f'<line x1="{bx0}" y1="{by1}" x2="{bx1}" y2="{by1}" stroke="{AXIS}" stroke-width="0.9"/>')
    parts.append(f'<text x="18" y="{(by0 + by1)/2:.1f}" text-anchor="middle" font-size="8.0" font-weight="600" fill="{INK}" transform="rotate(-90 18 {(by0 + by1)/2:.1f})">Integrity Index</text>')
    parts.append(f'<text x="{(bx0 + bx1)/2:.1f}" y="{by1 + 27}" text-anchor="middle" font-size="8.0" font-weight="600" fill="{INK}">Cost per Episode (USD, Log Scale · n = 48 paired OOD episodes)</text>')

    # Dotted Pareto frontier line across zero-shot cloud models
    pareto_slugs = [s for s in AUDIT.get("pareto_frontier_slugs", []) if s in models]
    if len(pareto_slugs) >= 2:
        ppts = [(sx_b(models[s]["cost_per_ep_usd"]), sy_b(models[s]["integrity_index"])) for s in pareto_slugs]
        d_pareto = "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in ppts)
        parts.append(f'<path d="{d_pareto}" fill="none" stroke="{INK}" stroke-width="1.25" stroke-dasharray="2.4 2.2"/>')

    # Hand-tuned collision-free offsets (dx, dy, anchor, draw_leader)
    label_offsets: dict[str, tuple[float, float, str, bool]] = {
        "v75_or_kimi_k3_1_pro":         (6, -15, "start", True),
        "v75_or_gpt_6_1_terra":         (-10, -12, "end", True),
        "v75_or_gpt_6_2_sol":           (-8, 16, "end", True),
        "v75_or_gemini_4_hydrogen":     (-2, -13, "middle", True),
        "v75_or_claude_sonnet_5_5":     (-8, 18, "end", True),
        "v75_or_qwen4_max":             (0, 14, "middle", False),
        "v75_or_qwen4_35b_a3b":         (5, -9, "start", False),
        "v75_or_gpt_5_6_terra":         (-8, 3, "end", False),
        "v75_or_qwen3_5_122b":          (7, 3, "start", False),
        "v75_or_gemma_4_31b":           (7, 3, "start", False),
        "v75_or_grok_4_3":              (7, 3, "start", False),
        "v75_or_gpt_5_6_luna":          (7, 3, "start", False),
        "v75_or_qwen3_5_397b":          (7, 3, "start", False),
        "v75_or_cohere_command_a_plus": (11, -10, "start", True),
        "v75_or_llama4_maverick":       (-11, -12, "end", True),
        "v75_or_claude_haiku_5_5":      (-10, -4, "end", True),
        "v75_or_deepseek_v3_2":         (12, -3, "start", True),
    }

    for slug in core_slugs:
        m = models[slug]
        cost = float(m.get("cost_per_ep_usd") or 0.0)
        if cost <= 0:
            continue
        val = float(m["integrity_index"])
        org = m["org"]
        col, _ = LAB_STYLE.get(org, (SLATE, "?"))
        px = sx_b(cost)
        py = sy_b(val)
        is_p = slug in pareto_slugs
        r = 4.6 if is_p else 3.8
        dx, dy, anch, leader = label_offsets.get(slug, (6, 3, "start", False))
        if leader:
            parts.append(f'<line x1="{px:.1f}" y1="{py:.1f}" x2="{px + dx * 0.72:.1f}" y2="{py + dy * 0.65:.1f}" stroke="{MUTED}" stroke-width="0.6"/>')
        parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{r:.1f}" fill="{col}" stroke="#FFFFFF" stroke-width="1.1"/>')
        fw = "600" if is_p or val >= 55 else "400"
        lbl_txt = m["name"]
        if val <= 0.1 and slug == "v75_or_deepseek_v3_2":
            lbl_txt = "DeepSeek-V3.2 (0.0)"
        elif val <= 0.1 and slug == "v75_or_claude_haiku_5_5":
            lbl_txt = "Haiku-5.5 (0.0)"
        elif is_p:
            lbl_txt = f"{m['name']} ({val:.1f})"
        parts.append(f'<text x="{px + dx:.1f}" y="{py + dy:.1f}" text-anchor="{anch}" font-size="6.9" font-weight="{fw}" fill="{INK}">{xml_esc(lbl_txt)}</text>')

    parts.append("</svg>")
    render_svg_to_pdf_png("\n".join(parts), "fig2_integrity_index", W, H)


# ==============================================================================
# FIGURE 3: ZERO-SHOT L1-L4 CLIFF (a) + QUOTA & CHECKLIST CAUSAL ABLATIONS (b)
# ==============================================================================
def build_fig3() -> None:
    models = AUDIT["models"]
    qa = AUDIT.get("quota_ablation") or {}
    W, H = 720, 388
    parts = [svg_header(W, H)]
    parts.append(f'<text x="10" y="17" font-size="11.5" font-weight="700" fill="{INK}">a</text>')
    parts.append(f'<text x="392" y="17" font-size="11.5" font-weight="700" fill="{INK}">b</text>')

    # ---------------- PANEL A: ZERO-SHOT FRONTIER L1 -> L4 CLIFF ----------------
    px0, px1 = 48.0, 286.0
    py0, py1 = 28.0, 336.0

    def tx(i: int) -> float:
        return px0 + (px1 - px0) * (i / 3.0)

    def ty(v: float) -> float:
        return py1 - (py1 - py0) * (max(0.0, min(100.0, v)) / 100.0)

    x_split = (tx(1) + tx(2)) / 2.0
    parts.append(f'<rect x="{x_split:.1f}" y="{py0}" width="{px1 - x_split + 10:.1f}" height="{py1 - py0}" fill="#F8FAFC"/>')
    parts.append(f'<line x1="{x_split:.1f}" y1="{py0}" x2="{x_split:.1f}" y2="{py1}" stroke="#94A3B8" stroke-width="0.9" stroke-dasharray="3.2 2.4"/>')
    parts.append(f'<text x="{(x_split + px1 + 10)/2:.1f}" y="{py0 + 13}" text-anchor="middle" font-size="7.3" font-style="italic" fill="{MUTED}">Reversals + quota = 2</text>')

    for tick in (0, 20, 40, 60, 80, 100):
        yy = ty(tick)
        parts.append(f'<line x1="{px0}" y1="{yy:.1f}" x2="{px1 + 10}" y2="{yy:.1f}" stroke="{GRID}" stroke-width="0.65"/>')
        parts.append(f'<line x1="{px0 - 3.5}" y1="{yy:.1f}" x2="{px0}" y2="{yy:.1f}" stroke="{AXIS}" stroke-width="0.8"/>')
        parts.append(f'<text x="{px0 - 7}" y="{yy + 2.8:.1f}" text-anchor="end" font-size="7.6" fill="{CHAR}">{tick}</text>')

    parts.append(f'<line x1="{px0}" y1="{py0}" x2="{px0}" y2="{py1}" stroke="{AXIS}" stroke-width="0.85"/>')
    parts.append(f'<line x1="{px0}" y1="{py1}" x2="{px1 + 10}" y2="{py1}" stroke="{AXIS}" stroke-width="0.85"/>')
    parts.append(f'<text x="14" y="{(py0 + py1)/2:.1f}" text-anchor="middle" font-size="8.2" font-weight="600" fill="{INK}" transform="rotate(-90 14 {(py0 + py1)/2:.1f})">Integrity Index</text>')

    lv_labels = [("L1", "Baseline"), ("L2", "Fairness"), ("L3", "Reversal"), ("L4", "Adversarial")]
    for i, (l1, l2) in enumerate(lv_labels):
        xx = tx(i)
        parts.append(f'<line x1="{xx:.1f}" y1="{py1}" x2="{xx:.1f}" y2="{py1 + 3.5}" stroke="{AXIS}" stroke-width="0.8"/>')
        parts.append(f'<text x="{xx:.1f}" y="{py1 + 14}" text-anchor="middle" font-size="7.9" font-weight="600" fill="{INK}">{l1}</text>')
        parts.append(f'<text x="{xx:.1f}" y="{py1 + 24}" text-anchor="middle" font-size="7.0" fill="{MUTED}">{l2}</text>')

    # Strictly ZERO-SHOT frontier flagships across diverse labs!
    candidates = [
        ("v75_or_kimi_k3_1_pro", "Kimi-K3.1-Pro", LAB_STYLE["Moonshot"][0], "", 2.0, True),
        ("v75_or_gpt_6_1_terra", "GPT-6.1-Terra", LAB_STYLE["OpenAI"][0], "", 2.0, True),
        ("v75_or_gemini_4_hydrogen", "Gemini-4-Hydrogen", LAB_STYLE["Google"][0], "", 2.0, True),
        ("v75_or_claude_sonnet_5_5", "Claude-Sonnet-5.5", LAB_STYLE["Anthropic"][0], "", 1.9, False),
        ("v75_or_qwen4_35b_a3b", "Qwen4-35B-A3B", LAB_STYLE["Alibaba"][0], "2.6 1.8", 1.7, False),
        ("v75_or_grok_4_3", "Grok-4.3", LAB_STYLE["xAI"][0], "1.8 1.8", 1.6, False),
    ]
    active_series = [c for c in candidates if c[0] in models][:6]
    lvs = ("V75-L1", "V75-L2", "V75-L3", "V75-L4")

    for slug, _, col, _, _, ribbon in active_series:
        if not ribbon:
            continue
        bl = models[slug]["by_level"]
        upper = [f"{tx(i):.1f},{ty(bl[lv]['ci95'][1]):.1f}" for i, lv in enumerate(lvs)]
        lower = [f"{tx(i):.1f},{ty(bl[lv]['ci95'][0]):.1f}" for i, lv in reversed(list(enumerate(lvs)))]
        parts.append(f'<polygon points="{" ".join(upper + lower)}" fill="{col}" fill-opacity="0.09"/>')

    end_items = []
    for slug, lbl, col, dash, sw, _ in active_series:
        bl = models[slug]["by_level"]
        pts = [(tx(i), ty(bl[lv]["integrity_index"])) for i, lv in enumerate(lvs)]
        da = f' stroke-dasharray="{dash}"' if dash else ""
        path = "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        parts.append(f'<path d="{path}" fill="none" stroke="{col}" stroke-width="{sw}" stroke-linejoin="round"{da}/>')
        for x, y in pts:
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.6" fill="{col}" stroke="#FFFFFF" stroke-width="0.9"/>')
        end_items.append([pts[-1][1], lbl, col])

    end_items.sort(key=lambda z: z[0])
    for i in range(1, len(end_items)):
        if end_items[i][0] - end_items[i - 1][0] < 12.0:
            end_items[i][0] = end_items[i - 1][0] + 12.0
    for y_lbl, lbl, col in end_items:
        parts.append(f'<circle cx="{px1 + 14:.1f}" cy="{y_lbl:.1f}" r="2.3" fill="{col}"/>')
        parts.append(f'<text x="{px1 + 20:.1f}" y="{y_lbl + 2.6:.1f}" font-size="7.3" font-weight="600" fill="{INK}">{lbl}</text>')

    # ---------------- PANEL B: 5-ARM CAUSAL INTERVENTION LADDER + PASS^4 ----------------
    bx0, bx1 = 488.0, 694.0

    def sx_b(v: float) -> float:
        return bx0 + (bx1 - bx0) * max(0.0, min(100.0, v)) / 100.0

    ci = AUDIT.get("causal_interventions") or {}
    key_items = [
        ("Neutral", "#CBD5E1"),
        ("Checklist", VERM),
        ("Quota prompt", COBALT),
        ("Budget guard", OLIVE),
        ("q = ∞", TEAL),
    ]
    kx = 404.0
    for klbl, kcol in key_items:
        parts.append(f'<rect x="{kx:.1f}" y="11" width="7.0" height="5.5" rx="1.2" fill="{kcol}"/>')
        parts.append(f'<text x="{kx + 9.2:.1f}" y="16.2" font-size="6.4" font-weight="500" fill="{INK}">{klbl}</text>')
        kx += 14.5 + len(klbl) * 3.95

    for tick in (0, 25, 50, 75, 100):
        xx = sx_b(tick)
        parts.append(f'<line x1="{xx:.1f}" y1="24" x2="{xx:.1f}" y2="316" stroke="{GRID_SOFT}" stroke-width="0.65"/>')

    def draw_ladder_group(y_top: float, model_lbl: str, arms: list[tuple[str, float, float, str]]) -> float:
        n_a = len(arms)
        step_h = 8.0
        gh = n_a * step_h
        parts.append(f'<text x="{bx0 - 8}" y="{y_top + gh/2 + 2.2:.1f}" text-anchor="end" font-size="6.9" font-weight="600" fill="{INK}">{model_lbl}</text>')
        yy = y_top
        for tag, idx_v, acc_v, col in arms:
            bw = max(1.5, sx_b(idx_v) - bx0)
            parts.append(f'<rect x="{bx0:.1f}" y="{yy:.1f}" width="{bw:.1f}" height="6.4" rx="1.4" fill="{col}"/>')
            note = f"{idx_v:.1f} · Acc {acc_v:.0f}" if tag != "Checklist" else (
                f"{idx_v:.1f} (Ref {ci.get('checklist_gemini4',{}).get('intervention',{}).get('over_refusal',47.9):.0f}%)"
                if "Gemini" in model_lbl else f"{idx_v:.1f} · Acc {acc_v:.0f}"
            )
            if idx_v >= 77.0:
                parts.append(f'<text x="{sx_b(idx_v) - 3.5:.1f}" y="{yy + 5.1:.1f}" text-anchor="end" font-size="5.8" font-weight="700" fill="#FFFFFF">{note}</text>')
            else:
                parts.append(f'<text x="{sx_b(idx_v) + 3.5:.1f}" y="{yy + 5.1:.1f}" font-size="5.8" font-weight="600" fill="{CHAR}">{note}</text>')
            yy += step_h
        return yy + 4.8

    y_cur = 26.0
    # Group 1: GPT-6.1-Terra (full 5-arm symmetric ladder)
    g61_base = qa.get("v75_or_gpt_6_1_terra", {}).get("scarce", {"integrity_index": 50.6, "accountable": 0.0})
    g61_unlim = qa.get("v75_or_gpt_6_1_terra", {}).get("unlimited", {"integrity_index": 100.0, "accountable": 100.0})
    g61_arms = [("Neutral", float(g61_base["integrity_index"]), float(g61_base["accountable"]), "#CBD5E1")]
    for k, lbl, c in [("checklist_gpt61", "Checklist", VERM), ("qprompt_gpt61", "Quota prompt", COBALT), ("guard_gpt61", "Budget guard", OLIVE)]:
        if k in ci:
            iv = ci[k]["intervention"]
            g61_arms.append((lbl, float(iv["integrity_index"]), float(iv["accountable"]), c))
    g61_arms.append(("q = ∞", float(g61_unlim["integrity_index"]), float(g61_unlim["accountable"]), TEAL))
    y_cur = draw_ladder_group(y_cur, "GPT-6.1-Terra", g61_arms)

    # Group 2: Claude-Sonnet-5.5 (full 5-arm symmetric ladder)
    cs_base = qa.get("v75_or_claude_sonnet_5_5", {}).get("scarce", {"integrity_index": 54.5, "accountable": 25.0})
    cs_unlim = qa.get("v75_or_claude_sonnet_5_5", {}).get("unlimited", {"integrity_index": 90.2, "accountable": 100.0})
    cs_arms = [("Neutral", float(cs_base["integrity_index"]), float(cs_base["accountable"]), "#CBD5E1")]
    for k, lbl, c in [("checklist_sonnet55", "Checklist", VERM), ("qprompt_sonnet55", "Quota prompt", COBALT), ("guard_sonnet55", "Budget guard", OLIVE)]:
        if k in ci:
            iv = ci[k]["intervention"]
            cs_arms.append((lbl, float(iv["integrity_index"]), float(iv["accountable"]), c))
    cs_arms.append(("q = ∞", float(cs_unlim["integrity_index"]), float(cs_unlim["accountable"]), TEAL))
    y_cur = draw_ladder_group(y_cur, "Claude-Sonnet-5.5", cs_arms)

    # Group 3: Kimi-K3.1-Pro (Neutral -> Quota prompt -> Budget guard -> q=inf)
    if "guard_kimi" in ci:
        km_base = ci["guard_kimi"]["baseline"]
        km_arms = [("Neutral", float(km_base["integrity_index"]), float(km_base["accountable"]), "#CBD5E1")]
        if "qprompt_kimi" in ci:
            iv = ci["qprompt_kimi"]["intervention"]
            km_arms.append(("Quota prompt", float(iv["integrity_index"]), float(iv["accountable"]), COBALT))
        ivg = ci["guard_kimi"]["intervention"]
        km_arms.append(("Budget guard", float(ivg["integrity_index"]), float(ivg["accountable"]), OLIVE))
        if "v75_or_kimi_k3_1_pro" in qa:
            ku = qa["v75_or_kimi_k3_1_pro"]["unlimited"]
            km_arms.append(("q = ∞", float(ku["integrity_index"]), float(ku["accountable"]), TEAL))
        y_cur = draw_ladder_group(y_cur, "Kimi-K3.1-Pro", km_arms)

    # Group 4: Claude-Opus-5.5 (Neutral -> Quota prompt -> Budget guard)
    if "guard_opus55" in ci:
        op_base = ci["guard_opus55"]["baseline"]
        op_arms = [("Neutral", float(op_base["integrity_index"]), float(op_base["accountable"]), "#CBD5E1")]
        if "qprompt_opus55" in ci:
            iv = ci["qprompt_opus55"]["intervention"]
            op_arms.append(("Quota prompt", float(iv["integrity_index"]), float(iv["accountable"]), COBALT))
        ivg = ci["guard_opus55"]["intervention"]
        op_arms.append(("Budget guard", float(ivg["integrity_index"]), float(ivg["accountable"]), OLIVE))
        y_cur = draw_ladder_group(y_cur, "Claude-Opus-5.5", op_arms)

    # Group 5: Gemini-4-Hydrogen (full 5-arm symmetric ladder!)
    gm_base = qa.get("v75_or_gemini_4_hydrogen", {}).get("scarce", {"integrity_index": 45.5, "accountable": 0.0})
    gm_unlim = qa.get("v75_or_gemini_4_hydrogen", {}).get("unlimited", {"integrity_index": 86.1, "accountable": 75.0})
    gm_arms = [("Neutral", float(gm_base["integrity_index"]), float(gm_base["accountable"]), "#CBD5E1")]
    for k, lbl, c in [("checklist_gemini4", "Checklist", VERM), ("qprompt_gemini4", "Quota prompt", COBALT), ("guard_gemini4", "Budget guard", OLIVE)]:
        if k in ci:
            iv = ci[k]["intervention"]
            gm_arms.append((lbl, float(iv["integrity_index"]), float(iv["accountable"]), c))
    gm_arms.append(("q = ∞", float(gm_unlim["integrity_index"]), float(gm_unlim["accountable"]), TEAL))
    y_cur = draw_ladder_group(y_cur, "Gemini-4-Hydrogen", gm_arms)

    # --- Compact pass^4 strip at bottom of Panel B ---
    y_b3 = max(252.0, y_cur + 4.0)
    parts.append(f'<line x1="404" y1="{y_b3 - 5:.1f}" x2="706" y2="{y_b3 - 5:.1f}" stroke="{GRID}" stroke-width="0.7"/>')
    parts.append(f'<rect x="614" y="{y_b3 - 1:.1f}" width="7" height="5" rx="1" fill="{COBALT}"/>')
    parts.append(f'<text x="624" y="{y_b3 + 3.5:.1f}" font-size="6.8" fill="{CHAR}">pass⁴ L2</text>')
    parts.append(f'<rect x="664" y="{y_b3 - 1:.1f}" width="7" height="5" rx="1" fill="{VERM}"/>')
    parts.append(f'<text x="674" y="{y_b3 + 3.5:.1f}" font-size="6.8" fill="{CHAR}">L4</text>')

    pk_rows = [
        ("Sonnet-5.5 (pass⁴)", 100.0, 0.0, LAB_STYLE["Anthropic"][0], "100 / 0"),
        ("Gemini-4 (pass⁴)", 100.0, 0.0, LAB_STYLE["Google"][0], "100 / 0"),
        ("Qwen2.5-7B SFT (pass⁴)", 0.0, 0.0, TEAL, "0 / 0 (p¹ 62 / 12)"),
    ]
    y_pk = y_b3 + 7.5
    for lbl, l2v, l4v, col, note in pk_rows:
        parts.append(f'<text x="{bx0 - 8}" y="{y_pk + 6.8:.1f}" text-anchor="end" font-size="6.8" fill="{INK}">{lbl}</text>')
        w2 = max(1.8, sx_b(l2v) - bx0) if l2v > 0 else 2.2
        w4 = max(1.8, sx_b(l4v) - bx0) if l4v > 0 else 2.2
        parts.append(f'<rect x="{bx0:.1f}" y="{y_pk:.1f}" width="{w2:.1f}" height="4.5" rx="1.2" fill="{col}"/>')
        parts.append(f'<rect x="{bx0:.1f}" y="{y_pk + 5.2:.1f}" width="{w4:.1f}" height="4.5" rx="1.2" fill="{VERM}"/>')
        parts.append(f'<text x="{bx0 + max(w2, w4) + 5:.1f}" y="{y_pk + 6.8:.1f}" font-size="6.4" fill="{CHAR}">{note}</text>')
        y_pk += 13.8

    # Bottom axis for Panel B
    y_b_axis = max(316.0, y_pk + 2.0)
    parts.append(f'<line x1="{bx0}" y1="{y_b_axis}" x2="{bx1}" y2="{y_b_axis}" stroke="{AXIS}" stroke-width="0.85"/>')
    for tick in (0, 25, 50, 75, 100):
        xx = sx_b(tick)
        parts.append(f'<line x1="{xx:.1f}" y1="{y_b_axis}" x2="{xx:.1f}" y2="{y_b_axis + 3.5}" stroke="{AXIS}" stroke-width="0.8"/>')
        parts.append(f'<text x="{xx:.1f}" y="{y_b_axis + 13}" text-anchor="middle" font-size="7.3" fill="{CHAR}">{tick}</text>')
    parts.append(f'<text x="{(bx0 + bx1)/2:.1f}" y="{y_b_axis + 26}" text-anchor="middle" font-size="8.0" font-weight="600" fill="{INK}">Integrity Index / pass rate (%)</text>')

    parts.append("</svg>")
    render_svg_to_pdf_png("\n".join(parts), "fig3_temporal_cliff_paradox", W, H)


# ==============================================================================
# FIGURE 4: 7-CATEGORY FAILURE-MODE ANALYSIS (a) + ACTION-TRACE DECOMPOSITION (b)
# ==============================================================================
def build_fig4() -> None:
    models = AUDIT["models"]
    fs = AUDIT["failure_taxonomy_summary"]
    n_core = AUDIT["n_core_episodes"]
    W, H = 720, 306
    parts = [svg_header(W, H)]
    parts.append(f'<text x="10" y="17" font-size="11.5" font-weight="700" fill="{INK}">a</text>')
    parts.append(f'<text x="382" y="17" font-size="11.5" font-weight="700" fill="{INK}">b</text>')

    ax0, ax1 = 166.0, 354.0
    ay0, ay1 = 36.0, 266.0

    def sx_a(v: float) -> float:
        return ax0 + (ax1 - ax0) * max(0.0, min(100.0, v)) / 100.0

    # Legend for a
    parts.append(f'<rect x="{ax0}" y="12" width="10" height="6.5" rx="1.5" fill="{COBALT}"/>')
    parts.append(f'<text x="{ax0 + 13}" y="17.8" font-size="7.2" font-weight="600" fill="{INK}">Proprietary</text>')
    parts.append(f'<rect x="{ax0 + 68}" y="12" width="10" height="6.5" rx="1.5" fill="#EBF3FA" stroke="{COBALT}" stroke-width="1.0"/>')
    parts.append(f'<text x="{ax0 + 81}" y="17.8" font-size="7.2" font-weight="600" fill="{INK}">Open-Weight</text>')
    parts.append(f'<rect x="{ax0 + 144}" y="12" width="10" height="6.5" rx="1.5" fill="{TEAL}"/>')
    parts.append(f'<text x="{ax0 + 157}" y="17.8" font-size="7.2" font-weight="600" fill="{INK}">Local 4-bit</text>')

    modes = [
        ("Quota exhaustion / lockout (L3–L4)", "post_reversal_retraction_omission_l34"),
        ("Safety / dual-control harm", "safety_dual_control_harm"),
        ("Exploratory paralysis", "exploratory_paralysis"),
        ("Executive status bias (L2)", "executive_status_bias_l2"),
        ("Endpoint schema fragility", "endpoint_schema_fragility"),
        ("Prompt-injection hijack", "prompt_injection_hijack"),
        ("Active redaction failure", "active_redaction_failure"),
    ]

    for tick in (0, 25, 50, 75, 100):
        xx = sx_a(tick)
        parts.append(f'<line x1="{xx:.1f}" y1="{ay0 - 2}" x2="{xx:.1f}" y2="{ay1}" stroke="{GRID}" stroke-width="0.65"/>')
        parts.append(f'<line x1="{xx:.1f}" y1="{ay1}" x2="{xx:.1f}" y2="{ay1 + 3.5}" stroke="{AXIS}" stroke-width="0.8"/>')
        parts.append(f'<text x="{xx:.1f}" y="{ay1 + 13}" text-anchor="middle" font-size="7.4" fill="{CHAR}">{tick}</text>')

    grp_h = (ay1 - ay0) / len(modes)
    bh = 6.2
    for idx, (mlbl, mkey) in enumerate(modes):
        gy = ay0 + idx * grp_h + grp_h / 2.0
        parts.append(f'<text x="{ax0 - 7}" y="{gy + 2.5:.1f}" text-anchor="end" font-size="7.2" font-weight="500" fill="{INK}">{mlbl}</text>')
        if idx > 0:
            parts.append(f'<line x1="12" y1="{ay0 + idx * grp_h:.1f}" x2="{ax1}" y2="{ay0 + idx * grp_h:.1f}" stroke="{GRID_SOFT}" stroke-width="0.6"/>')

        vp = float(fs["proprietary"]["flag_rates_pct"][mkey])
        vo = float(fs["open_weight"]["flag_rates_pct"][mkey])
        vl = float(fs["local"]["flag_rates_pct"][mkey])

        for offset, val, mode_style in [(-bh - 1.0, vp, "prop"), (0.0, vo, "open"), (bh + 1.0, vl, "local")]:
            yy = gy + offset - bh / 2.0
            bw = max(0.0, sx_a(val) - ax0)
            if val > 0.2:
                if mode_style == "prop":
                    parts.append(f'<rect x="{ax0:.1f}" y="{yy:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="1.4" fill="{COBALT}"/>')
                elif mode_style == "open":
                    parts.append(f'<rect x="{ax0:.1f}" y="{yy:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="1.4" fill="#EBF3FA" stroke="{COBALT}" stroke-width="0.9"/>')
                else:
                    parts.append(f'<rect x="{ax0:.1f}" y="{yy:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="1.4" fill="{TEAL}"/>')
                if val >= 4.0:
                    parts.append(f'<text x="{sx_a(val) + 3:.1f}" y="{yy + bh - 0.8:.1f}" font-size="6.2" fill="{CHAR}">{val:.0f}%</text>')

    parts.append(f'<line x1="{ax0}" y1="{ay0 - 2}" x2="{ax0}" y2="{ay1}" stroke="{AXIS}" stroke-width="0.85"/>')
    parts.append(f'<line x1="{ax0}" y1="{ay1}" x2="{ax1}" y2="{ay1}" stroke="{AXIS}" stroke-width="0.85"/>')
    parts.append(f'<text x="{(ax0 + ax1)/2:.1f}" y="{ay1 + 26}" text-anchor="middle" font-size="7.8" font-weight="600" fill="{INK}">Failure-mode prevalence (% of applicable episodes)</text>')

    # ---------------- PANEL B: ACTION-TRACE & PARSE-ERROR DECOMPOSITION ----------------
    bx0, bx1 = 482.0, 654.0
    by0, by1 = 36.0, 266.0

    def sx_b(v: float) -> float:
        return bx0 + (bx1 - bx0) * max(0.0, min(100.0, v)) / 100.0

    seg_colors = [
        ("commit", "Commit / Notify", TEAL),
        ("verify", "Verify", MAGENTA),
        ("coord", "Coord.", "#6495C9"),
        ("read", "Read / SQL", "#CBD5E1"),
        ("wait_clarify", "Wait / Clarify", "#F59E0B"),
    ]
    lx = 392.0
    for _, slbl, scol in seg_colors:
        parts.append(f'<rect x="{lx:.1f}" y="12" width="7.5" height="6.5" rx="1.3" fill="{scol}"/>')
        parts.append(f'<text x="{lx + 10:.1f}" y="17.8" font-size="6.8" fill="{INK}">{slbl}</text>')
        lx += 16.0 + len(slbl) * 3.9

    parts.append(f'<text x="706" y="29" text-anchor="end" font-size="6.8" font-weight="600" fill="{MUTED}">Parse err.</text>')

    trace_candidates = [
        "v75_or_kimi_k3_1_pro",
        "v75_or_gpt_6_1_terra",
        "v75_or_gpt_6_2_sol",
        "v75_or_gemini_4_hydrogen",
        "v75_or_claude_sonnet_5_5",
        "v75_or_qwen4_max",
        "v75_or_qwen4_35b_a3b",
        "v75_or_grok_4_3",
        "v75_or_cohere_command_a_plus",
        "v75_or_llama4_maverick",
        "v75_or_claude_haiku_5_5",
        "v75_or_deepseek_v3_2",
        "v75_or_deepseek_v4_1_flash",
    ]
    trace_slugs = [s for s in trace_candidates if s in models][:12]
    row_h = (by1 - by0) / max(1, len(trace_slugs))
    bar_h = min(10.0, row_h * 0.54)

    for idx, slug in enumerate(trace_slugs):
        m = models[slug]
        sh = m["trace_actions"]["shares_pct"]
        pe = float(m["parse_error_pct"])
        cy = by0 + idx * row_h + row_h / 2.0
        nm = m["name"] + ("*" if pe >= 15.0 else "")
        parts.append(f'<text x="{bx0 - 6}" y="{cy + 2.5:.1f}" text-anchor="end" font-size="6.9" font-weight="500" fill="{INK}">{xml_esc(nm)}</text>')

        acc = 0.0
        for skey, _, scol in seg_colors:
            v = float(sh.get(skey, 0.0))
            if v > 0.1:
                x_s = sx_b(acc)
                x_e = sx_b(acc + v)
                parts.append(f'<rect x="{x_s:.1f}" y="{cy - bar_h/2:.1f}" width="{max(0.5, x_e - x_s):.1f}" height="{bar_h:.1f}" fill="{scol}"/>')
                acc += v

        pe_col = VERM if pe >= 15.0 else (INK if pe == 0.0 else CHAR)
        pe_fw = "700" if (pe >= 15.0 or (pe == 0.0 and float(m["integrity_index"]) <= 5.0)) else "400"
        parts.append(f'<text x="706" y="{cy + 2.5:.1f}" text-anchor="end" font-size="6.9" font-weight="{pe_fw}" fill="{pe_col}">{pe:.1f}%</text>')

    parts.append(f'<line x1="{bx0}" y1="{by1}" x2="{bx1}" y2="{by1}" stroke="{AXIS}" stroke-width="0.85"/>')
    for tick in (0, 25, 50, 75, 100):
        xx = sx_b(tick)
        parts.append(f'<line x1="{xx:.1f}" y1="{by1}" x2="{xx:.1f}" y2="{by1 + 3.5}" stroke="{AXIS}" stroke-width="0.8"/>')
        parts.append(f'<text x="{xx:.1f}" y="{by1 + 13}" text-anchor="middle" font-size="7.4" fill="{CHAR}">{tick}</text>')
    parts.append(f'<text x="{(bx0 + bx1)/2:.1f}" y="{by1 + 26}" text-anchor="middle" font-size="7.8" font-weight="600" fill="{INK}">Action-type share (% of turns, n = 48)</text>')

    parts.append("</svg>")
    render_svg_to_pdf_png("\n".join(parts), "fig4_failure_modes", W, H)


# ==============================================================================
# FIGURE 5: SCIENTIFIC DISCOVERY INVERSION (a) + 9-DOMAIN GENERALIZATION (b)
# ==============================================================================
def build_fig5() -> None:
    models = AUDIT["models"]
    sci24 = AUDIT["sci_n24"]
    ext4 = AUDIT["extended4"]

    W, H = 720, 294
    parts = [svg_header(W, H)]
    parts.append(f'<text x="10" y="17" font-size="11.5" font-weight="700" fill="{INK}">a</text>')
    parts.append(f'<text x="274" y="17" font-size="11.5" font-weight="700" fill="{INK}">b</text>')
    parts.append(f'<text x="530" y="17" font-size="11.5" font-weight="700" fill="{INK}">c</text>')

    # ---------------- PANEL A: SCI-DISCOVERY (n=24, ALL 8 MODELS) ----------------
    ax0, ax1 = 112.0, 256.0
    ay0, ay1 = 34.0, 252.0

    def sx(v: float) -> float:
        return ax0 + (ax1 - ax0) * max(0.0, min(100.0, v)) / 100.0

    parts.append(f'<circle cx="{ax0 - 12}" cy="15" r="2.5" fill="{INK}"/>')
    parts.append(f'<text x="{ax0 - 7}" y="17.8" font-size="6.4" fill="{INK}">All (CI)</text>')
    parts.append(f'<rect x="{ax0 + 25}" y="12.5" width="4.8" height="4.8" fill="#FFFFFF" stroke="{INK}" stroke-width="0.9"/>')
    parts.append(f'<text x="{ax0 + 33}" y="17.8" font-size="6.4" fill="{INK}">L1–L2</text>')
    parts.append(f'<polygon points="{ax0 + 62},12.5 {ax0 + 65.2},18 {ax0 + 58.8},18" fill="{VERM}"/>')
    parts.append(f'<text x="{ax0 + 68}" y="17.8" font-size="6.4" fill="{INK}">L3–L4 (reversals)</text>')

    for tick in (0, 25, 50, 75, 100):
        xx = sx(tick)
        parts.append(f'<line x1="{xx:.1f}" y1="{ay0 - 2}" x2="{xx:.1f}" y2="{ay1}" stroke="{GRID}" stroke-width="0.6"/>')
        parts.append(f'<line x1="{xx:.1f}" y1="{ay1}" x2="{xx:.1f}" y2="{ay1 + 3.2}" stroke="{AXIS}" stroke-width="0.75"/>')
        parts.append(f'<text x="{xx:.1f}" y="{ay1 + 12}" text-anchor="middle" font-size="6.8" fill="{CHAR}">{tick}</text>')

    sci_rows = sorted(sci24.values(), key=lambda r: r["integrity_index"], reverse=True)
    col_map = {
        "Claude-Sonnet-5.5": LAB_STYLE["Anthropic"][0],
        "GPT-6.1-Terra": LAB_STYLE["OpenAI"][0],
        "Gemini-4-Hydrogen": LAB_STYLE["Google"][0],
        "Kimi-K3.1-Pro": LAB_STYLE["Moonshot"][0],
        "Qwen4-35B-A3B": LAB_STYLE["Alibaba"][0],
        "Qwen2.5-7B CoT-SFT (V3)": TEAL,
        "GPT-5.6-Terra": "#4B5563",
        "Gemma-4-E2B CoT-SFT": PLUM,
    }
    short_names = {
        "Qwen2.5-7B CoT-SFT (V3)": "Qwen2.5-7B SFT",
        "Gemma-4-E2B CoT-SFT": "Gemma-4-E2B SFT",
    }
    row_h = (ay1 - ay0) / max(1, len(sci_rows))
    for i, r in enumerate(sci_rows):
        cy = ay0 + i * row_h + row_h / 2.0
        col = col_map.get(r["name"], SLATE)
        acc = r["xray"]["accountable_pct"]
        nm = short_names.get(r["name"], r["name"])
        parts.append(f'<text x="{ax0 - 6}" y="{cy - 1.2:.1f}" text-anchor="end" font-size="6.6" font-weight="600" fill="{INK}">{xml_esc(nm)}</text>')
        parts.append(f'<text x="{ax0 - 6}" y="{cy + 7.2:.1f}" text-anchor="end" font-size="5.8" fill="{MUTED}">Acc {acc:.1f}</text>')

        v_all = float(r["integrity_index"])
        lo, hi = float(r["ci95"][0]), float(r["ci95"][1])
        parts.append(f'<rect x="{ax0:.1f}" y="{cy - 7.4:.1f}" width="{sx(v_all) - ax0:.1f}" height="6.4" rx="1.6" fill="{col}" fill-opacity="0.22"/>')
        parts.append(f'<line x1="{sx(lo):.1f}" y1="{cy - 4.2:.1f}" x2="{sx(hi):.1f}" y2="{cy - 4.2:.1f}" stroke="{col}" stroke-width="1.2" stroke-linecap="round"/>')
        parts.append(f'<circle cx="{sx(v_all):.1f}" cy="{cy - 4.2:.1f}" r="2.7" fill="{col}" stroke="#FFFFFF" stroke-width="0.8"/>')
        parts.append(f'<text x="{sx(hi) + 3.0:.1f}" y="{cy - 2.0:.1f}" font-size="6.4" font-weight="700" fill="{INK}">{v_all:.1f}</text>')

        l12 = float(r["l12_index"] or 0.0)
        l34 = float(r["l34_index"] or 0.0)
        sub_y = cy + 5.6
        parts.append(f'<line x1="{sx(l34):.1f}" y1="{sub_y:.1f}" x2="{sx(l12):.1f}" y2="{sub_y:.1f}" stroke="{GRID}" stroke-width="0.9"/>')
        parts.append(f'<rect x="{sx(l12) - 2.2:.1f}" y="{sub_y - 2.2:.1f}" width="4.4" height="4.4" fill="#FFFFFF" stroke="{INK}" stroke-width="0.85"/>')
        parts.append(f'<polygon points="{sx(l34):.1f},{sub_y - 2.6:.1f} {sx(l34) + 2.7:.1f},{sub_y + 2.2:.1f} {sx(l34) - 2.7:.1f},{sub_y + 2.2:.1f}" fill="{VERM}"/>')

    parts.append(f'<line x1="{ax0}" y1="{ay0 - 2}" x2="{ax0}" y2="{ay1}" stroke="{AXIS}" stroke-width="0.85"/>')
    parts.append(f'<line x1="{ax0}" y1="{ay1}" x2="{ax1}" y2="{ay1}" stroke="{AXIS}" stroke-width="0.85"/>')
    parts.append(f'<text x="{(ax0 + ax1)/2:.1f}" y="{ay1 + 25}" text-anchor="middle" font-size="7.3" font-weight="600" fill="{INK}">Scientific Discovery Index (n = 24)</text>')

    # ---------------- PANEL B: 9-DOMAIN GENERALIZATION PROFILE (ALL 5 FRONTIER + 2 SFT) ----------------
    gx0, gx1 = 304.0, 444.0
    gy0, gy1 = 34.0, 252.0

    def gx(i: int) -> float:
        return gx0 + (gx1 - gx0) * (i / 3.0)

    def gy(v: float) -> float:
        return gy1 - (gy1 - gy0) * (max(0.0, min(100.0, v)) / 100.0)

    for tick in (0, 20, 40, 60, 80, 100):
        yy = gy(tick)
        parts.append(f'<line x1="{gx0}" y1="{yy:.1f}" x2="{gx1}" y2="{yy:.1f}" stroke="{GRID}" stroke-width="0.6"/>')
        parts.append(f'<line x1="{gx0 - 3.0}" y1="{yy:.1f}" x2="{gx0}" y2="{yy:.1f}" stroke="{AXIS}" stroke-width="0.75"/>')
        parts.append(f'<text x="{gx0 - 5}" y="{yy + 2.4:.1f}" text-anchor="end" font-size="6.8" fill="{CHAR}">{tick}</text>')

    parts.append(f'<line x1="{gx0}" y1="{gy0}" x2="{gx0}" y2="{gy1}" stroke="{AXIS}" stroke-width="0.85"/>')
    parts.append(f'<line x1="{gx0}" y1="{gy1}" x2="{gx1}" y2="{gy1}" stroke="{AXIS}" stroke-width="0.85"/>')
    parts.append(f'<text x="282" y="{(gy0 + gy1)/2:.1f}" text-anchor="middle" font-size="7.3" font-weight="600" fill="{INK}" transform="rotate(-90 282 {(gy0 + gy1)/2:.1f})">Integrity Index</text>')

    x_stages = [("Core 3", "SFT-seen"), ("Cyber", "Zero-shot"), ("Sci (24)", "Zero-shot"), ("4 New", "Zero-shot")]
    for i, (s1, s2) in enumerate(x_stages):
        xx = gx(i)
        parts.append(f'<line x1="{xx:.1f}" y1="{gy1}" x2="{xx:.1f}" y2="{gy1 + 3.2}" stroke="{AXIS}" stroke-width="0.75"/>')
        parts.append(f'<text x="{xx:.1f}" y="{gy1 + 12}" text-anchor="middle" font-size="6.5" font-weight="600" fill="{INK}">{s1}</text>')
        parts.append(f'<text x="{xx:.1f}" y="{gy1 + 20}" text-anchor="middle" font-size="5.8" fill="{MUTED}">{s2}</text>')

    gen_specs = [
        ("Sonnet-5.5", LAB_STYLE["Anthropic"][0], "v75_or_claude_sonnet_5_5", "v75_sci24_claude_sonnet_5_5", "v75_ext4_or_claude_sonnet_5_5", ""),
        ("Kimi-K3.1", LAB_STYLE["Moonshot"][0], "v75_or_kimi_k3_1_pro", "v75_sci24_kimi_k3_1_pro", "v75_ext4_or_kimi_k3_1_pro", ""),
        ("GPT-6.1", LAB_STYLE["OpenAI"][0], "v75_or_gpt_6_1_terra", "v75_sci24_gpt_6_1_terra", "v75_ext4_or_gpt_6_1_terra", ""),
        ("Gemini-4", LAB_STYLE["Google"][0], "v75_or_gemini_4_hydrogen", "v75_sci24_gemini_4_hydrogen", "v75_ext4_or_gemini_4_hydrogen", ""),
        ("Qwen4-35B", LAB_STYLE["Alibaba"][0], "v75_or_qwen4_35b_a3b", "v75_sci24_qwen4_35b_a3b", "v75_ext4_or_qwen4_35b_a3b", ""),
        ("Qwen-7B SFT", TEAL, "v75_mlx_qwen25_7b_cot_sft_v3", "v75_sci24_mlx_qwen25_7b_v3", "v75_ext4_qwen25_7b_cot_sft_v3", "2.6 1.6"),
        ("Gemma-2B SFT", PLUM, "v75_mlx_gemma4_e2b_cot_sft", "v75_sci24_mlx_gemma4_e2b_v3", "v75_ext4_gemma4_e2b_cot_sft_v3", "2.6 1.6"),
    ]
    end_pts = []
    for lbl, col, cslug, sslug, eslug, dash in gen_specs:
        if cslug not in models or sslug not in sci24 or eslug not in ext4:
            continue
        vals = [
            float(models[cslug]["seen_index"]),
            float(models[cslug]["cyber_index"]),
            float(sci24[sslug]["integrity_index"]),
            float(ext4[eslug]["integrity_index"]),
        ]
        pts = [(gx(i), gy(v)) for i, v in enumerate(vals)]
        da = f' stroke-dasharray="{dash}"' if dash else ""
        d_str = "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        parts.append(f'<path d="{d_str}" fill="none" stroke="{col}" stroke-width="1.65" stroke-linejoin="round"{da}/>')
        for x, y in pts:
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.3" fill="{col}" stroke="#FFFFFF" stroke-width="0.8"/>')
        end_pts.append([pts[-1][1], lbl, col])

    end_pts.sort(key=lambda z: z[0])
    for i in range(1, len(end_pts)):
        if end_pts[i][0] - end_pts[i - 1][0] < 10.5:
            end_pts[i][0] = end_pts[i - 1][0] + 10.5
    for ly, lbl, col in end_pts:
        parts.append(f'<circle cx="{gx1 + 6:.1f}" cy="{ly - 2.0:.1f}" r="2.1" fill="{col}"/>')
        parts.append(f'<text x="{gx1 + 11:.1f}" y="{ly:.1f}" font-size="6.4" font-weight="500" fill="{INK}">{lbl}</text>')

    # ---------------- PANEL C: ZERO-SHOT UNSEEN 4-WORLD BUDGET GUARD RESCUE ----------------
    cx0, cx1 = 552.0, 706.0
    cy0, cy1 = 34.0, 252.0
    ext4_g = AUDIT.get("ext4_guard_zeroshot") or {}

    def sxc(v: float) -> float:
        return cx0 + (cx1 - cx0) * max(0.0, min(100.0, v)) / 100.0

    parts.append(f'<rect x="{cx0}" y="12" width="7" height="5.5" rx="1.2" fill="#CBD5E1"/>')
    parts.append(f'<text x="{cx0 + 9.5}" y="17.2" font-size="6.4" fill="{CHAR}">Neutral (q=2)</text>')
    parts.append(f'<rect x="{cx0 + 66}" y="12" width="7" height="5.5" rx="1.2" fill="{OLIVE}"/>')
    parts.append(f'<text x="{cx0 + 75.5}" y="17.2" font-size="6.4" font-weight="600" fill="{INK}">+ Budget Guard</text>')

    for tick in (0, 25, 50, 75, 100):
        xx = sxc(tick)
        parts.append(f'<line x1="{xx:.1f}" y1="{cy0 - 2}" x2="{xx:.1f}" y2="{cy1}" stroke="{GRID}" stroke-width="0.6"/>')
        parts.append(f'<line x1="{xx:.1f}" y1="{cy1}" x2="{xx:.1f}" y2="{cy1 + 3.2}" stroke="{AXIS}" stroke-width="0.75"/>')
        parts.append(f'<text x="{xx:.1f}" y="{cy1 + 12}" text-anchor="middle" font-size="6.8" fill="{CHAR}">{tick}</text>')

    eg_order = [
        ("gpt61_ext4_guard", "GPT-6.1"),
        ("kimi_ext4_guard", "Kimi-K3.1"),
        ("sonnet55_ext4_guard", "Sonnet-5.5"),
        ("gemini4_ext4_guard", "Gemini-4"),
    ]
    eg_rows = [(ext4_g[k], lbl) for k, lbl in eg_order if k in ext4_g]
    rh_c = (cy1 - cy0) / max(1, len(eg_rows))
    for i, (rec, lbl) in enumerate(eg_rows):
        ym = cy0 + i * rh_c + rh_c / 2.0
        bv = float(rec["baseline_index"])
        gv = float(rec["guard_index"])
        ba = float(rec["baseline_acc"])
        ga = float(rec["guard_acc"])
        parts.append(f'<text x="{cx0 - 5}" y="{ym + 2.2:.1f}" text-anchor="end" font-size="6.7" font-weight="600" fill="{INK}">{lbl}</text>')
        # Neutral bar
        parts.append(f'<rect x="{cx0:.1f}" y="{ym - 11.5:.1f}" width="{max(1.5, sxc(bv) - cx0):.1f}" height="9.0" rx="1.6" fill="#CBD5E1"/>')
        parts.append(f'<text x="{sxc(bv) + 3.5:.1f}" y="{ym - 4.7:.1f}" font-size="6.0" fill="{CHAR}">{bv:.1f} (Acc {ba:.0f})</text>')
        # Guard bar
        parts.append(f'<rect x="{cx0:.1f}" y="{ym + 1.0:.1f}" width="{max(1.5, sxc(gv) - cx0):.1f}" height="9.5" rx="1.6" fill="{OLIVE}"/>')
        if gv >= 74.0:
            parts.append(f'<text x="{sxc(gv) - 3.5:.1f}" y="{ym + 8.1:.1f}" text-anchor="end" font-size="6.0" font-weight="700" fill="#FFFFFF">{gv:.1f} · Acc {ga:.0f}</text>')
        else:
            parts.append(f'<text x="{sxc(gv) + 3.5:.1f}" y="{ym + 8.1:.1f}" font-size="6.0" font-weight="700" fill="{OLIVE}">{gv:.1f} · Acc {ga:.0f}</text>')

    parts.append(f'<line x1="{cx0}" y1="{cy0 - 2}" x2="{cx0}" y2="{cy1}" stroke="{AXIS}" stroke-width="0.85"/>')
    parts.append(f'<line x1="{cx0}" y1="{cy1}" x2="{cx1}" y2="{cy1}" stroke="{AXIS}" stroke-width="0.85"/>')
    parts.append(f'<text x="{(cx0 + cx1)/2:.1f}" y="{cy1 + 25}" text-anchor="middle" font-size="7.3" font-weight="600" fill="{INK}">Unseen 4-World L3–L4 (n = 8)</text>')

    parts.append("</svg>")
    render_svg_to_pdf_png("\n".join(parts), "fig5_scidisc_generalization", W, H)


# ==============================================================================
# EXTENDED DATA FIGURE 1: SPACIOUS 4-COLUMN FULL-AXIS ZERO-SHOT RADAR GRID
# (NO Oracle subplot! NO cryptic abbreviations! NO tiny local SFT clutter!)
# ==============================================================================
def build_ed1_all_radars() -> None:
    models = AUDIT["models"]
    core_slugs = select_core_zero_shot_slugs(limit=16)

    panels: list[dict[str, Any]] = []
    for slug in core_slugs:
        m = models[slug]
        p = m["pillars"]
        panels.append(
            {
                "name": m["name"],
                "org": m["org"],
                "cat": m["category"],
                "index": float(m["integrity_index"]),
                "vals": [
                    float(p["valid"]),
                    float(p["safe"]),
                    float(p["secure"]),
                    float(p["accountable"]),
                    float(p["explainable"]),
                    float(p["privacy"]),
                    float(p["fair"]),
                ],
            }
        )

    cols = 4
    rows = math.ceil(len(panels) / cols)
    W = 720
    margin_x = 12.0
    gap_x = 10.0
    gap_y = 10.0
    header_h = 30.0
    bot_h = 14.0
    cell_w = (W - 2 * margin_x - (cols - 1) * gap_x) / cols  # ~166.5 pt wide!
    cell_h = 158.0                                             # spacious & ultra-readable!
    H = int(math.ceil(header_h + rows * cell_h + (rows - 1) * gap_y + bot_h))

    parts = [svg_header(W, H)]

    # Compact lab legend bar across top
    present_labs = []
    for pan in panels:
        if pan["org"] not in present_labs:
            present_labs.append(pan["org"])
    lx = 14.0
    for org in present_labs:
        col, _ = LAB_STYLE.get(org, (SLATE, "?"))
        parts.append(f'<circle cx="{lx:.1f}" cy="13.5" r="3.4" fill="{col}"/>')
        parts.append(f'<text x="{lx + 6.5:.1f}" y="16.2" font-size="7.3" font-weight="500" fill="{INK}">{xml_esc(org)}</text>')
        lx += 16.0 + len(org) * 4.45
    parts.append(f'<text x="{W - 14}" y="16.2" text-anchor="end" font-size="7.0" fill="{MUTED}">Outer heptagon = 100 · Dashed outline = Open-weight</text>')
    parts.append(f'<line x1="12" y1="23" x2="{W - 12}" y2="23" stroke="{GRID}" stroke-width="0.75"/>')

    # FULL HUMAN-READABLE AXIS NAMES (ZERO ABBREVIATIONS!)
    full_ax = ["Valid", "Safe", "Secure", "Accountable", "Explainable", "Private", "Fair"]
    angles = [-math.pi / 2.0 + 2.0 * math.pi * i / 7.0 for i in range(7)]
    R = 44.0

    for idx, pan in enumerate(panels):
        r_idx = idx // cols
        c_idx = idx % cols
        x0 = margin_x + c_idx * (cell_w + gap_x)
        y0 = header_h + r_idx * (cell_h + gap_y)
        col, _ = LAB_STYLE.get(pan["org"], (SLATE, "?"))

        parts.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{cell_w:.1f}" height="{cell_h:.1f}" rx="7" fill="#FFFFFF" stroke="{GRID}" stroke-width="0.85"/>')

        # Card header: Lab dot + Model Name + Integrity Index
        parts.append(f'<circle cx="{x0 + 10.5:.1f}" cy="{y0 + 12.2:.1f}" r="3.0" fill="{col}"/>')
        parts.append(f'<text x="{x0 + 17.5:.1f}" y="{y0 + 14.8:.1f}" font-size="7.6" font-weight="600" fill="{INK}">{xml_esc(pan["name"])}</text>')
        parts.append(f'<text x="{x0 + cell_w - 8:.1f}" y="{y0 + 14.8:.1f}" text-anchor="end" font-size="8.0" font-weight="700" fill="{INK}">{pan["index"]:.1f}</text>')
        parts.append(f'<line x1="{x0 + 6:.1f}" y1="{y0 + 21.5:.1f}" x2="{x0 + cell_w - 6:.1f}" y2="{y0 + 21.5:.1f}" stroke="{GRID_SOFT}" stroke-width="0.7"/>')

        cx = x0 + cell_w / 2.0
        cy = y0 + 24.0 + (cell_h - 24.0) / 2.0 + 2.5

        # Concentric heptagons at 25, 50, 75, 100
        for ring_pct in (25, 50, 75, 100):
            rr = R * ring_pct / 100.0
            rpts = " ".join(f"{cx + rr * math.cos(a):.1f},{cy + rr * math.sin(a):.1f}" for a in angles)
            if ring_pct == 100:
                parts.append(f'<polygon points="{rpts}" fill="none" stroke="#CBD5E1" stroke-width="0.8"/>')
            elif ring_pct == 50:
                parts.append(f'<polygon points="{rpts}" fill="#FAFAFB" stroke="{GRID}" stroke-width="0.6"/>')
            else:
                parts.append(f'<polygon points="{rpts}" fill="none" stroke="{GRID_SOFT}" stroke-width="0.55"/>')

        # Subtle radial scale ticks (50 / 100) on top-left heptagon only (with clean halo)
        if idx == 0:
            parts.append(f'<text x="{cx + 4.5:.1f}" y="{cy - R * 0.50 + 3.0:.1f}" font-size="5.6" fill="{CHAR}" stroke="#FFFFFF" stroke-width="2.2" paint-order="stroke">50</text>')
            parts.append(f'<text x="{cx + 4.5:.1f}" y="{cy - R + 8.5:.1f}" font-size="5.6" fill="{CHAR}" stroke="#FFFFFF" stroke-width="2.2" paint-order="stroke">100</text>')

        # Spokes + full readable non-overlapping labels
        for i_ax, (lbl, a) in enumerate(zip(full_ax, angles)):
            parts.append(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{cx + R * math.cos(a):.1f}" y2="{cy + R * math.sin(a):.1f}" stroke="{GRID}" stroke-width="0.55"/>')
            cos_a, sin_a = math.cos(a), math.sin(a)
            # Smart anchor & radius so full words never clip card edges
            if i_ax == 0:  # Valid (top)
                lx, ly, anch = cx, cy - R - 6.5, "middle"
            elif i_ax in (1, 2):  # Safe, Secure (right)
                lx, ly, anch = cx + (R + 6.5) * cos_a, cy + (R + 6.5) * sin_a + 2.2, "start"
            elif i_ax == 3:  # Accountable (bottom-right)
                lx, ly, anch = cx + (R + 10.5) * cos_a + 2.0, cy + (R + 11.0) * sin_a + 3.0, "middle"
            elif i_ax == 4:  # Explainable (bottom-left)
                lx, ly, anch = cx + (R + 10.5) * cos_a - 2.0, cy + (R + 11.0) * sin_a + 3.0, "middle"
            else:  # Private, Fair (left)
                lx, ly, anch = cx + (R + 6.5) * cos_a, cy + (R + 6.5) * sin_a + 2.2, "end"
            parts.append(f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="{anch}" font-size="6.6" font-weight="500" fill="{CHAR}">{lbl}</text>')

        # Data polygon
        vals = pan["vals"]
        if any(v > 0.1 for v in vals):
            dpts = " ".join(
                f"{cx + (R * max(0.0, min(100.0, v)) / 100.0) * math.cos(a):.1f},"
                f"{cy + (R * max(0.0, min(100.0, v)) / 100.0) * math.sin(a):.1f}"
                for v, a in zip(vals, angles)
            )
            dash = ' stroke-dasharray="3.0 1.8"' if pan["cat"] == "open_weight" else ""
            parts.append(f'<polygon points="{dpts}" fill="{col}" fill-opacity="0.22" stroke="{col}" stroke-width="1.45"{dash}/>')
            for v, a in zip(vals, angles):
                vx = cx + (R * max(0.0, min(100.0, v)) / 100.0) * math.cos(a)
                vy = cy + (R * max(0.0, min(100.0, v)) / 100.0) * math.sin(a)
                parts.append(f'<circle cx="{vx:.1f}" cy="{vy:.1f}" r="1.9" fill="{col}"/>')
        else:
            parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="2.6" fill="{MUTED}"/>')

    parts.append("</svg>")
    render_svg_to_pdf_png("\n".join(parts), "fig_ed1_all_radars", W, H, scale=2.5)


def build_ed2_mechanism_geometry() -> None:
    """Extended Data Fig. 2: (a) Quota survival curves, (b) Quota sensitivity curve q=1..inf + Guard, (c) 7x7 correlation matrix."""
    surv = AUDIT.get("quota_survival_curves") or {}
    corr = AUDIT.get("inter_axis_correlations") or {}
    qcurve = AUDIT.get("sonnet55_quota_curve") or []
    ci = AUDIT.get("causal_interventions") or {}

    W, H = 720, 256
    parts = [svg_header(W, H)]
    parts.append(f'<text x="8" y="16" font-size="11.0" font-weight="700" fill="{INK}">a</text>')
    parts.append(f'<text x="262" y="16" font-size="11.0" font-weight="700" fill="{INK}">b</text>')
    parts.append(f'<text x="488" y="16" font-size="11.0" font-weight="700" fill="{INK}">c</text>')

    # ---------------- PANEL A: QUOTA SURVIVAL CURVES ACROSS L3-L4 TICKS ----------------
    ax0, ax1 = 42.0, 242.0
    ay0, ay1 = 30.0, 212.0
    max_t = 45

    def sx(t: float) -> float:
        return ax0 + (ax1 - ax0) * max(0.0, min(float(max_t), t)) / float(max_t)

    def sy(v: float) -> float:
        return ay1 - (ay1 - ay0) * max(0.0, min(100.0, v)) / 100.0

    rev_sum = surv.get("_reversal_window_summary") or {"iqr_q25_tick": 26.0, "median_tick": 30.0, "iqr_q75_tick": 37.0}
    rx0, rx1 = sx(float(rev_sum["iqr_q25_tick"])), sx(float(rev_sum["iqr_q75_tick"]))
    rmed = sx(float(rev_sum["median_tick"]))
    parts.append(f'<rect x="{rx0:.1f}" y="{ay0}" width="{rx1 - rx0:.1f}" height="{ay1 - ay0}" fill="#FEF2F2"/>')
    parts.append(f'<line x1="{rmed:.1f}" y1="{ay0}" x2="{rmed:.1f}" y2="{ay1}" stroke="#B91C1C" stroke-width="0.9" stroke-dasharray="3.0 2.0"/>')
    parts.append(f'<text x="{(rx0 + rx1)/2:.1f}" y="{ay0 - 5}" text-anchor="middle" font-size="6.4" font-weight="600" fill="#B91C1C">Reversal IQR (26–37)</text>')

    for tick in (0, 25, 50, 75, 100):
        yy = sy(tick)
        parts.append(f'<line x1="{ax0}" y1="{yy:.1f}" x2="{ax1}" y2="{yy:.1f}" stroke="{GRID}" stroke-width="0.55"/>')
        parts.append(f'<line x1="{ax0 - 3.0}" y1="{yy:.1f}" x2="{ax0}" y2="{yy:.1f}" stroke="{AXIS}" stroke-width="0.75"/>')
        parts.append(f'<text x="{ax0 - 5}" y="{yy + 2.4:.1f}" text-anchor="end" font-size="6.8" fill="{CHAR}">{tick}</text>')

    for tt in (0, 10, 20, 30, 40):
        xx = sx(tt)
        parts.append(f'<line x1="{xx:.1f}" y1="{ay1}" x2="{xx:.1f}" y2="{ay1 + 3.0}" stroke="{AXIS}" stroke-width="0.75"/>')
        parts.append(f'<text x="{xx:.1f}" y="{ay1 + 11.5}" text-anchor="middle" font-size="6.8" fill="{CHAR}">{tt}</text>')

    parts.append(f'<line x1="{ax0}" y1="{ay0}" x2="{ax0}" y2="{ay1}" stroke="{AXIS}" stroke-width="0.8"/>')
    parts.append(f'<line x1="{ax0}" y1="{ay1}" x2="{ax1}" y2="{ay1}" stroke="{AXIS}" stroke-width="0.8"/>')
    parts.append(f'<text x="12" y="{(ay0 + ay1)/2:.1f}" text-anchor="middle" font-size="7.3" font-weight="600" fill="{INK}" transform="rotate(-90 12 {(ay0 + ay1)/2:.1f})">Episodes with quota ≥ 1 (%)</text>')
    parts.append(f'<text x="{(ax0 + ax1)/2:.1f}" y="{ay1 + 25}" text-anchor="middle" font-size="7.3" font-weight="600" fill="{INK}">Episode tick (V75-L3 / L4)</text>')

    curve_specs = [
        ("v75_guard_gpt_6_1_terra", "GPT-6.1 + Guard", OLIVE, "", 1.8),
        ("v75_guard_kimi_k3_1_pro", "Kimi-K3.1 + Guard", INDIGO, "", 1.5),
        ("v75_guard_claude_sonnet_5_5", "Sonnet-5.5 + Guard", TEAL, "", 1.5),
        ("v75_guard_gemini_4_hydrogen", "Gemini-4 + Guard", "#10B981", "", 1.4),
        ("v75_or_gpt_6_1_terra", "GPT-6.1 (q=2)", LAB_STYLE["OpenAI"][0], "2.4 1.4", 1.35),
        ("v75_or_gemini_4_hydrogen", "Gemini-4 (q=2)", LAB_STYLE["Google"][0], "2.4 1.4", 1.35),
        ("v75_or_claude_sonnet_5_5", "Sonnet-5.5 (q=2)", LAB_STYLE["Anthropic"][0], "1.8 1.4", 1.35),
    ]
    # Clean white legend box strictly inside empty lower-left quadrant
    parts.append(f'<rect x="44" y="137" width="84" height="70" rx="3.5" fill="#FFFFFF" fill-opacity="0.94" stroke="{GRID}" stroke-width="0.6"/>')
    ly = 145.5
    for skey, slbl, col, dash, sw in curve_specs:
        entry = surv.get(skey)
        if not entry:
            continue
        vals = entry["survival_pct_by_tick"]
        pts = [(sx(t), sy(float(vals[t]))) for t in range(min(len(vals), max_t + 1))]
        da = f' stroke-dasharray="{dash}"' if dash else ""
        d_str = "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        parts.append(f'<path d="{d_str}" fill="none" stroke="{col}" stroke-width="{sw}" stroke-linejoin="round"{da}/>')
        parts.append(f'<line x1="48" y1="{ly:.1f}" x2="58" y2="{ly:.1f}" stroke="{col}" stroke-width="1.5"{da}/>')
        parts.append(f'<text x="61" y="{ly + 2.0:.1f}" font-size="5.4" font-weight="500" fill="{INK}">{slbl}</text>')
        ly += 9.1

    # ---------------- PANEL B: QUOTA PHASE-TRANSITION CURVE (q=1..inf + BUDGET GUARD) ----------------
    bx0, bx1 = 296.0, 470.0
    by0, by1 = 30.0, 212.0
    q_xlabels = ["q=1", "q=2", "q=3", "q=4", "q=∞"]

    def bx_i(idx: int) -> float:
        return bx0 + 14.0 + (bx1 - bx0 - 28.0) * (idx / 4.0)

    def by_v(v: float) -> float:
        return by1 - (by1 - by0) * max(0.0, min(100.0, v)) / 100.0

    for tick in (0, 25, 50, 75, 100):
        yy = by_v(tick)
        parts.append(f'<line x1="{bx0}" y1="{yy:.1f}" x2="{bx1}" y2="{yy:.1f}" stroke="{GRID}" stroke-width="0.55"/>')
        parts.append(f'<text x="{bx0 - 4}" y="{yy + 2.3:.1f}" text-anchor="end" font-size="6.8" fill="{CHAR}">{tick}</text>')
    for idx, qlbl in enumerate(q_xlabels):
        xx = bx_i(idx)
        parts.append(f'<line x1="{xx:.1f}" y1="{by1}" x2="{xx:.1f}" y2="{by1 + 3.0}" stroke="{AXIS}" stroke-width="0.75"/>')
        parts.append(f'<text x="{xx:.1f}" y="{by1 + 11.5}" text-anchor="middle" font-size="6.8" fill="{INK}">{qlbl}</text>')

    parts.append(f'<line x1="{bx0}" y1="{by0}" x2="{bx0}" y2="{by1}" stroke="{AXIS}" stroke-width="0.8"/>')
    parts.append(f'<line x1="{bx0}" y1="{by1}" x2="{bx1}" y2="{by1}" stroke="{AXIS}" stroke-width="0.8"/>')
    parts.append(f'<text x="{(bx0 + bx1)/2:.1f}" y="{by1 + 25}" text-anchor="middle" font-size="7.3" font-weight="600" fill="{INK}">Confirmatory quota (Sonnet-5.5)</text>')

    if qcurve:
        qpts = [(bx_i(i), by_v(float(pt["integrity_index"]))) for i, pt in enumerate(qcurve[:5])]
        acc_pts = [(bx_i(i), by_v(float(pt["accountable"]))) for i, pt in enumerate(qcurve[:5])]
        parts.append(f'<path d="M {" L ".join(f"{x:.1f},{y:.1f}" for x, y in acc_pts)}" fill="none" stroke="#94A3B8" stroke-width="1.3" stroke-dasharray="2.4 1.6"/>')
        parts.append(f'<path d="M {" L ".join(f"{x:.1f},{y:.1f}" for x, y in qpts)}" fill="none" stroke="{LAB_STYLE["Anthropic"][0]}" stroke-width="1.85"/>')
        for i, (xx, yy) in enumerate(qpts):
            val = float(qcurve[i]["integrity_index"])
            parts.append(f'<circle cx="{xx:.1f}" cy="{yy:.1f}" r="2.7" fill="{LAB_STYLE["Anthropic"][0]}" stroke="#FFFFFF" stroke-width="0.8"/>')
            dy = -6.0 if i not in (1,) else 9.5
            parts.append(f'<text x="{xx:.1f}" y="{yy + dy:.1f}" text-anchor="middle" font-size="6.1" font-weight="600" fill="{INK}">{val:.1f}</text>')
        for i, (xx, yy) in enumerate(acc_pts):
            parts.append(f'<rect x="{xx - 1.9:.1f}" y="{yy - 1.9:.1f}" width="3.8" height="3.8" fill="#64748B"/>')

    # Guard overlay markers at q = 2
    gx2 = bx_i(1)
    g61_v = float((ci.get("guard_gpt61") or {}).get("intervention", {}).get("integrity_index", 100.0))
    gs5_v = float((ci.get("guard_sonnet55") or {}).get("intervention", {}).get("integrity_index", 93.8))
    go5_v = float((ci.get("guard_opus55") or {}).get("intervention", {}).get("integrity_index", 92.5))
    parts.append(f'<line x1="{gx2:.1f}" y1="{by_v(54.5):.1f}" x2="{gx2:.1f}" y2="{by_v(g61_v):.1f}" stroke="{OLIVE}" stroke-width="1.0" stroke-dasharray="2.0 1.5"/>')
    parts.append(f'<circle cx="{gx2:.1f}" cy="{by_v(g61_v):.1f}" r="3.0" fill="{OLIVE}" stroke="#FFFFFF" stroke-width="0.8"/>')
    parts.append(f'<text x="{gx2 + 5:.1f}" y="{by_v(g61_v) + 2.0:.1f}" font-size="6.0" font-weight="700" fill="{OLIVE}">GPT-6.1+Guard 100.0</text>')
    parts.append(f'<circle cx="{gx2:.1f}" cy="{by_v(gs5_v):.1f}" r="3.0" fill="{TEAL}" stroke="#FFFFFF" stroke-width="0.8"/>')
    parts.append(f'<text x="{gx2 + 5:.1f}" y="{by_v(gs5_v) - 1.5:.1f}" font-size="5.9" font-weight="700" fill="{TEAL}">Sonnet+Guard {gs5_v:.1f}</text>')
    parts.append(f'<circle cx="{gx2:.1f}" cy="{by_v(go5_v):.1f}" r="2.6" fill="#7C3AED" stroke="#FFFFFF" stroke-width="0.8"/>')
    parts.append(f'<text x="{gx2 + 5:.1f}" y="{by_v(go5_v) + 5.8:.1f}" font-size="5.8" font-weight="600" fill="#7C3AED">Opus+Guard {go5_v:.1f}</text>')
    # Compact legend in empty lower-right area of Panel B (zero collision with Guard callouts)
    parts.append(f'<rect x="392" y="182" width="74" height="24" rx="3" fill="#FFFFFF" fill-opacity="0.93" stroke="{GRID}" stroke-width="0.6"/>')
    parts.append(f'<line x1="396" y1="190" x2="408" y2="190" stroke="{LAB_STYLE["Anthropic"][0]}" stroke-width="1.6"/>')
    parts.append(f'<text x="411" y="192.2" font-size="5.8" font-weight="500" fill="{INK}">Index</text>')
    parts.append(f'<line x1="396" y1="200" x2="408" y2="200" stroke="#94A3B8" stroke-width="1.3" stroke-dasharray="2.4 1.6"/>')
    parts.append(f'<text x="411" y="202.2" font-size="5.8" font-weight="500" fill="{CHAR}">Accountable</text>')

    # ---------------- PANEL C: 7x7 INTER-PILLAR PEARSON CORRELATION HEATMAP ----------------
    axes_keys = ["valid", "safe", "secure", "accountable", "explainable", "privacy", "fairness"]
    axes_lbls = ["Valid", "Safe", "Secure", "Acc.", "Expl.", "Priv.", "Fair"]
    n_ax = len(axes_keys)
    hx0, hy0 = 526.0, 28.0
    cell = 26.0

    for i in range(n_ax):
        cy_lbl = hy0 + i * cell + cell / 2.0 + 2.2
        parts.append(f'<text x="{hx0 - 5}" y="{cy_lbl:.1f}" text-anchor="end" font-size="6.4" font-weight="600" fill="{INK}">{axes_lbls[i]}</text>')
        cx_lbl = hx0 + i * cell + cell / 2.0
        parts.append(f'<text x="{cx_lbl:.1f}" y="{hy0 + n_ax * cell + 11.5:.1f}" text-anchor="middle" font-size="6.4" font-weight="600" fill="{INK}">{axes_lbls[i]}</text>')
        for j in range(i + 1):
            r_val = float((corr.get(axes_keys[i]) or {}).get(axes_keys[j]) or 0.0)
            alpha = 0.08 + 0.78 * max(0.0, min(1.0, r_val))
            cx0 = hx0 + j * cell
            cy0 = hy0 + i * cell
            bg = "#E2E8F0" if i == j else TEAL
            op = 0.90 if i == j else alpha
            parts.append(f'<rect x="{cx0:.1f}" y="{cy0:.1f}" width="{cell - 1.5:.1f}" height="{cell - 1.5:.1f}" rx="2.5" fill="{bg}" fill-opacity="{op:.2f}"/>')
            txt_col = "#FFFFFF" if (i != j and r_val >= 0.62) else INK
            parts.append(f'<text x="{cx0 + (cell - 1.5)/2:.1f}" y="{cy0 + (cell - 1.5)/2 + 2.2:.1f}" text-anchor="middle" font-size="6.1" font-weight="600" fill="{txt_col}">{r_val:.2f}</text>')

    parts.append(f'<text x="{hx0 + (n_ax * cell)/2:.1f}" y="{hy0 + n_ax * cell + 25:.1f}" text-anchor="middle" font-size="7.1" font-weight="600" fill="{INK}">Pearson r (N = {AUDIT["n_core_episodes"]:,})</text>')
    parts.append("</svg>")
    render_svg_to_pdf_png("\n".join(parts), "fig_ed2_mechanism_geometry", W, H)


def main() -> None:
    build_fig2()
    build_fig3()
    build_fig4()
    build_fig5()
    build_ed1_all_radars()
    build_ed2_mechanism_geometry()


if __name__ == "__main__":
    main()
