"""Ink death. An enemy bursts into black ink: a crown of splashes, drops and a stain."""
import numpy as np
from wx import *

META = dict(id="inkdeath", size=(192, 192), frames=16, fps=28, view="tilt", span=3.2, palette="ink",
            anchor=(0.5, 0.3), bloom=0.25, blur=3)

G = 19.0  # Strong gravity in world units per second squared, so the splash falls back inside the clip.


def m_wet(n: Shader) -> None:
    """Wet ink in 3D. Black, with one thin line of sky light on its rim."""
    nx, ny, nz = n.nrm()
    hi = n.clamp(nx * -0.45 + ny * -0.10 + nz * 0.88)
    r = n.rim(0.3)
    n.out(body=(hi ** 14.0) * 0.55 + (r ** 2.4) * 0.55 + hi * 0.10 + n.attr() * n.param("lip", 1.15) + 0.02, opaque=True)


def m_stain(n: Shader) -> None:
    """The splat on the ground. Long spikes, round blots, and a wet shine that dries."""
    u, v = n.uv()
    x, y = u * 2 - 1, v * 2 - 1
    r, a = n.length(x, y), n.atan2(y, x)
    s = n.noise(n.cos(a) * 2.6, n.sin(a) * 2.6, 4.0, detail=2.5, rough=0.7)
    lim = n.param("size") * (0.35 + 1.25 * n.smooth(0.38, 0.70, s))
    fib = n.noise(x * 5, y * 5, 1.0, detail=5, rough=0.65)
    er = n.param("erode")
    k = n.smooth(lim, lim * 0.86, r + (fib - 0.5) * 0.10)
    dry = n.smooth(0.3, 0.7, fib) * 0.6 + n.clamp(1 - r) * 0.4
    k = k * n.smooth(er * 1.3 - 0.35, er * 1.3 + 0.05, dry) * n.smooth(1.0, 0.7, er)
    shine = n.smooth(lim * 0.80, lim * 0.92, r) * n.smooth(0.52, 0.62, n.noise(x * 2.4, y * 2.4, 9.0, detail=2))
    n.out(alpha=k * 0.95, body=k * shine * n.param("wet") * 0.7)


def m_smoke(n: Shader) -> None:
    """Black mist that leaves the body like a soul."""
    u, v = n.uv()
    c = n.clamp(1 - n.abs(v * 2 - 1))
    f = n.noise(u * 1.7 - n.param("flow"), v * 2.4, n.param("seed"), detail=5, rough=0.65, distort=0.9)
    f = n.smooth(0.3, 0.7, f)
    er = n.param("erode")
    k = n.smooth(er * 1.2 - 0.1, er * 1.2 + 0.25, f + c * 0.35) * n.smooth(0.0, 0.5, c) * n.attr()
    n.out(alpha=n.clamp(k * 0.85), glow=k * n.smooth(0.6, 1.0, v + (f - 0.5) * 0.4) * 0.16)


def build(fx: Fx) -> None:
    fx.mat("wet", m_wet)
    fx.mat("stain", m_stain)
    fx.mat("flash", "orb", soft=5, hot=1.2, core=0.12)
    for j in range(3):
        fx.mat(f"smoke{j}", m_smoke, seed=4.1 * j)
    r = np.random.default_rng(21)
    n = 13
    fx.c = dict(a=np.arange(n) * TAU / n + r.normal(0, 0.13, n), h=r.uniform(0.55, 1.15, n), w=r.uniform(0.08, 0.13, n))
    m = 34
    fx.d = dict(a=r.uniform(0, TAU, m), out=r.uniform(0.6, 3.0, m), up=r.uniform(3.0, 6.8, m), s=0.02 + 0.06 * r.uniform(0, 1, m) ** 2,
                z=r.uniform(0.2, 1.2, m))


def ball(fx: Fx, p: np.ndarray, s: float, v: np.ndarray) -> None:
    """A drop that stretches along its flight."""
    d = v / (np.linalg.norm(v) + 1e-6)
    ln = s * (1.0 + 0.35 * min(np.linalg.norm(v), 5.0))
    q = np.linspace(-1, 1, 8)
    rad = s * np.sqrt(np.clip(1 - q * q, 0.0, 1)) * (0.75 + 0.25 * q) + 0.002
    fx.tube(p[None] + d[None] * q[:, None] * ln, rad, "wet", e=0.12, seg=8)


def crown(fx: Fx, t: float) -> None:
    """One sheet of ink with a tall point at every jet. It leaps up, leans out and falls back."""
    tall = 1.45 * ease_out(remap(t, -0.06, 0.24), 2.0) * (1 - ss(0.26, 0.66, t))
    if tall < 0.05:
        return
    base = 0.22 + 0.36 * ease_out(remap(t, 0, 0.6), 2)
    lean = 0.45 + 1.0 * t
    na, nk = 240, 14
    a = np.linspace(0, TAU, na, endpoint=False)
    spike = np.zeros(na)
    for q, h, w in zip(fx.c["a"], fx.c["h"], fx.c["w"]):
        d = np.abs((a - q + PI) % TAU - PI)
        spike = np.maximum(spike, h * (0.75 * np.exp(-((d / w) ** 1.3)) + 0.25 * np.exp(-((d / (2.4 * w)) ** 2))))
    high = tall * (0.10 + 0.90 * spike)
    k = np.linspace(0, 1, nk)
    z = high[:, None] * k[None, :]
    r = base + lean * z ** 1.6 * 0.62 + 0.03 * np.sin(a * 7)[:, None] * k[None, :]
    v = np.stack([r * np.cos(a)[:, None], r * np.sin(a)[:, None], z], -1).reshape(-1, 3)
    # The lip of the sheet catches the light, so the points stay readable on dark ground.
    e = np.tile(ss(0.55, 1.0, k) ** 2, na) * np.repeat(0.35 + 0.65 * spike, nk)
    fx.mesh(v, fx._grid(na, nk, closed=True), "wet", None, e, smooth=True)
    for q, h in zip(fx.c["a"], fx.c["h"]):  # A drop hangs on each point and then flies on.
        zz = tall * (0.1 + 0.9 * h) * 1.02
        rr = base + lean * zz ** 1.6 * 0.62 + 0.5 * t * t
        ball(fx, np.array([rr * math.cos(q), rr * math.sin(q), zz]), 0.05 + 0.03 * h, np.array([math.cos(q), math.sin(q), 1.5 - 3 * t]))


def frame(fx: Fx, t: float, i: int) -> None:
    t = t * 0.93  # The last frame still holds a trace of ink.
    s = 0.035 + t * 0.62  # Seconds.
    fx.set("stain", size=0.52 * ease_out(remap(t, -0.03, 0.55), 2.0), erode=remap(t, 0.42, 1.0), wet=1 - ss(0.3, 0.8, t))
    fx.plane((0, 0, 0), 2.7, "stain")

    crown(fx, t)

    d, dry = fx.d, 1.02 - ss(0.55, 0.97, t)
    for a, out, up, sz, z0 in zip(d["a"], d["out"], d["up"], d["s"], d["z"]):
        z = z0 * 0.6 + up * s - 0.5 * G * s * s
        if z <= 0:
            continue
        r = 0.1 + out * s * 0.75
        ball(fx, np.array([r * math.cos(a), r * math.sin(a), z]), sz * dry, np.array([out * math.cos(a), out * math.sin(a), up - G * s]))

    # Three wisps of mist carry the spirit away.
    g = remap(t, 0.08, 1.0)
    if 0 < g < 1:
        for j in range(3):
            q = np.linspace(0, 1, 40)
            z = 0.1 + (0.4 + 2.5 * ease_out(g, 1.8) * (0.8 + 0.15 * j)) * q + 0.5 * g
            x = (j - 1) * 0.30 + 0.20 * np.sin(q * 4.5 + j * 2.1 + 2.5 * g) * (0.3 + q) + 0.12 * (j - 1) * q
            p = np.stack([x, 0.1 * q - 0.05 * j, z], 1)
            fx.set(f"smoke{j}", flow=1.6 * g, erode=0.15 + 0.85 * g)
            fx.ribbon(p, (0.62 - 0.15 * q) * np.sin(np.clip(q * 1.1 + 0.05, 0, 1) * PI) ** 0.6 + 0.01, f"smoke{j}", e=1 - ss(0.7, 1.0, g))

    f = pulse(t, -0.08, 0.02, 0.22)
    if f > 0:
        fx.set("flash", gain=1.3 * f)
        fx.plane((0, 0, 1.1), (2.2, 0.16), "flash", face=True, rot=0.5)
        fx.plane((0, 0, 1.1), 1.2, "flash", face=True)
