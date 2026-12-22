"""Shadow Step. A dash of black ink with fading afterimages of a running swordsman."""
import numpy as np
from wx import *

META = dict(id="shadow", size=(512, 192), frames=18, fps=30, view="top", span=8.0, palette="shadow",
            anchor=(0.12, 0.5), blur=2, bloom=0.5)

POSES = (0, 1, 3)
MARKS = (0.65, 2.55, 4.55)  # Where the runner leaves each afterimage.
S = 2.05  # Height of one figure in world units.


def seg(p: np.ndarray, a: tuple, b: tuple, ra: float, rb: float) -> np.ndarray:
    """Distance to a limb that changes its thickness from ra to rb."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    h = np.clip(((p - a) @ d) / (d @ d + 1e-9), 0, 1)
    return np.hypot(*(p - a - h[..., None] * d).transpose(2, 0, 1)) - (ra + (rb - ra) * h)


def chain(p: np.ndarray, pts: list, radii: list) -> np.ndarray:
    out = np.full(p.shape[:2], 9.0)
    for i in range(len(pts) - 1):
        out = np.minimum(out, seg(p, pts[i], pts[i + 1], radii[i], radii[i + 1]))
    return out


def curve(pts: list, n: int = 12) -> list:
    """A smooth Catmull-Rom path through a few hand-placed points."""
    q = np.array(pts, float)
    q = np.vstack([2 * q[0] - q[1], q, 2 * q[-1] - q[-2]])
    out = []
    for i in range(1, len(q) - 2):
        for t in np.linspace(0, 1, n, endpoint=False):
            a, b, c, d = q[i - 1:i + 3]
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return [*out, q[-2]]


def smin(a: np.ndarray, b: np.ndarray, k: float) -> np.ndarray:
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def runner(p: np.ndarray, pose: int) -> np.ndarray:
    """Signed distance to a swordsman who runs to +x. The unit is his height and the hip is near the origin."""
    # Each pose changes the stride, so the afterimages read as one run.
    legs = (
        ([(0.02, -0.04), (0.27, -0.10), (0.30, -0.37)], [(-0.02, -0.04), (-0.21, -0.20), (-0.47, -0.17)]),
        ([(0.02, -0.04), (0.29, -0.03), (0.46, -0.25)], [(-0.02, -0.04), (-0.18, -0.24), (-0.43, -0.34)]),
        ([(0.02, -0.04), (0.17, -0.20), (0.05, -0.43)], [(-0.02, -0.04), (0.00, -0.27), (-0.26, -0.28)]),
        ([(0.02, -0.04), (0.25, -0.02), (0.33, -0.27)], [(-0.02, -0.04), (-0.20, -0.18), (-0.45, -0.27)]),
    )[pose % 4]
    neck, head = (0.23, 0.33), (0.315, 0.425)
    d = chain(p, [(0.0, -0.02), (0.10, 0.15), neck], [0.085, 0.085, 0.055])
    d = np.minimum(d, seg(p, neck, head, 0.035, 0.04))
    d = np.minimum(d, seg(p, (0.305, 0.425), (0.325, 0.432), 0.064, 0.058))
    d = np.minimum(d, seg(p, (0.262, 0.500), (0.245, 0.525), 0.030, 0.026))  # Topknot.
    for leg in legs:
        d = smin(d, chain(p, leg, [0.075, 0.052, 0.030]), 0.03)
        foot = np.array(leg[-1])
        d = np.minimum(d, seg(p, tuple(foot), tuple(foot + [0.085, -0.012 if leg is legs[0] else -0.045]), 0.026, 0.012))
    # The robe streams back from the waist in torn tails.
    w = 0.05 * np.sin(pose * 1.9)
    for tail, r0, r1 in (([(0.0, 0.03), (-0.20, 0.03 + w), (-0.44, 0.07 - w), (-0.66, 0.02 + w)], 0.10, 0.004),
                         ([(0.0, -0.03), (-0.17, -0.07), (-0.36, -0.05 + w), (-0.56, -0.09)], 0.10, 0.004),
                         ([(0.04, -0.06), (0.09, -0.15), (0.04, -0.25 + w)], 0.10, 0.02)):
        c = curve(tail)
        d = smin(d, chain(p, c, list(np.linspace(r0, r1, len(c)))), 0.03)
    # Hair and a head ribbon trail the run.
    for tail, r0 in (([(0.25, 0.51), (0.08, 0.55 + w), (-0.12, 0.50 - w), (-0.32, 0.56)], 0.024),
                     ([(0.27, 0.42), (0.14, 0.44), (0.00, 0.40 + w), (-0.14, 0.43)], 0.045)):
        c = curve(tail)
        d = np.minimum(d, chain(p, c, list(np.linspace(r0, 0.003, len(c)))))
    # The sword arm points ahead and the free arm sweeps back in a wide sleeve.
    hand = (0.51, 0.255)
    d = np.minimum(d, chain(p, [(0.19, 0.27), (0.35, 0.20), hand], [0.050, 0.042, 0.026]))
    d = np.minimum(d, chain(p, curve([(0.18, 0.27), (0.02, 0.24), (-0.14, 0.31)]), list(np.linspace(0.05, 0.030, 25))))
    d = smin(d, chain(p, curve([(0.0, 0.24), (-0.14, 0.20), (-0.27, 0.23 + w)]), list(np.linspace(0.05, 0.005, 25))), 0.03)
    return np.minimum(d, sword(p))


def sword(p: np.ndarray) -> np.ndarray:
    hand, tip = np.array([0.51, 0.255]), np.array([1.04, 0.335])
    a = (tip - hand) / np.linalg.norm(tip - hand)
    n = np.array([-a[1], a[0]])
    d = seg(p, tuple(hand - a * 0.07), tuple(tip), 0.013, 0.005)
    g = hand + a * 0.03
    return np.minimum(d, seg(p, tuple(g - n * 0.036), tuple(g + n * 0.036), 0.012, 0.012))


def m_figure(n: Shader) -> None:
    """Ink body with a violet rim. e is the signed distance to the outline, negative inside."""
    x, y, z = n.pos()
    u, v = n.uv()  # u is the place along the body, 1 in front.
    d = n.attr()
    sd = n.param("seed", 0.0)
    er = n.param("erode", 0.0)
    # Stretch the noise along the run, so the body tears into brush hairs.
    f = n.noise(x * 0.9, y * 9.0, sd, detail=5, rough=0.65, distort=0.3)
    f2 = n.noise(x * 2.4, y * 3.0, sd + 4.0, detail=4, rough=0.6)
    k = n.smooth(er * 1.25 - 0.14, er * 1.25 + 0.10, f * 0.65 + f2 * 0.35 + (u - 0.5) * 0.35)
    dd = d + (f - 0.5) * (0.012 + er * 0.10)
    fill = n.smooth(0.010, -0.008, dd)
    lead = n.smooth(-0.6, 0.9, n.param("lx", 0.0) + u * 1.1 + (f - 0.5) * 1.2 - 0.35)
    rim = n.exp(-(((dd - 0.002) / 0.0085) ** 2.0)) * lead
    halo = n.exp(-(n.max(dd, 0.0) * 26.0)) * n.smooth(0.0, 0.02, dd)
    g = n.param("gain", 1.0)
    n.out(glow=(rim * n.param("hot", 1.6) * (0.15 + u * 1.1) + halo * 0.16 * (0.3 + u)) * k * g,
          alpha=n.clamp(fill * k * n.param("cover", 0.96)), body=n.param("lift", 0.0))


def build(fx: Fx) -> None:
    for q in range(len(POSES)):
        fx.mat(f"fig{q}", m_figure, seed=q * 7.3)
    fx.mat("ink", "ink", su=1.1, sv=9, cover=0.96)
    fx.mat("ink2", "ink", su=0.8, sv=13, cover=0.92, seed=6)
    fx.mat("rim", "streak", su=0.9, sv=6, hot=0.7)
    fx.mat("line", "glow", soft=1.2)
    fx.mat("blade", "glow", soft=1.0)
    fx.mat("smoke", "mist", grain=2.6, gain=0.10, cover=0.8, lift=0.02, cut=0.40)
    fx.mat("ring", "shock", rough=0.16, hot=1.0)
    nx, ny = 230, 150
    gx, gy = np.linspace(-0.80, 1.14, nx), np.linspace(-0.56, 0.68, ny)
    P = np.stack(np.meshgrid(gx, gy, indexing="ij"), -1)
    fx.grid = P
    fx.sdf = [runner(P, q) for q in POSES]
    r = np.random.default_rng(4)
    n = 90
    fx.px, fx.py = r.uniform(0.0, 5.6, n), np.clip(r.normal(0, 0.42, n), -0.72, 0.72)
    fx.ln, fx.w = 0.15 + 0.8 * r.uniform(0, 1, n) ** 2, r.uniform(0.008, 0.028, n)
    fx.vy = np.clip(r.normal(0, 0.4, n), -0.6, 0.6)


def figure(fx: Fx, q: int, x: float, y: float, stretch: float = 0.0) -> None:
    """Draw one pose. Only cells near the outline or inside are kept, to save time."""
    d = fx.sdf[q]
    p = fx.grid * S
    nx, ny = d.shape
    back = np.clip(-fx.grid[..., 0], 0, 1)
    px = np.maximum(p[..., 0] - stretch * back ** 1.4, -0.80 - x)  # The rear of an afterimage smears along the dash.
    keep = d < 0.14
    cell = keep[:-1, :-1] | keep[1:, :-1] | keep[1:, 1:] | keep[:-1, 1:]
    i, j = np.nonzero(cell)
    b = i * ny + j
    f = np.stack([b, b + ny, b + ny + 1, b + 1], 1)
    v = np.stack([px + x, p[..., 1] + y, np.full_like(px, 0.2 + 0.1 * q)], -1).reshape(-1, 3)
    u = (fx.grid[..., 0] + 0.80) / 1.94
    fx.mesh(v, f.tolist(), f"fig{q}", np.stack([u.ravel(), 0 * u.ravel()], 1), d.ravel())


def frame(fx: Fx, t: float, i: int) -> None:
    dash = ease_out(remap(t, -0.04, 0.24), 2.0)
    head = lerp(0.2, 5.0, dash)
    die = remap(t, 0.30, 1.0) * 0.86
    s = np.linspace(0, 1, 110)

    # The dash stroke is a loaded brush: a blunt start, a fast dry middle and a split tail.
    x0 = lerp(-0.40, 1.7, ease_in(die, 1.5))
    fx.set("ink", erode=0.06 + 0.95 * die, flow=0.15 * t)
    fx.set("ink2", erode=0.26 + 0.75 * die, flow=0.3 * t)
    press = (0.35 + 0.65 * np.exp(-((s - 0.12) / 0.16) ** 2) + 0.35 * np.sin(PI * s)) * np.sin(PI * np.clip(s, 0.004, 1)) ** 0.35
    x = lerp(x0, head, s)
    fx.ribbon(np.stack([x, -0.10 + 0.10 * np.sin(s * 4 + 0.5), 0 * s - 0.4], 1), 1.25 * press * (1 - 0.3 * die), "ink", u=(0, 1.6))
    for q, (y, w, a, b) in enumerate(((0.55, 0.42, 0.02, 0.92), (-0.72, 0.46, 0.05, 0.86), (0.98, 0.16, 0.16, 0.72), (-1.05, 0.14, 0.2, 0.8))):
        xs = lerp(x0, head, lerp(a, b, s))
        fx.ribbon(np.stack([xs, y * (0.75 + 0.25 * dash) + 0.07 * np.sin(s * 5 + q), 0 * s - 0.35], 1), w * np.sin(PI * s) ** 0.6, "ink2",
                  u=(q * 2.0, q * 2.0 + 1.3))
    # Violet light runs along the torn edges of the ink.
    g = (1 - die) ** 1.2 * ss(0, 0.05, t + 0.03)
    fx.set("rim", erode=0.30 + 0.65 * die, flow=1.2 * t, gain=0.75 * g)
    for q, (y, w, a, b) in enumerate(((0.62, 0.20, 0.0, 0.95), (-0.70, 0.22, 0.05, 0.98), (0.12, 0.26, 0.25, 1.0), (-0.28, 0.14, 0.1, 1.0))):
        xs = lerp(x0, head, lerp(a, b, s))
        fx.ribbon(np.stack([xs, y + 0.06 * np.sin(s * 5 + q * 1.3), 0 * s - 0.1], 1), w * np.sin(PI * s) ** 0.6, "rim", e=s ** 1.2,
                  u=(q * 3.0, q * 3.0 + 1.2))
    for q, (y, a, w, e) in enumerate(((0.80, 0.30, 0.022, 1.6), (-0.52, 0.35, 0.026, 1.8), (0.36, 0.5, 0.016, 1.4), (-0.93, 0.45, 0.016, 1.1))):
        lo = lerp(a, 0.98, ease_in(remap(t, 0.12, 0.55), 1.5))
        xs = lerp(x0, head + 0.3, lerp(lo, 1.0, s))
        fx.ribbon(np.stack([xs, 0 * s + y, 0 * s + 0.1], 1), w, "line", e=e * s ** 2 * np.sin(PI * s) ** 0.3 * (1 - remap(t, 0.2, 0.6)))

    # Ink bursts where the step begins.
    fx.set("smoke", r1=0.55 + 0.3 * dash, cover=0.9 * (1 - ss(0.3, 0.9, t)), gain=0.14 * (1 - die), time=0.8 * t)
    fx.plane((0.35, 0, -0.45), 2.4, "smoke")
    w = remap(t, 0.0, 0.36)
    if 0 < w < 1:
        fx.set("ring", radius=0.2 + 0.62 * ease_out(w, 2), width=0.22, gain=0.9 * (1 - w) ** 1.4)
        fx.plane((0.25, 0, 0.05), 2.4, "ring")

    # Each afterimage appears when the runner passes, holds, then tears away backwards.
    for q, xq in enumerate(MARKS):
        born = 0.24 * (1 - np.sqrt(max(0.0, 1 - (xq - 0.2) / 4.8))) - 0.03
        age = t - born
        if age < 0:
            continue
        last = q == 2
        fade = remap(age, 0.12 + 0.09 * q, 0.50 + 0.15 * q)
        if fade >= 1:
            continue
        flash = np.exp(-age * 16)
        fx.set(f"fig{q}", erode=0.02 + 0.80 * fade, gain=(0.55 + 0.17 * q) * (1 - 0.6 * fade) + 0.5 * flash,
               cover=0.82 + 0.08 * q, hot=1.5 + 1.0 * last)
        figure(fx, q, xq + 0.25 * age, -0.10, stretch=0.35 + 1.6 * fade)

    # The last figure has a line of light on the blade.
    f = pulse(t, 0.14, 0.24, 0.62)
    if f > 0:
        a, b = np.array([0.55, 0.262]) * S, np.array([1.05, 0.338]) * S
        k = np.linspace(0, 1, 30)[:, None]
        p = a + (b - a) * k + [MARKS[-1] + 0.25 * (t - 0.2), -0.10]
        fx.ribbon(np.c_[p, 0 * k + 0.9], 0.055 * (1 - 0.75 * k[:, 0] ** 3), "blade", e=2.4 * f * np.sin(PI * k[:, 0] ** 1.5) ** 0.6)

    age = t - 0.20 * fx.px / 5.6
    life = clamp(1 - age / 0.55)
    live = (age > 0) & (life > 0)
    if live.any():
        a, l = age[live], life[live]
        p = np.stack([fx.px[live] + 1.6 * (1 - np.exp(-4 * a)), fx.py[live] * 1.5 + fx.vy[live] * a, 0 * a + 0.8], 1)
        d = np.stack([0 * a + 1, 0.15 * fx.vy[live], 0 * a], 1)
        fx.sparks(p, d, "line", length=fx.ln[live] * l, width=fx.w[live], e=2.2 * l ** 1.5)
