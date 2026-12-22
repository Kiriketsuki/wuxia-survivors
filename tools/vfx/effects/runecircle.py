"""Formation circle. Bagua, a ring of brush characters and brush strokes that chase each other."""
import numpy as np
from wx import *

META = dict(id="runecircle", size=(512, 512), frames=32, fps=20, view="top", span=8.4, palette="gold",
            anchor=(0.5, 0.5), loop=True, bloom=0.4)

# The ring holds this text four times, so a quarter turn per loop has no seam.
TEXT = "天地玄黄宇宙洪荒"
REPEAT = 4
# King Wen order, clockwise from the top. Bits run from the inner line to the outer line.
TRIGRAMS = ("101", "000", "110", "111", "010", "001", "100", "011")
STROKES = 3


def polar(n: Shader) -> tuple[Sk, Sk]:
    """Radius in world units and angle, for a plane of size 8."""
    u, v = n.uv()
    x, y = u * 8 - 4, v * 8 - 4
    return n.length(x, y), n.atan2(y, x)


def line(n: Shader, d: Sk, w: float) -> Sk:
    return n.smooth(w, w * 0.3, n.abs(d))


def m_ground(n: Shader) -> None:
    """Ink wash below the characters. Four-fold noise turns with the text and keeps the seam closed."""
    r, a = polar(n)
    q = (a - n.param("spin")) * 4.0
    fib = n.noise(n.cos(q) * 0.8, n.sin(q) * 0.8, r * 7.0, detail=5, rough=0.65)
    blot = n.noise(n.cos(q) * 1.3 + 7, n.sin(q) * 1.3, r * 1.2, detail=4)
    band = n.smooth(2.32, 2.5, r + (fib - 0.5) * 0.9) * n.smooth(3.4, 3.2, r + (fib - 0.5) * 0.9)
    ink = band * n.smooth(0.36, 0.5, fib * 0.65 + blot * 0.35) * 0.95
    wash = n.smooth(2.5, 1.2, r) * n.smooth(0.1, 1.2, r) * n.smooth(0.35, 0.7, blot) * 0.45
    haze = n.exp(-r * r * 1.4) * 0.16
    n.out(alpha=n.clamp(ink + wash), glow=haze, body=0.0)


def m_lines(n: Shader) -> None:
    """Fine compass work: rings, ticks and an octagram. All of it repeats every eighth turn."""
    r, a = polar(n)
    t = n.param("t")
    # A bright point runs round each ring and leaves a fading tail.
    chase = n.fract(a / TAU * 2.0 - t) ** 3.0
    back = n.fract(-a / TAU * 2.0 - t) ** 3.0
    g = line(n, r - 3.30, 0.018) * (0.25 + 1.4 * chase)
    g = g + line(n, r - 2.36, 0.022) * (0.4 + 1.6 * back)
    g = g + line(n, r - 1.36, 0.02) * (0.3 + 1.3 * chase) + line(n, r - 1.27, 0.012) * 0.3
    # Ticks between the outer ring and the text turn backwards.
    ang = a + n.param("rev")
    tick = n.abs(n.fract(ang / TAU * 72.0) - 0.5) * (TAU / 72.0) * r
    long = n.abs(n.fract(ang / TAU * 24.0) - 0.5) * (TAU / 24.0) * r
    g = g + n.smooth(0.026, 0.008, long) * n.smooth(2.36, 2.35, r) * n.smooth(2.26, 2.27, r) * 0.8
    g = g + n.smooth(0.02, 0.007, tick) * n.smooth(1.17, 1.18, r) * n.smooth(1.27, 1.26, r) * 0.6
    n.out(glow=g)


def m_swirl(n: Shader) -> None:
    """Threads of qi that flow out from the centre. Eight arms, so an eighth turn closes the loop."""
    r, a = polar(n)
    q = (a - n.param("spin8")) * 8.0 + n.sqrt(r) * 9.0
    w = n.noise(n.cos(q) * 0.9, n.sin(q) * 0.9, r * 2.0, detail=4, rough=0.6)
    k = n.smooth(0.52, 0.78, w) * n.smooth(1.25, 0.7, r) * n.smooth(0.12, 0.4, r)
    n.out(glow=k * 0.75)


def m_bar(n: Shader) -> None:
    """One brushed bar. A dark dry body with a bright wet edge."""
    u, v = n.uv()
    e = n.attr()
    f = n.noise(u * 2.0, v * 6.0, n.param("seed"), detail=4, rough=0.6)
    ex = n.min(u, 1 - u) * n.param("aspect", 5.0)
    d = n.min(ex, n.min(v, 1 - v)) + (f - 0.5) * 0.22
    m = n.smooth(0.05, 0.16, d)
    edge = m * n.smooth(0.42, 0.14, d)
    n.out(glow=(m * (0.25 + 0.55 * f) + edge * 0.75) * e, alpha=m * 0.35, body=m * e * 0.5)


def m_brush(n: Shader) -> None:
    """A wet head (u=1) that dries into split bristles towards the tail (u=0)."""
    u, v = n.uv()
    c = n.clamp(1 - n.abs(v * 2 - 1))
    fine = n.noise(u * 1.1, v * 15.0, 3.0, detail=5, rough=0.7, distort=0.15)
    wide = n.noise(u * 2.2, v * 5.0, 8.0, detail=3)
    f = n.smooth(0.3, 0.7, fine * 0.6 + wide * 0.4)
    dry = 1.02 - u * 0.95
    k = n.smooth(dry - 0.1, dry + 0.12, f + n.smooth(0.0, 0.5, c) * 0.35 - 0.12) * n.smooth(0.0, 0.12, c)
    light = n.smooth(0.35, 0.95, v + (f - 0.5) * 0.5)
    e = n.attr()
    n.out(alpha=n.clamp(k * 0.95), body=k * light * f * e * 1.1, glow=k * (light ** 3.0) * f * e * 1.2)


def m_char(n: Shader) -> None:
    n.out(glow=n.attr())


def star(k: int, r: float, turn: float) -> list[np.ndarray]:
    """The chords of an {8/3} star."""
    a = turn + TAU * np.arange(8) / 8
    p = np.stack([r * np.cos(a), r * np.sin(a), 0 * a], 1)
    return [np.linspace(p[j], p[(j + k) % 8], 12) for j in range(8)]


def build(fx: Fx) -> None:
    fx.mat("ground", m_ground)
    fx.mat("lines", m_lines)
    fx.mat("swirl", m_swirl)
    fx.mat("bar", m_bar)
    fx.mat("char", m_char)
    fx.mat("brush", m_brush)
    fx.mat("thin", "glow", soft=1.4)
    fx.mat("mote", "orb", soft=4, hot=1.5, core=0.22)
    r = np.random.default_rng(8)
    n = 46
    fx.m = dict(a=r.uniform(0, TAU, n), r0=r.uniform(1.0, 3.3, n), ph=r.uniform(0, 1, n),
                sw=r.uniform(0.15, 0.5, n), s=0.07 + 0.13 * r.uniform(0, 1, n) ** 2)


def wave(a: float, t: float) -> float:
    """Light that runs round the circle once per loop, sharp in front and soft behind."""
    return float((1 - (t - a / TAU) % 1.0) ** 3)


def frame(fx: Fx, t: float, i: int) -> None:
    spin, rev = t * TAU / REPEAT, t * TAU / STROKES
    beat = 0.5 + 0.5 * math.cos(TAU * t * 2)
    fx.set("ground", spin=spin)
    fx.plane((0, 0, -0.5), 8, "ground")
    fx.set("lines", t=t, rev=t * TAU / 24)
    fx.plane((0, 0, 0), 8, "lines")
    fx.set("swirl", spin8=-t * TAU / 8)
    fx.plane((0, 0, -0.1), 8, "swirl")

    # Three brush strokes chase each other clockwise round the rim.
    s = np.linspace(0, 1, 70)
    for j in range(STROKES):
        a0 = -rev - TAU * j / STROKES
        a1 = a0 - TAU / STROKES * 1.05
        press = (1 - s ** 9) ** 0.5 * (0.25 + 0.75 * ss(0, 0.8, s))
        # The tail drifts off the circle, so the three strokes read as strokes and not as a rim.
        fx.arc(3.36 + 0.20 * s + 0.12 * (1 - s) ** 2, a1, a0, 0.62 * press, "brush", n=70, z=-0.3, bias=0.5, e=0.25 + 1.0 * s ** 2)
        for dr, lo, hi in ((0.25, 0.35, 0.93), (0.31, 0.6, 0.86), (-0.1, 0.5, 1.02)):
            fx.arc(3.44 + dr * (0.6 + 0.4 * s), a1 + (a0 - a1) * lo, a1 + (a0 - a1) * hi, 0.045, "thin", n=70, bias=0.5, z=0.05,
                   e=1.5 * s ** 2 * (1 - s ** 12))

    # The text ring turns against the strokes.
    total = REPEAT * len(TEXT)
    for j in range(total):
        a = spin - TAU * j / total
        e = 0.62 + 1.5 * wave(a, t)
        fx.text(TEXT[j % len(TEXT)], 0.62, "char", loc=(2.86 * math.cos(a), 2.86 * math.sin(a), 0.1),
                rot=(0, 0, a - PI / 2), e=e)

    for j, bits in enumerate(TRIGRAMS):
        a = PI / 2 - TAU * j / 8
        rad, tan = np.array([math.cos(a), math.sin(a), 0]), np.array([math.sin(a), -math.cos(a), 0])
        e = 0.62 + 1.7 * wave(a, t)
        for q, b in enumerate(bits):
            c = rad * (1.60 + 0.20 * q) + np.array([0, 0, 0.1])
            half = 0.36 + 0.035 * q
            parts = ((-half, half),) if b == "1" else ((-half, -0.075), (0.075, half))
            for p0, p1 in parts:
                fx.set("bar", aspect=(p1 - p0) / 0.15)
                fx.ribbon(np.linspace(c + tan * p0, c + tan * p1, 8), 0.155, "bar", e)
        # A small stud marks the gap between two trigrams.
        b = a + TAU / 16
        fx.dots([(1.86 * math.cos(b), 1.86 * math.sin(b), 0.1)], 0.2 + 0.1 * wave(b, t), "mote", 0.6 + wave(b, t))

    for p in star(3, 1.27, -t * TAU / 8):
        fx.ribbon(p, 0.035, "thin", 0.75 + 0.25 * beat)

    m = fx.m
    age = (t + m["ph"]) % 1.0
    a = m["a"] + m["sw"] * age
    rr = m["r0"] + 0.35 * age
    fx.dots(np.stack([rr * np.cos(a), rr * np.sin(a), 0 * a + 0.3], 1), m["s"], "mote", 1.1 * np.sin(age * PI) ** 2)
