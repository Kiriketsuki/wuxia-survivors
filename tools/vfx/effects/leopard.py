"""Leopard Rush. A spirit leopard pounces to +x, tears three times and burns away into speed lines."""
import os
import sys
from typing import Any

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wx import *
from dragon import Geo, burn, crom, cutout, grid, lamp, leaf, loft, rod, taper

META = dict(id="leopard", size=(512, 320), frames=20, fps=30, view="top", span=9.4, palette="fire",
            anchor=(0.08, 0.5), blur=2, bloom=0.42)

Arr = np.ndarray
SIZE = 1.26   # World units for one model unit. The body from chest to hip is about 2 units long.


def m_fur(n: Any) -> None:
    """Burning coat with broken rosettes. uv is (length along the part, angle or side)."""
    u, v = n.uv()
    x, y, z = n.pos()
    d, r = lamp(n)
    # Rows of cells, every second row shifted by half. Noise bends them, so they do not look printed.
    w1, w2 = n.noise(u * 4.0, v * 4.0, 1.0, detail=2) - 0.5, n.noise(u * 4.0, v * 4.0, 8.0, detail=2) - 0.5
    ca, cb = u * n.param("su", 3.4) + w1 * 0.7, v * n.param("sv", 4.0) + w2 * 0.7
    odd = n.fract(n.floor(ca) * 0.5)
    c = n.length(n.fract(ca) - 0.5, n.fract(cb + odd) - 0.5) + (n.noise(u * 11.0, v * 11.0, 5.0, detail=2) - 0.5) * 0.42
    gap = n.noise(u * 9.0, v * 9.0, 4.0, detail=1)
    inner = n.param("inner", 0.20)
    ring = n.smooth(inner - 0.05, inner, c) * n.smooth(0.42, 0.37, c) * n.smooth(0.34, 0.42, gap)
    ring = ring * n.param("spots", 1.0) * n.attr()
    hair = n.smooth(0.30, 0.70, n.noise(u * 7.0, v * 40.0, 7.0, detail=3))
    keep, hot = burn(n, n.param("life", 1.0))
    core = n.smooth(inner, inner - 0.1, c)              # Each rosette has a glowing heart.
    coat = (0.05 + 1.75 * d ** 2.4 * (0.35 + 1.2 * hair)) * (1 + 0.8 * core * n.param("spots", 1.0))
    light = coat * (1 - 0.93 * ring) + (r ** 3.4) * 3.0 + hot * 2.4
    cutout(n, light * n.param("gain", 1.0), keep)


def m_flick(n: Any) -> None:
    """Fire that streams off the coat. Bright edges and a red heart."""
    u, v = n.uv()
    x, y, z = n.pos()
    c = n.abs(v * 2 - 1)
    s = n.smooth(0.3, 0.7, n.noise(x * 1.3, y * 3.0, n.param("time", 0.0), detail=4))
    k = n.smooth(0.0, 0.35, 1.05 - u - s * 0.55) * n.smooth(0.0, 0.10, u)
    edge = n.smooth(0.40, 0.95, c) * n.smooth(1.0, 0.95, c)
    n.out(glow=(0.20 + 0.35 * s + edge * 0.85) * k * n.attr() * n.param("gain", 1.0), alpha=n.clamp(k * 0.35 * n.attr()), body=0.15)


def m_claw(n: Any) -> None:
    """Claw rip. White cut, burning edges, black torn ground inside."""
    u, v = n.uv()
    c = n.clamp(1 - n.abs(v * 2 - 1))
    s = n.smooth(0.3, 0.7, n.noise(u * 7.0, v * 1.6, n.param("seed", 0.0), detail=5, rough=0.7))
    er = n.param("erode", 0.0)
    k = n.smooth(0.0, 0.10, c - 0.30 * s - er * 0.75)
    lip = n.smooth(0.0, 0.05, c - 0.30 * s - er * 0.75) * n.smooth(0.34, 0.06, c - 0.30 * s - er * 0.75)
    n.out(glow=(lip * 1.5 + k * n.param("hot", 1.0) * 2.4) * n.attr(), alpha=n.clamp(k * 0.92), body=0.02)


def head_parts() -> dict[str, Geo]:
    """Snarling head. x forward, y up, z to the viewer. The skull is about 0.8 long."""
    fur, dark, bone, muz = Geo(), Geo(), Geo(), Geo()
    loft(fur, [(-.56, -.05, .08, .10, .08), (-.42, -.02, .22, .27, .25), (-.20, .03, .23, .26, .30), (.0, .05, .20, .18, .30), (.16, .03, .15, .12, .23),
               (.32, .01, .125, .12, .17), (.47, -.01, .115, .13, .16), (.55, -.02, .05, .07, .09)], 30, 26)
    rod(dark, [(.49, .09, 0), (.555, .05, 0), (.55, -.01, 0)], [.035, .05, .02], n=8)
    for q in (-1, 1):
        rod(muz, [(.53, -.05, .06 * q), (.44, -.07, .14 * q), (.26, -.05, .19 * q)], [.01, .07, .10, .06, .005], n=14, e=0)
        rod(muz, [(.30, .12, .14 * q), (.14, .20, .20 * q), (-.10, .25, .22 * q)], [.005, .04, .05, .03, .005], n=12, e=0)
        # Round ears with a dark inside.
        p = np.array([(-.20, .20, .19 * q), (-.28, .34, .23 * q), (-.36, .39, .24 * q)])
        rod(fur, p, [.12, .10, .025], n=10, seg=12, e=0)
        rod(dark, p[1:] + [.03, -.03, .06 * q], [.06, .02], n=5)
        rod(dark, [(.26, .06, .20 * q), (.16, .10, .245 * q), (.02, .14, .29 * q)], [.012, .042, .015], n=8)
        for x in (.46, .30):
            ln = .30 if x > .4 else .13
            rod(bone, [(x, -.09, .11 * q), (x + .01, -.09 - ln * .6, .12 * q), (x - .02, -.09 - ln, .11 * q)], [.038, .026, .002], n=7)
    return dict(fur=fur, dark=dark, bone=bone, muz=muz)


def jaw_parts() -> dict[str, Geo]:
    fur, bone, red = Geo(), Geo(), Geo()
    loft(fur, [(-.05, -.02, .07, .15, .24), (.20, -.03, .05, .11, .18), (.40, -.02, .05, .11, .13), (.50, .0, .03, .06, .06)], 18, 18)
    for q in (-1, 1):
        rod(bone, [(.42, .0, .09 * q), (.44, .14, .095 * q), (.41, .23, .09 * q)], [.036, .022, .002], n=7)
    rod(red, [(.0, .04, 0), (.2, .07, 0), (.38, .07, 0), (.50, -.02, 0)], [.07, .08, .06, .02], n=12)
    return dict(fur=fur, bone=bone, red=red)


def build(fx: Fx) -> None:
    fx.mat("fur", m_fur)
    fx.mat("limb", m_fur, su=8.0, sv=3.0, inner=-0.2)
    fx.mat("face", m_fur, su=9.0, sv=11.0, inner=-0.2)
    fx.mat("muz", m_fur, spots=0.0, gain=1.25)
    fx.mat("dark", "solid", lit=0.05, dark=0.0, rim=0.10)
    fx.mat("bone", "solid", lit=1.6, dark=0.7, rim=1.2)
    fx.mat("red", "solid", lit=0.5, dark=0.25, rim=0.5)
    fx.mat("flick", m_flick)
    fx.mat("ink", "ink", su=2.4, sv=8, cover=0.85)
    fx.mat("streak", "streak", su=2.2, sv=8, hot=0.9)
    fx.mat("line", "glow", soft=1.4)
    fx.mat("spark", "glow", soft=1.2)
    fx.mat("orb", "orb", soft=3.5, hot=1.4)
    fx.mat("ring", "shock", width=0.5, hot=0.5, rough=0.2)
    for k in range(3):
        fx.mat("claw%d" % k, m_claw, seed=k * 5.0)
    fx.head, fx.jaw = head_parts(), jaw_parts()
    r = np.random.default_rng(14)
    n = 70
    fx.ln = dict(y=r.uniform(-1.9, 1.9, n), b=r.uniform(-.05, .40, n), l=r.uniform(.8, 3.4, n), w=r.uniform(.014, .045, n), v=r.uniform(6, 13, n), x=r.uniform(-.2, 3.8, n))
    m = 200
    fx.em = dict(s=r.uniform(0, 1, m), o=r.normal(0, 1, (m, 2)), b=r.uniform(.30, .62, m), l=r.uniform(.16, .36, m), v=r.normal(0, 1, (m, 2)),
                 w=.010 + .026 * r.uniform(0, 1, m) ** 2, n=r.uniform(.10, .40, m))
    fx.fl = [(r.uniform(0, 1) ** .7, r.uniform(-1, 1), r.uniform(.6, 1.7), r.uniform(.12, .28), r.uniform(0, TAU)) for _ in range(84)]


# Two key poses, crouch and full stretch. All points are (x, y, z) in model units with the hip at x=0.
CROUCH = dict(spine=[(-.25, .02, 0), (.10, .22, 0), (.62, .40, 0), (1.15, .30, 0), (1.62, .10, 0), (1.98, .22, 0), (2.18, .34, 0)],
              fore=[(1.62, .24, .20), (1.45, -.52, .28), (1.72, -.86, .28), (2.02, -.80, .28)],
              hind=[(.12, .30, .18), (.62, -.32, .30), (.28, -.70, .30), (.70, -.88, .30)],
              tail=[(-.2, .08, 0), (-.75, .28, 0), (-1.05, .85, 0), (-1.0, 1.35, 0), (-.7, 1.55, 0)])
STRETCH = dict(spine=[(-.55, -.12, 0), (-.15, .04, 0), (.55, .10, 0), (1.35, .20, 0), (2.05, .32, 0), (2.50, .48, 0), (2.72, .52, 0)],
               fore=[(1.98, .36, .20), (2.38, -.42, .28), (2.98, -.46, .28), (3.40, -.36, .28)],
               hind=[(-.10, .10, .18), (-.80, -.52, .28), (-1.42, -.46, .28), (-1.86, -.74, .28)],
               tail=[(-.5, -.04, 0), (-1.1, .30, 0), (-1.75, .34, 0), (-2.35, .72, 0), (-2.75, .66, 0)])


def leopard(fx: Fx, at: Arr, k: float, pitch: float, life: float, gape: float, t: float, grow: float = 1.0) -> dict[str, Arr]:
    """Draw the animal. k goes from crouch (0) to full stretch (1)."""
    pose = {q: np.array(CROUCH[q]) * (1 - k) + np.array(STRETCH[q]) * k for q in CROUCH}

    def xf(v: Arr) -> Arr:
        v = v - np.array([1.2, 0, 0])
        v = rot_axis(v, (0, 1, 0), -0.22)
        v = rot_axis(v, (1, 0, 0), 0.38)
        return rot2(v, pitch) * SIZE * grow + at

    fur, limb, _dark, bone = Geo(), Geo(), Geo(), Geo()
    # Trunk: heavy shoulders, deep chest, tucked waist.
    c = crom(pose["spine"], 60)
    q = np.linspace(0, 1, 60)
    knots = [0, .08, .25, .45, .68, .84, 1]
    up = np.interp(q, knots, [.05, .24, .30, .25, .38, .31, .27])
    dn = np.interp(q, knots, [.05, .26, .29, .22, .44, .36, .27])
    wd = np.interp(q, knots, [.04, .23, .28, .25, .33, .24, .20])
    tg = np.gradient(c, axis=0)
    tg /= np.linalg.norm(tg, axis=1, keepdims=True)
    nr = np.stack([-tg[:, 1], tg[:, 0], 0 * q], 1)
    a = np.linspace(-PI, PI, 34)
    h = np.where(np.sin(a)[None] > 0, up[:, None], dn[:, None]) * np.sin(a)[None]
    v = c[:, None] + nr[:, None] * h[..., None] + np.array([0, 0, 1.0]) * (wd[:, None] * np.cos(a)[None])[..., None]
    belly = 1 - 0.8 * ss(-.45, -.9, np.sin(a))
    fur.add(v.reshape(-1, 3), grid(60, 34), np.stack([np.repeat(q * 2.9, 34), np.tile(a / PI, 60)], 1), np.tile(belly, 60))

    for side in (1, -1):
        for part, rad in (("fore", [.06, .24, .24, .19, .15, .125, .12, .13, .15]), ("hind", [.06, .27, .29, .25, .17, .125, .105, .12, .15])):
            p = pose[part] * np.array([1, 1, side])
            lag = 0.0 if side > 0 else (0.22 if part == "fore" else -0.20)      # The far legs run a little out of step.
            p = p + np.linspace(0, 1, 4)[:, None] * np.array([-lag, -.16 if side < 0 else 0, 0])
            Geo()
            rod(limb, p, rad, n=24, seg=14)
            d = (p[-1] - p[-2]) / np.linalg.norm(p[-1] - p[-2])
            w = np.array([-d[1], d[0], 0])
            for j in (-1, 0, 1):
                f0 = p[-1] + w * .07 * j + np.array([0, 0, .05 * j])
                rod(limb, [f0 - d * .05, f0 + d * .10 + w * .03 * j, f0 + d * .17 + w * .05 * j - w * .02], [.075, .085, .045], n=6, e=0)
                rod(bone, [f0 + d * .15 + w * .05 * j, f0 + d * .27 + w * .09 * j, f0 + d * .36 + w * .08 * j - w * .07], [.034, .022, .002], n=7)
    tl = crom(pose["tail"], 40)
    tl[:, 1] += 0.12 * np.sin(np.linspace(0, 6, 40) - t * 22) * np.linspace(0, 1, 40)
    rod(limb, tl[::3], [.10, .085, .08, .085, .06, .01], n=40, seg=12)

    for m in ("fur", "limb", "muz", "face"):
        fx.set(m, life=life)
    fur.emit(fx, "fur", xf)
    limb.emit(fx, "limb", xf)

    # Head at the end of the neck, level with the line of flight.
    ang = 0.05 + 0.06 * k
    base = c[-1] + np.array([.12, .02, 0])
    S = 1.18

    def hf(v: Arr) -> Arr:
        return xf(rot2(v, ang) * S + base)

    def jf(v: Arr) -> Arr:
        return hf(rot2(v, -0.25 - 0.75 * gape) + np.array([.04, -.13, 0]))

    if life > 0.35:
        for name in ("dark", "bone"):
            fx.head[name].emit(fx, name, hf)
        fx.jaw["bone"].emit(fx, "bone", jf)
        fx.jaw["red"].emit(fx, "red", jf)
        bone.emit(fx, "bone", xf)
    fx.head["fur"].emit(fx, "face", hf)
    fx.head["muz"].emit(fx, "muz", hf)
    fx.jaw["fur"].emit(fx, "muz", jf)
    wh = Geo()                                  # Whiskers bend back in the wind.
    for side in (-1, 1):
        for j in range(3):
            rod(wh, [(.46, -.04 - .03 * j, .15 * side), (.40, -.02 - .09 * j, .36 * side), (.05, .04 - .15 * j, .56 * side)], [.010, .008, .002], n=10, seg=5)
    if life > 0.6:
        wh.emit(fx, "bone", hf)
    return dict(spine=xf(c), up=up, dn=dn, eye=hf(np.array([[.15, .115, .27]]))[0], paw=xf(pose["fore"])[-1], tail=xf(tl))


def frame(fx: Fx, t: float, i: int) -> None:
    live, t = t, i / (META["frames"] - 1)       # The animal stays sharp. Only lines and fire get motion blur.
    go = float(ease_out(remap(t, 0.0, 0.42), 1.7))
    k = float(ss(0.0, 0.20, t))
    at = np.array([1.45 + 3.75 * go + 0.5 * remap(t, .42, 1), 0.10 + 0.62 * math.sin(go * PI) - 0.10 * go, 0.5])
    life = float(1 - ss(0.50, 0.80, t))
    pitch = 0.26 * (1 - 1.7 * go) * k

    grown = 0.30 + 0.70 * float(ss(-0.04, 0.17, t))
    if life > 0.01:
        L = leopard(fx, at, k * (1 - 0.18 * float(ss(.3, .5, t))), pitch, life, float(ss(0.05, 0.25, t)), t, grown)
        fx.set("orb", gain=1.0)
        fx.dots(L["eye"][None] + [0, 0, .5], .42, "orb", e=2.8 * life)

        # Fire streams off the back, the shoulders and the legs.
        t = live
        geo, sp = Geo(), L["spine"]
        m = np.linspace(0, 1, 12)
        for s, sd, ln, w, ph in fx.fl:
            j = int(s * 55)
            off = (L["up"][j] if sd > 0 else L["dn"][j]) * SIZE * 0.85 * sd
            x = sp[j, 0] - m * ln * (0.6 + 0.9 * go)
            y = sp[j, 1] + off * (1 + 0.35 * np.sin(m * 1.6)) + 0.10 * np.sin(m * 6 - t * 34 + ph) * m + 0.12 * m * np.sign(sd)
            leaf(geo, np.stack([x, y, 0 * x + -0.6], 1), w * 1.3 * taper(12, .3, .7), e=life * k)
        fx.set("flick", time=t * 5, gain=0.85)
        geo.emit(fx, "flick")
    t = live

    # Ink stroke and light streaks fill the way of the pounce.
    die = float(ss(0.30, 0.92, t))
    s = np.linspace(0, 1, 70)
    x1 = at[0] - 0.6
    y = 0.10 + 0.62 * np.sin(np.clip((s * x1 - 1.0) / 3.75, 0, 1) * PI) * 0.8
    pts = np.stack([lerp(-.2, x1, s), y, 0 * s - 2], 1)
    fx.set("ink", erode=0.16 + 0.9 * die, flow=0.8 * t)
    fx.ribbon(pts, 2.3 * np.sin(s * PI) ** .7 * grown, "ink", e=0.55 + 0.45 * s, u=(0, 1.6))
    for q, (dy, w, g) in enumerate(((0.45, 0.9, .9), (-0.35, 0.8, .8), (0.05, 1.3, .55))):
        fx.set("streak", flow=3.5 * t + q, erode=0.18 + 0.85 * die, gain=0.75)
        fx.ribbon(pts + [0, dy, 0.6 + .1 * q], w * s ** .7, "streak", e=g * 1.35 * s ** 1.3 * (1 - s) ** .5 * (1 - die), u=(q, q + 1.4))

    D = fx.ln
    x = D["x"] + D["v"] * np.maximum(t - D["b"], 0)
    f = np.clip((t - D["b"]) / 0.06, 0, 1) * np.clip(1 - (t - D["b"]) / 0.34, 0, 1)
    ok = (f > 0) & (x < 7.6) & (x - D["l"] * .75 > -.4)
    fx.sparks(np.stack([x, D["y"], 0 * x + 1], 1)[ok], np.tile([1.0, 0, 0], (int(ok.sum()), 1)), "line", length=D["l"][ok], width=D["w"][ok], e=1.5 * f[ok])

    # Three claw rips cross the target, one after the other.
    for q, (at0, a, cy) in enumerate(((0.38, -0.95, .30), (0.47, 0.80, -.25), (0.57, -0.15, .0))):
        g = remap(t, at0, at0 + 0.09)
        if g <= 0:
            continue
        d1 = float(remap(t, at0 + 0.10, at0 + (0.30, 0.32, 0.40)[q]))
        if d1 >= 1:
            continue
        fx.set("claw%d" % q, erode=d1 ** 1.3, hot=float(1 - ss(-0.1, 0.30, d1)) * 0.7)
        ln = 4.1
        for j in (-1, 0, 1):
            u = np.linspace(0, 1, 40) * float(ease_out(g, 2))
            bow = 0.42 * np.sin(u * PI)
            p = np.stack([(u - .5) * (ln - abs(j) * .5), j * 0.52 * (0.8 + .2 * u) + bow, 0 * u + 2.0 + q * .1], 1)
            p = rot2(p, a) + [6.25, cy, 0]
            fx.ribbon(p, 0.29 * np.sin(u * PI * .97 + .06) ** .8 * (1 if j == 0 else .72), "claw%d" % q, e=1.0)
        f = pulse(t, at0, at0 + 0.05, at0 + 0.2)
        if f > 0:
            fx.set("orb", gain=0.8 * f)
            fx.plane((6.25, cy, 3), 2.2, "orb")

    # Embers carry the shape away.
    E = fx.em
    age = t - E["b"]
    ok = (age > 0) & (age < E["l"])
    if ok.any():
        g = age[ok]
        x = 2.6 + E["s"][ok] * 4.3
        v = np.stack([3.0 + E["v"][ok, 0], E["v"][ok, 1] * 1.0, 0 * g], 1)
        p = np.stack([x, 0.25 + E["o"][ok, 1] * .42, 0 * x + 2.5], 1) + v * ((1 - np.exp(-4 * g)) / 4 * 1.8)[:, None]
        q = 1 - g / E["l"][ok]
        keep = p[:, 0] < 8.0
        fx.sparks(p[keep], v[keep], "spark", length=(E["n"][ok] * (.3 + q))[keep], width=(E["w"][ok] * q)[keep], e=(3.4 * q)[keep])

    f = pulse(t, -0.06, 0.03, 0.22)
    if f > 0:
        fx.set("ring", radius=0.2 + 0.7 * float(ease_out(t / 0.22, 2)), gain=0.9 * f)
        fx.plane((0.35, 0, -0.5), (1.5, 3.8), "ring")
