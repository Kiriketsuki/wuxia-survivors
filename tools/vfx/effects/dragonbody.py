"""One ring of the dragon's body. The next ring covers its front, as roof tiles do."""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wx import *
from dragonparts import Geo, R, fin, hide, materials

META = dict(id="dragonbody", size=(176, 176), frames=12, fps=14, view="top", span=2.5, palette="gold",
            anchor=(0.5, 0.46), loop=True, bloom=0.28, samples=24, quality=84)


def build(fx: Fx) -> None:
    materials(fx)


def frame(fx: Fx, t: float, i: int) -> None:
    # The wave of heat crosses its whole length once in a loop.
    fx.set("scale", wave=t, gain=1.15)
    x = np.linspace(-0.62, 0.52, 40)
    k = (x + 0.62) / 1.14
    hide(fx, x, R * (1.06 - 0.10 * k) * (1 - 0.35 * ss(0.9, 1.0, k)) * (0.9 + 0.1 * ss(0, 0.05, k)), 0.0)
    fins = Geo()
    for j, at in enumerate((0.16, -0.26)):
        fin(fins, at, 0.0, R, 0.70 + 0.07 * math.sin(TAU * t + j * 2.0), 0.16 * math.sin(TAU * t + j * 1.6))
    fx.set("lock", life=1.0)
    fins.emit(fx, "lock")
    s = np.linspace(0, 1, 20)
    fx.set("tongue", flow=0.0, erode=0.34, gain=0.55, seed=0.0)
    for q in (1, -1):  # Loose fire runs along the back and the belly.
        y = q * (R * 0.95 + 0.10 * np.sin(s * 5 - TAU * t + q))
        fx.ribbon(np.stack([0.5 - 1.5 * s, y, 0 * s - 1.0], 1), 0.42 * np.sin(s * PI) ** 0.6, "tongue", e=0.8 * np.sin(s * PI))
