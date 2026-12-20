"""OWNER RULE (all drawing channels): the same drawing must never look the same twice.

vary(sk, seed, kind) changes a finished drawing for one scene of one video, so a drawing used on Monday and again
on Friday comes out different:
  - camera: a little closer or wider, shifted left or right
  - mirrored (only for drawings where left/right doesn't change the meaning - never charts, clocks or text)
  - background dressing behind the drawing, picked to suit it: sun or moon, clouds, birds, stars, hills,
    grass, a small tree, a distant city, rain... in light grey ink so the main drawing stays the focus
Then the drawing is checked again; if anything would be cut off it is scaled to fit, and if it still isn't safe
the original drawing is kept unchanged. A variation can never break a video.
"""
from __future__ import annotations

import copy
import math
import random


LIGHT = (0.50, 0.50, 0.50)
PALE = (0.62, 0.62, 0.62)

# Drawings whose left/right direction carries meaning (rising/falling, clock hands, reading order).
NO_MIRROR = {"chart_up", "chart_down", "big_clock", "calendar", "hourglass", "road_future", "climb_stairs",
             "crossroads", "red_sea", "jesus_teaching"}
# Indoor drawings: no sun, birds or hills behind them.
INDOOR = {"worried_bed", "cubicle", "phone_scroll", "build_app", "mirror", "prison_prayer", "lightbulb",
          "ai_chip", "robot_vs_human", "throne_crown", "kneel_pray", "two_people", "thinking"}


def _bbox(sk) -> tuple[float, float, float, float]:
    xs, ys = [], []
    for s in sk.strokes:
        if "pts" in s and len(s["pts"]):
            xs += [float(s["pts"][:, 0].min()), float(s["pts"][:, 0].max())]
            ys += [float(s["pts"][:, 1].min()), float(s["pts"][:, 1].max())]
        elif "text" in s:
            xs.append(s["x"]); ys.append(s["y"])
        elif "glow" in s or "fog" in s:
            gx, gy, gr = (s.get("glow") or s.get("fog"))[:3]
            xs += [gx - gr * 0.3, gx + gr * 0.3]; ys += [gy - gr * 0.3, gy + gr * 0.3]
    if not xs:
        return 0, 0, 1000, 1000
    return min(xs), min(ys), max(xs), max(ys)


def _overlaps(box, x0, y0, x1, y1, pad=30) -> bool:
    bx0, by0, bx1, by1 = box
    return not (x1 < bx0 - pad or x0 > bx1 + pad or y1 < by0 - pad or y0 > by1 + pad)


# ------------------------------------------------------------------ background dressing (light grey ink)
def _sun(bg, rng, box, night):
    for x, y in ((150, 150), (850, 150), (130, 210), (870, 210)):
        if not _overlaps(box, x - 80, y - 80, x + 80, y + 80):
            if night:
                bg.circle(x, y, 42, w=4, color=LIGHT, start=math.radians(-60), sweep=math.radians(220))
                bg.circle(x + 18, y - 8, 36, w=4, color=LIGHT, start=math.radians(120), sweep=math.radians(140))
            else:
                bg.circle(x, y, 44, w=4, color=LIGHT)
                for k in range(8):
                    a = k * math.pi / 4
                    bg.seg((x + 60 * math.cos(a), y + 60 * math.sin(a)), (x + 84 * math.cos(a), y + 84 * math.sin(a)),
                           w=4, color=LIGHT)
            return True
    return False


def _clouds(bg, rng, box, night):
    done = False
    for _ in range(rng.randint(1, 3)):
        x, y = rng.uniform(120, 880), rng.uniform(90, 260)
        if _overlaps(box, x - 110, y - 50, x + 110, y + 40):
            continue
        for dx, r in ((-50, 32), (0, 44), (52, 30)):
            bg.circle(x + dx, y, r, w=4, color=PALE, start=math.pi, sweep=math.pi)
        bg.seg((x - 82, y), (x + 82, y), w=4, color=PALE)
        done = True
    return done


def _birds(bg, rng, box, night):
    if night:
        return False
    done = False
    for _ in range(rng.randint(2, 4)):
        x, y = rng.uniform(100, 900), rng.uniform(80, 300)
        if _overlaps(box, x - 30, y - 20, x + 30, y + 20, pad=20):
            continue
        s = rng.uniform(0.7, 1.2)
        bg.line([(x - 22 * s, y - 6 * s), (x - 8 * s, y + 4 * s), (x, y - 2 * s), (x + 8 * s, y + 4 * s),
                 (x + 22 * s, y - 6 * s)], w=3.5, color=LIGHT, amp=0.4)
        done = True
    return done


def _stars(bg, rng, box, night):
    if not night:
        return False
    done = False
    for _ in range(rng.randint(5, 9)):
        x, y = rng.uniform(60, 940), rng.uniform(50, 330)
        r = rng.uniform(10, 16)
        if _overlaps(box, x - r, y - r, x + r, y + r, pad=15):
            continue
        pts = [(x + (r if k % 2 == 0 else r * 0.42) * math.cos(-math.pi / 2 + k * math.pi / 5),
                y + (r if k % 2 == 0 else r * 0.42) * math.sin(-math.pi / 2 + k * math.pi / 5)) for k in range(10)]
        bg.line(pts, w=2.5, color=LIGHT, amp=0, closed=True)
        done = True
    return done


def _hills(bg, rng, box, night, ground):
    y = ground - rng.uniform(130, 210)
    pts = [(70, ground - 4)]
    x = 70
    while x < 860:
        x = min(860, x + rng.uniform(130, 220))
        pts.append((x, y + rng.uniform(-35, 50)))
    pts.append((930, ground - 4))
    bg.curve(pts, w=3.5, color=PALE)
    return True


def _grass(bg, rng, box, night, ground):
    done = False
    for _ in range(rng.randint(3, 6)):
        x = rng.choice([rng.uniform(50, 230), rng.uniform(770, 950)])
        if _overlaps(box, x - 20, ground - 40, x + 20, ground, pad=5):
            continue
        for dx, h in ((-10, 22), (0, 34), (10, 24)):
            bg.seg((x + dx, ground), (x + dx * 1.6, ground - h), w=3, color=LIGHT, amp=0.6)
        done = True
    return done


def _tree(bg, rng, box, night, ground):
    for x in (110, 890, 160, 840):
        if not _overlaps(box, x - 70, ground - 300, x + 70, ground, pad=10):
            bg.seg((x, ground), (x, ground - 170), w=6, color=LIGHT)
            bg.circle(x, ground - 220, 70, w=4, color=LIGHT)
            return True
    return False


def _city(bg, rng, box, night, ground):
    x = 60
    base = ground - rng.uniform(90, 140)
    done = False
    while x < 940:
        w = rng.uniform(40, 80)
        h = rng.uniform(80, 230)
        if not _overlaps(box, x, base - h, x + w, base, pad=10):
            bg.rect(x, base - h, w, h, w=3, color=PALE, amp=0.6)
            done = True
        x += w + rng.uniform(10, 40)
    return done


def _rain(bg, rng, box, night):
    done = False
    for _ in range(26):
        x, y = rng.uniform(60, 940), rng.uniform(60, 420)
        if _overlaps(box, x - 10, y - 30, x + 10, y + 10, pad=10):
            continue
        bg.seg((x, y), (x - 8, y + 26), w=2.5, color=PALE, amp=0)
        done = True
    return done


def _transform(sk, mirror: bool, scale: float, dx: float, dy: float):
    def tx(x):
        x = 500 + (x - 500) * scale
        return (1000 - x if mirror else x) + dx

    def ty(y):
        return 500 + (y - 500) * scale + dy

    for s in sk.strokes:
        if "pts" in s:
            p = s["pts"].copy()
            p[:, 0] = [tx(v) for v in p[:, 0]]
            p[:, 1] = [ty(v) for v in p[:, 1]]
            s["pts"] = p
            if "w" in s:
                s["w"] = s["w"] * (0.6 + 0.4 * scale)
        elif "text" in s:
            s["x"], s["y"] = tx(s["x"]), ty(s["y"])
            s["size"] = s["size"] * scale
        for key in ("glow", "fog"):
            if key in s:
                v = list(s[key])
                v[0], v[1], v[2] = tx(v[0]), ty(v[1]), v[2] * scale
                s[key] = tuple(v)
    for f in sk.figures:
        f["head"] = (tx(f["head"][0]), ty(f["head"][1]))
        f["r"] = f["r"] * scale
        f["hip"] = (tx(f["hip"][0]), ty(f["hip"][1]))
        if "shoulder" in f:
            f["shoulder"] = (tx(f["shoulder"][0]), ty(f["shoulder"][1]))
        f["feet"] = [(tx(a), ty(b)) for a, b in f["feet"]]


def vary(sk, seed: int, kind: str, problems, Sketch, ground: float = 880):
    """Change sk in place for this video and scene. `problems(sketch) -> list` is the renderer's safety check,
    `Sketch` the drawing class (for the background layer). Returns a short note of what changed."""
    if not kind or not sk.strokes:
        return ""
    original = copy.deepcopy(sk.__dict__)
    rng = random.Random(seed)
    has_text = any("text" in s for s in sk.strokes)
    mirror = kind not in NO_MIRROR and not has_text and rng.random() < 0.5
    scale = rng.uniform(0.88, 1.0)
    dx, dy = rng.uniform(-45, 45), rng.uniform(-10, 25)
    _transform(sk, mirror, scale, dx, dy)
    # keep it inside the picture: shift back in, then shrink if needed
    for _ in range(4):
        x0, y0, x1, y1 = _bbox(sk)
        sx = (14 - x0) if x0 < 14 else ((986 - x1) if x1 > 986 else 0)
        sy = (14 - y0) if y0 < 14 else ((986 - y1) if y1 > 986 else 0)
        if not sx and not sy:
            break
        _transform(sk, False, 1.0, sx, sy)
        if x1 - x0 > 972 or y1 - y0 > 972:
            _transform(sk, False, 0.94, 0, 0)
    box = _bbox(sk)
    bg = Sketch(seed + 17)
    night = rng.random() < 0.18
    sky = [_sun, _clouds, _birds, _stars] if kind not in INDOOR else []
    land = [_hills, _grass, _tree, _city] if kind not in INDOOR else []
    picked = []
    for f in rng.sample(sky, k=min(len(sky), 2)):
        if f(bg, rng, box, night):
            picked.append(f.__name__[1:])
    if land and rng.random() < 0.85:
        f = rng.choice(land)
        if f(bg, rng, box, night, ground * scale + dy + (500 - 500 * scale)):
            picked.append(f.__name__[1:])
    sk.strokes = bg.strokes + sk.strokes
    if problems(sk):                                   # never ship a broken frame: keep the original drawing
        sk.__dict__.update(original)
        return "kept original"
    return ("mirrored, " if mirror else "") + f"camera {scale:.2f}" + (f", {'+'.join(picked)}" if picked else "")
