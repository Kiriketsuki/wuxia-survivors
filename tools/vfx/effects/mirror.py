"""Mirror Moon. A bronze mirror with the full moon in it rises, cracks and bursts into shards."""
import numpy as np
from wx import *

META = dict(id="mirror", size=(320, 320), frames=26, fps=30, view="tilt", span=5.7, palette="moon",
            anchor=(0.5, 0.4), blur=1, bloom=0.45)

R = 1.12          # Radius of the moon face. The bronze frame reaches R * RIM.
RIM = 1.24
HIT = (-0.38, 0.42)  # The crack starts here, in units of R.
BURST = 0.30


def m_mirror(n: Shader) -> None:
    """uv is the place on the mirror. The whole part of e is the shard light, the rest is the edge distance."""
    u, v = n.uv()
    e = n.attr()
    shade = n.floor(e) * 0.1
    edge = n.fract(e)
    r = n.length(u, v)
    a = n.atan2(v, u)
    sea = n.noise(u * 1.25 + 3.7, v * 1.25, 1.3, detail=5, rough=0.55, distort=0.5)
    fine = n.noise(u * 5.0, v * 5.0, 4.0, detail=5, rough=0.65)
    maria = n.smooth(0.47, 0.60, sea)
    pits = n.smooth(0.10, 0.0, n.abs(n.voronoi(u, v, 0.0, scale=3.6) - 0.24)) * 0.12
    face = 0.44 - maria * 0.27 + (fine - 0.5) * 0.34 + pits + (r ** 6.0) * 0.55
    sweep = n.param("sweep", -3.0)
    face = face + n.exp(-(((u + v * 0.55 - sweep) * 4.0) ** 2.0)) * 0.7
    # The frame holds a wave scroll between two bright lips.
    k = (r - 1.0) / (RIM - 1.0)
    stud = n.exp(-(((k - 0.48 - 0.17 * n.sin(a * 26.0)) * 7.5) ** 2.0))
    lips = n.exp(-(((k - 0.06) * 9.0) ** 2.0)) * 1.5 + n.exp(-(((k - 0.92) * 9.0) ** 2.0)) * 0.9
    frame_l = 0.05 + stud * 0.55 + lips
    on = n.smooth(1.0, 1.015, r)
    body = face * (1 - on) + frame_l * on
    # The crack net follows a front that leaves the strike point.
    dist = n.length(u - HIT[0], v - HIT[1]) + (sea - 0.5) * 0.3
    front = n.param("front", 0.0)
    seen = n.smooth(front, front - 0.12, dist)
    line = n.smooth(n.param("thin", 0.90), 0.99, edge) * seen * (0.25 + shade)
    dark = n.smooth(0.62, 0.90, edge) * seen
    glow = line * n.param("hot", 2.4)
    n.out(body=(body * (0.25 + shade) * (1 - dark * 0.55) + glow) * n.param("gain", 1.0), alpha=n.param("cover", 0.95))


def break_up(r: np.random.Generator) -> list:
    """Cut the disc like struck glass: rays from the strike, crossed by rings, so the shards are long and sharp."""
    hit = np.array(HIT)
    m = 17
    ang = TAU * (np.arange(m) + r.uniform(-0.36, 0.36, m)) / m
    rings = (0.10, 0.30, 0.58, 1.0)

    def reach(a: float) -> float:
        d = np.array([np.cos(a), np.sin(a)])
        b = hit @ d
        return float(-b + np.sqrt(b * b - hit @ hit + RIM * RIM))

    node = {}
    for i, a in enumerate(ang):
        for j, f in enumerate(rings):
            k = 1.0 if j == 3 else f * r.uniform(0.72, 1.35)
            aa = a + (0 if j == 3 else r.normal(0, 0.07))
            node[i, j] = hit + np.array([np.cos(aa), np.sin(aa)]) * reach(aa) * k
    out = []
    for i in range(m):
        q = (i + 1) % m
        out.append([hit, node[i, 0], node[q, 0]])
        for j in range(3):
            lo0, lo1, hi0, hi1 = node[i, j], node[q, j], node[i, j + 1], node[q, j + 1]
            rim = []
            if j == 2:  # The outer side follows the round frame.
                a0, a1 = np.arctan2(*hi0[::-1]), np.arctan2(*hi1[::-1])
                a1 = a0 + (a1 - a0) % TAU
                rim = [np.array([np.cos(a), np.sin(a)]) * RIM for a in np.linspace(a0, a1, 7)[1:-1]]
            pick = r.uniform()
            if pick < 0.42:
                out += [[lo0, hi0, *rim, hi1], [lo0, hi1, lo1]]
            elif pick < 0.8:
                out += [[lo0, hi0, lo1], [hi0, *rim, hi1, lo1]]
            else:
                out.append([lo0, hi0, *rim, hi1, lo1])
    return [np.array(c) for c in out]


def build(fx: Fx) -> None:
    fx.mat("mirror", m_mirror)
    fx.mat("cloud", "ink", su=1.4, sv=9, cover=0.9)
    fx.mat("wisp", "streak", su=1.6, sv=5, hot=0.3)
    fx.mat("line", "glow", soft=1.1)
    fx.mat("spark", "glow", soft=1.2)
    fx.mat("halo", "orb", soft=2.4, hot=0.0)
    fx.mat("flash", "orb", soft=4.0, hot=1.6)
    fx.mat("ring", "shock", rough=0.20, hot=1.0)
    fx.mat("blot", "mist", grain=1.8, gain=0.0, cover=0.85, lift=0.02, cut=0.34)
    fx.mat("mist", "mist", grain=2.4, gain=0.3)
    r = np.random.default_rng(12)
    fx.cells = break_up(r)
    m = len(fx.cells)
    fx.axis = r.normal(size=(m, 3)) * [1, 1, 0.5]
    fx.spin = r.uniform(3.5, 9, m) * r.choice([-1, 1], m)
    fx.out = r.uniform(0.65, 1.25, m)
    fx.fall = r.uniform(0.5, 1.3, m)
    fx.lag = r.uniform(0, 0.03, m)
    n = 90
    fx.a = r.uniform(0, TAU, n)
    fx.v = r.uniform(0.8, 2.1, n)
    fx.s0 = r.uniform(0.1, 1.2, n)
    fx.w = r.uniform(0.008, 0.026, n)
    # The main crack crosses the face from rim to rim.
    k = np.linspace(0, 1, 15)
    p = np.array([-1.0, 0.72])[None] * (1 - k[:, None]) + np.array([0.98, -0.75])[None] * k[:, None]
    fx.main = p + np.stack([r.normal(0, 0.075, 15), r.normal(0, 0.075, 15)], 1) * np.sin(PI * k)[:, None] ** 0.3


def screen(fx: Fx, p: np.ndarray, depth: float = 0.0) -> np.ndarray:
    """Place 2D screen points in the world, on a plane that faces the camera."""
    p = np.asarray(p, float)
    z = p[:, 2] if p.shape[1] > 2 else np.zeros(len(p))
    return p[:, :1] * np.array([[1.0, 0, 0]]) + p[:, 1:2] * fx.up[None] + (z + depth)[:, None] * fx.view[None]


def frame(fx: Fx, t: float, i: int) -> None:
    up = ease_out(remap(t, -0.03, 0.17), 2.6)
    boom = clamp((t - BURST) / (1 - BURST))
    whole = t < BURST
    cy = lerp(-0.9, 1.10, up) + 0.04 * np.sin(t * 9)
    size = R * lerp(0.35, 1.0, up)
    flip = np.sin(lerp(0.10, PI / 2, ease_out(remap(t, 0.0, 0.17), 1.5)))  # It turns its face to the viewer.

    # Ground contact: ink spill, cold pool of light, and one ring at the burst.
    fx.set("blot", r1=0.5 + 0.4 * up, cover=0.85 * (1 - ss(0.45, 0.98, t)), time=0.5 * t)
    fx.plane((0, 0, -0.05), 4.3, "blot")
    fx.plane((0, 0.0, 0.0), (3.4, 2.4), "halo", e=0.35 * up * (1 - ss(0.35, 0.9, t)))
    fx.set("mist", r0=0.3 + 0.5 * boom, r1=0.75 + 0.2 * boom, gain=0.5 * pulse(t, 0.0, 0.36, 0.95), time=0.8 * t)
    fx.plane((0, 0, 0.02), 4.6, "mist")
    if 0 < boom < 0.42:
        w = boom / 0.42
        fx.set("ring", radius=0.15 + 0.64 * ease_out(w, 2), width=0.26 * (1 - w) + 0.10, gain=1.4 * ss(0, 0.2, w) * (1 - w) ** 1.2)
        fx.plane((0, 0, 0.03), 4.9, "ring")

    # Halo behind the mirror.
    g = 0.45 * up * (1 - ss(BURST, BURST + 0.2, t))
    fx.dots(screen(fx, np.array([[0, cy]]), -1.5), np.array([4.3 * size]), "halo", e=g)

    # Ink cloud strokes cross behind and in front of the moon.
    s = np.linspace(0, 1, 50)
    gone = remap(t, BURST, 0.9)
    fx.set("cloud", erode=0.10 + 0.9 * gone + 0.6 * (1 - up), flow=0.6 * t)
    fx.set("wisp", erode=0.25 + 0.75 * gone, flow=0.8 * t, gain=0.8 * up * (1 - gone))
    for q, (x0, y, ln, w, dep) in enumerate(((-2.0, 0.55, 3.1, 0.62, -1.0), (-0.9, 1.75, 2.9, 0.42, -1.0), (-1.75, 0.28, 2.5, 0.36, 1.4),
                                             (0.1, 0.52, 2.0, 0.30, 1.4))):
        x = x0 + ln * s + (0.35 * t + 0.5 * boom * (1 if x0 > -1 else -1)) * (1 if q % 2 else -1)
        yy = y - 0.35 * (1 - up) + 0.10 * np.sin(s * 5 + q * 2) - 0.2 * boom
        p = screen(fx, np.stack([x, yy], 1), dep)
        fx.ribbon(p, w * np.sin(PI * s ** 0.8) ** 0.8, "cloud")
        fx.ribbon(p + fx.up * w * 0.28 + fx.view * 0.05, w * 0.35 * np.sin(PI * s), "wisp", e=0.8 * np.sin(PI * s))

    shards(fx, t, cy, size, flip, boom, whole)

    # The bright main crack leads the net.
    c = remap(t, 0.15, 0.25)
    if 0 < c and t < BURST + 0.02:
        k = np.linspace(0, c, 40)
        m = np.stack([np.interp(k, np.linspace(0, 1, 15), fx.main[:, q]) for q in (0, 1)], 1) * size + [0, cy]
        fx.set("line", gain=1.0)
        fx.ribbon(screen(fx, m, 1.7), 0.075 * np.sin(np.linspace(0.25, PI, 40)) ** 0.6 + 0.02, "line", e=2.6)
        fx.dots(screen(fx, m[-1:], 1.8), np.array([0.9]), "flash", e=1.0 - 0.6 * c)

    f = pulse(t, BURST - 0.05, BURST + 0.02, BURST + 0.24)
    if f > 0:
        fx.set("flash", gain=1.0)
        o = screen(fx, np.array([[HIT[0] * R * 0.4, cy + HIT[1] * R * 0.4]]), 2.0)
        fx.dots(o, np.array([2.6]), "flash", e=0.55 * f)
        for ln, w, q in ((3.6, 0.07, -0.45), (2.4, 0.05, 1.05)):
            d = np.array([[np.cos(q), np.sin(q)]]) * ln / 2
            fx.sparks(o + screen(fx, d * 0.35), screen(fx, d), "spark", length=ln * (0.5 + f / 2), width=w * f, e=3.0 * f)

    if boom > 0:
        life = clamp(1 - boom / (0.45 + 0.5 * fx.s0 / 1.2))
        go = fx.s0 * R * 0.8 + fx.v * (1 - np.exp(-4 * boom)) * 0.72
        d = np.stack([np.cos(fx.a), np.sin(fx.a)], 1)
        p = d * go[:, None] * [1, 0.85] + np.array([[0.0, 1.10 - 0.9 * boom ** 1.6]])
        tw = 0.5 + 0.5 * np.sin(fx.a * 40 + t * 40)
        fx.sparks(screen(fx, p, 2.0), screen(fx, d + [0, 0.0]), "spark", length=0.10 + 0.55 * fx.v * np.exp(-5 * boom) * 0.5,
                  width=fx.w * (0.4 + life), e=3.0 * life * tw)


def shards(fx: Fx, t: float, cy: float, size: float, flip: float, boom: float, whole: bool) -> None:
    """While the mirror is whole the shards lie edge to edge. After the burst each one flies alone."""
    fx.set("mirror", front=0 if t < 0.17 else 2.9 * ease_in(remap(t, 0.17, BURST), 1.4) + (3 if not whole else 0),
           sweep=remap(t, 0.02, 0.24, -2.2, 2.2), gain=1.0 + 0.9 * (1 - ss(0.0, 0.12, t)),
           hot=1.7 if whole else 1.2, thin=0.90 if whole else 0.80, cover=0.96)
    V, F, U, E, depth = [], [], [], [], []
    for q, c in enumerate(fx.cells):
        m = c.mean(0)
        b = clamp((boom - fx.lag[q]) / (1 - fx.lag[q]))
        local = np.vstack([m, c]) - m
        light = 0.62
        if b > 0:
            away = m - np.array(HIT) * 0.35
            dist = np.linalg.norm(away)
            away = away / (dist + 1e-6)
            push = (1 - np.exp(-3.6 * b)) * fx.out[q] * (0.60 + 0.22 * dist)
            life = 1 - ss(0.35 + 0.35 * fx.lag[q] / 0.03, 0.75 + 0.25 * fx.lag[q] / 0.03, b)
            ang = fx.spin[q] * (1 - np.exp(-2.2 * b)) * 0.8
            p = rot_axis(np.c_[local, 0 * local[:, 0]], fx.axis[q], ang) * life ** 0.7
            nrm = rot_axis(np.array([[0, 0, 1.0]]), fx.axis[q], ang)[0]
            light = 0.38 + 1.9 * abs(float(nrm @ np.array([0.45, 0.45, 0.77]))) ** 5
            light *= 0.4 + 0.6 * life
            base = m * R + away * push + np.array([0, -0.85 * fx.fall[q] * b ** 2])
            xy = p[:, :2] * R + base
            z = p[:, 2] * R + 0.8 * push * abs(nrm[0])
            if life <= 0.01:
                continue
        else:
            xy, z = (local + m) * size, 0 * local[:, 0]
        xy = xy * [flip, 1.0] + [0, cy if b <= 0 else 1.10]
        i0 = len(V)
        w = screen(fx, np.c_[xy, z])
        V += list(w)
        U += list(np.vstack([m, c]))
        k = np.floor(np.clip(light, 0, 2.4) * 10)
        E += [k + 0.01] + [k + 0.985] * len(c)
        L = len(c)
        F.append([(i0, i0 + 1 + j, i0 + 1 + (j + 1) % L) for j in range(L)])
        depth.append(z.mean())
    if V:
        order = np.argsort(depth)
        fx.mesh(V, [f for q in order for f in F[q]], "mirror", U, np.array(E))
