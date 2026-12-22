"""Drunken Gourd. A gourd bursts on the ground and a crown of wine leaps up."""
import numpy as np
from wx import *

META = dict(id="wine", size=(320, 320), frames=26, fps=30, view="tilt", span=5.8, palette="wine",
            anchor=(0.5, 0.4), blur=1, bloom=0.42)

HIT = 0.085  # The gourd meets the ground here.
PROFILE = [(0.0, -0.46), (0.09, -0.455), (0.17, -0.43), (0.235, -0.36), (0.265, -0.27), (0.262, -0.18), (0.225, -0.09),
           (0.155, -0.015), (0.108, 0.035), (0.100, 0.07), (0.118, 0.11), (0.152, 0.17), (0.160, 0.23), (0.140, 0.29),
           (0.095, 0.34), (0.055, 0.375), (0.042, 0.41), (0.055, 0.42), (0.05, 0.47), (0.0, 0.487)]
SIZE = 2.1


def light(n: Shader, power: float) -> tuple:
    """Key light from the upper left of the screen, plus one hard highlight. Both sides of a sheet are lit."""
    nx, ny, nz = n.nrm()
    d = n.clamp(nx * -0.50 + ny * 0.05 + nz * 0.86)
    spec = n.clamp(n.abs(nx * -0.38 + ny * -0.42 + nz * 0.82)) ** power
    return d, spec


def m_shell(n: Shader) -> None:
    d, spec = light(n, 30.0)
    n.out(body=(0.07 + (d ** 1.4) * 0.95 + (n.rim(0.35) ** 2.0) * 0.35 + spec * 1.8) * n.attr() * n.param("gain", 1.0), opaque=True)


def m_cord(n: Shader) -> None:
    d, spec = light(n, 12.0)
    n.out(body=0.16 + d * 0.30, opaque=True)


def m_liquid(n: Shader) -> None:
    """Dark wine with bright folds. v runs up the sheet and e is the light left in it."""
    u, v = n.uv()
    x, y, z = n.pos()
    d, spec = light(n, 34.0)
    e = n.attr()
    a = n.noise(n.cos(u * TAU) * 7.0, n.sin(u * TAU) * 7.0, v * 0.9 - n.param("flow", 0.0), detail=4, rough=0.55, distort=0.4)
    vein = n.smooth(0.034, 0.0, n.abs(a - 0.5)) * 0.9 + n.smooth(0.022, 0.0, n.abs(a - 0.38)) * 0.6
    edge = n.rim(0.35) ** 2.5
    lip = n.smooth(0.90, 1.0, v)
    # The sheet tears into holes as it falls. The rim strands go last, as in a real splash.
    er = n.param("tear", 0.0)
    hole = n.noise(x * 1.9, y * 1.9, z * 1.5, detail=3, rough=0.55) * 0.75 + n.smooth(0.45, 0.62, a) * 0.22 + (1 - v) * 0.12
    k = n.smooth(er * 1.1 - 0.02, er * 1.1 + 0.02, hole)
    torn = n.smooth(er * 1.1 + 0.09, er * 1.1 + 0.02, hole) * n.smooth(0.0, 0.2, er)
    n.out(body=(0.09 + (d ** 3.0) * 0.20 + v * 0.10 + (vein * (0.20 + v * 0.65) + edge * 0.7 + lip * 1.9 + spec * 2.2 + torn * 0.8)
                * n.param("shine", 1.0)) * e, alpha=k)
    n.mat.surface_render_method = "DITHERED"  # This writes depth, so the far wall stays behind the near wall.


def m_drop(n: Shader) -> None:
    d, spec = light(n, 14.0)
    n.out(body=(0.22 + d * 0.28 + (n.rim(0.4) ** 1.8) * 0.8 + spec * 2.8) * n.attr(), opaque=True)


def m_puddle(n: Shader) -> None:
    """A dark pool with a bright meniscus, rolling rings and broken reflections."""
    u, v = n.uv()
    x, y = u * 2 - 1, v * 2 - 1
    r = n.length(x, y)
    a = n.atan2(y, x)
    lobe = n.noise(n.cos(a) * 1.25, n.sin(a) * 1.25, 2.0, detail=0, rough=0.4)
    fine = n.noise(x * 4.0, y * 4.0, 6.0, detail=2)
    rr = r * (1.0 + (lobe - 0.5) * 0.8) + (fine - 0.5) * 0.02
    rad = n.param("radius", 0.5)
    ins = n.smooth(rad, rad - 0.022, rr)
    dry = n.param("dry", 0.0)
    keep = n.smooth(dry * 1.3 - 0.12, dry * 1.3 + 0.04, fine * 0.7 + 0.35 * (1 - r))
    men = n.exp(-(((rr - rad + 0.030) * 60.0) ** 2.0))
    t = n.param("time", 0.0)
    ring = n.sin((rr - t) * 42.0 + (fine - 0.5) * 1.6) * 0.5 + 0.5
    ring = (ring ** 5.0) * n.smooth(rad, rad * 0.35, rr) * n.param("ripple", 1.0)
    sky = n.noise(x * 2.0 + t * 0.4, y * 5.5, 1.0, detail=3, distort=0.8)
    glint = n.smooth(0.56, 0.66, sky) * n.smooth(0.74, 0.66, sky)
    side = n.clamp(0.15 + n.abs(y * 0.9 - x * 0.7) + (fine - 0.5) * 0.8)
    n.out(body=(0.10 + 0.12 * fine + ring * 0.42 + glint * 0.65 + men * (0.25 + 2.0 * side * side)) * n.param("gain", 1.0),
          alpha=n.clamp(ins * keep * n.param("cover", 0.92)))


def drops(fx: Fx, pos: np.ndarray, vel: np.ndarray, size: np.ndarray, mat: str, e: np.ndarray | float = 1.0,
          stretch: float = 1.8) -> None:
    """Teardrops in one mesh. The point trails behind the round head."""
    if len(pos) == 0:
        return
    nu, nv = 10, 8
    a, b = np.linspace(0, TAU, nu, endpoint=False), np.linspace(0, PI, nv)
    V, F = [], []
    for p, d, s in zip(np.asarray(pos, float), np.asarray(vel, float), size):
        sp = np.linalg.norm(d)
        d = d / (sp + 1e-9)
        x = np.cross(d, [0.13, 0.9, 0.2])
        x /= np.linalg.norm(x) + 1e-9
        y = np.cross(d, x)
        i0 = len(V)
        for q in b:
            c = np.cos(q)
            r = np.sin(q) * ((0.5 + 0.5 * c) ** 0.45 if c < 0 else 0.92)
            V += [p + s * (d * c * (1.0 if c > 0 else 1 + (stretch - 1) * min(1, sp / 3)) + (x * np.cos(k) + y * np.sin(k)) * r) for k in a]
        F += [(i0 + j * nu + k, i0 + j * nu + (k + 1) % nu, i0 + (j + 1) * nu + (k + 1) % nu, i0 + (j + 1) * nu + k)
              for j in range(nv - 1) for k in range(nu)]
    fx.mesh(V, F, mat, None, np.repeat(np.broadcast_to(e, (len(pos),)), nu * nv), smooth=True)


def build(fx: Fx) -> None:
    fx.mat("shell", m_shell)
    fx.mat("cord", m_cord)
    fx.mat("liquid", m_liquid)
    fx.mat("drop", m_drop)
    fx.mat("puddle", m_puddle)
    fx.mat("ink", "ink", su=1.6, sv=11, cover=0.92)
    fx.mat("mist", "mist", grain=2.2, gain=0.3)
    fx.mat("flash", "orb", soft=3.0, hot=1.0)
    fx.mat("spark", "glow", soft=1.2)
    fx.mat("core", "orb", soft=2.2, hot=0.0)
    fx.mat("ring", "shock", rough=0.16, hot=1.1)
    r = np.random.default_rng(17)
    m = 13
    fx.fa = TAU * (np.arange(m) + r.uniform(-0.28, 0.28, m)) / m  # Angles of the crown fingers.
    fx.fh = r.uniform(0.62, 1.12, m)
    fx.fw = r.uniform(0.10, 0.16, m)
    fx.lean = r.uniform(0.8, 1.25, m)
    n = 95
    fx.da = np.where(np.arange(n) < 52, fx.fa[np.arange(n) % m] + r.normal(0, 0.06, n), r.uniform(0, TAU, n))
    fx.dv = r.uniform(1.5, 4.3, n)
    fx.dz = r.uniform(6.0, 14.0, n)
    fx.db = r.uniform(0.0, 0.13, n)
    fx.ds = 0.026 + 0.105 * r.uniform(0, 1, n) ** 2.6
    k = 20
    fx.sa, fx.sv, fx.sz = r.uniform(0, TAU, k), r.uniform(1.5, 4.2, k), r.uniform(5.0, 10.5, k)
    fx.sx, fx.sw = r.normal(size=(k, 3)), r.uniform(8, 20, k)
    fx.pick = r.uniform(size=(k, 2))
    fx.ink = [(r.uniform(0, TAU), 1.2 + 1.5 * r.uniform() ** 1.6, r.uniform(0.08, 0.40)) for _ in range(19)]


def ballistic(t: np.ndarray, r0: float, v: np.ndarray, vz: np.ndarray, a: np.ndarray, g: float = 30.0) -> tuple:
    """Position and velocity. One unit of t is about 0.87 seconds, so g is higher than on Earth to stay snappy."""
    r = r0 + v * t * 0.62
    z = 0.12 + vz * t - g * t * t / 2
    p = np.stack([r * np.cos(a), r * np.sin(a), z], -1)
    d = np.stack([v * 0.62 * np.cos(a), v * 0.62 * np.sin(a), vz - g * t], -1)
    return p, d


def crown(fx: Fx, t: float) -> None:
    """The splash crown is one thin sheet. Its rim grows fingers, and gravity folds it outwards and down."""
    q = remap(t, HIT, 0.66)
    if not 0 < q < 1:
        return
    na, nv = 180, 22
    a = np.linspace(0, TAU, na, endpoint=False)
    dist = np.abs((a[:, None] - fx.fa[None] + PI) % TAU - PI)
    tip = (np.exp(-(dist / fx.fw[None]) ** 1.7) * fx.fh[None]).max(1)
    lean = 1 + 0.22 * np.sin(a * 2 + 1.0) + 0.12 * np.sin(a * 3)
    up = 4 * (q ** 0.55) * (1 - q ** 0.55)  # Fast up, slower down.
    wall = 1.35 * up * lean
    finger = 1.95 * tip * up ** 0.8 * ss(0.03, 0.2, q)
    H = wall + finger
    v = np.linspace(0, 1, nv)[None]
    rb = 0.30 + 0.95 * ease_out(q, 1.8)
    flare = (0.38 + 0.42 * ss(0, 0.6, q)) * (1 - 0.6 * ss(0.6, 1, q)) * (0.55 + 0.5 * tip)[:, None] * v ** 1.7
    curl = 0.35 * q ** 1.5 * v ** 4
    fold = 0.045 * np.sin(a * 13 + 2)[:, None] * v * (1 - v * 0.5) + 0.06 * (fbm(np.cos(a) * 3, np.sin(a) * 3, q * 1.5, seed=5)[:, None] - 0.5) * v
    r = rb * (1 - 0.12 * np.sin(PI * v)) + flare + curl + fold
    z = H[:, None] * (v ** 0.85) * (1 - 0.30 * curl)
    V = np.stack([r * np.cos(a)[:, None], r * np.sin(a)[:, None], z], -1).reshape(-1, 3)
    uv = np.stack([np.repeat(a / TAU, nv), np.tile(v[0], na)], 1)
    fx.set("liquid", flow=1.6 * q, shine=1.0, tear=0.62 * ss(0.34, 0.95, q))
    fx.mesh(V, fx._grid(na, nv, closed=True), "liquid", uv, np.repeat(0.85 + 0.35 * tip, nv), smooth=True)
    # Round beads sit on the finger tips until they break free.
    j = np.array([int(round(x % TAU / TAU * na)) % na for x in fx.fa])
    G = V.reshape(na, nv, 3)[j, -1]
    d = G - V.reshape(na, nv, 3)[j, -4]
    drops(fx, G, d * 6, (0.075 + 0.05 * fx.fw / 0.16) * (1 - ss(0.45, 0.75, q)) + 0.004, "drop", 1.0, 1.5)


def frame(fx: Fx, t: float, i: int) -> None:
    b = clamp((t - HIT) / (1 - HIT))

    # Ink splats thrown by the hit lie under the wine.
    fx.set("ink", erode=0.24 + 0.80 * ss(0.30, 1.0, b))
    s = np.linspace(0, 1, 24)
    if b > 0:
        for a, ln, w in fx.ink:
            R = ln * ease_out(remap(b, 0.0, 0.22), 2.2)
            rr = lerp(0.2, R, s)
            fx.ribbon(np.stack([rr * np.cos(a + 0.12 * s), rr * np.sin(a + 0.12 * s), 0 * s + 0.01], 1),
                      w * np.sin(PI * s ** 1.5) ** 0.7, "ink")

        fx.set("puddle", radius=0.06 + 0.60 * ease_out(remap(b, 0.0, 0.6), 2.0), time=0.9 * b, dry=0.12 + 0.50 * remap(b, 0.45, 1.0), cover=0.92 * (1 - ss(0.62, 0.98, b)),
               ripple=1.0 * (1 - ss(0.5, 0.95, b)), gain=1.0)
        fx.plane((0, 0, 0.02), 5.4, "puddle", rot=0.4)

        w = remap(b, 0.0, 0.34)
        if 0 < w < 1:
            fx.set("ring", radius=0.15 + 0.70 * ease_out(w, 2), width=0.20, gain=1.0 * (1 - w) ** 1.3)
            fx.plane((0, 0, 0.03), 5.2, "ring")
        # A warm vapour of spirits hangs over the pool.
        fx.set("mist", r0=0.0, r1=0.55 + 0.35 * b, gain=0.34 * pulse(b, 0.02, 0.3, 0.9), time=1.1 * t)
        fx.plane(fx.up * (0.55 + 0.9 * b) + fx.view * 1.6, (4.2, 3.6), "mist", face=True)

    # The gourd dives in, and one frame later it is only shards.
    if b <= 0:
        k = t / HIT
        z = lerp(1.9, 0.62, k)
        rot = (-0.95, 0.55 - 0.35 * k, 0.10)  # It faces the camera, so both bulbs show.
        fx.lathe(np.array(PROFILE) * SIZE, "shell", seg=48, loc=(0.12 * (1 - k), 0, z), rot=rot)
        import mathutils
        M = np.array(mathutils.Euler(rot).to_matrix())
        c = np.linspace(0, TAU * 2, 50)
        wrap = np.stack([0.118 * np.cos(c), 0.118 * np.sin(c), 0.035 + 0.05 * c / c[-1]], 1) * SIZE
        fx.tube(wrap @ M.T + [0.12 * (1 - k), 0, z], 0.045, "cord", seg=8)
        for g in (1, -1):
            tail = np.stack([0.11 + 0.24 * s, 0 * s, 0.06 + (0.24 + 0.10 * g) * s ** 0.8 + 0.03 * np.sin(6 * s + g)], 1) * SIZE
            fx.tube(tail @ M.T * [1, 1, 1] + [0.12 * (1 - k), 0, z], 0.034, "cord", seg=8)
        q = np.linspace(0, 1, 12)
        for x in (-0.45, -0.15, 0.2, 0.5):
            fx.ribbon(np.stack([0 * q + x, 0 * q, z + 0.4 + 1.7 * q], 1), 0.035, "spark", e=1.2 * (1 - q) * k)
        return

    # Light burns inside the crown and shines through the sheet.
    fx.dots(np.array([[0, 0.15, 0.9]]), np.array([4.0]), "core", e=0.62 * pulse(b, 0.0, 0.14, 0.62))
    crown(fx, t)

    live = b - fx.db
    p, d = ballistic(np.maximum(live, 0), 0.55, fx.dv, fx.dz, fx.da)
    on = (live > 0) & (p[:, 2] > 0.02)
    drops(fx, p[on], d[on], fx.ds[on] * (1 - 0.35 * b) * (1 - ss(0.8, 1.0, b)), "drop", 1.0, 2.2)
    # A drop that lands leaves one small bright ring.
    land = 0.12 + fx.dz / 15.0
    since = live - land * 0.98
    hit = (since > 0) & (since < 0.12) & (fx.ds > 0.045) & (b < 0.8)
    for j in np.nonzero(hit)[0]:
        k = since[j] / 0.12
        r = 0.55 + fx.dv[j] * land[j] * 0.62
        fx.arc(0.06 + 0.26 * k, 0, TAU, 0.05, "spark", e=0.8 * (1 - k), z=0.04, n=28, center=(r * np.cos(fx.da[j]), r * np.sin(fx.da[j])), bias=0.5)

    shell(fx, b)

    f = pulse(b, -0.06, 0.015, 0.20)
    if f > 0:
        fx.set("flash", gain=1.0 * f)
        fx.dots(np.array([[0, -0.4, 0.8]]), np.array([3.2]), "flash", e=1.0)
        a = fx.da[:40]
        o = np.stack([np.cos(a), np.sin(a) * 0.9, 0.3 + fx.dz[:40] / 9], 1)
        fx.sparks(o * (0.5 + 5.0 * b), o, "spark", length=0.5 + fx.dv[:40] * 0.16, width=0.022, e=2.6 * f)


def shell(fx: Fx, b: float) -> None:
    """Curved plates of the broken gourd fly out and spin."""
    if b > 0.6:
        return
    P = np.array(PROFILE[1:17]) * SIZE
    shrink = 1 - ss(0.35, 0.6, b)
    V, F, _E = [], [], []
    for q in range(len(fx.sa)):
        n0 = int(fx.pick[q, 0] * 11)
        a0 = fx.pick[q, 1] * TAU
        th = np.linspace(a0, a0 + 0.55 + 0.5 * fx.pick[q, 0], 6)
        rows = P[n0:n0 + 4]
        g = np.stack([rows[:, 0][:, None] * np.cos(th), rows[:, 0][:, None] * np.sin(th), np.repeat(rows[:, 1][:, None], 6, 1)], -1).copy()
        g[0, ::2] += (g[1, ::2] - g[0, ::2]) * 0.6  # Notches make the broken edge jagged.
        g[-1, 1::2] += (g[-2, 1::2] - g[-1, 1::2]) * 0.6
        pts = g.reshape(-1, 3)
        pts = rot_axis(pts - pts.mean(0), fx.sx[q], fx.sw[q] * b + q) * shrink * 1.15
        p, _ = ballistic(np.array([b]), 0.25, fx.sv[q:q + 1], fx.sz[q:q + 1], fx.sa[q:q + 1])
        p = p[0]
        p[2] = max(p[2], 0.06)
        i0 = len(V)
        V += list(pts + p)
        F += [(i0 + r * 6 + c, i0 + r * 6 + c + 1, i0 + (r + 1) * 6 + c + 1, i0 + (r + 1) * 6 + c) for r in range(3) for c in range(5)]
    fx.mesh(V, F, "shell", None, 1.0, smooth=True)
