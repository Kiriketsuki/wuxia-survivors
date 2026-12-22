"""Paints the three seamless ground tiles.

  python tools/art/world/ground.py [bamboo snow ruins]

It writes public/art/ground_<id>.webp and a 3x3 preview to build/world/.
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paint import BUILD, OUT, Arr, Canvas, lum, noise, paint_over, scatter, smooth, stamps

S = 2048  # Paint at double size. The box filter at the end keeps the borders exact.
U = S / 16  # Pixels for one world unit.
NDArrayInt = np.ndarray


def rgb(*c: float) -> Arr:
    return np.array(c, np.float32)


def mix(a: Arr, b: Arr, t: Arr) -> Arr:
    return a + (b - a) * t[..., None]


def blur(a: Arr, s: float) -> Arr:
    k = int(s * 3) + 2
    return cv2.GaussianBlur(cv2.copyMakeBorder(a, k, k, k, k, cv2.BORDER_WRAP), (0, 0), s)[k:-k, k:-k]


def light(height: Arr, k: float) -> Arr:
    """Faint moonlight from the upper left on a height map."""
    dx = np.roll(height, -1, 1) - np.roll(height, 1, 1)
    dy = np.roll(height, -1, 0) - np.roll(height, 1, 0)
    return np.tanh((dx + dy) * k).astype(np.float32)


def slope(a: Arr) -> tuple[Arr, Arr]:
    """Wrapped slope down the rows and along the columns."""
    return (np.roll(a, -1, 0) - np.roll(a, 1, 0)) / 2, (np.roll(a, -1, 1) - np.roll(a, 1, 1)) / 2


def along(gy: Arr, gx: Arr) -> Arr:
    """The angle that follows an edge."""
    return np.arctan2(gx, -gy).astype(np.float32)


def cells(gap: float, seed: int, wobble: float) -> tuple[Arr, NDArrayInt, int]:
    """Irregular paving cells: the distance to the cell border in units, the cell id, and the cell count."""
    pts = scatter(16, gap, seed)
    tree = cKDTree(pts, boxsize=16)
    y, x = np.mgrid[0:S, 0:S].astype(np.float32) / U
    x = (x + noise(S, S, U * 0.8, seed + 1, 3) * wobble) % 16
    y = (y + noise(S, S, U * 0.8, seed + 2, 3) * wobble) % 16
    d, i = tree.query(np.stack([x, y], -1).reshape(-1, 2), k=2, workers=4)
    a, b = pts[i[:, 0]], pts[i[:, 1]]
    span = np.abs(a - b)
    span = np.sqrt((np.minimum(span, 16 - span) ** 2).sum(1))
    edge = (d[:, 1] ** 2 - d[:, 0] ** 2) / (2 * span)
    return edge.reshape(S, S).astype(np.float32), i[:, 0].reshape(S, S), len(pts)





def leaf(cv: Canvas, x: float, y: float, ln: float, wd: float, ang: float, bend: float, col: Arr, a: float) -> None:
    t = np.linspace(0, 1, 14)
    half = wd * np.sin(np.pi * t ** 0.55) ** 1.25 / 2
    px, py = t * ln, bend * ln * np.sin(np.pi * t)
    top = np.stack([px, py - half], 1)
    bot = np.stack([px, py + half], 1)[::-1]
    ca, sa = np.cos(ang), np.sin(ang)
    rot = np.array([[ca, sa], [-sa, ca]])
    both = np.concatenate([top, bot]) @ rot + (x, y)
    cv.poly(both + (4, 5), rgb(18, 22, 22), a * 0.5, 3)
    cv.poly(both, col, a)
    # The lit half gives the leaf a fold.
    mid = np.stack([px, py], 1)
    cv.poly(np.concatenate([top, mid[::-1]]) @ rot + (x, y), col * 1.16, a * 0.8)


def crack(cv: Canvas, rng: np.random.Generator, x: float, y: float, ang: float, ln: float, wd: float, col: Arr, a: float) -> None:
    pts = [np.array([x, y])]
    n = max(4, int(ln / 14))
    for _ in range(n):
        ang += rng.normal() * 0.42
        pts.append(pts[-1] + np.array([np.cos(ang), np.sin(ang)]) * ln / n)
    p = np.asarray(pts)
    d = np.gradient(p, axis=0)
    nrm = np.stack([-d[:, 1], d[:, 0]], 1)
    nrm = nrm / (np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-6)
    w = wd * np.linspace(1, 0.15, len(p))[:, None] * rng.uniform(0.6, 1.2, (len(p), 1)) / 2
    cv.poly(np.concatenate([p + nrm * w, (p - nrm * w)[::-1]]), col, a)
    if ln > 90 and rng.random() < 0.7:
        k = int(rng.integers(1, len(p) - 1))
        crack(cv, rng, *p[k], ang + rng.choice([-1, 1]) * rng.uniform(0.5, 1.1), ln * 0.5, wd * 0.6, col, a)


def finish(cv: Canvas, name: str, mean: float, dev: float, tint: Arr) -> None:
    """Sets the brightness, removes wide bright or dark areas, and saves the tile."""
    img = cv.px
    # Each colour channel gets this step, so no corner of the tile is greener or redder than the rest.
    wide = np.stack([blur(img[..., c], S / 13) for c in range(3)], -1)
    img = img * (1 - 0.85 * (wide - wide.mean((0, 1))) / wide)
    img = img * tint
    img = cv2.resize(img, (S // 2, S // 2), interpolation=cv2.INTER_AREA)
    l = lum(img)
    k = min(1.0, dev / l.std())
    new = mean + (l - l.mean()) * k
    # Compress the bright end. Nothing on the ground may look like a pickup or an effect.
    top = mean + 2.4 * dev
    new = np.where(new > top, top + (new - top) * 0.35, new)
    img = np.clip(img * (new / np.maximum(l, 1))[..., None], 0, 255)
    u8 = img.astype(np.uint8)
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(BUILD, exist_ok=True)
    path = os.path.join(OUT, f"ground_{name}.webp")
    Image.fromarray(u8).save(path, quality=95, method=6)
    back = np.asarray(Image.open(path).convert("RGB"))
    # The seam must be a normal row. This gives its rank among all rows and columns of the tile.
    jump = [np.abs(img - np.roll(img, 1, k)).mean((1 - k, 2)) for k in (0, 1)]
    rank = [float((j < j[0]).mean()) for j in jump]
    raw_seam = np.abs(img[:, 0] - img[:, -1]).mean(), np.abs(img[0] - img[-1]).mean()
    seam = np.abs(back[:, 0].astype(int) - back[:, -1]).mean(), np.abs(back[0].astype(int) - back[-1]).mean()
    step = np.abs(np.diff(back.astype(int), axis=1)).mean()
    print(name, "mean", lum(back.astype(np.float32)).mean().round(1), "dev", lum(back.astype(np.float32)).std().round(1),
          "seam", np.round(seam, 2), "rank", np.round(rank, 2), "before webp", np.round(raw_seam, 2), "normal step", step.round(2), os.path.getsize(path) // 1024, "KB")
    Image.fromarray(np.tile(back, (3, 3, 1))).resize((1536, 1536), Image.LANCZOS).save(os.path.join(BUILD, f"tile3_{name}.png"))
    Image.fromarray(back).save(os.path.join(BUILD, f"tile_{name}.png"))


def flow(seed: int, turn: float) -> Arr:
    return noise(S, S, U * 3, seed, 2) * turn


def bamboo() -> None:
    rng = np.random.default_rng(3)
    st, wet = stamps(1, dry=0.6), stamps(2, dry=0.25)
    moss = smooth(-0.9, 1.1, noise(S, S, U * 1.8, 10, 4))
    earth = noise(S, S, U * 1.2, 11, 5)
    ref = mix(rgb(47, 49, 45), rgb(49, 59, 52), moss) * (1 + 0.13 * earth)[..., None]
    edge, idx, n = cells(1.15, 21, 0.045)
    keep = np.zeros(n, np.float32)
    keep[rng.permutation(n)[:int(n * 0.44)]] = 1
    tone = rng.uniform(0.86, 1.12, n).astype(np.float32)
    cover = noise(S, S, U * 1.1, 24, 4)
    stone = keep[idx] * smooth(0.07, 0.105, edge + 0.018 * earth) * smooth(1.25, 0.55, cover + 0.5 * smooth(0.25, 0.0, edge))
    grain = noise(S, S, U * 0.5, 25, 4)
    rock = mix(rgb(66, 73, 72), rgb(56, 66, 60), smooth(0, 1.4, cover)) * (tone[idx] * (1 + 0.07 * grain))[..., None]
    ref = mix(ref, rock, stone)
    ring = blur(stone, 7) * (1 - stone)
    ref = ref * (1 - 0.55 * np.clip(ring * 1.7, 0, 1))[..., None]
    ref = ref * (1 + 0.2 * light(blur(stone, 5) * 12, 0.6))[..., None]
    cv = Canvas(ref)
    ang = np.where(stone > 0.5, rng.uniform(-0.5, 0.5, n)[idx], flow(30, 1.3)).astype(np.float32)
    paint_over(cv, ref, ang, st, 5200, (90, 170), (0.18, 0.3), (0.35, 0.7), 0.07, 40)
    paint_over(cv, ref, ang, st, 15000, (36, 84), (0.16, 0.3), (0.4, 0.85), 0.08, 41)
    # Moss tufts: short strokes that point up and out.
    tuft = (1 - stone) * moss
    paint_over(cv, ref * 1.22, np.full((S, S), -1.4, np.float32) + flow(31, 0.6), st, 15000, (12, 26), (0.2, 0.34), (0.3, 0.7), 0.12, 42, tuft, 0.5)
    paint_over(cv, ref * 0.62, flow(32, 1.5), st, 5000, (14, 34), (0.14, 0.24), (0.3, 0.6), 0.1, 43, 1 - stone)
    # Broken ink lines round the slabs.
    gx, gy = slope(blur(stone, 3))
    line = smooth(0.02, 0.06, np.hypot(gx, gy))
    paint_over(cv, np.full((S, S, 3), (22, 27, 26), np.float32), along(gx, gy), wet, 60000, (18, 46), (0.1, 0.2), (0.3, 0.75), 0.1, 44, line * smooth(-1.2, 0.4, grain), 0.12)
    ys, xs = np.nonzero(stone[::4, ::4] > 0.9)
    for k in rng.integers(0, len(xs), 70):
        crack(cv, rng, xs[k] * 4, ys[k] * 4, rng.uniform(0, 6.3), rng.uniform(40, 110), 3.4, rgb(26, 31, 30), 0.7)
    greens = [rgb(80, 82, 60), rgb(72, 77, 57), rgb(60, 72, 54), rgb(86, 82, 62), rgb(48, 58, 47), rgb(38, 45, 39)]
    for x, y in scatter(S, U * 0.8, 50, 14):
        a0 = rng.uniform(0, 6.3)
        for _ in range(int(rng.choice([1, 2, 3, 3, 4]))):
            a = a0 + rng.normal() * 0.55
            leaf(cv, x + rng.normal() * 14, y + rng.normal() * 14, rng.uniform(46, 100), rng.uniform(8, 13), a, rng.normal() * 0.045,
                 greens[rng.integers(len(greens))], rng.uniform(0.6, 0.92))
    finish(cv, "bamboo", 54, 10.5, rgb(0.97, 1.02, 1.0))


def snow() -> None:
    rng = np.random.default_rng(5)
    st, wet = stamps(3, dry=0.62), stamps(4, dry=0.3)
    drift = noise(S, S, U * 1.6, 60, 4, stretch=(0.55, 1.5))
    fine = noise(S, S, U * 0.4, 61, 4, stretch=(0.6, 1.4))
    ref = mix(rgb(45, 55, 61), rgb(68, 79, 84), smooth(-1.1, 1.1, drift)) * (1 + 0.05 * fine)[..., None]
    ref = ref * (1 + 0.12 * light(blur(drift, 6), 14))[..., None]
    # Ice shows where the wind took the snow away.
    ice = smooth(0.75, 1.15, noise(S, S, U * 1.7, 62, 4) + 0.12 * fine)
    ref = mix(ref, rgb(39, 50, 57) * (1 + 0.08 * noise(S, S, U * 0.9, 63, 3, stretch=(0.5, 2)))[..., None], ice * 0.85)
    edge, idx, n = cells(0.95, 71, 0.05)
    pick = np.zeros(n, np.float32)
    pick[rng.permutation(n)[:int(n * 0.2)]] = 1
    bare = noise(S, S, U * 0.9, 72, 4)
    rock = pick[idx] * smooth(0.06, 0.1, edge) * smooth(0.0, 0.35, bare + 0.25) * (1 - ice)
    ref = mix(ref, rgb(50, 56, 60) * (1 + 0.08 * fine)[..., None], rock * 0.95)
    lip = np.clip(blur(rock, 6) - rock, 0, 1)
    ref = ref * (1 + 0.24 * light(blur(1 - rock, 4) * 9, 0.7) - 0.3 * lip)[..., None]
    cv = Canvas(ref)
    ang = flow(80, 0.42) + 0.12
    paint_over(cv, ref, ang, st, 4600, (120, 230), (0.13, 0.24), (0.35, 0.7), 0.045, 90)
    paint_over(cv, ref, ang, st, 13000, (44, 100), (0.14, 0.26), (0.35, 0.8), 0.055, 91)
    paint_over(cv, ref * 1.16, ang, st, 3400, (30, 90), (0.06, 0.12), (0.25, 0.6), 0.05, 92, (1 - ice) * (1 - rock))
    gx, gy = slope(blur(np.maximum(rock, ice * 0.6), 4))
    line = smooth(0.012, 0.05, np.hypot(gx, gy))
    paint_over(cv, np.full((S, S, 3), (25, 32, 38), np.float32), along(gx, gy), wet, 42000, (18, 50), (0.1, 0.18), (0.25, 0.65), 0.1, 93, line * smooth(-0.9, 0.7, bare), 0.12)
    ys, xs = np.nonzero(ice[::4, ::4] > 0.9)
    for k in rng.integers(0, len(xs), 95):
        crack(cv, rng, xs[k] * 4, ys[k] * 4, rng.uniform(0, 6.3), rng.uniform(50, 150), 2.6, rgb(74, 90, 100), 0.42)
    for x, y in scatter(S, U * 1.25, 95, 14):
        for _ in range(int(rng.integers(5, 11))):
            c = rgb(31, 38, 40) if rng.random() < 0.6 else rgb(72, 76, 70)
            leaf(cv, x + rng.normal() * 9, y + rng.normal() * 4, rng.uniform(22, 54), rng.uniform(2.6, 4.4),
                 -np.pi / 2 + rng.normal() * 0.5 + 0.25, rng.normal() * 0.12, c, 0.75)
    finish(cv, "snow", 60, 9.5, rgb(0.95, 1.0, 1.02))


def motif(kind: int, r: Arr, th: Arr, x: Arr, y: Arr) -> Arr:
    """Line drawings of old temple tiles on a square of -1..1. The value is the carving depth."""

    def ln(d: Arr, w: float) -> Arr:
        return smooth(w, w * 0.35, np.abs(d))

    if kind == 0:  # A lotus in two rings of petals.
        p = 0.52 + 0.17 * np.abs(np.cos(4 * th))
        q = 0.27 + 0.1 * np.abs(np.sin(4 * th))
        return np.maximum.reduce([ln(r - p, 0.03), ln(r - q, 0.028), ln(r - 0.12, 0.03), ln(r - 0.8, 0.026)])
    if kind == 1:  # Four cloud curls.
        ax, ay = np.abs(x) - 0.42, np.abs(y) - 0.42
        rr, tt = np.hypot(ax, ay), np.arctan2(ay, ax)
        curl = np.abs(((rr * 7.5 - tt / (2 * np.pi)) % 1) - 0.5)
        return np.maximum(smooth(0.2, 0.08, curl) * smooth(0.4, 0.34, rr), ln(np.maximum(np.abs(x), np.abs(y)) - 0.86, 0.026))
    if kind == 2:  # A square key pattern.
        m = np.maximum(np.abs(x), np.abs(y))
        gate = np.where(np.abs(np.abs(x) - np.abs(y)) < 0.13, 0, 1)
        return np.maximum.reduce([ln(m - 0.84, 0.028), ln(m - 0.62, 0.028) * gate, ln(m - 0.4, 0.028) * (1 - gate * (np.abs(x) > np.abs(y))), ln(m - 0.2, 0.028)])
    # A round longevity sign.
    a = ln(r - 0.72, 0.03)
    inside = (r < 0.62).astype(np.float32)
    bars = smooth(0.2, 0.1, np.abs(((y * 3.6) % 1) - 0.5)) * (np.abs(x) < 0.52 - 0.18 * (np.floor(y * 3.6) % 2 == 0))
    return np.maximum.reduce([a, bars * inside * 0.9, ln(x, 0.03) * inside])


def ruins() -> None:
    rng = np.random.default_rng(9)
    st, wet = stamps(5, dry=0.6), stamps(6, dry=0.25)
    grid = 10  # Tiles along one side. Each second row moves by half a tile.
    y, x = np.mgrid[0:S, 0:S].astype(np.float32) / S * grid
    x = x + noise(S, S, U * 0.8, 100, 3) * 0.012
    y = y + noise(S, S, U * 0.8, 101, 3) * 0.012
    row = np.floor(y) % grid
    x = x + 0.5 * (row % 2)
    col = np.floor(x) % grid
    idx = (row * grid + col).astype(int)
    n = grid * grid
    turn = rng.normal(size=n).astype(np.float32)[idx] * 0.03
    fx, fy = (x % 1) * 2 - 1, (y % 1) * 2 - 1
    fx, fy = fx + turn * fy, fy - turn * fx
    m = np.maximum(np.abs(fx), np.abs(fy))
    chip = noise(S, S, U * 0.5, 102, 4)
    corner = smooth(1.55, 1.95, np.abs(fx) + np.abs(fy) + 0.13 * chip)
    tile = smooth(0.965, 0.93, m + 0.012 * chip) * (1 - corner)
    gone = np.zeros(n, np.float32)
    gone[rng.permutation(n)[:13]] = 1
    tile = tile * (1 - gone[idx] * smooth(-0.35, 0.0, noise(S, S, U * 0.9, 103, 4) + 0.25))
    grain, wide = noise(S, S, U * 0.45, 104, 4), noise(S, S, U * 1.9, 105, 4)
    tone = rng.uniform(0.87, 1.12, n).astype(np.float32)[idx]
    ref = np.broadcast_to(rgb(58, 63, 62), (S, S, 3)) * (tone * (1 + 0.06 * grain + 0.05 * wide))[..., None]
    r, th = np.hypot(fx, fy), np.arctan2(fy, fx)
    order = rng.permutation(np.resize([0, 1, 2, 3, -1, -1], n))
    lines = np.zeros((S, S), np.float32)
    for k in range(4):
        lines = np.where(order[idx] == k, motif(k, r, th, fx, fy), lines)
    worn = smooth(-1.0, 0.4, noise(S, S, U * 0.9, 106, 4)) * tile
    ref = ref * (1 - 0.42 * lines * worn)[..., None]
    ref = ref * (1 + 0.1 * light(blur(-lines * worn, 2.2) * 6, 1.0))[..., None]
    soil = rgb(37, 38, 36) * (1 + 0.14 * grain + 0.1 * wide)[..., None]
    ref = mix(soil, ref, tile)
    ref = ref * (1 + 0.2 * light(blur(tile, 4) * 10, 0.6))[..., None]
    ash = smooth(0.35, 1.5, noise(S, S, U * 1.5, 107, 5))
    ref = mix(ref, rgb(70, 70, 69), ash * 0.42)
    stain = smooth(1.25, 1.7, noise(S, S, U * 1.5, 108, 5, 0.6))
    ref = mix(ref, rgb(50, 34, 32), stain * 0.5)
    cv = Canvas(ref)
    ang = np.where(tile > 0.5, rng.choice([0.0, np.pi / 2], n)[idx] + rng.normal(size=n)[idx] * 0.15, flow(110, 1.4)).astype(np.float32)
    paint_over(cv, ref, ang, st, 4200, (80, 160), (0.16, 0.28), (0.3, 0.6), 0.06, 120)
    paint_over(cv, ref, ang, st, 15000, (30, 74), (0.15, 0.28), (0.35, 0.8), 0.07, 121)
    # The carving is a thin groove: a dark cut and a faint lit lip on its far side.
    cut = blur(lines, 1.2) * worn * smooth(-1.9, 0.2, grain)
    lip = np.clip(np.roll(cut, (3, 3), (0, 1)) - cut, 0, 1)
    cv.px *= (1 - 0.4 * cut + 0.16 * lip)[..., None]
    paint_over(cv, np.full((S, S, 3), (78, 78, 76), np.float32), flow(111, 1.2), st, 7000, (14, 44), (0.14, 0.3), (0.12, 0.4), 0.08, 122, ash)
    paint_over(cv, np.full((S, S, 3), (48, 28, 27), np.float32), flow(112, 1.6), wet, 6000, (16, 50), (0.16, 0.36), (0.12, 0.4), 0.12, 123, stain)
    gx, gy = slope(blur(tile, 3))
    line = smooth(0.02, 0.07, np.hypot(gx, gy))
    paint_over(cv, np.full((S, S, 3), (20, 22, 23), np.float32), along(gx, gy), wet, 60000, (18, 52), (0.1, 0.18), (0.25, 0.7), 0.1, 124, line * smooth(-1.4, 0.2, grain), 0.1)
    for px, py in scatter(S, U * 1.45, 130, 14):
        crack(cv, rng, px, py, rng.uniform(0, 6.3), rng.uniform(80, 240), 5, rgb(21, 23, 24), 0.8)
    for px, py in scatter(S, U * 0.8, 131, 12):  # Chips of tile.
        k = int(rng.integers(3, 6))
        a = np.sort(rng.uniform(0, 6.3, k))
        p = np.stack([np.cos(a), np.sin(a)], 1) * rng.uniform(4, 13) + (px, py)
        cv.poly(p + (3, 4), rgb(18, 20, 20), 0.6, 2)
        cv.poly(p, rgb(72, 74, 73) * rng.uniform(0.75, 1.05), 0.85)
    finish(cv, "ruins", 54, 10.0, rgb(0.97, 1.01, 0.99))


if __name__ == "__main__":
    for job in sys.argv[1:] or ["bamboo", "snow", "ruins"]:
        {"bamboo": bamboo, "snow": snow, "ruins": ruins}[job]()
