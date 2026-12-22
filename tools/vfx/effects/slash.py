"""Crescent Slash. A brush stroke of ink with a white hot cutting edge."""
import numpy as np
from wx import *

META = dict(id="slash", size=(384, 384), frames=22, fps=36, view="top", span=8.8, palette="metal",
            anchor=(0.38, 0.5), blur=2)

A0, A1 = -1.75, 1.55  # The blade sweeps from below to above the aim direction.


def build(fx: Fx) -> None:
    fx.mat("ink", "ink", su=2.2, sv=7, cover=0.8)
    fx.mat("main", "edge", su=1.3, sv=8, hot=3.4)
    fx.mat("under", "edge", su=2.4, sv=13, hot=0.6, seed=4)
    fx.mat("thin", "glow", soft=1.5)
    fx.mat("spark", "glow", soft=1.2)
    fx.mat("flash", "orb", soft=5, hot=1.0)
    r = np.random.default_rng(3)
    n = 150
    k = r.uniform(0.05, 1, n) ** 0.8
    fx.k = k
    fx.a = lerp(A0, A1, k)
    fx.sp = r.uniform(2.2, 7.5, n)
    fx.kick = r.normal(0.35, 0.3, n)
    fx.rr = r.uniform(2.6, 3.5, n)
    fx.ln = 0.12 + 0.9 * r.uniform(0, 1, n) ** 3
    fx.w = 0.010 + 0.022 * r.uniform(0, 1, n) ** 2


def frame(fx: Fx, t: float, i: int) -> None:
    sweep = ease_out(remap(t, 0.0, 0.30), 2.6)
    die = remap(t, 0.24, 1.0)
    head = lerp(A0, A1, sweep)
    n = 90
    s = np.linspace(0, 1, n)

    # The stroke is thin at both ends and heavy at two thirds, like a brush press.
    press = np.sin(np.clip(s, 0, 1) ** 0.75 * PI) ** 0.8
    R = 3.25 + 0.35 * ease_out(die, 2)
    fade = 1 - ss(0.6, 1.0, die)

    fx.set("ink", erode=0.12 + 0.95 * die, flow=0.4 * t)
    fx.arc(R - 0.12, A0 - 0.1, head, 1.75 * press, "ink", n=n, z=-0.3, e=0.55 + 0.5 * s)

    fx.set("main", erode=0.05 + 0.85 * die, flow=1.4 * t, gain=1.6 * (1 - 0.6 * die))
    fx.arc(R, A0, head, 1.7 * press + 0.02, "main", n=n, e=(0.10 + 1.0 * s ** 1.5) * fade)

    fx.set("under", erode=0.25 + 0.75 * die, flow=2.2 * t, gain=1.1 * (1 - die))
    fx.arc(R * 0.80, A0 + 0.25, head - 0.08, 0.95 * press, "under", n=n, z=-0.1, e=s ** 1.2 * fade)

    # Fine cut lines trail the blade at different radii.
    for q, (dr, lag, w) in enumerate(((0.32, 0.05, 0.05), (0.55, 0.22, 0.03), (-1.05, 0.12, 0.035), (-1.4, 0.3, 0.025))):
        g = clamp(1 - die * (1.3 + 0.25 * q))
        if g > 0:
            fx.set("thin", gain=1.0)
            fx.arc(R + dr + 0.5 * die, A0 + 0.5 + 0.3 * die, max(head - lag, A0 + 0.51), w, "thin", n=60, bias=0.5,
                   e=np.linspace(0, 1, 60) ** 2.2 * 1.5 * g)

    # Sparks leave the edge when the blade passes them.
    born = 0.30 * (1 - (1 - fx.k) ** (1 / 2.6))
    age = t - born
    live = (age > 0) & (age < 0.62)
    if live.any():
        a, ag = fx.a[live], age[live]
        tang = np.stack([-np.sin(a), np.cos(a), 0 * a], 1)
        rad = np.stack([np.cos(a), np.sin(a), 0 * a], 1)
        d = tang + rad * fx.kick[live][:, None]
        travel = fx.sp[live] * (1 - np.exp(-5.0 * ag)) / 5.0 * 1.6
        p = rad * (fx.rr[live] * 1.0)[:, None] + d * travel[:, None]
        life = 1 - ag / 0.62
        fx.sparks(p, d, "spark", length=fx.ln[live] * (0.35 + life), width=fx.w[live] * (0.3 + life), e=4.0 * life ** 1.2)

    # The strike flash sits where the edge meets the aim line.
    f = pulse(t, 0.05, 0.16, 0.42)
    if f > 0:
        fx.set("flash", gain=1.4 * f)
        fx.plane((R - 0.1, 0.3, 0.2), 3.4, "flash")
        fx.plane((R - 0.1, 0.3, 0.2), (0.7, 6.0), "flash", rot=0.12)
