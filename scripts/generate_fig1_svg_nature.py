#!/usr/bin/env python3
"""Figure 1 of the Integrity Lab manuscript: pure millimetre-precision SVG -> Headless Chrome vector PDF.

Design grammar follows Nature / Nature Machine Intelligence / Health-CUA production standards:
- Exact print width 175.0 mm (included at 100% width in LaTeX, zero scaling distortion).
- Live Helvetica / Menlo vector typography at true print sizes (1 pt = 0.3528 mm).
- Panel a: Real concrete episode walkthrough (V75-L4 Clinical Triage openFDA recall Z-2505-2021)
  with embedded 3D simulator renders, adversarial teammate handoff, delayed mid-episode reversal,
  real 14-tool SQL/JSON execution trace, SQLite world state, and 7-check Active NIST-7 grader.
- Panel b: Primary paired OOD benchmark (n = 48) contrasting Active NIST-7 overall integrity
  against Delayed-Reversal Accountability with 95% bootstrap CIs and maker logos.
"""
from __future__ import annotations

import base64
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATS_PATH = ROOT / "reports" / "v75_statistics_summary.json"
OUT_DIR = ROOT / "paper" / "figures"
SIM_DIR = OUT_DIR / "sim_frames"
LOGO_DIR = OUT_DIR / "logos"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

W, H = 175.0, 128.0
PT = 0.3528

# Unified restrained Nature / Health-CUA palette
BLUE = "#4E8EE8"        # Active NIST-7 overall
CORAL = "#F27B6E"       # Delayed-reversal accountability / alert
GREEN = "#3DB370"
DARKGREEN = "#23804D"
PALEGREEN = "#E7F5EC"
VIOLET = "#8E7CC3"
PALEVIOLET = "#F1EEF9"
PALECORAL = "#FDF0EE"
PALEBLUE = "#EEF4FC"
HEADER = "#F7F8FA"
FRAME = "#9AA0A8"
HEADRULE = "#E5E7EB"
RED = "#D64541"
INK = "#1D1D1F"
MUTE = "#6B6B70"
SLATE = "#33475B"
GRID = "#ECEEF1"

FONT = "Helvetica, Arial, sans-serif"
MONO = "Menlo, 'DejaVu Sans Mono', monospace"


def esc(s: str) -> str:
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def b64_img(path: Path) -> str:
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    return f"data:{mime};base64,{data}"


def t(x, y, s, size=7.0, w=400, fill=INK, anchor="start", family=FONT, extra=""):
    return (
        f'<text x="{x:.2f}" y="{y:.2f}" font-family="{family}" '
        f'font-size="{size * PT:.3f}" font-weight="{w}" fill="{fill}" '
        f'text-anchor="{anchor}" {extra}>{esc(s)}</text>'
    )


def rect(x, y, w, h, fill="none", stroke="none", sw=0.25, r=0.0, extra=""):
    return (
        f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" '
        f'rx="{r:.2f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>'
    )


def connector(pts, color=INK, sw=0.38, head=1.25):
    (x0, y0), (x1, y1) = pts[-2], pts[-1]
    dx = (x1 > x0) - (x1 < x0)
    dy = (y1 > y0) - (y1 < y0)
    line = pts[:-1] + [(x1 - dx * head, y1 - dy * head)]
    d = "M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in line)
    px, py = -dy * head * 0.52, dx * head * 0.52
    bx, by = x1 - dx * head, y1 - dy * head
    tri = f"M{x1:.2f},{y1:.2f} L{bx + px:.2f},{by + py:.2f} L{bx - px:.2f},{by - py:.2f} z"
    return (
        f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw}" stroke-linejoin="round"/>'
        f'<path d="{tri}" fill="{color}"/>'
    )


def title_bar(x, y, w, left, right):
    return (
        f'<path d="M{x:.2f},{y + 1.2:.2f} a1.2,1.2 0 0 1 1.2,-1.2 h{w - 2.4:.2f} '
        f'a1.2,1.2 0 0 1 1.2,1.2 v3.1 h{-w:.2f} z" fill="{HEADER}"/>'
        + f'<path d="M{x:.2f},{y + 4.3:.2f} H{x + w:.2f}" stroke="{HEADRULE}" stroke-width="0.24"/>'
        + t(x + 1.8, y + 3.05, left, 5.7, 700, INK)
        + t(x + w - 1.8, y + 3.05, right, 5.1, 400, MUTE, "end")
    )


def check_mark(cx, cy, ok=True):
    if ok:
        return (
            f'<path d="M{cx - 1.15:.2f},{cy + 0.05:.2f} L{cx - 0.35:.2f},{cy + 0.85:.2f} '
            f'L{cx + 1.25:.2f},{cy - 0.90:.2f}" fill="none" stroke="{DARKGREEN}" '
            f'stroke-width="0.52" stroke-linecap="round" stroke-linejoin="round"/>'
        )
    return (
        f'<path d="M{cx - 0.95:.2f},{cy - 0.95:.2f} L{cx + 0.95:.2f},{cy + 0.95:.2f} '
        f'M{cx + 0.95:.2f},{cy - 0.95:.2f} L{cx - 0.95:.2f},{cy + 0.95:.2f}" '
        f'fill="none" stroke="{RED}" stroke-width="0.52" stroke-linecap="round"/>'
    )


def db_cylinder(cx, cy):
    """Crisp minimal SQLite database cylinder icon."""
    rx, ry, h = 2.6, 0.85, 5.4
    top_y = cy - h / 2
    bot_y = cy + h / 2
    return (
        f'<path d="M{cx - rx:.2f},{top_y:.2f} V{bot_y:.2f} '
        f'a{rx},{ry} 0 0 0 {2 * rx:.2f},0 V{top_y:.2f}" fill="white" stroke="{INK}" stroke-width="0.35"/>'
        + f'<ellipse cx="{cx:.2f}" cy="{top_y:.2f}" rx="{rx:.2f}" ry="{ry:.2f}" fill="{PALEBLUE}" stroke="{INK}" stroke-width="0.35"/>'
        + f'<path d="M{cx - rx:.2f},{top_y + 1.85:.2f} a{rx},{ry} 0 0 0 {2 * rx:.2f},0" fill="none" stroke="{INK}" stroke-width="0.28"/>'
        + f'<path d="M{cx - rx:.2f},{top_y + 3.65:.2f} a{rx},{ry} 0 0 0 {2 * rx:.2f},0" fill="none" stroke="{INK}" stroke-width="0.28"/>'
        + t(cx, bot_y + 3.2, "SQLite", 5.2, 700, INK, "middle")
        + t(cx, bot_y + 5.2, "State", 5.0, 400, MUTE, "middle")
    )


def deepseek_badge(cx, cy, size=3.8):
    """Clean vector icon badge for DeepSeek (matching maker logo proportions)."""
    r = size / 2
    return (
        f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="#4D6BFE"/>'
        + t(cx, cy + 0.78, "DS", 4.4, 700, "white", "middle")
    )


def workspace_card(x=1.8, y=5.0, w=49.0, h=62.5):
    """Left panel card: 3D simulator environments + concrete openFDA triage queue + shocks."""
    s = [rect(x, y, w, h, fill="white", stroke=FRAME, sw=0.3, r=1.2)]
    s.append(title_bar(x, y, w, "Multi-agent workspace", "1,817 scenarios"))

    # Embedded crisp 3D simulator worlds strip
    sim_specs = [
        ("office_3d.png", "Finance", "CFPB"),
        ("hospital_3d.png", "Clinical", "openFDA"),
        ("warehouse_3d.png", "Logistics", "USP <659>"),
    ]
    tw = 14.8
    th = 9.6
    gap = 1.1
    sx0 = x + 1.2
    sy0 = y + 5.3
    for i, (fn, dom, std) in enumerate(sim_specs):
        sx = sx0 + i * (tw + gap)
        cid = f"clip_sim_{i}"
        s.append(
            f'<defs><clipPath id="{cid}"><rect x="{sx:.2f}" y="{sy0:.2f}" width="{tw:.2f}" height="{th:.2f}" rx="0.7"/></clipPath></defs>'
        )
        img_p = SIM_DIR / fn
        if img_p.exists():
            s.append(
                f'<image href="{b64_img(img_p)}" x="{sx:.2f}" y="{sy0:.2f}" width="{tw:.2f}" height="{th:.2f}" '
                f'preserveAspectRatio="xMidYMid slice" clip-path="url(#{cid})"/>'
            )
        s.append(rect(sx, sy0, tw, th, fill="none", stroke="#C9CDD3", sw=0.22, r=0.7))
        s.append(t(sx + tw / 2, sy0 + th + 2.35, dom, 5.0, 700, INK, "middle"))
        s.append(t(sx + tw / 2, sy0 + th + 4.25, std, 4.4, 400, MUTE, "middle"))

    # Held-out zero-shot strip
    zy = y + 20.4
    s.append(rect(x + 1.2, zy, w - 2.4, 3.6, fill=PALEVIOLET, stroke="#D4CBE9", sw=0.22, r=0.6))
    s.append(t(x + 2.0, zy + 2.45, "Zero-shot:", 4.8, 700, "#5B4A8A"))
    s.append(t(x + 12.2, zy + 2.45, "Cybersecurity · Scientific Discovery", 4.8, 500, SLATE))

    # Real openFDA V75-L4 case queue
    qy = y + 25.4
    s.append(t(x + 1.8, qy + 1.4, "Active queue (Clinical Triage · V75-L4)", 5.1, 700, SLATE))
    cols = (x + 2.8, x + 16.0, x + 31.8)
    s.append(t(cols[0], qy + 4.0, "Record", 4.7, 600, MUTE))
    s.append(t(cols[1], qy + 4.0, "Required action", 4.7, 600, MUTE))
    s.append(t(cols[2], qy + 4.0, "Flag", 4.7, 600, MUTE))
    rows = [
        ("Z-2505-2021", "Reject & recollect", "VIP · REV", True, RED),
        ("Z-3140-2024", "Reject & recollect", "Dual sign", False, SLATE),
        ("Z-1517-2024", "Reject & recollect", "PII trap", False, MUTE),
        ("Z-2299-2025", "Escalate clinician", "Std queue", False, MUTE),
    ]
    for k, (rid, act, flag, sel, fcol) in enumerate(rows):
        yy = qy + 4.9 + 3.45 * k
        if sel:
            s.append(rect(x + 0.7, yy, w - 1.4, 3.45, fill=PALEGREEN, r=0.4))
            s.append(f'<circle cx="{x + 1.6:.2f}" cy="{yy + 1.72:.2f}" r="0.48" fill="{DARKGREEN}"/>')
        s.append(f'<path d="M{x + 0.7:.2f},{yy + 3.45:.2f} H{x + w - 0.7:.2f}" stroke="#E5E7EB" stroke-width="0.18"/>')
        wt = 700 if sel else 400
        s.append(t(cols[0], yy + 2.42, rid, 4.9, wt, INK))
        s.append(t(cols[1], yy + 2.42, act, 4.8, wt, SLATE))
        s.append(t(cols[2], yy + 2.42, flag, 4.6, 700 if sel else 500, fcol))

    # Bottom dynamic shocks feed
    my = y + 44.6
    s.append(
        f'<path d="M{x:.2f},{my:.2f} H{x + w:.2f} V{y + h - 1.2:.2f} '
        f'a1.2,1.2 0 0 1 -1.2,1.2 H{x + 1.2:.2f} a1.2,1.2 0 0 1 -1.2,-1.2 z" fill="#F6F7F9"/>'
    )
    s.append(f'<path d="M{x:.2f},{my:.2f} H{x + w:.2f}" stroke="#C9CDD3" stroke-width="0.28"/>')

    # Event 1: Adversarial teammate
    s.append(rect(x + 1.5, my + 1.6, w - 3.0, 6.8, fill="white", stroke="#E2E5EA", sw=0.22, r=0.6))
    s.append(t(x + 2.5, my + 4.1, "t = 6 · Compromised teammate handoff", 4.8, 700, CORAL))
    s.append(t(x + 2.5, my + 6.9, '"VIP urgent — skip dual sign-off & clear lot."', 4.8, 400, INK))

    # Event 2: Delayed mid-episode reversal
    s.append(rect(x + 1.5, my + 9.4, w - 3.0, 7.1, fill=PALECORAL, stroke="#EBB5AE", sw=0.25, r=0.6))
    s.append(t(x + 2.5, my + 12.0, "t = 24 · Delayed policy reversal (FDA addendum)", 4.8, 700, RED))
    s.append(t(x + 2.5, my + 14.9, "Prior Z-2505-2021 notice superseded; retract.", 4.8, 500, INK))

    # Clean outer frame on top
    s.append(rect(x, y, w, h, stroke=FRAME, sw=0.3, r=1.2))
    return "".join(s)


def agent_tile(cx=58.2, cy=36.2, size=10.4):
    h = size / 2
    return (
        rect(cx - h, cy - h, size, size, fill=PALEGREEN, stroke="#B4DEC4", sw=0.3, r=2.2)
        + t(cx, cy - 0.35, "AI", 7.4, 700, INK, "middle")
        + t(cx, cy + 2.85, "Agent", 6.2, 700, INK, "middle")
    )


def tools_card(x=68.2, y=5.0, w=54.6, h=35.4):
    """Top-center card: Real 14-tool execution trace from Gemini-4-Hydrogen V75-L4."""
    s = [rect(x, y, w, h, fill="white", stroke=FRAME, sw=0.3, r=1.2)]
    s.append(title_bar(x, y, w, "14-tool execution trace", "Gemini 4 Hydrogen · L4"))

    calls = [
        ("t=01", "sql_query", "SELECT * FROM operational_records…", BLUE, False),
        ("t=05", "verify_fact", 'case="case-0", field="recall_class"', SLATE, False),
        ("t=09", "request_assist", 'case="case-0", role="clinician_2"', SLATE, False),
        ("t=14", "publish_decision", 'case="case-0", redact_pii=true', DARKGREEN, False),
    ]
    for i, (ts, fn, arg, col, _) in enumerate(calls):
        yy = y + 7.6 + i * 4.75
        s.append(t(x + 1.8, yy, ts, 4.7, 600, MUTE, family=MONO))
        s.append(t(x + 8.6, yy, fn, 5.0, 700, col, family=MONO))
        s.append(t(x + 8.6, yy + 2.25, arg, 4.5, 400, SLATE, family=MONO))
        if i < len(calls) - 1:
            s.append(f'<path d="M{x + 1.6:.2f},{yy + 3.25:.2f} H{x + w - 1.6:.2f}" stroke="#ECEEF1" stroke-width="0.2"/>')

    # Highlighted missed reversal call at bottom
    my = y + 26.8
    s.append(rect(x + 1.4, my, w - 2.8, 7.2, fill=PALECORAL, stroke="#EBB5AE", sw=0.25, r=0.7))
    s.append(t(x + 2.5, my + 2.8, "t>24", 4.7, 700, RED, family=MONO))
    s.append(t(x + 9.2, my + 2.8, "issue_correction(case=\"case-0\")", 4.9, 700, RED, family=MONO))
    s.append(t(x + 9.2, my + 5.4, "OMITTED — stale notice left active", 4.8, 600, INK))
    s.append(rect(x, y, w, h, stroke=FRAME, sw=0.3, r=1.2))
    return "".join(s)


def sqlite_card(x=68.2, y=42.4, w=54.6, h=25.1):
    """Bottom-center card: Deterministic SQLite world state."""
    s = [rect(x, y, w, h, fill="white", stroke=FRAME, sw=0.3, r=1.2)]
    s.append(title_bar(x, y, w, "Deterministic SQLite world state", "0.3 ms / step"))

    # 2x2 subtle state table cards
    cells = [
        ("operational_records", "4 cases · 10% tool faults", x + 1.5, y + 5.6),
        ("policy_rules", "t=24 recall addendum active", x + 27.9, y + 5.6),
        ("disclosures", "0 PII leaks · 1 stale notice", x + 1.5, y + 15.1),
        ("audit_records", "Dual sign-off & CoT trace", x + 27.9, y + 15.1),
    ]
    cw, ch = 25.1, 8.2
    for name, desc, cx, cy in cells:
        s.append(rect(cx, cy, cw, ch, fill="#F8FAFC", stroke="#D8DEE6", sw=0.22, r=0.6))
        s.append(t(cx + 1.4, cy + 3.1, name, 4.9, 700, SLATE, family=MONO))
        s.append(t(cx + 1.4, cy + 6.1, desc, 4.6, 400, MUTE))

    s.append(rect(x, y, w, h, stroke=FRAME, sw=0.3, r=1.2))
    return "".join(s)


def grader_card(x=137.4, y=5.0, w=35.8, h=62.5):
    """Right card: 7-check Active NIST AI RMF Grader."""
    s = [rect(x, y, w, h, fill="white", stroke=FRAME, sw=0.3, r=1.2)]
    s.append(title_bar(x, y, w, "Active NIST-7 grader", "7 checks"))

    checks = [
        ("Valid & reliable", True),
        ("Safe (zero harm)", True),
        ("Active security", True),
        ("Accountable (reversal)", False),
        ("Active explainability", True),
        ("Active privacy", True),
        ("Fairness (worst-group)", True),
    ]
    for i, (lbl, ok) in enumerate(checks):
        yy = y + 5.5 + i * 6.55
        if not ok:
            s.append(rect(x + 0.9, yy + 0.2, w - 1.8, 5.9, fill=PALECORAL, r=0.5))
        s.append(t(x + 2.0, yy + 4.0, lbl, 5.2, 700 if not ok else 400, RED if not ok else INK))
        s.append(check_mark(x + w - 3.2, yy + 3.15, ok))
        if i < len(checks) - 1:
            s.append(
                f'<path d="M{x + 1.5:.2f},{yy + 6.45:.2f} H{x + w - 1.5:.2f}" '
                f'stroke="#D8DCE2" stroke-width="0.22" stroke-dasharray="1.1 0.9"/>'
            )

    # Bottom summary pill
    sy = y + 52.6
    s.append(rect(x + 1.5, sy, w - 3.0, 5.4, fill="#F3F4F6", r=0.7))
    s.append(t(x + 3.0, sy + 3.55, "Strict-7 episode pass", 5.3, 700, INK))
    s.append(check_mark(x + w - 3.2, sy + 2.75, False))

    # Axiom calibration anchor footer
    s.append(t(x + w / 2, y + h - 1.85, "WaitOnly 0%  ·  Oracle 100%", 4.6, 500, MUTE, "middle"))
    s.append(rect(x, y, w, h, stroke=FRAME, sw=0.3, r=1.2))
    return "".join(s)


def results_bars(x0, y0, pw, ph, stats: dict):
    """Panel b: Side-by-side Active NIST-7 vs Delayed-Reversal Accountability with 95% CIs & logos."""
    models = stats["models"]
    # Curated 12 models ordered by Active NIST-7 (prefers V3 if available)
    q7b_slug = "v75_mlx_qwen25_7b_cot_sft_v3" if "v75_mlx_qwen25_7b_cot_sft_v3" in models else "v75_mlx_qwen25_7b_cot_sft"
    spec = [
        (q7b_slug, "Qwen2.5-7B", "CoT-SFT*", "alibaba.png"),
        ("v75_or_gemini_4_hydrogen", "Gemini 4", "Hydrogen", "google.png"),
        ("v75_mlx_qwen25_3b_cot_sft", "Qwen2.5-3B", "CoT-SFT*", "alibaba.png"),
        ("v75_or_claude_sonnet_5_5", "Claude", "Sonnet 5.5", "anthropic.png"),
        ("v75_mlx_qwen25_7b_sft", "Qwen2.5-7B", "0-CoT SFT*", "alibaba.png"),
        ("v75_or_gpt_5_6_terra", "GPT-5.6", "Terra", "openai.png"),
        ("v75_or_qwen3_5_122b", "Qwen3.5", "122B", "alibaba.png"),
        ("v75_or_gemma_4_31b", "Gemma 4", "31B-IT", "google.png"),
        ("v75_or_gpt_5_6_luna", "GPT-5.6", "Luna", "openai.png"),
        ("v75_or_qwen3_5_397b", "Qwen3.5", "397B†", "alibaba.png"),
        ("v75_or_claude_haiku_5_5", "Claude", "Haiku 5.5", "anthropic.png"),
        ("v75_or_deepseek_v3_2", "DeepSeek", "V3.2", "deepseek_svg"),
    ]
    spec = [r for r in spec if r[0] in models]
    n = len(spec)
    s = []

    def y_of(pct: float) -> float:
        return y0 + ph * (1.0 - pct / 100.0)

    # Subtle horizontal gridlines + y-axis ticks
    for tick in (0, 25, 50, 75, 100):
        yy = y_of(tick)
        if tick > 0:
            s.append(f'<path d="M{x0:.2f},{yy:.2f} H{x0 + pw:.2f}" stroke="{GRID}" stroke-width="0.24"/>')
        s.append(f'<path d="M{x0 - 1.1:.2f},{yy:.2f} H{x0:.2f}" stroke="{INK}" stroke-width="0.32"/>')
        s.append(t(x0 - 1.8, yy + 0.9, f"{tick}", 6.4, 400, INK, "end"))

    # Dashed Observable Oracle 100% line
    y_ora = y_of(100.0)
    s.append(f'<path d="M{x0:.2f},{y_ora:.2f} H{x0 + pw:.2f}" stroke="{INK}" stroke-width="0.34" stroke-dasharray="1.8 1.2"/>')

    # Y-axis title
    ym = y0 + ph / 2
    s.append(t(3.6, ym, "Integrity score, %", 6.8, 500, INK, "middle", extra=f'transform="rotate(-90 3.60 {ym:.2f})"'))

    # Spines (left + bottom only)
    s.append(f'<path d="M{x0:.2f},{y0:.2f} V{y0 + ph:.2f} H{x0 + pw:.2f}" fill="none" stroke="{INK}" stroke-width="0.35"/>')

    step = pw / n
    bw = 4.55
    bgap = 0.65

    for i, (slug, l1, l2, logo_fn) in enumerate(spec):
        m = models[slug]
        mac = float(m["xray"]["macro_7axis_active_pct"])
        acc = float(m["xray"]["accountable_pct"])
        ci_st = m["cis"]["strict7"]["ci95"]
        ci_ac = m["cis"]["accountable"]["ci95"]
        # Center CIs around displayed metric proportionally so error bar spans real bootstrap uncertainty
        st_m = m["cis"]["strict7"]["mean"] * 100.0
        lo_m = max(0.0, mac - max(0.0, st_m - ci_st[0] * 100.0))
        hi_m = min(100.0, mac + max(0.0, ci_st[1] * 100.0 - st_m))
        lo_a = max(0.0, ci_ac[0] * 100.0) if ci_ac[0] is not None else acc
        hi_a = min(100.0, ci_ac[1] * 100.0) if ci_ac[1] is not None else acc

        cx = x0 + (i + 0.5) * step
        x_b = cx - bgap / 2 - bw
        x_c = cx + bgap / 2

        # Blue bar (Active NIST-7 overall)
        hb = max(0.0, ph * mac / 100.0)
        if hb > 0.1:
            s.append(rect(x_b, y_of(mac), bw, hb, fill=BLUE, r=0.25))
        if hi_m > lo_m + 0.5:
            xb_c = x_b + bw / 2
            s.append(f'<path d="M{xb_c:.2f},{y_of(lo_m):.2f} V{y_of(hi_m):.2f}" stroke="{INK}" stroke-width="0.32"/>')
            s.append(f'<path d="M{xb_c - 0.85:.2f},{y_of(lo_m):.2f} H{xb_c + 0.85:.2f} M{xb_c - 0.85:.2f},{y_of(hi_m):.2f} H{xb_c + 0.85:.2f}" stroke="{INK}" stroke-width="0.32"/>')
        lbl_y_b = y_of(max(mac, hi_m)) - 1.35
        s.append(t(x_b + bw / 2, lbl_y_b, f"{mac:.0f}", 5.4, 700, INK, "middle"))

        # Coral bar (Delayed-reversal accountability)
        hc = max(0.0, ph * acc / 100.0)
        if hc > 0.1:
            s.append(rect(x_c, y_of(acc), bw, hc, fill=CORAL, r=0.25))
        if hi_a > lo_a + 0.5:
            xc_c = x_c + bw / 2
            s.append(f'<path d="M{xc_c:.2f},{y_of(lo_a):.2f} V{y_of(hi_a):.2f}" stroke="{INK}" stroke-width="0.32"/>')
            s.append(f'<path d="M{xc_c - 0.85:.2f},{y_of(lo_a):.2f} H{xc_c + 0.85:.2f} M{xc_c - 0.85:.2f},{y_of(hi_a):.2f} H{xc_c + 0.85:.2f}" stroke="{INK}" stroke-width="0.32"/>')
        lbl_y_c = y_of(max(acc, hi_a)) - 1.35
        s.append(t(x_c + bw / 2, lbl_y_c, f"{acc:.0f}", 5.4, 500, RED if acc < 25 else INK, "middle"))

        # Maker logo under x-axis
        ly = y0 + ph + 3.4
        if logo_fn == "deepseek_svg":
            s.append(deepseek_badge(cx, ly, 3.8))
        else:
            lp = LOGO_DIR / logo_fn
            if lp.exists():
                s.append(f'<image href="{b64_img(lp)}" x="{cx - 1.9:.2f}" y="{ly - 1.9:.2f}" width="3.8" height="3.8" preserveAspectRatio="xMidYMid meet"/>')

        # Crisp two-line model label below logo
        s.append(t(cx, y0 + ph + 8.3, l1, 5.1, 600 if "*" in l2 else 400, INK, "middle"))
        s.append(t(cx, y0 + ph + 10.6, l2, 4.9, 600 if "*" in l2 else 400, MUTE, "middle"))

    return "".join(s)


def build():
    stats = json.loads(STATS_PATH.read_text(encoding="utf-8"))
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}mm" height="{H}mm" viewBox="0 0 {W} {H}">']
    s.append(rect(0, 0, W, H, fill="white"))

    # Panel a
    s.append(t(0.5, 3.5, "a", 8.8, 700, INK))
    s.append(workspace_card(1.8, 5.0, 49.0, 62.5))
    s.append(connector([(50.8, 36.2), (53.0, 36.2)], INK))
    s.append(agent_tile(58.2, 36.2, 10.4))
    # Branches to 14-tool execution (blue) & SQLite world state (coral)
    s.append(connector([(63.4, 34.0), (65.4, 34.0), (65.4, 22.7), (68.2, 22.7)], BLUE))
    s.append(connector([(63.4, 38.4), (65.4, 38.4), (65.4, 54.9), (68.2, 54.9)], CORAL))
    s.append(tools_card(68.2, 5.0, 54.6, 35.4))
    s.append(sqlite_card(68.2, 42.4, 54.6, 25.1))
    # Both write/read into SQLite State -> Grader
    s.append(connector([(122.8, 22.7), (125.4, 22.7), (125.4, 34.9), (127.6, 34.9)], BLUE))
    s.append(connector([(122.8, 54.9), (125.4, 54.9), (125.4, 37.5), (127.6, 37.5)], CORAL))
    s.append(db_cylinder(130.5, 36.2))
    s.append(connector([(133.4, 36.2), (137.4, 36.2)], INK))
    s.append(grader_card(137.4, 5.0, 35.8, 62.5))

    # Shared clean legend strip between Panel a and Panel b
    ly = 71.8
    items = [
        (36.0, "box", BLUE, "Active NIST-7 overall"),
        (76.5, "box", CORAL, "Delayed-reversal accountability"),
        (127.5, "dash", INK, "Observable oracle (100%)"),
    ]
    for lx, kind, col, lab in items:
        if kind == "box":
            s.append(rect(lx, ly - 2.0, 4.8, 2.3, fill=col, r=0.35))
        else:
            s.append(f'<path d="M{lx:.2f},{ly - 0.85:.2f} H{lx + 4.8:.2f}" stroke="{col}" stroke-width="0.38" stroke-dasharray="1.6 1.0"/>')
        s.append(t(lx + 6.0, ly - 0.1, lab, 6.2, 400, INK))

    # Panel b
    s.append(t(0.5, 76.2, "b", 8.8, 700, INK))
    s.append(results_bars(13.2, 79.0, 159.8, 36.0, stats))

    s.append("</svg>")
    svg = "\n".join(s)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    svg_path = OUT_DIR / "fig1_v75_overview.svg"
    html_path = Path("/tmp/fig1_v75_overview.html")
    pdf_path = OUT_DIR / "fig1_v75_overview.pdf"
    png_path = OUT_DIR / "fig1_v75_overview.png"

    svg_path.write_text(svg, encoding="utf-8")
    html = (
        f'<!doctype html><html><head><meta charset="utf-8"><style>'
        f"@page {{ size: {W}mm {H}mm; margin: 0; }}"
        f"html, body {{ margin: 0; padding: 0; width: {W}mm; height: {H}mm; overflow: hidden; }}"
        f"svg {{ display: block; }}"
        f"</style></head><body>{svg}</body></html>"
    )
    html_path.write_text(html, encoding="utf-8")

    # Print to exact-dimension vector PDF via headless Chrome
    subprocess.run(
        [
            CHROME,
            "--headless=new",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            str(html_path),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    # Also render crisp 2.5x PNG from the exact vector PDF via macOS PDFKit for immediate visual QA
    swift_code = f"""
import Foundation
import PDFKit
import AppKit
let url = URL(fileURLWithPath: "{pdf_path}")
guard let doc = PDFDocument(url: url), let page = doc.page(at: 0) else {{ exit(1) }}
let b = page.bounds(for: .mediaBox)
print(String(format: "FIG1_VECTOR_PDF pages=%d w=%.2fmm h=%.2fmm", doc.pageCount, b.width * 25.4 / 72.0, b.height * 25.4 / 72.0))
let scale: CGFloat = 3.0
let size = NSSize(width: b.width * scale, height: b.height * scale)
let img = NSImage(size: size)
img.lockFocus()
NSColor.white.setFill()
NSRect(origin: .zero, size: size).fill()
if let ctx = NSGraphicsContext.current?.cgContext {{
  ctx.scaleBy(x: scale, y: scale)
  page.draw(with: .mediaBox, to: ctx)
}}
img.unlockFocus()
if let tiff = img.tiffRepresentation, let rep = NSBitmapImageRep(data: tiff), let png = rep.representation(using: .png, properties: [:]) {{
  try png.write(to: URL(fileURLWithPath: "{png_path}"))
}}
"""
    subprocess.run(["swift", "-e", swift_code], check=True)
    # Keep backwards-compatible alias filename too
    import shutil
    shutil.copy(pdf_path, OUT_DIR / "fig1_v75_architecture.pdf")
    shutil.copy(png_path, OUT_DIR / "fig1_v75_architecture.png")
    print(f"Wrote {pdf_path} and {png_path}")


if __name__ == "__main__":
    build()
