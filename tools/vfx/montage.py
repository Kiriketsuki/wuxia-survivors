"""Draw every packed effect on one page, so the art lead can judge the set: build/vfx/montage.png."""
import glob
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fx import ROOT, colour, ground  # noqa: E402

CELL, COLS, SHOTS = 150, 3, (0.22, 0.42, 0.68)


def frames(base: str) -> tuple[dict, list[tuple[np.ndarray, np.ndarray]]]:
    """Read three frames of a packed sheet."""
    m = json.load(open(base + ".json"))
    im = np.asarray(Image.open(base + ".webp").convert("L"), float) / 255
    out = []
    for k in SHOTS:
        i = min(m["n"] - 1, int(m["n"] * k))
        x, y = (i % m["cols"]) * m["w"], (i // m["cols"]) * m["h"]
        e = im[y:y + m["h"], x:x + m["w"]]
        off = m["rows"] * m["h"]
        a = im[y + off:y + off + m["h"], x:x + m["w"]] if m["cover"] else np.zeros_like(e)
        out.append((e, a))
    return m, out


def main() -> None:
    want = sys.argv[1:]
    names = want or sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(ROOT, "public/fx/*.json")) if "manifest" not in p)
    cell = CELL * 2 if want else CELL
    cols = 1 if want and len(want) < 4 else COLS
    rows = -(-len(names) // cols)
    page = Image.new("RGB", (cols * cell * 3, rows * (cell + 14)), (14, 18, 18))
    d = ImageDraw.Draw(page)
    bg = ground(cell, cell)
    for n, name in enumerate(names):
        m, fr = frames(os.path.join(ROOT, "public/fx", name))
        x0, y0 = (n % cols) * cell * 3, (n // cols) * (cell + 14)
        d.text((x0 + 4, y0 + 1), name, fill=(220, 226, 214))
        for k, (e, a) in enumerate(fr):
            s = min(cell / m["w"], cell / m["h"])
            size = (max(1, int(m["w"] * s)), max(1, int(m["h"] * s)))
            E, A = (np.zeros((cell, cell)) for _ in range(2))
            ox, oy = (cell - size[0]) // 2, (cell - size[1]) // 2
            for src, dst in ((e, E), (a, A)):
                dst[oy:oy + size[1], ox:ox + size[0]] = np.asarray(Image.fromarray((src * 255).astype(np.uint8)).resize(size, Image.LANCZOS), float) / 255
            page.paste(Image.fromarray((colour(E, A, m["palette"], bg) * 255).astype(np.uint8)), (x0 + k * cell, y0 + 14))
    page.save(os.path.join(ROOT, "build/vfx/montage.png"))
    print("build/vfx/montage.png", page.size)


if __name__ == "__main__":
    main()
