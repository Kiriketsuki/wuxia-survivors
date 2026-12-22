"""The app icon scene. A jian of light goes up through an enso that turns into a dragon.

The heavy start of the stroke is the head and the dry end is the tail, because a brush loses its
ink the same way. Each frame of this scene is one layer, and grade.py puts the layers together.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "vfx", "effects")]
import dragon as dr  # noqa: E402
from brush import clump, cover, m_mask, rise, stroke  # noqa: E402
from wx import *  # noqa: E402,F403

Arr = np.ndarray
LAYERS = ("back", "ink", "gold", "dragon", "blade", "hilt", "spark")
META = dict(id="icon", size=(2048, 2048), frames=len(LAYERS), view="top", span=10.24, palette="gold", samples=24)

CEN = (-0.42, -0.42)
RAD = 2.86                    # Radius of the ring.
HEAD_A = 0.12                 # Angle of the neck. The dragon climbs on the right side.
SWEEP = 5.44                  # The ring runs clockwise from the neck to the tail.
BODY = 0.50                   # Thickest radius of the dragon.
LEAN = -0.21                  # The sword leans to the right.


def ring(s: Arr) -> Arr:
    """s 0 is the neck and s 1 is the tail."""
    a = HEAD_A - SWEEP * s
    q = RAD + 0.16 * (s - 0.3) + 0.05 * np.sin(a * 2 + 0.4)
    return np.stack([CEN[0] + q * np.cos(a), CEN[1] + q * np.sin(a), 0 * a], -1)


def m_gold(n) -> None:
    """A gold brush stroke. The outer lip burns white and the streaks inside stay dark."""
    u, v = n.uv()
    k = cover(n, 0.30, 7.0, 9.0)
    a = n.smooth(0.34, 0.68, n.noise(u * 0.35, v * 6.0, 4.0, detail=5, rough=0.62))
    lip = n.smooth(n.param("lip", 0.12), 0.62, v)
    heat = n.smooth(0.3, 0.7, n.noise(u * 0.8, v * 1.4, 9.0, detail=3))
    n.out(glow=k * (0.07 + 0.62 * a ** 1.5 + 1.9 * lip * (0.25 + heat)) * n.param("gain", 1.0), alpha=k * 0.55, body=0.12)


def m_back(n) -> None:
    """Night mist. The light gathers behind the ring, so the dark edge of the stroke shows."""
    x, y, _ = n.pos()
    r = n.length(x * 0.95, y - 0.35)
    m = n.noise(x * 0.32, y * 1.05, 3.0, detail=6, rough=0.6, distort=0.5)
    w = n.noise(x * 0.16, y * 0.42, 8.0, detail=5, rough=0.6)
    n.out(body=n.smooth(6.9, 0.4, r) * 0.62 + (n.smooth(0.36, 0.72, m) * 0.30 + n.smooth(0.4, 0.7, w) * 0.22) * n.smooth(7.2, 2.0, r),
          alpha=1.0)


def m_facet(n) -> None:
    n.out(body=n.attr() * n.param("gain", 1.0), opaque=True)


class Turned:
    """Passes calls to Fx, but moves the geometry first. dragon.draw_head knows only a level flight."""

    def __init__(self, fx: Fx, move) -> None:
        self._fx, self._move = fx, move

    def __getattr__(self, k: str):
        return getattr(self._fx, k)

    def mesh(self, verts, *a, **k):
        return self._fx.mesh(self._move(np.asarray(verts, float)), *a, **k)

    def dots(self, pos, *a, **k):
        return self._fx.dots(self._move(np.asarray(pos, float)), *a, **k)


def build(fx: Fx) -> None:
    dr.build(fx)
    for k in ("limb0", "limb1"):
        fx.mat(k, dr.m_skin)
    fx.mat("eye", "solid", dark=5.0)
    fx.mat("back", m_back)
    fx.mat("mask", m_mask(su=0.3, sv=6.0, tooth=8.0))
    fx.mat("gold", m_gold)
    fx.mat("facet", m_facet)
    fx.mat("metal", dr.m_skin, gain=1.9)


def girth(s: Arr) -> Arr:
    return BODY * (0.86 + 0.14 * ss(0, 0.15, s)) * (1 - 0.80 * ss(0.30, 1.0, s))


def tail_ends(l: Arr) -> tuple[Arr, Arr]:
    return 0.0 + 0.02 * np.abs(l), 1.0 - 0.13 * clump(l, 8, 2.4)


def brush_ring(fx: Fx, mat: str, half: float, wet: float, seed: int, count: int) -> None:
    def load(s, l):
        k = clump(l, seed + 4, 3.0)
        return wet - 0.40 * np.abs(l) ** 4 - rise(0.66 - 0.36 * k, 1.0, s) * (0.45 + 0.70 * k)

    stroke(fx, mat, ring, lambda s: half * (0.80 + 0.20 * ss(0, 0.2, s)) * (1 - 0.40 * ss(0.45, 1.0, s)), load, tail_ends,
           RAD * SWEEP, count=count, n=260, width=0.022, wander=0.07, seed=seed)


def body(fx: Fx) -> None:
    """Scales from the neck to the far side. They burn away and leave the bare stroke."""
    n, seg = 300, 40
    s = np.linspace(-0.012, 0.80, n)
    p = ring(s)
    b = (s - s[0]) * RAD * SWEEP
    T, D, B = dr.frames_of(p, b * 0.0 + 0.6)
    T, B = -T, -B
    rad = girth(s)
    life = 1 - ss(0.41, 0.65, s)  # Whole where the sword goes behind it.
    a = np.linspace(-PI, PI, seg)
    v = p[:, None] + (D[:, None] * np.cos(a)[None, :, None] + B[:, None] * np.sin(a)[None, :, None]) * rad[:, None, None]
    U = np.concatenate([[0], np.cumsum(np.diff(b) / np.maximum(rad[1:], 0.12))])
    g = dr.Geo()
    g.add(v.reshape(-1, 3), dr.grid(n, seg), np.stack([np.repeat(U, seg), np.tile(a / TAU, n)], 1), np.repeat(life, seg))
    fx.set("scale", wave=0.35, gain=1.75)
    g.emit(fx, "scale")
    fin = dr.Geo()
    for i in range(16, int(n * 0.92), 6):
        h = (0.60 + 0.12 * math.sin(i)) * (0.3 + rad[i] / BODY) * 0.85
        m = np.linspace(0, 1, 7)[:, None]
        c = p[i] + D[i] * rad[i] * 0.86 + D[i] * h * m - T[i] * (h * 1.05 * m ** 1.6)
        dr.leaf(fin, c, 0.42 * (0.4 + rad[i] / BODY) * dr.taper(7, .25, .8), e=life[i], normal=B[i])
    fx.set("lock", life=1.0, gain=1.7)
    fin.emit(fx, "lock")


def head(fx: Fx) -> None:
    fx.path, fx.arcs = np.array([[-5.0, 0, 0], [5.0, 0, 0]]), np.array([0.0, 10.0])
    at = ring(np.array([0.0]))[0]
    turn, size = HEAD_A + PI / 2 + 0.16, 0.84

    def move(v: Arr) -> Arr:
        w = v * np.array([1, -1, 1]) * size       # The mirror puts the horns outside and the jaw inside.
        return rot2(w, turn) + at + np.array([0, 0, 0.6])

    for k, g in (("skin", 1.7), ("bone", 1.9), ("lock", 1.7)):
        fx.set(k, gain=g)
    dr.draw_head(Turned(fx, move), 5.0, 0.3, 0.62, 1.0, 1.0)


def sword_frame(p: Arr) -> Arr:
    """Sword space has the tip on +y. The guard sits at the origin."""
    return rot2(np.asarray(p, float), LEAN) + np.array([-0.86, -1.72, 0.0])


def blade(fx: Fx) -> None:
    L, w = 6.35, 0.43
    rows = [(0.0, 0.92), (0.30, 1.0), (L * 0.5, 0.86), (L - 1.25, 0.72), (L - 0.70, 0.52), (L - 0.28, 0.25), (L, 0.0)]
    # One facet takes the light and the other turns away. Without that the blade looks like a tube.
    for sg, e0, e1 in ((-1, 3.4, 2.2), (1, 1.10, 0.62)):
        v, e, f = [], [], []
        for y, k in rows:
            v += [(0, y, 0), (sg * w * k * 0.34, y, 0), (sg * w * k, y, 0)]
            up = 0.62 + 0.38 * y / L if sg > 0 else 1.0
            e += [e0 * up, (e0 + e1) / 2 * up, e1 * up]
        for i in range(len(rows) - 1):
            q = i * 3
            f += [(q, q + 1, q + 4, q + 3), (q + 1, q + 2, q + 5, q + 4)]
        fx.mesh(sword_frame(v), f, "facet", None, e)
    for sg in (-1, 1):  # Ground edges and the ridge are thin hot lines.
        edge = np.array([(sg * w * k, y, 0.05) for y, k in rows])
        fx.ribbon(sword_frame(edge), [0.075] * 4 + [0.07, 0.045, 0.0], "facet", e=3.4, cols=2)
    fx.ribbon(sword_frame([(0, 0, 0.05), (0, L * 0.5, 0.05), (0, L - 0.3, 0.05)]), [0.09, 0.06, 0.02], "facet", e=3.4, cols=2)


def hilt(fx: Fx) -> None:
    g = dr.Geo()
    # The guard is a pair of swept wings, the grip has a wrap, and a ring pommel holds the tassel.
    for q in (-1, 1):
        dr.rod(g, [(0, 0.02, 0.1), (0.42 * q, 0.04, 0.1), (0.88 * q, 0.20, 0.1), (1.10 * q, 0.56, 0.1)], [.25, .22, .15, .02], n=22, seg=16)
    dr.rod(g, [(0, 0.36, 0.16), (0, 0.0, 0.2), (0, -0.34, 0.1)], [.06, .30, .17], n=16, seg=18)
    y = np.linspace(-0.2, -1.62, 60)
    r = 0.155 + 0.030 * np.abs(np.sin(np.linspace(0, 9 * PI, 60)))
    dr.rod(g, np.stack([0 * y, y, 0 * y + 0.05], 1), r, n=60, seg=16)
    dr.rod(g, [(0, -1.55, 0.1), (0, -1.78, 0.12), (0, -2.04, 0.1)], [.14, .29, .05], n=16, seg=18)
    v, uv, e = np.concatenate(g.v), np.concatenate(g.uv), np.concatenate(g.e)
    fx.mesh(sword_frame(v), g.f, "metal", uv, e, smooth=True)
    t = dr.Geo()
    m = np.linspace(0, 1, 20)[:, None]
    for k in range(13):
        q = (k - 6) / 6
        c = np.array([0, -1.98, 0]) + m * np.array([-0.55 + 0.34 * q, -1.05 + 0.12 * abs(q), 0]) + \
            np.sin(m * 4.2 + 0.5 + 0.4 * q) * m * np.array([0.22, 0.03, 0])
        dr.leaf(t, c, 0.13 * dr.taper(20, .3, .6), normal=(0, 0, 1))
    v, uv, e = np.concatenate(t.v), np.concatenate(t.uv), np.concatenate(t.e)
    fx.set("lock", life=1.0, gain=1.5)
    fx.mesh(sword_frame(v), t.f, "lock", uv, e, smooth=True)


def sparks(fx: Fx) -> None:
    r = np.random.default_rng(5)
    n = 90
    s = np.where(r.uniform(0, 1, n) < 0.7, r.uniform(0.62, 1.06, n), r.uniform(0.0, 0.6, n))
    p = ring(s)
    t = ring(s + 0.01) - p
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    out = p - np.array([*CEN, 0])
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    d = t + out * r.normal(0.35, 0.35, (n, 1))
    p = p + out * (0.15 + 0.75 * r.uniform(-0.3, 1, (n, 1)) ** 1.0) + t * r.uniform(0, 0.6, (n, 1))
    k = r.uniform(0, 1, n)
    fx.sparks(p, d, "spark", length=0.14 + 0.62 * k ** 3, width=0.014 + 0.022 * k ** 3, e=3.0)


def frame(fx: Fx, t: float, i: int) -> None:
    k = LAYERS[i]
    if k == "back":
        fx.plane((0, 0, 0), 10.4, "back")
    elif k == "ink":
        brush_ring(fx, "mask", 0.80, 1.05, 21, 150)
    elif k == "gold":
        brush_ring(fx, "gold", 0.62, 1.62, 33, 190)
    elif k == "dragon":
        body(fx)
        head(fx)
    else:
        dict(blade=blade, hilt=hilt, spark=sparks)[k](fx)
