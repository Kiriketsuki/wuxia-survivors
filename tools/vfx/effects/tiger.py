"""Tiger Claw. The face of the White Tiger flashes, and four claw rips tear through it."""
import numpy as np
from wx import *

META = dict(id="tiger", size=(384, 384), frames=20, fps=30, view="top", span=7.0, palette="gold",
            anchor=(0.35, 0.5), place=(0.5, 0.5), blur=3, bloom=0.42)

FACE = np.array([1.25, 0.25, -1.0])
SIZE = 2.35
RES = 230
RIP_ANG = -2.02  # The claws tear from the upper right to the lower left.


# ---------------------------------------------------------------- the painted face
# numpy paints the face once into vertex data. That gives brush strokes and relief in one mesh.

def _stroke(px: np.ndarray, py: np.ndarray, pts: list[tuple[float, float]], w0: float, w1: float, soft: float = 0.012) -> np.ndarray:
    """A brush stroke through pts. The width goes from w0 to w1 with a small belly."""
    p = np.array(pts, float)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    k = np.linspace(0, d[-1], 26)
    deg = min(len(p) - 1, 2)
    x, y = (np.polyval(np.polyfit(d, p[:, c], deg), k) for c in (0, 1))
    q = k / d[-1]
    w = lerp(w0, w1, q) * (0.75 + 0.5 * np.sin(q * PI))
    dist = np.min(np.hypot(px[..., None] - x, py[..., None] - y) - w, axis=-1)
    return ss(soft, -soft, dist)


def _blob(px: np.ndarray, py: np.ndarray, x: float, y: float, rx: float, ry: float, ang: float = 0.0) -> np.ndarray:
    """Distance to an ellipse, about 0 at the rim and negative inside."""
    c, s = np.cos(ang), np.sin(ang)
    u, v = (px - x) * c + (py - y) * s, -(px - x) * s + (py - y) * c
    return (np.hypot(u / rx, v / ry) - 1) * min(rx, ry)


def _poly(px: np.ndarray, py: np.ndarray, pts: np.ndarray) -> np.ndarray:
    """Signed distance to a closed polygon, negative inside."""
    best = np.full(px.shape, 9.0)
    inside = np.zeros(px.shape, bool)
    for a, b in zip(pts, np.roll(pts, -1, axis=0)):
        e, w = b - a, np.stack([px - a[0], py - a[1]], -1)
        h = np.clip((w @ e) / (e @ e + 1e-12), 0, 1)
        best = np.minimum(best, np.hypot(w[..., 0] - e[0] * h, w[..., 1] - e[1] * h))
        cross = ((a[1] > py) != (b[1] > py)) & (px < (b[0] - a[0]) * (py - a[1]) / (b[1] - a[1] + 1e-12) + a[0])
        inside ^= cross
    return np.where(inside, -best, best)


def paint_face() -> tuple[np.ndarray, list, np.ndarray, np.ndarray]:
    """Return verts, faces, uv=(light, cover) and a dissolve order."""
    g = np.linspace(-1.32, 1.32, RES)
    py, x = np.meshgrid(g, g, indexing="ij")
    px = np.abs(x)
    fur = (fbm(px * 9, py * 9, seed=3) - 0.5) * 0.10 + (vnoise(px * 26, py * 26, seed=8) - 0.5) * 0.05

    half = [(0, .80), (.30, .84), (.62, .72), (.86, .46), (.94, .22), (1.08, .02), (.95, -.08), (1.06, -.30), (.90, -.36),
            (.94, -.60), (.74, -.62), (.70, -.86), (.50, -.88), (.38, -1.08), (0, -1.14)]
    outline = np.array(half + [(-a, b) for a, b in half[::-1]])
    head = _poly(x, py, outline) + fur
    ear = _poly(px, py, np.array([(.36, .74), (.44, .98), (.58, 1.12), (.76, 1.10), (.86, .92), (.86, .62), (.70, .50)])) + fur * 0.7
    ear_in = _poly(px, py, np.array([(.50, .82), (.56, .97), (.66, 1.03), (.76, .96), (.77, .74), (.66, .66)])) + fur * 0.4
    shape = np.minimum(head, ear)
    # Strokes that run outwards fray the rim, so the face looks brushed and not cut out.
    ang, rad = np.arctan2(px, py + 0.05), np.hypot(px, py + 0.05)
    hair = fbm(ang * 11, rad * 1.6, seed=31, oct=4)
    cover = ss(0.03, -0.20, shape + (hair - 0.5) * 0.42) * ss(0.03, -0.02, shape)

    # Relief: a heightfield lit from above gives the skull its volume.
    def bump(cx: float, cy: float, sx: float, sy: float, h: float) -> np.ndarray:
        return h * np.exp(-((px - cx) / sx) ** 2 - ((py - cy) / sy) ** 2)

    z = (0.55 * np.sqrt(np.clip(1.15 - px ** 2 * 0.95 - (py + .1) ** 2 * 0.75, 0, None)) + bump(0, -.05, .17, .38, .20) + bump(.20, -.36, .19, .16, .24)
         + bump(.36, .40, .24, .13, .15) - bump(.38, .16, .17, .10, .13) + bump(.70, -.05, .20, .30, .09) + bump(0, .55, .30, .25, .07) + fur * 0.35)
    dy, dx = np.gradient(z, g, g)
    ln = np.sqrt(dx ** 2 + dy ** 2 + 1)
    lam = np.clip((dy * -0.80 + 0.62) / ln, 0, 1)
    light = 0.10 + 0.80 * lam ** 1.5
    white = np.maximum(ss(0.05, -0.08, _blob(px, py, .20, -.37, .25, .18)), ss(0.05, -0.05, _blob(px, py, .40, .37, .20, .075, .35)))
    light = light * (1 + 0.55 * white)
    light = light * (0.80 + 0.45 * fbm(px * 5, py * 16, seed=11))
    light += 0.60 * ss(-0.22, -0.03, shape) * ss(0.42, 0.68, hair)  # A lit fur rim keeps the silhouette clear.

    # Ink marks. The three bars and the stem on the brow make the character for king.
    ink = np.zeros(px.shape)
    marks = (
        ([(0, .73), (.13, .73), (.24, .77)], .042, .006), ([(0, .60), (.13, .60), (.22, .62)], .040, .006), ([(0, .47), (.12, .475), (.20, .50)], .036, .004),
        ([(0, .76), (0, .60), (0, .40)], .032, .010),
        ([(.36, .84), (.36, .68), (.29, .55)], .050, .006), ([(.56, .74), (.53, .62), (.44, .53)], .050, .004), ([(.76, .58), (.68, .50), (.58, .45)], .045, .004),
        ([(.95, .24), (.80, .24), (.66, .17)], .055, .004), ([(1.02, .00), (.84, .06), (.64, .02)], .055, .004), ([(1.00, -.28), (.82, -.18), (.60, -.14)], .055, .004),
        ([(.90, -.56), (.74, -.42), (.56, -.32)], .050, .004), ([(.70, -.82), (.60, -.68), (.48, -.55)], .045, .004),
        ([(.10, .20), (.32, .31), (.62, .47)], .028, .040),
        ([(.17, .06), (.13, -.08), (.12, -.20)], .022, .008),
        ([(0, -.28), (0, -.38), (.02, -.46)], .018, .010), ([(.02, -.46), (.18, -.53), (.38, -.42)], .020, .012),
    )
    for pts, w0, w1 in marks:
        ink = np.maximum(ink, _stroke(px, py, pts, w0, w1))
    ink = np.maximum(ink, ss(0.02, -0.03, ear_in) * 0.92)
    for wx_, wy in ((.17, -.36), (.24, -.33), (.31, -.38), (.22, -.41)):
        ink = np.maximum(ink, ss(0.006, -0.006, np.hypot(px - wx_, py - wy) - .013))
    light = light * (1 - 0.95 * ink)

    # Nose, open mouth, teeth.
    nose = _poly(px, py, np.array([(-.14, -.17), (.14, -.17), (.10, -.27), (0, -.33), (-.10, -.27)]))
    light = np.where(nose < 0, 0.16 + 0.9 * ss(-.22, -.17, py), light)
    mouth = _poly(px, py, np.array([(-.3, -.52), (.10, -.52), (.34, -.47), (.36, -.62), (.29, -.86), (.12, -.97), (-.3, -.97)])) + fur * 0.15
    m = ss(0.012, -0.012, mouth)
    tongue = ss(0.04, -0.06, _blob(px, py, 0, -.86, .17, .13))
    light = light * (1 - m) + m * (0.02 + 0.34 * tongue)
    light += 0.8 * ss(0.030, 0.0, np.abs(mouth)) * (1 - ink) * 0.6
    fangs = np.maximum.reduce([_stroke(px, py, [(.225, -.49), (.225, -.62), (.195, -.78)], .046, .003, .008),
                               _stroke(px, py, [(.17, -.96), (.175, -.86), (.165, -.76)], .034, .003, .008),
                               _stroke(px, py, [(.05, -.52), (.05, -.545), (.05, -.57)], .022, .010, .008),
                               _stroke(px, py, [(.12, -.52), (.12, -.545), (.12, -.575)], .022, .008, .008)])
    light = light * (1 - fangs) + fangs * 1.7

    # Eyes: a slanted almond in a black lid, hot iris, slit pupil.
    lid = _blob(px, py, .365, .175, .205, .095, .38)
    eye = _blob(px, py, .365, .170, .160, .060, .38)
    light = np.where(lid < 0, light * ss(-0.03, 0.02, lid) + 0.01, light)
    ie = ss(0.008, -0.010, eye)
    pupil = ss(0.010, -0.006, _blob(px, py, .355, .172, .022, .070))
    light = light * (1 - ie) + ie * (2.6 * (1 - pupil))

    keep = (cover > 0.01)
    quad = keep[:-1, :-1] | keep[1:, :-1] | keep[:-1, 1:] | keep[1:, 1:]
    ii, jj = np.nonzero(quad)
    used = np.zeros(keep.size, bool)
    f = np.stack([ii * RES + jj, ii * RES + jj + 1, (ii + 1) * RES + jj + 1, (ii + 1) * RES + jj], 1)
    used[f.ravel()] = True
    new = np.cumsum(used) - 1
    verts = np.stack([x.ravel(), py.ravel(), 0 * x.ravel()], 1)[used]
    uv = np.stack([light.ravel(), cover.ravel()], 1)[used]
    order = np.clip((0.55 * fbm(x * 6, py * 6, seed=20, oct=5) + 0.45 * hair) * 2.0 - 0.5, 0, 1).ravel()[used]
    return verts, new[f].tolist(), uv, order


# ---------------------------------------------------------------- shaders

def m_face(n: Shader) -> None:
    """Reads the painted light and cover, then burns away in the order of e."""
    light, cover = n.uv()
    er = n.param("erode", 0.0)
    e = n.attr()
    k = n.smooth(er * 1.2 - 0.12, er * 1.2, e)
    burn = n.smooth(er * 1.2 + 0.08, er * 1.2 - 0.02, e) * n.smooth(0.02, 0.12, er) * 0.8
    n.out(body=light * n.param("gain", 1.0) + burn, alpha=n.clamp(cover * k * n.param("cover", 0.9)))


def m_rip(n: Shader) -> None:
    """A deep claw wound. Black inside, torn white lips, flame that licks outwards."""
    u, v = n.uv()
    seed = n.param("seed", 0.0)
    s = v * 2 - 1
    c = n.abs(s)
    side = n.smooth(-0.1, 0.1, s) * 7.0
    big = n.noise(u * 12.0, side, seed, detail=2, rough=0.6)
    fine = n.noise(u * 34.0, side, seed + 5, detail=3, rough=0.6)
    w = n.param("open", 0.4) + (big - 0.5) * 0.85 * n.param("jag", 1.0) + (fine - 0.5) * 0.30 * n.param("jag", 1.0)
    inside = n.smooth(w, w - 0.05, c)
    lip = n.smooth(w - 0.13, w - 0.03, c) * n.smooth(w + 0.07, w, c)
    f = n.smooth(0.35, 0.68, n.noise(u * 5.0 - n.param("flow", 0.0), v * 7.0, seed, detail=5, rough=0.65, distort=0.4))
    lick = n.smooth(w + 0.42, w, c) * n.smooth(w - 0.04, w + 0.02, c) * f
    er = n.param("erode", 0.0)
    k = n.smooth(er * 1.2 - 0.15, er * 1.2 + 0.05, n.noise(u * 7.0, s * 0.8, seed + 2, detail=4, rough=0.7) * 0.9 + 0.1)
    ends = n.smooth(0.0, 0.05, u) * n.smooth(1.0, 0.95, u)
    n.out(glow=(lip * n.param("hot", 2.6) + lick * 0.8) * k * ends * n.attr() * n.param("gain", 1.0),
          alpha=n.clamp(inside * ends * n.param("cover", 0.95) * n.smooth(0.0, 0.3, k)))


def build(fx: Fx) -> None:
    fx.face = paint_face()
    fx.mat("face", m_face)
    for q in range(4):
        fx.mat(f"rip{q}", m_rip, seed=q * 7.0 + 1)
        fx.mat(f"ink{q}", "ink", su=2.0, sv=5, seed=q * 3.0 + 1)
    fx.mat("flashline", "glow", soft=1.6)
    fx.mat("thin", "glow", soft=1.3)
    fx.mat("spark", "glow", soft=1.1)
    fx.mat("aura", "mist", grain=2.2, cut=0.36, gain=0.4)
    fx.mat("star", "orb", soft=4, hot=1.2, core=0.12)
    r = np.random.default_rng(17)
    n = 130
    fx.sq = r.integers(0, 4, n)
    fx.ss = r.uniform(0.05, 0.95, n)
    fx.sd = r.normal(0, 0.6, n)
    fx.sv, fx.sl, fx.sw = r.uniform(0.5, 2.0, n), 0.10 + 0.45 * r.uniform(0, 1, n) ** 2, r.uniform(0.012, 0.034, n)


def rip_path(q: int, a: float, b: float, n: int = 90) -> tuple[np.ndarray, np.ndarray]:
    """Points of claw q from a to b along its sweep, 0 at the top and 1 at the bottom."""
    s = np.linspace(a, b, n)
    ln = (4.7, 5.6, 5.5, 4.4)[q]
    along = (s - 0.5) * ln + (-0.10, 0.12, 0.05, -0.28)[q]
    off = (q - 1.5) * 1.02
    bend = 0.34 * (1 - (2 * s - 1) ** 2) - 0.17
    p = np.stack([along, off * (1 - 0.10 * s) + bend, 0 * s], 1)
    return rot2(p, RIP_ANG) + np.array([1.12, 0.02, 0.0]), s


def frame(fx: Fx, t: float, i: int) -> None:
    # The face lunges at the viewer, holds under the claws, and burns away.
    grow = ease_out(t / 0.10, 2.5)
    er = remap(t, 0.30, 0.72)
    if er < 1:
        verts, faces, uv, order = fx.face
        size = SIZE * (0.72 + 0.28 * grow + 0.10 * remap(t, 0.1, 0.7))
        fx.set("face", erode=er, gain=(0.55 + 1.5 * np.exp(-14 * t)) * (1 - 0.5 * er), cover=0.86 * (1 - 0.6 * er) * ss(-0.03, 0.045, t))
        fx.mesh(verts * size + FACE, faces, "face", uv, order)
        fx.set("aura", time=2 * t, gain=0.5 * (1 - er) * grow, r0=0.35, r1=0.98)
        fx.plane(FACE + np.array([0, -0.1, -0.5]), size * 2.75, "aura")
        w = 1 - ss(0.25, 0.7, er)
        for sg in (-1, 1):  # Whiskers and brow hairs break the outline.
            for y0, x1, y1 in ((-0.33, 1.28, -0.12), (-0.38, 1.30, -0.42), (-0.42, 1.16, -0.70)):
                k = np.linspace(0, 1, 24)
                p = np.stack([sg * lerp(0.28, x1, k), lerp(y0, y1, k) + 0.10 * np.sin(k * PI), 0 * k], 1) * size + FACE + np.array([0, 0, 0.2])
                fx.ribbon(p, 0.045 * (1 - 0.7 * k), "thin", e=1.1 * w * (1 - k) ** 0.5)
            p = np.array([sg * 0.36, 0.175, 0.3]) * np.array([size, size, 1]) + FACE
            fx.plane(p, (1.5, 0.30), "star", e=0.8 * np.exp(-9 * t) * w, rot=sg * 0.38)

    # Four rips, one after the other, but almost together.
    for q in range(4):
        t0 = 0.17 + (0.03, 0.0, 0.02, 0.05)[q]
        go = remap(t, t0, t0 + 0.13)
        if go <= 0.02:
            continue
        head = ease_out(go, 1.6)
        age = remap(t, t0 + 0.08, 0.97)
        p, s = rip_path(q, 0.0, head)
        prof = np.sin(np.clip(s, 0, 1) ** 0.80 * PI) ** 1.05 * (0.95, 1.12, 1.08, 0.9)[q]
        z = np.array([0, 0, 0.3 + 0.05 * q])
        fx.set(f"ink{q}", erode=0.05 + 1.0 * remap(t, 0.35, 0.95), cover=0.85)
        fx.ribbon(p + np.array([0.12, -0.05, 0.1]), 1.05 * prof, f"ink{q}")
        wide = ss(0.0, 0.16, age) * (1 - 0.75 * ease_in(age, 1.6))
        fx.set(f"rip{q}", open=0.10 + 0.32 * wide, jag=0.35 + 0.65 * wide, flow=1.6 * t, erode=0.72 * remap(age, 0.35, 1.0) ** 0.9,
               hot=2.8 - 1.4 * age, gain=1.15 * (1 - ss(0.75, 1.0, age)), cover=0.97 * (1 - ss(0.45, 0.9, age)))
        fx.ribbon(p + z, 0.95 * prof + 0.01, f"rip{q}", u=(0, head), cols=9)
        # The claw itself is a white line, and the wound opens after it.
        f = 1 - ss(0.0, 0.22, age)
        if f > 0:
            fx.ribbon(p + z + np.array([0, 0, 0.3]), 0.30 * prof * f, "flashline", e=2.2 * f * (0.15 + 0.85 * (s / max(head, 0.01)) ** 2))

    # Shreds fly along the sweep.
    t0 = 0.17 + 0.13 * fx.ss * 0.8
    age = (t - t0) / 0.55
    ok = (age > 0) & (age < 1)
    if ok.any():
        a = age[ok]
        base = np.zeros((ok.sum(), 3))
        for q in range(4):
            m = fx.sq[ok] == q
            if m.any():
                pts, s = rip_path(q, 0, 1)
                base[m] = np.stack([np.interp(fx.ss[ok][m], s, pts[:, c]) for c in range(3)], 1)
        d = rot2(np.stack([0 * a + 1.0, fx.sd[ok], 0 * a], 1), RIP_ANG)
        side = rot2(np.stack([0 * a, np.sign(fx.sd[ok]) * 0.22, 0 * a], 1), RIP_ANG)
        pos = base + side + d * (fx.sv[ok] * ease_out(a, 2.4) * 0.75)[:, None] + np.array([0, 0, 0.8])
        fx.sparks(pos, d, "spark", length=fx.sl[ok] * (1.25 - a), width=fx.sw[ok] * (1.1 - a), e=3.0 * (1 - a))
