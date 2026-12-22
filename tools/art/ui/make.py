"""Render the interface art in Blender and write it to public/art.

  python tools/art/ui/make.py stroke_a enso     these pieces
  python tools/art/ui/make.py masks             every CSS mask
  python tools/art/ui/make.py icon logo         the app icon and the title lettering
  python tools/art/ui/make.py icon --grade      colour again from the last render

build/ui/<piece>.png shows each result on the dark ground of the game.
"""
import json
import os
import subprocess
import sys
import time

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path[:0] = [HERE, os.path.join(ROOT, "tools", "vfx")]
from fx import BLENDER, Slot  # noqa: E402

MASKS = ["stroke_a", "stroke_b", "stroke_thin", "edge", "enso", "seal", "card"]
OUT = os.path.join(ROOT, "public", "art")
# The large icon sources stay out of public/, because everything there ships with the web page.
ICONS = os.path.join(ROOT, "assets")
TMP = os.path.join(ROOT, "build", "ui")
DARK = (13, 21, 22)
MASK_KB, LOGO_KB = 60, 200


def render(piece: str, scene: str, scale: float = 1.0, only: list[int] | None = None) -> None:
    out = os.path.join(TMP, piece)
    os.makedirs(out, exist_ok=True)
    args = dict(file=os.path.join(HERE, scene + ".py"), out=out, scale=scale, step=1, samples=None, only=only)
    with Slot():
        t0 = time.time()
        r = subprocess.run([BLENDER, "--factory-startup", "-b", "-noaudio", "-P", os.path.join(ROOT, "tools", "vfx", "run_blender.py"),
                            "--", json.dumps(args)], stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace",
                           timeout=560, env={**os.environ, "UI_PIECE": piece})
    if "WX_OK" not in r.stdout:
        print("\n".join((r.stdout + r.stderr).splitlines()[-30:]))
        sys.exit(1)
    print(f"{piece}: rendered in {time.time() - t0:.0f}s")


def load(piece: str) -> np.ndarray:
    """Layers as (n, h, w, 2) with energy and alpha."""
    return np.load(os.path.join(TMP, piece, "raw.npy")).astype(np.float32)


def shrink(a: np.ndarray, w: int, h: int) -> np.ndarray:
    return np.asarray(Image.fromarray(a.astype(np.float32), "F").resize((w, h), Image.BOX))


def save_webp(rgba: np.ndarray, path: str, limit_kb: int, quality: int = 85) -> None:
    """Lower the alpha quality in steps until the file fits its budget."""
    im = Image.fromarray(rgba, "RGBA")
    for aq in (100, 90, 80, 70, 60, 50, 40):
        im.save(path, quality=quality, alpha_quality=aq, method=6)
        if os.path.getsize(path) <= limit_kb * 1024:
            break
    print(f"  {os.path.relpath(path, ROOT)} {im.size} {os.path.getsize(path) / 1024:.1f} KB, alpha quality {aq}")


def on_dark(path: str, name: str) -> None:
    im = Image.open(path).convert("RGBA")
    bg = Image.new("RGBA", im.size, (*DARK, 255))
    Image.alpha_composite(bg, im).convert("RGB").save(os.path.join(TMP, name + ".png"))


def mask(piece: str) -> None:
    a = load(piece)[0, ..., 1]
    h, w = a.shape[0] // 2, a.shape[1] // 2
    a = np.clip(shrink(a, w, h), 0, 1)
    if piece == "edge":
        a[-4:] = 1.0  # The sheet below must join without a line.
    out = np.full((h, w, 4), 255, np.uint8)
    out[..., 3] = (a * 255 + 0.5).astype(np.uint8)
    path = os.path.join(OUT, "ui", piece + ".webp")
    save_webp(out, path, MASK_KB, 20)
    on_dark(path, piece)


def main() -> None:
    names = [a for a in sys.argv[1:] if not a.startswith("-")]
    names = [q for n in names for q in (MASKS if n == "masks" else [n])]
    os.makedirs(os.path.join(OUT, "ui"), exist_ok=True)
    os.makedirs(TMP, exist_ok=True)
    for n in names:
        if "--grade" not in sys.argv:
            render(n, "masks" if n in MASKS else n, only=[0] if n in MASKS else None)
        if n in MASKS:
            mask(n)
        else:
            import grade
            getattr(grade, n)(load(n))


if __name__ == "__main__":
    main()
