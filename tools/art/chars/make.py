"""Render, ink and pack the characters.

  python tools/art/chars/make.py shen bailu   render these, then pack the sheet from everything on disk
  python tools/art/chars/make.py              render all of them
  python tools/art/chars/make.py --ink shen   run only the ink step again

Results: public/art/chars.webp, public/art/chars.json, build/art/chars_preview.png and
build/art/chars/<id>_view.png (4x and real size).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / "build" / "art" / "chars"
ART = ROOT / "public" / "art"
sys.path[:0] = [str(HERE), str(ROOT / "tools" / "vfx")]
sys.dont_write_bytecode = True

from cast import CAST  # noqa: E402
from fx import BLENDER, Slot, ground  # noqa: E402
from ink import ink  # noqa: E402

SUPER = 4
WIDE = 2048
REAL = 55 / 105  # A 1.7 unit hero covers 105 sheet pixels and 55 screen pixels.


def render(ids: list[str]) -> None:
    args = dict(ids=ids, out=str(OUT), super=SUPER)
    with Slot():
        r = subprocess.run([BLENDER, "-b", "--factory-startup", "-noaudio", "-P", str(HERE / "render_blender.py"),
                            "--", json.dumps(args)], stdin=subprocess.DEVNULL, capture_output=True, text=True,
                           errors="replace", timeout=560)
    if "CHARS_OK" not in r.stdout:
        keep = [x for x in (r.stdout + r.stderr).splitlines() if not x.startswith(("Fra:", "Saved:", "Time:"))]
        sys.exit("\n".join(keep[-25:]))


def over(rgba: np.ndarray, bg: np.ndarray) -> np.ndarray:
    return rgba[..., :3] * rgba[..., 3:] + bg * (1 - rgba[..., 3:])


def scaled(rgba: np.ndarray, k: float) -> np.ndarray:
    """Resize with premultiplied alpha, as the GPU does it."""
    pre = np.dstack([rgba[..., :3] * rgba[..., 3:], rgba[..., 3]]).astype(np.float32)
    size = (round(rgba.shape[1] * k), round(rgba.shape[0] * k))
    ch = [np.asarray(Image.fromarray(pre[..., i]).resize(size, Image.LANCZOS if k < 1 else Image.BICUBIC)) for i in range(4)]
    p = np.clip(np.dstack(ch), 0, 1)
    return np.dstack([p[..., :3] / np.maximum(p[..., 3:], 1e-4), p[..., 3]])


def load(name: str) -> np.ndarray:
    return np.asarray(Image.open(OUT / f"{name}.png"), float) / 255


def strip(name: str) -> np.ndarray:
    s = CAST[name]
    im = load(name)
    return im.reshape(s.h, s.n, s.w, 4).transpose(1, 0, 2, 3)


def view(name: str) -> None:
    """Four frames at 4x, then all frames at sheet size and at real size."""
    fr = strip(name)
    s = CAST[name]
    k = 4 if s.w < 200 else 2.6
    rows = [np.hstack([scaled(fr[i], k) for i in (0, 2)]), np.hstack([scaled(f, 1) for f in fr]),
            np.hstack([scaled(f, REAL) for f in fr])]
    w = max(r.shape[1] for r in rows)
    bg = ground(sum(r.shape[0] for r in rows), w)
    y = 0
    for r in rows:
        bg[y:y + r.shape[0], :r.shape[1]] = over(r, bg[y:y + r.shape[0], :r.shape[1]])
        y += r.shape[0]
    Image.fromarray((np.clip(bg, 0, 1) * 255).astype(np.uint8)).save(OUT / f"{name}_view.png")


def check(name: str) -> None:
    fr = strip(name)
    edge = max(fr[:, 0, :, 3].max(), fr[:, -1, :, 3].max(), fr[:, :, 0, 3].max(), fr[:, :, -1, 3].max())
    ys = np.where(fr[..., 3].max((0, 2)) > 0.5)[0]
    xs = np.where(fr[..., 3].max((0, 1)) > 0.03)[0] - CAST[name].w * CAST[name].anchor[0]
    d = np.abs(np.diff(np.concatenate([fr, fr[:1]]), axis=0)).mean((1, 2, 3))
    print(f"{name}: rows {ys.min()}-{ys.max()} columns {xs.min():.0f} to {xs.max():.0f} edge {edge:.2f} loop step {d[-1] / np.median(d):.2f}"
          + ("  CLIPPED" if edge > 0.05 else ""))


def pack() -> None:
    names = [n for n in CAST if (OUT / f"{n}.png").exists()]
    x = y = tall = 0
    spots: dict[str, dict[str, object]] = {}
    for n in sorted(names, key=lambda q: -CAST[q].h):  # Rows of equal height leave no holes.
        s = CAST[n]
        if x + s.w * s.n > WIDE:
            x, y, tall = 0, y + tall, 0
        spots[n] = dict(x=x, y=y, w=s.w, h=s.h, n=s.n, fps=s.fps, span=s.span, anchor=list(s.anchor))
        x, tall = x + s.w * s.n, max(tall, s.h)
    print("sheet needs", y + tall)
    sheet = np.zeros((y + tall, WIDE, 4))
    for n, p in spots.items():
        im = load(n)
        sheet[p["y"]:p["y"] + im.shape[0], p["x"]:p["x"] + im.shape[1]] = im
    ART.mkdir(parents=True, exist_ok=True)
    Image.fromarray((sheet * 255 + 0.5).astype(np.uint8), "RGBA").save(ART / "chars.webp", quality=90, method=6, exact=True)
    order = {n: spots[n] for n in CAST if n in spots}
    (ART / "chars.json").write_text(json.dumps(dict(image="chars.webp", w=WIDE, h=y + tall, sprites=order), indent=1))


def preview() -> None:
    names = [n for n in CAST if (OUT / f"{n}.png").exists()]
    small = [scaled(strip(n)[1], REAL) for n in names]
    big = [scaled(strip(n)[1], REAL * 3) for n in names]
    wide = 1500

    def lay(ims: list[np.ndarray]) -> list[tuple[int, int, np.ndarray]]:
        out, x, y, row = [], 0, 0, []
        for im in ims + [None]:
            if im is None or x + im.shape[1] > wide:
                t = max(r[1].shape[0] for r in row)
                out += [(a, y + t - b.shape[0], b) for a, b in row]
                x, y, row = 0, y + t, []
            if im is not None:
                row.append((x, im))
                x += im.shape[1]
        return out

    a, b = lay(small), lay(big)
    ha = max(p[1] + p[2].shape[0] for p in a) + 10
    hb = max(p[1] + p[2].shape[0] for p in b)
    bg = ground(ha + hb, wide)
    for x, y, im in a + [(q[0], q[1] + ha, q[2]) for q in b]:
        h, w = im.shape[:2]
        bg[y:y + h, x:x + w] = over(im, bg[y:y + h, x:x + w])
    Image.fromarray((np.clip(bg, 0, 1) * 255).astype(np.uint8)).save(OUT.parent / "chars_preview.png")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--ink", action="store_true", help="skip Blender")
    o = ap.parse_args()
    bad = [i for i in o.ids if i not in CAST]
    if bad:
        sys.exit(f"Unknown figure: {', '.join(bad)}. Known figures: {', '.join(CAST)}.")
    ids = o.ids or list(CAST)
    OUT.mkdir(parents=True, exist_ok=True)
    for n in ids:
        if not o.ink:
            render([n])
        raw = np.load(OUT / f"{n}.npy")
        im = np.hstack([ink(f, SUPER, CAST[n].line) for f in raw])
        Image.fromarray((im * 255 + 0.5).astype(np.uint8), "RGBA").save(OUT / f"{n}.png")
        check(n)
        view(n)
    pack()
    preview()


if __name__ == "__main__":
    main()
