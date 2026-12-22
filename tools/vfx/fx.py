"""Render one effect and pack it for the game.

  python tools/vfx/fx.py slash            full render, game sheet, contact sheet
  python tools/vfx/fx.py slash --draft    half size, every second frame, contact sheet only
  python tools/vfx/fx.py slash --only 4,9 full size, these frames only, contact sheet only
  python tools/vfx/fx.py slash --pack     pack again from the last full render

Results: build/vfx/<id>/sheet.png (look at it), public/fx/<id>.webp and public/fx/<id>.json.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
from typing import IO

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))


def find_blender() -> str:
    """BLENDER in the environment wins. Then the path in blender.path, which git ignores. Then the search path."""
    note = os.path.join(HERE, "blender.path")
    own = open(note, encoding="utf8").read().strip() if os.path.exists(note) else ""
    return os.environ.get("BLENDER") or own or shutil.which("blender") or "blender"


BLENDER = find_blender()
SLOTS = int(os.environ.get("WX_SLOTS", "3"))
PALETTES = json.load(open(os.path.join(ROOT, "src", "data", "palettes.json")))
OCCL = 0.92
GROUND = (50, 60, 60)


def lock_file(fh: IO[str]) -> None:
    """Lock an open file without a wait. Raises OSError when another process holds it."""
    if os.name == "nt":
        import msvcrt

        msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl

        fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)


class Slot:
    """Limits how many Blender processes run on this machine. The lock ends with the process."""

    def __enter__(self) -> Slot:
        d = os.path.join(tempfile.gettempdir(), "wx-blender-slots")
        os.makedirs(d, exist_ok=True)
        while True:
            for i in range(SLOTS):
                fh = open(os.path.join(d, f"{i}.lock"), "a+")
                try:
                    lock_file(fh)
                    self.fh = fh
                    return self
                except OSError:
                    fh.close()
            time.sleep(0.4)

    def __exit__(self, *a: object) -> None:
        self.fh.close()  # The system drops the lock with the file.


def ramp(stops: list) -> np.ndarray:
    x = [s[0] for s in stops]
    c = np.array([[int(s[1][i:i + 2], 16) for i in (1, 3, 5)] for s in stops], float) / 255
    k = np.linspace(0, 1, 256)
    return np.stack([np.interp(k, x, c[:, i]) for i in range(3)], 1)


def colour(s: np.ndarray, a: np.ndarray, name: str, bg: np.ndarray) -> np.ndarray:
    """The same formula as the game shader in src/render/shaders.ts."""
    p = PALETTES[name]
    g, b = ramp(p["glow"]), ramp(p["body"])
    i = (np.clip(s, 0, 1) * 255).astype(int)
    c = g[i] * (1 - a[..., None]) + b[i] * a[..., None]
    return np.clip(c + bg * (1 - a[..., None] * OCCL), 0, 1)


def grade(raw: np.ndarray, meta: dict) -> tuple[np.ndarray, np.ndarray, float]:
    """HDR energy to stored 0..1 values, with bloom and a clean frame border."""
    e = raw[..., 0].astype(np.float32)
    a = np.clip(raw[..., 1].astype(np.float32), 0, 1)
    n, h, w = e.shape
    k = meta.get("bloom", 0.55)
    unit = w / meta["span"]
    if k > 0:
        src = np.minimum(e, 6.0)
        for sig, wt in ((0.035, 0.5), (0.11, 0.32), (0.3, 0.2)):
            e = e + k * wt * np.stack([gaussian_filter(f, sig * unit) for f in src])
    s = 1 - np.exp(-e * meta.get("expo", 1.25))
    m = max(3, int(min(w, h) * 0.035))

    def edge(z: int) -> np.ndarray:
        x = np.minimum(np.arange(z), np.arange(z)[::-1]) / m
        x = np.clip(x, 0, 1)
        return x * x * (3 - 2 * x)

    mask = edge(h)[:, None] * edge(w)[None, :]
    border = np.concatenate([s[:, m, m:-m], s[:, -m - 1, m:-m], s[:, m:-m, m], s[:, m:-m, -m - 1]], 1)
    return s * mask, a * mask, float(border.max())


def quality(s: np.ndarray, a: np.ndarray, meta: dict, border: float) -> tuple[list[str], dict]:
    """Objective checks. They do not judge beauty, so look at the sheet too."""
    out = []
    tot = s.mean((1, 2)) + a.mean((1, 2))
    peak = tot.max() + 1e-9
    if border > 0.16:
        out.append(f"CLIPPED: light {border:.2f} reaches the frame border. Raise span or shrink the effect.")
    if s.max() < 0.75:
        out.append(f"DIM: peak value {s.max():.2f}. A bright core needs 0.9 or more.")
    if meta.get("loop"):
        d = np.abs(np.diff(np.concatenate([s, s[:1]]), axis=0)).mean((1, 2))
        if len(s) == meta["frames"] and d[-1] > 1.8 * np.median(d) + 1e-4:
            out.append(f"LOOP JUMP: last to first frame differs {d[-1] / np.median(d):.1f}x more than a normal step.")
    elif tot[-1] > 0.12 * peak:
        out.append(f"NO FADE: the last frame still has {100 * tot[-1] / peak:.0f}% of the peak. End near zero.")
    white = float((s > 0.97).mean(0).max())
    if (s.max(0) > 0.97).mean() > 0.3:
        out.append("BLOWN OUT: over 30% of the frame turns white. Lower the gain.")
    used = float((np.maximum(s, a).max(0) > 0.05).mean())
    if used < 0.22:
        out.append(f"SMALL: the effect uses {100 * used:.0f}% of the frame. Lower span to gain detail.")
    return out, dict(peak=round(float(s.max()), 2), used=round(used, 2), white=round(white, 2),
                     curve=[round(float(x / peak), 2) for x in tot])


def ground(h: int, w: int, seed: int = 1) -> np.ndarray:
    r = np.random.default_rng(seed)
    n = sum(gaussian_filter(r.normal(size=(h, w)), s, mode="wrap") * s for s in (2, 7, 22))
    return np.clip(np.array(GROUND)[None, None] / 255 * (1 + n[..., None] * 0.35), 0, 1)


def sheet(s: np.ndarray, a: np.ndarray, meta: dict, path: str) -> None:
    n, h, w = s.shape
    cw = 256 if w <= h * 1.4 else 384
    ch = int(cw * h / w)
    cols = 1024 // cw
    rows = math.ceil(n / cols)
    key = int(np.argmax((s ** 2).mean((1, 2))))
    big_w = 1024 if w > h * 1.4 else 640
    big_h = int(big_w * h / w)
    img = Image.new("RGB", (1024, rows * ch + big_h + 26), (18, 22, 22))
    dr = ImageDraw.Draw(img)

    def cell(i: int, cw: int, ch: int) -> Image.Image:
        S = np.asarray(Image.fromarray((s[i] * 255).astype(np.uint8)).resize((cw, ch), Image.LANCZOS), float) / 255
        A = np.asarray(Image.fromarray((a[i] * 255).astype(np.uint8)).resize((cw, ch), Image.LANCZOS), float) / 255
        im = Image.fromarray((colour(S, A, meta["palette"], ground(ch, cw)) * 255).astype(np.uint8))
        d = ImageDraw.Draw(im)
        ax, ay = meta.get("anchor", (0.5, 0.5))
        u = cw / meta["span"]
        x, y = ax * cw, (1 - ay) * ch
        d.ellipse([x - .35 * u, y - .28 * u, x + .35 * u, y + .28 * u], outline=(120, 135, 130))
        return im

    for i in range(n):
        x, y = (i % cols) * cw, (i // cols) * ch
        img.paste(cell(i, cw, ch), (x, y))
        dr.text((x + 5, y + 3), f"f{meta['index'][i]}", fill=(210, 220, 210))
    img.paste(cell(key, big_w, big_h), (0, rows * ch + 26))
    dr.text((5, rows * ch + 7), f"{meta['id']}  frame {meta['index'][key]} large. The small ellipse is a hero's footprint.", fill=(210, 220, 210))
    img.save(path)


def pack(s: np.ndarray, a: np.ndarray, meta: dict) -> tuple[tuple[int, int], int]:
    n, h, w = s.shape
    cover = float(a.max()) > 0.02
    k = 2 if cover else 1
    # Many phones refuse textures above 4096, so this picks the grid with the shortest long side.
    cols = min(range(1, min(n, 4096 // w) + 1), key=lambda c: (max(c * w, math.ceil(n / c) * h * k), c * w))
    rows = math.ceil(n / cols)
    if max(cols * w, rows * h * k) > 4096:
        print("CHECK TOO BIG: the sheet is larger than 4096. Lower the frame count or size.")
    grid = np.zeros((rows * h * (2 if cover else 1), cols * w), np.uint8)
    for i in range(n):
        x, y = (i % cols) * w, (i // cols) * h
        grid[y:y + h, x:x + w] = (s[i] * 255 + 0.5).astype(np.uint8)
        if cover:
            grid[y + rows * h:y + rows * h + h, x:x + w] = (a[i] * 255 + 0.5).astype(np.uint8)
    base = os.path.join(ROOT, "public", "fx", meta["id"])
    os.makedirs(os.path.dirname(base), exist_ok=True)
    Image.fromarray(grid, "L").save(base + ".webp", quality=meta.get("quality", 78), method=6)
    info = dict(id=meta["id"], w=w, h=h, n=n, cols=cols, rows=rows, cover=cover, loop=bool(meta.get("loop")),
                fps=meta.get("fps", 30), span=meta["span"], view=meta.get("view", "top"),
                anchor=list(meta.get("place", meta.get("anchor", (0.5, 0.5)))), palette=meta["palette"])
    json.dump(info, open(base + ".json", "w"))
    return grid.shape, os.path.getsize(base + ".webp")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("id")
    ap.add_argument("--draft", action="store_true")
    ap.add_argument("--only")
    ap.add_argument("--pack", action="store_true")
    o = ap.parse_args()
    out = os.path.join(ROOT, "build", "vfx", o.id)
    os.makedirs(out, exist_ok=True)
    full = not (o.draft or o.only)
    t0 = time.time()
    if not o.pack:
        args = dict(file=os.path.join(HERE, "effects", o.id + ".py"), out=out, scale=0.5 if o.draft else 1.0,
                    step=2 if o.draft else 1, samples=8 if o.draft else None,
                    only=[int(x) for x in o.only.split(",")] if o.only else None)
        with Slot():
            t0 = time.time()
            r = subprocess.run([BLENDER, "-b", "--factory-startup", "-noaudio", "-P", os.path.join(HERE, "run_blender.py"),
                                "--", json.dumps(args)], stdin=subprocess.DEVNULL, capture_output=True, text=True,
                               errors="replace", timeout=560)
        if "WX_OK" not in r.stdout:
            keep = [x for x in (r.stdout + r.stderr).splitlines() if not x.startswith(("Fra:", "Saved:", "Time:", "Blender "))]
            print("\n".join(keep[-28:]))
            sys.exit(1)
    meta = json.load(open(os.path.join(out, "meta.json")))
    meta.setdefault("id", o.id)
    spec = importlib.util.spec_from_file_location("e", os.path.join(HERE, "effects", o.id + ".py"))
    if o.pack:  # Post settings may change without a new render.
        try:
            sys.modules.setdefault("bpy", type(sys)("bpy"))
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            meta.update({k: v for k, v in m.META.items() if k in ("bloom", "expo", "palette", "fps", "quality", "place")})
        except Exception:
            pass
    raw = np.load(os.path.join(out, "raw.npy"))
    if full and raw.shape[:3] != (meta["frames"], meta["size"][1], meta["size"][0]):
        # The last render was a draft or a single frame. Its sheet would not fit the manifest of the game.
        sys.exit(f"{o.id}: the last render is not a full one. Run fx.py {o.id} without options first.")
    s, a, border = grade(raw, meta)
    warn, info = quality(s, a, meta, border)
    sheet(s, a, meta, os.path.join(out, "sheet.png"))
    print(f"{o.id}: {len(s)} frames in {time.time() - t0:.0f}s")
    print("curve", info.pop("curve"))
    print("stats", info)
    if full:
        shape, size = pack(s, a, meta)
        print(f"packed {shape[1]}x{shape[0]} {size // 1024} KB -> public/fx/{o.id}.webp")
    for x in warn:
        print("CHECK", x)
    print("LOOK AT", os.path.join(out, "sheet.png").replace("\\", "/"))


if __name__ == "__main__":
    main()
