"""The Vermilion Bird. A great bird of fire flies to +x, seen from above, with a train of burning plumes."""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wx import *
from crane import along, feathers, flap, loose
from serpent import m_flow, m_flowink

META = dict(id="phoenix", size=(512, 448), frames=16, fps=16, view="top", span=10.2, palette="fire",
            anchor=(0.60, 0.5), loop=True, bloom=0.5, samples=20)

BIG = 1.44


def m_blaze(n: Shader) -> None:
    """A feather that burns from its edge. The shaft and the lip are white hot, the vane is deep red."""
    u, v = n.uv()
    s = v * 2 - 1
    c = n.abs(s)
    e, w = n.attr(), n.param("heat", 1.0)
    barb = n.noise((u - c * 0.18) * 26, s * 1.3, 2.0, detail=2, rough=0.5)
    wash = n.noise(u * 3, s * 1.5, e * 7, detail=4)
    shaft = n.smooth(0.16, 0.02, c) * n.smooth(1.0, 0.55, u)
    lip = n.smooth(0.62, 0.96, c)
    lee = n.smooth(-1.0, 0.7, s)
    tip = n.smooth(0.45, 1.0, u)
    fray = n.noise(u * 5, s * 6, 5.0, detail=4, rough=0.7)
    cov = n.smooth(1.05, 0.72, u + (fray - 0.5) * 0.5)
    lit = 0.10 + 0.62 * lee * (0.35 + 0.75 * barb) * (0.4 + 0.9 * wash) + shaft * 1.1 + lip * (0.45 + 1.1 * tip) + tip * 0.45
    n.out(body=lit * w, glow=(tip * 0.35 + lip * tip * 0.6) * cov * w, alpha=n.clamp(cov * 0.95))


def m_down(n: Shader) -> None:
    """Body plumage that glows from inside."""
    u, v = n.uv()
    nx, ny, nz = n.nrm()
    f = n.noise(u * 9, v * 20, 1.0, detail=4, rough=0.6)
    r = n.rim(0.35) ** 2.0
    n.out(body=(0.25 + 1.0 * f * n.clamp(nz * 0.7 + ny * 0.4) + r * 1.5) * n.attr(), opaque=True)


def build(fx: Fx) -> None:
    fx.mat("snow", m_blaze, heat=1.05)
    fx.mat("covert", m_blaze, heat=0.85)
    fx.mat("ember", m_blaze, heat=0.62)
    fx.mat("body", m_down)
    fx.mat("flow", m_flow, su=1.0, sv=4, dist=1.4, hot=1.4)
    fx.mat("smoke", m_flowink, su=1.1, sv=4, dist=1.0, cover=0.7)
    fx.mat("orb", "orb", soft=2.0, hot=1.6)
    fx.mat("haze", "orb", soft=1.8, hot=0.0)
    fx.mat("spark", "glow", soft=1.2)
    r = np.random.default_rng(12)
    fx.m = r.uniform(0, 1, (150, 5))


def wings(fx: Fx, t: float) -> None:
    d = PI / 180
    arm = [(0.34, 0.08), (0.34, 0.55), (0.74, 1.12), (0.66, 1.62)]
    s = np.linspace(0, 1, 46)
    for sd in (1, -1):
        for k, (y0, x0, ln, wd, g) in enumerate(((2.35, 0.0, 2.3, 0.70, 1.0), (1.8, -0.5, 2.3, 0.95, 0.8), (1.1, -0.8, 2.0, 0.85, 0.6))):
            yy = y0 * (1 - 0.30 * s ** 1.5) + 0.12 * np.sin(5 * s - TAU * t + k) * s
            p = flap(np.stack([x0 - ln * s, yy, 0 * s], 1), t, sd) * np.array([BIG, BIG, 1])
            p[:, 2] = -2 + 0.1 * k
            fx.ribbon(p, 1.5 * wd * np.sin(s ** 0.6 * PI) ** 0.8, "smoke", e=0.9 - 0.5 * s)
            fx.ribbon(p + [0, 0, 0.5], wd * np.sin(s ** 0.6 * PI) ** 0.8, "flow", e=1.25 * g * ss(0, 0.2, s) * (1 - s) ** 0.6)
        rows = ((np.linspace(0, 1, 13), "ember", [(0.42, 1.25), (0.14, 0.62), (0.12, 0.10)], (158, 186), 1.45, 0.25, 0.0, 0.14),
                (np.linspace(0, 1, 12), "snow", [(0.66, 1.62), (0.64, 1.38), (0.42, 1.05)], (96, 160), 1.45, 0.24, 0.05, 0.34),
                (np.linspace(0, 1, 15), "covert", [(0.60, 1.60), (0.62, 1.12), (0.24, 0.55), (0.24, 0.08)], (120, 182), 0.86, 0.23, 0.10, 0.12),
                (np.linspace(0, 1, 17), "snow", [(0.66, 1.60), (0.70, 1.12), (0.32, 0.55), (0.32, 0.08)], (118, 182), 0.46, 0.17, 0.15, 0.1))
        for k, mat, root, (a0, a1), ln, wd, z, curl in rows:
            shape = 0.72 + 0.42 * np.sin((0.2 + 0.62 * k) * PI) if curl > 0.3 else 1.0
            wing(fx, mat, along(root, k), lerp(a0, a1, k ** 0.8) * d, ln * shape, wd, t, sd, z, curl)
        q = along(arm, np.linspace(0, 1, 40))
        q = np.concatenate([q, 0 * q[:, :1] + 0.18], 1)
        fx.tube(flap(q, t, sd) * np.array([BIG, BIG, 1]), np.linspace(0.13, 0.04, 40), "body", e=1.5, seg=12)


def wing(fx: Fx, mat: str, root: np.ndarray, ang: Num, ln: Num, wd: Num, t: float, sd: int, z: float, curl: float) -> None:
    """crane.feathers draws at its own size, so this moves the finished mesh to the larger one."""
    before = len(fx.temp)
    feathers(fx, mat, root, ang, ln, wd, t, sd, z, curl=curl)
    import mathutils
    for ob, _ in fx.temp[before:]:
        ob.matrix_world = mathutils.Matrix.Diagonal((BIG, BIG, 1, 1)) @ ob.matrix_world


def train(fx: Fx, t: float) -> None:
    """Five long tail plumes in slow waves. Each ends in an eye of light."""
    s = np.linspace(0, 1, 60)
    for j, k in enumerate((0.0, 1.0, -1.0, 2.0, -2.0)):
        ln = 4.4 - 0.45 * abs(k)
        x = -0.8 - ln * s
        y = k * (0.10 + 0.62 * s ** 1.1) + 0.32 * np.sin(s * 5.2 - TAU * t + k * 0.9) * s
        p = np.stack([x, y, 0 * s - 0.4 + 0.05 * j], 1)
        fx.ribbon(p, 0.62 * np.sin(np.clip(s * 0.95 + 0.04, 0, 1) * PI) ** 0.55, "flow", e=1.2 * (1 - 0.45 * s))
        fx.ribbon(p + [0, 0, 0.1], 0.30 * (0.4 + s), "ember", e=0.4 + 0.3 * s, cols=7)
        fx.ribbon(p + [0, 0, 0.15], 0.07 * (1 - s) + 0.03, "spark", e=1.8 * (1 - 0.5 * s))
        fx.dots(p[-6:-5] + [0, 0, 0.3], 0.95, "orb", e=1.0)


def frame(fx: Fx, t: float, i: int) -> None:
    for k in ("flow", "smoke"):
        fx.set(k, t=t)
    fx.set("haze", gain=0.34)
    fx.plane((-0.3, 0, -3), (7.6, 7.0), "haze")
    train(fx, t)
    wings(fx, t)
    u = np.linspace(0, 1, 40)
    x = lerp(-1.3, 1.0, u)
    fx.tube(np.stack([x, 0 * x, 0 * x + 0.35], 1), 0.36 * np.sin(np.clip(u * 0.93 + 0.05, 0, 1) ** 0.85 * PI) ** 0.75, "body", seg=22, flat=0.7, e=1.25)
    for sd in (1, -1):
        for j in range(8):
            g = math.sin((j + 1.2) / 9 * PI) ** 0.6
            loose(fx, np.array([1.0 - 0.26 * j, sd * g * 0.10, 0.62 - 0.01 * j]), PI + sd * (0.14 - 0.06 * j), 0.66, 0.30, 0.0)
    sway = 0.14 * math.sin(TAU * t + 0.6)
    n3 = np.stack([0.85 + 1.35 * u, 0.12 * np.sin(u * TAU * 0.85 + 0.4) * np.sin(u * PI) + sway * u ** 2, 0 * u + 0.45], 1)
    fx.tube(n3, 0.18 * (1 - u) ** 1.4 + 0.10, "body", seg=14, e=1.4)
    h = n3[-1]
    hs = np.linspace(0, 1, 16)
    fx.tube(h + np.stack([-0.12 + 0.46 * hs, 0 * hs, 0 * hs + 0.05], 1), 0.17 * np.sin(np.clip(hs * 0.9 + 0.08, 0, 1) * PI) ** 0.6, "body", seg=14, e=1.7)
    fx.tube(h + np.stack([0.28 + 0.36 * hs, 0 * hs, 0 * hs + 0.05], 1), 0.07 * (1 - hs) + 0.004, "body", seg=8, e=2.4)
    for a in (-0.5, -0.22, 0.0, 0.22, 0.5):  # The crest streams back from the crown.
        c = np.linspace(0, 1, 18)
        p = h + np.stack([0.05 - 0.95 * c, a * 1.1 * c + 0.08 * np.sin(5 * c - TAU * t + a * 4) * c, 0 * c + 0.2], 1)
        fx.ribbon(p, 0.13 * np.sin(np.clip(c * 0.9 + 0.1, 0, 1) * PI), "snow", e=0.7, cols=5)
        fx.dots(p[-1:] + [0, 0, 0.1], 0.3, "orb", e=0.9)
    fx.dots([h + [0.12, 0, 0.5]], 0.62, "orb", e=2.2)
    a = fx.m
    q = (a[:, 0] + t) % 1
    p = np.stack([1.2 - 5.4 * q - 0.6 * a[:, 3], (a[:, 1] - 0.5) * (6.6 - 3.5 * q) + 0.2 * np.sin(9 * q + 6 * a[:, 4]), 0 * q + 0.7], 1)
    g = np.sin(q * PI)
    v = np.stack([-np.ones(len(q)), 0.6 * np.cos(9 * q + 6 * a[:, 4]) * 0.4, 0 * q], 1)
    fx.sparks(p, v, "spark", length=0.10 + 0.34 * a[:, 2] ** 2, width=0.018 + 0.026 * a[:, 3], e=2.6 * g)
