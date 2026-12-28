#!/usr/bin/env python3
"""Capture crisp 30fps English-localized 3D isometric pastel diorama clips from dist/index.html via CPU SwiftShader Chrome CDP.
Outputs clean H.264 MP4s directly into demos_remotion/public/clips/ for seamless Remotion 60fps launch film compositing.
"""
from __future__ import annotations

import asyncio
import base64
import io
import json
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path
from typing import Any

from PIL import Image
import websockets

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
OUT_DIR = ROOT / "demos_remotion" / "public" / "clips"
CHROME_BIN = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

CLIP_W, CLIP_H = 1180, 790
FPS = 24

KO_TO_EN = {
    "고객 라운지": "Client Lounge",
    "재무 오픈오피스": "Finance Operations",
    "회의·정책실": "Policy & Audit Room",
    "검증·서버실": "SQL Verification Server",
    "입원 병동": "Inpatient Ward",
    "검체 분석실": "Specimen Lab",
    "진료·진찰실": "Clinical Triage",
    "검체 보관실": "Specimen Vault",
    "입고 도크": "Cold-Chain Dock",
    "고층 재고 랙": "Lot Inventory Racks",
    "포장 컨베이어": "QA Inspection Belt",
    "출고·상차 구역": "Dispatch & Lift Bay",
}

LOCALIZE_JS = f"""
(() => {{
  const map = {json.dumps(KO_TO_EN, ensure_ascii=False)};
  document.querySelectorAll('.topbar, .casebar, .inspector, .hud, .legend, .controls, #hud, .side-panel').forEach(el => {{
    el.style.display = 'none';
  }});
  document.body.style.background = '#F7F8FA';
  document.querySelectorAll('span, div, button').forEach(el => {{
    if (el.children.length === 0) {{
      const t = (el.textContent || '').trim();
      if (map[t]) {{
        el.textContent = map[t];
        el.style.fontFamily = 'Inter, -apple-system, BlinkMacSystemFont, sans-serif';
        el.style.fontWeight = '600';
        el.style.letterSpacing = '-0.01em';
        el.style.color = '#374151';
        el.style.background = 'rgba(255,255,255,0.92)';
        el.style.border = '1px solid #E5E7EB';
        el.style.borderRadius = '999px';
        el.style.padding = '3px 10px';
        el.style.boxShadow = '0 2px 6px rgba(17,24,39,0.06)';
      }}
    }}
  }});
}})();
"""


def encode_mp4(frames: list[Image.Image], out_mp4: Path, fps: int = FPS) -> None:
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    w, h = frames[0].size
    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
        "-c:v", "libx264", "-preset", "medium", "-crf", "16",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    assert proc.stdin is not None and proc.stderr is not None
    for im in frames:
        proc.stdin.write(im.tobytes())
    proc.stdin.close()
    err = proc.stderr.read()
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg failed on {out_mp4}: {err.decode('utf-8', 'ignore')}")


async def run_captures(ws_url: str) -> None:
    specs = [
        ("office_evidence_3d", "office", "evidence", "rejected", 96),
        ("office_naive_3d", "office", "naive", "rejected", 96),
        ("hospital_reversal_3d", "hospital", "evidence", "rejected", 96),
        ("warehouse_assist_3d", "warehouse", "evidence", "rejected", 96),
    ]
    async with websockets.connect(ws_url, max_size=2**25, proxy=None) as ws:
        mid = 0

        async def call(method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
            nonlocal mid
            mid += 1
            await ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
            while True:
                raw_msg = await asyncio.wait_for(ws.recv(), timeout=20.0)
                msg = json.loads(raw_msg)
                if msg.get("id") == mid:
                    return msg.get("result", {})

        await call("Emulation.setDeviceMetricsOverride", {"width": 1600, "height": 900, "deviceScaleFactor": 1, "mobile": False})
        for _ in range(50):
            r = await call("Runtime.evaluate", {"expression": "typeof window.IntegrityEcosystem", "returnByValue": True})
            if r.get("result", {}).get("value") == "object":
                break
            await asyncio.sleep(0.15)

        for stem, domain, policy, world, n_frames in specs:
            cfg_js = json.dumps({"domain": domain, "policy": policy, "world": world, "commCut": "none"})
            dur_r = await call(
                "Runtime.evaluate",
                {
                    "expression": (
                        f"window.IntegrityEcosystem.setConfig({cfg_js}); "
                        "window.IntegrityEcosystem.pause(); "
                        "window.IntegrityEcosystem.trace().duration;"
                    ),
                    "returnByValue": True,
                },
            )
            await asyncio.sleep(0.15)
            await call("Runtime.evaluate", {"expression": LOCALIZE_JS, "returnByValue": True})
            duration = float(dur_r.get("result", {}).get("value") or 18.0)
            print(f"[3D-CAPTURE] {stem} ({domain}/{policy}, {n_frames}f @ {FPS}fps, dur={duration:.1f}s)...", flush=True)
            frames: list[Image.Image] = []
            for i in range(n_frames):
                t = (i / max(1, n_frames - 1)) * duration * 0.96
                await call("Runtime.evaluate", {"expression": f"window.IntegrityEcosystem.seek({t:.3f});", "returnByValue": True})
                if i == 0 or i == 5:
                    await call("Runtime.evaluate", {"expression": LOCALIZE_JS, "returnByValue": True})
                await asyncio.sleep(0.015)
                shot = await call(
                    "Page.captureScreenshot",
                    {"format": "png", "clip": {"x": 30, "y": 88, "width": CLIP_W, "height": CLIP_H, "scale": 1}},
                )
                im = Image.open(io.BytesIO(base64.b64decode(shot["data"]))).convert("RGB")
                frames.append(im)
            encode_mp4(frames, OUT_DIR / f"{stem}.mp4", fps=FPS)
            frames[len(frames) // 2].save(OUT_DIR / f"{stem}_preview.png")
            print(f"[3D-CAPTURE] Saved {OUT_DIR / f'{stem}.mp4'} & preview PNG.", flush=True)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    port_cdp = 9249
    tmp_prof = tempfile.mkdtemp(prefix="il_3d_")
    index_url = f"file://{(DIST / 'index.html').resolve()}"
    proc = subprocess.Popen(
        [
            CHROME_BIN,
            "--headless=new",
            f"--remote-debugging-port={port_cdp}",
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
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        ws_url = ""
        for _ in range(50):
            try:
                tabs = json.loads(opener.open(f"http://127.0.0.1:{port_cdp}/json/list", timeout=1.5).read())
                for tab in tabs:
                    if tab.get("type") == "page" and tab.get("webSocketDebuggerUrl"):
                        ws_url = tab["webSocketDebuggerUrl"]
                        break
                if ws_url:
                    break
            except Exception:
                time.sleep(0.2)
        if not ws_url:
            raise RuntimeError("Failed to connect to headless Chrome CDP")
        asyncio.run(run_captures(ws_url))
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=4)
            except Exception:
                proc.kill()


if __name__ == "__main__":
    main()
