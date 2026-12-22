"""Seven String Wave. A spirit zither lies across the aim line. Each plucked string throws a wave of sound."""
import numpy as np
from wx import *

META = dict(id="guqin", size=(384, 384), frames=22, fps=30, view="top", span=8.4, palette="water",
            anchor=(0.14, 0.5), blur=1, bloom=0.42)

X = np.linspace(0.18, 1.56, 7)      # Place of each string along the aim.
LEN = np.linspace(2.75, 2.35, 7)    # Half length of each string.
PLUCK = np.array([0.40, 0.32, 0.25, 0.19, 0.13, 0.08, 0.04])  # The front string sounds first.
POWER = np.array([0.75, 0.45, 0.85, 0.45, 0.95, 0.5, 1.1])  # Every second note is loud.
APEX = -2.2


def m_crest(n: Shader) -> None:
    """A sound wave front. v=1 leads. Thin ripple lines follow it and u runs across the fan."""
    u, v = n.uv()
    e = n.attr()
    sd = n.param("seed", 0.0)
    f = n.noise(u * 3.2, v * 7.0, sd, detail=5, rough=0.62, distort=0.2)
    fib = n.smooth(0.30, 0.70, f)
    beat = n.noise(u * 22.0, v * 1.6, sd + 5.0, detail=2)  # A tremble across the front, like a held note.
    er = n.param("erode", 0.0)
    k = n.smooth(er * 1.2 - 0.18, er * 1.2 + 0.16, f * 0.8 + v * 0.25)
    ripple = n.sin(v * v * 46.0 + (beat - 0.5) * 2.2) * 0.5 + 0.5
    body = ((v ** 1.9) * (0.10 + fib * 0.95) * (0.40 + (ripple ** 2.0) * 0.9) + n.smooth(0.72, 0.97, v) * 0.7)
    lip = n.smooth(0.91, 0.975, v) * n.smooth(1.0, 0.985, v) * n.param("hot", 2.2) * n.smooth(er - 0.25, er + 0.05, beat)
    n.out(glow=(body + lip) * k * e * n.param("gain", 1.0))


def m_wood(n: Shader) -> None:
    """The lacquer body. Black with faint grain along the strings and a lit edge."""
    u, v = n.uv()
    x, y, z = n.pos()
    e = n.attr()
    g = n.smooth(0.42, 0.72, n.noise(x * 7.0, y * 0.7, 1.0, detail=4, rough=0.6))
    er = n.param("erode", 0.0)
    k = n.smooth(er * 1.2 - 0.12, er * 1.2, n.noise(x * 2.2, y * 1.1, 6.0, detail=4) * 0.9 + 0.08)
    n.out(body=(0.03 + g * 0.16 + n.smooth(0.90, 1.0, e) * 0.9) * n.param("gain", 1.0), alpha=n.clamp(k * 0.90 * n.param("show", 1.0)))


def body_shape() -> np.ndarray:
    """The outline of a guqin: a long board with two waists on the hero side and the far side."""
    y = np.linspace(-1, 1, 90)
    w = 1.02 - 0.10 * (y + 1) / 2
    for c, d, s in ((0.38, 0.17, 0.10), (-0.66, 0.15, 0.08)):
        w = w - d * np.exp(-((np.abs(y - c) / s) ** 2.6))
    w = w * (1 - np.clip((np.abs(y) - 0.93) / 0.07, 0, 1) ** 3 * 0.35)
    return np.stack([w, y * 3.05], 1)


def build(fx: Fx) -> None:
    fx.mat("crest", m_crest)
    fx.mat("wood", m_wood)
    fx.mat("ink", "ink", su=2.0, sv=9, cover=0.92)
    fx.mat("core", "glow", soft=1.1)
    fx.mat("veil", "glow", soft=0.7)
    fx.mat("spark", "glow", soft=1.2)
    fx.mat("bead", "orb", soft=3.0, hot=2.0)
    fx.mat("flash", "orb", soft=3.5, hot=0.6)
    r = np.random.default_rng(8)
    n = 150
    fx.q = r.integers(0, 7, n)
    fx.y = r.uniform(-1, 1, n)
    fx.sp = r.uniform(1.5, 6.5, n)
    fx.w = r.uniform(0.008, 0.024, n)
    fx.shape = body_shape()


def board(fx: Fx, t: float) -> None:
    s = fx.shape
    grow = ease_out(remap(t, -0.07, 0.06), 2)
    mid = 0.87
    pts = np.stack([np.stack([mid + s[:, 0] * k, s[:, 1] * grow, 0 * s[:, 0] - 0.1], 1) for k in (-1, -0.93, 0, 0.93, 1)], 1)
    n = len(s)
    ends = np.where(np.abs(s[:, 1]) > 3.0, 1.0, 0.0)
    e = np.stack([np.ones(n), np.maximum(ends, 0.86), ends, np.maximum(ends, 0.86), np.ones(n)], 1)
    fx.set("wood", erode=0.24 * ss(0.44, 0.5, t) + 0.34 * remap(t, 0.48, 0.88), show=ss(-0.05, 0.03, t), gain=1.0 + 1.2 * pulse(t, 0.0, 0.05, 0.2))
    fx.mesh(pts.reshape(-1, 3), fx._grid(n, 5), "wood", None, e.ravel())
    hui = np.linspace(-0.86, 0.86, 13) * 3.0 * grow  # Thirteen pearl studs mark the notes.
    fade = 1 - ss(0.5, 0.75, t)
    fx.dots(np.stack([np.full(13, mid + 0.80), hui, np.full(13, 0.3)], 1), np.where(np.arange(13) == 6, 0.20, 0.13), "bead", e=0.7 * fade)


def string(fx: Fx, t: float, q: int) -> None:
    y = np.linspace(-1, 1, 80)
    L = LEN[q] * ease_out(remap(t, -0.03, 0.06), 1.6)
    if L < 0.1:
        return
    age = t - PLUCK[q]
    die = remap(t, 0.50 + 0.03 * q, 0.78 + 0.03 * q)
    env = np.cos(y * PI / 2) ** 0.8
    tip = np.cos(y * PI / 2) ** 0.22 * ss(0, 0.12, 1 - np.abs(y) - die * 1.20 + 0.12)

    def line(off: np.ndarray, w: float, e: float, mat: str = "core", z: float = 0.3) -> None:
        fx.ribbon(np.stack([X[q] + off, y * L, 0 * y + z], 1), w, mat, e=e * tip)

    slack = 0.16 * (1 - ss(0.0, 0.07, t)) * np.sin(y * 7 + q * 1.7)
    if age < 0:  # The finger pulls the string back before it lets go.
        pull = -0.17 * ss(-0.07, 0.0, age)
        line(slack + pull * (1 - np.abs(y)) ** 0.9, 0.042, 1.5)
        return
    ring = 0.25 * np.exp(-4.6 * age)
    mode = env * 0.85 + 0.22 * np.cos(y * PI * 1.5) - 0.10 * np.cos(y * PI * 2.5)
    if ring > 0.02:
        for ph, w, e in ((1.0, 0.024, 1.0), (-1.0, 0.024, 1.0), (0.5, 0.016, 0.45), (-0.5, 0.016, 0.45)):
            line(ring * ph * mode, w, e * min(1, ring / 0.08))
        fx.ribbon(np.stack([X[q] + 0 * y, y * L, 0 * y + 0.25], 1), 2.1 * ring * np.abs(mode) + 0.01, "veil", e=0.30 * tip)
    line(0 * y, 0.036, 1.3 + 3.0 * np.exp(-9 * age), z=0.35)


def wave(fx: Fx, t: float, q: int) -> None:
    p = remap(t, PLUCK[q], PLUCK[q] + 0.60)
    if not 0 < p < 1:
        return
    pw = POWER[q]
    n = 120
    go = ease_out(p, 1.45)
    r = lerp(X[q] - APEX + 0.05, 8.55, go)
    half = np.arcsin(min(0.95, lerp(2.3, 3.75, go) / r))
    s = np.linspace(0, 1, n)
    a = np.linspace(-half, half, n)
    cap = np.sin(PI * s) ** 0.75
    front = r + 0.11 * (vnoise(s * 26, p * 3.0, seed=q) - 0.5) * (0.3 + p) * cap - 0.35 * (np.abs(s * 2 - 1) ** 3) * (0.3 + go)
    fade = (1 - p) ** 0.7 * ss(0.02, 0.14, p) * pw
    width = (0.40 + 1.75 * go * pw ** 1.5) * cap + 0.02
    arc = dict(a0=a[0], a1=a[-1], n=n, center=(APEX, 0))
    fx.set("ink", erode=0.10 + 0.85 * p ** 1.2)
    fx.arc(front - 0.10, width=(width * 1.25 + 0.12) * ss(0.08, 0.4, p), mat="ink", z=-0.5 + 0.01 * q, u=(q * 1.7, q * 1.7 + 1.2), **arc)
    fx.arc(front, width=width, mat="crest", z=0.5 + 0.01 * q, e=fade * (0.25 + 0.85 * cap) * 1.35, u=(q * 2.3, q * 2.3 + 1), **arc)
    for d, w, e in ((0.13, 0.022, 0.9), (0.24, 0.016, 0.55), (0.33, 0.012, 0.3)):
        fx.arc(front + d * (0.4 + 0.8 * p), width=w, mat="core", z=0.6, e=fade * cap ** 2 * e, bias=0.5, **arc)


def frame(fx: Fx, t: float, i: int) -> None:
    board(fx, t)
    for q in range(7):
        wave(fx, t, q)
    for q in range(7):
        string(fx, t, q)
    # Each pluck gives a small flash at the finger.
    f = np.array([pulse(t, c - 0.02, c + 0.015, c + 0.13) for c in PLUCK])
    if f.max() > 0:
        fx.dots(np.stack([X + 0.1, 0 * X, 0 * X + 0.8], 1), 1.1 + 0.6 * POWER, "flash", e=0.55 * f)

    age = t - PLUCK[fx.q]
    life = clamp(1 - age / 0.42)
    live = (age > 0) & (life > 0)
    if live.any():
        ag, y0 = age[live], fx.y[live]
        d = np.stack([np.ones(len(ag)), y0 * 0.55, 0 * ag], 1)
        go = fx.sp[live] * (1 - np.exp(-4 * ag)) / 1.6
        p = np.stack([X[fx.q[live]] + 0.1, y0 * 2.0, 0 * ag + 0.7], 1) + d * go[:, None]
        fx.sparks(p, d, "spark", length=0.12 + 0.9 * fx.sp[live] / 6.5 * life[live] ** 2, width=fx.w[live], e=3.0 * life[live])
