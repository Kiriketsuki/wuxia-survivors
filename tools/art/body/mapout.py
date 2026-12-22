"""Turns the projected spots into src/data/bodymap.json and draws the check sheets."""
from __future__ import annotations

import colorsys
import json
import math
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt, map_coordinates

import frames as F

W, H = F.IMG_W, F.IMG_H
TAP = 0.045          # smallest gap a thumb can separate, in image heights
XY = tuple[float, float]


def inset(mask: np.ndarray) -> tuple:
    """Gives a function that moves a pixel position to at least `gap` pixels inside the body."""
    big = cv2.resize(mask, (W, H), interpolation=cv2.INTER_AREA)
    d = distance_transform_edt(big > 0.5) - distance_transform_edt(big <= 0.5)
    gy, gx = np.gradient(cv2.GaussianBlur(d.astype(np.float32), (0, 0), 1.0))

    def at(f: np.ndarray, p: np.ndarray) -> float:
        return float(map_coordinates(f, [[p[1]], [p[0]]], order=1, mode="nearest")[0])

    def fix(x: float, y: float, gap: float) -> tuple[float, float, float]:
        p = np.array([x * W - 0.5, y * H - 0.5])
        start = p.copy()
        for _ in range(80):
            now = at(d, p)
            if now >= gap:
                break
            g = np.array([at(gx, p), at(gy, p)])
            if np.linalg.norm(g) < 0.25 and now > 0:
                break      # the ridge of a thin finger: there is no deeper place
            p = p + 0.4 * g / max(np.linalg.norm(g), 1e-3)
        return (p[0] + 0.5) / W, (p[1] + 0.5) / H, float(np.linalg.norm(p - start))

    return fix, lambda x, y: at(d, np.array([x * W - 0.5, y * H - 0.5]))


def spline(way: np.ndarray, pins: list[int]) -> np.ndarray:
    """A centripetal Catmull-Rom curve with 12 to 40 vertices. Every pinned way point is a vertex."""
    n, fine = len(way) - 1, 24
    p = np.concatenate([[2 * way[0] - way[1]], way, [2 * way[-1] - way[-2]]])
    out = [way[0]]
    for i in range(n):
        q = p[i:i + 4]
        t = np.concatenate([[0], np.cumsum(np.maximum(np.linalg.norm(np.diff(q, axis=0), axis=1), 1e-3) ** 0.5)])
        for u in np.linspace(t[1], t[2], fine + 1)[1:]:
            a = [q[k] * (t[k + 1] - u) / (t[k + 1] - t[k]) + q[k + 1] * (u - t[k]) / (t[k + 1] - t[k]) for k in range(3)]
            b = [a[k] * (t[k + 2] - u) / (t[k + 2] - t[k]) + a[k + 1] * (u - t[k]) / (t[k + 2] - t[k]) for k in range(2)]
            out.append(b[0] * (t[2] - u) / (t[2] - t[1]) + b[1] * (u - t[1]) / (t[2] - t[1]))
    c = np.array(out)
    # Vertices go where the curve bends most, so 40 of them are enough for the longest channel.
    keep = sorted({0, len(c) - 1, *(k * fine for k in pins)})
    while len(keep) < 40:
        worst, at = 0.0, -1
        for i0, i1 in zip(keep, keep[1:]):
            if i1 - i0 < 2:
                continue
            seg, d = c[i0 + 1:i1] - c[i0], c[i1] - c[i0]
            u = np.clip(seg @ d / max(d @ d, 1e-9), 0, 1)
            e = np.linalg.norm(seg - u[:, None] * d, axis=1)
            # A long straight span also earns a vertex, so the game can light the line step by step.
            score = max(e.max(), np.linalg.norm(d) / 400)
            if score > worst:
                k = int(e.argmax()) if e.max() > np.linalg.norm(d) / 400 else len(e) // 2
                worst, at = score, i0 + 1 + k
        if at < 0 or (worst < 0.12 and len(keep) >= 12):
            break
        keep = sorted([*keep, at])
    return c[keep]


def spread(pts: np.ndarray) -> np.ndarray:
    """Moves tap targets apart until each pair has the thumb gap. The points stay where they are."""
    want = TAP * H * 1.005
    q = pts.copy()
    for _ in range(4000):
        moved = False
        for i in range(len(q)):
            for j in range(i + 1, len(q)):
                d = q[j] - q[i]
                r = np.linalg.norm(d)
                if r < want:
                    push = (want - r) / 2 * d / max(r, 1e-6)
                    q[i], q[j] = q[i] - push, q[j] + push
                    moved = True
        if not moved:
            break
    return q


def build(work: str, root: str) -> dict:
    raw = json.load(open(os.path.join(work, "spots.json")))
    mer = json.load(open(os.path.join(root, "src", "data", "meridians.json"), encoding="utf-8"))
    tools = {s: inset(cv2.imread(os.path.join(work, f"normal_{s}.png"), cv2.IMREAD_UNCHANGED)[..., 3].astype(np.float32) / 65535)
             for s in ("front", "back")}
    points: dict[str, dict] = {}
    for v in mer:
        for p in v["points"]:
            r = raw["points"][p["code"]]
            x, y, went = tools[r["side"]][0](r["x"], r["y"], 5.0)
            if went > 9:
                print(f"  {p['code']}: moved {went:.0f} px to reach the body")
            points[p["code"]] = {"side": r["side"], "x": round(x, 4), "y": round(y, 4)}
    paths: dict[str, list] = {}
    for v in mer:
        runs = []
        used = set()
        for run in raw["paths"][v["id"]]:
            side = run[0]["side"]
            way = []
            for w in run:
                if w["side"] != side:
                    raise ValueError(f"{v['id']}: {w.get('code')} is on the other side of its run")
                if "code" in w:
                    used.add(w["code"])
                    way.append((points[w["code"]]["x"], points[w["code"]]["y"]))
                else:
                    way.append(tools[side][0](w["x"], w["y"], 4.0)[:2])
            d = spline(np.array(way) * [W, H], [i for i, w in enumerate(run) if "code" in w]) / [W, H]
            off = [i for i, q in enumerate(d) if tools[side][1](*q) < 0.5]
            if off:
                print(f"  {v['id']} run {len(runs)}: vertices off the body {off}")
            runs.append({"side": side, "d": [[round(float(a), 4), round(float(b), 4)] for a, b in d]})
        lost = [p["code"] for p in v["points"] if p["code"] not in used]
        if lost:
            print(f"  {v['id']}: the path misses {lost}")
        paths[v["id"]] = runs
        for side in ("front", "back"):
            codes = [p["code"] for p in v["points"] if points[p["code"]]["side"] == side]
            true = np.array([[points[c]["x"] * W, points[c]["y"] * H] for c in codes]).reshape(-1, 2)
            for i in range(len(codes)):
                for j in range(i + 1, len(codes)):
                    gap = np.linalg.norm(true[i] - true[j]) / H
                    if gap < TAP:
                        print(f"  close: {v['id']} {codes[i]}-{codes[j]} {gap:.3f}")
            for c, t, q in zip(codes, true, spread(true)):
                if np.linalg.norm(t - q) > 0.5:
                    points[c]["tap"] = [round(float(q[0] / W), 4), round(float(q[1] / H), 4)]
    return {"points": points, "paths": paths}


def colours(mer: list[dict]) -> dict[str, tuple[int, int, int]]:
    out = {}
    for i, v in enumerate(mer):
        c = colorsys.hsv_to_rgb((i * 0.381966) % 1, 0.55, 1.0)
        out[v["id"]] = tuple(int(255 * k) for k in c)
    return out


def font(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", size)


def tile(root: str, m: dict, mer: list[dict], side: str, box: tuple[float, float, float, float], scale: float,
         only: str | None = None, text: int = 13, taps: bool = False) -> Image.Image:
    """Draws one part of a view with its channels. The box is in fractions of the image."""
    pic = Image.open(os.path.join(root, "public", "art", f"body_{side}.webp")).convert("RGBA")
    x0, y0, x1, y1 = box[0] * W, box[1] * H, box[2] * W, box[3] * H
    size = (int((x1 - x0) * scale), int((y1 - y0) * scale))
    im = pic.resize(size, Image.LANCZOS, box=(x0, y0, x1, y1))
    base = Image.new("RGBA", size, (14, 19, 21, 255))
    base.alpha_composite(im)
    d = ImageDraw.Draw(base)
    pen = colours(mer)
    to = lambda x, y: ((x * W - x0) * scale, (y * H - y0) * scale)  # noqa: E731
    for v in mer:
        if only and v["id"] != only:
            continue
        for run in m["paths"][v["id"]]:
            if run["side"] == side:
                d.line([to(*q) for q in run["d"]], fill=pen[v["id"]], width=max(1, round(scale)), joint="curve")
    busy: list[tuple[float, float, float, float]] = []
    seen = {}
    for v in mer:
        if only and v["id"] != only:
            continue
        for p in v["points"]:
            q = m["points"][p["code"]]
            if q["side"] != side or not (box[0] <= q["x"] <= box[2] and box[1] <= q["y"] <= box[3]):
                continue
            x, y = to(q["x"], q["y"])
            r = 2.2 + scale * 0.8
            d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255), outline=pen[v["id"]], width=2)
            if taps and "tap" in q:
                tx, ty = to(*q["tap"])
                d.line([x, y, tx, ty], fill=(255, 255, 255), width=1)
                d.ellipse([tx - 9, ty - 9, tx + 9, ty + 9], outline=(255, 255, 255))
            seen[p["code"]] = (x, y, v["id"])
    fnt = font(text)
    for code, (x, y, vid) in sorted(seen.items(), key=lambda k: k[1][1]):
        w = d.textlength(code, font=fnt)
        # The label takes the nearest free place round its point.
        for k in range(240):
            rad = 10 + 3.0 * (k // 12)
            a = math.radians(30 * (k % 12))
            cx, cy = x + (rad + w / 2) * math.cos(a), y + (rad + text / 2) * math.sin(a)
            b = (cx - w / 2 - 1, cy - text / 2 - 1, cx + w / 2 + 1, cy + text / 2 + 1)
            if b[0] < 0 or b[1] < 0 or b[2] > size[0] or b[3] > size[1]:
                continue
            if any(b[0] < o[2] and o[0] < b[2] and b[1] < o[3] and o[1] < b[3] for o in busy):
                continue
            if any(b[0] - 3 < px < b[2] + 3 and b[1] - 3 < py < b[3] + 3 for px, py, _ in seen.values()):
                continue
            busy.append(b)
            d.line([x, y, cx, cy], fill=(150, 160, 160), width=1)
            d.rectangle(b, fill=(14, 19, 21))
            d.text((b[0] + 1, b[1]), code, font=fnt, fill=pen[vid])
            break
    return base


# Close views: name, side, box.
ZOOMS = [("head", "front", (0.36, 0.02, 0.64, 0.24)), ("hand", "front", (0.72, 0.385, 1.0, 0.605)), ("foot", "front", (0.46, 0.79, 0.74, 1.0)),
         ("head", "back", (0.36, 0.02, 0.64, 0.24)), ("hand", "back", (0.72, 0.385, 1.0, 0.605)), ("foot", "back", (0.46, 0.79, 0.74, 1.0))]


def run(work: str, root: str) -> None:
    m = build(work, root)
    out = os.path.join(root, "src", "data", "bodymap.json")
    lines = ['{\n  "points": {']
    lines.append(",\n".join(f"    {json.dumps(k)}: {json.dumps(v)}" for k, v in m["points"].items()))
    lines.append('  },\n  "paths": {')
    lines.append(",\n".join(f"    {json.dumps(k)}: {json.dumps(v)}" for k, v in m["paths"].items()))
    lines.append("  }\n}\n")
    open(out, "w", encoding="utf-8").write("\n".join(lines))
    mer = json.load(open(os.path.join(root, "src", "data", "meridians.json"), encoding="utf-8"))
    art = os.path.join(root, "build", "art")
    s = 1.6
    figs = [tile(root, m, mer, side, (0, 0, 1, 1), s) for side in ("front", "back")]
    zw = int(0.28 * W * (figs[0].height - 30) / (0.65 * H))
    sheet = Image.new("RGB", (figs[0].width * 2 + zw * 2 + 30, figs[0].height), (8, 11, 12))
    for i, im in enumerate(figs):
        sheet.paste(im.convert("RGB"), (i * figs[0].width, 0))
    ys = [0, 0]
    for name, side, box in ZOOMS:
        im = tile(root, m, mer, side, box, 5.0, text=22).convert("RGB")
        im.save(os.path.join(work, f"zoom_{side}_{name}.png"))
        small = im.resize((zw, int(im.height * zw / im.width)), Image.LANCZOS)
        i = 0 if side == "front" else 1
        sheet.paste(small, (figs[0].width * 2 + 15 + i * (zw + 10), ys[i]))
        ys[i] += small.height + 10
    sheet.save(os.path.join(art, "body_check.png"))
    each = Image.new("RGB", (10 * 430, 2 * 400), (8, 11, 12))
    for i, v in enumerate(mer):
        pair = Image.new("RGB", (425, 395))
        for j, side in enumerate(("front", "back")):
            pair.paste(tile(root, m, mer, side, (0.0, 0, 1, 1), 0.30, v["id"], 11).convert("RGB"), (j * 213, 0))
        ImageDraw.Draw(pair).text((4, 2), v["id"], font=font(14), fill=(255, 255, 255))
        each.paste(pair, (i % 10 * 430, i // 10 * 400))
    each.save(os.path.join(art, "body_vessels.png"))
