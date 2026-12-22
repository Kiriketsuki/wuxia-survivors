"""Renders the props in Blender, inks them, and packs one sheet.

  python tools/art/world/props.py                 all props, render and pack
  python tools/art/world/props.py lion stele      render these again, then pack
  python tools/art/world/props.py --pack          ink and pack from the last render
"""
import json
import os
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "vfx"))
from fx import BLENDER, Slot
from paint import BUILD, OUT, Arr, Canvas, noise, smooth, stamps

NAMES = ["bamboo_a", "bamboo_b", "rock_moss", "lantern", "stele", "fern", "pine", "pine_small", "rock_snow", "lion", "flags", "stump",
         "pillar", "censer", "banner", "deadtree", "skulls", "gate"]
STAGE = {n: ("bamboo", "snow", "ruins")[i // 6] for i, n in enumerate(NAMES)}
RAW = os.path.join(BUILD, "props")
SHEET = 2048
LEAFY = ("bamboo_a", "bamboo_b", "fern", "pine", "pine_small", "flags")
RIM = np.array([176, 206, 212], np.float32)
INK = np.array([13, 17, 19], np.float32)


def render(names: list[str]) -> None:
    os.makedirs(RAW, exist_ok=True)
    cmd = [BLENDER, "-b", "--factory-startup", "-noaudio", "-P", os.path.join(HERE, "prop_models.py"), "--", RAW, *names]
    with Slot():
        p = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace")
    lines = [x for x in p.stdout.splitlines() + p.stderr.splitlines() if "PROP_" in x or "Error" in x or "File \"" in x]
    print("\n".join(lines))


def shift(a: Arr, dx: int, dy: int) -> Arr:
    return np.roll(a, (dy, dx), (0, 1))


def grow(rgb: Arr, a: Arr, r: int) -> Arr:
    """Spreads the colour past the border, so soft pixels never mix with black."""
    w = cv2.GaussianBlur(a, (0, 0), r) + 1e-4
    out = np.stack([cv2.GaussianBlur(rgb[..., c] * a, (0, 0), r) for c in range(3)], -1) / w[..., None]
    return rgb * a[..., None] + out * (1 - a[..., None])


def night(rgb: Arr) -> Arr:
    """Takes some colour away and holds the bright end down. Effects and characters must stay the brightest things."""
    l = (rgb @ np.array([0.3, 0.59, 0.11], np.float32))[..., None]
    c = l + (rgb - l) * 0.74
    top = np.where(l > 95, 95 + (l - 95) * 0.58, l)
    return c * top / np.maximum(l, 1) * np.array([0.95, 1.0, 1.02], np.float32)


def shadow(name: str, meta: dict, shape: tuple[int, int]) -> Arr:
    """Drops every vertex to the ground, away from the moon, and blurs the result."""
    p = np.load(os.path.join(RAW, f"{name}_cloud.npy"))
    ppu = meta["ppu"]
    acc = np.zeros(shape, np.float32)
    for lean, limit, sig, amount in ((0.0, 0.45, 0.09, 0.95), (0.33, 2.4, 0.16, 0.6)):
        q = p[p[:, 2] < limit]
        if len(q) < 40:
            continue
        x = q[:, 0] + 0.27 * q[:, 2] * (lean > 0) + 0.04
        y = q[:, 1] - 0.19 * q[:, 2] * (lean > 0) - 0.03
        ix = np.clip((x * ppu + meta["ox"]).astype(int), 0, shape[1] - 1)
        iy = np.clip((shape[0] - (y * 0.8 * ppu + meta["oy"])).astype(int), 0, shape[0] - 1)
        hit = np.zeros(shape, np.float32)
        hit[iy, ix] = 1
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(ppu * 0.16) | 1, int(ppu * 0.13) | 1))
        hit = cv2.morphologyEx(cv2.dilate(hit, k), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (45, 37)))
        acc = np.maximum(acc, cv2.GaussianBlur(hit, (0, 0), sig * ppu) * amount)
    return np.clip(acc, 0, 0.8)


def wisp(cv: Canvas, alpha: Canvas, x: float, y: float, height: float, seed: int) -> None:
    """One thread of incense smoke, painted with soft strokes that widen as they rise."""
    r = np.random.default_rng(seed)
    n = 70
    t = np.linspace(0, 1, n)
    px = x + height * (0.13 * np.sin(t * 7 + r.uniform(0, 6)) * t + 0.05 * np.sin(t * 17 + seed) * t + 0.16 * t ** 2)
    py = y - height * t
    st = stamps(seed, 6, dry=0.3)
    for i in range(1, n):
        a = np.arctan2(py[i] - py[i - 1], px[i] - px[i - 1])
        w = 4 + 34 * t[i] ** 1.3
        k = 0.34 * (1 - t[i]) ** 0.9 * min(1, i / 4)
        ln = np.hypot(px[i] - px[i - 1], py[i] - py[i - 1]) * 3.6
        for c, col in ((cv, (150, 160, 160)), (alpha, (1.0, 1.0, 1.0))):
            c.stroke(st[i % 6], px[i], py[i], ln, w, a, col, k)


def ink(name: str) -> tuple[Arr, dict]:
    """Returns the finished picture at double size, as straight RGBA in 0..255 and 0..1."""
    meta = json.load(open(os.path.join(RAW, f"{name}.json")))
    raw = np.load(os.path.join(RAW, f"{name}_rgb.npy"))
    data = np.load(os.path.join(RAW, f"{name}_data.npy"))
    h, w = raw.shape[:2]
    a = np.clip(raw[..., 3], 0, 1)
    lin = np.clip(raw[..., :3] / np.maximum(a, 1e-3)[..., None], 0, 1)
    rgb = np.where(lin <= 0.0031, lin * 12.92, 1.055 * np.maximum(lin, 1e-6) ** (1 / 2.4) - 0.055).astype(np.float32) * 255
    solid = (data[..., 3] > 0.5).astype(np.float32)
    nx, ny = data[..., 0] * solid, data[..., 1] * solid
    ids = np.load(os.path.join(RAW, f"{name}_id.npy"))
    obj, soft = ids[..., 0], (ids[..., 1] > 0.5).astype(np.float32) * solid
    depth = np.where(solid > 0, data[..., 2], 99).astype(np.float32)
    seed = NAMES.index(name) * 7 + 1
    rgb = grow(rgb, a, 6)

    # Paint the form again with short strokes that follow the surface.
    cv = Canvas(rgb, wrap=False)
    st = stamps(seed, dry=0.55)
    r = np.random.default_rng(seed)
    flow = np.arctan2(cv2.GaussianBlur(nx, (0, 0), 5), -cv2.GaussianBlur(ny, (0, 0), 5) + 1e-5)
    # Strokes stay off small marks such as eyes and brush characters.
    l = rgb @ np.array([0.3, 0.59, 0.11], np.float32)
    busy = cv2.GaussianBlur(np.abs(l - cv2.GaussianBlur(l, (0, 0), 7)) * solid, (0, 0), 4)
    ys, xs = np.nonzero((solid > 0) & ((busy < 7) if name not in LEAFY else True))
    leafy = name in LEAFY
    # Fine leaves already look like strokes, so they get only a few.
    for i in r.integers(0, len(xs), len(xs) // (260 if leafy else 42)):
        x, y = int(xs[i]), int(ys[i])
        ln = r.uniform(12, 34) * (0.6 if leafy else 1)
        cv.stroke(st[i % len(st)], x, y, ln, ln * r.uniform(0.16, 0.3), float(flow[y, x]) + r.normal() * 0.2,
                  rgb[y, x] * (1 + r.normal() * 0.09), r.uniform(0.35, 0.8))
    rgb = cv.px

    # Lines at jumps in depth, at borders between objects, and at sharp folds.
    wob = noise(h, w, 60, seed, 3)
    jump = np.zeros((h, w), np.float32)
    fold = np.zeros((h, w), np.float32)
    part = np.zeros((h, w), np.float32)
    behind = np.zeros((h, w), np.float32)
    for dx, dy in ((2, 0), (0, 2), (-2, 0), (0, -2)):
        d = shift(depth, dx, dy) - depth
        jump = np.maximum(jump, smooth(0.09, 0.3, d) * (d < 40))
        same = (np.abs(d) < 0.05) * (shift(solid, dx, dy) > 0)
        fold = np.maximum(fold, same * smooth(0.35, 0.9, np.abs(shift(nx, dx, dy) - nx) + np.abs(shift(ny, dx, dy) - ny)))
        part = np.maximum(part, (shift(obj, dx, dy) != obj) * same)
    for q in (2, 4, 6, 8):  # The moon stands at the upper left, so the open side of a lit border is there.
        behind = np.maximum(behind, smooth(0.12, 0.5, shift(depth, q, q) - depth) * (1 - (q - 2) * 0.13))
    weight = 0.3 if leafy else 1.0
    line = np.clip(0.75 * jump * weight + 0.42 * fold * weight + 0.5 * part * weight, 0, 1) * solid
    line = cv2.GaussianBlur(line, (0, 0), 0.8) * np.clip(1.0 + 0.3 * wob, 0.3, 1.2)
    rim = behind * solid * (1 - soft) * smooth(-0.5, 0.5, -nx + ny + 0.25) * np.clip(0.8 + 0.3 * wob, 0.2, 1.1)
    rim = cv2.GaussianBlur(rim, (0, 0), 1.0) * (0.36 if leafy else 0.72)
    lit = cv2.GaussianBlur((lin.max(-1) > 0.97).astype(np.float32) * a, (0, 0), 1.2)[..., None] * (name in ("lantern", "censer"))
    rgb = night(rgb) * (1 - lit) + rgb * lit
    rgb = rgb * (1 - 0.86 * np.clip(line, 0, 1))[..., None] + INK * (0.86 * np.clip(line, 0, 1))[..., None]
    rgb = rgb + (RIM - rgb) * np.clip(rim, 0, 1)[..., None] * (1 - 0.6 * line[..., None])

    # The outer line is a brush line. Its width changes along the form, and the shadow side is heavier.
    dist = cv2.distanceTransform((1 - (a > 0.4)).astype(np.uint8), cv2.DIST_L2, 5)
    heavy = cv2.GaussianBlur(shift(a, 6, 6), (0, 0), 3)
    width = (3.0 if leafy else 4.4) * (0.72 + 0.32 * wob + 0.75 * heavy)
    outer = np.clip(width - dist + 0.5, 0, 1)
    # A snow drift has no line. Its border melts into the ground.
    drift = cv2.GaussianBlur(cv2.dilate(soft * a, np.ones((9, 9))) , (0, 0), 3)
    hard = cv2.GaussianBlur(cv2.dilate((1 - soft) * solid, np.ones((5, 5))), (0, 0), 2)
    outer = cv2.GaussianBlur(outer * (1 - drift * (1 - hard)), (0, 0), 0.7)
    inside = cv2.distanceTransform((a > 0.4).astype(np.uint8), cv2.DIST_L2, 5)
    a = a * (1 - soft * (1 - smooth(0, 30, inside + 6 * wob)))
    sh = shadow(name, meta, (h, w))

    out = np.zeros((h, w, 4), np.float32)
    col = np.broadcast_to(np.array([7, 10, 12], np.float32), (h, w, 3)).copy()
    al = sh * 0.82
    for c, m in ((np.broadcast_to(INK, (h, w, 3)), outer * 0.94), (rgb, a)):
        na = m + al * (1 - m)
        col = (c * m[..., None] + col * (al * (1 - m))[..., None]) / np.maximum(na, 1e-4)[..., None]
        al = na
    if name == "lantern":
        glow = np.exp(-(((np.arange(w) - meta["ox"]) / (0.62 * meta["ppu"])) ** 2)[None] - (((h - np.arange(h) - meta["oy"]) / meta["ppu"] - 1.05) / 0.75)[:, None] ** 2)
        m = (glow * 0.4 * (1 - a * 0.75)).astype(np.float32)
        na = m + al * (1 - m)
        col = (np.array([255, 158, 66], np.float32) * m[..., None] + col * (al * (1 - m))[..., None]) / np.maximum(na, 1e-4)[..., None]
        al = na
    if name == "censer":
        c1, c2 = Canvas(col, False), Canvas(np.repeat(al[..., None], 3, 2), False)
        for i, (sx, sz) in enumerate(((-0.18, 1.86), (0.03, 1.98), (0.22, 1.8))):
            wisp(c1, c2, meta["ox"] + sx * meta["ppu"], h - meta["oy"] - sz * 0.6 * meta["ppu"], 330 + 40 * i, seed + i)
        # Smoke over empty space keeps its own colour.
        empty = np.clip(1 - al / 0.25, 0, 1)[..., None]
        col = c1.px * (1 - empty) + np.array([150, 160, 160], np.float32) * empty
        al = c2.px[..., 0]
    edge = np.minimum.outer(np.minimum(np.arange(h), np.arange(h)[::-1]), np.full(w, 1e9))
    edge = np.minimum(edge, np.minimum(np.arange(w), np.arange(w)[::-1])[None])
    al = al * np.clip(edge / 24, 0, 1)
    out[..., :3], out[..., 3] = np.clip(col, 0, 255), np.clip(al, 0, 1)
    return out, meta


def half(img: Arr) -> Arr:
    """Shrinks with premultiplied colour, then returns to straight alpha."""
    h, w = img.shape[0] // 2 * 2, img.shape[1] // 2 * 2
    p = np.concatenate([img[..., :3] * img[..., 3:], img[..., 3:]], -1)[:h, :w]
    p = cv2.resize(p, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
    p[..., :3] /= np.maximum(p[..., 3:], 1e-4)
    return p


def pack(items: dict[str, tuple[Arr, dict]]) -> tuple[Arr, dict]:
    """Shelf packing, tallest first."""
    order = sorted(items, key=lambda n: -items[n][0].shape[0])
    x = y = row = 0
    spots, pad = {}, 4
    for n in order:
        h, w = items[n][0].shape[:2]
        if x + w + pad > SHEET:
            x, y, row = 0, y + row, 0
        spots[n] = (x + pad, y + pad)
        x, row = x + w + pad, max(row, h + pad)
    height = y + row + pad
    if height > SHEET:
        raise SystemExit(f"sheet needs {height} px")
    sheet = np.zeros((height, SHEET, 4), np.float32)
    info = {}
    for n in NAMES:
        if n not in items:
            continue
        img, m = items[n]
        h, w = img.shape[:2]
        px, py = spots[n]
        sheet[py:py + h, px:px + w] = img
        info[n] = {"x": px, "y": py, "w": w, "h": h, "n": 1, "fps": 1, "span": round(w / (m["ppu"] / 2), 3),
                   "anchor": [round(m["ax"] / w, 4), round(m["ay"] / h, 4)]}
    return sheet, info


def preview(items: dict[str, tuple[Arr, dict]]) -> None:
    """Puts each stage on its own ground, at the scale of the sprites and with the game tilt."""
    for stage in ("bamboo", "snow", "ruins"):
        names = [n for n in NAMES if STAGE[n] == stage and n in items]
        if not names:
            continue
        g = np.asarray(Image.open(os.path.join(OUT, f"ground_{stage}.webp")).convert("RGB").resize((1600, 1280), Image.LANCZOS), np.float32)
        g = np.tile(g, (1, 2, 1))[:1130, :1700].copy()
        spots = [(300, 620), (860, 600), (1400, 540), (330, 1040), (880, 1040), (1400, 1040)]
        for n in names:
            x, y = spots[[q for q in NAMES if STAGE[q] == stage].index(n)]
            img, m = items[n]
            h, w = img.shape[:2]
            x0, y0 = int(x - m["ax"]), int(y - (h - m["ay"]))
            ax, ay = max(0, x0), max(0, y0)
            bx, by = min(g.shape[1], x0 + w), min(g.shape[0], y0 + h)
            s = img[ay - y0:by - y0, ax - x0:bx - x0]
            g[ay:by, ax:bx] = g[ay:by, ax:bx] * (1 - s[..., 3:]) + s[..., :3] * s[..., 3:]
        Image.fromarray(np.clip(g, 0, 255).astype(np.uint8)).save(os.path.join(BUILD, f"props_{stage}.png"))


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--pack" not in sys.argv:
        render(args or NAMES)
    items = {}
    for n in NAMES:
        if not os.path.exists(os.path.join(RAW, f"{n}_rgb.npy")):
            continue
        img, meta = ink(n)
        img = half(img)
        ax, ay = meta["ox"] / 2, meta["oy"] / 2
        ys, xs = np.nonzero(img[..., 3] > 0.012)
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        meta["ax"], meta["ay"] = ax - x0, ay - (img.shape[0] - y1)
        items[n] = (img[y0:y1, x0:x1], meta)
        print(n, items[n][0].shape[:2], "span", round((x1 - x0) / meta["ppu"] * 2, 2))
    sheet, info = pack(items)
    u8 = np.clip(np.concatenate([sheet[..., :3], sheet[..., 3:] * 255], -1), 0, 255).astype(np.uint8)
    Image.fromarray(u8, "RGBA").save(os.path.join(OUT, "props.webp"), quality=92, method=6, alpha_quality=100)
    with open(os.path.join(OUT, "props.json"), "w") as fh:
        json.dump({"image": "props.webp", "w": SHEET, "h": sheet.shape[0], "sprites": info}, fh, indent=1)
    print("sheet", sheet.shape[:2], os.path.getsize(os.path.join(OUT, "props.webp")) // 1024, "KB")
    preview(items)


if __name__ == "__main__":
    main()
