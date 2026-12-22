"""Cut the fonts down to the characters that the game shows, and write WOFF2 files to public/fonts.

Run it again after a change to Chinese text: python tools/art/fonts.py
"""
import glob
import os
import re

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "tools", "art", "fonts")
OUT = os.path.join(ROOT, "public", "fonts")
LATIN = "".join(chr(c) for c in range(0x20, 0x7F)) + "\u2019\u2018\u201c\u201d\u2026\u00d7\u00b7\u2212\u2192"


def used_hanzi() -> str:
    text = ""
    for ext in ("ts", "tsx", "json", "css"):
        for path in glob.glob(os.path.join(ROOT, "src", "**", f"*.{ext}"), recursive=True):
            text += open(path, encoding="utf8").read()
    return "".join(sorted(set(re.findall(r"[\u3400-\u9fff]", text))))


def cut(src: str, out: str, chars: str) -> None:
    opt = subset.Options()
    opt.flavor = "woff2"
    opt.layout_features = ["kern", "liga", "tnum", "lnum", "pnum"]
    opt.drop_tables += ["DSIG"]
    font = TTFont(src)
    cmap = font.getBestCmap()
    missing = [c for c in chars if ord(c) not in cmap]
    s = subset.Subsetter(opt)
    s.populate(text=chars)
    s.subset(font)
    path = os.path.join(OUT, out)
    subset.save_font(font, path, opt)
    if out == "brush.woff2":
        # A unit test compares this list with the text in src/, so a new name cannot ship with a broken character.
        kept = "".join(c for c in chars if c not in missing)
        with open(os.path.join(SRC, "brush-chars.txt"), "w", encoding="utf8", newline="\n") as fh:
            fh.write(kept + "\n")
    print(f"{out}: {len(chars)} characters, {os.path.getsize(path) // 1024} KB", ("MISSING " + ascii("".join(missing))) if missing else "")


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    cut(os.path.join(ROOT, "tools/vfx/fonts/MaShanZheng-Regular.ttf"), "brush.woff2", used_hanzi() + "0123456789")
    cut(os.path.join(SRC, "Alegreya.ttf"), "alegreya.woff2", LATIN)
    for w in ("Regular", "Medium", "Bold", "ExtraBold"):
        cut(os.path.join(SRC, f"AlegreyaSans-{w}.ttf"), f"alegreya-sans-{w.lower()}.woff2", LATIN)


if __name__ == "__main__":
    main()
