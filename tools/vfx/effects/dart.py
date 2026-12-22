"""Willow Leaf Dart. A slim steel leaf that spins on its own axis with a twin trail. It loops."""
import numpy as np
from wx import *

META = dict(id="dart", size=(192, 64), frames=8, fps=24, loop=True, view="top", span=2.2, palette="metal",
            anchor=(0.7, 0.5), blur=4, bloom=0.35)

TIP, BACK = 0.55, -0.34


def m_leaf(n: Shader) -> None:
    """Polished steel. Each facet flashes when it turns to the light."""
    nx, ny, nz = n.nrm()
    u, v = n.uv()
    d = n.clamp(ny * 0.62 + nz * 0.78)
    vein = n.smooth(0.10, 0.02, n.abs(v)) * 0.25
    n.out(body=0.10 + (d ** 2.0) * 0.40 * (0.55 + u * 0.6) + (d ** 20.0) * 2.2 * n.smooth(0.30, 0.0, n.abs(u - n.param("glint", 0.5))) + n.smooth(0.74, 0.97, n.abs(v)) * 1.3 + vein, opaque=True)


def m_trail(n: Shader) -> None:
    """A thread with a white spine and a coloured sleeve."""
    u, v = n.uv()
    c = n.clamp(1 - n.abs(v * 2 - 1))
    n.out(glow=((c ** 1.5) * 0.7 + n.smooth(0.6, 0.95, c) * 1.7 * u) * n.attr())


def m_soft(n: Shader) -> None:
    """Dark breath behind the dart, so the threads read on a light ground."""
    u, v = n.uv()
    c = n.clamp(1 - n.abs(v * 2 - 1))
    n.out(glow=(c ** 2.0) * u * 0.45, alpha=n.clamp((c ** 1.2) * u * 0.6))


def build(fx: Fx) -> None:
    fx.mat("leaf", m_leaf)
    fx.mat("trail", m_trail)
    fx.mat("soft", m_soft)
    fx.mat("star", "orb", soft=5, hot=1.5, core=0.12)
    fx.mat("spark", "glow", soft=1.1)
    r = np.random.default_rng(4)
    fx.p0, fx.y0, fx.ln = r.uniform(0, 1, 9), r.normal(0, 0.07, 9), r.uniform(0.06, 0.16, 9)


def leaf(fx: Fx, roll: float) -> None:
    """A leaf with a diamond section. A half turn looks the same, so the loop needs only half a turn."""
    s = np.linspace(0, 1, 34)
    x = lerp(BACK, TIP, s)
    w = 0.092 * np.sin(np.clip(s, 0, 1) ** 0.80 * PI) ** 0.85 * (1.05 - 0.25 * s) + 0.004
    v, uv = [], []
    for y, z, q in ((1, 0, 1), (0, 0.42, 0), (-1, 0, -1), (0, -0.42, 0)):
        v.append(np.stack([x, y * w, z * w], 1))
        uv.append(np.stack([s, 0 * s + q], 1))
    n = len(s)
    v = rot_axis(np.concatenate(v), (1, 0, 0), roll)
    f = []
    for a in range(4):
        b = (a + 1) % 4
        f += [(a * n + k, b * n + k, b * n + k + 1, a * n + k + 1) for k in range(n - 1)]
    fx.mesh(v + np.array([0, 0, 0.5]), f, "leaf", np.concatenate(uv))
    # The tang and its ring make it a thrown weapon, not only a leaf.
    k = np.linspace(BACK - 0.14, BACK + 0.04, 6)
    fx.tube(np.stack([k, 0 * k, 0 * k + 0.5], 1), 0.016, "leaf", seg=8)
    a = np.linspace(0, TAU, 17)
    ring = rot_axis(np.stack([0.042 * np.cos(a) + BACK - 0.18, 0.042 * np.sin(a), 0 * a], 1), (1, 0, 0), roll)
    fx.tube(ring + np.array([0, 0, 0.5]), 0.012, "leaf", seg=8, cap=False)


def frame(fx: Fx, t: float, i: int) -> None:
    w = TAU * t
    s = np.linspace(0, 1, 70)
    x = lerp(-1.42, BACK - 0.02, s)
    fx.ribbon(np.stack([x, 0 * x, 0 * x - 0.5], 1), 0.34 * (0.3 + 0.7 * s), "soft")
    for ph in (0.0, PI):
        th = x * 8.0 + w + ph
        r = 0.125 * (1 - s) ** 0.45 * (0.6 + 0.4 * s) + 0.012
        front = 0.5 + 0.5 * np.cos(th)
        fx.ribbon(np.stack([x, r * np.sin(th), r * np.cos(th)], 1), 0.032 + 0.036 * front, "trail", e=s ** 0.8 * (0.55 + 0.75 * front))
    fx.set("leaf", glint=1.25 - 1.2 * abs(t - 0.05))
    leaf(fx, PI * t + 0.5)
    a = (fx.p0 + t) % 1.0
    fx.sparks(np.stack([0.2 - 1.45 * a, fx.y0 * (0.6 + a), 0 * a + 0.2], 1), np.tile([[1.0, 0, 0]], (9, 1)), "spark",
              length=fx.ln, width=0.010, e=2.2 * np.sin(a * PI))
    g = float(np.exp(-((t - 0.5) / 0.13) ** 2))
    fx.plane((0.16, 0.03, 0.9), (0.10 + 0.55 * g, 0.10 + 0.05 * g), "star", e=1.5 * g, rot=0.5)
    fx.plane((0.16, 0.03, 0.9), (0.08, 0.10 + 0.42 * g), "star", e=1.5 * g, rot=0.5)
    fx.plane((TIP - 0.03, 0, 0.8), 0.26, "star", e=0.55)
