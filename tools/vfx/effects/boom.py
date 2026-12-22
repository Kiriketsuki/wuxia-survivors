"""Boom. A round qi explosion that turns into curls of smoke, like clouds in an ink scroll."""
import numpy as np
from wx import *

META = dict(id="boom", size=(320, 320), frames=22, fps=30, view="top", span=6.6, palette="fire",
            anchor=(0.5, 0.5), blur=2, bloom=0.5)


def m_puff(n: Shader) -> None:
    """One curl of smoke. The spiral gives the roll, the crack between its turns still burns."""
    u, v = n.uv()
    x, y = u * 2 - 1, v * 2 - 1
    sd = n.param("seed")
    wx_ = (n.noise(x * 1.6, y * 1.6, sd, detail=3) - 0.5) * 0.55
    wy_ = (n.noise(x * 1.6, y * 1.6, sd + 7, detail=3) - 0.5) * 0.55
    x, y = x + wx_, y + wy_
    r, a = n.length(x, y), n.atan2(y, x)
    turn = n.fract(a / TAU + n.sqrt(r) * n.param("curl", 2.3) - n.param("roll"))
    fib = n.noise(x * 5, y * 5, sd + 3, detail=5, rough=0.65)
    er = n.param("erode")
    soft = 0.22 + er * 0.25  # Old smoke thins out softly and does not break into crumbs.
    shape = n.smooth(0.80, 0.62, r + (fib - 0.5) * 0.35)
    keep = n.smooth(er * 1.35 - soft, er * 1.35 + 0.06, n.smooth(0.3, 0.7, fib) * 0.45 + (1 - r) * 0.55) * n.smooth(1.0, 0.45, er)
    k = shape * keep
    lip = n.smooth(0.55, 0.96, turn) * n.smooth(1.0, 0.95, turn)
    side = n.clamp(0.5 + 0.7 * (x * n.param("lx") + y * n.param("ly")))  # The side near the blast is lit.
    heat = n.param("heat")
    body = (lip * (0.25 + 0.9 * side) + fib * side * 0.35) * heat
    n.out(alpha=n.clamp(k * n.param("cover", 0.95)), body=k * body, glow=k * (lip ** 2.0) * side * heat * 0.8)


def m_fire(n: Shader) -> None:
    """The ball of fire. Tongues with a hard torn edge, white only near the middle."""
    u, v = n.uv()
    x, y = u * 2 - 1, v * 2 - 1
    r, a = n.length(x, y), n.atan2(y, x)
    ca, sa = n.cos(a), n.sin(a)
    f = n.param("flow")
    s1 = n.noise(ca * 2.4, sa * 2.4, r * 1.5 - f, detail=4, rough=0.6, distort=0.8)
    s2 = n.noise(ca * 7.0, sa * 7.0, r * 2.5 - f * 1.7, detail=4, rough=0.6)
    s = n.smooth(0.3, 0.7, s1 * 0.65 + s2 * 0.35)
    lim = n.param("size") * (0.55 + 0.75 * s)
    q = r / n.max(lim, 0.001)
    inner = n.param("hole")
    shell = n.smooth(1.0, 0.82, q) * n.smooth(inner - 0.3, inner + 0.25, q + (s2 - 0.5) * 0.5)
    heat = n.smooth(0.62, 0.0, q + (s2 - 0.5) * 0.5)
    vein = n.smooth(0.40, 0.72, s2)
    n.out(glow=shell * (0.10 + 0.75 * vein * n.smooth(0.0, 0.7, q) + n.smooth(0.72, 0.95, q) * 0.35 + heat * n.param("hot", 2.0)) * n.param("gain", 1.0), alpha=shell * 0.25)


def build(fx: Fx) -> None:
    r = np.random.default_rng(12)
    fx.n1 = 11
    fx.pa = np.arange(fx.n1) * TAU / fx.n1 + r.normal(0, 0.12, fx.n1)
    fx.ps = r.uniform(0.85, 1.25, fx.n1)
    fx.pd = r.uniform(0.85, 1.12, fx.n1)
    for j in range(fx.n1 + 5):
        fx.mat(f"p{j}", m_puff, seed=2.3 * j, curl=2.0 + 0.7 * (j % 3) / 2)
    fx.mat("fire", m_fire)
    fx.mat("shock", "shock", rough=0.10, hot=1.5)
    fx.mat("spark", "glow", soft=1.2)
    fx.mat("flash", "orb", soft=4, hot=0.8)
    n = 120
    fx.e = dict(a=r.uniform(0, TAU, n), sp=0.6 + 2.1 * r.uniform(0, 1, n) ** 0.7, ln=0.08 + 0.5 * r.uniform(0, 1, n) ** 3,
                w=0.012 + 0.03 * r.uniform(0, 1, n) ** 2, life=r.uniform(0.35, 0.95, n), sw=r.normal(0, 0.5, n))


def frame(fx: Fx, t: float, i: int) -> None:
    t = lerp(0.03, 1.0, t)
    grow = ease_out(remap(t, 0.0, 0.55), 3.0)
    cool = ss(0.12, 0.72, t)

    # Smoke curls: an outer wreath and an inner cluster that comes a little later.
    g = ss(0.04, 0.16, t)
    for j in range(fx.n1 + 5):
        outer = j < fx.n1
        if outer:
            a, d, sz = fx.pa[j] + 0.25 * grow, (0.35 + 1.55 * grow) * fx.pd[j], (0.55 + 1.0 * grow) * fx.ps[j]
        else:
            a, d, sz = j * TAU / 5 + 0.4 - 0.35 * grow, 0.15 + 0.75 * grow, 0.6 + 1.05 * grow
        if g <= 0:
            continue
        spin = (1 if j % 2 else -1)
        c = np.array([d * math.cos(a), d * math.sin(a), -0.4 + 0.01 * j + (0 if outer else 0.2)])
        rot = a + spin * 0.6 * grow
        lx, ly = math.cos(a + PI - rot), math.sin(a + PI - rot)
        fx.set(f"p{j}", roll=spin * 0.0 + 0.35 * grow, lx=lx, ly=ly, heat=1.35 * (1 - 0.9 * cool), cover=0.95 * g,
               erode=remap(t, 0.30 + 0.06 * (j % 3), 1.13) ** 1.35)
        fx.plane(c, sz * 1.25, f"p{j}", rot=rot)

    if t < 0.5:
        fx.set("fire", size=0.10 + 0.66 * ease_out(remap(t, 0, 0.3), 2.6), flow=2.2 * t, hole=1.15 * ss(0.05, 0.40, t),
               hot=1.8 * (1 - ss(0.04, 0.22, t)), gain=1.1 * (1 - ss(0.18, 0.5, t)))
        fx.plane((0, 0, 0.1), 5.6, "fire")

    # The ring skips motion blur. Two samples of a thin fast line show as two lines.
    q = remap(lerp(0.03, 1.0, i / (META["frames"] - 1)), 0.03, 0.5)
    if 0 < q < 1:
        fx.set("shock", radius=0.16 + 0.76 * ease_out(q, 3.2), width=0.15 * (1 - 0.6 * q), gain=1.0 * (1 - q) ** 1.2)
        fx.plane((0, 0, 0.2), 6.0, "shock")

    e = fx.e
    age = clamp((t - 0.04) / e["life"])
    live = (age > 0) & (age < 1)
    if live.any():
        ag = age[live]
        a = e["a"][live] + e["sw"][live] * ag * 0.7
        d = np.stack([np.cos(a), np.sin(a), 0 * a], 1)
        dist = 0.3 + e["sp"][live] * ease_out(ag, 2.6)
        v = d + np.stack([-d[:, 1], d[:, 0], 0 * a], 1) * (e["sw"][live] * ag)[:, None]
        p = d * dist[:, None] + np.array([0, 0, 0.3])
        fx.sparks(p, v, "spark", length=e["ln"][live] * (1.6 - 1.3 * ag) + 0.03, width=e["w"][live] * (1.25 - ag), e=3.6 * (1 - ag) ** 1.1)

    f = pulse(t, -0.05, 0.07, 0.26)
    if f > 0:
        fx.set("flash", gain=1.8 * f)
        fx.plane((0, 0, 0.4), 3.6, "flash")
        fx.plane((0, 0, 0.4), (5.6, 0.35), "flash", rot=0.3)
        fx.plane((0, 0, 0.4), (0.3, 4.6), "flash", rot=0.3)
