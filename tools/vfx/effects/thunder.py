"""Thunder Finger. A thick bolt falls out of an ink cloud, flickers once and leaves crawling arcs."""
from typing import Any

import numpy as np
from wx import *

META = dict(id="thunder", size=(256, 448), frames=18, fps=30, view="tilt", span=4.0, palette="thunder",
            anchor=(0.5, 0.12), bloom=0.4)

Arr = np.ndarray
TOP = 9.3        # Height of the cloud. The tilt camera shows a height at 0.6 of its length.
HOT = (0.25, 1.0, 1.0, 0.85, 0.55, 0.16, 0.95, 0.80, 0.50, 0.32, 0.20, 0.11, 0.05, 0.02, 0, 0, 0, 0)  # Light of the main bolt in each frame.


def m_arc(n: Any) -> None:
    """Lightning line. Thin white core, clear violet body, thin haze."""
    u, v = n.uv()
    c = n.clamp(1 - n.abs(v * 2 - 1))
    n.out(glow=(n.smooth(0.80, 0.94, c) * n.param("core", 3.0) + (c ** 3.2) * 0.62 + c * 0.04) * n.attr() * n.param("gain", 1.0))


def m_cloud(n: Any) -> None:
    """Ink cloud with a curled edge. The bolt lights it from inside."""
    u, v = n.uv()
    x, y = u * 2 - 1, v * 2 - 1
    r = n.length(x, y * 1.15)
    t = n.param("time", 0.0)
    a = n.noise(x * 1.7, y * 2.4, n.param("seed", 0.0), w=t, detail=6, rough=0.6, distort=1.4)
    d = n.smooth(0.30, 0.70, a) * 0.75 + (0.62 - r)
    k = n.smooth(0.10, 0.42, d) * n.smooth(1.0, 0.75, r)
    rim = n.smooth(0.08, 0.20, d) * n.smooth(0.42, 0.22, d) * n.smooth(1.0, 0.7, r)
    fire = n.smooth(0.55, 0.0, n.length(x, y + 0.25)) * n.param("lit", 0.0)
    n.out(alpha=n.clamp(k * n.param("cover", 0.9)), body=fire * a * 1.3 + 0.02, glow=rim * (fire * 1.6 + 0.10) * n.param("cover", 0.9))


def m_scorch(n: Any) -> None:
    """Burnt star on the ground with glowing cracks."""
    u, v = n.uv()
    x, y = u * 2 - 1, v * 2 - 1
    r = n.length(x, y)
    a = n.atan2(y, x)
    ray = n.noise(n.cos(a) * 2.6, n.sin(a) * 2.6, 3.0, detail=5, rough=0.75)
    k = n.smooth(0.0, 0.16, ray * 1.35 - r * 0.95 - n.param("erode", 0.0))
    crack = n.smooth(0.055, 0.0, n.voronoi(x * 3.4 + ray * 1.6, y * 3.4 - ray * 1.3, 1.0, feature="DISTANCE_TO_EDGE")) * n.smooth(0.85, 0.1, r)
    n.out(alpha=n.clamp(k * 0.85), glow=crack * k * n.param("heat", 1.0))


def build(fx: Fx) -> None:
    fx.mat("arc", m_arc)
    fx.mat("fine", m_arc, core=1.6)
    fx.mat("haze", "glow", soft=2.2)
    for k in range(4):
        fx.mat("cloud%d" % k, m_cloud, seed=k * 4.1)
    fx.mat("scorch", m_scorch)
    fx.mat("orb", "orb", soft=3.2, hot=1.6)
    fx.mat("ring", "shock", width=0.35, hot=1.3, rough=0.10)
    fx.mat("spark", "glow", soft=1.2)
    fx.mat("ink", "ink", su=2, sv=6, cover=0.7)
    r = np.random.default_rng(2)
    n = 90
    a = r.uniform(0, TAU, n)
    fx.sp = dict(d=np.stack([np.cos(a), np.sin(a), 0 * a], 1), v=r.uniform(.8, 4.2, n), z=r.uniform(1.5, 9, n), l=r.uniform(.25, .7, n),
                 w=.008 + .018 * r.uniform(0, 1, n) ** 2, s=r.uniform(.08, .26, n), b=np.where(r.uniform(0, 1, n) < .65, .06, .33))


def path(seed: int, p0: Any, p1: Any, jag: float, n: int) -> Arr:
    """Jagged line with hard corners. Offsets shrink by half at each level."""
    r = np.random.default_rng(seed)
    p = np.array([p0, p1], float)
    amp = jag * float(np.linalg.norm(p[1] - p[0]))
    while len(p) < n:
        mid = (p[1:] + p[:-1]) / 2 + r.normal(size=(len(p) - 1, 3)) * amp * np.array([1, 0.5, 0.35])
        out = np.empty((len(p) * 2 - 1, 3))
        out[::2], out[1::2] = p, mid
        p, amp = out, amp * 0.54
    return p


def tree(fx: Fx, seed: int, p0: Any, p1: Any, width: float, e: float, mat: str, forks: int, jag: float = 0.085, n: int = 33, drop: Any = (0, 0, -1), reach: float = 0.27) -> Arr:
    """A bolt and its forks. Each fork splits again until it is too thin to see."""
    p = path(seed, p0, p1, jag, n)
    s = np.linspace(0, 1, len(p))
    fx.ribbon(p, width * (1 - 0.45 * s), mat, e * (1 - 0.35 * s) if forks < 5 else e)
    r = np.random.default_rng(seed + 99)
    L = float(np.linalg.norm(np.asarray(p1, float) - np.asarray(p0, float)))
    for k in range(forks):
        i = int(len(p) * (0.10 + 0.72 * (k + r.uniform(0, 1)) / forks))
        side = (1 if (k + seed) % 2 else -1) * r.uniform(.35, .9)
        d = np.asarray(drop, float) * r.uniform(.5, 1.0) + np.array([side, r.normal(0, .2), 0]) * (0.75 if drop[2] else 1.0)
        tree(fx, int(r.integers(1 << 30)), p[i], p[i] + d * L * reach * r.uniform(.5, 1.0), width * 0.55, e * 0.62, mat, forks // 3, jag * 1.5, 17, drop, reach)
    return p


def frame(fx: Fx, t: float, i: int) -> None:
    h = HOT[i]
    # Scorch mark and light on the ground.
    f = float(1 - ss(0.35, 0.95, t))
    if i > 0:
        fx.set("scorch", erode=0.12 + 0.75 * float(ss(0.35, 1.0, t)), heat=2.2 * f * (0.45 + 0.55 * h))
        fx.plane((0, 0, 0.0), 3.5, "scorch", rot=0.4)

    # Cloud. The ink stays dark, and only its curls catch light.
    c = float(ss(-0.12, 0.05, t) * (1 - ss(0.42, 0.88, t)))
    if c > 0.01:
        for k, (x, dz, w, hh) in enumerate(((0.0, .1, 3.7, 1.7), (-.75, -.45, 2.2, 1.15), (.8, -.35, 2.3, 1.2), (.05, -1.0, 1.7, .9))):
            fx.set("cloud%d" % k, time=t * 1.2, cover=0.92 * c, lit=0.2 + 1.5 * h)
            fx.plane((x * (1 + .15 * t), -1.0 - k * .02, TOP + dz), (w, hh), "cloud%d" % k, face=True)

    # Main strike. Frames 1 to 5 use one path and frames 6 to 13 another, so the eye sees one flicker.
    seed = 41 if i < 6 else 17
    top, hit = np.array([0.12 if i < 6 else -0.15, 0, TOP - 0.7]), np.array([0, 0, 0.0])
    if i == 0:
        mid = top + (hit - top) * 0.55
        fx.set("fine", gain=0.9)
        tree(fx, 41, top, mid, 0.14, 1.0, "fine", 3)
    elif h > 0.01:
        jolt = np.random.default_rng(i).normal(0, 0.03, 3)
        thick = 0.45 + 0.75 * h
        main = tree(fx, seed, top, hit + jolt * [1, 1, 0], 0.62 * thick, 1.15 * h ** 0.7, "arc", 7)
        fx.set("fine", gain=1.0)
        # Two weaker strands twist round the main one, so it looks heavy and not like one line.
        for q in (1, 2):
            p = path(seed + q * 7 + i, top, hit, 0.035, 33)
            own = path(seed, top, hit, 0.0, 33)
            fx.ribbon(main + (p - own) * 1.5, 0.16 * thick, "fine", e=0.9 * h)
        # A dry ink stroke behind the bolt keeps its edge sharp on a light ground.
        fx.set("ink", erode=0.25 + 0.6 * float(ss(0.3, 0.75, t)), flow=t)
        fx.ribbon(main - np.array([0, -.3, 0]), 1.15, "ink", e=1.0, u=(0, 3))
        fx.set("haze", gain=0.26 * h)
        fx.ribbon(main[::4], 1.9, "haze", e=1.0)

    # Arcs crawl over the ground and jump up.
    a_life = float(ss(0.02, 0.08, t) * (1 - ss(0.45, 0.86, t)))
    if a_life > 0.02:
        r = np.random.default_rng(100 + i // 2)
        fx.set("fine", gain=1.0)
        reach = 0.75 + 0.95 * float(ease_out(t / 0.4))
        for k in range(7):
            a = k * TAU / 7 + 0.35 * r.normal() + i * 0.05
            d = np.array([math.cos(a), math.sin(a), 0]) * reach * r.uniform(.65, 1.0)
            d[1] *= 0.62 if d[1] < 0 else 1.0       # The frame ends just below the target.
            start = d * float(ss(0.25, 0.8, t)) * 0.55
            tree(fx, 500 + k * 13 + i // 2, start, d, 0.12, a_life * 1.1, "fine", 2, 0.16, 17, (d[0] * .5, d[1] * .5, 0), 0.5)
        for k in range(2):     # Small arches leave the ground and land again.
            a = r.uniform(0, TAU)
            s = np.linspace(0, 1, 17)[:, None]
            p0, p1 = np.array([math.cos(a), math.sin(a), 0]) * .35, np.array([math.cos(a + .7), math.sin(a + .7), 0]) * 1.25
            p = path(900 + k + i // 2 * 5, p0, p1, 0.07, 17) + np.array([0, 0, 1.0]) * np.sin(s * PI) * r.uniform(.6, 1.4)
            fx.ribbon(p, 0.09, "fine", e=a_life)

    # Ground flash and rings. The second flash is weaker.
    for at, g in ((0.05, 1.0), (0.35, 0.65)):
        f = pulse(t, at - 0.06, at + 0.02, at + 0.30)
        if f > 0 and t > at - 0.02:
            fx.set("orb", gain=0.8 * f * g)
            fx.plane((0, 0, 0.05), 3.4, "orb")
            fx.plane((0, 0, 0.5), (1.1, 1.8), "orb", face=True)
            q = remap(t, at, at + 0.32)
            fx.set("ring", radius=0.16 + 0.76 * float(ease_out(q, 2.4)), gain=1.1 * g * (1 - q) ** 1.3)
            fx.plane((0, 0, 0.08), 2.7, "ring")

    S = fx.sp
    age = t - S["b"]
    ok = (age > 0) & (age < S["l"])
    if ok.any():
        g = age[ok]
        z = np.maximum(S["z"][ok] * g * 1.5 - 9.5 * g ** 2, 0.02)
        p = S["d"][ok] * (.15 + S["v"][ok] * (1 - np.exp(-3 * g)) / 3 * 1.35)[:, None] + np.stack([0 * z, 0 * z, z], 1)
        v = S["d"][ok] * S["v"][ok][:, None] * np.exp(-3 * g)[:, None] + np.stack([0 * z, 0 * z, S["z"][ok] * .6 - 8 * g], 1)
        q = 1 - g / S["l"][ok]
        fx.sparks(p, v, "spark", length=S["s"][ok] * (.3 + q), width=S["w"][ok] * (.4 + .6 * q), e=3.6 * q)
