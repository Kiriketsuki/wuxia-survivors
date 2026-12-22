"""Serpent Strike. A spirit viper slithers towards +x with open jaws, drips and mist."""
from __future__ import annotations

import numpy as np
from wx import *

META = dict(id="serpent", size=(384, 160), frames=16, fps=24, view="top", span=5.5, palette="poison",
            anchor=(0.7, 0.5), loop=True, bloom=0.40, samples=24)


# ---------------------------------------------------------------- shaders for loops

def loop_noise(n: Shader, x: Val, y: Val, seed: float, dist: float, detail: float = 5) -> Sk:
    """Noise that streams along x and still closes the loop. Two layers cross fade while each one jumps."""
    t = n.param("t", 0.0)
    a, b = n.fract(t), n.fract(t + 0.5)
    w = 1 - n.abs(a * 2 - 1)
    f = (n.noise(x - a * dist, y, seed, detail=detail, rough=0.62, distort=0.25) * w
         + n.noise(x - b * dist, y, seed + 7.7, detail=detail, rough=0.62, distort=0.25) * (1 - w))
    return n.smooth(0.34, 0.66, f)


def m_flow(n: Shader) -> None:
    """Looped qi stream. e near 0 breaks the stream into threads. u runs with the flow."""
    u, v = n.uv()
    c = n.clamp(1 - n.abs(v * 2 - 1))
    f = loop_noise(n, u * n.param("su", 1.6), v * n.param("sv", 7.0), 1.0 + n.param("seed", 0.0), n.param("dist", 1.2))
    e = n.attr()
    k = n.smooth(0.62, 0.95, f + c * 0.45 + n.clamp(e) * 0.35)
    n.out(glow=((c ** 1.4) * f * 1.2 + (c ** 8.0) * n.param("hot", 0.8)) * k * e * n.param("gain", 1.0))


def m_flowink(n: Shader) -> None:
    """Looped dry brush ink."""
    u, v = n.uv()
    c = n.clamp(1 - n.abs(v * 2 - 1))
    f = loop_noise(n, u * n.param("su", 1.6), v * n.param("sv", 6.0), 3.0 + n.param("seed", 0.0), n.param("dist", 1.0))
    e = n.attr()
    k = n.smooth(0.55, 0.80, f + (c - 0.5) * 0.5 + (e - 1) * 0.9 + 0.25)
    n.out(alpha=n.clamp(k * n.smooth(0.0, 0.25, c) * n.param("cover", 0.85)), body=n.param("lift", 0.0))


def m_puff(n: Shader) -> None:
    """One billow of an ink wash cloud. The whole part of u tells the puffs apart."""
    u, v = n.uv()
    idn = n.floor(u)
    x, y = (u - idn) * 2 - 1, v * 2 - 1
    cz, sw = n.param("cz", 0.0), n.param("sw", 0.0)  # A circle in noise space closes the loop.
    big = n.noise(x * 1.25 + idn * 5.3, y * 1.25, cz, w=sw, detail=2, rough=0.5)
    fine = n.noise(x * 2.6 + idn * 3.1, y * 2.6, cz * 1.6, w=sw * 1.6, detail=5, rough=0.62, distort=0.5)
    r0 = n.length(x, y)
    r = r0 * 1.25 + (big - 0.5) * 1.5 + (fine - 0.5) * 0.65 + n.smooth(0.82, 1.0, r0) * 1.0  # Stay inside the quad.
    e = n.attr()
    shape = n.smooth(0.95, n.param("soft", 0.70), r)
    light = n.clamp(0.42 + (y * 0.62 - x * 0.36) + (fine - 0.5) * 1.5)
    lip = n.smooth(0.52, 0.80, r) * light
    tone = 0.02 + (light ** 2.0) * n.param("lit", 0.42) + (lip ** 2.0) * n.param("lip", 0.55)
    n.out(body=tone * e, alpha=n.clamp(shape * n.param("cover", 0.8) * n.smooth(0.0, 0.5, e)))


def puffs(fx: Fx, mat: str, pos: np.ndarray, size: Num, e: Num) -> None:
    """Billows in one mesh, drawn in list order."""
    p = np.asarray(pos, float).reshape(-1, 3)
    n = len(p)
    s = np.broadcast_to(np.asarray(size, float), (n,))[:, None]
    c = np.array([[-.5, -.5], [.5, -.5], [.5, .5], [-.5, .5]])
    vv = p[:, None] + (c[None] * s[:, None])[..., :1] * np.array([1.0, 0, 0]) + (c[None] * s[:, None])[..., 1:] * fx.up
    uv = np.tile((c + 0.5) * [0.998, 1] + [0.001, 0], (n, 1)) + np.repeat(np.stack([np.arange(n), 0 * np.arange(n)], 1), 4, 0)
    fx.mesh(vv.reshape(-1, 3), np.arange(4 * n).reshape(-1, 4), mat, uv, np.repeat(np.broadcast_to(e, (n,)), 4))


def m_scales(n: Shader) -> None:
    """Snake skin. Ink between the scales, light on each scale, a bright outline."""
    u, v = n.uv()
    nx, ny, nz = n.nrm()
    a, b = u * n.param("len", 34.0), v * n.param("rows", 11.0)
    p, q = n.fract(a + b), n.fract(a - b)
    cell = n.max(n.abs(p - 0.5), n.abs(q - 0.5))  # 0 in the middle of a scale, 0.5 on its edge.
    scale = n.smooth(0.47, 0.30, cell)
    tip = n.smooth(0.9, 0.2, (p + q) * 0.5)
    lit = n.clamp(nz * 0.50 + ny * 0.62 - nx * 0.15)
    band = n.smooth(0.15, 0.55, n.abs(n.fract(a * 0.125) - 0.5) * 2.0 + (n.abs(ny) - 0.5) * 0.7)  # Dark saddles on the back.
    wash = n.noise(u * 9, v * 4, 2.0, detail=4)
    tone = 0.03 + scale * (0.10 + (lit ** 1.5) * 0.75 * (0.4 + tip * 0.9)) * (0.25 + band * 0.9) * (0.5 + wash)
    rim = n.rim(0.35) ** 2.6
    n.out(body=(tone + rim * n.param("rim", 1.1) * (0.35 + 1.5 * n.clamp(ny * 0.8 - nx * 0.3 + 0.2))) * n.attr(), opaque=True)


# ---------------------------------------------------------------- the viper

def build(fx: Fx) -> None:
    fx.mat("skin", m_scales, rim=1.5)
    fx.mat("head", m_scales, len=9.0, rows=13.0, rim=1.7)
    fx.mat("jaw", m_scales, len=6.0, rows=9.0, rim=1.5)
    fx.mat("bone", "solid", lit=1.6, dark=0.9, rim=0.6)
    fx.mat("ridge", "solid", lit=0.35, dark=0.02, rim=1.0)
    fx.mat("maw", "ink", cover=1.0, su=1, sv=1, erode=-0.5)
    fx.mat("ink", m_flowink, su=2.2, sv=5, cover=0.8)
    fx.mat("qi", m_flow, su=2.0, sv=6, dist=1.5, hot=0.5)
    fx.mat("wisp", m_flow, su=1.4, sv=3, dist=1.2, hot=1.0)
    fx.mat("line", "glow", soft=1.3)
    fx.mat("eye", "orb", soft=2.0, hot=3.0, core=0.55)
    fx.mat("haze", "orb", soft=2.2, hot=0.0)
    fx.mat("puff", m_puff, lit=0.34, lip=0.42, cover=0.62)
    fx.mat("drop", "orb", soft=1.6, hot=1.6, core=0.55)
    r = np.random.default_rng(12)
    fx.d = r.uniform(0, 1, (22, 4))
    fx.p = r.uniform(0, 1, (26, 4))


def spine(t: float, n: int = 190) -> tuple[np.ndarray, np.ndarray]:
    """The body line from tail to neck. The wave runs to the tail, so the snake pushes forwards."""
    s = np.linspace(0, 1, n)
    amp = 0.10 + 0.50 * ss(1.0, 0.62, s) * (0.72 + 0.28 * ss(0.0, 0.4, s))
    ph = s * TAU * 2.15 + TAU * t + 0.6
    x = -3.45 + 3.80 * s - 0.10 * np.sin(2 * ph) * ss(1, 0.7, s)
    return s, np.stack([x, amp * np.sin(ph), 0 * s], 1)


def frame(fx: Fx, t: float, i: int) -> None:
    c, w = math.cos(TAU * t), math.sin(TAU * t)
    for m in ("ink", "qi", "wisp"):
        fx.set(m, t=t)
    fx.set("puff", cz=0.5 * c, sw=0.5 * w)

    # Mist rolls back from the body.
    q = (fx.p[:, 0] + t) % 1
    o = np.argsort(fx.p[:, 1])
    px = 0.5 - 3.2 * fx.p[:, 1] - 0.55 * q
    py = (fx.p[:, 2] - 0.5) * 1.1 + 0.1 * np.sin(TAU * (t + fx.p[:, 3]))
    puffs(fx, "puff", np.stack([px, py, 0 * px - 1.0], 1)[o], ((0.45 + 0.65 * fx.p[:, 3]) * (0.6 + 0.6 * q))[o],
          (0.75 * np.sin(q * PI) ** 0.8)[o])

    s, p = spine(t)
    # An ink stroke and a stream of qi follow the same curve, wider than the body.
    fx.ribbon(p - [0.10, 0.05, 0.7], 0.95 * np.sin(np.clip(s, 0, 1) ** 0.8 * PI * 0.92) ** 0.6, "ink", e=0.35 + 0.65 * s, u=(0, 2.4))
    fx.ribbon(p - [0.0, 0.0, 0.5], 0.92 * np.sin(np.clip(s, 0, 1) ** 0.8 * PI * 0.92) ** 0.7, "qi", e=0.75 * s ** 0.6, u=(0, 2.4))

    rad = 0.265 * ss(-0.02, 0.55, s) ** 0.8 * (1 - 0.30 * ss(0.72, 0.95, s)) + 0.012
    fx.tube(p, rad, "skin", e=0.35 + 0.65 * ss(0.0, 0.5, s), seg=24)

    # The head looks along the aim line and sways against the neck.
    d = p[-1] - p[-6]
    ang = 0.35 * math.atan2(d[1], d[0]) + 0.05 * w
    head(fx, t, p[-1] + np.array([-0.06, 0, 0.05]), ang)

    # Drops leave the fangs and fall behind.
    q = (fx.d[:, 0] + t) % 1
    x = 0.95 - 0.5 * fx.d[:, 1] - 2.6 * q * (0.35 + fx.d[:, 2])
    y = -0.22 - 0.55 * q * fx.d[:, 3] + 0.9 * (fx.d[:, 1] - 0.4) * q
    v = np.stack([-1 - 0 * q, -0.3 + 0.9 * (fx.d[:, 1] - 0.4), 0 * q], 1)
    life = np.sin(q ** 0.6 * PI)
    fx.sparks(np.stack([x, y, 0 * x + 0.8], 1), -v, "line", length=0.26 * life, width=0.032 * life, e=2.0 * life)


def head(fx: Fx, t: float, at: np.ndarray, ang: float) -> None:
    """The viper head in side view, because open jaws and fangs read at once from the side."""
    k = 1.0 + 0.0 * t
    gape = 0.10 * math.sin(TAU * t)

    def put(q: np.ndarray) -> np.ndarray:
        q = np.asarray(q, float).reshape(-1, 3) * k
        return rot2(q, ang) + at

    def curve(pts: np.ndarray, n: int = 26) -> np.ndarray:
        """A smooth line through a few control points (Catmull-Rom)."""
        pts = np.asarray(pts, float)
        pp = np.vstack([2 * pts[0] - pts[1], pts, 2 * pts[-1] - pts[-2]])
        u = np.linspace(0, len(pts) - 1 - 1e-6, n)
        j = u.astype(int)
        f = (u - j)[:, None]
        a, b, c, d = pp[j], pp[j + 1], pp[j + 2], pp[j + 3]
        return 0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)

    # x, y, z, radius
    up = curve([(-0.12, 0.0, 0, .185), (0.08, 0.03, 0, .24), (0.28, 0.10, 0, .305), (0.50, 0.17, 0, .265),
                (0.72, 0.215, 0, .185), (0.92, 0.225, 0, .135), (1.04, 0.19, 0, .075), (1.07, 0.17, 0, .01)], 40)
    fx.tube(put(up[:, :3]), up[:, 3] * k, "head", e=1.35, seg=26, flat=0.8)
    lo = curve([(0.0, -0.10, -0.05, .16), (0.18, -0.20, -.05, .165), (0.36, -0.38 - gape * .4, -.05, .125),
                (0.54, -0.53 - gape * .8, -.05, .085), (0.71, -0.60 - gape, -.05, .055), (0.77, -0.60 - gape, -.05, .01)], 26)
    fx.tube(put(lo[:, :3]), lo[:, 3] * k, "jaw", e=1.35, seg=20)

    # The mouth is ink with a venom glow in the throat.
    m = curve([(0.16, -0.04, -0.12), (0.40, -0.10, -.12), (0.64, -0.15, -.12), (0.78, -0.18, -.12)], 14)
    fx.ribbon(put(m), np.linspace(0.12, 0.66 + gape, 14), "maw", u=(0.4, 0.5))
    fx.set("haze", gain=1.1)
    fx.plane(put((0.44, -0.16, 0.02))[0], 0.62, "haze")

    # Fangs, two long and two short.
    for x0, y0, ln, z in ((0.86, 0.12, 0.36, 0.2), (0.68, 0.06, 0.27, 0.1)):
        f = curve([(x0, y0, z), (x0 + 0.045, y0 - ln * 0.45, z), (x0 - 0.05, y0 - ln, z)], 12)
        fx.tube(put(f), np.linspace(0.050, 0.004, 12) * k, "bone", seg=8)
    for x0, ln in ((0.66, 0.15), (0.52, 0.10)):
        f = curve([(x0, -0.52 - gape, 0.1), (x0 + 0.02, -0.52 - gape + ln * 0.5, .1), (x0 - 0.02, -0.52 - gape + ln, .1)], 8)
        fx.tube(put(f), np.linspace(0.030, 0.003, 8) * k, "bone", seg=8)

    # Forked tongue. It flicks twice in one loop.
    q = np.linspace(0, 1, 22)
    fl = 0.5 + 0.5 * math.sin(TAU * 2 * t)
    tip = 0.40 + 0.18 * fl
    y = -0.16 + 0.07 * np.sin(q * 6 - TAU * 2 * t) * q
    fx.ribbon(put(np.stack([0.44 + tip * q, y - 0.03, 0 * q + 0.15], 1)), 0.055 * (1 - 0.3 * q), "line", e=2.2)
    for sg in (1, -1):
        b = np.stack([0.44 + tip + 0.20 * q, y[-1] - 0.03 + sg * 0.11 * q ** 0.8, 0 * q + 0.15], 1)
        fx.ribbon(put(b), 0.045 * (1 - q) + 0.006, "line", e=2.2)

    # Eye with a slit under a heavy brow.
    fx.dots(put((0.50, 0.235, 0.6)), 0.27, "eye", e=1.0)
    fx.ribbon(put([(0.515, 0.175, 0.7), (0.505, 0.235, .7), (0.50, 0.295, .7)]), [0.005, 0.04, 0.005], "maw", u=(0.4, 0.5))
    br = curve([(0.24, 0.42, 0.6, .012), (0.38, 0.39, 0.6, .05), (0.56, 0.325, 0.6, .055), (0.72, 0.275, .6, .012)], 16)
    fx.tube(put(br[:, :3]), br[:, 3] * k, "ridge", seg=10)
    fx.dots(put((0.95, 0.24, 0.5)), 0.05, "maw")

    # Horn spines and a mane of qi stream back from the skull.
    for x0, y0, dx, dy in ((0.22, 0.34, -0.52, 0.20), (0.10, 0.26, -0.46, 0.14), (0.10, -0.24, -0.40, -0.17)):
        h = curve([(x0, y0, -0.1), (x0 + dx * 0.5, y0 + dy * 0.75, -0.1), (x0 + dx, y0 + dy, -0.1)], 14)
        fx.tube(put(h), np.linspace(0.062, 0.003, 14) * k, "ridge", seg=8)
    q = np.linspace(0, 1, 34)
    for j, (y0, sp, ln) in enumerate(((0.36, 0.42, 1.25), (0.26, 0.24, 1.0), (0.12, 0.10, 0.8), (-0.22, -0.40, 1.1), (-0.12, -0.22, 0.85))):
        b = np.stack([0.18 - ln * q, y0 + sp * q ** 1.3 * 0.7 + 0.10 * q * np.sin(5 * q + TAU * t + j * 1.3), 0 * q - 0.3], 1)
        wd = 0.24 * np.sin(q ** 0.55 * PI) ** 0.8
        fx.ribbon(put(b), wd * 1.3, "ink", e=1 - 0.4 * q, u=(1, 0))
        fx.ribbon(put(b + [0, 0, 0.1]), wd * 0.8, "wisp", e=1.1 * (1 - q) ** 0.6, u=(1, 0))
