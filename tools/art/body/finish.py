"""Grades the raw Blender views into the jade-ink spirit body."""
import os

import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates

import frames as F

MOON = np.array([0.80, 0.93, 1.00])
JADE = np.array([0.36, 0.86, 0.80])
DEEP = np.array([0.026, 0.052, 0.058])
SEEDS = {"front": 21, "back": 34}
FLOW = np.array([0.16, 0.50, 0.48])


def load(path: str) -> np.ndarray:
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535
    return im[..., [2, 1, 0, 3]]


def shrink(a: np.ndarray) -> np.ndarray:
    return cv2.resize(a, (F.IMG_W, F.IMG_H), interpolation=cv2.INTER_AREA)


def bones() -> list[tuple[np.ndarray, np.ndarray]]:
    """The limbs as image lines, so the qi can stream along them."""
    s = F.IMG_H / F.CAM_SPAN

    def px(p: np.ndarray, m: int) -> np.ndarray:
        return np.array([F.IMG_W / 2 + m * p[0] * s, F.IMG_H / 2 - (p[2] - F.CAM_Z) * s])

    out = []
    for m in (-1, 1):
        chain = [F.SHOULDER, F.ELBOW, F.WRIST, F.HAND.at(0.18, 0, 0)], [F.HIP, F.ANKLE, F.FOOT.at(0.2, 0, 0)]
        for c in chain:
            out += [(px(a, m), px(b, m)) for a, b in zip(c, c[1:])]
    out.append((px(F.v3(0, 0, 1.85), 1), px(F.v3(0, 0, 0.86), 1)))
    return out


def streams(seed: int) -> np.ndarray:
    """Noise that is smeared along the limbs. It looks like ink that drifts in water."""
    h, w = F.IMG_H, F.IMG_W
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    vx, vy = np.zeros((h, w), np.float32), np.zeros((h, w), np.float32)
    for a, b in bones():
        d = b - a
        t = np.clip(((xx - a[0]) * d[0] + (yy - a[1]) * d[1]) / (d @ d), 0, 1)
        k = 1 / (np.hypot(xx - a[0] - t * d[0], yy - a[1] - t * d[1]) + 6) ** 3
        u = d / np.linalg.norm(d)
        vx, vy = vx + k * u[0], vy + k * u[1]
    rng = np.random.default_rng(seed)

    def noise(s: float) -> np.ndarray:
        n = gaussian_filter(rng.normal(size=(h, w)), s)
        return (n / n.std()).astype(np.float32)

    # A slow swirl keeps the streams from being straight.
    ang = np.arctan2(vy, vx) + 0.30 * noise(34)
    ux, uy = np.cos(ang), np.sin(ang)
    src = noise(1.1) * 0.9 + noise(3.0) * 0.7
    acc = np.zeros((h, w), np.float32)
    for sign in (1, -1):
        px, py = xx.copy(), yy.copy()
        for i in range(34):
            acc += map_coordinates(src, [py, px], order=1, mode="nearest") * (1 - i / 34)
            dx = map_coordinates(ux, [py, px], order=1, mode="nearest")
            dy = map_coordinates(uy, [py, px], order=1, mode="nearest")
            px, py = px + sign * 2.2 * dx, py + sign * 2.2 * dy
    acc /= acc.std()
    veil = np.clip(noise(30) * 0.45 + 0.6, 0.12, 1)
    return np.clip(acc - 0.1, 0, 2.6) ** 1.6 * veil


def grade(lit: np.ndarray, nrm: np.ndarray, seed: int) -> np.ndarray:
    a = lit[..., 3]
    safe = np.maximum(a, 1e-3)[..., None]
    n = nrm[..., :3] / np.maximum(nrm[..., 3:], 1e-3) * 2 - 1
    n[..., 2] *= -1      # the shader camera space looks along +z
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-3)
    # Only the highlights of the glass count. The even part of the light would wash out the ink.
    grey = np.clip((lit[..., :3] / safe).mean(-1) - 0.10, 0, 0.8)
    grey = cv2.GaussianBlur(grey * a, (0, 0), 5) / np.maximum(cv2.GaussianBlur(a, (0, 0), 5), 1e-2)
    edge = np.clip(1 - np.clip(n[..., 2], 0, 1), 0, 1)
    moon = np.clip(n @ F.unit(np.array([-0.62, 0.62, 0.25])), 0, 1)
    under = np.clip(n @ F.unit(np.array([0.80, -0.15, 0.10])), 0, 1)
    thin = edge ** 4.0
    wide = edge ** 1.35
    col = DEEP * (0.75 + 0.5 * n[..., 1:2])
    col = col + grey[..., None] * 0.42 * np.array([0.55, 0.95, 0.95])
    col = col + (wide * (0.05 + 0.30 * moon ** 1.3 + 0.11 * under))[..., None] * JADE
    col = col + (thin * (0.20 + 1.25 * moon ** 1.2 + 0.45 * under))[..., None] * MOON
    s = shrink(np.concatenate([col * a[..., None], a[..., None]], -1).astype(np.float32))
    rgb, al = s[..., :3], s[..., 3]
    inner = shrink((np.clip(n[..., 2], 0, 1) ** 1.5 * a).astype(np.float32))
    rgb = rgb + (streams(seed) * inner * 0.060)[..., None] * FLOW
    # The moonlight bleeds a little past the edge. It also lifts the figure off a dark page.
    glow = np.stack([gaussian_filter(rgb[..., i], 5) * 0.55 + gaussian_filter(rgb[..., i], 14) * 0.45 for i in range(3)], -1)
    halo = np.clip(gaussian_filter(al, 9), 0, 1) * (1 - al)
    out_a = np.clip(al * 0.965 + halo * 0.16, 0, 1)
    rgb = rgb + glow * (0.35 + 0.65 * (1 - al))[..., None] + (halo * 0.045)[..., None] * JADE
    fade = np.clip(np.minimum.reduce([*np.meshgrid(np.minimum(np.arange(F.IMG_W), np.arange(F.IMG_W)[::-1]),
                                                   np.minimum(np.arange(F.IMG_H), np.arange(F.IMG_H)[::-1]))]) / 14, 0, 1)
    out_a, rgb = np.maximum(out_a, rgb.max(-1)) * fade, rgb * fade[..., None]
    straight = np.clip(rgb / np.maximum(out_a, 1e-3)[..., None], 0, 1)
    return np.concatenate([straight, np.clip(out_a, 0, 1)[..., None]], -1)


def run(work: str, out: str) -> None:
    os.makedirs(out, exist_ok=True)
    for i, side in enumerate(("front", "back")):
        im = grade(load(os.path.join(work, f"lit_{side}.png")), load(os.path.join(work, f"normal_{side}.png")), SEEDS[side])
        pic = Image.fromarray((im * 255 + 0.5).astype(np.uint8), "RGBA")
        pic.save(os.path.join(out, f"body_{side}.webp"), quality=92, method=6, alpha_quality=100)
        print(side, os.path.getsize(os.path.join(out, f"body_{side}.webp")) // 1024, "kB")
