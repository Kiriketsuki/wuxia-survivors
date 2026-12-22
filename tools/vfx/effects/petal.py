"""Plum blossom projectile. One small blossom spins and sheds light as it flies."""
import numpy as np
from wx import *
from effects.plum import m_petal, petals

META = dict(id="petal", size=(96, 96), frames=12, fps=24, view="top", span=1.3, palette="plum",
            anchor=(0.5, 0.5), loop=True, bloom=0.45, samples=32)


def build(fx: Fx) -> None:
    fx.mat("petal", m_petal, seed=3, tone=1.35, lip=2.6)
    fx.mat("ink", "ink", su=1.2, sv=4, cover=0.9, erode=0.05)
    fx.mat("swirl", "edge", su=1.0, sv=5, hot=1.8, erode=0.05)
    fx.mat("line", "glow", soft=1.3)
    fx.mat("dot", "orb", soft=2.0, hot=2.5, core=0.5)


def frame(fx: Fx, t: float, i: int) -> None:
    # The blossom has five equal petals, so a turn of two petals closes the loop.
    turn = -2 * TAU / 5 * t
    s = np.linspace(0, 1, 40)
    for k in range(5):
        a = turn + k * TAU / 5
        b = a + 1.25 * (1 - s)  # The strokes trail behind the clockwise spin.
        rr = 0.40 + 0.17 * s ** 1.5
        fx.ribbon(np.stack([rr * np.cos(b), rr * np.sin(b), 0 * s - 0.3], 1), 0.17 * np.sin(s ** 0.8 * PI), "ink")
        fx.arc(0.48 + 0.06 * s, a + 1.2, a + 0.1, 0.12 * np.sin(s ** 0.9 * PI), "swirl", n=40, z=-0.2, e=1.1 * s ** 1.5)
        petals(fx, "petal", [(0.02 * math.cos(a), 0.02 * math.sin(a), 0.02 * k)], 0.49, a, e=1.0)
        for j in range(3):
            c = a + (j - 1) * 0.40 + 0.6
            d = np.array([math.cos(c), math.sin(c), 0.0])
            r1 = 0.20 if j == 1 else 0.155
            fx.ribbon(d * np.linspace(0.02, r1, 5)[:, None] + [0, 0, 0.3], 0.018, "line", e=0.9)
            fx.dots([d * r1 + [0, 0, 0.35]], 0.075, "dot", e=1.0)
    fx.dots([(0, 0, 0.4)], 0.17, "dot", e=0.8)
