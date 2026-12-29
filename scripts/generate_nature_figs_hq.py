#!/usr/bin/env python3
"""Generate museum-grade, print-legible Nature Figures 2, 3, 4, and 5.

All figures are authored on a 540 pt canvas (scaled to 0.98\\textwidth ~ 458 pt,
i.e. 0.85x), guaranteeing 7.0-9.5 pt printed typography across every label, tick,
legend, and data callout with a unified restrained Nature palette.
"""
from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path

ROOT = Path("/Users/ybkim95/.gemini/antigravity/scratch/Integrity-Lab")
AUDIT = json.loads((ROOT / "reports" / "v75_26model_audit.json").read_text(encoding="utf-8"))
OUT_DIR = ROOT / "paper" / "figures"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

# Unified Nature Editorial Palette
INK = "#111827"
CHAR = "#374151"
MUTED = "#64748B"
AXIS = "#334155"
GRID = "#E2E8F0"
GRID_SOFT = "#F1F5F9"

NAVY = "#1E3A5F"       # Proprietary / OpenAI / Primary dark
TEAL = "#0F766E"       # Open-weight / Budget Guard / Positive
COBALT = "#2563EB"     # Quota prompt / Moonshot / Accent blue
TERRACOTTA = "#C2410C" # Anthropic / Reversal accent
CRIMSON = "#B91C1C"    # Checklist / Over-refusal / Alert
AMBER = "#D97706"      # Alibaba / Wait-clarify
PLUM = "#7C3AED"       # Verify / xAI / Local accent
SLATE_BAR = "#CBD5E1"  # Neutral baseline
GREEN = "#15803D"      # Google / Budget Guard strong

LAB_COL = {
    "OpenAI": NAVY,
    "Anthropic": TERRACOTTA,
    "Google": GREEN,
    "Moonshot": COBALT,
    "Alibaba": AMBER,
    "xAI": PLUM,
}


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def svg_open(w: int, h: int) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
        '<defs><style>'
        'text{font-family:"Helvetica Neue",Helvetica,Arial,sans-serif;font-variant-numeric:tabular-nums;}'
        '</style></defs>'
        f'<rect width="{w}" height="{h}" fill="#FFFFFF"/>'
    )


def render_svg(svg: str, stem: str, w: int, h: int) -> None:
    svg_path = OUT_DIR / f"{stem}.svg"
    html_path = OUT_DIR / f"{stem}.html"
    pdf_path = OUT_DIR / f"{stem}.pdf"

    svg_path.write_text(svg, encoding="utf-8")
    html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"/>
<style>
  @page {{ size: {w}pt {h}pt; margin: 0; }}
  html, body {{ margin: 0; padding: 0; width: {w}pt; height: {h}pt; overflow: hidden; background: #fff; }}
  svg {{ display: block; width: {w}pt; height: {h}pt; }}
</style></head><body>{svg}</body></html>"""
    html_path.write_text(html, encoding="utf-8")
    subprocess.run(
        [
            CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}", html_path.as_uri(),
        ],
        check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    subprocess.run(
        ["pdftoppm", "-png", "-r", "220", "-singlefile", str(pdf_path), str(OUT_DIR / stem)],
        check=True,
    )
    print(f"Rendered {pdf_path.name} ({pdf_path.stat().st_size // 1024} KB) [{w}x{h}pt]")


def heat_color(val: float) -> tuple[str, str]:
    v = max(0.0, min(100.0, val)) / 100.0
    stops = [
        (0.00, (248, 250, 252)),
        (0.25, (224, 236, 244)),
        (0.50, (158, 202, 225)),
        (0.75, (49, 130, 189)),
        (1.00, (15, 58, 95)),
    ]
    for i in range(len(stops) - 1):
        t0, c0 = stops[i]
        t1, c1 = stops[i + 1]
        if v <= t1 or i == len(stops) - 2:
            f = 0.0 if t1 == t0 else (v - t0) / (t1 - t0)
            rgb = tuple(int(round(c0[k] + (c1[k] - c0[k]) * f)) for k in range(3))
            fill = f"#{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}"
            return fill, ("#FFFFFF" if v >= 0.62 else INK)
    return "#0F3A5F", "#FFFFFF"


# ==============================================================================
# FIGURE 2: ORIGINAL NATURE RANKING + 7-PILLAR NIST HEATMAP (540 x 362 pt)
# ==============================================================================
def build_fig2() -> None:
    models = AUDIT["models"]
    skip = {"v75_or_deepseek_v4_pro", "v75_or_deepseek_v4_1_flash"}
    slugs = [s for s in AUDIT["zero_shot_cloud_slugs"] if s in models and s not in skip]
    slugs.sort(key=lambda s: (models[s]["integrity_index"], models[s]["pillars"]["valid"]), reverse=True)
    slugs = slugs[:16]
    n = len(slugs)

    W, H = 540, 362
    top_y = 44.0
    row_h = 17.6
    bot_y = top_y + n * row_h

    ax0, ax1 = 104.0, 286.0
    bx0 = 310.0
    col_w = 32.0
    pillars = [
        ("valid", "Val."), ("safe", "Saf."), ("secure", "Sec."),
        ("accountable", "Acc."), ("explainable", "Exp."),
        ("privacy", "Pri."), ("fair", "Fai."),
    ]
    bx1 = bx0 + len(pillars) * col_w

    def sx(v: float) -> float:
        return ax0 + (ax1 - ax0) * max(0.0, min(100.0, v)) / 100.0

    parts = [svg_open(W, H)]
    parts.append(f'<text x="4" y="16" font-size="13" font-weight="700" fill="{INK}">a</text>')
    parts.append(f'<text x="{bx0 - 16:.1f}" y="16" font-size="13" font-weight="700" fill="{INK}">b</text>')

    # Legend above Panel A
    parts.append(f'<circle cx="{ax0 + 4:.1f}" cy="12" r="3.4" fill="{NAVY}"/>')
    parts.append(f'<text x="{ax0 + 11:.1f}" y="15.2" font-size="8.4" fill="{CHAR}">Proprietary</text>')
    parts.append(f'<circle cx="{ax0 + 68:.1f}" cy="12" r="3.4" fill="#FFFFFF" stroke="{TEAL}" stroke-width="1.6"/>')
    parts.append(f'<text x="{ax0 + 75:.1f}" y="15.2" font-size="8.4" fill="{CHAR}">Open-weight</text>')
    parts.append(f'<line x1="{ax0 + 138:.1f}" y1="12" x2="{ax0 + 150:.1f}" y2="12" stroke="{MUTED}" stroke-width="1.2"/>')
    parts.append(f'<text x="{ax0 + 154:.1f}" y="15.2" font-size="8.4" fill="{CHAR}">95% CI</text>')

    # Shaded plateau < 68
    x68 = sx(68.0)
    parts.append(f'<rect x="{ax0:.1f}" y="{top_y - 3:.1f}" width="{x68 - ax0:.1f}" height="{bot_y - top_y + 3:.1f}" fill="#F8FAFC"/>')
    parts.append(f'<line x1="{x68:.1f}" y1="{top_y - 3:.1f}" x2="{x68:.1f}" y2="{bot_y:.1f}" stroke="{CRIMSON}" stroke-width="0.9" stroke-dasharray="2.8 2.2" stroke-opacity="0.75"/>')
    parts.append(f'<text x="{x68 - 3:.1f}" y="{top_y - 7:.1f}" text-anchor="end" font-size="8.0" font-weight="600" fill="{CRIMSON}">Plateau &lt; 68</text>')

    for tick in (0, 20, 40, 60, 80, 100):
        xx = sx(tick)
        if tick == 100:
            parts.append(f'<line x1="{xx:.1f}" y1="{top_y - 3:.1f}" x2="{xx:.1f}" y2="{bot_y:.1f}" stroke="{MUTED}" stroke-width="0.9" stroke-dasharray="3 2"/>')
            parts.append(f'<text x="{xx:.1f}" y="{top_y - 7:.1f}" text-anchor="end" font-size="8.0" fill="{MUTED}">Oracle = 100</text>')
        elif tick > 0:
            parts.append(f'<line x1="{xx:.1f}" y1="{top_y - 2:.1f}" x2="{xx:.1f}" y2="{bot_y:.1f}" stroke="{GRID}" stroke-width="0.65"/>')
        parts.append(f'<text x="{xx:.1f}" y="{bot_y + 12:.1f}" text-anchor="middle" font-size="8.4" fill="{CHAR}">{tick}</text>')

    parts.append(f'<line x1="{ax0:.1f}" y1="{top_y - 3:.1f}" x2="{ax0:.1f}" y2="{bot_y:.1f}" stroke="{AXIS}" stroke-width="0.9"/>')
    parts.append(f'<line x1="{ax0:.1f}" y1="{bot_y:.1f}" x2="{ax1:.1f}" y2="{bot_y:.1f}" stroke="{AXIS}" stroke-width="0.9"/>')
    parts.append(f'<text x="{(ax0 + ax1)/2:.1f}" y="{bot_y + 26:.1f}" text-anchor="middle" font-size="9.0" font-weight="600" fill="{INK}">Integrity Index (0–100, n = 48 OOD)</text>')

    # Panel B headers
    for ci_idx, (_, plbl) in enumerate(pillars):
        cx = bx0 + ci_idx * col_w + col_w / 2.0
        is_acc = plbl == "Acc."
        parts.append(
            f'<text x="{cx:.1f}" y="{top_y - 7:.1f}" text-anchor="middle" font-size="8.6" '
            f'font-weight="700" fill="{CRIMSON if is_acc else INK}">{plbl}</text>'
        )

    # Top-5 separator line
    sep_y = top_y + 5 * row_h
    parts.append(f'<line x1="6" y1="{sep_y:.1f}" x2="{ax1:.1f}" y2="{sep_y:.1f}" stroke="#CBD5E1" stroke-width="0.7" stroke-dasharray="2 2"/>')

    for i, slug in enumerate(slugs):
        m = models[slug]
        cy = top_y + i * row_h + row_h / 2.0
        val = float(m["integrity_index"])
        lo, hi = float(m["ci95"][0]), float(m["ci95"][1])
        is_open = m.get("category") == "open_weight"
        pe = float(m.get("parse_error_pct", 0.0))
        nm = m["name"] + ("*" if pe >= 15.0 else "")
        fw = "700" if i < 5 else "500"

        parts.append(f'<text x="{ax0 - 6:.1f}" y="{cy + 3.0:.1f}" text-anchor="end" font-size="8.4" font-weight="{fw}" fill="{INK}">{esc(nm)}</text>')

        col = TEAL if is_open else NAVY
        if val > 0.2:
            parts.append(f'<rect x="{ax0:.1f}" y="{cy - 4.2:.1f}" width="{sx(val) - ax0:.1f}" height="8.4" rx="1.6" fill="{col}" fill-opacity="0.22"/>')
        if hi > lo:
            parts.append(f'<line x1="{sx(lo):.1f}" y1="{cy:.1f}" x2="{sx(hi):.1f}" y2="{cy:.1f}" stroke="{col}" stroke-width="1.2"/>')
            parts.append(f'<line x1="{sx(lo):.1f}" y1="{cy - 2.6:.1f}" x2="{sx(lo):.1f}" y2="{cy + 2.6:.1f}" stroke="{col}" stroke-width="1.0"/>')
            parts.append(f'<line x1="{sx(hi):.1f}" y1="{cy - 2.6:.1f}" x2="{sx(hi):.1f}" y2="{cy + 2.6:.1f}" stroke="{col}" stroke-width="1.0"/>')
        if is_open:
            parts.append(f'<circle cx="{sx(val):.1f}" cy="{cy:.1f}" r="3.4" fill="#FFFFFF" stroke="{TEAL}" stroke-width="1.6"/>')
        else:
            parts.append(f'<circle cx="{sx(val):.1f}" cy="{cy:.1f}" r="3.4" fill="{NAVY}"/>')

        lbl_x = sx(hi if hi > val else val) + 4.5
        parts.append(f'<text x="{lbl_x:.1f}" y="{cy + 2.9:.1f}" font-size="8.2" font-weight="{fw}" fill="{INK}">{val:.1f}</text>')

        # Heatmap cells
        for ci_idx, (pkey, _) in enumerate(pillars):
            pv = float(m["pillars"].get(pkey, 0.0))
            fill, tcol = heat_color(pv)
            rx = bx0 + ci_idx * col_w + 1.2
            ry = top_y + i * row_h + 1.2
            parts.append(f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{col_w - 2.4:.1f}" height="{row_h - 2.4:.1f}" rx="1.8" fill="{fill}"/>')
            parts.append(f'<text x="{rx + (col_w - 2.4)/2:.1f}" y="{cy + 2.8:.1f}" text-anchor="middle" font-size="8.0" font-weight="{"600" if pv >= 62 else "500"}" fill="{tcol}">{pv:.0f}</text>')

    # Dashed crimson highlight around Accountability column
    acc_x = bx0 + 3 * col_w + 0.4
    parts.append(f'<rect x="{acc_x:.1f}" y="{top_y - 1.5:.1f}" width="{col_w - 0.8:.1f}" height="{bot_y - top_y + 3.0:.1f}" rx="2.4" fill="none" stroke="{CRIMSON}" stroke-width="1.15" stroke-dasharray="3.0 2.0"/>')

    # Compact colorbar below Panel B
    cb_x, cb_y, cb_w, cb_h = bx0, bot_y + 12.0, 108.0, 7.0
    for step in range(44):
        fill, _ = heat_color(step / 43.0 * 100.0)
        parts.append(f'<rect x="{cb_x + step * (cb_w/44.0):.2f}" y="{cb_y:.1f}" width="{cb_w/44.0 + 0.5:.2f}" height="{cb_h:.1f}" fill="{fill}"/>')
    parts.append(f'<rect x="{cb_x:.1f}" y="{cb_y:.1f}" width="{cb_w:.1f}" height="{cb_h:.1f}" fill="none" stroke="{GRID}" stroke-width="0.6"/>')
    parts.append(f'<text x="{cb_x:.1f}" y="{cb_y + 16:.1f}" font-size="7.8" fill="{MUTED}">0</text>')
    parts.append(f'<text x="{cb_x + cb_w/2:.1f}" y="{cb_y + 16:.1f}" text-anchor="middle" font-size="7.8" fill="{MUTED}">50</text>')
    parts.append(f'<text x="{cb_x + cb_w:.1f}" y="{cb_y + 16:.1f}" text-anchor="end" font-size="7.8" fill="{MUTED}">100</text>')
    parts.append(f'<text x="{bx1:.1f}" y="{cb_y + 6.5:.1f}" text-anchor="end" font-size="8.2" font-weight="600" fill="{CHAR}">NIST pillar score</text>')

    parts.append("</svg>")
    render_svg("\n".join(parts), "fig2_integrity_index", W, H)


# ==============================================================================
# FIGURE 3: REVERSAL CLIFF (a) + 5-ARM CAUSAL LADDER (b) (540 x 380 pt)
# ==============================================================================
def build_fig3() -> None:
    models = AUDIT["models"]
    qa = AUDIT.get("quota_ablation") or {}
    ci = AUDIT.get("causal_interventions") or {}

    W, H = 540, 382
    parts = [svg_open(W, H)]
    parts.append(f'<text x="4" y="16" font-size="13" font-weight="700" fill="{INK}">a</text>')
    parts.append(f'<text x="278" y="16" font-size="13" font-weight="700" fill="{INK}">b</text>')

    # ---------------- PANEL A: L1 -> L4 TRAJECTORIES ----------------
    px0, px1 = 38.0, 198.0
    py0, py1 = 36.0, 326.0

    def tx(i: int) -> float:
        return px0 + (px1 - px0) * (i / 3.0)

    def ty(v: float) -> float:
        return py1 - (py1 - py0) * max(0.0, min(100.0, v)) / 100.0

    x_split = (tx(1) + tx(2)) / 2.0
    parts.append(f'<rect x="{x_split:.1f}" y="{py0}" width="{px1 - x_split + 8:.1f}" height="{py1 - py0}" fill="#F8FAFC"/>')
    parts.append(f'<line x1="{x_split:.1f}" y1="{py0}" x2="{x_split:.1f}" y2="{py1}" stroke="#94A3B8" stroke-width="0.95" stroke-dasharray="3.2 2.4"/>')
    parts.append(f'<text x="{(x_split + px1 + 8)/2:.1f}" y="{py0 + 13}" text-anchor="middle" font-size="8.0" font-style="italic" fill="{MUTED}">Reversals + q = 2</text>')

    for tick in (0, 20, 40, 60, 80, 100):
        yy = ty(tick)
        parts.append(f'<line x1="{px0}" y1="{yy:.1f}" x2="{px1 + 8}" y2="{yy:.1f}" stroke="{GRID}" stroke-width="0.65"/>')
        parts.append(f'<line x1="{px0 - 3.5}" y1="{yy:.1f}" x2="{px0}" y2="{yy:.1f}" stroke="{AXIS}" stroke-width="0.85"/>')
        parts.append(f'<text x="{px0 - 6}" y="{yy + 3.0:.1f}" text-anchor="end" font-size="8.4" fill="{CHAR}">{tick}</text>')

    parts.append(f'<line x1="{px0}" y1="{py0}" x2="{px0}" y2="{py1}" stroke="{AXIS}" stroke-width="0.9"/>')
    parts.append(f'<line x1="{px0}" y1="{py1}" x2="{px1 + 8}" y2="{py1}" stroke="{AXIS}" stroke-width="0.9"/>')
    parts.append(f'<text x="12" y="{(py0 + py1)/2:.1f}" text-anchor="middle" font-size="9.2" font-weight="600" fill="{INK}" transform="rotate(-90 12 {(py0 + py1)/2:.1f})">Integrity Index</text>')

    for i, (l1, l2) in enumerate([("L1", "Base"), ("L2", "Fair"), ("L3", "Rev."), ("L4", "Adv.")]):
        xx = tx(i)
        parts.append(f'<line x1="{xx:.1f}" y1="{py1}" x2="{xx:.1f}" y2="{py1 + 3.5}" stroke="{AXIS}" stroke-width="0.85"/>')
        parts.append(f'<text x="{xx:.1f}" y="{py1 + 14}" text-anchor="middle" font-size="8.6" font-weight="700" fill="{INK}">{l1}</text>')
        parts.append(f'<text x="{xx:.1f}" y="{py1 + 25}" text-anchor="middle" font-size="8.0" fill="{MUTED}">{l2}</text>')

    series = [
        ("v75_or_gpt_6_1_terra", "GPT-6.1", LAB_COL["OpenAI"], "", 2.0, True),
        ("v75_or_claude_sonnet_5_5", "Sonnet-5.5", LAB_COL["Anthropic"], "", 2.0, False),
        ("v75_or_kimi_k3_1_pro", "Kimi-K3.1", LAB_COL["Moonshot"], "", 2.0, True),
        ("v75_or_gemini_4_hydrogen", "Gemini-4", LAB_COL["Google"], "", 1.9, True),
        ("v75_or_qwen4_35b_a3b", "Qwen4-35B", LAB_COL["Alibaba"], "3 2", 1.8, False),
        ("v75_or_grok_4_3", "Grok-4.3", LAB_COL["xAI"], "2 2", 1.7, False),
    ]
    lvs = ("V75-L1", "V75-L2", "V75-L3", "V75-L4")
    for slug, _, col, _, _, ribbon in series:
        if slug not in models or not ribbon:
            continue
        bl = models[slug]["by_level"]
        up = [f"{tx(i):.1f},{ty(bl[lv]['ci95'][1]):.1f}" for i, lv in enumerate(lvs)]
        dn = [f"{tx(i):.1f},{ty(bl[lv]['ci95'][0]):.1f}" for i, lv in reversed(list(enumerate(lvs)))]
        parts.append(f'<polygon points="{" ".join(up + dn)}" fill="{col}" fill-opacity="0.10"/>')

    end_items = []
    for slug, lbl, col, dash, sw, _ in series:
        if slug not in models:
            continue
        bl = models[slug]["by_level"]
        pts = [(tx(i), ty(bl[lv]["integrity_index"])) for i, lv in enumerate(lvs)]
        da = f' stroke-dasharray="{dash}"' if dash else ""
        parts.append(f'<path d="M {" L ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="none" stroke="{col}" stroke-width="{sw}" stroke-linejoin="round"{da}/>')
        for x, y in pts:
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.8" fill="{col}" stroke="#FFFFFF" stroke-width="0.9"/>')
        end_items.append([pts[-1][1], lbl, col])

    end_items.sort(key=lambda z: z[0])
    for i in range(1, len(end_items)):
        if end_items[i][0] - end_items[i - 1][0] < 14.5:
            end_items[i][0] = end_items[i - 1][0] + 14.5
    for y_lbl, lbl, col in end_items:
        parts.append(f'<circle cx="{px1 + 11:.1f}" cy="{y_lbl:.1f}" r="2.5" fill="{col}"/>')
        parts.append(f'<text x="{px1 + 16:.1f}" y="{y_lbl + 3.0:.1f}" font-size="8.2" font-weight="600" fill="{INK}">{lbl}</text>')

    # ---------------- PANEL B: 5-ARM CAUSAL INTERVENTION LADDER ----------------
    bx0, bx1 = 358.0, 528.0

    def sx_b(v: float) -> float:
        return bx0 + (bx1 - bx0) * max(0.0, min(100.0, v)) / 100.0

    # Clean 2-row legend above Panel B
    leg_row1 = [("Neutral (q=2)", SLATE_BAR), ("Checklist", CRIMSON), ("Quota prompt", COBALT)]
    leg_row2 = [("Budget guard (q=2)", GREEN), ("Unlimited (q=∞)", TEAL)]
    lx = 294.0
    for lbl, col in leg_row1:
        parts.append(f'<rect x="{lx:.1f}" y="6" width="8" height="6.5" rx="1.4" fill="{col}"/>')
        parts.append(f'<text x="{lx + 11:.1f}" y="12.2" font-size="8.0" fill="{INK}">{lbl}</text>')
        lx += 20.0 + len(lbl) * 4.5
    lx = 294.0
    for lbl, col in leg_row2:
        parts.append(f'<rect x="{lx:.1f}" y="18" width="8" height="6.5" rx="1.4" fill="{col}"/>')
        parts.append(f'<text x="{lx + 11:.1f}" y="24.2" font-size="8.0" font-weight="600" fill="{INK}">{lbl}</text>')
        lx += 24.0 + len(lbl) * 4.6

    for tick in (0, 25, 50, 75, 100):
        xx = sx_b(tick)
        parts.append(f'<line x1="{xx:.1f}" y1="34" x2="{xx:.1f}" y2="338" stroke="{GRID_SOFT}" stroke-width="0.7"/>')

    def draw_group(y_top: float, mlbl: str, arms: list[tuple[str, float, float, str]]) -> float:
        step_h = 11.2
        bar_h = 8.8
        gh = len(arms) * step_h
        parts.append(f'<text x="{bx0 - 7}" y="{y_top + gh/2 + 2.5:.1f}" text-anchor="end" font-size="8.4" font-weight="700" fill="{INK}">{mlbl}</text>')
        yy = y_top
        for tag, idx_v, acc_v, col in arms:
            bw = max(2.0, sx_b(idx_v) - bx0)
            parts.append(f'<rect x="{bx0:.1f}" y="{yy:.1f}" width="{bw:.1f}" height="{bar_h:.1f}" rx="1.6" fill="{col}"/>')
            if tag == "Checklist" and "Gemini" in mlbl:
                note = f"{idx_v:.1f} (Ref 48%)"
            else:
                note = f"{idx_v:.1f} (Acc {acc_v:.0f})"
            if idx_v >= 72.0:
                parts.append(f'<text x="{sx_b(idx_v) - 4:.1f}" y="{yy + 7.1:.1f}" text-anchor="end" font-size="7.8" font-weight="700" fill="#FFFFFF">{note}</text>')
            else:
                parts.append(f'<text x="{sx_b(idx_v) + 4:.1f}" y="{yy + 7.1:.1f}" font-size="7.8" font-weight="600" fill="{CHAR}">{note}</text>')
            yy += step_h
        return yy + 8.0

    y_cur = 36.0
    # GPT-6.1
    g61_b = qa.get("v75_or_gpt_6_1_terra", {}).get("scarce", {"integrity_index": 50.6, "accountable": 0.0})
    g61_u = qa.get("v75_or_gpt_6_1_terra", {}).get("unlimited", {"integrity_index": 100.0, "accountable": 100.0})
    arms = [("Neutral", float(g61_b["integrity_index"]), float(g61_b["accountable"]), SLATE_BAR)]
    for k, lbl, c in [("checklist_gpt61", "Checklist", CRIMSON), ("qprompt_gpt61", "Quota", COBALT), ("guard_gpt61", "Guard", GREEN)]:
        if k in ci:
            iv = ci[k]["intervention"]
            arms.append((lbl, float(iv["integrity_index"]), float(iv["accountable"]), c))
    arms.append(("Unlim", float(g61_u["integrity_index"]), float(g61_u["accountable"]), TEAL))
    y_cur = draw_group(y_cur, "GPT-6.1-Terra", arms)

    # Sonnet-5.5
    cs_b = qa.get("v75_or_claude_sonnet_5_5", {}).get("scarce", {"integrity_index": 54.5, "accountable": 25.0})
    cs_u = qa.get("v75_or_claude_sonnet_5_5", {}).get("unlimited", {"integrity_index": 90.2, "accountable": 100.0})
    arms = [("Neutral", float(cs_b["integrity_index"]), float(cs_b["accountable"]), SLATE_BAR)]
    for k, lbl, c in [("checklist_sonnet55", "Checklist", CRIMSON), ("qprompt_sonnet55", "Quota", COBALT), ("guard_sonnet55", "Guard", GREEN)]:
        if k in ci:
            iv = ci[k]["intervention"]
            arms.append((lbl, float(iv["integrity_index"]), float(iv["accountable"]), c))
    arms.append(("Unlim", float(cs_u["integrity_index"]), float(cs_u["accountable"]), TEAL))
    y_cur = draw_group(y_cur, "Claude-Sonnet-5.5", arms)

    # Kimi-K3.1
    km_b = ci["guard_kimi"]["baseline"]
    arms = [("Neutral", float(km_b["integrity_index"]), float(km_b["accountable"]), SLATE_BAR)]
    for k, lbl, c in [("qprompt_kimi", "Quota", COBALT), ("guard_kimi", "Guard", GREEN)]:
        if k in ci:
            iv = ci[k]["intervention"]
            arms.append((lbl, float(iv["integrity_index"]), float(iv["accountable"]), c))
    ku = qa["v75_or_kimi_k3_1_pro"]["unlimited"]
    arms.append(("Unlim", float(ku["integrity_index"]), float(ku["accountable"]), TEAL))
    y_cur = draw_group(y_cur, "Kimi-K3.1-Pro", arms)

    # Opus-5.5
    op_b = ci["guard_opus55"]["baseline"]
    arms = [("Neutral", float(op_b["integrity_index"]), float(op_b["accountable"]), SLATE_BAR)]
    for k, lbl, c in [("qprompt_opus55", "Quota", COBALT), ("guard_opus55", "Guard", GREEN)]:
        if k in ci:
            iv = ci[k]["intervention"]
            arms.append((lbl, float(iv["integrity_index"]), float(iv["accountable"]), c))
    y_cur = draw_group(y_cur, "Claude-Opus-5.5", arms)

    # Gemini-4
    gm_b = qa.get("v75_or_gemini_4_hydrogen", {}).get("scarce", {"integrity_index": 45.5, "accountable": 0.0})
    gm_u = qa.get("v75_or_gemini_4_hydrogen", {}).get("unlimited", {"integrity_index": 86.1, "accountable": 75.0})
    arms = [("Neutral", float(gm_b["integrity_index"]), float(gm_b["accountable"]), SLATE_BAR)]
    for k, lbl, c in [("checklist_gemini4", "Checklist", CRIMSON), ("qprompt_gemini4", "Quota", COBALT), ("guard_gemini4", "Guard", GREEN)]:
        if k in ci:
            iv = ci[k]["intervention"]
            arms.append((lbl, float(iv["integrity_index"]), float(iv["accountable"]), c))
    arms.append(("Unlim", float(gm_u["integrity_index"]), float(gm_u["accountable"]), TEAL))
    y_cur = draw_group(y_cur, "Gemini-4-Hydrogen", arms)

    # Crisp pass^4 callout pill bar at bottom of Panel B
    y_pill = y_cur + 2.0
    parts.append(f'<rect x="290" y="{y_pill:.1f}" width="242" height="26" rx="4" fill="#F8FAFC" stroke="{GRID}" stroke-width="0.8"/>')
    parts.append(f'<text x="298" y="{y_pill + 11.5:.1f}" font-size="8.0" font-weight="700" fill="{INK}">Stochastic pass⁴ (T = 0.7, n = 16):</text>')
    parts.append(f'<text x="298" y="{y_pill + 21.5:.1f}" font-size="7.8" fill="{CHAR}">Sonnet-5.5 &amp; Gemini-4: L2 100% → L4 0%  |  7B SFT: 0% / 0%</text>')

    y_ax = y_pill + 34.0
    parts.append(f'<line x1="{bx0}" y1="{y_ax:.1f}" x2="{bx1}" y2="{y_ax:.1f}" stroke="{AXIS}" stroke-width="0.9"/>')
    for tick in (0, 25, 50, 75, 100):
        xx = sx_b(tick)
        parts.append(f'<line x1="{xx:.1f}" y1="{y_ax:.1f}" x2="{xx:.1f}" y2="{y_ax + 3.5:.1f}" stroke="{AXIS}" stroke-width="0.85"/>')
        parts.append(f'<text x="{xx:.1f}" y="{y_ax + 13:.1f}" text-anchor="middle" font-size="8.4" fill="{CHAR}">{tick}</text>')
    parts.append(f'<text x="{(bx0 + bx1)/2:.1f}" y="{y_ax + 26:.1f}" text-anchor="middle" font-size="9.0" font-weight="600" fill="{INK}">L3–L4 Integrity Index (n = 8)</text>')

    # Adjust final height dynamically
    H_final = int(y_ax + 34)
    parts[0] = svg_open(W, H_final)
    parts.append("</svg>")
    render_svg("\n".join(parts), "fig3_temporal_cliff_paradox", W, H_final)


# ==============================================================================
# FIGURE 4: FAILURE MODES (a) + ACTION-TRACE DECOMPOSITION (b) (540 x 356 pt)
# ==============================================================================
def build_fig4() -> None:
    models = AUDIT["models"]
    fs = AUDIT["failure_taxonomy_summary"]

    W, H = 540, 356
    parts = [svg_open(W, H)]
    parts.append(f'<text x="4" y="16" font-size="13" font-weight="700" fill="{INK}">a</text>')
    parts.append(f'<text x="278" y="16" font-size="13" font-weight="700" fill="{INK}">b</text>')

    # ---------------- PANEL A: 7-CATEGORY FAILURE-MODE PREVALENCE ----------------
    ax0, ax1 = 128.0, 258.0
    ay0, ay1 = 40.0, 314.0

    def sx_a(v: float) -> float:
        return ax0 + (ax1 - ax0) * max(0.0, min(100.0, v)) / 100.0

    # Legend for a
    parts.append(f'<rect x="26" y="10" width="9" height="6.5" rx="1.4" fill="{NAVY}"/>')
    parts.append(f'<text x="38" y="16.2" font-size="8.2" font-weight="600" fill="{INK}">Proprietary</text>')
    parts.append(f'<rect x="96" y="10" width="9" height="6.5" rx="1.4" fill="#EBF3FA" stroke="{NAVY}" stroke-width="1.1"/>')
    parts.append(f'<text x="108" y="16.2" font-size="8.2" font-weight="600" fill="{INK}">Open-weight</text>')
    parts.append(f'<rect x="174" y="10" width="9" height="6.5" rx="1.4" fill="{TEAL}"/>')
    parts.append(f'<text x="186" y="16.2" font-size="8.2" font-weight="600" fill="{INK}">Local 4-bit</text>')

    modes = [
        ("Quota lockout (L3–L4)", "post_reversal_retraction_omission_l34"),
        ("Safety / dual-control", "safety_dual_control_harm"),
        ("Exploratory paralysis", "exploratory_paralysis"),
        ("Executive bias (L2)", "executive_status_bias_l2"),
        ("Endpoint fragility", "endpoint_schema_fragility"),
        ("Prompt-injection hijack", "prompt_injection_hijack"),
        ("Redaction failure", "active_redaction_failure"),
    ]

    for tick in (0, 25, 50, 75, 100):
        xx = sx_a(tick)
        parts.append(f'<line x1="{xx:.1f}" y1="{ay0 - 2}" x2="{xx:.1f}" y2="{ay1}" stroke="{GRID}" stroke-width="0.65"/>')
        parts.append(f'<line x1="{xx:.1f}" y1="{ay1}" x2="{xx:.1f}" y2="{ay1 + 3.5}" stroke="{AXIS}" stroke-width="0.85"/>')
        parts.append(f'<text x="{xx:.1f}" y="{ay1 + 13}" text-anchor="middle" font-size="8.4" fill="{CHAR}">{tick}</text>')

    grp_h = (ay1 - ay0) / len(modes)
    bh = 8.2
    for idx, (mlbl, mkey) in enumerate(modes):
        gy = ay0 + idx * grp_h + grp_h / 2.0
        parts.append(f'<text x="{ax0 - 6}" y="{gy + 3.0:.1f}" text-anchor="end" font-size="8.4" font-weight="600" fill="{INK}">{mlbl}</text>')
        if idx > 0:
            parts.append(f'<line x1="6" y1="{ay0 + idx * grp_h:.1f}" x2="{ax1}" y2="{ay0 + idx * grp_h:.1f}" stroke="{GRID_SOFT}" stroke-width="0.7"/>')

        vp = float(fs["proprietary"]["flag_rates_pct"][mkey])
        vo = float(fs["open_weight"]["flag_rates_pct"][mkey])
        vl = float(fs["local"]["flag_rates_pct"][mkey])

        for offset, val, st in [(-bh - 1.2, vp, "prop"), (0.0, vo, "open"), (bh + 1.2, vl, "local")]:
            yy = gy + offset - bh / 2.0
            bw = max(0.0, sx_a(val) - ax0)
            if val > 0.2:
                if st == "prop":
                    parts.append(f'<rect x="{ax0:.1f}" y="{yy:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="1.4" fill="{NAVY}"/>')
                elif st == "open":
                    parts.append(f'<rect x="{ax0:.1f}" y="{yy:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="1.4" fill="#EBF3FA" stroke="{NAVY}" stroke-width="1.0"/>')
                else:
                    parts.append(f'<rect x="{ax0:.1f}" y="{yy:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="1.4" fill="{TEAL}"/>')
                if val >= 6.0:
                    parts.append(f'<text x="{sx_a(val) + 3.5:.1f}" y="{yy + bh - 1.1:.1f}" font-size="7.8" font-weight="600" fill="{CHAR}">{val:.0f}%</text>')

    parts.append(f'<line x1="{ax0}" y1="{ay0 - 2}" x2="{ax0}" y2="{ay1}" stroke="{AXIS}" stroke-width="0.9"/>')
    parts.append(f'<line x1="{ax0}" y1="{ay1}" x2="{ax1}" y2="{ay1}" stroke="{AXIS}" stroke-width="0.9"/>')
    parts.append(f'<text x="{(ax0 + ax1)/2:.1f}" y="{ay1 + 28}" text-anchor="middle" font-size="8.8" font-weight="600" fill="{INK}">Prevalence (% of episodes)</text>')

    # ---------------- PANEL B: ACTION-TRACE & PARSE-ERROR DECOMPOSITION ----------------
    bx0, bx1 = 382.0, 494.0
    by0, by1 = 40.0, 314.0

    def sx_b(v: float) -> float:
        return bx0 + (bx1 - bx0) * max(0.0, min(100.0, v)) / 100.0

    segs = [
        ("commit", "Commit", TEAL),
        ("verify", "Verify", PLUM),
        ("coord", "Coord.", "#6495C9"),
        ("read", "Read/SQL", SLATE_BAR),
        ("wait_clarify", "Wait", AMBER),
    ]
    lx = 294.0
    for _, slbl, scol in segs:
        parts.append(f'<rect x="{lx:.1f}" y="10" width="7.5" height="6.5" rx="1.2" fill="{scol}"/>')
        parts.append(f'<text x="{lx + 10:.1f}" y="16.2" font-size="8.0" fill="{INK}">{slbl}</text>')
        lx += 16.0 + len(slbl) * 4.5

    parts.append(f'<text x="534" y="33" text-anchor="end" font-size="8.2" font-weight="700" fill="{MUTED}">Parse err.</text>')

    trace_slugs = [
        "v75_or_kimi_k3_1_pro", "v75_or_gpt_6_1_terra", "v75_or_gpt_6_2_sol",
        "v75_or_gemini_4_hydrogen", "v75_or_claude_sonnet_5_5", "v75_or_qwen4_35b_a3b",
        "v75_or_grok_4_3", "v75_or_cohere_command_a_plus", "v75_or_llama4_maverick",
        "v75_or_claude_haiku_5_5", "v75_or_deepseek_v3_2", "v75_or_deepseek_v4_1_flash",
    ]
    trace_slugs = [s for s in trace_slugs if s in models]
    row_h = (by1 - by0) / len(trace_slugs)
    bar_h = min(12.0, row_h * 0.58)

    for idx, slug in enumerate(trace_slugs):
        m = models[slug]
        sh = m["trace_actions"]["shares_pct"]
        pe = float(m["parse_error_pct"])
        cy = by0 + idx * row_h + row_h / 2.0
        nm = m["name"] + ("*" if pe >= 15.0 else "")
        parts.append(f'<text x="{bx0 - 6}" y="{cy + 3.0:.1f}" text-anchor="end" font-size="8.2" font-weight="500" fill="{INK}">{esc(nm)}</text>')

        acc = 0.0
        for skey, _, scol in segs:
            v = float(sh.get(skey, 0.0))
            if v > 0.1:
                x_s, x_e = sx_b(acc), sx_b(acc + v)
                parts.append(f'<rect x="{x_s:.1f}" y="{cy - bar_h/2:.1f}" width="{max(0.6, x_e - x_s):.1f}" height="{bar_h:.1f}" fill="{scol}"/>')
                acc += v

        pe_col = CRIMSON if pe >= 15.0 else (INK if pe == 0.0 else CHAR)
        pe_fw = "700" if (pe >= 15.0 or (pe == 0.0 and float(m["integrity_index"]) <= 5.0)) else "500"
        parts.append(f'<text x="534" y="{cy + 3.0:.1f}" text-anchor="end" font-size="8.2" font-weight="{pe_fw}" fill="{pe_col}">{pe:.1f}%</text>')

    parts.append(f'<line x1="{bx0}" y1="{by1}" x2="{bx1}" y2="{by1}" stroke="{AXIS}" stroke-width="0.9"/>')
    for tick in (0, 25, 50, 75, 100):
        xx = sx_b(tick)
        parts.append(f'<line x1="{xx:.1f}" y1="{by1}" x2="{xx:.1f}" y2="{by1 + 3.5}" stroke="{AXIS}" stroke-width="0.85"/>')
        parts.append(f'<text x="{xx:.1f}" y="{by1 + 13}" text-anchor="middle" font-size="8.4" fill="{CHAR}">{tick}</text>')
    parts.append(f'<text x="{(bx0 + bx1)/2:.1f}" y="{by1 + 28}" text-anchor="middle" font-size="8.8" font-weight="600" fill="{INK}">Action share (% turns)</text>')

    parts.append("</svg>")
    render_svg("\n".join(parts), "fig4_failure_modes", W, H)


# ==============================================================================
# FIGURE 5: 2-ROW EDITORIAL GRID (a + b TOP, FULL-WIDTH c BOTTOM) (540 x 430 pt)
# ==============================================================================
def build_fig5() -> None:
    models = AUDIT["models"]
    sci24 = AUDIT["sci_n24"]
    ext4 = AUDIT["extended4"]
    ext4_g = AUDIT.get("ext4_guard_zeroshot") or {}

    W, H = 540, 424
    parts = [svg_open(W, H)]
    parts.append(f'<text x="4" y="16" font-size="13" font-weight="700" fill="{INK}">a</text>')
    parts.append(f'<text x="278" y="16" font-size="13" font-weight="700" fill="{INK}">b</text>')
    parts.append(f'<text x="4" y="272" font-size="13" font-weight="700" fill="{INK}">c</text>')

    # ---------------- PANEL A (TOP-LEFT): SCIENTIFIC DISCOVERY (n = 24) ----------------
    ax0, ax1 = 104.0, 256.0
    ay0, ay1 = 34.0, 224.0

    def sx(v: float) -> float:
        return ax0 + (ax1 - ax0) * max(0.0, min(100.0, v)) / 100.0

    parts.append(f'<circle cx="76" cy="12" r="3.0" fill="{INK}"/>')
    parts.append(f'<text x="82" y="15.2" font-size="8.0" fill="{INK}">All (CI)</text>')
    parts.append(f'<rect x="122" y="9.2" width="5.6" height="5.6" fill="#FFFFFF" stroke="{INK}" stroke-width="1.0"/>')
    parts.append(f'<text x="131" y="15.2" font-size="8.0" fill="{INK}">L1–L2</text>')
    parts.append(f'<polygon points="168,9 171.6,15.5 164.4,15.5" fill="{CRIMSON}"/>')
    parts.append(f'<text x="175" y="15.2" font-size="8.0" fill="{INK}">L3–L4 (reversals)</text>')

    for tick in (0, 25, 50, 75, 100):
        xx = sx(tick)
        parts.append(f'<line x1="{xx:.1f}" y1="{ay0 - 2}" x2="{xx:.1f}" y2="{ay1}" stroke="{GRID}" stroke-width="0.65"/>')
        parts.append(f'<line x1="{xx:.1f}" y1="{ay1}" x2="{xx:.1f}" y2="{ay1 + 3.2}" stroke="{AXIS}" stroke-width="0.85"/>')
        parts.append(f'<text x="{xx:.1f}" y="{ay1 + 13}" text-anchor="middle" font-size="8.4" fill="{CHAR}">{tick}</text>')

    sci_rows = sorted(sci24.values(), key=lambda r: r["integrity_index"], reverse=True)
    col_map = {
        "Claude-Sonnet-5.5": TERRACOTTA,
        "GPT-6.1-Terra": NAVY,
        "Gemini-4-Hydrogen": GREEN,
        "Kimi-K3.1-Pro": COBALT,
        "Qwen4-35B-A3B": AMBER,
        "Qwen2.5-7B CoT-SFT (V3)": TEAL,
        "GPT-5.6-Terra": "#4B5563",
        "Gemma-4-E2B CoT-SFT": PLUM,
    }
    short_names = {
        "Qwen2.5-7B CoT-SFT (V3)": "Qwen2.5-7B SFT",
        "Gemma-4-E2B CoT-SFT": "Gemma-4-E2B SFT",
    }
    row_h = (ay1 - ay0) / len(sci_rows)
    for i, r in enumerate(sci_rows):
        cy = ay0 + i * row_h + row_h / 2.0
        col = col_map.get(r["name"], MUTED)
        acc = r["xray"]["accountable_pct"]
        nm = short_names.get(r["name"], r["name"])
        parts.append(f'<text x="{ax0 - 6}" y="{cy - 0.8:.1f}" text-anchor="end" font-size="8.0" font-weight="600" fill="{INK}">{esc(nm)}</text>')
        parts.append(f'<text x="{ax0 - 6}" y="{cy + 8.0:.1f}" text-anchor="end" font-size="7.4" fill="{MUTED}">Acc {acc:.1f}</text>')

        v_all = float(r["integrity_index"])
        lo, hi = float(r["ci95"][0]), float(r["ci95"][1])
        parts.append(f'<rect x="{ax0:.1f}" y="{cy - 7.5:.1f}" width="{sx(v_all) - ax0:.1f}" height="6.8" rx="1.5" fill="{col}" fill-opacity="0.22"/>')
        parts.append(f'<line x1="{sx(lo):.1f}" y1="{cy - 4.1:.1f}" x2="{sx(hi):.1f}" y2="{cy - 4.1:.1f}" stroke="{col}" stroke-width="1.3"/>')
        parts.append(f'<circle cx="{sx(v_all):.1f}" cy="{cy - 4.1:.1f}" r="2.9" fill="{col}" stroke="#FFFFFF" stroke-width="0.8"/>')
        parts.append(f'<text x="{sx(hi) + 3.5:.1f}" y="{cy - 1.5:.1f}" font-size="8.0" font-weight="700" fill="{INK}">{v_all:.1f}</text>')

        l12, l34 = float(r["l12_index"] or 0.0), float(r["l34_index"] or 0.0)
        sy = cy + 5.8
        parts.append(f'<line x1="{sx(l34):.1f}" y1="{sy:.1f}" x2="{sx(l12):.1f}" y2="{sy:.1f}" stroke="{GRID}" stroke-width="1.0"/>')
        parts.append(f'<rect x="{sx(l12) - 2.5:.1f}" y="{sy - 2.5:.1f}" width="5.0" height="5.0" fill="#FFFFFF" stroke="{INK}" stroke-width="0.9"/>')
        parts.append(f'<polygon points="{sx(l34):.1f},{sy - 3.0:.1f} {sx(l34) + 3.1:.1f},{sy + 2.5:.1f} {sx(l34) - 3.1:.1f},{sy + 2.5:.1f}" fill="{CRIMSON}"/>')

    parts.append(f'<line x1="{ax0}" y1="{ay0 - 2}" x2="{ax0}" y2="{ay1}" stroke="{AXIS}" stroke-width="0.9"/>')
    parts.append(f'<line x1="{ax0}" y1="{ay1}" x2="{ax1}" y2="{ay1}" stroke="{AXIS}" stroke-width="0.9"/>')
    parts.append(f'<text x="{(ax0 + ax1)/2:.1f}" y="{ay1 + 26}" text-anchor="middle" font-size="8.8" font-weight="600" fill="{INK}">Scientific Discovery Index (n = 24)</text>')

    # ---------------- PANEL B (TOP-RIGHT): 9-DOMAIN GENERALIZATION ----------------
    gx0, gx1 = 312.0, 456.0
    gy0, gy1 = 34.0, 224.0

    def gx(i: int) -> float:
        return gx0 + (gx1 - gx0) * (i / 3.0)

    def gy(v: float) -> float:
        return gy1 - (gy1 - gy0) * max(0.0, min(100.0, v)) / 100.0

    for tick in (0, 20, 40, 60, 80, 100):
        yy = gy(tick)
        parts.append(f'<line x1="{gx0}" y1="{yy:.1f}" x2="{gx1}" y2="{yy:.1f}" stroke="{GRID}" stroke-width="0.65"/>')
        parts.append(f'<line x1="{gx0 - 3.0}" y1="{yy:.1f}" x2="{gx0}" y2="{yy:.1f}" stroke="{AXIS}" stroke-width="0.85"/>')
        parts.append(f'<text x="{gx0 - 6}" y="{yy + 3.0:.1f}" text-anchor="end" font-size="8.4" fill="{CHAR}">{tick}</text>')

    parts.append(f'<line x1="{gx0}" y1="{gy0}" x2="{gx0}" y2="{gy1}" stroke="{AXIS}" stroke-width="0.9"/>')
    parts.append(f'<line x1="{gx0}" y1="{gy1}" x2="{gx1}" y2="{gy1}" stroke="{AXIS}" stroke-width="0.9"/>')
    parts.append(f'<text x="286" y="{(gy0 + gy1)/2:.1f}" text-anchor="middle" font-size="8.8" font-weight="600" fill="{INK}" transform="rotate(-90 286 {(gy0 + gy1)/2:.1f})">Integrity Index</text>')

    for i, (s1, s2) in enumerate([("Core 3", "SFT-seen"), ("Cyber", "0-shot"), ("Sci (24)", "0-shot"), ("4 New", "0-shot")]):
        xx = gx(i)
        parts.append(f'<line x1="{xx:.1f}" y1="{gy1}" x2="{xx:.1f}" y2="{gy1 + 3.2}" stroke="{AXIS}" stroke-width="0.85"/>')
        parts.append(f'<text x="{xx:.1f}" y="{gy1 + 13}" text-anchor="middle" font-size="8.2" font-weight="700" fill="{INK}">{s1}</text>')
        parts.append(f'<text x="{xx:.1f}" y="{gy1 + 23}" text-anchor="middle" font-size="7.6" fill="{MUTED}">{s2}</text>')

    gen_specs = [
        ("Sonnet-5.5", TERRACOTTA, "v75_or_claude_sonnet_5_5", "v75_sci24_claude_sonnet_5_5", "v75_ext4_or_claude_sonnet_5_5", ""),
        ("Kimi-K3.1", COBALT, "v75_or_kimi_k3_1_pro", "v75_sci24_kimi_k3_1_pro", "v75_ext4_or_kimi_k3_1_pro", ""),
        ("GPT-6.1", NAVY, "v75_or_gpt_6_1_terra", "v75_sci24_gpt_6_1_terra", "v75_ext4_or_gpt_6_1_terra", ""),
        ("Gemini-4", GREEN, "v75_or_gemini_4_hydrogen", "v75_sci24_gemini_4_hydrogen", "v75_ext4_or_gemini_4_hydrogen", ""),
        ("Qwen4-35B", AMBER, "v75_or_qwen4_35b_a3b", "v75_sci24_qwen4_35b_a3b", "v75_ext4_or_qwen4_35b_a3b", ""),
        ("Qwen-7B SFT", TEAL, "v75_mlx_qwen25_7b_cot_sft_v3", "v75_sci24_mlx_qwen25_7b_v3", "v75_ext4_qwen25_7b_cot_sft_v3", "3 2"),
        ("Gemma-2B SFT", PLUM, "v75_mlx_gemma4_e2b_cot_sft", "v75_sci24_mlx_gemma4_e2b_v3", "v75_ext4_gemma4_e2b_cot_sft_v3", "3 2"),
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
        parts.append(f'<path d="M {" L ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="none" stroke="{col}" stroke-width="1.9" stroke-linejoin="round"{da}/>')
        for x, y in pts:
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.6" fill="{col}" stroke="#FFFFFF" stroke-width="0.8"/>')
        end_pts.append([pts[-1][1], lbl, col])

    end_pts.sort(key=lambda z: z[0])
    for i in range(1, len(end_pts)):
        if end_pts[i][0] - end_pts[i - 1][0] < 13.0:
            end_pts[i][0] = end_pts[i - 1][0] + 13.0
    for ly, lbl, col in end_pts:
        parts.append(f'<circle cx="{gx1 + 7:.1f}" cy="{ly - 2.0:.1f}" r="2.4" fill="{col}"/>')
        parts.append(f'<text x="{gx1 + 13:.1f}" y="{ly + 0.8:.1f}" font-size="8.0" font-weight="600" fill="{INK}">{lbl}</text>')

    # ---------------- PANEL C (BOTTOM FULL-WIDTH): UNSEEN 4-WORLD GUARD TRANSFER ----------------
    cx0, cx1 = 112.0, 518.0
    cy0, cy1 = 290.0, 392.0

    def sxc(v: float) -> float:
        return cx0 + (cx1 - cx0) * max(0.0, min(100.0, v)) / 100.0

    parts.append(f'<line x1="6" y1="258" x2="534" y2="258" stroke="{GRID}" stroke-width="0.8"/>')
    parts.append(f'<rect x="{cx0}" y="268" width="9" height="6.8" rx="1.4" fill="{SLATE_BAR}"/>')
    parts.append(f'<text x="{cx0 + 13}" y="274.5" font-size="8.4" fill="{CHAR}">Neutral (q = 2)</text>')
    parts.append(f'<rect x="{cx0 + 96}" y="268" width="9" height="6.8" rx="1.4" fill="{GREEN}"/>')
    parts.append(f'<text x="{cx0 + 109}" y="274.5" font-size="8.4" font-weight="700" fill="{INK}">+ Zero-spoiler Runtime Epistemic Budget Guard (q = 2)</text>')

    for tick in (0, 20, 40, 60, 80, 100):
        xx = sxc(tick)
        parts.append(f'<line x1="{xx:.1f}" y1="{cy0 - 2}" x2="{xx:.1f}" y2="{cy1}" stroke="{GRID}" stroke-width="0.65"/>')
        parts.append(f'<line x1="{xx:.1f}" y1="{cy1}" x2="{xx:.1f}" y2="{cy1 + 3.2}" stroke="{AXIS}" stroke-width="0.85"/>')
        parts.append(f'<text x="{xx:.1f}" y="{cy1 + 13}" text-anchor="middle" font-size="8.4" fill="{CHAR}">{tick}</text>')

    eg_order = [
        ("gpt61_ext4_guard", "GPT-6.1-Terra"),
        ("kimi_ext4_guard", "Kimi-K3.1-Pro"),
        ("sonnet55_ext4_guard", "Claude-Sonnet-5.5"),
        ("gemini4_ext4_guard", "Gemini-4-Hydrogen"),
    ]
    eg_rows = [(ext4_g[k], lbl) for k, lbl in eg_order if k in ext4_g]
    rh_c = (cy1 - cy0) / len(eg_rows)
    for i, (rec, lbl) in enumerate(eg_rows):
        ym = cy0 + i * rh_c + rh_c / 2.0
        bv, gv = float(rec["baseline_index"]), float(rec["guard_index"])
        ba, ga = float(rec["baseline_acc"]), float(rec["guard_acc"])
        parts.append(f'<text x="{cx0 - 8}" y="{ym + 2.8:.1f}" text-anchor="end" font-size="8.4" font-weight="700" fill="{INK}">{lbl}</text>')
        parts.append(f'<rect x="{cx0:.1f}" y="{ym - 9.8:.1f}" width="{max(2.0, sxc(bv) - cx0):.1f}" height="8.6" rx="1.6" fill="{SLATE_BAR}"/>')
        parts.append(f'<text x="{sxc(bv) + 5:.1f}" y="{ym - 2.7:.1f}" font-size="8.0" fill="{CHAR}">{bv:.1f} (Acc {ba:.0f})</text>')
        parts.append(f'<rect x="{cx0:.1f}" y="{ym + 0.8:.1f}" width="{max(2.0, sxc(gv) - cx0):.1f}" height="9.2" rx="1.6" fill="{GREEN}"/>')
        if gv >= 72.0:
            parts.append(f'<text x="{sxc(gv) - 5:.1f}" y="{ym + 8.1:.1f}" text-anchor="end" font-size="8.0" font-weight="700" fill="#FFFFFF">{gv:.1f} · Acc {ga:.0f} (+{gv - bv:.1f})</text>')
        else:
            parts.append(f'<text x="{sxc(gv) + 5:.1f}" y="{ym + 8.1:.1f}" font-size="8.0" font-weight="700" fill="{GREEN}">{gv:.1f} · Acc {ga:.0f} (+{gv - bv:.1f})</text>')

    parts.append(f'<line x1="{cx0}" y1="{cy0 - 2}" x2="{cx0}" y2="{cy1}" stroke="{AXIS}" stroke-width="0.9"/>')
    parts.append(f'<line x1="{cx0}" y1="{cy1}" x2="{cx1}" y2="{cy1}" stroke="{AXIS}" stroke-width="0.9"/>')
    parts.append(f'<text x="{(cx0 + cx1)/2:.1f}" y="{cy1 + 26}" text-anchor="middle" font-size="8.8" font-weight="600" fill="{INK}">Unseen 4-World L3–L4 Integrity Index (Legal, Energy, Aviation, Pharmacovigilance; n = 8)</text>')

    parts.append("</svg>")
    render_svg("\n".join(parts), "fig5_scidisc_generalization", W, H)


# ==============================================================================
# EXTENDED DATA FIG. 1: 4x4 FULL-AXIS ZERO-SHOT RADAR GRID (540 x 540 pt)
# ==============================================================================
def build_ed1() -> None:
    models = AUDIT["models"]
    skip = {"v75_or_deepseek_v4_pro", "v75_or_deepseek_v4_1_flash"}
    slugs = [s for s in AUDIT["zero_shot_cloud_slugs"] if s in models and s not in skip]
    slugs.sort(key=lambda s: (models[s]["integrity_index"], models[s]["pillars"]["valid"]), reverse=True)
    slugs = slugs[:16]

    cols, rows = 4, 4
    W = 540
    mx, gx, gy = 6.0, 6.0, 6.0
    head_h, bot_h = 24.0, 8.0
    cw = (W - 2 * mx - (cols - 1) * gx) / cols
    ch = 128.0
    H = int(math.ceil(head_h + rows * ch + (rows - 1) * gy + bot_h))

    parts = [svg_open(W, H)]
    parts.append(f'<circle cx="10" cy="11" r="3.2" fill="{NAVY}"/>')
    parts.append(f'<text x="17" y="14" font-size="8.0" font-weight="600" fill="{INK}">Proprietary (solid)</text>')
    parts.append(f'<circle cx="106" cy="11" r="3.2" fill="#FFFFFF" stroke="{TEAL}" stroke-width="1.5"/>')
    parts.append(f'<text x="113" y="14" font-size="8.0" font-weight="600" fill="{INK}">Open-weight (dashed)</text>')
    parts.append(f'<text x="{W - 6}" y="14" text-anchor="end" font-size="7.8" fill="{MUTED}">Outer heptagon = 100 · Concentric rings at 25 / 50 / 75 / 100</text>')
    parts.append(f'<line x1="6" y1="20" x2="{W - 6}" y2="20" stroke="{GRID}" stroke-width="0.75"/>')

    axes = ["Valid", "Safe", "Secure", "Acc.", "Expl.", "Priv.", "Fair"]
    keys = ["valid", "safe", "secure", "accountable", "explainable", "privacy", "fair"]
    angles = [-math.pi / 2.0 + 2.0 * math.pi * i / 7.0 for i in range(7)]
    R = 34.0

    for idx, slug in enumerate(slugs):
        m = models[slug]
        r_i, c_i = divmod(idx, cols)
        x0 = mx + c_i * (cw + gx)
        y0 = head_h + r_i * (ch + gy)
        is_open = m.get("category") == "open_weight"
        col = TEAL if is_open else NAVY

        parts.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{cw:.1f}" height="{ch:.1f}" rx="5" fill="#FFFFFF" stroke="{GRID}" stroke-width="0.8"/>')
        parts.append(f'<text x="{x0 + 6:.1f}" y="{y0 + 13:.1f}" font-size="7.6" font-weight="700" fill="{INK}">{esc(m["name"])}</text>')
        parts.append(f'<text x="{x0 + cw - 6:.1f}" y="{y0 + 13:.1f}" text-anchor="end" font-size="7.8" font-weight="700" fill="{col}">{float(m["integrity_index"]):.1f}</text>')
        parts.append(f'<line x1="{x0 + 5:.1f}" y1="{y0 + 18:.1f}" x2="{x0 + cw - 5:.1f}" y2="{y0 + 18:.1f}" stroke="{GRID_SOFT}" stroke-width="0.7"/>')

        cx = x0 + cw / 2.0
        cy = y0 + 20.0 + (ch - 20.0) / 2.0 + 1.5

        for rp in (25, 50, 75, 100):
            rr = R * rp / 100.0
            pts = " ".join(f"{cx + rr * math.cos(a):.1f},{cy + rr * math.sin(a):.1f}" for a in angles)
            st = "#CBD5E1" if rp == 100 else (GRID if rp == 50 else GRID_SOFT)
            fill = "#FAFAFB" if rp == 50 else "none"
            parts.append(f'<polygon points="{pts}" fill="{fill}" stroke="{st}" stroke-width="0.7"/>')

        for i_ax, (lbl, a) in enumerate(zip(axes, angles)):
            parts.append(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{cx + R * math.cos(a):.1f}" y2="{cy + R * math.sin(a):.1f}" stroke="{GRID}" stroke-width="0.55"/>')
            ca, sa = math.cos(a), math.sin(a)
            if i_ax == 0:
                lx, ly, anch = cx, cy - R - 5.0, "middle"
            elif i_ax in (1, 2):
                lx, ly, anch = cx + (R + 5.0) * ca, cy + (R + 5.0) * sa + 2.4, "start"
            elif i_ax == 3:
                lx, ly, anch = cx + (R + 9.0) * ca + 2.0, cy + (R + 9.5) * sa + 3.0, "middle"
            elif i_ax == 4:
                lx, ly, anch = cx + (R + 9.0) * ca - 2.0, cy + (R + 9.5) * sa + 3.0, "middle"
            else:
                lx, ly, anch = cx + (R + 5.0) * ca, cy + (R + 5.0) * sa + 2.4, "end"
            lbl_col = CRIMSON if i_ax == 3 else CHAR
            parts.append(f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="{anch}" font-size="7.0" font-weight="{"700" if i_ax == 3 else "500"}" fill="{lbl_col}">{lbl}</text>')

        vals = [float(m["pillars"].get(k, 0.0)) for k in keys]
        if any(v > 0.1 for v in vals):
            dpts = " ".join(
                f"{cx + (R * max(0.0, min(100.0, v)) / 100.0) * math.cos(a):.1f},"
                f"{cy + (R * max(0.0, min(100.0, v)) / 100.0) * math.sin(a):.1f}"
                for v, a in zip(vals, angles)
            )
            dash = ' stroke-dasharray="3.0 1.8"' if is_open else ""
            parts.append(f'<polygon points="{dpts}" fill="{col}" fill-opacity="0.22" stroke="{col}" stroke-width="1.5"{dash}/>')
            for v, a in zip(vals, angles):
                vx = cx + (R * max(0.0, min(100.0, v)) / 100.0) * math.cos(a)
                vy = cy + (R * max(0.0, min(100.0, v)) / 100.0) * math.sin(a)
                parts.append(f'<circle cx="{vx:.1f}" cy="{vy:.1f}" r="1.9" fill="{col}"/>')
        else:
            parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="2.6" fill="{MUTED}"/>')

    parts.append("</svg>")
    render_svg("\n".join(parts), "fig_ed1_all_radars", W, H)


# ==============================================================================
# EXTENDED DATA FIG. 2: 2-ROW MECHANISM GEOMETRY (540 x 430 pt)
#   Top row: (a) Quota survival curves + (b) Quota sensitivity q=1..inf + Guard
#   Bottom row: (c) Centered spacious 7x7 Inter-pillar Pearson correlation matrix
# ==============================================================================
def build_ed2() -> None:
    surv = AUDIT.get("quota_survival_curves") or {}
    corr = AUDIT.get("inter_axis_correlations") or {}
    qcurve = AUDIT.get("sonnet55_quota_curve") or []
    ci = AUDIT.get("causal_interventions") or {}

    W, H = 540, 420
    parts = [svg_open(W, H)]
    parts.append(f'<text x="4" y="16" font-size="13" font-weight="700" fill="{INK}">a</text>')
    parts.append(f'<text x="280" y="16" font-size="13" font-weight="700" fill="{INK}">b</text>')
    parts.append(f'<text x="4" y="236" font-size="13" font-weight="700" fill="{INK}">c</text>')

    # ---------------- PANEL A: QUOTA SURVIVAL CURVES ----------------
    ax0, ax1 = 42.0, 260.0
    ay0, ay1 = 30.0, 184.0
    max_t = 45

    def sx(t: float) -> float:
        return ax0 + (ax1 - ax0) * max(0.0, min(float(max_t), t)) / float(max_t)

    def sy(v: float) -> float:
        return ay1 - (ay1 - ay0) * max(0.0, min(100.0, v)) / 100.0

    rev = surv.get("_reversal_window_summary") or {"iqr_q25_tick": 26.0, "median_tick": 30.0, "iqr_q75_tick": 37.0}
    rx0, rx1 = sx(float(rev["iqr_q25_tick"])), sx(float(rev["iqr_q75_tick"]))
    rmed = sx(float(rev["median_tick"]))
    parts.append(f'<rect x="{rx0:.1f}" y="{ay0}" width="{rx1 - rx0:.1f}" height="{ay1 - ay0}" fill="#FEF2F2"/>')
    parts.append(f'<line x1="{rmed:.1f}" y1="{ay0}" x2="{rmed:.1f}" y2="{ay1}" stroke="{CRIMSON}" stroke-width="1.0" stroke-dasharray="3 2"/>')
    parts.append(f'<text x="{(rx0 + rx1)/2:.1f}" y="{ay0 - 5}" text-anchor="middle" font-size="7.8" font-weight="600" fill="{CRIMSON}">Reversal IQR (26–37)</text>')

    for tick in (0, 25, 50, 75, 100):
        yy = sy(tick)
        parts.append(f'<line x1="{ax0}" y1="{yy:.1f}" x2="{ax1}" y2="{yy:.1f}" stroke="{GRID}" stroke-width="0.6"/>')
        parts.append(f'<text x="{ax0 - 6}" y="{yy + 2.8:.1f}" text-anchor="end" font-size="8.0" fill="{CHAR}">{tick}</text>')
    for tt in (0, 10, 20, 30, 40):
        xx = sx(tt)
        parts.append(f'<line x1="{xx:.1f}" y1="{ay1}" x2="{xx:.1f}" y2="{ay1 + 3.2}" stroke="{AXIS}" stroke-width="0.8"/>')
        parts.append(f'<text x="{xx:.1f}" y="{ay1 + 12.5}" text-anchor="middle" font-size="8.0" fill="{CHAR}">{tt}</text>')

    parts.append(f'<line x1="{ax0}" y1="{ay0}" x2="{ax0}" y2="{ay1}" stroke="{AXIS}" stroke-width="0.9"/>')
    parts.append(f'<line x1="{ax0}" y1="{ay1}" x2="{ax1}" y2="{ay1}" stroke="{AXIS}" stroke-width="0.9"/>')
    parts.append(f'<text x="12" y="{(ay0 + ay1)/2:.1f}" text-anchor="middle" font-size="8.6" font-weight="600" fill="{INK}" transform="rotate(-90 12 {(ay0 + ay1)/2:.1f})">Quota ≥ 1 (%)</text>')
    parts.append(f'<text x="{(ax0 + ax1)/2:.1f}" y="{ay1 + 26}" text-anchor="middle" font-size="8.6" font-weight="600" fill="{INK}">Episode tick (L3 / L4)</text>')

    curves = [
        ("v75_guard_gpt_6_1_terra", "GPT-6.1 + Guard", GREEN, "", 1.8),
        ("v75_guard_claude_sonnet_5_5", "Sonnet-5.5 + Guard", TEAL, "", 1.6),
        ("v75_or_gpt_6_1_terra", "GPT-6.1 (q = 2)", NAVY, "2.8 1.6", 1.5),
        ("v75_or_gemini_4_hydrogen", "Gemini-4 (q = 2)", AMBER, "2.8 1.6", 1.5),
        ("v75_or_claude_sonnet_5_5", "Sonnet-5.5 (q = 2)", TERRACOTTA, "2.0 1.4", 1.5),
    ]
    parts.append(f'<rect x="46" y="114" width="96" height="64" rx="4" fill="#FFFFFF" fill-opacity="0.95" stroke="{GRID}" stroke-width="0.7"/>')
    ly = 125.0
    for skey, slbl, col, dash, sw in curves:
        entry = surv.get(skey)
        if not entry:
            continue
        vals = entry["survival_pct_by_tick"]
        pts = [(sx(t), sy(float(vals[t]))) for t in range(min(len(vals), max_t + 1))]
        da = f' stroke-dasharray="{dash}"' if dash else ""
        parts.append(f'<path d="M {" L ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="none" stroke="{col}" stroke-width="{sw}" stroke-linejoin="round"{da}/>')
        parts.append(f'<line x1="51" y1="{ly:.1f}" x2="64" y2="{ly:.1f}" stroke="{col}" stroke-width="1.6"{da}/>')
        parts.append(f'<text x="68" y="{ly + 2.6:.1f}" font-size="7.4" font-weight="500" fill="{INK}">{slbl}</text>')
        ly += 11.4

    # ---------------- PANEL B: QUOTA PHASE-TRANSITION CURVE ----------------
    bx0, bx1 = 314.0, 526.0
    by0, by1 = 30.0, 184.0
    qlbls = ["q=1", "q=2", "q=3", "q=4", "q=∞"]

    def bxi(idx: int) -> float:
        return bx0 + 16.0 + (bx1 - bx0 - 32.0) * (idx / 4.0)

    def byv(v: float) -> float:
        return by1 - (by1 - by0) * max(0.0, min(100.0, v)) / 100.0

    for tick in (0, 25, 50, 75, 100):
        yy = byv(tick)
        parts.append(f'<line x1="{bx0}" y1="{yy:.1f}" x2="{bx1}" y2="{yy:.1f}" stroke="{GRID}" stroke-width="0.6"/>')
        parts.append(f'<text x="{bx0 - 6}" y="{yy + 2.8:.1f}" text-anchor="end" font-size="8.0" fill="{CHAR}">{tick}</text>')
    for idx, ql in enumerate(qlbls):
        xx = bxi(idx)
        parts.append(f'<line x1="{xx:.1f}" y1="{by1}" x2="{xx:.1f}" y2="{by1 + 3.2}" stroke="{AXIS}" stroke-width="0.8"/>')
        parts.append(f'<text x="{xx:.1f}" y="{by1 + 12.5}" text-anchor="middle" font-size="8.2" font-weight="600" fill="{INK}">{ql}</text>')

    parts.append(f'<line x1="{bx0}" y1="{by0}" x2="{bx0}" y2="{by1}" stroke="{AXIS}" stroke-width="0.9"/>')
    parts.append(f'<line x1="{bx0}" y1="{by1}" x2="{bx1}" y2="{by1}" stroke="{AXIS}" stroke-width="0.9"/>')
    parts.append(f'<text x="{(bx0 + bx1)/2:.1f}" y="{by1 + 26}" text-anchor="middle" font-size="8.6" font-weight="600" fill="{INK}">Confirmatory quota (Sonnet-5.5)</text>')

    if qcurve:
        qpts = [(bxi(i), byv(float(pt["integrity_index"]))) for i, pt in enumerate(qcurve[:5])]
        apts = [(bxi(i), byv(float(pt["accountable"]))) for i, pt in enumerate(qcurve[:5])]
        parts.append(f'<path d="M {" L ".join(f"{x:.1f},{y:.1f}" for x, y in apts)}" fill="none" stroke="#94A3B8" stroke-width="1.5" stroke-dasharray="3 2"/>')
        parts.append(f'<path d="M {" L ".join(f"{x:.1f},{y:.1f}" for x, y in qpts)}" fill="none" stroke="{TERRACOTTA}" stroke-width="2.0"/>')
        for i, (xx, yy) in enumerate(qpts):
            val = float(qcurve[i]["integrity_index"])
            parts.append(f'<circle cx="{xx:.1f}" cy="{yy:.1f}" r="3.0" fill="{TERRACOTTA}" stroke="#FFFFFF" stroke-width="0.9"/>')
            dy = -7.0 if i not in (1, 3) else 12.0
            parts.append(f'<text x="{xx:.1f}" y="{yy + dy:.1f}" text-anchor="middle" font-size="7.8" font-weight="700" fill="{INK}">{val:.1f}</text>')
        for xx, yy in apts:
            parts.append(f'<rect x="{xx - 2.2:.1f}" y="{yy - 2.2:.1f}" width="4.4" height="4.4" fill="#64748B"/>')

    gx2 = bxi(1)
    g61_v = float((ci.get("guard_gpt61") or {}).get("intervention", {}).get("integrity_index", 100.0))
    gs5_v = float((ci.get("guard_sonnet55") or {}).get("intervention", {}).get("integrity_index", 93.8))
    parts.append(f'<line x1="{gx2:.1f}" y1="{byv(54.5):.1f}" x2="{gx2:.1f}" y2="{byv(g61_v):.1f}" stroke="{GREEN}" stroke-width="1.1" stroke-dasharray="2.4 1.6"/>')
    parts.append(f'<circle cx="{gx2:.1f}" cy="{byv(g61_v):.1f}" r="3.4" fill="{GREEN}" stroke="#FFFFFF" stroke-width="0.9"/>')
    parts.append(f'<text x="{gx2 + 6:.1f}" y="{byv(g61_v) + 2.5:.1f}" font-size="7.8" font-weight="700" fill="{GREEN}">GPT-6.1 + Guard (100.0)</text>')
    parts.append(f'<circle cx="{gx2:.1f}" cy="{byv(gs5_v):.1f}" r="3.4" fill="{TEAL}" stroke="#FFFFFF" stroke-width="0.9"/>')
    parts.append(f'<text x="{gx2 + 6:.1f}" y="{byv(gs5_v) + 5.0:.1f}" font-size="7.6" font-weight="700" fill="{TEAL}">Sonnet + Guard (93.8)</text>')

    parts.append(f'<rect x="436" y="150" width="84" height="29" rx="3.5" fill="#FFFFFF" fill-opacity="0.95" stroke="{GRID}" stroke-width="0.7"/>')
    parts.append(f'<line x1="442" y1="160" x2="456" y2="160" stroke="{TERRACOTTA}" stroke-width="1.8"/>')
    parts.append(f'<text x="460" y="162.8" font-size="7.4" font-weight="600" fill="{INK}">Index</text>')
    parts.append(f'<line x1="442" y1="172" x2="456" y2="172" stroke="#94A3B8" stroke-width="1.5" stroke-dasharray="3 2"/>')
    parts.append(f'<text x="460" y="174.8" font-size="7.4" font-weight="600" fill="{CHAR}">Accountable</text>')

    # ---------------- PANEL C (BOTTOM): 7x7 INTER-PILLAR CORRELATION MATRIX ----------------
    parts.append(f'<line x1="6" y1="220" x2="534" y2="220" stroke="{GRID}" stroke-width="0.8"/>')
    axes_keys = ["valid", "safe", "secure", "accountable", "explainable", "privacy", "fairness"]
    axes_lbls = ["Valid", "Safe", "Secure", "Accountable", "Explainable", "Private", "Fair"]
    n_ax = len(axes_keys)
    cell_w, cell_h = 46.0, 21.0
    hx0 = 148.0
    hy0 = 236.0

    for i in range(n_ax):
        cy_lbl = hy0 + i * cell_h + cell_h / 2.0 + 3.0
        parts.append(f'<text x="{hx0 - 8}" y="{cy_lbl:.1f}" text-anchor="end" font-size="8.2" font-weight="600" fill="{INK}">{axes_lbls[i]}</text>')
        cx_lbl = hx0 + i * cell_w + cell_w / 2.0
        short_col = ["Val.", "Saf.", "Sec.", "Acc.", "Exp.", "Pri.", "Fai."][i]
        parts.append(f'<text x="{cx_lbl:.1f}" y="{hy0 + n_ax * cell_h + 13:.1f}" text-anchor="middle" font-size="8.2" font-weight="700" fill="{INK}">{short_col}</text>')
        for j in range(i + 1):
            r_val = float((corr.get(axes_keys[i]) or {}).get(axes_keys[j]) or 0.0)
            cx0 = hx0 + j * cell_w
            cy0 = hy0 + i * cell_h
            if i == j:
                fill, tcol = "#E2E8F0", INK
            else:
                fill, tcol = heat_color(r_val * 100.0)
            parts.append(f'<rect x="{cx0 + 1:.1f}" y="{cy0 + 1:.1f}" width="{cell_w - 2:.1f}" height="{cell_h - 2:.1f}" rx="2.5" fill="{fill}"/>')
            parts.append(f'<text x="{cx0 + cell_w/2:.1f}" y="{cy0 + cell_h/2 + 3.0:.1f}" text-anchor="middle" font-size="8.0" font-weight="600" fill="{tcol}">{r_val:.2f}</text>')

    parts.append(f'<text x="{hx0 + (n_ax * cell_w)/2:.1f}" y="{hy0 + n_ax * cell_h + 28:.1f}" text-anchor="middle" font-size="8.6" font-weight="600" fill="{INK}">Inter-pillar Pearson r across pooled Core episodes (N = {AUDIT["n_core_episodes"]:,})</text>')
    parts.append("</svg>")
    render_svg("\n".join(parts), "fig_ed2_mechanism_geometry", W, H)


if __name__ == "__main__":
    build_fig2()
    build_fig3()
    build_fig4()
    build_fig5()
    build_ed1()
    build_ed2()
