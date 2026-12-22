"""Seven Stars. A star falls on a straight beam, flares in four points and leaves dust of light."""
import numpy as np
from wx import *
from effects.mountain import layer, m_burst, m_puff

META = dict(id="star", size=(256, 448), frames=22, fps=30, view="tilt", span=3.6, palette="moon",
            anchor=(0.5, 0.14), blur=2, bloom=0.5)

HIT = 0.20
TOPZ = 8.6
# The Dipper from the tip of the handle to the bowl.
DIPPER = np.array([(-1.18, 0.98), (-0.72, 1.12), (-0.28, 0.72), (0.20, 0.42), (0.22, -0.22), (0.95, -0.30), (1.08, 0.36)])
SIZES = np.array([0.85, 1.0, 0.85, 0.7, 0.8, 0.95, 1.1])


def m_flare(n: Shader) -> None:
    """Four long points and four short ones. Thin needles with a coloured skirt."""
    u, v = n.uv()
    x, y = n.abs(u * 2 - 1), n.abs(v * 2 - 1)
    r = n.length(x, y)

    def star(a: Sk, b: Sk, p: float) -> Sk:
        return n.clamp(1 - (a ** p + b ** p) ** (1 / p))

    long_ = star(x, y, 0.34)
    wide = star(x, y, 0.55)
    dx, dy = n.abs(x - y) * 0.707, (x + y) * 0.707
    diag = star(dx * 1.8, dy * 1.8, 0.36)
    n.out(glow=((long_ ** 1.5) * 3.2 + (wide ** 2.4) * 0.55 + (diag ** 1.8) * 1.2 + (n.clamp(1 - r * 1.8) ** 3.0) * 0.30) * n.attr() * n.param("gain", 1.0))


def m_beam(n: Shader) -> None:
    """A straight beam. u runs down from the sky, v runs across. head is the place of the star."""
    u, v = n.uv()
    c = n.clamp(1 - n.abs(v * 2 - 1))
    t = n.param("flow", 0.0)
    er = n.param("erode", 0.0)
    f = n.noise(v * 13.0, u * 1.2 - t, 1.0, detail=4, rough=0.6)
    s = n.noise(v * 3.0, u * 2.6 - t * 2.0, 6.0, detail=5, rough=0.65)
    k = n.smooth(er * 1.2 - 0.15, er * 1.2 + 0.12, s * 0.8 + c * 0.2 + 0.05)
    core = n.smooth(0.90, 0.985, c)
    n.out(glow=((c ** 2.4) * (0.10 + n.smooth(0.42, 0.7, f) * 0.95) + core * n.param("hot", 2.2)) * k * n.attr() * n.param("gain", 1.0),
          alpha=n.clamp(n.smooth(0.05, 0.4, c) * n.smooth(0.52, 0.36, f) * k * n.attr() * n.param("cover", 0.6)))


def build(fx: Fx) -> None:
    fx.mat("flare", m_flare)
    fx.mat("point", m_flare)  # One material has one gain per frame, so the Dipper needs its own.
    fx.mat("beam", m_beam)
    fx.mat("burst", m_burst, seed=2)
    fx.mat("puff", m_puff, grain=2.2)
    fx.mat("shock", "shock", rough=0.05, hot=1.0)
    fx.mat("shock2", "shock", rough=0.10, hot=0.6, seed=3)
    fx.mat("ink", "ink", su=1.5, sv=6, cover=0.9)
    fx.mat("ray", "streak", su=1.3, sv=6, hot=1.4)
    fx.mat("line", "glow", soft=1.5)
    fx.mat("spark", "glow", soft=1.2)
    fx.mat("orb", "orb", soft=2.5, hot=0.6)
    r = np.random.default_rng(17)
    fx.stroke = [(TAU * (k + r.uniform(-0.3, 0.3)) / 16, r.uniform(0.5, 1.0), r.uniform(0.12, 0.34)) for k in range(16)]
    n = 90
    fx.sa, fx.sv, fx.sz = r.uniform(0, TAU, n), r.uniform(0.6, 2.4, n), r.uniform(1.0, 9.0, n)
    fx.sl, fx.sw, fx.sk = 0.06 + 0.3 * r.uniform(0, 1, n) ** 2.5, 0.008 + 0.014 * r.uniform(0, 1, n) ** 2, r.uniform(0.25, 0.6, n)
    n = 95
    fx.mx, fx.my, fx.mz = r.normal(0, 0.36, n), r.normal(0, 0.25, n), 7.6 * r.uniform(0, 1, n) ** 1.4
    fx.mb, fx.mu, fx.ms = r.uniform(0.0, 0.25, n), r.uniform(0.3, 2.0, n), 0.05 + 0.13 * r.uniform(0, 1, n) ** 3
    fx.mp, fx.mk = r.uniform(0, TAU, n), r.uniform(0.4, 0.75, n)
    n = 26
    fx.pa, fx.pr, fx.ps = np.linspace(0, TAU, n) + r.normal(0, 0.08, n), r.uniform(0.8, 1.0, n), r.uniform(0.6, 1.0, n)


def beam(fx: Fx, top: float, bot: float, w: float, d: float) -> None:
    s = np.linspace(0, 1, 24)
    pts = np.stack([0 * s, 0 * s, lerp(top, bot, s)], 1)
    layer(fx, fx.ribbon(pts, w, "beam", e=ss(0.0, 0.12, s), u=(0, (top - bot) / 4), cols=9), d)


def frame(fx: Fx, t: float, i: int) -> None:
    hit = t - HIT
    if i / (META["frames"] - 1) < HIT:
        t = i / (META["frames"] - 1)  # Sub-frames would show two stars, so the fall has no blur.
        k = ease_in(remap(t, -0.02, HIT), 1.9)
        z = lerp(7.0, 0.35, k)
        g = float(ss(-0.03, 0.05, t))
        fx.set("beam", erode=0.0, flow=4 * t, gain=1.3 * g, cover=0.7 * g, hot=2.2)
        beam(fx, TOPZ, z, 0.42 + 0.25 * k, -2)
        fx.set("flare", gain=1.7 * g)
        layer(fx, fx.plane((0, 0, z), (2.6, 3.6), "flare", face=True), 2)
        # A ring on the ground waits for the star.
        a = np.linspace(0, TAU, 80)
        fx.arc(lerp(0.88, 0.45, k), 0, TAU, 0.05, "line", n=80, bias=0.5, e=1.1 * g * (0.4 + 0.6 * np.abs(np.sin(a * 3.5)) ** 2))
        return

    # Ink splash and light spears lie on the ground.
    k = ease_out(remap(hit, 0.0, 0.20), 3)
    die = remap(hit, 0.08, 0.50)
    if die < 1:
        fx.set("ink", erode=0.08 + 0.95 * die)
        fx.set("ray", erode=0.12 + 0.9 * clamp(die * 1.4), gain=1.3 * (1 - die), flow=k)
        for q, (a, ln, w) in enumerate(fx.stroke):
            d = np.array([math.cos(a), math.sin(a), 0])
            s = np.linspace(0, 1, 14)
            pts = d * lerp(0.15 + 0.35 * k, 0.4 + 1.1 * ln * k, s)[:, None]
            pts[:, 1] = np.where(pts[:, 1] < 0, pts[:, 1] * 0.5, pts[:, 1])
            light = q % 3 == 0
            layer(fx, fx.ribbon(pts, w * (0.8 if light else 1.3) * np.sin(PI * (0.15 + 0.85 * s)) ** 0.8, "ray" if light else "ink",
                                normal=(0, 0, 1), u=(q, q + 1), cols=7), -2.5 if light else -3)

    kk = remap(hit, 0.0, 0.6)
    if kk < 1:
        g = ease_out(kk, 2.6)
        R = lerp(0.4, 1.12, g) * fx.pr
        p = np.stack([np.cos(fx.pa) * R, np.sin(fx.pa) * R * 0.85, 0.08 + 0.7 * kk + 0 * R], 1)
        o = np.argsort(-p[:, 1])
        fx.set("puff", time=1.5 * kk, cover=0.7 * (1 - ss(0.5, 1, kk)), lift=0.45, gain=1.2 * (1 - kk) ** 3)
        layer(fx, fx.dots(p[o], (fx.ps * (0.55 + 0.35 * g))[o], "puff", e=clamp(1.15 - 0.8 * kk) + 0 * R), -2)

    for key, lag, r1, w, g in (("shock", 0.0, 0.78, 0.24, 1.6), ("shock2", 0.07, 0.74, 0.18, 1.1)):
        q = remap(hit, lag, lag + 0.36)
        if 0 < q < 1:
            fx.set(key, radius=lerp(0.15, r1, ease_out(q, 2.6)), width=w * (1 - 0.4 * q), gain=g * (1 - q) ** 1.3)
            layer(fx, fx.plane((0, 0.1, 0.03), 2.7, key), -1)

    # The beam thins to a thread and breaks.
    g = 1 - ss(0.12, 0.50, hit)
    if g > 0:
        slam = float(np.exp(-hit * 14))
        fx.set("beam", erode=float(ss(0.06, 0.50, hit)), flow=4 * t, gain=0.9 * g + 0.35 * slam, cover=0.8 * g, hot=1.8)
        beam(fx, TOPZ, 0.0, 0.75 * g + 0.6 * slam, 1)

    f = float(np.exp(-hit * 6.5)) * (1 - ss(0.30, 0.52, hit))
    if f > 0.01:
        grow = ease_out(remap(hit, -0.03, 0.10), 2)
        z = 1.0
        fx.set("burst", radius=0.95, gain=0.75 * f, flow=hit)
        layer(fx, fx.plane((0, 0, z), 2.9, "burst", face=True), 2)
        fx.set("flare", gain=2.6 * f ** 0.8)
        layer(fx, fx.plane((0, 0, z), (3.5 * grow, 3.9 * grow), "flare", face=True), 4)
        fx.set("orb", gain=0.22 * f)
        layer(fx, fx.plane((0, 0, z), 2.2, "orb", face=True), 3)

    lf = clamp(1 - hit / fx.sk)
    q = lf > 0
    if q.any():
        a, l = fx.sa[q], lf[q]
        go = ease_out(hit * 2.2, 2.4)
        z = np.maximum(0.2 + fx.sz[q] * hit * 1.5 - 9 * hit * hit, 0.03)
        p = np.stack([np.cos(a) * fx.sv[q] * go * 0.62, np.maximum(np.sin(a) * fx.sv[q] * go * 0.45, -0.6), z], 1)
        d = np.stack([np.cos(a) * fx.sv[q], np.sin(a) * fx.sv[q], fx.sz[q] * 0.8 - 12 * hit], 1)
        layer(fx, fx.sparks(p, d, "spark", fx.sl[q] * (0.4 + l), fx.sw[q] * (0.4 + l), 3.4 * l), 5)

    # Dust of light hangs where the beam was and twinkles down.
    ag = hit - fx.mb
    lf = clamp(1 - ag / fx.mk) * (ag > 0)
    q = lf > 0
    if q.any():
        tw = 0.45 + 0.55 * np.sin(fx.mp[q] + 34 * hit) ** 2
        sway = 0.12 * np.sin(fx.mp[q] + 7 * hit)
        spread = 0.55 + 1.3 * ease_out(ag[q] * 1.6, 2)
        p = np.stack([fx.mx[q] * spread + sway, fx.my[q] * spread, np.maximum(fx.mz[q] - fx.mu[q] * ag[q] * 1.8, 0.05)], 1)
        p[:, 0] = clamp(p[:, 0], -1.5, 1.5)
        fx.set("orb", gain=1.0)
        layer(fx, fx.dots(p, fx.ms[q] * 1.1 * (0.4 + lf[q]), "orb", e=1.5 * lf[q] * tw), 6)

    # The Seven Stars show for a moment in the trail: seven points on one thin line.
    on = float(ss(0.04, 0.12, hit) * (1 - ss(0.42, 0.79, hit)))
    if on > 0.01:
        p = np.stack([DIPPER[:, 0] * 1.15, 0 * DIPPER[:, 0], (3.25 + DIPPER[:, 1] * 1.45 - 0.35 * hit) / 0.6], 1)
        show = clamp(remap(hit, 0.05, 0.22) * 8 - np.arange(7))  # The stars light up one after the other.
        for a in range(6):
            if show[a + 1] > 0:
                layer(fx, fx.ribbon(np.linspace(p[a], lerp(p[a], p[a + 1], show[a + 1]), 8), 0.045, "line", e=0.75 * on), 6.5)
        fx.set("point", gain=1.4)
        layer(fx, fx.dots(p, SIZES * (0.8 + 0.4 * on) * (show > 0), "point", e=on * show), 7)
