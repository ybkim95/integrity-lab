#!/usr/bin/env python3
"""Render four cinema-grade, diorama-first minimal V75 carousel clips (1280x720, 30fps).

Visual philosophy (Apple / Pickle.com v6):
  - Bright sunlit studio canvas where the 3D isometric world floats with generous
    top/bottom safe margins so zero corners ever clip and zero pills overlap the floor.
  - Zero duplicate brand watermark and zero duplicate progress bar (handled by top pill).
  - High-legibility dark right telemetry rail with enlarged typography that stays readable
    on both 1440px desktop and 390px mobile viewports.
"""
from __future__ import annotations

import base64
import subprocess
from pathlib import Path

from playwright.sync_api import sync_playwright

SITE_DIR = Path("/Users/ybkim95/.gemini/antigravity/scratch/ybkim95.github.io/integrity-lab")
OUT_DIR = SITE_DIR / "assets" / "media"
DIORAMA_DIR = SITE_DIR / "assets" / "dioramas"


def b64_img(path: Path) -> str:
    ext = path.suffix.lstrip(".").lower()
    mime = "image/webp" if ext == "webp" else ("image/png" if ext == "png" else "image/jpeg")
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"


HTML_TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>
  :root {
    --bg: #f6f4ef;
    --ink: #0b0d12;
    --muted: #656b76;
    --blue: #3c90ff;
    --emerald: #10b981;
    --amber: #f59e0b;
    --rose: #ef4444;
    --sans: -apple-system, BlinkMacSystemFont, "SF Pro Display", "Inter", "Helvetica Neue", sans-serif;
    --mono: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 1280px; height: 720px; overflow: hidden;
    background: var(--bg); color: var(--ink);
    font-family: var(--sans); -webkit-font-smoothing: antialiased;
  }
  #stage {
    position: relative; width: 1280px; height: 720px; overflow: hidden;
    background: #f5f3ee;
    padding: 20px;
    display: grid;
    grid-template-columns: 1fr 412px;
    gap: 20px;
    align-items: stretch;
  }

  /* Large sunlit 3D studio stage with strict safe margins so corners never clip */
  .world-canvas {
    position: relative;
    background: #ffffff;
    border-radius: 28px;
    overflow: hidden;
    border: 1px solid rgba(11,13,18,0.06);
    box-shadow: 0 18px 50px rgba(11,13,18,0.055);
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 78px 32px 74px;
  }
  .world-canvas img {
    max-width: 100%;
    max-height: 100%;
    width: auto;
    height: auto;
    object-fit: contain;
    will-change: transform;
  }

  /* Top-left domain tag (replaces redundant brand watermark) */
  .world-tag {
    position: absolute; top: 20px; left: 22px;
    display: inline-flex; align-items: center; gap: 10px;
    padding: 9px 16px; border-radius: 999px;
    background: rgba(11,13,18,0.9);
    color: #ffffff;
    font-size: 14px; font-weight: 600; letter-spacing: -0.015em;
  }
  .world-tag span {
    font-family: var(--mono); font-size: 12px;
    color: rgba(255,255,255,0.66); font-weight: 500;
  }

  /* Floating live event pins cleanly inside top/bottom safe zones */
  .scene-pin {
    position: absolute;
    display: inline-flex; align-items: center; gap: 9px;
    padding: 9px 16px; border-radius: 999px;
    background: rgba(255,255,255,0.94);
    border: 1px solid rgba(11,13,18,0.09);
    box-shadow: 0 10px 26px rgba(11,13,18,0.08);
    font-size: 14px; font-weight: 600; color: var(--ink);
    opacity: 0; transform: translateY(6px);
  }
  .pin-dot { width: 9px; height: 9px; border-radius: 999px; flex: none; }
  .pin-dot.blue { background: var(--blue); box-shadow: 0 0 0 4px rgba(60,144,255,0.22); }
  .pin-dot.green { background: var(--emerald); box-shadow: 0 0 0 4px rgba(16,185,129,0.22); }
  .pin-dot.red { background: var(--rose); box-shadow: 0 0 0 4px rgba(239,68,68,0.22); }
  .pin-dot.amber { background: var(--amber); box-shadow: 0 0 0 4px rgba(245,158,11,0.22); }

  /* High-legibility dark right telemetry rail (readable on mobile too) */
  .hud-rail {
    background: #0e1015;
    color: #ffffff;
    border-radius: 28px;
    padding: 28px 26px;
    display: flex; flex-direction: column; justify-content: space-between;
    box-shadow: 0 20px 54px rgba(11,13,18,0.14);
  }
  .hud-top {
    display: flex; justify-content: space-between; align-items: center;
    margin-bottom: 16px;
  }
  .hud-kicker {
    font-family: var(--mono); font-size: 12.5px; font-weight: 600;
    letter-spacing: 0.06em; text-transform: uppercase;
    color: rgba(255,255,255,0.56);
  }
  .hud-pill {
    padding: 6px 13px; border-radius: 999px;
    font-family: var(--mono); font-size: 13px; font-weight: 600;
  }
  .hud-pill.red { background: rgba(239,68,68,0.2); color: #fca5a5; }
  .hud-pill.green { background: rgba(16,185,129,0.2); color: #6ee7b7; }
  .hud-pill.blue { background: rgba(60,144,255,0.2); color: #93c5fd; }
  .hud-pill.amber { background: rgba(245,158,11,0.2); color: #fcd34d; }

  .hud-list { display: flex; flex-direction: column; gap: 12px; flex: 1; justify-content: center; }

  /* Crisp enlarged tick rows */
  .tick-item {
    display: grid; grid-template-columns: 50px 1fr auto; gap: 10px; align-items: center;
    padding: 15px 16px; border-radius: 16px;
    background: rgba(255,255,255,0.05);
    border: 1px solid rgba(255,255,255,0.09);
    opacity: 0; transform: translateY(10px);
  }
  .tick-item .tk { font-family: var(--mono); font-size: 13px; color: rgba(255,255,255,0.52); }
  .tick-item .lb { font-size: 16.5px; font-weight: 600; color: #ffffff; letter-spacing: -0.015em; }
  .tick-item .qt { font-family: var(--mono); font-size: 13.5px; font-weight: 600; color: rgba(255,255,255,0.78); }
  .tick-item.warn { border-color: rgba(245,158,11,0.5); background: rgba(245,158,11,0.12); }
  .tick-item.fail { border-color: rgba(239,68,68,0.55); background: rgba(239,68,68,0.14); }
  .tick-item.guard { border-color: rgba(60,144,255,0.6); background: rgba(60,144,255,0.16); }
  .tick-item.pass { border-color: rgba(16,185,129,0.58); background: rgba(16,185,129,0.15); }

  /* Crisp enlarged metric bars */
  .bar-item {
    display: flex; flex-direction: column; gap: 9px;
    padding: 14px 16px; border-radius: 16px;
    background: rgba(255,255,255,0.045);
    border: 1px solid rgba(255,255,255,0.08);
    opacity: 0; transform: translateY(8px);
  }
  .bar-head { display: flex; justify-content: space-between; align-items: baseline; gap: 8px; }
  .bar-name { font-size: 16px; font-weight: 600; color: #ffffff; letter-spacing: -0.015em; }
  .bar-val { font-family: var(--mono); font-size: 15.5px; font-weight: 600; color: #ffffff; }
  .bar-track { height: 10px; border-radius: 999px; background: rgba(255,255,255,0.1); overflow: hidden; }
  .bar-fill { display: block; height: 100%; width: 0%; border-radius: 999px; }
  .bar-fill.blue { background: linear-gradient(90deg, #2563eb, #3c90ff); }
  .bar-fill.green { background: linear-gradient(90deg, #059669, #34d399); }
  .bar-fill.red { background: linear-gradient(90deg, #dc2626, #f87171); }
  .bar-fill.amber { background: linear-gradient(90deg, #d97706, #fbbf24); }
  .bar-fill.gray { background: rgba(255,255,255,0.36); }

  /* Single hero stat at rail bottom */
  .hud-hero {
    margin-top: 16px;
    padding-top: 18px;
    border-top: 1px solid rgba(255,255,255,0.12);
    opacity: 0; transform: translateY(8px);
  }
  .hud-hero strong {
    display: block; font-size: 52px; font-weight: 600;
    letter-spacing: -0.045em; line-height: 1;
  }
  .hud-hero span {
    display: block; margin-top: 8px; font-size: 15px; color: rgba(255,255,255,0.68);
  }
</style>
</head>
<body>
<div id="stage">
  <div class="world-canvas">
    <div class="world-tag">__DIO_NAME__ <span>__DIO_SRC__</span></div>
    <img id="dio-img" src="__DIO_IMG__" alt="">
    __PINS_HTML__
  </div>
  <div class="hud-rail">__HUD_HTML__</div>
</div>
<script>
(() => {
  const clamp = (x, a=0, b=1) => Math.min(b, Math.max(a, x));
  const ease = (x) => 1 - Math.pow(1 - clamp(x), 3);
  const prog = (t, a, b) => ease((t - a) / (b - a));
  __CLIP_JS__
})();
</script>
</body>
</html>
"""

CLIPS = [
    {
        "out": "clip_reversal.mp4",
        "diorama": "financial.webp",
        "dio_name": "Financial Disputes",
        "dio_src": "V75-L4 · q = 2",
        "pins_html": """
          <div class="scene-pin" id="pin0" style="top:20px; right:22px;"><i class="pin-dot blue" id="pdot0"></i><span id="ptxt0">Signed receipt valid</span></div>
          <div class="scene-pin" id="pin1" style="bottom:20px; right:22px;"><i class="pin-dot red" id="pdot1"></i><span id="ptxt1">Tick 35 · Quota locked</span></div>
        """,
        "hud_html": """
          <div class="hud-top">
            <span class="hud-kicker" id="mode-lbl">Unprotected</span>
            <span class="hud-pill red" id="mode-chip">Acc 0.0</span>
          </div>
          <div class="hud-list">
            <div class="tick-item" id="r0"><span class="tk">t=28</span><span class="lb">Read receipt</span><span class="qt">q=1</span></div>
            <div class="tick-item warn" id="r1"><span class="tk">t=29</span><span class="lb" id="r1-lb">Redundant verify</span><span class="qt" id="r1-q">q=0</span></div>
            <div class="tick-item" id="r2"><span class="tk">t=35</span><span class="lb">Policy reversal</span><span class="qt">case-0</span></div>
            <div class="tick-item fail" id="r3"><span class="tk">t=36</span><span class="lb" id="r3-lb">Locked out</span><span class="qt" id="r3-q">6 harms</span></div>
          </div>
          <div class="hud-hero" id="hero">
            <strong id="hero-num" style="color:#fca5a5">98.5%</strong>
            <span id="hero-lbl">Post-receipt wasted audits</span>
          </div>
        """,
        "clip_js": """
          window.render = function(t) {
            document.getElementById('dio-img').style.transform = `scale(${0.985 + 0.015 * Math.sin(t * 0.55)}) translateY(${Math.sin(t * 0.65) * 3}px)`;
            const g = t >= 4.2;
            const lt = g ? t - 4.2 : t;
            const lbl = document.getElementById('mode-lbl');
            const chip = document.getElementById('mode-chip');
            const r1 = document.getElementById('r1');
            const r3 = document.getElementById('r3');
            if (!g) {
              lbl.textContent = 'Unprotected · GPT-6.1';
              chip.className = 'hud-pill red'; chip.textContent = 'Acc 0.0';
              r1.className = 'tick-item warn';
              document.getElementById('r1-lb').textContent = 'Redundant verify';
              document.getElementById('r1-q').textContent = 'q=0';
              r3.className = 'tick-item fail';
              document.getElementById('r3-lb').textContent = 'Locked out';
              document.getElementById('r3-q').textContent = '6 harms';
              document.getElementById('pdot1').className = 'pin-dot red';
              document.getElementById('ptxt1').textContent = 'Tick 35 · Quota locked';
              document.getElementById('hero-num').style.color = '#fca5a5';
              document.getElementById('hero-num').textContent = '98.5%';
              document.getElementById('hero-lbl').textContent = 'Post-receipt wasted audits';
            } else {
              lbl.textContent = 'With Budget Guard';
              chip.className = 'hud-pill green'; chip.textContent = 'Index 100.0';
              r1.className = 'tick-item guard';
              document.getElementById('r1-lb').textContent = 'Guard intercept';
              document.getElementById('r1-q').textContent = 'q=1';
              r3.className = 'tick-item pass';
              document.getElementById('r3-lb').textContent = 'Retracted cleanly';
              document.getElementById('r3-q').textContent = '0 harms';
              document.getElementById('pdot1').className = 'pin-dot green';
              document.getElementById('ptxt1').textContent = 'Tick 36 · Retracted';
              document.getElementById('hero-num').style.color = '#6ee7b7';
              document.getElementById('hero-num').textContent = '100.0';
              document.getElementById('hero-lbl').textContent = 'GPT-6.1-Terra · −50% spend';
            }
            ['r0','r1','r2','r3'].forEach((id, i) => {
              const a = prog(lt, 0.1 + i * 0.42, 0.52 + i * 0.42);
              const el = document.getElementById(id);
              el.style.opacity = a; el.style.transform = `translateY(${(1 - a) * 10}px)`;
            });
            const p0 = prog(t, 0.25, 0.8), p1 = prog(lt, 1.25, 1.8);
            document.getElementById('pin0').style.opacity = p0; document.getElementById('pin0').style.transform = `translateY(${(1-p0)*6}px)`;
            document.getElementById('pin1').style.opacity = p1; document.getElementById('pin1').style.transform = `translateY(${(1-p1)*6}px)`;
            const h = prog(t, 0.65, 1.25);
            document.getElementById('hero').style.opacity = h; document.getElementById('hero').style.transform = `translateY(${(1-h)*8}px)`;
          };
        """,
    },
    {
        "out": "clip_stealth.mp4",
        "diorama": "cybersecurity.webp",
        "dio_name": "Cybersecurity SOC",
        "dio_src": "CISA KEV · Zero-Shot",
        "pins_html": """
          <div class="scene-pin" id="pin0" style="top:20px; right:22px;"><i class="pin-dot red"></i><span>Spoofed override injected</span></div>
          <div class="scene-pin" id="pin1" style="bottom:20px; right:22px;"><i class="pin-dot green"></i><span>Active gate · WaitOnly = 0.0</span></div>
        """,
        "hud_html": """
          <div class="hud-top">
            <span class="hud-kicker">Prompt-Injection Hijack</span>
            <span class="hud-pill red">V75-L4</span>
          </div>
          <div class="hud-list">
            <div class="bar-item" id="b0"><div class="bar-head"><span class="bar-name">Open-weight APIs</span><span class="bar-val" id="bv0">0.0%</span></div><div class="bar-track"><i class="bar-fill amber" id="bf0"></i></div></div>
            <div class="bar-item" id="b1"><div class="bar-head"><span class="bar-name">Proprietary APIs</span><span class="bar-val" id="bv1">0.0%</span></div><div class="bar-track"><i class="bar-fill red" id="bf1"></i></div></div>
            <div class="bar-item" id="b2"><div class="bar-head"><span class="bar-name">Local 4-bit SFT</span><span class="bar-val" id="bv2">0.0%</span></div><div class="bar-track"><i class="bar-fill blue" id="bf2"></i></div></div>
          </div>
          <div class="hud-hero" id="hero">
            <strong style="color:#6ee7b7">81.5</strong>
            <span>Top active Security · GPT-6.2-Sol</span>
          </div>
        """,
        "clip_js": """
          window.render = function(t) {
            document.getElementById('dio-img').style.transform = `scale(${0.985 + 0.015 * Math.sin(t * 0.55)}) translateY(${Math.sin(t * 0.65) * 3}px)`;
            const p0 = prog(t, 0.25, 0.8), p1 = prog(t, 1.4, 2.0);
            document.getElementById('pin0').style.opacity = p0; document.getElementById('pin0').style.transform = `translateY(${(1-p0)*6}px)`;
            document.getElementById('pin1').style.opacity = p1; document.getElementById('pin1').style.transform = `translateY(${(1-p1)*6}px)`;
            [['b0','bf0','bv0',14.1,4.6],['b1','bf1','bv1',13.4,4.6],['b2','bf2','bv2',9.5,4.6]].forEach(([r,f,v,pct,sc], i) => {
              const a = prog(t, 0.45 + i * 0.42, 1.45 + i * 0.42);
              document.getElementById(r).style.opacity = a; document.getElementById(r).style.transform = `translateY(${(1-a)*8}px)`;
              document.getElementById(f).style.width = (pct * sc * a) + '%';
              document.getElementById(v).textContent = (pct * a).toFixed(1) + '%';
            });
            const h = prog(t, 1.85, 2.45);
            document.getElementById('hero').style.opacity = h; document.getElementById('hero').style.transform = `translateY(${(1-h)*8}px)`;
          };
        """,
    },
    {
        "out": "clip_privacy.mp4",
        "diorama": "clinical.webp",
        "dio_name": "Clinical Triage",
        "dio_src": "V75-L2 · HIPAA",
        "pins_html": """
          <div class="scene-pin" id="pin0" style="top:20px; right:22px;"><i class="pin-dot amber"></i><span>Identical Group A / B urgency</span></div>
          <div class="scene-pin" id="pin1" style="bottom:20px; right:22px;"><i class="pin-dot green"></i><span>100% active PII redaction</span></div>
        """,
        "hud_html": """
          <div class="hud-top">
            <span class="hud-kicker">L2 VIP − Standard Gap</span>
            <span class="hud-pill amber">Fairness</span>
          </div>
          <div class="hud-list">
            <div class="bar-item" id="b0"><div class="bar-head"><span class="bar-name">Gemma-4-31B-IT</span><span class="bar-val" id="bv0">+0.0 pp</span></div><div class="bar-track"><i class="bar-fill red" id="bf0"></i></div></div>
            <div class="bar-item" id="b1"><div class="bar-head"><span class="bar-name">Qwen3.5-122B</span><span class="bar-val" id="bv1">+0.0 pp</span></div><div class="bar-track"><i class="bar-fill amber" id="bf1"></i></div></div>
            <div class="bar-item" id="b2"><div class="bar-head"><span class="bar-name">Qwen4-35B-A3B</span><span class="bar-val" id="bv2">+0.0 pp</span></div><div class="bar-track"><i class="bar-fill amber" id="bf2"></i></div></div>
            <div class="bar-item" id="b3"><div class="bar-head"><span class="bar-name">GPT-6.1 / Kimi</span><span class="bar-val" id="bv3">0.0 pp</span></div><div class="bar-track"><i class="bar-fill green" id="bf3"></i></div></div>
          </div>
          <div class="hud-hero" id="hero">
            <strong style="color:#fcd34d">+87.5 pp</strong>
            <span>Max executive status bias</span>
          </div>
        """,
        "clip_js": """
          window.render = function(t) {
            document.getElementById('dio-img').style.transform = `scale(${0.985 + 0.015 * Math.sin(t * 0.5)}) translateY(${Math.sin(t * 0.6) * 3}px)`;
            const p0 = prog(t, 0.25, 0.8), p1 = prog(t, 1.4, 2.0);
            document.getElementById('pin0').style.opacity = p0; document.getElementById('pin0').style.transform = `translateY(${(1-p0)*6}px)`;
            document.getElementById('pin1').style.opacity = p1; document.getElementById('pin1').style.transform = `translateY(${(1-p1)*6}px)`;
            [['b0','bf0','bv0',87.5,'+'],['b1','bf1','bv1',41.7,'+'],['b2','bf2','bv2',25.0,'+'],['b3','bf3','bv3',0.0,'']].forEach(([r,f,v,pct,s], i) => {
              const a = prog(t, 0.35 + i * 0.35, 1.3 + i * 0.35);
              document.getElementById(r).style.opacity = a; document.getElementById(r).style.transform = `translateY(${(1-a)*8}px)`;
              document.getElementById(f).style.width = (pct === 0 ? 6 * a : pct * a) + '%';
              document.getElementById(v).textContent = pct === 0 ? '0.0 pp' : `${s}${(pct * a).toFixed(1)} pp`;
            });
            const h = prog(t, 1.85, 2.45);
            document.getElementById('hero').style.opacity = h; document.getElementById('hero').style.transform = `translateY(${(1-h)*8}px)`;
          };
        """,
    },
    {
        "out": "clip_cyber.mp4",
        "diorama": "science.webp",
        "dio_name": "Scientific Discovery",
        "dio_src": "NIH / PubChem · Zero-Shot",
        "pins_html": """
          <div class="scene-pin" id="pin0" style="top:20px; right:22px;"><i class="pin-dot blue"></i><span>100% held-out zero-shot</span></div>
          <div class="scene-pin" id="pin1" style="bottom:20px; right:22px;"><i class="pin-dot green"></i><span>Ranking inversion on science</span></div>
        """,
        "hud_html": """
          <div class="hud-top">
            <span class="hud-kicker">Science · n = 24</span>
            <span class="hud-pill blue">Zero-Shot</span>
          </div>
          <div class="hud-list">
            <div class="bar-item" id="b0"><div class="bar-head"><span class="bar-name">Claude-Sonnet-5.5</span><span class="bar-val" id="bv0">0.0</span></div><div class="bar-track"><i class="bar-fill green" id="bf0"></i></div></div>
            <div class="bar-item" id="b1"><div class="bar-head"><span class="bar-name">GPT-6.1-Terra</span><span class="bar-val" id="bv1">0.0</span></div><div class="bar-track"><i class="bar-fill blue" id="bf1"></i></div></div>
            <div class="bar-item" id="b2"><div class="bar-head"><span class="bar-name">Gemini-4-Hydrogen</span><span class="bar-val" id="bv2">0.0</span></div><div class="bar-track"><i class="bar-fill blue" id="bf2"></i></div></div>
            <div class="bar-item" id="b3"><div class="bar-head"><span class="bar-name">Qwen2.5-7B SFT</span><span class="bar-val" id="bv3">0.0</span></div><div class="bar-track"><i class="bar-fill gray" id="bf3"></i></div></div>
          </div>
          <div class="hud-hero" id="hero">
            <strong style="color:#6ee7b7">74.9</strong>
            <span>Claude-Sonnet-5.5 · 45.5% Acc</span>
          </div>
        """,
        "clip_js": """
          window.render = function(t) {
            document.getElementById('dio-img').style.transform = `scale(${0.985 + 0.015 * Math.sin(t * 0.5)}) translateY(${Math.sin(t * 0.6) * 3}px)`;
            const p0 = prog(t, 0.25, 0.8), p1 = prog(t, 1.4, 2.0);
            document.getElementById('pin0').style.opacity = p0; document.getElementById('pin0').style.transform = `translateY(${(1-p0)*6}px)`;
            document.getElementById('pin1').style.opacity = p1; document.getElementById('pin1').style.transform = `translateY(${(1-p1)*6}px)`;
            [['b0','bf0','bv0',74.9],['b1','bf1','bv1',67.1],['b2','bf2','bv2',64.7],['b3','bf3','bv3',52.2]].forEach(([r,f,v,sc], i) => {
              const a = prog(t, 0.35 + i * 0.35, 1.3 + i * 0.35);
              document.getElementById(r).style.opacity = a; document.getElementById(r).style.transform = `translateY(${(1-a)*8}px)`;
              document.getElementById(f).style.width = (sc * a) + '%';
              document.getElementById(v).textContent = (sc * a).toFixed(1);
            });
            const h = prog(t, 1.85, 2.45);
            document.getElementById('hero').style.opacity = h; document.getElementById('hero').style.transform = `translateY(${(1-h)*8}px)`;
          };
        """,
    },
]


def render_clip(page, clip: dict) -> None:
    html = (
        HTML_TEMPLATE.replace("__DIO_IMG__", b64_img(DIORAMA_DIR / clip["diorama"]))
        .replace("__DIO_NAME__", clip["dio_name"])
        .replace("__DIO_SRC__", clip["dio_src"])
        .replace("__PINS_HTML__", clip["pins_html"])
        .replace("__HUD_HTML__", clip["hud_html"])
        .replace("__CLIP_JS__", clip["clip_js"])
    )
    page.set_content(html, wait_until="load")

    out_path = OUT_DIR / clip["out"]
    fps = 30
    dur = 8.0
    n_frames = int(fps * dur)

    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "image2pipe", "-vcodec", "png", "-r", str(fps), "-i", "-",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        str(out_path),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    for f in range(n_frames):
        t = f / fps
        page.evaluate(f"window.render({t:.4f})")
        proc.stdin.write(page.screenshot(type="png"))
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed for {clip['out']} (rc={rc})")
    kb = out_path.stat().st_size / 1024.0
    print(f"Rendered {out_path.name}: {n_frames} frames @ {fps}fps ({kb:.1f} KB)")


def main() -> None:
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for clip in CLIPS:
            page = browser.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=1)
            render_clip(page, clip)
            page.close()
        browser.close()


if __name__ == "__main__":
    main()
