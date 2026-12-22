"""The title lettering. Each stroke of the two characters is painted with bristles.

A font outline looks printed, so this file holds the strokes as hand paths. Their layout follows
MaShanZheng. Every stroke is painted twice: a wide one that burns, and an ink one on top of it.
The fire shows at the edge and through the dry gaps. Each frame is one layer for grade.py.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "vfx", "effects")]
from brush import clump, cover, m_mask, rise, stroke  # noqa: E402
from dragon import crom  # noqa: E402
from wx import *  # noqa: E402,F403

Arr = np.ndarray
LAYERS = ("fire", "ink", "lick", "spark")
META = dict(id="logo", size=(2400, 1280), frames=len(LAYERS), view="top", span=12.0, palette="gold", samples=24)

# Points are (x, y, half width) in a 10 x 10 box with y down. dry is how fast the ink runs out,
# and foot is True when the brush presses again at the end.
WU = (
    dict(p=[(1.9, 2.75, .40), (3.1, 2.42, .30), (4.7, 1.95, .38)], dry=.35, foot=True),
    dict(p=[(0.0, 4.75, .46), (1.5, 4.30, .36), (4.4, 3.72, .33), (8.6, 3.10, .48)], dry=.55, foot=True),
    dict(p=[(3.55, 4.35, .36), (3.45, 6.0, .36), (3.45, 8.0, .40)], dry=.2, foot=True),
    dict(p=[(3.6, 6.05, .32), (4.4, 5.85, .28), (5.35, 5.60, .34)], dry=.4, foot=True),
    dict(p=[(1.45, 5.55, .40), (1.55, 7.0, .34), (1.60, 8.7, .38)], dry=.2, foot=True),
    dict(p=[(0.0, 9.45, .52), (1.6, 9.0, .44), (3.6, 8.1, .32), (5.9, 6.75, .05)], dry=.7, foot=False),
    dict(p=[(5.45, 0.0, .50), (5.55, 2.2, .40), (6.05, 4.8, .42), (7.2, 7.3, .50), (8.7, 9.25, .58), (9.9, 9.75, .50),
            (10.35, 8.9, .30), (10.45, 7.0, .03)], dry=.45, foot=False),
    dict(p=[(6.95, 0.75, .16), (7.6, 1.25, .42), (8.35, 1.95, .40)], dry=.1, foot=True),
)
XIA = (
    dict(p=[(3.0, 0.1, .50), (2.6, 1.7, .42), (1.6, 3.6, .34), (-0.3, 5.7, .04)], dry=.65, foot=False),
    dict(p=[(1.75, 3.7, .40), (1.75, 6.0, .40), (1.70, 8.2, .42), (1.65, 10.0, .20)], dry=.55, foot=False),
    dict(p=[(3.7, 2.55, .38), (5.6, 2.25, .30), (8.7, 1.80, .42)], dry=.4, foot=True),
    dict(p=[(4.05, 3.45, .16), (4.45, 3.95, .36), (4.95, 4.75, .34)], dry=.1, foot=True),
    dict(p=[(8.55, 2.95, .40), (8.1, 3.8, .32), (7.2, 4.75, .04)], dry=.4, foot=False),
    dict(p=[(2.9, 5.95, .44), (5.0, 5.60, .34), (7.5, 5.30, .34), (10.3, 5.05, .48)], dry=.55, foot=True),
    dict(p=[(6.35, 0.0, .48), (6.35, 2.6, .40), (6.15, 5.0, .40), (5.2, 7.4, .36), (2.6, 10.1, .04)], dry=.6, foot=False),
    dict(p=[(6.25, 5.5, .16), (7.1, 7.2, .36), (8.6, 8.9, .66), (9.6, 9.42, .56), (11.3, 9.62, .03)], dry=.42, foot=False),
)
SCALE = 0.452                 # World units for one box unit.
PLACE = ((WU, (-5.12, 2.66), -0.02), (XIA, (0.42, 2.66), 0.02))


def path(points: list, origin: tuple[float, float], turn: float):
    """Curve and half width by arc length. The curve runs straight on past both ends."""
    q = crom(points, 400)
    c = rot2(np.stack([q[:, 0], -q[:, 1], 0 * q[:, 0]], 1) * SCALE, turn) + np.array([*origin, 0])
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))])
    k = d / d[-1]
    a, b = (c[1] - c[0]) / (k[1] - k[0]), (c[-1] - c[-2]) / (k[-1] - k[-2])

    def curve(s: Arr) -> Arr:
        s = np.asarray(s, float)
        p = np.stack([np.interp(s, k, c[:, i]) for i in range(3)], -1)
        return p + np.minimum(s, 0)[..., None] * a + np.maximum(s - 1, 0)[..., None] * b

    def half(s: Arr) -> Arr:
        return np.maximum(np.interp(s, k, q[:, 2]), 0.02) * SCALE * 1.12

    return curve, half, float(d[-1])


def paint(fx: Fx, mat: str, st: dict, origin: tuple[float, float], turn: float, seed: int, grow: float, wet: float,
          wander: float, thirst: float) -> None:
    """grow widens the stroke towards its end. thirst is how much of the dryness this layer shows."""
    curve, half0, length = path(st["p"], origin, turn)
    dry = (0.35 + st["dry"]) * thirst

    def half(s: Arr) -> Arr:
        return half0(s) + grow * (0.12 + 1.5 * ss(0.05, 0.95, s) + 1.1 * (vnoise(s * length * 1.3, seed) - 0.35))

    def ends(l: Arr) -> tuple[Arr, Arr]:
        round_ = 1 - np.sqrt(np.clip(1 - np.abs(l) ** 2.2, 0, 1))
        h0, h1 = float(half(0.0)) / length, float(half(1.0)) / length
        a = -0.55 * h0 - grow / length + h0 * (0.95 * round_ + 0.45 * l) + 0.14 * h0 * clump(l, seed + 1, 6)
        if st["foot"]:
            b = 1 + 0.45 * h1 + grow / length - h1 * (0.9 * round_ - 0.35 * l) - 0.35 * h1 * clump(l, seed + 2, 5)
        else:
            b = 1.02 + grow / length - 0.16 * dry * clump(l, seed + 2, 3)
        return a, b

    def load(s: Arr, l: Arr) -> Arr:
        k = clump(l, seed + 4, 3.0)
        end = 1.0 if not st["foot"] else 0.75
        run = rise(0.55 - 0.45 * k, 1.05, s) * dry * (0.45 + 1.15 * k) * end
        mid = np.exp(-((s - 0.55) / 0.2) ** 2) * dry * 0.55 * k ** 1.5  # Fast travel lifts some bristles.
        return wet - 0.34 * np.abs(l) ** 4 - run - mid

    h = float(np.max(half(np.linspace(0, 1, 40))))
    stroke(fx, mat, curve, half, load, ends, length, count=int(60 + 330 * h), n=int(40 + 26 * length),
           width=0.0125, wander=wander, seed=seed)


def m_fire(n) -> None:
    """Burning ink. White hot in patches, orange gold in the rest."""
    u, v = n.uv()
    x, y, _ = n.pos()
    k = cover(n, 0.5, 6.0, 9.0)
    a = n.smooth(0.32, 0.70, n.noise(u * 1.1, v * 7.0, 2.0, detail=4, rough=0.6))
    patch = n.smooth(0.42, 0.64, n.noise(x * 0.75, y * 0.75, 5.0, detail=3))
    dry = n.smooth(1.42, 0.85, n.attr())        # The driest bristles burn hottest.
    n.out(alpha=k, body=k * (0.16 + 0.46 * a + (0.75 * patch + 1.5 * dry) * (0.15 + a ** 1.5)) * n.param("gain", 1.0))


def build(fx: Fx) -> None:
    fx.mat("ink", m_mask(su=0.45, sv=7.0, tooth=10.0))
    fx.mat("fire", m_fire)
    fx.mat("lick", "glow", soft=1.3)
    fx.mat("spark", "glow", soft=1.2)


def strokes():
    for g, (glyph, origin, turn) in enumerate(PLACE):
        for i, st in enumerate(glyph):
            yield st, origin, turn, 100 * g + 7 * i + 3


def licks(fx: Fx) -> None:
    """Thin flames lift off the strokes. They all lean to the upper right, like a slow wind."""
    r = np.random.default_rng(4)
    for st, origin, turn, seed in strokes():
        curve, half, length = path(st["p"], origin, turn)
        for _ in range(int(3.4 * length)):
            s = 0.25 + 0.77 * r.uniform() ** 0.6
            c = curve(np.array([s, s + 0.01]))
            t = (c[1] - c[0]) / (np.linalg.norm(c[1] - c[0]) + 1e-9)
            side = np.array([-t[1], t[0], 0])
            side = side if side @ np.array([0.45, 1.0, 0]) > 0 else -side
            m = np.linspace(0, 1, 14)[:, None]
            ln = 0.14 + 0.50 * r.uniform() ** 2.0
            along = t * np.sign(t[0] + 1e-6)
            up = np.array([0.42, 0.9, 0])
            p = c[0] + side * float(half(s)) * 0.8 + (along * 1.1 * m + side * 0.12 * m + up * m ** 2.0 * 0.6) * ln
            p = p + side * np.sin(m * 5 + r.uniform(0, 6)) * 0.03 * m
            fx.ribbon(p, (0.035 + 0.075 * r.uniform()) * np.sin(PI * (0.12 + 0.88 * m[:, 0])) ** 0.8, "lick", e=1.5 * (1 - m[:, 0] * 0.6), cols=3)


def sparks(fx: Fx) -> None:
    """Embers leave the strokes and drift up to the right."""
    r = np.random.default_rng(11)
    pos, vel, k = [], [], []
    for st, origin, turn, seed in strokes():
        curve, half, length = path(st["p"], origin, turn)
        n = int(3 + 1.6 * length)
        s = 1.05 - 0.6 * r.uniform(0, 1, n) ** 2.5
        q = r.uniform(0, 1, n)
        d = np.stack([0.8 + 0.4 * r.normal(size=n), 0.7 + 0.35 * r.normal(size=n), 0 * s], 1)
        pos.append(curve(s) + d * (0.22 + 0.75 * r.uniform(0, 1, n) ** 1.6)[:, None])
        vel.append(d)
        k.append(q)
    p, d, k = np.concatenate(pos), np.concatenate(vel), np.concatenate(k)
    ok = (np.abs(p[:, 0]) < 5.8) & (p[:, 1] < 3.05)
    p, d, k = p[ok], d[ok], k[ok]
    fx.sparks(p, d, "spark", length=0.05 + 0.30 * k ** 4, width=0.010 + 0.018 * k ** 3, e=1.4 + 2.6 * k)


def frame(fx: Fx, t: float, i: int) -> None:
    layer = LAYERS[i]
    if layer == "fire":
        for st, origin, turn, seed in strokes():
            paint(fx, "fire", st, origin, turn, seed, 0.050, 1.50, 0.034, 0.55)
    elif layer == "ink":
        for st, origin, turn, seed in strokes():
            paint(fx, "ink", st, origin, turn, seed, 0.0, 1.32, 0.022, 1.45)
    else:
        dict(lick=licks, spark=sparks)[layer](fx)
