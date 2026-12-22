"""Critical hit. Two cuts cross over a splash of ink, and thick needles fly out."""
import numpy as np
from wx import *

META = dict(id="crit", size=(256, 256), frames=14, fps=30, view="top", span=4.0, palette="gold",
            anchor=(0.5, 0.5), blur=6, bloom=0.45)

CUTS = ((0.70, 0.0, 1.12, 0.20), (-0.36, 0.08, 1.0, -0.16))  # angle, start time, size, bend


def m_blot(n: Shader) -> None:
    """A torn ink splat with long fingers and a dry inside."""
    u, v = n.uv()
    x, y = u * 2 - 1, v * 2 - 1
    r = n.length(x, y)
    a = n.atan2(y, x)
    seed = n.param("seed", 0.0)
    f = n.noise(n.cos(a) * 3.0, n.sin(a) * 3.0, seed, detail=5, rough=0.72)
    reach = n.param("size", 0.5) * (0.4 + 1.6 * n.smooth(0.42, 0.75, f))
    grit = n.noise(n.cos(a) * 7, n.sin(a) * 7, r * 2.0 + seed, detail=5, rough=0.7)
    er = n.param("erode", 0.0)
    k = n.smooth(reach, reach * 0.86, r) * n.smooth(er * 1.2 - 0.1, er * 1.2 + 0.08, grit)
    n.out(alpha=n.clamp(k * n.param("cover", 0.9)), body=0.03)


def m_cut(n: Shader) -> None:
    """A cut: one white line, a coloured lens, and fibres that tear at the rim."""
    u, v = n.uv()
    c = n.clamp(1 - n.abs(v * 2 - 1))
    f = n.noise(u * 2.2 - n.param("flow", 0.0), v * 9, n.param("seed", 0.0), detail=5, rough=0.65)
    f = n.smooth(0.32, 0.68, f)
    er = n.param("erode", 0.0)
    k = n.smooth(er * 1.2 - 0.15, er * 1.2 + 0.15, f + (c - 0.5) * 0.9)
    line = n.smooth(0.84, 0.95, c) * n.param("hot", 3.2)
    n.out(glow=((c ** 1.5) * (0.12 + f * 0.75) * k + line) * n.attr() * n.param("gain", 1.0))


def m_wave(n: Shader) -> None:
    """A thin broken ring. The gaps keep the cuts in front."""
    u, v = n.uv()
    x, y = u * 2 - 1, v * 2 - 1
    r = n.length(x, y)
    a = n.atan2(y, x)
    rad, wd = n.param("radius", 0.5), n.param("width", 0.2)
    f = n.noise(n.cos(a) * 2.0, n.sin(a) * 2.0, n.param("seed", 0.0), detail=5, rough=0.65)
    gap = n.param("gap", 0.4)
    part = n.smooth(gap, gap + 0.2, f)
    lead = n.smooth(rad, rad - 0.02, r)
    n.out(glow=(n.smooth(rad - wd, rad, r) ** 2.0 * 0.6 + n.smooth(rad - 0.045, rad - 0.02, r) * 1.2) * lead * part * n.param("gain", 1.0))


def m_drop(n: Shader) -> None:
    """A round ink drop."""
    u, v = n.uv()
    r = n.length(u * 2 - 1, v * 2 - 1)
    n.out(alpha=n.smooth(1.0, 0.7, r) * n.attr(), body=0.02)


def m_needle(n: Shader) -> None:
    """A thick needle with a white spine and a coloured blade."""
    u, v = n.uv()
    c = n.clamp(1 - n.abs(v * 2 - 1))
    n.out(glow=(0.18 + c * 0.45 + n.smooth(0.62, 0.9, c) * 2.4) * n.attr())


def needles(fx: Fx, ang: np.ndarray, r0: np.ndarray, r1: np.ndarray, w: np.ndarray, e: np.ndarray, z: float = 0.1) -> None:
    """One kite per angle. The wide part sits near the outer third, so it looks thrown."""
    d = np.stack([np.cos(ang), np.sin(ang), 0 * ang], 1)
    s = np.stack([-np.sin(ang), np.cos(ang), 0 * ang], 1)
    rm = r0 + (r1 - r0) * 0.55
    pts = np.stack([d * r0[:, None], d * rm[:, None] + s * w[:, None], d * r1[:, None], d * rm[:, None] - s * w[:, None],
                    d * rm[:, None]], 1)
    pts[..., 2] += z
    uv = np.tile(np.array([[0, .5], [.5, 1], [1, .5], [.5, 0], [.5, .5]]), (len(ang), 1))
    ee = np.stack([e * 0.2, e, e, e, e], 1).ravel()
    f = []
    for b in range(0, 5 * len(ang), 5):
        f += [(b, b + 3, b + 4), (b, b + 4, b + 1), (b + 4, b + 3, b + 2), (b + 4, b + 2, b + 1)]
    fx.mesh(pts.reshape(-1, 3), f, "needle", uv, ee)


def cut_path(ang: float, size: float, bend: float, a: float, b: float, n: int = 60) -> tuple[np.ndarray, np.ndarray]:
    """Points of a shallow curve from a to b, both in -1..1, and the parameter of each point."""
    s = np.linspace(a, b, n)
    p = np.stack([s * 1.72 * size, bend * (1 - s * s) * 1.5 - bend * 0.8, 0 * s], 1)
    return rot2(p, ang), s


def build(fx: Fx) -> None:
    fx.mat("blot", m_blot, seed=5.0)
    for q in range(2):
        fx.mat(f"cut{q}", m_cut, seed=q * 4.0)
        fx.mat(f"ink{q}", "ink", su=2.0, sv=6, seed=q * 3.0 + 1)
    fx.mat("needle", m_needle)
    fx.mat("ring", m_wave, seed=3.0)
    fx.mat("core", "orb", soft=4.0, hot=1.6, core=0.16)
    fx.mat("spark", "glow", soft=1.1)
    fx.mat("drop", m_drop)
    r = np.random.default_rng(8)
    k = 13
    fx.ang = np.arange(k) * TAU / k + r.normal(0, 0.15, k)
    fx.len = r.uniform(0.8, 1.75, k)
    fx.wid = r.uniform(0.045, 0.085, k)
    m = 46
    fx.sa, fx.sv, fx.sl = r.uniform(0, TAU, m), r.uniform(0.5, 1.6, m), r.uniform(0.12, 0.4, m)
    fx.sw = r.uniform(0.012, 0.03, m)
    q = 34
    fx.da, fx.dv, fx.ds = r.uniform(0, TAU, q), r.uniform(0.9, 1.75, q), r.uniform(0.04, 0.17, q)


def frame(fx: Fx, t: float, i: int) -> None:
    out = ease_out(t / 0.6, 3)
    er = remap(t, 0.25, 0.95)
    fx.set("blot", size=0.38 + 0.34 * out, erode=er, cover=0.92 * ss(0.0, 0.09, t) * (1 - ss(0.7, 1, t)))
    fx.plane((0, 0, -0.4), 3.95, "blot", rot=0.3)

    for q, (ang, t0, size, bend) in enumerate(CUTS):
        go = ease_out(remap(t, t0, t0 + 0.14), 2)
        if go <= 0.02:
            continue
        die = remap(t, t0 + 0.16, 0.88)
        p, s = cut_path(ang, size, bend, -1, -1 + 2 * go)
        lens = np.maximum(np.cos(s * PI / 2), 0) ** 0.75
        fx.set(f"ink{q}", erode=0.1 + 0.95 * die, cover=0.9)
        fx.ribbon(p + np.array([0.05, -0.09, -0.3]), 0.95 * lens, f"ink{q}")
        # The lens closes to a line, then the line breaks. That is the end of the cut.
        fx.set(f"cut{q}", erode=0.1 + 0.8 * die, flow=1.5 * t, gain=(1.5 - 0.5 * die) * (1 - ss(0.75, 1, die)))
        fx.ribbon(p + np.array([0, 0, 0.05 * q]), (0.58 * (1 - die) ** 1.6 + 0.05) * lens, f"cut{q}", e=0.35 + 0.65 * ss(-1, 0.2, s))

    age = remap(t, 0.08, 1)
    if age > 0:
        die = remap(t, 0.3, 0.9)
        r1 = fx.len * (0.25 + 0.75 * ease_out(age / 0.45, 2.5) + 0.05 * age)
        r0 = r1 * (0.35 + 0.63 * ease_in(die, 1.2))
        needles(fx, fx.ang, r0, r1, fx.wid * (1 - die) ** 0.6, 0.95 * (1 - die) ** 0.7 * np.ones(len(fx.ang)))
        fx.set("ring", radius=0.2 + 0.7 * ease_out(age / 0.7, 2.5), width=0.3 * (1 - 0.6 * age), gap=0.40 + 0.35 * age, gain=0.6 * (1 - ss(0.3, 0.8, age)))
        fx.plane((0, 0, -0.1), 3.5, "ring")
        life = 1 - ss(0.35, 0.95, age)
        d = np.stack([np.cos(fx.sa), np.sin(fx.sa), 0 * fx.sa], 1)
        fx.sparks(d * (0.2 + fx.sv * ease_out(age / 0.8, 2.5))[:, None], d, "spark", length=fx.sl * (0.3 + life),
                  width=fx.sw * life + 0.002, e=2.6 * life)
        dd = np.stack([np.cos(fx.da), np.sin(fx.da), 0 * fx.da], 1)
        far = (0.3 + 0.7 * ease_out(age / 0.5, 2.5)) * fx.dv
        fx.dots(dd * far[:, None] + np.array([0, 0, -0.35]), fx.ds * (1.2 - age), "drop", e=0.9 * (1 - ss(0.5, 0.9, age)))
    f = pulse(t, 0.02, 0.14, 0.45)
    if f > 0:
        fx.plane((0, 0, 0.3), 1.0, "core", e=0.5 * f)
