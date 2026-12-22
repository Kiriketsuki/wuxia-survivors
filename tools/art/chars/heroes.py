"""The five heroes. Each one has a clear colour and a shape that no other figure shares."""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from cast import figure
from geo import TAU, Fig, bez, rgb, rot
from rig import Look, bands, body, hair, placket


def straw_hat(g: Fig, r: float, tall: float, base: str, dark: str, cord: str) -> None:
    """A wide cone. Rings and spokes suggest the weave."""
    a, b = rgb(base), rgb(dark)

    def weave(u: np.ndarray, v: np.ndarray) -> np.ndarray:
        ring = (v * 5.0) % 1 < 0.2
        out = np.where(ring[:, None], b, a)
        return np.where((v < 0.07)[:, None], b, out)
    g.lathe([(r, 0), (r * 0.66, tall * 0.38), (r * 0.3, tall * 0.76), (r * 0.06, tall)], weave, seg=48, rows=40)
    g.lathe([(r * 0.98, 0.0), (0.05, 0.06)], dark, same=True, rows=3)
    g.ball((0, 0, tall), 0.045, cord, seg=12)


@figure("shen")
def shen(g: Fig) -> None:
    k = Look(robe=placket("#394383", "#c9d3ee", hem="#262c5c"), sleeve="#394383", cuff="#c9d3ee", belt="#c9d3ee",
             legs="#23273f", hem=0.43, arm=(0.09, 0.18), skin="#f0c49c")
    j = body(g, k)
    with g.at((0, 0, j.bob), j.lean):
        # The jian crosses the back. Its hilt shows above the left shoulder and its tip below the right hip.
        a, b = np.array([-0.30, -0.50, 0.42]), np.array([-0.24, 0.42, 1.36])
        d = (b - a) / np.linalg.norm(b - a)
        g.rod(a, b, 0.052, bands((0.06, "#d8b25a"), (0.9, "#1f2238"), (1, "#d8b25a")))
        g.rod(b, b + d * 0.30, 0.036, "#8c2f39")
        g.ball(b + d * 0.32, 0.055, "#d8b25a", seg=12)
        g.tube(g.flow(b + d * 0.32, (-0.30, 0.02, -0.16), 0.06), (0.03, 0.05), "#d2414c")
        for s, p in ((0.05, 0.0), (-0.07, 0.18)):
            g.ribbon(g.flow((-0.19, s, 0.62), (-0.34, s * 2, -0.26), 0.05, phase=p), (0.07, 0.10), "#c9d3ee")
        with g.at(j.head, j.head_rot):
            hair(g, k.head, "#191a26")
            g.tube(g.flow((-0.30, 0, 0.0), (-0.20, 0, -0.42), 0.05, side=(1, 0, 0)), (0.11, 0.10, 0.02), "#191a26")
            with g.at((-0.02, 0, 0.13), rot(pitch=-7)):
                straw_hat(g, 0.57, 0.35, "#e3c27c", "#a87f42", "#d2414c")


@figure("bailu")
def bailu(g: Fig) -> None:
    def cloth(u: np.ndarray, v: np.ndarray) -> np.ndarray:
        k = np.clip((0.42 - v) / 0.42, 0, 1)[:, None]
        out = rgb("#f1f5f8") * (1 - k) + rgb("#a9cfe8") * k
        seam = np.abs((u - np.clip(v - 0.5, 0, 1) * 0.1 + 0.5) % 1 - 0.5) < 0.03
        return np.where((seam & (v > 0.5))[:, None], rgb("#7fb2d8"), out)
    k = Look(robe=cloth, sleeve="#eef3f7", cuff="#9cc8e6", belt="#6ea6d2", legs="#dfe8ef", boots="#7c98b4",
             skin="#f6d5bd", hem=0.45, shoulder=0.235, chest=0.215, waist=0.19, arm=(0.08, 0.2),
             hands=(None, (0.42, -0.24, 0.92 + 0.02 * g.wave())))
    j = body(g, k)
    with g.at((0, 0, j.bob), j.lean):
        g.ball(j.right + (0.10, 0, 0.05), 0.07, "#bdeaff", kind=1.0, seg=14)  # Frost gathers on the palm.
        with g.at(j.head, j.head_rot):
            hair(g, k.head, "#20222f", line=0.36, side=0.60)
            for s in (1, -1):
                g.tube(g.flow((0.12, s * 0.315, 0.02), (-0.08, s * 0.05, -0.46), 0.03, phase=0.2 * s), (0.055, 0.05, 0.015),
                       "#20222f")
            g.tube(g.flow((-0.22, 0, 0.1), (-0.40, 0, -0.98), 0.07, side=(1, 0, 0)), (0.25, 0.24, 0.17, 0.03), "#20222f",
                   ry=(0.14, 0.12, 0.06, 0.02), up=(1, 0, 0))
            g.ball((-0.12, 0, 0.36), (0.13, 0.13, 0.12), "#20222f")
            g.lathe([(0.15, 0.27), (0.15, 0.31)], "#8fd0f5", rows=3)
            for s, p in ((0.10, 0.0), (-0.10, 0.3)):
                g.ribbon(g.flow((-0.24, s, 0.30), (-0.62, s * 2.4, -0.30), 0.10, phase=p), (0.08, 0.11, 0.08), "#8fd0f5")


@figure("tieshan")
def tieshan(g: Fig) -> None:
    skin = "#d99c6c"

    def cloth(u: np.ndarray, v: np.ndarray) -> np.ndarray:
        right = np.cos((u - 0.80) * TAU)  # The robe leaves the near shoulder bare.
        bare = v > 0.80 - 0.20 * right
        edge = v > 0.75 - 0.20 * right
        out = np.where((v < 0.09)[:, None], rgb("#8a4a1c"), rgb("#d98a2b"))
        out = np.where(edge[:, None], rgb("#8a4a1c"), out)
        return np.where(bare[:, None], rgb(skin), out)
    k = Look(robe=cloth, sleeve="#d98a2b", belt="#7a3b1c", skin=skin, legs="#6b4a34", boots="#4a3226", hem=0.46, waist=0.31,
             chest=0.36, shoulder=0.44, belly=0.06, top=1.06, arm=(0.115, 0.13), head=0.315, brow="#2a1a14", lean=3, stride=0.19,
             ripple=0.02)
    j = body(g, replace(k, sleeve=lambda u, v: np.where((v < 0.62)[:, None], rgb(skin), rgb("#efe2c4"))))
    with g.at((0, 0, j.bob), j.lean):
        for h in (j.left, j.right):
            g.ball(h + (0.02, 0, -0.05), 0.115, skin, seg=16)
        n = 13
        for i in range(n):  # Large beads hang from the neck to the belly.
            a = TAU * i / n
            f = (np.cos(a) + 1) / 2
            g.ball((0.02 + 0.37 * np.cos(a) - 0.02 * (1 - f), 0.35 * np.sin(a), 1.09 - 0.36 * f ** 1.5 + 0.01 * g.wave(f, 2)),
                   0.09 if i else 0.115, "#7d2f22" if i else "#e8c15a", seg=12)
        with g.at(j.head, j.head_rot):
            for x, y in ((0.17, 0.05), (0.17, -0.05), (0.09, 0.06), (0.09, -0.06), (0.01, 0.06), (0.01, -0.06)):
                z = 0.95 * np.sqrt(k.head ** 2 - x * x - y * y)  # Flat marks get no ink line.
                g.ball((x, y, z), (0.022, 0.022, 0.012), "#8a5238", seg=8)
            for s in (1, -1):
                g.ball((0.0, s * 0.315, -0.03), (0.055, 0.04, 0.085), skin, seg=12)


@figure("sulian")
def sulian(g: Fig) -> None:
    def cloth(u: np.ndarray, v: np.ndarray) -> np.ndarray:
        petal = v < 0.30 + 0.10 * np.abs(np.cos(u * TAU * 3))  # The jade skirt ends in petals over pink.
        out = np.where(petal[:, None], rgb("#f29ab8"), rgb("#2fa583"))
        out = np.where((v < 0.07)[:, None], rgb("#fbd3df"), out)
        return np.where(((np.abs((u + 0.5) % 1 - 0.5) < 0.05) & (v > 0.6))[:, None], rgb("#fbd3df"), out)
    sw = g.wave()
    k = Look(robe=cloth, sleeve="#35b18c", cuff="#f7b3c8", belt="#f7c6d4", legs="#f3dfe0", boots="#c9587f", skin="#f8d3b8",
             hem=0.47, shoulder=0.23, chest=0.21, waist=0.175, arm=(0.075, 0.13), stride=0.22,
             hands=((0.16, 0.52, 1.02 + 0.07 * sw), (0.22, -0.50, 0.86 - 0.07 * sw)))
    j = body(g, k)
    with g.at((0, 0, j.bob), j.lean):
        tail = g.flow(j.right, (-0.92, -0.10, 0.10), 0.16, waves=1.0, phase=0.35, drop=0.62, n=26)
        g.ribbon(tail, (0.07, 0.13, 0.15, 0.15), bands((0.8, "#f58fb2"), (1, "#fbd3df")))
        # The other sash rises from her raised hand and streams back over her head.
        s = np.linspace(0, 1, 40)[:, None]
        p0, p1, p2, p3 = (np.array(q) for q in ((0.16, 0.52, 1.06), (0.06, 0.62, 2.35), (-0.62, 0.10, 2.15), (-0.92, -0.10, 1.42)))
        arch = p0 * (1 - s) ** 3 + 3 * p1 * s * (1 - s) ** 2 + 3 * p2 * s * s * (1 - s) + p3 * s ** 3
        arch = arch + np.array([0.4, 0, 1.0]) * 0.20 * s * np.sin(TAU * (g.t - 1.25 * s))
        g.ribbon(arch, (0.05, 0.10, 0.14, 0.17, 0.17), bands((0.82, "#58c9a2"), (1, "#c9f2df")), flat=(-0.5, 0, 1))
        with g.at(j.head, j.head_rot):
            hair(g, k.head, "#3a2430", line=0.34, side=0.60)
            for s in (1, -1):
                g.ball((-0.06, s * 0.27, 0.29), 0.155, "#3a2430")
                g.tube(np.array([[-0.06 + 0.12 * np.cos(a), s * 0.215 + 0.0 * a, 0.22 + 0.10 * np.sin(a)]
                                 for a in np.linspace(0, TAU, 14)]), 0.03, "#f58fb2", seg=8)
                g.tube(g.flow((-0.10, s * 0.34, 0.18), (-0.14, s * 0.10, -0.42), 0.05, phase=0.2 * s, side=(1, 0, 0)),
                       (0.03, 0.04), "#f58fb2")
            for i in range(5):  # A lotus sits above the brow.
                a = np.radians(-70 + 35 * i)
                g.ball((0.27, 0.075 * np.sin(a), 0.27 + 0.055 * np.cos(a)), (0.035, 0.032, 0.062), "#ffd0de",
                       rot(roll=-np.degrees(a)), same=i > 0, seg=10)


@figure("yanchi")
def yanchi(g: Fig) -> None:
    ph = TAU * g.t
    hand = [np.array([0.36 + 0.12 * s * np.cos(ph), s * 0.24, 0.86 + 0.04 * s * np.sin(ph)]) for s in (-1, 1)]
    k = Look(robe=placket("#d0332a", "#1d1a20", width=0.05), belt="#1d1a20", legs="#2a252c", boots="#1d1a20", skin="#e2a274",
             hem=0.42, hem_z=0.32, shoulder=0.30, chest=0.27, waist=0.22, arm=(0.11, 0.085), lean=10, stride=0.25, lift=0.16,
             sleeve=bands((0.30, "#d0332a"), (0.38, "#1d1a20"), (0.6, "#e2a274"), (1, "#eadfc8")), head_up=20,
             brow="#1d1a20", hands=(hand[1], hand[0]), sway=1.3)
    j = body(g, k)
    with g.at((0, 0, j.bob), j.lean):
        for h in (j.left, j.right):
            g.ball(h + (0.04, 0, 0.02), 0.115, "#eadfc8", seg=16)
            g.ball(h + (0.135, 0, 0.03), (0.035, 0.08, 0.07), "#ff9a3c", kind=1.0, seg=12)  # Heat on the knuckles.
        for s, p in ((0.07, 0.0), (-0.07, 0.25)):
            g.ribbon(g.flow((-0.19, s, 0.66), (-0.46, s * 3, -0.10), 0.09, phase=p), (0.08, 0.11, 0.04), "#1d1a20")
        with g.at(j.head, j.head_rot):
            hair(g, k.head, "#2a1719", line=0.30, side=0.62)
            g.tube(np.array([[0.31 * np.cos(a), 0.335 * np.sin(a), 0.13 - 0.05 * (1 - np.cos(a))] for a in np.linspace(-1.9, 1.9, 20)]) * 1.09,
                   0.025, "#d0332a", ry=0.04)
            g.rod((-0.08, 0, 0.30), (-0.12, 0, 0.42), 0.085, "#d0332a")
            for i, (x, y, z) in enumerate(((-0.62, 0.0, 0.34), (-0.50, 0.24, 0.42), (-0.48, -0.26, 0.40), (-0.24, 0.12, 0.62),
                                           (-0.26, -0.14, 0.58), (-0.58, 0.05, 0.08))):
                sway = 0.05 * g.wave(i * 0.17)
                g.tube(bez((-0.10, 0, 0.40), (-0.12 + x * 0.35, y * 0.6, 0.44 + z * 0.55), (-0.1 + x + sway, y, 0.36 + z * 0.7), 10),
                       (0.10, 0.10, 0.012), "#3a1c1c", same=i > 0)
            for s in (1, -1):
                g.tube(bez((0.24, s * 0.12, 0.30), (0.42, s * 0.18, 0.26), (0.37, s * 0.27, 0.04), 8), (0.05, 0.05, 0.01), "#2a1719")
