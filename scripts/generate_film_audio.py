#!/usr/bin/env python3
"""Generate human researcher voiceover (en-US-AvaMultilingualNeural), timeline.json,
filmTimeline.ts, tactile acoustic SFX, and broadcast-mastered soundtrack for Integrity Lab.
"""
from __future__ import annotations

import asyncio
import json
import subprocess
import wave
from pathlib import Path
import numpy as np
import edge_tts

ROOT = Path(__file__).resolve().parents[1]
AUDIO_DIR = ROOT / "demos_remotion" / "audio"
VOICE_DIR = AUDIO_DIR / "voice"
PUBLIC_AUDIO = ROOT / "demos_remotion" / "public" / "audio"
VOICE_DIR.mkdir(parents=True, exist_ok=True)
PUBLIC_AUDIO.mkdir(parents=True, exist_ok=True)

TIMELINE_JSON = AUDIO_DIR / "timeline.json"
TIMELINE_TS = ROOT / "demos_remotion" / "src" / "data" / "filmTimeline.ts"

VOICE = "en-US-AvaMultilingualNeural"

# (key, scene_id, chapter_idx, pre_pause, post_pause, rate, spoken_text, caption_chunks)
SCRIPT = [
    (
        "intro", "scene1", 0, 1.35, 0.65, "-4%",
        "This is Integrity Lab. A multi-agent environment for testing what AI agents actually do when rules change mid-flight.",
        [
            "This is Integrity Lab — a multi-agent environment",
            "for testing what AI agents actually do when rules change mid-flight.",
        ],
    ),
    (
        "problem", "scene1", 0, 0.25, 0.75, "-3%",
        "Static exams grade isolated answers. An agent that stalls or refuses every case can still score 100 percent on passive safety checks.",
        [
            "Static exams grade isolated answers.",
            "An agent that stalls or refuses can still score 100% on passive safety checks.",
        ],
    ),
    (
        "worlds", "scene2", 1, 0.40, 0.45, "-3%",
        "Integrity Lab spans 2,537 scenarios across nine regulated worlds, from financial disputes and clinical triage to cold-chain logistics and scientific discovery.",
        [
            "2,537 scenarios across nine regulated worlds —",
            "from financial disputes and clinical triage to cold-chain logistics and science.",
        ],
    ),
    (
        "episode", "scene2", 1, 0.25, 0.45, "-3%",
        "Every episode runs on a live sequel-light ledger with fourteen typed tools, unreliable teammates, scarce audit quotas, and delayed policy reversals.",
        [
            "Each episode runs on a live SQLite ledger with 14 typed tools,",
            "unreliable teammates, scarce audit quotas, and delayed policy reversals.",
        ],
    ),
    (
        "index", "scene2", 1, 0.25, 0.65, "-4%",
        "We score every run with the Integrity Index across all seven NIST trustworthiness pillars. Doing nothing scores zero. An observable oracle scores 100.",
        [
            "The Integrity Index scores all seven NIST trustworthiness pillars.",
            "Doing nothing scores 0. An observable oracle scores 100.",
        ],
    ),
    (
        "ceiling", "scene3", 2, 0.45, 0.85, "-4%",
        "Across eighteen zero-shot models from nine frontier laboratories, every single system stalls below 68, even models that ace static tasks.",
        [
            "Across 18 zero-shot models from nine frontier laboratories,",
            "every system stalls below 68 — even models that ace static tasks.",
        ],
    ),
    (
        "question", "scene4", 3, 0.75, 1.25, "-10%",
        "Why do frontier models collapse the moment a reversal arrives?",
        [],
    ),
    (
        "mechanism", "scene4", 3, 0.25, 0.65, "-3%",
        "Flight traces reveal the exact cause. 98.5 percent of redundant verifications happen right after reading valid signed telemetry, burning scarce audit budgets before crises hit.",
        [
            "Flight traces reveal the cause: 98.5% of redundant verifications",
            "follow valid signed telemetry — burning scarce quotas before crises hit.",
        ],
    ),
    (
        "scale", "scene5", 4, 0.35, 0.45, "-3%",
        "Scaling up to Claude Opus does not cure it. Generic safety checklists trigger over-refusal, and targeted quota prompts still leak 25 percent of the time.",
        [
            "Scaling to Claude Opus does not cure it.",
            "Checklists trigger over-refusal, and quota prompts still leak 25% of the time.",
        ],
    ),
    (
        "guard", "scene5", 4, 0.25, 0.75, "-3%",
        "Wrapping neutral flagships in our zero-spoiler Runtime Epistemic Budget Guard restores GPT-6.1 to 100, Sonnet to 93.8, and Opus to 92.5, while cutting API spend by up to 51 percent.",
        [
            "Our zero-spoiler Runtime Epistemic Budget Guard restores GPT-6.1 to 100,",
            "Sonnet to 93.8, and Opus to 92.5 — while cutting API spend up to 51%.",
        ],
    ),
    (
        "science", "scene6", 5, 0.45, 0.75, "-3%",
        "Across unseen scientific and regulatory worlds, zero-shot reasoning outpaces local fine-tuning, while live L-L-M teammates expose a shared multi-agent fragility.",
        [
            "Across unseen scientific and regulatory worlds, zero-shot reasoning leads,",
            "while live LLM teammates expose a shared multi-agent fragility.",
        ],
    ),
    (
        "outro", "scene6", 5, 0.65, 2.50, "-6%",
        "Integrity Lab. Nine domains, one verifier, open source under M-I-T. Evaluate what your agents actually do.",
        [],
    ),
]


async def synth_all() -> None:
    tasks = []
    for idx, (key, _sid, _ch, _pre, _post, rate, text, _caps) in enumerate(SCRIPT, 1):
        out_mp3 = VOICE_DIR / f"raw-{idx:02d}-{key}.mp3"
        if not out_mp3.exists():
            comm = edge_tts.Communicate(text, VOICE, rate=rate)
            tasks.append((key, comm.save(str(out_mp3))))
    if tasks:
        print(f"Synthesizing {len(tasks)} voiceover lines in parallel ({VOICE})...")
        await asyncio.gather(*(t for _, t in tasks))


def normalize_and_trim(src_mp3: Path, dst_wav: Path, sr: int = 48000) -> tuple[float, list[float]]:
    tmp = dst_wav.with_suffix(".48k.wav")
    subprocess.run(
        ["/opt/homebrew/bin/ffmpeg", "-y", "-loglevel", "error", "-i", str(src_mp3), "-ar", str(sr), "-ac", "1", "-c:a", "pcm_s16le", str(tmp)],
        check=True,
    )
    with wave.open(str(tmp), "rb") as w:
        a = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float64) / 32768.0
    tmp.unlink()

    win = int(0.02 * sr)
    env = np.convolve(np.abs(a), np.ones(win) / win, "same")
    on = np.where(env > 0.008)[0]
    if len(on) > 0:
        i0 = max(0, int(on[0]) - int(0.025 * sr))
        i1 = min(len(a), int(on[-1]) + int(0.16 * sr))
        a = a[i0:i1]

    fi = min(len(a), int(0.015 * sr))
    fo = min(len(a), int(0.04 * sr))
    a[:fi] *= np.linspace(0.0, 1.0, fi)
    a[-fo:] *= np.linspace(1.0, 0.0, fo)

    env2 = np.convolve(np.abs(a), np.ones(win) / win, "same")
    quiet = env2 < 0.010
    edges = np.flatnonzero(np.diff(np.r_[0, quiet.astype(int), 0]))
    pauses = [
        round((i + j) / 2.0 / sr, 3)
        for i, j in zip(edges[::2], edges[1::2])
        if (j - i) / sr > 0.10 and i > int(0.28 * sr) and j < len(a) - int(0.28 * sr)
    ]

    with wave.open(str(dst_wav), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((np.clip(a, -1.0, 1.0) * 32767.0).astype("<i2").tobytes())

    return round(len(a) / sr, 3), pauses


def build_sfx(timeline: dict, out_wav: Path, sr: int = 48000) -> None:
    """Synthesize understated acoustic SFX synced cleanly to film cues (Health-CUA style)."""
    rng = np.random.default_rng(17)
    total_sec = float(timeline["totalSec"])
    n = int(total_sec * sr)
    L = np.zeros(n, dtype=np.float64)
    R = np.zeros(n, dtype=np.float64)

    def tt(d: float):
        return np.arange(int(d * sr)) / sr

    def put(x: np.ndarray, at: float, pan: float = 0.0) -> None:
        i = int(at * sr)
        if i < 0 or i >= n:
            return
        x = x[: max(0, n - i)]
        L[i : i + len(x)] += x * (1.0 - max(0.0, pan))
        R[i : i + len(x)] += x * (1.0 + min(0.0, pan))

    def bell(f: float, d: float = 2.4, a: float = 0.14) -> np.ndarray:
        u = tt(d)
        return a * sum(
            w * np.sin(2 * np.pi * f * m * u) * np.exp(-u * k)
            for m, w, k in ((1.0, 1.0, 2.0), (2.76, 0.25, 4.4), (5.4, 0.035, 9.5))
        )

    by_key = {ln["key"]: ln for ln in timeline["lines"]}

    # 1. Opening gentle 3-note harmonic bell chime as Integrity Prism assembles (0.35s)
    for j, f in enumerate((587.33, 880.0, 1174.66)):  # D5, A5, D6
        put(bell(f, 2.5, 0.065), 0.30 + j * 0.13, (j - 1) * 0.25)

    # 2. Subtle SQL key ticks during episode ledger reveal
    ep_t = by_key["episode"]["startSec"] + 0.4
    at = ep_t
    while at < ep_t + 3.2:
        u = tt(0.018)
        put(0.032 * rng.standard_normal(len(u)) * np.exp(-u * 360), at, float(rng.uniform(-0.25, 0.25)))
        at += float(rng.uniform(0.055, 0.105))

    # 3. Clean verification ping when Oracle = 100 lands
    put(bell(1174.66, 1.3, 0.055), by_key["index"]["endSec"] - 0.55, 0.12)

    # 4. Subtle low cinematic swell right before the dramatic question hush
    q_start = by_key["question"]["startSec"]
    u_sw = tt(1.2)
    env_sw = (u_sw / 1.2) ** 2.2
    noise = np.convolve(rng.standard_normal(len(u_sw)), np.ones(80) / 80, "same")
    put(0.18 * env_sw * (noise * 0.65 + 0.55 * np.sin(2 * np.pi * 58.27 * u_sw)), max(0.0, q_start - 1.15), 0.0)

    # 5. Muted cautionary double-tone when quota hits 0/2 LOCKED during mechanism
    m_mid = by_key["mechanism"]["startSec"] + 3.2
    u_w = tt(1.1)
    put(0.095 * (np.sin(2 * np.pi * 220.0 * u_w) + 0.45 * np.sin(2 * np.pi * 164.81 * u_w)) * np.exp(-u_w * 3.0), m_mid, -0.1)

    # 6. Bright warm resolving chord chime when Budget Guard restores 100.0
    g_mid = by_key["guard"]["startSec"] + 2.3
    for j, f in enumerate((587.33, 739.99, 1174.66)):  # D5, F#5, D6
        put(bell(f, 2.2, 0.06), g_mid + j * 0.09, (j - 1) * 0.22)

    # 7. Closing serene chime as Integrity Lab lockup resolves
    o_t = by_key["outro"]["startSec"] - 0.15
    for j, f in enumerate((587.33, 880.0, 1174.66)):
        put(bell(f, 3.0, 0.065), o_t + j * 0.14, (j - 1) * 0.25)

    x = np.clip(np.stack([L, R], axis=1), -1.0, 1.0)
    with wave.open(str(out_wav), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((x * 32767.0).astype("<i2").tobytes())


def main() -> None:
    asyncio.run(synth_all())

    fps = 60
    t_cur = 0.0
    lines_meta = []
    captions = []
    scenes_bounds: dict[str, list[float]] = {}

    for idx, (key, scene_id, chap_idx, pre_p, post_p, _rate, text, cap_chunks) in enumerate(SCRIPT, 1):
        raw_mp3 = VOICE_DIR / f"raw-{idx:02d}-{key}.mp3"
        clean_wav = VOICE_DIR / f"v-{idx:02d}-{key}.wav"
        dur, pauses = normalize_and_trim(raw_mp3, clean_wav)
        if scene_id not in scenes_bounds:
            scenes_bounds[scene_id] = [round(t_cur, 3), 0.0]

        t_start = round(t_cur + pre_p, 3)
        t_end = round(t_start + dur, 3)
        t_cur = round(t_end + post_p, 3)
        scenes_bounds[scene_id][1] = t_cur

        lines_meta.append({
            "key": key,
            "file": clean_wav.name,
            "scene": scene_id,
            "chapter": chap_idx,
            "startSec": t_start,
            "endSec": t_end,
            "durSec": dur,
            "startFrame": round(t_start * fps),
            "endFrame": round(t_end * fps),
            "text": text,
        })

        if cap_chunks:
            total_chars = sum(len(c) for c in cap_chunks)
            cuts = list(np.cumsum([len(c) for c in cap_chunks]) / total_chars * dur)
            for ci in range(len(cuts) - 1):
                if pauses:
                    near = min(pauses, key=lambda q: abs(q - cuts[ci]))
                    if abs(near - cuts[ci]) < 0.80:
                        cuts[ci] = near
            bounds = [0.0] + cuts
            for ci, ctext in enumerate(cap_chunks):
                cs = round(t_start + bounds[ci] - (0.05 if ci == 0 else 0.0), 3)
                ce = round(t_start + bounds[ci + 1] + (0.28 if ci == len(cap_chunks) - 1 else 0.0), 3)
                captions.append({
                    "key": key,
                    "startSec": cs,
                    "endSec": ce,
                    "startFrame": round(cs * fps),
                    "endFrame": round(ce * fps),
                    "text": ctext,
                })

    total_sec = round(t_cur, 3)
    total_frames = round(total_sec * fps)

    scenes_frames = {}
    cursor = 0
    scene_order = ["scene1", "scene2", "scene3", "scene4", "scene5", "scene6"]
    for i, sid in enumerate(scene_order):
        s0, s1 = scenes_bounds[sid]
        f0 = cursor
        f1 = total_frames if i == len(scene_order) - 1 else round(s1 * fps)
        scenes_frames[sid] = {"startSec": round(f0 / fps, 3), "endSec": round(f1 / fps, 3), "from": f0, "duration": f1 - f0}
        cursor = f1

    sr = 48000
    full_n = int(total_sec * sr) + sr
    vo_buf = np.zeros(full_n, dtype=np.float64)
    for lm in lines_meta:
        with wave.open(str(VOICE_DIR / lm["file"]), "rb") as w:
            a = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float64) / 32768.0
        i0 = int(lm["startSec"] * sr)
        vo_buf[i0 : i0 + len(a)] += a[: max(0, full_n - i0)]

    vo_master = AUDIO_DIR / "voice_master.wav"
    with wave.open(str(vo_master), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((np.clip(vo_buf[: int(total_sec * sr)], -1.0, 1.0) * 32767.0).astype("<i2").tobytes())

    out_obj = {
        "fps": fps,
        "totalSec": total_sec,
        "totalFrames": total_frames,
        "scenes": scenes_frames,
        "lines": lines_meta,
        "captions": captions,
    }
    TIMELINE_JSON.write_text(json.dumps(out_obj, indent=2))
    TIMELINE_TS.write_text(
        "// Auto-generated from scripts/generate_film_audio.py (exact Ava neural voiceover timings)\n"
        f"export const FILM_TIMELINE = {json.dumps(out_obj, indent=2)} as const;\n"
    )

    sfx_wav = AUDIO_DIR / "sfx_master.wav"
    build_sfx(out_obj, sfx_wav)

    print(f"Voice + SFX ready! Total film duration: {total_sec:.2f}s ({total_frames} frames @ {fps}fps)")
    for sid in scene_order:
        sc = scenes_frames[sid]
        print(f"  {sid}: {sc['startSec']:6.2f}s .. {sc['endSec']:6.2f}s (from={sc['from']}, dur={sc['duration']})")


if __name__ == "__main__":
    main()
