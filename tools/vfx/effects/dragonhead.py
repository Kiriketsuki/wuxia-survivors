"""The dragon's head in a loop: jaws work, mane and whiskers stream. The neck ends at the origin."""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wx import *
from dragonparts import Geo, head_static, hide, jaw_static, leaf, materials, R, rod, taper

META = dict(id="dragonhead", size=(384, 336), frames=14, fps=14, view="top", span=6.0, palette="gold",
            anchor=(0.42, 0.40), loop=True, bloom=0.34, samples=24, quality=84)

S = 1.16
LOCKS = 64


def build(fx: Fx) -> None:
    materials(fx)
    fx.head, fx.jaw = head_static(), jaw_static()
    r = np.random.default_rng(8)
    fx.locks = [(1 if k % 2 else -1, r.uniform(-1.35, 0.85), r.uniform(-1.05, -0.62), r.uniform(0.9, 1.75), r.uniform(0, TAU), r.uniform(0.17, 0.32), r.uniform(-0.25, 0.35)) for k in range(LOCKS)]
    fx.sp = np.stack([r.uniform(0, 1, 50), r.uniform(-1, 1, 50), r.uniform(0.3, 1, 50)], 1)


def frame(fx: Fx, t: float, i: int) -> None:
    w = TAU * t
    gape = 0.62 + 0.30 * math.sin(w)
    nod = 0.05 * math.sin(w + 0.8)
    fx.set("scale", wave=t, gain=1.15)
    x = np.linspace(-0.55, 0.55, 30)
    hide(fx, x, np.full(30, R * 1.02), 0.0)

    def xf(v: np.ndarray) -> np.ndarray:
        v = rot_axis(v, (0, 1, 0), -0.30)  # The face turns a little to the viewer.
        v = rot_axis(v, (1, 0, 0), 0.34)   # The crown leans to the viewer, so both horns show.
        return rot2(v, nod + 0.06 * gape) * S + np.array([1.22, 0.06, 0.9])

    ja, hinge = -(0.16 + 0.62 * gape), np.array([-0.40, -0.24, 0])

    def jxf(v: np.ndarray) -> np.ndarray:
        return xf(rot2(v, ja) + hinge)

    for m in ("skin", "bone", "lock"):
        fx.set(m, life=1.0)
    for part, f in ((fx.head, xf), (fx.jaw, jxf)):
        for k, g in part.items():
            g.emit(fx, k, f)

    hair, m = Geo(), np.linspace(0, 1, 13)
    for q, th, x0, ln, ph, wd, up in fx.locks:
        out = np.array([0, math.sin(th), math.cos(th) * q])
        c = np.array([x0, 0.02, 0]) + out * np.array([1, 0.40, 0.42])
        c = c + np.outer(m, np.array([-1.0, 0, 0])) * ln + np.outer(np.sin(m * 1.9) * 0.62 * ln, out * np.array([1, 1.0, 0.6]))
        c[:, 1] += np.sin(m * 4.2 - w * 2 + ph) * 0.16 * m + up * m ** 2
        leaf(hair, c, wd * taper(13, 0.28, 0.75), normal=(0.0, 0.25 * math.sin(th), 1))
    for q in (-1, 1):
        e = np.outer(m, (-0.62, 0.26, 0.34 * q)) + np.array([-0.72, 0.26, 0.42 * q]) + np.outer(m * m, (0, -0.14, 0))
        leaf(hair, e, 0.30 * np.sin(m * PI * 0.92 + 0.22) ** 0.8, normal=(0.1, 0.2, 1))
    hair.emit(fx, "lock", xf)

    beard = Geo()
    for k in range(9):
        q = (k - 4) / 4
        c = np.outer(m, (-0.62 + 0.18 * abs(q), -0.62 + 0.30 * abs(q), 0.1 * q)) + np.array([1.12 - 0.117 * k, -0.12, 0.10 * q])
        c[:, 0] += np.sin(m * 4 - w * 2 + k) * 0.10 * m
        leaf(beard, c, 0.15 * taper(13, 0.3, 0.8), normal=(0, 0, 1))
    beard.emit(fx, "lock", jxf)

    whisk = Geo()
    for q in (-1, 1):
        s = np.linspace(0, 1, 30)
        px = 0.92 + 0.55 * np.sin(s * 2.4) - 3.1 * s ** 1.6
        py = -0.02 + (1.25 if q > 0 else -1.35) * np.sin(s * 2.0) + 0.20 * np.sin(s * 9 - w * 2 + q) * s
        rod(whisk, np.stack([px, py, (0.30 + 0.5 * s) * q], 1)[::3], [0.055, 0.045, 0.035, 0.02, 0.006], n=44, seg=6, e=1.6)
    whisk.emit(fx, "bone", xf)

    eye = xf(np.array([[-0.10, 0.25, 0.50]]))
    fx.set("orb", gain=1.0)
    fx.dots(eye + np.array([0, 0, 0.5]), 0.62 * S, "orb", e=6.0)
    throat = jxf(np.array([[0.55, 0.30, 0]])) + np.array([0, 0, -0.4])
    fx.dots(throat, 1.7, "orb", e=0.75 * gape)
    # Embers fly back from the jaws.
    q = (fx.sp[:, 0] + t) % 1.0
    p = np.stack([2.3 - 4.6 * q, fx.sp[:, 1] * (0.5 + 1.1 * q), 0 * q + 1.4], 1)
    fx.mat("spark", "glow", soft=1.2)
    fx.sparks(p, np.tile([-1.0, 0, 0], (50, 1)) + np.outer(fx.sp[:, 1], [0, 0.3, 0]), "spark", length=0.14 + 0.2 * fx.sp[:, 2], width=0.02 + 0.02 * fx.sp[:, 2], e=2.6 * np.sin(q * PI))
