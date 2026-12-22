"""Mountain Palm. A golden hand falls from heaven and stamps its print into the ground.

quake, bell and bellbreak import the small geometry helpers of this file.
"""
import numpy as np
from wx import *

META = dict(id="mountain", size=(448, 512), frames=32, fps=30, view="tilt", span=8, palette="gold",
            anchor=(0.5, 0.3), blur=2, bloom=0.42)

HIT = 0.26  # The palm lands here, frame 8.
CELL = 0.022
SIZE = 1.13
Y_SHIFT = -0.50  # Local y of the hand that lands on the anchor is -Y_SHIFT.


# ---------------------------------------------------------------- shared helpers

def layer(fx: Fx, ob: object, d: float) -> None:
    """Move an object along the view line. The picture stays the same, only the draw order changes."""
    if ob is not None:
        ob.matrix_world.translation = [a + b * d for a, b in zip(ob.matrix_world.translation, fx.view)]


def polyline_dist(x: np.ndarray, y: np.ndarray, pts: list, r: list) -> tuple[np.ndarray, np.ndarray]:
    """Distance to a tapered capsule chain and the position 0..1 along it."""
    best, along = np.full(x.shape, 1e9), np.zeros(x.shape)
    m = len(pts) - 1
    for i in range(m):
        ax, ay = pts[i]
        dx, dy = pts[i + 1][0] - ax, pts[i + 1][1] - ay
        k = clamp(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy))
        d = np.hypot(x - ax - k * dx, y - ay - k * dy) - (r[i] + (r[i + 1] - r[i]) * k)
        along = np.where(d < best, (i + k) / m, along)
        best = np.minimum(best, d)
    return best, along


def smin(a: np.ndarray, b: np.ndarray, k: float) -> np.ndarray:
    h = clamp(0.5 + 0.5 * (b - a) / k)
    return b + (a - b) * h - k * h * (1 - h)


def make_cracks(rng: np.random.Generator, n: int, r0: float, r1: float, jag: float = 0.22,
                branch: int = 3) -> list[tuple[np.ndarray, np.ndarray, float]]:
    """Branching ground cracks. Each entry is points (m,2), distance from the centre 0..1, and weight."""
    out = []

    def grow(p: np.ndarray, a: float, d0: float, d1: float, wt: float, depth: int) -> None:
        m = max(5, int((d1 - d0) / 0.16))
        pts, ds = [p], [d0]
        base = a
        for _ in range(m):
            a = base + rng.normal(0, jag) * 1.6
            base += rng.normal(0, jag * 0.25)
            p = p + np.array([math.cos(a), math.sin(a)]) * (d1 - d0) / m
            pts.append(p)
            ds.append(ds[-1] + (d1 - d0) / m)
        out.append((np.array(pts), np.array(ds) / r1, wt))
        if depth > 0:
            for _ in range(int(rng.integers(branch - 1, branch + 1))):
                i = int(rng.integers(1, max(2, int(m * 0.8))))
                side = rng.choice((-1, 1)) * rng.uniform(0.45, 1.0)
                grow(pts[i], base + side, ds[i], min(r1, ds[i] + (d1 - ds[i]) * rng.uniform(0.35, 0.8)), wt * 0.55, depth - 1)

    for i in range(n):
        a = TAU * (i + rng.uniform(-0.3, 0.3)) / n
        grow(np.array([math.cos(a), math.sin(a)]) * r0, a, r0, r1 * rng.uniform(0.62, 1.0), 1.0, 2)
    return out


def draw_cracks(fx: Fx, cracks: list, front: float, width: float, mat: str, e: float, z: float = 0.02,
                fade_in: float = 0.0) -> object:
    """Draw every crack up to the distance `front`. All strips go into one mesh."""
    V, F, U, E = [], [], [], []
    b = 0
    for pts, d, wt in cracks:
        k = clamp((front - d) / 0.12)
        if k.max() <= 0:
            continue
        tan = np.gradient(pts, axis=0)
        nor = np.stack([-tan[:, 1], tan[:, 0]], 1) / (np.linalg.norm(tan, axis=1, keepdims=True) + 1e-9)
        s = np.linspace(0, 1, len(pts))
        w = width * wt * (1 - s) ** 0.6 * k * (0.65 + 0.7 * vnoise(s * 9, wt * 31 + d[0] * 57)) + 0.004
        for v in (0.0, 0.5, 1.0):
            V.append(np.column_stack([pts + nor * ((v - 0.5) * w)[:, None], np.full(len(pts), z)]))
            U.append(np.column_stack([d, np.full(len(pts), v)]))
            E.append(e * k * ss(fade_in - 0.1, fade_in + 0.15, d) if fade_in > 0 else e * k)
        m = len(pts)
        for c in range(2):
            F += [(b + c * m + i, b + c * m + i + 1, b + (c + 1) * m + i + 1, b + (c + 1) * m + i) for i in range(m - 1)]
        b += 3 * m
    return fx.mesh(np.concatenate(V), F, mat, np.concatenate(U), np.concatenate(E)) if V else None


_P = (1 + 5 ** 0.5) / 2
ICO_V = np.array([(-1, _P, 0), (1, _P, 0), (-1, -_P, 0), (1, -_P, 0), (0, -1, _P), (0, 1, _P), (0, -1, -_P), (0, 1, -_P),
                  (_P, 0, -1), (_P, 0, 1), (-_P, 0, -1), (-_P, 0, 1)]) / 1.9
ICO_F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
         (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]


def make_rocks(rng: np.random.Generator, n: int) -> list[np.ndarray]:
    return [(ICO_V + rng.normal(0, 0.17, ICO_V.shape)) * rng.uniform(0.55, 1.15, 3) for _ in range(n)]


def draw_rocks(fx: Fx, shapes: list, pos: np.ndarray, size: np.ndarray, spin: np.ndarray, mat: str, e: float = 1.0) -> None:
    """Many flat shaded rocks in one mesh. spin is one angle per rock."""
    V, F = [], []
    for i, sh in enumerate(shapes):
        if size[i] < 0.01:
            continue
        ax = (math.cos(i * 2.4), math.sin(i * 2.4), 0.5)
        F += [tuple(q + 12 * len(V) for q in f) for f in ICO_F]
        V.append(rot_axis(sh, ax, float(spin[i])) * size[i] + pos[i])
    if V:
        fx.mesh(np.concatenate(V), F, mat, e=e)


def m_puff(n: Shader) -> None:
    """One billow of dust for fx.dots. Noise from the world place makes every billow different."""
    u, v = n.uv()
    x, y, z = n.pos()
    sy = y * 0.8 + z * 0.6
    t, sc = n.param("time", 0.0), n.param("grain", 1.5)
    r = n.length(u * 2 - 1, v * 2 - 1)

    def cloud(dx: float, dy: float) -> Sk:
        return n.noise((x + dx) * sc, (sy + dy) * sc, 3.0, w=t, detail=5, rough=0.55, distort=0.5)

    a = cloud(0.0, 0.0)
    relief = n.clamp((a - cloud(-0.10, 0.12)) * 3.6 + 0.30)  # Light from the upper left gives the billow volume.
    e = n.attr()
    k = n.smooth(0.0, 0.34, a - 0.10 - r * 0.46 - (1 - e) * 0.5) * n.smooth(1.0, 0.7, r)
    n.out(alpha=n.clamp(k * n.param("cover", 0.8)), body=relief * n.param("lift", 0.5),
          glow=k * n.smooth(0.55, 0.0, v) * relief * n.param("gain", 0.0))


def m_crack(n: Shader) -> None:
    """A split in the ground: a black gap, molten light inside."""
    u, v = n.uv()
    c = n.clamp(1 - n.abs(v * 2 - 1))
    e = n.attr()
    hot = n.smooth(0.25, 0.85, c) * n.param("hot", 2.2)
    n.out(glow=(hot + c * 0.5) * e * n.param("gain", 1.0), alpha=n.smooth(0.0, 0.35, c) * n.clamp(e) * n.param("cover", 0.9))


# ---------------------------------------------------------------- the hand

def hand_field() -> dict[str, np.ndarray]:
    """The open palm as a height field: signed distance, light, glowing lines."""
    x, y = np.meshgrid(np.arange(-2.75, 2.25, CELL), np.arange(-3.0, 4.15, CELL), indexing="ij")
    fingers = [([(-0.86, 0.95), (-1.06, 1.95), (-1.16, 3.0)], [0.36, 0.335, 0.25]),
               ([(-0.26, 1.10), (-0.29, 2.30), (-0.27, 3.5)], [0.37, 0.345, 0.26]),
               ([(0.36, 1.05), (0.50, 2.15), (0.62, 3.2)], [0.35, 0.325, 0.245]),
               ([(0.94, 0.75), (1.24, 1.6), (1.46, 2.42)], [0.30, 0.275, 0.205])]
    thumb = ([(-0.62, -0.95), (-1.32, -0.25), (-1.82, 0.42), (-2.12, 1.14)], [0.62, 0.45, 0.36, 0.25])
    body, _ = polyline_dist(x, y, [(-0.62, 0.62), (0.05, 0.72), (0.66, 0.42)], [0.60, 0.62, 0.55])
    low, _ = polyline_dist(x, y, [(-0.45, -0.9), (0.45, -0.95)], [0.80, 0.82])
    mid, _ = polyline_dist(x, y, [(-0.42, -0.1), (0.55, -0.2)], [0.78, 0.74])
    wrist, _ = polyline_dist(x, y, [(0.0, -1.2), (0.0, -3.4)], [0.92, 0.80])
    palm = smin(smin(smin(body, low, 0.35), mid, 0.3), wrist, 0.35)
    sd = palm
    whole = palm
    for pts, r in fingers:
        whole = smin(whole, polyline_dist(x, y, pts, r)[0], 0.12)
    # The palm swells on into the finger roots, so no valley cuts the hand there.
    H = 0.55 * np.sqrt(clamp(1 - (1 - clamp(-whole / 0.55)) ** 2)) * ss(1.75, 0.95, y + 0.25 * x ** 2 * (x > 0))
    lines = np.zeros(x.shape)
    for pts, r in fingers:
        d, s = polyline_dist(x, y, pts, r)
        d = d + 0.014 * np.cos(clamp((s - 0.04) / 0.96) * 3 * TAU) * ss(0.1, 0.3, s) * ss(1.0, 0.85, s)  # Fingers pinch at the joints.
        sd = smin(sd, d, 0.07)
        rr = np.interp(s, np.linspace(0, 1, 3), r)
        dome = np.sqrt(clamp(1 - clamp(1 + d / rr) ** 2)) * rr * 1.3
        seg = 0.72 + 0.28 * np.abs(np.sin(clamp((s - 0.02) / 0.98) * 3 * PI)) ** 0.7  # Three pads with two joints.
        H = -smin(-H, -(dome * seg * ss(0.0, 0.3, s)), 0.10)
        for j in (0.10, 0.375, 0.68):
            bow = 0.02 * (d / rr + 1) ** 2
            lines = np.maximum(lines, np.exp(-((s - j - bow) / 0.010) ** 2) * ss(-0.02, -0.16, d) * 0.5)
    d, s = polyline_dist(x, y, *thumb)
    sd = smin(sd, d, 0.12)
    rr = np.interp(s, np.linspace(0, 1, 4), thumb[1])
    H = np.maximum(H, np.sqrt(clamp(1 - clamp(1 + d / rr) ** 2)) * rr * 1.2 * ss(0.0, 0.3, s))
    lines = np.maximum(lines, np.exp(-((s - 0.70) / 0.012) ** 2) * ss(0.0, -0.12, d) * 0.55)

    def mount(cx: float, cy: float, rx: float, ry: float, h: float, a: float = 0.0) -> np.ndarray:
        px, py = x - cx, y - cy
        qx, qy = px * math.cos(a) + py * math.sin(a), -px * math.sin(a) + py * math.cos(a)
        return h * np.exp(-(qx / rx) ** 2 - (qy / ry) ** 2)

    inside = ss(0.0, -0.3, palm)
    H = H + inside * (mount(-0.80, -0.55, 0.50, 0.85, 0.50, -0.5) + mount(0.75, -0.65, 0.42, 0.85, 0.36)
                      + sum(mount(cx, cy, 0.27, 0.25, 0.20) for cx, cy in ((-0.80, 0.86), (-0.25, 1.0), (0.33, 0.93), (0.86, 0.62)))
                      - mount(0.02, 0.05, 0.55, 0.60, 0.22))
    # Heart, head, life and fate lines, as a brush would draw them.
    for pts, w in (([(1.12, 0.22), (0.70, 0.30), (0.20, 0.42), (-0.25, 0.60), (-0.52, 0.92)], 0.042),
                   ([(-1.12, 0.30), (-0.60, 0.22), (0.0, 0.02), (0.55, -0.28), (0.85, -0.55)], 0.044),
                   ([(-1.10, 0.38), (-0.62, 0.16), (-0.28, -0.35), (-0.16, -0.95), (-0.30, -1.55)], 0.050),
                   ([(0.12, 0.62), (0.10, 0.0), (0.02, -0.7), (0.05, -1.3)], 0.026)):
        q = np.array(pts)
        tt = np.linspace(0, 1, 40)
        k = np.linspace(0, 1, len(q))
        c = np.polyfit(k, q, len(q) - 1)
        curve = [(float(np.polyval(c[:, 0], a)), float(np.polyval(c[:, 1], a))) for a in tt]
        d, s = polyline_dist(x, y, curve, list(w * np.sin(PI * (0.12 + 0.82 * tt)) ** 0.8))
        lines = np.maximum(lines, ss(0.03, -0.02, d))
        H = H - 0.10 * np.exp(-(clamp(d, 0, 9) / 0.07) ** 2)
    gx, gy = np.gradient(H, CELL)
    nz = 1 / np.sqrt(1 + gx ** 2 + gy ** 2)
    nx, ny = -gx * nz, -gy * nz
    lam = clamp(nx * -0.50 + ny * 0.58 + nz * 0.64)
    spec = clamp(nx * -0.30 + ny * 0.36 + nz * 0.88) ** 26
    shade = lam ** 2.3 * 0.62 + spec * 0.45 + 0.02
    keep = (sd < 0.42)
    return dict(x=x, y=y, sd=sd, H=H, shade=shade, lines=lines, keep=keep)


def m_hand(n: Shader) -> None:
    sh, lin, sd, hx, hy = (n.attr(k) for k in ("e", "lin", "sd", "hx", "hy"))
    er, heat = n.param("erode", 0.0), n.param("heat", 0.0)
    brush = n.noise(hx * 9.0, hy * 1.3, 2.0, detail=4, rough=0.6, distort=0.3)
    s = n.noise(hx * 1.5, hy * 1.1, n.param("seed", 0.0), detail=6, rough=0.62, distort=0.5)
    wob = n.noise(hx * 2.5, hy * 2.5, 7.0, detail=4)
    wrist = n.smooth(-2.45, -1.15, hy + (brush - 0.5) * 2.0)
    j = n.smooth(0.28, 0.72, s) * 0.8 + n.clamp(sd * -0.35)
    k = n.smooth(er * 1.2 - 0.12, er * 1.2 + 0.02, j) * wrist
    burn = n.smooth(er * 1.2 + 0.11, er * 1.2 + 0.0, j) * k * n.smooth(0.0, 0.08, er)
    ins = n.smooth(0.012, -0.03, sd)
    rim = n.smooth(-0.13, -0.01, sd) * ins
    ink = n.smooth(0.05 + (wob - 0.4) * 0.35, 0.0, sd)
    halo = n.exp(n.max(sd, 0.0) * -7.0) * (1 - ins) * n.param("halo", 0.35)
    lit = sh * (0.72 + n.smooth(0.3, 0.7, brush) * 0.45) * (1 - lin * 0.6)
    glow = (rim * n.param("rim", 1.1) + lin * n.param("line", 1.5) + heat * (0.35 + sh)) * ins + burn * 1.0 * ins + halo * (1 - ink)
    n.out(glow=glow * k * n.param("fade", 1.0), body=lit * n.param("lit", 1.0) * ins,
          alpha=n.clamp(n.max(ink, ins) * k * n.param("cover", 0.94) * n.param("fade", 1.0)))


def m_print(n: Shader) -> None:
    """The mark left in the ground. It glows like hot iron and cools from the edge in."""
    sh, lin, sd, hx, hy = (n.attr(k) for k in ("e", "lin", "sd", "hx", "hy"))
    heat, fade = n.param("heat", 1.0), n.param("fade", 1.0)
    s = n.noise(hx * 2.2, hy * 2.2, 4.0, detail=6, rough=0.65, distort=0.4)
    v = n.voronoi(hx, hy, 1.0, scale=2.6, feature="DISTANCE_TO_EDGE")
    w = n.smooth(-2.0, -1.35, hy + (s - 0.5) * 1.6)
    w = w * n.smooth(n.param("erode", 0.0) * 1.1 - 0.12, n.param("erode", 0.0) * 1.1, s * 0.8 + n.clamp(sd * -0.5) + 0.1)
    ins = n.smooth(0.03, -0.05, sd + (s - 0.5) * 0.10) * w
    wall = n.smooth(-0.26, -0.03, sd) * ins
    vein = n.smooth(0.07, 0.0, v)
    ember = n.smooth(0.62 - heat * 0.45, 0.95 - heat * 0.45, s + 0.12)
    n.out(glow=(wall * (0.12 + heat * 0.85) + lin * ins * (0.15 + heat * 1.3) + ins * ember * heat * 0.45 + ins * vein * heat * 0.45)
          * fade * n.param("gain", 1.0),
          alpha=n.clamp(n.smooth(0.22, -0.02, sd + (s - 0.5) * 0.35) * w * 0.85 * n.param("scorch", 1.0)))


def draw_hand(fx: Fx, mat: str, center: tuple, size: float, tilt: float, flat: float = 1.0) -> object:
    """tilt 0 lies on the ground with fingers up the screen. tilt 1 faces the camera."""
    h = fx.hand
    a = tilt * math.acos(TILT_SIN)
    uy, un = np.array([0, math.cos(a), math.sin(a)]), np.array([0, -math.sin(a), math.cos(a)])
    p = (h["vx"][:, None] * np.array([1.0, 0, 0]) + (h["vy"] + Y_SHIFT)[:, None] * uy + (h["vh"] * flat)[:, None] * un) * size
    ob = fx.mesh(p + np.asarray(center, float), h["faces"], mat, e=h["ve"])
    for name, key in (("lin", "vl"), ("sd", "vs"), ("hx", "vx"), ("hy", "vy")):
        ob.data.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", h[key].astype(np.float32))
    return ob


def index_hand() -> dict:
    h = hand_field()
    keep = h["keep"]
    nu, nv = keep.shape
    idx = np.full(keep.shape, -1)
    idx[keep] = np.arange(keep.sum())
    q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    q = q[(q >= 0).all(1)]
    return dict(vx=h["x"][keep], vy=h["y"][keep], vh=h["H"][keep], ve=h["shade"][keep], vl=h["lines"][keep],
                vs=h["sd"][keep], faces=q.tolist())


def m_beam(n: Shader) -> None:
    """Falling streaks of light. u runs down, v runs across."""
    u, v = n.uv()
    c = n.clamp(1 - n.abs(v * 2 - 1))
    f = n.noise(v * 16.0, u * 0.7 + n.param("flow", 0.0), n.param("seed", 0.0), detail=4, rough=0.6)
    n.out(glow=n.smooth(0.42, 0.75, f) * n.smooth(0.0, 0.6, c) * n.smooth(0.0, 0.45, u) * n.smooth(1.0, 0.8, u) * n.param("gain", 1.0),
          alpha=n.clamp(n.smooth(0.5, 0.36, f) * n.smooth(0.0, 0.5, c) * n.smooth(0.0, 0.5, u) * n.smooth(1.0, 0.8, u) * n.param("cover", 0.0)))


def m_burst(n: Shader) -> None:
    """Broken rays that leave the centre of a fx.plane. `radius` is the reach of the longest rays."""
    u, v = n.uv()
    x, y = u * 2 - 1, v * 2 - 1
    r = n.length(x, y)
    a = n.atan2(y, x)
    sd = n.param("seed", 0.0)
    f = n.noise(n.cos(a) * 7.0, n.sin(a) * 7.0, sd, detail=4, rough=0.7)
    g = n.noise(n.cos(a) * 20.0, n.sin(a) * 20.0, r * 1.5 - n.param("flow", 0.0), detail=2)
    reach = n.param("radius", 0.9) * (0.35 + n.smooth(0.35, 0.72, f) * 0.65)
    k = n.clamp(1 - r / reach)
    n.out(glow=(k ** 0.8) * (0.3 + n.smooth(0.4, 0.65, g)) * n.smooth(n.param("inner", 0.0), n.param("inner", 0.0) + 0.15, r) * n.param("gain", 1.0))


def build(fx: Fx) -> None:
    fx.hand = index_hand()
    fx.mat("hand", m_hand)
    fx.mat("print", m_print)
    fx.mat("crack", m_crack)
    fx.mat("burst", m_burst)
    fx.mat("puff", m_puff)
    fx.mat("ink", "ink", su=1.2, sv=6, cover=0.92)
    fx.mat("ray", "streak", su=1.2, sv=6, hot=1.4)
    fx.mat("beam", m_beam)
    fx.mat("shock", "shock", rough=0.05)
    fx.mat("shock2", "shock", rough=0.1, seed=3)
    fx.mat("mist", "mist")
    fx.mat("spark", "glow", soft=1.2)
    fx.mat("orb", "orb", soft=3, hot=1.0)
    fx.mat("rock", "solid", lit=0.5, dark=0.03, rim=0.5)
    r = np.random.default_rng(11)
    fx.cracks = make_cracks(r, 17, 1.4, 3.4)
    for q, _, _ in fx.cracks:
        q[:, 1] = np.where(q[:, 1] < 0, q[:, 1] * 0.86, q[:, 1])  # The frame is short below the anchor.
    fx.pa, fx.pr, fx.ps, fx.pz = r.uniform(0, TAU, 84), r.uniform(0.6, 1.0, 84), r.uniform(1.5, 2.8, 84), r.uniform(0.2, 1.0, 84)
    fx.stroke = [(TAU * (k + r.uniform(-0.35, 0.35)) / 22, r.uniform(0.55, 1.0), r.uniform(0.25, 0.7)) for k in range(22)]
    n = 46
    fx.rocks = make_rocks(r, n)
    fx.ra = r.uniform(0, TAU, n)
    fx.rv = r.uniform(1.2, 4.6, n)
    fx.rz = r.uniform(6, 17, n)
    fx.rs = 0.07 + 0.24 * r.uniform(0, 1, n) ** 2.4
    fx.rw = r.uniform(-9, 9, n)
    m = 170
    fx.sa = r.uniform(0, TAU, m)
    fx.sv = r.uniform(1.0, 6.5, m)
    fx.sz = r.uniform(1.5, 13, m)
    fx.sl = 0.10 + 0.5 * r.uniform(0, 1, m) ** 2.5
    fx.sw = 0.012 + 0.024 * r.uniform(0, 1, m) ** 2
    pick = r.integers(0, len(fx.hand["vx"]), 230)
    pick = pick[(fx.hand["vs"][pick] < 0) & (fx.hand["vy"][pick] > -1.9)]
    fx.ex, fx.ey = fx.hand["vx"][pick], fx.hand["vy"][pick]
    fx.eb = r.uniform(0.34, 0.60, len(pick))
    fx.eu = r.uniform(1.5, 5.5, len(pick))
    fx.ed = r.normal(0, 0.8, len(pick))


def frame(fx: Fx, t: float, i: int) -> None:
    hit = t - HIT
    if i / (META["frames"] - 1) <= HIT:
        # Sub-frames would show the hand twice, so it moves once per frame. The streaks carry the speed.
        fall_frame(fx, i / (META["frames"] - 1))
    else:
        hit_frame(fx, t, max(hit, 0.004))


def fall_frame(fx: Fx, t: float) -> None:
    fall = ease_in(remap(t, 0.03, HIT), 2.3)
    size = lerp(0.60, SIZE, fall ** 0.8)
    z = lerp(6.6, 0.05, fall)
    grow = float(ss(-0.02, 0.10, t))
    # Heaven opens: a ring of cloud with light inside it.
    ring = np.linspace(0, TAU, 26, endpoint=False)
    op = 1.0 + 0.9 * grow
    p = np.stack([np.cos(ring) * 1.5 * op, 0.7 * np.sin(ring) * op, 7.4 + 0.25 * np.sin(ring * 3)], 1)
    fx.set("puff", time=2 * t, cover=0.8, lift=0.65, gain=0.5, grain=1.7)
    layer(fx, fx.dots(p, 1.7, "puff", e=0.8 * grow * (1 - ss(0.16, 0.30, t))), -3)
    # Speed lines hang above the hand and stretch while it falls.
    L = 0.6 + 5.0 * fall
    bot = z - 0.3 * size
    top = min(z + size * 2.4 + L, 9.6)
    q = np.linspace([0, 0.1, top], [0, 0.1, bot], 6)
    fx.set("beam", flow=3.0 * t, gain=2.0 * grow, cover=0.9)
    layer(fx, fx.ribbon(q, size * np.linspace(2.6, 4.0, 6), "beam", cols=9), -9)
    fx.set("hand", erode=0.75 * (1 - grow), heat=0.05 + 0.12 * fall, rim=1.0, line=1.2, lit=1.35, fade=grow, halo=0.45)
    draw_hand(fx, "hand", (0, 0, z), size, 1 - fall ** 1.5)
    # The ground darkens under the palm before it lands.
    fx.set("mist", r0=0.0, r1=0.95, gain=0.0, cover=0.7 * fall, lift=0.0, cut=0.36, time=t)
    fx.plane((0, 0, 0.0), 6.0, "mist")


def hit_frame(fx: Fx, t: float, hit: float) -> None:
    f = float(np.exp(-hit * 17)) * (1 - ss(0.15, 0.25, hit))
    if f > 0.01:
        fx.set("orb", gain=1.5 * f, soft=2.0, hot=0.0)
        layer(fx, fx.plane((0, 0.2, 0), 7.2, "orb"), -4)

    f = pulse(hit, -0.03, 0.02, 0.20)
    if f > 0:
        fx.set("burst", radius=lerp(0.75, 1.0, ease_out(hit * 6)), gain=3.2 * f, flow=2 * hit)
        layer(fx, fx.plane((0, 0.45, 0), 7.8, "burst"), -4)

    # The column of the fall stays in the air for a moment.
    g = 1 - ss(0.0, 0.20, hit)
    if g > 0.01:
        fx.set("beam", flow=3.0 * t, gain=1.9 * g, cover=0.8 * g)
        layer(fx, fx.ribbon(np.linspace([0, 0.4, 9.4], [0, 0.4, 0.2], 6), 4.6 * (0.35 + 0.65 * g), "beam", cols=9), -9)

    # Ink flies out from under the palm in dry strokes, with light in the gaps.
    k = ease_out(remap(hit, -0.02, 0.17), 3)
    die = remap(hit, 0.07, 0.42)
    if die < 1:
        fx.set("ink", erode=0.10 + 0.95 * die, flow=0.3 * k)
        fx.set("ray", erode=0.15 + 0.9 * clamp(die * 1.6), flow=1.2 * k, gain=1.5 * (1 - die))
        for q, (a, ln, w) in enumerate(fx.stroke):
            d = np.array([math.cos(a), math.sin(a), 0])
            nrm = np.array([-d[1], d[0], 0])
            s = np.linspace(0, 1, 16)
            r0, r1 = lerp(0.6, 1.5, k), lerp(1.7, 2.2 + 1.5 * ln, k)
            pts = d * lerp(r0, r1, s)[:, None] + nrm * (0.25 * (w - 0.45) * s ** 2)[:, None] + np.array([0, 0.15, -0.1])
            pts[:, 1] = np.where(pts[:, 1] < 0, pts[:, 1] * 0.82, pts[:, 1])
            layer(fx, fx.ribbon(pts, w * 1.1 * np.sin(PI * (0.12 + 0.88 * s ** 0.7)) ** 0.8, "ink" if q % 3 else "ray", normal=(0, 0, 1),
                                u=(q, q + 1), cols=7), -3 if q % 3 else -2.5)

    # The print lies under the hand first and then alone.
    cool = remap(hit, 0.12, 0.66)
    fx.set("print", heat=(1 - cool) ** 1.3, erode=0.8 * remap(hit, 0.40, 0.73), fade=1 - ss(0.55, 0.73, hit), scorch=1 - ss(0.6, 0.73, hit))
    layer(fx, draw_hand(fx, "print", (0, 0, 0.03), SIZE, 0, 0.0), -1)

    front = ease_out(remap(hit, -0.01, 0.12), 2)
    glow = (1 - remap(hit, 0.05, 0.62)) ** 1.5
    fx.set("crack", gain=1.0, cover=0.95 * (1 - ss(0.45, 0.73, hit)))
    layer(fx, draw_cracks(fx, fx.cracks, front * 1.12, 0.26, "crack", 1.3 * glow + 0.02 * (hit < 0.6)), -2)

    # Shock rings run along the ground.
    for key, lag, r1, w, g in (("shock", 0.0, 0.94, 0.22, 1.5), ("shock2", 0.06, 0.80, 0.16, 0.7)):
        k = remap(hit, lag, lag + 0.26)
        if 0 < k < 1:
            fx.set(key, radius=lerp(0.40, r1, ease_out(k, 2.4)), width=w * (1 - 0.4 * k), gain=g * (1 - k) ** 1.4, hot=0.8)
            layer(fx, fx.plane((0, 0.25, 0.04), 6.8, key), -2.2)

    # Dust rolls out behind the ring and climbs.
    k = remap(hit, 0.0, 0.62)
    if k < 1:
        g = ease_out(k * 1.15, 3)
        R = lerp(1.9, 3.3, g) * np.where(np.sin(fx.pa) < -0.2, 0.88 + 0.12 * fx.pr, fx.pr)
        z = 0.15 + fx.pz ** 1.5 * np.where(np.sin(fx.pa) < 0, 0.8, 4.6) * ease_out(k, 1.8)
        p = np.stack([np.cos(fx.pa) * R, np.sin(fx.pa) * R + 0.2, z], 1)
        near = np.sin(fx.pa) < -0.2
        e = clamp(1.05 - 0.85 * k ** 0.9 - 0.25 * fx.pz * k) * np.where(near, 0.86, 1.0) * ss(0, 0.05, k)
        o = np.argsort(-p[:, 1])
        fx.set("puff", time=1.6 * k, cover=0.85 * (1 - ss(0.75, 1, k)), lift=0.62 * (1 - 0.6 * k), gain=1.8 * (1 - k) ** 4, grain=1.05)
        back = p[o][:, 1] > 0.1  # Dust behind the palm draws first, dust in front of it draws last.
        size = (fx.ps * (0.7 + 0.6 * g))[o]
        layer(fx, fx.dots(p[o][back], size[back], "puff", e=e[o][back]), -6)
        layer(fx, fx.dots(p[o][~back], size[~back], "puff", e=e[o][~back]), 4)

    gone = float(ss(0.14, 0.42, hit))
    if gone < 1:
        flash = float(np.exp(-hit * 30))
        fx.set("hand", erode=gone, heat=0.04 + 0.5 * flash, rim=1.2, line=1.3 + 1.0 * flash, lit=1.4, fade=1.0, halo=0.3)
        draw_hand(fx, "hand", (0, 0, 0.06 + 0.5 * gone), SIZE * (1 + 0.05 * flash), 0.0)

    # Rocks follow real arcs, so they carry the weight of the hit.
    T = hit * 1.45
    z = np.maximum(fx.rz * T - 13 * T * T, -0.2)
    rad = 1.9 + fx.rv * T * 0.6
    pos = np.stack([clamp(np.cos(fx.ra) * rad, -3.1, 3.1), np.sin(fx.ra) * rad, z], 1)
    on = (z > -0.05) * (1 - ss(0.40, 0.62, hit))
    draw_rocks(fx, fx.rocks, pos, fx.rs * on, fx.rw * T, "rock")

    life = clamp(1 - hit / (0.22 + 0.028 * fx.sz))
    live = life > 0
    if live.any():
        a, lf = fx.sa[live], life[live]
        T2 = hit * 1.3
        rr = 1.9 + fx.sv[live] * ease_out(hit * 2.2, 2) * 0.30
        p = np.stack([np.cos(a) * rr, np.sin(a) * rr, np.maximum(fx.sz[live] * T2 - 8 * T2 * T2, 0.02)], 1)
        d = np.stack([np.cos(a) * fx.sv[live], np.sin(a) * fx.sv[live], fx.sz[live] - 16 * T2], 1)
        fx.sparks(p, d, "spark", fx.sl[live] * (0.3 + lf), fx.sw[live] * (0.3 + lf), 3.2 * lf)

    # The hand leaves as embers that rise back to heaven.
    ag = t - fx.eb
    lf = clamp(1 - ag / 0.34) * (ag > 0)
    live = lf > 0
    if live.any():
        up = fx.eu[live] * ag[live] * 3.2
        p = np.stack([fx.ex[live] * SIZE + fx.ed[live] * ag[live] * 2, (fx.ey[live] + Y_SHIFT) * SIZE, 0.3 + up], 1)
        d = np.stack([fx.ed[live] * 0.5, 0 * up, fx.eu[live]], 1)
        fx.sparks(p, d, "spark", 0.16 * (0.4 + lf[live]), 0.028 * lf[live], 2.4 * lf[live])
