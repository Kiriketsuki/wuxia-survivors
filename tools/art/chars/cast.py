"""The list of figures. Each design module fills CAST through the figure decorator."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from geo import Fig


@dataclass(frozen=True)
class Sprite:
    draw: Callable[[Fig], None]
    w: int = 128  # 13 people at 160 do not fit in 2048 x 2048. The pixel size of a unit is the same.
    h: int = 176
    span: float = 2.08
    n: int = 8
    fps: int = 12
    anchor: tuple[float, float] = (0.5, 0.12)
    scale: float = 1.0
    yaw: float = -42.0
    line: float = 1.0


CAST: dict[str, Sprite] = {}


def figure(name: str, **k: object) -> Callable[[Callable[[Fig], None]], Callable[[Fig], None]]:
    def put(f: Callable[[Fig], None]) -> Callable[[Fig], None]:
        CAST[name] = Sprite(f, **k)
        return f
    return put


def pose(name: str, t: float) -> dict[str, np.ndarray]:
    s = CAST[name]
    g = Fig(t, s.yaw, s.scale)
    s.draw(g)
    return g.data()


import heroes  # noqa: E402,F401
import enemies  # noqa: E402,F401
import bosses  # noqa: E402,F401
