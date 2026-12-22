"""Blood Art. Two crimson crescents cross. Then the dark mist and the drops flow back to the centre."""
import os
import sys
from typing import Any

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wx import *
from dragon import Geo

META = dict(id="blood", size=(384, 384), frames=24, fps=30, view="top", span=7.8, palette="blood",
            anchor=(0.45, 0.5), place=(0.3, 0.5), blur=2, bloom=0.36)

Arr = np.ndarray
CX = 0.35  # The cut crosses a little ahead of the target point.


def m_liquid(n: Any) -> None:
    """Heavy blood on a crescent strip. The outer edge v=1 is a sharp cut, the inner side runs into drips."""
    u, v = n.uv()
    fl, er = n.param("flow", 0.0), n.param("erode", 0.0)
    sd = n.param("seed", 0.0)
    drip = n.smooth(0.25, 0.75, n.noise(u * 13.0 + sd, v * 1.3 + fl * 0.6, sd, detail=3, rough=0.5))
    fine = n.noise(u * 30.0 + sd, v * 2.5 + fl, sd + 2.0, detail=3, rough=0.6)
    a = n.attr()
    # h is the thickness of the liquid. The strip exists where h is above 0.
    h = v - 0.74 + drip * 0.98 * n.smooth(0.0, 0.7, v + 0.25) - 0.10 * fine - (1 - a) * 0.9 - er * (0.35 + 1.1 * drip)
    k = n.smooth(0.0, 0.035, h) * n.smooth(1.0, 0.985, v)
    lip = n.smooth(0.15, 0.03, h) * k                            # Surface tension makes a bright rim.
    wave = n.noise(u * 7.0 - fl * 1.5, v * 5.0 + drip, sd + 5.0, detail=4, rough=0.6, distort=0.8)
    shine = n.smooth(0.53, 0.62, wave) * n.smooth(0.10, 0.35, h)
    cut = n.smooth(0.90, 0.985, v) * n.smooth(er * 1.1 - 0.1, er * 1.1 + 0.1, fine + 0.15)
    deep = n.smooth(0.1, 0.8, h)
    body = 0.10 + 0.62 * deep * wave + 0.95 * shine + 0.55 * lip
    n.out(alpha=n.clamp(k * 0.96), body=body, glow=(lip * 0.45 + cut * k * n.param("hot", 3.2) + shine * k * 0.25) * n.smooth(0.0, 0.25, a))


def m_drop(n: Any) -> None:
    """Wet drop: dark core, one hard highlight and a red rim."""
    nx, ny, nz = n.nrm()
    d = n.clamp(nx * -0.45 + ny * 0.60 + nz * 0.66)
    r = n.rim(0.4)
    n.out(body=(0.16 + 0.30 * d + n.smooth(0.90, 0.97, d) * 2.4 + (r ** 2.5) * 0.9) * n.attr(), opaque=True)


def m_swirl(n: Any) -> None:
    """Dark mist arm on a ribbon. u runs from the rim to the centre."""
    u, v = n.uv()
    fl = n.param("flow", 0.0)
    c = n.clamp(1 - n.abs(v * 2 - 1))
    s = n.smooth(0.3, 0.7, n.noise(u * 3.0 - fl, v * 3.2, n.param("seed", 0.0), detail=5, rough=0.62, distort=0.6))
    k = n.smooth(0.05, 0.5, s * 0.8 + c * 0.7 - 0.45) * n.attr()
    vein = n.smooth(0.06, 0.2, k) * n.smooth(0.5, 0.2, k)
    n.out(alpha=n.clamp(k * 0.85), body=0.06 * s, glow=vein * 0.42 * n.param("gain", 1.0))


def build(fx: Fx) -> None:
    for k in range(2):
        fx.mat("liq%d" % k, m_liquid, seed=3.0 + k * 11.0)
    fx.mat("ink", "ink", su=2.0, sv=7, cover=0.85)
    fx.mat("drop", m_drop)
    fx.mat("swirl", m_swirl)
    fx.mat("line", "glow", soft=1.4)
    fx.mat("orb", "orb", soft=4, hot=1.6)
    fx.mat("spark", "glow", soft=1.2)
    r = np.random.default_rng(21)
    n = 150
    fx.dr = dict(k=np.arange(n) % 2, s=r.uniform(.08, 1.0, n), v=r.uniform(.8, 4.4, n), a=r.normal(.25, .45, n),
                 r=.022 + .085 * r.uniform(0, 1, n) ** 3.4, l=r.uniform(.45, .9, n), o=r.uniform(-.35, .1, n))
    m = 170
    fx.sy = dict(k=np.arange(m) % 2, s=r.uniform(.05, 1, m), v=r.uniform(1.2, 5.0, m), a=r.normal(.5, .4, m), l=r.uniform(.14, .34, m), n=r.uniform(.1, .5, m))
    # Unit ball for the drops.
    th, ph = np.meshgrid(np.linspace(0, PI, 7), np.linspace(0, TAU, 11), indexing="ij")
    fx.ball = np.stack([np.cos(th), np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph)], -1).reshape(-1, 3)
    fx.ballf = [(i * 11 + k, i * 11 + k + 1, (i + 1) * 11 + k + 1, (i + 1) * 11 + k) for i in range(6) for k in range(10)]


def blade(k: int, s: Any) -> tuple[Arr, Arr, Arr]:
    """Outer edge of crescent k at s from 0 to 1, with the outward normal and the direction of travel."""
    R, w = 2.95, 1.14
    mid = 0.0
    a = mid + (s * 2 - 1) * w * (1 if k == 0 else -1)
    # Both arcs share the crossing point. Each one leans, so together they form an X.
    p = np.stack([R * np.cos(a) - R, R * np.sin(a), 0 * a], -1)
    nr = np.stack([np.cos(a), np.sin(a), 0 * a], -1)
    tg = np.stack([-np.sin(a), np.cos(a), 0 * a], -1) * (1 if k == 0 else -1)
    lean = 0.66 if k == 0 else -0.66
    c = np.array([CX + 0.75, 0, 0])
    return rot2(p, lean) + c, rot2(nr, lean), rot2(tg, lean)


def frame(fx: Fx, t: float, i: int) -> None:
    ctr = np.array([CX, 0.0, 0.0])
    pull = float(ease_in(remap(t, 0.44, 0.92), 2.0))

    for k, at in enumerate((-0.035, 0.11)):
        go = float(ease_out(remap(t, at, at + 0.17), 2.2))
        if go <= 0.01:
            continue
        die = float(remap(t, at + 0.24, 0.86))
        s = np.linspace(0.0, go, 80)
        p, nr, _ = blade(k, s)
        z = 0.4 + k * 0.4
        # The stroke is heavy in the middle and pointed at both ends.
        press = np.sin(np.clip(s, 0, 1) * PI) ** 0.95 * np.clip((go - s) / 0.12 + 0.25, 0, 1) ** 0.5
        shrink = 1 - 0.55 * pull
        q = (p - ctr) * shrink + ctr + nr * 0.25 * die * (1 - pull)
        q[:, 2] = z
        wd = 1.75 * press + 0.02
        n = len(s)
        cols = np.linspace(0, 1, 7)
        for mat, w2, dz, back in (("ink", 1.22, -0.6, 0.12), ("liq%d" % k, 1.0, 0.0, 0.0)):
            v = q[:, None] + nr[:, None] * (((cols[None] - 1) * w2 * wd[:, None]) - back)[..., None] + np.array([0, 0, dz])
            uv = np.stack([np.repeat(s, 7), np.tile(cols, n)], 1)
            if mat == "ink":
                fx.set("ink", erode=0.18 + 0.95 * die, flow=0.3 * t)
            else:
                fx.set(mat, flow=0.9 * t, erode=0.02 + 1.0 * die, hot=3.4 * (1 - 0.75 * die))
            fx.mesh(v.reshape(-1, 3), fx._grid(n, 7), mat, uv, np.repeat(0.45 + 0.55 * press, 7))
        # A white flash line runs along the cut while it opens.
        f = float(1 - ss(at + 0.10, at + 0.34, t))
        if f > 0:
            fx.set("line", gain=1.0)
            fx.ribbon(q + nr * 0.02 + [0, 0, .1], 0.09 * press, "line", e=3.0 * f * s ** 2 / max(go, .1) ** 2)
            fx.ribbon(q + nr * (0.22 + 0.4 * die) + [0, 0, .1], 0.045 * press, "line", e=1.4 * f * s)
            fx.ribbon(q + nr * (0.42 + 0.7 * die) + [0, 0, .1], 0.028 * press, "line", e=0.9 * f * s)

    # Flash at the crossing point when the second cut lands.
    f = pulse(t, 0.14, 0.22, 0.46)
    if f > 0:
        fx.set("orb", gain=1.1 * f)
        fx.plane(ctr + [0.75, 0, 2], 2.0, "orb")
        for a in (0.66, -0.66):
            fx.plane(ctr + [0.75, 0, 2], (0.30, 4.2), "orb", rot=a)

    # Drops leave the cuts, slow down and then fall back to the centre.
    D, geo = fx.dr, Geo()
    live, t = t, i / (META["frames"] - 1)       # Averaged sub-frames would show each drop twice.
    for j in range(len(D["s"])):
        k = int(D["k"][j])
        born = (-0.035, 0.11)[k] + 0.17 * D["s"][j] ** 1.4
        age = t - born
        if age <= 0:
            continue
        p, nr, tg = blade(k, np.array([D["s"][j]]))
        d = nr[0] * math.cos(D["a"][j]) + tg[0] * math.sin(D["a"][j]) * 1.2
        out = D["v"][j] * (1 - math.exp(-4.5 * age)) / 4.5 * 2.6
        q = p[0] + nr[0] * D["o"][j] + d * out
        back = float(ease_in(remap(t, 0.42 + 0.16 * D["l"][j], 0.80 + 0.15 * D["l"][j]), 2.2))
        rel = q - ctr
        rel = rot2(rel[None], 1.5 * back)[0] * (1 - back)
        vel = d * D["v"][j] * math.exp(-4.5 * age) - rel * back * 3.0
        sp = float(np.linalg.norm(vel))
        vel = vel / (sp + 1e-6)
        rad = D["r"][j] * min(1.0, age * 14) * (1 - 0.75 * back)
        if back > 0.97:
            continue
        st = 1 + min(sp * 0.9, 2.6)
        side = np.array([-vel[1], vel[0], 0])
        b = fx.ball
        w = 1 - 0.35 * np.clip(-b[:, 0], 0, 1) * min(st - 1, 1)        # A tail behind a fast drop.
        v = np.outer(b[:, 0] * st, vel) + np.outer(b[:, 1] * w, side) + np.outer(b[:, 2] * w, [0, 0, 1.0])
        geo.add(v * rad + ctr + rel + [0, 0, 1.6], fx.ballf)
    geo.emit(fx, "drop")
    t = live

    # Fine spray flies off both cuts.
    S = fx.sy
    born = np.where(S["k"] == 0, -0.035, 0.11) + 0.17 * S["s"] ** 1.6
    age = t - born
    ok = (age > 0) & (age < S["l"])
    for k in range(2):
        j = ok & (S["k"] == k)
        if j.any():
            g = age[j]
            p, nr, tg = blade(k, S["s"][j])
            d = nr * np.cos(S["a"][j])[:, None] + tg * np.sin(S["a"][j])[:, None] * 1.4
            q = 1 - g / S["l"][j]
            fx.sparks(p + d * (S["v"][j] * (1 - np.exp(-6 * g)) / 6 * 3.0)[:, None] + [0, 0, 1.8], d, "spark",
                      length=S["n"][j] * (.3 + q), width=.024 * q + .004, e=2.6 * q)

    # Mist arms. They spread with the cuts, then turn and drain into the centre.
    m = float(ss(0.12, 0.40, t) * (1 - ss(0.84, 1.0, t)))
    if m > 0.01:
        s = np.linspace(0, 1, 50)
        for k in range(6):
            a0 = k * TAU / 6 + 0.35 + 2.6 * t + 2.2 * pull
            R = (2.2 + 0.5 * (k % 2)) * (0.55 + 0.45 * float(ss(0.1, 0.45, t))) * (1 - 0.72 * pull)
            r = R * (1 - s) ** 0.8 + 0.05
            a = a0 + 2.7 * s ** 1.3 * (0.6 + 0.8 * pull + 0.4 * t)
            p = np.stack([CX + r * np.cos(a), r * np.sin(a), 0 * s - 0.5 + 0.01 * k], 1)
            fx.set("swirl", flow=-2.2 * t, gain=0.7 + 1.3 * pull)
            fx.ribbon(p, 1.05 * np.sin(s * PI * 0.9 + 0.15) * (1 - 0.45 * pull), "swirl", e=m * np.sin(np.clip(s * 1.1, 0, 1) * PI) ** 0.5, u=(k * 1.7, k * 1.7 + 1.0))
            if pull > 0.02:
                fx.ribbon(p + [0, 0, .5], 0.05, "line", e=0.8 * m * pull ** .5 * s * (1 - 0.6 * pull))

    # The last drop of light closes the effect.
    f = pulse(t, 0.66, 0.86, 1.0)
    if f > 0:
        fx.set("orb", gain=0.55 * f)
        fx.plane(ctr + [0, 0, 2], 1.5 * (1.2 - 0.5 * pull), "orb")
