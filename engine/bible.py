"""Bible-story drawings for Devotions Zone, in the same hand-drawn stick-figure style as draw.py.

Every scene is drawn in the 1000 x 1000 box (ground at y=880) and takes (sketch, t, params) like the others.
Importing this module adds the scenes to draw.SCENES and their descriptions to draw.SCENE_HELP.
"""
from __future__ import annotations

import math

from . import draw
from .draw import (BROWN, GOLD, GOLD_L, GREY, GROUND, INK, RED, SKY, WHITE, figure)

PURPLE = (0.50, 0.30, 0.58)
BLUE = (0.33, 0.50, 0.70)
SAND = (0.86, 0.74, 0.52)
STONE = (0.72, 0.70, 0.66)
DARK = (0.30, 0.24, 0.20)
ROBES = [(0.80, 0.70, 0.52), (0.60, 0.42, 0.30), (0.45, 0.55, 0.65), (0.70, 0.55, 0.40), (0.55, 0.60, 0.45)]
JESUS = dict(robe=WHITE, sash=RED, beard=BROWN, hair="long")


# ------------------------------------------------------------------ helpers
def glow(sk, x, y, r, color=GOLD_L, a=0.85):
    sk.strokes.append({"glow": (x, y, r, color, a)})


def rays(sk, cx, cy, r0, r1, n=12, a0=0.0, a1=360.0, w=7, color=GOLD, t=0.0):
    pulse = 1 + 0.06 * math.sin(t * 2.4)
    for i in range(n):
        a = math.radians(a0 + (a1 - a0) * (i + 0.5) / n)
        sk.seg((cx + r0 * math.cos(a), cy + r0 * math.sin(a)),
               (cx + r1 * pulse * math.cos(a), cy + r1 * pulse * math.sin(a)), w=w, color=color, amp=0.8)


def cross(sk, cx, top, h, fill=GOLD):
    th, wb = h * 0.17, h * 0.66
    by = top + h * 0.28
    x0, x1 = cx - th / 2, cx + th / 2
    sk.line([(x0, top), (x1, top), (x1, by), (cx + wb / 2, by), (cx + wb / 2, by + th), (x1, by + th),
             (x1, top + h), (x0, top + h), (x0, by + th), (cx - wb / 2, by + th), (cx - wb / 2, by), (x0, by)],
            closed=True, w=6, fill=fill, amp=0.8)


def sparkles(sk, pts, t=0.0):
    for k, (x, y, r) in enumerate(pts):
        rr = r * (0.8 + 0.25 * math.sin(t * 3 + k))
        sk.seg((x - rr, y), (x + rr, y), w=4, color=GOLD, amp=0)
        sk.seg((x, y - rr), (x, y + rr), w=4, color=GOLD, amp=0)


def cloud(sk, cx, cy, s=1.0, fill=WHITE, color=INK):
    pts = []
    for k in range(9):
        a0 = math.pi + k * math.pi / 8
        bx, by = cx + 150 * s * math.cos(a0), cy + 60 * s * math.sin(a0)
        for j in range(5):
            b = a0 - math.pi / 2 + j * math.pi / 4
            pts.append((bx + 30 * s * math.cos(b), by + 30 * s * math.sin(b)))
    pts += [(cx + 150 * s, cy + 30 * s), (cx - 150 * s, cy + 30 * s)]
    sk.line(pts, closed=True, w=5, fill=fill, color=color, amp=0.8)


def hill(sk, x0, x1, peak_y, fill=(0.84, 0.86, 0.70)):
    mid = (x0 + x1) / 2
    sk.curve([(x0, GROUND), (x0 + (mid - x0) * 0.45, peak_y + 70), (mid, peak_y), (x1 - (x1 - mid) * 0.45, peak_y + 70),
              (x1, GROUND)], w=6, fill=fill)


def waves(sk, y, t=0.0, x0=40, x1=960, amp=18, color=INK, w=5):
    pts = [(x, y + amp * math.sin(x / 55.0 + t * 2.2)) for x in range(x0, x1 + 1, 20)]
    sk.line(pts, w=w, color=color, amp=0.6)


def boat(sk, cx, y, wdt=420, fill=BROWN):
    sk.line([(cx - wdt / 2, y), (cx + wdt / 2, y), (cx + wdt / 2 - 70, y + 90), (cx - wdt / 2 + 70, y + 90)],
            closed=True, w=7, fill=fill)


def lion(sk, x, y, s=1.0, flip=False, t=0.0):
    d = -1 if flip else 1
    sk.circle(x, y, 1, w=0.1)                       # keeps stroke order stable
    for dx in (-90, -50, 50, 90):
        sk.seg((x + dx * s, y + 20 * s), (x + dx * s, y + 60 * s), w=6)
    sk.curve([(x - 120 * s, y + 25 * s), (x - 125 * s, y - 50 * s), (x, y - 70 * s), (x + 110 * s, y - 50 * s),
              (x + 115 * s, y + 25 * s)], w=6, fill=GOLD_L, amp=1.2)
    sk.curve([(x - d * 120 * s, y - 20 * s), (x - d * 170 * s, y - 60 * s), (x - d * 185 * s, y - 20 * s)], w=5)
    hx, hy = x + d * 120 * s, y - 50 * s
    mane = []
    for k in range(24):
        a = k / 24 * 2 * math.pi
        r = (62 if k % 2 == 0 else 50) * s
        mane.append((hx + r * math.cos(a), hy + r * math.sin(a)))
    sk.line(mane, closed=True, w=5, fill=(0.80, 0.50, 0.20), amp=0.6)
    sk.circle(hx, hy, 36 * s, w=5, fill=GOLD_L)
    blink = (t % 4.1) < 0.15
    for e in (-1, 1):
        ex = hx + e * 13 * s
        if blink:
            sk.seg((ex - 5 * s, hy - 6 * s), (ex + 5 * s, hy - 6 * s), w=3.5, amp=0)
        else:
            sk.arc(ex, hy - 8 * s, 6 * s, 20, 160, w=3.5, amp=0)       # calm, sleepy eyes
    sk.dot(hx, hy + 8 * s, 5 * s)
    sk.arc(hx, hy + 12 * s, 10 * s, 30, 150, w=3, amp=0)


def sheep(sk, x, y, s=1.0, flip=False):
    d = -1 if flip else 1
    for (dx, dy, r) in ((-40, 0, 32), (0, -14, 36), (40, 0, 32), (-10, 18, 30), (24, 16, 28)):
        sk.circle(x + dx * s, y + dy * s, r * s, w=4, fill=WHITE)
    sk.line([(x + d * 62 * s, y - 20 * s), (x + d * 98 * s, y - 12 * s), (x + d * 92 * s, y + 16 * s),
             (x + d * 62 * s, y + 10 * s)], closed=True, w=4, fill=DARK)
    for dx in (-34, -12, 18, 40):
        sk.seg((x + dx * s, y + 40 * s), (x + dx * s, y + 80 * s), w=5)


def staff(sk, x, top=380, ground=GROUND):
    sk.line([(x, ground), (x, top + 40)], w=8, color=BROWN)
    sk.arc(x - 26, top + 40, 26, 0, -180, w=8, color=BROWN)


def scroll_book(sk, cx, cy, s=1.0):
    """An open Bible."""
    for d in (-1, 1):
        sk.line([(cx, cy), (cx + d * 150 * s, cy - 24 * s), (cx + d * 160 * s, cy + 90 * s), (cx, cy + 110 * s)],
                closed=True, w=6, fill=WHITE)
        for k in range(4):
            yy = cy + 14 * s + k * 20 * s
            sk.seg((cx + d * 24 * s, yy + 2 * s), (cx + d * 128 * s, yy - 18 * s), w=3, color=GREY, amp=0.6)
    sk.line([(cx + 6 * s, cy + 108 * s), (cx + 12 * s, cy + 150 * s), (cx + 2 * s, cy + 142 * s)], w=7, color=RED, amp=0)


def dove(sk, cx, cy, s=1.0, t=0.0):
    flap = 30 * s * math.sin(t * 6)
    sk.line([(cx - 70 * s, cy), (cx - 20 * s, cy - 18 * s), (cx + 50 * s, cy - 10 * s), (cx + 80 * s, cy - 24 * s),
             (cx + 70 * s, cy + 4 * s), (cx + 20 * s, cy + 20 * s), (cx - 40 * s, cy + 14 * s)],
            closed=True, w=5, fill=WHITE)
    sk.line([(cx - 10 * s, cy - 10 * s), (cx - 40 * s, cy - 90 * s - flap), (cx + 30 * s, cy - 12 * s)],
            closed=True, w=5, fill=WHITE)
    sk.dot(cx + 62 * s, cy - 14 * s, 3.5 * s)


def big_hand(sk, x, y, s=1.0):
    """God's hand reaching down from a cloud."""
    sk.line([(x - 50 * s, y - 220 * s), (x - 40 * s, y - 40 * s), (x + 40 * s, y - 40 * s), (x + 50 * s, y - 220 * s)],
            w=6, fill=WHITE)
    sk.line([(x - 55 * s, y - 50 * s), (x + 55 * s, y - 50 * s), (x + 60 * s, y + 30 * s), (x - 60 * s, y + 30 * s)],
            closed=True, w=6, fill=WHITE)
    for k in range(4):
        fx = x - 45 * s + k * 30 * s
        sk.line([(fx, y + 28 * s), (fx, y + 85 * s)], w=13 * s, color=INK, amp=0.3)
        sk.line([(fx, y + 30 * s), (fx, y + 80 * s)], w=7 * s, color=WHITE, amp=0.3)
    sk.line([(x - 60 * s, y - 10 * s), (x - 95 * s, y + 30 * s)], w=13 * s, color=INK, amp=0.3)
    sk.line([(x - 60 * s, y - 8 * s), (x - 92 * s, y + 28 * s)], w=7 * s, color=WHITE, amp=0.3)


def jesus(sk, x, pose="present", s=1.0, t=0.0, look=0.0, flip=False, face="calm", ground=GROUND, walk=False, seat=None):
    glow(sk, x, ground - 300 * s, 260 * s, GOLD_L, 0.55)
    return figure(sk, x, ground=ground, pose=pose, s=s, t=t, face=face, look=look, flip=flip, walk=walk, seat=seat, **JESUS)


# ------------------------------------------------------------------ scenes
def s_pit(sk, t, p):
    sk.ground(40, 960)
    sk.line([(200, 520), (800, 520), (760, 950), (240, 950)], closed=True, w=7, fill=DARK, amp=2)
    sk.circle(500, 520, 1, w=0.1)
    sk.line([(150, 520), (850, 520)], w=8)
    for k in range(5):
        sk.seg((260 + k * 110, 600 + (k % 2) * 120), (320 + k * 110, 620 + (k % 2) * 120), w=4, color=(0.5, 0.42, 0.36))
    sway = 14 * math.sin(t * 1.3)
    sk.line([(560, 360), (560 + sway * 0.5, 520), (560 + sway, 700)], w=6, color=BROWN)
    sk.line([(430, 520), (560, 360), (700, 520)], w=6, color=BROWN)
    figure(sk, 450, ground=900, pose="reach", s=0.62, face="worried", look=0.6, up=True, robe="stripes", t=t)
    rays(sk, 840, 140, 40, 120, 10, w=6, t=t)
    glow(sk, 840, 140, 200)


def s_prison(sk, t, p):
    sk.ground(40, 960)
    sk.rect(130, 160, 740, 720, w=7, fill=(0.84, 0.80, 0.74))
    sk.rect(560, 240, 160, 130, w=6, fill=GOLD_L)
    for k in range(1, 4):
        sk.seg((560 + k * 40, 240), (560 + k * 40, 370), w=5)
    for k in range(4):
        sk.seg((590 - k * 90, 370), (520 - k * 120, 880), w=14, color=GOLD_L, amp=0.4)
    figure(sk, 360, pose="kneel_pray", seat=GROUND - 116 * 0.8, s=0.8, face="calm", look=1, up=True,
           robe=ROBES[1], t=t, bob=True)
    for k in range(9):
        x = 160 + k * 85
        sk.seg((x, 160), (x, 880), w=8, amp=0.6)
    sk.seg((130, 200), (870, 200), w=8)


def s_throne(sk, t, p):
    sk.ground(40, 960)
    sk.line([(370, 280), (630, 280), (630, 660), (370, 660)], closed=True, w=7, fill=GOLD)
    sk.circle(500, 280, 130, start=math.pi, sweep=math.pi, w=7, fill=GOLD)
    sk.rect(340, 640, 320, 50, w=7, fill=RED)
    sk.seg((360, 690), (360, GROUND), w=8)
    sk.seg((640, 690), (640, GROUND), w=8)
    figure(sk, 470, pose="sit", seat=640, s=0.9, face="happy", robe=PURPLE, sash=GOLD, crown=True, t=t)
    sparkles(sk, [(250, 260, 22), (760, 220, 26), (800, 470, 18), (200, 480, 16)], t)


def s_coat(sk, t, p):
    sk.ground()
    glow(sk, 500, 450, 330, GOLD_L, 0.5)
    figure(sk, 500, pose="celebrate", face="happy", robe="stripes", t=t, bob=True)
    sparkles(sk, [(270, 300, 24), (740, 280, 26), (300, 620, 16), (720, 600, 18)], t)


def s_brothers(sk, t, p):
    sk.ground()
    figure(sk, 200, pose="slump", face="sad", look=1, robe="stripes", t=t, s=0.9)
    for k, x in enumerate((540, 680, 820)):
        figure(sk, x, pose="stand", face="neutral", look=1, t=t, s=0.88, robe=ROBES[k % len(ROBES)], color=(0.35, 0.33, 0.32))
    draw.question(sk, 360, 330, 0.8, GREY)


def s_embrace(sk, t, p):
    sk.ground()
    figure(sk, 420, pose="hug", face="happy", look=1, robe="stripes", t=t)
    figure(sk, 590, pose="hug", face="happy", look=-1, flip=True, robe=ROBES[1], beard=BROWN, t=t)
    for k, (x, y) in enumerate(((505, 230), (430, 170), (580, 160))):
        yy = y - (t * 25 + k * 30) % 60
        sk.text(x, yy, "\u2665", 54 - k * 8, RED)


def s_kneel_pray(sk, t, p):
    sk.ground()
    glow(sk, 860, 110, 380, GOLD_L, 0.75)
    rays(sk, 860, 110, 60, 260, 9, a0=100, a1=190, w=8, t=t)
    figure(sk, 440, pose="kneel_pray", seat=GROUND - 116, face="calm", look=1, up=True,
           robe=ROBES[0] if not p.get("modern") else None, t=t, bob=True)


def s_cross_hill(sk, t, p):
    glow(sk, 620, 300, 420, GOLD_L, 0.8)
    rays(sk, 620, 300, 150, 270, 16, w=7, t=t)
    hill(sk, 300, 960, 600)
    cross(sk, 620, 220, 380)
    figure(sk, 250, pose="kneel_pray", seat=GROUND - 116 * 0.75, s=0.75, face="calm", look=1, up=True, t=t)


def s_bible(sk, t, p):
    sk.ground()
    glow(sk, 640, 470, 300, GOLD_L, 0.7)
    sk.line([(560, GROUND), (600, 600), (680, 600), (720, GROUND)], closed=True, w=7, fill=BROWN)
    scroll_book(sk, 640, 500, 1.15)
    rays(sk, 640, 520, 190, 280, 8, a0=200, a1=340, w=6, t=t)
    figure(sk, 300, pose="present", face="happy", look=1, t=t)


def s_storm(sk, t, p):
    cloud(sk, 280, 150, 1.0, fill=(0.62, 0.62, 0.64))
    cloud(sk, 720, 130, 1.1, fill=(0.55, 0.55, 0.58))
    if (t % 2.6) < 0.25:
        sk.line([(620, 200), (570, 320), (620, 320), (560, 460)], w=7, color=GOLD, amp=0)
    for k in range(14):
        x = 80 + k * 64
        y0 = 240 + (t * 300 + k * 47) % 200
        sk.seg((x, y0), (x - 20, y0 + 50), w=3, color=BLUE, amp=0)
    tilt = 10 * math.sin(t * 1.5)
    boat(sk, 500, 640 + tilt)
    for k, x in enumerate((400, 500, 600)):
        figure(sk, x, ground=650 + tilt, pose="shocked" if k != 1 else "pray", s=0.5,
               face="shocked" if k != 1 else "worried", t=t, robe=ROBES[k])
    for k in range(3):
        waves(sk, 760 + k * 60, t + k, amp=22 - k * 4, color=BLUE, w=6)


def s_calm_sea(sk, t, p):
    glow(sk, 820, 170, 220)
    draw.sun(sk, 820, 170, 60, t)
    boat(sk, 470, 640)
    jesus(sk, 470, pose="bless", s=0.55, ground=650, t=t, look=1)
    figure(sk, 350, ground=650, pose="pray", s=0.5, face="happy", look=1, robe=ROBES[2], t=t)
    for k in range(3):
        waves(sk, 760 + k * 60, t * 0.3 + k, amp=6, color=BLUE, w=5)


def s_lions(sk, t, p):
    sk.ground()
    glow(sk, 500, 300, 300, GOLD_L, 0.55)
    figure(sk, 500, pose="pray", face="calm", up=True, robe=ROBES[2], beard=GREY, t=t, s=0.9)
    lion(sk, 220, 820, 0.85, flip=False, t=t)
    lion(sk, 790, 820, 0.85, flip=True, t=t + 1)


def s_david_goliath(sk, t, p):
    sk.ground()
    figure(sk, 700, pose="stand", s=1.55, face="neutral", look=-1, flip=True, color=(0.32, 0.32, 0.34),
           robe=(0.55, 0.55, 0.58), t=t)
    fig = figure(sk, 230, pose="reach", s=0.62, face="happy", look=1, up=True, robe=ROBES[3], t=t)
    hx, hy = fig["r_hand"]
    a = t * 9
    sx, sy = hx + 50 * math.cos(a), hy - 30 + 50 * math.sin(a)
    sk.seg((hx, hy), (sx, sy), w=3, color=BROWN, amp=0)
    sk.dot(sx, sy, 9, color=GREY)


def s_red_sea(sk, t, p):
    for x0, x1 in ((40, 330), (670, 960)):
        pts = [(x0, GROUND)]
        inner = x1 if x0 == 40 else x0
        outer = x0 if x0 == 40 else x1
        for k in range(0, 13):
            y = GROUND - k * 52
            pts.append((inner + 22 * math.sin(k * 1.1 + t * 2), y))
        pts += [(outer, GROUND - 12 * 52)]
        sk.line(pts, closed=True, w=6, fill=SKY, amp=1)
        for k in range(4):
            yy = 330 + k * 130
            sk.curve([(outer + 20 if x0 == 40 else outer - 240, yy), (outer + 80 if x0 == 40 else outer - 180, yy - 20),
                      (outer + 160 if x0 == 40 else outer - 100, yy)], w=4, color=BLUE)
    sk.seg((330, GROUND), (670, GROUND), w=5)
    move = bool(p.get("move"))
    for k in range(3):
        x = 380 + k * 110 + (min(t, 6) * 8 if move else 0)
        figure(sk, x, pose="stand", s=0.55, walk=move, t=t + k * 0.3, face="happy", look=1, robe=ROBES[k])
    staff(sk, 655 if not move else 655 + min(t, 6) * 8, top=560)


def s_shepherd(sk, t, p):
    sk.ground()
    hill(sk, 40, 700, 640, fill=(0.80, 0.86, 0.66))
    figure(sk, 300, pose="present", face="happy", look=1, robe=ROBES[0], beard=BROWN, t=t)
    staff(sk, 410, top=380)
    sheep(sk, 600, 790, 0.9, flip=True)
    sheep(sk, 800, 800, 0.8, flip=True)
    sheep(sk, 700, 700, 0.6)


def s_rainbow(sk, t, p):
    cols = [(0.82, 0.25, 0.22), (0.93, 0.55, 0.20), (0.95, 0.80, 0.25), (0.40, 0.65, 0.35), (0.30, 0.50, 0.75), (0.52, 0.35, 0.62)]
    for i, c in enumerate(cols):
        sk.arc(500, 820, 420 - i * 24, 180, 360, w=22, color=c, amp=0.4)
    sk.ground()
    boat(sk, 700, 760, 340)
    sk.rect(620, 660, 160, 100, w=6, fill=(0.70, 0.52, 0.34))
    sk.line([(600, 660), (700, 600), (800, 660)], closed=True, w=6, fill=BROWN)
    figure(sk, 260, pose="celebrate", face="happy", robe=ROBES[1], beard=GREY, t=t, s=0.85)


def s_empty_tomb(sk, t, p):
    sk.ground()
    sk.curve([(260, GROUND), (300, 420), (500, 330), (720, 420), (780, GROUND)], w=7, fill=STONE)
    glow(sk, 470, 700, 260, GOLD_L, 0.9)
    sk.arc(470, 760, 110, 180, 360, w=7, fill=GOLD_L)
    sk.seg((360, 760), (360, GROUND), w=7)
    sk.seg((580, 760), (580, GROUND), w=7)
    rays(sk, 470, 760, 140, 260, 9, a0=190, a1=350, w=7, t=t)
    sk.circle(760, 770, 110, w=7, fill=(0.62, 0.60, 0.56))
    sparkles(sk, [(220, 300, 20), (820, 300, 24), (500, 230, 18)], t)


def s_dove(sk, t, p):
    sk.ground()
    glow(sk, 640, 290, 300, GOLD_L, 0.8)
    rays(sk, 640, 290, 130, 240, 12, w=6, t=t)
    dove(sk, 640, 290 + 10 * math.sin(t * 1.5), 1.1, t)
    figure(sk, 360, pose="celebrate", face="happy", look=1, up=True, t=t)


def s_gods_hand(sk, t, p):
    sk.ground()
    glow(sk, 640, 300, 300, GOLD_L, 0.7)
    big_hand(sk, 640, 330 + 10 * math.sin(t * 1.2), 1.1)
    cloud(sk, 680, 130, 1.25)
    figure(sk, 420, pose="reach", face="worried" if not p.get("happy") else "happy", look=1, up=True, t=t)


def s_jesus_teaching(sk, t, p):
    sk.ground()
    hill(sk, 40, 600, 560, fill=(0.82, 0.86, 0.68))
    jesus(sk, 300, pose="present", t=t, look=1, ground=700, s=0.9)
    for k, x in enumerate((560, 700, 840)):
        figure(sk, x, pose="sit", seat=GROUND - 110 * 0.65, s=0.65, face="happy", look=-1, flip=True,
               robe=ROBES[k], t=t)


def s_desert(sk, t, p):
    glow(sk, 820, 170, 200, GOLD_L, 0.7)
    draw.sun(sk, 820, 170, 60, t)
    sk.curve([(40, 760), (300, 700), (560, 770), (800, 710), (960, 750)], w=6)
    sk.curve([(40, GROUND), (240, 820), (520, 860), (960, 830)], w=5)
    move = bool(p.get("move"))
    x = 220 + (min(t, 8) * 35 if move else 0)
    figure(sk, x, pose="stand", walk=move, s=0.8, face="calm", look=1, robe=ROBES[3], beard=BROWN, t=t)
    staff(sk, x + 90, top=500)


def s_sunrise(sk, t, p):
    rise = min(t, 6) * 8 if p.get("move") else 30
    glow(sk, 500, 700 - rise, 520, GOLD_L, 0.9)
    sk.arc(500, 760 - rise, 170, 180, 360, w=7, fill=GOLD)
    rays(sk, 500, 760 - rise, 200, 360, 13, a0=185, a1=355, w=8, t=t)
    sk.line([(40, 760), (960, 760)], w=6)
    figure(sk, 500, ground=760, pose="celebrate", s=0.7, face="happy", t=t, up=True)
    for k, (x, y) in enumerate(((180, 230), (250, 190), (790, 210))):
        yy = y + 6 * math.sin(t * 2 + k)
        sk.line([(x - 22, yy), (x - 8, yy - 12), (x, yy), (x + 8, yy - 12), (x + 22, yy)], w=4, amp=0.3)


def s_job(sk, t, p):
    sk.ground()
    cloud(sk, 500, 150, 1.0, fill=(0.62, 0.62, 0.64))
    for k in range(9):
        x = 380 + k * 30
        y0 = 210 + (t * 260 + k * 40) % 180
        sk.seg((x, y0), (x - 10, y0 + 40), w=3, color=BLUE, amp=0)
    sk.curve([(300, GROUND), (330, GROUND - 130), (470, GROUND - 140), (520, GROUND)], w=6, fill=STONE)
    figure(sk, 420, pose="head_hands", seat=GROUND - 128, face="sad", robe=ROBES[1], beard=GREY, t=t, bob=True)
    sk.line([(640, GROUND), (660, 820), (720, 815), (735, GROUND)], w=6, fill=(0.70, 0.45, 0.30))
    sk.line([(780, GROUND), (800, 850), (850, 860)], w=6, fill=(0.70, 0.45, 0.30))


def s_well(sk, t, p):
    sk.ground()
    sk.rect(540, 640, 280, 240, w=7, fill=STONE)
    for k in range(3):
        sk.seg((540, 700 + k * 60), (820, 700 + k * 60), w=4, color=GREY)
    sk.seg((560, 640), (560, 400), w=7)
    sk.seg((800, 640), (800, 400), w=7)
    sk.line([(520, 410), (680, 330), (840, 410)], closed=True, w=7, fill=BROWN)
    sk.seg((680, 430), (680, 560 + 10 * math.sin(t)), w=4)
    sk.rect(655, 560 + 10 * math.sin(t), 50, 50, w=5, fill=(0.70, 0.45, 0.30))
    figure(sk, 300, pose="present", face="happy", look=1, robe=ROBES[2], t=t)


def s_tablets(sk, t, p):
    draw.mountain(sk, (560, 380))
    glow(sk, 560, 300, 320, GOLD_L, 0.75)
    rays(sk, 560, 300, 140, 280, 12, a0=190, a1=350, w=6, t=t)
    fig = figure(sk, 560, ground=395, pose="carry", s=0.6, face="calm", robe=ROBES[0], beard=GREY, t=t)
    hx, hy = fig["r_hand"]
    for d in (-1, 1):
        x0 = hx + (d - 1) * 30
        sk.line([(x0, hy - 90), (x0 + 56, hy - 90), (x0 + 56, hy), (x0, hy)], closed=True, w=5, fill=STONE)
        for k in range(3):
            sk.seg((x0 + 10, hy - 70 + k * 22), (x0 + 46, hy - 70 + k * 22), w=3, color=INK, amp=0)


def s_walk_with_god(sk, t, p):
    sk.ground()
    span = 360.0
    d = (t * 45) % (2 * span)
    off = d if d <= span else 2 * span - d
    back = d > span
    jesus(sk, 330 + off, pose="stand", walk=True, s=0.95, t=t, look=-1 if back else 1, flip=back)
    figure(sk, 190 + off, pose="stand", walk=True, s=0.9, t=t + 0.3, face="happy", look=-1 if back else 1, flip=back)


def s_comfort(sk, t, p):
    sk.ground()
    jesus(sk, 600, pose="hug", flip=True, look=-1, t=t)
    figure(sk, 420, pose="slump", face="sad", look=1, t=t, s=0.92, bob=True)
    sk.text(470, 300, "\u2665", 50, RED)


def s_worship(sk, t, p):
    glow(sk, 500, 260, 300, GOLD_L, 0.8)
    rays(sk, 500, 260, 140, 225, 12, w=6, t=t)
    cross(sk, 500, 120, 260)
    sk.ground()
    for k, x in enumerate((130, 300, 470, 640, 810)):
        figure(sk, x + 20, pose="celebrate", s=0.6, face="happy", t=t + k * 0.4, up=True, bob=True)


def s_lamp(sk, t, p):
    sk.ground()
    sk.line([(460, GROUND), (480, 740), (560, 740), (580, GROUND)], closed=True, w=7, fill=BROWN)
    flick = 8 * math.sin(t * 7)
    glow(sk, 640, 560, 300, GOLD_L, 0.9)
    sk.line([(560, 700), (720, 700), (790, 660), (720, 740), (560, 740)], closed=True, w=7, fill=(0.75, 0.50, 0.30))
    sk.line([(780, 660), (770 + flick * 0.3, 580), (800 + flick, 520), (815, 600), (800, 660)], closed=True, w=4, fill=GOLD)
    for k in range(4):
        sk.seg((470 - k * 60, 900), (360 - k * 60, 940), w=6, color=GOLD_L, amp=0.4)
    figure(sk, 260, pose="stand", face="calm", look=1, t=t)


SCENES = {
    "joseph_pit": s_pit, "prison_prayer": s_prison, "throne_crown": s_throne, "coat_of_colors": s_coat,
    "rejected_by_brothers": s_brothers, "reunion_embrace": s_embrace, "kneel_pray": s_kneel_pray,
    "cross_on_hill": s_cross_hill, "open_bible": s_bible, "storm_boat": s_storm, "calm_sea": s_calm_sea,
    "lions_den": s_lions, "david_goliath": s_david_goliath, "red_sea": s_red_sea, "shepherd_sheep": s_shepherd,
    "rainbow_promise": s_rainbow, "empty_tomb": s_empty_tomb, "dove_light": s_dove, "gods_hand": s_gods_hand,
    "jesus_teaching": s_jesus_teaching, "desert_journey": s_desert, "sunrise_hope": s_sunrise,
    "job_loss": s_job, "village_well": s_well, "moses_tablets": s_tablets, "walk_with_jesus": s_walk_with_god,
    "jesus_comforts": s_comfort, "worship_cross": s_worship, "lamp_light": s_lamp,
}

HELP = {
    "joseph_pit": "a young man in a striped coat at the bottom of a pit, a rope hanging down, light far above (Joseph thrown in the pit, rock bottom, betrayal)",
    "prison_prayer": "a man kneeling in prayer in a prison cell, light through the bars (Joseph or Paul in prison, waiting, unfair suffering)",
    "throne_crown": "a man with a crown sitting on a golden throne (Joseph raised up, God's promotion, David the king, the end of the waiting)",
    "coat_of_colors": "a happy young man in a coat of many colours (Joseph's dream, being chosen, a father's love)",
    "rejected_by_brothers": "one sad person in a striped coat while three people turn their backs (rejection, betrayal, family hurt, jealousy)",
    "reunion_embrace": "two people hugging with hearts (forgiveness, Joseph meeting his brothers again, the prodigal son coming home)",
    "kneel_pray": "a person kneeling in prayer with light shining down (prayer, surrender, talking to God)",
    "cross_on_hill": "a golden cross on a hill with rays of light, a small person kneeling (Jesus' sacrifice, salvation, grace, the cross)",
    "open_bible": "a person next to an open Bible on a stand, glowing (God's Word, scripture, a verse, reading the Bible)",
    "storm_boat": "frightened disciples in a small boat in a storm with lightning and waves (life's storms, fear, chaos)",
    "calm_sea": "Jesus standing in the boat with a hand raised, calm water and sun (Jesus calming the storm, peace, God in control)",
    "lions_den": "Daniel praying calmly between two sleepy lions (Daniel in the lions' den, faith under pressure, God's protection)",
    "david_goliath": "a small young man with a sling facing a giant (David and Goliath, facing your giants, impossible odds)",
    "red_sea": "people walking between two walls of water (the Red Sea parting, God making a way where there is no way; move = walking)",
    "shepherd_sheep": "a shepherd with a staff and sheep on a hill (Psalm 23, the Lord is my shepherd, the lost sheep, God's care)",
    "rainbow_promise": "a rainbow over Noah's ark and a happy old man (God's promises, Noah, hope after the flood)",
    "empty_tomb": "an empty tomb glowing with light, the stone rolled away (the resurrection, new life, death defeated)",
    "dove_light": "a white dove in golden light above a person with arms raised (the Holy Spirit, peace, a new beginning)",
    "gods_hand": "a big hand reaching down from a cloud toward a person reaching up (God's help, Peter sinking, God lifting you up)",
    "jesus_teaching": "Jesus teaching three people sitting on a hillside (a parable, Jesus' words, the Sermon on the Mount)",
    "desert_journey": "a man with a staff walking through the desert under the sun (the wilderness season, the Israelites, Elijah, long waiting; move = walking)",
    "sunrise_hope": "a person with arms open on the horizon as the sun rises (new mercies every morning, hope, a fresh start; move = sun rising)",
    "job_loss": "a man sitting on the ground, head in his hands, under a rain cloud, broken pots (Job's suffering, loss, grief, hard seasons)",
    "village_well": "a person at an old stone well (the woman at the well, living water, being seen by Jesus)",
    "moses_tablets": "Moses on a mountain holding two stone tablets in light (God's commandments, Moses, meeting God on the mountain)",
    "walk_with_jesus": "a person walking side by side with Jesus (you are never alone, walking with God, footprints)",
    "jesus_comforts": "Jesus comforting a sad person (God's comfort, grief, loneliness, being held)",
    "worship_cross": "people raising their hands in worship toward a glowing cross (praise, worship, gratitude, church)",
    "lamp_light": "an oil lamp shining light on a path (Your word is a lamp to my feet, guidance, direction)",
}


# ------------------------------------------------------------------ more scenes (variety, Dec 2026)
def s_prodigal(sk, t, p):
    sk.ground()
    sk.rect(70, 560, 230, 320, w=7, fill=(0.86, 0.80, 0.68))                  # the father's house
    sk.line([(50, 570), (185, 450), (320, 570)], w=7, fill=(0.62, 0.36, 0.24), closed=True)
    sk.rect(160, 730, 60, 150, w=6, fill=BROWN)
    figure(sk, 430, pose="celebrate", face="happy", look=1, robe=ROBES[0], beard=GREY, t=t, walk=True)
    figure(sk, 760, pose="slump", face="sad", look=-1, flip=True, robe=(0.55, 0.50, 0.45), t=t, s=0.92)
    for k, (x, y) in enumerate(((600, 300), (560, 250), (640, 240))):
        yy = y - (t * 20 + k * 25) % 50
        sk.text(x, yy, "\u2665", 46 - k * 6, RED)


def s_heals(sk, t, p):
    sk.ground()
    jesus(sk, 360, pose="bless", look=1, t=t)
    glow(sk, 560, 560, 220, GOLD_L, 0.8)
    figure(sk, 640, pose="sit_ground", seat=GROUND - 60, s=0.85, face="happy" if t > 1.5 else "calm", look=-1,
           flip=True, up=True, robe=ROBES[3], t=t)
    sparkles(sk, [(560, 420, 22), (700, 400, 18), (520, 560, 16)], t)


def s_water_walk(sk, t, p):
    for k in range(3):
        waves(sk, 760 + k * 60, t + k, amp=16)
    jesus(sk, 360, pose="reach", look=1, t=t, ground=760)
    figure(sk, 660, ground=820 + 20 * math.sin(t * 1.5), pose="reach", face="shocked", look=-1, flip=True, up=True,
           robe=ROBES[2], t=t, s=0.9)
    cloud(sk, 780, 160, 1.1, fill=(0.80, 0.80, 0.82))


def s_feeding(sk, t, p):
    sk.ground()
    hill(sk, 300, 960, 600, fill=(0.82, 0.86, 0.68))
    jesus(sk, 260, pose="hold", look=1, t=t)
    sk.line([(330, 600), (420, 600), (405, 650), (345, 650)], closed=True, w=6, fill=(0.80, 0.62, 0.36))  # basket
    for k in range(3):
        sk.circle(350 + k * 25, 592, 14, w=4, fill=(0.90, 0.74, 0.45))                                     # bread
    for k, x in enumerate((560, 660, 760, 860)):
        figure(sk, x, pose="sit", seat=GROUND - 110 * 0.55, s=0.55, face="happy", look=-1, flip=True,
               robe=ROBES[k % len(ROBES)], t=t)


def s_samaritan(sk, t, p):
    sk.ground()
    hill(sk, 560, 960, 640, fill=(0.86, 0.84, 0.72))
    glow(sk, 560, 620, 260, GOLD_L, 0.45)
    figure(sk, 700, pose="sit_ground", seat=GROUND - 60, s=0.85, face="worried", look=-1, flip=True, robe=ROBES[1], t=t)
    figure(sk, 470, pose="present", s=0.9, face="calm", look=1, robe=ROBES[4], t=t)


def s_ark(sk, t, p):
    sk.ground()
    cloud(sk, 280, 150, 1.0, fill=(0.78, 0.78, 0.80))
    cloud(sk, 700, 120, 1.2, fill=(0.78, 0.78, 0.80))
    sk.line([(250, 620), (830, 620), (760, 860), (320, 860)], closed=True, w=8, fill=BROWN)     # the ark
    sk.rect(420, 480, 240, 140, w=7, fill=(0.62, 0.42, 0.26))
    sk.rect(500, 520, 70, 70, w=5, fill=GOLD_L)
    for k in range(3):
        sk.seg((330 + k * 30, 660 + k * 60), (760 - k * 30, 660 + k * 60), w=4, color=(0.40, 0.26, 0.16))
    figure(sk, 150, pose="hold", face="calm", look=1, beard=GREY, robe=ROBES[0], t=t, s=0.9)
    for k in range(10):
        x = 300 + k * 60
        y = 260 + (t * 300 + k * 47) % 200
        sk.seg((x, y), (x - 8, y + 26), w=3, color=(0.45, 0.55, 0.70), amp=0)


SCENES.update({"prodigal_son": s_prodigal, "jesus_heals": s_heals, "walking_on_water": s_water_walk,
               "feeding_crowd": s_feeding, "good_samaritan": s_samaritan, "noahs_ark": s_ark})
HELP.update({
    "prodigal_son": "a father running happily toward his tired son coming home, a house behind (the prodigal son, coming back to God, a father's love, forgiveness)",
    "jesus_heals": "Jesus blessing a person sitting on the ground who is being healed, light and sparkles (healing, miracles, sickness, Jesus heals the blind man)",
    "walking_on_water": "Jesus standing on the waves reaching for a frightened man sinking in the water (Peter walking on water, fear, keep your eyes on Jesus)",
    "feeding_crowd": "Jesus holding a basket of bread with people sitting on a hillside (feeding the 5,000, God provides, little becomes much)",
    "good_samaritan": "a kind traveller kneeling to help a hurt man sitting by the road (the Good Samaritan, kindness, loving your neighbour)",
    "noahs_ark": "an old man next to a big wooden ark under rain clouds (Noah, obeying God, building in faith before the storm)",
})

# Generic scenes that make sense on a Bible channel (modern people today); the AI/money/office ones are removed.
KEEP_GENERIC = {"worried_bed", "road_future", "crossroads", "lightbulb", "phone_scroll", "big_clock", "climb_stairs",
                "stand_out_crowd", "open_door", "leave_cage", "mountain_top", "hourglass", "mirror", "thinking",
                "walking", "calendar", "two_people", "break_chains"}
for _k in list(draw.SCENES):
    if _k not in KEEP_GENERIC:
        draw.SCENES.pop(_k)
        draw.SCENE_HELP.pop(_k, None)
draw.SCENES.update(SCENES)
draw.SCENE_HELP.update(HELP)
draw.SCENE_HELP["break_chains"] = "person breaking chains, arms up (freedom, breaking addiction, the chains of the past falling)"
