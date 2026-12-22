"""Builds the finished files: the 16:9 video (with chapter times), the vertical Short and the thumbnail."""
from __future__ import annotations

import subprocess
import wave
import zlib

import numpy as np

from . import render, voices


def _vseed(script: dict) -> int:
    """Each video gets its own look for every drawing (camera, mirror, background) - OWNER RULE: no identical repeats."""
    return zlib.crc32(str(script.get("title", "")).encode()) % 1_000_000

SR = voices.SR
GAP = 0.55          # pause between scenes (s) - room to absorb the message (owner rule)
SECTION_GAP = 1.1   # longer pause at a new section
TAIL = 6.0          # end-screen time after the last line


def _wav(path: str, audio: np.ndarray):
    pcm = (np.clip(audio, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def _timeline(scenes: list[dict], cfg: dict, gaps: list[float]):
    """Voice every scene; returns per-scene (start, duration) and the full audio track."""
    parts, plan, t = [], [], 0.0
    for i, s in enumerate(scenes):
        a = voices.speak(s["narration"], cfg.get("voice", "am_echo"), cfg.get("voice_speed", 1.0))
        lead = 0.25
        dur = lead + len(a) / SR + gaps[i]
        plan.append((t, dur))
        seg = np.zeros(int(round(dur * SR)), np.float32)
        seg[int(lead * SR): int(lead * SR) + len(a)] = a[: len(seg) - int(lead * SR)]
        parts.append(seg)
        t += dur
        print(f"[video] voiced {i + 1}/{len(scenes)}", end="\r", flush=True)
    print()
    return plan, (np.concatenate(parts) if parts else np.zeros(SR, np.float32))


def _encode(cards: list, plan: list, fps: int, size: tuple, wav: str, out: str, limit: float | None = None):
    w, h = size
    total = plan[-1][0] + plan[-1][1]
    if limit:
        total = min(total, limit)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{w}x{h}",
           "-r", str(fps), "-i", "-", "-i", wav, "-map", "0:v", "-map", "1:a",
           "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-tune", "stillimage",
           "-c:a", "aac", "-b:a", "160k", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000",
           "-movflags", "+faststart", "-t", f"{total:.3f}", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n_total = int(round(total * fps))
    k = 0
    for si, (card, (start, dur)) in enumerate(zip(cards, plan)):
        n = int(round((start + dur) * fps)) - int(round(start * fps))
        checks = {min(n - 1, int(0.5 * fps)), n // 2, n - 1}            # layer 3: inspect real frames
        for i in range(n):
            if k >= n_total:
                break
            f = card.frame(i / fps)
            if i in checks:
                bad = render.check_frame(card, f)
                if bad:
                    p.kill()
                    raise RuntimeError(f"scene {si + 1} ('{card.caption[:40]}') failed the picture check: {bad[0]}")
            p.stdin.write(f.data)
            k += 1
        if k >= n_total:
            break
        print(f"[video] frames {k}/{n_total}", end="\r", flush=True)
    p.stdin.close()
    print()
    if p.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    return total


def _ensure(cards: list, plan: list):
    """Layer 1 for every scene: complete figures for the whole scene, or a safe replacement."""
    for i, (c, (_, dur)) in enumerate(zip(cards, plan)):
        for note in c.ensure(dur):
            print(f"[check] scene {i + 1}: {note}")


def build_main(script: dict, cfg: dict, wav: str, mp4: str, seconds: float | None = None) -> dict:
    scenes, gaps, chapters, starts = [], [], [], []
    for sec in script["sections"]:
        starts.append(len(scenes))
        for j, s in enumerate(sec["scenes"]):
            scenes.append(s)
            gaps.append(SECTION_GAP if j == len(sec["scenes"]) - 1 else GAP)
    if seconds:                                     # test render: only voice what's needed
        est, keep = 0.0, 0
        for s in scenes:
            est += len(s["narration"].split()) / 2.5 + 0.6
            keep += 1
            if est > seconds + 5:
                break
        scenes, gaps = scenes[:keep], gaps[:keep]
    gaps[-1] = TAIL
    plan, audio = _timeline(scenes, cfg, gaps)
    _wav(wav, audio)
    vs = _vseed(script)
    cards = [render.Card(s["kind"] or None, s["params"], s["caption"], s["underline"], s["layout"],
                         seed=i * 7 + 1, move=s["move"], variant=vs + i * 131) for i, s in enumerate(scenes)]
    _ensure(cards, plan)
    total = _encode(cards, plan, cfg.get("fps", 24), render.LAYOUTS["split"][0], wav, mp4, seconds)   # 1440p
    for k, sec in enumerate(script["sections"]):
        if starts[k] < len(plan):
            chapters.append((0.0 if k == 0 else plan[starts[k]][0], sec["heading"]))
    return {"duration": total, "chapters": chapters,
            "vorall_at": next((plan[i][0] for i, s in enumerate(scenes) if "vorall" in s["narration"].lower()), None)}


def build_short(script: dict, cfg: dict, wav: str, mp4: str) -> float:
    scenes = list(script["short"]["scenes"])
    if not scenes:
        raise RuntimeError("no Short in the script")
    gaps = [0.2] * len(scenes)
    gaps[-1] = 0.8
    plan, audio = _timeline(scenes, cfg, gaps)
    while plan[-1][0] + plan[-1][1] > 58.5 and len(scenes) > 3:          # Shorts must stay under 60 s
        scenes.pop(-2)
        gaps = gaps[:len(scenes)]
        gaps[-1] = 0.8
        plan, audio = _timeline(scenes, cfg, gaps)
    _wav(wav, audio)
    vs = _vseed(script) + 7
    cards = [render.Card(s["kind"], s["params"], s["caption"], s["underline"], "vertical",
                         seed=i * 11 + 5, move=s["move"], variant=vs + i * 131) for i, s in enumerate(scenes)]
    _ensure(cards, plan)
    return _encode(cards, plan, cfg.get("fps", 24), (1080, 1920), wav, mp4, 59.0)


def thumbnail(script: dict, jpg: str):
    th = script["thumbnail"]
    card = render.Card(th["kind"], {}, th["text"], th["underline"], "thumb", seed=99, mark=False,
                       variant=_vseed(script) + 99)
    card.ensure(1.0)
    f = card.frame(5.0, intro=False)
    bad = render.check_frame(card, f)
    if bad:
        raise RuntimeError(f"thumbnail failed the picture check: {bad[0]}")
    render.save_jpg(f, jpg)


def fmt_time(t: float) -> str:
    t = int(t)
    return f"{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}" if t >= 3600 else f"{t // 60}:{t % 60:02d}"
