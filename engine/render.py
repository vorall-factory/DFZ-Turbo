"""Turns one scene (illustration kind + caption) into video frames.

The look: cream paper, black hand-drawn ink, a big serif caption, key words underlined in red,
a small DZ mark in the corner. Each scene's drawing appears COMPLETE (it fades in as a whole; nothing is ever shown half-drawn),
then holds; scenes marked `move` keep animating (walking, chart growing, clock spinning...).

Safety layers so a broken picture is never posted:
  1. Card.ensure(): before rendering, every figure in the scene is checked at many moments of the scene
     (head, body, arms, legs present; whole figure inside the picture). If a moving scene fails, it is made still;
     if it still fails, it is swapped for a safe drawing.
  2. Card.frame(): only ever draws the whole sketch (no partial strokes).
  3. check_frame(): every scene's rendered frames are inspected (ink in the drawing area, caption visible);
     a failure stops the run before anything is uploaded.

Frames are BGRA uint8 arrays (cairo's native layout), which ffmpeg takes as `-pix_fmt bgra`.
"""
from __future__ import annotations

import math
import os
import re
from functools import lru_cache

import cairocffi as cairo
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import draw, vary

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_BOLD = os.path.join(ROOT, "assets", "fonts", "LiberationSerif-Bold.ttf")
FONT_REG = os.path.join(ROOT, "assets", "fonts", "LiberationSerif-Regular.ttf")
PAPER = (244, 239, 227)       # RGB
INK = (24, 24, 26)
RED = (204, 41, 36)

# OWNER RULE (Dec 22 2026): crystal clear even on a 55-inch TV - the 16:9 cards are 1440p. They are written in
# 1920x1080 design units and scaled by UP (the drawings are vector strokes, so they stay sharp at any size).
UP = 2560 / 1920


def _up(v):
    return None if v is None else tuple(int(round(x * UP)) for x in v)


# layout name -> canvas size, illustration box (x, y, size), caption box (x, y, w, h), max font size
LAYOUTS = {
    "split":    (_up((1920, 1080)), _up((60, 110, 900)), _up((1010, 150, 840, 780)), round(118 * UP)),
    "top":      (_up((1920, 1080)), _up((580, 330, 760)), _up((170, 60, 1580, 300)), round(104 * UP)),
    "center":   (_up((1920, 1080)), _up(None), _up((220, 180, 1480, 720)), round(150 * UP)),
    "vertical": ((1080, 1920), (40, 700, 1000), (80, 180, 920, 520), 150),
    "thumb":    ((1280, 720), (10, 50, 640), (650, 70, 600, 580), 150),
}


@lru_cache(maxsize=4)
def paper(w: int, h: int) -> np.ndarray:
    """Cream paper with faint grain and a soft vignette, as BGRA."""
    rng = np.random.default_rng(7)
    g = rng.normal(0, 3.2, (h // 2, w // 2)).astype(np.float32)
    g = np.repeat(np.repeat(g, 2, 0), 2, 1)[:h, :w]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    v = ((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2
    shade = 1.0 - 0.06 * np.clip(v, 0, 1.5)
    img = np.empty((h, w, 4), np.uint8)
    for i, c in enumerate((PAPER[2], PAPER[1], PAPER[0])):
        img[..., i] = np.clip(c * shade + g, 0, 255)
    img[..., 3] = 255
    return img


def _fit_caption(text: str, w: int, h: int, max_size: int, bold: bool = True):
    fpath = FONT_BOLD if bold else FONT_REG
    d = ImageDraw.Draw(Image.new("L", (4, 4)))
    size = max_size
    while size > 28:
        f = ImageFont.truetype(fpath, size)
        words, lines, cur = text.split(), [], []
        for wd in words:
            t = " ".join(cur + [wd])
            if d.textlength(t, font=f) <= w or not cur:
                cur.append(wd)
            else:
                lines.append(cur)
                cur = [wd]
        if cur:
            lines.append(cur)
        lh = int(size * 1.16)
        widest = max(d.textlength(" ".join(l), font=f) for l in lines)
        if len(lines) * lh <= h and widest <= w:
            return f, lines, lh, size
        size -= 4
    return ImageFont.truetype(fpath, 28), [text.split()], 34, 28


def _norm(w: str) -> str:
    return re.sub(r"[^a-z0-9$%']", "", w.lower().replace("’", "'"))


@lru_cache(maxsize=64)
def caption_layer(text: str, underline: str, layout: str, align: str = "left"):
    """Caption as a premultiplied BGRA patch + the underline strokes (canvas coordinates)."""
    (cw, ch), _, (bx, by, bw, bh), mx = LAYOUTS[layout]
    f, lines, lh, size = _fit_caption(text, bw, bh, mx)
    img = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    total = len(lines) * lh
    y = (bh - total) // 2
    targets = [_norm(x) for x in underline.split()] if underline else []
    marks, spans = [], []
    flat = [(li, wi, wd) for li, l in enumerate(lines) for wi, wd in enumerate(l)]
    if targets:                                   # find the underline phrase as a run of words
        n = len(targets)
        for i in range(len(flat) - n + 1):
            if [_norm(flat[i + k][2]) for k in range(n)] == targets:
                spans = [(flat[i + k][0], flat[i + k][1]) for k in range(n)]
                break
    for li, l in enumerate(lines):
        line = " ".join(l)
        lw = d.textlength(line, font=f)
        x = (bw - lw) / 2 if align == "center" else 0
        d.text((x, y), line, font=f, fill=INK + (255,))
        run = None
        for wi, wd in enumerate(l):
            x0 = x + d.textlength(" ".join(l[:wi]) + (" " if wi else ""), font=f)
            x1 = x0 + d.textlength(wd.rstrip(".,!?;:"), font=f)
            if (li, wi) in spans:
                run = (run[0], x1) if run else (x0, x1)
        if run:
            uy = y + size * 1.06
            marks.append((bx + run[0] - 4, by + uy, bx + run[1] + 6, by + uy))
        y += lh
    a = np.asarray(img, np.uint16)
    alpha = a[..., 3:4]
    pre = np.concatenate([(a[..., 2::-1] * alpha // 255), alpha], axis=2).astype(np.uint8)
    return pre, (bx, by), marks, size


def _stroke_len(p: np.ndarray) -> float:
    return float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum()) if len(p) > 1 else 0.0


def _draw_sketch(ctx, sk: draw.Sketch):
    """Draw every stroke of the sketch, complete."""
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for s in sk.strokes:
        if "fog" in s:
            fx, fy, fr = s["fog"]
            g = cairo.RadialGradient(fx, fy, 0, fx, fy, fr)
            g.add_color_stop_rgba(0, 0.55, 0.55, 0.55, 0.42)
            g.add_color_stop_rgba(1, 0.55, 0.55, 0.55, 0.0)
            ctx.set_source(g)
            ctx.arc(fx, fy, fr, 0, 2 * math.pi)
            ctx.fill()
            continue
        if "glow" in s:                            # soft golden light (Bible scenes)
            gx, gy, gr, gc, ga = s["glow"]
            g = cairo.RadialGradient(gx, gy, 0, gx, gy, gr)
            g.add_color_stop_rgba(0, *gc, ga)
            g.add_color_stop_rgba(0.4, *gc, ga * 0.45)
            g.add_color_stop_rgba(1, *gc, 0.0)
            ctx.set_source(g)
            ctx.arc(gx, gy, gr, 0, 2 * math.pi)
            ctx.fill()
            continue
        if "text" in s:
            ctx.select_font_face("Liberation Serif", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(s["size"])
            ext = ctx.text_extents(s["text"])
            ctx.move_to(s["x"] - ext[2] / 2 - ext[0], s["y"] + ext[3] / 2)
            ctx.set_source_rgb(*s["color"])
            ctx.show_text(s["text"])
            ctx.new_path()
            continue
        p = s["pts"]
        if s.get("fill") is not None:
            ctx.move_to(*p[0])
            for q in p[1:]:
                ctx.line_to(*q)
            ctx.close_path()
            ctx.set_source_rgb(*s["fill"])
            ctx.fill()
        if s["w"] <= 0.5:
            continue
        ctx.move_to(*p[0])
        for q in p[1:]:
            ctx.line_to(*q)
        ctx.set_source_rgb(*s["color"])
        ctx.set_line_width(s["w"])
        ctx.stroke()


MARGIN = 8      # how far (in the 1000-unit box) a drawing may come to its edge


def sketch_problems(sk: draw.Sketch) -> list[str]:
    """What is wrong with a sketch: incomplete figures or anything outside the picture."""
    out = []
    for i, f in enumerate(sk.figures):
        missing = {"head", "torso", "arms", "legs", "face"} - set(f.get("parts", ()))
        if missing:
            out.append(f"figure {i + 1} is missing {', '.join(sorted(missing))}")
        hx, hy, r = f["head"][0], f["head"][1], f["r"]
        if hx - r < MARGIN or hx + r > 1000 - MARGIN or hy - r < MARGIN or hy + r > 1000 - MARGIN:
            out.append(f"figure {i + 1}'s head is cut off")
        for fx, fy in f["feet"] + [f["hip"]]:
            if not (MARGIN <= fx <= 1000 - MARGIN and MARGIN <= fy <= 1000 - MARGIN):
                out.append(f"figure {i + 1}'s body is cut off")
                break
    for s in sk.strokes:
        if "pts" in s and len(s["pts"]):
            p = s["pts"]
            if p[:, 0].min() < -2 or p[:, 0].max() > 1002 or p[:, 1].min() < -2 or p[:, 1].max() > 1002:
                out.append("a drawing goes outside the picture")
                break
    if not sk.strokes:
        out.append("empty drawing")
    return out


def _mark(ctx, scale: float, layout: str, w: int, h: int):
    """Small round DZ seal in the bottom-right corner."""
    r = 34 * scale
    cx, cy = w - 70 * scale, h - 70 * scale
    ctx.new_path()
    ctx.set_source_rgba(0.1, 0.1, 0.1, 0.55)
    ctx.set_line_width(2.5 * scale)
    ctx.arc(cx, cy, r, 0, 2 * math.pi)
    ctx.stroke()
    ctx.arc(cx, cy, r - 6 * scale, 0, 2 * math.pi)
    ctx.stroke()
    ctx.select_font_face("Liberation Serif", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(19 * scale)
    ext = ctx.text_extents("DZ")
    ctx.move_to(cx - ext[2] / 2 - ext[0], cy + ext[3] / 2)
    ctx.show_text("DZ")
    ctx.new_path()


class Card:
    """One scene's picture: illustration + caption, rendered for any time t."""

    def __init__(self, kind: str, params: dict | None, caption: str, underline: str = "",
                 layout: str = "split", seed: int = 0, move: bool = False, align: str = "left", mark: bool = True,
                 variant: int | None = None):
        self.kind = kind if kind in draw.SCENES else None
        self.variant = variant              # OWNER RULE: same drawing never looks the same twice (engine/vary.py)
        self._vary_off = False
        self.params = dict(params or {})
        self.params["move"] = bool(move)
        self.caption = (caption or "").strip()
        self.underline = (underline or "").strip()
        self.layout = layout if self.kind or layout != "split" else "center"
        if not self.kind and layout in ("split", "top"):
            self.layout = "center"
        self.seed = seed
        self.move = move
        self.align = "center" if self.layout == "center" else align
        self.mark = mark
        (self.w, self.h) = LAYOUTS[self.layout][0]
        self._static = None

    def _sketch(self, t: float) -> draw.Sketch:
        sk = draw.Sketch(self.seed)
        draw.SCENES[self.kind](sk, t, self.params)
        if self.variant is not None and not self._vary_off:
            note = vary.vary(sk, self.variant, self.kind, sketch_problems, draw.Sketch, draw.GROUND)
            if note == "kept original":
                self._vary_off = True
        return sk

    def problems(self, duration: float) -> list[str]:
        """Check the drawing at the start, every half second, and the end of the scene."""
        if not self.kind:
            return []
        times = [1.0] if not self.move else sorted({0.0, duration, *np.arange(0.0, duration, 0.5).tolist()})
        for t in times:
            p = sketch_problems(self._sketch(t))
            if p:
                return [f"{self.kind} at {t:.1f}s: {x}" for x in p]
        return []

    def ensure(self, duration: float, fallback: str = "thinking") -> list[str]:
        """Layer 1: make sure every frame of this scene will show complete figures, fixing it if not."""
        notes = []
        p = self.problems(duration)
        if p and self.move:
            notes.append(f"{p[0]} -> made still")
            self.move = False
            self.params["move"] = False
            p = self.problems(duration)
        if p:
            notes.append(f"{p[0]} -> replaced with '{fallback}'")
            self.kind, self.params = fallback, {"move": False}
            p = self.problems(duration)
        if p:
            raise RuntimeError(f"no safe drawing for this scene: {p[0]}")
        self._static = None
        return notes

    def frame(self, t: float, intro: bool = True) -> np.ndarray:
        """Frame at t seconds into the scene (BGRA)."""
        drawing = min(1.0, t / 0.35) if intro else 1.0          # whole drawing fades in, never half-drawn
        settled = drawing >= 1.0 and (t >= 1.25 or not intro)
        if settled and not self.move and self._static is not None:
            return self._static
        buf = paper(self.w, self.h).copy()
        surf = cairo.ImageSurface.create_for_data(memoryview(buf.reshape(-1)), cairo.FORMAT_ARGB32, self.w, self.h, self.w * 4)
        ctx = cairo.Context(surf)
        lay = LAYOUTS[self.layout]
        if self.kind and lay[1]:
            ix, iy, isz = lay[1]
            ctx.save()
            ctx.translate(ix, iy)
            ctx.scale(isz / 1000.0, isz / 1000.0)
            sk = self._sketch(t if self.move else 1.0)
            if drawing >= 1.0:
                _draw_sketch(ctx, sk)
            else:
                ctx.push_group()
                _draw_sketch(ctx, sk)
                ctx.pop_group_to_source()
                ctx.paint_with_alpha(1 - (1 - drawing) ** 2)
            ctx.restore()
        if self.caption:
            pre, (bx, by), marks, size = caption_layer(self.caption, self.underline, self.layout, self.align)
            a = min(1.0, max(0.0, (t - 0.1) / 0.35)) if intro else 1.0
            if a > 0:
                h, w = pre.shape[:2]
                dst = buf[by:by + h, bx:bx + w]
                al = pre[..., 3:4].astype(np.uint16) * int(a * 255) // 255
                src = pre.astype(np.uint16) * int(a * 255) // 255
                dst[:] = (src + dst.astype(np.uint16) * (255 - al) // 255).astype(np.uint8)
            u = min(1.0, max(0.0, (t - 0.55) / 0.5)) if intro else 1.0
            if u > 0 and marks:
                ctx.set_line_cap(cairo.LINE_CAP_ROUND)
                rng = np.random.default_rng(self.seed + 3)
                for (x0, y0, x1, y1) in marks:
                    xe = x0 + (x1 - x0) * u
                    n = 24
                    xs = np.linspace(x0, xe, n)
                    ys = y0 + np.interp(np.linspace(0, 1, n), [0, 0.5, 1], rng.normal(0, size * 0.025, 3)) \
                        + np.linspace(0, size * 0.03, n)
                    ctx.move_to(xs[0], ys[0])
                    for x, y in zip(xs[1:], ys[1:]):
                        ctx.line_to(x, y)
                    ctx.set_source_rgb(RED[0] / 255, RED[1] / 255, RED[2] / 255)
                    ctx.set_line_width(max(6, size * 0.075))
                    ctx.stroke()
        if self.mark and self.layout != "thumb":
            _mark(ctx, self.h / 1080 if self.layout != "vertical" else 1.4, self.layout, self.w, self.h)
        surf.flush()
        if settled and not self.move:
            self._static = buf
        return buf


def check_frame(card: "Card", frame: np.ndarray) -> list[str]:
    """Layer 3: look at a finished frame - the drawing and the caption must really be on it."""
    out = []
    lay = LAYOUTS[card.layout]
    if card.kind and lay[1]:
        ix, iy, isz = lay[1]
        box = frame[iy:iy + isz, ix:ix + isz, :3]
        ink = int((box.max(axis=2) < 110).sum())
        if ink < isz * isz * 0.002:
            out.append(f"drawing area nearly empty ({ink} ink pixels)")
    if card.caption:
        bx, by, bw, bh = lay[2]
        ink = int((frame[by:by + bh, bx:bx + bw, :3].max(axis=2) < 110).sum())
        if ink < 400:
            out.append("caption missing")
    return out


def save_png(frame: np.ndarray, path: str):
    Image.fromarray(frame[..., 2::-1].copy()).save(path)


def save_jpg(frame: np.ndarray, path: str):
    Image.fromarray(frame[..., 2::-1].copy()).save(path, quality=92)
