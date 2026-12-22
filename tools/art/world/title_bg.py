"""Paints the far layer of the title: night sky, moon, ink mountains and mist. It writes public/art/title.webp."""
import os
import sys

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paint import BUILD, OUT, Arr, Canvas, noise, smooth, stamps

W, H = 1080, 2340
Q = 2  # Paint at double size.
MOON = (628, 905, 318)  # x, y and radius in final pixels.


def nz(size: float, seed: int, octaves: int = 4, rough: float = 0.5, stretch: tuple[float, float] = (1, 1), ridged: bool = False) -> Arr:
    """Noise on the big canvas. Size is in final pixels. Wide noise is made small first, to save memory."""
    d = 4 if size > 60 else 2 if size > 20 else 1
    n = noise(H * Q // d, W * Q // d, size * Q / d, seed, octaves, rough, stretch, ridged)
    return cv2.resize(n, (W * Q, H * Q), interpolation=cv2.INTER_CUBIC) if d > 1 else n


def grid() -> tuple[Arr, Arr]:
    y, x = np.mgrid[0:H * Q, 0:W * Q].astype(np.float32) / Q
    return x, y


def curve(y: Arr, stops: list[tuple[float, tuple[float, float, float]]]) -> Arr:
    ys = [s[0] for s in stops]
    return np.stack([np.interp(y, ys, [s[1][c] for s in stops]) for c in range(3)], -1).astype(np.float32)


def sky(x: Arr, y: Arr) -> Arr:
    img = curve(y[:, 0], [(0, (13, 19, 23)), (420, (19, 28, 32)), (800, (38, 53, 57)), (1150, (56, 74, 76)), (1500, (48, 65, 67)),
                          (1900, (27, 38, 41)), (2340, (12, 18, 21))])[:, None, :] * np.ones((1, W * Q, 1), np.float32)
    mx, my, mr = MOON
    d = np.hypot(x - mx, y - my)
    warp = nz(260, 1, 4, stretch=(2.6, 0.75))
    halo = np.exp(-np.clip(d - mr, 0, None) / 130) * 0.74 + np.exp(-np.clip(d - mr, 0, None) / 420) * 0.36
    img += (np.array([112, 134, 128], np.float32) - img) * np.clip(halo * (0.82 + 0.13 * warp), 0, 1)[..., None]
    cloud = smooth(0.15, 1.9, warp + 0.3 * nz(90, 2, 3, stretch=(2.6, 0.7)))
    img *= (1 + 0.24 * (cloud - 0.35) * smooth(150, 700, y))[..., None]
    return img


def moon(img: Arr, x: Arr, y: Arr) -> Arr:
    mx, my, mr = MOON
    d = np.hypot(x - mx, y - my)
    edge = d
    disc = smooth(mr + 1.6, mr - 2.2, edge)
    seas = smooth(-0.1, 1.5, nz(230, 17, 6, 0.55) + 0.5 * (mx - x) / mr + 0.35 * (my - y) / mr)
    wash = nz(120, 5, 4)
    limb = np.clip(d / mr, 0, 1) ** 5
    tone = 1 - 0.1 * seas - 0.012 * wash - 0.12 * limb
    face = np.array([236, 239, 222], np.float32) * tone[..., None]
    face = face + (np.array([176, 196, 188], np.float32) - face) * (0.42 * seas)[..., None]
    # The lower part sinks into the haze.
    sink = smooth(my + mr * 0.1, my + mr * 1.05, y) * 0.62
    face = face + (img * 1.55 - face) * sink[..., None]
    return img + (face - img) * disc[..., None]


def ridge(peaks: list[tuple[float, float, float, float]], seed: int, rough: float, floor: float) -> Arr:
    """The top line of one range, as one y value per column. Each peak is (x, top y, half width, sharpness)."""
    x = np.arange(W * Q, dtype=np.float32) / Q
    n0, n1, n2 = (noise(8, W * Q, s * Q, seed + i, o, g)[0] for i, (s, o, g) in enumerate(((240, 2, 0.5), (95, 6, 0.6), (24, 5, 0.6))))
    r = np.random.default_rng(seed)
    top = np.full(W * Q, floor, np.float32)

    def pillar(px: float, py: float, w: float, p: float) -> None:
        nonlocal top
        lean = r.uniform(0.72, 1.35)  # One wall is steeper than the other.
        d = x - px + n0 * w * 0.12 + n1 * w * 0.12
        u = np.abs(d) / (w * np.where(d > 0, lean, 1 / lean))
        steps = 0.035 * np.sin(u * 13 + px) * np.clip(u * 3, 0, 1)
        body = 1 - 0.2 * np.minimum(u, 1) - 0.8 * np.clip(u, 0, 1) ** p + steps
        top = np.minimum(top, np.where(u < 1.15, floor - (floor - py) * np.clip(body, 0, 1.02), floor))

    for px, py, w, p in peaks:
        pillar(px, py, w, p)
        for _ in range(3):  # Smaller shoulders lean on each great pillar.
            q = r.choice([-1, 1]) * r.uniform(0.45, 1.05) * w
            pillar(px + q, py + (floor - py) * r.uniform(0.14, 0.5), w * r.uniform(0.3, 0.52), p * 1.2)
    k = np.clip((floor - top) / 160, 0, 1)
    return top + (n1 * 8 + n2 * 5) * rough * (0.25 + k)


def range_layer(cv: Canvas, x: Arr, y: Arr, top: Arr, colour: tuple, fade: float, seed: int, strokes: int, dark: float, lit: float,
                trees: int, scale: float) -> None:
    """Ink is strong at the crest and dissolves into mist below. Then come the texture strokes and small trees."""
    r = np.random.default_rng(seed)
    depth = y - top[None, :]
    mist = nz(210, seed + 2, 5, stretch=(2.2, 0.7))
    body = smooth(-0.8, 0.9, depth)
    left = 1 - smooth(fade * 0.25, fade * 1.3, depth + mist * fade * 0.17)
    wash = nz(120, seed + 3, 5, stretch=(0.6, 1.8))
    c = np.array(colour, np.float32) * (1 + 0.1 * wash)[..., None]
    a = body * left * np.clip((top.max() - top) / 150, 0, 1)[None, :]
    cv.px += (c - cv.px) * a[..., None]
    st = stamps(seed, 14, dry=0.75)
    slope = np.gradient(cv2.GaussianBlur(top[None], (0, 0), 14 * Q)[0]) 
    mx, my, _ = MOON
    for _ in range(strokes):
        ix = int(r.integers(0, W * Q))
        dy = fade * r.random() ** 1.5 * 0.95
        px, py = ix / Q, top[ix] + dy + 3
        if py >= H - 1:
            continue
        keep = a[int(py * Q), ix]
        if keep < 0.12 or r.random() > keep + 0.15:
            continue
        s = float(np.clip(slope[ix], -2.6, 2.6))
        side = np.sign(s) if abs(s) > 0.12 else r.choice([-1, 1])
        ang = np.pi / 2 - side * r.uniform(0.0, 0.3) + r.normal() * 0.09
        ln = r.uniform(22, 74) * scale
        # The side of a rock that turns to the moon takes a pale stroke, the other side a dark one.
        toward = (mx - px) * s < 0
        bright = r.random() < (0.42 if toward else 0.08)
        col = np.array(colour, np.float32) * (1 + lit * r.uniform(0.5, 1) if bright else 1 - dark * r.uniform(0.4, 1))
        cv.stroke(st[r.integers(14)], px * Q, py * Q, ln * Q, ln * r.uniform(0.12, 0.26) * Q, ang, col, keep * r.uniform(0.35, 0.85))
    # A broken brush line runs along the crest.
    for ix in range(0, W * Q, int(9 * Q * scale)):
        if r.random() < 0.3 or top[ix] > top.max() - 70:
            continue
        j = min(W * Q - 1, ix + 12)
        ang = np.arctan2((top[j] - top[ix]) * Q, j - ix + 1e-3)
        cv.stroke(st[r.integers(14)], ix, (top[ix] + 1.5) * Q, 26 * scale * Q, r.uniform(2, 5) * scale * Q, ang,
                  np.array(colour) * (1 - dark), r.uniform(0.3, 0.9))
    flat = np.nonzero((np.abs(slope) < 0.9) & (top < top.max() - 120))[0]
    for _ in range(trees if len(flat) else 0):
        # A small pine is a short trunk and a few flat dabs of ink that lean one way.
        q = int(flat[r.integers(len(flat))])
        h, py, bend = r.uniform(9, 24) * scale, top[q] + 3, r.normal() * 0.25
        cv.stroke(st[r.integers(14)], q + bend * h * 0.5 * Q, (py - h * 0.45) * Q, h * Q, 1.8 * scale * Q, np.pi / 2 + bend, np.array(colour) * 0.4, 0.85)
        for m in range(int(r.integers(3, 6))):
            t = r.uniform(0.45, 1.08)
            wd = (1.25 - 0.75 * t) * h * r.uniform(0.5, 0.95)
            cv.stroke(st[r.integers(14)], q + (bend * h * t * 1.1 + r.normal() * h * 0.16) * Q, (py - h * t) * Q, wd * Q, wd * 0.34 * Q,
                      r.normal() * 0.22, np.array(colour) * 0.42, 0.85)


def mist(cv: Canvas, y: Arr, at: float, tall: float, seed: int, colour: tuple, amount: float) -> None:
    """A band of cloud with a soft body and thin trailing threads."""
    n = nz(330, seed, 5, 0.5, stretch=(2.8, 0.6))
    path = 40 * nz(500, seed + 9, 2, stretch=(1.4, 1))
    band = np.exp(-(((y - at + path) / tall) ** 2))
    a = band * smooth(-1.0, 1.7, n) * amount
    cv.px += (np.array(colour, np.float32) - cv.px) * a[..., None]


def threads(cv: Canvas, at: float, tall: float, seed: int, colour: tuple, count: int, alpha: float) -> None:
    r = np.random.default_rng(seed)
    st = stamps(seed, 10, length=320, width=40, dry=0.45)
    for _ in range(count):
        ln = r.uniform(120, 420)
        cv.stroke(st[r.integers(10)], r.uniform(-60, W + 60) * Q, (at + r.normal() * tall) * Q, ln * Q, r.uniform(5, 20) * Q, r.normal() * 0.05, colour,
                  alpha * r.uniform(0.3, 1))


def pagoda(cv: Canvas, x: float, y: float, s: float, col: tuple) -> None:
    c = np.array(col, np.float32)
    for i in range(5):
        w = s * (1.0 - 0.13 * i)
        yy = y - i * s * 0.62
        body = np.array([(-w * 0.34, 0), (w * 0.34, 0), (w * 0.32, -s * 0.5), (-w * 0.32, -s * 0.5)])
        roof = np.array([(-w * 0.72, -s * 0.36), (-w * 0.5, -s * 0.46), (-w * 0.22, -s * 0.62), (w * 0.22, -s * 0.62), (w * 0.5, -s * 0.46), (w * 0.72, -s * 0.36), (w * 0.4, -s * 0.4), (-w * 0.4, -s * 0.4)])
        for p in (body, roof):
            cv.poly((p + (x, yy)) * Q, c, 0.95)
    cv.poly((np.array([(-1.2, 0), (1.2, 0), (0.3, -s * 1.1), (-0.3, -s * 1.1)]) + (x, y - s * 3.05)) * Q, c, 0.95)


def crane(cv: Canvas, x: float, y: float, s: float, tilt: float, lift: float, col: tuple) -> None:
    """A flying crane from the side, a few brush marks."""
    t = np.linspace(0, 1, 16)

    def limb(pts: list[tuple[float, float]], w: Arr) -> None:
        p = np.array(pts, float)
        k = np.linspace(0, 1, len(p))
        c = np.stack([np.interp(t, k, p[:, i]) for i in (0, 1)], 1)
        c = cv2.GaussianBlur(c.astype(np.float32), (1, 5), 1.4, borderType=cv2.BORDER_REPLICATE)
        d = np.gradient(c, axis=0)
        n = np.stack([-d[:, 1], d[:, 0]], 1) / (np.linalg.norm(d, axis=1, keepdims=True) + 1e-6)
        shape = np.concatenate([c + n * w[:, None] / 2, (c - n * w[:, None] / 2)[::-1]]) * s
        ca, sa = np.cos(tilt), np.sin(tilt)
        cv.poly((shape @ np.array([[ca, sa], [-sa, ca]]) + (x, y)) * Q, col, 0.92)

    limb([(-0.5, 0.05), (0, 0), (0.28, -0.03), (0.55, -0.16), (0.78, -0.14)], 0.13 * np.sin(np.pi * np.clip(t * 0.7 + 0.18, 0, 1)) ** 3 + 0.025)
    limb([(-0.35, 0.03), (-0.65, 0.09), (-1.0, 0.13)], 0.03 * (1 - t) + 0.012)
    for side in (1, 0.72):
        limb([(0.05, 0), (-0.05 * side, -0.32 * lift * side), (-0.32, -0.62 * lift * side), (-0.72 * side, -0.72 * lift * side)], 0.24 * (1 - t) ** 0.7 * side + 0.02)


def main() -> None:
    x, y = grid()
    img = moon(sky(x, y), x, y)
    cv = Canvas(img, wrap=False)
    threads(cv, 610, 60, 70, (92, 112, 110), 9, 0.14)
    far = ridge([(60, 1035, 95, 3.0), (235, 1130, 70, 2.6), (420, 1195, 74, 2.2), (590, 1240, 80, 2.0), (775, 1205, 80, 2.4), (930, 1090, 72, 3.0), (1050, 985, 90, 3.2)], 201, 0.8, 1430)
    range_layer(cv, x, y, far, (90, 111, 110), 230, 210, 1700, 0.18, 0.2, 14, 0.6)
    mist(cv, y, 1345, 95, 220, (122, 142, 137), 0.62)
    mid = ridge([(-10, 800, 118, 3.6), (128, 965, 58, 3.4), (228, 1165, 50, 3.0), (345, 1330, 70, 2.4), (835, 1290, 62, 2.6), (925, 1085, 50, 3.6), (1022, 850, 74, 4.0), (1100, 760, 70, 3.6)], 301, 1.0, 1660)
    range_layer(cv, x, y, mid, (56, 75, 77), 400, 310, 4200, 0.42, 0.45, 34, 0.95)
    pagoda(cv, 925, float(mid[922 * Q]) + 5, 15, (30, 42, 45))
    mist(cv, y, 1530, 120, 320, (108, 128, 124), 0.8)
    threads(cv, 1480, 46, 71, (126, 146, 141), 12, 0.2)
    near = ridge([(30, 1330, 130, 3.0), (225, 1560, 90, 2.4), (890, 1560, 85, 2.6), (1000, 1330, 74, 3.4), (1110, 1230, 90, 3.0)], 401, 1.1, 1920)
    range_layer(cv, x, y, near, (31, 44, 47), 430, 410, 3400, 0.45, 0.55, 40, 1.3)
    mist(cv, y, 1700, 130, 430, (84, 104, 102), 0.75)
    mist(cv, y, 1830, 120, 420, (66, 84, 84), 0.8)
    low = ridge([(120, 1850, 150, 2.2), (420, 2010, 150, 2.0), (760, 1990, 160, 2.0), (1000, 1790, 150, 2.4)], 501, 1.2, 2230)
    range_layer(cv, x, y, low, (20, 29, 32), 400, 510, 1700, 0.4, 0.35, 26, 1.6)
    mist(cv, y, 2090, 150, 520, (34, 46, 48), 0.7)
    for cx, cy, s, tilt, lift in ((770, 760, 34, -0.2, 1.0), (838, 716, 27, -0.25, 0.55), (706, 706, 23, -0.15, 1.15), (900, 780, 20, -0.2, 0.8)):
        crane(cv, cx, cy, s, tilt, lift, (44, 58, 60))
    img = cv.px
    # Paper grain and wide wash marks hold the picture together.
    off = 1 - 0.8 * smooth(MOON[2] + 4, MOON[2] - 4, np.hypot(x - MOON[0], y - MOON[1]))
    img *= (1 + off * (0.014 * nz(3, 90, 2) + 0.028 * nz(34, 91, 4, stretch=(1.6, 0.8))))[..., None]
    img *= (1 - 0.34 * smooth(0.55, 1.05, np.hypot((x - W / 2) / W * 1.1, (y - 1000) / H * 1.15)))[..., None]
    out = cv2.resize(img, (W, H), interpolation=cv2.INTER_AREA)
    # A little noise hides the steps in the dark sky.
    out += np.random.default_rng(1).normal(size=(H, W, 1)) * 0.9
    u8 = np.clip(out, 0, 255).astype(np.uint8)
    Image.fromarray(u8).save(os.path.join(OUT, "title.webp"), quality=93, method=6)
    Image.fromarray(u8).save(os.path.join(BUILD, "title_bg.png"))
    print("title", os.path.getsize(os.path.join(OUT, "title.webp")) // 1024, "KB")


if __name__ == "__main__":
    main()
