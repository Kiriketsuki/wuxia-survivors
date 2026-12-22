"""Inks the near layer of the title and adds the jade qi. It writes public/art/title_fg.webp.

  python tools/art/world/title_fg.py            render in Blender, then ink
  python tools/art/world/title_fg.py --ink      ink again from the last render
"""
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
from props import grow, shift
from title_bg import H, MOON, W

SCALE = 2.0
INK = np.array([9, 14, 16], np.float32)
RIM = np.array([196, 220, 210], np.float32)
JADE = np.array([84, 236, 168], np.float32)


def render() -> None:
    cmd = [BLENDER, "-b", "--factory-startup", "-noaudio", "-P", os.path.join(HERE, "title_models.py"), "--", BUILD, str(SCALE)]
    with Slot():
        p = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace")
    print("\n".join(x for x in p.stdout.splitlines() + p.stderr.splitlines() if "TITLE_" in x or "Error" in x or 'File "' in x))


def ink() -> tuple[Arr, Arr]:
    """Colour and alpha of the painted scene, at render size."""
    raw, data, ids = (np.load(os.path.join(BUILD, f"title_{t}.npy")) for t in ("rgb", "data", "id"))
    first = np.load(os.path.join(BUILD, "title_sword.npy"))[2, 0]
    h, w = raw.shape[:2]
    a = np.clip(raw[..., 3], 0, 1)
    lin = np.clip(raw[..., :3] / np.maximum(a, 1e-3)[..., None], 0, 1)
    rgb = np.where(lin <= 0.0031, lin * 12.92, 1.055 * np.maximum(lin, 1e-6) ** (1 / 2.4) - 0.055).astype(np.float32) * 255
    del raw, lin
    solid = (data[..., 3] > 0.5).astype(np.float32)
    nx, ny = data[..., 0] * solid, data[..., 1] * solid
    depth = np.where(solid > 0, data[..., 2], 99).astype(np.float32)
    obj = ids[..., 0]
    man = ((obj >= first) * solid).astype(np.float32)
    rgb = grow(rgb, a, 5)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32) / SCALE

    # Brush strokes over the rock run downhill. Strokes on the man are few and follow the cloth.
    cv = Canvas(rgb, wrap=False)
    st, r = stamps(3, 18, dry=0.7), np.random.default_rng(8)
    flow = np.arctan2(cv2.GaussianBlur(nx, (0, 0), 6), -cv2.GaussianBlur(ny, (0, 0), 6) + 1e-5)
    l = rgb @ np.array([0.3, 0.59, 0.11], np.float32)
    busy = cv2.GaussianBlur(np.abs(l - cv2.GaussianBlur(l, (0, 0), 7)) * solid, (0, 0), 4)
    rock = solid * (1 - man) * (busy < 9)
    ys, xs = np.nonzero(rock > 0)
    for i in r.integers(0, len(xs), 9000):
        px, py = int(xs[i]), int(ys[i])
        ln = r.uniform(34, 150)
        steep = np.pi / 2 + 0.3 * nx[py, px] + r.normal() * 0.16
        tone = 1 + r.normal() * 0.24 + (0.75 if r.random() < 0.13 else 0)
        cv.stroke(st[i % 18], px, py, ln, ln * r.uniform(0.1, 0.26), steep, rgb[py, px] * max(tone, 0.3), r.uniform(0.35, 0.85))
    ys, xs = np.nonzero(man * (busy < 8) > 0)
    for i in r.integers(0, len(xs), 2600):
        px, py = int(xs[i]), int(ys[i])
        ln = r.uniform(14, 40)
        cv.stroke(st[i % 18], px, py, ln, ln * r.uniform(0.12, 0.22), float(flow[py, px]) + r.normal() * 0.15, rgb[py, px] * (1 + r.normal() * 0.12), r.uniform(0.3, 0.7))
    rgb = cv.px

    # Ink lines, then moonlight on every edge that looks at the moon.
    wob = cv2.resize(noise(h // 2, w // 2, 45, 4, 3), (w, h))
    lines = np.zeros((h, w), np.float32)
    for dx, dy in ((2, 0), (0, 2), (-2, 0), (0, -2)):
        d = shift(depth, dx, dy) - depth
        lines = np.maximum(lines, 0.8 * smooth(0.07, 0.3, d) * (d < 40))
        same = np.abs(d) < 0.05
        lines = np.maximum(lines, 0.4 * same * smooth(0.4, 1.0, np.abs(shift(nx, dx, dy) - nx) + np.abs(shift(ny, dx, dy) - ny)))
        lines = np.maximum(lines, 0.45 * same * (shift(obj, dx, dy) != obj))
    lines = cv2.GaussianBlur(lines * solid, (0, 0), 0.9) * np.clip(1 + 0.35 * wob, 0.2, 1.2)
    mx, my, _ = MOON
    ux, uy = mx - x, my - y
    dist = np.hypot(ux, uy) + 1
    ux, uy = ux / dist, uy / dist
    rim = np.zeros((h, w), np.float32)
    base_x, base_y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    for q in (3, 6, 9, 12):
        far = cv2.remap(depth, base_x + ux * q, base_y + uy * q, cv2.INTER_NEAREST, borderValue=99)
        rim = np.maximum(rim, smooth(0.15, 0.7, far - depth) * (1 - (q - 3) * 0.085))
    face = smooth(-0.25, 0.6, nx * ux - ny * uy * 1.0)
    near = np.exp(-np.clip(dist - 330, 0, None) / 520)
    rim = cv2.GaussianBlur(rim * solid * (0.25 + 0.75 * face), (0, 0), 1.1) * (0.25 + 0.75 * near) * np.clip(0.85 + 0.3 * wob, 0.2, 1.1)
    needles = cv2.GaussianBlur((busy > 9).astype(np.float32) * (1 - man), (0, 0), 6)
    rim *= 0.95 - 0.5 * needles + 0.3 * man
    # The rock sinks into the dark at the foot, where the buttons sit.
    deep = smooth(1420, 1900, y)
    rgb = rgb * (1.02 - 0.62 * deep)[..., None]
    # Valleys of the cloth and the rock hold ink.
    sx, sy = cv2.GaussianBlur(nx, (0, 0), 3), cv2.GaussianBlur(ny, (0, 0), 3)
    hollow = smooth(0.06, 0.5, (shift(sx, 7, 0) - shift(sx, -7, 0)) + (shift(sy, 0, -7) - shift(sy, 0, 7))) * solid * (1 - needles)
    rgb = rgb * (1 - 0.62 * cv2.GaussianBlur(hollow, (0, 0), 1.6))[..., None]
    rgb = rgb + (INK - rgb) * (0.85 * np.clip(lines, 0, 1))[..., None]
    rgb = rgb + (RIM - rgb) * np.clip(rim, 0, 1)[..., None]
    # Brush line round the outside.
    out = cv2.distanceTransform((1 - (a > 0.4)).astype(np.uint8), cv2.DIST_L2, 5)
    line = np.clip((2.6 + 1.0 * wob) * (1 - 0.6 * needles) - out + 0.5, 0, 1) * 0.9
    al = a + line * (1 - a)
    rgb = (rgb * a[..., None] + INK * (line * (1 - a))[..., None]) / np.maximum(al, 1e-4)[..., None]
    # Mist takes the foot of the cliff.
    fog = noise(h // 4, w // 4, 150, 9, 5, 0.5, stretch=(2.4, 0.7))
    fog = cv2.resize(fog, (w, h), interpolation=cv2.INTER_CUBIC)
    veil = smooth(1560, 2250, y + 60 * fog) * 0.5 + 0.16 * smooth(0.2, 1.8, fog) * smooth(1500, 1700, y)
    rgb = rgb + (np.array([24, 34, 36], np.float32) - rgb) * veil[..., None]
    # Loose leaves on the wind.
    cv, mask = Canvas(rgb, False), Canvas(np.repeat(al[..., None], 3, 2), False)
    for _ in range(16):
        t = r.random()
        px, py = (470 + 420 * t) * SCALE, (1320 - 330 * t + r.normal() * 95) * SCALE
        ln, spin, u = r.uniform(9, 19) * SCALE, -0.35 + r.normal() * 0.6, np.linspace(0, 1, 12)
        if al[int(py) - 30:int(py) + 30, int(px) - 40:int(px) + 40].max() > 0.05:
            continue
        half = ln * 0.13 * np.sin(np.pi * u ** 0.7)
        leaf = np.concatenate([np.stack([u * ln, -half], 1), np.stack([u * ln, half + ln * 0.04 * np.sin(np.pi * u)], 1)[::-1]])
        leaf = leaf @ np.array([[np.cos(spin), np.sin(spin)], [-np.sin(spin), np.cos(spin)]]) + (px, py)
        cv.poly(leaf + (leaf - leaf.mean(0)) * 0.4, (26, 36, 36))  # A wider colour patch keeps black off the soft edge.
        mask.poly(leaf, (1, 1, 1), 0.92)
    return cv.px, mask.px[..., 0]


def over(col: Arr, al: Arr, c: Arr, m: Arr) -> tuple[Arr, Arr]:
    na = m + al * (1 - m)
    return (c * m[..., None] + col * (al * (1 - m))[..., None]) / np.maximum(na, 1e-4)[..., None], na


def qi(h: int, w: int) -> Arr:
    """The energy round the sword: a hot blade, threads that wind round it, and sparks on the wind."""
    p0, p1 = np.load(os.path.join(BUILD, "title_sword.npy"))[:2] * SCALE
    e = np.zeros((h, w, 3), np.float32)
    cv = Canvas(e, wrap=False)
    st, r = stamps(12, 14, length=256, width=36, dry=0.5), np.random.default_rng(2)
    d = (p1 - p0) / np.linalg.norm(p1 - p0)
    n = np.array([-d[1], d[0]])
    ln = np.linalg.norm(p1 - p0)

    def trail(pts: Arr, width: Arr, power: Arr) -> None:
        dd = np.gradient(pts, axis=0)
        for i in range(len(pts)):
            sp = float(np.hypot(*dd[i]))
            k = float(power[i])
            if k > 0.01:
                cv.stroke(st[(i // 9) % 14], pts[i, 0], pts[i, 1], max(sp * 9, 10), float(width[i]), float(np.arctan2(dd[i, 1], dd[i, 0])), (1, 1, 1), min(k, 1))

    t = np.linspace(0, 1.0, 60)
    trail(p0 + d * (t * ln)[:, None], 4.5 * (1.05 - t ** 3), np.full(60, 0.62))
    # Three ribbons of qi wind round the blade, then the wind takes them up and to the right.
    for j in range(3):
        for m in range(4):  # Each ribbon is a bundle of loose threads, as from a dry brush.
            t = np.linspace(-0.04, 2.0, 230)
            ph = j * 2.1 + 0.5
            amp = (13 + 34 * np.clip(t, 0, 1) ** 1.2) * (1 + 0.1 * j) + (m - 1.5) * 4.5
            a = ph + t * 7.2 + 0.5 * np.sin(t * 5 + j)
            out = np.clip(t - 0.86, 0, None)
            along = np.where(t < 0.86, t, 0.86 + 0.2 * (1 - np.exp(-out * 5)))
            swing = np.stack([(520 + 90 * j) * out ** 1.25, -(150 + 95 * j) * out ** 1.7 + 26 * np.sin(out * 8 + j * 2) * np.clip(out * 3, 0, 1)], 1)
            pts = p0 + d * (along * ln)[:, None] + n * (np.sin(a) * amp * np.exp(-out * 1.6))[:, None] + swing + (0, (m - 1.5) * 5 * 1.0)
            front = 0.35 + 0.65 * np.clip(np.cos(a) + out * 2, 0, 1)
            fade = np.clip((t + 0.04) * 5, 0, 1) * np.clip((2.0 - t - 0.16 * m) / 1.05, 0, 1) ** 1.5
            trail(pts, 1.6 + 3.8 * front * fade, (0.46 if m in (1, 2) else 0.22) * front * fade)
    for j in range(80):  # Sparks.
        t = r.random() ** 0.7 * 1.1
        q = p0 + d * t * ln + n * r.normal() * 40 + np.array([r.exponential(190), -r.exponential(60)]) * t
        s = r.uniform(3, 11)
        cv.stroke(st[j % 14], q[0], q[1], s * 2.6, s * 0.5, -0.3 + r.normal() * 0.35, (1, 1, 1), r.uniform(0.25, 1))
    e = cv.px[..., 0]
    x0, y0 = int(min(p0[0], p1[0]) - 420), int(min(p0[1], p1[1]) - 420)
    box = (slice(max(0, y0), min(h, y0 + 1300)), slice(max(0, x0), min(w, x0 + 1500)))
    part = e[box]
    e[box] = part + 0.5 * cv2.GaussianBlur(part, (0, 0), 6) + 0.6 * cv2.GaussianBlur(part, (0, 0), 24) + 0.9 * cv2.GaussianBlur(part, (0, 0), 70)
    return e


def main() -> None:
    if "--ink" not in sys.argv:
        render()
    col, al = ink()
    h, w = al.shape
    e = qi(h, w)
    s = 1 - np.exp(-1.35 * e)
    hot = smooth(0.62, 0.98, s)[..., None]
    c = JADE * (0.75 + 0.25 * s)[..., None]
    c = c + (np.array([240, 255, 246], np.float32) - c) * hot
    col, al = over(col, al, c, np.clip(s * 1.02, 0, 1))
    p = cv2.resize(np.concatenate([col * al[..., None], al[..., None]], -1), (W, H), interpolation=cv2.INTER_AREA)
    a = p[..., 3:]
    rgb = np.clip(p[..., :3] / np.maximum(a, 1e-4), 0, 255)
    u8 = np.concatenate([rgb, np.clip(a, 0, 1) * 255], -1).astype(np.uint8)
    path = os.path.join(OUT, "title_fg.webp")
    Image.fromarray(u8, "RGBA").save(path, quality=92, method=6, alpha_quality=100)
    print("title_fg", os.path.getsize(path) // 1024, "KB")
    back = Image.open(os.path.join(OUT, "title.webp")).convert("RGBA")
    back.alpha_composite(Image.open(path).convert("RGBA"))
    back.convert("RGB").save(os.path.join(BUILD, "title_both.png"))
    back.crop((0, 780, 1080, 1620)).convert("RGB").save(os.path.join(BUILD, "title_crop.png"))


if __name__ == "__main__":
    main()
