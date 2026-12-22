"""Whirling Kick. One full turn of wind blades with a bright leading edge. Dust is pulled round."""
import numpy as np
from wx import *
from effects.mountain import m_puff

META = dict(id="whirl", size=(384, 384), frames=22, fps=34, view="top", span=7, palette="earth",
            anchor=(0.5, 0.5), blur=2, bloom=0.45)

START = -0.5
TURN = TAU * 1.12
R = 2.55
# Each blade: start radius, end radius, width, lag in radians, length in radians, gain.
BLADES = ((2.35, 2.95, 1.00, 0.55, 2.6, 0.9), (1.75, 2.25, 0.85, 1.5, 2.4, 1.0), (1.15, 1.75, 0.66, 2.6, 2.6, 1.0), (0.65, 1.15, 0.50, 0.9, 3.0, 1.0))


def head_at(t: float) -> float:
    return START + TURN * ease_out(remap(t, -0.02, 0.42), 1.9)


def build(fx: Fx) -> None:
    fx.mat("ink", "ink", su=3.0, sv=7, cover=0.88)
    fx.mat("ink2", "ink", su=3.0, sv=9, cover=0.75, seed=4)
    fx.mat("main", "edge", su=2.2, sv=9, hot=3.0)
    for q in range(len(BLADES)):
        fx.mat(f"b{q}", "edge", su=2.0, sv=8, hot=1.3, seed=2 + q * 3, rim=0.8)
    fx.mat("line", "glow", soft=1.5)
    fx.mat("puff", m_puff, grain=1.25)
    fx.mat("spark", "glow", soft=1.2)
    fx.mat("orb", "orb", soft=4, hot=0.8)
    fx.mat("core", "orb", soft=2.2, hot=0.0)
    r = np.random.default_rng(6)
    n = 190
    fx.k = r.uniform(0.0, 1.0, n)
    fx.rr = np.where(r.uniform(size=n) < 0.65, r.uniform(2.2, 2.75, n), r.uniform(0.8, 2.2, n))
    fx.sp, fx.out = r.uniform(0.6, 2.2, n), r.uniform(0.05, 0.75, n)
    fx.ln, fx.w = 0.10 + 0.65 * r.uniform(0, 1, n) ** 3, 0.010 + 0.020 * r.uniform(0, 1, n) ** 2
    n = 130
    fx.pk, fx.pr, fx.ps = r.uniform(0, 1, n), r.uniform(1.9, 2.55, n), r.uniform(0.7, 1.5, n)
    fx.po, fx.pe = r.uniform(0.0, 0.45, n), r.uniform(0.75, 1.0, n)


def spiral(fx: Fx, a0: float, a1: float, r0: float, r1: float, width: np.ndarray, mat: str, e: np.ndarray, z: float, n: int = 110) -> None:
    """A blade whose radius grows from tail to head, so the set reads as a spiral and not as rings."""
    s = np.linspace(0, 1, n)
    fx.arc(r0 + (r1 - r0) * s ** 1.2, a0, a1, width, mat, e=e, z=z, n=n, u=(0, (a1 - a0) / 2.2))


def frame(fx: Fx, t: float, i: int) -> None:
    head = head_at(t)
    die = remap(t, 0.36, 1.06)
    s = np.linspace(0, 1, 110)
    press = np.sin(PI * np.clip(s * 0.93 + 0.0, 0, 1) ** 1.5) ** 0.75 * ss(1.0, 0.90, s)  # The weight sits just behind the head.
    fade = 1 - ss(0.55, 1.0, die)
    tail = max(START, head - 5.6 + 1.6 * float(ss(0.3, 0.9, t)))
    grow = 0.28 * ease_out(die, 2)

    fx.set("core", gain=0.14 * pulse(t, -0.05, 0.12, 0.6))
    fx.plane((0, 0, -0.5), 5.6, "core")

    # Dust lags behind the blade and drifts out.
    born = 0.42 * (1 - (1 - fx.pk) ** (1 / 1.9))
    ag = t - born
    k = clamp(ag / 0.55)
    on = (ag > 0) & (k < 1)
    if on.any():
        a = START + TURN * fx.pk + 1.1 * ease_out(k, 2)
        rad = fx.pr + fx.po * ease_out(k, 2)
        p = np.stack([np.cos(a) * rad, np.sin(a) * rad, 0 * a + 0.05], 1)
        fx.set("puff", time=1.5 * t, cover=0.8, lift=0.50, gain=0.0)
        fx.dots(p[on], (fx.ps * (0.6 + 0.9 * k))[on], "puff", e=(clamp(1.15 - 0.95 * k) * fx.pe * ss(0, 0.1, k))[on])

    fx.set("ink", erode=0.10 + 0.95 * die, flow=0.5 * t)
    spiral(fx, tail, head - 0.05, R - 0.45, R - 0.02 + grow, 1.30 * press, "ink", 0.5 + 0.5 * s, -0.4)
    fx.set("ink2", erode=0.18 + 0.95 * die, flow=0.8 * t)
    spiral(fx, max(START, head - 4.6), head - 0.8, 0.8, 1.65 + grow, 0.85 * press, "ink2", 0.5 + 0.5 * s, -0.4)

    # The inner blades run behind the kick at their own pace.
    for q, (r0, r1, w, lag, ln, g) in enumerate(BLADES):
        h = head - lag + 0.9 * ease_out(die, 1.6)
        a0 = max(START - 0.2, h - ln)
        if h - a0 < 0.15:
            continue
        dq = clamp(die * (1.25 - 0.08 * q))
        fx.set(f"b{q}", erode=0.18 + 0.85 * dq, flow=1.2 * t, gain=1.5 * g * (1 - dq) ** 0.8)
        if q == 0:
            continue  # The main blade below takes this place.
        spiral(fx, a0, h, r0 - 0.25, r1 + grow * 0.7, w * press, f"b{q}", (0.1 + 0.9 * s ** 1.3) * fade, -0.2 + 0.05 * q)

    fx.set("main", erode=0.06 + 0.88 * die, flow=1.3 * t, gain=1.6 * (1 - 0.6 * die))
    spiral(fx, tail, head, R - 0.40, R + 0.08 + grow, 1.10 * press + 0.02, "main", (0.04 + 1.0 * s ** 2.4) * fade, 0.12)

    # Fine wind lines on many radii.
    for q, (dr, lag, ln, w) in enumerate(((0.30, 0.15, 2.6, 0.045), (0.52, 0.9, 1.9, 0.028), (-1.28, 0.3, 2.2, 0.035), (-0.72, 0.1, 2.0, 0.03),
                                          (0.40, 3.2, 1.6, 0.03), (-1.75, 0.6, 2.8, 0.03), (0.64, 2.3, 1.2, 0.022))):
        g = clamp(1 - die * (1.2 + 0.1 * q))
        h = head - lag + 0.5 * die
        a0 = max(START, h - ln)
        if g > 0 and h - a0 > 0.1:
            fx.arc(R + dr + grow + 0.10 * np.linspace(-1, 0, 60), a0, h, w, "line", n=60, bias=0.5, z=0.1, e=np.linspace(0, 1, 60) ** 2 * 1.5 * g)

    # The heel: a flare that rides the head of the blade.
    f = float(ss(-0.02, 0.05, t) * (1 - ss(0.34, 0.50, t)))
    if f > 0:
        c = ((R - 0.12) * math.cos(head), (R - 0.12) * math.sin(head), 0.3)
        fx.set("orb", gain=1.3 * f)
        fx.plane(c, 2.0, "orb")
        fx.plane(c, (0.5, 2.6), "orb", rot=head)

    born = 0.42 * (1 - (1 - fx.k) ** (1 / 1.9))
    ag = t - born
    lf = clamp(1 - ag / 0.50) * (ag > 0)
    on = lf > 0
    if on.any():
        go = ease_out(ag[on] * 1.9, 2.2)
        a = START + TURN * fx.k[on] + fx.sp[on] * go * 0.8
        rad = np.minimum(fx.rr[on] + fx.out[on] * go * 1.2, 3.1)
        p = np.stack([np.cos(a) * rad, np.sin(a) * rad, 0 * a + 0.2], 1)
        d = np.stack([-np.sin(a) + 0.35 * fx.out[on] * np.cos(a), np.cos(a) + 0.35 * fx.out[on] * np.sin(a), 0 * a], 1)
        l = lf[on]
        fx.sparks(p, d, "spark", fx.ln[on] * (0.35 + l), fx.w[on] * (0.3 + l), 3.4 * l ** 1.2)
