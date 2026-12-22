"""Shared parts of the dragon that bends along a painted path. The three sheets head, body and tail use it.

The model and the shaders come from dragon.py. There one long body flies a fixed route. Here each part is a loop.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wx import *
from dragon import Geo, grid, head_static, jaw_static, leaf, m_lock, m_scale, m_skin, rod, taper

R = 0.46


def materials(fx: Fx) -> None:
    fx.mat("scale", m_scale)
    fx.mat("skin", m_skin)
    fx.mat("bone", m_skin, gain=1.25)
    fx.mat("lock", m_lock)
    fx.mat("dark", "solid", lit=0.02, dark=0.0, rim=0.05)
    fx.mat("tongue", "streak", su=1.2, sv=4, hot=1.0)
    fx.mat("orb", "orb", soft=3.0, hot=1.2)


def spine(lean: float = 0.62) -> tuple[np.ndarray, np.ndarray]:
    """Up on the back and out to the side. The back leans to the viewer, so back and belly both show."""
    d = np.array([0, math.cos(lean), math.sin(lean)])
    return d, np.cross([1.0, 0, 0], d)


def hide(fx: Fx, x: np.ndarray, rad: np.ndarray, u0: float, drop: Num = 0.0) -> None:
    """A scaled tube along x with its own radius at each point."""
    d, b = spine()
    a = np.linspace(-PI, PI, 34)
    mid = np.stack([x, np.broadcast_to(np.asarray(drop, float), x.shape), 0 * x], 1)
    v = mid[:, None] + (d[None, None] * np.cos(a)[None, :, None] + b[None, None] * np.sin(a)[None, :, None]) * rad[:, None, None]
    geo = Geo()
    geo.add(v.reshape(-1, 3), grid(len(x), 34), np.stack([np.repeat(u0 - x / R, 34), np.tile(a / TAU, len(x))], 1), 1.0)
    geo.emit(fx, "scale")


def fin(geo: Geo, x: float, y: float, rad: float, h: float, wave: float) -> None:
    d, b = spine()
    m = np.linspace(0, 1, 9)[:, None]
    c = np.array([x, y, 0]) + d * rad * 0.86 + d * h * m - np.array([1.0, 0, 0]) * (h * 1.05 * m ** 1.6) + b * wave * m ** 2
    leaf(geo, c, 0.46 * (0.4 + rad / R) * taper(9, 0.25, 0.8), e=1.0, normal=b)
