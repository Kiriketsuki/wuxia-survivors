"""Acupoint. A point on a meridian opens and threads of qi grow out of it like roots."""
import numpy as np
from wx import *

META = dict(id="acupoint", size=(256, 256), frames=24, fps=30, view="top", span=4.2, palette="gold",
            anchor=(0.5, 0.5), blur=2, bloom=0.5)


def m_wash(n: Shader) -> None:
    """A drop of ink spreads in wet paper below the threads. Its rim is feathered."""
    u, v = n.uv()
    x, y = u * 2 - 1, v * 2 - 1
    r, a = n.length(x, y), n.atan2(y, x)
    f = n.noise(n.cos(a) * 4.0, n.sin(a) * 4.0, r * 1.5, detail=5, rough=0.7)
    f2 = n.noise(x * 3, y * 3, 2.0, detail=5, rough=0.6)
    lim = n.param("size") * (0.45 + 1.1 * n.smooth(0.3, 0.7, f))
    er = n.param("erode")
    k = n.smooth(lim, lim * 0.55, r) * n.smooth(er * 1.3 - 0.35, er * 1.3 + 0.08, n.smooth(0.3, 0.7, f2) * 0.6 + (1 - r) * 0.4)
    n.out(alpha=k * 0.85)


def m_root(n: Shader) -> None:
    """A thread of qi. White only in the middle, gold at the sides, with small beads of flow."""
    u, v = n.uv()
    c = n.clamp(1 - n.abs(v * 2 - 1))
    f = n.noise(u * 5.0 - n.param("flow"), v * 3.0, n.param("seed"), detail=3, rough=0.6)
    f = n.smooth(0.3, 0.7, f)
    n.out(glow=((c ** 1.6) * (0.35 + 0.75 * f) + (c ** 6.0) * 1.1) * n.attr() * n.param("gain", 1.0))


def m_eye(n: Shader) -> None:
    """The open point: a dark pupil, a white rim and a crown of short rays."""
    u, v = n.uv()
    x, y = u * 2 - 1, v * 2 - 1
    r, a = n.length(x, y), n.atan2(y, x)
    turn = n.param("turn")
    rays = n.noise(n.cos(a + turn) * 5.0, n.sin(a + turn) * 5.0, 1.0, detail=3, rough=0.7)
    size = n.param("size", 0.3)
    ring = n.smooth(0.075, 0.0, n.abs(r - size)) ** 1.5
    crown = n.smooth(size + 0.10 + 0.75 * n.smooth(0.42, 0.72, rays), size, r) * n.smooth(size - 0.05, size, r)
    core = n.smooth(size * 0.55, 0.0, r)
    n.out(glow=(ring * 1.5 + crown * 0.75 + core * 2.2) * n.param("gain", 1.0), alpha=n.smooth(size + 0.02, size - 0.06, r) * 0.8 * n.param("ink", 1.0))


def grow(r: np.random.Generator, p: np.ndarray, a: float, length: float, width: float, born: float, depth: int, out: list) -> None:
    """Grow one root and its children. A root bends a little at each step and always heads outwards."""
    n = max(10, int(length * 26))
    pts, bend, home = [p], 0.0, a
    step = length / n
    for _ in range(n):
        bend = bend * 0.86 + r.normal(0, 0.042)
        a = a + bend - (a - home) * 0.10
        p = p + step * np.array([math.cos(a), math.sin(a), 0])
        pts.append(p)
    out.append(dict(p=np.array(pts), w=width, born=born, life=length, d=depth))
    if depth >= 3:
        return
    for q in range(3 if depth == 0 else 2):
        k = r.uniform(0.28, 0.85)
        i = int(k * n)
        side = 1 if (q % 2 == 0) else -1
        grow(r, pts[i], home + side * r.uniform(0.35, 0.62), length * (1 - 0.55 * k) * r.uniform(0.45, 0.68), width * 0.58,
             born + 0.16 * k * length, depth + 1, out)


def build(fx: Fx) -> None:
    fx.mat("wash", m_wash)
    fx.mat("eye", m_eye)
    fx.mat("ink", "ink", su=2.5, sv=4, cover=0.9)
    fx.mat("ring", "shock", rough=0.03, hot=1.5)
    fx.mat("mote", "orb", soft=4, hot=1.8, core=0.24)
    fx.mat("flash", "orb", soft=4, hot=0.8)
    fx.mat("spark", "glow", soft=1.2)
    for d in range(4):
        fx.mat(f"root{d}", m_root, seed=5.0 * d)
    r = np.random.default_rng(14)
    fx.roots = []
    n = 8
    for j in range(n):
        a = TAU * j / n + r.normal(0, 0.07)
        grow(r, 0.20 * np.array([math.cos(a), math.sin(a), 0]), a, r.uniform(1.35, 1.68), 0.125, r.uniform(0, 0.03), 0, fx.roots)
    m = 46
    fx.s = dict(a=r.uniform(0, TAU, m), sp=r.uniform(0.5, 1.6, m), ln=0.06 + 0.28 * r.uniform(0, 1, m) ** 2, w=r.uniform(0.008, 0.02, m))


def frame(fx: Fx, t: float, i: int) -> None:
    t = lerp(0.03, 0.96, t)
    fx.set("wash", size=0.15 + 0.62 * ease_out(remap(t, 0.0, 0.45), 2.2), erode=ss(0.42, 1.0, t))
    fx.plane((0, 0, -0.5), 4.0, "wash")

    die = ss(0.48, 0.98, t)
    for d in range(4):
        fx.set(f"root{d}", flow=3.0 * t, gain=(1.45 - 0.28 * d) * (1 - die))
    for q in fx.roots:
        reach = ease_out(remap(t, 0.03 + q["born"], 0.03 + q["born"] + 0.10 + 0.14 * q["life"]), 1.8)
        # The threads drain from the centre, so the light seems to travel on along the meridians.
        lo = 0.97 * ss(0.45 + 0.08 * q["d"], 0.96, t)
        if reach - lo < 0.04:
            continue
        n = len(q["p"])
        k = np.linspace(lo, reach, max(6, int(n * (reach - lo)) + 2))
        p = np.stack([np.interp(k * (n - 1), np.arange(n), q["p"][:, c]) for c in range(3)], 1)
        s = np.linspace(0, 1, len(k))
        taper = (1 - 0.72 * k) * np.minimum(1, (1 - s) * 7 + 0.12) * np.minimum(1, s * 9 + (1.0 if lo < 0.02 else 0.1))
        tip = 1 + 1.3 * (1 - ss(0.25, 0.5, t)) * ss(0.7, 1.0, s)
        z = -0.02 * q["d"]
        fx.ribbon(p + np.array([0, 0, -0.3]), q["w"] * 2.4 * taper, "ink", 1.0)
        fx.ribbon(p + np.array([0, 0, z]), q["w"] * taper + 0.006, f"root{q['d']}", (1 - 0.35 * k) * tip)
        # A bud of light sits on each end.
        b = pulse(t, 0.18, 0.40, 0.80) * (0.19, 0.12, 0.0, 0.0)[q["d"]]
        if b > 0.01:
            fx.dots(p[-1:] + np.array([0, 0, 0.1]), b * 1.5, "mote", 1.3)

    for born, reach, wd in ((0.03, 0.88, 0.13), (0.15, 0.68, 0.08), (0.27, 0.48, 0.07)):
        g = remap(t, born, born + 0.52)
        if 0 < g < 1:
            fx.set("ring", radius=0.10 + reach * ease_out(g, 2.4), width=wd, gain=0.85 * (1 - g) ** 1.4)
            fx.plane((0, 0, 0.1), 3.9, "ring")

    e = pulse(t, -0.05, 0.12, 0.92)
    fx.set("eye", size=0.30 + 0.06 * math.sin(9 * t) - 0.22 * ss(0.55, 0.95, t), turn=1.2 * t, gain=1.15 * e, ink=float(ss(0.1, 0.3, t) * (1 - ss(0.6, 0.9, t))))
    fx.plane((0, 0, 0.2), 1.5, "eye")

    s = fx.s
    g = remap(t, 0.05, 0.62)
    if 0 < g < 1:
        d = np.stack([np.cos(s["a"]), np.sin(s["a"]), 0 * s["a"]], 1)
        fx.sparks(d * (0.2 + s["sp"] * ease_out(g, 2.6))[:, None] + np.array([0, 0, 0.3]), d, "spark", length=s["ln"] * (1.4 - g),
                  width=s["w"] * (1.2 - g), e=3.0 * (1 - g) ** 1.2)

    f = pulse(t, -0.04, 0.08, 0.30)
    if f > 0:
        fx.set("flash", gain=1.5 * f)
        fx.plane((0, 0, 0.4), 2.2, "flash")
        for rot in (0.0, PI / 2):
            fx.plane((0, 0, 0.4), (3.6 * f, 0.16), "flash", rot=rot)
