"""Colour for the icon and the logo. It puts the Blender layers together with the game palettes."""
import os

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.optimize import minimize

from fx import PALETTES, ramp
from make import ICONS, LOGO_KB, OUT, TMP, save_webp

Arr = np.ndarray
# The game gold turns lemon yellow in large flat areas, so the lettering uses a redder ramp.
EMBER = dict(glow=[[0, "#000000"], [0.2, "#3a1600"], [0.45, "#cb720a"], [0.68, "#ffc24a"], [0.88, "#ffe3a0"], [1, "#fffbec"]],
             body=[[0, "#140b02"], [1, "#fff7cf"]])
RAMPS = {**PALETTES, "ember": EMBER}
ICON_LAYERS = ("back", "ink", "gold", "dragon", "blade", "hilt", "spark")  # The same order as icon.py.


def soft_clip(c: Arr) -> Arr:
    """Light above 1 spills into the other channels, so hot gold goes to white and keeps its hue."""
    over = np.maximum(c - 1, 0).sum(-1, keepdims=True)
    return np.clip(np.minimum(c, 1) + over * 0.45, 0, 1)


class Canvas:
    """Premultiplied light and what is left of the ground. The same formula as the game shader."""

    def __init__(self, h: int, w: int) -> None:
        self.rgb = np.zeros((h, w, 3), np.float32)
        self.left = np.ones((h, w), np.float32)

    def ink(self, a: Arr, colour: tuple[float, float, float]) -> None:
        self.rgb = self.rgb * (1 - a[..., None]) + np.array(colour, np.float32) / 255 * a[..., None]
        self.left = self.left * (1 - a)

    def light(self, e: Arr, a: Arr, palette: str, expo: float = 1.25, gain: float = 1.0) -> None:
        g, b = ramp(RAMPS[palette]["glow"]), ramp(RAMPS[palette]["body"])
        i = (np.clip(1 - np.exp(-e * expo), 0, 1) * 255).astype(int)
        a = np.clip(a, 0, 1)
        c = (g[i] * (1 - a[..., None]) + b[i] * a[..., None]) * gain
        self.rgb = self.rgb * (1 - a[..., None]) + c.astype(np.float32)
        self.left = self.left * (1 - a)

    def over(self, ground: Arr) -> Arr:
        return soft_clip(self.rgb + ground * self.left[..., None])

    def rgba(self) -> Arr:
        """Straight alpha. Light over a clear ground becomes cover, because PNG cannot add."""
        c = soft_clip(self.rgb)
        a = np.clip(np.maximum(1 - self.left, c.max(-1)), 0, 1)
        a = np.where(a < 0.006, 0, a)
        return np.concatenate([np.clip(c / np.maximum(a, 1e-4)[..., None], 0, 1), a[..., None]], -1)


def bloom(e: Arr, unit: float, sizes: tuple[tuple[float, float], ...], top: float = 5.0) -> Arr:
    s = np.minimum(e, top)
    return sum(w * gaussian_filter(s, k * unit) for k, w in sizes)


def resize(a: Arr, w: int, h: int) -> Arr:
    """Premultiplied resize of a float image with 3 or 4 channels."""
    x = a.astype(np.float32)
    if x.shape[-1] == 4:
        x = np.concatenate([x[..., :3] * x[..., 3:], x[..., 3:]], -1)
    x = np.stack([np.asarray(Image.fromarray(x[..., c], "F").resize((w, h), Image.LANCZOS)) for c in range(x.shape[-1])], -1)
    if x.shape[-1] == 4:
        k = np.clip(x[..., 3:], 0, 1)
        x = np.concatenate([np.where(k > 0.003, x[..., :3] / np.maximum(k, 1e-3), 0), k], -1)
    return np.clip(x, 0, 1)


def byte(a: Arr) -> Arr:
    return (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)


def subject(L: dict[str, Arr], u: float) -> Canvas:
    h, w = L["ink"].shape[:2]
    c = Canvas(h, w)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    x, y = (xx - w / 2) / u, (h / 2 - yy) / u
    ink = np.clip(L["ink"][..., 1], 0, 1)
    c.ink(np.clip(gaussian_filter(ink, 0.05 * u) * 0.55, 0, 1), (3, 8, 8))
    c.ink(ink * 0.92, (4, 9, 9))

    def coil(keep: Arr | float) -> None:
        """The brush stroke and the dragon. keep limits them to one part of the picture."""
        g, d = L["gold"], L["dragon"]
        c.light(g[..., 0] * keep, g[..., 1] * keep, "gold")
        shade = np.clip(gaussian_filter(d[..., 1], 0.10 * u) * 0.55, 0, 1) * keep
        c.ink(shade * (1 - np.clip(d[..., 1], 0, 1)), (10, 5, 1))
        c.light(d[..., 0] * keep, d[..., 1] * keep, "gold")

    # Most of the glow lies behind the coil. In front of it, it would wash out the scales.
    da = np.clip(L["dragon"][..., 1], 0, 1)
    hot = L["gold"][..., 0] * (1 - da) + L["dragon"][..., 0]
    c.light(bloom(hot, u, ((0.12, 0.22), (0.45, 0.16), (1.2, 0.08))), 0 * x, "gold")
    coil(1.0)
    c.light(bloom(np.maximum(hot - 0.9, 0), u, ((0.05, 0.22), (0.16, 0.10))), 0 * x, "gold")
    b, hl = L["blade"], L["hilt"]
    sh = np.clip(gaussian_filter(np.maximum(b[..., 1], hl[..., 1]), 0.09 * u) * 0.9, 0, 1)
    c.ink(sh * 0.62, (2, 7, 9))
    c.light(bloom(b[..., 0], u, ((0.07, 0.24), (0.26, 0.16), (0.9, 0.09))), 0 * x, "moon")
    c.light(b[..., 0], b[..., 1], "moon", expo=1.6)
    seat = np.clip(gaussian_filter(hl[..., 1], 0.05 * u) * 0.8, 0, 1)
    c.ink(seat * (1 - np.clip(hl[..., 1], 0, 1)), (10, 14, 18))
    c.light(hl[..., 0], hl[..., 1], "gold")
    # The ring passes in front of the grip, so the sword goes through it.
    k = np.clip((-2.2 - y) / 0.05, 0, 1) * np.clip(sh * 4, 0, 1) * (y > -4.02 + 0.0 * x)
    front = np.clip(np.maximum(L["dragon"][..., 1], L["gold"][..., 1] * 1.6), 0, 1) * k
    c.ink(np.clip(gaussian_filter(front, 0.07 * u) * 0.8, 0, 1) * (1 - front), (6, 5, 2))
    c.ink(front, (8, 6, 2))
    coil(k)
    s = L["spark"][..., 0]
    c.light(s + bloom(s, u, ((0.05, 0.4), (0.16, 0.3))), 0 * x, "gold")
    return c


def night(e: Arr) -> Arr:
    """Ink green mist from one brightness layer."""
    x = [0, 0.25, 0.6, 1.0, 1.4]
    col = np.array([(4, 9, 10), (9, 21, 21), (22, 47, 45), (44, 82, 76), (74, 118, 108)], float) / 255
    return np.stack([np.interp(e, x, col[:, i]) for i in range(3)], -1).astype(np.float32)


def icon(raw: Arr) -> None:
    L = {k: raw[i] for i, k in enumerate(ICON_LAYERS)}
    n = raw.shape[1]
    c = subject(L, n / 10.24)
    full = resize(c.over(night(L["back"][..., 0])), 1024, 1024)
    im = Image.fromarray(byte(full), "RGB")
    im.save(os.path.join(ICONS, "icon.png"), optimize=True)
    im.resize((512, 512), Image.LANCZOS).save(os.path.join(ICONS, "icon_512.png"), optimize=True)
    im.resize((192, 192), Image.LANCZOS).save(os.path.join(OUT, "icon_192.png"), optimize=True)
    adaptive(c.rgba())
    preview(im)


def adaptive(rgba: Arr) -> None:
    """Fit the subject in the middle 62% circle. Launchers may cut everything outside it."""
    n = rgba.shape[0]
    p = np.argwhere(rgba[..., 3] > 0.45)[::7].astype(np.float32)
    best = minimize(lambda q: np.hypot(p[:, 0] - q[0], p[:, 1] - q[1]).max(), p.mean(0), method="Nelder-Mead")
    size = int(n * 0.302 * 1024 / best.fun)
    small = resize(rgba, size, size)
    rr = np.hypot(*(np.mgrid[0:1024, 0:1024] - 511.5))
    out = np.zeros((2048, 2048, 4), np.float32)  # A wide margin, because the shifted picture may cross the frame.
    y, x = (int(1024 - q * size / n) for q in best.x)
    out[y:y + size, x:x + size] = small
    out = out[512:1536, 512:1536]
    out[..., 3] *= np.clip((0.310 * 1024 - rr) / (0.008 * 1024), 0, 1)  # The faint haze also ends here.
    Image.fromarray(byte(out), "RGBA").save(os.path.join(ICONS, "icon_fg.png"), optimize=True)


def preview(im: Image.Image) -> None:
    """Launcher sizes on a light and a dark home screen, and the adaptive icon under its mask."""
    page = Image.new("RGB", (1024 + 560, 1024), (13, 21, 22))
    page.paste(im, (0, 0))
    page.paste(Image.new("RGB", (280, 1024), (214, 220, 222)), (1304, 0))
    fg = Image.open(os.path.join(ICONS, "icon_fg.png"))
    bg = Image.new("RGBA", fg.size, (13, 28, 27, 255))
    ad = Image.alpha_composite(bg, fg).crop((171, 171, 853, 853)).convert("RGB")
    yy, xx = np.mgrid[0:682, 0:682]
    m = Image.fromarray(((np.hypot(xx - 341, yy - 341) < 340) * 255).astype(np.uint8))
    for x0 in (1024, 1304):
        y = 16
        for s in (192, 96, 72, 48):
            page.paste(im.resize((s, s), Image.LANCZOS), (x0 + 20, y))
            page.paste(ad.resize((s, s), Image.LANCZOS), (x0 + 20, y + 480), m.resize((s, s), Image.LANCZOS))
            y += s + 14
    page.save(os.path.join(TMP, "icon.png"))
    im.resize((48, 48), Image.LANCZOS).resize((480, 480), Image.NEAREST).save(os.path.join(TMP, "icon48.png"))
def logo(raw: Arr) -> None:
    fire, ink, lick, spark = raw
    h, w = ink.shape[:2]
    u = w / 12.0
    c = Canvas(h, w)
    zero = np.zeros((h, w), np.float32)
    body = np.clip(np.maximum(ink[..., 1], fire[..., 1]), 0, 1)
    # A soft wash of ink keeps the letters clear of the moon and the mist.
    c.ink(np.clip(gaussian_filter(body, 0.10 * u) * 0.8, 0, 1), (4, 9, 10))
    fe = fire[..., 0]
    c.light(bloom(fe, u, ((0.04, 0.26), (0.14, 0.20), (0.36, 0.10))), zero, "ember")
    c.light(fe, fire[..., 1] * 0.0, "ember")
    a = np.clip(ink[..., 1], 0, 1)
    c.ink(a * 0.96, (7, 12, 13))
    s = lick[..., 0] + spark[..., 0]
    c.light(s + bloom(s, u, ((0.04, 0.35), (0.14, 0.25))), zero, "ember")
    q = resize(c.rgba(), 1200, 640)
    q[..., 3] *= np.clip((q[..., 3] - 0.012) / 0.06, 0, 1)  # The faintest haze only makes bands.
    out = byte(q)
    path = os.path.join(OUT, "ui", "logo.webp")
    save_webp(out, path, LOGO_KB, 88)
    sky(Image.open(path).convert("RGBA"))


def sky(im: Image.Image) -> None:
    """The logo on the real title art at phone size, next to a large view on the dark ground."""
    page = Image.new("RGB", (1200 + 540, 1170), (13, 21, 22))
    page.paste(im, (0, 0), im)
    back = Image.open(os.path.join(OUT, "title.webp")).convert("RGB")
    back.paste(im.resize((1000, 533), Image.LANCZOS), (40, 190), im.resize((1000, 533), Image.LANCZOS))
    page.paste(back.resize((540, 1170), Image.LANCZOS), (1200, 0))
    page.paste(back.crop((0, 180, 1080, 700)), (60, 645))
    page.save(os.path.join(TMP, "logo.png"))
