"""One small body that every figure shares. A walk phase t in 0..1 poses it."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from geo import TAU, Fig, Paint, Vec, bands, bez, rgb, rot


@dataclass(frozen=True)
class Look:
    """What a figure wears and how it stands. Lengths are world units before the figure scale."""

    skin: str = "#e8b890"
    robe: Paint = "#3a4478"
    trim: str = "#20253f"
    belt: str = "#20253f"
    sleeve: Paint | None = None
    cuff: str | None = None
    boots: str = "#1c1e28"
    legs: str = "#2b2e3c"
    hem: float = 0.42  # Radius of the robe at the bottom.
    hem_z: float = 0.25
    waist: float = 0.235
    chest: float = 0.25
    shoulder: float = 0.27
    top: float = 1.04  # Height of the shoulders.
    belly: float = 0.0
    sway: float = 1.0
    lean: float = 4.0
    arm: tuple[float, float] = (0.085, 0.17)  # Sleeve radius at the shoulder and at the hand.
    arm_len: float = 0.42
    stride: float = 0.21
    lift: float = 0.13
    twist: float = 5.0
    feet: bool = True  # False for a figure that floats.
    torn: float = 0.0  # Depth of the rips in the hem, as a share of the robe length.
    head: float = 0.345
    head_up: float = 16.0  # The chin lifts to the camera, so the face stays readable.
    head_yaw: float = -18.0
    eyes: str | None = "#17141c"
    brow: str | None = None
    neck: float = 0.0
    hands: tuple[Vec | None, Vec | None] = (None, None)  # Left, right. None swings with the walk.
    ripple: float = 0.03
    folds: int = 7


@dataclass
class Joints:
    left: np.ndarray
    right: np.ndarray
    head: np.ndarray
    head_rot: np.ndarray
    bob: float
    lean: np.ndarray


def robe_warp(g: Fig, k: Look) -> Callable[[np.ndarray, np.ndarray, np.ndarray], np.ndarray]:
    """The hem trails the step, swings from side to side and carries soft folds."""
    def warp(p: np.ndarray, a: np.ndarray, v: np.ndarray) -> np.ndarray:
        w = (1 - v) ** 1.6 * k.sway
        ph = TAU * g.t
        fold = 1 + k.ripple * 2.2 * w * np.cos(k.folds * a + 0.8 * np.sin(ph))
        kick = 0.05 * w * np.cos(2 * ph) * np.abs(np.cos(a))
        q = p * np.stack([fold + kick, fold, np.ones_like(fold)], -1)
        q[..., 0] += w * (-0.075 + 0.025 * np.sin(2 * ph + 1))
        q[..., 1] += w * 0.055 * np.sin(ph)
        q[..., 2] += w * 0.03 * np.sin(2 * a + ph)
        if k.torn:  # Uneven points rise from the hem.
            u = a / TAU
            saw = np.abs((u * 9 + 0.25 * np.sin(2 * a)) % 1 - 0.5) * 2
            q[..., 2] += k.torn * (k.top - k.hem_z) * saw * (0.7 + 0.3 * np.cos(3 * a)) * np.clip(1 - v / 0.5, 0, 1)
        return q
    return warp


def legs(g: Fig, k: Look) -> None:
    for side, ph in ((1, 0.0), (-1, 0.5)):
        c, s = np.cos(TAU * (g.t + ph)), np.sin(TAU * (g.t + ph))
        foot = np.array([k.stride * c, side * k.shoulder * 0.45, 0.06 + k.lift * max(0.0, -s)])
        g.rod((0, side * k.shoulder * 0.4, 0.5), foot + (-0.01, 0, 0.05), (0.1, 0.075), k.legs)
        g.ball(foot + (0.05, 0, 0.0), (0.125, 0.075, 0.068), k.boots, rot(pitch=22 * max(0.0, -s)))


def arm(g: Fig, k: Look, sh: np.ndarray, hand: np.ndarray, side: int, col: Paint, wide: tuple[float, float]) -> None:
    mid = (sh + hand) / 2 + np.array([-0.07, side * 0.09, -0.03])
    path = bez(sh, mid, hand, 14)
    drop = np.array([wide[0], wide[0] * 1.1, wide[1] * 1.3])  # Wide cuffs hang below the wrist.
    down = path.copy()
    s = np.linspace(0, 1, 14)
    down[:, 2] -= np.clip(wide[1] - 0.1, 0, 1) * 0.55 * s ** 2
    down[:, 0] -= np.clip(wide[1] - 0.1, 0, 1) * 0.3 * s ** 2 * np.sin(TAU * g.t + side)
    g.ball(hand + (path[-1] - path[-2]) * 0.6, 0.075, k.skin, seg=14)
    paint = col
    if k.cuff:
        lining, body = rgb(k.cuff), col
        def paint(u: np.ndarray, v: np.ndarray) -> np.ndarray:
            under = np.broadcast_to(rgb(body) if isinstance(body, str) else body(u, v), (len(v), 3))
            out = np.where((v > 0.84)[:, None], lining, under)
            return np.where((v > 0.999)[:, None], lining * 0.3, out)  # The open end of the sleeve is dark.
    dense = np.stack([np.interp(np.linspace(0, 1, 40), s, down[:, i]) for i in range(3)], 1)
    g.tube(dense, (wide[0], (wide[0] + wide[1]) * 0.47, wide[1]), paint, ry=drop, seg=24)


def face(g: Fig, k: Look, r: float) -> None:
    """Two tall eyes read at 55 pixels. A mouth does not, so it stays away."""
    if k.eyes is None:
        return
    for side in (1, -1):
        a = np.radians(24 * side)
        d = np.array([np.cos(a), np.sin(a), -0.10])
        g.ball(d * r * 0.965, (0.03, 0.047, 0.078), k.eyes, rot(yaw=24 * side), seg=12)
        if k.brow:
            b = np.array([np.cos(a), np.sin(a), 0.22])
            g.ball(b * r * 0.965, (0.035, 0.085, 0.026), k.brow, rot(yaw=24 * side) @ rot(roll=-16 * side), seg=12)


def body(g: Fig, k: Look, hands: tuple[Vec | None, Vec | None] | None = None) -> Joints:
    """Builds legs, robe, arms and a bare head. It returns the points that hats and weapons hang on."""
    ph = TAU * g.t
    bob = 0.036 * (1 - np.cos(2 * ph)) * (k.stride / 0.21)
    twist = k.twist * np.cos(ph)
    if k.feet:
        legs(g, k)
    lean = rot(pitch=k.lean, yaw=twist, roll=1.5 * np.sin(ph))
    w, b = k.waist, k.belly
    j: Joints
    with g.at((0, 0, bob), lean):
        zw = k.hem_z + (k.top - k.hem_z) * 0.52
        prof = [(k.hem, k.hem_z), (k.hem * 0.86 + 0.14 * w, k.hem_z + (zw - k.hem_z) * 0.35),
                (w * 1.12, k.hem_z + (zw - k.hem_z) * 0.8), (w + b * 0.5, zw), (k.chest + b, zw + 0.16),
                (k.chest, k.top - 0.1), (k.chest * 0.62, k.top), (0.1, k.top + 0.05)]
        g.lathe(prof, k.robe, squash=0.86, warp=robe_warp(g, k), seg=120, rows=90)
        g.lathe([(w * 1.10 + b * 0.5, zw - 0.055), (w * 1.13 + b * 0.55, zw), (w * 1.12 + b * 0.6, zw + 0.055)],
                k.belt, squash=0.87, rows=4)
        out: list[np.ndarray] = []
        given = hands or k.hands
        for i, side in enumerate((1, -1)):
            sh = np.array([0.0, side * k.shoulder * 0.8, k.top - 0.1])
            sw = -side * np.cos(ph)
            h = given[i]
            hand = (np.array([0.10 + 0.17 * sw, side * (k.shoulder + 0.10), k.top - 0.08 - k.arm_len * 0.86 + 0.05 * abs(sw)])
                    if h is None else np.asarray(h, float))
            arm(g, k, sh, hand, side, k.sleeve if k.sleeve is not None else k.robe, k.arm)
            out.append(hand)
        head = np.array([0.03, 0, k.top + k.neck + k.head * 0.88])
        hr = rot(pitch=-k.head_up - k.lean, yaw=k.head_yaw - twist, roll=2.0 * np.sin(ph))
        if k.neck > 0:
            g.rod((0, 0, k.top - 0.05), head, 0.09, k.skin)
        with g.at(head, hr):
            g.ball((0, 0, 0), (k.head, k.head * 0.98, k.head * 0.95), k.skin, seg=32)
            face(g, k, k.head)
        j = Joints(out[0], out[1], head, hr, bob, lean)
    return j


def hair(g: Fig, r: float, col: str, line: float = 0.28, side: float = 0.62, puff: float = 1.1, low: float = -0.9) -> None:
    """A cap of hair with an open face. Call it inside the head space."""
    def keep(u: np.ndarray, v: np.ndarray) -> np.ndarray:
        lat = (v - 0.5) * np.pi
        x, z = np.cos(lat) * np.cos(u * TAU), np.sin(lat)
        return ~((x > 1 - side) & (z < line + 0.10 * np.cos(u * TAU * 2))) & (z > low)
    g.ball((-0.025, 0, 0.02), np.array([r, r, r]) * puff, col, keep=keep, seg=144)


def placket(col: str, trim: str, at: float = 0.0, width: float = 0.03, hem: str | None = None,
            lower: str | None = None) -> Paint:
    """A robe with a dark front seam, a hem band and an optional second colour below the waist."""
    c, t = rgb(col), rgb(trim)
    he, lo = rgb(hem or trim), rgb(lower or col)

    def paint(u: np.ndarray, v: np.ndarray) -> np.ndarray:
        seam = np.abs((u - at - np.clip(v - 0.5, 0, 1) * 0.10 + 0.5) % 1 - 0.5) < width
        out = np.where((v < 0.5)[:, None], lo, c)
        out = np.where(seam[:, None], t, out)
        return np.where((v < 0.085)[:, None], he, out)
    return paint


__all__ = ["Joints", "Look", "bands", "body", "hair", "placket"]
