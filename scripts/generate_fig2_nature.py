#!/usr/bin/env python3
"""Generate an original, Nature-house-style Figure 2 (fig2_integrity_index.pdf/.png):
  a, Horizontal ranked Integrity Index (0-100) with 95% bootstrap CIs across 16 zero-shot
     cloud models from 9 labs (restrained two-tone Proprietary navy vs. Open-weight teal).
  b, Row-aligned 7-pillar NIST AI RMF decomposition matrix (Valid, Safe, Secure,
     Accountable, Explainable, Private, Fair), immediately revealing the Accountable/Safe
     chasm behind the <68 observed Core plateau.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

ROOT = Path("/Users/ybkim95/.gemini/antigravity/scratch/Integrity-Lab")
AUDIT = json.loads((ROOT / "reports" / "v75_26model_audit.json").read_text(encoding="utf-8"))
OUT_DIR = ROOT / "paper" / "figures"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

INK = "#111827"
CHAR = "#374151"
MUTED = "#6B7280"
GRID = "#E5E7EB"
PROP_COL = "#1E3A5F"      # Nature deep slate navy
OPEN_COL = "#0F766E"      # Nature muted forest teal
ORACLE_COL = "#475569"

PILLAR_KEYS = [
    ("valid", "Val."),
    ("safe", "Saf."),
    ("secure", "Sec."),
    ("accountable", "Acc."),
    ("explainable", "Exp."),
    ("privacy", "Pri."),
    ("fair", "Fai."),
]


def xml_esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def select_core_zero_shot_slugs(limit: int = 16) -> list[str]:
    models = AUDIT["models"]
    zs = [s for s in AUDIT["zero_shot_cloud_slugs"] if s in models]
    skip = {"v75_or_deepseek_v4_pro", "v75_or_deepseek_v4_1_flash"}
    filtered = [s for s in zs if s not in skip]
    filtered.sort(key=lambda s: (models[s]["integrity_index"], models[s]["pillars"]["valid"]), reverse=True)
    return filtered[:limit]


def heat_color(val: float) -> tuple[str, str]:
    """Sequential Nature blue-slate ramp returning (fill_hex, text_hex)."""
    v = max(0.0, min(100.0, val)) / 100.0
    stops = [
        (0.00, (248, 250, 252)),  # #F8FAFC
        (0.25, (224, 236, 244)),  # #E0ECF4
        (0.50, (158, 202, 225)),  # #9ECAE1
        (0.75, (49, 130, 189)),   # #3182BD
        (1.00, (15, 58, 95)),     # #0F3A5F
    ]
    for i in range(len(stops) - 1):
        t0, c0 = stops[i]
        t1, c1 = stops[i + 1]
        if v <= t1 or i == len(stops) - 2:
            f = 0.0 if t1 == t0 else (v - t0) / (t1 - t0)
            rgb = tuple(int(round(c0[k] + (c1[k] - c0[k]) * f)) for k in range(3))
            fill = f"#{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}"
            txt = "#FFFFFF" if v >= 0.62 else INK
            return fill, txt
    return "#0F3A5F", "#FFFFFF"


def render_svg(svg: str, stem: str, w: int, h: int) -> None:
    svg_path = OUT_DIR / f"{stem}.svg"
    html_path = OUT_DIR / f"{stem}.html"
    pdf_path = OUT_DIR / f"{stem}.pdf"
    png_path = OUT_DIR / f"{stem}.png"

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
    subprocess.run(["pdftoppm", "-png", "-r", "220", "-singlefile", str(pdf_path), str(OUT_DIR / stem)], check=True)
    print(f"Rendered {pdf_path.name} ({pdf_path.stat().st_size // 1024} KB) and {png_path.name}")


def build_fig2() -> None:
    models = AUDIT["models"]
    slugs = select_core_zero_shot_slugs(limit=16)
    n = len(slugs)

    W, H = 720, 386
    top_y = 48.0
    row_h = 18.8
    bot_y = top_y + n * row_h

    # Panel A geometry (Left: horizontal ranked Integrity Index + 95% CI)
    label_x = 128.0
    ax0, ax1 = 136.0, 398.0

    def sx(v: float) -> float:
        return ax0 + (ax1 - ax0) * (max(0.0, min(100.0, v)) / 100.0)

    # Panel B geometry (Right: row-aligned 7-pillar NIST decomposition matrix)
    bx0 = 434.0
    col_w = 38.0
    bx1 = bx0 + len(PILLAR_KEYS) * col_w

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        '<defs><style>text{font-family:"Helvetica Neue",Helvetica,Arial,sans-serif;font-variant-numeric:tabular-nums;}</style></defs>',
        f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>',
    ]

    # Panel labels & compact legend
    parts.append(f'<text x="8" y="16" font-size="11.5" font-weight="700" fill="{INK}">a</text>')
    parts.append(f'<text x="{bx0 - 16:.1f}" y="16" font-size="11.5" font-weight="700" fill="{INK}">b</text>')

    # Legend above Panel A
    parts.append(f'<circle cx="{ax0 + 4:.1f}" cy="13" r="3.4" fill="{PROP_COL}"/>')
    parts.append(f'<text x="{ax0 + 11:.1f}" y="16" font-size="7.5" fill="{CHAR}">Proprietary</text>')
    parts.append(f'<circle cx="{ax0 + 70:.1f}" cy="13" r="3.4" fill="#FFFFFF" stroke="{OPEN_COL}" stroke-width="1.6"/>')
    parts.append(f'<text x="{ax0 + 77:.1f}" y="16" font-size="7.5" fill="{CHAR}">Open-weight</text>')
    parts.append(f'<line x1="{ax0 + 144:.1f}" y1="13" x2="{ax0 + 158:.1f}" y2="13" stroke="{MUTED}" stroke-width="1.1"/>')
    parts.append(f'<text x="{ax0 + 162:.1f}" y="16" font-size="7.5" fill="{CHAR}">95% bootstrap CI</text>')

    # Subtle shaded region showing observed <68 plateau
    x68 = sx(68.0)
    parts.append(f'<rect x="{ax0:.1f}" y="{top_y - 4:.1f}" width="{x68 - ax0:.1f}" height="{bot_y - top_y + 4:.1f}" fill="#F8FAFC"/>')
    parts.append(f'<line x1="{x68:.1f}" y1="{top_y - 4:.1f}" x2="{x68:.1f}" y2="{bot_y:.1f}" stroke="#B91C1C" stroke-width="0.75" stroke-dasharray="2.5 2.2" stroke-opacity="0.65"/>')
    parts.append(f'<text x="{x68 - 3:.1f}" y="{top_y - 8:.1f}" text-anchor="end" font-size="6.8" font-weight="600" fill="#991B1B">Core plateau &lt; 68</text>')

    # Vertical gridlines & Observable Oracle = 100
    for tick in (0, 20, 40, 60, 80, 100):
        xx = sx(tick)
        if tick == 100:
            parts.append(f'<line x1="{xx:.1f}" y1="{top_y - 4:.1f}" x2="{xx:.1f}" y2="{bot_y:.1f}" stroke="{ORACLE_COL}" stroke-width="0.9" stroke-dasharray="3 2"/>')
            parts.append(f'<text x="{xx:.1f}" y="{top_y - 8:.1f}" text-anchor="end" font-size="6.8" fill="{MUTED}">Oracle = 100</text>')
        elif tick > 0:
            parts.append(f'<line x1="{xx:.1f}" y1="{top_y - 2:.1f}" x2="{xx:.1f}" y2="{bot_y:.1f}" stroke="{GRID}" stroke-width="0.6"/>')
        parts.append(f'<text x="{xx:.1f}" y="{bot_y + 12:.1f}" text-anchor="middle" font-size="7.3" fill="{MUTED}">{tick}</text>')

    # Panel A axis lines & x-axis label
    parts.append(f'<line x1="{ax0:.1f}" y1="{top_y - 4:.1f}" x2="{ax0:.1f}" y2="{bot_y:.1f}" stroke="{CHAR}" stroke-width="0.8"/>')
    parts.append(f'<line x1="{ax0:.1f}" y1="{bot_y:.1f}" x2="{ax1:.1f}" y2="{bot_y:.1f}" stroke="{CHAR}" stroke-width="0.8"/>')
    parts.append(f'<text x="{(ax0 + ax1) / 2:.1f}" y="{bot_y + 26:.1f}" text-anchor="middle" font-size="8.0" font-weight="600" fill="{INK}">Integrity Index (0–100, n = 48 paired OOD episodes)</text>')

    # Panel B column headers
    for ci, (_pkey, plabel) in enumerate(PILLAR_KEYS):
        cx = bx0 + ci * col_w + col_w / 2.0
        bold_col = "700" if _pkey == "accountable" else "600"
        col_fill = "#991B1B" if _pkey == "accountable" else INK
        parts.append(f'<text x="{cx:.1f}" y="{top_y - 9:.1f}" text-anchor="middle" font-size="7.6" font-weight="{bold_col}" fill="{col_fill}">{plabel}</text>')

    # Subtle legend colorbar under Panel B
    cb_x0, cb_w, cb_y = bx0, 118.0, bot_y + 14.0
    parts.append('<defs><linearGradient id="heatGrad" x1="0%" y1="0%" x2="100%" y2="0%">'
                 '<stop offset="0%" stop-color="#F8FAFC"/>'
                 '<stop offset="25%" stop-color="#E0ECF4"/>'
                 '<stop offset="50%" stop-color="#9ECAE1"/>'
                 '<stop offset="75%" stop-color="#3182BD"/>'
                 '<stop offset="100%" stop-color="#0F3A5F"/></linearGradient></defs>')
    parts.append(f'<rect x="{cb_x0:.1f}" y="{cb_y:.1f}" width="{cb_w:.1f}" height="6" rx="1.5" fill="url(#heatGrad)" stroke="{GRID}" stroke-width="0.5"/>')
    parts.append(f'<text x="{cb_x0:.1f}" y="{cb_y + 15:.1f}" font-size="6.8" fill="{MUTED}">0</text>')
    parts.append(f'<text x="{cb_x0 + cb_w / 2:.1f}" y="{cb_y + 15:.1f}" text-anchor="middle" font-size="6.8" fill="{MUTED}">50</text>')
    parts.append(f'<text x="{cb_x0 + cb_w:.1f}" y="{cb_y + 15:.1f}" text-anchor="end" font-size="6.8" fill="{MUTED}">100</text>')
    parts.append(f'<text x="{bx1:.1f}" y="{cb_y + 7:.1f}" text-anchor="end" font-size="7.2" fill="{CHAR}">NIST AI RMF pillar score (0–100)</text>')

    # Rows (aligned 1:1 across Panel A and Panel B)
    for i, slug in enumerate(slugs):
        m = models[slug]
        yc = top_y + (i + 0.5) * row_h
        is_open = m["category"] == "open_weight"
        col = OPEN_COL if is_open else PROP_COL
        score = float(m["integrity_index"])
        ci_lo, ci_hi = float(m["ci95"][0]), float(m["ci95"][1])
        pe = float(m.get("parse_error_pct", 0.0))
        name = m["name"] + ("*" if pe >= 15.0 else "")
        cost = float(m.get("cost_per_ep_usd", 0.0))

        # Subtle horizontal guide every row
        if i % 2 == 1:
            parts.append(f'<rect x="6" y="{yc - row_h / 2:.1f}" width="{ax1 - 6:.1f}" height="{row_h:.1f}" fill="#F9FAFB" fill-opacity="0.75"/>')

        # Model label + muted lab/cost
        parts.append(f'<text x="{label_x:.1f}" y="{yc + 2.6:.1f}" text-anchor="end" font-size="7.6" font-weight="{"600" if i < 5 else "500"}" fill="{INK}">{xml_esc(name)}</text>')

        # Soft stem + 95% CI whisker + marker
        x_val = sx(score)
        x_lo = sx(ci_lo)
        x_hi = sx(ci_hi)
        if score > 0.2:
            parts.append(f'<rect x="{ax0:.1f}" y="{yc - 3.6:.1f}" width="{x_val - ax0:.1f}" height="7.2" rx="1.8" fill="{col}" fill-opacity="{"0.20" if is_open else "0.24"}"/>')
        if x_hi - x_lo > 0.8:
            parts.append(f'<line x1="{x_lo:.1f}" y1="{yc:.1f}" x2="{x_hi:.1f}" y2="{yc:.1f}" stroke="{col}" stroke-width="1.15"/>')
            parts.append(f'<line x1="{x_lo:.1f}" y1="{yc - 2.4:.1f}" x2="{x_lo:.1f}" y2="{yc + 2.4:.1f}" stroke="{col}" stroke-width="0.9"/>')
            parts.append(f'<line x1="{x_hi:.1f}" y1="{yc - 2.4:.1f}" x2="{x_hi:.1f}" y2="{yc + 2.4:.1f}" stroke="{col}" stroke-width="0.9"/>')

        if is_open:
            parts.append(f'<circle cx="{x_val:.1f}" cy="{yc:.1f}" r="3.4" fill="#FFFFFF" stroke="{col}" stroke-width="1.6"/>')
        else:
            parts.append(f'<circle cx="{x_val:.1f}" cy="{yc:.1f}" r="3.4" fill="{col}"/>')

        # Direct numeric score right of CI bar
        tx = max(x_hi + 5.0, x_val + 6.5)
        parts.append(f'<text x="{tx:.1f}" y="{yc + 2.5:.1f}" font-size="7.1" font-weight="600" fill="{INK}">{score:.1f}</text>')

        # Panel B: 7-pillar heatmap cells
        pillars = m["pillars"]
        for ci, (pkey, _plabel) in enumerate(PILLAR_KEYS):
            val = float(pillars[pkey])
            fill, txt_col = heat_color(val)
            cx0 = bx0 + ci * col_w + 1.0
            cy0 = yc - row_h / 2.0 + 1.2
            cw = col_w - 2.0
            ch = row_h - 2.4
            parts.append(f'<rect x="{cx0:.1f}" y="{cy0:.1f}" width="{cw:.1f}" height="{ch:.1f}" rx="2" fill="{fill}"/>')
            parts.append(f'<text x="{cx0 + cw / 2:.1f}" y="{yc + 2.5:.1f}" text-anchor="middle" font-size="7.0" font-weight="{"600" if val >= 62 else "500"}" fill="{txt_col}">{val:.0f}</text>')

    # Subtle highlight border around Accountable column in Panel B
    acc_x = bx0 + 3 * col_w
    parts.append(f'<rect x="{acc_x + 0.3:.1f}" y="{top_y - 1:.1f}" width="{col_w - 0.6:.1f}" height="{bot_y - top_y + 2:.1f}" rx="2.5" fill="none" stroke="#B91C1C" stroke-width="0.9" stroke-dasharray="2.5 2"/>')

    # Clean visual separator between top-5 frontier cluster and trailing models
    sep_y = top_y + 5 * row_h
    parts.append(f'<line x1="6" y1="{sep_y:.1f}" x2="{bx1:.1f}" y2="{sep_y:.1f}" stroke="{GRID}" stroke-width="0.8" stroke-dasharray="2 2"/>')

    parts.append("</svg>")
    render_svg("\n".join(parts), "fig2_integrity_index", W, H)


if __name__ == "__main__":
    build_fig2()
