"""One chunk of a wide brush stroke that glows. The game lays many of them along a painted path."""
from __future__ import annotations

from wx import *

META = dict(id="inkstroke", size=(176, 128), frames=12, fps=12, view="top", span=2.7, palette="gold",
            anchor=(0.5, 0.5), loop=True, bloom=0.3, samples=24, quality=82)


def m_stroke(n: Shader) -> None:
    """Split bristles along x. The noise walks round a small circle, so the loop has no seam."""
    u, v = n.uv()
    x, y = u * 2 - 1, v * 2 - 1
    cx, cy = n.param("cx"), n.param("cy")
    f = n.smooth(0.30, 0.70, n.noise(u * 1.5 + cx, v * 8.0, cy, detail=5, rough=0.62, distort=0.35))
    g = n.smooth(0.34, 0.66, n.noise(u * 2.2 + cy, v * 21.0, cx + 7.0, detail=3, rough=0.6))
    ends = n.smooth(1.0, 0.30, n.abs(x) + (g - 0.5) * 0.30)
    edge = n.smooth(1.0, 0.60, n.abs(y) + (g - 0.5) * 0.42)
    k = n.smooth(0.10, 0.52, ends * edge * (0.45 + 1.0 * f))
    core = n.clamp(1 - n.abs(y) * 1.2) ** 2.0
    vein = n.smooth(0.62, 0.95, g) * n.smooth(0.35, 0.8, f)
    n.out(glow=k * (core * (0.16 + 0.75 * g * f) + vein * 0.55 + 0.05), alpha=n.clamp(k * 0.72))


def build(fx: Fx) -> None:
    fx.mat("stroke", m_stroke)


def frame(fx: Fx, t: float, i: int) -> None:
    fx.set("stroke", cx=0.16 * math.cos(TAU * t), cy=0.16 * math.sin(TAU * t))
    fx.plane((0, 0, 0), (2.4, 1.66), "stroke")
