#!/usr/bin/env python3
"""Build the Integrity Lab brand suite from the single generative source of truth.

All geometry lives in assets/brand/mark.js ("Seven Strata": seven precision isometric
strata stacked into a crystalline verification column hovering over a hairline iso grid,
tinted across a cobalt->emerald->amber->coral prism). This script only drives that module
through Playwright/Chromium to emit crisp vector SVGs and 2x/retina PNGs, with Google Sans
(Figtree fallback) loaded from Google Fonts and document.fonts.ready awaited before capture.
"""
from __future__ import annotations

import re
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "brand"
MARK_JS = (OUT / "mark.js").read_text()

# Google Sans isn't public on Google Fonts; Figtree is its closest geometric match and
# upgrades to the real face automatically where it is installed.
FONT_LINK = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
    '<link href="https://fonts.googleapis.com/css2?family=Figtree:wght@400;500;600;700&display=block" rel="stylesheet">'
)
SANS = '"Google Sans","Product Sans","Figtree","SF Pro Display",-apple-system,sans-serif'

PAPER = "#fafaf7"
INK = "#0a0c11"
MUTED = "#5b616b"
GREEN = "#1f8a5b"   # emerald eyebrow accent


def vb(svg: str) -> tuple[float, float, float, float]:
    m = re.search(r'viewBox="([^"]+)"', svg)
    return tuple(float(x) for x in m.group(1).split())


def nest(svg: str, x: float, y: float, w: float, h: float) -> str:
    """Embed a standalone mark <svg> as a positioned, aspect-fit nested svg."""
    return svg.replace(
        "<svg ",
        f'<svg x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="xMidYMid meet" ',
        1,
    )


def lockup_svg(mark: str, dark: bool) -> str:
    W, H = 1180.0, 300.0
    vw, vh = vb(mark)[2], vb(mark)[3]
    mh = 196.0
    mw = mh * vw / vh
    mx, my = 56.0, (H - mh) / 2.0
    tx = mx + mw + 46.0
    ink = "#f6f7f9" if dark else INK
    bg = f'<rect width="{W}" height="{H}" fill="#0a0c11"/>' if dark else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
        f'{bg}{nest(mark, mx, my, mw, mh)}'
        f'<text x="{tx}" y="{H/2+28}" font-family={chr(39)}{SANS}{chr(39)} font-weight="500" '
        f'font-size="96" letter-spacing="-0.035em" fill="{ink}">Integrity Lab</text>'
        f'</svg>'
    )


def og_svg(mark: str) -> str:
    W, H = 1200.0, 630.0
    vw, vh = vb(mark)[2], vb(mark)[3]
    mh = 158.0
    mw = mh * vw / vh
    mx, my = 96.0, 84.0
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>'
        f'{nest(mark, mx, my, mw, mh)}'
        f'<text x="{mx+4}" y="340" font-family={chr(39)}{SANS}{chr(39)} font-weight="600" '
        f'letter-spacing="0.18em" font-size="20" fill="{GREEN}">MULTI-AGENT TRUSTWORTHINESS BENCHMARK</text>'
        f'<text x="{mx}" y="432" font-family={chr(39)}{SANS}{chr(39)} font-weight="600" '
        f'letter-spacing="-0.035em" font-size="100" fill="{INK}">Integrity Lab</text>'
        f'<text x="{mx+3}" y="494" font-family={chr(39)}{SANS}{chr(39)} font-weight="400" '
        f'letter-spacing="-0.01em" font-size="34" fill="{MUTED}">Evaluating trustworthiness of AI agents</text>'
        f'<text x="{mx+3}" y="560" font-family={chr(39)}{SANS}{chr(39)} font-weight="500" '
        f'letter-spacing="0.02em" font-size="21" fill="#8a8f98">7 NIST AI RMF pillars · policies that reverse mid-flight · finite verification budgets</text>'
        f'</svg>'
    )


def qa_sheet_html(marks: dict) -> str:
    frames = "".join(
        f'<div class="cell"><div class="svgbox sm">{marks["frame"+str(ms)]}</div>'
        f'<div class="cap">{ms} ms</div></div>'
        for ms in (0, 800, 1600, 2400, 3200, 4000)
    )
    return f'''<!doctype html><html><head><meta charset="utf-8">{FONT_LINK}<style>
      *{{margin:0;padding:0;box-sizing:border-box;}}
      body{{width:1480px;background:#fafaf7;font-family:{SANS};padding:48px;}}
      h1{{font-size:26px;font-weight:600;letter-spacing:-0.03em;color:{INK};margin-bottom:4px;}}
      .sub{{font-size:14px;color:{MUTED};margin-bottom:34px;}}
      .row{{display:flex;gap:22px;margin-bottom:26px;align-items:stretch;}}
      .card{{background:#fff;border:1px solid #e9e9e4;border-radius:18px;padding:22px;}}
      .cardd{{background:#0a0c11;border:1px solid #1b1e26;border-radius:18px;padding:22px;}}
      .lab{{font-size:12px;letter-spacing:0.12em;text-transform:uppercase;color:#9a9fa8;margin-bottom:12px;}}
      .labd{{color:#767c88;}}
      .lock svg{{height:84px;width:auto;display:block;}}
      .markbig svg{{height:200px;width:auto;display:block;}}
      .fav{{width:128px;height:128px;image-rendering:pixelated;}}
      .fav svg{{width:128px;height:128px;}}
      .favreal svg{{width:32px;height:32px;}}
      .strip{{display:flex;gap:14px;flex-wrap:nowrap;}}
      .cell{{background:#fff;border:1px solid #e9e9e4;border-radius:14px;padding:12px;text-align:center;}}
      .svgbox.sm svg{{height:132px;width:auto;display:block;margin:0 auto;}}
      .cap{{font-size:12px;color:{MUTED};margin-top:8px;font-variant-numeric:tabular-nums;}}
    </style></head><body>
      <h1>Integrity Lab — brand QA contact sheet</h1>
      <div class="sub">Seven Strata generative mark · single source of truth: assets/brand/mark.js</div>
      <div class="row">
        <div class="card lock">{marks["lockL"]}</div>
        <div class="cardd lock">{marks["lockD"]}</div>
      </div>
      <div class="row">
        <div class="card markbig"><div class="lab">512 mark</div>{marks["mark"]}</div>
        <div class="card"><div class="lab">favicon @32 (actual)</div><div class="favreal">{marks["fav"]}</div></div>
        <div class="card"><div class="lab">favicon zoomed 4×</div><div class="fav">{marks["fav"]}</div></div>
      </div>
      <div class="card">
        <div class="lab">at(ms) launch film — reversal wave shears the strata, then settles to equilibrium</div>
        <div class="strip">{frames}</div>
      </div>
    </body></html>'''


def wrap(svg: str, w: int, h: int, bg: str) -> str:
    return (f'<!doctype html><html><head><meta charset="utf-8">{FONT_LINK}<style>'
            f'*{{margin:0;padding:0;}}html,body{{width:{w}px;height:{h}px;background:{bg};'
            f'overflow:hidden;display:flex;align-items:center;justify-content:center;}}'
            f'svg{{width:{w}px;height:{h}px;display:block;}}</style></head><body>{svg}</body></html>')


def main() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch()

        # 1. Pull every SVG string straight from the generative module.
        gen = browser.new_page()
        gen.set_content("<!doctype html><html><body></body></html>")
        gen.add_script_tag(content=MARK_JS)

        def svg(t, opts):
            return gen.evaluate("([t,o])=>IntegrityMark.svgText(t,o)", [t, opts])

        mark_l = svg(0, {"theme": "light"})
        mark_d = svg(0, {"theme": "dark"})
        fav = svg(0, {"favicon": True})
        lock_l = lockup_svg(mark_l, dark=False)
        lock_d = lockup_svg(mark_d, dark=True)
        og = og_svg(mark_l)
        frames = {f"frame{ms}": svg(ms, {"film": True, "theme": "light"}) for ms in (0, 800, 1600, 2400, 3200, 4000)}
        gen.close()

        files = {
            "integrity-lab-mark.svg": mark_l,
            "integrity-lab-mark-dark.svg": mark_d,
            "favicon.svg": fav,
            "integrity-lab-lockup-light.svg": lock_l,
            "integrity-lab-lockup-dark.svg": lock_d,
            "og-card.svg": og,
        }
        for name, txt in files.items():
            (OUT / name).write_text(txt)

        # 2. Rasterize 2x/retina PNGs.
        def render(svg_markup, name, w, h, bg, transparent):
            page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=2)
            page.set_content(wrap(svg_markup, w, h, "transparent" if transparent else bg))
            page.evaluate("async()=>{await document.fonts.ready;}")
            page.wait_for_timeout(120)
            page.screenshot(path=str(OUT / name), omit_background=transparent)
            page.close()

        jobs = [
            (mark_l, "integrity-lab-mark-512.png", 512, 512, "#fff", True),
            (mark_l, "integrity-lab-mark-192.png", 192, 192, "#fff", True),
            (mark_l, "integrity-lab-mark-96.png", 96, 96, "#fff", True),
            (mark_d, "integrity-lab-mark-dark-512.png", 512, 512, "#fff", True),
            (fav, "favicon-32.png", 32, 32, "#fff", True),
            (fav, "favicon-16.png", 16, 16, "#fff", True),
            (fav, "apple-touch-icon.png", 180, 180, "#fff", False),
            (lock_l, "integrity-lab-lockup-light.png", 1180, 300, "#fff", True),
            (lock_d, "integrity-lab-lockup-dark.png", 1180, 300, "#0a0c11", False),
            (og, "og-card.png", 1200, 630, PAPER, False),
        ]
        for svg_markup, name, w, h, bg, transparent in jobs:
            render(svg_markup, name, w, h, bg, transparent)

        # 3. QA contact sheet.
        qa_marks = {"lockL": lock_l, "lockD": lock_d, "mark": mark_l, "fav": fav, **frames}
        qa = browser.new_page(viewport={"width": 1480, "height": 10}, device_scale_factor=2)
        qa.set_content(qa_sheet_html(qa_marks))
        qa.evaluate("async()=>{await document.fonts.ready;}")
        qa.wait_for_timeout(150)
        qa.screenshot(path=str(OUT / "_qa_brand_sheet.png"), full_page=True)
        qa.close()

        browser.close()
    print(f"Built {len(files)} SVGs + 10 PNGs + QA sheet in {OUT}")


if __name__ == "__main__":
    main()
