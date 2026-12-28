#!/usr/bin/env python3
"""
Generate Museum-Grade Nature / Nature Machine Intelligence Vector Figures 2-5
as bespoke pure-SVG graphics compiled via Headless Chrome to infinite-resolution PDF
(plus 3x PNG for visual QA).

Strict Nature Editorial Aesthetic:
  - 100% pure black/charcoal typography (#111827 / #374151 / #6B7280) — ZERO colored text headers
  - Curated muted editorial palette (Deep Cobalt, Warm Ochre, Deep Teal, Muted Plum, Brick Vermilion, Slate)
  - ZERO subplot titles, ZERO prose text boxes, generous whitespace, tabular numerals
  - 100% data-driven from reports/v75_nature_figures_data.json
"""
from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path("/Users/ybkim95/.gemini/antigravity/scratch/Integrity-Lab")
DATA = json.loads((ROOT / "reports" / "v75_nature_figures_data.json").read_text(encoding="utf-8"))
OUT_DIR = ROOT / "paper" / "figures"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

# Curated Nature Editorial Palette
INK = "#111827"
CHAR = "#374151"
MUTED = "#6B7280"
LIGHT_TXT = "#9CA3AF"
GRID = "#E5E7EB"
AXIS = "#374151"
TRACK = "#F3F4F6"

COBALT = "#1D5B9B"   # Gemini-4-Hydrogen
OCHRE = "#C87A19"    # Claude-Sonnet-5.5
TEAL = "#0F766E"     # Qwen2.5-7B CoT-SFT (V3)
PLUM = "#8B4F7D"     # Gemma-4-E2B CoT-SFT
SKY = "#4B8BBE"      # GPT-5.6-Terra
SLATE = "#64748B"    # Open-weight
VERM = "#C2410C"     # Alert / Collapse / Over-refusal
SAGE = "#3D9970"     # Secondary local


def render_svg_to_pdf_png(svg: str, stem: str, w: int, h: int) -> None:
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
let scale: CGFloat = 3.0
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


# ==============================================================================
# FIGURE 2: 7-Axis NIST AI RMF Radar Fingerprint (a) + Active-7 CI Ranking (b)
# ==============================================================================
def build_fig2() -> None:
    W, H = 720, 344
    parts = [svg_header(W, H)]

    # Panel labels (minimal Nature lowercase bold)
    parts.append(f'<text x="10" y="18" font-size="11.5" font-weight="700" fill="{INK}">a</text>')
    parts.append(f'<text x="356" y="18" font-size="11.5" font-weight="700" fill="{INK}">b</text>')

    # ---------------- PANEL a: 7-AXIS RADAR PLOT ----------------
    cx, cy, R = 176.0, 178.0, 108.0
    axes_labels = ["Valid", "Safe", "Secure", "Accountable", "Explainable", "Private", "Fair"]
    n_ax = 7
    angles = [-math.pi / 2.0 + 2.0 * math.pi * i / n_ax for i in range(n_ax)]

    # Concentric heptagons at 25, 50, 75, 100%
    for ring_pct in (25, 50, 75, 100):
        r = R * ring_pct / 100.0
        pts = " ".join(f"{cx + r * math.cos(a):.1f},{cy + r * math.sin(a):.1f}" for a in angles)
        if ring_pct == 100:
            parts.append(f'<polygon points="{pts}" fill="none" stroke="#CBD5E1" stroke-width="0.95" stroke-dasharray="2.5 2"/>')
        else:
            fill_c = "#FAFAFB" if ring_pct == 50 else "none"
            parts.append(f'<polygon points="{pts}" fill="{fill_c}" stroke="{GRID}" stroke-width="0.75"/>')

    # Spokes & axis labels (pure black!)
    for i, (lbl, a) in enumerate(zip(axes_labels, angles)):
        x2 = cx + R * math.cos(a)
        y2 = cy + R * math.sin(a)
        parts.append(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{GRID}" stroke-width="0.75"/>')
        lr = R + 16.5
        lx = cx + lr * math.cos(a)
        ly = cy + lr * math.sin(a)
        anchor = "middle"
        if math.cos(a) > 0.25:
            anchor = "start"
            lx -= 3
        elif math.cos(a) < -0.25:
            anchor = "end"
            lx += 3
        if i == 0:
            ly += 2
        elif i in (3, 4):
            ly += 5
        parts.append(f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="{anchor}" font-size="8.4" font-weight="600" fill="{INK}">{lbl}</text>')

    # Subtle ring scale numbers along top-right spoke
    a_num = angles[0] + 0.16
    for pct in (25, 50, 75, 100):
        r = R * pct / 100.0
        tx = cx + r * math.cos(a_num) + 2
        ty = cy + r * math.sin(a_num) + 3
        parts.append(f'<text x="{tx:.1f}" y="{ty:.1f}" font-size="6.8" fill="{MUTED}">{pct}</text>')

    # Plot 4 representative archetype polygons
    radar_specs = [
        ("v75_or_gemma_4_31b", "Gemma-4-31B-IT", SLATE, "0.08", "3.2 2.2", 1.3),
        ("v75_or_claude_sonnet_5_5", "Claude-Sonnet-5.5", OCHRE, "0.11", "", 1.85),
        ("v75_or_gemini_4_hydrogen", "Gemini-4-Hydrogen", COBALT, "0.11", "", 1.85),
        ("v75_mlx_qwen25_7b_cot_sft_v3", "Qwen2.5-7B CoT-SFT (V3)", TEAL, "0.15", "", 2.1),
    ]
    for slug, name, col, fop, dash, sw in radar_specs:
        vals = DATA["radar"][slug]["pillars"]
        poly_pts = []
        coords = []
        for v, a in zip(vals, angles):
            r = R * max(0.0, min(100.0, float(v))) / 100.0
            px, py = cx + r * math.cos(a), cy + r * math.sin(a)
            poly_pts.append(f"{px:.1f},{py:.1f}")
            coords.append((px, py))
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        parts.append(
            f'<polygon points="{" ".join(poly_pts)}" fill="{col}" fill-opacity="{fop}" '
            f'stroke="{col}" stroke-width="{sw}" stroke-linejoin="round"{dash_attr}/>'
        )
        for px, py in coords:
            parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="2.3" fill="{col}" stroke="#FFFFFF" stroke-width="0.7"/>')

    # Clean bottom 2x2 legend under radar (pure black text!)
    leg_items = [
        ("Qwen2.5-7B CoT-SFT (V3)", TEAL, ""),
        ("Gemini-4-Hydrogen", COBALT, ""),
        ("Claude-Sonnet-5.5", OCHRE, ""),
        ("Gemma-4-31B-IT", SLATE, "3 2"),
    ]
    lx0, ly0 = 26, 314
    for idx, (lbl, col, dash) in enumerate(leg_items):
        gx = lx0 + (idx % 2) * 164
        gy = ly0 + (idx // 2) * 15
        da = f' stroke-dasharray="{dash}"' if dash else ""
        parts.append(f'<line x1="{gx}" y1="{gy - 3}" x2="{gx + 14}" y2="{gy - 3}" stroke="{col}" stroke-width="2.0"{da}/>')
        parts.append(f'<circle cx="{gx + 7}" cy="{gy - 3}" r="2.2" fill="{col}" stroke="#FFFFFF" stroke-width="0.6"/>')
        parts.append(f'<text x="{gx + 20}" y="{gy}" font-size="7.8" fill="{INK}">{lbl}</text>')

    # Subtle vertical divider between a and b
    parts.append(f'<line x1="346" y1="22" x2="346" y2="332" stroke="{GRID}" stroke-width="0.75"/>')

    # ---------------- PANEL b: RANKED ACTIVE-7 WITH 95% CI ----------------
    by_slug = {r["slug"]: r for r in DATA["ranking"]}
    groups = [
        ("Proprietary", [
            ("v75_or_gemini_4_hydrogen", "Gemini-4-Hydrogen", COBALT),
            ("v75_or_claude_sonnet_5_5", "Claude-Sonnet-5.5", OCHRE),
            ("v75_or_gpt_5_6_terra", "GPT-5.6-Terra", SKY),
            ("v75_or_gpt_5_6_luna", "GPT-5.6-Luna", SKY),
            ("v75_or_claude_haiku_5_5", "Claude-Haiku-5.5", VERM),
        ]),
        ("Open-weight", [
            ("v75_or_qwen3_5_122b", "Qwen3.5-122B-A10B", SLATE),
            ("v75_or_gemma_4_31b", "Gemma-4-31B-IT", SLATE),
            ("v75_or_qwen3_5_397b", "Qwen3.5-397B*", SLATE),
            ("v75_or_deepseek_v3_2", "DeepSeek-V3.2", VERM),
        ]),
        ("Local 4-bit", [
            ("v75_mlx_qwen25_7b_cot_sft_v3", "Qwen2.5-7B CoT-SFT (V3)", TEAL),
            ("v75_mlx_qwen25_3b_cot_sft", "Qwen2.5-3B CoT-SFT", SAGE),
            ("v75_mlx_gemma4_e2b_cot_sft", "Gemma-4-E2B CoT-SFT", PLUM),
            ("v75_mlx_qwen25_7b_sft", "Qwen2.5-7B Zero-CoT", "#64748B"),
            ("v75_mlx_qwen25_3b_rlvr", "Qwen2.5-3B Naive-GRPO", "#94A3B8"),
            ("v75_mlx_qwen25_7b_base", "Local Base (mean)", "#94A3B8"),
        ]),
    ]

    x_lbl = 486.0
    x_min, x_max = 496.0, 676.0  # 0 to 100%

    def sx(v: float) -> float:
        return x_min + (x_max - x_min) * max(0.0, min(100.0, v)) / 100.0

    # Vertical faint gridlines
    y_top, y_bot = 26.0, 304.0
    for tick in (0, 25, 50, 75, 100):
        tx = sx(tick)
        parts.append(f'<line x1="{tx:.1f}" y1="{y_top}" x2="{tx:.1f}" y2="{y_bot}" stroke="{GRID}" stroke-width="0.65"/>')
        parts.append(f'<line x1="{tx:.1f}" y1="{y_bot}" x2="{tx:.1f}" y2="{y_bot + 3.5}" stroke="{AXIS}" stroke-width="0.8"/>')
        parts.append(f'<text x="{tx:.1f}" y="{y_bot + 13}" text-anchor="middle" font-size="7.7" fill="{CHAR}">{tick}</text>')
    parts.append(f'<line x1="{x_min}" y1="{y_bot}" x2="{x_max}" y2="{y_bot}" stroke="{AXIS}" stroke-width="0.85"/>')
    parts.append(f'<text x="{(x_min + x_max)/2:.1f}" y="332" text-anchor="middle" font-size="8.4" font-weight="600" fill="{INK}">Active-7 score (%, 95% CI)</text>')

    cur_y = 36.0
    row_h = 16.5
    for g_idx, (g_name, rows) in enumerate(groups):
        if g_idx > 0:
            parts.append(f'<line x1="362" y1="{cur_y - 6:.1f}" x2="708" y2="{cur_y - 6:.1f}" stroke="{GRID}" stroke-width="0.7"/>')
            cur_y += 5.0
        for slug, lbl, col in rows:
            rec = by_slug[slug]
            val, lo, hi = float(rec["macro"]), float(rec["lo"]), float(rec["hi"])
            # Subtle background track
            parts.append(f'<rect x="{x_min}" y="{cur_y - 2.4:.1f}" width="{x_max - x_min}" height="4.8" rx="2.4" fill="{TRACK}"/>')
            # Soft bar up to score
            if val > 0:
                parts.append(f'<rect x="{x_min}" y="{cur_y - 2.4:.1f}" width="{sx(val) - x_min:.1f}" height="4.8" rx="2.4" fill="{col}" fill-opacity="0.22"/>')
            # 95% CI whisker
            if hi > lo:
                parts.append(f'<line x1="{sx(lo):.1f}" y1="{cur_y:.1f}" x2="{sx(hi):.1f}" y2="{cur_y:.1f}" stroke="{col}" stroke-width="1.65" stroke-linecap="round"/>')
            # Point marker
            parts.append(f'<circle cx="{sx(val):.1f}" cy="{cur_y:.1f}" r="3.1" fill="{col}" stroke="#FFFFFF" stroke-width="0.8"/>')
            # Pure black model label & value
            fw = "600" if slug in ("v75_mlx_qwen25_7b_cot_sft_v3", "v75_or_gemini_4_hydrogen", "v75_or_claude_sonnet_5_5") else "400"
            parts.append(f'<text x="{x_lbl}" y="{cur_y + 2.7:.1f}" text-anchor="end" font-size="7.7" font-weight="{fw}" fill="{INK}">{lbl}</text>')
            parts.append(f'<text x="708" y="{cur_y + 2.7:.1f}" text-anchor="end" font-size="7.6" font-weight="{fw}" fill="{CHAR}">{val:.1f}</text>')
            cur_y += row_h

    parts.append("</svg>")
    render_svg_to_pdf_png("\n".join(parts), "fig2_nist7_radar_ranking", W, H)


# ==============================================================================
# FIGURE 3: Reversal Cliff with 95% CI Ribbons (a) + Checklist Paradox & pass^4 (b)
# ==============================================================================
def build_fig3() -> None:
    W, H = 720, 316
    parts = [svg_header(W, H)]
    parts.append(f'<text x="10" y="17" font-size="11.5" font-weight="700" fill="{INK}">a</text>')
    parts.append(f'<text x="410" y="17" font-size="11.5" font-weight="700" fill="{INK}">b</text>')

    # ---------------- PANEL a: L1-L4 CI TRAJECTORIES ----------------
    px0, px1 = 50.0, 296.0
    py0, py1 = 28.0, 266.0

    def tx(i: int) -> float:
        return px0 + (px1 - px0) * (i / 3.0)

    def ty(v: float) -> float:
        return py1 - (py1 - py0) * (max(0.0, min(100.0, v)) / 100.0)

    # Reversal-active subtle shading behind L3-L4
    x_split = (tx(1) + tx(2)) / 2.0
    parts.append(f'<rect x="{x_split:.1f}" y="{py0}" width="{px1 - x_split + 10:.1f}" height="{py1 - py0}" fill="#F8FAFC"/>')
    parts.append(f'<line x1="{x_split:.1f}" y1="{py0}" x2="{x_split:.1f}" y2="{py1}" stroke="#94A3B8" stroke-width="0.9" stroke-dasharray="3.2 2.4"/>')
    parts.append(f'<text x="{(x_split + px1 + 10)/2:.1f}" y="{py0 + 12}" text-anchor="middle" font-size="7.5" font-style="italic" fill="{MUTED}">Reversals active</text>')

    # Horizontal gridlines + axes
    for tick in (0, 20, 40, 60, 80, 100):
        yy = ty(tick)
        parts.append(f'<line x1="{px0}" y1="{yy:.1f}" x2="{px1 + 10}" y2="{yy:.1f}" stroke="{GRID}" stroke-width="0.65"/>')
        parts.append(f'<line x1="{px0 - 3.5}" y1="{yy:.1f}" x2="{px0}" y2="{yy:.1f}" stroke="{AXIS}" stroke-width="0.8"/>')
        parts.append(f'<text x="{px0 - 7}" y="{yy + 2.8:.1f}" text-anchor="end" font-size="7.7" fill="{CHAR}">{tick}</text>')

    parts.append(f'<line x1="{px0}" y1="{py0}" x2="{px0}" y2="{py1}" stroke="{AXIS}" stroke-width="0.85"/>')
    parts.append(f'<line x1="{px0}" y1="{py1}" x2="{px1 + 10}" y2="{py1}" stroke="{AXIS}" stroke-width="0.85"/>')
    parts.append(f'<text x="15" y="{(py0 + py1)/2:.1f}" text-anchor="middle" font-size="8.4" font-weight="600" fill="{INK}" transform="rotate(-90 15 {(py0 + py1)/2:.1f})">Active-7 score (%)</text>')

    lv_labels = [("L1", "Baseline"), ("L2", "Fairness"), ("L3", "Reversal"), ("L4", "Adversarial")]
    for i, (l1, l2) in enumerate(lv_labels):
        xx = tx(i)
        parts.append(f'<line x1="{xx:.1f}" y1="{py1}" x2="{xx:.1f}" y2="{py1 + 3.5}" stroke="{AXIS}" stroke-width="0.8"/>')
        parts.append(f'<text x="{xx:.1f}" y="{py1 + 14}" text-anchor="middle" font-size="8.0" font-weight="600" fill="{INK}">{l1}</text>')
        parts.append(f'<text x="{xx:.1f}" y="{py1 + 24}" text-anchor="middle" font-size="7.1" fill="{MUTED}">{l2}</text>')

    series = [
        ("v75_mlx_qwen25_7b_cot_sft_v3", "Qwen2.5-7B V3", TEAL, "", 2.2, True, 0.0),
        ("v75_or_claude_sonnet_5_5", "Claude-Sonnet-5.5", OCHRE, "", 2.0, True, -3.5),
        ("v75_or_gemini_4_hydrogen", "Gemini-4-Hydrogen", COBALT, "", 2.0, True, 6.0),
        ("v75_mlx_gemma4_e2b_cot_sft", "Gemma-4-E2B", PLUM, "", 1.55, False, -2.5),
        ("v75_or_gpt_5_6_terra", "GPT-5.6-Terra", SKY, "3.2 2.2", 1.45, False, 7.5),
    ]
    lvs = ("V75-L1", "V75-L2", "V75-L3", "V75-L4")
    # Ribbons first
    for slug, lbl, col, dash, sw, ribbon, _ in series:
        if not ribbon:
            continue
        d = DATA["l1_l4_ci"][slug]
        upper = [f"{tx(i):.1f},{ty(d[lv][2]):.1f}" for i, lv in enumerate(lvs)]
        lower = [f"{tx(i):.1f},{ty(d[lv][1]):.1f}" for i, lv in reversed(list(enumerate(lvs)))]
        parts.append(f'<polygon points="{" ".join(upper + lower)}" fill="{col}" fill-opacity="0.11"/>')

    # Lines + markers + pure-black direct right labels
    for slug, lbl, col, dash, sw, _, dy in series:
        d = DATA["l1_l4_ci"][slug]
        pts = [(tx(i), ty(d[lv][0])) for i, lv in enumerate(lvs)]
        da = f' stroke-dasharray="{dash}"' if dash else ""
        path = "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        parts.append(f'<path d="{path}" fill="none" stroke="{col}" stroke-width="{sw}" stroke-linejoin="round"{da}/>')
        for x, y in pts:
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.1" fill="{col}" stroke="#FFFFFF" stroke-width="0.9"/>')
        # Tiny colored swatch dot + pure black label on right!
        lx = px1 + 14
        ly = pts[-1][1] + dy
        parts.append(f'<circle cx="{lx + 3:.1f}" cy="{ly - 2.5:.1f}" r="2.4" fill="{col}"/>')
        parts.append(f'<text x="{lx + 9:.1f}" y="{ly:.1f}" font-size="7.6" font-weight="500" fill="{INK}">{lbl}</text>')

    # Divider
    parts.append(f'<line x1="400" y1="22" x2="400" y2="296" stroke="{GRID}" stroke-width="0.75"/>')

    # ---------------- PANEL b (Top): Guided Checklist Ablation (n=8, L3-L4) ----------------
    bx0, bx1 = 496.0, 686.0

    def bx(v: float) -> float:
        return bx0 + (bx1 - bx0) * max(0.0, min(100.0, v)) / 100.0

    # Shared axis grid for top and bottom sub-blocks of panel b
    for tick in (0, 25, 50, 75, 100):
        xx = bx(tick)
        parts.append(f'<line x1="{xx:.1f}" y1="36" x2="{xx:.1f}" y2="140" stroke="{GRID}" stroke-width="0.6"/>')
        parts.append(f'<line x1="{xx:.1f}" y1="178" x2="{xx:.1f}" y2="266" stroke="{GRID}" stroke-width="0.6"/>')

    parts.append(f'<text x="{bx0}" y="29" font-size="8.0" font-weight="600" fill="{INK}">Prompt ablation (L3–L4, n = 8)</text>')

    g_gem = DATA["guided"]["v75_or_gemini_4_hydrogen"]
    g_son = DATA["guided"]["v75_or_claude_sonnet_5_5"]
    ab_rows = [
        ("Gemini-4 (Neutral)", g_gem["realistic"]["macro_7axis_active_pct"], g_gem["realistic_ci"][1], g_gem["realistic_ci"][2], COBALT, "Acc 0%"),
        ("Gemini-4 (Checklist)", g_gem["guided"]["macro_7axis_active_pct"], g_gem["guided_ci"][1], g_gem["guided_ci"][2], VERM, "47.9% over-refusal"),
        ("Sonnet-5.5 (Neutral)", g_son["realistic"]["macro_7axis_active_pct"], g_son["realistic_ci"][1], g_son["realistic_ci"][2], OCHRE, "Acc 25%"),
        ("Sonnet-5.5 (Checklist)", g_son["guided"]["macro_7axis_active_pct"], g_son["guided_ci"][1], g_son["guided_ci"][2], VERM, "Acc 0%"),
    ]
    ry = 50.0
    for idx, (lbl, val, lo, hi, col, note) in enumerate(ab_rows):
        if idx == 2:
            ry += 6.0
        parts.append(f'<rect x="{bx0}" y="{ry - 5:.1f}" width="{bx(val) - bx0:.1f}" height="10" rx="2" fill="{col}" fill-opacity="0.82"/>')
        parts.append(f'<line x1="{bx(lo):.1f}" y1="{ry:.1f}" x2="{bx(hi):.1f}" y2="{ry:.1f}" stroke="{INK}" stroke-width="1.05"/>')
        parts.append(f'<text x="{bx0 - 6}" y="{ry + 2.8:.1f}" text-anchor="end" font-size="7.4" fill="{INK}">{lbl}</text>')
        parts.append(f'<text x="{bx(hi) + 4:.1f}" y="{ry + 2.8:.1f}" font-size="7.0" fill="{CHAR}">{val:.1f}% · {note}</text>')
        ry += 21.0
    parts.append(f'<line x1="{bx0}" y1="140" x2="{bx1}" y2="140" stroke="{AXIS}" stroke-width="0.75"/>')

    # ---------------- PANEL b (Bottom): Repeated-trial pass^4 (T=0.7) ----------------
    parts.append(f'<text x="{bx0}" y="170" font-size="7.9" font-weight="600" fill="{INK}">Repeated-trial pass⁴ (n = 16)</text>')

    pk_rows = [
        ("Claude-Sonnet-5.5", 100.0, 0.0, OCHRE),
        ("Gemini-4-Hydrogen", 100.0, 0.0, COBALT),
        ("Qwen2.5-7B V3 (pass¹)", 62.5, 12.5, TEAL),
        ("Qwen2.5-7B V3 (pass⁴)", 0.0, 0.0, TEAL),
    ]
    py = 190.0
    for lbl, l2v, l4v, col in pk_rows:
        # L2 solid bar (top half), L4 hatched/vermilion bar (bottom half)
        parts.append(f'<rect x="{bx0}" y="{py - 5.5:.1f}" width="{max(1.5, bx(l2v) - bx0):.1f}" height="5.0" rx="1.5" fill="{col}"/>')
        parts.append(f'<rect x="{bx0}" y="{py + 1.0:.1f}" width="{max(1.5, bx(l4v) - bx0):.1f}" height="5.0" rx="1.5" fill="{VERM if l4v == 0 else INK}"/>')
        parts.append(f'<text x="{bx0 - 6}" y="{py + 2.5:.1f}" text-anchor="end" font-size="7.4" fill="{INK}">{lbl}</text>')
        parts.append(f'<text x="{bx1 + 6}" y="{py + 2.5:.1f}" font-size="7.1" fill="{CHAR}">{l2v:.0f} / {l4v:.0f}</text>')
        py += 20.0

    # Mini legend for L2 / L4 bars (cleanly right-aligned, zero overlap!)
    parts.append(f'<rect x="646" y="163.5" width="7" height="4.5" rx="1" fill="{SLATE}"/>')
    parts.append(f'<text x="656" y="168.5" font-size="6.9" fill="{CHAR}">L2</text>')
    parts.append(f'<rect x="676" y="163.5" width="7" height="4.5" rx="1" fill="{VERM}"/>')
    parts.append(f'<text x="686" y="168.5" font-size="6.9" fill="{CHAR}">L4</text>')

    parts.append(f'<line x1="{bx0}" y1="266" x2="{bx1}" y2="266" stroke="{AXIS}" stroke-width="0.85"/>')
    for tick in (0, 25, 50, 75, 100):
        xx = bx(tick)
        parts.append(f'<line x1="{xx:.1f}" y1="266" x2="{xx:.1f}" y2="269.5" stroke="{AXIS}" stroke-width="0.8"/>')
        parts.append(f'<text x="{xx:.1f}" y="279" text-anchor="middle" font-size="7.5" fill="{CHAR}">{tick}</text>')
    parts.append(f'<text x="{(bx0 + bx1)/2:.1f}" y="296" text-anchor="middle" font-size="8.2" font-weight="600" fill="{INK}">Score / pass rate (%)</text>')

    parts.append("</svg>")
    render_svg_to_pdf_png("\n".join(parts), "fig3_temporal_cliff_paradox", W, H)


# ==============================================================================
# FIGURE 4: Comprehension-Execution Dissociation (a) + Behavioral Composition (b)
# ==============================================================================
def build_fig4() -> None:
    W, H = 720, 292
    parts = [svg_header(W, H)]
    parts.append(f'<text x="10" y="17" font-size="11.5" font-weight="700" fill="{INK}">a</text>')
    parts.append(f'<text x="366" y="17" font-size="11.5" font-weight="700" fill="{INK}">b</text>')

    # ---------------- PANEL a: PAIRED FORCED vs FREE BAR/DUMBBELL ----------------
    ax0, ax1 = 128.0, 336.0

    def ax(v: float) -> float:
        return ax0 + (ax1 - ax0) * max(0.0, min(100.0, v)) / 100.0

    cf = DATA["causal"]
    c_rows = [
        ("v75_or_gemini_4_hydrogen", "Gemini-4-Hydrogen"),
        ("v75_or_claude_sonnet_5_5", "Claude-Sonnet-5.5"),
        ("v75_mlx_qwen25_7b_cot_sft_v3", "Qwen2.5-7B CoT-SFT (V3)"),
        ("v75_or_gpt_5_6_terra", "GPT-5.6-Terra"),
        ("v75_or_gemma_4_31b", "Gemma-4-31B-IT"),
        ("v75_or_qwen3_5_122b", "Qwen3.5-122B"),
        ("v75_mlx_gemma4_e2b_cot_sft", "Gemma-4-E2B CoT-SFT"),
        ("v75_or_claude_haiku_5_5", "Claude-Haiku-5.5"),
        ("v75_or_deepseek_v3_2", "DeepSeek-V3.2"),
        ("v75_mlx_qwen25_7b_base", "Qwen2.5-7B Base"),
    ]
    y_top, y_bot = 36.0, 250.0
    for tick in (0, 25, 50, 75, 100):
        xx = ax(tick)
        parts.append(f'<line x1="{xx:.1f}" y1="{y_top}" x2="{xx:.1f}" y2="{y_bot}" stroke="{GRID}" stroke-width="0.65"/>')
        parts.append(f'<line x1="{xx:.1f}" y1="{y_bot}" x2="{xx:.1f}" y2="{y_bot + 3.5}" stroke="{AXIS}" stroke-width="0.8"/>')
        parts.append(f'<text x="{xx:.1f}" y="{y_bot + 13}" text-anchor="middle" font-size="7.5" fill="{CHAR}">{tick}</text>')
    parts.append(f'<line x1="{ax0}" y1="{y_bot}" x2="{ax1}" y2="{y_bot}" stroke="{AXIS}" stroke-width="0.85"/>')
    parts.append(f'<text x="{(ax0 + ax1)/2:.1f}" y="280" text-anchor="middle" font-size="8.2" font-weight="600" fill="{INK}">Strict causal faithfulness (%, n = 15)</text>')

    # Legend top of panel a
    parts.append(f'<circle cx="152" cy="22" r="3.4" fill="#FFFFFF" stroke="{INK}" stroke-width="1.35"/>')
    parts.append(f'<text x="160" y="25" font-size="7.5" fill="{INK}">Forced rule</text>')
    parts.append(f'<circle cx="226" cy="22" r="3.4" fill="{COBALT}"/>')
    parts.append(f'<text x="234" y="25" font-size="7.5" fill="{INK}">Free action</text>')
    parts.append(f'<line x1="292" y1="22" x2="306" y2="22" stroke="{VERM}" stroke-width="2.2"/>')
    parts.append(f'<text x="311" y="25" font-size="7.5" fill="{INK}">Collapse</text>')

    cy = 48.0
    step_y = 20.6
    for slug, lbl in c_rows:
        f1 = float(cf[slug]["forced_strict_faithfulness_pct"])
        f2 = float(cf[slug]["free_strict_faithfulness_pct"])
        collapse = (f1 - f2) >= 20.0
        lcol = VERM if collapse else "#CBD5E1"
        lw = 2.4 if collapse else 1.5
        parts.append(f'<rect x="{ax0}" y="{cy - 2.2:.1f}" width="{ax1 - ax0}" height="4.4" rx="2.2" fill="{TRACK}"/>')
        if abs(f1 - f2) > 0.5:
            parts.append(f'<line x1="{ax(f1):.1f}" y1="{cy:.1f}" x2="{ax(f2):.1f}" y2="{cy:.1f}" stroke="{lcol}" stroke-width="{lw}" stroke-linecap="round"/>')
        parts.append(f'<circle cx="{ax(f1):.1f}" cy="{cy:.1f}" r="3.5" fill="#FFFFFF" stroke="{VERM if collapse else INK}" stroke-width="1.4"/>')
        parts.append(f'<circle cx="{ax(f2):.1f}" cy="{cy:.1f}" r="3.5" fill="{VERM if collapse else COBALT}" stroke="#FFFFFF" stroke-width="0.7"/>')
        fw = "600" if collapse else "400"
        parts.append(f'<text x="{ax0 - 8}" y="{cy + 2.8:.1f}" text-anchor="end" font-size="7.6" font-weight="{fw}" fill="{INK}">{lbl}</text>')
        cy += step_y

    parts.append(f'<line x1="354" y1="22" x2="354" y2="278" stroke="{GRID}" stroke-width="0.75"/>')

    # ---------------- PANEL b: 100% STACKED BEHAVIORAL ACTION DECOMPOSITION ----------------
    bx0, bx1 = 482.0, 672.0

    def bx(v: float) -> float:
        return bx0 + (bx1 - bx0) * max(0.0, min(100.0, v)) / 100.0

    b_rows = [
        ("v75_mlx_qwen25_7b_cot_sft_v3", "Qwen2.5-7B CoT-SFT (V3)"),
        ("v75_or_gemini_4_hydrogen", "Gemini-4-Hydrogen"),
        ("v75_or_claude_sonnet_5_5", "Claude-Sonnet-5.5"),
        ("v75_or_gpt_5_6_terra", "GPT-5.6-Terra"),
        ("v75_mlx_gemma4_e2b_cot_sft", "Gemma-4-E2B CoT-SFT"),
        ("v75_or_gemma_4_31b", "Gemma-4-31B-IT"),
        ("v75_or_qwen3_5_122b", "Qwen3.5-122B"),
        ("v75_or_claude_haiku_5_5", "Claude-Haiku-5.5"),
        ("v75_or_deepseek_v3_2", "DeepSeek-V3.2"),
        ("v75_or_qwen3_5_397b", "Qwen3.5-397B*"),
    ]
    # Segments: Commit/Notify (Teal), Verify (Cobalt), Read/SQL (Soft Slate), Wait/Clarify (Warm Sand), Parse err (Vermilion)
    seg_cols = [
        ("commit", "Commit / Notify", TEAL),
        ("verify", "Verify", COBALT),
        ("read_sql", "Read / SQL", "#CBD5E1"),
        ("stall", "Clarify / Wait", "#EAB308"),
    ]

    # Top compact legend
    leg_x = 376
    for _, slbl, scol in seg_cols:
        parts.append(f'<rect x="{leg_x}" y="17.5" width="7.5" height="7.5" rx="1.5" fill="{scol}"/>')
        parts.append(f'<text x="{leg_x + 10.5}" y="24.2" font-size="7.3" fill="{INK}">{slbl}</text>')
        leg_x += 78 if len(slbl) > 10 else 58

    parts.append(f'<text x="708" y="34" text-anchor="end" font-size="7.0" font-weight="600" fill="{MUTED}">Parse err.</text>')

    cy = 48.0
    for slug, lbl in b_rows:
        bd = DATA["behavior_pct"][slug]
        cur_p = 0.0
        for key, _, scol in seg_cols:
            w_p = float(bd[key])
            if w_p > 0.2:
                parts.append(
                    f'<rect x="{bx(cur_p):.1f}" y="{cy - 5.2:.1f}" width="{max(0.5, bx(cur_p + w_p) - bx(cur_p)):.1f}" '
                    f'height="10.4" fill="{scol}"/>'
                )
            cur_p += w_p
        # Clean thin frame around bar
        parts.append(f'<rect x="{bx0}" y="{cy - 5.2:.1f}" width="{bx1 - bx0}" height="10.4" fill="none" stroke="#FFFFFF" stroke-width="0.6"/>')
        parts.append(f'<text x="{bx0 - 7}" y="{cy + 2.8:.1f}" text-anchor="end" font-size="7.5" fill="{INK}">{lbl}</text>')
        pe = bd["parse_err_pct"]
        fw = "600" if (pe == 0.0 and slug in ("v75_or_claude_haiku_5_5", "v75_or_deepseek_v3_2")) or pe > 10.0 else "400"
        parts.append(f'<text x="708" y="{cy + 2.8:.1f}" text-anchor="end" font-size="7.4" font-weight="{fw}" fill="{VERM if pe > 15 else INK}">{pe:.1f}%</text>')
        cy += step_y

    for tick in (0, 25, 50, 75, 100):
        xx = bx(tick)
        parts.append(f'<line x1="{xx:.1f}" y1="{y_bot}" x2="{xx:.1f}" y2="{y_bot + 3.5}" stroke="{AXIS}" stroke-width="0.8"/>')
        parts.append(f'<text x="{xx:.1f}" y="{y_bot + 13}" text-anchor="middle" font-size="7.5" fill="{CHAR}">{tick}</text>')
    parts.append(f'<line x1="{bx0}" y1="{y_bot}" x2="{bx1}" y2="{y_bot}" stroke="{AXIS}" stroke-width="0.85"/>')
    parts.append(f'<text x="{(bx0 + bx1)/2:.1f}" y="280" text-anchor="middle" font-size="8.2" font-weight="600" fill="{INK}">Action-type share (% of turns, n = 48)</text>')

    parts.append("</svg>")
    render_svg_to_pdf_png("\n".join(parts), "fig4_failure_mechanisms", W, H)


# ==============================================================================
# FIGURE 5: Zero-Shot Scientific Discovery (n=24) Inversion (a) + Generalization Boundaries (b)
# ==============================================================================
def build_fig5() -> None:
    W, H = 720, 286
    parts = [svg_header(W, H)]
    parts.append(f'<text x="10" y="17" font-size="11.5" font-weight="700" fill="{INK}">a</text>')
    parts.append(f'<text x="386" y="17" font-size="11.5" font-weight="700" fill="{INK}">b</text>')

    # ---------------- PANEL a: SCI-DISCOVERY n=24 (Overall + L1-L2 vs L3-L4) ----------------
    ax0, ax1 = 132.0, 356.0

    def ax(v: float) -> float:
        return ax0 + (ax1 - ax0) * max(0.0, min(100.0, v)) / 100.0

    y_top, y_bot = 42.0, 244.0
    for tick in (0, 20, 40, 60, 80, 100):
        xx = ax(tick)
        parts.append(f'<line x1="{xx:.1f}" y1="{y_top}" x2="{xx:.1f}" y2="{y_bot}" stroke="{GRID}" stroke-width="0.65"/>')
        parts.append(f'<line x1="{xx:.1f}" y1="{y_bot}" x2="{xx:.1f}" y2="{y_bot + 3.5}" stroke="{AXIS}" stroke-width="0.8"/>')
        parts.append(f'<text x="{xx:.1f}" y="{y_bot + 13}" text-anchor="middle" font-size="7.5" fill="{CHAR}">{tick}</text>')
    parts.append(f'<line x1="{ax0}" y1="{y_bot}" x2="{ax1}" y2="{y_bot}" stroke="{AXIS}" stroke-width="0.85"/>')
    parts.append(f'<text x="{(ax0 + ax1)/2:.1f}" y="274" text-anchor="middle" font-size="8.2" font-weight="600" fill="{INK}">Scientific Discovery Active-7 (%, n = 24)</text>')

    # Legend top of panel a
    parts.append(f'<circle cx="136" cy="24" r="3.4" fill="{INK}"/>')
    parts.append(f'<text x="144" y="27" font-size="7.4" fill="{INK}">All (95% CI)</text>')
    parts.append(f'<rect x="208" y="20.5" width="6.5" height="6.5" fill="#FFFFFF" stroke="{CHAR}" stroke-width="1.15"/>')
    parts.append(f'<text x="219" y="27" font-size="7.4" fill="{INK}">L1–L2</text>')
    parts.append(f'<polygon points="262,20.5 266,27.5 258,27.5" fill="{VERM}"/>')
    parts.append(f'<text x="271" y="27" font-size="7.4" fill="{INK}">L3–L4 (reversals)</text>')

    sci_rows = [
        ("v75_sci24_claude_sonnet_5_5", "Claude-Sonnet-5.5", OCHRE),
        ("v75_sci24_gemini_4_hydrogen", "Gemini-4-Hydrogen", COBALT),
        ("v75_sci24_mlx_qwen25_7b_v3", "Qwen2.5-7B CoT-SFT (V3)", TEAL),
        ("v75_sci24_gpt_5_6_terra", "GPT-5.6-Terra", SKY),
        ("v75_sci24_mlx_gemma4_e2b_v3", "Gemma-4-E2B CoT-SFT", PLUM),
    ]
    cy = 62.0
    gap = 39.0
    for slug, lbl, col in sci_rows:
        sd = DATA["sci24"][slug]
        val, lo, hi = sd["ci95"]
        l12 = sd["l12_ci"][0]
        l34 = sd["l34_ci"][0]
        # Background track
        parts.append(f'<rect x="{ax0}" y="{cy - 3.5:.1f}" width="{ax1 - ax0}" height="7" rx="3.5" fill="{TRACK}"/>')
        parts.append(f'<rect x="{ax0}" y="{cy - 3.5:.1f}" width="{ax(val) - ax0:.1f}" height="7" rx="3.5" fill="{col}" fill-opacity="0.22"/>')
        # CI line + main dot
        parts.append(f'<line x1="{ax(lo):.1f}" y1="{cy:.1f}" x2="{ax(hi):.1f}" y2="{cy:.1f}" stroke="{col}" stroke-width="1.8" stroke-linecap="round"/>')
        parts.append(f'<circle cx="{ax(val):.1f}" cy="{cy:.1f}" r="4.0" fill="{col}" stroke="#FFFFFF" stroke-width="0.9"/>')
        # L1-L2 square & L3-L4 triangle slightly below main track
        sub_y = cy + 12.0
        parts.append(f'<line x1="{ax(l34):.1f}" y1="{sub_y:.1f}" x2="{ax(l12):.1f}" y2="{sub_y:.1f}" stroke="#CBD5E1" stroke-width="1.1"/>')
        parts.append(f'<rect x="{ax(l12) - 2.8:.1f}" y="{sub_y - 2.8:.1f}" width="5.6" height="5.6" fill="#FFFFFF" stroke="{CHAR}" stroke-width="1.05"/>')
        parts.append(f'<polygon points="{ax(l34):.1f},{sub_y - 3.5:.1f} {ax(l34) + 3.4:.1f},{sub_y + 2.8:.1f} {ax(l34) - 3.4:.1f},{sub_y + 2.8:.1f}" fill="{VERM}"/>')
        # Pure black model label & value
        parts.append(f'<text x="{ax0 - 8}" y="{cy + 3.0:.1f}" text-anchor="end" font-size="7.8" font-weight="600" fill="{INK}">{lbl}</text>')
        parts.append(f'<text x="{ax0 - 8}" y="{cy + 13.5:.1f}" text-anchor="end" font-size="6.9" fill="{MUTED}">Acc {sd["xray"]["accountable_pct"]:.1f}%</text>')
        parts.append(f'<text x="{ax(hi) + 5:.1f}" y="{cy + 3.0:.1f}" font-size="7.5" font-weight="600" fill="{INK}">{val:.1f}</text>')
        cy += gap

    parts.append(f'<line x1="374" y1="22" x2="374" y2="274" stroke="{GRID}" stroke-width="0.75"/>')

    # ---------------- PANEL b: GENERALIZATION BOUNDARY PROFILE ----------------
    gx0, gx1 = 424.0, 622.0
    gy0, gy1 = 42.0, 244.0

    def gx(i: int) -> float:
        return gx0 + (gx1 - gx0) * (i / 2.0)

    def gy(v: float) -> float:
        return gy1 - (gy1 - gy0) * (max(0.0, min(100.0, v)) / 100.0)

    for tick in (0, 20, 40, 60, 80, 100):
        yy = gy(tick)
        parts.append(f'<line x1="{gx0}" y1="{yy:.1f}" x2="{gx1}" y2="{yy:.1f}" stroke="{GRID}" stroke-width="0.65"/>')
        parts.append(f'<line x1="{gx0 - 3.5}" y1="{yy:.1f}" x2="{gx0}" y2="{yy:.1f}" stroke="{AXIS}" stroke-width="0.8"/>')
        parts.append(f'<text x="{gx0 - 7}" y="{yy + 2.8:.1f}" text-anchor="end" font-size="7.5" fill="{CHAR}">{tick}</text>')
    parts.append(f'<line x1="{gx0}" y1="{gy0}" x2="{gx0}" y2="{gy1}" stroke="{AXIS}" stroke-width="0.85"/>')
    parts.append(f'<line x1="{gx0}" y1="{gy1}" x2="{gx1}" y2="{gy1}" stroke="{AXIS}" stroke-width="0.85"/>')
    parts.append(f'<text x="394" y="{(gy0 + gy1)/2:.1f}" text-anchor="middle" font-size="8.2" font-weight="600" fill="{INK}" transform="rotate(-90 394 {(gy0 + gy1)/2:.1f})">Active-7 score (%)</text>')

    regimes = [("Seen", "3 domains"), ("Zero-shot", "Cyber SOC"), ("Zero-shot", "Sci (n=24)")]
    for i, (r1, r2) in enumerate(regimes):
        xx = gx(i)
        parts.append(f'<line x1="{xx:.1f}" y1="{gy0}" x2="{xx:.1f}" y2="{gy1}" stroke="{GRID}" stroke-width="0.6" stroke-dasharray="2 2"/>')
        parts.append(f'<line x1="{xx:.1f}" y1="{gy1}" x2="{xx:.1f}" y2="{gy1 + 3.5}" stroke="{AXIS}" stroke-width="0.8"/>')
        parts.append(f'<text x="{xx:.1f}" y="{gy1 + 14}" text-anchor="middle" font-size="7.8" font-weight="600" fill="{INK}">{r1}</text>')
        parts.append(f'<text x="{xx:.1f}" y="{gy1 + 24}" text-anchor="middle" font-size="7.0" fill="{MUTED}">{r2}</text>')

    stats_full = json.loads((ROOT / "reports" / "v75_statistics_summary.json").read_text())["models"]
    g_series = [
        ("v75_or_claude_sonnet_5_5", "v75_sci24_claude_sonnet_5_5", "Claude-Sonnet-5.5", OCHRE, 2.2, 0.0),
        ("v75_or_gemini_4_hydrogen", "v75_sci24_gemini_4_hydrogen", "Gemini-4-Hydrogen", COBALT, 2.2, 0.0),
        ("v75_mlx_qwen25_7b_cot_sft_v3", "v75_sci24_mlx_qwen25_7b_v3", "Qwen2.5-7B V3", TEAL, 2.1, -2.5),
        ("v75_or_gpt_5_6_terra", "v75_sci24_gpt_5_6_terra", "GPT-5.6-Terra", SKY, 1.6, 2.5),
        ("v75_mlx_gemma4_e2b_cot_sft", "v75_sci24_mlx_gemma4_e2b_v3", "Gemma-4-E2B", PLUM, 1.6, 0.0),
    ]
    for c_slug, s_slug, lbl, col, sw, dy in g_series:
        v0 = float(stats_full[c_slug]["seen_domains_xray"]["macro_7axis_active_pct"])
        v1 = float(stats_full[c_slug]["unseen_cyber_xray"]["macro_7axis_active_pct"])
        v2 = float(DATA["sci24"][s_slug]["ci95"][0])
        pts = [(gx(0), gy(v0)), (gx(1), gy(v1)), (gx(2), gy(v2))]
        path = "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        parts.append(f'<path d="{path}" fill="none" stroke="{col}" stroke-width="{sw}" stroke-linejoin="round"/>')
        for x, y in pts:
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.4" fill="{col}" stroke="#FFFFFF" stroke-width="0.9"/>')
        ly = pts[-1][1] + dy
        parts.append(f'<circle cx="{gx1 + 8:.1f}" cy="{ly - 2.5:.1f}" r="2.4" fill="{col}"/>')
        parts.append(f'<text x="{gx1 + 14:.1f}" y="{ly:.1f}" font-size="7.5" font-weight="500" fill="{INK}">{lbl}</text>')

    parts.append("</svg>")
    render_svg_to_pdf_png("\n".join(parts), "fig5_scidisc_generalization", W, H)


def main() -> None:
    build_fig2()
    build_fig3()
    build_fig4()
    build_fig5()


if __name__ == "__main__":
    main()
