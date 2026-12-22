"""The near cliff, the bent pine and the swordsman. blender -b --factory-startup -noaudio -P title_models.py -- <out> <scale>

One unit is 100 pixels of the title picture. x runs right, z runs up, and the camera looks along +y with no tilt.
The moon stands behind the scene, so the edges catch the light.
"""
import math
import os
import sys
import traceback
from typing import Callable

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
from kit3d import Kit, V, rot, unit

FEET = np.array([4.95, 0.0, 9.02])
TALL = 4.5
ROBE, ROBE2, CLOTH, STRAW = (54, 66, 74), (40, 50, 58), (158, 170, 164), (124, 116, 92)
LX, LZ = [0, 1.6, 3.0, 4.2, 5.2, 6.0, 6.6], [8.5, 8.56, 8.74, 8.95, 9.02, 8.95, 8.72]  # The top line of the ledge.
ROCK, BARK = (74, 86, 88), (56, 54, 50)


def sheet(k: Kit, fn: Callable[[V, V], V], nu: int, nv: int, col: object, keep: Callable[[V, V], V] | None = None, closed: bool = False) -> None:
    """A cloth from a function of u and v. keep removes cells, for torn borders."""
    u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv))
    p = fn(u.ravel(), v.ravel())
    idx = np.arange(nu * nv).reshape(nv, nu)
    q = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
    if keep is not None:
        ok = keep(u.ravel(), v.ravel())
        q = q[ok[q].all(1)]
    c = col(u.ravel(), v.ravel()) if callable(col) else col
    k.mesh(p, q, c)


def ribbon(k: Kit, line: V, width: V, twist: V, col: object, tear: int = 0) -> None:
    """A strip of cloth along a line. twist turns it round its own axis."""
    n = len(line)
    t = unit(np.gradient(line, axis=0))
    up = unit(np.cross(t, (0, 1.0, 0)))
    side = np.cos(twist)[:, None] * up + np.sin(twist)[:, None] * np.array([0, 1.0, 0])
    r = np.random.default_rng(tear)
    ragged = 1 - 0.05 * r.random(9) - 0.07 * np.abs(np.linspace(-1, 1, 9)) ** 2

    def fn(u: V, v: V) -> V:
        i = np.clip(u * (n - 1) * np.interp(v, np.linspace(0, 1, 9), ragged), 0, n - 1)
        a = np.arange(n)
        c = np.stack([np.interp(i, a, line[:, j]) for j in range(3)], 1)
        s = np.stack([np.interp(i, a, side[:, j]) for j in range(3)], 1)
        w = np.interp(i, a, width)
        belly = 0.16 * np.sin(v * math.pi) * w
        return c + s * ((v - 0.5) * w)[:, None] + np.array([0, 1.0, 0]) * belly[:, None]

    sheet(k, fn, n, 9, col)


def cliff(k: Kit) -> None:
    r = np.random.default_rng(21)
    # The right border of the rock, from the foot of the picture up to the tip of the ledge.
    zs = np.array([-1.0, 0.8, 2.4, 4.0, 5.4, 6.6, 7.6, 8.3, 8.9])
    xs = np.array([3.6, 3.1, 3.7, 3.3, 3.9, 4.5, 5.3, 6.1, 6.5])
    def top(x):
        return 8.35 + 0.1 * x + 0.12 * np.sin(x * 2.1)
    for i in range(190):
        z = r.uniform(-1, 8.6)
        lim = float(np.interp(z, zs, xs))
        x = r.uniform(-0.6, lim)
        edge = lim - x
        rx = r.uniform(0.4, 0.95)
        rz = r.uniform(0.8, 1.9)
        x = min(x, lim - rx * 0.7)
        z = min(z, float(top(x)) - rz * 0.93)
        y = -0.4 - 1.1 * min(edge, 2.0) * r.uniform(0.3, 1) + r.uniform(0, 1.0)
        c = np.array(ROCK) * r.uniform(0.8, 1.15) * (0.62 + 0.38 * np.clip((z + 1) / 9, 0, 1))
        k.rock((rx, 0.75, rz), (x, y, z), c, 0.0, 300 + i, cuts=11, rough=0.025)
    # Broken slabs make the ledge.
    for i in range(44):
        x = 6.35 * (i + 0.5) / 44 + r.normal() * 0.08
        rx, rz = r.uniform(0.32, 0.62) + 0.18 * (x > 5.3), r.uniform(0.2, 0.42) * (1 - 0.5 * (x > 5.3))
        z = float(np.interp(x, LX, LZ)) - rz * 0.86
        k.rock((rx, 0.8, rz), (x, r.uniform(-0.75, 0.4), z), np.array(ROCK) * r.uniform(0.95, 1.3), 0.22, 700 + i, cuts=11, rough=0.02)
    n = 420
    x = np.concatenate([r.uniform(0, 6.3, n // 2), r.choice([0.9, 2.2, 3.4, 5.9, 6.2], n // 2) + r.normal(size=n // 2) * 0.16])
    p = np.stack([x, r.uniform(-0.9, 0.7, n), np.interp(x, LX, LZ) - 0.06], 1)
    d = np.stack([0.75 + r.normal(size=n) * 0.35, 0 * x, np.ones(n)], 1)
    c = np.array([44, 58, 50]) + (np.array([112, 126, 98]) - np.array([44, 58, 50])) * r.random((n, 1))
    k.blades(p, d, r.uniform(0.18, 0.55, n), 0.035, c, droop=0.25)


def pine(k: Kit) -> None:
    r = np.random.default_rng(5)

    def way(pts: list[tuple[float, float, float]], n: int = 40) -> V:
        """A smooth line through the points."""
        p = np.array(pts, float)
        t = np.linspace(0, len(p) - 1, n)
        i = np.clip(t.astype(int), 0, len(p) - 2)
        f = (t - i)[:, None]
        a, b, c, d = p[np.maximum(i - 1, 0)], p[i], p[i + 1], p[np.minimum(i + 2, len(p) - 1)]
        return 0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)

    def pad(at: V, w: float) -> None:
        n = int(1500 * w)
        a, q = r.uniform(0, 6.3, n), np.sqrt(r.random(n))
        # Needles grow in tufts, and each tuft is a small fan.
        m = int(26 * w) + 4
        tx, tz = r.uniform(-1, 1, m), r.random(m)
        i = r.integers(0, m, n)
        cx = tx[i] * w
        cz = (1 - tx[i] ** 2) * 0.34 * w * tz[i]
        p = np.stack([cx + r.normal(size=n) * 0.05, np.sin(a) * q * 0.5 * w, cz + r.normal(size=n) * 0.02], 1) + at
        fan = r.uniform(-1.25, 1.25, n)
        d = np.stack([np.sin(fan) + 0.45 * tx[i] + 0.22, r.normal(size=n) * 0.35, np.cos(fan) * 0.95 + 0.1], 1)
        c = np.array([26, 40, 38]) + (np.array([96, 120, 104]) - np.array([26, 40, 38])) * r.random((n, 1)) ** 1.6
        k.blades(p, d, r.uniform(0.2, 0.4, n), 0.022, c, droop=0.05)
        for _ in range(int(5 * w) + 2):  # Twigs below the needles.
            e = at + (r.uniform(-0.8, 0.8) * w, 0, 0.08 * w)
            k.tube(np.linspace(at + (0, 0, -0.1), e, 5), 0.02, BARK, seg=5)

    trunk = way([(1.0, 0.3, 8.2), (0.62, 0.3, 9.3), (0.35, 0.3, 10.4), (0.95, 0.3, 11.5), (1.55, 0.3, 12.4), (1.35, 0.3, 13.3), (1.9, 0.3, 14.1), (2.7, 0.3, 14.5)], 90)
    s = np.linspace(0, 1, 90)
    k.tube(trunk + np.stack([0.05 * np.sin(s * 40), 0 * s, 0 * s], 1), 0.36 * (1 - 0.8 * s ** 0.8) * (1 + 0.1 * np.sin(s * 70) + 0.07 * np.sin(s * 31)), BARK, 0, seg=14)
    for a in (-0.5, 0.35, 0.8):
        k.tube(way([(1.0, 0.1, 8.7), (1.0 + a * 0.8, -0.2, 8.62), (1.0 + a * 1.7, -0.35, 8.36)], 12), np.linspace(0.2, 0.05, 12), BARK, seg=8)
    arms = [([(0.95, 0.3, 11.5), (1.7, 0.1, 11.6), (2.4, 0.0, 12.0), (2.95, 0.0, 11.95)], [(2.95, 0.72), (2.2, 0.5)]),
            ([(1.5, 0.3, 12.6), (0.7, 0.2, 13.0), (0.0, 0.2, 13.7)], [(0.1, 0.95)]),
            ([(1.45, 0.3, 13.4), (2.6, 0.1, 13.55), (3.5, 0.0, 13.95), (4.35, 0, 13.9)], [(4.3, 0.85), (3.2, 0.7)]),
            ([(1.9, 0.3, 14.1), (1.4, 0.2, 14.9), (1.0, 0.2, 15.3)], [(0.95, 0.9)]),
            ([(2.7, 0.3, 14.5), (3.0, 0.2, 14.9)], [(2.75, 0.95)]),
            ([(0.4, 0.3, 10.5), (-0.3, 0.2, 11.0), (-0.6, 0.2, 11.4)], [(-0.1, 0.7)])]
    for pts, pads in arms:
        q = way(pts, 24)
        t = np.linspace(0, 1, 24)
        k.tube(q, (0.13 - 0.09 * t) * (1 + 0.12 * np.sin(t * 40)), BARK, 0, seg=9)
        for x, w in pads:
            i = int(np.argmin(np.abs(q[:, 0] - x)))
            pad(q[i] + (0, -0.12, 0.1), w)


def swordsman(k: Kit) -> None:
    turn = -0.42

    def place(p: V) -> V:
        return rot(np.asarray(p, float), (0, 0, 1), turn) * 1.0 + FEET

    np.random.default_rng(3)
    def wind(t):
        return np.clip(t, 0, None) ** 1.55
    # Legs and boots.
    for s, (fx, fy) in ((-1, (-0.3, 0.12)), (1, (0.33, -0.12))):
        leg = np.array([[s * 0.17, 0, 1.75], [s * 0.24, 0.02, 1.0], [fx, fy, 0.5], [fx, fy, 0.08]])
        t = np.linspace(0, 3, 16)
        q = np.stack([np.interp(t, range(4), leg[:, j]) for j in range(3)], 1)
        k.tube(place(q), np.interp(t, range(4), (0.2, 0.17, 0.12, 0.13)), (40, 46, 50), seg=10)
        v, f = k.ball(16)
        k.mesh(place(v * (0.13, 0.25, 0.1) + (fx, fy + 0.1, 0.08)), f, (30, 34, 38))

    # The skirt of the robe swings to the right. Deep folds run from the belt to the hem.
    def skirt(u: V, v: V) -> V:
        a = u * 2 * np.pi
        t = v
        fold = np.sin(a * 6 + 1.2 * np.sin(a * 2)) * 0.5 + np.sin(a * 11 + 2) * 0.28
        rad = 0.33 + 0.42 * t ** 1.1 + 0.15 * fold * t ** 0.75
        z = 2.42 - 1.92 * t + 0.09 * np.sin(a * 3 + 1) * t + 0.42 * wind(t) * np.clip(np.cos(a + 0.35), 0, 1)
        x = np.cos(a) * rad * 1.05 + 0.95 * wind(t) * (0.55 + 0.45 * np.cos(a)) + 0.06 * np.sin(t * 9 + a) * t
        y = np.sin(a) * rad * 0.8
        return place(rot(np.stack([x, y, z], 1), (0, 0, 1), -turn * 0.8))

    def dye(u: V, v: V) -> V:
        c = np.array(ROBE, float) * (1.15 - 0.3 * v[:, None])
        c[v > 0.955] = (98, 108, 106)
        return c

    sheet(k, skirt, 150, 60, dye)
    # Two long back panels fly out.
    for i, (h, ln, up, w) in enumerate(((2.2, 2.5, 0.12, 0.62), (2.0, 1.9, -0.3, 0.5))):
        t = np.linspace(0, 1, 46)
        line = np.stack([0.2 + ln * t, -0.32 - 0.1 * i + 0.16 * np.sin(t * 7 + i), h - 0.95 * np.sin(np.pi * t ** 0.75) * (0.75 + 0.25 * i) + up * t + 0.11 * np.sin(t * 8 + i * 2) * t], 1)
        ribbon(k, line + FEET, w * (0.45 + 0.75 * np.sin(np.pi * np.clip(t * 0.72 + 0.12, 0, 1))) * (1 - 0.5 * t ** 4), 0.5 * np.sin(t * 5 + i) * t, np.array(ROBE2) * (1.25 - 0.1 * i), 4 + i)

    # A short cloak on the shoulders gives the back a softer line.
    def cloak(u: V, v: V) -> V:
        a = np.pi * (0.94 + 1.12 * u)
        fold = np.sin(u * 27) * 0.5 + np.sin(u * 47 + 1) * 0.25
        rad = 0.2 + 0.42 * v ** 0.55 + 0.05 * fold * v
        x = np.cos(a) * rad * 1.12 + 0.62 * wind(v) * (0.4 + 0.8 * u)
        z = 3.5 - 0.16 * v ** 0.4 - 1.02 * v + 0.05 * np.sin(u * 17) * v + 0.42 * wind(v) * u ** 1.5
        return place(np.stack([x, np.sin(a) * rad * 0.8 - 0.04 - 0.1 * v, z], 1))

    sheet(k, cloak, 90, 36, lambda u, v: np.where(v[:, None] > 0.95, np.array([[104, 114, 112.0]]), np.array([(66, 78, 84)], float) * (1.05 - 0.15 * v[:, None])))

    # Torso: a back that is wide at the shoulders.
    prof = [(0.33, 2.36), (0.345, 2.5), (0.4, 2.75), (0.47, 3.0), (0.5, 3.18), (0.45, 3.32), (0.3, 3.44), (0.15, 3.52)]
    k.lathe(prof, ROBE, 0, 40, shape=lambda v: place(v * (1.0, 0.62, 1) * 1.0))
    k.lathe([(0.355, 2.3), (0.38, 2.34), (0.38, 2.5), (0.355, 2.54)], (128, 134, 126), 0, 40, shape=lambda v: place(v * (1.0, 0.68, 1)))
    for s in (0.0, 0.35):  # Belt ends.
        t = np.linspace(0, 1, 30)
        line = np.stack([0.05 + (1.25 + s) * t, -0.34 + 0.08 * np.sin(t * 9), 2.38 - 0.75 * np.sin(t * 2.0) + 0.1 * np.sin(t * 9 + s * 9) * t + s * 0.4 * t], 1)
        ribbon(k, line + FEET, 0.13 * np.ones(30), 0.8 * np.sin(t * 6 + s), (128, 134, 126), 2)

    # Arms with wide sleeves. The left hand holds the sword away from the body.
    def sleeve(pts: V, rad: tuple, blow: float, seed: int) -> None:
        t = np.linspace(0, len(pts) - 1, 30)
        c = np.stack([np.interp(t, range(len(pts)), pts[:, j]) for j in range(3)], 1)
        w = np.interp(t, range(len(pts)), rad)
        d = unit(np.gradient(c, axis=0))
        n = unit(np.cross(d, (0, 1.0, 0)))

        def fn(u: V, v: V) -> V:
            i = v * 29
            cc, nn, dd = (np.stack([np.interp(i, range(30), m[:, j]) for j in range(3)], 1) for m in (c, n, d))
            ww = np.interp(i, range(30), w) * (1 + 0.13 * np.sin(u * 2 * np.pi * 5 + seed) * v)
            a = u * 2 * np.pi
            p = cc + nn * (np.cos(a) * ww)[:, None] + np.cross(dd, nn) * (np.sin(a) * ww * 0.6)[:, None]
            # The loose side of the sleeve hangs and swings to the right.
            loose = np.clip(-(np.cos(a) * nn[:, 2]), 0, 1) * v ** 2
            return place(p + np.stack([blow * loose, 0 * v, -0.55 * loose], 1))

        sheet(k, fn, 40, 30, lambda u, v: np.where(v[:, None] > 0.93, np.array([[98, 108, 106.0]]), np.array([ROBE], float)))

    left = np.array([[-0.4, 0, 3.25], [-0.72, -0.1, 2.75], [-1.0, -0.22, 2.25]])
    right = np.array([[0.4, 0, 3.25], [0.68, -0.12, 2.72], [0.78, -0.05, 2.12]])
    sleeve(left, (0.19, 0.18, 0.25), 0.25, 1)
    sleeve(right, (0.19, 0.2, 0.32), 0.6, 2)
    ball, faces = k.ball(16)
    hand = np.array([-1.08, -0.24, 2.1])
    k.mesh(place(ball * (0.085, 0.085, 0.1) + hand), faces, (112, 100, 88))
    k.mesh(place(ball * (0.08, 0.08, 0.11) + (0.8, -0.05, 2.02)), faces, (112, 100, 88))

    # Head, hair and hat. The hat leans back, because he looks up at the moon.
    k.mesh(place(ball * (0.24, 0.26, 0.29) + (0, 0.04, 3.74)), faces, (36, 38, 42))
    k.tube(place(np.array([[0, 0, 3.4], [0, 0.02, 3.65]])), 0.13, (130, 116, 102), seg=10)
    def lean(v):
        return rot(rot(np.asarray(v, float), (1, 0, 0), 0.3), (0, 1, 0), 0.1) + (0, 0.02, 3.86)
    m = 72
    rim_r = 0.98
    prof2 = [(q * rim_r, 0.5 * (1 - q) ** 1.12) for q in np.linspace(1, 0.012, 22)]
    straw = np.array([np.array(STRAW) * (0.72 if i % 4 == 0 else 1.0) for i in range(22)])
    col = np.repeat(straw, m, 0) * np.tile(1 + 0.16 * np.sign(np.sin(np.linspace(0, 2 * np.pi, m, endpoint=False) * 18)), 22)[:, None]
    a = np.linspace(0, 2 * np.pi, m, endpoint=False)
    v = np.concatenate([np.stack([np.cos(a) * q, np.sin(a) * q, np.full(m, z) + 0.012 * np.sin(a * 9) * q], 1) for q, z in prof2])
    k._rings(place(lean(v)), 22, m, col, 0, 0, True)
    k.tube(place(lean(np.stack([np.cos(a) * rim_r, np.sin(a) * rim_r, 0.012 * np.sin(a * 9)], 1)[np.r_[0:m, 0]])), 0.022, np.array(STRAW) * 0.8, seg=6)
    for i in range(7):  # Long hair in the wind.
        t = np.linspace(0, 1, 26)
        line = np.stack([0.05 + (0.95 + 0.12 * i) * t, -0.2 - 0.02 * i + 0 * t, 3.62 - 0.55 * np.sin(t * 2.3) + 0.05 * i * t + 0.07 * np.sin(t * 8 + i * 0.5) * t], 1)
        k.tube(line + FEET, 0.045 * (1 - t) ** 0.7 + 0.004, (26, 28, 32), seg=6)

    # The scarf: a thick roll at the neck and two long tails.
    t = np.linspace(0, 2 * np.pi, 40)
    for z, q in ((3.43, 0.27), (3.52, 0.24)):
        k.tube(place(np.stack([np.cos(t) * q, np.sin(t) * q * 0.9, z + 0.035 * np.sin(t * 2 + z)], 1)), 0.085, CLOTH, seg=10)
    for i, (ln, up, w, ph) in enumerate(((3.9, 0.95, 0.36, 0.0), (3.1, 0.2, 0.3, 1.3))):
        t = np.linspace(0, 1, 80)
        line = np.stack([0.1 + ln * t * (1 - 0.06 * np.sin(t * 9 + ph)), -0.36 - 0.12 * i + 0.2 * np.sin(t * 8), 3.48 - 0.36 * np.sin(t * 2.6) + up * t ** 1.3 + (0.12 + 0.2 * t) * np.sin(t * 9.5 + ph + 2.4) * t ** 0.5], 1)
        ribbon(k, line + FEET, w * (0.55 + 0.6 * t) * (1 - 0.65 * np.clip(t - 0.88, 0, 1) / 0.12), 1.0 * np.sin(t * 7 + ph) * t ** 0.5, np.array(CLOTH) * (1 - 0.1 * i), 11 + i)

    # The sword. The picture script needs its two ends for the qi.
    a0 = place(hand)
    d = unit(np.array([-0.74, -0.05, -0.68]))
    tip = a0 + d * 2.35
    side = unit(np.cross(d, (0, 1.0, 0)))
    face = np.cross(d, side)

    def bar(p0: V, p1: V, w: float, th: float, col: tuple, glow: float = 0.0, point: float = 0.0) -> None:
        c = [p0, p1 - d * point]
        v = [q + side * w * sx + face * th * sy for q in c for sx, sy in ((1, 0), (0, 1), (-1, 0), (0, -1))] + [p1]
        f = [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)] + [(4 + i, 4 + (i + 1) % 4, 8) for i in range(4)] + [(3, 2, 1, 0)]
        k.mesh(np.array(v), f, col, 0, glow, smooth=False)

    bar(a0 + d * 0.2, tip, 0.055, 0.02, (170, 232, 206), 0.9, 0.16)
    bar(a0 + d * 0.12, a0 + d * 0.21, 0.17, 0.06, (150, 128, 78), 0, 0.01)
    bar(a0 - d * 0.34, a0 + d * 0.13, 0.036, 0.036, (60, 44, 40), 0, 0.01)
    k.mesh(ball * 0.065 + a0 - d * 0.37, faces, (150, 128, 78))
    t = np.linspace(0, 1, 20)  # A tassel in the wind.
    k.tube(a0 - d * 0.4 + np.stack([0.5 * t, 0 * t, 0.12 * np.sin(t * 5) - 0.1 * t], 1), 0.02 + 0.025 * t, (110, 128, 118), seg=6)
    k.sword_ends = (a0 + d * 0.2, tip)
    k.lamp(a0 + d * 1.2 + (0.1, -0.7, 0.1), 42, (0.32, 1.0, 0.66), 0.35)
    k.lamp(a0 + d * 0.9 + (-0.1, 0.8, 0.0), 20, (0.32, 1.0, 0.66), 0.35)


def main() -> None:
    out, scale = sys.argv[sys.argv.index("--") + 1], float(sys.argv[sys.argv.index("--") + 2])
    k = Kit((96, 116, 96), 40)
    for o in [o for o in bpy.data.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(o)
    k.sun(np.array([0.42, 0.9, 0.62]), 7.0, (0.86, 0.96, 0.94))
    k.sun(np.array([0.95, -0.55, 0.5]), 0.85, (0.66, 0.84, 0.86))
    k.sun(np.array([-0.8, -0.8, 0.5]), 0.3, (0.5, 0.75, 0.8))
    bg = next(n for n in k.sc.world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[1].default_value = 0.2
    cliff(k)
    pine(k)
    first = len(bpy.data.objects)
    swordsman(k)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    k.sc.collection.objects.link(cam)
    k.sc.camera = cam
    cam.data.type, cam.data.sensor_fit, cam.data.ortho_scale, cam.data.clip_end = "ORTHO", "HORIZONTAL", 10.8, 200
    cam.rotation_euler, cam.location = (math.pi / 2, 0, 0), (5.4, -60, 11.7)
    rd = k.sc.render
    rd.resolution_x, rd.resolution_y, rd.resolution_percentage = int(1080 * scale), int(2340 * scale), 100
    k._pass(os.path.join(out, "title_rgb"))
    k.sc.eevee.taa_render_samples = 1
    rd.filter_size = 0.01
    for i, tag in enumerate(("data", "id")):
        bpy.context.view_layer.material_override = k._data_material(i == 1)
        k._pass(os.path.join(out, f"title_{tag}"))
    ends = [(float(p[0]) * 100, 2340 - float(p[2]) * 100) for p in k.sword_ends]
    np.save(os.path.join(out, "title_sword.npy"), np.array(ends + [(first, 0)]))
    print("TITLE_OK")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        print("TITLE_FAIL")
