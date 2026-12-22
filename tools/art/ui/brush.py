"""A dry brush made of real bristles. This module runs inside Blender.

One stroke is a few hundred thin strips that follow a curve. Each strip carries its own load of
ink. The shader compares the load with streaks and paper grain, so a dry strip breaks up and a
wet strip stays solid. Neighbour strips read the same streak field, so they split in clumps.
"""
from typing import Any, Callable

import numpy as np
from wx import Fx, TAU, fbm, ss, vnoise

Arr = np.ndarray


def cover(n: Any, su: float, sv: float, tooth: float) -> Any:
    """Ink cover from the load attribute. Load 1 is solid and load 0 is bare paper."""
    u, v = n.uv()
    x, y, _ = n.pos()
    seed = n.param("seed", 0.0)
    a = n.noise(u * su, v * sv, seed, detail=4, rough=0.6)
    b = n.noise(u * su * 3.1, v * sv * 2.6, seed + 7.7, detail=3, rough=0.6)
    grain = n.noise(x * tooth, y * tooth, seed + 3.3, detail=2, rough=0.6)
    f = n.smooth(0.30, 0.70, a * 0.5 + b * 0.27 + grain * 0.23)
    return n.smooth(-0.09, 0.09, n.attr() + (f - 0.5) * 0.8 - 0.5)


def m_mask(su: float = 0.55, sv: float = 9.0, tooth: float = 14.0, thin: float = 0.0) -> Callable[[Any], None]:
    """Plain cover. Only the alpha channel matters. thin lets the ground show in long faint streaks."""
    def build(n: Any) -> None:
        k = cover(n, su, sv, tooth)
        if thin:
            u, v = n.uv()
            k = k * (1 - thin * n.smooth(0.44, 0.70, n.noise(u * 0.16, v * 5.0, 11.0, detail=5, rough=0.68)))
        n.out(alpha=k, body=1.0)
    return build


def m_flat(n: Any) -> None:
    n.out(alpha=n.clamp(n.attr()), body=1.0)


def stroke(fx: Fx, mat: str, curve: Callable[[Arr], Arr], half: Callable[[Arr], Arr], load: Callable[[Arr, Arr], Arr],
           ends: Callable[[Arr], tuple[Arr, Arr]], length: float, count: int = 240, n: int = 90, width: float = 0.03,
           wander: float = 0.03, seed: int = 0, z: float = 0.0, spread: tuple[float, float] = (-1.0, 1.0)) -> Any:
    """Draw bristles along curve(s) with s in 0..1.

    half(s) is the half width of the stroke. load(s, lane) is the ink. ends(lane) gives the first
    and last s of a bristle. lane runs from -1 to 1 across the stroke.
    """
    r = np.random.default_rng(seed)
    lane = np.sort(r.uniform(*spread, count))[:, None]
    s0, s1 = ends(lane[:, 0])
    k = np.linspace(0, 1, n)[None]
    s = s0[:, None] + (s1 - s0)[:, None] * k
    ds = 1e-3
    p = curve(s)
    t = curve(s + ds) - curve(s - ds)
    t = t / (np.linalg.norm(t, axis=-1, keepdims=True) + 1e-12)
    side = np.stack([-t[..., 1], t[..., 0], 0 * t[..., 0]], -1)
    sway = (fbm(s * length * 0.35, lane * 5.0, seed=seed + 5, oct=3) - 0.5) * 2 * wander
    off = lane * half(s) + sway
    w = width * r.uniform(0.5, 1.5, (count, 1)) * (0.35 + 0.65 * ss(0, 0.02, k)) * (0.15 + 0.85 * ss(1.0, 0.93, k))
    c = p + side * off[..., None]
    c[..., 2] += z
    v = np.stack([c - side * w[..., None], c + side * w[..., None]], 2).reshape(-1, 3)
    h0 = float(np.max(half(np.linspace(0, 1, 50))))
    lat = np.stack([lane * h0 - w, lane * h0 + w], -1)
    uv = np.stack([np.repeat((s * length)[..., None], 2, -1), np.broadcast_to(lat, s.shape + (2,))], -1).reshape(-1, 2)
    e = np.repeat(np.clip(load(s, np.broadcast_to(lane, s.shape)), -0.5, 1.6)[..., None], 2, -1).ravel()
    i = (np.arange(count)[:, None] * n + np.arange(n - 1)[None]).ravel() * 2
    return fx.mesh(v, np.stack([i, i + 2, i + 3, i + 1], 1), mat, uv, e)


def drops(fx: Fx, mat: str, pos: Arr, size: Arr, direction: Arr, long: Arr, seed: int = 0, z: float = 0.0) -> None:
    """Uneven ink drops. long stretches a drop along direction."""
    a = np.linspace(0, TAU, 18, endpoint=False)
    v, f = [], []
    for j, p in enumerate(np.asarray(pos, float)):
        rad = size[j] * (0.72 + 0.56 * vnoise(np.cos(a) * 1.6 + 9 * j, np.sin(a) * 1.6, seed=seed))
        c, d = np.cos(direction[j]), np.sin(direction[j])
        x, y = np.cos(a) * rad * long[j], np.sin(a) * rad
        f.append(tuple(range(len(v) * 18, len(v) * 18 + 18)))
        v.append(np.stack([p[0] + x * c - y * d, p[1] + x * d + y * c, np.full(18, z)], 1))
    if v:
        fx.mesh(np.concatenate(v), f, mat, None, 1.0)


def clump(lane: Arr, seed: int, f: float = 3.0) -> Arr:
    """0..1 noise across the brush. Low octaves make bristles split in groups."""
    x = fbm(lane * f + 20, 0.5, seed=seed, oct=4)
    return np.clip((x - 0.5) * 2.1 + 0.5, 0, 1)


def rise(a: Any, b: Any, x: Arr) -> Arr:
    """Smoothstep like wx.ss, but a and b may be arrays, so each bristle gets its own edges."""
    k = np.clip((x - a) / (b - a), 0, 1)
    return k * k * (3 - 2 * k)
