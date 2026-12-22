"""Cast burst. The drawn rune turns into a pillar of light, wrapped in rising brush strokes."""
import numpy as np
from wx import *

META = dict(id="castburst", size=(384, 512), frames=26, fps=30, view="tilt", span=7.4, palette="gold",
            anchor=(0.5, 0.2), blur=2, bloom=0.45)

TOP, FOOT = 7.5, -1.7  # Upper and lower end of the pillar quad on the screen, in world units.
NAMES = "乾兑离震巽坎艮坤"


def m_pillar(n: Shader) -> None:
    """Upright light with fibres that race up. The foot flares like the mouth of a horn."""
    u, v = n.uv()
    x = (u - 0.5) * 5.0
    wide = n.param("wide", 1.0)
    # The foot follows the front half of a ground circle, so the pillar stands on the ground.
    yr = v * (TOP - FOOT) + FOOT
    y = yr + 0.8 * n.sqrt(n.max((wide * 1.25) ** 2.0 - x * x, 0.0))
    foot = n.smooth(-0.05, 0.45, y)
    y = n.max(y, 0.0)
    head, die = n.param("head"), n.param("die")
    flow = n.param("flow")
    sway = (n.noise(y * 0.5 - flow * 0.8, 3.0, 0.0, detail=2) - 0.5) * 0.25 * n.smooth(0.3, 3.0, y)
    w = wide * (0.42 + 0.95 * n.exp(-y * 1.9) + 0.05 * y)
    q = n.abs(x + sway) / w
    fib = n.noise(x / w * 3.2, y * 0.22 - flow, 1.0, detail=5, rough=0.62)
    fine = n.noise(x / w * 9.0, y * 0.35 - flow * 1.7, 5.0, detail=3, rough=0.6)
    f = n.smooth(0.32, 0.68, fib * 0.6 + fine * 0.4)
    # The top ends in ragged tongues, because each fibre reaches its own height.
    reach = n.smooth(0.0, 2.2, head - y + (f - 0.5) * 3.0) * n.smooth(0.99, 0.80, v + (f - 0.5) * 0.08) * foot
    keep = n.smooth(die * 1.3 - 0.22, die * 1.3 + 0.12, f + (1 - q) * 0.35)
    veil = n.smooth(1.0, 0.25, q) * (0.10 + 0.72 * f * f)
    edge = n.smooth(0.20, 0.0, n.abs(q - 0.82)) * f * 0.55
    core = n.smooth(0.11, 0.02, q + (fine - 0.5) * 0.10) * n.smooth(8.0, 2.0, y) * n.smooth(-0.55, 0.1, yr) * n.param("hot", 2.6)
    n.out(glow=((veil + edge) * keep + core * n.smooth(die - 0.1, die + 0.15, fine + 0.12)) * reach * n.param("gain", 1.0))


def m_brush(n: Shader) -> None:
    """Ink with a burning edge. The head is u=1 and the tail dries to split bristles."""
    u, v = n.uv()
    c = n.clamp(1 - n.abs(v * 2 - 1))
    fine = n.noise(u * 1.4, v * 11.0, n.param("seed"), detail=5, rough=0.7, distort=0.15)
    wide = n.noise(u * 2.6, v * 4.0, n.param("seed") + 5, detail=3)
    f = n.smooth(0.3, 0.7, fine * 0.6 + wide * 0.4)
    dry = 0.85 - u * 0.8 + n.param("erode") * 1.25
    k = n.smooth(dry - 0.1, dry + 0.14, f + c * 0.3 - 0.08) * n.smooth(0.0, 0.14, c)
    light = n.smooth(0.42, 1.0, v + (f - 0.5) * 0.45)
    e = n.attr()
    n.out(alpha=n.clamp(k * 0.92), body=k * light * f * e, glow=k * (light ** 3.0) * (0.3 + f) * e * 1.3)


def m_splat(n: Shader) -> None:
    """Ink thrown out along the ground in long spikes."""
    u, v = n.uv()
    x, y = u * 2 - 1, v * 2 - 1
    r, a = n.length(x, y), n.atan2(y, x)
    ca, sa = n.cos(a), n.sin(a)
    s = n.noise(ca * 3.2, sa * 3.2, 2.0, detail=3, rough=0.75)
    fib = n.noise(ca * 9.0, sa * 9.0, r * 1.6, detail=4, rough=0.65)
    lim = n.param("size", 0.5) * (0.25 + 1.55 * n.smooth(0.35, 0.72, s))
    k = n.smooth(lim, lim * 0.72, r + (fib - 0.5) * 0.22)
    er = n.param("erode")
    k = k * n.smooth(er * 1.2 - 0.12, er * 1.2 + 0.08, n.smooth(0.3, 0.7, fib))
    n.out(alpha=n.clamp(k * 0.9), glow=k * n.smooth(0.45, 0.0, r) * n.param("heat", 0.5) * fib)


def m_char(n: Shader) -> None:
    n.out(glow=n.attr())


def build(fx: Fx) -> None:
    fx.mat("pillar", m_pillar)
    fx.mat("splat", m_splat)
    fx.mat("shock", "shock", rough=0.10, hot=1.3)
    fx.mat("shock2", "shock", rough=0.03, hot=1.0, seed=6)
    fx.mat("char", m_char)
    fx.mat("thin", "glow", soft=1.4)
    fx.mat("spark", "glow", soft=1.2)
    fx.mat("mote", "orb", soft=4, hot=1.6, core=0.22)
    fx.mat("flash", "orb", soft=3.5, hot=0.6)
    for j in range(4):
        fx.mat(f"brush{j}", m_brush, seed=3.7 * j)
    r = np.random.default_rng(5)
    n = 130
    fx.s = dict(a=r.uniform(0, TAU, n), r=0.2 + 1.5 * r.uniform(0, 1, n) ** 1.4, born=r.uniform(0.09, 0.5, n) ** 1.0,
                sp=r.uniform(5, 13, n), ln=0.2 + 1.2 * r.uniform(0, 1, n) ** 2.5, w=0.012 + 0.024 * r.uniform(0, 1, n) ** 2)
    m = 60
    fx.o = dict(a=r.uniform(0, TAU, m), sp=r.uniform(2.0, 5.5, m), up=r.uniform(0.5, 4.0, m), ln=r.uniform(0.15, 0.7, m))
    k = 46
    fx.d = dict(x=r.normal(0, 0.75, k), z=r.uniform(0.5, 10.5, k), ph=r.uniform(0, 1, k), s=0.09 + 0.17 * r.uniform(0, 1, k) ** 2)


def helix(fx: Fx, j: int, t: float) -> None:
    """One brush stroke climbs round the pillar. Half turns are separate, so the far half sorts behind."""
    born = 0.07 + 0.035 * j
    age = remap(t, born, born + 0.80)
    if age <= 0 or age >= 1:
        return
    head = 10.4 * ease_out(age, 2.8)
    tail = 8.5 * ss(0.25, 1.0, age)
    z = np.linspace(tail, head, 84)
    a = j * TAU / 4 + 0.9 + z / 11.5 * 1.75 * TAU + 1.6 * t
    rad = 1.3 * np.exp(-z * 0.5) + 1.05 + 0.05 * z
    p = np.stack([rad * np.cos(a), rad * np.sin(a), z], 1)
    s = np.linspace(0, 1, 84)
    w = (0.95 if j % 2 == 0 else 0.45) * (0.15 + 0.85 * ss(0, 0.6, s)) * (1 - s ** 6) ** 0.7
    fx.set(f"brush{j}", erode=0.12 + 0.9 * ss(0.35, 1.0, age))
    side = np.sin(a) > 0
    cuts = [0] + [int(c) + 1 for c in np.nonzero(np.diff(side))[0]] + [84]
    for lo, hi in zip(cuts[:-1], cuts[1:]):
        hi2 = min(hi + 1, 84)
        if hi2 - lo < 3:
            continue
        q = slice(lo, hi2)
        back = bool(side[lo])
        mid = np.stack([np.cos(a[q]), np.sin(a[q]), np.full(hi2 - lo, 0.35)], 1)
        nor = mid if not back else -mid
        fx.ribbon(p[q], w[q], f"brush{j}", e=(0.35 + 0.9 * s[q] ** 2) * (0.45 if back else 1.0), normal=nor,
                  u=(s[lo], s[hi2 - 1]))


def clock(t: float) -> float:
    return lerp(0.045, 0.965, t)


def frame(fx: Fx, t: float, i: int) -> None:
    # The clock starts late and stops early, so no frame of the sheet is empty.
    t = clock(t)
    rise = ease_out(remap(t, 0.05, 0.24), 1.8)
    die = remap(t, 0.42, 1.0)

    fx.set("splat", size=0.62 * ease_out(remap(t, 0.03, 0.2), 3), erode=ss(0.35, 1.0, t), heat=1.2 * (1 - ss(0.15, 0.6, t)))
    fx.plane((0, 0, 0), 4.9, "splat")

    # Two rings leave the foot. The first is fast and rough, the second is slow and thin.
    g = remap(t, 0.06, 0.62)
    if 0 < g < 1:
        fx.set("shock", radius=0.16 + 0.68 * ease_out(g, 2.6), width=0.26 * (1 - 0.6 * g), gain=1.3 * (1 - g) ** 1.3)
        fx.plane((0, 0, 0.02), 4.9, "shock")
    g = remap(t, 0.20, 0.88)
    if 0 < g < 1:
        fx.set("shock2", radius=0.10 + 0.72 * ease_out(g, 2.0), width=0.10, gain=1.3 * (1 - g) ** 1.2)
        fx.plane((0, 0, 0.03), 4.9, "shock2")

    if rise > 0 and die < 1:
        wide = (0.35 + 1.0 * ease_out(remap(t, 0.05, 0.2), 3)) * (1 - 0.72 * ease_io(remap(t, 0.24, 0.85)))
        fx.set("pillar", head=0.2 + 9.0 * rise, wide=wide, die=ss(0, 1, die), flow=3.4 * t, hot=2.8 * (1 - 0.5 * die),
               gain=1.15 * (1 - ss(0.75, 1.0, die)))
        fx.plane((0, 0, 0) + fx.up * (TOP + FOOT) / 2, (5.0, TOP - FOOT), "pillar", face=True)

    for j in range(4):
        helix(fx, j, t)

    # The names of the eight trigrams lift off the circle and burn up on the way. They skip motion blur, because a double image
    # makes a character hard to read.
    tc = clock(i / (META["frames"] - 1))
    for j, ch in enumerate(NAMES):
        born = 0.05 + 0.02 * (j % 4)
        age = remap(tc, born, born + 0.60)
        if not 0 < age < 1:
            continue
        z = 7.4 * ease_out(age, 1.7) * (0.72 + 0.28 * ((j * 3) % 8) / 7)
        a = j * TAU / 8 + 2.6 * ease_out(age, 2)
        rad = 2.0 - 0.55 * ease_out(age, 2)
        front = 0.65 - 0.35 * math.sin(a)
        fx.text(ch, 0.92 * (0.7 + 0.3 * front), "char", loc=(rad * math.cos(a), rad * math.sin(a), z), face=True,
                e=2.0 * front * float(ss(0, 0.12, age) * (1 - ss(0.5, 1.0, age))))

    s = fx.s
    ag = t - s["born"]
    live = (ag > 0) & (ag < 0.42)
    if live.any():
        q = ag[live] / 0.42
        z = s["sp"][live] * ease_out(q, 1.8) * 0.75
        r = s["r"][live] * (1 - 0.35 * q)
        p = np.stack([r * np.cos(s["a"][live]), r * np.sin(s["a"][live]), z], 1)
        fx.sparks(p, np.tile([0.0, 0, 1], (len(p), 1)), "spark", length=s["ln"][live] * (1.5 - q), width=s["w"][live] * (1.3 - q),
                  e=3.2 * (1 - q) ** 1.2)

    # A crown of sparks jumps out sideways when the pillar breaks from the ground.
    o = fx.o
    ag = remap(t, 0.06, 0.5)
    if 0 < ag < 1:
        d = np.stack([np.cos(o["a"]), np.sin(o["a"]), 0 * o["a"]], 1)
        dist = o["sp"] * ease_out(ag, 2.6) * 0.42
        p = d * (0.35 + dist)[:, None]
        p[:, 2] = np.maximum(o["up"] * ag * (1 - ag) * 2.4, 0.03)
        v = d * o["sp"][:, None]
        v[:, 2] = o["up"] * (1 - 2 * ag) * 1.5
        fx.sparks(p, v, "spark", length=o["ln"] * (1.2 - ag), width=0.03 * (1.1 - ag), e=3.0 * (1 - ag) ** 1.3)

    # Gold dust stays in the air when the pillar is gone.
    d = fx.d
    g = pulse(t, 0.2, 0.5, 1.0)
    if g > 0:
        tw = 0.55 + 0.45 * np.sin(TAU * (d["ph"] + 2.5 * t))
        p = np.stack([d["x"] * (1 + 0.6 * t), 0 * d["x"], d["z"] * 0.85 + 1.4 * t], 1)
        fx.dots(p, d["s"] * (0.6 + 0.4 * tw), "mote", 1.6 * g * tw)

    f = pulse(t, -0.02, 0.10, 0.36)
    if f > 0:
        fx.set("flash", gain=0.9 * f)
        fx.plane((0, 0, 0.1), 4.6 * (0.5 + 0.5 * f), "flash")
        fx.plane((0, 0, 0.12), (4.8, 0.45), "flash", face=True)
