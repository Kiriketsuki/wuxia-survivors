"""The Black Tide. A great wave runs to +x and breaks in claws of foam."""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wx import *
from serpent import loop_noise

META = dict(id="wave", size=(448, 480), frames=16, fps=16, view="top", span=9.5, palette="water",
            anchor=(0.62, 0.5), loop=True, bloom=0.45, samples=20)

HALF = 3.75
CLAWS = 34


def m_sea(n: Shader) -> None:
    """The back of the wave. Streaks of light run up to the crest. u is across the wave, v runs from the tail to the crest."""
    u, v = n.uv()
    e = n.attr()
    f = loop_noise(n, v * -1.5, u * 13.0, 2.0, -1.0, detail=5)
    g = loop_noise(n, v * -2.4, u * 34.0, 5.0, -1.0, detail=3)
    lines = n.smooth(0.55, 0.95, f) * 0.8 + n.smooth(0.62, 0.98, g) * 0.5
    body = (v ** 1.6) * (0.10 + 0.42 * f) + lines * (0.12 + 0.75 * v ** 2.0)
    k = n.smooth(0.05, 0.55, v + (f - 0.5) * 0.5) * n.smooth(0.0, 0.10, u) * n.smooth(1.0, 0.90, u)
    n.out(body=body * e, glow=k * lines * v * 0.25 * e, alpha=n.clamp(k * 0.86 * e))


def m_lip(n: Shader) -> None:
    """The crest. White foam at its front edge and cold light behind it."""
    u, v = n.uv()
    e = n.attr()
    f = n.noise(u * 26 + n.param("cx"), v * 3.0 + n.param("cy"), 1.0, detail=5, rough=0.66)
    k = n.smooth(0.30, 0.62, f * 0.8 + v * 0.55 - 0.12)
    front = n.smooth(1.0, 0.94, v)
    n.out(body=(0.35 + 1.5 * v ** 2.0 * (0.45 + 0.9 * f)) * e, glow=(v ** 5.0) * front * 0.9 * e, alpha=n.clamp(k * front * n.smooth(0.0, 0.3, v) * e))


def m_foam(n: Shader) -> None:
    """A finger of foam with an ink outline, as in an old print."""
    u, v = n.uv()
    c = n.abs(v * 2 - 1)
    e = n.attr()
    f = n.noise(u * 5, v * 3, 2.0, detail=4)
    rim = n.smooth(0.74, 0.90, c)
    n.out(body=((1 - rim) * (0.75 + 0.9 * f * (1 - u * 0.4)) + 0.02) * e, alpha=n.clamp(n.smooth(1.0, 0.93, c) * n.smooth(0.0, 0.25, e)))


def crest(y: Num) -> np.ndarray:
    """x of the crest at a distance y from the middle. The ends hang back."""
    return 1.55 - 0.155 * np.asarray(y, float) ** 2


def build(fx: Fx) -> None:
    fx.mat("sea", m_sea)
    fx.mat("lip", m_lip)
    fx.mat("foam", m_foam)
    fx.mat("orb", "orb", soft=2.4, hot=0.8)
    fx.mat("drop", "orb", soft=1.2, hot=2.0, core=0.5)
    fx.mat("spark", "glow", soft=1.2)
    fx.mat("ink", "ink", su=1.2, sv=9, cover=0.8)
    r = np.random.default_rng(31)
    fx.cl = np.stack([np.linspace(-1, 1, CLAWS) + r.uniform(-0.02, 0.02, CLAWS), r.uniform(0, 1, CLAWS), r.uniform(0.65, 1.25, CLAWS)], 1)
    fx.dr = r.uniform(0, 1, (170, 5))


def claw(fx: Fx, base: np.ndarray, a: float, ln: float, curl: float, wd: float, e: float) -> None:
    s = np.linspace(0, 1, 22)
    ang = a + curl * s ** 1.3
    st = ln / 21
    p = base + np.stack([np.concatenate([[0], np.cumsum(np.cos(ang[:-1]) * st)]), np.concatenate([[0], np.cumsum(np.sin(ang[:-1]) * st)]), 0 * s], 1)
    fx.ribbon(p, wd * (0.35 + 0.65 * np.sin(np.clip(s * 0.8 + 0.12, 0, 1) * PI)) * (1 - s ** 4) ** 0.5, "foam", e=e, cols=7)


def frame(fx: Fx, t: float, i: int) -> None:
    fx.set("sea", t=t)
    fx.set("lip", cx=0.7 * math.cos(TAU * t), cy=0.5 * math.sin(TAU * t))
    fx.set("orb", gain=0.40)
    fx.plane((0.4, 0, -3), (6.6, 8.2), "orb")
    nu, nv = 70, 26
    y = np.linspace(-HALF, HALF, nu)
    v = np.linspace(0, 1, nv)
    swell = 0.10 * np.sin(y * 2.2 - TAU * t)
    front = crest(y) + swell
    back = front - (3.6 - 0.12 * y ** 2) - 0.5 * np.sin(y * 1.7 + 1.0)
    X = back[:, None] + (front - back)[:, None] * v[None]
    Y = np.repeat(y[:, None], nv, 1) * (0.88 + 0.12 * v[None])
    fx.mesh(np.stack([X, Y, 0 * X], -1).reshape(-1, 3), Fx._grid(nu, nv), "sea", np.stack([np.repeat(np.linspace(0, 1, nu), nv), np.tile(v, nu)], 1), 1.0)
    line = np.stack([front + 0.10, y, 0 * y + 0.4], 1)
    fx.ribbon(line[::-1], 0.95 * np.cos(y / HALF * PI / 2)[::-1] ** 0.4, "lip", e=1.0, bias=0.35, u=(0, 1), cols=9)
    # Claws of foam reach over, curl in and fall. Each one has its own moment in the loop.
    for k, seed, big in fx.cl:
        q = (t + seed) % 1.0
        y0 = k * HALF * 0.97
        base = np.array([float(crest(y0)) + 0.02, y0, 0.6 + 0.3 * seed])
        out = math.atan2(0.31 * y0, 1.0)
        reach = big * (0.55 + 0.55 * math.sin(PI * min(1.0, q * 1.15)))
        e = float(ss(0.0, 0.14, q) * (1 - ss(0.84, 1.0, q)))
        turn = (1 if k > 0 else -1) * (0.5 + 1.9 * q)
        claw(fx, base, out - turn * 0.25, reach, turn, 0.30 * big, e)
        for j, side in enumerate((-0.55, 0.5)):
            claw(fx, base + np.array([0.12, side * 0.16, 0.05]), out + side - turn * 0.2, reach * 0.62, turn * 0.8, 0.18 * big, e)
    a = fx.dr
    q = (a[:, 0] + t) % 1
    y0 = (a[:, 1] * 2 - 1) * HALF
    x0 = crest(y0) + 0.2 + (0.4 + 1.3 * a[:, 2]) * q
    p = np.stack([x0, y0 * (1 + 0.10 * q), 0 * q + 1.5], 1)
    g = np.sin(q * PI) ** 0.8
    fx.dots(p, (0.07 + 0.17 * a[:, 3] ** 2) * g + 0.01, "drop", e=1.5 * g)
    s = np.linspace(0, 1, 40)
    for j, k in enumerate(np.linspace(-0.8, 0.8, 7)):  # Ink runs in the wake.
        y0 = k * HALF
        px = float(crest(y0)) - 0.9 - 3.4 * s
        fx.ribbon(np.stack([px, y0 * (1 - 0.08 * s) + 0.10 * np.sin(5 * s - TAU * t + j * 2), 0 * s + 0.1], 1), 0.34 * np.sin(s * PI) ** 0.6, "ink", e=0.95 - 0.5 * s, u=(0, 1.2))
