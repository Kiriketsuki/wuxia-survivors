"""Sword Rain. A great jian of light falls, buries its tip, hums, and breaks into motes."""
import numpy as np
from wx import *

META = dict(id="swordfall", size=(256, 384), frames=22, fps=30, view="tilt", span=3.6, palette="metal",
            anchor=(0.5, 0.16), blur=9, bloom=0.36)

LAND = 0.13  # The tip meets the ground at this time.
LEAN = 0.055  # The sword, its path and its streak share this small angle.
BLADE, GRIP, BURY = 2.85, 0.62, 0.20
UP = np.array([0.0, TILT_SIN, 0.6])  # Up on the screen, so sword parts keep their true length.
CAM = np.array([0.0, -0.6, TILT_SIN])


def at(x: np.ndarray | float, h: np.ndarray | float, d: float = 0.0) -> np.ndarray:
    """Screen plane to world. x is right, h is up, d moves towards the camera and sets the draw order."""
    x, h = np.broadcast_arrays(np.asarray(x, float), np.asarray(h, float))
    return x[..., None] * np.array([1.0, 0, 0]) + h[..., None] * UP + d * CAM


def m_blade(n: Shader) -> None:
    """Steel made of light. Two facets, a hot ridge, bright edges, and noise that eats it from the top."""
    u, v = n.uv()
    c = n.abs(v * 2 - 1)
    side = n.smooth(0.47, 0.53, v)
    brush = n.noise(u * 2.5, v * 26, 1.0, detail=4, rough=0.7)
    lit = 0.07 + side * 0.30 + (brush - 0.5) * 0.45 + (1 - u) * 0.12
    ridge = n.smooth(0.07, 0.0, c) * 0.9
    edge = n.smooth(0.84, 0.98, c) * 1.9 + n.smooth(0.45, 1.0, c) * 0.22
    hum = n.param("hum", -1.0)
    wave = n.smooth(0.12, 0.0, n.abs(u - hum)) * 0.9
    eat = n.param("erode", 0.0)
    g = n.noise(u * 9, v * 4, 4.0, detail=5, rough=0.7)
    q = g * 0.55 + (1 - u) * 0.45
    k = n.smooth(eat * 1.2 - 0.12, eat * 1.2 - 0.04, q)
    burn = n.smooth(eat * 1.2 + 0.035, eat * 1.2 - 0.04, q) * n.smooth(0.01, 0.1, eat) * 1.1
    root = n.smooth(0.0, 0.07, u)
    a = k * n.attr()
    n.out(glow=(ridge + edge + wave + burn) * a * n.param("gain", 1.0) + n.smooth(0.16, 0.05, u) * a * 0.8, alpha=n.clamp(a * root * 0.76), body=lit)


def m_part(n: Shader) -> None:
    """Guard, grip and pommel. Dark metal with a bright rim."""
    u, v = n.uv()
    c = n.abs(v * 2 - 1)
    band = n.smooth(0.35, 0.65, n.sin(u * n.param("wraps", 0.0) + v * 4.0) * 0.5 + 0.5)
    eat = n.param("erode", 0.0)
    g = n.noise(u * 5, v * 3, 2.0, detail=4, rough=0.7)
    k = n.smooth(eat * 1.2 - 0.12, eat * 1.2, g) * n.attr()
    n.out(glow=n.smooth(0.70, 0.95, c) * 1.5 * k * n.param("gain", 1.0), alpha=n.clamp(k * 0.95), body=0.12 + band * 0.35 + v * 0.2)


def m_sign(n: Shader) -> None:
    """Characters cut into the blade. They light up when the sword hums."""
    n.out(glow=n.param("gain", 1.0) * n.attr())


def m_halo(n: Shader) -> None:
    """Breath of cold light round the standing sword."""
    u, v = n.uv()
    c = n.clamp(1 - n.abs(v * 2 - 1))
    f = n.noise(u * 3 - n.param("flow", 0.0), v * 5, 3.0, detail=4)
    n.out(glow=(c ** 2.2) * n.smooth(0.0, 0.2, u) * n.smooth(1.0, 0.6, u) * (0.25 + 1.1 * n.smooth(0.35, 0.7, f)) * n.param("gain", 0.3))


def m_beam(n: Shader) -> None:
    """The streak that the falling sword leaves behind."""
    u, v = n.uv()
    c = n.clamp(1 - n.abs(v * 2 - 1))
    f = n.smooth(0.3, 0.7, n.noise(u * 1.2, v * 14, n.param("seed", 0.0), detail=4))
    er = n.param("erode", 0.0)
    k = n.smooth(er - 0.15, er + 0.2, f + c * 0.3)
    n.out(glow=(c * (0.15 + f * 0.6) + n.smooth(0.86, 0.98, c) * 2.0) * k * n.attr() * n.param("gain", 1.0))


def m_crack(n: Shader) -> None:
    """A split in the ground. Black lips and a line of light deep inside."""
    u, v = n.uv()
    c = n.clamp(1 - n.abs(v * 2 - 1))
    n.out(glow=(n.smooth(0.70, 0.92, c) * 2.2 + (c ** 2.0) * 0.25) * n.attr() * n.param("gain", 1.0), alpha=n.clamp(n.smooth(0.0, 0.35, c) * n.param("cover", 0.9)))


def crack_paths(rng: np.random.Generator) -> list[tuple[np.ndarray, float, float]]:
    """Jagged paths from the wound outwards: points, width, and start distance."""
    out = []
    for a in np.arange(9) * TAU / 9 + rng.normal(0, 0.17, 9):
        ln = rng.uniform(0.75, 1.5)
        k = 9
        r = np.linspace(0.08, ln, k)
        aa = a + np.cumsum(rng.normal(0, 0.10, k)) + (-1.0) ** np.arange(k) * 0.06
        p = np.stack([r * np.cos(aa), r * np.sin(aa) * 0.72, 0 * r], 1)
        out.append((p, 0.16, 0.0))
        for j in rng.integers(3, k - 1, 2):
            b = aa[j] + rng.choice([-1, 1]) * rng.uniform(0.5, 0.95)
            l2 = np.linspace(0, rng.uniform(0.2, 0.45), 5)
            bb = b + np.cumsum(rng.normal(0, 0.16, 5))
            out.append((p[j] + np.stack([l2 * np.cos(bb), l2 * np.sin(bb), 0 * l2], 1), 0.09, r[j]))
    return out


def build(fx: Fx) -> None:
    fx.mat("blade", m_blade)
    fx.mat("part", m_part)
    fx.mat("grip", m_part, wraps=60.0)
    fx.mat("beam", m_beam)
    fx.mat("beam2", m_beam, seed=4.0)
    fx.mat("crack", m_crack)
    fx.mat("blot", "ink", su=3.0, sv=5, cover=0.85)
    fx.mat("crown", "ink", su=2.0, sv=4, cover=0.9, seed=5.0)
    fx.mat("ring", "shock", rough=0.07, hot=1.5, width=0.3, seed=2.0)
    fx.mat("ring2", "shock", rough=0.16, hot=0.4, width=0.5, seed=6.0)
    fx.mat("dust", "mist", grain=2.6, gain=0.28, cover=0.45, cut=0.4)
    fx.mat("flash", "orb", soft=4, hot=1.6, core=0.12)
    fx.mat("spark", "glow", soft=1.1)
    fx.mat("mote", "orb", soft=2.2, hot=2.0, core=0.35)
    fx.mat("sign", m_sign)
    fx.mat("halo", m_halo)
    fx.mat("tassel", "streak", su=2.0, sv=5, hot=0.6)
    r = np.random.default_rng(21)
    fx.cracks = crack_paths(r)
    n = 70
    fx.sa = r.uniform(0, TAU, n)
    fx.sr, fx.sz = r.uniform(0.4, 1.5, n), r.uniform(0.5, 3.4, n)
    fx.sl, fx.sw = r.uniform(0.1, 0.42, n), r.uniform(0.010, 0.026, n)
    m = 90
    fx.mh = r.uniform(0.05, 1, m) * (BLADE + GRIP - BURY)
    fx.mx = r.uniform(-1, 1, m) * 0.2
    fx.mv, fx.mp, fx.ms = r.uniform(0.3, 1.05, m), r.uniform(0, TAU, m), r.uniform(0.03, 0.10, m)
    q = 26
    fx.ia = np.arange(q) * TAU / q + r.normal(0, 0.12, q)
    fx.il, fx.iw = r.uniform(0.35, 1.0, q), r.uniform(0.08, 0.24, q)


def draw_sword(fx: Fx, h: float, lean: float, erode: float, gain: float, hum: float, tail: float, falling: bool) -> None:
    """Draw the jian with its tip at screen height h."""
    c, s = np.cos(lean), np.sin(lean)

    def pose(x: np.ndarray | float, y: np.ndarray | float, d: float) -> np.ndarray:
        x, y = np.asarray(x, float), np.asarray(y, float)
        return at(x * c - y * s - (h + BURY) * LEAN, x * s + y * c + h, d)

    y = np.concatenate([np.linspace(0, 0.50, 14), np.linspace(0.54, BLADE, 26)])
    w = 0.41 * np.minimum((y / 0.50) ** 0.72, 1.0) * (0.80 + 0.20 * y / BLADE)
    fx.set("blade", erode=erode, gain=gain, hum=hum)
    fx.ribbon(pose(0 * y, y, 0.0), w, "blade", normal=CAM, cols=9)
    if falling:  # At this speed the guard would strobe, so the streak stands in for the hilt.
        return

    if erode < 0.3:
        fx.set("sign", gain=0.9 * gain * (1 - erode / 0.3))
        for j, ch in enumerate("诛邪"):
            fx.text(ch, 0.36, "sign", loc=tuple(pose(0.0, BLADE - 0.30 - 0.36 * j, 0.02)), face=True)
    for m in ("part", "grip"):
        fx.set(m, erode=clamp(erode * 1.35), gain=gain)
    # The guard droops like a pair of wings, which marks the sword as a jian.
    gx = np.linspace(-0.5, 0.5, 21)
    fx.ribbon(pose(gx, BLADE + 0.02 - 0.16 * np.abs(gx * 2) ** 2.2, 0.05), 0.17 * (1 - 0.45 * np.abs(gx * 2) ** 2) + 0.02, "part", normal=CAM)
    gy = np.linspace(BLADE + 0.06, BLADE + GRIP, 12)
    fx.ribbon(pose(0 * gy, gy, 0.04), 0.13 + 0.03 * np.sin(np.linspace(0, PI, 12)), "grip", normal=CAM)
    py = np.linspace(BLADE + GRIP - 0.02, BLADE + GRIP + 0.17, 10)
    fx.ribbon(pose(0 * py, py, 0.06), 0.24 * np.sin(np.linspace(0.35, PI - 0.05, 10)) ** 0.7, "part", normal=CAM)
    if tail > 0:
        k = np.linspace(0, 1, 26)
        for j in (-1, 1):
            tx = 0.06 * j + 0.42 * k * (0.7 + 0.3 * j) + 0.07 * np.sin(k * 7 - 9 * tail + j)
            ty = BLADE + GRIP + 0.10 - 0.85 * k ** 1.3 + 0.12 * j * k
            fx.ribbon(pose(tx, ty, -0.05), 0.17 * (1 - 0.6 * k), "tassel", e=0.8 * (1 - k) ** 0.6, normal=CAM)


def frame(fx: Fx, t: float, i: int) -> None:
    fall = remap(t, 0.0, LAND)
    hit = remap(t, LAND, 1.0)
    landed = t >= LAND
    gone = remap(t, 0.50, 0.92)

    h = -BURY if landed else lerp(3.9, -BURY, fall ** 1.4)
    wob = 0.045 * np.sin(hit * 70) * np.exp(-9 * hit) if landed else 0.0
    if t > 0.02:
        fx.set("tassel", erode=0.1 + 0.9 * gone, gain=1.0)
        draw_sword(fx, h, LEAN + wob, erode=gone * 0.95, gain=1.0 + 0.9 * np.exp(-9 * hit),
                   hum=-1 if not landed or gone > 0 else (hit * 3.4) % 1.5, tail=t + 0.01, falling=not landed)

    # The streak hangs in the air for a moment after the sword lands.
    g = 1 - ss(0.02, 0.26, hit)
    if g > 0:
        top = 4.35
        low = max(h + 0.3, 0.0)
        y = np.linspace(low, top, 40)
        k = np.linspace(0, 1, 40)
        if top - low > 0.2:
            fx.set("beam", erode=1 - g, gain=1.1 * g + 0.2)
            fx.ribbon(at(-LEAN * (y + BURY), y, -0.2), 1.1 * (0.35 + 0.65 * g) * ss(-0.05, 0.4, k) * (1 - 0.4 * k), "beam", e=1.2 * (1 - k) ** 0.8, normal=CAM)
        # A hair of light marks the landing point before the sword arrives.
        fx.set("beam2", gain=1.0)
        hy = np.linspace(0, top, 40)
        fx.ribbon(at(-LEAN * (hy + BURY), hy, -0.25), 0.07 * g, "beam2", e=0.9 * g * ss(1.0, 0.8, np.linspace(0, 1, 40)), normal=CAM)
    if not landed:
        return

    out = ease_out(hit / 0.45, 3)
    cool = 1 - ss(0.35, 0.85, hit)

    fx.set("halo", flow=2.0 * hit, gain=0.55 * np.exp(-3 * hit) + 0.25 * (1 - ss(0.5, 0.8, hit)))
    fx.ribbon(at(0 * np.linspace(0, 1, 20), np.linspace(0, 3.6, 20), -0.3), 1.3, "halo", normal=CAM)

    # Ink splash on the ground: strokes that burst from the wound.
    fx.set("blot", erode=0.05 + ss(0.3, 0.95, hit), flow=0.2 * hit)
    k = np.linspace(0, 1, 14)
    for a, ln, wd in zip(fx.ia, fx.il, fx.iw):
        r = 0.06 + ln * 1.3 * out * k
        fx.ribbon(np.stack([r * np.cos(a), r * np.sin(a) * 0.72, 0 * r - 0.02], 1), wd * (1 - k) ** 0.6 * (0.4 + k), "blot", normal=(0, 0, 1))

    fx.set("crack", gain=0.95 * cool, cover=0.9 * (1 - ss(0.5, 0.95, hit)))
    reach = 1.6 * ease_out(hit / 0.16, 2)
    for p, w, r0 in fx.cracks:
        q = np.linspace(0, 1, len(p))
        d = r0 + np.linalg.norm(p - p[0], axis=1)
        live = d <= reach
        if live.sum() > 1:
            fx.ribbon(p[live] + np.array([0, 0, 0.01]), w * (1 - 0.85 * q[live]), "crack", e=1.0 - 0.5 * q[live], normal=(0, 0, 1))

    fx.set("ring", radius=0.15 + 0.76 * ease_out(hit / 0.5, 3), width=0.34 * (1 - 0.6 * hit), gain=0.62 * (1 - ss(0.12, 0.5, hit)))
    fx.plane((0, 0.05, 0.03), (3.3, 2.3), "ring")  # Flatter than a true circle, so it fits below the anchor.
    fx.set("ring2", radius=0.10 + 0.62 * ease_out(hit / 0.6, 2.4), width=0.4, gain=0.5 * (1 - ss(0.2, 0.6, hit)))
    fx.plane((0, 0.05, 0.02), (3.3, 2.3), "ring2")
    fx.set("dust", time=1.2 * hit, r0=0.55 * out, r1=0.95, gain=0.30 * (1 - ss(0.2, 0.75, hit)), cover=0.5 * (1 - ss(0.2, 0.8, hit)))
    fx.plane((0, 0.05, 0.05), (3.4, 2.4), "dust")

    f = np.exp(-11 * hit) * (1 - ss(0.3, 0.5, hit))
    fx.plane(at(0.0, 0.05, 0.5), (3.0, 1.0), "flash", e=1.3 * f, face=True)
    fx.plane(at(0.0, 0.5, 0.5), (0.5, 3.0), "flash", e=1.0 * f, face=True)

    # A crown of ink strokes leaps from the wound, and light needles stand between them.
    up, cr = ease_out(hit / 0.22, 2.2), 1 - ss(0.10, 0.42, hit)
    if cr > 0:
        fx.set("crown", erode=0.95 * (1 - cr), flow=0.5 * hit)
        k = np.linspace(0, 1, 18)
        for a, ln, wd in zip(fx.ia, fx.il, fx.iw):
            r = 0.10 + (0.25 + 0.55 * ln) * up * k
            z = (0.5 + 1.25 * ln) * up * (1.9 * k - (0.9 + 1.2 * hit) * k * k)
            p = np.stack([r * np.cos(a), r * np.sin(a) * 0.72, z], 1)
            d = 0.12 if np.sin(a) < 0 else -0.12
            fx.ribbon(p + d * CAM, 1.05 * wd * (1 - k) ** 0.7, "crown", normal=CAM)
            q = p[3:] * np.array([1.06, 1.06, 1.12])
            fx.ribbon(q + 1.2 * d * CAM, 0.05 * (1 - k[3:]) ** 0.4, "beam2", e=0.9 * cr * k[3:] ** 0.5, normal=CAM)

    # Chips jump up and fall again.
    age = hit / 0.5
    if age < 1:
        z = fx.sz * age * 1.9 - 3.6 * age * age
        d = np.stack([np.cos(fx.sa) * fx.sr, np.sin(fx.sa) * fx.sr * 0.7, 0 * z], 1)
        p = d * (0.12 + ease_out(age, 1.8))
        p[:, 2] = z
        v = d * 1.3
        v[:, 2] = fx.sz * 1.9 - 7.2 * age
        ok = z > 0
        fx.sparks(p[ok], v[ok], "spark", length=fx.sl[ok] * (1.15 - age), width=fx.sw[ok] * (1.1 - age), e=3.0 * (1 - age))

    # The sword breaks from the pommel down, and each piece floats up as a mote.
    born = 0.46 + 0.32 * (1 - fx.mh / fx.mh.max())
    a = (t - born) / 0.30
    ok = (a > 0) & (a < 1)
    if ok.any():
        q = a[ok]
        x = fx.mx[ok] + 0.30 * q * np.sin(fx.mp[ok] + 3 * q) + 0.25 * fx.mx[ok] * q
        y = np.minimum(fx.mh[ok] + fx.mv[ok] * q, 4.0)
        fx.dots(at(x, y, 0.3), fx.ms[ok] * (1.3 - q), "mote", e=0.95 * np.sin(q ** 0.6 * PI))
        fx.sparks(at(x, y - 0.05, 0.3), at(0 * x, 0 * x + 1), "spark", length=0.20 * fx.mv[ok] + 0.05, width=0.010, e=1.3 * (1 - q))
