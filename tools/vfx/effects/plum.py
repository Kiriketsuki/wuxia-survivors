"""Plum Blossom Burst. A huge five petal blossom opens, then its petals whirl away."""
from __future__ import annotations

import numpy as np
from wx import *

META = dict(id="plum", size=(384, 384), frames=26, fps=32, view="top", span=7.4, palette="plum",
            anchor=(0.5, 0.5), blur=4, bloom=0.42)

C, R = 0.54, 0.46  # The petal is a disc at C with radius R, joined to a narrow base at 0.


def m_petal(n: Shader) -> None:
    """Ink wash petal. Dark at the base, clear colour in the middle, a thin bright lip."""
    x, y = n.uv()
    y = y - 0.5
    e, er, seed = n.attr(), n.param("erode", 0.0), n.param("seed", 0.0)
    d = n.length(x - C, y) / R
    wav = n.noise(x * 7, y * 7, seed, detail=3)
    d = d + (wav - 0.5) * 0.10
    shape = n.smooth(1.0, 0.95, d)
    a = n.atan2(y, x + 0.12)
    vein = n.smooth(0.42, 0.70, n.noise(a * 9, x * 0.9, seed + 4, detail=3, rough=0.6))
    fork = n.smooth(0.50, 0.66, n.noise(a * 24, x * 1.6, seed + 8, detail=2))
    wash = n.noise(x * 3.2, y * 3.2, seed + 2, detail=5, rough=0.65)
    tone = 0.05 + n.smooth(0.12, 0.95, x) * 0.42
    tone = tone * (1.0 + y * 1.5) * (0.45 + wash * 1.0) * (0.72 + vein * 0.5) - fork * 0.05
    lip = n.smooth(0.88, 0.97, d) * n.smooth(0.25, 0.6, x) * n.smooth(0.30, 0.62, wav + y * 0.3)
    tone = tone * n.param("tone", 1.0)
    burn = n.noise(x * 2.2, y * 9, seed + 6, detail=5, rough=0.7) * 0.6 + x * 0.45  # The base goes first.
    k = n.smooth(er * 1.15 - 0.10, er * 1.15, burn)
    fire = k * n.smooth(er * 1.15 + 0.07, er * 1.15, burn) * n.smooth(0.0, 0.2, er)  # The torn edge glows.
    lum = n.max(tone, 0.0) + lip * n.param("lip", 1.5) + fire * 0.7
    cov = shape * k * n.smooth(0.0, 0.35, e)
    n.out(body=lum * e * n.param("gain", 1.0), alpha=n.clamp(cov * n.param("cover", 0.96)))


def petals(fx: Fx, mat: str, pos: np.ndarray, size: Num, ang: Num, e: Num = 1.0, tumble: Num = 0.0, bend: Num = 0.0, slim: float = 1.0,
           nu: int = 13, nv: int = 7) -> None:
    """Many round petals in one mesh. pos is the base of each petal and ang is where its tip points.

    slim narrows the petal and bend curls it sideways, so loose petals do not read as balls.
    """
    pos = np.asarray(pos, float).reshape(-1, 3)
    n = len(pos)
    size, ang, e, tumble, bend = (np.broadcast_to(np.asarray(q, float), (n,)) for q in (size, ang, e, tumble, bend))
    u = C - R * np.cos(np.linspace(0, PI, nu))
    h = np.sqrt(np.maximum(R * R - (u - C) ** 2, 0)) * (0.45 + 0.55 * ss(0.05, 0.42, u)) + 0.012
    v = np.linspace(-1, 1, nv)
    x = np.repeat(u, nv)
    y = (h[:, None] * v[None]).ravel()
    lx = size[:, None] * x[None]
    ly = size[:, None] * (slim * y[None] * np.cos(tumble)[:, None] + bend[:, None] * (x[None] - 0.5) ** 2)
    lz = size[:, None] * y[None] * np.sin(tumble)[:, None]
    c, s = np.cos(ang)[:, None], np.sin(ang)[:, None]
    vv = np.stack([pos[:, :1] + lx * c - ly * s, pos[:, 1:2] + lx * s + ly * c, pos[:, 2:] + lz], -1).reshape(-1, 3)
    g = np.array(Fx._grid(nu, nv))
    f = (g[None] + (np.arange(n) * nu * nv)[:, None, None]).reshape(-1, 4)
    fx.mesh(vv, f, mat, np.tile(np.stack([x, y + 0.5], 1), (n, 1)), np.repeat(e, nu * nv))


def build(fx: Fx) -> None:
    for i in range(5):
        fx.mat(f"petal{i}", m_petal, seed=i * 3.7)
    fx.mat("small", m_petal, seed=40, lip=0.8, tone=1.7)
    fx.mat("wake", "streak", su=1.2, sv=6, hot=0.5, solid=0.6)
    fx.mat("ink", "ink", su=1.8, sv=6, cover=0.85)
    fx.mat("swirl", "edge", su=1.6, sv=9, hot=1.6)
    fx.mat("line", "glow", soft=1.5)
    fx.mat("dot", "orb", soft=2.5, hot=2.0, core=0.4)
    fx.mat("core", "orb", soft=3.2, hot=0.5)
    fx.mat("ring", "shock", rough=0.10, hot=0.9)
    r = np.random.default_rng(8)
    n = fx.n = 58
    fx.a0 = np.arange(n) * 2.39996 + r.normal(0, 0.2, n)
    fx.far = r.uniform(0.9, 2.95, n)
    fx.bend = r.uniform(-0.9, 0.9, n)
    fx.sz = r.uniform(0.28, 0.75, n)
    fx.spin = r.uniform(-7, 7, n)
    fx.tum = r.uniform(0, TAU, n)
    fx.ts = r.uniform(4, 12, n)
    fx.t0 = r.uniform(0.02, 0.20, n)
    m = fx.m = 25
    fx.sa = np.arange(m) * TAU / m + r.normal(0, 0.06, m)
    fx.sl = r.uniform(0.55, 1.0, m)
    fx.dust = r.uniform(0, 1, (90, 3))


def frame(fx: Fx, t: float, i: int) -> None:
    op = ease_out(t / 0.15, 2.6) + 0.10 * pulse(t, 0.02, 0.12, 0.28)
    go = remap(t, 0.25, 1.0)
    fly = ease_out(go, 2.0)
    turn = -0.9 + 1.25 * ease_out(t / 0.5, 2.0) + 0.9 * fly

    # Ink brush strokes swirl under the gaps and show the spin.
    fx.set("ink", erode=0.10 + 0.95 * remap(t, 0.10, 0.80), flow=0.5 * t)
    s = np.linspace(0, 1, 60)
    grow = ease_out(t / 0.24, 2.4)
    for k in range(5):
        a = turn * 1.15 + k * TAU / 5 + 0.95 - 1.9 * s * grow
        rr = (3.35 - 2.5 * s) * grow
        p = np.stack([rr * np.cos(a), rr * np.sin(a), 0 * s - 1.0], 1)
        fx.ribbon(p, 1.35 * np.sin(s ** 0.6 * PI) ** 0.8 * grow, "ink", e=0.7 + 0.4 * s)

    # Light strokes race round the outside.
    sw = pulse(t, 0.0, 0.16, 0.72)
    if sw > 0:
        fx.set("swirl", erode=0.1 + 0.8 * remap(t, 0.12, 0.7), flow=2 * t, gain=1.9 * sw)
        for k in range(5):
            a1 = turn * 1.35 + k * TAU / 5 + 0.2
            q = np.linspace(0, 1, 50)
            fx.arc((2.0 + 0.62 * q) * op * (1 + 0.25 * fly), a1 - 1.35, a1, 0.75 * np.sin(q ** 0.8 * PI), "swirl", n=50,
                   z=-0.6, e=q ** 1.6)

    # A soft ring passes once.
    rg = remap(t, 0.04, 0.60)
    if 0 < rg < 1:
        fx.set("ring", radius=0.30 + 0.64 * ease_out(rg, 2.2), width=0.22 * (1 - rg) + 0.03, gain=0.30 * (1 - rg) ** 1.4)
        fx.plane((0, 0, -0.8), 7.0, "ring")

    # Small petals ride the spiral.
    ag = clamp((t - fx.t0) / (0.98 - fx.t0))
    live = (ag > 0) & (ag < 1)
    if live.any():
        q = ag[live]
        rad = 0.5 + (fx.far[live] - 0.5) * ease_out(q, 2.4)
        a = fx.a0[live] + 1.7 * ease_out(q, 1.8)
        p = np.stack([rad * np.cos(a), rad * np.sin(a), 0 * a - 0.4 + 0.01 * np.arange(live.sum())], 1)
        petals(fx, "small", p, fx.sz[live] * ss(0, 0.12, q) * (1 - q ** 2.5), a + 1.2 + fx.spin[live] * q * 0.7,
               e=1.35 * (1 - ss(0.6, 1, q)), tumble=0.95 * np.sin(fx.tum[live] + fx.ts[live] * q), bend=fx.bend[live], slim=0.62, nu=9, nv=5)

    # The five great petals. They overlap like a fan, then let go one by one.
    for k in range(5):
        g = remap(go, 0.05 * k, 1.0)
        out = ease_out(g, 1.8)
        a = turn + k * TAU / 5 + 0.75 * out
        d = 0.10 + 1.75 * out
        L = 2.35 * op * (1 - 0.30 * out)
        roll = 1.35 * out * math.sin(2.6 * g + 0.5 * k)
        er = 1.0 * remap(g, 0.05, 0.95)
        if 0.02 < g < 1:  # A silk wake follows the free petal.
            q = np.linspace(0, 1, 40)
            b = a - 1.5 * (1 - q) * ss(0, 0.4, g)
            rr = (d + 0.5 * L) * (0.72 + 0.28 * q)
            fx.set("wake", erode=0.15 + 0.7 * g, gain=0.9 * (1 - g), flow=1.5 * t + k)
            fx.ribbon(np.stack([rr * np.cos(b), rr * np.sin(b), 0 * q - 0.2], 1), 0.95 * np.sin(q ** 0.7 * PI) ** 0.7, "wake", e=q)
        fx.set(f"petal{k}", erode=er, gain=1.0 + 0.8 * pulse(t, -0.05, 0.03, 0.22), tone=1.0 + 0.7 * out)
        petals(fx, f"petal{k}", [(d * math.cos(a), d * math.sin(a), 0.1 + 0.05 * k)], L, a + 1.25 * out,
               e=1 - ss(0.8, 1, g), tumble=roll, bend=0.35 * out)

    # Stamens stand in the heart, then shoot out as sparks.
    st = ease_out(remap(t, 0.05, 0.22), 2.2)
    if st > 0:
        sh = ease_out(remap(t, 0.24, 0.80), 2.0)
        fade = 1 - ss(0.35, 1.0, remap(t, 0.24, 0.82))
        a = fx.sa + turn
        r1 = (0.95 * fx.sl) * st + 2.3 * sh * fx.sl
        r0 = 0.12 + (r1 - 0.32) * ss(0, 0.5, sh)
        dr = np.stack([np.cos(a), np.sin(a), 0 * a], 1)
        z = np.array([0, 0, 0.6])
        if fade > 0:
            for j in range(fx.m):
                q = np.linspace(0, 1, 8)[:, None]
                bend = np.array([-dr[j, 1], dr[j, 0], 0]) * 0.10 * (j % 3 - 1)
                fx.ribbon(dr[j] * (r0[j] + (r1[j] - r0[j]) * q) + bend * q ** 2 + z, 0.055, "line",
                          e=(0.4 + 1.2 * q[:, 0]) * fade)
            fx.dots(dr * r1[:, None] + z + np.array([-dr[:, 1], dr[:, 0], 0 * a]).T * 0.10 * (np.arange(fx.m) % 3 - 1)[:, None],
                    0.26 * (1 - 0.5 * sh), "dot", e=1.5 * fade)

    # Fine pollen drifts last.
    q = clamp((t - 0.06 - 0.2 * fx.dust[:, 2]) / 0.68)
    lv = (q > 0) & (q < 1)
    if lv.any():
        rad = 0.4 + (1.0 + 2.2 * fx.dust[lv, 0]) * ease_out(q[lv], 2.6)
        a = fx.dust[lv, 1] * TAU + 1.6 * ease_out(q[lv], 2)
        p = np.stack([rad * np.cos(a), rad * np.sin(a), 0 * a + 0.7], 1)
        d = np.stack([np.cos(a + 0.9), np.sin(a + 0.9), 0 * a], 1)
        fx.sparks(p, d, "line", length=0.08 + 0.42 * (1 - q[lv]) ** 2, width=0.020, e=2.2 * (1 - q[lv]))

    f = pulse(t, -0.06, 0.02, 0.30)
    if f > 0:
        fx.set("core", gain=1.5 * f)
        fx.plane((0, 0, 0.9), 4.2 * op + 0.8, "core")
