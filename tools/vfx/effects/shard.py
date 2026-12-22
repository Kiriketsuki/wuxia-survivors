"""Enemy bolt. A black splinter in a red hot rim, with a torn flame tail. It loops."""
import numpy as np
from wx import *

META = dict(id="shard", size=(96, 64), frames=8, fps=20, loop=True, view="top", span=1.6, palette="danger",
            anchor=(0.6, 0.5), blur=2, bloom=0.24)


def m_tail(n: Shader) -> None:
    """Flame that streams back. The noise repeats after one turn, so the loop has no seam."""
    u, v = n.uv()
    c = n.clamp(1 - n.abs(v * 2 - 1))
    a = (u * 0.7 + n.param("flow", 0.0)) * TAU
    f = n.noise(n.cos(a) * 0.9, n.sin(a) * 0.9, v * 3.0, w=n.param("seed", 0.0) + 0.5, detail=3, rough=0.6)
    f = n.smooth(0.33, 0.67, f)
    k = n.smooth(0.42, 0.62, f * 0.55 + c * 0.45 + u * 0.45 - 0.12)
    n.out(glow=k * (0.22 + u * 0.50 + f * 0.30) * n.attr(), alpha=n.clamp(k * (1 - u) * 0.5))


def m_core(n: Shader) -> None:
    """Black glass with a white hot rim. Dark centre and bright edge tell the player to move."""
    u, v = n.uv()
    c = n.clamp(1 - n.abs(v * 2 - 1))
    rim = n.smooth(0.0, 0.10, c) * n.smooth(0.50, 0.22, c)
    vein = n.smooth(0.06, 0.0, n.abs(c - 0.86 + (u - 0.5) * 0.25)) * 0.5
    n.out(glow=rim * n.param("hot", 2.3) + vein, alpha=n.smooth(0.0, 0.12, c), body=0.02)


def build(fx: Fx) -> None:
    fx.mat("tail", m_tail)
    fx.mat("tail2", m_tail, seed=3.0)
    fx.mat("core", m_core)
    fx.mat("halo", "orb", soft=2.0, hot=0.0)
    fx.mat("bit", "glow", soft=0.9)
    r = np.random.default_rng(3)
    fx.p0, fx.y0, fx.s = r.uniform(0, 1, 10), r.uniform(-0.15, 0.15, 10), r.uniform(0.06, 0.15, 10)


def spike(fx: Fx, base: tuple[float, float], tip: tuple[float, float], width: float, z: float) -> None:
    """One splinter. It is widest near the base third."""
    s = np.linspace(0, 1, 16)
    p = np.array(base)[None] * (1 - s[:, None]) + np.array(tip)[None] * s[:, None]
    w = width * np.minimum(s / 0.28, (1 - s) / 0.72) ** 0.9 + 0.002
    fx.ribbon(np.concatenate([p, np.full((16, 1), z)], 1), w, "core", cols=9)


def frame(fx: Fx, t: float, i: int) -> None:
    w = TAU * t
    beat = 0.5 + 0.5 * np.sin(w)
    fx.plane((0.02, 0, -0.5), (1.15, 0.52), "halo", e=0.34 + 0.12 * beat)
    s = np.linspace(0, 1, 36)
    x = lerp(-0.86, 0.18, s)
    fx.set("tail", flow=t)
    fx.ribbon(np.stack([x, 0.035 * np.sin(x * 9 + w) * (1 - s), 0 * x - 0.3], 1), 0.42 * (0.04 + 0.96 * s ** 0.7) * ss(1.0, 0.75, s) + 0.01, "tail")
    fx.set("tail2", flow=t)
    fx.ribbon(np.stack([x, 0.05 * np.sin(x * 8 + w + 2.5) * (1 - s), 0 * x - 0.2], 1), 0.20 * (0.03 + 0.97 * s ** 0.8), "tail2", e=1.3)
    fx.set("core", hot=2.1 + 0.8 * beat)
    # Swept barbs break the outline, so it never looks like a friendly blade.
    spike(fx, (0.16, 0.03), (-0.34, 0.205), 0.10, 0.0)
    spike(fx, (0.10, -0.03), (-0.30, -0.215), 0.10, 0.01)
    spike(fx, (-0.02, 0.02), (-0.48, 0.10), 0.07, 0.02)
    spike(fx, (-0.38, 0.0), (0.56, 0.0), 0.225, 0.1)
    a = (fx.p0 + t) % 1.0
    fx.sparks(np.stack([0.1 - 0.95 * a, fx.y0 * (0.7 + 0.7 * a), 0 * a + 0.2], 1), np.tile([[1.0, 0, 0]], (10, 1)), "bit",
              length=fx.s, width=0.014, e=2.4 * np.sin(a * PI))
