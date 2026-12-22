"""Eighteen props. blender -b --factory-startup -noaudio -P prop_models.py -- <out folder> <name> [name ...]

z is up and the camera looks from the -y side. One unit is one metre.
"""
import math
import os
import sys
import traceback

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
from kit3d import Kit, V, rot, unit, wave

PPU = 200.0
MOSS, SNOW, ASH = (84, 102, 78), (196, 214, 226), (104, 104, 100)
STONE, DARK, WOOD, RED = (112, 120, 118), (58, 64, 64), (86, 76, 64), (128, 46, 38)


def rnd(seed: int) -> np.random.Generator:
    return np.random.default_rng(seed)


def shades(r: np.random.Generator, n: int, a: tuple, b: tuple) -> V:
    return np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * r.random((n, 1))


def grass(k: Kit, r: np.random.Generator, n: int, spread: float, a: tuple, b: tuple, ln: tuple = (0.18, 0.5), loc: tuple = (0, 0)) -> None:
    ang, rad = r.uniform(0, 6.3, n), spread * np.sqrt(r.uniform(0.25, 1, n))
    p = np.stack([np.cos(ang) * rad + loc[0], np.sin(ang) * rad * 0.8 + loc[1], np.zeros(n)], 1)
    d = np.stack([np.cos(ang) * 0.4 + r.normal(size=n) * 0.3, 0.35 + np.sin(ang) * 0.12 + r.normal(size=n) * 0.2, np.ones(n)], 1)
    k.blades(p, d, r.uniform(*ln, n), 0.045, shades(r, n, a, b), droop=0.15, shadow=False)


def mound(k: Kit, r: tuple, seed: int, loc: tuple = (0, 0, 0)) -> None:
    """A low snow drift. Many flat lumps give it an uneven border."""
    g = rnd(seed)
    parts = []
    for i in range(11):
        a, q = i * 2.4 + g.normal() * 0.3, math.sqrt((i + 0.3) / 11) * 0.72
        v, f = k.ball(20)
        s = g.uniform(0.3, 0.5)
        parts.append((v * (r[0] * s, r[1] * s, r[2] * g.uniform(0.55, 1.0)) + (math.cos(a) * r[0] * q, math.sin(a) * r[1] * q, 0) + loc, f))
    v, f = k.melt(parts, 0.04, 6)
    k.mesh(v, f, (112, 128, 138), 0.0, soft=True, shadow=False)


# ---------------------------------------------------------------- bamboo stage
def culms(k: Kit, seed: int, n: int, spread: float, tall: tuple, lean: float, cut: int) -> None:
    r = rnd(seed)
    ga, gb = (78, 104, 80), (118, 136, 92)
    for i in range(n):
        a = i * 2.4 + r.uniform(-0.4, 0.4)
        q = spread * math.sqrt((i + 0.4) / n)
        x, y = math.cos(a) * q, math.sin(a) * q * 0.8
        h = r.uniform(*tall) if i >= cut else r.uniform(0.7, 1.5)
        z = np.linspace(0, 1, 40)
        out = unit(np.array([x + r.normal() * 0.2, y * 0.7, 0]) + 1e-6) * lean * r.uniform(0.4, 1.1)
        pts = np.stack([x + out[0] * z ** 1.9 * h, y + out[1] * z ** 1.9 * h, z * h], 1)
        rad = r.uniform(0.085, 0.125)
        seg = r.uniform(0.42, 0.55)
        # The joints bulge. This makes the stem read as bamboo at a small size.
        ring = np.arange(seg, h, seg)
        zz = np.sort(np.concatenate([np.linspace(0, h, 30), ring - 0.035, ring, ring + 0.035]))
        zz = zz[(zz >= 0) & (zz <= h)]
        path = np.stack([np.interp(zz, pts[:, 2], pts[:, j]) for j in range(3)], 1)
        near = np.min(np.abs(zz[:, None] - ring[None]), 1) if len(ring) else np.ones(len(zz))
        w = rad * ((1 - 0.5 * (zz / 7) ** 1.3) * (np.clip((h - zz) / 1.3, 0.12, 1) ** 0.8 if i >= cut else 1)) * (1 + 0.32 * (near < 0.01) - 0.08 * ((near > 0.01) & (near < 0.05)))
        c = shades(r, 1, ga, gb)[0]
        k.tube(path, w, c, seg=12)
        for q in ring:
            p = np.array([np.interp(q, pts[:, 2], pts[:, j]) for j in range(3)])
            g = np.interp(q, zz, w) * 0.86
            k.lathe([(g * 1.12, -0.022), (g * 1.16, 0), (g * 1.05, 0.02)], (44, 56, 46), loc=p, seg=12)
        if i < cut:
            continue
        lp, ld, ll = [], [], []
        for q in ring[ring > h * 0.42]:
            for _ in range(int(r.integers(1, 4)) + (q > h * 0.8)):
                p = np.array([np.interp(q, pts[:, 2], pts[:, j]) for j in range(3)])
                b = r.uniform(0, 6.3)
                d = unit(np.array([math.cos(b), math.sin(b) * 0.9, 0.55]))
                ln = r.uniform(0.5, 1.15) * (1.25 - 0.5 * q / h)
                t = np.linspace(0, 1, 8)[:, None]
                br = p + d * t * ln - np.array([0, 0, 0.35]) * t ** 2 * ln
                k.tube(br, 0.014, (66, 84, 62), seg=5)
                for s in np.linspace(0.35, 1, 5):
                    at = br[int(s * 7)]
                    for _ in range(3):
                        lp.append(at)
                        ld.append(unit(d * (1, 1, 0) + r.normal(size=3) * (0.65, 0.65, 0.25) + (0, 0, -0.35)))
                        ll.append(r.uniform(0.3, 0.52))
        m = len(lp)
        k.blades(np.array(lp), np.array(ld), np.array(ll), 0.085, shades(r, m, (62, 92, 72), (134, 152, 104)), droop=0.22)
    grass(k, r, 90, spread * 1.5, (48, 66, 52), (104, 116, 80))
    for _ in range(6):
        a = r.uniform(0, 6.3)
        k.rock((r.uniform(0.1, 0.2),) * 3, (math.cos(a) * spread * 1.3, math.sin(a) * spread, 0.04), DARK, 1, int(r.integers(999)))


def bamboo_a(k: Kit) -> None:
    culms(k, 4, 9, 0.75, (5.2, 7.2), 0.13, 1)


def bamboo_b(k: Kit) -> None:
    culms(k, 17, 6, 0.6, (4.0, 6.0), 0.26, 2)


def rock_moss(k: Kit) -> None:
    k.rock((1.0, 0.75, 0.95), (0.1, 0.1, 0.42), STONE, 1, 3)
    k.rock((0.55, 0.5, 0.5), (-0.95, -0.25, 0.2), (98, 108, 106), 1, 8)
    k.rock((0.34, 0.3, 0.28), (0.95, -0.45, 0.1), STONE, 0.9, 12)
    grass(k, rnd(2), 110, 1.25, (52, 72, 54), (110, 124, 84))


def lantern(k: Kit) -> None:
    c = (124, 130, 124)
    r = 6
    k.lathe([(0.62, 0), (0.62, 0.12), (0.55, 0.18), (0.4, 0.24), (0.3, 0.32)], c, 0.8, r, smooth=False, turn=0.52)
    k.lathe([(0.2, 0.28), (0.17, 0.5), (0.2, 0.72), (0.2, 0.8), (0.16, 1.0), (0.19, 1.2)], c, 0.2, 16)
    k.lathe([(0.2, 1.18), (0.5, 1.32), (0.55, 1.42), (0.5, 1.44)], c, 0.7, r, smooth=False, turn=0.52)
    for i in range(6):  # Posts of the fire box, with paper light between them.
        a = 0.52 + i * math.pi / 3
        k.box((0.1, 0.1, 0.68), (math.cos(a) * 0.38, math.sin(a) * 0.38, 1.76), c, turn=(0, 0, a))
    k.lathe([(0.34, 1.44), (0.34, 2.1)], (255, 176, 84), 0, r, turn=0.52, glow=2.0, smooth=False)

    def flare(v: V) -> V:
        a = np.arctan2(v[:, 1], v[:, 0]) - 0.52
        q = np.abs(((a / (math.pi / 3)) + 0.5) % 1 - 0.5) * 2  # 0 at a corner, 1 between corners.
        rad = np.linalg.norm(v[:, :2], axis=1)
        edge = np.clip((rad - 0.3) / 0.36, 0, 1)
        s = 1 - 0.17 * q * edge
        return np.stack([v[:, 0] * s, v[:, 1] * s, v[:, 2] + 0.2 * (1 - q) ** 3 * edge], 1)

    k.lathe([(0.36, 2.08), (0.62, 2.1), (0.66, 2.15), (0.62, 2.2), (0.42, 2.32), (0.25, 2.46), (0.13, 2.58)], c, 1, 48, shape=flare, turn=0.52)
    k.lathe([(0.12, 2.54), (0.17, 2.6), (0.1, 2.66), (0.16, 2.76), (0.15, 2.86), (0.04, 3.02)], c, 0.4, 16)
    k.lamp((0, -0.75, 1.5), 26, (1.0, 0.62, 0.26), 0.25)
    k.lamp((-0.7, -0.2, 1.5), 14, (1.0, 0.62, 0.26), 0.25)
    grass(k, rnd(5), 70, 0.8, (52, 72, 54), (110, 124, 84), (0.12, 0.34))
    k.rock((0.24, 0.2, 0.18), (0.72, -0.35, 0.05), DARK, 1, 5)


def stele(k: Kit) -> None:
    c = (108, 116, 114)
    k.box((1.5, 0.95, 0.38), (0, 0, 0.19), c, 1, rough=0.02, seed=1, bevel=0.06)
    k.box((1.22, 0.7, 0.16), (0, 0, 0.45), c, 0.8, rough=0.015, seed=2)
    # The slab has a round top with one broken corner.
    n = 40
    t = np.linspace(-1, 1, n)
    top = 2.35 + 0.42 * np.sqrt(np.clip(1 - np.abs(t) ** 2.6, 0, 1))
    top = np.where(t > 0.42, top - 0.62 * (t - 0.42) + 0.05 * np.sin(t * 31), top)
    v, f = [], []
    hz = np.linspace(0, 1, 26)
    for s, y in ((0, -0.16), (1, 0.16)):
        for h in hz:
            v.append(np.stack([t * 0.5 * (1 - 0.03 * h), np.full(n, y), 0.5 + (top - 0.5) * h], 1))
    v = np.concatenate(v)
    m = len(hz)
    for s in (0, 1):
        for i in range(m - 1):
            for j in range(n - 1):
                b = s * m * n + i * n + j
                q = (b, b + 1, b + n + 1, b + n)
                f.append(q if s == 0 else q[::-1])
    e = m * n
    f += [((m - 1) * n + j, (m - 1) * n + j + 1, e + (m - 1) * n + j + 1, e + (m - 1) * n + j) for j in range(n - 1)]
    for j in (0, n - 1):
        f += [(i * n + j, (i + 1) * n + j, e + (i + 1) * n + j, e + i * n + j)[:: 1 if j == 0 else -1] for i in range(m - 1)]
    v[:, 1] += 0.012 * wave(v, 5, 3)
    def tip(p):
        return rot(rot(p - (0, 0, 0.5), (0, 1, 0), 0.05), (1, 0, 0), -0.05) + (0, 0, 0.5)
    k.mesh(tip(v), f, c, 0.9, smooth=False)
    k.text("剑\n冢", 0.72, lambda p: tip(np.stack([p[:, 0], np.full(len(p), -0.19), p[:, 1] + 1.42], 1)), (30, 36, 36), spacing=0.95)
    for x in (-0.4, 0.4):
        k.tube(tip(np.array([[x, -0.17, 0.62], [x, -0.17, 1.4], [x, -0.17, 2.2]])), 0.013, (44, 50, 50), seg=5)
    k.rock((0.24, 0.2, 0.16), (0.78, -0.58, 0.05), c, 0.8, 9)
    k.rock((0.16, 0.14, 0.12), (0.5, -0.75, 0.03), c, 0.6, 19)
    grass(k, rnd(6), 120, 1.0, (52, 72, 54), (110, 124, 84), (0.14, 0.42))


def fern(k: Kit) -> None:
    r = rnd(7)
    for i in range(15):
        a = i * 2.4 + r.uniform(-0.2, 0.2)
        ln = r.uniform(0.8, 1.35)
        t = np.linspace(0, 1, 26)
        rad = t * ln * 0.88
        z = np.sin(t * 2.4) * ln * 0.5 * r.uniform(0.75, 1.25) + 0.03
        p = np.stack([np.cos(a) * rad, np.sin(a) * rad * 0.95, z], 1)
        k.tube(p, 0.02 * (1 - 0.7 * t), (78, 84, 58), seg=5)
        d = unit(np.gradient(p, axis=0))
        side = np.array([-math.sin(a), math.cos(a), 0])
        q, dd, ll = [], [], []
        for j in range(3, 26):
            for s in (-1, 1):
                q.append(p[j])
                dd.append(unit(side * s + d[j] * 0.55 + (0, 0, 0.12)))
                ll.append(0.34 * math.sin(math.pi * min(1, t[j] ** 0.7 * 0.93 + 0.06)) * ln + 0.03)
        k.blades(np.array(q), np.array(dd), np.array(ll), 0.075, shades(r, len(q), (66, 100, 68), (118, 142, 88)), droop=0.2)
    for i in range(3):  # Young curled shoots.
        a = r.uniform(3.4, 6.0)
        t = np.linspace(0, 1, 30)
        c = np.stack([math.cos(a) * 0.14 + 0.09 * t * np.cos(t * 9), np.full(30, math.sin(a) * 0.16), 0.55 * np.minimum(t * 1.5, 1) + 0.07 * np.sin(t * 9) * t], 1)
        k.tube(c, 0.022, (128, 134, 84), seg=6)


# ---------------------------------------------------------------- snow stage
def needle_pad(k: Kit, r: np.random.Generator, c: V, w: float, snow: float) -> None:
    n = int(420 * w)
    a, q = r.uniform(0, 6.3, n), np.sqrt(r.random(n))
    p = np.stack([np.cos(a) * q * w * 0.9, np.sin(a) * q * w * 0.62, 0.16 * w * (1 - q ** 2) + r.normal(size=n) * 0.03], 1) + c
    d = np.stack([np.cos(a) * (0.3 + q), np.sin(a) * (0.3 + q), 0.75 - 0.75 * q + r.normal(size=n) * 0.15], 1)
    k.blades(p, d, r.uniform(0.22, 0.38, n), 0.035, shades(r, n, (34, 54, 50), (82, 104, 86)), top=0.0)
    m = int(3 + 3 * w)
    for i in range(m):
        b, e = r.uniform(0, 6.3), math.sqrt(r.random()) * w * 0.55
        k.blob((w * r.uniform(0.26, 0.42), w * r.uniform(0.2, 0.3), 0.12 * snow), c + (math.cos(b) * e, math.sin(b) * e * 0.62, 0.17 * w + 0.12), SNOW, 1, 0.16, int(r.integers(9999)), n=18)


def pine(k: Kit) -> None:
    r = rnd(12)
    z = np.linspace(0, 1, 40)
    path = np.stack([0.55 * np.sin(z * 4.4) * z ** 0.6 + 0.1 * np.sin(z * 11), 0.2 * np.sin(z * 5 + 1) * z, z * 5.0], 1)
    k.tube(path, 0.27 * (1 - 0.78 * z ** 0.8) * (1 + 0.09 * np.sin(z * 60)), (72, 60, 54), 0.9, seg=12)
    pads = [(0.34, -1.25, -0.25, 0.95), (0.42, 1.3, 0.1, 1.0), (0.54, -1.05, 0.25, 0.85), (0.6, 0.35, -0.55, 0.85), (0.7, 1.1, 0.05, 0.85),
            (0.78, -0.75, -0.1, 0.8), (0.9, 0.45, 0.0, 0.72), (1.0, 0.0, 0.0, 0.72)]
    for h, dx, dy, w in pads:
        p = np.array([np.interp(h, z, path[:, j]) for j in range(3)])
        e = p + (dx, dy, 0.18 + 0.1 * r.normal())
        t = np.linspace(0, 1, 10)[:, None]
        k.tube(p + (e - p) * t + np.array([0, 0, -0.22]) * np.sin(np.pi * t), 0.075 * (1 - 0.6 * t[:, 0]), (66, 56, 50), 1, seg=7)
        needle_pad(k, r, e, w, 1.0)
        needle_pad(k, r, p + (e - p) * 0.55 + (0, 0.1, 0.1), w * 0.55, 0.9)
    mound(k, (0.95, 0.7, 0.2), 3)
    for a in (0.6, 2.6, 4.0, 5.4):
        t = np.linspace(0, 1, 8)
        k.tube(np.stack([np.cos(a) * t * 0.75, np.sin(a) * t * 0.55, 0.26 * (1 - t) ** 1.5], 1), 0.1 * (1 - 0.7 * t), (72, 60, 54), 1, seg=7)


def pine_small(k: Kit) -> None:
    r = rnd(23)
    z = np.linspace(0, 1, 20)
    path = np.stack([0.12 * np.sin(z * 3), 0 * z, z * 2.9], 1)
    k.tube(path, 0.12 * (1 - 0.8 * z), (72, 60, 54), 0.5, seg=9)
    for i, h in enumerate(np.linspace(0.22, 0.98, 7)):
        w = 0.95 * (1 - h) + 0.12
        n = int(1100 * w)
        a, q = r.uniform(0, 6.3, n), r.uniform(0.05, 1, n) ** 0.6
        lobes = 1 + 0.16 * np.sin(a * 5 + i * 2)
        c = np.array([np.interp(h, z, path[:, j]) for j in range(3)])
        p = np.stack([np.cos(a) * q * w * lobes, np.sin(a) * q * w * 0.9 * lobes, 0.22 - 0.42 * q ** 1.3 * w], 1) + c
        d = np.stack([np.cos(a), np.sin(a), -0.35 + 0.25 * r.normal(size=n)], 1)
        k.blades(p, d, r.uniform(0.15, 0.28, n), 0.035, shades(r, n, (34, 56, 50), (84, 108, 88)))
        for j in range(5 if w > 0.35 else 2):
            b = j * 6.28 / 5 + i * 2 + 0.3
            e = w * 0.6
            k.blob((w * 0.33, w * 0.26, 0.07), c + (math.cos(b) * e, math.sin(b) * e * 0.85, 0.16 - 0.2 * w), SNOW, 1, 0.18, i * 9 + j, n=16)
    k.blob((0.1, 0.1, 0.12), path[-1] + (0, 0, 0.16), SNOW, 1, 0.1, 3, n=14)
    mound(k, (0.62, 0.48, 0.16), 5)


def rock_snow(k: Kit) -> None:
    c = (92, 102, 110)
    k.rock((1.05, 0.8, 1.15), (-0.05, 0.15, 0.4), c, 1, 31)
    k.rock((0.6, 0.5, 0.6), (0.95, -0.2, 0.2), c, 1, 44)
    k.rock((0.4, 0.34, 0.3), (-0.95, -0.4, 0.1), c, 1, 52)
    mound(k, (1.5, 0.85, 0.16), 8, (0, -0.1, 0))
    grass(k, rnd(3), 36, 1.2, (52, 58, 54), (118, 116, 92), (0.18, 0.5))


def lion(k: Kit) -> None:
    c, dark = (128, 138, 142), (46, 54, 58)
    k.box((1.75, 1.5, 0.22), (0, 0, 0.11), c, 1, bevel=0.03)
    k.box((1.5, 1.26, 0.5), (0, 0, 0.45), (108, 118, 122), 0, bevel=0.03, rough=0.01)
    k.box((1.7, 1.46, 0.16), (0, 0, 0.76), c, 1, bevel=0.04)
    for x in (-0.45, 0, 0.45):  # Carved panels on the front of the plinth.
        k.lathe([(0.17, 0), (0.13, 0.03), (0.1, 0.0), (0.05, 0.03), (0.01, 0.035)], (120, 130, 134), 0, 14,
                shape=lambda v, x=x: np.stack([v[:, 0] + x, -0.63 - v[:, 2], v[:, 1] + 0.45], 1))
    ball, faces = k.ball(28)

    def el(r: tuple, p: tuple) -> tuple[V, list]:
        return ball * r + p, faces

    def seat(v: V) -> V:  # The lion turns its head side a little to the left of the picture.
        return rot(v, (0, 0, 1), -0.32) * 1.12 + (0, 0.05, 0.82)

    body = [el((0.42, 0.52, 0.5), (0, 0.24, 0.5)), el((0.38, 0.36, 0.56), (0, -0.04, 0.82)), el((0.4, 0.38, 0.38), (0, -0.2, 1.45))]
    for s in (-1, 1):
        body += [el((0.24, 0.4, 0.36), (s * 0.38, 0.18, 0.34)), el((0.16, 0.26, 0.11), (s * 0.42, -0.22, 0.1)),
                 el((0.15, 0.16, 0.46), (s * 0.25, -0.32, 0.55)), el((0.17, 0.17, 0.2), (s * 0.27, -0.24, 0.9))]
    body += [el((0.18, 0.24, 0.12), (0.27, -0.46, 0.11)), el((0.18, 0.2, 0.13), (-0.27, -0.52, 0.5))]
    v, f = k.melt(body, 0.035)
    k.mesh(seat(v), f, c, 0.9)
    def brow(s: int) -> tuple[V, list]:
        """The inner end sits low and forward. That gives the angry look."""
        return rot(ball * (0.23, 0.12, 0.075), (0, 1, 0), -0.5 * s) + (s * 0.2, -0.65, 1.79), faces

    head = [el((0.36, 0.3, 0.3), (0, -0.32, 1.5)), el((0.31, 0.25, 0.13), (0, -0.62, 1.5)), el((0.26, 0.24, 0.07), (0, -0.6, 1.15)),
            el((0.17, 0.1, 0.09), (0, -0.83, 1.6)), el((0.07, 0.07, 0.06), (0.11, -0.85, 1.58)), el((0.07, 0.07, 0.06), (-0.11, -0.85, 1.58)), brow(1), brow(-1),
            el((0.12, 0.12, 0.1), (0.26, -0.68, 1.42)), el((0.12, 0.12, 0.1), (-0.26, -0.68, 1.42))]
    for s in (-1, 1):
        head.append(el((0.1, 0.07, 0.18), (s * 0.42, -0.34, 1.84)))
    v, f = k.melt(head, 0.025, 1)
    k.mesh(seat(v), f, (142, 152, 156), 0.6)
    k.mesh(seat(ball * (0.25, 0.19, 0.11) + (0, -0.6, 1.3)), faces, (26, 30, 32))
    for s in (-1, 1):
        k.mesh(seat(ball * 0.09 + (s * 0.18, -0.67, 1.68)), faces, (170, 180, 180))
        k.mesh(seat(ball * 0.042 + (s * 0.17, -0.755, 1.7)), faces, dark)
        for x in (0.07, 0.2):
            k.mesh(seat(ball * (0.036, 0.03, 0.085) + (s * x, -0.79 + x * 0.35, 1.36)), faces, (190, 196, 190))
    # The mane is rows of round curls, the mark of a guardian lion.
    for row, (yy, rad) in enumerate(((-0.24, 0.42), (-0.06, 0.46), (0.12, 0.42), (0.26, 0.3))):
        for a in np.arange(-0.75, math.pi + 0.8, 0.36) + row * 0.18:
            p = np.array([math.cos(a) * rad, yy, 1.45 + math.sin(a) * rad * 0.95])
            k.mesh(seat(ball * 0.105 + p), faces, (132, 142, 146), 0.8)
            k.mesh(seat(ball * 0.045 + p + unit(p - (0, 0.2, 1.4)) * 0.085), faces, (96, 106, 112), 0.3)
    k.mesh(seat(ball * (0.24, 0.24, 0.24) + (-0.3, -0.56, 0.24)), faces, c, 0.5)
    for a in (0, 1.05, 2.1):
        t = np.linspace(0, 2 * np.pi, 24)
        ring = np.stack([np.cos(t) * 0.245, np.zeros(24), np.sin(t) * 0.245], 1)
        k.tube(seat(rot(ring, (0.3, 0.2, 1), a) + (-0.3, -0.56, 0.24)), 0.012, dark, seg=5)
    t = np.linspace(-0.4, math.pi + 0.4, 20)
    k.tube(seat(np.stack([np.cos(t) * 0.36, -0.12 - 0.34 * np.abs(np.sin(t)) , 1.12 - 0.12 * np.sin(t)], 1)), 0.04, (126, 58, 46), seg=8)
    k.mesh(seat(ball * 0.09 + (0, -0.5, 0.96)), faces, (150, 116, 66))
    for i, a in enumerate((-0.5, 0, 0.5)):
        z = np.linspace(0, 1, 12)
        k.tube(seat(np.stack([a * np.sin(z * 2.6) * 0.6, 0.72 + 0.08 * z, 0.4 + z * (1.0 - abs(a) * 0.5)], 1)), 0.15 * np.sin(np.pi * (z * 0.85 + 0.12)), c, 0.9, seg=10)
    k.blob((0.3, 0.26, 0.1), seat(np.array([[0, -0.18, 1.92]]))[0], SNOW, 1, 0.1, 3)
    for x, y, a in ((-0.6, 0.45, 0.24), (0.62, 0.4, 0.26), (0.66, -0.5, 0.16), (-0.66, -0.45, 0.14)):
        k.blob((a, a * 0.9, 0.09), (x, y, 0.85), SNOW, 1, 0.12, int(a * 100))
    mound(k, (1.25, 0.95, 0.14), 5, (0, -0.05, 0))


def flags(k: Kit) -> None:
    r = rnd(8)
    k.tube(np.array([[0, 0, 0], [0.02, 0, 2.4], [-0.03, 0, 4.7]]), np.array([0.075, 0.065, 0.045]), (96, 78, 62), 0.3, seg=10)
    k.lathe([(0.11, 0), (0.13, 0.06), (0.05, 0.12), (0.09, 0.2), (0.01, 0.36)], (168, 132, 62), 0.5, 14, (-0.03, 0, 4.68))
    cols = [(84, 118, 148), (184, 188, 182), (142, 58, 50), (84, 118, 86), (176, 146, 74)]
    for q, end in enumerate(((-2.0, -0.35, 0.1), (1.9, 0.3, 0.1), (0.95, -1.35, 0.1))):
        a, b = np.array([-0.03, 0, 4.5]), np.array(end)
        t = np.linspace(0, 1, 60)[:, None]
        line = a + (b - a) * t - np.array([0, 0, 0.75]) * np.sin(np.pi * t) * (1, 1, 1)
        k.tube(line, 0.012, (120, 108, 92), seg=5)
        k.box((0.09, 0.09, 0.3), end, (86, 70, 56), 1)
        for i in range(7):
            s = 0.1 + i * 0.118
            j = int(s * 59)
            p, d = line[j], unit(line[j + 3] - line[j])
            m = 9
            u, w = np.meshgrid(np.linspace(0, 1, m), np.linspace(0, 1, m))
            u, w = u.ravel(), w.ravel()
            blow = w ** 1.3 * (0.16 + 0.07 * np.sin(u * 5 + i * 1.7)) + 0.03 * np.sin(u * 7 + w * 4 + i)
            v = p + d * (u * 0.5)[:, None] + np.array([0, 0, -1.0]) * (w * 0.6 * (1 - 0.1 * u * r.random()))[:, None] + np.array([0.9, -0.5, 0.25]) * blow[:, None]
            f = [(y * m + x, y * m + x + 1, (y + 1) * m + x + 1, (y + 1) * m + x) for y in range(m - 1) for x in range(m - 1)
                 if not (y == m - 2 and r.random() < 0.35)]
            c = np.array(cols[(i + q * 2) % 5], float) * r.uniform(0.85, 1.05)
            k.mesh(v, f, c, smooth=True)
            # Three rows of prayer text stay as dark lines.
            for wy in (0.3, 0.5, 0.7):
                e = np.abs(w.reshape(m, m)[:, 0] - wy).argmin()
                k.tube(v.reshape(m, m, 3)[e, 2:7] + (0, -0.012, 0.0), 0.009, c * 0.45, seg=4)
    mound(k, (0.75, 0.58, 0.22), 9)
    for i in range(6):
        a = i * 1.05
        k.rock((0.2, 0.17, 0.15), (math.cos(a) * 0.42, math.sin(a) * 0.34, 0.14), (88, 98, 106), 1, 60 + i)


def stump(k: Kit) -> None:
    bark, r = (84, 70, 60), rnd(4)

    def knots(v: V) -> V:
        a = np.arctan2(v[:, 1], v[:, 0])
        s = 1 + 0.07 * np.sin(a * 5 + 1) + 0.045 * np.sin(a * 11) + 0.03 * np.sin(a * 23)
        top = v[:, 2] > 0.7
        return np.stack([v[:, 0] * s, v[:, 1] * s, v[:, 2] + top * (0.09 * np.sin(a + 0.6) + 0.03 * np.sin(a * 9))], 1)

    k.lathe([(0.78, 0), (0.6, 0.16), (0.53, 0.4), (0.52, 0.66), (0.5, 0.74), (0.47, 0.74)], bark, 0.25, 64, shape=knots, smooth=False)
    rings = [(0.475, 0.8)] + [(q, 0.85) for q in np.linspace(0.46, 0.02, 34)]
    tone = np.array([(150, 124, 92) if i % 7 > 1 else (104, 82, 60) for i in range(len(rings))], float)
    k.lathe(rings, np.repeat(tone, 64, 0), 0.0, 64, shape=lambda v: v * (1, 1, 1) + np.stack([0 * v[:, 0], 0 * v[:, 0], 0.09 * np.sin(np.arctan2(v[:, 1], v[:, 0]) + 0.6) * np.hypot(v[:, 0], v[:, 1]) / 0.47], 1))
    k.tube(np.array([[0, 0, 0.9], [0.2, -0.12, 0.88], [0.42, -0.2, 0.86]]) + (0, 0, 0.0), 0.014, (52, 42, 36), seg=5)
    k.blob((0.32, 0.24, 0.09), (-0.16, 0.17, 0.92), SNOW, 1, 0.14, 4)
    for a in np.arange(0, 6.2, 1.05):
        t = np.linspace(0, 1, 10)
        a2 = a + 0.35 * t + r.normal() * 0.1
        q = 0.45 + t * r.uniform(0.25, 0.55)
        k.tube(np.stack([np.cos(a2) * q, np.sin(a2) * q * 0.85, 0.3 * (1 - t) ** 1.8 - 0.02], 1), 0.13 * (1 - 0.75 * t), bark, 0.25, seg=8)
    k.tube(np.array([[0.4, 0.1, 0.5], [0.72, 0.05, 0.75], [0.86, 0.08, 1.12]]), np.array([0.07, 0.05, 0.025]), bark, 0.4, seg=8)
    mound(k, (1.15, 0.85, 0.12), 7)
    grass(k, r, 26, 0.95, (52, 58, 54), (118, 116, 92), (0.16, 0.4))


# ---------------------------------------------------------------- ruins stage
def dragon_coil(k: Kit, r0: float, z0: float, z1: float, turns: float, c: tuple, phase: float) -> None:
    t = np.linspace(0, 1, 90)
    a = phase + t * turns * 2 * np.pi
    p = np.stack([np.cos(a) * r0, np.sin(a) * r0, z0 + (z1 - z0) * t], 1)
    k.tube(p, 0.085 * np.sin(np.pi * np.clip(t * 0.95 + 0.05, 0, 1)) ** 0.5, c, 0.4, seg=8)
    out = np.stack([np.cos(a), np.sin(a), 0 * a], 1)
    k.blades(p[4:-3:2] + out[4:-3:2] * 0.05, out[4:-3:2] * 0.7 + (0, 0, 0.7), 0.12, 0.07, c, shadow=False)


def drum(k: Kit, r0: float, h: float, c: tuple, seed: int, place: object) -> None:
    n = 48
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    v = [np.stack([np.cos(a) * r0, np.sin(a) * r0, np.full(n, z * h)], 1) for z in np.linspace(0, 1, 12)]
    jag = 0.16 * np.sin(a * 2 + seed) + 0.09 * np.sin(a * 5 + 2) + 0.05 * np.sin(a * 13)
    for i, ring in enumerate(v):
        ring[:, 2] += jag * (i / 11) ** 3
    cap = [np.stack([np.cos(a) * r0 * q, np.sin(a) * r0 * q, h + jag * q + 0.07 * np.sin(a * 7 + q * 9)], 1) for q in (0.9, 0.6, 0.3, 0.02)]
    p = np.concatenate(v + cap)
    m = len(p) // n
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n)]
    col = np.repeat(np.array([c] * 11 + [(118, 114, 106)] * (m - 11), float), n, 0)
    k.mesh(place(p), f, col, 0.35, smooth=False)


def pillar(k: Kit) -> None:
    stone = (118, 116, 108)
    k.box((1.35, 1.35, 0.26), (0, 0, 0.13), stone, 0.7, rough=0.02, bevel=0.05, seed=4)
    k.lathe([(0.6, 0.24), (0.68, 0.32), (0.68, 0.4), (0.56, 0.5), (0.5, 0.52)], stone, 0.6, 40)
    drum(k, 0.42, 2.6, RED, 1, lambda p: p + (0, 0, 0.5))
    k.lathe([(0.435, 0.72), (0.45, 0.74), (0.45, 0.86), (0.435, 0.88)], (142, 112, 62), 0, 40)
    dragon_coil(k, 0.44, 0.98, 2.75, 1.9, (152, 124, 72), 2.6)
    def tip(p):
        return rot(rot(p, (0, 1, 0), 1.45), (0, 0, 1), -0.42) + (0.75, -0.62, 0.36)
    drum(k, 0.36, 1.15, RED, 4, tip)
    r = rnd(6)
    for i in range(12):
        a = r.uniform(0, 6.3)
        q = r.uniform(0.75, 1.35)
        k.rock((r.uniform(0.07, 0.2),) * 3, (math.cos(a) * q, math.sin(a) * q * 0.8, 0.04), stone, 0.6, 70 + i)


def censer(k: Kit) -> None:
    br, hi = (122, 104, 66), (150, 130, 80)
    k.box((1.5, 1.2, 0.2), (0, 0, 0.1), (110, 110, 104), 0.8, bevel=0.05, rough=0.015)
    base = len(k.sc.objects)
    k.lathe([(0.3, 0.52), (0.52, 0.6), (0.62, 0.8), (0.6, 1.0), (0.5, 1.1), (0.52, 1.16), (0.64, 1.22), (0.64, 1.3), (0.55, 1.3), (0.52, 1.2)], br, 0.25, 48)
    k.lathe([(0.53, 1.2), (0.3, 1.27), (0.01, 1.29)], (126, 122, 114), 0, 32)
    for z in (0.72, 1.0):
        k.lathe([(0.6, z), (0.645, z + 0.02), (0.6, z + 0.05)], hi, 0, 48)
    for i in range(16):
        a = i * math.pi / 8
        k.blob((0.055, 0.055, 0.055), (math.cos(a) * 0.62, math.sin(a) * 0.62, 0.88), hi, n=10)
    for i in range(3):
        a = -math.pi / 2 + i * 2 * math.pi / 3 + 0.35
        t = np.linspace(0, 1, 12)
        q = 0.4 + 0.12 * np.sin(t * 3.1)
        k.tube(np.stack([np.cos(a) * q, np.sin(a) * q, 0.72 - 0.8 * t], 1), 0.13 - 0.07 * np.sin(t * 2.6) + 0.03 * (t > 0.88), br, seg=10)
    for s in (-1, 1):
        t = np.linspace(0, math.pi, 16)
        k.tube(np.stack([s * (0.6 + 0.1 * np.sin(t)), 0.17 * np.cos(t), 1.24 + 0.36 * np.sin(t)], 1), 0.05, hi, seg=8)
    for x, y, h in ((-0.12, 0.02, 0.62), (0.02, -0.08, 0.74), (0.15, 0.04, 0.55)):
        k.tube(np.array([[x, y, 1.24], [x * 1.5, y, 1.24 + h]]), 0.017, (112, 52, 42), seg=6)
        k.blob((0.03, 0.03, 0.045), (x * 1.5, y, 1.25 + h), (255, 132, 60), glow=3, n=10)
    k.lamp((0, -0.3, 2.0), 3, (1, 0.5, 0.2))
    for o in list(k.sc.objects)[base:]:  # Lift the bowl, so the camera sees the three legs.
        o.location.z += 0.28
    k.cloud = [q + (0, 0, 0.28) if q[:, 2].min() > 0.3 else q for q in k.cloud]
    r = rnd(2)
    for i in range(6):
        a = r.uniform(0, 6.3)
        k.rock((r.uniform(0.06, 0.13),) * 3, (math.cos(a) * 0.95, math.sin(a) * 0.75, 0.03), (104, 102, 96), 0.7, 90 + i)


def banner(k: Kit) -> None:
    def lean(p):
        return rot(p, (0, 1, 0), 0.09)
    k.tube(lean(np.array([[0, 0, 0], [0, 0, 2.5], [0, 0, 5.0]])), np.array([0.075, 0.065, 0.05]), (84, 70, 58), seg=10)
    k.lathe([(0.05, 0), (0.1, 0.06), (0.05, 0.12), (0.11, 0.24), (0.0, 0.62)], (146, 132, 96), 0, 6, lean(np.array([[0, 0, 4.98]]))[0], smooth=False)
    k.tube(lean(np.array([[-0.12, -0.08, 4.68], [0.7, -0.08, 4.74], [1.5, -0.08, 4.66]])), 0.04, (84, 70, 58), seg=8)
    nx, ny = 50, 100

    def cloth(u: V, w: V) -> V:
        """u and w run from 0 to 1 across and down the cloth."""
        wind = w ** 1.2
        x = 0.05 + u * 1.38 + 0.5 * wind + 0.05 * np.sin(w * 7 + u * 2)
        y = -0.1 - 0.42 * wind * np.sin(u * 2.2 + 0.6) + 0.17 * wind ** 0.6 * np.sin(u * 8.5 + w * 5)
        z = 4.68 - w * 3.1 + 0.42 * wind * u + 0.06 * np.sin(u * 9 + w * 4) * wind
        return lean(np.stack([x, y, z], -1))

    u, w = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, 1, ny))
    v = cloth(u.ravel(), w.ravel())
    r = rnd(5)
    end = 0.8 + 0.1 * np.sin(np.linspace(0, 1, nx) * 9 + 1) + 0.09 * np.sin(np.linspace(0, 1, nx) * 31) + r.normal(size=nx) * 0.03
    f = []
    for j in range(ny - 1):
        for i in range(nx - 1):
            uu, ww = i / nx, j / ny
            side = uu > 0.985 - 0.09 * max(0, math.sin(ww * 14)) * ww
            hole = (uu - 0.76) ** 2 * 5 + (ww - 0.64) ** 2 * 1.4 < 0.0075 or (abs(uu - 0.22) < 0.022 * (ww - 0.5) * 6 and ww > 0.55)
            if ww < end[i] and not side and not hole:
                f.append((j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i))
    c = np.array([146, 38, 34.0]) * (1.05 - 0.35 * w.ravel()[:, None])
    band = (w.ravel() < 0.05) | (u.ravel() < 0.05) | (u.ravel() > 0.93)
    c[band] = (124, 96, 54)
    k.mesh(v, f, c)
    k.text("武", 1.3, lambda p: cloth(p[:, 0] / 1.38 + 0.49, 0.35 - p[:, 1] / 3.1) + (0, -0.035, 0.02), (22, 18, 18))
    t = np.linspace(0, 1, 16)
    for s in (0.0, 0.5):  # Loose cords at the top.
        k.tube(lean(np.stack([-0.1 - 0.25 * t + 0.08 * np.sin(t * 7 + s * 5), -0.1 + 0 * t, 4.7 - (0.9 + s) * t], 1)), 0.018, (146, 112, 60), seg=5)
    r = rnd(3)
    for i in range(9):
        a = i * 0.7
        k.rock((r.uniform(0.12, 0.26),) * 3, (math.cos(a) * 0.36, math.sin(a) * 0.3, 0.07), (108, 106, 100), 0.7, 20 + i)


def deadtree(k: Kit) -> None:
    r = rnd(16)
    bark = (76, 70, 68)

    def grow(p: V, d: V, ln: float, rad: float, depth: int) -> None:
        n = 12
        pts = [p]
        for _ in range(n):
            d = unit(d + r.normal(size=3) * (0.17, 0.13, 0.1) + (0, 0, 0.03))
            pts.append(pts[-1] + d * ln / n)
        q = np.array(pts)
        t = np.linspace(0, 1, n + 1)
        k.tube(q, rad * (1 - 0.55 * t) * (1 + 0.1 * np.sin(t * 25 + p[0] * 9)), bark, 0.3, seg=max(5, 11 - depth * 2))
        if depth >= 4 or rad < 0.012:
            return
        for i in range(int(r.integers(2, 4)) if depth else 4):
            j = int(r.uniform(0.45, 1) * n) if i else n
            side = unit(r.normal(size=3) * (1, 0.7, 0.35))
            grow(q[j], unit(d * 0.62 + side * 0.95 + (0, 0, 0.12)), ln * r.uniform(0.5, 0.74), rad * (1 - 0.55 * j / n) * 0.72, depth + 1)

    grow(np.array([0, 0, 0.0]), np.array([0.22, 0, 1.0]), 2.0, 0.27, 0)
    for a in np.arange(0, 6.2, 0.9):
        t = np.linspace(0, 1, 10)
        a2 = a + 0.5 * t
        q = 0.12 + t * r.uniform(0.3, 0.75)
        k.tube(np.stack([np.cos(a2) * q, np.sin(a2) * q * 0.85, 0.4 * (1 - t) ** 2.4], 1), 0.13 * (1 - 0.8 * t), bark, 0.5, seg=8)
    # A crow gives the bare tree a point of interest.
    pts = np.concatenate(k.cloud)
    top = pts[np.argmax(pts[:, 2] - np.abs(pts[:, 0] + 0.4) * 0.8)]
    crow = (34, 36, 44)
    k.blob((0.2, 0.11, 0.12), top + (0, 0, 0.13), crow)
    k.blob((0.085, 0.075, 0.08), top + (-0.17, 0, 0.25), crow)
    k.blades([top + (-0.23, 0, 0.25)], [(-1, 0, -0.15)], 0.13, 0.05, (90, 84, 70))
    k.blades([top + (0.1, 0, 0.13)] * 3, [(1, 0.1, -0.25), (1, -0.1, -0.3), (1, 0, -0.35)], 0.36, 0.09, crow)
    for i in range(6):
        a = r.uniform(0, 6.3)
        k.rock((r.uniform(0.08, 0.17),) * 3, (math.cos(a) * 0.95, math.sin(a) * 0.75, 0.03), (96, 94, 90), 0.7, 40 + i)


def skulls(k: Kit) -> None:
    bone, pit = (176, 168, 146), (26, 24, 24)
    ball, faces = k.ball(24)

    def skull(at: tuple, yaw: float, pitch: float, s: float, jaw: bool) -> None:
        def put(v: V) -> V:
            return rot(rot(v, (1, 0, 0), pitch), (0, 0, 1), yaw) * s + at

        parts = [(ball * (0.3, 0.36, 0.29) + (0, 0.08, 0.36), faces), (ball * (0.21, 0.18, 0.2) + (0, -0.16, 0.2), faces),
                 (ball * (0.27, 0.09, 0.07) + (0, -0.22, 0.38), faces)]
        parts += [(ball * (0.09, 0.12, 0.06) + (q * 0.2, -0.18, 0.2), faces) for q in (-1, 1)]
        if jaw:
            parts.append((ball * (0.17, 0.15, 0.06) + (0, -0.2, -0.02), faces))
        v, f = k.melt(parts, 0.03, 2)
        k.mesh(put(v), f, bone, 0.35)
        for q in (-1, 1):
            k.mesh(put(ball * (0.085, 0.07, 0.08) + (q * 0.115, -0.28, 0.27)), faces, pit)
        k.mesh(put(ball * (0.035, 0.04, 0.055) + (0, -0.34, 0.16)), faces, pit)
        for x in np.linspace(-0.12, 0.12, 6):
            k.mesh(put(ball * (0.021, 0.02, 0.04) + (x, -0.325 + x * x * 3, 0.045)), faces, (196, 188, 164))

    skull((-0.42, -0.1, 0.02), 0.35, -0.25, 1.15, True)
    skull((0.4, -0.16, 0.0), -0.5, -0.2, 1.05, False)
    skull((0.02, 0.36, 0.05), 0.1, -0.3, 1.1, True)
    skull((0.02, 0.1, 0.5), -0.15, -0.35, 1.12, True)
    skull((0.95, 0.22, 0.02), -1.1, 0.35, 0.95, False)
    r = rnd(4)
    for i in range(9):  # Long bones and ribs.
        a, q = r.uniform(0, 6.3), r.uniform(0.75, 1.1)
        c = np.array([math.cos(a) * q, math.sin(a) * q * 0.7 - 0.05, 0.06])
        d = unit(np.array([r.normal(), r.normal() * 0.7, 0.05]))
        t = np.linspace(-1, 1, 14)
        bend = np.array([0, 0, 1.0]) * (0.13 * (1 - t ** 2))[:, None] * (i % 2)
        k.tube(c + d * (t * 0.3)[:, None] + bend, 0.034 * (1 + 0.7 * np.abs(t) ** 7), bone, 0.3, seg=8)
    # A rusted sword stands in the pile.
    def tip(p):
        return rot(rot(np.asarray(p, float), (0, 1, 0), 0.3), (1, 0, 0), 0.12) + (0.42, 0.3, 0.1)
    k.box((0.11, 0.022, 1.25), tip([[0, 0, 0.62]])[0], (126, 122, 118), turn=(0.12, 0.3, 0), bevel=0.01)
    k.box((0.36, 0.08, 0.07), tip([[0, 0, 1.27]])[0], (126, 98, 54), turn=(0.12, 0.3, 0), bevel=0.02)
    k.tube(tip([[0, 0, 1.28], [0, 0, 1.45], [0, 0, 1.62]]), 0.036, (72, 44, 38), seg=8)
    k.blob((0.06, 0.05, 0.05), tip([[0, 0, 1.66]])[0], (126, 98, 54), n=12)


def gate(k: Kit) -> None:
    stone, gold = (112, 110, 104), (148, 118, 64)
    yaw, tilt = 0.2, 0.13

    def turn(v: V, at: tuple = (0, 0, 0.62)) -> V:
        return rot(rot(np.asarray(v, float), (0, 1, 0), tilt), (0, 0, 1), yaw) + at

    k.box((5.0, 0.42, 0.5), (0, 0, 0.62), RED, 0.3, turn=(0, tilt, yaw), rough=0.02, bevel=0.05, n=24, seed=2)
    for x in (-2.35, 2.35):
        k.box((0.36, 0.52, 0.62), turn([[x, 0, 0]])[0], gold, 0.2, turn=(0, tilt, yaw), bevel=0.05)
    for x in (-1.75, 1.75):
        for dz, w in ((0.36, 0.5), (0.54, 0.8)):
            k.box((w, 0.36, 0.16), turn([[x, 0, dz]])[0], (96, 110, 98), 0.4, turn=(0, tilt, yaw), bevel=0.03)
    # The name board of the temple still hangs on the beam.
    k.box((1.75, 0.12, 0.86), turn([[0.0, -0.3, 0.12]])[0], (44, 46, 48), turn=(0, tilt, yaw), bevel=0.03, rough=0.008)
    for dz, w, h in ((0.55, 1.86, 0.09), (-0.31, 1.86, 0.09)):
        k.box((w, 0.17, h), turn([[0, -0.31, dz]])[0], gold, 0.2, turn=(0, tilt, yaw), bevel=0.02)
    for x in (-0.9, 0.9):
        k.box((0.09, 0.17, 0.9), turn([[x, -0.31, 0.12]])[0], gold, turn=(0, tilt, yaw), bevel=0.02)
    k.text("天剑门", 0.6, lambda p: turn(np.stack([p[:, 0], np.full(len(p), -0.385), p[:, 1] + 0.12], 1)), (196, 164, 92))
    # Broken posts at both ends, and roof tiles on the ground.
    drum(k, 0.27, 0.9, RED, 2, lambda p: p + (-2.15, 0.5, 0.2))
    k.lathe([(0.42, 0), (0.46, 0.1), (0.38, 0.22), (0.3, 0.24)], stone, 0.7, 28, (-2.15, 0.5, 0))
    k.lathe([(0.42, 0), (0.46, 0.1), (0.38, 0.22), (0.3, 0.24)], stone, 0.7, 28, (2.1, 1.05, 0))
    drum(k, 0.27, 0.45, RED, 5, lambda p: p + (2.1, 1.05, 0.2))
    r = rnd(9)
    for i in range(26):
        x, y = r.uniform(-2.4, 2.4), r.choice([-1, 1]) * r.uniform(0.5, 0.95) + 0.1
        a = np.linspace(0, math.pi, 9)
        ln, q = r.uniform(0.22, 0.42), 0.095
        v = np.concatenate([np.stack([np.cos(a) * w, np.full(9, yy), np.sin(a) * w * 0.8], 1) for yy in (0, ln) for w in (q,)])
        f = [(j, j + 1, 10 + j, 9 + j) for j in range(8)]
        k.mesh(rot(rot(v, (1, 0, 0), r.normal() * 0.2), (0, 0, 1), r.uniform(0, 6.3)) + (x, y, 0.03), f, (74, 88, 86), 0.4)
    for i in range(10):
        k.rock((r.uniform(0.07, 0.19),) * 3, (r.uniform(-2.6, 2.6), r.uniform(-0.8, 1.2), 0.03), stone, 0.7, 120 + i)


COVER = {**dict.fromkeys(("bamboo_a", "bamboo_b", "rock_moss", "lantern", "stele", "fern"), MOSS),
         **dict.fromkeys(("pine", "pine_small", "rock_snow", "lion", "flags", "stump"), SNOW),
         **dict.fromkeys(("pillar", "censer", "banner", "deadtree", "skulls", "gate"), ASH)}

if __name__ == "__main__":
    out, names = sys.argv[sys.argv.index("--") + 1], sys.argv[sys.argv.index("--") + 2:]
    for name in names:
        try:
            kit = Kit(COVER[name])
            globals()[name](kit)
            kit.shoot(out, name, PPU)
            print("PROP_OK", name, flush=True)
        except Exception:
            traceback.print_exc()
            print("PROP_FAIL", name, flush=True)
