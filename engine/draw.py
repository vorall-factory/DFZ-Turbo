"""Hand-drawn illustrations in code: stick figures and props, drawn as wobbly ink strokes.

Every scene is a list of strokes in a 1000 x 1000 box (y grows downward, the ground is at y=880).
Strokes can be drawn partly (`progress` 0..1), which gives the "being sketched" effect,
and every scene takes a time `t` in seconds so some of them move (walking, chart growing, sand falling...).

SCENES maps a scene kind (what the script asks for) to its drawing function.
"""
from __future__ import annotations

import math

import numpy as np

INK = (0.09, 0.09, 0.10)
RED = (0.80, 0.16, 0.14)
GREY = (0.55, 0.55, 0.55)
GROUND = 880
GOLD = (0.93, 0.69, 0.20)
GOLD_L = (0.99, 0.86, 0.47)
BROWN = (0.52, 0.34, 0.20)
WHITE = (0.98, 0.97, 0.94)
SKY = (0.62, 0.78, 0.90)
STRIPES = [(0.78, 0.27, 0.22), (0.95, 0.72, 0.25), (0.27, 0.50, 0.72), (0.38, 0.62, 0.38), (0.55, 0.35, 0.62)]


class Sketch:
    def __init__(self, seed: int = 0):
        self.strokes: list[dict] = []
        self.figures: list[dict] = []          # every figure drawn, for the completeness check
        self.rng = np.random.default_rng(seed)

    # -------------------------------------------------- primitives
    def _wobble(self, pts: np.ndarray, amp: float) -> np.ndarray:
        if len(pts) < 2 or amp <= 0:
            return pts
        seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
        total = seg.sum()
        n = max(2, int(total / 14))
        d = np.concatenate([[0], np.cumsum(seg)])
        s = np.linspace(0, total, n)
        x = np.interp(s, d, pts[:, 0])
        y = np.interp(s, d, pts[:, 1])
        k = max(2, n // 6)
        noise = self.rng.normal(0, 1, (k, 2))
        off = np.stack([np.interp(np.linspace(0, k - 1, n), np.arange(k), noise[:, j]) for j in (0, 1)], 1)
        off *= amp
        off[0] *= 0.3
        off[-1] *= 0.3
        return np.stack([x, y], 1) + off

    def line(self, pts, w=7.0, color=INK, amp=1.6, closed=False, fill=None, dash=None):
        p = np.asarray(pts, float)
        if closed:
            p = np.vstack([p, p[:1]])
        self.strokes.append({"pts": self._wobble(p, amp), "w": w, "color": color, "fill": fill, "dash": dash})

    def seg(self, a, b, **kw):
        self.line([a, b], **kw)

    def circle(self, cx, cy, r, w=7.0, color=INK, fill=None, start=0.0, sweep=2 * math.pi, amp=1.2):
        n = max(12, int(abs(sweep) * r / 8))
        a = start + np.linspace(0, sweep, n)
        pts = np.stack([cx + r * np.cos(a), cy + r * np.sin(a)], 1)
        self.line(pts, w=w, color=color, amp=amp, fill=fill)

    def arc(self, cx, cy, r, a0, a1, **kw):
        self.circle(cx, cy, r, start=math.radians(a0), sweep=math.radians(a1 - a0), **kw)

    def rect(self, x, y, rw, rh, **kw):
        self.line([(x, y), (x + rw, y), (x + rw, y + rh), (x, y + rh)], closed=True, **kw)

    def dot(self, x, y, r=6, color=INK):
        self.circle(x, y, r, w=2, color=color, fill=color, amp=0)

    def curve(self, pts, **kw):
        """Smooth curve through control points (Catmull-Rom)."""
        p = np.asarray(pts, float)
        if len(p) < 3:
            return self.line(p, **kw)
        p = np.vstack([p[0], p, p[-1]])
        out = []
        for i in range(1, len(p) - 2):
            p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
            for t in np.linspace(0, 1, 12, endpoint=False):
                t2, t3 = t * t, t * t * t
                out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                                  + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
        out.append(p[-2])
        self.line(out, **kw)

    def text(self, x, y, s, size=40, color=INK):
        self.strokes.append({"text": s, "x": x, "y": y, "size": size, "color": color})

    def ground(self, x0=40, x1=960, y=GROUND):
        self.line([(x0, y), (x1, y)], w=5, amp=2.0)


# ------------------------------------------------------------------ stick figure
L_TORSO, L_UA, L_FA, L_TH, L_SH, R_HEAD = 170, 92, 88, 118, 116, 46


def _pt(o, ang, ln):
    a = math.radians(ang)
    return (o[0] + ln * math.sin(a), o[1] + ln * math.cos(a))


POSES = {
    #          lean, l_ua, l_fa, r_ua, r_fa, l_th, l_sh, r_th, r_sh
    "stand":     (0, -14, -6, 14, 6, -9, -9, 9, 9),
    "point":     (0, -14, -6, 95, 92, -9, -9, 9, 9),
    "think":     (0, -14, -6, 25, 170, -9, -9, 9, 9),
    "celebrate": (0, -150, -168, 150, 168, -12, -12, 12, 12),
    "shocked":   (-4, -110, -150, 110, 150, -14, -14, 14, 14),
    "slump":     (16, -6, -2, 8, 4, -8, -8, 8, 8),
    "shrug":     (0, -70, -150, 70, 150, -9, -9, 9, 9),
    "hold":      (0, -14, -6, 40, 120, -9, -9, 9, 9),
    "reach":     (-6, -14, -6, 150, 160, -9, -9, 18, 30),
    "present":   (0, -14, -6, 75, 60, -9, -9, 9, 9),
    # seated poses (legs point forward = to the screen right)
    "sit":       (4, -12, 20, 14, 40, 88, 4, 92, 4),
    "sit_type":  (10, 40, 92, 48, 96, 88, 4, 92, 4),
    "head_hands": (26, 30, 175, 40, 185, 84, -2, 90, 2),
    "sit_relax": (-22, -160, -40, 160, 40, 80, 30, 86, 36),
    # Bible scenes
    "pray":       (-2, 35, 165, 45, 160, -9, -9, 9, 9),          # hands together in front of the chest
    "kneel_pray": (-6, 35, 165, 45, 160, 10, -92, 18, -88),      # use with seat=ground-116*s
    "kneel":      (-4, -14, -6, 14, 6, 10, -92, 18, -88),
    "sit_ground": (10, 60, 110, 70, 100, 125, 40, 120, 44),       # knees up; use with seat=ground-22*s
    "hug":        (0, 70, 100, 82, 96, -9, -9, 9, 9),
    "bless":      (0, -14, -6, 140, 162, -9, -9, 9, 9),           # one hand raised
    "carry":      (0, 55, 150, 65, 145, -9, -9, 9, 9),            # holding something up in front
}


def figure(sk: Sketch, x: float, ground: float = GROUND, pose: str = "stand", s: float = 1.0,
           face: str = "neutral", look: float = 0.0, t: float = 0.0, walk: bool = False,
           seat: float | None = None, flip: bool = False, w: float = 7.5, color=INK, bob: bool = False,
           robe=None, sash=None, beard=None, hair=None, crown: bool = False, up: bool = False):
    """Draw a stick figure. x = hip position. `seat` = hip height when seated."""
    lean, lua, lfa, rua, rfa, lth, lsh, rth, rsh = POSES.get(pose, POSES["stand"])
    if walk:
        ph = math.sin(t * 2 * math.pi * 1.6)
        lth, rth = -22 * ph - 14, 22 * ph + 14         # legs never line up into one
        lsh, rsh = lth - max(0, 30 * ph), rth - max(0, -30 * ph)
        lua, rua = 20 * ph - 12, -20 * ph + 12
        lfa, rfa = lua + 18, rua + 18
    if flip:
        lean = -lean
        lua, lfa, rua, rfa = -rua, -rfa, -lua, -lfa
        lth, lsh, rth, rsh = -rth, -rsh, -lth, -lsh
        look = -look
    seated = seat is not None
    if seated:
        hip = (x, seat)
    else:
        legy = (L_TH + L_SH) * s * max(math.cos(math.radians(lth)), math.cos(math.radians(rth)))
        hip = (x, ground - legy)
    if bob:
        hip = (hip[0], hip[1] + 4 * math.sin(t * 2 * math.pi * 0.5))
    if walk:
        hip = (hip[0], hip[1] - 5 * abs(math.sin(t * 2 * math.pi * 1.6)))
    sh = _pt(hip, 180 + lean, L_TORSO * s)
    neck = _pt(sh, 180 + lean, 14 * s)
    head = _pt(neck, 180 + lean, R_HEAD * s)
    kw = dict(w=w * s ** 0.5, color=color)
    sk.seg(hip, sh, **kw)
    sk.seg(sh, neck, **kw)
    for th, shn in ((lth, lsh), (rth, rsh)):
        k = _pt(hip, th, L_TH * s)
        sk.line([hip, k, _pt(k, shn, L_SH * s)], **kw)
    if robe is not None:                            # Bible-time robe over the body (arms are drawn on top)
        _robe(sk, hip, sh, s, robe, seated)
        if sash is not None:
            sk.seg((sh[0] - 16 * s, sh[1] + 10 * s), (hip[0] + 22 * s, hip[1] - 6 * s), w=9 * s, color=sash, amp=0.6)
    if pose == "head_hands":                       # elbows on knees, hands on the sides of the head
        fwd = -1 if flip else 1
        for d in (-1, 1):
            e = (hip[0] + fwd * (92 + 10 * d) * s, hip[1] - 26 * s)
            sk.line([sh, e, (head[0] + d * R_HEAD * 0.95 * s, head[1] + 14 * s)], **kw)
    else:
        for ua, fa in ((lua, lfa), (rua, rfa)):
            e = _pt(sh, ua, L_UA * s)
            sk.line([sh, e, _pt(e, fa, L_FA * s)], **kw)
    if hair == "long":                              # shoulder-length hair, drawn behind the head
        for d in (-1, 1):
            sk.curve([(head[0] + d * 30 * s, head[1] - 30 * s), (head[0] + d * 52 * s, head[1] + 10 * s),
                      (head[0] + d * 44 * s, head[1] + 60 * s)], w=13 * s, color=BROWN, amp=0.6)
    sk.circle(head[0], head[1], R_HEAD * s, fill=(0.98, 0.97, 0.94), **kw)
    if hair == "long":
        sk.arc(head[0], head[1], R_HEAD * s, 200, 340, w=12 * s, color=BROWN, amp=0.4)
    if beard is not None:
        sk.arc(head[0], head[1] + 6 * s, R_HEAD * 0.86 * s, 15, 165, w=3 * s, color=INK,
               fill=beard if isinstance(beard, tuple) else BROWN, amp=0.4)
    if crown:
        cx_, top_ = head[0], head[1] - R_HEAD * s
        sk.line([(cx_ - 34 * s, top_ + 6 * s), (cx_ - 34 * s, top_ - 34 * s), (cx_ - 17 * s, top_ - 14 * s),
                 (cx_, top_ - 40 * s), (cx_ + 17 * s, top_ - 14 * s), (cx_ + 34 * s, top_ - 34 * s),
                 (cx_ + 34 * s, top_ + 6 * s)], closed=True, w=4 * s, fill=GOLD, amp=0.4)
    _face(sk, head, s, face, look, t, up=up, beard=beard is not None)
    feet = [_pt(_pt(hip, th, L_TH * s), shn, L_SH * s) for th, shn in ((lth, lsh), (rth, rsh))]
    sk.figures.append({"head": head, "r": R_HEAD * s, "hip": hip, "shoulder": sh, "feet": feet,
                       "parts": {"head", "torso", "arms", "legs", "face"}})
    return {"hip": hip, "head": head, "shoulder": sh,
            "r_hand": _pt(_pt(sh, rua, L_UA * s), rfa, L_FA * s),
            "l_hand": _pt(_pt(sh, lua, L_UA * s), lfa, L_FA * s)}


def _face(sk, head, s, face, look, t, up=False, beard=False):
    hx, hy = head
    if up:
        hy -= 7 * s
    ex = 15 * s
    lx = look * 9 * s
    blink = (t % 3.7) < 0.12
    for d in (-1, 1):
        cx = hx + d * ex + lx
        if face == "happy":
            sk.arc(cx, hy - 4 * s, 7 * s, 200, 340, w=4 * s)
        elif blink or face == "calm":
            sk.seg((cx - 6 * s, hy - 4 * s), (cx + 6 * s, hy - 4 * s), w=4 * s, amp=0)
        else:
            sk.dot(cx, hy - 4 * s, 4.5 * s)
    my = hy + 18 * s
    mx = hx + lx * 0.6
    if beard:
        my -= 2 * s
    if face in ("happy", "calm"):
        sk.arc(mx, my - 8 * s, 14 * s, 25, 155, w=4 * s, amp=0.4)
    elif face in ("worried", "sad"):
        sk.arc(mx, my + 10 * s, 13 * s, 205, 335, w=4 * s, amp=0.4)
        for d in (-1, 1):
            sk.seg((hx + d * 8 * s + lx, hy - 16 * s), (hx + d * 22 * s + lx, hy - 12 * s), w=3.5 * s, amp=0)
    elif face == "shocked":
        sk.circle(mx, my, 7 * s, w=4 * s, amp=0)
    elif face == "thinking":
        sk.seg((mx - 6 * s, my), (mx + 10 * s, my - 3 * s), w=4 * s, amp=0)
        sk.seg((hx + 8 * s + lx, hy - 18 * s), (hx + 22 * s + lx, hy - 22 * s), w=3.5 * s, amp=0)
    else:
        sk.seg((mx - 8 * s, my), (mx + 8 * s, my), w=4 * s, amp=0)


def _robe(sk, hip, sh, s, robe, seated):
    """A robe from the shoulders to the knees (or the lap when seated). robe = colour or "stripes"."""
    if seated:
        bot = (hip[0], hip[1] + 34 * s)
    else:
        bot = (hip[0] + (hip[0] - sh[0]) * 0.55, hip[1] + (hip[1] - sh[1]) * 0.62)
    top = (sh[0], sh[1] + 6 * s)
    tl, tr = (top[0] - 26 * s, top[1]), (top[0] + 26 * s, top[1])
    bl, br = (bot[0] - 66 * s, bot[1]), (bot[0] + 66 * s, bot[1])
    if robe == "stripes":                           # Joseph's coat of many colours
        n = 6
        for i in range(n):
            a, b = i / n, (i + 1) / n
            lerp = lambda p, q, f: (p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f)
            sk.line([lerp(tl, bl, a), lerp(tr, br, a), lerp(tr, br, b), lerp(tl, bl, b)], closed=True, w=0.1,
                    fill=STRIPES[i % len(STRIPES)], amp=0)
        sk.line([tl, tr, br, bl], closed=True, w=7 * s ** 0.5, amp=1.0)
    else:
        sk.line([tl, tr, br, bl], closed=True, w=7 * s ** 0.5, fill=robe, amp=1.0)


# ------------------------------------------------------------------ props
def bed(sk, x0=120, x1=640):
    top = 640
    sk.line([(x0, 470), (x0, GROUND)], w=8)
    sk.line([(x0 + 28, 500), (x0 + 28, GROUND - 20)], w=6)
    sk.line([(x0, 500), (x0 + 28, 500)], w=6)
    sk.line([(x0, top), (x1, top), (x1, top + 90), (x0, top + 90)], w=7)
    sk.curve([(x0 + 40, top), (x0 + 70, top - 40), (x0 + 170, top - 42), (x0 + 200, top - 2)], w=6)
    sk.curve([(x0 + 260, top + 10), (x0 + 380, top + 60), (x1 - 40, top + 40), (x1, top + 90)], w=5)
    sk.line([(x1 - 30, top + 90), (x1 - 30, GROUND)], w=7)
    sk.line([(x0 + 60, top + 90), (x0 + 60, GROUND)], w=7)


def laptop(sk, x, y, s=1.0, screen=None):
    sk.line([(x, y), (x + 150 * s, y), (x + 170 * s, y + 14 * s), (x - 20 * s, y + 14 * s)], closed=True, w=6)
    sk.line([(x + 6 * s, y), (x + 20 * s, y - 100 * s), (x + 150 * s, y - 100 * s), (x + 140 * s, y)], w=6)
    if screen == "app":
        sk.rect(x + 36 * s, y - 86 * s, 40 * s, 70 * s, w=3.5)
        for k in range(3):
            sk.seg((x + 88 * s, y - 78 * s + k * 22 * s), (x + 132 * s, y - 78 * s + k * 22 * s), w=3.5)
    elif screen == "chart":
        sk.line([(x + 34 * s, y - 20 * s), (x + 70 * s, y - 48 * s), (x + 96 * s, y - 36 * s), (x + 136 * s, y - 84 * s)],
                w=4, color=RED)


def desk(sk, x0=360, x1=860, y=640):
    sk.line([(x0, y), (x1, y)], w=8)
    sk.line([(x0 + 30, y), (x0 + 30, GROUND)], w=7)
    sk.line([(x1 - 30, y), (x1 - 30, GROUND)], w=7)


def chair(sk, x, seat=650):
    sk.line([(x - 70, seat), (x + 60, seat)], w=7)
    sk.line([(x - 60, seat), (x - 60, GROUND)], w=6)
    sk.line([(x + 50, seat), (x + 50, GROUND)], w=6)
    sk.line([(x - 70, seat), (x - 80, seat - 200)], w=7)


def clock(sk, cx, cy, r, t=0.0, spin=False):
    sk.circle(cx, cy, r, w=7)
    for k in range(12):
        a = k * math.pi / 6
        sk.seg((cx + 0.82 * r * math.sin(a), cy - 0.82 * r * math.cos(a)),
               (cx + 0.92 * r * math.sin(a), cy - 0.92 * r * math.cos(a)), w=4, amp=0)
    am = (t * 1.6 if spin else 0.0) + 1.0
    ah = am / 12 + 4.3
    sk.seg((cx, cy), (cx + 0.75 * r * math.sin(am), cy - 0.75 * r * math.cos(am)), w=6, amp=0)
    sk.seg((cx, cy), (cx + 0.5 * r * math.sin(ah), cy - 0.5 * r * math.cos(ah)), w=8, amp=0)


def robot(sk, x, ground=GROUND, s=1.0, t=0.0):
    b = 3 * math.sin(t * 3)
    sk.rect(x - 70 * s, ground - 330 * s + b, 140 * s, 170 * s, w=7)          # body
    sk.rect(x - 58 * s, ground - 470 * s + b, 116 * s, 100 * s, w=7)          # head
    sk.seg((x, ground - 470 * s + b), (x, ground - 510 * s + b), w=5)
    sk.circle(x, ground - 520 * s + b, 10 * s, w=5, color=RED, fill=RED)
    for d in (-1, 1):
        sk.circle(x + d * 26 * s, ground - 425 * s + b, 12 * s, w=5)
        sk.line([(x + d * 70 * s, ground - 310 * s + b), (x + d * 120 * s, ground - 240 * s),
                 (x + d * 112 * s, ground - 180 * s)], w=7)
        sk.line([(x + d * 35 * s, ground - 160 * s + b), (x + d * 40 * s, ground)], w=8)
    sk.seg((x - 26 * s, ground - 392 * s + b), (x + 26 * s, ground - 392 * s + b), w=5, amp=0)
    sk.rect(x - 34 * s, ground - 290 * s + b, 68 * s, 40 * s, w=4)


def coins(sk, x, y, n=3):
    for k in range(n):
        sk.circle(x + k * 6, y - k * 18, 30, w=5, fill=(0.98, 0.97, 0.94))
    sk.text(x + (n - 1) * 6, y - (n - 1) * 18 + 2, "$", 36)


def chart(sk, x0, y0, x1, y1, t=0.0, up=True, animate=False):
    sk.line([(x0, y0), (x0, y1), (x1, y1)], w=6)
    pts = [(0, 0.15), (0.2, 0.3), (0.35, 0.22), (0.55, 0.5), (0.7, 0.45), (1.0, 0.9)]
    if not up:
        pts = [(a, 1.0 - b * 0.9) for a, b in pts]
        pts[-1] = (1.0, 0.08)
    frac = min(1.0, t / 2.5) if animate else 1.0
    keep = [p for p in pts if p[0] <= frac + 1e-6]
    if len(keep) >= 2:
        P = [(x0 + 20 + a * (x1 - x0 - 60), y1 - 20 - b * (y1 - y0 - 40)) for a, b in keep]
        sk.line(P, w=7, color=RED)
        if frac >= 1.0:
            (ax, ay), (bx, by) = P[-2], P[-1]
            ang = math.atan2(by - ay, bx - ax)
            for d in (2.5, -2.5):
                sk.seg((bx, by), (bx - 34 * math.cos(ang + d / 6), by - 34 * math.sin(ang + d / 6)), w=7, color=RED)


def lightbulb(sk, cx, cy, s=1.0, t=0.0, glow=True):
    sk.circle(cx, cy, 62 * s, w=7, fill=(1.0, 0.95, 0.75) if glow else None)
    sk.line([(cx - 28 * s, cy + 56 * s), (cx - 26 * s, cy + 100 * s), (cx + 26 * s, cy + 100 * s), (cx + 28 * s, cy + 56 * s)], w=6)
    for k in range(3):
        sk.seg((cx - 26 * s, cy + (72 + k * 10) * s), (cx + 26 * s, cy + (72 + k * 10) * s), w=3.5)
    if glow:
        pulse = 1 + 0.12 * math.sin(t * 5)
        for k in range(8):
            a = -math.pi / 2 + (k - 3.5) * 0.4
            r0, r1 = 82 * s * pulse, 118 * s * pulse
            sk.seg((cx + r0 * math.cos(a), cy + r0 * math.sin(a)), (cx + r1 * math.cos(a), cy + r1 * math.sin(a)), w=5)


def phone(sk, x, y, s=1.0):
    sk.rect(x, y, 56 * s, 96 * s, w=5)
    sk.seg((x + 18 * s, y + 86 * s), (x + 38 * s, y + 86 * s), w=3, amp=0)


def palm(sk, x, ground=GROUND):
    sk.curve([(x, ground), (x + 14, ground - 160), (x + 40, ground - 330)], w=9)
    top = (x + 40, ground - 330)
    for dx, dy in ((-150, 40), (-110, -50), (20, -90), (140, -40), (150, 50)):
        sk.curve([top, (top[0] + dx * 0.5, top[1] + dy * 0.6 - 30), (top[0] + dx, top[1] + dy)], w=6)


def sun(sk, cx, cy, r=50, t=0.0):
    sk.circle(cx, cy, r, w=6)
    for k in range(10):
        a = k * math.pi / 5 + t * 0.3
        sk.seg((cx + (r + 16) * math.cos(a), cy + (r + 16) * math.sin(a)),
               (cx + (r + 40) * math.cos(a), cy + (r + 40) * math.sin(a)), w=5)


def globe(sk, cx, cy, r, t=0.0):
    sk.circle(cx, cy, r, w=7)
    sk.line([(cx - r, cy), (cx + r, cy)], w=4)
    off = (t * 30) % (r * 0.8)
    for k in (-1, 0, 1):
        rx = abs(r * 0.5 * k + off - r * 0.4) + 10
        n = 30
        a = np.linspace(-math.pi / 2, math.pi / 2, n)
        sk.line(np.stack([cx + rx * np.cos(a) * (1 if k >= 0 else -1), cy + r * np.sin(a)], 1), w=4)
    for k in (-1, 1):
        sk.line([(cx - r * 0.87, cy + k * r * 0.5), (cx + r * 0.87, cy + k * r * 0.5)], w=4)


def signpost(sk, x, labels=("A", "B")):
    sk.line([(x, GROUND), (x, 380)], w=9)
    sk.line([(x - 10, 410), (x + 210, 410), (x + 250, 450), (x + 210, 490), (x - 10, 490)], closed=True, w=6)
    sk.line([(x + 10, 530), (x - 210, 530), (x - 250, 570), (x - 210, 610), (x + 10, 610)], closed=True, w=6)
    sk.text(x + 110, 450, labels[0][:10], 40)
    sk.text(x - 110, 570, labels[1][:10], 40)


def door(sk, x, light=True):
    sk.rect(x, 360, 200, GROUND - 360, w=8)
    sk.line([(x + 200, 360), (x + 300, 400), (x + 300, GROUND - 10), (x + 200, GROUND)], w=6)
    sk.dot(x + 280, 640, 7)
    if light:
        for k in range(5):
            yy = 420 + k * 95
            sk.seg((x + 30, yy), (x + 170, yy + 30), w=3, color=GREY)


def cage(sk, cx, w_=360, top=360):
    x0, x1 = cx - w_ / 2, cx + w_ / 2
    sk.arc(cx, top + 40, w_ / 2, 180, 360, w=7)
    sk.line([(x0, top + 40), (x0, GROUND)], w=7)
    sk.line([(x1, top + 40), (x1, GROUND)], w=7)
    sk.line([(x0, GROUND), (x1, GROUND)], w=7)
    for k in range(1, 6):
        xx = x0 + k * w_ / 6
        if k in (4, 5):
            continue                                   # the open part
        sk.line([(xx, top + 40 - math.sqrt(max(0, (w_ / 2) ** 2 - (xx - cx) ** 2)) + 6), (xx, GROUND)], w=4)


def chain_link(sk, cx, cy, ang=0.0, broken=False):
    a = math.radians(ang)
    pts = []
    for k in range(40):
        u = k / 39 * 2 * math.pi
        px, py = 34 * math.cos(u), 18 * math.sin(u)
        pts.append((cx + px * math.cos(a) - py * math.sin(a), cy + px * math.sin(a) + py * math.cos(a)))
    if broken:
        pts = pts[4:-4]
    sk.line(pts, w=6, amp=0.8)


def mountain(sk, peak=(560, 360)):
    sk.line([(60, GROUND), (330, 520), (420, 600), peak, (900, GROUND)], w=8)
    sk.line([(peak[0] - 70, peak[1] + 110), (peak[0] - 20, peak[1] + 80), (peak[0] + 10, peak[1] + 120),
             (peak[0] + 60, peak[1] + 90)], w=5)


def flag(sk, x, y):
    sk.line([(x, y), (x, y - 160)], w=6)
    sk.line([(x, y - 160), (x + 90, y - 135), (x, y - 110)], w=6, color=RED, fill=RED)


def hourglass(sk, cx, cy, t=0.0):
    h, w_ = 300, 200
    sk.seg((cx - w_ / 2 - 20, cy - h / 2), (cx + w_ / 2 + 20, cy - h / 2), w=8)
    sk.seg((cx - w_ / 2 - 20, cy + h / 2), (cx + w_ / 2 + 20, cy + h / 2), w=8)
    sk.line([(cx - w_ / 2, cy - h / 2), (cx - 12, cy - 8), (cx - w_ / 2, cy + h / 2)], w=7)
    sk.line([(cx + w_ / 2, cy - h / 2), (cx + 12, cy - 8), (cx + w_ / 2, cy + h / 2)], w=7)
    f = (t / 8.0) % 1.0
    top_h = 110 * (1 - f) + 10
    sk.line([(cx - top_h * 0.8, cy - 20 - top_h), (cx + top_h * 0.8, cy - 20 - top_h), (cx, cy - 14)],
            closed=True, w=3, fill=(0.85, 0.72, 0.45))
    bot = 20 + 110 * f
    sk.line([(cx - w_ / 2 + 14, cy + h / 2 - 6), (cx + w_ / 2 - 14, cy + h / 2 - 6), (cx, cy + h / 2 - 6 - bot)],
            closed=True, w=3, fill=(0.85, 0.72, 0.45))
    for k in range(3):
        yy = cy - 6 + ((t * 120 + k * 30) % 90)
        sk.dot(cx, yy, 3, color=(0.6, 0.45, 0.2))


def mirror(sk, cx, cy):
    sk.circle(cx, cy, 170, w=8)
    sk.line([(cx, cy + 170), (cx, GROUND)], w=8)
    sk.line([(cx - 90, GROUND), (cx + 90, GROUND)], w=8)


def question(sk, x, y, s=1.0, color=INK):
    sk.text(x, y, "?", int(120 * s), color)


def gears(sk, cx, cy, r=60, t=0.0):
    for (gx, gy, rr, dirn) in ((cx, cy, r, 1), (cx + r * 1.7, cy + r * 0.5, r * 0.7, -1)):
        sk.circle(gx, gy, rr, w=6)
        sk.circle(gx, gy, rr * 0.3, w=5)
        for k in range(8):
            a = k * math.pi / 4 + dirn * t * 1.2
            sk.seg((gx + rr * math.cos(a), gy + rr * math.sin(a)),
                   (gx + (rr + 20) * math.cos(a), gy + (rr + 20) * math.sin(a)), w=9, amp=0)


def stairs(sk, x0=200, steps=5):
    pts = [(x0, GROUND)]
    for k in range(steps):
        x, y = pts[-1]
        pts += [(x, y - 90), (x + 110, y - 90)]
    sk.line(pts, w=7)
    return pts


def ai_chip(sk, cx, cy, s=1.0, t=0.0):
    r = 120 * s
    sk.rect(cx - r, cy - r, 2 * r, 2 * r, w=8)
    sk.rect(cx - r * 0.55, cy - r * 0.55, r * 1.1, r * 1.1, w=5)
    sk.text(cx, cy, "AI", int(80 * s))
    for k in range(5):
        o = -r * 0.8 + k * r * 0.4
        for (a, b) in (((cx + o, cy - r), (cx + o, cy - r - 50 * s)), ((cx + o, cy + r), (cx + o, cy + r + 50 * s)),
                       ((cx - r, cy + o), (cx - r - 50 * s, cy + o)), ((cx + r, cy + o), (cx + r + 50 * s, cy + o))):
            sk.seg(a, b, w=5)
    pulse = (t * 1.5) % 1.0
    sk.circle(cx, cy, r * (1.3 + 0.6 * pulse), w=3, color=RED)


def house(sk, x, ground=GROUND, w_=300):
    sk.line([(x, ground), (x, ground - 220), (x + w_, ground - 220), (x + w_, ground)], w=7)
    sk.line([(x - 30, ground - 210), (x + w_ / 2, ground - 380), (x + w_ + 30, ground - 210)], w=8)
    sk.rect(x + w_ / 2 - 40, ground - 130, 80, 130, w=6)


def calendar(sk, x, y, w_=300, h=260, crossed=0):
    sk.rect(x, y, w_, h, w=7)
    sk.line([(x, y + 60), (x + w_, y + 60)], w=6)
    for r in range(3):
        for c in range(5):
            cx, cy = x + 30 + c * 56, y + 95 + r * 55
            sk.rect(cx - 16, cy - 16, 32, 32, w=3)
            if r * 5 + c < crossed:
                sk.seg((cx - 16, cy - 16), (cx + 16, cy + 16), w=4, color=RED)


def crowd(sk, n=6, x0=120, step=130, odd=3, t=0.0):
    for k in range(n):
        if k == odd:
            figure(sk, x0 + k * step, pose="celebrate", s=0.62, face="happy", t=t, bob=True, color=RED)
        else:
            figure(sk, x0 + k * step, pose="slump", s=0.62, face="neutral", t=t, color=GREY)


def briefcase(sk, x, y):
    sk.rect(x, y, 130, 90, w=6)
    sk.line([(x + 40, y), (x + 40, y - 22), (x + 90, y - 22), (x + 90, y)], w=5)


def road(sk, t=0.0):
    sk.line([(300, GROUND), (520, 420)], w=6)
    sk.line([(900, GROUND), (560, 420)], w=6)
    off = (t * 0.25) % 1.0
    for k in range(5):
        f0 = ((k + off) / 5.0) ** 1.4
        f1 = min(1.0, f0 + 0.07)
        y0, y1 = GROUND - f0 * 460, GROUND - f1 * 460
        x0, x1 = 600 - 60 * f0, 600 - 60 * f1
        sk.line([(x0, y0), (x1, y1)], w=max(2.5, 8 * (1 - f0)), amp=0.5)


# ------------------------------------------------------------------ scenes
def s_worried_bed(sk, t, p):
    bed(sk)
    figure(sk, 400, pose="head_hands", seat=650, face="worried", t=t, bob=True)


def s_road_future(sk, t, p):
    sk.ground(40, 960, GROUND)
    sk.strokes.append({"fog": (520, 380, 260)})
    road(sk, t)
    figure(sk, 150 + (min(t, 6.0) * 22 if p.get("move") else 0), pose="stand", walk=bool(p.get("move")), t=t, s=0.95, look=0.6)


def s_laptop_beach(sk, t, p):
    sk.ground(40, 960, GROUND)
    sun(sk, 820, 170, 55, t)
    palm(sk, 120)
    # beach chair
    sk.line([(380, GROUND), (480, 700), (720, 700)], w=7)
    sk.line([(470, 700), (420, 520)], w=7)
    sk.line([(700, 700), (720, GROUND)], w=6)
    figure(sk, 520, pose="sit_type", seat=690, face="happy", t=t, bob=True)
    laptop(sk, 610, 640, 0.9, screen=p.get("screen", "chart"))
    for k in range(3):
        x = 130 + k * 300 + (t * 20) % 60
        sk.curve([(x, 930), (x + 30, 915), (x + 60, 930), (x + 90, 915)], w=4)


def s_cubicle(sk, t, p):
    sk.ground()
    desk(sk, 380, 900, 640)
    chair(sk, 300)
    figure(sk, 300, pose="sit_type", seat=650, face="sad", t=t)
    laptop(sk, 430, 640, 1.0)
    clock(sk, 720, 250, 90, t, spin=bool(p.get("move")))


def s_robot_vs_human(sk, t, p):
    sk.ground()
    robot(sk, 680, s=1.05, t=t)
    figure(sk, 260, pose="shrug" if p.get("shrug") else "think", face="thinking", look=1, t=t)
    question(sk, 430, 300)


def s_chart_up(sk, t, p):
    chart(sk, 380, 150, 940, 760, t=t, up=True, animate=bool(p.get("move")))
    figure(sk, 210, pose="point", face="happy", t=t, look=1)
    coins(sk, 760, 860, 3)


def s_chart_down(sk, t, p):
    chart(sk, 380, 150, 940, 760, t=t, up=False, animate=bool(p.get("move")))
    figure(sk, 210, pose="shocked", face="shocked", t=t, look=1)


def s_break_chains(sk, t, p):
    sk.ground()
    fig = figure(sk, 500, pose="celebrate", face="happy", t=t, bob=True)
    for hand, d in ((fig["l_hand"], -1), (fig["r_hand"], 1)):
        chain_link(sk, hand[0] + d * 40, hand[1] + 40, 60 * d, broken=True)
        chain_link(sk, hand[0] + d * 90, hand[1] + 100 + t * 30 % 40, 20 * d)
    briefcase(sk, 140, GROUND - 90)
    sk.text(205, GROUND - 40, "9-5", 30)


def s_crossroads(sk, t, p):
    sk.ground()
    labels = p.get("labels") or ["NEW", "OLD"]
    signpost(sk, 600, (str(labels[0]), str(labels[1] if len(labels) > 1 else "")))
    figure(sk, 230, pose="think", face="thinking", look=1, t=t)


def s_lightbulb(sk, t, p):
    sk.ground()
    figure(sk, 480, pose="point" if p.get("point") else "celebrate", face="happy", t=t)
    lightbulb(sk, 480, 190, 1.0, t)


def s_phone_scroll(sk, t, p):
    sk.ground()
    chair(sk, 420, 660)
    fig = figure(sk, 420, pose="sit", seat=660, face="calm", look=1, t=t)
    h = fig["r_hand"]
    phone(sk, h[0] - 10, h[1] - 120, 1.1)
    for k in range(4):
        yy = 250 + ((t * 60 + k * 60) % 240)
        sk.line([(700, yy), (860, yy)], w=4, color=GREY)
    sk.rect(680, 220, 200, 300, w=5)


def s_big_clock(sk, t, p):
    sk.ground()
    clock(sk, 600, 400, 260, t, spin=True)
    figure(sk, 200, pose="shocked", face="shocked", s=0.8, t=t, look=1)


def s_climb_stairs(sk, t, p):
    pts = stairs(sk, 160, 5)
    k = int(min(4, (t * 0.6))) if p.get("move") else 2
    x, y = pts[2 * k + 1]
    figure(sk, x + 50, ground=y, pose="stand", walk=bool(p.get("move")), t=t, s=0.7, face="happy", look=1)
    flag(sk, pts[-1][0] - 30, pts[-1][1])


def s_crowd(sk, t, p):
    sk.ground()
    crowd(sk, 6, 110, 150, 3, t)


def s_globe(sk, t, p):
    sk.ground()
    globe(sk, 630, 420, 230, t)
    figure(sk, 220, pose="point", face="happy", look=1, t=t)
    a = t * 0.8
    px, py = 630 + 300 * math.cos(a), 420 - 260 * math.sin(a) * 0.5 - 100
    sk.line([(px - 30, py), (px + 30, py), (px + 10, py - 14)], w=5)


def s_ai_chip(sk, t, p):
    sk.ground()
    ai_chip(sk, 620, 400, 1.0, t)
    figure(sk, 210, pose="shocked" if p.get("shocked") else "think", face="thinking", look=1, t=t)


def s_build_app(sk, t, p):
    sk.ground()
    desk(sk, 300, 880, 650)
    figure(sk, 240, pose="sit_type", seat=660, face="happy", t=t)
    laptop(sk, 380, 650, 1.1, screen="app")
    gears(sk, 650, 280, 60, t)
    lightbulb(sk, 830, 200, 0.6, t)


def s_door(sk, t, p):
    sk.ground()
    door(sk, 560)
    move = bool(p.get("move"))
    figure(sk, 220 + (min(t, 6.0) * 45 if move else 0), pose="stand", walk=move, t=t, face="happy", look=1)


def s_cage(sk, t, p):
    cage(sk, 380)
    move = bool(p.get("move"))
    figure(sk, 430 + (min(t, 6) * 55 if move else 280), pose="celebrate" if not move else "stand",
           walk=move, t=t, face="happy", look=1, s=0.85)


def s_mountain(sk, t, p):
    mountain(sk)
    flag(sk, 600, 362)
    figure(sk, 525, ground=372, pose="celebrate", face="happy", s=0.55, t=t, bob=True)


def s_hourglass(sk, t, p):
    sk.ground()
    hourglass(sk, 640, 520, t)
    figure(sk, 230, pose="think", face="worried", look=1, t=t)


def s_mirror(sk, t, p):
    sk.ground()
    mirror(sk, 640, 420)
    figure(sk, 250, pose="stand", face="thinking", look=1, t=t)
    question(sk, 640, 420, 1.2, GREY)


def s_thinking(sk, t, p):
    sk.ground()
    figure(sk, 420, pose="think", face="thinking", t=t, look=0.6)
    for k, (x, y, sz) in enumerate(((610, 260, 0.7), (700, 170, 1.0), (560, 140, 0.5))):
        question(sk, x, y + 6 * math.sin(t * 2 + k), sz)


def s_walk(sk, t, p):
    sk.ground()
    span = 700.0                                   # walk back and forth, never off the page
    d = (t * 70) % (2 * span)
    x = 150 + (d if d <= span else 2 * span - d)
    figure(sk, x, pose="stand", walk=True, t=t, face="calm", look=1 if d <= span else -1, flip=d > span)


def s_house(sk, t, p):
    sk.ground()
    house(sk, 520)
    figure(sk, 260, pose="point", face="thinking", look=1, t=t)
    coins(sk, 420, GROUND - 10, 2)


def s_calendar(sk, t, p):
    sk.ground()
    calendar(sk, 520, 220, crossed=int(min(15, t * 3)) if p.get("move") else 9)
    figure(sk, 260, pose="slump" if p.get("tired") else "think", face="sad" if p.get("tired") else "thinking", look=1, t=t)


def s_two_people(sk, t, p):
    sk.ground()
    figure(sk, 300, pose="present", face="happy", look=1, t=t)
    figure(sk, 680, pose="think", face="thinking", look=-1, t=t, flip=True)


def s_money_stack(sk, t, p):
    sk.ground()
    for k in range(4):
        coins(sk, 560 + k * 80, GROUND - 10, 2 + k)
    figure(sk, 260, pose="celebrate" if p.get("happy", True) else "shrug", face="happy", t=t, bob=True)


SCENES = {
    "worried_bed": s_worried_bed, "road_future": s_road_future, "laptop_beach": s_laptop_beach,
    "cubicle": s_cubicle, "robot_vs_human": s_robot_vs_human, "chart_up": s_chart_up,
    "chart_down": s_chart_down, "break_chains": s_break_chains, "crossroads": s_crossroads,
    "lightbulb": s_lightbulb, "phone_scroll": s_phone_scroll, "big_clock": s_big_clock,
    "climb_stairs": s_climb_stairs, "stand_out_crowd": s_crowd, "globe": s_globe, "ai_chip": s_ai_chip,
    "build_app": s_build_app, "open_door": s_door, "leave_cage": s_cage, "mountain_top": s_mountain,
    "hourglass": s_hourglass, "mirror": s_mirror, "thinking": s_thinking, "walking": s_walk,
    "house": s_house, "calendar": s_calendar, "two_people": s_two_people, "money_stack": s_money_stack,
}

SCENE_HELP = {
    "worried_bed": "person sitting on a bed, head in hands (worry, stress, overthinking)",
    "road_future": "person facing a road disappearing into fog (the future, uncertainty, the path ahead)",
    "laptop_beach": "person on a beach chair with a laptop under a palm tree (freedom, remote work, work from anywhere)",
    "cubicle": "tired person at an office desk under a clock (9-to-5, burnout, trading time for money)",
    "robot_vs_human": "a robot facing a thinking person (AI taking jobs, humans vs machines)",
    "chart_up": "person pointing at a rising red chart, coins (growth, income rising, opportunity)",
    "chart_down": "shocked person and a falling chart (loss, recession, decline)",
    "break_chains": "person breaking chains, arms up, old briefcase left behind (escaping the 9-5, freedom)",
    "crossroads": "person at a signpost with two arrows; params.labels = two short words (choices)",
    "lightbulb": "person under a glowing lightbulb (an idea, insight)",
    "phone_scroll": "person sitting, scrolling a phone (distraction, consuming instead of creating)",
    "big_clock": "huge clock with a small shocked person (time running out, urgency)",
    "climb_stairs": "person climbing stairs to a flag (progress, step by step, levelling up)",
    "stand_out_crowd": "a row of grey slumped people, one red person celebrating (thinking differently, the few who act)",
    "globe": "person pointing at a globe with a plane circling (the world changing, global work, travel)",
    "ai_chip": "a big AI chip pulsing, person looking at it (artificial intelligence, AGI, technology)",
    "build_app": "person at a desk building an app on a laptop, gears and lightbulb (building an idea, software, starting something)",
    "open_door": "person walking toward an open door of light (new opportunity, next chapter)",
    "leave_cage": "person walking out of an open cage (freedom, escaping a trap)",
    "mountain_top": "tiny person celebrating on a mountain top with a flag (success, the goal)",
    "hourglass": "hourglass running out, worried person (time, deadlines, life passing)",
    "mirror": "person looking at a mirror with a question mark (questioning yourself, self-reflection)",
    "thinking": "person thinking with question marks floating (questions, doubt, curiosity)",
    "walking": "person walking (a journey, moving forward)",
    "house": "person pointing at a house, coins (housing, cost of living, assets)",
    "calendar": "person and a calendar with crossed-off days (routine, time passing; params.tired for burnout)",
    "two_people": "one person explaining, another thinking (advice, a conversation, mentors)",
    "money_stack": "person celebrating next to stacks of coins (money, wealth, income)",
}


from . import bible  # noqa: E402,F401  (adds the Bible scenes to SCENES / SCENE_HELP)
