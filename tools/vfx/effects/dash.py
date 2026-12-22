"""Lightness dash. Wind closes in behind the hero, with ink wisps and a ring at the start."""
import numpy as np
from wx import *

META = dict(id="dash", size=(320, 160), frames=14, fps=32, view="top", span=5.0, palette="moon",
            anchor=(0.75, 0.5), blur=4, bloom=0.45)

START = -3.0


def m_wind(n: Shader) -> None:
    """A sheet of wind. One sharp side, long fibres, and gaps where air shows."""
    u, v = n.uv()
    fl, seed = n.param("flow", 0.0), n.param("seed", 0.0)
    f = n.noise(u * 1.8 - fl, v * 9, seed, detail=5, rough=0.62, distort=0.2)
    f = n.smooth(0.34, 0.66, f)
    er = n.param("erode", 0.0)
    k = n.smooth(er * 1.25 - 0.15, er * 1.25 + 0.15, f + (v - 0.5) * 0.5)
    lip = n.smooth(0.82, 0.95, v) * n.smooth(1.0, 0.975, v) * n.param("hot", 1.8)
    n.out(glow=((v ** 2.0) * (0.10 + f * 0.8) + lip) * k * n.attr() * n.param("gain", 1.0))


def build(fx: Fx) -> None:
    for q in range(4):
        fx.mat(f"wind{q}", m_wind, seed=q * 3.0)
    for q in range(4):
        fx.mat(f"ink{q}", "ink", su=2.2, sv=6, seed=q * 2.0 + 1, cover=0.85)
    fx.mat("ring", m_wind, seed=11.0)
    fx.mat("thin", "glow", soft=1.3)
    fx.mat("spark", "glow", soft=1.1)
    fx.mat("puff", "mist", grain=2.0, cut=0.38, cover=0.5, gain=0.3)
    fx.mat("flash", "orb", soft=4, hot=1.0, core=0.12)
    r = np.random.default_rng(9)
    n = 24
    fx.ly = np.linspace(-0.88, 0.88, n) + r.normal(0, 0.05, n)
    fx.l0 = START + r.uniform(0.0, 1.5, n)
    fx.l1 = r.uniform(-1.3, 0.7, n) - 0.5 * np.abs(fx.ly)
    fx.lw = r.uniform(0.012, 0.035, n)
    fx.ld = r.uniform(0.0, 0.12, n)
    m = 44
    fx.sx, fx.sy = r.uniform(START, 0.2, m), np.clip(r.normal(0, 0.40, m), -0.78, 0.78)
    fx.sl, fx.sw, fx.sv = r.uniform(0.08, 0.4, m), r.uniform(0.008, 0.02, m), r.uniform(0.3, 1.1, m)


def frame(fx: Fx, t: float, i: int) -> None:
    go = ease_out(t / 0.30, 2)
    head = lerp(START + 0.2, 0.55, go)
    die = remap(t, 0.26, 0.96)
    s = np.linspace(0, 1, 70)
    end = 1 - ss(0.8, 1.0, die)

    # Ink wisps curl away behind the feet.
    for q, (y0, curl, w, x0, x1) in enumerate(((0.34, 0.75, 0.55, -2.7, -0.3), (-0.36, -0.62, 0.60, -2.3, 0.0), (0.02, 0.10, 0.75, -2.9, 0.4), (-0.12, -0.95, 0.34, -2.9, -0.9))):
        b = min(lerp(x0, x1, go), head)
        x = lerp(x0 + 1.1 * die, b, s)
        y = y0 * (0.45 + 0.55 * s) * (1 - 0.35 * s) + curl * (1 - s) ** 2 * (0.35 + 0.9 * t) * np.cos(2.4 * (1 - s) * (0.6 + t))
        fx.set(f"ink{q}", erode=0.18 + 0.85 * die, flow=0.8 * t)
        fx.ribbon(np.stack([x, y, 0 * x - 0.5], 1), w * np.sin(s ** 0.8 * PI) ** 0.7 * (1 - 0.3 * die) + 0.01, f"ink{q}", e=0.62 + 0.38 * s)

    # Two pairs of wind sheets close like a wake. The sharp side is outside.
    for q, (sg, y0, y1, w, x0, lag) in enumerate(((1, 0.34, 0.05, 0.46, -2.35, 0.0), (-1, 0.74, 0.04, 0.46, -2.0, 0.05), (1, 0.80, 0.10, 0.34, -1.5, 0.10), (-1, 0.20, 0.16, 0.34, -2.15, 0.03))):
        g = ease_out((t - lag * 0.6) / 0.30, 2)
        if g < 0.15:  # A strip this short shows as a loose triangle.
            continue
        b = lerp(x0 + 0.1, (0.92, 0.80, 0.42, 0.25)[q], g)
        x = lerp(x0 + 1.9 * ease_in(die, 1.5), b, s)
        k = (x - x0) / (0.92 - x0)
        y = sg * (lerp(y0, y1, np.clip(k, 0, 1) ** 1.4) + 0.09 * np.sin(x * 2.3 + 2.1 * q) * (1 - np.clip(k, 0, 1)) + 0.10 * die)
        fx.set(f"wind{q}", flow=2.6 * t, erode=0.06 + 0.92 * die, gain=(1.15 if q < 2 else 0.85) * end)
        pts = np.stack([x, y, 0 * x + 0.02 * q], 1)
        wid = w * np.sin(s ** 0.75 * PI) ** 0.8 + 0.01
        # Reverse the lower sheet, so its v=1 side is also the outer side.
        fx.ribbon(pts if sg > 0 else pts[::-1], wid, f"wind{q}", e=(0.15 + 0.95 * s ** 1.2)[:: 1 if sg > 0 else -1], bias=1.0, u=(0, 1) if sg > 0 else (1, 0))

    for y0, x0, x1, w, d in zip(fx.ly, fx.l0, fx.l1, fx.lw, fx.ld):
        g = ease_out((t - d) / 0.26, 2)
        q = 1 - remap(t, 0.22 + d, 0.72 + d)
        if g > 0.05 and q > 0:
            x = lerp(x0 + 1.4 * (1 - q), lerp(x0, x1, g) + 0.3 * (1 - q), s[::3])
            y = y0 * (1 - 0.80 * np.clip((x + 3) / 3.9, 0, 1) ** 1.5)
            fx.ribbon(np.stack([x, y, 0 * x + 0.1], 1), w * q, "thin", e=1.7 * q * np.sin(s[::3] ** 1.8 * PI))

    # The start ring stands across the path, so it looks thin and tall.
    a = np.linspace(0, TAU, 90)
    for q, (big, d) in enumerate(((0.70, 0.0),)):
        k = (t - d) / 0.62
        if 0 < k < 1:
            R = big * (0.25 + 0.75 * ease_out(k, 3))
            side = 0.5 + 0.5 * np.cos(a)
            fx.set("ring", erode=0.42 + 0.55 * k, flow=k, gain=0.85 * (1 - ss(0.45, 0.95, k)))
            fx.ribbon(np.stack([START + 0.16 + 0.28 * k + 0.30 * R * np.cos(a), R * np.sin(a), 0 * a + 0.2], 1)[::-1], 0.30 * (1 - 0.6 * k),
                      "ring", e=(0.35 + 0.75 * side)[::-1], bias=1.0)
    f = 1 - ss(0.0, 0.22, t)
    if f > 0:
        fx.plane((START + 0.2, 0, 0.3), (0.7, 1.5), "flash", e=1.2 * f)
    fx.set("puff", time=t * 1.5, gain=0.35 * (1 - ss(0.2, 0.8, t)), cover=0.6 * (1 - ss(0.25, 0.85, t)), r1=0.95)
    fx.plane((START + 0.25 + 0.2 * go, 0, -0.6), (1.1 + 0.4 * go, 1.7 + 0.4 * go), "puff")

    born = 0.30 * (1 - np.sqrt(np.clip(1 - (fx.sx - START) / 3.6, 0, 1)))
    age = (t - born) / 0.55
    ok = (age > 0) & (age < 1)
    if ok.any():
        q = age[ok]
        p = np.stack([fx.sx[ok] + fx.sv[ok] * ease_out(q, 2), fx.sy[ok] * (1 + 0.35 * q), 0 * q + 0.3], 1)
        p[:, 0] = np.minimum(p[:, 0], 0.85)
        fx.sparks(p, np.tile([[1.0, 0, 0]], (len(q), 1)), "spark", length=fx.sl[ok] * (1.2 - q), width=fx.sw[ok] * (1.1 - q), e=2.6 * (1 - q))
