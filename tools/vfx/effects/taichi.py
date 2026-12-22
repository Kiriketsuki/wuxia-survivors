"""Supreme Circle. A yin yang vortex, half ink and half light, with the eight trigrams."""
import numpy as np
from wx import *

META = dict(id="taichi", size=(384, 384), frames=24, fps=24, view="top", span=6.7, palette="moon",
            anchor=(0.5, 0.5), loop=True, bloom=0.4)

R = 1.92
TRIGRAMS = (0b111, 0b110, 0b101, 0b100, 0b011, 0b010, 0b001, 0b000)


def m_yinyang(n: Shader) -> None:
    """The disc turns as one body, so any noise in its own frame loops after one turn."""
    u, v = n.uv()
    x, y = u * 2 - 1, v * 2 - 1
    r = n.length(x, y)
    a = n.atan2(y, x)
    # Fibres follow a spiral. cos and sin of the twisted angle hide the seam at the back.
    tw = a + r * 2.6
    ca, sa = n.cos(tw), n.sin(tw)
    turn = n.param("turn", 0.0)  # An integer number of extra turns per loop keeps the flow seamless.
    cb, sb = n.cos(tw + turn), n.sin(tw + turn)
    f1 = n.noise(ca * 1.6, sa * 1.6, r * 8.5, detail=6, rough=0.62, distort=0.35)
    f2 = n.noise(cb * 1.1, sb * 1.1, r * 15.0 + 4.0, detail=4, rough=0.6)
    fib = n.smooth(0.33, 0.68, f1 * 0.6 + f2 * 0.4)
    rag = (f1 - 0.5) * 0.10

    # Signed distance to the S curve. Positive is the light half.
    top = n.length(x, y - 0.5) - 0.5
    bot = n.length(x, y + 0.5) - 0.5
    side = n.gt(x, 0.0)
    d = side * n.min(0.0 - bot, 1.0) + (1 - side) * top
    # Each half must end in a fine tip at its pole. The nudge hides the hard cut on the axis.
    d = d + n.exp(-((n.length(x, y + 1) * 3.6) ** 2.0)) * 0.10 - n.exp(-((n.length(x, y - 1) * 3.6) ** 2.0)) * 0.10
    d = d + rag * 0.7
    light = n.smooth(-0.015, 0.03, d)
    disc = n.smooth(1.0, 0.965, r + rag * 0.55)

    eye_y = n.length(x, y - 0.5)   # The light eye inside the ink half.
    eye_b = n.length(x, y + 0.5)   # The ink eye inside the light half.
    spark = n.smooth(0.17, 0.12, eye_y + rag * 0.4)
    hole = n.smooth(0.12, 0.17, eye_b + rag * 0.4)

    seam = n.exp(-((d * 19.0) ** 2.0)) * disc
    lit = (0.10 + (fib ** 2.2) * 0.75 + n.smooth(0.20, 0.0, d) * 0.45 + n.smooth(0.78, 1.0, r) * 0.45) * light * hole
    glow = (lit + seam * 0.9 + spark * (0.55 + 2.0 * n.smooth(0.13, 0.0, eye_y)) + n.smooth(0.42, 0.12, eye_y) ** 2.0 * 0.40 * (1 - light) * (0.4 + fib))
    glow = glow + n.exp(-(((eye_b - 0.155) * 34.0) ** 2.0)) * 0.9 * light
    sheen = (1 - light) * (1 - spark) * (fib ** 2.5) * 0.30 * n.smooth(0.15, 0.9, r)
    ink = (1 - light) + light * (1 - hole)
    n.out(glow=(glow + sheen) * disc * n.param("gain", 1.0), alpha=n.clamp(disc * (0.55 + 0.42 * ink)))


def bars(fx: Fx, turn: float, mat: str, grow: float, z: float, e: float) -> None:
    """The eight trigrams. The bars are bent boxes, so they follow the ring."""
    V, F, U, E = [], [], [], []

    def box(a0: float, a1: float, r0: float, r1: float) -> None:
        k = np.linspace(a0, a1, 6)
        b = len(V)
        for q, aa in enumerate(k):
            for rr, vv in ((r0, 0.0), (r1, 1.0)):
                V.append((rr * np.cos(aa), rr * np.sin(aa), z))
                U.append((q / 5, vv))
                E.append(e)
        F.extend((b + 2 * q, b + 2 * q + 1, b + 2 * q + 3, b + 2 * q + 2) for q in range(5))

    for i, tri in enumerate(TRIGRAMS):
        c = TAU * i / 8 + turn
        for b in range(3):
            r0 = 2.40 + 0.175 * b - grow
            r1 = r0 + 0.095 + 2 * grow
            h = 0.36 / (r0 + 0.05) + grow / 2.5
            if tri >> b & 1:
                box(c - h, c + h, r0, r1)
            else:
                g = 0.055 / r0 - grow / 3.5
                box(c - h, c - g, r0, r1)
                box(c + g, c + h, r0, r1)
    fx.mesh(V, F, mat, U, np.array(E))


def m_bar(n: Shader) -> None:
    """A trigram bar painted with a dry brush."""
    u, v = n.uv()
    x, y, z = n.pos()
    c = n.clamp(1 - n.abs(v * 2 - 1))
    dry = n.smooth(0.30, 0.55, n.noise(u * 2.0, v * 2.5, z, w=n.param("seed", 0.0), detail=4))
    n.out(glow=(0.22 + c * 0.75) * (0.35 + dry * 0.8) * n.attr() * n.param("gain", 1.0))


def m_cover(n: Shader) -> None:
    n.out(alpha=n.attr())


def build(fx: Fx) -> None:
    fx.mat("disc", m_yinyang)
    fx.mat("bar", m_bar)
    fx.mat("under", m_cover)
    fx.mat("blot", "ink", su=2.0, sv=6, cover=0.85)
    fx.mat("rim", "edge", su=2.0, sv=5, hot=1.5, soft=2.0)
    fx.mat("flow", "streak", su=2.2, sv=6, hot=0.8)
    fx.mat("hair", "glow", soft=1.3)
    fx.mat("spark", "glow", soft=1.2)
    fx.mat("haze", "orb", soft=2.2, hot=0.0)
    r = np.random.default_rng(5)
    n = 90
    fx.p = dict(a=r.uniform(0, TAU, n), r=r.uniform(1.95, 2.8, n), ph=r.uniform(0, 1, n), ln=r.uniform(0.08, 0.4, n),
                w=r.uniform(0.008, 0.02, n), k=r.integers(1, 3, n), dr=r.uniform(-0.25, 0.25, n))


def comet(fx: Fx, head: float, r: float, span: float, w: float, mat: str, e: float, z: float, drift: float,
          phase: float) -> None:
    """A ribbon that chases its head round the circle. The noise rides with it, so the loop has no seam."""
    s = np.linspace(0, 1, 80)
    rr = r + drift * (1 - s) ** 1.3 + 0.045 * np.sin(s * 9 + phase)
    fx.arc(rr, head - span, head, w * np.sin(PI * s ** 1.6) ** 0.8 + 0.01, mat, n=80, z=z, e=e * s ** 1.4, bias=0.5,
           u=(phase, phase + span / 2.2))


def frame(fx: Fx, t: float, i: int) -> None:
    turn = TAU * t
    fx.set("haze", gain=0.10)
    fx.plane((0, 0, -0.6), 6.2, "haze")

    # Two ink arms and two light arms lie opposite each other, as the two halves do.
    fx.set("blot", erode=0.16)
    for q in range(2):
        o = turn + PI * q
        comet(fx, o + 0.35, 2.10, 2.8, 1.20, "blot", 1.0, -0.4, 0.95, 1.0 + 3 * q)
        comet(fx, o + 1.75, 2.3, 1.9, 0.38, "blot", 1.0, -0.4, 0.75, 4.4 + 3 * q)
        fx.set("flow", erode=0.14, gain=1.25)
        comet(fx, o + 0.1, 2.06, 2.5, 0.60, "flow", 1.0, 0.2, 0.80, 2.0 + 5 * q)
        comet(fx, o + 1.5, 2.12, 1.7, 0.18, "flow", 0.9, 0.2, 0.55, 7.0 + 5 * q)
        comet(fx, 2 * turn + PI * q + 0.7, 2.25, 1.5, 0.045, "hair", 1.5, 0.3, 0.3, 4.0 + q)
        comet(fx, 2 * turn + PI * q + 2.0, 2.02, 1.2, 0.035, "hair", 1.7, 0.3, 0.1, 4.0 + q)

    fx.plane((0, 0, 0), 2 * R, "disc", rot=turn)
    fx.set("disc", turn=TAU * t, gain=0.9)
    fx.set("rim", erode=0.12)
    a = np.linspace(0, 1, 160)
    for q in range(2):
        press = 0.5 + 0.5 * np.sin(PI * a) ** 0.6
        fx.arc(R + 0.03, turn + PI * q - PI / 2, turn + PI * q + PI / 2, 0.20 * press, "rim", n=160, z=0.1,
               e=(0.9 if q == 0 else 0.45) * np.sin(PI * a) ** 0.35, u=(5.0 * q, 5.0 * q + 2.0))

    # The trigrams turn against the disc. A dark copy below keeps them clear on any ground.
    for g, al in ((0.05, 0.35), (0.02, 0.55)):
        bars(fx, -turn, "under", g, 0.35, al)
    bars(fx, -turn, "bar", 0.0, 0.4, 0.95 + 0.12 * np.sin(2 * turn))

    p = fx.p
    ph = (p["ph"] + p["k"] * t) % 1
    ang = p["a"] + turn * 1.0 + ph * 0.9
    rr = p["r"] + p["dr"] * ph
    pos = np.stack([rr * np.cos(ang), rr * np.sin(ang), 0 * rr + 0.5], 1)
    vel = np.stack([-np.sin(ang), np.cos(ang), 0 * rr], 1) + 0.25 * p["dr"][:, None] * pos * [1, 1, 0]
    fx.sparks(pos, vel, "spark", length=p["ln"] * np.sin(PI * ph), width=p["w"], e=2.2 * np.sin(PI * ph) ** 1.5)
