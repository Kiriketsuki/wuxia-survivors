"""Piercing Thrust. A lance of sword qi with a needle core and corkscrew ribbons."""
import numpy as np
from wx import *

META = dict(id="thrust", size=(512, 192), frames=18, fps=36, view="top", span=9.0, palette="metal",
            anchor=(0.1, 0.5), blur=6, bloom=0.45)

REACH = 7.15
HIT = 0.24  # The head arrives at this time.


def m_lance(n: Shader) -> None:
    """A blade seen from above. White needle, dark flutes, and a lit edge on both sides."""
    u, v = n.uv()
    c = n.clamp(1 - n.abs(v * 2 - 1))
    fl = n.param("flow", 0.0)
    f = n.noise(u * 3.0 - fl, v * 11, 2.0, detail=5, rough=0.62, distort=0.2)
    f = n.smooth(0.32, 0.68, f)
    er = n.param("erode", 0.0)
    k = n.smooth(er * 1.3 - 0.2, er * 1.3 + 0.14, f + (c - 0.5) * 0.7)
    core = n.smooth(0.84, 0.97, c) * n.param("hot", 4.0)
    halo = (c ** 4.0) * 0.75
    lip = n.smooth(0.0, 0.05, c) * n.smooth(0.26, 0.08, c) * n.param("lip", 1.1)
    n.out(glow=((halo + c * f * 0.85 + lip * (0.3 + f)) * k + core * n.smooth(1.02, 0.86, er)) * n.attr() * n.param("gain", 1.0))


def m_wrap(n: Shader) -> None:
    """A silk ribbon of qi. One sharp side, one side that frays."""
    u, v = n.uv()
    f = n.noise(u * 7.0 - n.param("flow", 0.0), v * 6, n.param("seed", 0.0), detail=4, rough=0.6)
    f = n.smooth(0.32, 0.66, f)
    er = n.param("erode", 0.0)
    k = n.smooth(er * 1.25 - 0.15, er * 1.25 + 0.15, f + (v - 0.4) * 0.6)
    edge = n.smooth(0.74, 0.94, v) * n.smooth(1.0, 0.97, v) * 1.9
    n.out(glow=((v ** 1.6) * (0.2 + f * 0.7) + edge) * k * n.attr() * n.param("gain", 1.0))


def build(fx: Fx) -> None:
    fx.mat("ink", "ink", su=2.4, sv=8, cover=0.88, seed=2.0)
    fx.mat("ink2", "ink", su=3.2, sv=5, cover=0.8, seed=7.0)
    fx.mat("lance", m_lance)
    fx.mat("wrap", m_wrap)
    fx.mat("wrapb", m_wrap, seed=5.0)
    fx.mat("cone", m_wrap, seed=2.0)
    fx.mat("thin", "glow", soft=1.4)
    fx.mat("spark", "glow", soft=1.1)
    fx.mat("flash", "orb", soft=4, hot=1.6, core=0.12)
    r = np.random.default_rng(5)
    n = 95
    fx.sx = r.uniform(0.8, REACH, n)
    fx.sy = r.choice([-1, 1], n) * r.uniform(0.05, 0.4, n)
    fx.vx, fx.vy = r.uniform(0.6, 3.2, n), r.uniform(0.1, 0.9, n)
    fx.sl = 0.12 + 0.55 * r.uniform(0, 1, n) ** 2
    fx.sw = r.uniform(0.010, 0.028, n)
    m = 30
    fx.ta = r.normal(0, 0.95, m)
    fx.tl = r.uniform(0.3, 1.3, m) ** 1.3
    fx.tw = r.uniform(0.010, 0.038, m)


def profile(s: np.ndarray) -> np.ndarray:
    """Spear outline. It swells slowly, then closes fast to a point."""
    return np.minimum((s / 0.80) ** 0.75, np.maximum((1 - s) / 0.20, 0) ** 0.85)


def frame(fx: Fx, t: float, i: int) -> None:
    head = 0.4 + (REACH - 0.4) * ease_out(t / HIT, 1.8)
    die = remap(t, 0.30, 0.97)
    tail = 0.15 + 4.6 * ease_in(die, 1.7)
    s = np.linspace(0, 1, 120)
    x = lerp(tail, head, s)
    wob = 0.03 * np.sin(x * 2.2 + 1)

    # Ink body, wider than the light and out of line with it.
    fx.set("ink", erode=0.10 + 0.95 * die, flow=0.5 * t)
    fx.ribbon(np.stack([x - 0.1, wob - 0.2, 0 * x - 0.6], 1), 1.75 * profile(s) ** 0.8, "ink", e=0.55 + 0.45 * s)

    thin = (1 - die) ** 1.3
    fx.set("lance", flow=5.0 * t, erode=0.04 + 0.92 * die, gain=0.95 * (1 - ss(0.85, 1, die)))
    fx.ribbon(np.stack([x, wob, 0 * x], 1), (0.98 * thin + 0.10) * profile(s), "lance", e=0.30 + 0.75 * s ** 1.3)

    # Two ribbons wind round the axis. The far half sinks behind the lance and dims.
    n = 170
    q = np.linspace(0, 1, n)
    xx = lerp(tail + 0.3, head - 0.35, q)
    for j, m in enumerate(("wrap", "wrapb")):
        ph = xx * 2.55 + j * PI - 9.0 * t
        rad = (0.30 + 0.62 * q ** 0.8) * (0.75 + 0.75 * ease_out(die, 2)) * ss(0, 0.10, q) * (0.3 + 0.7 * ss(1.0, 0.82, q))
        p = np.stack([xx + 0.22 * np.cos(ph), rad * np.sin(ph), 0.9 * rad * np.cos(ph)], 1)
        front = 0.5 + 0.5 * np.cos(ph)
        fx.set(m, flow=3.0 * t, erode=0.02 + 0.95 * die, gain=1.25 * (1 - ss(0.8, 1, die)))
        fx.ribbon(p, (0.05 + 0.24 * front) * ss(0, 0.2, q) * ss(1.0, 0.86, q), m, e=0.16 + 0.95 * front ** 1.5)

    # Shock cones. Each is a ring round the axis, seen almost edge on, that sweeps back.
    for j, (cx, big) in enumerate(((2.3, 0.95), (4.35, 1.2), (6.1, 1.4))):
        born = HIT * (1 - (1 - (cx - 0.4) / (REACH - 0.4)) ** (1 / 1.8))
        age = (t - born) / 0.5
        if not 0 < age < 1:
            continue
        g = ease_out(age, 3)
        a = np.linspace(-PI * 0.62, PI * 0.62, 90)
        R = big * (0.25 + 0.75 * g)
        p = np.stack([cx + 0.45 * g + 0.40 * R * np.cos(a) - 0.35 * R * np.abs(np.sin(a)) ** 2, R * np.sin(a), 0.4 + 0 * a], 1)
        fx.set("cone", erode=0.05 + 0.95 * age, flow=2 * age, gain=1.1 * (1 - ss(0.6, 1, age)))
        fx.ribbon(p, 0.42 * (1 - 0.65 * age) * np.cos(a / 1.25) ** 1.1, "cone", e=(0.35 + 0.55 * np.abs(np.sin(a)) ** 1.5) * ss(1.95, 1.35, np.abs(a)), bias=1.0)

    # Speed lines beside the lance.
    for y0, x0, x1, w in ((0.62, 1.0, 5.0, 0.03), (-0.70, 2.2, 6.4, 0.035), (0.95, 3.2, 6.3, 0.02), (-1.02, 0.9, 3.9, 0.02)):
        h = min(x1, head - 0.4)
        g = 1 - ss(0.1, 0.75, die)
        if h > x0 + 0.2 and g > 0:
            k = np.linspace(0, 1, 40)
            fx.ribbon(np.stack([lerp(x0 + 2 * die, h + 0.9 * die, k), y0 * (1 - 0.12 * k), 0 * k], 1), w, "thin", e=1.7 * g * np.sin(k ** 1.6 * PI))

    # Sparks leave when the head passes them.
    born = HIT * (1 - (1 - (fx.sx - 0.4) / (REACH - 0.4)) ** (1 / 1.8))
    age = (t - born) / 0.62
    ok = (age > 0) & (age < 1)
    if ok.any():
        a = age[ok]
        go = ease_out(a, 2.5)
        v = np.stack([fx.vx[ok], np.sign(fx.sy[ok]) * fx.vy[ok], 0 * a], 1)
        p = np.stack([fx.sx[ok] + fx.vx[ok] * go * 0.38, fx.sy[ok] + v[:, 1] * go * 0.9, 0 * a + 0.5], 1)
        p[:, 0] = np.minimum(p[:, 0], 7.7)
        fx.sparks(p, v, "spark", length=fx.sl[ok] * (1.2 - a), width=fx.sw[ok] * (1.1 - a), e=3.4 * (1 - a) ** 1.2)

    # The tip burst: long needles forward, short needles to the side.
    b = (t - HIT * 0.72) / 0.42
    if 0 < b < 1:
        g = ease_out(b, 3)
        d = np.stack([np.cos(fx.ta) * 0.85, np.sin(fx.ta), 0 * fx.ta], 1)
        fx.sparks(np.array([REACH - 0.45, 0, 0.6]) + d * (fx.tl * (0.35 + 0.75 * g))[:, None], d, "spark", length=fx.tl * (1.15 - b),
                  width=fx.tw * (1 - b) + 0.003, e=2.6 * (1 - b))
        fx.set("flash", gain=1.5 * (1 - b) ** 1.5)
        fx.plane((REACH - 0.45, 0, 0.7), 1.5, "flash", e=0.7)
        fx.plane((REACH - 0.45, 0, 0.7), (0.16, 2.9), "flash")
