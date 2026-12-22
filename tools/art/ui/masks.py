"""Scenes for the interface masks. make.py sets UI_PIECE before Blender starts.

One world unit is 100 pixels of the final file. The render is twice as large as the file.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from brush import clump, drops, m_flat, m_mask, rise, stroke  # noqa: E402
from wx import *  # noqa: E402,F403

SIZES = dict(stroke_a=(1024, 224), stroke_b=(1024, 224), stroke_thin=(1024, 48), edge=(1080, 72),
             enso=(512, 512), seal=(256, 256), card=(1024, 300))
PIECE = os.environ.get("UI_PIECE", "stroke_a")
W, H = SIZES[PIECE]
META = dict(id=PIECE, size=(W * 2, H * 2), frames=2, view="top", span=W / 100, palette="ink", samples=24)


def line(x0: float, x1: float, bend: float = 0.0, tilt: float = 0.0):
    """A level stroke with a slow bend, like an arm that swings from the elbow."""
    def curve(s):
        x = lerp(x0, x1, s)
        return np.stack([x, bend * (4 * s * (1 - s) - 0.6) + tilt * (s - 0.5), 0 * x], -1)
    return curve


def wide(fx: Fx, seed: int, bend: float, tilt: float, flip: bool) -> None:
    """The button stroke. The middle stays solid and both ends are ragged."""
    d = -1 if flip else 1

    def half(s):
        return 0.985 - 0.10 * ss(0.10, 0.0, s) - 0.07 * ss(0.62, 1.0, s) + 0.035 * np.sin(s * 9 + seed)

    def ends(l):
        # A round press starts the stroke. The bristles leave the paper in clumps at the end.
        a = 0.004 + 0.034 * np.abs(l) ** 3.0 + 0.020 * clump(l, seed + 1, 5)
        b = 1.0 - 0.07 * clump(l, seed + 2, 2.6) ** 1.3 - 0.07 * clump(l, seed + 3, 14)
        return a, b

    def load(s, l):
        rim = np.abs(l) ** 5
        # Some clumps run out early and leave long gaps. Others carry ink to the very end.
        k = clump(l, seed + 4, 3.4)
        off = 0.62 + 0.38 * np.abs(l)  # The label sits on the centre, so the gaps start later there.
        dry = rise(0.76 - 0.46 * k * off, 1.06, s) * (0.48 + 0.72 * k)
        top = ss(0.30, 0.95, l * d) * (0.30 + 0.25 * clump(l, seed + 6, 8)) * ss(0.10, 0.60, s)
        return 1.36 - 0.36 * rim - dry - top - 0.25 * ss(0.04, 0.0, s)

    c = line(-5.08, 5.11, bend, tilt)
    stroke(fx, "ink", c, half, load, ends, 10.0, count=330, n=110, width=0.0135, wander=0.030, seed=seed)

    # Stray hairs run outside the body of the stroke and further than it.
    def ends2(l):
        q = np.random.default_rng(seed + 9).uniform(0, 1, len(l))
        return 0.03 + 0.5 * q, np.minimum(0.45 + 0.55 * q + 0.1, 1.0)

    stroke(fx, "ink", c, lambda s: 1.045 + 0 * s, lambda s, l: 0.20 + 0.42 * np.abs(l) ** 8, ends2, 10.0, count=60, n=70,
           width=0.010, wander=0.05, seed=seed + 11)
    r = np.random.default_rng(seed + 20)
    m = 9
    p = np.stack([5.05 - 0.7 * r.uniform(0, 1, m) ** 1.4, r.uniform(-0.95, 0.95, m)], 1)
    drops(fx, "flat", p, 0.012 + 0.030 * r.uniform(0, 1, m) ** 3, 0 * p[:, 0], 1.4 + 2.5 * r.uniform(0, 1, m), seed)


def thin(fx: Fx) -> None:
    def half(s):
        return 0.045 + 0.125 * ss(0, 0.03, s) * ss(1.05, 0.25, s) + 0.02 * np.sin(s * 13)

    def load(s, l):
        return 1.30 - 0.55 * np.abs(l) ** 3 - 1.0 * ss(0.10, 1.0, s) * (0.45 + 0.75 * clump(l, 4, 4))

    def ends(l):
        return 0.010 + 0.012 * np.abs(l) ** 2, 1.0 - 0.10 * clump(l, 7, 3)

    stroke(fx, "ink", line(-5.05, 5.08, 0.02, 0.05), half, load, ends, 10.0, count=60, n=140, width=0.0085, wander=0.02, seed=5)


def edge(fx: Fx) -> None:
    """The top edge of an ink sheet. Level strokes overlap, and each one is dry at its top."""
    fx.mesh([(-5.6, -0.5, 0), (5.6, -0.5, 0), (5.6, -0.20, 0), (-5.6, -0.20, 0)], [(0, 1, 2, 3)], "flat")
    # start, end, height of the top above the middle of the frame, dryness
    laps = ((-7.0, 0.6, 0.04, 0.5), (-5.3, -1.6, 0.27, 0.9), (-3.4, 1.9, 0.14, 0.7), (-1.1, 3.4, 0.24, 1.0),
            (0.7, 5.0, 0.08, 0.6), (2.6, 7.4, 0.24, 0.9), (-9.0, -2.9, 0.20, 0.8), (3.9, 9.0, 0.10, 0.6))
    for k, (x0, x1, top, dry) in enumerate(laps):
        sd = 40 + k * 3
        h = (top + 0.34) / 2

        def ends(l, sd=sd):
            return 0.10 * clump(l, sd, 3), 1 - 0.42 * clump(l, sd + 9, 3)

        def load(s, l, sd=sd, dry=dry):
            up = ss(-0.75, 0.9, l)
            return 1.32 - up * dry * (0.34 + 0.62 * clump(l, sd + 3, 3)) - 0.85 * ss(0.35, 1.0, s) * (0.2 + 0.8 * up)

        def curve(s, x0=x0, x1=x1, h=h, k=k):
            c = line(x0, x1, 0.03)(s)
            return c + np.stack([0 * s, h - 0.34 + 0.02 * np.sin(s * 7 + k), 0 * s], -1)

        stroke(fx, "ink", curve, lambda s, h=h: h + 0 * s, load, ends, x1 - x0, count=int(190 * h) + 24, n=70,
               width=0.0075, wander=0.026, seed=sd)


def ring(cx: float, cy: float, rad: float, a0: float, a1: float, drift: float):
    """A circle that opens slowly outwards, because a hand never closes it."""
    def curve(s):
        a = lerp(a0, a1, s)
        q = rad + drift * (s - 0.5) + 0.03 * np.sin(a * 2 + 0.6)
        return np.stack([cx + q * np.cos(a), cy + q * np.sin(a) * 0.985, 0 * a], -1)
    return curve


def enso(fx: Fx) -> None:
    """Starts at the lower left, turns clockwise and runs dry before it closes."""
    a0, a1 = -2.05, -2.05 - 5.72

    def half(s):
        return 0.20 + 0.155 * ss(0.0, 0.05, s) * ss(1.1, 0.35, s) + 0.02 * np.sin(s * 11)

    def ends(l):
        return 0.004 + 0.018 * np.abs(l) ** 2 + 0.008 * clump(l, 3, 5), 1.0 - 0.16 * clump(l, 8, 2.4) ** 1.2

    def load(s, l):
        return 1.38 - 0.42 * np.abs(l) ** 4 - 1.0 * rise(0.62 - 0.36 * clump(l, 21, 3.2), 1.0, s) * (0.46 + 0.66 * clump(l, 21, 3.2))

    c = ring(0, 0, 2.04, a0, a1, 0.10)
    stroke(fx, "ink", c, half, load, ends, 11.6, count=170, n=260, width=0.0105, wander=0.03, seed=8)
    stroke(fx, "ink", c, lambda s: half(s) * 1.16, lambda s, l: 0.15 + 0.42 * np.abs(l) ** 6 + 0 * s,
           lambda l: (0.1 + 0.4 * clump(l, 5, 40), 0.55 + 0.42 * clump(l, 6, 40)), 11.6, count=34, n=160, width=0.009,
           wander=0.05, seed=31)
    r = np.random.default_rng(6)
    m = 14
    a = a1 + r.uniform(-0.22, 0.75, m)
    q = 2.09 + r.uniform(-0.33, 0.33, m)
    drops(fx, "flat", np.stack([q * np.cos(a), q * np.sin(a)], 1), 0.010 + 0.026 * r.uniform(0, 1, m) ** 2.5, a - PI / 2,
          1.3 + 2 * r.uniform(0, 1, m), 3)


def m_seal(n) -> None:
    """A carved stone face. The edge is uneven, chips break it, and the ink is thin near the rim."""
    x, y, _ = n.pos()
    w1 = n.noise(x * 1.3, y * 1.3, 2.2, detail=2) - 0.5
    w2 = n.noise(x * 6.0, y * 6.0, 8.1, detail=4, rough=0.65) - 0.5
    ax, ay = n.abs(x + w1 * 0.07), n.abs(y + (n.noise(x * 1.3, y * 1.3, 9.4, detail=2) - 0.5) * 0.07)
    b, rr = 1.17, 0.13
    qx, qy = n.max(ax - (b - rr), 0.0), n.max(ay - (b - rr), 0.0)
    d = n.length(qx, qy) + n.min(n.max(ax - (b - rr), ay - (b - rr)), 0.0) - rr  # Below 0 is inside.
    d = d + w2 * 0.055
    face = n.smooth(0.012, -0.012, d)
    chip = n.noise(x * 2.0, y * 2.0, 31.7, detail=2, rough=0.5) + n.smooth(-0.30, 0.02, d) * 0.20
    face = face * n.smooth(0.735, 0.715, chip)
    pit = n.noise(x * 7.5, y * 7.5, 4.4, detail=3, rough=0.62) + n.smooth(-0.40, 0.0, d) * 0.10
    n.out(alpha=face * n.smooth(0.775, 0.735, pit), body=1.0)


def m_card(n) -> None:
    """Handmade paper. The long sides are nearly straight and the short sides are torn."""
    x, y, _ = n.pos()
    hx, hy = W / 200, H / 200
    slow = n.noise(x * 0.55, y * 0.55, 1.0, detail=3) - 0.5
    mid = n.noise(x * 2.4, y * 2.4, 6.0, detail=4, rough=0.62) - 0.5
    fine = n.noise(x * 15.0, y * 15.0, 3.0, detail=3, rough=0.7) - 0.5
    ty = hy - 0.075 - n.abs(y) + slow * 0.13 + mid * 0.09
    tx = hx - 0.17 - n.abs(x) + (n.noise(x * 0.3, y * 1.1, 5.0, detail=3) - 0.5) * 0.42 + mid * 0.30
    corner = 0.16
    cx, cy = n.max(corner - tx, 0.0), n.max(corner - ty, 0.0)
    d = corner - n.length(cx, cy) + fine * 0.035
    # A torn sheet shows a thin inner layer past its face, so the cover drops in two steps.
    layer = n.noise(x * 3.1, y * 3.1, 12.0, detail=4, rough=0.6) * 0.16 - 0.02
    soft = n.smooth(-0.012, 0.012, d) * 0.55 + n.smooth(layer - 0.012, layer + 0.02, d) * 0.45
    n.out(alpha=n.clamp(soft), body=1.0)


def card(fx: Fx) -> None:
    fx.mat("card", m_card)
    fx.plane((0, 0, 0), (W / 100, H / 100), "card")
    # Loose fibres stick out of the torn sides.
    r = np.random.default_rng(4)
    for k in range(120):
        end = k < 74
        sg = 1 if r.uniform() < 0.5 else -1
        p = np.array([sg * (W / 200 - r.uniform(0.18, 0.40)), r.uniform(-1.3, 1.3), 0]) if end else \
            np.array([r.uniform(-4.8, 4.8), sg * (H / 200 - r.uniform(0.11, 0.17)), 0])
        a = (0 if sg > 0 else PI) + r.normal(0, 0.6) if end else sg * PI / 2 + r.normal(0, 0.8)
        m = np.linspace(0, 1, 8)
        an = a + r.normal(0, 1.0) * m
        ln = r.uniform(0.06, 0.20) if end else r.uniform(0.03, 0.09)
        q = p + np.stack([np.cos(an), np.sin(an), 0 * m], 1) * (m * ln)[:, None]
        fx.ribbon(q, 0.011 * (1 - 0.7 * m), "flat", e=0.75 * (1 - m * 0.7), cols=2)


def build(fx: Fx) -> None:
    fine = PIECE in ("stroke_thin", "edge")
    fx.mat("ink", m_mask(sv=26.0 if fine else 9.0, su=0.8 if fine else 0.30, tooth=20.0 if fine else 13.0, thin=0.0 if fine else 0.42))
    fx.mat("flat", m_flat)


def frame(fx: Fx, t: float, i: int) -> None:
    if PIECE == "stroke_a":
        wide(fx, 3, 0.03, 0.02, False)
    elif PIECE == "stroke_b":
        fx.set("ink", seed=5.0)
        wide(fx, 57, -0.03, -0.03, True)
    elif PIECE == "seal":
        fx.mat("seal", m_seal)
        fx.plane((0, 0, 0), (2.56, 2.56), "seal")
    else:
        dict(stroke_thin=thin, edge=edge, enso=enso, card=card)[PIECE](fx)
