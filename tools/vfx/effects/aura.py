"""Elite aura. Heavy brush strokes with red hot edges turn slowly below a strong enemy."""
import numpy as np
from wx import *

META = dict(id="aura", size=(256, 256), frames=24, fps=12, view="top", span=4.1, palette="danger",
            anchor=(0.5, 0.5), loop=True, bloom=0.45)

FOLD = 4  # Everything repeats four times round the ring, so a quarter turn closes the loop.


def m_brush(n: Shader) -> None:
    """A wet head (u=1) that dries into split bristles towards the tail (u=0). The outer edge burns."""
    u, v = n.uv()
    c = n.clamp(1 - n.abs(v * 2 - 1))
    fine = n.noise(u * 1.0, v * 9.0, 3.0, detail=5, rough=0.7, distort=0.2)
    wide = n.noise(u * 2.4, v * 4.0, 8.0, detail=3)
    f = n.smooth(0.3, 0.7, fine * 0.6 + wide * 0.4)
    dry = 0.98 - u * 0.95
    k = n.smooth(dry - 0.1, dry + 0.12, f + c * 0.35 - 0.08) * n.smooth(0.0, 0.14, c)
    hot = n.smooth(0.55, 1.0, v + (f - 0.5) * 0.45)
    vein = n.smooth(0.60, 0.80, fine) * 0.35
    e = n.attr()
    n.out(alpha=n.clamp(k * 0.95), body=k * (hot * 0.75 + vein) * e, glow=k * (hot ** 3.0) * (0.35 + f) * e * 1.1)


def m_thorn(n: Shader) -> None:
    """A black hook with a thin red edge."""
    u, v = n.uv()
    f = n.noise(u * 2.0, v * 5.0, 1.0, detail=4)
    edge = n.smooth(0.62, 0.95, v)
    e = n.attr()
    n.out(alpha=n.smooth(0.0, 0.1, n.min(v, 1 - v)) * 0.95, body=edge * e * 0.8 + 0.02, glow=edge ** 2.0 * (0.4 + f) * e * 0.8)


def m_ground(n: Shader) -> None:
    """A dark pool with slow red smoke that is pulled inwards."""
    u, v = n.uv()
    x, y = u * 3.8 - 1.9, v * 3.8 - 1.9
    r, a = n.length(x, y), n.atan2(y, x)
    t = n.param("t")
    q = (a - n.param("spin") + n.sqrt(r) * 1.6) * FOLD
    ca, sa = n.cos(q), n.sin(q)
    # The smoke moves on a circle in noise space, so it comes back to its start after one loop.
    s = n.noise(ca * 1.1, sa * 1.1, r * 2.6 + n.cos(t * TAU) * 0.35, w=n.sin(t * TAU) * 0.35, detail=5, rough=0.62)
    s = n.smooth(0.3, 0.7, s)
    pool = n.smooth(1.42, 1.0, r + (s - 0.5) * 0.4)
    arms = n.smooth(0.55, 0.95, s) * n.smooth(1.35, 1.0, r) * n.smooth(0.25, 0.9, r)
    beat = n.param("beat")
    n.out(alpha=pool * (0.35 + 0.45 * s), glow=arms * (0.30 + 0.20 * beat) + n.exp(-((r - 1.25) * (r - 1.25)) * 14.0) * (0.05 + 0.06 * beat))


def build(fx: Fx) -> None:
    fx.mat("brush", m_brush)
    fx.mat("inner", m_brush)
    fx.mat("thorn", m_thorn)
    fx.mat("ground", m_ground)
    fx.mat("thin", "glow", soft=1.4)
    fx.mat("mote", "orb", soft=4, hot=1.6, core=0.22)
    r = np.random.default_rng(4)
    n = 34
    fx.m = dict(a=r.uniform(0, TAU, n), r=r.uniform(1.0, 1.55, n), ph=r.uniform(0, 1, n), s=0.05 + 0.10 * r.uniform(0, 1, n) ** 2,
                d=r.uniform(0.1, 0.35, n))


def thorn(fx: Fx, a: float, r0: float, size: float, e: float) -> None:
    """A hook that starts on the ring and curls back against the turn."""
    k = np.linspace(0, 1, 16)
    ang = a - 0.42 * size * k ** 1.5
    rad = r0 + 0.52 * size * k ** 0.85
    p = np.stack([rad * np.cos(ang), rad * np.sin(ang), 0 * k - 0.1], 1)
    fx.ribbon(p, 0.20 * size * (1 - k) ** 0.75 + 0.004, "thorn", e * (0.6 + 0.6 * k))


def frame(fx: Fx, t: float, i: int) -> None:
    spin = t * TAU / FOLD
    beat = 0.5 + 0.5 * math.sin(TAU * t)
    fx.set("ground", spin=-spin, t=t, beat=beat)
    fx.plane((0, 0, -0.5), 3.8, "ground")

    s = np.linspace(0, 1, 60)
    press = (0.25 + 0.75 * ss(0, 0.75, s)) * (1 - s ** 9) ** 0.5
    for j in range(FOLD):
        a0 = spin + TAU * j / FOLD
        a1 = a0 - TAU / FOLD * 1.22
        fx.arc(1.20 + 0.07 * s + 0.05 * (1 - s) ** 2, a1, a0, 0.36 * press, "brush", n=60, bias=0.5, z=0.02 * j,
               e=(0.35 + 0.95 * s ** 1.5) * (0.85 + 0.3 * beat))
        fx.arc(1.45, a1 + 0.5, a0 - 0.02, 0.028, "thin", n=60, bias=0.5, z=0.1, e=1.1 * s ** 2 * (1 - s ** 12))
        # The inner strokes turn the other way.
        b0 = -spin + TAU * j / FOLD + 0.4
        fx.arc(0.80, b0 + TAU / FOLD * 0.86, b0, 0.13 * press, "inner", n=60, bias=0.5, z=0.1, e=(0.25 + 0.6 * s ** 2))
        for q, (da, size) in enumerate(((-0.10, 1.0), (-0.55, 0.62), (-1.02, 0.78))):
            grow = 1 + 0.16 * math.sin(TAU * (t + q / 3))
            thorn(fx, a0 + da, 1.27, size * grow * 0.86, 0.75 + 0.5 * beat)

    m = fx.m
    age = (t + m["ph"]) % 1.0
    a = m["a"] + 0.55 * age
    r = m["r"] + m["d"] * age
    p = np.stack([r * np.cos(a), r * np.sin(a), 0 * a + 0.3], 1)
    fx.dots(p, m["s"] * (1.3 - 0.6 * age), "mote", 1.7 * np.sin(age * PI) ** 1.5)
