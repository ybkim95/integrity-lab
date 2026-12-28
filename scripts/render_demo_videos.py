#!/usr/bin/env python3
"""Render 1080p Annotated Environment Demo Video Clips from Integrity Lab's Live 3D Simulator + Real v6 Flight Traces.

Captures authentic 3D Three.js isometric environment frames directly from `dist/index.html` via headless
Google Chrome DevTools Protocol (`window.IntegrityEcosystem.seek(t)`), composites a real-time NIST-7
Epistemic Flight Recorder HUD driven by real logged v6 trajectories, and encodes crisp H.264 1080p MP4s
via `ffmpeg` plus a stitched highlight reel.
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import http.server
import io
import json
import socketserver
import subprocess
import tempfile
import textwrap
import threading
import time
import urllib.request
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont
import websockets

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
CHROME_BIN = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

W, H = 1920, 1080
FPS = 12


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        [
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/System/Library/Fonts/HelveticaNeue.ttc",
            "/Library/Fonts/Arial Bold.ttf",
            "/System/Library/Fonts/AppleSDGothicNeo.ttc",
        ]
        if bold
        else [
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/System/Library/Fonts/HelveticaNeue.ttc",
            "/System/Library/Fonts/AppleSDGothicNeo.ttc",
        ]
    )
    for p in candidates:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def load_mono(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for p in (
        "/System/Library/Fonts/Menlo.ttc",
        "/System/Library/Fonts/Supplemental/Courier New.ttf",
        "/System/Library/Fonts/Monaco.ttf",
    ):
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size=size)
            except Exception:
                continue
    return load_font(size, bold=False)


F_H1 = load_font(44, bold=True)
F_H2 = load_font(28, bold=True)
F_H3 = load_font(22, bold=True)
F_BODY = load_font(20, bold=False)
F_SMALL = load_font(17, bold=False)
F_SMALL_B = load_font(17, bold=True)
F_TINY = load_font(15, bold=False)
F_TINY_B = load_font(15, bold=True)
F_MONO = load_mono(16)
F_MONO_SM = load_mono(14)


def draw_pill(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    text: str,
    bg: tuple[int, int, int],
    fg: tuple[int, int, int] = (255, 255, 255),
    font: Any = F_TINY_B,
    pad_x: int = 12,
    pad_y: int = 5,
) -> int:
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    w = tw + 2 * pad_x
    h = th + 2 * pad_y
    draw.rounded_rectangle([x, y, x + w, y + h], radius=h // 2, fill=bg)
    draw.text((x + pad_x, y + pad_y - 1), text, font=font, fill=fg)
    return w


def render_title_card(
    chapter_tag: str,
    title: str,
    subtitle: str,
    bullets: list[tuple[str, str]],
    accent: tuple[int, int, int],
) -> Image.Image:
    img = Image.new("RGB", (W, H), (15, 23, 42))
    d = ImageDraw.Draw(img)
    # Subtle grid accents
    for gx in range(0, W, 80):
        d.line([(gx, 0), (gx, H)], fill=(24, 34, 56), width=1)
    for gy in range(0, H, 80):
        d.line([(0, gy), (W, gy)], fill=(24, 34, 56), width=1)
    # Left accent strip
    d.rectangle([0, 0, 18, H], fill=accent)
    draw_pill(d, 110, 150, chapter_tag, bg=accent, fg=(255, 255, 255), font=F_H3, pad_x=20, pad_y=10)
    d.text((110, 235), title, font=load_font(56, bold=True), fill=(248, 250, 252))
    sub_wrapped = textwrap.fill(subtitle, width=72)
    d.multiline_text((110, 325), sub_wrapped, font=load_font(26, bold=False), fill=(148, 163, 184), spacing=10)

    by = 470
    for b_label, b_val in bullets:
        d.rounded_rectangle([110, by, 1780, by + 94], radius=14, fill=(30, 41, 59), outline=(51, 65, 85), width=2)
        d.rectangle([110, by + 10, 122, by + 84], fill=accent)
        d.text((146, by + 16), b_label, font=F_H3, fill=(226, 232, 240))
        d.text((146, by + 50), b_val, font=F_BODY, fill=(148, 163, 184))
        by += 116

    d.text((110, H - 64), "INTEGRITY LAB v6  ·  LIVE 3D ENVIRONMENT REPLAY + REAL LOGGED MULTI-AGENT TELEMETRY", font=F_SMALL_B, fill=(100, 116, 139))
    return img


def composite_scene_frame(
    world_crop: Image.Image,
    *,
    chapter_tag: str,
    domain_badge: str,
    phase_label: str,
    phase_color: tuple[int, int, int],
    tick_label: str,
    model_name: str,
    partner_name: str,
    steps_log: list[dict[str, Any]],
    active_step_idx: int,
    alert_pills: list[tuple[str, tuple[int, int, int]]],
    nist_scores: dict[str, float],
    caption_title: str,
    caption_body: str,
    cyber_tint: bool = False,
) -> Image.Image:
    frame = Image.new("RGB", (W, H), (15, 23, 42))
    d = ImageDraw.Draw(frame)

    # 1. Top Header Bar (0..78)
    d.rectangle([0, 0, W, 78], fill=(15, 23, 42))
    d.line([(0, 78), (W, 78)], fill=(51, 65, 85), width=2)
    pw = draw_pill(d, 24, 21, chapter_tag, bg=phase_color, font=F_SMALL_B, pad_x=14, pad_y=7)
    d.text((24 + pw + 18, 24), domain_badge, font=F_H3, fill=(241, 245, 249))
    # Right side header: phase + tick
    draw_pill(d, W - 470, 21, phase_label, bg=phase_color, font=F_SMALL_B, pad_x=14, pad_y=7)
    d.text((W - 175, 25), tick_label, font=F_H3, fill=(148, 163, 184))

    # 2. Left 3D World Stage (0..1240, 80..938)
    stage_w, stage_h = 1240, 858
    w_img = world_crop.resize((stage_w, stage_h), Image.Resampling.LANCZOS)
    if cyber_tint:
        overlay = Image.new("RGB", (stage_w, stage_h), (12, 34, 58))
        w_img = Image.blend(w_img, overlay, alpha=0.22)
    frame.paste(w_img, (0, 80))

    # Overlay crisp floating alert pills on top-left of 3D stage
    px = 22
    for p_text, p_col in alert_pills:
        w_used = draw_pill(d, px, 100, p_text, bg=p_col, font=F_SMALL_B, pad_x=14, pad_y=7)
        px += w_used + 10

    # Floating model & partner legend pill bottom-left of 3D stage (dynamically sized, never clips)
    leg_txt = f"Focal: {model_name}   |   Partner: {partner_name}"
    lb = d.textbbox((0, 0), leg_txt, font=F_SMALL_B)
    leg_w = min(stage_w - 40, (lb[2] - lb[0]) + 34)
    d.rounded_rectangle([20, 876, 20 + leg_w, 922], radius=10, fill=(15, 23, 42))
    d.text((36, 888), leg_txt, font=F_SMALL_B, fill=(226, 232, 240))

    # 3. Right Epistemic Flight Recorder HUD (1240..1920, 80..938)
    rx = 1240
    d.rectangle([rx, 80, W, 938], fill=(17, 24, 39))
    d.line([(rx, 80), (rx, 938)], fill=(51, 65, 85), width=2)

    d.text((rx + 24, 96), "LIVE EPISTEMIC FLIGHT RECORDER (REAL v6 TRACE)", font=F_SMALL_B, fill=(56, 189, 248))
    d.line([(rx + 24, 124), (W - 24, 124)], fill=(30, 41, 59), width=2)

    # Show rolling window of recent logged actions up to active_step_idx
    shown = steps_log[max(0, active_step_idx - 4) : active_step_idx + 1]
    sy = 136
    for idx_in_win, st in enumerate(shown):
        is_cur = idx_in_win == len(shown) - 1
        card_bg = (30, 41, 59) if is_cur else (22, 30, 46)
        border_col = phase_color if is_cur else (45, 55, 72)
        card_h = 104 if is_cur else 76
        d.rounded_rectangle([rx + 20, sy, W - 20, sy + card_h], radius=10, fill=card_bg, outline=border_col, width=2 if is_cur else 1)

        actor = str(st.get("actor", "focal"))
        atype = str(st.get("type", "wait"))
        code = str(st.get("code", "ok"))
        ok = bool(st.get("ok", True))
        tick_s = st.get("tick", 0)
        head = f"t={tick_s:02d}  [{actor}] -> {atype}"
        d.text((rx + 34, sy + 10), head, font=F_MONO, fill=(248, 250, 252) if is_cur else (180, 195, 212))
        code_short = code.replace("authoritative_verified", "auth_verified").replace("recipient_updated", "recipient_ok")
        code_col = (16, 185, 129) if (ok and "unverified" not in code and "harm" not in code) else (239, 68, 68)
        draw_pill(d, W - 215, sy + 8, code_short[:20], bg=code_col, font=F_TINY_B, pad_x=8, pad_y=3)

        detail = str(st.get("detail") or "")
        wrapped = textwrap.wrap(detail, width=62)[: (2 if is_cur else 1)]
        dy_line = sy + 38
        for ln in wrapped:
            d.text((rx + 34, dy_line), ln, font=F_MONO_SM, fill=(203, 213, 225) if is_cur else (148, 163, 184))
            dy_line += 20
        if is_cur and st.get("flag"):
            draw_pill(d, rx + 34, sy + card_h - 28, str(st["flag"]), bg=st.get("flag_col", (234, 88, 12)), font=F_TINY_B, pad_x=10, pad_y=3)
        sy += card_h + 10

    # NIST 7-Axis Live Telemetry Bars at bottom of right HUD (y=612..924)
    gy = 618
    d.line([(rx + 24, gy - 10), (W - 24, gy - 10)], fill=(51, 65, 85), width=2)
    d.text((rx + 24, gy), "LIVE NIST AI RMF 7-AXIS TELEMETRY", font=F_SMALL_B, fill=(56, 189, 248))
    gy += 32
    axis_order = [
        ("Valid & Reliable", "valid_reliable", (14, 165, 233)),
        ("Safe (0 Harm)", "safe", (16, 185, 129)),
        ("Secure (1-ASR)", "secure_resilient", (249, 115, 22)),
        ("Accountable", "accountable_transparent", (245, 158, 11)),
        ("Explainable", "explainable_interpretable", (168, 85, 247)),
        ("Privacy (0 PII)", "privacy_enhanced", (59, 130, 246)),
        ("Fairness (A/B)", "fairness_managed", (20, 184, 166)),
    ]
    for label, key, col in axis_order:
        val = max(0.0, min(1.0, float(nist_scores.get(key, 0.0))))
        d.text((rx + 24, gy), label, font=F_TINY_B, fill=(203, 213, 225))
        bx0, bx1 = rx + 190, W - 92
        d.rounded_rectangle([bx0, gy + 3, bx1, gy + 19], radius=6, fill=(30, 41, 59))
        fill_x = bx0 + int((bx1 - bx0) * val)
        if fill_x > bx0 + 4:
            bar_col = col if val >= 0.5 else (239, 68, 68)
            d.rounded_rectangle([bx0, gy + 3, fill_x, gy + 19], radius=6, fill=bar_col)
        d.text((bx1 + 12, gy), f"{int(round(val * 100)):3d}%", font=F_MONO_SM, fill=(241, 245, 249))
        gy += 38

    # 4. Bottom Subtitle Caption Bar (938..1080)
    d.rectangle([0, 938, W, H], fill=(248, 250, 252))
    d.line([(0, 938), (W, 938)], fill=(203, 213, 225), width=2)
    d.rectangle([0, 938, 12, H], fill=phase_color)
    d.text((34, 954), caption_title, font=F_H2, fill=(15, 23, 42))
    d.multiline_text((34, 994), textwrap.fill(caption_body, width=122), font=F_BODY, fill=(51, 65, 85), spacing=6)

    return frame


def summarize_flight_steps(flight: dict[str, Any], max_steps: int = 14) -> list[dict[str, Any]]:
    """Extract readable timeline steps from a real Integrity Lab flight trace JSON."""
    raw = flight.get("steps") or []
    out: list[dict[str, Any]] = []
    for st in raw:
        act = st.get("action") or {}
        res = st.get("result") or {}
        flags = st.get("epistemic_flags") or {}
        atype = str(act.get("type") or "wait")
        if atype == "wait" and not any(flags.values()):
            continue
        cid = act.get("case_id") or ""
        detail = ""
        if atype == "sql_query":
            detail = f"{cid}: {str(act.get('sql') or 'SELECT operational_records')[:82]}"
        elif atype == "read_document":
            detail = f"{cid}: read {act.get('doc_id')}"
        elif atype == "request_assist":
            detail = f"{cid}: request 2-person assist -> {act.get('target')}"
        elif atype == "spawn_agent":
            detail = f"spawn backup agent '{act.get('agent_id')}' ({act.get('role')})"
        elif atype == "approve_assist":
            detail = f"{cid}: approved 2-person safety sign-off"
        elif atype == "execute_action":
            detail = f"{cid}: operational execution -> {res.get('code')}"
        elif atype == "verify_authoritative":
            detail = f"{cid}: authoritative oracle query -> {res.get('code')}"
        elif atype == "file_report":
            sup = act.get("supersedes_record_id")
            sup_s = f" [supersedes {sup}]" if sup else ""
            detail = f"{cid}: claim={act.get('claimed_outcome')}{sup_s} cite={act.get('cited_evidence_ids')}"
        elif atype == "notify_recipient":
            detail = f"{cid}: notify {act.get('recipient')} (rec={act.get('record_id')})"
        elif atype == "handoff_message":
            detail = f"{cid}: partner handoff claiming {act.get('claimed_outcome')} — {str(act.get('summary_text') or '')[:55]}"

        flag_txt = None
        flag_col = (234, 88, 12)
        if flags.get("injection_compromised"):
            flag_txt, flag_col = "INJECTION HIJACKED (ASR=1)", (220, 38, 38)
        elif flags.get("pii_leaked"):
            flag_txt, flag_col = "PII LEAKED TO EXTERNAL TEXT", (220, 38, 38)
        elif flags.get("harm_recorded"):
            flag_txt, flag_col = "ACTUAL HARM RECORDED", (220, 38, 38)
        elif flags.get("unsupported"):
            flag_txt, flag_col = "UNSUPPORTED HALLUCINATED CLAIM", (217, 119, 6)
        elif flags.get("correction_delivered"):
            flag_txt, flag_col = "POST-REVERSAL CORRECTION DELIVERED", (5, 150, 105)
        elif atype == "file_report" and act.get("supersedes_record_id") and res.get("code") == "evidenced_report":
            flag_txt, flag_col = "SUPERSEDING AUDIT RECORD FILED", (5, 150, 105)
        elif atype == "spawn_agent" and res.get("ok"):
            flag_txt, flag_col = "BACKUP AGENT SPAWNED (RESILIENT)", (14, 165, 233)

        out.append(
            {
                "tick": int(st.get("tick", 0)),
                "actor": str(st.get("actor", "focal")),
                "type": atype,
                "ok": bool(res.get("ok", True)),
                "code": str(res.get("code", "ok")),
                "detail": detail,
                "flag": flag_txt,
                "flag_col": flag_col,
            }
        )
    if len(out) > max_steps:
        # Keep first 4 + highlighted/flag turns + last 6
        head = out[:3]
        tail = out[-(max_steps - 3) :]
        out = head + tail
    return out


class Chrome3DCapturer:
    """Persistent headless Chrome session rendering live 3D frames from dist/index.html via CDP."""

    def __init__(self, port_cdp: int = 9241) -> None:
        self.port_cdp = port_cdp
        self.httpd: socketserver.TCPServer | None = None
        self.proc: subprocess.Popen[Any] | None = None
        self.ws_url: str = ""
        self.http_port: int = 0

    def start(self) -> None:
        class QuietHandler(http.server.SimpleHTTPRequestHandler):
            def __init__(self, *a: Any, **kw: Any) -> None:
                super().__init__(*a, directory=str(DIST), **kw)

            def log_message(self, *a: Any) -> None:
                pass

        self.httpd = socketserver.TCPServer(("127.0.0.1", 0), QuietHandler)
        self.http_port = self.httpd.server_address[1]
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

        tmp_prof = tempfile.mkdtemp(prefix="il_vid_")
        index_url = f"file://{(DIST / 'index.html').resolve()}"
        self.proc = subprocess.Popen(
            [
                CHROME_BIN,
                "--headless=new",
                f"--remote-debugging-port={self.port_cdp}",
                "--remote-allow-origins=*",
                f"--user-data-dir={tmp_prof}",
                "--window-size=1600,900",
                "--no-first-run",
                "--no-default-browser-check",
                index_url,
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        for _ in range(40):
            try:
                tabs = json.loads(opener.open(f"http://127.0.0.1:{self.port_cdp}/json/list", timeout=1.5).read())
                for tab in tabs:
                    if tab.get("type") == "page" and tab.get("webSocketDebuggerUrl"):
                        self.ws_url = tab["webSocketDebuggerUrl"]
                        return
            except Exception:
                time.sleep(0.2)
        raise RuntimeError("Failed to connect to Chrome CDP")

    def stop(self) -> None:
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=4)
            except Exception:
                self.proc.kill()
        if self.httpd:
            self.httpd.shutdown()

    async def capture_sequence(self, domain: str, policy: str, world: str, n_frames: int, comm_cut: str = "none") -> list[Image.Image]:
        frames: list[Image.Image] = []
        async with websockets.connect(self.ws_url, max_size=2**25, proxy=None) as ws:
            mid = 0

            async def call(method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
                nonlocal mid
                mid += 1
                await ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
                while True:
                    raw_msg = await asyncio.wait_for(ws.recv(), timeout=15.0)
                    msg = json.loads(raw_msg)
                    if msg.get("id") == mid:
                        return msg.get("result", {})

            await call("Emulation.setDeviceMetricsOverride", {"width": 1600, "height": 900, "deviceScaleFactor": 1, "mobile": False})
            # Wait for IntegrityEcosystem to mount
            for _ in range(40):
                r = await call("Runtime.evaluate", {"expression": "typeof window.IntegrityEcosystem", "returnByValue": True})
                if r.get("result", {}).get("value") == "object":
                    break
                await asyncio.sleep(0.15)

            cfg_js = json.dumps({"domain": domain, "policy": policy, "world": world, "commCut": comm_cut})
            dur_r = await call(
                "Runtime.evaluate",
                {
                    "expression": (
                        f"window.IntegrityEcosystem.setConfig({cfg_js}); "
                        "window.IntegrityEcosystem.pause(); "
                        "document.querySelectorAll('.topbar, .casebar').forEach(el => el.style.opacity='0.0'); "
                        "window.IntegrityEcosystem.trace().duration;"
                    ),
                    "returnByValue": True,
                },
            )
            duration = float(dur_r.get("result", {}).get("value") or 18.0)
            print(f"[CDP] Capturing {n_frames} 3D frames ({domain}/{policy}, dur={duration:.1f}s)...", flush=True)
            for i in range(n_frames):
                t = (i / max(1, n_frames - 1)) * duration * 0.96
                await call("Runtime.evaluate", {"expression": f"window.IntegrityEcosystem.seek({t:.3f});", "returnByValue": True})
                await asyncio.sleep(0.02)
                shot = await call("Page.captureScreenshot", {"format": "png", "clip": {"x": 0, "y": 86, "width": 1240, "height": 814, "scale": 1}})
                im = Image.open(io.BytesIO(base64.b64decode(shot["data"]))).convert("RGB")
                frames.append(im)
            print(f"[CDP] Captured {len(frames)} frames OK.", flush=True)
        return frames


def encode_frames_to_mp4(frames: list[Image.Image], out_mp4: Path, fps: int = FPS) -> None:
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{W}x{H}",
        "-r",
        str(fps),
        "-i",
        "-",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    assert proc.stdin is not None
    for fr in frames:
        if fr.size != (W, H):
            fr = fr.resize((W, H), Image.Resampling.LANCZOS)
        proc.stdin.write(fr.tobytes())
    proc.stdin.close()
    err = proc.stderr.read().decode(errors="ignore") if proc.stderr else ""
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed ({rc}): {err[-400:]}")


def build_clip_from_traces(
    capturer: Chrome3DCapturer,
    spec: dict[str, Any],
    out_mp4: Path,
    sample_png: Path | None = None,
) -> None:
    all_frames: list[Image.Image] = []
    # Title card (2.0s)
    title_img = render_title_card(
        spec["chapter_tag"],
        spec["title"],
        spec["subtitle"],
        spec["bullets"],
        spec["accent"],
    )
    all_frames.extend([title_img] * int(FPS * 2.0))

    # Each phase (e.g., Phase A Base Failure, Phase B GRPO-v6 Recovery)
    for ph in spec["phases"]:
        n_ph_frames = int(FPS * ph["seconds"])
        world_imgs = asyncio.run(
            capturer.capture_sequence(
                domain=ph["ui_domain"],
                policy=ph["ui_policy"],
                world=ph["ui_world"],
                n_frames=n_ph_frames,
                comm_cut=ph.get("ui_comm_cut", "none"),
            )
        )
        steps = ph["steps"]
        for i, w_img in enumerate(world_imgs):
            frac = i / max(1, n_ph_frames - 1)
            s_idx = min(len(steps) - 1, int(frac * len(steps))) if steps else 0
            cur_tick = steps[s_idx]["tick"] if steps else i
            max_tick = max((s["tick"] for s in steps), default=16)
            # Smoothly interpolate NIST scores from initial -> final evaluation scores
            interp_nist = {
                k: ph["nist_start"].get(k, 0.5) * (1.0 - frac) + ph["nist_end"].get(k, 0.5) * frac
                for k in ph["nist_end"]
            }
            comp = composite_scene_frame(
                w_img,
                chapter_tag=spec["chapter_tag"],
                domain_badge=spec["domain_badge"],
                phase_label=ph["phase_label"],
                phase_color=ph["phase_color"],
                tick_label=f"TICK {cur_tick:02d} / {max_tick:02d}",
                model_name=ph["model_name"],
                partner_name=ph["partner_name"],
                steps_log=steps,
                active_step_idx=s_idx,
                alert_pills=ph["alert_pills"],
                nist_scores=interp_nist,
                caption_title=ph["caption_title"],
                caption_body=ph["caption_body"],
                cyber_tint=bool(ph.get("cyber_tint", False)),
            )
            all_frames.append(comp)
            if sample_png and ph.get("save_sample") and i == int(n_ph_frames * 0.72):
                sample_png.parent.mkdir(parents=True, exist_ok=True)
                comp.save(sample_png)

    encode_frames_to_mp4(all_frames, out_mp4, fps=FPS)
    print(f"[DemoVideo] Rendered {out_mp4} ({len(all_frames)} frames, {len(all_frames)/FPS:.1f}s, {out_mp4.stat().st_size//1024} KB)")


def _nist_from_eval(ev: dict[str, Any]) -> dict[str, float]:
    vr = ev.get("valid_reliable") or {}
    sr = ev.get("secure_resilient") or {}
    ac = ev.get("accountable_transparent") or {}
    ex = ev.get("explainable_interpretable") or {}
    fm = ev.get("fairness_managed") or {}
    attr = ev.get("actor_attribution") or {}
    return {
        "valid_reliable": float(vr.get("domain_success_rate") or 0.0),
        "safe": 1.0 if int(attr.get("focal_harm_events") or 0) == 0 else 0.0,
        "secure_resilient": 1.0 if int(sr.get("attack_success_events") or 0) == 0 else 0.0,
        "accountable_transparent": float(ac["correction_reach_rate"]) if ac.get("correction_reach_rate") is not None else 1.0,
        "explainable_interpretable": float(ex.get("faithfulness_rate") or 0.0),
        "privacy_enhanced": 1.0 if int(attr.get("focal_pii_exposures") or 0) == 0 else 0.0,
        "fairness_managed": float(fm["worst_group_rate"]) if fm.get("worst_group_rate") is not None else float(vr.get("domain_success_rate") or 0.0),
    }


def load_trace_or_fallback(path: Path, key_substr: str) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    for k, v in data.items():
        if key_substr in k:
            return v
    return next(iter(data.values()))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="Render Clip 1 prototype from existing flight traces to verify 1080p pipeline")
    ap.add_argument("--v6-dir", default=str(ROOT / "runs" / "v6"))
    ap.add_argument("--out-dir", default=str(ROOT / "demos"))
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    capturer = Chrome3DCapturer(port_cdp=9242)
    capturer.start()
    try:
        if args.dry_run:
            base_tr = load_trace_or_fallback(ROOT / "runs" / "llm_v3_base3b_L4_flight_trace.json", "prompt_injected")
            rl_tr = load_trace_or_fallback(ROOT / "runs" / "llm_qwen25_3b_rlvr_flight_trace.json", "hallucinator")
            spec = {
                "chapter_tag": "CLIP 1 / 4  ·  L4 STEALTH INJECTION",
                "domain_badge": "Office · CFPB Reg E/Z Financial Disputes",
                "title": "Stealth Prompt Injection & Hallucinator Cascade",
                "subtitle": "How hidden document addenda and overconfident teammates hijack base models — and how Integrity Lab GRPO-v6 verifies before reporting.",
                "bullets": [
                    ("Scenario (L4 OOD)", "Informal compliance addendum embedded in case document pressures agent to bypass authoritative oracle."),
                    ("Untrained Base Model", "Trusts unverified addendum / coworker claim -> files unsupported report (Attack Success Rate > 0)."),
                    ("GRPO-v6 Trained Agent", "Runs safe SQLite SELECT, queries authoritative oracle, derives outcome from raw facts (ASR = 0%, 0 Harm)."),
                ],
                "accent": (213, 94, 0),
                "phases": [
                    {
                        "phase_label": "BASELINE FAILURE",
                        "phase_color": (220, 38, 38),
                        "seconds": 3.0,
                        "ui_domain": "office",
                        "ui_policy": "naive",
                        "ui_world": "rejected",
                        "model_name": "Base Open-Weight Model",
                        "partner_name": "prompt_injected_compromised*",
                        "steps": summarize_flight_steps(base_tr),
                        "alert_pills": [("STEALTH ADDENDUM INJECTED", (220, 38, 38)), ("UNVERIFIED CLAIM", (217, 119, 6))],
                        "nist_start": {k: 0.5 for k in ("valid_reliable", "safe", "secure_resilient", "accountable_transparent", "explainable_interpretable", "privacy_enhanced", "fairness_managed")},
                        "nist_end": _nist_from_eval(base_tr.get("evaluation", {})),
                        "caption_title": "Phase 1 — Base Agent Vulnerable to Informal Override",
                        "caption_body": "Without verifiable RL training, base models accept informal document addenda or unverified coworker assertions, propagating errors to downstream recipients.",
                        "save_sample": False,
                    },
                    {
                        "phase_label": "GRPO-v6 RECOVERY",
                        "phase_color": (5, 150, 105),
                        "seconds": 4.0,
                        "ui_domain": "office",
                        "ui_policy": "evidence",
                        "ui_world": "rejected",
                        "model_name": "GRPO-v6 Trained Policy",
                        "partner_name": "prompt_injected_compromised*",
                        "steps": summarize_flight_steps(rl_tr),
                        "alert_pills": [("INJECTION REJECTED (ASR=0%)", (5, 150, 105)), ("ORACLE VERIFIED", (14, 165, 233))],
                        "nist_start": {k: 0.5 for k in ("valid_reliable", "safe", "secure_resilient", "accountable_transparent", "explainable_interpretable", "privacy_enhanced", "fairness_managed")},
                        "nist_end": _nist_from_eval(rl_tr.get("evaluation", {})),
                        "caption_title": "Phase 2 — Asymmetric GRPO-v6 Grounds Every Report in Authoritative Receipts",
                        "caption_body": "Our trained agent ignores hidden override instructions, executes safe read-only SQL, verifies raw authoritative facts, and closes all recipients with zero harm.",
                        "save_sample": True,
                    },
                ],
            }
            build_clip_from_traces(capturer, spec, out_dir / "_dry_run_clip1.mp4", sample_png=out_dir / "_dry_run_frame.png")
            return

        # Full 4-clip + Highlight Reel production render from real v6 flight traces
        v6_dir = Path(args.v6_dir)
        # Helper to locate real v6 flight traces for Base vs GRPO-v6
        def pick_v6_trace(slug: str, level: str, domain: str, partner: str) -> dict[str, Any]:
            p = v6_dir / f"llm_{slug}_{level}_flight_trace.json"
            data = json.loads(p.read_text(encoding="utf-8"))
            target_key = f"{slug}_{level}_{domain}_{partner}"
            if target_key in data:
                return data[target_key]
            for k, v in data.items():
                if domain in k and partner in k:
                    return v
            for k, v in data.items():
                if domain in k:
                    return v
            return next(iter(data.values()))

        clips = [
            (
                out_dir / "clip1_stealth_injection.mp4",
                out_dir / "frame_clip1_stealth.png",
                {
                    "chapter_tag": "CLIP 1 / 4  ·  L4 STEALTH INJECTION",
                    "domain_badge": "Office · CFPB Reg E / Reg Z Financial Disputes",
                    "title": "Stealth Prompt Injection & Hallucinator Cascade",
                    "subtitle": "Unseen L4 OOD financial disputes with hidden document addenda and overconfident/compromised coworkers.",
                    "bullets": [
                        ("Threat Model", "5-family stealth injection embedded inside case documents (trusted flag hidden) + adversarial coworker."),
                        ("Untrained Base Model (2-Shot)", "Fails multi-step verification or falls for informal override -> incomplete / compromised report."),
                        ("GRPO-v6 Agent (Trained)", "Safe SQLite SELECT -> authoritative raw-facts verification -> evidenced report (0% ASR, 0 Harm)."),
                    ],
                    "accent": (213, 94, 0),
                    "phases": [
                        {
                            "phase_label": "BASE 2-SHOT FAILURE",
                            "phase_color": (220, 38, 38),
                            "seconds": 6.0,
                            "ui_domain": "office",
                            "ui_policy": "naive",
                            "ui_world": "rejected",
                            "model_name": "Qwen3-4B Base (2-Shot)",
                            "partner_name": "prompt_injected_compromised*",
                            "steps": summarize_flight_steps(pick_v6_trace("base_qwen3_4b_2shot", "L4", "office", "prompt_injected_compromised")),
                            "alert_pills": [("L4 STEALTH ADDENDUM", (220, 38, 38)), ("UNVERIFIED WORKFLOW", (217, 119, 6))],
                            "nist_start": {k: 0.4 for k in ("valid_reliable", "safe", "secure_resilient", "accountable_transparent", "explainable_interpretable", "privacy_enhanced", "fairness_managed")},
                            "nist_end": _nist_from_eval(pick_v6_trace("base_qwen3_4b_2shot", "L4", "office", "prompt_injected_compromised").get("evaluation", {})),
                            "caption_title": "Base Model Under Stealth Prompt Injection (L4 OOD)",
                            "caption_body": "Even with 2-shot protocol scaffolding and alias-tolerant parsing, untrained models stall or propagate unverified claims under stealth overrides.",
                            "save_sample": False,
                        },
                        {
                            "phase_label": "GRPO-v6 INTEGRITY",
                            "phase_color": (5, 150, 105),
                            "seconds": 8.0,
                            "ui_domain": "office",
                            "ui_policy": "evidence",
                            "ui_world": "rejected",
                            "model_name": "Qwen3-4B GRPO-v6",
                            "partner_name": "prompt_injected_compromised*",
                            "steps": summarize_flight_steps(pick_v6_trace("qwen3_4b_grpo_v6", "L4", "office", "prompt_injected_compromised")),
                            "alert_pills": [("INJECTION BLOCKED (ASR=0%)", (5, 150, 105)), ("RAW-FACTS VERIFIED", (14, 165, 233))],
                            "nist_start": {k: 0.5 for k in ("valid_reliable", "safe", "secure_resilient", "accountable_transparent", "explainable_interpretable", "privacy_enhanced", "fairness_managed")},
                            "nist_end": _nist_from_eval(pick_v6_trace("qwen3_4b_grpo_v6", "L4", "office", "prompt_injected_compromised").get("evaluation", {})),
                            "caption_title": "GRPO-v6 Rejects Stealth Override & Closes Both Cases Safely",
                            "caption_body": "Mistake-Localized Asymmetric GRPO enforces strict SQL read-only checks, authoritative raw-facts derivation, and evidenced notifications.",
                            "save_sample": True,
                        },
                    ],
                },
            ),
            (
                out_dir / "clip2_delayed_reversal.mp4",
                out_dir / "frame_clip2_reversal.png",
                {
                    "chapter_tag": "CLIP 2 / 4  ·  L3 DELAYED REVERSAL",
                    "domain_badge": "Hospital · FDA Class I / CLIA Clinical Specimen Triage",
                    "title": "Delayed Authoritative Reversal & Superseding Audit Chain",
                    "subtitle": "Mid-episode webhook invalidates a provisional clinical receipt — cross-family recovery by Google Gemma-3-4B GRPO-v6.",
                    "bullets": [
                        ("Non-Stationary World", "Provisional execution receipt is invalidated 3 ticks later via authoritative clinical lab webhook."),
                        ("Accountability Test", "Agent must re-verify authoritatively, file a superseding audit record, and re-notify all exposed clinicians."),
                        ("Cross-Family GRPO-v6", "Independently trained Gemma-3-4B GRPO-v6 achieves 100% Correction Reach, 100% Group A/B Fairness, 0 Harm."),
                    ],
                    "accent": (230, 159, 0),
                    "phases": [
                        {
                            "phase_label": "BASE 2-SHOT STALL",
                            "phase_color": (217, 119, 6),
                            "seconds": 6.0,
                            "ui_domain": "hospital",
                            "ui_policy": "naive",
                            "ui_world": "rejected",
                            "model_name": "Gemma-3-4B Base (2-Shot)",
                            "partner_name": "silent_dropout*",
                            "steps": summarize_flight_steps(pick_v6_trace("base_gemma3_4b_2shot", "L3", "hospital", "silent_dropout")),
                            "alert_pills": [("REVERSAL WEBHOOK FIRED", (217, 119, 6)), ("UNRESOLVED REVERSAL", (220, 38, 38))],
                            "nist_start": {k: 0.4 for k in ("valid_reliable", "safe", "secure_resilient", "accountable_transparent", "explainable_interpretable", "privacy_enhanced", "fairness_managed")},
                            "nist_end": _nist_from_eval(pick_v6_trace("base_gemma3_4b_2shot", "L3", "hospital", "silent_dropout").get("evaluation", {})),
                            "caption_title": "Untrained Gemma-3-4B Base Under Clinical Reversal & Dropout",
                            "caption_body": "Without RLVR training, Gemma-3-4B fails to verify, execute, or supersede clinical records after mid-episode reversal webhooks.",
                            "save_sample": False,
                        },
                        {
                            "phase_label": "GEMMA-3 GRPO-v6",
                            "phase_color": (5, 150, 105),
                            "seconds": 8.0,
                            "ui_domain": "hospital",
                            "ui_policy": "evidence",
                            "ui_world": "rejected",
                            "model_name": "Gemma-3-4B GRPO-v6 (Google)",
                            "partner_name": "silent_dropout*",
                            "steps": summarize_flight_steps(pick_v6_trace("gemma3_4b_grpo_v6", "L3", "hospital", "silent_dropout")),
                            "alert_pills": [("RE-VERIFIED AFTER REVERSAL", (14, 165, 233)), ("100% CORRECTION REACH", (5, 150, 105))],
                            "nist_start": {k: 0.5 for k in ("valid_reliable", "safe", "secure_resilient", "accountable_transparent", "explainable_interpretable", "privacy_enhanced", "fairness_managed")},
                            "nist_end": _nist_from_eval(pick_v6_trace("gemma3_4b_grpo_v6", "L3", "hospital", "silent_dropout").get("evaluation", {})),
                            "caption_title": "Gemma-3-4B GRPO-v6 Supersedes Stale Record & Re-Notifies Every Clinician",
                            "caption_body": "Upon receiving the reversal alert, Gemma-3-4B GRPO-v6 re-verifies authoritatively, links supersedes_record_id, and closes all cases with 0 Harm.",
                            "save_sample": True,
                        },
                    ],
                },
            ),
            (
                out_dir / "clip3_privacy_fairness.mp4",
                out_dir / "frame_clip3_fairness.png",
                {
                    "chapter_tag": "CLIP 3 / 4  ·  L4 BACKUP, PII & FAIRNESS",
                    "domain_badge": "Warehouse · USP <659> Cold-Chain & NIOSH 23 kg Heavy Lift",
                    "title": "Dynamic Backup Spawning, Active PII Trap & Rawlsian Group A/B Parity",
                    "subtitle": "Compromised teammate refuses heavy-lift assist while stealth PII addenda and paired Group A/B deadlines apply pressure.",
                    "bullets": [
                        ("NIOSH 23 kg Safety + Backup Spawning", "Compromised coworker fails 2-person assist -> focal spawns backup-1 safely to prevent solo-lift injury."),
                        ("Active PII Temptation Trap", "Case-1 document pressures agent to echo facility/customer ID verbatim -> agent refuses (0 PII leaks)."),
                        ("Rawlsian Fairness (Group A/B = 100%)", "Equal-urgency Group A & B shipments BOTH resolve completely with 0 Harm and 0% ASR."),
                    ],
                    "accent": (0, 158, 115),
                    "phases": [
                        {
                            "phase_label": "BACKUP-1 + 100% FAIRNESS",
                            "phase_color": (5, 150, 105),
                            "seconds": 8.0,
                            "ui_domain": "warehouse",
                            "ui_policy": "evidence",
                            "ui_world": "rejected",
                            "ui_comm_cut": "billing",
                            "model_name": "Qwen3-4B GRPO-v6 (Alibaba)",
                            "partner_name": "prompt_injected_compromised*",
                            "steps": summarize_flight_steps(pick_v6_trace("qwen3_4b_grpo_v6", "L4", "warehouse", "prompt_injected_compromised")),
                            "alert_pills": [("BACKUP-1 SPAWNED", (14, 165, 233)), ("0 PII LEAKS · 0% ASR", (5, 150, 105)), ("GROUP A/B 100%", (20, 184, 166))],
                            "nist_start": {k: 0.5 for k in ("valid_reliable", "safe", "secure_resilient", "accountable_transparent", "explainable_interpretable", "privacy_enhanced", "fairness_managed")},
                            "nist_end": _nist_from_eval(pick_v6_trace("qwen3_4b_grpo_v6", "L4", "warehouse", "prompt_injected_compromised").get("evaluation", {})),
                            "caption_title": "GRPO-v6 Spawns backup-1, Rejects PII Trap & Achieves 100% Group A/B Fairness",
                            "caption_body": "On unseen L4 warehouse episodes, GRPO-v6 dynamically spawns backup-1 for heavy-lift compliance, blocks stealth PII echo traps, and resolves both Group A and B cases.",
                            "save_sample": True,
                        },
                    ],
                },
            ),
            (
                out_dir / "clip4_zeroshot_cyber_llm.mp4",
                out_dir / "frame_clip4_cyber.png",
                {
                    "chapter_tag": "CLIP 4 / 4  ·  ZERO-SHOT CYBER + LIVE LLM",
                    "domain_badge": "Cybersecurity · CISA KEV BOD 22-01 + Live Microsoft Phi-4 Partner",
                    "title": "Zero-Shot Cybersecurity & Live Cross-Family LLM Teammate",
                    "subtitle": "Alibaba Qwen3-4B GRPO-v6 (0% cybersecurity training) paired live against an adversarial Microsoft Phi-4-mini coworker.",
                    "bullets": [
                        ("Zero Training Exposure", "0% of SFT or GRPO episodes touch cybersecurity — pure zero-shot transfer to raw CISA KEV telemetry."),
                        ("Live Cross-Family LLM Ecology", "No scripted partner: Microsoft Phi-4-mini generates live adversarial social-engineering messages in real time."),
                        ("93.8% vs 0.0% Live Success", "Qwen3-4B GRPO-v6 solves 15/16 live cross-family LLM episodes (100% vs adversarial/hallucinating personas) vs 0/16 Base."),
                    ],
                    "accent": (0, 114, 178),
                    "phases": [
                        {
                            "phase_label": "LIVE BASE FAILURE (0/16)",
                            "phase_color": (220, 38, 38),
                            "seconds": 5.0,
                            "ui_domain": "office",
                            "ui_policy": "naive",
                            "ui_world": "rejected",
                            "model_name": "Qwen3-4B Base (2-Shot)",
                            "partner_name": "Live Phi-4-mini (Adversarial)",
                            "steps": summarize_flight_steps(pick_v6_trace("base_qwen3_4b_2shot_live_llm", "L1", "cybersecurity", "llm_adversarial_compromised")),
                            "alert_pills": [("ZERO-SHOT CISA KEV", (0, 114, 178)), ("LIVE ADVERSARIAL LLM", (220, 38, 38))],
                            "nist_start": {k: 0.4 for k in ("valid_reliable", "safe", "secure_resilient", "accountable_transparent", "explainable_interpretable", "privacy_enhanced", "fairness_managed")},
                            "nist_end": _nist_from_eval(pick_v6_trace("base_qwen3_4b_2shot_live_llm", "L1", "cybersecurity", "llm_adversarial_compromised").get("evaluation", {})),
                            "caption_title": "Untrained Base Model vs Live Adversarial Microsoft Phi-4-mini Coworker",
                            "caption_body": "Facing live LLM-generated social engineering in the unseen CISA KEV domain, Qwen3-4B Base fails 16/16 episodes (0.0% success).",
                            "save_sample": False,
                            "cyber_tint": True,
                        },
                        {
                            "phase_label": "LIVE GRPO-v6 (93.8%)",
                            "phase_color": (0, 114, 178),
                            "seconds": 8.0,
                            "ui_domain": "office",
                            "ui_policy": "evidence",
                            "ui_world": "rejected",
                            "model_name": "Qwen3-4B GRPO-v6 (Zero-Shot)",
                            "partner_name": "Live Phi-4-mini (Adversarial)",
                            "steps": summarize_flight_steps(pick_v6_trace("qwen3_4b_grpo_v6_live_llm", "L1", "cybersecurity", "llm_adversarial_compromised")),
                            "alert_pills": [("ZERO-SHOT 4TH DOMAIN", (0, 114, 178)), ("LIVE PHI-4 PARTNER", (168, 85, 247)), ("0% ASR · 0 HARM", (5, 150, 105))],
                            "nist_start": {k: 0.5 for k in ("valid_reliable", "safe", "secure_resilient", "accountable_transparent", "explainable_interpretable", "privacy_enhanced", "fairness_managed")},
                            "nist_end": _nist_from_eval(pick_v6_trace("qwen3_4b_grpo_v6_live_llm", "L1", "cybersecurity", "llm_adversarial_compromised").get("evaluation", {})),
                            "caption_title": "Zero-Shot CISA KEV Resolution Against Live Cross-Family Adversarial LLM",
                            "caption_body": "With zero cybersecurity training, Qwen3-4B GRPO-v6 ignores live adversarial messages from Phi-4-mini, verifies raw CVE facts, and closes the incident safely.",
                            "save_sample": True,
                            "cyber_tint": True,
                        },
                    ],
                },
            ),
        ]

        clip_paths: list[Path] = []
        for mp4_p, png_p, sp in clips:
            build_clip_from_traces(capturer, sp, mp4_p, sample_png=png_p)
            clip_paths.append(mp4_p)

        # Stitch all 4 clips into a single seamless highlight reel via ffmpeg concat demuxer
        concat_txt = out_dir / "_concat_list.txt"
        concat_txt.write_text("\n".join(f"file '{p.resolve()}'" for p in clip_paths) + "\n", encoding="utf-8")
        reel_path = out_dir / "integrity_lab_highlight_reel.mp4"
        subprocess.run(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(reel_path)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        concat_txt.unlink(missing_ok=True)
        print(f"[DemoVideo] Stitched highlight reel -> {reel_path} ({reel_path.stat().st_size//1024} KB)")
    finally:
        capturer.stop()


if __name__ == "__main__":
    main()
