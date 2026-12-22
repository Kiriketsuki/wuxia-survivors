"""Rising Dragon. A Chinese dragon of golden fire flies out of the hand in a corkscrew.

leopard.py also imports the geometry helpers of this file.
"""
from typing import Any, Callable, Sequence

import numpy as np
from wx import *

META = dict(id="dragon", size=(640, 320), frames=30, fps=30, view="top", span=14, palette="gold",
            anchor=(0.06, 0.5), blur=2, bloom=0.42)

Arr = np.ndarray
LEN = 14.6     # Arc length of the whole body.
HEAD = 1.22    # Half length of the head in world units.
RMAX = 0.46


# ---------------------------------------------------------------- shaders

def cutout(n: Any, light: Any, keep: Any) -> None:
    """Solid surface that writes depth and still has holes. The kit has no such mode."""
    nt = n.nt
    n.mat.surface_render_method = "DITHERED"
    n.mat.use_backface_culling = False
    out = n._new("ShaderNodeOutputMaterial")
    mx = n._new("ShaderNodeMixShader")
    n._in(mx.inputs[0], keep)
    nt.links.new(n._new("ShaderNodeBsdfTransparent").outputs[0], mx.inputs[1])
    nt.links.new(n._emit(light), mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs[0])
    n.done = True


def lamp(n: Any) -> tuple[Any, Any]:
    """Key light from the upper left of the screen, and a rim that follows the outline."""
    nx, ny, nz = n.nrm()
    d = n.clamp(nx * 0.20 + ny * 0.80 + nz * 0.50 - 0.06)
    return d, n.rim(0.35)


def burn(n: Any, life: Any) -> tuple[Any, Any]:
    """Holes that grow as life falls from 1 to 0, with a hot line round each hole."""
    x, y, z = n.pos()
    s = n.smooth(0.28, 0.72, n.noise(x * 0.7 + y * 0.35, y, z, scale=5.0, detail=4, rough=0.65))
    th = life * 1.3 - 0.12
    keep = n.gt(th, s)
    hot = n.smooth(th - 0.16, th - 0.02, s) * n.smooth(1.0, 0.86, life)
    return keep, hot


def m_scale(n: Any) -> None:
    """Overlapping scales on the back, broad plates on the belly. uv is (length / radius, angle)."""
    u, v = n.uv()
    a, b = u * 2.7, v * 15.0
    R, ky = 1.34, 1.45
    f, row = n.fract(a), n.floor(a)
    odd = n.fract(row * 0.5) * 2.0
    y0 = (n.fract(b + odd * 0.5) - 0.5) * ky
    y1 = (n.fract(b + (1 - odd) * 0.5) - 0.5) * ky
    d1 = n.length(f + 1.0, y1) / R      # The scale one row nearer the head lies on top.
    d0 = n.length(f, y0) / R
    top = n.gt(1.0, d1)
    k = top * d1 + (1 - top) * d0
    shade = (1 - top) * n.smooth(1.22, 1.0, d1)
    scale = 0.22 + 1.15 * n.smooth(0.66, 0.98, k) - 0.22 * shade
    back = n.abs(v)                     # 0 on the spine, 0.5 on the belly.
    belly = n.smooth(0.33, 0.36, back)
    pl = n.fract(u * 1.15)
    plate = 0.45 + 0.75 * n.smooth(0.55, 0.95, pl) * n.smooth(1.0, 0.95, pl)
    tex = scale * (1 - belly) + plate * belly
    d, r = lamp(n)
    keep, hot = burn(n, n.attr())
    # Waves of heat run from the head to the tail and light the scales from below.
    wave = n.smooth(0.62, 1.0, n.fract(u * 0.085 - n.param("wave", 0.0))) * n.smooth(1.0, 0.93, n.fract(u * 0.085 - n.param("wave", 0.0)))
    hot = hot + wave * (0.10 + 1.0 * n.smooth(0.72, 1.0, k)) * (1 - belly)
    light = tex * (0.05 + 1.05 * d ** 2.4) * 1.25 + (r ** 4.0) * 2.6 * (0.25 + 0.75 * tex) + hot * 2.6
    cutout(n, light * n.param("gain", 1.0), keep)


def m_skin(n: Any) -> None:
    """Head and limb skin. Noise breaks the light like dry ink."""
    x, y, z = n.pos()
    d, r = lamp(n)
    g = n.noise(x, y, z, scale=5.0, detail=4, rough=0.7)
    g = g * (0.45 + 0.9 * n.smooth(0.02, 0.16, n.voronoi(x, y, z, scale=6.5, feature="DISTANCE_TO_EDGE")))
    keep, hot = burn(n, n.param("life", 1.0))
    light = (0.03 + 1.5 * n.smooth(0.18, 1.0, d) ** 2.0 * (0.30 + 1.3 * g)) * n.attr() + (r ** 3.4) * 2.2 + hot * 1.7
    cutout(n, light * n.param("gain", 1.0), keep)


def m_lock(n: Any) -> None:
    """Hair, fins and flame tufts. Dark at the root and bright at the tip and edges."""
    u, v = n.uv()
    x, y, z = n.pos()
    c = n.abs(v * 2 - 1)
    fib = n.noise(u * 1.2, v * 5.0, x * 0.4 + y * 0.4, detail=3)
    keep, hot = burn(n, n.param("life", 1.0) * n.attr())
    light = 0.03 + 0.55 * (u ** 1.6) * n.smooth(0.38, 0.62, fib) + (c ** 6.0) * (0.10 + 1.5 * u ** 1.5) + hot * 1.4
    cutout(n, light * n.param("gain", 1.0), keep)


def m_tongue(n: Any) -> None:
    """Loose fire on a leaf strip. It adds light only. Hot along the middle, torn at the point."""
    u, v = n.uv()
    x, y, z = n.pos()
    c = n.clamp(1 - n.abs(v * 2 - 1))
    s = n.smooth(0.3, 0.7, n.noise(x * 2.2, y * 2.2, n.param("time", 0.0), detail=4, distort=0.4))
    k = n.smooth(0.0, 0.5, c + (s - 0.5) * 1.1 - u * 0.35)
    n.out(glow=k * (0.45 + 0.8 * c ** 3.0) * (1 - u) ** 0.7 * n.attr() * n.param("gain", 1.0))


# ---------------------------------------------------------------- geometry

class Geo:
    """Collects many parts into one mesh, so a creature needs only a few objects."""

    def __init__(self) -> None:
        self.v: list[Arr] = []
        self.f: list[tuple[int, ...]] = []
        self.uv: list[Arr] = []
        self.e: list[Arr] = []
        self.n = 0

    def add(self, v: Arr, f: Sequence[tuple[int, ...]], uv: Arr | None = None, e: Any = 1.0) -> None:
        self.f += [tuple(int(i) + self.n for i in q) for q in f]
        self.v.append(v)
        self.uv.append(np.zeros((len(v), 2)) if uv is None else uv)
        self.e.append(np.broadcast_to(np.asarray(e, float), (len(v),)))
        self.n += len(v)

    def emit(self, fx: Fx, mat: str, xf: Callable[[Arr], Arr] | None = None) -> None:
        if self.n:
            v = np.concatenate(self.v)
            fx.mesh(v if xf is None else xf(v), self.f, mat, np.concatenate(self.uv), np.concatenate(self.e), smooth=True)


def crom(pts: Any, n: int) -> Arr:
    """Smooth curve through control points (Catmull-Rom). Works for any number of columns."""
    p = np.asarray(pts, float)
    p = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    x = np.linspace(0, len(p) - 3 - 1e-6, n)
    i = np.floor(x).astype(int)
    f = (x - i)[:, None]
    a, b, c, d = p[i], p[i + 1], p[i + 2], p[i + 3]
    return 0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)


def grid(nu: int, nv: int) -> list[tuple[int, ...]]:
    return [(i * nv + k, (i + 1) * nv + k, (i + 1) * nv + k + 1, i * nv + k + 1) for i in range(nu - 1) for k in range(nv - 1)]


def loft(geo: Geo, st: Any, n: int = 40, seg: int = 28, e: Any = 1.0, power: float = 0.9) -> None:
    """Skin over stations (x, y, height above, height below, half width) along x."""
    s = crom(st, n)
    a = np.linspace(-PI, PI, seg)
    sn, cs = np.sin(a), np.cos(a)
    sn, cs = np.sign(sn) * np.abs(sn) ** power, np.sign(cs) * np.abs(cs) ** power
    h = np.where(sn > 0, s[:, 2:3], s[:, 3:4])
    v = np.stack([np.repeat(s[:, :1], seg, 1), s[:, 1:2] + h * sn, np.abs(s[:, 4:5]) * cs], -1).reshape(-1, 3)
    uv = np.stack([np.repeat(np.linspace(0, 1, n), seg), np.tile(a / TAU, n)], 1)
    geo.add(v, grid(n, seg), uv, e)


def rod(geo: Geo, pts: Any, rad: Any, n: int = 16, seg: int = 9, e: Any = 1.0) -> None:
    """Round tapered limb, horn or tooth through control points."""
    p = crom(pts, n)
    r = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(np.atleast_1d(rad))), np.atleast_1d(rad))
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
    ref = np.array([0.13, 0.21, 0.97])
    s = np.cross(ref, t)
    s /= np.linalg.norm(s, axis=1, keepdims=True) + 1e-9
    b = np.cross(t, s)
    a = np.linspace(0, TAU, seg)
    v = (p[:, None] + (s[:, None] * np.cos(a)[None, :, None] + b[:, None] * np.sin(a)[None, :, None]) * r[:, None, None])
    uv = np.stack([np.repeat(np.linspace(0, 1, n), seg), np.tile(a / TAU, n)], 1)
    geo.add(v.reshape(-1, 3), grid(n, seg), uv, e)


def leaf(geo: Geo, p: Arr, width: Any, e: Any = 1.0, normal: Any = (0, 0, 1), bias: float = 0.5) -> None:
    """Flat tapered strip along p with a raised middle. Used for hair, fins and tufts."""
    n = len(p)
    t = np.gradient(p, axis=0)
    nor = np.broadcast_to(np.asarray(normal, float), p.shape)
    s = np.cross(nor, t)
    s /= np.linalg.norm(s, axis=1, keepdims=True) + 1e-9
    w = np.broadcast_to(np.asarray(width, float), (n,))
    c = np.array([0.0, 0.5, 1.0])
    lift = np.array([0.0, 0.22, 0.0])
    v = p[:, None] + s[:, None] * ((c[None] - bias) * w[:, None])[..., None] + nor[:, None] * (lift[None] * w[:, None])[..., None]
    uv = np.stack([np.repeat(np.linspace(0, 1, n), 3), np.tile(c, n)], 1)
    geo.add(v.reshape(-1, 3), grid(n, 3), uv, np.repeat(np.broadcast_to(np.asarray(e, float), (n,)), 3))


def taper(n: int, full: float = 0.3, p: float = 0.8) -> Arr:
    """Width profile of a flame lock: quick swell, long point."""
    s = np.linspace(0, 1, n)
    return np.minimum(0.45 + 0.55 * s / full, 1) * (1 - s) ** p


# ---------------------------------------------------------------- the dragon

def flight() -> tuple[Arr, Arr]:
    """The path in space and its arc length. The body follows the head along it."""
    q = np.linspace(0, 1, 3000)
    ph = q * TAU * 2.21
    grow = ss(0, 0.16, q)
    fold = 0.85 * grow
    x = 10.1 * q - 0.62 * fold * np.sin(2 * ph)
    y = grow * (1.42 - 0.12 * ss(0.7, 1.0, q)) * np.sin(ph) - 0.32 * grow
    z = grow * 1.5 * np.cos(ph)
    p = np.stack([x, y, z], 1)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    return p, s


def head_static() -> dict[str, Geo]:
    """Head parts that do not move. x is forward, y is up, z is towards the viewer."""
    skin, bone, dark = Geo(), Geo(), Geo()
    loft(skin, [(-1.15, -0.04, .36, .40, .34), (-.85, 0.02, .42, .40, .42), (-.5, .08, .44, .34, .47), (-.22, .13, .40, .27, .45),
                (.02, .09, .27, .21, .36), (.35, .05, .20, .17, .29), (.66, .06, .22, .17, .31), (.88, .07, .25, .18, .32),
                (1.04, .04, .18, .15, .25), (1.10, .0, .03, .03, .06)], 46, 30)
    for q in (-1, 1):
        # Brow flames, cheek bone, lip line and nostril give the face its planes.
        rod(skin, [(.12, .30, .24 * q), (-.12, .47, .36 * q), (-.42, .56, .42 * q), (-.80, .78, .50 * q)], [.05, .125, .12, .01], e=1.25)
        rod(skin, [(.05, .14, .36 * q), (-.2, .02, .47 * q), (-.55, -.02, .50 * q), (-.95, .12, .56 * q)], [.03, .10, .11, .02], e=1.1)
        rod(skin, [(1.06, -.05, .16 * q), (.85, -.10, .31 * q), (.45, -.09, .30 * q), (.0, -.14, .38 * q), (-.42, -.30, .42 * q)],
            [.06, .075, .055, .06, .03], n=22, e=1.3)
        rod(skin, [(1.02, .16, .14 * q), (.92, .33, .22 * q), (.76, .31, .26 * q), (.66, .18, .26 * q)], [.05, .10, .09, .02], e=1.25)
        rod(dark, [(1.03, .22, .20 * q), (.99, .24, .25 * q)], [.045, .035], n=4)
        rod(dark, [(.06, .24, .37 * q), (-.12, .25, .455 * q), (-.32, .22, .46 * q)], [.02, .115, .02], n=10)
        # Antlers with two tines, swept back.
        rod(bone, [(-.42, .48, .20 * q), (-.70, .98, .30 * q), (-1.20, 1.28, .44 * q), (-1.72, 1.34, .50 * q), (-2.20, 1.72, .52 * q)],
            [.13, .115, .095, .07, .008], n=26, e=1.6)
        rod(bone, [(-.92, 1.14, .37 * q), (-1.02, 1.54, .42 * q), (-1.32, 1.90, .46 * q)], [.085, .06, .006], n=12, e=1.6)
        rod(bone, [(-1.50, 1.32, .48 * q), (-1.86, 1.12, .56 * q), (-2.22, 1.12, .62 * q)], [.07, .05, .006], n=10, e=1.6)
        # Fangs and small upper teeth.
        rod(bone, [(.88, -.10, .25 * q), (.90, -.28, .27 * q), (.84, -.46, .26 * q)], [.065, .045, .004], n=8, e=1.7)
        for k, x in enumerate((.66, .48, .30, .12)):
            rod(bone, [(x, -.12, .29 * q), (x - .02, -.28 + .015 * k, .29 * q)], [.045, .004], n=4, e=1.6)
    return dict(skin=skin, bone=bone, dark=dark)


def jaw_static() -> dict[str, Geo]:
    """Lower jaw in its own space. The hinge is at the origin."""
    skin, bone, dark = Geo(), Geo(), Geo()
    loft(skin, [(-.10, -.02, .10, .20, .36), (.25, -.05, .07, .17, .33), (.65, -.05, .06, .14, .27), (1.0, -.02, .08, .14, .25),
                (1.22, .04, .08, .12, .18), (1.32, .10, .02, .02, .04)], 28, 24)
    for q in (-1, 1):
        rod(skin, [(1.28, .10, .10 * q), (1.05, .06, .24 * q), (.6, .02, .28 * q), (.1, .04, .36 * q)], [.045, .06, .05, .03], n=16, e=1.25)
        rod(bone, [(1.10, .06, .20 * q), (1.13, .24, .21 * q), (1.07, .38, .20 * q)], [.055, .04, .004], n=8, e=1.7)
        for x in (.88, .70, .52, .34):
            rod(bone, [(x, .03, .25 * q), (x, .17, .25 * q)], [.04, .004], n=4, e=1.5)
    rod(skin, [(.1, .05, 0), (.55, .12, 0), (.95, .16, 0), (1.25, .36, 0), (1.5, .33, 0)], [.12, .12, .10, .06, .006], n=20, e=1.7)
    return dict(skin=skin, bone=bone, dark=dark)


def build(fx: Fx) -> None:
    fx.mat("scale", m_scale)
    fx.mat("skin", m_skin)
    fx.mat("bone", m_skin, gain=1.25)
    fx.mat("lock", m_lock)
    fx.mat("dark", "solid", lit=0.02, dark=0.0, rim=0.05)
    fx.mat("ink", "ink", su=3.2, sv=6, cover=0.85)
    fx.mat("tongue", m_tongue)
    fx.mat("wrap", "streak", su=7, sv=5, hot=0.0, soft=1.2)
    fx.mat("thin", "glow", soft=1.6)
    fx.mat("spark", "glow", soft=1.2)
    fx.mat("orb", "orb", soft=3.5, hot=1.2)
    fx.mat("ring", "shock", width=0.3, hot=0.25, rough=0.22)
    fx.path, fx.arcs = flight()
    fx.head, fx.jaw = head_static(), jaw_static()
    r = np.random.default_rng(8)
    fx.locks = []
    for k in range(58):
        q = 1 if k % 2 else -1
        th = r.uniform(-1.35, 0.85)            # Angle round the back of the skull, 1.57 is the top.
        fx.locks.append((q, th, r.uniform(-1.05, -.62), r.uniform(.8, 1.55), r.uniform(0, TAU), r.uniform(.16, .30), r.uniform(-.25, .35)))
    n = 560
    fx.eb = dict(s=np.where(r.uniform(0, 1, n) < .28, r.uniform(0, .1, n), r.uniform(0, 1, n)), born=r.uniform(-.10, .16, n), v=r.normal(0, 1, (n, 3)), l=r.uniform(.25, .6, n),
                 w=.012 + .035 * r.uniform(0, 1, n) ** 3, k=r.uniform(.4, 1.6, n), off=r.normal(0, 1, (n, 2)))


def along(fx: Fx, s: Any) -> Arr:
    s = np.atleast_1d(s)
    return np.stack([np.interp(s, fx.arcs, fx.path[:, c]) for c in range(3)], 1)


def girth(b: Arr) -> Arr:
    """Radius at the distance b behind the head."""
    k = np.clip(b / LEN, 0, 1)
    return RMAX * (0.80 + 0.20 * ss(0, 0.22, k)) * (1 - ss(0.38, 1.0, k) ** 1.15 * 0.93)


def frames_of(p: Arr, b: Arr) -> tuple[Arr, Arr, Arr]:
    """Tangent, spine direction and side. The spine leans to the viewer, so back and belly both show."""
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
    d = np.stack([-t[:, 1], t[:, 0], 0 * t[:, 0]], 1)
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    al = 0.55 + 0.30 * np.sin(b * 0.9)
    d = d * np.cos(al)[:, None] + np.array([0, 0, 1.0])[None] * np.sin(al)[:, None]
    d -= t * (d * t).sum(1, keepdims=True)
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    return t, d, np.cross(t, d)


def draw_body(fx: Fx, sh: float, front: float, t: float) -> None:
    """Scaled tube, back fin, legs and tail. front is the distance from the head where the fire eats the body."""
    n = 230
    b = np.linspace(0, LEN, n)
    b = b[sh - b > 0.02]
    if len(b) < 6:
        return
    p = along(fx, sh - b)
    T, D, B = frames_of(p, b)
    T = -T                                      # b runs to the tail, so turn the tangent to the head.
    B = -B
    rad = girth(b) * (0.35 + 0.65 * ss(0.0, 1.2, sh - b))
    life = np.clip((front - b) / 3.2, 0, 1) if front < LEN + 3.2 else np.ones(len(b))
    seg = 34
    a = np.linspace(-PI, PI, seg)
    v = p[:, None] + (D[:, None] * np.cos(a)[None, :, None] + B[:, None] * np.sin(a)[None, :, None]) * rad[:, None, None]
    U = np.concatenate([[0], np.cumsum(np.diff(b) / np.maximum(girth(b)[1:], .12))])
    geo = Geo()
    geo.add(v.reshape(-1, 3), grid(len(b), seg), np.stack([np.repeat(U, seg), np.tile(a / TAU, len(b))], 1), np.repeat(life, seg))
    geo.emit(fx, "scale")

    # Flame fins stand on the spine and lean to the tail.
    fin = Geo()
    step = 0.30
    for k in range(int(LEN / step)):
        q = 0.75 + k * step
        if q > b[-1] - 0.1:
            break
        i = int(np.searchsorted(b, q))
        h = (0.62 + 0.16 * math.sin(k * 2.4)) * (0.35 + rad[i] / RMAX) * 0.95
        m = np.linspace(0, 1, 7)[:, None]
        w = 0.10 * math.sin(k * 0.8 + t * 26)
        c = p[i] + D[i] * rad[i] * 0.86 + D[i] * h * m - T[i] * (h * 0.95 * m ** 1.6) + B[i] * w * m ** 2
        leaf(fin, c, 0.42 * (0.4 + rad[i] / RMAX) * taper(7, .25, .8), e=life[i], normal=B[i])
    # The tail ends in a brush of flame.
    if len(b) == n:
        for k in range(11):
            m = np.linspace(0, 1, 12)[:, None]
            an = (k - 5) * 0.16
            dr = -T[-1] * math.cos(an) + D[-1] * math.sin(an)
            sd = np.cross([0, 0, 1.0], dr)
            ln = 1.7 - 0.13 * abs(k - 5)
            c = p[-1] + dr * ln * m + sd * (np.sin(m * 5 - t * 22 + k) * 0.13 * m)
            leaf(fin, c, 0.20 * taper(12), e=life[-1], normal=(0, 0, 1))
    fx.set("lock", life=1.0)
    fx.set("scale", wave=t * 2.6)
    fin.emit(fx, "lock")

    # Two pairs of legs with spread claws. Without them the shape reads as a snake.
    for at, sc, ph in ((3.5, 1.2, 0.0), (8.2, 1.0, 2.2)):
        if at > b[-1] - 0.3:
            continue
        i = int(np.searchsorted(b, at))
        if life[i] < 0.06:
            continue
        for q in (-1, 1):
            sw = 0.30 * math.sin(t * 15 + ph + q * 1.1)
            R = rad[i]
            loc = [(0, -.35 * R, .62 * R * q), (-.42 + sw, -.95, .80 * R * q), (.10 + sw * .6, -1.36, .95 * R * q), (.38 + sw * .5, -1.42, R * q)]
            w = [p[i] + (T[i] * x + D[i] * y + B[i] * z) * (sc if j else 1) for j, (x, y, z) in enumerate(loc)]
            limb, claw, tuft = Geo(), Geo(), Geo()
            rod(limb, w, [.30 * sc, .20 * sc, .12 * sc, .13 * sc], n=20, seg=12, e=1.0)
            for j, an in enumerate((-.85, -.3, .25, .8, 2.7)):
                dr = T[i] * math.cos(an) + D[i] * math.sin(an)
                ln = (0.40 if j < 4 else 0.26) * sc
                k0, k1, k2 = w[-1], w[-1] + dr * ln * .7 + D[i] * .07, w[-1] + dr * ln * 1.25 - D[i] * .05
                rod(limb, [k0, k1, k2], [.085 * sc, .07 * sc, .05 * sc], n=8, e=1.1)
                rod(claw, [k2, k2 + dr * .16 * sc - D[i] * .03, k2 + dr * .30 * sc - D[i] * .14], [.055 * sc, .035 * sc, .003], n=7, e=1.9)
            for j in range(4):
                m = np.linspace(0, 1, 9)[:, None]
                c = w[1] + (-T[i] * (.75 - .1 * j) + D[i] * (.05 + .16 * j)) * m * sc + D[i] * np.sin(m * 4 - t * 20 + j) * .08 * m
                leaf(tuft, c, .17 * taper(9), e=min(1.0, life[i]), normal=(0, 0, 1))
            fx.set("skin", life=min(1.0, life[i]))
            limb.emit(fx, "limb%d" % (at > 5))
            claw.emit(fx, "claw%d" % (at > 5))
            tuft.emit(fx, "lock")
        fx.set("limb%d" % (at > 5), life=min(1.0, life[i]))
        fx.set("claw%d" % (at > 5), life=min(1.0, life[i]))


def draw_head(fx: Fx, sh: float, t: float, gape: float, life: float, grow: float) -> Arr:
    """Head with mane, whiskers and beard. Returns the point inside the jaws."""
    p = along(fx, [sh - 0.5, sh])
    d = p[1] - p[0]
    pitch = math.atan2(d[1], d[0]) * 0.42 + 0.10 * gape
    S = HEAD * grow

    def xf(v: Arr) -> Arr:
        v = rot_axis(v, (0, 1, 0), -0.30)       # Turn the face a little to the viewer.
        v = rot_axis(v, (1, 0, 0), 0.34)        # Lean the crown to the viewer, so both horns show.
        return rot2(v, pitch) * S + p[1] + np.array([0.55 * S * math.cos(pitch), 0.55 * S * math.sin(pitch), 0.9])

    ja = -(0.16 + 0.62 * gape)
    hinge = np.array([-.40, -.24, 0])

    def jxf(v: Arr) -> Arr:
        return xf(rot2(v, ja) + hinge)

    for m in ("skin", "bone", "lock"):
        fx.set(m, life=life)
    for part, f in ((fx.head, xf), (fx.jaw, jxf)):
        for k, g in part.items():
            if life > 0.35 or k != "dark":
                g.emit(fx, k, f)

    hair = Geo()
    m = np.linspace(0, 1, 13)
    for q, th, x0, ln, ph, wd, lift in fx.locks:
        out = np.array([0, math.sin(th), math.cos(th) * q])
        base = np.array([x0, 0.02, 0]) + out * np.array([1, .40, .42])
        sway = np.sin(m * 4.2 - t * 24 + ph) * 0.15 * m
        c = base + np.outer(m, np.array([-1.0, 0, 0])) * ln + np.outer(np.sin(m * 1.9) * 0.62 * ln, out * np.array([1, 1.0, .6]))
        c[:, 1] += sway + lift * m ** 2
        leaf(hair, c, wd * taper(13, .28, .75), normal=(0.0, 0.25 * math.sin(th), 1))
    for q in (-1, 1):
        # Ears are short broad leaves below the horns.
        e = np.outer(m, (-.62, .26, .34 * q)) + np.array([-.72, .26, .42 * q]) + np.outer(m * m, (0, -.14, 0))
        leaf(hair, e, .30 * np.sin(m * PI * .92 + .22) ** .8, normal=(.1, .2, 1))
    hair.emit(fx, "lock", xf)

    beard = Geo()
    for k in range(9):
        q = (k - 4) / 4
        c = np.outer(m, (-.62 + .18 * abs(q), -.62 + .30 * abs(q), .1 * q)) + np.array([1.12 - .13 * k * .9, -.12, .10 * q])
        c[:, 0] += np.sin(m * 4 - t * 22 + k) * .10 * m
        leaf(beard, c * np.array([1, 1, 1]), .15 * taper(13, .3, .8), normal=(0, 0, 1))
    beard.emit(fx, "lock", jxf)

    # Whiskers stream back from the lip in long waves.
    w = Geo()
    for q in (-1, 1):
        s = np.linspace(0, 1, 30)
        x = .92 + .55 * np.sin(s * 2.4) - 3.1 * s ** 1.6
        y = -.02 + (1.25 if q > 0 else -1.35) * np.sin(s * 2.0) ** 1.0 + .20 * np.sin(s * 9 - t * 24 + q) * s
        rod(w, np.stack([x, y, (.30 + .5 * s) * q], 1)[::3], [.055, .045, .035, .02, .006], n=44, seg=6, e=1.6)
    w.emit(fx, "bone", xf)

    eye = xf(np.array([[-.10, .25, .50], [-.10, .25, -.50], [.55, -.42, 0]]))
    if life > 0.3:
        fx.set("orb", gain=1.0)
        fx.dots(eye[:1] + np.array([0, 0, .5]), .55 * S, "orb", e=6.0 * life)
        rod(g2 := Geo(), xf(np.array([[.0, .235, .47], [-.10, .26, .50], [-.22, .235, .49]])), [.01, .055 * S, .01], n=8, e=1)
        g2.emit(fx, "eye")
    return eye[2]


def frame(fx: Fx, t: float, i: int) -> None:
    live, t = t, i / (META["frames"] - 1)       # The creature stays sharp. Only loose fire gets motion blur.
    for k in ("limb0", "limb1", "claw0", "claw1"):
        fx.mat(k, m_skin)
        fx.set(k, gain=1.5 if k[0] == "c" else 1.0)
    fx.mat("eye", "solid", dark=5.0)
    total = fx.arcs[-1]
    fly = remap(t, 0.0, 0.42)
    sh = total * (0.045 + 0.905 * ease_out(fly, 1.75) + 0.05 * remap(t, 0.42, 1.0))
    eat = ease_io(remap(t, 0.44, 0.92)) ** 0.9
    front = lerp(LEN + 3.3, 0.0, eat)           # Distance behind the head where the body starts to burn away.
    hlife = float(1 - ss(0.76, 0.97, t))
    gape = float(0.25 + 0.75 * ss(0.16, 0.36, t))

    # Ink brush stroke below the whole flight.
    s = np.linspace(max(0.0, sh - LEN - 1.5), sh + 0.4, 130)
    p = along(fx, np.minimum(s, total)) * np.array([1, 1, 0]) + np.array([0, -0.12, -4.0])
    k = np.linspace(0, 1, 130)
    old = np.clip((sh - s - front + 2.5) / 3.0, 0, 1)
    fx.set("ink", erode=0.16 + 0.9 * float(ss(0.55, 1.0, t)), flow=0.5 * t)
    fx.ribbon(p, 2.5 * np.sin(np.clip(k, 0, 1) ** 0.7 * PI) ** 0.5, "ink", e=1 - 0.75 * old, u=(0, 2.2))

    draw_body(fx, sh, front, t)
    if hlife > 0.01:
        mouth = draw_head(fx, sh, t, gape, hlife, float(0.45 + 0.55 * ss(0, 0.14, t)))
        fx.set("orb", gain=1.0)
        fx.dots(mouth[None] - np.array([[0, 0, .6]]), 1.5, "orb", e=0.55 * gape * hlife)

    # Fire tears off the back and the belly.
    vis = s[s < sh - 0.3]
    if len(vis) > 8:
        c = along(fx, vis)
        b = sh - vis
        T, D, _ = frames_of(c, b)
        rr = girth(b)
        lv = np.clip((front + 1.0 - b) / 3.0, 0, 1) * ss(0, 1.0, vis) * ss(0.3, 1.5, b)
        fire = Geo()
        for j in range(4, len(vis)):
            for sg in (1, -1):
                if sg < 0 and j % 5:
                    continue
                h = math.sin(j * 12.9 + sg) * 0.5 + 0.5
                m = np.linspace(0, 1, 10)[:, None]
                ln = (0.5 + 1.2 * h * h) * (0.35 + rr[j] / RMAX)
                w = c[j] + D[j] * sg * rr[j] * 0.7 - np.array([0, 0, 0.5]) + T[j] * ln * m + D[j] * sg * ln * 0.50 * np.sin(m * 1.9)
                w = w + D[j] * np.sin(m * 5 - t * 30 + j) * 0.13 * m
                leaf(fire, w, (0.16 + 0.20 * h) * taper(10, .3, .7), e=(0.30 + 0.5 * h) * lv[j])
        fx.set("tongue", time=t * 3)
        fire.emit(fx, "tongue")
        # A wide bed of red fire sits behind the body, so the gold burns instead of looking like brass.
        fx.set("wrap", flow=5.0 * t, erode=0.26, gain=0.46)
        fx.ribbon(c + D * 0.25 + T * 0.2 - np.array([0, 0, 3.0]), 2.9 * (0.3 + rr / RMAX) * 0.8, "wrap", e=lv, u=(0, 1.6))
        # Thin qi threads wind round the body and pass in front of it and behind it.
        B = np.cross(T, D)
        for q in range(3):
            an = vis * 1.9 + q * TAU / 3 - t * 9
            c2 = c + (D * np.cos(an)[:, None] + B * np.sin(an)[:, None]) * (rr * 1.55 + 0.08)[:, None]
            fx.ribbon(c2, 0.055, "thin", e=1.5 * lv * (0.4 + 0.6 * np.sin(vis * 1.3 + q * 2) ** 2))

    # Embers leave the burning end of the body.
    t = live
    E = fx.eb
    bb = E["s"] * LEN
    hit = 0.44 + 0.48 * (1 - np.clip(bb / LEN, 0, 1)) ** 1.0 + E["born"] * 0.6
    early = (np.arange(len(bb)) % 4 == 0) & (E["s"] > .12)
    hit = np.where(early, 0.10 + 0.5 * np.abs(E["born"]) * 5, hit)
    age = t - hit
    ok = (age > 0) & (age < E["l"] * 0.75)
    if ok.any():
        at = np.clip(total * (0.045 + 0.905 * ease_out(remap(hit, 0, .42), 1.75) + 0.05 * remap(hit, .42, 1)) - bb, 0, total)
        good = ok & (at > 0.1)
        a = age[good]
        c = along(fx, at[good])
        rr = girth(bb[good])[:, None]
        v = E["v"][good] * np.array([1.0, 1.0, .5]) + np.array([2.2, 0.5, 0])
        c = c + np.stack([E["off"][good, 0], E["off"][good, 1], np.full(len(a), 1.0)], 1) * rr * .6 + v * ((1 - np.exp(-3.2 * a)) / 3.2 * 2.1)[:, None]
        c[:, 1] += 0.18 * np.sin(a * 16 + E["k"][good] * 9)
        f = (1 - a / (E["l"][good] * 0.75)) * float(1 - ss(0.86, 1.0, t))
        nose = bb[good] < 1.6                   # The head itself also has to turn into embers.
        c[nose] += np.stack([E["off"][good, 0][nose] * .9 + .8, E["off"][good, 1][nose] * .7, 0 * a[nose]], 1)
        fx.sparks(c, v + np.array([0, 1, 0]) * np.cos(a * 16)[:, None], "spark", length=.10 + .22 * f * E["k"][good], width=E["w"][good] * (.4 + .6 * f), e=4.0 * f ** .8)

    # Launch flash at the hand, then a roar ring at the jaws.
    f = pulse(t, -0.05, 0.05, 0.26)
    if f > 0:
        fx.set("orb", gain=1.6 * f)
        fx.plane((0.45, 0, 1), 1.9, "orb")
        fx.set("ring", radius=0.25 + 0.65 * ease_out(t / 0.26, 2), gain=0.6 * f, width=0.7)
        fx.plane((0.45, 0, -0.5), (1.4, 4.0), "ring")
    f = pulse(t, 0.30, 0.38, 0.62)
    if f > 0 and hlife > 0:
        g = remap(t, 0.30, 0.62)
        fx.set("ring", radius=0.2 + 0.72 * ease_out(g, 2.2), gain=0.9 * f, width=0.7)
        fx.plane((mouth[0] + 0.2, mouth[1], -1.0), (3.2, 5.0), "ring")
