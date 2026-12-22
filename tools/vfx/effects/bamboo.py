"""Bamboo Spears. Nine cut culms burst from the ground, glow, then split into splinters."""
from __future__ import annotations

import numpy as np
from wx import *

META = dict(id="bamboo", size=(320, 384), frames=28, fps=32, view="tilt", span=6.1, palette="wood",
            anchor=(0.5, 0.22), blur=2, bloom=0.42)

NODE = 0.92  # The distance between two bamboo joints.
SPLIT = 0.50  # The culms break at this time.
# base x, base y, length, lean angle to the side, lean to the back, radius, start time
CULMS = ((0.05, 0.25, 6.3, 0.04, 0.02, 0.215, 0.00), (-0.55, 0.10, 5.3, -0.13, 0.0, 0.185, 0.03),
         (0.62, 0.15, 5.6, 0.15, 0.0, 0.19, 0.045), (-1.05, -0.05, 4.3, -0.26, -0.03, 0.165, 0.075),
         (1.15, -0.10, 4.2, 0.28, -0.04, 0.165, 0.09), (-0.25, -0.45, 4.0, -0.07, -0.10, 0.18, 0.06),
         (0.42, -0.55, 3.4, 0.12, -0.12, 0.165, 0.11), (-0.80, -0.62, 2.7, -0.24, -0.16, 0.145, 0.13),
         (1.00, -0.70, 2.5, 0.30, -0.18, 0.14, 0.14))


def m_culm(n: Shader) -> None:
    """Glossy cane. uv.u is the length in units, so joints stay fixed to the cane."""
    u, v = n.uv()
    nx, ny, nz = n.nrm()
    seed, hot = n.param("seed", 0.0), n.param("hot", 0.0)
    q = u / NODE + 0.5
    d = (n.fract(q) - 0.5) * NODE
    n.abs(d)
    fibre = n.noise(u * 0.9, v * 46, seed, detail=3, rough=0.6)
    wash = n.noise(u * 1.6, v * 3, seed + 5, detail=4)
    side = n.clamp(nx * -0.75 + nz * 0.35 + 0.42)
    tone = 0.03 + (side ** 2.0) * 0.66 * (0.55 + 0.9 * wash)
    tone = tone * (0.7 + 0.6 * fibre)
    gloss = n.smooth(0.55, 0.70, nx * -1.0) * n.smooth(0.92, 0.78, nx * -1.0) * n.smooth(0.35, 0.6, wash) * 0.9
    dark = n.smooth(0.03, 0.10, n.abs(d + 0.05))  # An ink line under each joint.
    ring = n.smooth(0.045, 0.015, n.abs(d - 0.015)) * (0.35 + side)
    rim = (n.rim(0.35) ** 3.0) * 1.1
    crack = n.smooth(0.62, 0.72, n.noise(u * 0.55, v * 13, seed + 9, detail=3, rough=0.7))
    n.out(body=((tone + gloss) * dark + ring * 1.0 + rim * n.smooth(0.0, 0.3, nx + 0.4)
                + hot * (crack * 5.0 + rim * 0.6 + ring * 0.8)) * n.attr(), opaque=True)


def m_leaf(n: Shader) -> None:
    u, v = n.uv()
    c = n.abs(v * 2 - 1)
    lines = n.noise(u * 1.5, v * 16, 0, detail=2)
    mid = n.smooth(0.10, 0.03, c)
    lip = n.smooth(0.72, 0.95, c)
    lit = 0.10 + 0.38 * n.smooth(0.2, 0.9, v) * (0.6 + 0.8 * lines) + 0.25 * u
    n.out(body=(lit + mid * 0.45 + lip * 0.55) * n.attr(), alpha=n.smooth(0.0, 0.2, n.attr()) * 0.97)


def culm(fx: Fx, k: int, grow: float, hot: float) -> tuple[np.ndarray, np.ndarray]:
    """Draw one cane that slides out of the ground. Returns the base and the axis."""
    x, y, L, lean, back, rad, _ = CULMS[k]
    ax = np.array([math.sin(lean), math.sin(back), math.cos(lean) * math.cos(back)])
    ax /= np.linalg.norm(ax)
    base = np.array([x, y, 0.0])
    hid = (1 - grow) * L  # This much of the cane is still in the ground.
    body = np.arange(0, L - 0.55, 0.046)
    s = np.unique(np.concatenate([[hid], body[body > hid], [max(hid, L - 0.55)]]))
    seg = 16
    a = np.linspace(0, TAU, seg, endpoint=False)
    e1 = np.cross([0, 1.0, 0], ax)
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(ax, e1)
    d = (s / NODE + 0.5) % 1 - 0.5
    r = rad * (1 - 0.16 * s / L) * (1 + 0.16 * np.exp(-(d * NODE / 0.045) ** 2) - 0.03 * np.cos(d * TAU))
    ring = e1[None] * np.cos(a)[:, None] + e2[None] * np.sin(a)[:, None]
    ang = (a - (0.7 if k % 2 else 2.4) + PI) % TAU - PI
    vv = base + (s - hid)[:, None, None] * ax + ring[None] * r[:, None, None]
    # The last ring is cut on a slant, so the cane ends in a spear point.
    slant = 0.62 * rad / 0.18
    tip = base + (s[-1] - hid + slant * (0.5 + 0.5 * np.cos(ang)))[:, None] * ax + ring * r[-1] * (0.96 - 0.55 * (0.5 + 0.5 * np.cos(ang)) ** 2)[:, None]
    vv = np.concatenate([vv, tip[None]])
    uu = np.concatenate([np.repeat(s, seg), s[-1] + slant * (0.5 + 0.5 * np.cos(ang))])
    uv = np.stack([uu, np.tile(np.linspace(0, 1, seg), len(s) + 1)], 1)
    f = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j)
         for i in range(len(s)) for j in range(seg)]
    fx.set(f"culm{k}", hot=hot)
    ee = np.repeat(np.append(0.35 + 0.65 * ss(0, 1.3, s - hid), 1.0), seg)  # The foot sinks into shade.
    fx.mesh(vv.reshape(-1, 3), f, f"culm{k}", uv, ee, smooth=True)
    fx.mesh(tip + ax * 0.004, [tuple(range(seg))], "cut", e=1.0)
    return base - hid * ax, ax


def leaves(fx: Fx, root: np.ndarray, ang: Num, length: Num, curl: Num, e: Num, face_roll: Num) -> None:
    """Lance shaped blades in one mesh. ang is measured on the screen plane."""
    root = np.asarray(root, float).reshape(-1, 3)
    n, nu, nv = len(root), 9, 5
    ang, length, curl, e, face_roll = (np.broadcast_to(np.asarray(q, float), (n,)) for q in (ang, length, curl, e, face_roll))
    s = np.linspace(0, 1, nu)
    w = np.sin(s ** 0.62 * PI) ** 0.9 * 0.115
    v = np.linspace(-1, 1, nv)
    a = ang[:, None] + curl[:, None] * s[None]
    step = length[:, None] / (nu - 1)
    px = np.cumsum(np.cos(a) * step, 1) - np.cos(a[:, :1]) * step
    py = np.cumsum(np.sin(a) * step, 1) - np.sin(a[:, :1]) * step
    ox = (-np.sin(a) * w * length[:, None])[..., None] * v * np.cos(face_roll)[:, None, None]
    oy = (np.cos(a) * w * length[:, None])[..., None] * v * np.cos(face_roll)[:, None, None]
    X, Y = px[..., None] + ox, py[..., None] + oy
    vv = root[:, None, None] + X[..., None] * np.array([1.0, 0, 0]) + Y[..., None] * fx.up
    uv = np.stack([np.repeat(s, nv), np.tile(np.linspace(0, 1, nv), nu)], 1)
    g = np.array(Fx._grid(nu, nv))
    f = (g[None] + (np.arange(n) * nu * nv)[:, None, None]).reshape(-1, 4)
    fx.mesh(vv.reshape(-1, 3), f, "leaf", np.tile(uv, (n, 1)), np.repeat(e, nu * nv))


def build(fx: Fx) -> None:
    for k in range(9):
        fx.mat(f"culm{k}", m_culm, seed=k * 2.3)
    fx.mat("cut", "solid", lit=0.2, dark=1.1, rim=0.3)
    fx.mat("leaf", m_leaf)
    fx.mat("sliver", "solid", lit=1.1, dark=0.05, rim=0.5, lx=-0.8, ly=-0.2, lz=0.5)
    fx.mat("rock", "solid", lit=0.30, dark=0.02, rim=0.35)
    fx.mat("ink", "ink", su=1.4, sv=5, cover=0.9)
    fx.mat("line", "glow", soft=1.3)
    fx.mat("streak", "streak", su=1.5, sv=7, hot=0.8)
    fx.mat("ring", "shock", rough=0.14, hot=1.0)
    fx.mat("mist", "mist", grain=2.2, cover=0.5, lift=0.10, r0=0.2, r1=0.95)
    fx.mat("flash", "orb", soft=3.5, hot=0.4)
    r = fx.r = np.random.default_rng(5)
    # Slivers know which cane, height and side they come from.
    c, h, a = [], [], []
    for k, q in enumerate(CULMS):
        for z in np.arange(0.5, q[2], 0.95):
            for j in range(4):
                c.append(k), h.append(z + r.uniform(-.3, .3)), a.append(j * TAU / 4 + r.uniform(0, 1))
    fx.sc_, fx.sh_, fx.sa_ = np.array(c), np.array(h), np.array(a)
    n = len(c)
    fx.sv_ = r.uniform(0.5, 1.0, n)
    fx.sl_ = r.uniform(0.7, 1.7, n)
    fx.sr_ = r.normal(0, 0.8, (n, 3))
    m = 34
    fx.lx = np.stack([r.uniform(-0.9, 0.9, m), r.uniform(-0.6, 0.5, m), r.uniform(0.5, 4.5, m)], 1)
    fx.lv = np.stack([r.normal(0, 1.1, m), r.uniform(-0.6, 0.6, m), r.uniform(0.6, 3.2, m)], 1)
    fx.la, fx.ll, fx.lw = r.uniform(0, TAU, m), r.uniform(0.32, 0.62, m), r.uniform(-5, 5, m)
    fx.ga = np.linspace(0, TAU, 13, endpoint=False) + r.normal(0, 0.12, 13)
    fx.gl = r.uniform(1.0, 2.0, 13) * (1 - 0.28 * np.maximum(-np.sin(fx.ga), 0))
    fx.ra = r.uniform(0, TAU, 26)
    fx.rv = r.uniform(0.7, 2.0, 26)
    fx.rz = r.uniform(3.0, 7.5, 26)


def frame(fx: Fx, t: float, i: int) -> None:
    # Ground: ink splash, light cracks, a ring and dust.
    die = remap(t, 0.45, 0.98)
    g = ease_out(t / 0.16, 2.5)
    s = np.linspace(0, 1, 26)
    fx.set("ink", erode=0.08 + 0.95 * die)
    fx.set("streak", erode=0.1 + 0.85 * remap(t, 0.15, 0.7), gain=1.4)
    for k in range(13):
        a = fx.ga[k] + 0.12 * np.sin(s * 5 + k)
        rr = 0.15 + fx.gl[k] * s * g
        p = np.stack([rr * np.cos(a), rr * np.sin(a) - 0.1, 0 * s + 0.01], 1)
        fx.ribbon(p, 0.62 * np.sin(s ** 0.45 * PI) ** 0.8 + 0.01, "ink", normal=(0, 0, 1))
        if t < 0.72:
            fx.ribbon(p * [0.85, 0.85, 1] + [0, 0, 0.02], 0.11 * (1 - s) ** 0.7, "streak", normal=(0, 0, 1), e=1.3 * (1 - 0.7 * s) * ss(0, 0.2, s))
    q = remap(t, 0.0, 0.42)
    if 0 < q < 1:
        fx.set("ring", radius=0.25 + 0.68 * ease_out(q, 2.4), width=0.30 * (1 - q) + 0.04, gain=0.9 * (1 - q) ** 1.3)
        fx.plane((0, -0.05, 0.03), 3.6, "ring")
    q = remap(t, 0.02, 0.9)
    if 0 < q < 1:
        fx.set("mist", time=1.2 * t, gain=0.16 * (1 - q), cut=0.40 + 0.3 * q, r0=0.45 * q, r1=0.6 + 0.35 * ease_out(q))
        fx.plane((0, -0.1, 0.05), (4.6, 3.4), "mist")

    # Canes rise fast with a small overshoot, then tremble.
    whole = t < SPLIT
    heat = ss(SPLIT - 0.16, SPLIT, t) ** 2 + 1.1 * pulse(t, -0.05, 0.06, 0.22)
    if whole:
        for k, c in enumerate(CULMS):
            u = remap(t, c[6], c[6] + 0.13)
            if u <= 0:
                continue
            gr = min(1.0, 0.94 * ease_out(u, 2.6) + 0.06 * ease_out(remap(t, c[6] + 0.1, SPLIT), 1.5))
            root, ax = culm(fx, k, gr, heat)
            if k in (0, 1, 2, 3, 4, 5) and u > 0.45:
                open_ = ease_out(remap(t, c[6] + 0.06, c[6] + 0.26), 2)
                for j, h in enumerate((0.50, 0.68, 0.84) if k < 3 else (0.62, 0.82)):
                    h = round(h * c[2] / NODE) * NODE
                    sgn = 1 if (j + k) % 2 else -1
                    p = root + ax * h + np.array([sgn * c[5] * 0.8, -0.25, 0])
                    if p[2] < 0.1:
                        continue
                    fan = np.array([-0.75, -0.2, 0.3, 0.72])
                    an = (0 if sgn > 0 else PI) + sgn * (fan + 0.25)
                    leaves(fx, np.repeat(p[None], 4, 0), an, open_ * np.array([0.62, 0.85, 0.8, 0.5]) * (1.0 if k < 3 else 0.62 if k != 4 else 0.42),
                           -sgn * 0.55, 1.0 + 0.3 * heat, 0.3 * np.sin(np.arange(4) * 2 + k))
        # Speed lines follow the spear points.
        fx.set("line", gain=1.0)
        for k, c in enumerate(CULMS):
            v = pulse(t, c[6], c[6] + 0.08, c[6] + 0.26)
            if v > 0:
                x, y, L, lean, back, rad, _ = c
                for w in (-1.6, 1.5):
                    top = L * ease_out(remap(t, c[6], c[6] + 0.13), 2.6)
                    q = np.linspace(0.15, 1, 24)
                    fx.ribbon(np.stack([x + w * rad + math.sin(lean) * top * q, 0 * q + y - 0.3, top * q], 1), 0.05, "line",
                              e=1.6 * v * q ** 2)
    else:
        b = (t - SPLIT) / (1 - SPLIT)
        cv = np.array(CULMS)[fx.sc_]
        ax = np.stack([np.sin(cv[:, 3]), np.sin(cv[:, 4]), np.cos(cv[:, 3])], 1)
        side = np.stack([np.cos(fx.sa_), np.sin(fx.sa_), 0 * fx.sa_], 1)
        go = ease_out(b, 3.0) * fx.sv_
        keep = b < 0.5 + 0.5 * fx.sv_
        life = clamp(1 - b / (0.5 + 0.5 * fx.sv_))
        p = np.stack([cv[:, 0], cv[:, 1], 0 * go], 1) + ax * fx.sh_[:, None] + side * cv[:, 5:6] * 0.8
        out = np.stack([p[:, 0] * 0.55, p[:, 1] * 0.4, 0.25 * p[:, 2] - 0.2], 1)
        p = p + (side * 1.15 + out + 0.25 * fx.sr_) * go[:, None] - np.array([0, 0, 2.2]) * (b * b)
        ax2 = ax + fx.sr_ * (0.9 * go)[:, None] + side * (0.9 * go)[:, None]
        keep &= p[:, 2] > 0
        life = life * ss(2.8, 2.1, np.abs(p[:, 0])) * ss(-1.25, -0.8, p[:, 2] * 0.6 + p[:, 1] * 0.8)
        v = 1 - ss(0, 0.24, b)
        if v > 0:  # Light bursts along each cane at the moment it splits.
            q = np.linspace(0, 1, 30)
            for x, y, L, lean, back, rad, _ in CULMS:
                for w, wide in ((0.0, 0.34), (0.9 * v, 0.06), (-0.9 * v, 0.06)):
                    d = np.stack([(math.sin(lean) + 0.08 * w) * q, math.sin(back) * q, math.cos(lean) * q], 1) * L * 1.06
                    fx.ribbon(d + [x + w * 0.5 * rad, y - 0.6, 0.4], wide * np.sin(q ** 0.7 * PI) * (0.5 + 0.5 * v), "line",
                              e=(2.6 if w == 0 else 1.6) * v)
        sliver(fx, p[keep], ax2[keep], (fx.sl_ * (0.45 + 0.55 * life))[keep], (0.058 * (0.25 + 0.75 * life))[keep],
               ((0.8 + 1.6 * (1 - ss(0, 0.35, b))) * (0.45 + 0.9 * fx.sv_ ** 2) * ss(0, 0.25, life))[keep])
        lk = keep & (np.arange(len(keep)) % 3 == 0)
        fx.sparks(p[lk] + [0, -0.2, 0], ax2[lk], "line", length=0.5 * life[lk], width=0.02, e=2.0 * life[lk])

    # Loose leaves flutter up and drift down.
    q = remap(t, 0.10, 0.97)
    if q > 0:
        p = fx.lx * [1, 1, ease_out(t / 0.25)] + fx.lv * ease_out(q, 2.2) * [1, 1, 0.8] - np.array([0, 0, 2.3]) * q * q
        p[:, 0] += 0.18 * np.sin(6 * q + fx.la)
        p[:, 2] = np.maximum(p[:, 2], 0.06)
        leaves(fx, p + [0, -0.8, 0], fx.la + fx.lw * q * 0.8, fx.ll * ss(0, 0.1, q) * (1 - ss(0.65, 1, q)), 0.6,
               1.1 * (1 - ss(0.7, 1, q)), 0.9 * np.sin(fx.la * 3 + 9 * q))

    # Clods of earth jump at the base.
    q = remap(t, 0.0, 0.55)
    if 0 < q < 1:
        z = fx.rz * q - 9.0 * q * q
        for k in range(26):
            if z[k] > 0:
                rr = 0.7 + fx.rv[k] * q
                o = np.array([[1, 0, 0], [-1, .2, 0], [0, 1, .1], [.1, -1, 0], [0, 0, 1], [0, .1, -1]]) * 0.085 * (1 + k % 3 * 0.5) * (1 - q ** 3)
                o = rot_axis(o, (1, k % 2, .5), 8 * q + k)
                fx.mesh(o + [rr * math.cos(fx.ra[k]), rr * math.sin(fx.ra[k]), z[k]],
                        [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)], "rock")

    f = pulse(t, -0.05, 0.03, 0.20)
    if f > 0:
        fx.set("flash", gain=0.9 * f)
        fx.plane((0, -1.4, 0.8), (4.5, 2.6), "flash", face=True)
    f = pulse(t, SPLIT - 0.03, SPLIT + 0.03, SPLIT + 0.16)
    if f > 0:
        fx.set("flash", gain=0.75 * f)
        fx.plane((0, -1.4, 2.6), (4.6, 4.6), "flash", face=True)


def sliver(fx: Fx, p: np.ndarray, d: np.ndarray, ln: np.ndarray, wd: np.ndarray, e: np.ndarray) -> None:
    """Split cane pieces: thin prisms with two sharp ends, so the light changes on each face."""
    n = len(p)
    if n == 0:
        return
    d = d / np.linalg.norm(d, axis=1, keepdims=True)
    s1 = np.cross(d, fx.view)
    s1 /= np.linalg.norm(s1, axis=1, keepdims=True) + 1e-9
    s2 = np.cross(d, s1)
    ln, wd = ln[:, None], wd[:, None]
    vv = np.stack([p - d * ln / 2, p - d * ln * 0.2 + s1 * wd, p - d * ln * 0.2 - s1 * wd, p + s2 * wd * 0.8,
                   p + d * ln * 0.3 + s1 * wd * 0.7, p + d * ln / 2], 1).reshape(-1, 3)
    f = np.array([(0, 1, 3), (0, 3, 2), (1, 4, 3), (4, 5, 3), (3, 5, 2), (0, 2, 1), (1, 2, 4), (2, 5, 4)])
    fx.mesh(vv, (f[None] + (np.arange(n) * 6)[:, None, None]).reshape(-1, 3), "sliver", None, np.repeat(e, 6))
