"""One palm of qi that flies to +x. It loops, so every motion repeats once per cycle."""
import os
import sys
from typing import Any

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wx import *
from dragon import Geo, leaf
from palms import m_palm

META = dict(id="palmshot", size=(192, 160), frames=10, fps=24, loop=True, view="top", span=3.0, palette="gold",
            anchor=(0.6, 0.5), blur=2, bloom=0.3)


def m_wake(n: Any) -> None:
    """Flame lock of the wake. Hot at the palm, thin and red at the end."""
    u, v = n.uv()
    c = n.clamp(1 - n.abs(v * 2 - 1))
    edge = n.smooth(0.55, 0.05, c) * n.smooth(0.0, 0.10, c)
    k = (1 - u) ** 1.1 * n.smooth(0.0, 0.10, u)
    n.out(glow=(0.42 * c + 1.5 * edge * (1 - u)) * k * n.attr() * n.param("gain", 1.0),
          alpha=n.clamp(c * k * 1.1 * n.attr()), body=0.12 * k)


def build(fx: Fx) -> None:
    fx.mat("palm", m_palm, seed=2.0)
    fx.mat("wake", m_wake)
    fx.mat("line", "glow", soft=1.4)
    fx.mat("orb", "orb", soft=3, hot=0.0, core=0.05)
    fx.mat("bow", "edge", su=2, sv=5, hot=2.0, soft=3.5)
    r = np.random.default_rng(4)
    n = 40
    fx.d = dict(y=r.uniform(-.62, .62, n), p=r.uniform(0, 1, n), s=r.integers(1, 3, n), l=r.uniform(.10, .42, n), w=r.uniform(.004, .012, n))


def frame(fx: Fx, t: float, i: int) -> None:
    w = t * TAU
    beat = 0.5 + 0.5 * math.sin(w)

    # Ribbons of qi stream from the wrist and the fingers. The wave runs one full length per loop.
    geo = Geo()
    s = np.linspace(0, 1, 26)
    for k, (y, ln, wd) in enumerate(((.0, 1.62, .40), (.26, 1.35, .24), (-.26, 1.42, .24), (.44, 1.00, .16), (-.42, 1.05, .16), (.12, 1.55, .15), (-.13, 1.5, .15))):
        x = 0.10 - 0.06 * (k > 2) - ln * s
        yy = y * (1 - 0.55 * s) + 0.115 * s * np.sin(s * 8.5 - w + k * 1.7)
        leaf(geo, np.stack([x, yy, np.full_like(s, -.3 + k * .001)], 1), wd * (0.35 + 0.65 * np.minimum(s / .2, 1)) * (1 - s) ** .7, e=1.0)
    geo.emit(fx, "wake")

    # Speed lines cross the frame once or twice per loop.
    D = fx.d
    q = (D["p"] + t * D["s"]) % 1.0
    x = 0.55 - 2.15 * q
    f = np.sin(q * PI) ** 1.2
    fx.sparks(np.stack([x, D["y"] * (1 - 0.35 * q), 0 * x + 1], 1), np.tile([1.0, 0, 0], (len(x), 1)), "line", length=D["l"] * (.5 + f), width=D["w"], e=2.2 * f)

    # A bow wave of pressed air stands in front of the fingers.
    a = np.linspace(-1, 1, 40)
    for k, (dx, g) in enumerate(((0.0, 1.0), (0.10, 0.45))):
        r = 0.72 + 0.03 * beat + dx
        fx.set("bow", erode=0.12, flow=0.0, gain=0.55)
        fx.arc(r, -0.85, 0.85, 0.16, "bow", center=(0.22, 0), n=40, e=g * (1 - np.abs(a) ** 1.6), z=0.4)

    fx.set("palm", wc=0.35 * math.cos(w), ws=0.35 * math.sin(w), gain=1.0 + 0.12 * beat)
    fx.plane((0.10, 0, 0.6), 2.10 + 0.05 * beat, "palm")
    fx.set("orb", gain=0.08 + 0.05 * beat)
    fx.plane((0.05, 0, 0.7), 1.3, "orb")
