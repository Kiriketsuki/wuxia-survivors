"""Hit. A small star of needles with a scrap of ink behind it."""
import numpy as np
from wx import *

META = dict(id="hit", size=(160, 160), frames=10, fps=30, view="top", span=2.2, palette="metal",
            anchor=(0.5, 0.5), blur=6, bloom=0.42)

TILT = 0.42  # The long needle pair leans, so the star never looks like a plus sign.


def m_blot(n: Shader) -> None:
    """A torn ink splat with long fingers."""
    u, v = n.uv()
    x, y = u * 2 - 1, v * 2 - 1
    r = n.length(x, y)
    a = n.atan2(y, x)
    f = n.noise(n.cos(a) * 3.4, n.sin(a) * 3.4, n.param("seed", 0.0), detail=4, rough=0.7)
    reach = n.param("size", 0.5) * (0.45 + 1.5 * n.smooth(0.42, 0.78, f))
    grit = n.noise(x * 9, y * 9, 1.7, detail=4, rough=0.7)
    k = n.smooth(reach, reach * 0.82, r) * n.smooth(n.param("erode", 0.0) * 1.2 - 0.1, n.param("erode", 0.0) * 1.2 + 0.08, grit)
    n.out(alpha=n.clamp(k * n.param("cover", 0.85)), body=0.02)


def m_wave(n: Shader) -> None:
    """A thin broken ring. The gaps keep the needles in front."""
    u, v = n.uv()
    x, y = u * 2 - 1, v * 2 - 1
    r = n.length(x, y)
    a = n.atan2(y, x)
    rad, wd = n.param("radius", 0.5), n.param("width", 0.2)
    f = n.noise(n.cos(a) * 2.2, n.sin(a) * 2.2, n.param("seed", 0.0), detail=4, rough=0.6)
    gap = n.param("gap", 0.4)
    part = n.smooth(gap, gap + 0.22, f)
    lead = n.smooth(rad, rad - 0.03, r)
    n.out(glow=(n.smooth(rad - wd, rad, r) ** 2.0 * 0.55 + n.smooth(rad - 0.05, rad - 0.025, r) * 1.1) * lead * part * n.param("gain", 1.0))


def m_needle(n: Shader) -> None:
    """A needle with a hard white line inside a coloured blade."""
    u, v = n.uv()
    c = n.clamp(1 - n.abs(v * 2 - 1))
    n.out(glow=(0.16 + c * 0.45 + n.smooth(0.62, 0.92, c) * n.param("hot", 2.4)) * n.attr())


def needles(fx: Fx, ang: np.ndarray, r0: np.ndarray, r1: np.ndarray, w: np.ndarray, e: np.ndarray, z: float = 0.1) -> None:
    """One kite per angle. The wide part sits near the centre and the tip points out."""
    d = np.stack([np.cos(ang), np.sin(ang), 0 * ang], 1)
    s = np.stack([-np.sin(ang), np.cos(ang), 0 * ang], 1)
    rm = r0 + (r1 - r0) * 0.42
    pts = np.stack([d * r0[:, None], d * rm[:, None] + s * w[:, None], d * r1[:, None], d * rm[:, None] - s * w[:, None],
                    d * rm[:, None]], 1)
    pts[..., 2] += z
    uv = np.tile(np.array([[0, .5], [.4, 1], [1, .5], [.4, 0], [.4, .5]]), (len(ang), 1))
    ee = np.stack([e * 0.15, e, e * 0.8, e, e], 1).ravel()
    f = []
    for b in range(0, 5 * len(ang), 5):
        f += [(b, b + 3, b + 4), (b, b + 4, b + 1), (b + 4, b + 3, b + 2), (b + 4, b + 2, b + 1)]
    fx.mesh(pts.reshape(-1, 3), f, "needle", uv, ee)


def build(fx: Fx) -> None:
    fx.mat("blot", m_blot, seed=2.0)
    fx.mat("needle", m_needle)
    fx.mat("ring", m_wave)
    fx.mat("core", "orb", soft=4, hot=1.5, core=0.2)
    fx.mat("spark", "glow", soft=1.1)
    r = np.random.default_rng(12)
    k = 9
    fx.ang = TILT + np.arange(k) * TAU / k + r.normal(0, 0.22, k)
    fx.len = r.uniform(0.26, 0.72, k)
    fx.wid = r.uniform(0.022, 0.045, k)
    # One long axis and one short axis give the star a clear direction.
    fx.ang = np.concatenate([fx.ang, TILT + np.array([0, PI, PI / 2, -PI / 2])])
    fx.len = np.concatenate([fx.len, [1.0, 0.86, 0.6, 0.72]])
    fx.wid = np.concatenate([fx.wid, [0.085, 0.075, 0.055, 0.05]])
    m = 22
    fx.sa, fx.sv, fx.sl = r.uniform(0, TAU, m), r.uniform(0.45, 0.95, m), r.uniform(0.08, 0.2, m)


def frame(fx: Fx, t: float, i: int) -> None:
    out = ease_out(t / 0.5, 3)
    die = remap(t, 0.2, 0.95)
    fx.set("blot", size=0.42 + 0.3 * out, erode=remap(t, 0.25, 0.95), cover=0.85 * (1 - ss(0.6, 1, t)))
    fx.plane((0, 0, -0.2), 1.9, "blot")

    # The inner ends leave the centre, so the star flies apart and does not fade in place.
    r1 = fx.len * (0.45 + 0.55 * ease_out(t / 0.22, 2) + 0.06 * out)
    r0 = r1 * ease_in(die, 1.4) * 0.97
    needles(fx, fx.ang, r0, r1, fx.wid * (1 - die) ** 0.7, (1.05 * (1 - die) ** 0.6) * np.ones(len(fx.ang)))

    g = 1 - ss(0.35, 0.85, t)
    fx.set("ring", radius=0.42 + 0.40 * ease_out(t / 0.8, 1.8), width=0.17 * (1 - 0.6 * t), gain=0.62 * g * ss(0.0, 0.1, t), gap=0.29 + 0.40 * t)
    fx.plane((0, 0, 0), 1.75, "ring")
    f = 1 - ss(0.05, 0.42, t)
    if f > 0:
        fx.plane((0, 0, 0.2), 0.25 + 0.5 * f, "core", e=0.8 * f)
    life = 1 - ss(0.3, 0.95, t)
    d = np.stack([np.cos(fx.sa), np.sin(fx.sa), 0 * fx.sa], 1)
    fx.sparks(d * (0.15 + fx.sv * out * 0.9)[:, None], d, "spark", length=fx.sl * (0.4 + life), width=0.016 * life + 0.002, e=3.0 * life)
