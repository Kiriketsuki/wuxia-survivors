"""The Golden Giant. A guardian of light rises behind the hero, opens his arms and drives one palm down."""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wx import *

META = dict(id="giant", size=(512, 456), frames=24, fps=17, view="tilt", span=10.8, palette="gold",
            anchor=(0.5, 0.185), bloom=0.5, samples=16)

UP = np.array([0.0, 0.6, 0.8])     # Up on the screen, seen by the tilted game camera.
BACK = 1.9
ARMS = 14


def m_spirit(n: Shader) -> None:
    """Golden light that has a surface. The outline burns, folds and planes stay readable, the inside is smoke."""
    x, y, z = n.pos()
    nx, ny, nz = n.nrm()
    r = n.rim(0.42)
    lit = n.clamp(nx * -0.42 + ny * -0.34 + nz * 0.74)
    s = n.noise(x, y, z, w=n.param("seed", 0.0), scale=1.5, detail=5, rough=0.62, distort=0.5)
    er = n.param("erode", 0.0)
    k = n.smooth(er * 1.3 - 0.22, er * 1.3 + 0.10, s + 0.12)
    body = 0.04 + 0.80 * lit ** 2.6 * (0.45 + 0.9 * s) + (r ** 2.8) * 1.6
    n.out(body=body * n.attr() * n.param("gain", 1.0), glow=(r ** 4.0) * 0.5 * k * n.attr() * n.param("gain", 1.0), alpha=n.clamp(k * n.param("cover", 0.62)))


def m_halo(n: Shader) -> None:
    """The wheel of light behind the head: rays, two rims and a ring of flames."""
    u, v = n.uv()
    x, y = u * 2 - 1, v * 2 - 1
    r, a = n.length(x, y), n.atan2(y, x)
    turn = n.param("turn", 0.0)
    ray = n.pingpong(a * (36 / TAU) + turn, 0.5) * 2
    beams = n.smooth(0.55, 1.0, ray) * n.smooth(0.24, 0.34, r) * n.smooth(0.66, 0.50, r)
    rim1 = n.smooth(0.030, 0.0, n.abs(r - 0.68))
    rim2 = n.smooth(0.014, 0.0, n.abs(r - 0.60))
    f = n.noise(n.cos(a) * 5, n.sin(a) * 5, r * 3.0 - n.param("time", 0.0), detail=5, rough=0.62, distort=0.6)
    flame = n.smooth(0.70, 0.74, r) * n.smooth(0.94, 0.70, r + (f - 0.5) * 0.70)
    n.out(glow=(beams * 0.34 + rim1 * 1.3 + rim2 * 0.6 + flame * (0.10 + 0.95 * f ** 1.6)) * n.param("gain", 1.0), alpha=n.clamp((rim1 + flame * 0.5) * 0.4 * n.param("gain", 1.0)))


def at(x: float, h: float, d: float = 0.0) -> np.ndarray:
    """A point of the figure: x across, h above the ground, d towards the viewer."""
    return np.array([x, BACK - d, h])


def depth(fx: Fx, first: int, d: float) -> None:
    """Moves all objects since `first` along the view. The camera is orthographic, so only the order changes."""
    import mathutils
    for ob, _ in fx.temp[first:]:
        ob.matrix_world = mathutils.Matrix.Translation(tuple(fx.view * d)) @ ob.matrix_world


def limb(fx: Fx, pts: list[np.ndarray], rad: list[float], mat: str, e: float = 1.0, n: int = 26) -> None:
    p, k = np.array(pts), np.linspace(0, 1, n)
    j = np.linspace(0, 1, len(pts))
    q = np.stack([np.interp(k, j, p[:, c]) for c in range(3)], 1)
    for _ in range(3):
        q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
    fx.tube(q, np.interp(k, np.linspace(0, 1, len(rad)), rad), mat, e, seg=18)


def hand(fx: Fx, c: np.ndarray, up: np.ndarray, side: np.ndarray, size: float, mat: str, e: float = 1.0, spread: float = 0.16) -> None:
    """An open hand. The palm looks at the viewer, `up` is where the fingers point."""
    up, side = up / np.linalg.norm(up), side / np.linalg.norm(side)
    fx.tube(np.array([c - up * 0.50 * size, c, c + up * 0.42 * size]), np.array([0.30, 0.46, 0.40]) * size, mat, e, seg=18, flat=0.45)
    for k, (ln, off) in enumerate(((0.86, -0.36), (1.02, -0.12), (0.98, 0.13), (0.76, 0.36))):
        d = up + side * (off * spread * 6)
        b = c + up * 0.36 * size + side * off * size
        s = np.linspace(0, 1, 9)[:, None]
        fx.tube(b + d * ln * size * s, np.interp(s[:, 0], [0, 0.6, 1], [0.135, 0.12, 0.05]) * size, mat, e * 1.1, seg=10)
    b = c - side * 0.40 * size - up * 0.12 * size
    s = np.linspace(0, 1, 9)[:, None]
    fx.tube(b + (up * 0.72 - side * 0.52) * size * s, np.interp(s[:, 0], [0, 0.6, 1], [0.16, 0.135, 0.05]) * size, mat, e * 1.1, seg=10)


def build(fx: Fx) -> None:
    for k in ("spirit", "arms", "face"):
        fx.mat(k, m_spirit)
    fx.mat("halo", m_halo)
    fx.mat("orb", "orb", soft=2.0, hot=0.6)
    fx.mat("eye", "orb", soft=1.2, hot=2.4, core=0.4)
    fx.mat("beam", "streak", su=0.5, sv=7, hot=0.6)
    fx.mat("ink", "ink", su=1.4, sv=6, cover=0.8)
    fx.mat("spark", "glow", soft=1.2)
    r = np.random.default_rng(17)
    fx.mo = r.uniform(0, 1, (240, 5))


def trunk(fx: Fx, up: float) -> None:
    """Crossed legs, waist, chest and neck, with the folds of a robe."""
    lap = [(-2.7, 0.55), (-1.9, 0.30), (-0.6, 0.36), (0.6, 0.36), (1.9, 0.30), (2.7, 0.55)]
    limb(fx, [at(x, h + up, 0.9 - 0.1 * abs(x)) for x, h in lap], [0.30, 0.62, 0.70, 0.70, 0.62, 0.30], "spirit", 0.9)
    limb(fx, [at(x, h + 0.42 + up, 0.5) for x, h in ((-2.2, 0.4), (-0.9, 0.55), (0.9, 0.55), (2.2, 0.4))], [0.34, 0.66, 0.66, 0.34], "spirit", 0.8)
    prof = [(0.95, 0.4), (1.02, 1.0), (0.96, 1.7), (1.12, 2.4), (1.34, 3.0), (1.30, 3.45), (0.72, 3.85), (0.40, 4.05), (0.38, 4.35)]
    fx.lathe(np.array(prof), "spirit", 1.0, 48, loc=at(0, up), wobble=lambda a, z: 1 - 0.34 * np.abs(np.sin(a)) + 0.02 * np.sin(a * 9 + z * 3))
    s = np.linspace(0, 1, 30)
    for q in (-1, 1):  # The sash crosses the chest.
        p = np.stack([q * (1.15 - 1.7 * s), BACK - 0.95 - 0.12 * np.sin(s * PI), 3.35 + up - 2.0 * s], 1)
        fx.tube(p, 0.085, "face", 1.3, seg=8)


def face(fx: Fx, up: float, calm: float) -> None:
    c = at(0, 5.0 + up, 0.25)
    prof = [(0.02, -0.78), (0.34, -0.66), (0.56, -0.34), (0.66, 0.05), (0.66, 0.42), (0.50, 0.74), (0.30, 0.90), (0.27, 1.06), (0.20, 1.22), (0.02, 1.30)]
    fx.lathe(np.array(prof), "face", 1.0, 40, loc=c, wobble=lambda a, z: 1 - 0.10 * np.abs(np.cos(a)))
    def on(x: float, z: float) -> np.ndarray:
        """A point on the front of the face, as the camera sees it."""
        return c + np.array([x, 0, z]) + fx.view * 0.72

    for q in (-1, 1):
        limb(fx, [c + [0.64 * q, 0, 0.18], c + [0.78 * q, -0.05, -0.15], c + [0.72 * q, -0.05, -0.62]], [0.10, 0.12, 0.10], "face", 1.2, 14)
        limb(fx, [on(0.08 * q, 0.40), on(0.30 * q, 0.54), on(0.52 * q, 0.40)], [0.03, 0.05, 0.02], "face", 1.9, 12)
        limb(fx, [on(0.14 * q, 0.22), on(0.30 * q, 0.18), on(0.46 * q, 0.24)], [0.02, 0.05, 0.02], "face", 0.5, 10)
        fx.dots([on(0.30 * q, 0.20)], 0.34, "eye", e=2.8 * calm)
    limb(fx, [on(0, 0.36), on(0, 0.02), on(0, -0.12)], [0.04, 0.07, 0.09], "face", 1.4, 10)
    limb(fx, [on(-0.22, -0.40), on(0, -0.46), on(0.22, -0.40)], [0.02, 0.055, 0.02], "face", 1.9, 10)
    fx.dots([on(0, 0.72)], 0.30, "eye", e=(1.2 + 2.0 * calm) * float(calm > 0))


def frame(fx: Fx, t: float, i: int) -> None:
    rise = ease_out(remap(t, 0.0, 0.22), 2.4)
    gone = ss(0.66, 0.98, t)
    e = float(rise * (1 - gone) ** 0.6)
    up = -1.6 * (1 - rise) + 0.10 * math.sin(t * 9)
    strike = ease_in(remap(t, 0.30, 0.44), 2.2)
    seed = t * 0.8
    for k, g, c in (("spirit", 0.95, 0.86), ("arms", 0.62, 0.55), ("face", 1.2, 0.94)):
        fx.set(k, gain=g * e, erode=float(0.10 * (1 - rise) + 0.95 * gone), cover=c * e, seed=seed)

    first = len(fx.temp)
    fx.set("orb", gain=0.30 * e)
    fx.plane(at(0, 3.4 + up, -1.4), (9.5, 9.5), "orb", face=True)
    size = 6.5 * (0.5 + 0.5 * ease_out(remap(t, 0.06, 0.30)))
    fx.set("halo", turn=t * 1.4, time=t * 2.2, gain=1.05 * e * float(ss(0.05, 0.25, t)))
    fx.plane(at(0, 4.7 + up, -0.9), size, "halo", face=True)

    depth(fx, first, -9.0)

    # A fan of arms opens behind the shoulders.
    first = len(fx.temp)
    fan = ease_out(remap(t, 0.10, 0.34), 2.2)
    for k in range(ARMS):
        q = -1 if k % 2 else 1
        j = k // 2
        a = 0.10 + (0.22 + 0.335 * j) * fan
        d = np.array([math.sin(a) * q, 0, math.cos(a)])
        root = at(0.85 * q, 3.2 + up, -0.35 - 0.03 * j)
        ln = 3.2 - 0.12 * j
        elbow = root + d * ln * 0.5 + np.array([0.25 * q, 0, -0.10])
        tip = root + d * ln
        limb(fx, [root, elbow, tip], [0.26, 0.22, 0.14], "arms", 1.0, 18)
        hand(fx, tip + d * 0.34, d, np.array([d[2], 0, -d[0]]) * q, 0.46, "arms", 1.15)

    depth(fx, first, -5.0)

    trunk(fx, up)
    first = len(fx.temp)
    face(fx, up, float(ss(0.20, 0.32, t) * (1 - gone)))
    # The left hand rests in the lap. The right one rises, then falls towards the field.
    limb(fx, [at(-1.25, 3.3 + up), at(-2.05, 2.1 + up, 0.5), at(-0.75, 1.35 + up, 1.3)], [0.42, 0.34, 0.24], "spirit")
    hand(fx, at(-0.25, 1.32 + up, 1.5), np.array([1.0, 0, 0.12]), np.array([0, 0, 1.0]), 0.62, "face")
    lift = ease_io(remap(t, 0.14, 0.30)) * (1 - strike)
    grip = np.array([1.9, BACK - 0.6 - 3.0 * strike, 3.0 + up + 2.5 * lift - 1.6 * strike])
    limb(fx, [at(1.25, 3.3 + up), np.array([2.35, BACK - 0.5 - 1.2 * strike, 2.7 + up + 1.4 * lift]), grip], [0.44, 0.37, 0.27], "spirit")
    hand(fx, grip + UP * 0.45, UP, np.array([1.0, 0, 0]), 0.95 + 0.75 * float(strike), "face", 1.25)

    depth(fx, first, 3.0)

    f = pulse(t, 0.40, 0.46, 0.72)
    if f > 0:
        fx.set("beam", flow=t * 5, gain=1.2 * f, erode=0.2)
        for x in np.linspace(-0.9, 0.9, 5):
            p = np.stack([np.full(24, grip[0] + x * 0.7), np.linspace(grip[1] - 0.2, grip[1] - 1.5, 24), np.linspace(grip[2], 0.5, 24)], 1)
            fx.ribbon(p, 0.5, "beam", e=np.sin(np.linspace(0, 1, 24) * PI))
    s = np.linspace(0, 1, 40)
    for q in (-1, 1):  # Ink clouds carry the figure.
        for j in range(3):
            p = np.stack([q * (0.3 + 4.3 * s), BACK - 0.9 + 0.3 * j + 0 * s, 0.25 + 0.34 * np.sin(s * 5 + j + t * 3) * s + 0.2 * j], 1)
            fx.ribbon(p, 0.95 * np.sin(s * PI) ** 0.7, "ink", e=e * (0.95 - 0.35 * s))
    a = fx.mo
    q = (a[:, 0] + t * 0.9) % 1
    p = np.stack([(a[:, 1] - 0.5) * 9.5, BACK - 0.9 - 0.8 * a[:, 2] + 0 * q, 0.2 + 7.6 * q * (0.5 + 0.5 * a[:, 3])], 1)
    fx.sparks(p, np.tile([0, 0.2, 1.0], (len(q), 1)), "spark", length=0.08 + 0.32 * a[:, 4] ** 2, width=0.016 + 0.03 * a[:, 3] ** 2, e=2.2 * np.sin(q * PI) * e)
