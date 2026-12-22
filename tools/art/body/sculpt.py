"""Sculpts the statue as one signed distance field and saves it for Blender.

  python tools/art/body/sculpt.py <out.npz> [voxel in metres]

Every part is a loft or an ellipsoid. Smooth unions blend them, so no seam shows.
Only the half with x >= 0 is computed. Blender mirrors it.
"""
from __future__ import annotations

import os
import sys
from collections.abc import Callable

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter, gaussian_filter1d

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import frames as F  # noqa: E402
from frames import Frame, Vec, v3  # noqa: E402

LO = v3(0.0, -0.32, -0.16)
HI = v3(0.54, 0.24, 1.93)


class Field:
    def __init__(self, step: float) -> None:
        self.h = step
        self.n = np.ceil((HI - LO) / step).astype(int) + 1
        self.d = np.full(self.n, 1.0, np.float32)

    def box(self, lo: Vec, hi: Vec) -> tuple[tuple[slice, ...], np.ndarray]:
        i0 = np.clip(np.floor((lo - LO) / self.h).astype(int), 0, self.n - 1)
        i1 = np.clip(np.ceil((hi - LO) / self.h).astype(int) + 1, i0 + 1, self.n)
        ax = [LO[k] + self.h * np.arange(i0[k], i1[k]) for k in range(3)]
        p = np.stack(np.meshgrid(*ax, indexing="ij"), -1).astype(np.float32)
        return tuple(slice(a, b) for a, b in zip(i0, i1)), p

    def add(self, fn: Callable, lo: Vec, hi: Vec, k: float) -> None:
        """Smooth union. k is the width of the blend."""
        pad = k + 3 * self.h
        s, p = self.box(lo - pad, hi + pad)
        a, b = self.d[s], fn(p)
        m = np.clip(k - np.abs(a - b), 0, None) / k
        self.d[s] = np.minimum(a, b) - m * m * m * k / 6

    def cut(self, fn: Callable, lo: Vec, hi: Vec, k: float) -> None:
        """Smooth subtraction, for shallow creases."""
        pad = k + 3 * self.h
        s, p = self.box(lo - pad, hi + pad)
        a, b = self.d[s], -fn(p)
        m = np.clip(k - np.abs(a - b), 0, None) / k
        self.d[s] = np.maximum(a, b) + m * m * m * k / 6


def ellipsoid(c: Vec, r: tuple[float, float, float], axes: Frame | None = None) -> Callable:
    m = np.eye(3) if axes is None else np.stack([axes.a, axes.b, axes.c])
    rr = np.array(r)

    def fn(p: np.ndarray) -> np.ndarray:
        q = (p - c) @ m.T
        k0 = np.linalg.norm(q / rr, axis=-1)
        k1 = np.linalg.norm(q / rr ** 2, axis=-1)
        return (k0 * (k0 - 1) / np.maximum(k1, 1e-6)).astype(np.float32)

    reach = np.sqrt(((m.T * rr) ** 2).sum(1))
    return fn, c - reach, c + reach


def cone(a: Vec, b: Vec, ra: float, rb: float) -> Callable:
    ab = b - a

    def fn(p: np.ndarray) -> np.ndarray:
        t = np.clip((p - a) @ ab / (ab @ ab), 0, 1)
        q = np.linalg.norm(p - a - t[..., None] * ab, axis=-1)
        return (q - (ra + (rb - ra) * t)).astype(np.float32)

    r = max(ra, rb)
    return fn, np.minimum(a, b) - r, np.maximum(a, b) + r


def pair(part: Callable, k: float) -> Callable:
    """Adds the mirror twin of a part, so the two sides melt together at the midline."""
    fn, lo, hi = part

    def both(p: np.ndarray) -> np.ndarray:
        a, b = fn(p), fn(p * np.array([-1, 1, 1], np.float32))
        m = np.clip(k - np.abs(a - b), 0, None) / k
        return np.minimum(a, b) - m * m * m * k / 6

    return both, np.minimum(lo, lo * [0, 1, 1]), hi


HEAD_AT, HEAD_SIZE = v3(0, 0, 1.575), 1.06


def grow(part: Callable) -> Callable:
    """Head parts are drawn for a 24 cm head. The figure needs a slightly larger one."""
    fn, lo, hi = part
    put = lambda q: HEAD_AT + (q - HEAD_AT) * HEAD_SIZE  # noqa: E731
    return (lambda p: fn((HEAD_AT + (p - HEAD_AT) / HEAD_SIZE).astype(np.float32)) * HEAD_SIZE), put(lo), put(hi)


def loft(fr: Frame, rows: list[tuple[float, ...]], caps: tuple[float, float], power: float = 2.0,
         soften: float = 0.016) -> Callable:
    """A tube with its own radius to each side.

    A row is: distance along the axis, centre shift to the front, centre shift to the lateral
    side, then the radii lateral, medial, front and back.
    """
    a = np.array(rows, float)
    a = a[np.argsort(a[:, 0])]
    t0, t1 = a[0, 0], a[-1, 0]
    # The profile is smoothed along the axis, because a kink in it shows as a ring in the light.
    tt = np.linspace(t0, t1, 400)
    ww = gaussian_filter1d(PchipInterpolator(a[:, 0], a[:, 1:])(tt), soften / (tt[1] - tt[0]), axis=0, mode="nearest")

    def fn(p: np.ndarray) -> np.ndarray:
        q = p - fr.o
        t = q @ fr.a
        i = np.clip((t - t0) / (t1 - t0), 0, 1) * 399
        i0 = np.minimum(i.astype(int), 398)
        w = ww[i0] + (ww[i0 + 1] - ww[i0]) * (i - i0)[..., None]
        f = q @ fr.b - w[..., 0]
        s = q @ fr.c - w[..., 1]
        rs = np.where(s > 0, w[..., 2], w[..., 3])
        rf = np.where(f > 0, w[..., 4], w[..., 5])
        e = np.clip(t0 - t, 0, None) / caps[0] + np.clip(t - t1, 0, None) / caps[1]
        ee = np.clip(t0 - t, 0, None) + np.clip(t - t1, 0, None)
        flat = ((np.abs(s) / rs) ** power + (np.abs(f) / rf) ** power) ** (1 / power)
        rho = np.sqrt(flat ** 2 + e ** 2)
        size = np.sqrt(s * s + f * f + ee * ee)
        return np.where(rho > 1e-4, size * (1 - 1 / np.maximum(rho, 1e-4)), -np.minimum(rs, rf)).astype(np.float32)

    ends = np.stack([fr.at(t0 - caps[0], 0, 0), fr.at(t1 + caps[1], 0, 0)])
    r = a[:, 3:].max() + np.abs(a[:, 1:3]).max()
    return fn, ends.min(0) - r, ends.max(0) + r


def torso(g: Field) -> None:
    fr = Frame(v3(0, 0, 0), v3(0, 0, 1), v3(0, -1, 0), v3(1, 0, 0))
    w = lambda z, half, front, back: (z, 0.0, 0.0, half, half, front, back)  # noqa: E731
    g.add(*loft(fr, [
        w(0.88, 0.138, 0.066, 0.080), w(0.95, 0.154, 0.083, 0.098), w(1.00, 0.153, 0.088, 0.090),
        w(1.06, 0.143, 0.088, 0.078), w(1.12, 0.137, 0.090, 0.074), w(1.19, 0.150, 0.098, 0.085),
        w(1.27, 0.166, 0.107, 0.099), w(1.34, 0.172, 0.104, 0.106), w(1.40, 0.160, 0.086, 0.102),
        w(1.45, 0.128, 0.058, 0.086), w(1.49, 0.085, 0.030, 0.064)], (0.050, 0.070), 2.2, 0.022), 0.06)
    # The slope from the neck to the shoulder.
    g.add(*cone(v3(0.028, 0.032, 1.512), v3(0.172, 0.018, 1.440), 0.044, 0.044), 0.060)
    # A soft chest plane, shoulder blade and seat. They stay low so the surface reads as cast bronze.
    g.add(*pair(ellipsoid(v3(0.076, -0.050, 1.350), (0.090, 0.046, 0.075)), 0.05), 0.08)
    g.add(*pair(ellipsoid(v3(0.088, 0.066, 1.340), (0.066, 0.036, 0.100)), 0.05), 0.08)
    g.add(*pair(ellipsoid(v3(0.076, 0.052, 0.915), (0.082, 0.064, 0.095)), 0.03), 0.07)
    g.cut(*cone(v3(0, 0.122, 1.38), v3(0, 0.106, 1.03), 0.009, 0.004), 0.04)
    g.cut(*ellipsoid(v3(0, -0.092, 1.078), (0.006, 0.010, 0.008)), 0.010)


def neck(g: Field) -> None:
    g.add(*cone(v3(0, 0.030, 1.470), v3(0, 0.004, 1.640), 0.058, 0.053), 0.05)


def arm(g: Field) -> None:
    u, f = F.UPPER_ARM, F.FOREARM
    g.add(*ellipsoid(F.SHOULDER + v3(0.006, 0.0, -0.030), (0.052, 0.056, 0.074)), 0.05)
    g.add(*loft(u, [
        (0.02, 0, 0, 0.048, 0.050, 0.050, 0.050), (0.09, 0, 0, 0.051, 0.050, 0.052, 0.053),
        (0.17, 0.002, 0, 0.046, 0.046, 0.050, 0.049), (0.25, 0, 0, 0.042, 0.041, 0.042, 0.044),
        (0.317, 0, 0, 0.041, 0.042, 0.038, 0.040)], (0.045, 0.036)), 0.06)
    g.add(*loft(f, [
        (0.00, 0, 0, 0.041, 0.042, 0.038, 0.040), (0.05, 0, 0.002, 0.047, 0.043, 0.041, 0.039),
        (0.11, 0, 0.001, 0.043, 0.040, 0.037, 0.035), (0.18, 0, 0, 0.035, 0.034, 0.028, 0.028),
        (0.235, 0, 0, 0.030, 0.030, 0.022, 0.023), (0.290, 0, 0, 0.031, 0.031, 0.020, 0.020)],
        (0.034, 0.018)), 0.03)


def hand(g: Field) -> None:
    h = F.HAND
    g.add(*loft(h, [
        (0.000, 0, 0, 0.029, 0.029, 0.019, 0.020), (0.030, 0.002, 0.001, 0.036, 0.037, 0.018, 0.017),
        (0.062, 0.001, 0.001, 0.042, 0.043, 0.015, 0.015), (0.092, 0.001, 0, 0.043, 0.043, 0.012, 0.013)],
        (0.020, 0.010), 2.5, 0.008), 0.022)
    g.add(*cone(h.at(*F.THUMB[0]), h.at(*F.THUMB[1]), 0.0180, 0.0145), 0.024)
    g.add(*cone(h.at(*F.THUMB[1]), h.at(*F.THUMB[2]), 0.0130, 0.0098), 0.010)
    g.add(*ellipsoid(h.at(0.045, 0.010, -0.026), (0.036, 0.012, 0.015), h), 0.018)
    for a, b, ra, rb in F.FINGERS.values():
        g.add(*cone(h.at(*a), h.at(*b), ra, rb), 0.007)
    g.cut(*ellipsoid(h.at(0.056, 0.030, 0.000), (0.026, 0.014, 0.018), h), 0.014)


def leg(g: Field) -> None:
    rows = [  # height, shift front, shift lateral, lateral, medial, front, back
        (1.00, 0, -0.006, 0.050, 0.060, 0.060, 0.060), (0.93, 0, 0, 0.071, 0.080, 0.078, 0.082),
        (0.86, 0.004, 0, 0.078, 0.083, 0.087, 0.086),
        (0.76, 0.006, 0, 0.078, 0.076, 0.085, 0.079), (0.65, 0.005, 0, 0.068, 0.066, 0.075, 0.068),
        (0.56, 0.003, 0, 0.057, 0.058, 0.061, 0.056), (0.50, 0.002, 0, 0.052, 0.054, 0.055, 0.051),
        (0.45, 0, 0, 0.050, 0.051, 0.049, 0.053), (0.39, -0.002, 0, 0.053, 0.055, 0.045, 0.062),
        (0.33, -0.002, 0, 0.053, 0.052, 0.044, 0.063), (0.25, 0, 0, 0.044, 0.042, 0.040, 0.051),
        (0.17, 0, 0, 0.034, 0.033, 0.036, 0.038), (0.11, 0, 0, 0.030, 0.030, 0.033, 0.035),
        (0.08, 0, 0, 0.027, 0.027, 0.028, 0.030)]
    g.add(*loft(F.LEG, [(F.HIP[2] - r[0], *r[1:]) for r in rows], (0.05, 0.045), 2.0, 0.022), 0.05)
    g.add(*ellipsoid(F.LEG.at(F.HIP[2] - 0.515, 0.036, 0), (0.034, 0.022, 0.028), F.LEG), 0.04)


def foot(g: Field) -> None:
    f = F.FOOT
    g.add(*ellipsoid(f.at(0.000, -0.006, 0.026), (0.014, 0.014, 0.011), f), 0.020)
    g.add(*ellipsoid(f.at(-0.004, -0.014, -0.026), (0.013, 0.016, 0.011), f), 0.020)
    g.add(*ellipsoid(f.at(-0.030, -0.036, 0.000), (0.036, 0.036, 0.032), f), 0.030)
    # The tendon joins the heel to the calf.
    g.add(*cone(F.LEG.at(0.72, -0.024, 0), f.at(-0.046, -0.014, 0), 0.018, 0.019), 0.035)
    g.add(*cone(f.at(0.010, -0.020, 0.002), f.at(0.122, -0.052, 0.012), 0.037, 0.020), 0.030)
    g.add(*cone(f.at(-0.020, -0.048, -0.010), f.at(0.122, -0.057, -0.032), 0.025, 0.014), 0.026)
    g.add(*cone(f.at(-0.010, -0.044, 0.004), f.at(0.130, -0.055, 0.000), 0.026, 0.014), 0.026)
    g.add(*cone(f.at(0.050, -0.042, 0.018), f.at(0.146, -0.052, 0.027), 0.025, 0.018), 0.022)
    g.add(*cone(f.at(0.146, -0.053, 0.026), f.at(0.120, -0.056, -0.034), 0.016, 0.012), 0.018)
    for a, b, r in F.TOES.values():
        g.add(*cone(f.at(*a), f.at(*b), r * 0.92, r), 0.007)
    # The arch, so the sole reads from behind.
    g.cut(*ellipsoid(f.at(0.058, -0.092, 0.030), (0.048, 0.018, 0.022), f), 0.026)


def head(g: Field) -> None:
    add = lambda part, k: g.add(*grow(part), k)  # noqa: E731
    cut = lambda part, k: g.cut(*grow(part), k)  # noqa: E731
    add(ellipsoid(v3(0, 0.010, 1.712), (0.0755, 0.095, 0.088)), 0.02)
    add(ellipsoid(v3(0, -0.026, 1.652), (0.0600, 0.066, 0.078)), 0.050)
    add(ellipsoid(v3(0, -0.060, 1.586), (0.026, 0.026, 0.024)), 0.050)
    add(cone(v3(0.010, -0.062, 1.586), v3(0.046, -0.004, 1.626), 0.014, 0.014), 0.035)
    # Brow, nose, cheek, lips.
    add(pair(cone(v3(0.016, -0.0785, 1.7050), v3(0.044, -0.0640, 1.7050), 0.0060, 0.0050), 0.010), 0.022)
    cut(ellipsoid(v3(0.032, -0.0930, 1.6880), (0.019, 0.011, 0.010)), 0.020)
    add(ellipsoid(v3(0.0315, -0.0680, 1.6850), (0.0165, 0.0125, 0.0100)), 0.008)
    add(cone(v3(0, -0.0840, 1.6950), v3(0, -0.1020, 1.6490), 0.0058, 0.0085), 0.016)
    add(ellipsoid(v3(0.0095, -0.0905, 1.6450), (0.0065, 0.0080, 0.0060)), 0.010)
    add(ellipsoid(v3(0.034, -0.0550, 1.6480), (0.018, 0.018, 0.020)), 0.028)
    add(pair(cone(v3(0.006, -0.0880, 1.6185), v3(0.020, -0.0800, 1.6165), 0.0040, 0.0026), 0.006), 0.012)
    add(pair(cone(v3(0.004, -0.0870, 1.6085), v3(0.017, -0.0800, 1.6100), 0.0050, 0.0034), 0.006), 0.012)
    # The closed eye and the mouth are thin lines.
    cut(cone(v3(0.019, -0.0800, 1.6805), v3(0.046, -0.0725, 1.6815), 0.0015, 0.0014), 0.005)
    cut(cone(v3(0, -0.0940, 1.6135), v3(0.024, -0.0820, 1.6145), 0.0016, 0.0012), 0.005)
    ear = Frame(v3(0, 0, 0), v3(0.35, 0.94, 0), v3(0.94, -0.35, 0), v3(0, 0, 1))
    add(ellipsoid(v3(0.0765, 0.012, 1.6770), (0.0150, 0.0075, 0.0300), ear), 0.010)
    cut(ellipsoid(v3(0.0850, 0.006, 1.6800), (0.0070, 0.0040, 0.0160), ear), 0.008)


def hair(g: Field) -> None:
    """A thin cap that ends at a hairline, and a small topknot."""
    fn, lo, hi = ellipsoid(v3(0, 0.014, 1.714), (0.0815, 0.0980, 0.0920))

    def cap(p: np.ndarray) -> np.ndarray:
        # The hairline runs over the forehead, dips behind the ear and ends at the nape.
        y = p[..., 1]
        line = 1.7560 - 0.150 * np.clip((y + 0.055) / 0.135, 0, 1) ** 1.6 - 0.10 * np.clip(np.abs(p[..., 0]) - 0.045, 0, None)
        return np.maximum(fn(p), (line - p[..., 2]) * 0.8).astype(np.float32)

    g.add(*grow((cap, lo, hi)), 0.005)
    g.add(*grow(ellipsoid(v3(0, 0.030, 1.8080), (0.021, 0.021, 0.013))), 0.012)
    g.add(*grow(ellipsoid(v3(0, 0.032, 1.8310), (0.0300, 0.0300, 0.0240))), 0.006)


def sculpt(step: float) -> np.ndarray:
    g = Field(step)
    for part in (torso, leg, foot, arm, hand, neck, head, hair):
        part(g)
    # The mirror rule at x = 0 keeps the seam between the halves smooth.
    return gaussian_filter(g.d, 0.0020 / step, mode=["mirror", "nearest", "nearest"])


def preview(d: np.ndarray, step: float, path: str) -> None:
    """A quick clay view from the front and the back, without Blender, with four close views."""
    from PIL import Image
    views = []
    for flip in (False, True):
        f = d[:, ::-1] if flip else d
        inside = f < 0
        hit = inside.any(1)
        j = np.maximum(inside.argmax(1), 1)
        b = np.take_along_axis(f, j[:, None], 1)[:, 0]
        a = np.take_along_axis(f, j[:, None] - 1, 1)[:, 0]
        y = (j - b / np.where(np.abs(b - a) < 1e-9, 1, b - a)) * step
        y = np.where(hit, y, 0.6)
        y = np.concatenate([y[:0:-1], y], 0)
        gx, gz = np.gradient(y, step)
        n = np.stack([-gx, np.ones_like(gx), -gz], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        s = np.clip(n @ F.unit(v3(-0.45, 0.7, 0.55)), 0, 1) * 0.85 + 0.12
        s = np.where(np.concatenate([hit[:0:-1], hit], 0), s, 0.0)
        views.append(Image.fromarray((s.T[::-1] * 255).astype(np.uint8)))
    w, h = views[0].size
    sheet = Image.new("L", (w * 2 + 860, h))
    mid = w // 2
    for i, im in enumerate(views):
        sheet.paste(im, (i * w, 0))
        for k, (x, z, half) in enumerate(((0.0, 1.70, 0.14), (0.40, 0.79, 0.14), (0.14, 0.02, 0.14))):
            c = (mid + x / step, h - (z - LO[2]) / step)
            box = [int(v) for v in (c[0] - half / step, c[1] - half / step, c[0] + half / step, c[1] + half / step)]
            tile = im.crop(box).resize((h // 3, h // 3), Image.LANCZOS)
            sheet.paste(tile, (w * 2 + i * 430, k * (h // 3)))
    sheet.save(path)


if __name__ == "__main__":
    voxel = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0025
    field = sculpt(voxel)
    np.savez(sys.argv[1], d=field, lo=LO, step=voxel)
    preview(field, voxel, sys.argv[1].replace(".npz", "_clay.png"))
    print("field", field.shape)
