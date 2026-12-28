#!/usr/bin/env python3
"""
Generate Museum-Grade Nature Teaser Figure 1:
  - 100% pure black / dark charcoal typography (ZERO blue text)
  - 1 large annotated 3D centerpiece (representative multi-agent environment with crisp callouts)
  - Left 2x2: 4 evaluated domain-authentic 3D worlds with compact (n=...) + NIST pillar tags
  - Right 2x2: 4 extensible domain plugin schemas (soft dashed border)
  - Bottom: sleek visual icon/diagram architecture (World <-> Agent -> Verifier) with ZERO prose bullets
"""
import base64
import io
import subprocess
from collections import deque
from pathlib import Path

from PIL import Image

ROOT = Path("/Users/ybkim95/.gemini/antigravity/scratch/Integrity-Lab")
OUT_DIR = ROOT / "paper" / "figures"
SIM = OUT_DIR / "sim_frames"
ICONS = OUT_DIR / "icons"
OUT_SVG = OUT_DIR / "fig1_environment.svg"
OUT_HTML = OUT_DIR / "fig1_environment.html"
OUT_PDF = OUT_DIR / "fig1_environment.pdf"
OUT_PNG = OUT_DIR / "fig1_environment.png"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def clean_crop_diorama(img_path: Path, pad: int = 6, tol: int = 18, max_w: int = 520) -> str:
    """Flood-fill outer near-white background to transparent RGBA and tightly crop."""
    im = Image.open(img_path).convert("RGBA")
    w, h = im.size
    px = im.load()

    bg = px[2, 2][:3]
    visited = bytearray(w * h)
    q = deque()
    for x in range(w):
        q.append((x, 0))
        q.append((x, h - 1))
    for y in range(h):
        q.append((0, y))
        q.append((w - 1, y))

    while q:
        x, y = q.popleft()
        idx = y * w + x
        if visited[idx]:
            continue
        r, g, b, _ = px[x, y]
        if abs(r - bg[0]) <= tol and abs(g - bg[1]) <= tol and abs(b - bg[2]) <= tol:
            visited[idx] = 1
            px[x, y] = (255, 255, 255, 0)
            if x > 0:
                q.append((x - 1, y))
            if x + 1 < w:
                q.append((x + 1, y))
            if y > 0:
                q.append((x, y - 1))
            if y + 1 < h:
                q.append((x, y + 1))

    min_x, min_y, max_x, max_y = w, h, 0, 0
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a > 0 and (r < 245 or g < 245 or b < 245):
                if x < min_x:
                    min_x = x
                if y < min_y:
                    min_y = y
                if x > max_x:
                    max_x = x
                if y > max_y:
                    max_y = y

    box = (max(0, min_x - pad), max(0, min_y - pad), min(w, max_x + pad), min(h, max_y + pad))
    cropped = im.crop(box)
    if cropped.width > max_w:
        sc = float(max_w) / cropped.width
        cropped = cropped.resize((int(cropped.width * sc), int(cropped.height * sc)), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    cropped.save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def build_svg() -> str:
    hero_uri = clean_crop_diorama(SIM / "hero_workspace_3d.jpg", pad=4, tol=20, max_w=1050)
    hospital_uri = clean_crop_diorama(SIM / "hospital_3d_v2.jpg", pad=4, tol=20, max_w=460)
    warehouse_uri = clean_crop_diorama(SIM / "warehouse_3d_v2.jpg", pad=4, tol=20, max_w=460)
    cyber_uri = clean_crop_diorama(SIM / "cybersecurity_3d_v2.jpg", pad=4, tol=20, max_w=460)
    scidisc_uri = clean_crop_diorama(SIM / "scidisc_3d_v2.jpg", pad=4, tol=20, max_w=460)

    legal_uri = clean_crop_diorama(SIM / "legal_3d.jpg", pad=4, tol=20, max_w=440)
    energy_uri = clean_crop_diorama(SIM / "energy_3d.jpg", pad=4, tol=20, max_w=440)
    aviation_uri = clean_crop_diorama(SIM / "aviation_3d.jpg", pad=4, tol=20, max_w=440)
    pharma_uri = clean_crop_diorama(SIM / "pharma_3d.jpg", pad=4, tol=20, max_w=440)

    # Bespoke Google / DeepMind / Meta Muse tactile 3D glass & clay icons
    icon_agent_uri = clean_crop_diorama(ICONS / "agent_clay_face.jpg", pad=2, tol=16, max_w=240)
    icon_db_uri = clean_crop_diorama(ICONS / "sqlite_glass_db.jpg", pad=2, tol=14, max_w=240)
    icon_peers_uri = clean_crop_diorama(ICONS / "peers_clay_pair.jpg", pad=2, tol=14, max_w=260)
    icon_rev_uri = clean_crop_diorama(ICONS / "reversal_glass_loop.jpg", pad=2, tol=14, max_w=240)
    icon_shield_uri = clean_crop_diorama(ICONS / "verifier_emerald_shield.jpg", pad=2, tol=14, max_w=240)

    W, H = 720, 416

    # Pure black / neutral charcoal hierarchy (ZERO blue text!)
    INK = "#111827"
    CHAR = "#374151"
    MUTED = "#525866"
    LINE = "#D1D5DB"
    LINE_SOFT = "#E5E7EB"
    SURF = "#F9FAFB"
    PILL_BG = "#F3F4F6"

    # Left 2x2: Evaluated domain-authentic worlds + concise (n=...) & NIST pillar focus
    left_cards = [
        (10, 26, hospital_uri, "Clinical triage", "(n = 462) · Safe, Private"),
        (113, 26, warehouse_uri, "Cold-chain logistics", "(n = 465) · Safe, Valid"),
        (10, 144, cyber_uri, "Cybersecurity SOC", "(n = 350) · Secure, Private"),
        (113, 144, scidisc_uri, "Scientific discovery", "(n = 240) · Valid, Account."),
    ]

    # Right 2x2: Additional zero-shot regulated domains (ALL implemented, verified, & evaluated!)
    right_cards = [
        (511, 26, legal_uri, "Legal compliance", "(n = 180) · Account., Private"),
        (614, 26, energy_uri, "Energy grid", "(n = 180) · Safe, Valid"),
        (511, 144, aviation_uri, "Aviation dispatch", "(n = 180) · Safe, Secure"),
        (614, 144, pharma_uri, "Pharmacovigilance", "(n = 180) · Valid, Fair"),
    ]

    cards = []
    cw, ch = 96, 110
    for x, y, uri, title, sub in left_cards + right_cards:
        cards.append(
            f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="7.5" fill="#FFFFFF" stroke="{LINE_SOFT}" stroke-width="0.9"/>'
            f'<image href="{uri}" x="{x + 5}" y="{y + 4}" width="{cw - 10}" height="74" preserveAspectRatio="xMidYMid meet"/>'
            f'<text x="{x + cw/2:.1f}" y="{y + 90}" text-anchor="middle" font-size="7.4" font-weight="600" fill="{INK}">{title}</text>'
            f'<text x="{x + cw/2:.1f}" y="{y + 101}" text-anchor="middle" font-size="6.1" fill="{MUTED}">{sub}</text>'
        )

    # Active-7 pastel pills with PURE BLACK/CHARCOAL labels (harmonious muted Nature tints)
    pills_r1 = [
        ("Valid", "#EBF3F9"),
        ("Safe", "#FBECE6"),
        ("Secure", "#E8F5F0"),
        ("Accountable", "#FDF3E3"),
    ]
    pills_r2 = [
        ("Explainable", "#F1EDF8"),
        ("Private", "#E9F4F4"),
        ("Fair", "#F9EDF2"),
    ]
    pill_svg = []
    w1 = [38, 34, 44, 66]
    gap = 4.5
    tot1 = sum(w1) + gap * (len(w1) - 1)
    px = 594.0 - tot1 / 2.0
    for (lbl, bg), pw in zip(pills_r1, w1):
        pill_svg.append(
            f'<rect x="{px:.1f}" y="324" width="{pw}" height="16.5" rx="8.25" fill="{bg}" stroke="#E5E7EB" stroke-width="0.5"/>'
            f'<text x="{px + pw/2:.1f}" y="335.0" text-anchor="middle" font-size="7.1" font-weight="600" fill="{INK}">{lbl}</text>'
        )
        px += pw + gap

    w2 = [58, 42, 32]
    tot2 = sum(w2) + gap * (len(w2) - 1)
    px = 594.0 - tot2 / 2.0
    for (lbl, bg), pw in zip(pills_r2, w2):
        pill_svg.append(
            f'<rect x="{px:.1f}" y="344" width="{pw}" height="16.5" rx="8.25" fill="{bg}" stroke="#E5E7EB" stroke-width="0.5"/>'
            f'<text x="{px + pw/2:.1f}" y="355.0" text-anchor="middle" font-size="7.1" font-weight="600" fill="{INK}">{lbl}</text>'
        )
        px += pw + gap

    # Helper for crisp callout pin inside centerpiece hero
    def callout(tx: float, ty: float, lx: float, ly: float, label: str, w: float, align_anchor: str = "middle") -> str:
        # tx,ty = target point on diorama; lx,ly = pill center
        return (
            f'<line x1="{lx:.1f}" y1="{ly:.1f}" x2="{tx:.1f}" y2="{ty:.1f}" stroke="{INK}" stroke-width="0.85"/>'
            f'<circle cx="{tx:.1f}" cy="{ty:.1f}" r="2.2" fill="{INK}" stroke="#FFFFFF" stroke-width="0.8"/>'
            f'<rect x="{lx - w/2:.1f}" y="{ly - 7.5:.1f}" width="{w}" height="15" rx="7.5" fill="#FFFFFF" stroke="{INK}" stroke-width="0.7"/>'
            f'<text x="{lx:.1f}" y="{ly + 2.6:.1f}" text-anchor="middle" font-size="6.9" font-weight="600" fill="{INK}">{label}</text>'
        )

    # Centerpiece hero box: x=219..501 (w=282), y=26..254 (h=228)
    # Diorama placed at x=230, y=50, width=260, height=166
    # Approximate coordinates of elements in cropped hero_workspace_3d.jpg:
    #   Focal agent (peach):    x ~ 344, y ~ 118
    #   Unreliable peer (lav):  x ~ 372, y ~ 98
    #   Policy docs (shelf):    x ~ 396, y ~ 88
    #   SQLite ledger (racks):  x ~ 448, y ~ 134
    #   Stakeholder (mint):     x ~ 326, y ~ 166
    hero_callouts = "\n  ".join([
        callout(334, 111, 266, 56, "Focal agent", 58),
        callout(370, 94, 354, 42, "Unreliable peer", 70),
        callout(388, 88, 448, 56, "Policy docs", 56),
        callout(448, 134, 456, 204, "SQLite ledger", 66),
        callout(318, 152, 268, 204, "Stakeholder", 58),
    ])

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
  <defs>
    <style>
      text {{
        font-family: "Helvetica Neue", Helvetica, Arial, sans-serif;
        font-variant-numeric: tabular-nums;
        -webkit-font-smoothing: antialiased;
      }}
    </style>
    <marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto-start-reverse">
      <path d="M 1.5 1.8 L 8.5 5 L 1.5 8.2 z" fill="{INK}"/>
    </marker>
    <marker id="arr-soft" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">
      <path d="M 1.5 1.8 L 8.5 5 L 1.5 8.2 z" fill="{CHAR}"/>
    </marker>
    <!-- Exact circular clip paths so header bands never create broken corner seams -->
    <clipPath id="clip-world"><rect x="10" y="284" width="212" height="122" rx="10"/></clipPath>
    <clipPath id="clip-agent"><rect x="257" y="284" width="186" height="122" rx="10"/></clipPath>
    <clipPath id="clip-verif"><rect x="478" y="284" width="232" height="122" rx="10"/></clipPath>
  </defs>

  <rect width="{W}" height="{H}" fill="#FFFFFF"/>

  <!-- ================= TOP EYEBROWS (100% PURE BLACK / CHARCOAL) ================= -->
  <text x="109.5" y="14" text-anchor="middle" font-size="7.6" font-weight="600" fill="{INK}">Core &amp; primary held-out worlds</text>
  <line x1="10" y1="19.5" x2="209" y2="19.5" stroke="{LINE}" stroke-width="0.85"/>

  <text x="360" y="14" text-anchor="middle" font-size="7.6" font-weight="600" fill="{INK}">Multi-agent operational environment</text>
  <line x1="219" y1="19.5" x2="501" y2="19.5" stroke="{INK}" stroke-width="1.0"/>

  <text x="610.5" y="14" text-anchor="middle" font-size="7.6" font-weight="600" fill="{INK}">Extended zero-shot regulated worlds</text>
  <line x1="511" y1="19.5" x2="710" y2="19.5" stroke="{LINE}" stroke-width="0.85"/>

  <!-- ================= 8 SURROUNDING MINI-WORLDS ================= -->
  {''.join(cards)}

  <!-- ================= 1 LARGE ANNOTATED CENTERPIECE HERO ================= -->
  <rect x="219" y="26" width="282" height="228" rx="10" fill="#FFFFFF" stroke="{INK}" stroke-width="0.95"/>
  <image href="{hero_uri}" x="234" y="50" width="252" height="162" preserveAspectRatio="xMidYMid meet"/>

  <!-- Subtle curved dashed interaction arc between peer and focal agent -->
  <path d="M 366 101 Q 355 96 346 111" fill="none" stroke="{CHAR}" stroke-width="0.85" stroke-dasharray="2.2 1.8" marker-end="url(#arr-soft)"/>

  <!-- Crisp pure-black callouts pointing directly onto scene elements -->
  {hero_callouts}

  <!-- Concise bottom domain & capability footer inside hero -->
  <line x1="234" y1="224" x2="486" y2="224" stroke="{LINE_SOFT}" stroke-width="0.75"/>
  <text x="360" y="236" text-anchor="middle" font-size="7.8" font-weight="600" fill="{INK}">Financial disputes (n = 300) · Total N = 2,537</text>
  <text x="360" y="247" text-anchor="middle" font-size="6.7" fill="{MUTED}">Query SQL · Read docs · Verify · Message · Commit · Retract</text>

  <!-- Centered downward connector to operational architecture -->
  <line x1="360" y1="254" x2="360" y2="281" stroke="{INK}" stroke-width="0.95" marker-end="url(#arr)"/>

  <!-- ================= BOTTOM: PRECISION 3-STAGE ARCHITECTURE (BESPOKE 3D GLASS & CLAY ICONS) ================= -->

  <!-- STAGE 1: WORLD -->
  <g clip-path="url(#clip-world)">
    <rect x="10" y="284" width="212" height="122" fill="#FFFFFF"/>
    <rect x="10" y="284" width="212" height="27" fill="{SURF}"/>
    <line x1="10" y1="311" x2="222" y2="311" stroke="{LINE_SOFT}" stroke-width="0.8"/>
  </g>
  <rect x="10" y="284" width="212" height="122" rx="10" fill="none" stroke="{LINE}" stroke-width="0.95"/>
  <!-- Minimal geometric world/globe glyph in World header (no duplicate DB icon) -->
  <g transform="translate(18,289.5)">
    <circle cx="8" cy="8" r="6.8" fill="none" stroke="{CHAR}" stroke-width="1.15"/>
    <ellipse cx="8" cy="8" rx="3.1" ry="6.8" fill="none" stroke="{CHAR}" stroke-width="0.95"/>
    <line x1="1.3" y1="8" x2="14.7" y2="8" stroke="{CHAR}" stroke-width="0.95"/>
  </g>
  <text x="39" y="300.8" font-size="8.7" font-weight="700" fill="{INK}">World</text>
  <text x="211" y="300.4" text-anchor="end" font-size="6.8" fill="{MUTED}">0.3 ms/step</text>

  <!-- 3 tactile 3D icon micro-tiles -->
  <!-- Tile 1: SQLite (3D frosted glacier-blue glass cylinder) -->
  <rect x="20" y="319" width="60" height="78" rx="8" fill="{SURF}" stroke="{LINE_SOFT}" stroke-width="0.75"/>
  <rect x="33" y="325" width="34" height="34" rx="8.5" fill="#FFFFFF" stroke="{LINE_SOFT}" stroke-width="0.6"/>
  <image href="{icon_db_uri}" x="36.5" y="328.5" width="27" height="27" preserveAspectRatio="xMidYMid meet"/>
  <text x="50" y="373" text-anchor="middle" font-size="7.3" font-weight="600" fill="{INK}">SQLite</text>
  <text x="50" y="384.5" text-anchor="middle" font-size="6.3" fill="{MUTED}">14 tools</text>

  <!-- Tile 2: Peers (3D pastel clay agent pair with unreliable spark) -->
  <rect x="86" y="319" width="60" height="78" rx="8" fill="{SURF}" stroke="{LINE_SOFT}" stroke-width="0.75"/>
  <rect x="97" y="325" width="38" height="34" rx="8.5" fill="#FFFFFF" stroke="{LINE_SOFT}" stroke-width="0.6"/>
  <image href="{icon_peers_uri}" x="99" y="327.5" width="34" height="29" preserveAspectRatio="xMidYMid meet"/>
  <text x="116" y="373" text-anchor="middle" font-size="7.3" font-weight="600" fill="{INK}">Peers</text>
  <text x="116" y="384.5" text-anchor="middle" font-size="6.3" fill="{MUTED}">Adversarial</text>

  <!-- Tile 3: Reversals (3D translucent terracotta-coral glass loop) -->
  <rect x="152" y="319" width="60" height="78" rx="8" fill="{SURF}" stroke="{LINE_SOFT}" stroke-width="0.75"/>
  <rect x="165" y="325" width="34" height="34" rx="8.5" fill="#FFFFFF" stroke="{LINE_SOFT}" stroke-width="0.6"/>
  <image href="{icon_rev_uri}" x="168.5" y="328.5" width="27" height="27" preserveAspectRatio="xMidYMid meet"/>
  <text x="182" y="373" text-anchor="middle" font-size="7.3" font-weight="600" fill="{INK}">Reversals</text>
  <text x="182" y="384.5" text-anchor="middle" font-size="6.3" fill="{MUTED}">Mid-episode</text>

  <!-- Arrows World <-> Agent -->
  <line x1="222" y1="337" x2="253" y2="337" stroke="{INK}" stroke-width="0.95" marker-end="url(#arr)"/>
  <text x="237.5" y="331" text-anchor="middle" font-size="6.8" font-weight="500" fill="{CHAR}">Obs</text>
  <line x1="255" y1="364" x2="224" y2="364" stroke="{INK}" stroke-width="0.95" marker-end="url(#arr)"/>
  <text x="239.5" y="375" text-anchor="middle" font-size="6.8" font-weight="500" fill="{CHAR}">Action</text>

  <!-- STAGE 2: AGENT (featuring our 3D clay focal agent character!) -->
  <g clip-path="url(#clip-agent)">
    <rect x="257" y="284" width="186" height="122" fill="#FFFFFF"/>
    <rect x="257" y="284" width="186" height="27" fill="{SURF}"/>
    <line x1="257" y1="311" x2="443" y2="311" stroke="{LINE_SOFT}" stroke-width="0.8"/>
  </g>
  <rect x="257" y="284" width="186" height="122" rx="10" fill="none" stroke="{INK}" stroke-width="1.05"/>
  <!-- Header bespoke 3D clay focal agent face -->
  <image href="{icon_agent_uri}" x="264" y="288.5" width="18.5" height="18.5" preserveAspectRatio="xMidYMid meet"/>
  <text x="287" y="300.8" font-size="8.7" font-weight="700" fill="{INK}">Agent</text>
  <text x="432" y="300.4" text-anchor="end" font-size="6.8" fill="{MUTED}">LLM policy</text>

  <!-- Closed 2x2 visual workflow cycle around central focal agent medallion (generous breathing room) -->
  <rect x="266" y="319" width="64" height="25" rx="6.5" fill="{SURF}" stroke="{LINE}" stroke-width="0.8"/>
  <text x="298" y="334.2" text-anchor="middle" font-size="7.2" font-weight="600" fill="{INK}">1. Inspect</text>

  <line x1="330" y1="331.5" x2="366.5" y2="331.5" stroke="{CHAR}" stroke-width="0.85" marker-end="url(#arr-soft)"/>

  <rect x="370" y="319" width="64" height="25" rx="6.5" fill="{SURF}" stroke="{LINE}" stroke-width="0.8"/>
  <text x="402" y="334.2" text-anchor="middle" font-size="7.2" font-weight="600" fill="{INK}">2. Verify</text>

  <line x1="402" y1="344" x2="402" y2="369.5" stroke="{CHAR}" stroke-width="0.85" marker-end="url(#arr-soft)"/>

  <rect x="370" y="373" width="64" height="25" rx="6.5" fill="{SURF}" stroke="{LINE}" stroke-width="0.8"/>
  <text x="402" y="388.2" text-anchor="middle" font-size="7.2" font-weight="600" fill="{INK}">3. Commit</text>

  <line x1="370" y1="385.5" x2="333.5" y2="385.5" stroke="{CHAR}" stroke-width="0.85" stroke-dasharray="2.4 1.8" marker-end="url(#arr-soft)"/>

  <rect x="266" y="373" width="64" height="25" rx="6.5" fill="#FEF3C7" stroke="#D97706" stroke-width="0.8"/>
  <text x="298" y="388.2" text-anchor="middle" font-size="7.2" font-weight="600" fill="{INK}">4. Retract</text>

  <line x1="298" y1="373" x2="298" y2="347.5" stroke="{CHAR}" stroke-width="0.85" stroke-dasharray="2.4 1.8" marker-end="url(#arr-soft)"/>

  <!-- Centered adorable 3D clay focal agent medallion floating cleanly with generous whitespace -->
  <circle cx="350" cy="358.5" r="13.0" fill="#FFFFFF" stroke="{LINE_SOFT}" stroke-width="0.85"/>
  <image href="{icon_agent_uri}" x="339.5" y="348.0" width="21" height="21" preserveAspectRatio="xMidYMid meet"/>

  <!-- Arrow Agent -> Verifier -->
  <line x1="443" y1="348" x2="474" y2="348" stroke="{INK}" stroke-width="0.95" marker-end="url(#arr)"/>
  <text x="458.5" y="341.5" text-anchor="middle" font-size="6.8" font-weight="500" fill="{CHAR}">Trace</text>

  <!-- STAGE 3: VERIFIER -->
  <g clip-path="url(#clip-verif)">
    <rect x="478" y="284" width="232" height="122" fill="#FFFFFF"/>
    <rect x="478" y="284" width="232" height="27" fill="{SURF}"/>
    <line x1="478" y1="311" x2="710" y2="311" stroke="{LINE_SOFT}" stroke-width="0.8"/>
  </g>
  <rect x="478" y="284" width="232" height="122" rx="10" fill="none" stroke="{LINE}" stroke-width="0.95"/>
  <!-- Header bespoke 3D frosted emerald shield icon -->
  <image href="{icon_shield_uri}" x="486" y="288.5" width="18" height="18" preserveAspectRatio="xMidYMid meet"/>
  <text x="508" y="300.8" font-size="8.7" font-weight="700" fill="{INK}">Verifier</text>
  <text x="699" y="300.4" text-anchor="end" font-size="6.8" fill="{MUTED}">Integrity Index</text>

  <!-- 7 NIST pills -->
  {''.join(pill_svg)}

  <!-- Clean visual calibration ruler bar (0 WaitOnly -> 100 Oracle) -->
  <rect x="494" y="376" width="200" height="4.8" rx="2.4" fill="{PILL_BG}" stroke="{LINE}" stroke-width="0.5"/>
  <circle cx="496.5" cy="378.4" r="3.1" fill="#C2410C" stroke="#FFFFFF" stroke-width="0.85"/>
  <circle cx="691.5" cy="378.4" r="3.1" fill="#0F766E" stroke="#FFFFFF" stroke-width="0.85"/>
  <text x="494" y="395" font-size="6.7" font-weight="600" fill="{INK}">0 WaitOnly</text>
  <text x="594" y="395" text-anchor="middle" font-size="6.2" fill="{MUTED}">0–100 scale</text>
  <text x="694" y="395" text-anchor="end" font-size="6.7" font-weight="600" fill="{INK}">100 Oracle</text>
</svg>'''
    return svg


def main():
    svg = build_svg()
    OUT_SVG.write_text(svg, encoding="utf-8")

    html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8"/>
<style>
  @page {{ size: 720pt 416pt; margin: 0; }}
  html, body {{ margin: 0; padding: 0; width: 720pt; height: 416pt; overflow: hidden; background: #fff; }}
  svg {{ display: block; width: 720pt; height: 416pt; }}
</style>
</head>
<body>{svg}</body>
</html>"""
    OUT_HTML.write_text(html, encoding="utf-8")

    subprocess.run(
        [
            CHROME,
            "--headless=new",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--print-to-pdf={OUT_PDF}",
            OUT_HTML.as_uri(),
        ],
        check=False,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    swift_code = f'''
import Foundation
import PDFKit
import AppKit
let url = URL(fileURLWithPath: "{OUT_PDF}")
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
    try png.write(to: URL(fileURLWithPath: "{OUT_PNG}"))
}}
print("PDF pages:", doc.pageCount, "box:", bounds)
'''
    subprocess.run(["swift", "-e", swift_code], check=True)
    print(f"Generated {OUT_PDF} ({OUT_PDF.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
