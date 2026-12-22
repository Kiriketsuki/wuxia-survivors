"""Thousand Palms. A storm of palm prints of light, and one great palm to close it.

palmshot.py also imports the palm material of this file.
"""
import os
import sys
from typing import Any

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wx import *
from flame import hand

META = dict(id="palms", size=(448, 320), frames=26, fps=30, view="top", span=8.4, palette="gold",
            anchor=(0.06, 0.5), blur=2, bloom=0.24)

SPREAD = 0.43   # Half angle of the cone in radians.
FLIGHT = 0.20   # Share of the effect that one palm spends in the air.


def m_palm(n: Any) -> None:
    """Palm print. The attribute e is its life from 1 to 0. wc and ws let a loop move the noise in a circle."""
    u, v = n.uv()
    x, y = (u * 2 - 1) * 1.7, (v * 2 - 1) * 1.7
    e = n.attr()
    wx_, wy = n.param("wc", 0.0), n.param("ws", 0.0)
    f = n.smooth(0.3, 0.7, n.noise(x * 1.1 + wx_, y * 3.0 + wy, n.param("seed", 0.0), detail=5, rough=0.62, distort=0.5))
    back = n.smooth(0.2, -1.0, x)
    # The dark halo is ink. It separates palms that overlap.
    hx, hy = x + (f - 0.5) * 0.35 * back, y + (f - 0.5) * 0.22 * back
    d, cr = hand(n, hx, hy)
    # A second look, shifted towards the light, gives the slope. So the fingers and the palm look round.
    d2, _ = hand(n, hx + 0.045, hy + 0.055 * n.param("flip", 1.0))
    slope = n.sqrt(n.smooth(0.02, -0.20, d)) - n.sqrt(n.smooth(0.02, -0.20, d2))
    ins = n.smooth(0.02, -0.02, d)
    lit = n.smooth(1.0, 0.86, e)                       # Fades in the burn line only when the palm dies.
    keep = n.smooth(-0.06, 0.06, e * 1.2 - f * 0.95 - 0.06)
    burn = n.smooth(0.30, 0.04, e * 1.2 - f * 0.95 - 0.06) * lit
    core = n.exp(n.abs(d + 0.012) * -62.0)
    band = n.exp(n.abs(d) * -17.0)
    halo = n.exp(n.max(d, 0.0) * -5.5) * (1 - ins) * n.smooth(1.65, 1.1, n.length(x, y))
    relief = n.clamp(d * -4.2)
    fill = (0.05 + 0.20 * f * f * f + 0.20 * relief + 1.5 * n.clamp(slope)) * (1 - 0.85 * cr) * n.smooth(-1.0, 0.1, x)
    root = n.smooth(-0.95, -0.45, x)
    g = n.param("gain", 1.0)
    n.out(glow=(core * 1.8 + band * 0.30 + halo * 0.05 + ins * (fill * 0.05 + burn * 0.45)) * keep * root * g,
          alpha=n.clamp((ins * 0.92 + halo * 0.75 * n.exp(n.max(d, 0.0) * -5.0)) * keep * root), body=fill * ins * g)


def build(fx: Fx) -> None:
    for k in range(5):
        fx.mat("palm%d" % k, m_palm, seed=k * 3.7)
    fx.mat("wake", "streak", su=1.6, sv=6, hot=0.7, soft=1.2)
    fx.mat("ink", "ink", su=2.0, sv=6, cover=0.75)
    fx.mat("line", "glow", soft=1.4)
    fx.mat("ring", "shock", width=0.5, hot=0.8, rough=0.10)
    fx.mat("orb", "orb", soft=4, hot=0.8)
    fx.mat("spark", "glow", soft=1.2)
    r = np.random.default_rng(12)
    spots: list[tuple[float, float]] = []
    while len(spots) < 13:   # The best of many tries keeps the palms apart, so every hand reads.
        a, q = r.uniform(-1, 1, 80) * SPREAD, np.sqrt(r.uniform(.14, 1, 80)) * 6.3
        c = np.stack([q * np.cos(a), np.clip(q * np.sin(a), -1.9, 1.9)], 1)
        far = np.ones(80) if not spots else np.min([np.hypot(c[:, 0] - s[0], (c[:, 1] - s[1]) * 1.25) for s in spots], 0)
        spots.append(tuple(c[int(np.argmax(far))]))
    order = np.argsort([math.hypot(*s) + r.normal(0, 1.3) for s in spots])
    fx.p = []
    for k, j in enumerate(order):
        x, y = spots[j]
        fx.p.append(dict(x=x, y=y, born=0.36 * (k / 13) ** 0.9 - 0.02, size=float(r.uniform(1.85, 2.25)), flip=1 if k % 2 else -1,
                         roll=float(r.normal(0, .16)), z=k * 0.05, m=k % 4))
    fx.p.append(dict(x=5.55, y=0.0, born=0.27, size=4.2, flip=1, roll=0.0, z=1.2, m=4))
    n = 210
    fx.sp = dict(i=r.integers(0, 14, n), a=r.normal(0, .8, n), v=r.uniform(1.0, 4.0, n), w=.011 + .024 * r.uniform(0, 1, n) ** 2,
                 l=r.uniform(.14, .34, n), s=r.uniform(.12, .42, n))


def frame(fx: Fx, t: float, i: int) -> None:
    P = fx.p
    fx.set("ink", erode=0.30 + 0.75 * float(ss(0.35, 0.95, t)), flow=t)
    for p in P:
        big = p["size"] > 4
        life = 0.50 if big else 0.42
        age = t - p["born"]
        fl = FLIGHT * (1.15 if big else 1)
        if not 0 < age < fl + life:
            continue
        a = math.atan2(p["y"], p["x"])
        go = float(ease_out(age / fl, 1.9))
        die = float(remap(age, fl + 0.05, fl + life))
        r1 = math.hypot(p["x"], p["y"])
        rr = lerp(0.35, r1, go) + 0.35 * die
        c = np.array([rr * math.cos(a), rr * math.sin(a), p["z"]])
        sz = p["size"] * lerp(0.25, 1.0, float(ease_out(age / fl, 1.5))) * (1 + 0.10 * die)
        d = np.array([math.cos(a), math.sin(a), 0.0])
        e = 1.0 - die
        key = "palm%d" % p["m"]
        fx.set(key, wc=-1.2 * t, flip=p["flip"], gain=1.0 if big else 0.95)
        fx.plane(c, (sz, sz * p["flip"]), key, e=e, rot=a + p["roll"])

        # Wake: one soft fibre strip and three hard lines, longest in mid flight.
        ln = min(rr - 0.2, (3.4 if big else 2.3)) * (1 - float(ss(fl * 0.7, fl + 0.12, age)) * 0.9)
        if ln > 0.15:
            s = np.linspace(0, 1, 24)[:, None]
            tail = c - d * (sz * 0.20 + ln) * (1 - s) - d * sz * 0.16 * s - np.array([0, 0, .02])
            fx.set("wake", flow=2.5 * t, erode=0.38, gain=0.5)
            fx.ribbon(tail, sz * 0.46 * s[:, 0] ** 0.5, "wake", e=s[:, 0] ** 1.6 * (1 - die))
            fx.ribbon(tail - np.array([0, 0, 2.0]), sz * 0.60 * s[:, 0] ** 0.5, "ink", e=0.75 * s[:, 0] ** .5 * (1 - s[:, 0]) ** .3 * (1 - die))
            nrm = np.array([-d[1], d[0], 0])
            for q in (-1, 0.15, 1):
                fx.ribbon(tail + nrm * q * sz * 0.20, 0.045, "line", e=s[:, 0] ** 2 * 1.0 * (1 - die))

        # A thin ring opens in front of the palm when it lands.
        k = (age - fl * 0.55) / 0.24
        if 0 < k < 1:
            fx.set("ring", gain=0.75 * (1 - k) ** 1.4, radius=0.30 + 0.62 * float(ease_out(k, 2)))
            fx.plane(c + d * sz * 0.10 - np.array([0, 0, .03]), (sz * 0.62, sz * 1.15), "ring", rot=a)

    # Sparks fly from each landing point.
    S = fx.sp
    at = np.array([p["born"] + FLIGHT * 0.6 for p in P])[S["i"]]
    age = t - at
    ok = (age > 0) & (age < S["l"])
    if ok.any():
        g = age[ok]
        bx, by = np.array([[p["x"], p["y"]] for p in P])[S["i"]][ok].T
        a = np.arctan2(by, bx) + S["a"][ok]
        d = np.stack([np.cos(a), np.sin(a), 0 * a], 1)
        big = np.array([p["size"] for p in P])[S["i"]][ok]
        pos = np.stack([bx, by, 0 * bx + 2], 1) + d * (0.22 * big + S["v"][ok] * (1 - np.exp(-7 * g)) / 7 * 3.2)[:, None]
        f = 1 - g / S["l"][ok]
        keep = pos[:, 0] < 7.5
        fx.sparks(pos[keep], d[keep], "spark", length=(S["s"][ok] * (.3 + f))[keep], width=(S["w"][ok] * f)[keep], e=(3.5 * f)[keep])

    f = pulse(t, -0.05, 0.06, 0.46)
    if f > 0:
        fx.set("orb", gain=1.2 * f)
        fx.plane((0.35, 0, 2), 1.6, "orb")
