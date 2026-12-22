"""Simple shapes for the character figures. Pure numpy, so Blender only draws the result.

Local axes of a figure: x points forward, y points to the figure's left, z points up.
"""
from __future__ import annotations

from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager

import numpy as np

Vec = Sequence[float] | np.ndarray
Paint = str | np.ndarray | Callable[[np.ndarray, np.ndarray], np.ndarray]
TAU = 2 * np.pi

SOLID, FLAT, MIST = 0.0, 1.0, 2.0  # MIST and FLAT skip the light. ink.py reads these numbers.


def rgb(h: str) -> np.ndarray:
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float) / 255


def rot(roll: float = 0.0, pitch: float = 0.0, yaw: float = 0.0) -> np.ndarray:
    """Degrees. A positive pitch leans forward. A positive yaw turns to the figure's left."""
    a, b, c = np.radians([roll, pitch, yaw])
    rx = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    ry = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]])
    rz = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]])
    return rz @ ry @ rx


def unit(v: Vec) -> np.ndarray:
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


def bez(a: Vec, b: Vec, c: Vec, n: int = 12) -> np.ndarray:
    s = np.linspace(0, 1, n)[:, None]
    a, b, c = (np.asarray(k, float) for k in (a, b, c))
    return a * (1 - s) ** 2 + 2 * b * s * (1 - s) + c * s * s


def bands(*stops: tuple[float, str]) -> Callable[[np.ndarray, np.ndarray], np.ndarray]:
    """Paint by the length of a shape. Each stop is (end, colour)."""
    ends = np.array([s[0] for s in stops])
    cols = np.stack([rgb(s[1]) for s in stops])
    return lambda u, v: cols[np.clip(np.searchsorted(ends, v), 0, len(ends) - 1)]


class Fig:
    """Collects the parts of one figure in one pose."""

    def __init__(self, t: float, yaw: float = -40.0, scale: float = 1.0) -> None:
        self.t = t
        self.m = np.eye(4)
        self.m[:3, :3] = rot(yaw=yaw) * scale
        self.v: list[np.ndarray] = []
        self.f: list[np.ndarray] = []
        self.c: list[np.ndarray] = []
        self.p: list[np.ndarray] = []
        self.k: list[np.ndarray] = []
        self.count = 0
        self.pid = 1.0

    def wave(self, phase: float = 0.0, freq: int = 1) -> float:
        return float(np.sin(TAU * (freq * self.t + phase)))

    @contextmanager
    def at(self, pos: Vec = (0, 0, 0), r: np.ndarray | None = None) -> Iterator[None]:
        """Shapes inside this block use a moved and turned local space."""
        old = self.m
        k = np.eye(4)
        k[:3, 3] = pos
        k[:3, :3] = np.eye(3) if r is None else r
        self.m = old @ k
        yield
        self.m = old

    def part(self) -> None:
        """Starts a new part. ink.py draws a line where two parts meet."""
        self.pid += 1.0

    def add(self, v: np.ndarray, f: np.ndarray, col: np.ndarray, kind: float = SOLID, same: bool = False) -> None:
        if not same:
            self.part()
        w = np.asarray(v, float) @ self.m[:3, :3].T + self.m[:3, 3]
        self.v.append(w)
        self.f.append(np.asarray(f, int) + self.count)
        self.count += len(w)
        self.c.append(np.broadcast_to(col, (len(f), 3)).astype(float))
        self.p.append(np.full(len(f), self.pid))
        self.k.append(np.full(len(f), kind))

    def grid(self, pts: np.ndarray, paint: Paint, kind: float = SOLID, same: bool = False,
             keep: Callable[[np.ndarray, np.ndarray], np.ndarray] | None = None, caps: bool = True) -> None:
        """A tube from pts[row, column, xyz]. Columns close on themselves."""
        nv, nu = pts.shape[:2]
        i, j = np.meshgrid(np.arange(nv - 1), np.arange(nu), indexing="ij")
        i, j = i.ravel(), j.ravel()
        k = (j + 1) % nu
        f = np.stack([i * nu + j, i * nu + k, (i + 1) * nu + k, (i + 1) * nu + j], 1)
        u, v = (j + 0.5) / nu, (i + 0.5) / (nv - 1)
        verts = pts.reshape(-1, 3)
        if caps:  # A tiny fan closes each end.
            for row, uu in ((0, 0.0), (nv - 1, 1.0)):
                c = len(verts)
                verts = np.vstack([verts, pts[row].mean(0)])
                a = row * nu + np.arange(nu)
                b = row * nu + (np.arange(nu) + 1) % nu
                f = np.vstack([f, np.stack([a, b, np.full(nu, c), np.full(nu, c)], 1)])
                u = np.concatenate([u, (np.arange(nu) + 0.5) / nu])
                v = np.concatenate([v, np.full(nu, uu)])
        col = rgb(paint) if isinstance(paint, str) else paint(u, v) if callable(paint) else paint
        col = np.broadcast_to(col, (len(f), 3))
        if keep is not None:
            m = keep(u, v)
            f, col = f[m], col[m]
        self.add(verts, f, col, kind, same)

    def ball(self, c: Vec, r: float | Vec, paint: Paint, rm: np.ndarray | None = None, kind: float = SOLID,
             same: bool = False, keep: Callable[[np.ndarray, np.ndarray], np.ndarray] | None = None,
             seg: int = 24) -> None:
        """An ellipsoid. u runs round it from the front (0) to the left (0.25). v runs from the bottom to the top."""
        a = np.arange(seg) / seg * TAU
        b = np.linspace(-np.pi / 2 + 1e-3, np.pi / 2 - 1e-3, max(8, seg // 2 + 1))
        p = np.stack([np.cos(b)[:, None] * np.cos(a), np.cos(b)[:, None] * np.sin(a),
                      np.repeat(np.sin(b)[:, None], seg, 1)], -1) * (np.ones(3) * r)
        if rm is not None:
            p = p @ rm.T
        self.grid(p + np.asarray(c, float), paint, kind, same, keep, caps=False)

    def tube(self, path: np.ndarray, rx: float | Sequence[float] | np.ndarray, paint: Paint,
             ry: float | Sequence[float] | np.ndarray | None = None, up: Vec = (0, 0, 1), kind: float = SOLID,
             same: bool = False, seg: int = 16) -> None:
        """A tube along a path. rx is the half size to the side and ry the half size along up."""
        path = np.asarray(path, float)
        n = len(path)
        rx = np.broadcast_to(np.interp(np.linspace(0, 1, n), np.linspace(0, 1, np.size(rx)), np.ravel(rx)), n)
        ry = rx if ry is None else np.interp(np.linspace(0, 1, n), np.linspace(0, 1, np.size(ry)), np.ravel(ry))
        d = unit(np.gradient(path, axis=0))
        side = unit(np.cross(d, np.asarray(up, float)) + 1e-6)
        top = np.cross(side, d)
        a = np.arange(seg) / seg * TAU
        p = (path[:, None] + side[:, None] * (np.cos(a)[None, :, None] * rx[:, None, None])
             + top[:, None] * (np.sin(a)[None, :, None] * ry[:, None, None]))
        self.grid(p, paint, kind, same)

    def rod(self, a: Vec, b: Vec, r: float | Sequence[float], paint: Paint, **k: object) -> None:
        s = np.linspace(0, 1, 6)[:, None]
        self.tube(np.asarray(a, float) * (1 - s) + np.asarray(b, float) * s, r, paint, **k)

    def lathe(self, prof: Sequence[tuple[float, float]], paint: Paint, squash: float = 1.0, seg: int = 36,
              kind: float = SOLID, same: bool = False,
              warp: Callable[[np.ndarray, np.ndarray, np.ndarray], np.ndarray] | None = None, rows: int = 24,
              keep: Callable[[np.ndarray, np.ndarray], np.ndarray] | None = None) -> None:
        """A turned shape from (radius, height) pairs. warp(points, angle, v) moves the cloth."""
        q = np.asarray(prof, float)
        s = np.linspace(0, 1, len(q))
        v = np.linspace(0, 1, rows)
        r, z = np.interp(v, s, q[:, 0]), np.interp(v, s, q[:, 1])
        a = np.arange(seg) / seg * TAU
        p = np.stack([r[:, None] * np.cos(a) * squash, r[:, None] * np.sin(a), np.repeat(z[:, None], seg, 1)], -1)
        if warp is not None:
            p = warp(p, np.broadcast_to(a, (rows, seg)), np.broadcast_to(v[:, None], (rows, seg)))
        self.grid(p, paint, kind, same, keep, caps=keep is None)

    def blade(self, a: Vec, b: Vec, width: float, paint: Paint = "#dfe8ee", flat: Vec = (0, 0, 1), tip: float = 0.2,
              curve: float = 0.0, thick: float = 0.02, grow: float = 0.0, kind: float = SOLID) -> None:
        """A flat blade from a to b. flat is the direction of the wide side. curve bends the blade along it."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        s = np.linspace(0, 1, 16)
        d = unit(b - a)
        w = unit(np.asarray(flat, float) - d * np.dot(d, flat))
        path = a + (b - a) * s[:, None] + w * (curve * s ** 2)[:, None]
        half = width / 2 * (1 + grow * s) * np.clip((1 - s) / tip, 0.03, 1) ** 0.8
        n = np.cross(d, w)
        p = np.stack([path + w * half[:, None], path + n * thick, path - w * half[:, None], path - n * thick], 1)
        self.grid(p, paint, kind)

    def ribbon(self, path: np.ndarray, width: float | Sequence[float], paint: Paint, flat: Vec = (0, 0, 1),
               kind: float = SOLID, same: bool = False) -> None:
        self.tube(path, 0.014, paint, ry=np.asarray(width) / 2, up=flat, kind=kind, same=same, seg=8)

    def flow(self, base: Vec, go: Vec, amp: float = 0.08, waves: float = 0.9, phase: float = 0.0, n: int = 16,
             drop: float = 0.0, side: Vec = (0, 0, 1)) -> np.ndarray:
        """The path of a loose cloth end that waves once per walk loop."""
        s = np.linspace(0, 1, n)[:, None]
        w = np.sin(TAU * (self.t + phase - s * waves)) * amp * s ** 0.8
        return (np.asarray(base, float) + np.asarray(go, float) * s + unit(side) * w
                - np.array([0, 0, drop]) * s * s)

    def data(self) -> dict[str, np.ndarray]:
        return dict(v=np.vstack(self.v), f=np.vstack(self.f), c=np.vstack(self.c),
                    p=np.concatenate(self.p), k=np.concatenate(self.k))
