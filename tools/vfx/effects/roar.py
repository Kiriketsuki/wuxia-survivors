"""Lion Roar. The face of a guardian lion opens its jaws, and three rings of sound roll out."""
import numpy as np
from wx import *
from effects.mountain import layer, m_burst, m_puff, polyline_dist, smin

META = dict(id="roar", size=(448, 448), frames=24, fps=30, view="top", span=9, palette="gold",
            anchor=(0.5, 0.5), blur=1, bloom=0.42)

CELL = 0.020
INK = 0.040  # Half width of the brush lines between the parts of the face.


class Face:
    """Paints parts over each other. Every part has a height, an ink line and a light value."""

    def __init__(self) -> None:
        self.x, self.y = np.meshgrid(np.arange(-3.0, 3.0, CELL), np.arange(-3.1, 2.9, CELL), indexing="ij")
        z = np.zeros(self.x.shape)
        self.H, self.ink, self.glow, self.dark, self.sd = z.copy(), z.copy(), z.copy(), z.copy(), z + 9.0

    def part(self, sd: np.ndarray, dome: float, base: float, round_: float = 0.4, glow: float | np.ndarray = 0.0,
             dark: float | np.ndarray = 0.0, line: float = 1.0, relief: np.ndarray | float = 1.0) -> None:
        w = INK * line * (0.75 + 0.7 * vnoise(self.x * 2.3 + 40, self.y * 2.3 + 40, seed=5))  # Brush lines swell and thin.
        k = ss(0.012, -0.012, sd)
        h = base + dome * np.sqrt(clamp(1 - (1 - clamp(-sd / round_)) ** 2)) * relief
        self.H = self.H * (1 - k) + h * k
        self.glow = self.glow * (1 - k) + glow * k
        self.dark = self.dark * (1 - k) + dark * k
        self.ink = np.maximum(self.ink * (1 - k), ss(0.012, -0.012, np.abs(sd) - w) if line > 0 else 0)
        self.sd = np.minimum(self.sd, sd)


def ell(x: np.ndarray, y: np.ndarray, cx: float, cy: float, rx: float, ry: float, a: float = 0.0) -> np.ndarray:
    px, py = x - cx, y - cy
    qx, qy = px * math.cos(a) + py * math.sin(a), -px * math.sin(a) + py * math.cos(a)
    return (np.hypot(qx / rx, qy / ry) - 1) * min(rx, ry)


def curl(f: Face, x: np.ndarray, cx: float, cy: float, r: float, turn: float, spin: int, base: float) -> None:
    """One snail curl of the mane. Curls are the mark of a Chinese guardian lion."""
    px, py = x - cx, f.y - cy
    rho, phi = np.hypot(px, py), np.arctan2(py, px)
    ph = phi * spin + turn + rho / r * TAU * 1.35
    ridge = 0.5 + 0.5 * np.cos(ph)
    near = ss(r * 1.05, r * 0.85, rho)
    f.part(rho - r * (1 + 0.05 * np.cos(phi * 2 + turn)), 0.42, base, r, relief=0.45 + 0.75 * ridge)
    groove = ss(-0.80, -0.97, np.cos(ph)) * near * ss(0.08 * r, 0.3 * r, rho)
    f.ink = np.maximum(f.ink, groove * 0.95)
    f.glow = np.maximum(f.glow, ss(0.90, 1.0, np.cos(ph)) * near * 0.35)


def paint(jaw: float) -> dict[str, np.ndarray]:
    """The lion face with the jaw open by 0..1."""
    f = Face()
    y = f.y
    x = np.abs(f.x)  # The face is a mirror image. Only the light breaks the symmetry.
    gap = 0.25 + 1.05 * jaw
    low = -0.72 - gap  # Bottom edge of the mouth.

    # Mane, from the outer row to the inner row.
    for row, (cnt, rad, r, base) in enumerate(((8, 2.28, 0.46, 0.0), (7, 1.86, 0.44, 0.15))):
        for k in range(cnt):
            a = PI / 2 - (k + (0.0 if row else 0.5)) * PI * 0.97 / (cnt - 0.4)
            cx, cy = math.cos(a) * rad * 1.02, math.sin(a) * rad * 0.98 + 0.05 - (0.30 * jaw if a < -0.6 else 0)
            curl(f, x, cx, cy, r * (1 + 0.12 * math.sin(k * 2.3 + row)), k * 1.3, 1, base)
    # Ears stand out of the mane.
    f.part(polyline_dist(x, y, [(1.35, 1.25), (1.72, 1.62), (2.12, 1.80)], [0.34, 0.27, 0.05])[0], 0.35, 0.35, 0.3)
    f.part(polyline_dist(x, y, [(1.42, 1.28), (1.70, 1.55), (1.95, 1.68)], [0.15, 0.13, 0.03])[0], 0.0, 0.3, 0.2, dark=0.75, line=0.5)
    # Beard curls hang under the jaw.
    for cx, cy, r in ((0.98, low - 0.10, 0.34), (0.55, low - 0.42, 0.36), (0.0, low - 0.56, 0.38)):
        curl(f, x, cx, cy, r, cx * 3, 1, 0.25)

    # Lower jaw, skull and cheeks.
    f.part(polyline_dist(x, y, [(1.18, -0.75), (0.95, low + 0.12), (0.45, low - 0.14), (0.0, low - 0.18)], [0.34, 0.30, 0.27, 0.27])[0], 0.45, 0.4, 0.3)
    skull = smin(ell(x, y, 0, 0.62, 1.45, 1.05), ell(x, y, 0.62, -0.05, 0.98, 0.80), 0.3)
    f.part(skull, 0.75, 0.5, 0.9)

    # The open mouth: black at the lips, light deep in the throat.
    mouth = smin(ell(x, y, 0, -0.72 - gap * 0.45, 1.06, 0.30 + gap * 0.50), ell(x, y, 0.62, -0.60, 0.42, 0.24), 0.2)
    throat = np.exp(-(np.hypot(f.x / 0.62, (y + 0.80 + gap * 0.42) / (0.16 + 0.42 * gap)) ** 2))
    f.part(mouth, 0.0, 0.0, 0.3, glow=throat ** 1.4 * 1.5 * (0.35 + 0.65 * jaw), dark=1.0, line=1.7)
    tongue = ell(x, y, 0, low + 0.34, 0.52, 0.34 * (0.4 + 0.6 * jaw))
    f.part(np.maximum(tongue, mouth + 0.05), 0.35, 0.15, 0.3, glow=0.25, line=0.8)
    f.ink = np.maximum(f.ink, np.exp(-(x / 0.022) ** 2) * ss(0.0, -0.1, tongue) * 0.8)

    def tooth(cx: float, y0: float, y1: float, w: float, lean: float = 0.0) -> None:
        d, _ = polyline_dist(x, y, [(cx, y0), (cx + lean * 0.5, (y0 + y1) / 2), (cx + lean, y1)], [w, w * 0.72, 0.012])
        f.part(d, 0.30, 0.7, w, glow=0.55, line=0.75)

    for cx, ln, w in ((0.10, 0.20, 0.095), (0.31, 0.22, 0.095)):
        tooth(cx, -0.62, -0.62 - ln * (0.5 + 0.5 * jaw), w)
    tooth(0.62, -0.58, -0.64 - 0.72 * (0.45 + 0.55 * jaw), 0.165, 0.06)
    for cx, ln, w in ((0.11, 0.15, 0.08), (0.30, 0.16, 0.08)):
        tooth(cx, low + 0.08, low + 0.10 + ln, w)
    tooth(0.56, low + 0.12, low + 0.20 + 0.48 * (0.4 + 0.6 * jaw), 0.135, 0.05)

    # Muzzle pads, nose, brows and eyes.
    f.part(polyline_dist(x, y, [(0.20, -0.36), (0.62, -0.36), (1.12, -0.52)], [0.27, 0.29, 0.17])[0], 0.50, 0.75, 0.28)
    for dx, dy in ((0.42, -0.30), (0.62, -0.42), (0.80, -0.32)):
        f.part(np.hypot(x - dx, y - dy) - 0.035, 0, 0.8, 0.1, dark=1.0, line=0)
    f.part(polyline_dist(x, y, [(0.0, 0.85), (0.0, 0.15)], [0.17, 0.25])[0], 0.35, 0.95, 0.22)
    f.part(smin(ell(x, y, 0, 0.02, 0.40, 0.25), ell(x, y, 0.33, -0.02, 0.20, 0.18), 0.12), 0.45, 1.05, 0.25)
    f.part(ell(x, y, 0.23, -0.07, 0.115, 0.075, 0.4), 0, 0.9, 0.1, dark=1.0, line=0.4)
    f.part(ell(x, y, 0.78, 0.50, 0.47, 0.40, 0.18), 0.12, 0.7, 0.2, dark=0.45, line=1.2)
    f.part(ell(x, y, 0.77, 0.49, 0.33, 0.31), 0.45, 0.8, 0.3, glow=1.25)
    f.part(np.hypot(x - 0.71, y - 0.46) - 0.115, 0, 0.9, 0.1, dark=1.0, line=0)
    f.glow = np.maximum(f.glow, 2.5 * np.exp(-((x - 0.66) ** 2 + (y - 0.54) ** 2) / 0.045 ** 2))
    brow = polyline_dist(x, y, [(0.24, 0.62), (0.52, 0.95), (0.98, 1.06), (1.38, 1.02), (1.66, 1.32)], [0.13, 0.21, 0.20, 0.15, 0.03])[0]
    f.part(brow, 0.45, 1.1, 0.2, glow=0.15)
    f.part(polyline_dist(x, y, [(0.45, 1.20), (0.80, 1.36), (1.05, 1.62)], [0.10, 0.12, 0.02])[0], 0.3, 1.0, 0.12, glow=0.1)
    f.part(polyline_dist(x, y, [(0.0, 1.12), (0.0, 1.32), (0.0, 1.72)], [0.15, 0.13, 0.01])[0], 0.35, 1.0, 0.15, glow=1.0)  # Fire pearl.
    for y0, a in ((0.98, 0.10), (0.05, -0.18)):  # Creases on the forehead and beside the nose.
        d, _ = polyline_dist(x, y, [(0.16 if y0 > 0.5 else 0.52, y0), (0.30 if y0 > 0.5 else 0.95, y0 + a), (0.40 if y0 > 0.5 else 1.30, y0 + a * 0.2)], [0.028, 0.030, 0.004])
        f.ink = np.maximum(f.ink, ss(0.012, -0.012, d))

    gx, gy = np.gradient(f.H, CELL)
    nz = 1 / np.sqrt(1 + gx ** 2 + gy ** 2)
    nx, ny = -gx * nz, -gy * nz
    lam = clamp(nx * -0.42 + ny * 0.62 + nz * 0.66)
    spec = clamp(nx * -0.26 + ny * 0.40 + nz * 0.88) ** 22
    shade = (lam ** 2.0 * 0.60 + spec * 0.50 + 0.02) * (1 - f.dark)
    keep = f.sd < 0.10
    idx = np.full(keep.shape, -1)
    idx[keep] = np.arange(keep.sum())
    q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    q = q[(q >= 0).all(1)]
    return dict(x=f.x[keep], y=y[keep], e=shade[keep], ink=f.ink[keep], glow=f.glow[keep], sd=f.sd[keep], faces=q.tolist())


def m_face(n: Shader) -> None:
    sh, ink, gl, sd, hx, hy = (n.attr(k) for k in ("e", "ink", "glow", "sd", "hx", "hy"))
    er, heat = n.param("erode", 0.0), n.param("heat", 0.0)
    r = n.length(hx, hy + 0.3)
    a = n.atan2(hy + 0.3, hx)
    fib = n.noise(n.cos(a) * 9.0, n.sin(a) * 9.0, r * 0.8, detail=4, rough=0.6)
    s = n.noise(hx * 1.4, hy * 1.4, 2.0, detail=6, rough=0.62, distort=0.5)
    j = n.smooth(0.28, 0.72, s * 0.55 + fib * 0.45) * 0.75 + n.clamp(1 - r / 3.2) * 0.35  # The mane goes first, the eyes last.
    k = n.smooth(er * 1.25 - 0.14, er * 1.25 + 0.02, j)
    burn = n.smooth(er * 1.25 + 0.12, er * 1.25, j) * k * n.smooth(0.0, 0.08, er)
    ins = n.smooth(0.06, 0.0, sd)
    lit = sh * (0.80 + n.smooth(0.3, 0.7, fib) * 0.40)
    n.out(glow=(gl * n.param("eyes", 1.0) * (1 - ink) + burn * 0.5 + heat * (0.25 + sh)) * k * ins * n.param("fade", 1.0),
          body=lit * (1 - ink) * n.param("lit", 1.3), alpha=n.clamp(ins * k * 0.96 * n.param("fade", 1.0)))


def m_wave(n: Shader) -> None:
    """A thick ring of sound: sharp in front, comb of fibres behind, ink in the trough."""
    x, y, z = n.pos()
    r, a = n.length(x, y), n.atan2(y, x)
    rad, wd, sd = n.param("radius", 1.0), n.param("width", 0.8), n.param("seed", 0.0)
    big = n.noise(n.cos(a) * 1.6, n.sin(a) * 1.6, sd, detail=2)
    f = n.noise(n.cos(a) * 15.0, n.sin(a) * 15.0, r * 0.7 + sd, detail=4, rough=0.6)
    d = (rad - r + (big - 0.5) * 0.30 + (f - 0.5) * 0.28) / wd  # 0 at the front, 1 at the tail.
    er = n.param("erode", 0.0)
    comb = n.smooth(er * 1.1 - 0.1, er * 1.1 + 0.25, n.smooth(0.3, 0.7, f) + 0.15)
    body = n.smooth(0.0, 0.05, d) * (n.clamp(1 - d) ** 1.6)
    lip = n.smooth(0.0, 0.03, d) * n.smooth(0.16, 0.05, d)
    rip = 0.5 + 0.5 * n.cos(d * 25.0)
    n.out(glow=(body * comb * (0.35 + rip * 0.75) + lip * n.param("hot", 1.4) * (0.4 + comb * 0.6)) * n.param("gain", 1.0),
          alpha=n.clamp(n.smooth(0.05, 0.3, d) * n.smooth(1.25, 0.6, d) * n.smooth(0.62, 0.35, f) * (1 - er) * n.param("cover", 0.7)))


JAWS = (0.0, 0.35, 0.75, 1.0)
WAVES = ((0.05, 0.54, 1.0), (0.18, 0.62, 1.0), (0.31, 0.69, 0.95))


def build(fx: Fx) -> None:
    fx.face = [paint(j) for j in JAWS]
    fx.mat("face", m_face)
    for q in range(3):
        fx.mat(f"wave{q}", m_wave, seed=q * 4.0)
    fx.mat("burst", m_burst, seed=3)
    fx.mat("puff", m_puff, grain=1.05)
    fx.mat("ink", "ink", su=1.6, sv=6, cover=0.95)
    fx.mat("mane", "streak", su=1.4, sv=6, hot=0.8)
    fx.mat("spark", "glow", soft=1.2)
    fx.mat("orb", "orb", soft=2.0, hot=0.0)
    r = np.random.default_rng(12)
    m = 46
    fx.locks = [(TAU * (k + r.uniform(-0.3, 0.3)) / m, r.uniform(0.6, 1.0), r.uniform(0.28, 0.55), r.choice((-1, 1)), r.uniform(0, TAU)) for k in range(m)]
    n = 80
    fx.pa, fx.pr = np.linspace(0, TAU, n) + r.normal(0, 0.05, n), r.uniform(0.86, 1.0, n)
    fx.ps, fx.pe = r.uniform(1.0, 2.0, n), r.uniform(0.7, 1.0, n)
    n = 130
    fx.sa, fx.sb, fx.sv = r.uniform(0, TAU, n), r.uniform(0.05, 0.40, n), r.uniform(1.4, 3.0, n)
    fx.sl, fx.sw = 0.10 + 0.6 * r.uniform(0, 1, n) ** 2.5, 0.010 + 0.022 * r.uniform(0, 1, n) ** 2


def frame(fx: Fx, t: float, i: int) -> None:
    # The roar opens fast, shakes while it lasts, then the face blows away.
    open_ = remap(t, 0.0, 0.14)
    gone = float(ss(0.36, 0.76, t))
    pop = lerp(0.72, 1.06, ease_out(remap(t, -0.03, 0.15), 3)) + 0.16 * gone
    live = float(ss(-0.03, 0.05, t) * (1 - ss(0.66, 0.76, t)))
    shake = 0.05 * math.sin(i * 2.6) * (0.1 < t < 0.45)

    f = pulse(t, 0.02, 0.16, 0.60)
    if f > 0:
        fx.set("orb", gain=0.65 * f)
        layer(fx, fx.plane((0, 0, 0), 7.0, "orb"), -5)
        fx.set("burst", radius=lerp(0.8, 1.12, ease_out(t * 3)), inner=0.40, gain=2.6 * f, flow=0.8 * t)
        layer(fx, fx.plane((0, 0, 0), 8.2, "burst"), -4)

    # Dust runs with the first ring.
    k = remap(t, 0.08, 0.92)
    if 0 < k < 1:
        rad = lerp(1.6, 3.4, ease_out(k, 1.9)) * fx.pr
        p = np.stack([np.cos(fx.pa) * rad, np.sin(fx.pa) * rad, 0 * rad], 1)
        fx.set("puff", time=1.6 * k, cover=0.8 * (1 - ss(0.55, 1, k)), lift=0.40, gain=0.0)
        layer(fx, fx.dots(p, fx.ps * (0.6 + 0.6 * k), "puff", e=clamp(1.3 - 0.6 * k) * fx.pe * ss(0, 0.08, k)), -4.5)

    for q, (t0, dur, g) in enumerate(WAVES):
        k = remap(t, t0, t0 + dur)
        if 0 < k < 1:
            fx.set(f"wave{q}", radius=lerp(1.7, 4.0, ease_out(k, 1.9)), width=lerp(1.25, 0.95, k), erode=float(ss(0.30, 1.0, k)),
                   gain=1.7 * g * (1 - k) ** 1.1 * float(ss(0, 0.08, k)), cover=0.9 * (1 - k), hot=0.9)
            layer(fx, fx.plane((0, 0, 0), 8.9, f"wave{q}"), -3 + 0.1 * q)

    if live > 0:
        # Loose locks of the mane stream outwards, one of ink for each one of light.
        fx.set("ink", erode=0.10 + 0.9 * gone)
        fx.set("mane", erode=0.12 + 0.9 * gone, flow=2.0 * t, gain=1.0 * live)
        s = np.linspace(0, 1, 22)
        stream = ease_out(remap(t, 0.0, 0.20), 2)
        for q, (a, ln, w, sg, ph) in enumerate(fx.locks):
            rad = 1.85 * pop + s * ln * lerp(0.7, 1.9, stream) * (1 + 0.5 * gone)
            rad = np.minimum(rad, 3.9)  # Long locks stop short of the frame border.
            ang = a + sg * 0.22 * s ** 1.5 + 0.10 * np.sin(s * 5 - t * 22 + ph) * s
            p = np.stack([np.cos(ang) * rad, np.sin(ang) * rad, 0 * s], 1)
            light = q % 2
            layer(fx, fx.ribbon(p, w * (1.3 if light else 1.6) * (1 - s ** 1.5) ** 0.9 * live, "mane" if light else "ink", u=(q, q + 0.9)), -2 if not light else -1.9)

        h = fx.face[int(round(open_ * 3))]
        flash = float(np.exp(-((t - 0.12) / 0.05) ** 2))
        fx.set("face", erode=max(gone, 0.6 * (1 - float(ss(-0.03, 0.07, t)))), heat=0.35 * flash, eyes=1.0 + 0.5 * flash, fade=live)
        sc = 0.86 * pop
        ob = fx.mesh(np.stack([h["x"] * sc + shake, (h["y"] + 0.25) * sc, 0 * h["x"]], 1), h["faces"], "face", e=h["e"])
        for name, key in (("ink", "ink"), ("glow", "glow"), ("sd", "sd"), ("hx", "x"), ("hy", "y")):
            ob.data.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", h[key].astype(np.float32))

    ag = t - fx.sb
    lf = clamp(1 - ag / 0.42) * (ag > 0)
    q = lf > 0
    if q.any():
        rr = np.minimum(1.8 + fx.sv[q] * ease_out(ag[q] * 2.2, 2.2), 4.0)
        d = np.stack([np.cos(fx.sa[q]), np.sin(fx.sa[q]), 0 * rr], 1)
        layer(fx, fx.sparks(d * rr[:, None], d, "spark", fx.sl[q] * (0.3 + lf[q]), fx.sw[q] * (0.3 + lf[q]), 3.2 * lf[q]), 2)
