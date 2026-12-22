"""Golden Bell. A temple bell of light turns round the hero. bellbreak uses the same surface."""
import numpy as np
from wx import *
from effects.mountain import layer

META = dict(id="bell", size=(320, 384), frames=24, fps=18, view="tilt", span=5.5, palette="gold", loop=True,
            anchor=(0.5, 0.2), bloom=0.45)

FOLD = 8  # The bell repeats eight times round, so an eighth of a turn closes the loop.
FLOAT = 0.42
# Height and radius from the lip to the crown. The flare and the round shoulder make it a bell.
PROF = np.array([(0.00, 1.60), (0.10, 1.605), (0.28, 1.54), (0.55, 1.43), (1.00, 1.33), (1.60, 1.27), (2.40, 1.225),
                 (3.20, 1.185), (3.70, 1.15), (4.00, 1.09), (4.22, 0.97), (4.36, 0.78), (4.44, 0.48), (4.47, 0.0)])
TOP = float(PROF[-1, 0])
BANDS = (0.34, 0.62, 2.06, 2.36, 3.62)  # Heights of the raised bands.


def radius(z: np.ndarray) -> np.ndarray:
    """Bell radius at a height. A dense smooth copy of PROF removes the corners."""
    zz = np.linspace(0, TOP, 400)
    r = np.interp(zz, PROF[:, 0], PROF[:, 1])
    k = np.ones(9) / 9
    r = np.concatenate([r[:4], np.convolve(r, k, "valid"), r[-4:]])
    out = np.interp(z, zz, r)
    for b in BANDS:
        out = out + 0.040 * np.exp(-((z - b) / 0.045) ** 2)
    return out


def surface(a: np.ndarray, z: np.ndarray, turn: float = 0.0, push: float = 0.0) -> np.ndarray:
    """Points on the bell. The lip has eight soft petals."""
    drop = 0.13 * np.abs(np.sin(a * FOLD / 2)) ** 0.7 * np.exp(-z / 0.22)
    r = radius(z) + push
    return np.stack([r * np.cos(a + turn), r * np.sin(a + turn), z + FLOAT + 0.10 - drop], -1)


def m_bell(n: Shader) -> None:
    """Golden shell. uv: u runs once round, v is height over TOP. Everything repeats FOLD times in u."""
    u, v = n.uv()
    x, y, z = n.pos()
    r = n.rim(0.5)
    zh = v * TOP
    cell = n.fract(u * FOLD)
    back = 1 - n.attr("face")  # The far wall shows its inside. It stays faint.
    e = n.attr()

    def line(c: float, w: float) -> Sk:
        return n.smooth(w, w * 0.3, n.abs(zh - c))

    bands = line(BANDS[0], 0.05) + line(BANDS[1], 0.03) + line(BANDS[2], 0.04) + line(BANDS[3], 0.04) + line(BANDS[4], 0.045)
    lip = n.smooth(0.16, 0.0, zh)
    # Ribs split the wall into eight panels. Nine bosses sit in each upper panel.
    d = n.min(cell, 1 - cell)
    body = n.smooth(0.62, 0.66, zh) * n.smooth(3.62, 3.58, zh)
    ribs = n.smooth(0.045, 0.018, n.abs(d - 0.055)) * body
    bu = n.fract((cell - 0.14) / 0.72 * 3.0) - 0.5
    bv = n.fract((zh - 2.45) / 0.37) - 0.5
    inside = n.smooth(0.12, 0.15, d) * n.smooth(2.43, 2.47, zh) * n.smooth(3.57, 3.53, zh)
    q = n.length(bu * 0.78, bv)
    boss = (n.smooth(0.30, 0.24, q) * (0.35 + n.smooth(0.14, 0.0, n.length(bu * 0.78 + 0.07, bv - 0.08)) * 1.2)) * inside
    # Lotus petals run round the shoulder.
    pu = n.abs(n.fract(u * FOLD * 2.0) - 0.5) * 2.0
    petal = n.smooth(0.07, 0.0, n.abs((zh - 3.74) / 0.62 - n.sqrt(n.clamp(1 - pu * pu)))) * n.smooth(3.68, 3.74, zh)
    # A pulse of light climbs the bell once in a loop.
    t = n.param("t", 0.0)
    w = n.fract(v - t)
    pulse_ = n.smooth(0.78, 1.0, w) * n.smooth(1.0, 0.985, w)
    s = n.noise(x * 1.5, y * 1.5, z * 1.1 - 0.0, detail=5, rough=0.65, distort=0.7)
    # The hero stands in this window, so the front wall stays thin there.
    win = n.smooth(1.25, 0.45, n.length(x * 1.15, (y * 0.8 + z * 0.6 - 0.75) * 0.85))
    keep = 1 - win * n.param("window", 0.75)
    edge = r ** 4.0
    det = n.clamp(bands * 0.8 + ribs * 0.45 + boss * 0.9 + petal * 0.9)
    nx, ny, nz = n.nrm()
    lam = n.clamp(nx * -0.62 + ny * -0.42 + nz * 0.50 + 0.12)
    spec = n.clamp(nx * -0.42 + ny * -0.60 + nz * 0.68) ** 14.0
    crest = n.smooth(2.5, 4.0, zh)  # The shoulder is above the hero, so it can be solid metal.
    front = 1 - back
    cut = n.smooth(0.55, 1.0, n.attr("cut")) * n.param("cut", 0.0)  # The broken edge of a plate, for bellbreak.
    glow = cut + (edge * 1.0 + det * (0.30 + pulse_ * 1.3 + lam * 0.45) * keep + pulse_ * 0.16 * keep + spec * 0.35 * keep) * (front + back * 0.16) + lip * (0.75 * front + back * 0.45)
    cover = (0.26 + crest * 0.42) * keep + edge * 0.5
    n.out(glow=glow * e * n.param("gain", 1.0),
          body=lam * (0.10 + s * 0.42) + det * lam * 0.35,
          alpha=n.clamp(cover * (front + back * 0.10) * e * n.param("cover", 1.0)))


def m_char(n: Shader) -> None:
    x, y, z = n.pos()
    front = n.smooth(0.05, -0.45, y + 2.4)  # layer() moved this mesh by -2.4 in y.
    face = n.smooth(1.15, 0.55, n.abs(x))
    n.out(glow=n.attr() * (0.03 + front * 0.97 * (0.45 + face * 0.55)) * n.param("gain", 1.0),
          alpha=n.clamp(front * 0.35 * n.attr()))


def facing(a: np.ndarray, z: np.ndarray, turn: float = 0.0) -> np.ndarray:
    """1 where the outside of the bell looks at the camera, 0 where only its inside shows."""
    slope = (radius(np.minimum(z + 0.03, TOP)) - radius(np.maximum(z - 0.03, 0))) / (np.minimum(z + 0.03, TOP) - np.maximum(z - 0.03, 0))
    d = (-0.6 * np.sin(a + turn) - 0.8 * slope) / np.sqrt(1 + slope ** 2)
    return ss(-0.06, 0.10, d)


def add_attr(ob: object, name: str, val: np.ndarray) -> object:
    ob.data.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", np.asarray(val, np.float32))
    return ob


def bell_grid(nu: int = 192, nv: int = 90) -> tuple[np.ndarray, np.ndarray, list]:
    a = np.linspace(0, TAU, nu + 1)
    z = TOP * np.linspace(0, 1, nv)
    A, Z = np.meshgrid(a, z, indexing="ij")
    return A.ravel(), Z.ravel(), Fx._grid(nu + 1, nv)


def glyphs(fx: Fx, s: str, size: float) -> list[tuple[np.ndarray, list]]:
    """Take the flat meshes of brush characters, so a frame can bend them round the bell."""
    fx.mat("_t", "glow")
    out = []
    for c in s:
        ob = fx.text(c, size, "_t")
        co = np.array([(ob.matrix_world @ v.co)[:] for v in ob.data.vertices])
        co[:, :2] -= (co[:, :2].max(0) + co[:, :2].min(0)) / 2
        out.append((co, [tuple(p.vertices) for p in ob.data.polygons]))
    fx.clear()
    return out


def ring_text(gl: list, rows: tuple, turn: float, push: float = 0.02) -> tuple[np.ndarray, list]:
    """One column of characters in every panel, read from the top down."""
    V, F, b = [], [], 0
    for k in range(FOLD):
        mid = TAU * (k + 0.5) / FOLD
        for (co, f), h in zip(gl, rows):
            R = float(radius(np.array(h)))
            V.append(surface(mid + co[:, 0] / R, h + co[:, 1] * 1.25, turn, push))
            F += [tuple(q + b for q in t) for t in f]
            b += len(co)
    return np.concatenate(V), F


def build(fx: Fx) -> None:
    fx.gl = glyphs(fx, "金钟护体", 0.40)
    fx.grid = bell_grid()
    fx.mat("bell", m_bell)
    fx.mat("char", m_char)
    fx.mat("gold", m_gold)
    fx.mat("ring", "streak", su=5, sv=5, hot=0.8)
    fx.mat("ink", "ink", su=5, sv=5, cover=0.8)
    fx.mat("mote", "glow", soft=1.2)
    fx.mat("floor", "orb", soft=2.0, hot=0.0)
    r = np.random.default_rng(5)
    n = 46
    fx.ma, fx.mz, fx.mr = r.uniform(0, TAU, n), r.uniform(0, 1, n), r.uniform(1.35, 1.95, n)
    fx.ml, fx.mw, fx.mk = r.uniform(0.07, 0.26, n), r.uniform(0.010, 0.022, n), r.integers(1, 3, n)


def crown(fx: Fx, mat: str, e: float = 1.0, lift: float = 0.0) -> None:
    """The hanging loop. It does not turn, so its arch always faces the camera."""
    s = np.linspace(-0.12, PI + 0.12, 40)
    z0 = FLOAT + TOP + 0.12 + lift
    arch = np.stack([0.44 * np.cos(s) * (1 + 0.12 * np.sin(s * 3)), 0 * s - 0.05, z0 + 1.05 * np.maximum(np.sin(s), -0.1) ** 1.0], 1)
    layer(fx, fx.tube(arch, 0.095 + 0.028 * np.abs(np.sin(s * 5)), mat, e=e, seg=12), 6)
    for sx in (-1, 1):  # Two dragon heads bite the bell where the loop lands.
        k = np.linspace(0, 1, 8)
        layer(fx, fx.tube(np.stack([sx * (0.42 + 0.20 * k), 0 * k - 0.08, z0 + 0.10 - 0.16 * k], 1), 0.16 * np.sin(PI * (0.25 + 0.7 * k)), mat, e=e, seg=10), 6.1)
    layer(fx, fx.tube(np.array([[0, -0.05, z0 + 1.02], [0, -0.05, z0 + 1.2], [0, -0.05, z0 + 1.42]]), np.array([0.13, 0.10, 0.02]), mat, e=e, seg=10), 6.2)


def m_gold(n: Shader) -> None:
    r = n.rim(0.5)
    nx, ny, nz = n.nrm()
    d = n.clamp(nx * -0.5 + ny * -0.3 + nz * 0.75)
    n.out(glow=(r ** 3.0) * 0.9 * n.attr(), body=(d ** 1.5) * 0.75 + 0.08, alpha=0.92 * n.clamp(n.attr()))


def frame(fx: Fx, t: float, i: int) -> None:
    turn = t * TAU / FOLD
    a, z, f = fx.grid
    fx.set("bell", t=t)
    uv = np.stack([a / TAU, z / TOP], 1)
    p = surface(a, z, turn)
    face = facing(a, z, turn)
    # The far wall draws first and the near wall last. A split keeps the order right.
    fq = np.array(f)
    far = face[fq].mean(1) < 0.5
    layer(fx, add_attr(fx.mesh(p, fq[far].tolist(), "bell", uv, smooth=True), "face", face), -4)
    layer(fx, add_attr(fx.mesh(p, fq[~far].tolist(), "bell", uv, smooth=True), "face", face), 3)
    v, tf = ring_text(fx.gl, (1.80, 1.46, 1.12, 0.80), turn)
    layer(fx, fx.mesh(v, tf, "char", e=0.95 + 0.25 * math.sin(TAU * t)), 4)
    crown(fx, "gold")

    # The bell stands on a turning brush ring.
    fx.set("floor", gain=0.16 + 0.03 * math.sin(TAU * t))
    layer(fx, fx.plane((0, 0.1, 0), 4.4, "floor"), -8)
    for k in range(3):
        s = np.linspace(0, 1, 40)
        w = np.sin(s * PI) ** 0.7
        fx.set("ring", erode=0.25, gain=0.75, flow=0.0)
        fx.set("ink", erode=0.2)
        a0 = TAU * k / 3 - TAU * t / 3  # One third of a turn closes the loop of three strokes.
        layer(fx, fx.arc(1.80, a0, a0 + 1.9, 0.42 * w, "ink", n=40, bias=0.5, squash=0.70, u=(0, 1)), -7)
        layer(fx, fx.arc(1.80, a0 + 0.1, a0 + 1.7, 0.14 * w, "ring", n=40, bias=0.5, squash=0.70, u=(0, 1)), -6)

    k = (fx.mz + t * fx.mk) % 1
    a = fx.ma + 1.2 * k
    p = np.stack([np.cos(a) * fx.mr, np.sin(a) * fx.mr, 0.1 + 4.6 * k], 1)
    d = np.stack([-np.sin(a) * 0.5, np.cos(a) * 0.5, 1.0 + 0 * a], 1)
    layer(fx, fx.sparks(p, d, "mote", fx.ml, fx.mw, 2.0 * np.sin(k * PI) ** 1.5), 5)
