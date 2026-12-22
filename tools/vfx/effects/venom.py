"""Venom cloud. Ink billows roll over a sick glow, and slow bubbles rise and pop."""
import numpy as np
from wx import *
from effects.serpent import m_puff, puffs

META = dict(id="venom", size=(256, 256), frames=16, fps=14, view="top", span=4.0, palette="poison",
            anchor=(0.5, 0.5), loop=True, bloom=0.45, samples=24)


def m_bubble(n: Shader) -> None:
    """A thin film with a bright lower rim and a small window light."""
    u, v = n.uv()
    x, y = u * 2 - 1, v * 2 - 1
    r = n.length(x, y)
    e = n.attr()
    film = n.smooth(0.98, 0.90, r)
    rim = n.smooth(0.55, 0.92, r) * film
    lit = n.clamp(0.35 - y * 0.55 + x * 0.35)
    win = n.smooth(0.24, 0.10, n.length(x + 0.36, (y - 0.42) * 1.3))
    n.out(body=(0.10 + rim * (0.45 + lit * 2.0) + win * 2.8) * e, alpha=n.clamp(film * (0.30 + rim * 0.6) * n.smooth(0, 0.3, e)))


def build(fx: Fx) -> None:
    fx.mat("low", m_puff, lit=0.22, lip=0.45, cover=0.88, soft=0.55)
    fx.mat("top", m_puff, lit=1.0, lip=1.5, cover=0.86, soft=0.80)
    fx.mat("bub", m_bubble)
    fx.mat("haze", "orb", soft=1.3, hot=0.0)
    fx.mat("line", "glow", soft=1.3)
    r = np.random.default_rng(21)
    n = fx.n = 42
    fx.pa = np.arange(n) * 2.39996
    fx.pr = 1.12 * np.sqrt((np.arange(n) + 0.5) / n)
    fx.pq, fx.ps = r.uniform(0, 1, n), r.uniform(0.95, 1.55, n)
    m = fx.m = 11
    fx.ba = np.arange(m) * 2.39996 + 1
    fx.br = 1.25 * np.sqrt((np.arange(m) + 0.4) / m)
    fx.bq, fx.bs = (np.arange(m) * 0.618) % 1, r.uniform(0.30, 0.62, m)


def frame(fx: Fx, t: float, i: int) -> None:
    c, w = math.cos(TAU * t), math.sin(TAU * t)
    fx.set("haze", gain=0.55 + 0.08 * w)
    fx.plane((0, 0, -2), 3.8, "haze")

    # Each billow is born near the heart, rolls outwards on a spiral and thins.
    q = (fx.pq + t) % 1
    e = np.sin(q * PI) ** 0.5
    a = fx.pa + 0.75 * (q - 0.5)
    r = fx.pr * (0.80 + 0.36 * q)
    p = np.stack([r * np.cos(a), r * np.sin(a), 0 * a], 1)
    sz = fx.ps * (0.62 + 0.50 * q) * (1 - 0.18 * fx.pr)
    o = np.argsort(-fx.pr)  # Outer billows lie below the inner ones.
    for m, k, z, g in (("low", 0.6, -1.5, 1.05), ("top", 0.45, -0.5, 0.90)):
        fx.set(m, cz=k * c, sw=k * w)
        puffs(fx, m, (p * [g, g, 1] + [0, 0.10 * (g < 1), z])[o], (sz * (1.40 if m == "low" else 1.0))[o], e[o])

    # Bubbles swell, wobble and pop into a crown of drops.
    q = (fx.bq + t) % 1
    for k in range(fx.m):
        x, y = fx.br[k] * math.cos(fx.ba[k]), fx.br[k] * math.sin(fx.ba[k])
        if q[k] < 0.78:
            g = q[k] / 0.78
            d = fx.bs[k] * ease_out(g, 1.7) * (1 + 0.12 * ss(0.85, 1, g))
            wob = 0.05 * math.sin(14 * g + k)
            fx.plane((x, y + 0.18 * g, 1 + 0.01 * k), (d * (1 + wob), d * (1 - wob)), "bub", e=float(ss(0, 0.2, g)))
        else:
            g = (q[k] - 0.78) / 0.22
            b = np.arange(8) * TAU / 8 + k
            d = np.stack([np.cos(b), np.sin(b), 0 * b], 1)
            fx.sparks(np.array([x, y + 0.18, 1.2]) + d * fx.bs[k] * (0.5 + 0.45 * ease_out(g)), d, "line",
                      length=0.16 * (1 - g), width=0.026 * (1 - g) + 0.004, e=1.8 * (1 - g))
