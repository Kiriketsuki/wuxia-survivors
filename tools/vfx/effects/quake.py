"""Earthshaker. A stomp breaks the ground into slabs that ride one wave of molten light."""
import numpy as np
from wx import *
from effects.mountain import draw_cracks, draw_rocks, layer, m_burst, m_crack, m_puff, make_cracks, make_rocks

META = dict(id="quake", size=(448, 448), frames=26, fps=30, view="top", span=9, palette="earth",
            anchor=(0.5, 0.5), blur=2, bloom=0.45)

REACH = 3.75
PERSP = 0.13  # A fake lens. A point at height z moves away from the centre, so lifted slabs show their walls.


def cell(pts: np.ndarray, k: int) -> np.ndarray:
    """The Voronoi cell of point k as a convex polygon."""
    pol = [pts[k] + 1.5 * np.array(q) for q in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for j in np.argsort(np.hypot(*(pts - pts[k]).T))[1:16]:
        nrm, mid = pts[j] - pts[k], (pts[j] + pts[k]) / 2
        out = []
        for a, b in zip(pol, pol[1:] + pol[:1]):
            da, db = (a - mid) @ nrm, (b - mid) @ nrm
            if da <= 0:
                out.append(a)
            if da * db < 0:
                out.append(a + (b - a) * da / (da - db))
        pol = out
    return np.array(pol)


def make_slabs(r: np.random.Generator) -> list[dict]:
    """Broken ground. The pieces are large in the middle ring and small at the border."""
    pts = [np.array([0.1, 0.0])]
    for _ in range(4000):
        a, d = r.uniform(0, TAU), 4.6 * r.uniform(0, 1) ** 0.5
        p = np.array([math.cos(a), math.sin(a)]) * d
        if min(np.hypot(*(p - q)) for q in pts) > (0.92 if d < 2.6 else 0.66):
            pts.append(p)
    pts = np.array(pts)
    out = []
    for k, c in enumerate(pts):
        d = float(np.hypot(*c))
        if d > 3.45 or r.uniform() < 0.55 * ss(2.4, 3.3, d):
            continue
        pol = cell(pts, k)
        fine = []
        for a, b in zip(pol, np.roll(pol, -1, 0)):
            for q in np.linspace(0, 1, 5)[:-1]:
                m = a + (b - a) * q
                fine.append(m + (np.array([vnoise(m[0] * 4 + 50, m[1] * 4 + 50, seed=s) for s in (1, 2)]) - 0.5) * 0.22)
        p = np.array(fine)
        c = p.mean(0)
        a = math.atan2(c[1], c[0]) + PI / 2 + r.normal(0, 0.45)
        out.append(dict(c=c, p=p - c, d=d, axis=(math.cos(a), math.sin(a), 0), tip=r.uniform(0.45, 0.95), up=r.uniform(0.6, 1.25)))
    return sorted(out, key=lambda q: -q["d"])


def m_stone(n: Shader) -> None:
    """Broken rock. v is 0 on the broken edge and 1 in the middle. u above 1.5 marks a side wall."""
    u, v = n.uv()
    x, y, z = n.pos()
    nx, ny, nz = n.nrm()
    s = n.noise(x * 1.8, y * 1.8, 1.0, detail=7, rough=0.7)
    s2 = n.noise(x * 1.8 - 0.05, y * 1.8 + 0.06, 1.0, detail=7, rough=0.7)
    lam = n.clamp(nx * -0.85 + ny * 0.85 + nz * 0.42)
    grit = n.clamp((s - s2) * 5.0 + 0.5)
    heat = n.param("heat", 1.0)
    side = n.gt(u, 1.5)
    lip = n.smooth(0.20, 0.0, v) * (1 - side)
    chip = n.smooth(0.10, 0.03, v) * n.clamp(lam * 1.6)
    top = lam * (0.25 + grit * 0.9) * 0.42 + chip * 0.5
    e = n.attr()
    n.out(body=top * (1 - side) + side * 0.12, alpha=n.clamp(e * 1.2) * n.param("cover", 0.96),
          glow=(lip * 0.55 * heat * (0.4 + s) + side * ((1 - v) ** 1.8) * 0.85 * n.smooth(0.25, 0.65, s) * heat) * e)


def m_magma(n: Shader) -> None:
    """Light under the slabs. front is the radius of the wave."""
    x, y, z = n.pos()
    r = n.length(x, y)
    s = n.noise(x * 1.6, y * 1.6, 5.0, detail=5, rough=0.65, distort=0.6)
    fr = n.param("front", 1.0)
    w = n.smooth(fr + 0.1, fr - 0.5, r + (s - 0.5) * 1.3)
    heat = n.param("heat", 1.0)
    n.out(glow=w * (n.smooth(0.35, 0.7, s) * 0.75 + 0.12) * heat * n.smooth(3.5, 2.6, r + (s - 0.5) * 1.5), alpha=n.clamp(w * n.smooth(3.9, 3.0, r + (s - 0.5) * 1.8) * n.param("cover", 0.8)))


def m_front(n: Shader) -> None:
    """The wave front as torn tongues of light and grit, not as a clean ring."""
    x, y, z = n.pos()
    r, a = n.length(x, y), n.atan2(y, x)
    fr = n.param("front", 1.0)
    big = n.noise(n.cos(a) * 1.8, n.sin(a) * 1.8, 2.0, detail=2)
    tongue = n.noise(n.cos(a) * 9.0, n.sin(a) * 9.0, r * 0.35, detail=4, rough=0.65)
    d = r - fr - (tongue - 0.5) * 1.9 - (big - 0.5) * 1.2
    k = n.smooth(0.12, -0.10, d) * n.smooth(4.05, 3.7, r) * n.smooth(-1.3, 0.05, d)
    fib = n.noise(n.cos(a) * 24.0, n.sin(a) * 24.0, r * 0.8, detail=3)
    n.out(glow=(k * n.smooth(0.35, 0.7, fib) * 1.0 + n.smooth(-0.22, 0.0, d) * n.smooth(0.08, 0.0, d) * n.smooth(0.42, 0.62, fib) * 1.4) * n.param("gain", 1.0))


def build(fx: Fx) -> None:
    fx.mat("stone", m_stone)
    fx.mat("magma", m_magma)
    fx.mat("crack", m_crack, hot=2.4)
    fx.mat("puff", m_puff, grain=1.0)
    fx.mat("burst", m_burst)
    fx.mat("front", m_front)
    fx.mat("spark", "glow", soft=1.2)
    fx.mat("orb", "orb", soft=2.5, hot=1.5)
    fx.mat("rock", "solid", lit=0.55, dark=0.03, rim=0.3)
    r = np.random.default_rng(21)
    fx.slabs = make_slabs(r)
    fx.cracks = make_cracks(r, 12, 0.04, 4.2, jag=0.24, branch=3)
    n = 96
    fx.pa = np.linspace(0, TAU, n, endpoint=False) + r.normal(0, 0.03, n)
    fx.pr, fx.ps, fx.pe = r.uniform(0.84, 1.03, n), r.uniform(1.0, 2.0, n), r.uniform(0.7, 1.0, n)
    n = 60
    fx.rocks = make_rocks(r, n)
    fx.ra, fx.rd = r.uniform(0, TAU, n), r.uniform(0.3, 3.3, n)
    fx.rs, fx.rv, fx.rw = 0.05 + 0.16 * r.uniform(0, 1, n) ** 2, r.uniform(0.3, 1.5, n), r.uniform(-9, 9, n)
    n = 150
    fx.sa, fx.sd = r.uniform(0, TAU, n), r.uniform(0.2, 3.6, n)
    fx.sv, fx.sl = r.uniform(0.4, 1.8, n), 0.08 + 0.5 * r.uniform(0, 1, n) ** 3
    fx.sw = 0.010 + 0.022 * r.uniform(0, 1, n) ** 2


def draw_slab(fx: Fx, q: dict, lift: float, e: float) -> None:
    m = len(q["p"])
    k = 0.95 - 0.05 * min(1.0, lift * 2)
    top = np.column_stack([q["p"] * k, np.zeros(m)])
    inner, bot = top * 0.84 + np.array([0, 0, 0.05]), top * 0.9 + np.array([0, 0, -0.55])
    v = np.concatenate([[[0, 0, 0.05]], inner, top, top, bot])
    v = rot_axis(v, q["axis"], q["tip"] * lift)
    v[:, 2] += lift * q["up"] * 1.5
    v[:, :2] = (v[:, :2] + q["c"]) * (1 + PERSP * np.maximum(v[:, 2:], -0.5 * min(1.0, lift * 4)))
    j = np.arange(m)
    j2 = (j + 1) % m
    wall = [(1 + 2 * m + a, 1 + 3 * m + a, 1 + 3 * m + b, 1 + 2 * m + b) for a, b in zip(j, j2)]
    face = [(0, 1 + a, 1 + b) for a, b in zip(j, j2)] + [(1 + a, 1 + m + a, 1 + m + b, 1 + b) for a, b in zip(j, j2)]
    uv = np.concatenate([[[0, 1]], np.tile([0, 0.3], (m, 1)), np.tile([0, 0.0], (m, 1)), np.tile([2, 1.0], (m, 1)), np.tile([2, 0.0], (m, 1))])
    z = 0.3 + lift
    if lift > 0.03:
        w = fx.mesh(v, wall, "stone", uv, e)
        layer(fx, w, z - 0.02)
    layer(fx, fx.mesh(v, face, "stone", uv, e), z)


def frame(fx: Fx, t: float, i: int) -> None:
    fr = ease_out(remap(t, 0.0, 0.40), 2.0)
    front = 0.3 + (REACH + 0.2) * fr
    cool = remap(t, 0.12, 0.95)

    # The crack net runs ahead of the slabs and cools last.
    fx.set("crack", gain=1.0, cover=0.95 * (1 - ss(0.72, 1.0, t)))
    glow = 1.7 * (1 - cool) ** 1.7 + 0.03 * (1 - ss(0.8, 1.0, t))
    layer(fx, draw_cracks(fx, fx.cracks, 1.15 * ease_out(remap(t, -0.04, 0.17), 1.8), 0.27, "crack", glow), -2)

    heat = (1 - ss(0.25, 0.62, t))
    if heat > 0:
        fx.set("magma", front=front - 0.15, heat=1.15 * heat, cover=0.85 * heat)
        layer(fx, fx.plane((0, 0, 0), 8.6, "magma"), -3)

    # Each slab jumps when the wave passes below it, tilts away from the centre and falls back.
    fx.set("stone", heat=1.3 * (1 - ss(0.2, 0.7, t)))
    for q in fx.slabs:
        born = 0.40 * (1 - (1 - clamp((q["d"] - 0.3) / (REACH + 0.2))) ** 0.5)
        age = t - born
        if age <= 0:
            continue
        lift = float(ss(0, 0.06, age) * (1 - ss(0.07, 0.25, age)))
        # A dropped slab bounces once. This gives it weight.
        lift = lift * 0.95 + 0.14 * float(pulse(age, 0.24, 0.28, 0.33))
        e = float(ss(0, 0.025, age) * (1 - ss(0.42, 0.66, age + 0.10 * q["up"])))
        if e > 0.01:
            draw_slab(fx, q, lift, e)

    # Dust rolls in front of the wave, dark, with light on its inner side.
    k = remap(t, 0.02, 0.85)
    R = front * 0.92 + 0.45 * k
    e = clamp(1.25 - 0.8 * k) * fx.pe * ss(0.0, 0.05, k)
    p = np.stack([np.cos(fx.pa) * R * fx.pr, np.sin(fx.pa) * R * fx.pr, 0 * R * fx.pr], 1)
    fx.set("puff", time=2.0 * k, cover=0.85 * (1 - ss(0.6, 1, k)), lift=0.30 * (1 - 0.5 * k), gain=0.0)
    layer(fx, fx.dots(p, fx.ps * (0.55 + 0.75 * ease_out(k, 2)), "puff", e=e), 3)

    # The wave front.
    g = pulse(t, -0.02, 0.10, 0.46)
    if g > 0:
        fx.set("front", front=min(front + 0.15, 3.55), gain=1.5 * g)
        layer(fx, fx.plane((0, 0, 0), 8.8, "front"), 2.5)

    # Rubble hops off the ground. It grows as it comes nearer to the camera.
    born = 0.30 * fx.rd / REACH
    ag = t - born
    T = clamp(ag / 0.34)
    h = 4 * T * (1 - T)
    rr = np.minimum(fx.rd + fx.rv * T, 3.4)
    pos = np.stack([np.cos(fx.ra) * rr, np.sin(fx.ra) * rr, 4.0 + h], 1)
    draw_rocks(fx, fx.rocks, pos, fx.rs * (1 + 0.9 * h) * (ag > 0) * (1 - ss(0.85, 1.0, T)), fx.rw * T, "rock")

    born = 0.28 * fx.sd / REACH
    ag = t - born
    lf = clamp(1 - ag / 0.42) * (ag > 0)
    q = lf > 0
    if q.any():
        rr = fx.sd[q] + fx.sv[q] * ease_out(ag[q] * 2.4, 2.2)
        d = np.stack([np.cos(fx.sa[q]), np.sin(fx.sa[q]), 0 * rr], 1)
        layer(fx, fx.sparks(d * np.minimum(rr, 4.1)[:, None], d, "spark", fx.sl[q] * (0.3 + lf[q]), fx.sw[q] * (0.3 + lf[q]), 3.2 * lf[q]), 5)

    f = pulse(t, -0.03, 0.03, 0.22)
    if f > 0:
        fx.set("burst", radius=0.5 + 0.5 * fr, gain=2.6 * f, flow=t)
        layer(fx, fx.plane((0, 0, 0), 7.5, "burst"), 4)
        fx.set("orb", gain=0.9 * f)
        layer(fx, fx.plane((0, 0, 0), 3.0, "orb"), 5)
