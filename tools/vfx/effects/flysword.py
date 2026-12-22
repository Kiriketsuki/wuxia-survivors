"""Flying Sword. A jian of light that rides on a long streaming wake. It loops."""
import numpy as np
from wx import *

META = dict(id="flysword", size=(256, 96), frames=12, fps=24, loop=True, view="top", span=3.2, palette="metal",
            anchor=(0.62, 0.5), bloom=0.42)

TIP, GUARD, END = 1.02, -0.22, -0.62


def _ring(n: Shader, x: Sk, y: Sk, r: float, seed: float, detail: float = 4.0) -> Sk:
    """Noise that repeats when x grows by 1, so a flow of whole turns has no seam."""
    a = x * TAU
    return n.noise(n.cos(a) * r, n.sin(a) * r, y, w=seed, detail=detail, rough=0.62)


def m_wake(n: Shader) -> None:
    """Silk of qi. u=0 is the far tail and u=1 is the sword."""
    u, v = n.uv()
    c = n.clamp(1 - n.abs(v * 2 - 1))
    f = _ring(n, u * 0.5 + n.param("flow", 0.0), v * n.param("sv", 6.0), 0.8, n.param("seed", 0.0) + 0.5)
    f = n.smooth(0.36, 0.66, f)
    k = n.smooth(0.75, 0.15, (1 - u) * 0.9 - f * 0.45 - c * 0.15)
    line = n.smooth(n.param("line", 0.8), 1.0, c) * n.param("hot", 1.2)
    n.out(glow=((c ** 1.1) * (0.12 + f * 1.05) * k + line * u) * n.attr() * n.param("gain", 1.0))


def m_shade(n: Shader) -> None:
    """Dry ink below the wake."""
    u, v = n.uv()
    c = n.clamp(1 - n.abs(v * 2 - 1))
    f = n.smooth(0.34, 0.66, _ring(n, u * 0.5 + n.param("flow", 0.0), v * 5, 0.9, 7.0))
    n.out(alpha=n.clamp(n.smooth(0.55, 0.85, f + c * 0.5 + u * 0.35 - 0.25) * n.smooth(0.0, 0.3, c) * 0.85))


def m_steel(n: Shader) -> None:
    """A jian blade with two facets, hot edges, and a glint that runs to the tip."""
    u, v = n.uv()
    c = n.abs(v * 2 - 1)
    side = n.smooth(0.44, 0.56, v)
    g = n.param("glint", 0.0)
    shine = n.smooth(0.13, 0.0, n.abs(u + (v - 0.5) * 0.10 - g))
    n.out(glow=n.smooth(0.70, 0.97, c) * 2.0 + shine * 2.2 + n.smooth(0.16, 0.0, c) * 0.35, alpha=0.96, body=0.10 + side * 0.34 + (1 - u) * 0.08)


def m_hilt(n: Shader) -> None:
    """Dark metal with a bright rim."""
    u, v = n.uv()
    c = n.abs(v * 2 - 1)
    band = n.smooth(0.3, 0.7, n.sin(u * n.param("wraps", 0.0)) * 0.5 + 0.5)
    n.out(glow=n.smooth(0.55, 0.95, c) * 1.5, alpha=0.96, body=0.14 + band * 0.4)


def build(fx: Fx) -> None:
    fx.mat("wake", m_wake, line=0.90, hot=0.0, sv=5.0)
    for q in range(3):
        fx.mat(f"silk{q}", m_wake, seed=q * 2.0 + 3, sv=2.0, line=0.55, hot=1.1)
    fx.mat("shade", m_shade)
    fx.mat("steel", m_steel)
    fx.mat("hilt", m_hilt)
    fx.mat("grip", m_hilt, wraps=34.0)
    fx.mat("thin", "glow", soft=1.3)
    fx.mat("spark", "glow", soft=1.1)
    fx.mat("star", "orb", soft=4.5, hot=1.0, core=0.14)
    r = np.random.default_rng(6)
    n = 26
    fx.p0 = r.uniform(0, 1, n)
    fx.y0 = r.normal(0, 0.12, n)
    fx.ys = r.normal(0, 0.16, n)
    fx.ln, fx.wd = r.uniform(0.06, 0.24, n), r.uniform(0.008, 0.017, n)


def frame(fx: Fx, t: float, i: int) -> None:
    w = TAU * t
    s = np.linspace(0, 1, 70)
    x = lerp(-1.93, 0.15, s)
    sway = 0.045 * np.sin(x * 4.0 + w) * (1 - s)

    fx.set("shade", flow=t)
    fx.ribbon(np.stack([x, sway - 0.05, 0 * x - 0.5], 1), 0.74 * (0.02 + 0.98 * s ** 0.75) * ss(1.0, 0.62, s) + 0.01, "shade")
    fx.set("wake", flow=t, gain=0.95)
    fx.ribbon(np.stack([x, sway, 0 * x - 0.2], 1), 0.62 * (0.05 + 0.95 * s ** 0.8) * ss(1.02, 0.7, s) + 0.02, "wake", e=0.55 + 0.75 * s)

    # Three silks leave the guard and wave with whole turns per loop.
    for q, (ph, amp, x1, wid) in enumerate(((0.4, 0.17, -0.30, 0.12), (2.7, 0.20, -0.32, 0.10), (4.6, 0.12, -0.55, 0.13))):
        sx = lerp(-1.9 + 0.12 * q, x1, s)
        y = amp * np.sin(sx * 4.6 + w + ph) * (1 - s) ** 0.7 + (0.07, -0.07, 0.0)[q] * s
        fx.set(f"silk{q}", flow=t, gain=1.0)
        fx.ribbon(np.stack([sx, y, 0 * sx - 0.1 + 0.01 * q], 1), wid * (0.15 + 0.85 * s), f"silk{q}", e=0.25 + 0.95 * s)

    # The blade cuts the air, so two thin lines peel back from the tip.
    for sg in (-1, 1):
        k = np.linspace(0, 1, 40)
        fx.ribbon(np.stack([TIP + 0.05 - 1.55 * k, sg * (0.02 + 0.27 * k ** 0.75 + 0.012 * np.sin(k * 6 + w)), 0 * k], 1), 0.026, "thin",
                  e=1.15 * (1 - k) ** 1.2 * ss(0, 0.05, k))

    b = np.linspace(0, 1, 40)
    bx = lerp(GUARD, TIP, b)
    wid = 0.142 * np.minimum(((1 - b) / 0.26) ** 0.75, 1) * (1.0 - 0.22 * b)
    fx.set("steel", glint=-0.25 + 1.5 * t)
    fx.ribbon(np.stack([bx, 0 * bx, 0 * bx + 0.3], 1), wid, "steel", cols=9)
    gy = np.linspace(-0.155, 0.155, 15)
    fx.ribbon(np.stack([GUARD - 0.01 + 0.055 * np.abs(gy / 0.155) ** 2, gy, 0 * gy + 0.4], 1), 0.085, "hilt")
    gx = np.linspace(END + 0.05, GUARD - 0.02, 10)
    fx.ribbon(np.stack([gx, 0 * gx, 0 * gx + 0.35], 1), 0.062, "grip")
    px = np.linspace(END - 0.03, END + 0.06, 8)
    fx.ribbon(np.stack([px, 0 * px, 0 * px + 0.38], 1), 0.115 * np.sin(np.linspace(0.3, PI - 0.3, 8)), "hilt")

    a = (fx.p0 + t) % 1.0
    p = np.stack([0.55 - 2.25 * a, fx.y0 + fx.ys * a, 0 * a + 0.2], 1)
    v = np.stack([0 * a + 1.0, -fx.ys * 0.4, 0 * a], 1)
    fx.sparks(p, v, "spark", length=fx.ln, width=fx.wd, e=2.4 * np.sin(a * PI) ** 0.8)
    g = float(np.exp(-((t - 0.80) / 0.09) ** 2))
    fx.plane((TIP - 0.06, 0, 0.6), 0.34 + 0.2 * g, "star", e=0.35 + 0.9 * g)
