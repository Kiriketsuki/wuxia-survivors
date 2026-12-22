"""Turns the raw passes of a figure into toon tones, ink lines and moon light. Straight alpha."""
from __future__ import annotations

import cv2
import numpy as np

INK = np.array([13, 15, 24]) / 255
MOON = np.array([206, 226, 240]) / 255
SHADE = np.array([0.52, 0.56, 0.74])  # Cold shadows sit well on the night ground.


def disc(r: int) -> np.ndarray:
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def shift(a: np.ndarray, dx: int, dy: int, fill: float) -> np.ndarray:
    """The value that lies dx to the right and dy up on the screen."""
    out = np.full_like(a, fill)
    h, w = a.shape
    y0, y1, x0, x1 = max(0, dy), min(h, h + dy), max(0, -dx), min(w, w - dx)
    out[y0:y1, x0:x1] = a[y0 - dy:y1 - dy, x0 + dx:x1 + dx]
    return out


def ink(px: np.ndarray, sup: int, line: float = 1.0) -> np.ndarray:
    """px has colour, part id, depth, kind, light and cover. The result has the small frame size."""
    px = px.astype(np.float32)
    a = px[..., 7] > 0.5
    kind = np.where(a, px[..., 5], 0)
    mist = a & (kind > 1.5)
    body = a & ~mist
    flat = body & (kind > 0.5)
    base = px[..., :3]
    pid = np.where(body, np.round(px[..., 3]), 0).astype(np.float32)
    dep = np.where(body, px[..., 4], 99).astype(np.float32)
    lit = cv2.medianBlur(px[..., 6].astype(np.float32), 5)
    tone = np.where(lit[..., None] < 0.3, SHADE, np.where(lit[..., None] > 0.93, 1.13, 1.0))
    col = np.where((flat | mist)[..., None], base, np.clip(base * tone, 0, 1))

    # Lines between parts are thin. The part that is nearer keeps its full shape.
    inner = np.zeros(a.shape, bool)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        q, e = shift(pid, dx, dy, 0), shift(dep, dx, dy, 99)
        inner |= body & (q > 0) & (((q != pid) & (e < dep - 0.012)) | (e < dep - 0.16))
    r = max(1, round(sup * 0.42 * line))
    inner = cv2.dilate(inner.astype(np.uint8), disc(r)).astype(bool) & body & ~flat
    col = np.where(inner[..., None], base * 0.16 + INK * 0.7, col)

    # The moon stands high on the left behind the figure, so upper edges catch it.
    d = max(2, round(sup * 1.9 * line))
    far = shift(dep, -round(d * 0.35), d, 99)
    rim = body & ~flat & ~inner & (far > dep + 0.5)
    k = np.where(far > 90, 0.72, 0.34)[..., None]
    col = np.where(rim[..., None], col * (1 - k) + MOON * k, col)

    outer = cv2.dilate(body.astype(np.uint8), disc(max(2, round(sup * 1.7 * line)))).astype(bool)
    col = np.where((outer & ~body)[..., None], INK, col)
    al = outer.astype(float)

    if mist.any():
        m = cv2.GaussianBlur(mist.astype(np.float32), (0, 0), sup * 4.5)
        mc = cv2.GaussianBlur((base * mist[..., None]).astype(np.float32), (0, 0), sup * 4.0)
        mc = mc / np.maximum(cv2.GaussianBlur(mist.astype(np.float32), (0, 0), sup * 4.0), 1e-3)[..., None]
        ma = np.clip(m * 1.1, 0, 1) ** 1.4 * 0.8 * (1 - al)
        col = np.where((~outer & (m > 0.004))[..., None], mc, col)
        al = al + ma
    if flat.any():  # Eyes and poison give a small glow.
        g = cv2.GaussianBlur(flat.astype(np.float32), (0, 0), sup * 1.7) * 0.9
        gc = cv2.GaussianBlur((base * flat[..., None]).astype(np.float32), (0, 0), sup * 1.7)
        gc = gc / np.maximum(gc.max(-1, keepdims=True), 1e-4)
        g = np.where(flat, 0, np.clip(g * 1.1, 0, 0.6))[..., None]
        na = al[..., None] + g * (1 - al[..., None])
        col = np.where(na > 1e-4, (gc * g + col * al[..., None] * (1 - g)) / np.maximum(na, 1e-4), col)
        al = na[..., 0]

    pre = np.dstack([col * al[..., None], al]).astype(np.float32)
    h, w = al.shape[0] // sup, al.shape[1] // sup
    small = pre.reshape(h, sup, w, sup, 4).mean((1, 3))
    out = np.zeros_like(small)
    out[..., 3] = small[..., 3]
    out[..., :3] = small[..., :3] / np.maximum(small[..., 3:], 1e-4)
    out[..., :3] = np.where(small[..., 3:] < 1e-3, INK, out[..., :3])  # Dark hidden pixels stop pale fringes.
    return np.clip(out, 0, 1)
