"""Lotus Bloom. Three layers of petals open, hold one beat, then burst in a ring."""
from __future__ import annotations

import numpy as np
from wx import *

META = dict(id="lotus", size=(384, 384), frames=32, fps=32, view="tilt", span=7.2, palette="lotus",
            anchor=(0.5, 0.42), blur=3, bloom=0.42)

BOOM = 0.50  # The lotus bursts here, at frame 16.
# count, length, half width, start, closed angles, open angles, turn. Angles go from the root to the tip.
LAYERS = ((10, 2.55, 0.56, 0.05, (62, 112), (-2, 42), 0.0),
          (9, 2.15, 0.52, 0.10, (66, 114), (22, 66), 0.35),
          (7, 1.60, 0.44, 0.15, (70, 116), (44, 92), 0.1))


def m_petal(n: Shader) -> None:
    """Lotus petal. Gold light at the root, rose in the blade, a bright lip and a pointed tip."""
    u, v = n.uv()
    s = v * 2 - 1
    c = n.abs(s)
    er, e, seed = n.param("erode", 0.0), n.attr(), n.param("seed", 0.0)
    vein = n.smooth(0.40, 0.72, n.noise(u * 1.1, s * 9, seed, detail=3, rough=0.6))
    wash = n.noise(u * 2.6, s * 1.8, seed + 4, detail=5, rough=0.62)
    root = n.smooth(0.50, 0.0, u)
    mid = n.smooth(0.10, 0.0, c) * 0.10
    blush = n.smooth(0.35, 1.0, u)
    tone = n.param("tone", 0.12) + root * 0.75 + blush * 0.42 + n.smooth(-1.0, 1.0, s) * 0.14
    tone = tone * (0.40 + 0.75 * vein) * (0.55 + 0.85 * wash) + mid
    lip = n.smooth(0.86, 0.985, c) * n.smooth(0.05, 0.4, u) * (0.5 + 0.8 * wash)
    burn = n.noise(u * 2.2, s * 3, seed + 9, detail=5, rough=0.7) * 0.6 + u * 0.4
    k = n.smooth(er * 1.15 - 0.10, er * 1.15, burn)
    fire = k * n.smooth(er * 1.15 + 0.08, er * 1.15, burn) * n.smooth(0.0, 0.15, er)
    n.out(body=(tone + lip * 1.15 + fire * 0.9 + n.param("hot", 0.0) * (root * 1.6 + vein * 0.30 + lip)) * e,
          alpha=n.clamp(k * 0.96 * n.smooth(0.0, 0.3, e)))


def petal(length: float, half: float, th0: float, th1: float, a: float, r0: float = 0.12, nu: int = 18, nv: int = 7) -> tuple:
    """One cupped petal on the bearing a. Returns the points and the uv."""
    s = np.linspace(0, 1, nu)
    th = np.radians(th0 + (th1 - th0) * s ** 1.2)
    st = length / (nu - 1)
    r = r0 + np.concatenate([[0], np.cumsum(np.cos(th[:-1]) * st)])
    z = 0.06 + np.concatenate([[0], np.cumsum(np.sin(th[:-1]) * st)])
    w = half * np.sin(np.clip(0.06 + 0.94 * s, 0, 1) ** 0.80 * PI) ** 0.72 * (1 - 0.12 * s)
    v = np.linspace(-1, 1, nv)
    cup = 0.34 * w[:, None] * v[None] ** 2
    R = r[:, None] - np.sin(th)[:, None] * cup
    Z = z[:, None] + np.cos(th)[:, None] * cup
    Y = w[:, None] * v[None] * 0.97
    c, q = math.cos(a), math.sin(a)
    p = np.stack([R * c - Y * q, R * q + Y * c, Z], -1).reshape(-1, 3)
    return p, np.stack([np.repeat(s, nv), np.tile((v + 1) / 2, nu)], 1)


def build(fx: Fx) -> None:
    for j in range(3):
        for k in range(LAYERS[j][0]):
            fx.mat(f"p{j}_{k}", m_petal, seed=j * 11 + k * 2.7, tone=0.10 + 0.13 * j)
    fx.mat("loose", m_petal, seed=70, tone=0.35)
    fx.mat("swirl", "edge", su=1.4, sv=8, hot=1.4)
    fx.mat("pod", "solid", lit=0.8, dark=0.25, rim=1.2)
    fx.mat("line", "glow", soft=1.3)
    fx.mat("dot", "orb", soft=2.2, hot=2.0, core=0.45)
    fx.mat("ink", "ink", su=1.4, sv=6, cover=0.85)
    fx.mat("ring", "shock", rough=0.08, hot=1.5)
    fx.mat("ring2", "shock", rough=0.18, hot=0.7, seed=5)
    fx.mat("ripple", "shock", rough=0.03, hot=0.8, seed=2)
    fx.mat("flash", "orb", soft=3.0, hot=0.6)
    fx.mat("mist", "mist", grain=2.0, cover=0.65, lift=0.10)
    fx.mat("beam", "glow", soft=1.8)
    r = np.random.default_rng(17)
    n = fx.n = 54
    fx.a, fx.far = np.arange(n) * 2.39996, r.uniform(1.4, 3.1, n)
    fx.up_, fx.sz = r.uniform(0.3, 2.6, n), r.uniform(0.45, 0.95, n)
    fx.ph, fx.tw = r.uniform(0, TAU, n), r.uniform(-5, 5, n)
    m = fx.m = 110
    fx.d = r.uniform(0, 1, (m, 4))
    fx.tum = r.normal(0, 1, (3, 12, 3))


def frame(fx: Fx, t: float, i: int) -> None:
    boom = remap(t, BOOM, 1.0)
    go = ease_out(boom, 3.3)
    hold = ss(0.30, BOOM, t) * (1 - ss(0, 0.05, boom))  # Qi gathers before the burst.

    # Dark water: an ink wash with brush strokes, and ripples that spread while the flower opens.
    s = np.linspace(0, 1, 40)
    g = ease_out(t / 0.22, 2.2)
    fx.set("ink", erode=0.08 + 0.95 * remap(t, 0.42, 0.95), flow=0.3 * t)
    for k in range(9):
        a = k * TAU / 9 + 0.2 + 0.55 * s + 0.25 * t
        rr = (0.2 + 2.95 * s) * g * (1 + 0.06 * go)
        fx.ribbon(np.stack([rr * np.cos(a), rr * np.sin(a), 0 * s + 0.01], 1), 1.05 * np.sin(s ** 0.6 * PI) ** 0.8, "ink",
                  normal=(0, 0, 1), e=0.95 - 0.35 * s)
    for k in range(3):
        q = remap(t, 0.02 + 0.11 * k, 0.40 + 0.11 * k)
        if 0 < q < 1 and boom < 0.1:
            fx.set("ripple", radius=0.18 + 0.72 * ease_out(q, 1.7), width=0.07, gain=0.55 * (1 - q) ** 1.2 * ss(0, 0.1, q))
            fx.plane((0, 0, 0.02 + 0.001 * k), 6.4, "ripple")

    # Petals. Each layer opens a little later than the one outside it.
    pop = 1 - ss(0, 0.10, t)
    for j, (cnt, ln, half, t0, shut, wide, turn) in enumerate(LAYERS):
        o = remap(t, t0, t0 + 0.23)
        o = ease_io(o) * 0.35 + 0.65 * ease_out(o, 2.4)
        o += 0.05 * math.sin(remap(t, t0 + 0.12, t0 + 0.36) * TAU) * (1 - o * 0.5)  # The petal swings past and settles.
        o -= 0.10 * hold
        gr = 0.25 + 0.75 * ease_out(remap(t, 0.0, t0 + 0.16), 2.2)
        er = remap(boom, 0.10 + 0.08 * j, 0.88)
        if er >= 1:
            continue
        for k in range(cnt):
            a = k * TAU / cnt + turn - 0.5 * (1 - o) + 0.10 * go
            p, uv = petal(ln * gr, half * gr * (0.55 + 0.45 * o), lerp(shut[0], wide[0], o), lerp(shut[1], wide[1], o), a)
            if boom > 0:
                c = p.mean(0)
                d = np.array([math.cos(a), math.sin(a), 0])
                tm = fx.tum[j, k]
                p = rot_axis(p - c, tm, (1.1 + 0.3 * abs(tm[0])) * go) * (1 - 0.35 * go)
                far = (0.95, 1.45, 1.75)[j] + 0.35 * tm[1] * 0.5
                c = c + d * far * go + np.array([0, 0, (0.4 + 0.75 * j) * go - 0.7 * boom ** 2])
                p = p + c
            fx.set(f"p{j}_{k}", erode=er, hot=0.9 * hold + 1.6 * pop + (1.3 * (1 - ss(0, 0.30, boom)) + 0.25) * (boom > 0))
            fx.mesh(p, Fx._grid(18, 7), f"p{j}_{k}", uv, 1 - ss(0.75, 1, er))

    # The heart: a seed pod with a crown of stamens.
    st = ease_out(remap(t, 0.16, 0.34), 2)
    if st > 0 and boom < 0.12:
        f = 1 - ss(0, 0.12, boom)
        fx.lathe([(0.02, 0.10), (0.16, 0.12), (0.30, 0.55), (0.33, 0.62), (0.28, 0.66), (0.0, 0.67)], "pod", e=0.9 * f + 0.8 * hold, seg=32)
        b = np.concatenate([[0], np.arange(6) * TAU / 6])
        rr = np.concatenate([[0], np.full(6, 0.19)])
        fx.dots(np.stack([rr * np.cos(b), rr * np.sin(b), 0 * b + 0.72], 1), 0.13, "dot", e=1.0 * f * st)
        b = np.arange(34) * TAU / 34
        r1 = 0.62 + 0.10 * (np.arange(34) % 3)
        d = np.stack([np.cos(b), np.sin(b), 0 * b], 1)
        q = np.linspace(0, 1, 8)[:, None]
        for k in range(34):
            fx.ribbon(d[k] * (0.28 + (r1[k] - 0.28) * q * st) + np.array([0, 0, 1]) * (0.25 + 0.55 * q ** 0.7 * st), 0.035, "line",
                      e=(0.3 + 0.7 * q[:, 0]) * f)
        fx.dots(d * (0.28 + (r1 - 0.28) * st)[:, None] + [0, 0, 0.25 + 0.55 * st], 0.13, "dot", e=1.1 * f * st)

    # Motes are drawn to the heart, then thrown out.
    if 0.24 < t < BOOM:
        q = clamp((t - 0.24 - 0.10 * fx.d[:, 0]) / 0.16)
        lv = (q > 0) & (q < 1)
        if lv.any():
            a = fx.d[lv, 1] * TAU - 1.2 * q[lv]
            rr = (1.6 + 1.6 * fx.d[lv, 2]) * (1 - ease_in(q[lv], 1.8))
            p = np.stack([rr * np.cos(a), rr * np.sin(a), 0.6 + 1.6 * fx.d[lv, 3] * (1 - q[lv])], 1)
            fx.sparks(p, np.array([0, 0, 0.7]) - p, "line", length=0.15 + 0.5 * q[lv], width=0.022, e=2.0 * np.sin(q[lv] * PI))
    if boom > 0:
        q = clamp(boom / (0.45 + 0.5 * fx.d[:, 0]))
        lv = q < 1
        a = fx.d[lv, 1] * TAU
        el = fx.d[lv, 2] ** 1.5 * 1.1
        d = np.stack([np.cos(a) * np.cos(el), np.sin(a) * np.cos(el), np.sin(el)], 1)
        p = d * ((1.0 + 2.2 * fx.d[lv, 3]) * ease_out(q[lv], 2.8))[:, None] + [0, 0, 0.3]
        p[:, 2] = np.maximum(p[:, 2] - 1.2 * q[lv] ** 2, 0.03)
        fx.sparks(p, d, "line", length=0.12 + 0.9 * (1 - q[lv]) ** 2 * fx.d[lv, 3], width=0.028 * (1 - q[lv]) + 0.008, e=2.6 * (1 - q[lv]))

        # Two rings: a sharp one on the water and a slow rough one behind it.
        if boom < 0.72:
            q = boom / 0.72
            fx.set("ring", radius=0.20 + 0.74 * ease_out(q, 2.6), width=0.34 * (1 - q) + 0.04, gain=1.5 * (1 - q) ** 1.3)
            fx.plane((0, 0, 0.05), 6.8, "ring")
        q = boom
        fx.set("ring2", radius=0.12 + 0.68 * ease_out(q, 2.0), width=0.45 * (1 - q) + 0.05, gain=0.75 * (1 - q) ** 2.4, flow=0.6 * q)
        fx.plane((0, 0, 0.04), 6.6, "ring2")

        # Brush strokes of light whirl outwards on the water.
        if boom < 0.8:
            q = boom / 0.8
            u = np.linspace(0, 1, 50)
            fx.set("swirl", erode=0.05 + 0.85 * q, flow=1.5 * boom, gain=1.7 * (1 - q))
            for k in range(8):
                a1 = k * TAU / 8 + 0.9 * ease_out(q, 2) + 0.3
                fx.arc((0.8 + 0.75 * u) * (0.55 + 1.45 * ease_out(q, 2.4)), a1 - 1.0, a1, 0.75 * np.sin(u ** 0.8 * PI) * (1 - 0.4 * q),
                       "swirl", n=50, z=0.06, e=u ** 1.4)

        # Loose petals float out on a spiral.
        life = clamp(boom / (0.80 + 0.18 * np.sin(fx.ph)))
        for k in range(fx.n):
            u = float(life[k])
            if u >= 1:
                continue
            e1 = float(ease_out(u, 2.6))
            sz = fx.sz[k] * (1 - u ** 3) * float(ss(0, 0.08, u))
            p, uv = petal(sz, sz * 0.25, 10, 70, 0.0, 0.0, 9, 5)
            p = rot_axis(p - p.mean(0), (math.sin(fx.ph[k]), math.cos(fx.ph[k]), 0.5), fx.ph[k] * 2 + fx.tw[k] * u)
            a = fx.a[k] + 0.8 * e1
            rr = 0.4 + (fx.far[k] - 0.4) * e1
            fx.set("loose", hot=0.0, erode=0.0)
            z = 0.4 + fx.up_[k] * math.sin(min(u * 1.25, 1) * PI * 0.62) - 0.9 * u * u
            fx.mesh(p + [rr * math.cos(a), rr * math.sin(a) * 0.95, max(z, 0.05)], Fx._grid(9, 5), "loose", uv, (1.5 - 0.3 * u) * (1 - ss(0.8, 1, u)))

    # Light: birth, the gathered heart, and the burst.
    for f, z, wh in ((pulse(t, -0.05, 0.03, 0.18) * 0.9, 0.5, (2.6, 2.6)), (hold * 0.55, 0.7, (3.2, 2.6)),
                     (pulse(t, BOOM - 0.015, BOOM + 0.02, BOOM + 0.16) * 1.7, 0.6, (6.0, 5.0))):
        if f > 0.01:
            fx.set("flash", gain=f)
            fx.plane((0, -1.8, z + 2.6), wh, "flash", face=True)
    f = hold * 0.7 + 1.5 * pulse(t, BOOM - 0.02, BOOM + 0.02, BOOM + 0.20)
    if f > 0.01:
        q = np.linspace(0, 1, 30)
        for k in range(11):  # Rays fan up from the heart.
            a = PI / 2 + (k - 5) * 0.27 + 0.05 * math.sin(9 * k)
            L = (2.4 + 0.7 * math.sin(k * 2.7)) * (0.7 + 0.5 * go)
            fx.ribbon(np.array([0, 1.0, 0.6]) + np.outer(q * L, np.cos(a) * np.array([1.0, 0, 0]) + np.sin(a) * fx.up),
                      0.05 + 0.28 * q, "beam", e=0.40 * f * (1 - q) ** 1.3 * ss(0, 0.2, q))
