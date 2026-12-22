"""Riding Wind. A twister of ink and wind ribbons with bamboo leaves and dust."""
import numpy as np
from wx import *
from effects.bamboo import leaves, m_leaf
from effects.serpent import m_flow, m_flowink, m_puff, puffs

META = dict(id="tornado", size=(256, 384), frames=16, fps=22, view="tilt", span=4.65, palette="wood",
            anchor=(0.5, 0.12), loop=True, bloom=0.42, samples=24)

H = 7.3  # The height of the funnel.


def squash(z: np.ndarray) -> np.ndarray:
    """Flatten the upper rings. True circles would show the open mouth, and the twister would read as a cup."""
    return 0.95 - 0.60 * ss(0.0, 0.75, np.asarray(z, float) / H)


def radius(z: np.ndarray) -> np.ndarray:
    k = np.clip(np.asarray(z, float) / H, 0, 1.2)
    return 0.17 + 0.50 * k + 0.85 * k ** 2.2 + 0.05 * np.sin(k * 11)


def axis(z: np.ndarray, t: float) -> np.ndarray:
    """The funnel leans like a dancer. Returns the x offset."""
    k = np.asarray(z, float) / H
    return 0.30 * np.sin(k * 4.6 - TAU * t) * np.sin(np.clip(k, 0, 1) * PI) + 0.08 * np.sin(TAU * t) * k


def m_funnel(n: Shader) -> None:
    """The turning skin of the funnel. Dark threads with a few lit ones."""
    u, v = n.uv()
    a = (u + n.param("turn", 0.0)) * TAU + v * 5.0
    x, y = n.cos(a), n.sin(a)
    f = n.noise(x * 0.8, y * 0.8, v * 19, detail=4, rough=0.6, distort=0.35)
    g = n.noise(x * 1.6 + 5, y * 1.6, v * 44, detail=3, rough=0.6)
    top = n.smooth(1.0, 0.62, v + (f - 0.5) * 0.5) * n.smooth(0.0, 0.08, v)
    r = n.rim(0.5)
    thread = n.smooth(0.50, 0.66, f * 0.65 + g * 0.35)
    lit = n.smooth(0.56, 0.70, g * 0.7 + f * 0.3)
    e = n.attr()
    n.out(body=(0.02 + lit * 0.62 + (r ** 2.5) * 0.75 * thread) * e,
          alpha=n.clamp((0.52 + thread * 0.45 + (r ** 2.0) * 0.2) * top * n.param("cover", 0.9)))


def strip(fx: Fx, mat: str, t: float, a0: float, turns: float, z0: float, z1: float, wide: float, e: float = 1.0,
          out: float = 1.0, flare: float = 0.0, n: int = 90, ulen: float = 2.0, shape: float = 0.7) -> None:
    """A ribbon that winds up the funnel. It makes one full turn in each loop."""
    s = np.linspace(0, 1, n)
    a = a0 - turns * TAU * s - TAU * t
    z = z0 + (z1 - z0) * s
    w = wide * np.sin(s ** shape * PI) ** 0.8 * (0.50 + 0.50 * z / H)
    v = np.linspace(0, 1, 5)
    zz = z[:, None] + (v[None] - 0.5) * w[:, None]
    rr = radius(zz) * out + flare * ss(0.6, 1.0, s)[:, None]
    vv = np.stack([rr * np.cos(a)[:, None] + axis(zz, t), rr * np.sin(a)[:, None] * squash(zz), zz], -1).reshape(-1, 3)
    vv[:, 2] = np.maximum(vv[:, 2], 0.02)
    lit = 0.16 + 0.84 * ss(0.30, -0.85, np.sin(a))  # The far side is dim.
    uv = np.stack([np.repeat((1 - s) * ulen, 5), np.tile(v, n)], 1)
    fx.mesh(vv, Fx._grid(n, 5), mat, uv, np.repeat(e * lit, 5))


def build(fx: Fx) -> None:
    fx.mat("funnel", m_funnel)
    fx.mat("ink", m_flowink, su=1.2, sv=4, dist=1.0, cover=0.95)
    fx.mat("wind", m_flow, su=1.0, sv=4, dist=1.0, hot=1.0, gain=1.25)
    fx.mat("thin", m_flow, su=0.8, sv=1.0, dist=1.0, hot=1.4)
    fx.mat("leaf", m_leaf)
    fx.mat("puff", m_puff, lit=0.55, lip=0.8, cover=0.75)
    fx.mat("line", "glow", soft=1.3)
    r = np.random.default_rng(9)
    m = 30
    fx.lz, fx.la, fx.lr = 0.4 + 6.0 * r.uniform(0, 1, m) ** 0.8, r.uniform(0, TAU, m), r.uniform(1.08, 1.32, m)
    fx.ll, fx.lt = r.uniform(0.32, 0.62, m), r.uniform(0, TAU, m)
    fx.ga = r.uniform(0, 1, (40, 4))
    fx.pa = np.arange(16) * 2.39996


def frame(fx: Fx, t: float, i: int) -> None:
    c, w = math.cos(TAU * t), math.sin(TAU * t)
    for m in ("ink", "wind", "thin"):
        fx.set(m, t=t)
    fx.set("puff", cz=0.5 * c, sw=0.5 * w)
    # Funnel skin, far half then near half, so ribbons sort between them.
    k = np.linspace(0, 1, 60)
    z = 0.02 + H * k
    fx.set("funnel", turn=t)
    for lo, hi, e in ((0.0, PI, 0.45), (PI, TAU, 1.0)):
        a = np.linspace(lo, hi, 40)
        R = radius(z)[None] * 0.96
        vv = np.stack([R * np.cos(a)[:, None] + axis(z, t)[None], R * np.sin(a)[:, None] * squash(z)[None], np.broadcast_to(z, (40, 60))], -1).reshape(-1, 3)
        uv = np.stack([np.repeat(a / TAU, 60), np.tile(k, 40)], 1)
        fx.mesh(vv, Fx._grid(40, 60), "funnel", uv, e, smooth=True)

    # Broad ink bands give the body, broad light bands give the power.
    for j in range(8):
        z0 = 0.05 + 0.78 * j
        strip(fx, "ink", t, j * 2.39996 + 0.9, 0.95, z0, z0 + 1.9, 0.85, out=1.04)
    for j in range(11):
        z0 = 0.05 + 0.56 * j
        strip(fx, "wind", t, j * 2.39996, 0.85, z0, z0 + 1.7, 0.62, 1.15, out=1.08, flare=0.10)
    for j in range(13):
        strip(fx, "thin", t, j * 2.39996, 0.75 + 0.1 * (j % 3), 0.2 + 0.46 * j, 1.5 + 0.47 * j, 0.10, 1.3, out=1.18 + 0.05 * (j % 4), flare=0.25)

    # Ground: a flat whirl of ink and light, dust billows and grit.
    s = np.linspace(0, 1, 60)
    for j in range(6):
        a = j * TAU / 6 - TAU * t - 1.9 * s
        rr = 0.25 + (0.95 + 0.22 * (j % 2)) * s
        p = np.stack([rr * np.cos(a), rr * np.sin(a) * 0.58, 0 * s + 0.03], 1)
        fx.ribbon(p, 0.40 * np.sin(s ** 0.7 * PI), "ink", normal=(0, 0, 1), e=0.95, u=(2, 0))
        fx.ribbon(p + [0, 0, 0.03], 0.17 * np.sin(s ** 0.6 * PI), "wind", normal=(0, 0, 1), e=1.0 * (1 - 0.5 * s), u=(2, 0))
    q = (np.arange(16) * 0.618 + t) % 1
    a = fx.pa - 2.2 * q
    rr = 0.45 + 0.85 * q
    p = np.stack([rr * np.cos(a), rr * np.sin(a) * 0.6 - 0.05, 0.10 + 0.55 * q], 1)
    o = np.argsort(-p[:, 1])
    puffs(fx, "puff", p[o], (0.55 + 0.55 * q)[o], (0.85 * np.sin(q * PI) ** 0.8)[o])
    q = (fx.ga[:, 0] + t) % 1
    a = fx.ga[:, 1] * TAU - TAU * (1 + (fx.ga[:, 3] > 0.5)) * t
    zz = 0.1 + 6.6 * fx.ga[:, 2] ** 1.3
    rr = radius(zz) * (1.12 + 0.28 * fx.ga[:, 3])
    p = np.stack([rr * np.cos(a) + axis(zz, t), rr * np.sin(a) * squash(zz), zz], 1)
    v = np.stack([np.sin(a), -np.cos(a), 0 * a + 0.15], 1)
    fx.sparks(p, v, "line", length=0.10 + 0.40 * fx.ga[:, 3], width=0.014 + 0.012 * fx.ga[:, 1],
              e=(1.7 * (0.35 + 0.65 * (np.sin(a) < 0.2))))

    # Leaves ride the wind. They show the turn better than the ribbons do.
    zz = fx.lz + 0.15 * np.sin(TAU * t + fx.lt)
    a = fx.la - TAU * t
    rr = radius(zz) * fx.lr + 0.05
    p = np.stack([rr * np.cos(a) + axis(zz, t), rr * np.sin(a) * squash(zz), zz], 1)
    head = np.arctan2(-np.cos(a) * 0.8 + 0.1, np.sin(a))
    for near in (0, 1):
        m = (np.sin(a) < 0.1) == bool(near)
        if m.any():
            leaves(fx, p[m], head[m] + 0.5 * np.sin(2 * TAU * t + fx.lt[m]), fx.ll[m] * (1.0 if near else 0.8), 0.5,
                   1.35 if near else 0.6, 1.0 * np.sin(TAU * t + 2 * fx.lt[m]))
