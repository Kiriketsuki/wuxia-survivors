"""Makes the acupoint map.

  python tools/art/body/make.py            sculpt, place, render, finish, check
  python tools/art/body/make.py --points   place the points again and redraw the check sheet
  python tools/art/body/make.py --finish   grade the last render again

Results: public/art/body_front.webp, public/art/body_back.webp, src/data/bodymap.json,
build/art/body_check.png.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
WORK = os.path.join(ROOT, "build", "art", "body")
sys.path[:0] = [HERE, os.path.join(ROOT, "tools", "vfx")]
sys.dont_write_bytecode = True
from fx import BLENDER, Slot  # noqa: E402


def blender(samples: int) -> None:
    with Slot():
        r = subprocess.run([BLENDER, "-b", "--factory-startup", "-noaudio", "-P", os.path.join(HERE, "scene.py"), "--", WORK, str(samples)],
                           stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace")
    keep = [x for x in r.stdout.splitlines() + r.stderr.splitlines() if x.startswith(("MISSES", "HIDDEN", "BODY_OK", "Traceback", "  File", "Error")) or "Error" in x]
    print("\n".join(keep))
    if "BODY_OK" not in r.stdout:
        sys.exit("Blender did not finish. Read the lines above.")


def main() -> None:
    os.makedirs(WORK, exist_ok=True)
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "":
        subprocess.run([sys.executable, os.path.join(HERE, "sculpt.py"), os.path.join(WORK, "field.npz"), "0.0025"], check=True)
    if mode != "--finish":
        blender(0 if mode == "--points" else 48)
    import finish
    import mapout
    if mode != "--points":
        finish.run(WORK, os.path.join(ROOT, "public", "art"))
    mapout.run(WORK, ROOT)


if __name__ == "__main__":
    main()
