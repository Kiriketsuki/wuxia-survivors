"""Frost Palm. An ice nova of faceted crystals with frost ferns between them."""
import numpy as np
from wx import *

META = dict(id="frost", size=(384, 384), frames=26, fps=32, view="top", span=8.4, palette="water",
            anchor=(0.5, 0.5), blur=1, bloom=0.42)

LIGHT = np.array([-0.5, 0.62, 0.6])


def m_ice(n: Shader) -> None:
    """Cut ice. v is 0 on the ridge and 1 on the outline, e is the shade of one facet."""
    u, v = n.uv()
    x, y, z = n.pos()
    e = n.attr()
    er = n.param("erode", 0.0)
    crack = n.voronoi(x, y, 0.0, scale=3.2, feature="DISTANCE_TO_EDGE")
    cloud = n.noise(x, y, 0.0, scale=2.6, detail=5, rough=0.65)
    k = n.smooth(er * 1.3 - 0.16, er * 1.3 + 0.02, cloud * 0.75 + (1 - u) * 0.35 + 0.05)
    vein = n.smooth(0.035, 0.0, crack) * 0.35
    line = n.smooth(0.90, 1.0, v) * 1.5 + n.smooth(0.10, 0.0, v) * 0.9
    lit = e * (0.45 + cloud * 0.9) * (0.45 + u * 0.75)
    burn = n.smooth(0.25, 0.0, k) * n.smooth(0.0, 0.05, k) * 2.0
    sweep = n.exp(-(((u - n.param("glint", -1.0) + (cloud - 0.5) * 0.3) * 7.0) ** 2.0)) * (0.4 + e) * 1.5
    n.out(body=(lit + vein * e + line * (0.35 + u) + burn + sweep) * n.param("gain", 1.0),
          alpha=n.clamp(k * n.param("cover", 0.92)))


def m_cold(n: Shader) -> None:
    """A cold front. The lip breaks into arcs and long needles trail inside it."""
    u, v = n.uv()
    x, y = u * 2 - 1, v * 2 - 1
    r = n.length(x, y)
    a = n.atan2(y, x)
    ca, sa = n.cos(a), n.sin(a)
    rad, wd = n.param("radius", 0.5), n.param("width", 0.1)
    needles = n.noise(ca * 26.0, sa * 26.0, r * 0.8, detail=2)
    slow = n.noise(ca * 2.2, sa * 2.2, rad * 1.5, detail=4, rough=0.6)
    rr = r + (slow - 0.5) * 0.10 + (needles - 0.5) * 0.05
    lead = n.smooth(rad, rad - 0.012, rr)
    tail = n.smooth(rad - wd * (0.3 + 1.6 * needles), rad, rr)
    broken = n.smooth(0.40, 0.62, slow + n.param("whole", 0.1))
    lip = n.smooth(rad - 0.035, rad - 0.006, rr) * lead * broken
    n.out(glow=((tail ** 2.2) * lead * n.smooth(0.35, 0.75, needles) * 1.3 * (0.35 + broken) + lip * 1.7) * n.param("gain", 1.0))


def strips(fx: Fx, p0: np.ndarray, p1: np.ndarray, w0: np.ndarray, w1: np.ndarray, e0: np.ndarray, e1: np.ndarray,
           mat: str) -> None:
    """Many tapered lines in one mesh, because one object for each line is slow."""
    keep = np.maximum(e0, e1) > 0.004
    p0, p1, w0, w1, e0, e1 = (q[keep] for q in (p0, p1, w0, w1, e0, e1))
    n = len(p0)
    if n == 0:
        return
    d = p1 - p0
    s = np.stack([-d[:, 1], d[:, 0], 0 * d[:, 0]], 1)
    s /= np.linalg.norm(s, axis=1, keepdims=True) + 1e-9
    vv = np.stack([p0 - s * w0[:, None], p0 + s * w0[:, None], p1 + s * w1[:, None], p1 - s * w1[:, None]], 1)
    uv = np.tile(np.array([[0, 0], [0, 1], [1, 1], [1, 0]]), (n, 1))
    fx.mesh(vv.reshape(-1, 3), [(4 * i, 4 * i + 3, 4 * i + 2, 4 * i + 1) for i in range(n)], mat, uv,
            np.stack([e0, e0, e1, e1], 1).ravel())


def fern(a: float, r0: float, r1: float, rng: np.random.Generator) -> list:
    """A frost dendrite. Side needles leave the stem at 60 degrees, like real window frost."""
    out = []
    bend = rng.normal(0, 0.16)
    m = int((r1 - r0) / 0.15)
    s = np.linspace(0, 1, m + 1)
    rr, aa = lerp(r0, r1, s), a + bend * s ** 2
    p = np.stack([rr * np.cos(aa), rr * np.sin(aa)], 1)
    for i in range(m):
        out.append((*p[i], *p[i + 1], 0.030 * (1 - 0.7 * s[i]), 1.0))
        d = (p[i + 1] - p[i]) / 0.15
        ln = 0.62 * np.sin(PI * (0.12 + 0.86 * s[i])) * rng.uniform(0.35, 1.25)
        for sg in (-1, 1):
            c, q = np.cos(sg * 1.0), np.sin(sg * 1.0)
            b = np.array([d[0] * c - d[1] * q, d[0] * q + d[1] * c])
            tip = p[i] + b * ln
            out.append((*p[i], *tip, 0.018, 0.75))
            for f in np.arange(0.2, 0.95, 0.22):
                w = p[i] + b * ln * f
                out.append((*w, *(w + d * ln * 0.34 * (1 - f)), 0.011, 0.55))
    return out


def build(fx: Fx) -> None:
    fx.mat("ice", m_ice)
    fx.mat("ink", "ink", su=1.6, sv=8, cover=0.85)
    fx.mat("line", "glow", soft=1.2)
    fx.mat("spark", "glow", soft=1.2)
    fx.mat("ring", m_cold)
    fx.mat("mist", "mist", grain=2.2, gain=0.3, cover=0.0)
    fx.mat("blot", "mist", grain=1.8, gain=0.0, cover=0.9, lift=0.02, cut=0.30)
    fx.mat("flash", "orb", soft=3.0, hot=1.4)
    r = np.random.default_rng(21)

    rows = []
    for cls, (cnt, l0, l1, w0, w1, b0, b1) in enumerate((
            (9, 2.75, 3.55, 0.36, 0.52, 0.02, 0.05), (13, 1.8, 2.5, 0.24, 0.36, 0.0, 0.05),
            (12, 0.9, 1.5, 0.18, 0.28, 0.0, 0.04))):
        off = r.uniform(0, TAU)
        for q in range(cnt):
            a = off + TAU * (q + r.uniform(-0.3, 0.3)) / cnt
            rows.append((a, r.uniform(0.12, 0.3), r.uniform(l0, l1), r.uniform(w0, w1), r.uniform(b0, b1), cls))
    rows.sort(key=lambda s: -s[2])  # Long spikes lie at the bottom of the pile.
    fx.sp = rows
    fx.jit = r.uniform(-1, 1, (len(rows), 6))

    big = sorted(s[0] % TAU for s in rows if s[5] == 0)
    seg = []
    for i, a in enumerate(big):
        gap = ((big[(i + 1) % len(big)] - a) % TAU)
        for f in ((0.5,) if gap < 0.75 else (0.33, 0.68)):
            seg += fern(a + gap * f, 0.7, r.uniform(2.5, 3.3), r)
    fx.fern = np.array(seg)

    n = 110
    fx.sa = r.uniform(0, TAU, n)
    fx.sr = r.uniform(0.8, 3.0, n)
    fx.sv = r.uniform(0.7, 3.2, n) * (1 - 0.18 * fx.sr)
    fx.ss = 0.03 + 0.12 * r.uniform(0, 1, n) ** 2.5
    fx.spin = r.uniform(-9, 9, n)
    fx.shape = r.uniform(0.5, 1.4, (n, 3))


def spikes(fx: Fx, t: float) -> None:
    """All crystals in one mesh. The facets do not share corners, so each one keeps a flat shade."""
    V, F, UV, E = [], [], [], []
    for (a, r0, ln, w, b, cls), j in zip(fx.sp, fx.jit):
        g = remap(t, b, b + 0.13)
        if g <= 0:
            continue
        g = 1 + 1.0 * (g - 1) ** 3 + 0.35 * g * (1 - g)  # A small overshoot gives the stab some snap.
        L, W = ln * g, w * (0.35 + 0.65 * g) * 0.5
        h, sh = W * 1.5, 0.62 + 0.08 * j[0]
        z = 0.04 * (3 - cls) * -1 + (0.4 if cls == 2 else 0.2 if cls == 1 else 0)
        k = j[1] * 0.3 * W  # The ridge sits off centre.
        P = dict(bl=(r0, W * 0.45, 0), br=(r0, -W * 0.45, 0), sl=(L * sh, W, 0), sr=(L * (sh + 0.06 * j[2]), -W, 0),
                 tp=(L, k * 0.4, 0), r0=(r0, k, h * 0.6), r1=(L * (sh - 0.05), k, h))
        U = dict(bl=(0, 1), br=(0, 1), sl=(sh, 1), sr=(sh, 1), tp=(1, 0.5), r0=(0, 0), r1=(sh, 0))
        for q, face in enumerate((("bl", "r0", "r1", "sl"), ("br", "sr", "r1", "r0"), ("sl", "r1", "tp"), ("sr", "tp", "r1"))):
            p = rot2(np.array([P[c] for c in face], float), a) + np.array([0, 0, z])
            nn = np.cross(p[1] - p[0], p[2] - p[0])
            nn = nn / (np.linalg.norm(nn) + 1e-9) * (1 if nn[2] > 0 else -1)
            lit = 0.03 + 1.5 * max(0.0, float(nn @ LIGHT)) ** 3.2 + 0.07 * j[2 + q]
            i0 = len(V)
            V += list(p)
            uv = [U[c] for c in face]
            if q > 1:
                uv = [(x, y if c != "tp" else 1.0) for (x, y), c in zip(uv, face)]
            UV += uv
            E += [max(0.02, lit)] * len(face)
            F.append(tuple(range(i0, i0 + len(face))))
    if V:
        fx.mesh(V, F, "ice", UV, np.array(E))


def frame(fx: Fx, t: float, i: int) -> None:
    die = remap(t, 0.34, 0.98)
    grow = ease_out(remap(t, 0.0, 0.2), 2.2)

    # Ink goes down first and leaves last, so the ice has a body to stand on.
    fx.set("blot", r1=0.35 + 0.6 * grow, cover=0.85 * (1 - ss(0.35, 0.95, t)), time=0.4 * t)
    fx.plane((0, 0, -0.5), 6.0, "blot", rot=0.6)
    fx.set("ink", erode=0.10 + 0.95 * remap(t, 0.25, 0.85))
    s = np.linspace(0, 1, 26)
    for (a, r0, ln, w, b, cls), j in zip(fx.sp, fx.jit):
        if cls < 2:
            R = (0.2 + (ln * 1.08) * ease_out(remap(t, b, b + 0.16), 2.4))
            rr = lerp(0.1, R, s)
            aa = a + 0.10 * j[3] + 0.06 * j[4] * s
            fx.ribbon(np.stack([rr * np.cos(aa), rr * np.sin(aa), 0 * s - 0.4], 1), w * 2.1 * np.sin(PI * s ** 0.7) ** 0.7,
                      "ink", e=1 - 0.4 * s)

    # The fern front runs just behind the ring.
    f = fx.fern
    front = 3.7 * ease_out(remap(t, 0.06, 0.42), 1.8)
    p0, p1 = np.c_[f[:, 0:2], f[:, 0] * 0 - 0.2], np.c_[f[:, 2:4], f[:, 0] * 0 - 0.2]
    r0, r1 = np.hypot(f[:, 0], f[:, 1]), np.hypot(f[:, 2], f[:, 3])
    glint = 1 + 2.4 * np.exp(-((r1 - front) / 0.35) ** 2)
    gone = 1 - ss(0.5, 1.0, t + 0.12 * (vnoise(f[:, 0] * 2, f[:, 1] * 2, seed=3) - 0.5))
    def on(r):
        return clamp((front - r) / 0.25)
    tip = clamp((front - r0) / (r1 - r0 + 0.12))[:, None]
    fx.set("line", gain=1.0)
    strips(fx, p0, p0 + (p1 - p0) * tip, f[:, 4], f[:, 4] * 0.35, f[:, 5] * on(r0) * glint * gone * 0.95,
           f[:, 5] * on(r0) * glint * gone * 0.7, "line")

    fx.set("ice", glint=remap(t, 0.32, 0.62, -0.2, 1.3), erode=0.30 * ss(0.3, 0.36, t) + 0.44 * die, gain=1.0 + 1.1 * (1 - ss(0.02, 0.2, t)), cover=0.94 * (1 - 0.4 * die))
    spikes(fx, t)

    # The cold ring passes once over the crystals.
    w = remap(t, 0.03, 0.46)
    if 0 < w < 1:
        rad = 0.12 + 0.72 * ease_out(w, 2.0)
        fx.set("ring", radius=rad, width=0.24 - 0.12 * w, whole=0.25 * (1 - w) - 0.12 * w, gain=1.15 * (1 - w) ** 0.8)
        fx.plane((0, 0, 0.7), 8.3, "ring")
    m = pulse(t, 0.04, 0.26, 0.95)
    fx.set("mist", r0=0.15 + 0.55 * grow, r1=0.6 + 0.26 * grow, gain=0.42 * m, time=0.9 * t)
    fx.plane((0, 0, 0.75), 7.8, "mist")

    # Shards of ice break off, spin and glint.
    age = t - 0.10 - 0.10 * fx.sr / 3
    life = clamp(1 - age / 0.72)
    live = (age > 0) & (life > 0)
    if live.any():
        a, go = fx.sa[live], fx.sv[live] * (1 - np.exp(-4.5 * age[live])) * 0.75
        rr = np.minimum(fx.sr[live] + go, 3.75 - 0.1 * np.exp(-go))
        c = np.stack([rr * np.cos(a), rr * np.sin(a), 0 * a + 0.8], 1)
        size = fx.ss[live] * life[live] ** 0.5
        ph = fx.spin[live] * age[live] + a * 5
        V, F, E = [], [], []
        for q in range(len(a)):
            sh = fx.shape[live][q]
            loc = np.array([[2.1 * sh[0], 0, 0], [-0.4, 0.62 * sh[1], 0], [-1.2 * sh[2], -0.35, 0], [0.3, -0.5, 0]]) * size[q]
            V += list(rot2(loc, ph[q]) + c[q])
            F += [(4 * q, 4 * q + 1, 4 * q + 2), (4 * q, 4 * q + 2, 4 * q + 3)]
            E += [(0.5 + 2.4 * max(0, np.sin(ph[q] * 1.7)) ** 3) * life[live][q]] * 4
        fx.mesh(V, F, "spark", np.full((len(V), 2), 0.5), np.array(E))
        d = np.stack([np.cos(a), np.sin(a), 0 * a], 1)
        fx.sparks(c, d, "spark", length=0.5 * fx.sv[live] * life[live] ** 2, width=0.014, e=1.4 * life[live])

    f0 = pulse(t, -0.05, 0.05, 0.34)
    fx.set("flash", gain=1.1 * f0)
    fx.plane((0, 0, 0.9), 3.4, "flash")
