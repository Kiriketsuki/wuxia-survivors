"""Qi rushes from all sides into the hero while a technique gathers force."""
from __future__ import annotations

from wx import *

META = dict(id="gather", size=(416, 416), frames=24, fps=24, view="top", span=8.4, palette="gold",
            anchor=(0.5, 0.5), loop=True, bloom=0.5, samples=16)

RIBBONS = 44
MOTES = 150


def build(fx: Fx) -> None:
    fx.mat("silk", "streak", su=1.1, sv=6, hot=1.3, solid=0.5)
    fx.mat("ink", "ink", su=1.4, sv=7, cover=0.7)
    fx.mat("spark", "glow", soft=1.2)
    fx.mat("pool", "orb", soft=2.4, hot=0.8, core=0.22)
    fx.mat("ring", "shock", width=0.16, hot=0.7, rough=0.08)
    r = np.random.default_rng(21)
    fx.rb = np.stack([r.uniform(0, TAU, RIBBONS), (np.arange(RIBBONS) * 0.618) % 1, r.uniform(2.6, 3.7, RIBBONS), r.uniform(0.12, 0.40, RIBBONS), r.uniform(0.5, 1.0, RIBBONS)], 1)
    fx.mo = np.stack([r.uniform(0, TAU, MOTES), r.uniform(0, 1, MOTES), r.uniform(2.4, 3.5, MOTES), r.uniform(0.3, 1.0, MOTES)], 1)


def winding(a0: float, far: float, q: np.ndarray) -> np.ndarray:
    """A point on its way in. q runs from 0 at the rim to 1 at the hero."""
    rad = far * (1 - q) ** 1.35 + 0.18
    a = a0 + 1.9 * q ** 1.4
    return np.stack([np.cos(a) * rad, np.sin(a) * rad, 0.4 * q], -1)


def frame(fx: Fx, t: float, i: int) -> None:
    s = np.linspace(0, 1, 46)
    for a0, seed, far, width, light in fx.rb:
        head = (t + seed) % 1.0
        q = np.clip(head * 1.45 - 0.55 * (1 - s), 0, 1)
        p = winding(a0, far, q)
        e = light * np.sin(np.clip(head, 0, 1) * PI) ** 0.7 * ss(0, 0.5, s) * (1 - ss(0.93, 1.0, q))
        w = width * (0.35 + 0.65 * (1 - q)) * np.sin(np.clip(s * 0.94 + 0.04, 0, 1) * PI) ** 0.6
        fx.ribbon(p - np.array([0, 0, 1.0]), w * 2.6, "ink", e=np.clip(e, 0, 1))
        fx.ribbon(p, w, "silk", e=1.5 * e)
    a0, seed, far, big = fx.mo.T
    q = (seed + t) % 1.0
    p = winding(a0, 1.0, q) * np.stack([far, far, np.ones(MOTES)], 1)
    v = winding(a0, 1.0, np.minimum(q + 0.02, 1)) - winding(a0, 1.0, q)
    fx.sparks(p + np.array([0, 0, 0.5]), v, "spark", length=0.10 + 0.55 * big * q, width=0.014 + 0.022 * big, e=2.4 * np.sin(q * PI) ** 0.6)
    for k in range(3):  # Rings close in on the hero.
        q = (t + k / 3) % 1.0
        fx.mat(f"ring{k}", "shock", width=0.10, hot=0.8, rough=0.05)
        fx.set(f"ring{k}", radius=0.86 * (1 - q) ** 1.2 + 0.05, gain=0.34 * math.sin(PI * q) ** 1.2)
        fx.plane((0, 0, -0.6), 8.0, f"ring{k}")
    fx.set("pool", gain=0.42 + 0.06 * math.sin(TAU * t))
    fx.plane((0, 0, -0.8), 3.4, "pool")
