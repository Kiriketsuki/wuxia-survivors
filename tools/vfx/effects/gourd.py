"""Drunken Gourd projectile. A lacquered two-bulb gourd tumbles and sheds wine."""
import numpy as np
from wx import *

META = dict(id="gourd", size=(96, 96), frames=12, fps=20, view="top", span=1.4, palette="wine",
            anchor=(0.5, 0.5), loop=True, bloom=0.30, samples=32)

# Radius and height of the shell, from the base to the neck.
PROFILE = [(0.0, -0.46), (0.09, -0.455), (0.17, -0.43), (0.235, -0.36), (0.265, -0.27), (0.262, -0.18), (0.225, -0.09),
           (0.155, -0.015), (0.108, 0.035), (0.100, 0.07), (0.118, 0.11), (0.152, 0.17), (0.160, 0.23), (0.140, 0.29),
           (0.095, 0.34), (0.055, 0.375), (0.042, 0.41)]
CORK = [(0.052, 0.405), (0.056, 0.43), (0.050, 0.47), (0.030, 0.485), (0.0, 0.487)]


def m_shell(n: Shader) -> None:
    """Glossy dried gourd. A dark core shade, warm light and one hard highlight."""
    nx, ny, nz = n.nrm()
    u, v = n.uv()
    d = n.clamp(nx * -0.50 + ny * 0.55 + nz * 0.67)
    spec = n.clamp(nx * -0.36 + ny * 0.40 + nz * 0.84) ** 38.0
    back = n.clamp(nx * 0.80 - ny * 0.45) ** 3.0
    grain = n.noise(n.cos(u * TAU) * 2.4, n.sin(u * TAU) * 2.4, v * 1.6, detail=4, rough=0.6)
    n.out(body=(0.06 + (d ** 1.5) * (0.62 + grain * 0.62) + back * 0.55 + spec * 2.2) * n.attr() * n.param("gain", 1.0), opaque=True)


def m_cord(n: Shader) -> None:
    nx, ny, nz = n.nrm()
    d = n.clamp(nx * -0.50 + ny * 0.55 + nz * 0.67)
    n.out(body=(0.16 + (d ** 2.0) * 0.30) * n.attr(), opaque=True)


def m_wine(n: Shader) -> None:
    nx, ny, nz = n.nrm()
    spec = n.clamp(nx * -0.40 + ny * 0.45 + nz * 0.80) ** 10.0
    n.out(body=(0.38 + (n.rim(0.4) ** 1.5) * 0.7 + spec * 2.4) * n.attr(), opaque=True)


def drops(fx: Fx, pos: np.ndarray, vel: np.ndarray, size: np.ndarray, mat: str, stretch: float = 1.6) -> None:
    """Teardrops in one mesh. The point trails behind the round head."""
    if len(pos) == 0:
        return
    nu, nv = 10, 7
    a = np.linspace(0, TAU, nu, endpoint=False)
    b = np.linspace(0, PI, nv)
    V, F = [], []
    for p, d, s in zip(np.asarray(pos, float), np.asarray(vel, float), size):
        d = d / (np.linalg.norm(d) + 1e-9)
        x = np.cross(d, [0.0, 0.0, 1.0]) + [1e-6, 0, 0]
        x /= np.linalg.norm(x)
        y = np.cross(d, x)
        i0 = len(V)
        for q in b:
            c = np.cos(q)  # 1 at the head and -1 at the tail.
            r = np.sin(q) * (0.5 + 0.5 * c) ** 0.45 if c < 0 else np.sin(q) * 0.9
            ax = c * (1.0 if c > 0 else stretch)
            V += [p + s * (d * ax + (x * np.cos(k) + y * np.sin(k)) * r) for k in a]
        F += [(i0 + j * nu + k, i0 + j * nu + (k + 1) % nu, i0 + (j + 1) * nu + (k + 1) % nu, i0 + (j + 1) * nu + k)
              for j in range(nv - 1) for k in range(nu)]
    fx.mesh(V, F, mat, smooth=True)


def build(fx: Fx) -> None:
    fx.mat("shell", m_shell)
    fx.mat("cord", m_cord)
    fx.mat("wine", m_wine)
    fx.mat("ink", "ink", su=1.4, sv=5, cover=0.85)
    fx.mat("flow", "streak", su=1.5, sv=3, hot=1.0, erode=0.15)
    fx.mat("halo", "orb", soft=2.0, hot=0.0, gain=0.30)
    r = np.random.default_rng(3)
    fx.ph = (np.arange(9) + r.uniform(-0.3, 0.3, 9)) / 9
    fx.sz = r.uniform(0.020, 0.042, 9)
    fx.jit = r.uniform(-0.25, 0.25, 9)


def turned(p: np.ndarray, tip: float, spin: float) -> np.ndarray:
    """The same rotation that Blender applies for rot=(tip, 0, spin)."""
    return rot2(rot_axis(p, (1, 0, 0), tip), spin)


def frame(fx: Fx, t: float, i: int) -> None:
    spin = -TAU * t
    tip = -PI / 2 + 0.38 * np.sin(spin + 0.6)
    rot = (tip, 0, spin)
    fx.plane((0, 0, -1.0), 1.36, "halo")

    # Two swipes follow the tumble. One is ink and one is amber light.
    for q in range(2):
        a = spin + PI / 2 + PI * q + 0.35
        s = np.linspace(0, 1, 30)
        fx.arc(0.55 - 0.03 * (1 - s), a + 1.7, a, 0.13 * np.sin(PI * s ** 1.4) ** 0.8, "ink", n=30, z=-0.9, bias=0.75, u=(q * 2, q * 2 + 0.7))
        fx.arc(0.57 - 0.04 * (1 - s), a + 1.5, a, 0.085 * np.sin(PI * s ** 1.8), "flow", n=30, z=-0.8, bias=0.6, e=2.4 * s ** 1.6, u=(q * 2, q * 2 + 0.6))

    fx.lathe(PROFILE, "shell", seg=48, rot=rot)
    fx.lathe(CORK, "cord", seg=24, rot=rot, e=0.9)
    # The red cord winds twice round the waist and its two tails whip behind.
    k = np.linspace(0, TAU * 2, 60)
    wrap = np.stack([0.118 * np.cos(k), 0.118 * np.sin(k), 0.035 + 0.05 * k / k[-1]], 1)
    fx.tube(turned(wrap, tip, spin), 0.024, "cord", e=1.0, seg=8)
    s = np.linspace(0, 1, 26)
    for q, (ln, sw) in enumerate(((0.40, 1.0), (0.32, -1.0))):
        w = 0.05 * np.sin(s * 7 - TAU * t * 2 + q * 2) * s
        tail = np.stack([-0.11 - ln * s, 0.03 * sw + w + 0.05 * sw * s, 0.06 - 0.24 * s ** 1.6 * (1 + 0.4 * q)], 1)
        tail = turned(tail, tip, spin)
        tail[:, 2] += 0.12
        fx.tube(tail, 0.019 * (1 - 0.25 * s), "cord", e=1.1, seg=8)
        fx.tube(np.stack([tail[-1], tail[-1] + (tail[-1] - tail[-5]) * 0.55]), np.array([0.020, 0.036]), "cord", e=1.25, seg=8)

    # Drops leave the mouth and keep the speed they had, so they form a spiral.
    ph = (fx.ph + t) % 1
    a0 = PI / 2 - TAU * ((t - ph) % 1)  # The angle of the mouth when each drop left it.
    out = np.stack([np.cos(a0), np.sin(a0), 0 * a0], 1)
    tan = np.stack([np.sin(a0), -np.cos(a0), 0 * a0], 1)
    p = out * (0.47 + 0.10 * ph)[:, None] + tan * (0.42 * ph)[:, None] + [0, 0, 0.3]
    p *= np.minimum(1, 0.60 / np.linalg.norm(p[:, :2], axis=1))[:, None]
    size = fx.sz * np.sin(PI * np.clip(ph * 0.93 + 0.05, 0, 1)) ** 0.6
    drops(fx, p, tan + out * 0.3, size, "wine")
