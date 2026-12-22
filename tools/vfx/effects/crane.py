"""Crane Wings. A red-crowned crane of ink and moonlight flies to +x, seen from above."""
from __future__ import annotations

import numpy as np
from wx import *
from effects.serpent import m_flow, m_flowink

META = dict(id="crane", size=(320, 320), frames=16, fps=18, view="top", span=5.85, palette="moon",
            anchor=(0.55, 0.5), loop=True, bloom=0.42, samples=24)


def m_feather(n: Shader) -> None:
    """One flight feather. white 1 is a snow feather, white 0 is an ink feather with a lit edge."""
    u, v = n.uv()
    s = v * 2 - 1
    c = n.abs(s)
    e, w = n.attr(), n.param("white", 1.0)
    barb = n.noise((u - c * 0.16) * 30, s * 1.2, 2.0, detail=2, rough=0.5)
    wash = n.noise(u * 3, s * 1.5, e * 7, detail=4)
    shaft = n.smooth(0.13, 0.03, c) * n.smooth(1.0, 0.7, u)
    lip = n.smooth(0.70, 0.96, c)
    lee = n.smooth(-1.0, 0.7, s)  # The next feather throws its shadow on one side.
    snow = (0.16 + 1.05 * lee * (0.45 + 0.55 * u)) * (0.55 + 0.9 * barb) * (0.6 + 0.8 * wash)
    ink = 0.02 + 0.16 * barb * lee + 0.05 * u
    fray = n.noise(u * 5, s * 6, 5.0, detail=4, rough=0.7)
    cov = n.smooth(1.05, 0.80, u + (fray - 0.5) * 0.35)
    n.out(body=(ink + (snow - ink) * w + shaft * (0.25 + 0.55 * w) + lip * lee * (0.55 + 0.75 * w)) * n.param("gain", 1.0),
          alpha=n.clamp(cov * 0.97))


def m_plume(n: Shader) -> None:
    """Soft body plumage, long strokes along the bird."""
    u, v = n.uv()
    nx, ny, nz = n.nrm()
    f = n.noise(u * 9, v * 22, 1.0, detail=4, rough=0.6)
    lit = n.clamp(nz * 0.7 + ny * 0.45 + 0.05)
    r = n.rim(0.35) ** 2.5
    n.out(body=((lit ** 1.6) * (0.35 + 0.9 * f) * n.param("lit", 0.95) + 0.03 + r * n.param("rim", 0.9)) * n.attr(), opaque=True)


def flap(p: np.ndarray, t: float, side: int) -> np.ndarray:
    """Bend a flat wing. The tip follows the shoulder late, so the beat has weight."""
    y = np.maximum(p[:, 1], 0)
    g = np.linspace(0, 2.8, 60)
    ph = TAU * t - 1.15 * g / 2.4
    th = 0.16 + 0.88 * np.sin(ph) * ss(0, 0.6, g)
    Y = np.concatenate([[0], np.cumsum(np.cos(th[:-1]) * np.diff(g))])
    Z = np.concatenate([[0], np.cumsum(np.sin(th[:-1]) * np.diff(g))])
    # The wing folds back when it rises and reaches forward when it pushes down.
    sweep = -0.30 * (0.35 + np.cos(TAU * t - 0.5)) * (y / 2.2) ** 2
    q = np.stack([p[:, 0] + sweep, np.interp(y, g, Y), np.interp(y, g, Z) + p[:, 2]], 1)
    q[:, :2] *= (1 + 0.10 * np.clip(q[:, 2:3], -1.5, 1.5))  # A raised wing is nearer to the eye.
    q[:, 1] *= side
    return q


def feathers(fx: Fx, mat: str, root: np.ndarray, ang: Num, length: Num, width: Num, t: float, side: int, z: float, curl: float = 0.25) -> None:
    """A row of feathers in one mesh. The last one in the list lies on top."""
    root = np.asarray(root, float)
    n, nu, nv = len(root), 13, 7
    s = np.linspace(0, 1, nu)
    prof = (ss(-0.05, 0.12, s) * (1 - s ** 5) ** 0.7 * (0.75 + 0.35 * s))
    v = np.linspace(-1, 1, nv)
    ang, length, width = (np.broadcast_to(np.asarray(q, float), (n,)) for q in (ang, length, width))
    vv = []
    for k in range(n):
        a = ang[k] + curl * s ** 1.5  # Tips bend back in the air flow.
        st = length[k] / (nu - 1)
        x = root[k, 0] + np.concatenate([[0], np.cumsum(np.cos(a[:-1]) * st)])
        y = root[k, 1] + np.concatenate([[0], np.cumsum(np.sin(a[:-1]) * st)])
        w = prof * width[k] / 2
        X = x[:, None] + np.sin(a)[:, None] * w[:, None] * v
        Y = y[:, None] - np.cos(a)[:, None] * w[:, None] * v
        vv.append(np.stack([X, Y, np.full_like(X, z + 0.002 * k)], -1).reshape(-1, 3))
    g = np.array(Fx._grid(nu, nv))
    f = (g[None] + (np.arange(n) * nu * nv)[:, None, None]).reshape(-1, 4)
    uv = np.stack([np.repeat(s, nv), np.tile(np.linspace(0, 1, nv), nu)], 1)
    fx.mesh(flap(np.concatenate(vv), t, side), f, mat, np.tile(uv, (n, 1)), np.repeat(np.linspace(0.2, 1, n), nu * nv))


def along(pts: np.ndarray, k: np.ndarray) -> np.ndarray:
    """Points on a bent line at 0..1."""
    p = np.asarray(pts, float)
    j = np.linspace(0, 1, len(p))
    return np.stack([np.interp(k, j, p[:, c]) for c in range(p.shape[1])], 1)


def build(fx: Fx) -> None:
    fx.mat("snow", m_feather, white=1.0, gain=1.15)
    fx.mat("covert", m_feather, white=0.85, gain=0.95)
    fx.mat("ink", m_feather, white=0.0, gain=1.0)
    fx.mat("body", m_plume)
    fx.mat("neck", m_plume, lit=0.22, rim=1.1)
    fx.mat("crown", "orb", soft=1.6, hot=2.5, core=0.5)
    fx.mat("haze", "orb", soft=2.0, hot=0.0)
    fx.mat("wind", m_flow, su=1.2, sv=4, dist=1.2, hot=0.9)
    fx.mat("brush", m_flowink, su=1.3, sv=5, dist=1.0, cover=0.75)
    fx.mat("line", "glow", soft=1.4)
    r = np.random.default_rng(4)
    fx.m = r.uniform(0, 1, (34, 4))
    fx.f = r.uniform(0, 1, (7, 5))


def frame(fx: Fx, t: float, i: int) -> None:
    fx.set("wind", t=t)
    fx.set("brush", t=t)
    fx.set("haze", gain=0.20)
    fx.plane((-0.2, 0, -3), (4.4, 4.6), "haze")
    s = np.linspace(0, 1, 50)

    for sd in (1, -1):
        # Wind and ink stream from the wing tip and the trailing edge, and close behind the tail.
        for k, (y0, x0, ln, wd, inkw, g) in enumerate(((2.25, 0.05, 2.35, 0.16, 0.60, 1.0), (1.75, -0.55, 1.85, 0.34, 0.70, 0.55),
                                                       (1.05, -0.80, 1.7, 0.26, 0.55, 0.45))):
            yy = y0 * (1 - 0.42 * s ** 1.6) + 0.08 * np.sin(4.0 * s - TAU * t + k) * s
            p = flap(np.stack([x0 - ln * s, yy, 0 * s], 1), t, sd)
            p[:, 2] = -1.5 + 0.05 * k
            fx.ribbon(p, inkw * np.sin(s ** 0.6 * PI) ** 0.8, "brush", e=0.95 - 0.40 * s)
            fx.ribbon(p + [0, 0, 0.4], wd * np.sin(s ** 0.6 * PI) ** 0.8, "wind", e=1.1 * g * ss(0, 0.25, s) * (1 - s) ** 0.7)

        arm = [(0.34, 0.08), (0.30, 0.50), (0.62, 1.05), (0.56, 1.48)]
        d = PI / 180
        # Inner feathers are ink, like the black train of a crane.
        k = np.linspace(0, 1, 13)
        feathers(fx, "ink", along([(0.36, 1.12), (0.14, 0.60), (0.12, 0.10)], k), lerp(160, 186, k) * d,
                 1.18 + 0.10 * np.cos(k * 5), 0.20, t, sd, 0.00, curl=0.12)
        # Ten long primaries spread like fingers.
        k = np.linspace(0, 1, 10)
        feathers(fx, "snow", along([(0.56, 1.48), (0.56, 1.32), (0.38, 1.02)], k), lerp(100, 160, k ** 0.85) * d,
                 0.92 + 0.42 * np.sin((0.22 + 0.60 * k) * PI), 0.19, t, sd, 0.05, curl=0.30)
        # Two rows of coverts close the wing.
        k = np.linspace(0, 1, 15)
        feathers(fx, "covert", along(arm[::-1], k) - [0.10, 0], lerp(122, 182, k ** 0.7) * d, 0.66, 0.19, t, sd, 0.10, curl=0.1)
        k = np.linspace(0, 1, 17)
        feathers(fx, "snow", along(arm[::-1], k) - [0.02, 0], lerp(120, 182, k ** 0.7) * d, 0.36, 0.145, t, sd, 0.15, curl=0.1)
        q = along(arm, np.linspace(0, 1, 40))
        q = np.concatenate([q, 0 * q[:, :1] + 0.16], 1)
        q[1:-1, :2] = (q[:-2, :2] + q[1:-1, :2] * 2 + q[2:, :2]) / 4
        fx.tube(flap(q, t, sd), np.linspace(0.075, 0.025, 40), "body", e=1.7, seg=12)

        # Legs trail behind.
        p = np.stack([-0.55 - 1.25 * s, sd * (0.06 + 0.03 * s) + 0.02 * np.sin(TAU * t + 3 * s), 0 * s - 0.1], 1)
        fx.tube(p, 0.030 - 0.010 * s, "neck", e=1.0, seg=8)
        for a in (-0.35, 0.0, 0.35):
            fx.sparks([p[-1] - [0.06, 0, 0]], [[-1, a, 0]], "line", length=0.24, width=0.014, e=0.5)

    # Tail fan, body, neck, head.
    k = np.linspace(-1, 1, 9)
    0.03 * math.sin(TAU * t + PI)
    tail(fx, k)
    x = np.linspace(-0.80, 0.62, 40)
    u = np.linspace(0, 1, 40)
    fx.tube(np.stack([x, 0 * x, 0 * x + 0.35], 1), 0.205 * np.sin(np.clip(u * 0.93 + 0.05, 0, 1) ** 0.85 * PI) ** 0.75, "body", seg=22, flat=0.7, e=1.3)
    # Shoulder feathers cover the seam between the body and the wings.
    for sd in (1, -1):
        for row in (1, 0):
            for j in range(7):
                g = math.sin((j + 1.2) / 8 * PI) ** 0.6  # The body is widest at the shoulders and slim at both ends.
                loose(fx, np.array([0.60 - 0.15 * j - 0.07 * row, sd * g * (0.03 + 0.10 * row), 0.60 - 0.01 * j - 0.1 * row]),
                      PI + sd * (0.10 + 0.05 * row - 0.055 * j), 0.40 + 0.02 * j, 0.13 + 0.09 * g, 0.0)
    sway = 0.10 * math.sin(TAU * t + 0.6)
    nx = 0.50 + 1.22 * u
    ny = 0.10 * np.sin(u * TAU * 0.85 + 0.4) * np.sin(u * PI) + sway * u ** 2
    n3 = np.stack([nx, ny, 0 * u + 0.40], 1)
    fx.tube(n3, 0.115 * (1 - u) ** 1.5 + 0.055, "neck", seg=14, e=1.0 + 3.0 * ss(0.16, 0.0, u))
    h = n3[-1]
    hs = np.linspace(0, 1, 16)
    fx.tube(h + np.stack([-0.10 + 0.32 * hs, 0 * hs, 0 * hs + 0.05], 1), 0.098 * np.sin(np.clip(hs * 0.9 + 0.08, 0, 1) * PI) ** 0.6, "body", seg=14, e=1.25)
    fx.tube(h + np.stack([0.18 + 0.36 * hs, 0 * hs, 0 * hs + 0.05], 1), 0.036 * (1 - hs) + 0.004, "body", seg=8, e=1.3)
    fx.dots([h + [0.05, 0, 0.5]], 0.26, "crown", e=1.0)

    # Loose feathers and motes fall behind.
    q = (fx.f[:, 0] + t) % 1
    a = PI + 0.9 * np.sin(TAU * (t + fx.f[:, 1]))
    pos = np.stack([-0.5 - 1.9 * q, (fx.f[:, 2] - 0.5) * 3.4 * (1 - 0.3 * q), 0 * q - 0.6], 1)
    g = np.sin(q * PI) ** 0.7
    for j in range(len(q)):
        loose(fx, pos[j], a[j], (0.30 + 0.22 * fx.f[j, 3]) * g[j], None, 0.35)
    q = (fx.m[:, 0] + t) % 1
    p = np.stack([0.5 - 2.9 * q - 0.3 * fx.m[:, 3], (fx.m[:, 1] - 0.5) * 4.0 * (1 - 0.35 * q), 0 * q + 0.6], 1)
    g = np.sin(q * PI)
    fx.sparks(p, np.tile([1.0, 0, 0], (len(q), 1)), "line", length=0.12 + 0.4 * fx.m[:, 2] ** 2, width=0.016 + 0.012 * fx.m[:, 3], e=1.5 * g)


def tail(fx: Fx, k: np.ndarray) -> None:
    """Short tail feathers. They do not bend with the wings."""
    for j in np.argsort(-np.abs(k)):
        loose(fx, np.array([-0.52, 0.07 * k[j], 0.20 + 0.01 * (1 - abs(k[j]))]), PI - 0.42 * k[j], 0.72 - 0.12 * abs(k[j]), 0.16, 0.0)


def loose(fx: Fx, at: np.ndarray, ang: float, ln: float, wd: float | None = None, curl: float = 0.25) -> None:
    if ln < 0.02:
        return
    s = np.linspace(0, 1, 14)
    a = ang + curl * s
    p = np.stack([np.cos(a) * s * ln, np.sin(a) * s * ln, 0 * s], 1) + at
    fx.ribbon(p, (wd or ln * 0.38) * ss(-0.05, 0.12, s) * (1 - s ** 5) ** 0.7 * (0.75 + 0.35 * s), "snow", e=0.35 + 0.4 * s, cols=7)
