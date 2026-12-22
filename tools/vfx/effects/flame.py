"""Blazing Palm. A palm strike throws a cone of fire, and its front is a burning hand for a moment.

palms.py and palmshot.py also import the hand shape of this file.
"""
import os
import sys
from typing import Any

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wx import *
from dragon import Geo, leaf, taper

META = dict(id="flame", size=(448, 384), frames=24, fps=30, view="top", span=9.4, palette="fire",
            anchor=(0.08, 0.5), blur=2, bloom=0.4)

HALF = 0.62  # Half opening angle of the cone in radians.

# Finger: base x, base y, tip x, tip y, base radius, tip radius. The hand points to +x, about 2 units long.
FINGERS = ((.36, .33, 1.12, .58, .112, .080), (.42, .115, 1.34, .19, .118, .082), (.41, -.105, 1.28, -.17, .114, .080),
           (.34, -.31, 1.00, -.50, .100, .068), (-.22, .36, .40, .90, .150, .098))


def capsule(n: Any, x: Any, y: Any, f: tuple[float, ...]) -> tuple[Any, Any]:
    """Distance to a tapered finger, and the place along it from 0 to 1."""
    ax, ay, bx, by, r0, r1 = f
    dx, dy = bx - ax, by - ay
    k = n.clamp(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy))
    return n.length(x - (ax + k * dx), y - (ay + k * dy)) - (r0 + k * (r1 - r0)), k


def hand(n: Any, x: Any, y: Any, soft: float = 0.05) -> tuple[Any, Any]:
    """Signed distance to an open hand (negative inside), and dark creases from 0 to 1."""
    px, py = n.abs(x - 0.02) - 0.24, n.abs(y - 0.01) - 0.22
    d = n.length(n.max(px, 0.0), n.max(py, 0.0)) + n.min(n.max(px, py), 0.0) - 0.225
    heel, _ = capsule(n, x, y, (-.62, -.01, -.30, .0, .20, .32))
    d = n._m("SMOOTH_MIN", d, heel, 0.12)
    crease: Any = 0.0
    for i, f in enumerate(FINGERS):
        c, k = capsule(n, x, y, f)
        d = n._m("SMOOTH_MIN", d, c, soft if i < 4 else 0.13)
        inside = n.smooth(0.0, -0.03, c)
        for at in ((.38, .70) if i < 4 else (.62,)):
            crease = n.max(crease, n.smooth(0.045, 0.012, n.abs(k - at)) * inside)
    # Heart, head and life lines make it a palm, not a glove.
    for cx, cy, r, lo, hi in ((.62, .42, .56, -.42, .30), (.10, -.95, .98, -.38, .24), (-.28, .48, .50, -.35, .38)):
        q = n.abs(n.length(x - cx, y - cy) - r)
        crease = n.max(crease, n.smooth(0.026, 0.006, q) * n.smooth(lo - .05, lo + .06, y) * n.smooth(hi + .05, hi - .06, y)
                       * n.smooth(-.42, -.30, x) * n.smooth(.40, .30, x))
    return d, crease


def m_hand(n: Any) -> None:
    """A hand made of fire. Its outline is clear in front and tears into flames at the wrist."""
    u, v = n.uv()
    t, er = n.param("time", 0.0), n.param("erode", 0.0)
    x0, y0 = (u * 2 - 1) * 1.8, (v * 2 - 1) * 1.8
    back = n.smooth(0.75, -0.9, x0)
    w1 = n.noise(x0 * 1.5 + t * 2.5, y0 * 2.2, t, detail=4, rough=0.6) - 0.5
    w2 = n.noise(x0 * 1.5 + t * 2.5, y0 * 2.2, t + 7.7, detail=4, rough=0.6) - 0.5
    amt = 0.12 + back * 0.55 + er * 0.5
    x, y = x0 + w1 * amt, y0 + w2 * amt
    d, cr = hand(n, x, y)
    f = n.smooth(0.3, 0.7, n.noise(x0 * 1.3 + t * 5.0, y0 * 4.2, t * 0.7, detail=5, rough=0.65, distort=0.6))
    keep = n.smooth(er * 1.4 - 0.25, er * 1.4 + 0.02, f + 0.10)
    ins = n.smooth(0.03, -0.03, d)
    deep = n.clamp(d * -5.0)
    rim = n.exp(n.abs(d) * -26.0)
    halo = n.exp(n.max(d, 0.0) * -6.0) * (1 - ins)
    tail = n.smooth(-1.35, -0.7, x0)
    light = ins * (0.10 + 0.75 * f * f * f * (1 - 0.35 * deep)) * (1 - 0.6 * cr) + rim * (0.7 + 1.7 * f)
    n.out(glow=(light * 0.6 + halo * 0.14) * keep * tail * n.param("gain", 1.0),
          alpha=n.clamp(ins * keep * n.smooth(-1.0, -0.2, x0) * 0.86), body=light * 0.8)


def m_cone(n: Any) -> None:
    """Fire sheet on a polar strip. u is the radius, v the angle. Black smoke borders the fire."""
    u, v = n.uv()
    fl, er = n.param("flow", 0.0), n.param("erode", 0.0)
    a = n.noise(u * 3.2 - fl, v * 3.4, fl * 0.35, detail=6, rough=0.62, distort=0.9)
    b = n.noise(u * 1.6 - fl * 1.2, v * 12.0, 4.0, detail=4, rough=0.6)
    s = n.smooth(0.30, 0.70, a * 0.65 + b * 0.35)
    c = n.clamp(1 - n.abs(v * 2 - 1))
    front = n.smooth(1.0, 0.80, u + (s - 0.5) * 0.35)
    birth = n.smooth(er - 0.22, er + 0.30, u + (s - 0.5) * 0.5)
    dens = s * 1.15 + c * 0.55 - 0.66
    k = n.smooth(0.0, 0.55, dens) * front * birth
    vein = n.smooth(0.05, 0.20, k) * n.smooth(0.55, 0.22, k)
    smoke = n.smooth(-0.28, 0.02, dens) * front * birth
    n.out(glow=(k ** 1.6 * 0.62 + vein * (0.30 + 0.5 * n.clamp(er)) * s) * n.attr() * n.param("gain", 1.0),
          alpha=n.clamp(smoke * n.param("cover", 0.75) * n.attr()), body=k * k * 0.4 * (1 - 0.6 * n.clamp(er)))


def m_lick(n: Any) -> None:
    """One curling flame. Bright edges and a dark red heart, like a woodblock print."""
    u, v = n.uv()
    x, y, z = n.pos()
    c = n.abs(v * 2 - 1)
    er = n.param("erode", 0.0)
    s = n.smooth(0.3, 0.7, n.noise(x * 1.7 - er, y * 1.7, z, detail=4))
    a = n.attr()
    k = n.smooth(0.0, 0.25, a * 1.3 - s * 0.8 - 0.05)
    root = n.smooth(0.0, 0.30, u)
    edge = n.smooth(0.35, 0.95, c) * n.smooth(1.0, 0.96, c)
    light = (0.16 + 0.75 * s * (1 - u)) + edge * 1.1
    n.out(glow=light * 0.8 * k * root * n.param("gain", 1.0), alpha=n.clamp(k * root * 0.65), body=light * 0.4)


def build(fx: Fx) -> None:
    fx.mat("hand", m_hand)
    fx.mat("cone", m_cone)
    fx.mat("lick", m_lick)
    fx.mat("ink", "ink", su=2.6, sv=6, cover=0.8)
    fx.mat("streak", "streak", su=3, sv=9, hot=1.4)
    fx.mat("smoke", "mist", grain=2.2, r1=0.95)
    fx.mat("orb", "orb", soft=4, hot=1.0)
    fx.mat("ring", "shock", hot=0.6, rough=0.16, width=0.5)
    fx.mat("spark", "glow", soft=1.2)
    r = np.random.default_rng(5)
    n = 64
    fx.lk = dict(a=np.concatenate([r.uniform(-1, 1, n - 24) * HALF, np.sign(r.uniform(-1, 1, 24)) * r.uniform(.75, 1.12, 24) * HALF]),
                 r=np.sqrt(r.uniform(.06, 1, n)) * 5.6, l=r.uniform(1.1, 2.6, n), w=r.uniform(.34, .72, n),
                 c=r.uniform(.5, 2.0, n), d=r.uniform(-.04, .10, n), life=r.uniform(.42, .72, n), p=r.uniform(0, 6, n))
    m = 260
    fx.lk["r"] = fx.lk["r"] * (1 - 0.33 * np.abs(fx.lk["a"]) / HALF)   # Wide flames stay inside the frame.
    fx.em = dict(a=r.normal(0, .55, m) * HALF * 1.2, v=r.uniform(3.5, 9.0, m), b=r.uniform(.0, .42, m), l=r.uniform(.22, .55, m),
                 w=.011 + .034 * r.uniform(0, 1, m) ** 3, k=r.uniform(0, 6, m), s=r.uniform(.1, .5, m))


def frame(fx: Fx, t: float, i: int) -> None:
    push = float(ease_out(remap(t, 0.0, 0.36), 2.4))
    die = float(remap(t, 0.34, 0.95))

    # Scorch stroke on the ground, one broad brush pull from the hero.
    s = np.linspace(0, 1, 60)
    fx.set("ink", erode=0.22 + 0.85 * die, flow=0.4 * t)
    fx.ribbon(np.stack([0.2 + s * 6.1 * push, 0 * s, 0 * s - 2], 1), 4.6 * s ** 0.8 * push + 0.3, "ink", e=1 - 0.35 * s)

    # Cone of fire. The mesh is polar, so the fire streams away from the palm.
    R = 0.8 + 5.7 * push
    nu, nv = 40, 25
    u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij")
    for q, (k, seed, g) in enumerate(((1.0, 0.0, 1.0), (0.86, 3.3, 0.8))):
        ang = (v * 2 - 1) * HALF * 1.3 * k * (0.55 + 0.45 * u)
        rr = 0.12 + u * R * k * (1.0 - 0.20 * (v * 2 - 1) ** 2)
        p = np.stack([rr * np.cos(ang), rr * np.sin(ang), np.full_like(u, -1.0 + q * 0.3)], -1).reshape(-1, 3)
        fx.mat("cone%d" % q, m_cone)
        fx.set("cone%d" % q, flow=seed + 3.0 * t + 1.1 * push, erode=-0.35 + 1.62 * float(remap(t, 0.22, 1.04)), gain=g * (1 - 0.3 * die), cover=0.8 if q == 0 else 0.1)
        fx.mesh(p, fx._grid(nu, nv), "cone%d" % q, np.stack([u.ravel(), v.ravel()], 1), 1.0)

    # The burning hand leads the cone and then opens into loose flames.
    er = float(ss(0.30, 0.86, t))
    if er < 0.99:
        size = 8.3 * (0.22 + 0.78 * float(ease_out(remap(t, 0, 0.34), 1.8)))
        cx = 0.5 + 3.6 * push + 0.6 * die
        fx.set("hand", time=1.4 * t, erode=er, gain=1.15 * float(ss(-0.02, 0.05, t)))
        fx.plane((cx, 0, 1.0), size, "hand", rot=-0.06)

    # Curling flames ride out of the cone and stay a little longer than the hand.
    L, geo = fx.lk, Geo()
    m = np.linspace(0, 1, 16)
    for a, r0, ln, w, c, d, life, ph in zip(L["a"], L["r"], L["l"], L["w"], L["c"], L["d"], L["life"], L["p"]):
        born = 0.36 * (1 - (1 - min(r0 / 5.8, .99)) ** (1 / 2.4)) + d
        age = (t - born) / life
        if not 0 < age < 1:
            continue
        g = float(ease_out(age, 2.5))
        turn = (1 if a > 0 else -1) * c * (0.5 + 0.7 * age)
        head = a + turn * m ** 1.7 + 0.32 * np.sin(m * 6 - t * 20 + ph) * m
        step = ln * (0.3 + 0.7 * g) / 15
        x = np.cumsum(np.cos(head)) * step
        y = np.cumsum(np.sin(head)) * step
        rr = r0 + 1.0 * g
        p = np.stack([rr * math.cos(a) + x, rr * math.sin(a) + y, 0 * x], 1)
        leaf(geo, p, w * (0.4 + 0.6 * g) * taper(16, .35, .7), e=float((1 - age) ** 0.7 * ss(0, .12, age)))
    fx.set("lick", erode=t * 2, gain=0.8)
    geo.emit(fx, "lick")

    # Smoke rolls off the edge at the end.
    if t > 0.25:
        g = pulse(t, 0.25, 0.62, 1.0)
        for q, (x, y, sz) in enumerate(((3.0, 1.75, 2.8), (3.2, -1.75, 2.8), (5.2, 0.6, 3.0), (4.9, -1.1, 2.7))):
            fx.mat("smoke%d" % q, "mist", grain=2.2, r1=0.95, seed=q * 5.0)
            fx.set("smoke%d" % q, time=t * 1.8, cut=0.22 + 0.22 * die, cover=1.0 * g, gain=0.05 * g, lift=0.0)
            fx.plane((x + 0.8 * die, y * (1 + 0.15 * die), 1.4 + q * .01), sz * (0.8 + 0.35 * die), "smoke%d" % q)

    # Embers.
    E = fx.em
    age = t - E["b"]
    ok = (age > 0) & (age < E["l"])
    if ok.any():
        a, g = E["a"][ok], age[ok]
        d = np.stack([np.cos(a), np.sin(a), 0 * a], 1)
        n = np.stack([-np.sin(a), np.cos(a), 0 * a], 1)
        wob = np.sin(g * 15 + E["k"][ok])[:, None]
        p = d * (0.4 + E["v"][ok] * (1 - np.exp(-3.6 * g)) / 3.6 * 2.6)[:, None] + n * wob * 0.16
        f = 1 - g / E["l"][ok]
        keep = p[:, 0] < 7.3
        fx.sparks((p + [0, 0, 2])[keep], (d + n * np.cos(g * 15 + E["k"][ok])[:, None] * .7)[keep], "spark",
                  length=(E["s"][ok] * (.3 + f))[keep], width=(E["w"][ok] * (.4 + .6 * f))[keep], e=(3.6 * f)[keep])

    f = pulse(t, -0.06, 0.04, 0.22)
    if f > 0:
        fx.set("orb", gain=1.6 * f)
        fx.plane((0.5, 0, 2), 2.3, "orb")
        fx.set("ring", radius=0.2 + 0.7 * ease_out(t / 0.22, 2), gain=1.2 * f)
        fx.plane((0.75, 0, 0.5), (1.6, 4.4), "ring")
