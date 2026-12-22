"""Level up. Two ribbons of qi climb round the hero and lift the character for "rise" above the head."""
import numpy as np
from wx import *

META = dict(id="levelup", size=(256, 448), frames=26, fps=30, view="tilt", span=4.2, palette="gold",
            anchor=(0.5, 0.14), blur=2, bloom=0.45)

ZTOP = 8.0  # Height where the ribbons end. The screen shows 0.6 of it.
TURNS = 1.75
GLYPH = 6.3  # Height of the character.


def m_silk(n: Shader) -> None:
    """A silk ribbon of qi. Dark ink folds inside, a hot hem on the upper side. The head is u=1."""
    u, v = n.uv()
    c = n.clamp(1 - n.abs(v * 2 - 1))
    fine = n.noise(u * 2.2 - n.param("flow"), v * 9.0, n.param("seed"), detail=5, rough=0.65, distort=0.2)
    fold = n.noise(u * 5.0 - n.param("flow"), v * 1.8, n.param("seed") + 4, detail=2)
    f = n.smooth(0.3, 0.7, fine * 0.55 + fold * 0.45)
    dry = 0.75 - u * 0.95 + n.param("erode") * 1.3
    k = n.smooth(dry - 0.1, dry + 0.15, f + c * 0.3) * n.smooth(0.0, 0.10, c)
    hem = n.smooth(0.80, 0.93, v) * n.smooth(1.0, 0.96, v)
    low = n.smooth(0.16, 0.08, v) * n.smooth(0.0, 0.04, v)
    e = n.attr()
    light = (0.03 + 0.55 * f * v + hem * 1.8 + low * 0.45) * e
    n.out(alpha=k * 0.82, body=k * light * 0.8, glow=k * light * 0.55)


def m_column(n: Shader) -> None:
    """Thin threads of light between the ribbons."""
    u, v = n.uv()
    c = n.clamp(1 - n.abs(u * 2 - 1))
    f = n.noise(u * 9.0, v * 1.2 - n.param("flow"), 2.0, detail=4, rough=0.6)
    f = n.smooth(0.50, 0.75, f)
    n.out(glow=f * n.smooth(0.0, 0.8, c) * n.smooth(0.0, 0.12, v) * n.smooth(n.param("top"), n.param("top") - 0.45, v) * n.param("gain"))


def m_ring(n: Shader) -> None:
    """Ground ring made of short brush dashes, with a dark wash below it."""
    u, v = n.uv()
    x, y = u * 2 - 1, v * 2 - 1
    r, a = n.length(x, y), n.atan2(y, x)
    rad = n.param("radius")
    f = n.noise(n.cos(a) * 5, n.sin(a) * 5, r * 3, detail=5, rough=0.65)
    q = r - rad + (f - 0.5) * 0.07
    line = n.smooth(0.028, 0.0, n.abs(q)) + n.smooth(0.22, 0.0, n.abs(q + 0.12)) * n.smooth(0.42, 0.7, f) * 0.6
    ray = n.smooth(0.58, 0.72, n.noise(n.cos(a) * 9, n.sin(a) * 9, 3.0, detail=2)) * n.smooth(rad, 0.1, r) * 0.45
    ink = n.smooth(rad + 0.05, rad - 0.25, r) * n.smooth(0.36, 0.6, f)
    g = n.param("gain")
    n.out(glow=(line * 1.3 + ray) * g, alpha=n.clamp(ink * 0.6 * n.param("ink")))


def m_dab(n: Shader) -> None:
    """One press of a wet brush. It keeps the character readable on light and dark ground."""
    u, v = n.uv()
    x, y = u * 2 - 1, v * 2 - 1
    f = n.noise(x * 1.2 + y * 0.5, y * 7.0 - x * 2.0, 5.0, detail=5, rough=0.65)
    r = n.length(x * 0.95, y * 1.15 + x * 0.12)
    er = n.param("erode")
    k = n.smooth(0.92, 0.55, r + (f - 0.5) * 0.9 + (1 - n.param("open", 1.0))) * n.smooth(er * 1.3 - 0.3, er * 1.3 + 0.05, n.smooth(0.3, 0.7, f))
    n.out(alpha=n.clamp(k * 0.88))


def m_glyph(n: Shader) -> None:
    """Gold leaf that burns away from below."""
    x, y, z = n.pos()
    f = n.noise(x * 2.2, z * 1.4, y, detail=4, rough=0.6)
    b = n.param("burn")
    k = n.smooth(b * 1.3 - 0.12, b * 1.3 + 0.02, f * 0.7 + (z - GLYPH + 1.4) * 0.12 + 0.02)
    lip = n.smooth(b * 1.3 + 0.10, b * 1.3, f * 0.7 + (z - GLYPH + 1.4) * 0.12 + 0.02) * n.smooth(0.0, 0.1, b)
    n.out(glow=k * (n.param("gain", 1.0) * (0.7 + 0.5 * f) + lip * 0.9))


def build(fx: Fx) -> None:
    for j in range(2):
        fx.mat(f"silk{j}", m_silk, seed=6.0 * j)
    fx.mat("column", m_column)
    fx.mat("ring", m_ring)
    fx.mat("dab", m_dab)
    fx.mat("glyph", m_glyph)
    fx.mat("thin", "glow", soft=1.4)
    fx.mat("spark", "glow", soft=1.2)
    fx.mat("mote", "orb", soft=4, hot=1.8, core=0.24)
    fx.mat("flash", "orb", soft=4, hot=0.9)
    r = np.random.default_rng(9)
    n = 70
    fx.m = dict(a=r.uniform(0, TAU, n), r=r.uniform(0.3, 1.35, n), z=r.uniform(0, 2.5, n), up=r.uniform(3, 8, n),
                born=r.uniform(0.02, 0.5, n), s=0.07 + 0.15 * r.uniform(0, 1, n) ** 2.5, ph=r.uniform(0, 1, n))
    k = 64
    fx.b = dict(a=r.uniform(0, TAU, k), sp=0.35 + 1.25 * r.uniform(0, 1, k) ** 0.7, ln=0.1 + 0.45 * r.uniform(0, 1, k) ** 2,
                w=r.uniform(0.012, 0.03, k), g=r.uniform(0.2, 1.0, k))


def path(z: np.ndarray, j: int, t: float) -> tuple[np.ndarray, np.ndarray]:
    """Points and angle of one ribbon. It has a slim waist and opens at the top.

    A cone would look like a fir tree."""
    k = z / ZTOP
    rad = 1.05 - 0.22 * np.sin(np.clip(k * 1.25, 0, 1) * PI) + 0.40 * k ** 2.5
    a = j * PI + 0.5 + k * TURNS * TAU + 1.4 * t
    return np.stack([rad * np.cos(a), rad * np.sin(a), z + 0.25], 1), a


def silk(fx: Fx, j: int, t: float) -> None:
    head = ZTOP * 0.995 * ease_out(remap(t, 0.0, 0.40), 1.7)
    tail = ZTOP * 0.9 * ease_io(remap(t, 0.26, 0.86))
    if head - tail < 0.1:
        return
    n = 130
    z = np.linspace(tail, head, n)
    s = np.linspace(0, 1, n)
    p, a = path(z, j, t)
    w = 0.90 * (0.10 + 0.85 * ss(0, 0.5, s)) * (1 - s ** 8) ** 0.6 * (1 - 0.25 * (z / ZTOP) ** 2)
    e = (0.45 + 0.85 * s ** 1.5) * (1 - ss(0.6, 0.86, t))
    fx.set(f"silk{j}", flow=0.8 * t, erode=ss(0.42, 0.9, t))
    far = np.sin(a) > 0
    cuts = [0] + [int(c) + 1 for c in np.nonzero(np.diff(far))[0]] + [n]
    for lo, hi in zip(cuts[:-1], cuts[1:]):  # Each half turn is its own mesh, so the far half sorts behind.
        hi = min(hi + 1, n)
        if hi - lo < 3:
            continue
        q, sign = slice(lo, hi), -1.0 if far[lo] else 1.0
        nor = np.stack([np.cos(a[q]) * sign, np.sin(a[q]) * sign, np.full(hi - lo, 0.25)], 1)
        dim = 0.5 if far[lo] else 1.0
        fx.ribbon(p[q], w[q], f"silk{j}", e=e[q] * dim, normal=nor, u=(s[lo], s[hi - 1]), cols=7)


def frame(fx: Fx, t: float, i: int) -> None:
    t = lerp(0.04, 0.88, t)
    g = remap(t, 0.0, 0.85)
    fx.set("ring", radius=0.16 + 0.36 * ease_out(g, 3.0), gain=0.95 * (1 - g) ** 1.2, ink=1 - ss(0.4, 1.0, g))
    fx.plane((0, 0, 0), 3.9, "ring")

    c = pulse(t, 0.0, 0.32, 0.85)
    if c > 0:
        h = ZTOP * 0.6 + 0.3
        fx.set("column", flow=2.2 * t, gain=0.75 * c, top=0.35 + 0.75 * ease_out(remap(t, 0, 0.35), 2))
        fx.plane(fx.up * h / 2, (2.3, h), "column", face=True)

    for j in range(2):
        silk(fx, j, t)
        # A bright seed leads each ribbon.
        if t < 0.42:
            z = np.array([ZTOP * 0.995 * ease_out(remap(t, 0.0, 0.40), 1.7)])
            fx.dots(path(z, j, t)[0], 0.75, "mote", 1.5)

    m = fx.m
    age = clamp((t - m["born"]) / 0.45)
    live = (age > 0) & (age < 1)
    if live.any():
        q = age[live]
        a = m["a"][live] + 1.6 * q
        r = m["r"][live] * (1 - 0.3 * q)
        p = np.stack([r * np.cos(a), r * np.sin(a), m["z"][live] + m["up"][live] * q * 0.75], 1)
        tw = 0.65 + 0.35 * np.sin(TAU * (m["ph"][live] + 3 * t))
        fx.dots(p, m["s"][live], "mote", 1.7 * np.sin(q * PI) ** 0.7 * tw)

    # The character lands with a flash on a dab of ink, then burns away upwards.
    top = np.array([0, 0, GLYPH])
    f = pulse(t, 0.22, 0.32, 0.66)
    if f > 0:
        fx.set("flash", gain=0.75 * f)
        fx.plane(top - fx.view * 0.5, 2.6, "flash", face=True)
        fx.plane(top - fx.view * 0.5, (4.0 * f + 0.2, 0.22), "flash", face=True)
    # The character skips motion blur. Two samples of a character are hard to read.
    q = remap(lerp(0.04, 0.88, i / (META["frames"] - 1)), 0.24, 0.84)
    if 0 < q < 1:
        fx.set("dab", erode=ss(0.35, 1.0, q), open=ease_out(q * 5, 2))
        fx.plane(top - fx.view * 0.4, (2.5, 2.3), "dab", face=True)
        size = 1.75 * (1 + 1.1 * (1 - ease_out(remap(q, 0, 0.16), 2)))
        fx.set("glyph", burn=ss(0.45, 1.0, q), gain=(0.95 + 2.2 * (1 - ss(0.08, 0.35, q))) * ss(0, 0.06, q))
        fx.text("升", size, "glyph", loc=top + np.array([0, 0, 0.35 * q]), face=True)
    q = remap(t, 0.28, 0.86)
    if 0 < q < 1:
        b = fx.b
        x, y = np.cos(b["a"]), np.sin(b["a"])
        out = b["sp"] * ease_out(q, 2.8)
        p = top + fx.view * 0.2 + np.stack([x * (out + 0.45), 0 * x, y * (out + 0.45) * 0.75 / 0.6 - 2.3 * b["g"] * q * q], 1)
        v = np.stack([x * (1 - q), 0 * x, y * (1 - q) - 2.6 * b["g"] * q], 1)
        fx.sparks(p, v, "spark", length=b["ln"] * (1.3 - q), width=b["w"] * (1.3 - q), e=3.2 * (1 - q) ** 1.1)
