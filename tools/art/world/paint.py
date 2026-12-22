"""Shared brush kit for the world art. It paints with numpy and OpenCV, and wraps at the borders on request."""
import os
from typing import Sequence

import cv2
import numpy as np
from numpy.typing import NDArray

Arr = NDArray[np.float32]
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
OUT = os.path.join(ROOT, "public", "art")
BUILD = os.path.join(ROOT, "build", "world")


def smooth(a: float, b: float, x: Arr) -> Arr:
    t = np.clip((x - a) / (b - a), 0, 1)
    return (t * t * (3 - 2 * t)).astype(np.float32)


def noise(h: int, w: int, size: float, seed: int, octaves: int = 4, rough: float = 0.5,
          stretch: tuple[float, float] = (1.0, 1.0), ridged: bool = False) -> Arr:
    """Periodic noise with mean 0 and deviation 1. The filter runs in frequency space, so the borders always match."""
    rng = np.random.default_rng(seed)
    fy = np.fft.fftfreq(h)[:, None] * stretch[1]
    fx = np.fft.rfftfreq(w)[None, :] * stretch[0]
    r2 = fx * fx + fy * fy
    out = np.zeros((h, w), np.float32)
    for o in range(octaves):
        s = size / 2 ** o / 3.0
        spec = np.fft.rfft2(rng.normal(size=(h, w)))
        # A band filter removes the very low waves. Those waves are what the eye sees as a repeat.
        band = np.exp(-2 * (np.pi * s) ** 2 * r2) - np.exp(-2 * (np.pi * s * 2.6) ** 2 * r2)
        n = np.fft.irfft2(spec * band, s=(h, w))
        n = n / (n.std() + 1e-9)
        if ridged:
            n = 1 - np.abs(n) * 1.3
        out += (n * rough ** o).astype(np.float32)
    return (out - out.mean()) / (out.std() + 1e-9)


def stamps(seed: int, count: int = 16, length: int = 192, width: int = 48, dry: float = 0.5) -> list[Arr]:
    """Masks of single brush strokes with split bristles, a round start and a dry end."""
    rng = np.random.default_rng(seed)
    out = []
    u = np.linspace(0, 1, length, dtype=np.float32)[None, :]
    v = np.linspace(-1, 1, width, dtype=np.float32)[:, None]
    for _ in range(count):
        hair = cv2.GaussianBlur(rng.normal(size=(width, 1)).astype(np.float32), (1, 5), 0.9)
        hair = hair / (hair.std() + 1e-6)
        streak = cv2.GaussianBlur(rng.normal(size=(width, length)).astype(np.float32), (0, 0), sigmaX=length / 9, sigmaY=0.8)
        streak = streak / (streak.std() + 1e-6)
        bristle = 0.62 * hair + 0.6 * streak
        wob = 0.12 * np.sin(u * rng.uniform(2, 6) + rng.uniform(0, 6))
        half = (0.55 + 0.4 * np.sin(np.pi * np.clip(u, 0, 1) ** rng.uniform(0.5, 0.9))) * (0.9 + 0.1 * rng.random())
        body = smooth(1.0, 0.72, np.abs(v - wob) / half)
        ends = smooth(0.0, 0.07, u + 0.03 * bristle) * smooth(1.0, 0.8, u - 0.09 * bristle)
        hold = smooth(-1.6 + 2.0 * dry, 0.2 + 1.0 * dry, bristle + 1.4 * (1 - dry * u * 1.4))
        out.append(np.clip(body * ends * hold, 0, 1).astype(np.float32))
    return out


class Canvas:
    """A float picture. With wrap on, a stroke that leaves one side comes back on the other side."""

    def __init__(self, base: Arr, wrap: bool = True) -> None:
        self.px = base.astype(np.float32).copy()
        self.h, self.w = base.shape[:2]
        self.wrap = wrap

    def put(self, mask: Arr, x0: int, y0: int, colour: Sequence[float]) -> None:
        mh, mw = mask.shape
        c = np.asarray(colour, np.float32)
        shifts_x = (-self.w, 0, self.w) if self.wrap else (0,)
        shifts_y = (-self.h, 0, self.h) if self.wrap else (0,)
        for sy in shifts_y:
            ay, by = max(0, y0 + sy), min(self.h, y0 + sy + mh)
            if ay >= by:
                continue
            for sx in shifts_x:
                ax, bx = max(0, x0 + sx), min(self.w, x0 + sx + mw)
                if ax >= bx:
                    continue
                m = mask[ay - y0 - sy:by - y0 - sy, ax - x0 - sx:bx - x0 - sx, None]
                area = self.px[ay:by, ax:bx]
                area += (c - area) * m

    def stroke(self, stamp: Arr, x: float, y: float, length: float, width: float, angle: float,
               colour: Sequence[float], alpha: float) -> None:
        sh, sw = stamp.shape
        # A small stroke needs a small stamp, or the bristles turn into noise.
        while sw > length * 2.2 and sw > 24:
            stamp = cv2.resize(stamp, (sw // 2, max(4, sh // 2)), interpolation=cv2.INTER_AREA)
            sh, sw = stamp.shape
        ca, sa = np.cos(angle), np.sin(angle)
        ex = (abs(ca) * length + abs(sa) * width) / 2 + 2
        ey = (abs(sa) * length + abs(ca) * width) / 2 + 2
        x0, y0 = int(np.floor(x - ex)), int(np.floor(y - ey))
        pw, ph = int(2 * ex) + 2, int(2 * ey) + 2
        kx, ky = sw / length, sh / width
        m = np.array([[ca * kx, sa * kx, sw / 2 - (ca * (x - x0) + sa * (y - y0)) * kx],
                      [-sa * ky, ca * ky, sh / 2 - (-sa * (x - x0) + ca * (y - y0)) * ky]], np.float32)
        patch = cv2.warpAffine(stamp, m, (pw, ph), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
        self.put(patch * alpha, x0, y0, colour)

    def poly(self, pts: NDArray, colour: Sequence[float], alpha: float = 1.0, blur: float = 0.0) -> None:
        """A filled shape with soft pixel edges."""
        pad = int(blur * 3) + 3
        lo = np.floor(pts.min(0)).astype(int) - pad
        size = np.ceil(pts.max(0)).astype(int) + pad - lo
        m = np.zeros((size[1], size[0]), np.uint8)
        cv2.fillPoly(m, [np.round((pts - lo) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        f = m.astype(np.float32) / 255
        if blur > 0:
            f = cv2.GaussianBlur(f, (0, 0), blur)
        self.put(f * alpha, int(lo[0]), int(lo[1]), colour)


def paint_over(cv: Canvas, ref: Arr, angle: Arr, st: list[Arr], count: int, length: tuple[float, float],
               aspect: tuple[float, float], alpha: tuple[float, float], jitter: float, seed: int,
               where: Arr | None = None, spin: float = 0.25) -> None:
    """Covers the canvas with strokes. Each stroke takes one colour from the reference, as a painter does."""
    rng = np.random.default_rng(seed)
    h, w = ref.shape[:2]
    xs, ys = rng.random(count) * w, rng.random(count) * h
    for x, y in zip(xs, ys):
        iy, ix = int(y) % h, int(x) % w
        if where is not None and rng.random() > where[iy, ix]:
            continue
        ln = rng.uniform(*length)
        c = ref[iy, ix] * (1 + rng.normal() * jitter)
        cv.stroke(st[rng.integers(len(st))], x, y, ln, ln * rng.uniform(*aspect),
                  float(angle[iy, ix]) + rng.normal() * spin, c, rng.uniform(*alpha))


def scatter(size: float, gap: float, seed: int, tries: int = 24) -> NDArray:
    """Evenly spread random points on a wrapped square."""
    rng = np.random.default_rng(seed)
    pts: list[NDArray] = []
    cells = int((size / gap) ** 2 * tries)
    for p in rng.random((cells, 2)) * size:
        if pts:
            d = np.abs(np.asarray(pts) - p)
            d = np.minimum(d, size - d)
            if (d ** 2).sum(1).min() < gap * gap:
                continue
        pts.append(p)
    return np.asarray(pts)


def lum(rgb: Arr) -> Arr:
    return rgb @ np.array([0.299, 0.587, 0.114], np.float32)
