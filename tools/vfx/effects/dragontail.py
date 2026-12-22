"""The end of the dragon's body, a taper that becomes a brush of flame."""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wx import *
from dragonparts import Geo, R, fin, hide, leaf, materials, taper

META = dict(id="dragontail", size=(256, 144), frames=12, fps=14, view="top", span=4.1, palette="gold",
            anchor=(0.86, 0.5), loop=True, bloom=0.3, samples=24, quality=82)


def bend(x: np.ndarray, t: float) -> np.ndarray:
    """The tail swings later than the body, and farther at its end."""
    k = np.clip(-x / 1.9, 0, 1)
    return 0.22 * k ** 1.5 * np.sin(TAU * t - k * 2.6)


def build(fx: Fx) -> None:
    materials(fx)


def frame(fx: Fx, t: float, i: int) -> None:
    fx.set("scale", wave=t, gain=1.15)
    x = np.linspace(-1.9, 0.42, 70)
    k = np.clip(-x / 1.9, 0, 1)
    rad = R * 0.94 * (1 - 0.9 * k ** 1.25) * (1 - 0.5 * ss(0.25, 0.42, x))
    y = bend(x, t)
    hide(fx, x, rad, 0.0, y)
    locks = Geo()
    for j, at in enumerate(np.linspace(0.05, -1.5, 6)):
        r = float(np.interp(at, x, rad))
        fin(locks, at, float(bend(np.array([at]), t)[0]), r, 0.62 * (0.4 + r / R) * 0.8, 0.14 * math.sin(TAU * t + j))
    end = np.array([-1.86, float(bend(np.array([-1.86]), t)[0]), 0.0])
    m = np.linspace(0, 1, 14)[:, None]
    for q in range(13):
        a = PI + (q - 6) * 0.155
        d = np.array([math.cos(a), math.sin(a), 0.0])
        side = np.array([-d[1], d[0], 0.0])
        ln = 1.55 - 0.11 * abs(q - 6)
        c = end + d * ln * m + side * (np.sin(m * 4.6 - TAU * t + q * 0.9) * 0.15 * m)
        leaf(locks, c, 0.22 * taper(14), e=1.0, normal=(0, 0, 1))
    fx.set("lock", life=1.0)
    locks.emit(fx, "lock")
