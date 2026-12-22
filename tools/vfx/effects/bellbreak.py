"""Golden Bell breaks. The bell swells, cracks and throws its plates and its characters outwards."""
import numpy as np
from wx import *
from effects.bell import FLOAT, FOLD, TOP, add_attr, crown, glyphs, m_bell, m_gold, radius, surface
from effects.mountain import layer, m_burst, m_puff

META = dict(id="bellbreak", size=(384, 384), frames=20, fps=30, view="tilt", span=7.6, palette="gold",
            anchor=(0.5, 0.3), bloom=0.45)

BREAK = 0.11
R0 = 1.25  # Radius that turns the wall into a flat map for the plate cuts.


def cut_plates(r: np.random.Generator) -> list[dict]:
    """Voronoi plates on the unrolled wall. The seam is at the back, where nobody sees it."""
    W = TAU * R0
    pts = []
    for _ in range(3000):
        p = np.array([r.uniform(0, W), r.uniform(0, TOP)])
        if all(np.hypot(*(p - q)) > 0.62 for q in pts):
            pts.append(p)
    pts = np.array(pts)
    out = []
    for k, c in enumerate(pts):
        pol = [np.array(q) for q in ((max(c[0] - 1, 0), max(c[1] - 1, 0)), (min(c[0] + 1, W), max(c[1] - 1, 0)),
                                     (min(c[0] + 1, W), min(c[1] + 1, TOP)), (max(c[0] - 1, 0), min(c[1] + 1, TOP)))]
        for j in np.argsort(np.hypot(*(pts - c).T))[1:14]:
            nrm, mid = pts[j] - c, (pts[j] + c) / 2
            new = []
            for a, b in zip(pol, pol[1:] + pol[:1]):
                da, db = (a - mid) @ nrm, (b - mid) @ nrm
                if da <= 0:
                    new.append(a)
                if da * db < 0:
                    new.append(a + (b - a) * da / (da - db))
            pol = new
        fine = np.array([a + (b - a) * q for a, b in zip(pol, pol[1:] + pol[:1]) for q in (0, 1 / 3, 2 / 3)])
        m = len(fine)
        c = fine.mean(0)
        flat = np.concatenate([[c], c + (fine - c) * 0.45, c + (fine - c) * 0.82, fine])
        j, j2 = np.arange(m), (np.arange(m) + 1) % m
        f = [(0, 1 + a, 1 + b) for a, b in zip(j, j2)]
        for q in (0, 1):
            f += [(1 + q * m + a, 1 + (q + 1) * m + a, 1 + (q + 1) * m + b, 1 + q * m + b) for a, b in zip(j, j2)]
        ang = flat[:, 0] / R0 + PI / 2
        p = surface(ang, flat[:, 1])
        cen = p.mean(0)
        a = math.atan2(cen[1], cen[0])
        out.append(dict(p=p - cen, c=cen, f=f, uv=np.stack([ang / TAU, flat[:, 1] / TOP], 1),
                        cut=np.concatenate([np.zeros(1 + 2 * m), np.ones(m)]), a=a + r.normal(0, 0.18), h=flat[0, 1] / TOP,
                        v=r.uniform(1.2, 2.45), vz=r.uniform(-0.6, 2.4) * (1 - 0.8 * flat[0, 1] / TOP), axis=r.normal(size=3), w=r.uniform(3, 11), life=r.uniform(0.72, 1.12)))
    return out


def build(fx: Fx) -> None:
    r = np.random.default_rng(8)
    fx.gl = glyphs(fx, "金钟护体", 0.46)
    fx.plates = cut_plates(r)
    fx.mat("bell", m_bell, window=0.0)
    fx.mat("gold", m_gold)
    fx.mat("char", "glow", soft=0.0)
    fx.mat("puff", m_puff, grain=1.2)
    fx.mat("burst", m_burst)
    fx.mat("shock", "shock", rough=0.10, hot=0.35)
    fx.mat("shock2", "shock", rough=0.12, hot=0.4, seed=4)
    fx.mat("ink", "ink", su=3, sv=6, cover=0.85)
    fx.mat("spark", "glow", soft=1.2)
    fx.mat("orb", "orb", soft=2.2, hot=0.8)
    n = 150
    fx.sa, fx.sz, fx.sv = r.uniform(0, TAU, n), r.uniform(0.3, 4.2, n), r.uniform(1.2, 6.5, n)
    fx.su, fx.sl = r.uniform(-1, 3, n), 0.10 + 0.5 * r.uniform(0, 1, n) ** 2.5
    fx.sw, fx.sk = 0.010 + 0.024 * r.uniform(0, 1, n) ** 2, r.uniform(0.35, 0.9, n)
    n = 54
    fx.pa, fx.pr, fx.ps = np.linspace(0, TAU, n) + r.normal(0, 0.04, n), r.uniform(0.85, 1.0, n), r.uniform(1.0, 1.9, n)
    fx.pe = r.uniform(0.7, 1.0, n)
    fx.ga = [TAU * (k + 0.5) / FOLD + r.normal(0, 0.12) for k in range(FOLD) for _ in range(4)]
    fx.gv, fx.gs = r.uniform(1.6, 3.0, 4 * FOLD), r.normal(0, 1.6, 4 * FOLD)


def frame(fx: Fx, t: float, i: int) -> None:
    k = remap(t, BREAK, 1.0)
    fly = ease_out(k, 2.6)
    swell = 1 + 0.07 * float(ss(0, BREAK, t))
    crack = float(ss(0.0, BREAK * 0.8, t))

    # Dark dust under the ring, then the rings.
    if k > 0:
        kk = clamp(k * 1.15)
        R = lerp(1.4, 2.75, ease_out(kk, 2.6)) * fx.pr
        p = np.stack([np.cos(fx.pa) * R, np.sin(fx.pa) * R * 0.92 + 0.15, 0.1 + 0.5 * kk + 0 * R], 1)
        o = np.argsort(-p[:, 1])
        fx.set("puff", time=1.8 * kk, cover=0.8 * (1 - ss(0.55, 1, kk)), lift=0.40 * (1 - 0.5 * kk), gain=1.0 * (1 - kk) ** 4)
        layer(fx, fx.dots(p[o], (fx.ps * (0.6 + 0.6 * kk))[o], "puff", e=(clamp(1.15 - 0.8 * kk) * fx.pe)[o]), -6)
        for key, z, lag, r1, w, g in (("shock", 0.0, 0.0, 0.80, 0.20, 2.0), ("shock2", 1.6, 0.05, 0.86, 0.14, 1.0)):
            q = remap(k, lag, lag + 0.55)
            if 0 < q < 1:
                fx.set(key, radius=lerp(0.40, r1, ease_out(q, 2.4)), width=w * (1 - 0.4 * q), gain=g * (1 - q) ** 1.3)
                layer(fx, fx.plane((0, 0.25, z), 6.3, key), -5)

    f = pulse(t, 0.02, BREAK + 0.03, 0.42)
    if f > 0:
        fx.set("burst", radius=0.7 + 0.3 * fly, gain=1.5 * f, flow=t)
        layer(fx, fx.plane((0, 0.0, 1.6), 6.6, "burst", face=True), -4.5)
        fx.set("orb", gain=0.42 * f)
        layer(fx, fx.plane((0, 0, 1.8), 4.6, "orb", face=True), -4)

    # The plates. Each one keeps its bands, bosses and ribs and turns in the light.
    fx.set("bell", cut=2.4 * crack * (1 - 0.7 * k), t=0.0, gain=1.0 + 0.5 * f, cover=1.7)
    for q in fx.plates:
        lf = clamp(1 - k / q["life"])
        if lf <= 0:
            continue
        d = np.array([math.cos(q["a"]), math.sin(q["a"]), 0.0])
        c = q["c"] * np.array([swell, swell, 1.0]) + d * q["v"] * 0.72 * fly
        c[2] = max(c[2] + q["vz"] * fly * 0.55 - 2.2 * k * k * q["h"], 0.05)
        c[1] = max(c[1], -1.8)  # The frame is short below the hero.
        size = swell * (0.96 if k <= 0 else lerp(0.96, 0.45, k))
        p = rot_axis(q["p"], q["axis"], q["w"] * fly * 0.5) * size
        e = float(ss(0.0, 0.45, lf))
        ob = fx.mesh(p + c, q["f"], "bell", q["uv"], e, smooth=False)
        toward = 1.0 if k > 0.02 else float(ss(-0.1, 0.1, -d[1] * 0.6 + 0.8 * (q["h"] > 0.82)))
        add_attr(ob, "face", np.full(len(p), max(toward, 0.25)))
        add_attr(ob, "cut", q["cut"])

    # The brush characters leave the wall and fly on as pure light.
    j = 0
    for kk in range(FOLD):
        for (co, tf), h in zip(fx.gl, (2.0, 1.6, 1.2, 0.8)):
            a, front = fx.ga[j], math.sin(fx.ga[j]) < 0.35
            lf = clamp(1 - k / 0.85)
            if lf > 0 and front:
                mid = TAU * (kk + 0.5) / FOLD
                R = float(radius(np.array(h))) * swell + 0.05
                away = fx.gv[j] * 0.66 * fly
                c = np.array([math.cos(mid) * R + math.cos(a) * away, max(math.sin(mid) * R + math.sin(a) * away, -1.95), h + FLOAT + 0.1 + 0.9 * fly])
                up, right = fx.up, np.array([1.0, 0, 0])
                rot = fx.gs[j] * fly
                cc = co @ np.array([[math.cos(rot), math.sin(rot), 0], [-math.sin(rot), math.cos(rot), 0], [0, 0, 1]])
                wide = lerp(max(abs(math.sin(mid)), 0.25), 1.0, fly)  # Bent on the wall first, then flat to the camera.
                p = c + (cc[:, :1] * wide * right + cc[:, 1:2] * up) * (1 + 0.9 * fly)
                layer(fx, fx.mesh(p, tf, "char", np.full((len(p), 2), 0.5), 1.5 * lf ** 1.2), 5)
            j += 1

    if k < 0.55:
        crown(fx, "gold", e=float(1 - ss(0.25, 0.55, k)), lift=2.0 * fly)

    lf = clamp(1 - k / fx.sk) * (k > 0)
    q = lf > 0
    if q.any():
        a, l = fx.sa[q], lf[q]
        rr = 1.2 + fx.sv[q] * fly * 0.42
        z = np.maximum(fx.sz[q] + fx.su[q] * fly - 1.5 * k * k, 0.05)
        p = np.stack([np.cos(a) * rr, np.sin(a) * np.minimum(rr, 2.5), z], 1)
        d = np.stack([np.cos(a) * fx.sv[q], np.sin(a) * fx.sv[q], fx.su[q] - 1.5 * k], 1)
        layer(fx, fx.sparks(p, d, "spark", fx.sl[q] * (0.3 + l), fx.sw[q] * (0.3 + l), 3.4 * l), 6)
