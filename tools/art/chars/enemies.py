"""The common enemies. Their colours are dull and their weapons are plain, so heroes stand out."""
from __future__ import annotations

import numpy as np

from cast import figure
from geo import FLAT, TAU, Fig, rgb, rot
from rig import Look, bands, body, hair, placket

STEEL = "#aab4ba"
EDGE = "#8a5f3c"


@figure("bandit")
def bandit(g: Fig) -> None:
    skin = "#c08d66"

    def vest(u: np.ndarray, v: np.ndarray) -> np.ndarray:
        open_front = (np.abs((u + 0.5) % 1 - 0.5) < 0.075) & (v > 0.55)
        out = np.where((v < 0.10)[:, None], rgb("#4a3324"), rgb("#7a5438"))
        return np.where(open_front[:, None], rgb(skin), out)
    k = Look(robe=vest, belt="#a08a5c", skin=skin, legs="#4d4a42", boots="#2c2722", hem=0.33, hem_z=0.37, shoulder=0.29, chest=0.26,
             arm=(0.095, 0.08), sleeve=bands((0.28, "#5f402b"), (0.72, skin), (1, "#4a3324")), brow="#2a1c16", lean=8,
             hands=((-0.10, 0.40, 0.72), (0.50, -0.30, 0.80 + 0.05 * g.wave())))
    j = body(g, k)
    with g.at((0, 0, j.bob), j.lean):
        h = j.right
        g.ball(h, 0.085, skin, seg=14)
        d = np.array([0.72, 0.36, 0.60])
        g.rod(h - d * 0.13, h + d * 0.10, 0.036, "#3a2a20")
        g.ball(h + d * 0.12, (0.03, 0.095, 0.095), "#b08c44", rot(pitch=-38, yaw=27), seg=12)
        g.blade(h + d * 0.13, h + d * 0.78, 0.15, STEEL, flat=(-0.5, -0.2, 0.9), curve=0.14, tip=0.4, grow=0.45)
        with g.at(j.head, j.head_rot):
            def wrap(u: np.ndarray, v: np.ndarray) -> np.ndarray:
                fold = ((v * 9 + 0.9 * np.sin(u * TAU + 0.6)) % 1) < 0.2
                return np.where(fold[:, None], rgb("#5d5138"), rgb("#a3946c"))
            hair(g, k.head, wrap, line=0.14, side=0.70, puff=1.08, low=-0.35)
            g.ball((-0.36, -0.06, 0.02), 0.09, "#a3946c", seg=12)
            for s in (0.10, -0.06):
                g.ribbon(g.flow((-0.34, s * 0.5, -0.02), (-0.26, s * 1.8, -0.20), 0.05, phase=s), (0.08, 0.12), "#a3946c")
            g.ball((0.10, 0, -0.17), (0.25, 0.27, 0.13), "#3a2a22", seg=20)  # A rough beard.


@figure("runner")
def runner(g: Fig) -> None:
    ph = g.wave()
    k = Look(robe="#777d83", belt="#3c4045", sleeve="#686e74", legs="#43474c", boots="#24272b", skin="#c79c7c", hem=0.27, hem_z=0.40,
             shoulder=0.21, chest=0.19, waist=0.165, arm=(0.07, 0.06), lean=27, stride=0.31, lift=0.22, head=0.30, head_up=12,
             hands=((0.30, 0.33, 0.66 + 0.05 * ph), (-0.34, -0.36, 0.84 - 0.05 * ph)), brow="#2b2b30", top=1.0, sway=1.5)
    j = body(g, k)
    with g.at((0, 0, j.bob), j.lean):
        for h, d in ((j.left, np.array([0.92, -0.05, 0.40])), (j.right, np.array([-0.95, -0.25, 0.02]))):
            g.rod(h - d * 0.06, h + d * 0.06, 0.032, "#2b2b30")
            g.blade(h + d * 0.05, h + d * 0.39, 0.12, "#bcc5ca", flat=(-0.3, 0, 1), tip=0.6)
        g.lathe([(0.17, k.top - 0.06), (0.235, k.top + 0.02), (0.19, k.top + 0.10)], "#b23c3a", rows=8)
        for s, p in ((0.06, 0.0), (-0.06, 0.22)):
            g.ribbon(g.flow((-0.18, s, k.top + 0.03), (-0.70, s * 3, 0.10), 0.10, phase=p), (0.11, 0.17, 0.06), "#b23c3a")
        with g.at(j.head, j.head_rot):
            hair(g, k.head, "#5b6168", line=0.20, side=0.66, puff=1.1)
            g.ball((0.035, 0, -0.13), (0.285, 0.285, 0.19), "#5b6168")  # A mask over the nose.


@figure("brute", scale=1.2)
def brute(g: Fig) -> None:
    skin = "#b98a6c"

    def cloth(u: np.ndarray, v: np.ndarray) -> np.ndarray:
        strap = (np.abs((u + 0.5 + (v - 0.75) * 0.6) % 1 - 0.5) < 0.05) & (v > 0.5)
        out = np.where((v > 0.44)[:, None], rgb(skin), rgb("#5d5348"))
        out = np.where((v < 0.10)[:, None], rgb("#3d362f"), out)
        return np.where(strap[:, None], rgb("#4a3a2c"), out)
    k = Look(robe=cloth, belt="#8a3b30", skin=skin, legs="#4c443b", boots="#2b2622", hem=0.40, hem_z=0.30, waist=0.35, chest=0.36,
             belly=0.13, shoulder=0.42, arm=(0.15, 0.115), sleeve=bands((0.74, skin), (1, "#4a3a2c")), head=0.255, stride=0.17,
             lean=0, brow="#2a1c16", top=1.02, ripple=0.012, head_up=10, hands=(None, (0.24, -0.63, 0.78 + 0.03 * g.wave())))
    j = body(g, k)
    with g.at((0, 0, j.bob), j.lean):
        for h in (j.left, j.right):
            g.ball(h, 0.125, skin, seg=16)
        a = j.right
        d = np.array([-0.30, -0.22, 0.93])
        g.rod(a - d * 0.22, a + d * 0.30, 0.045, "#4a3a2c")
        g.rod(a + d * 0.26, a + d * 0.92, (0.09, 0.16, 0.16), "#7b848a")
        for i in range(12):  # Studs break the outline of the club.
            u = TAU * (i % 4) / 4 + (i // 4) * 0.8
            g.ball(a + d * (0.44 + 0.18 * (i // 4)) + 0.145 * np.array([np.cos(u), np.sin(u), 0.1]), 0.045, "#9aa3a8", seg=8)
        g.ball((0.37, 0, 0.66), (0.02, 0.028, 0.028), "#6b4632", seg=8)
        with g.at(j.head, j.head_rot):
            hair(g, k.head, "#2b2320", line=0.45, side=0.55, puff=1.07, low=0.05)
            g.ball((-0.10, 0, 0.29), (0.09, 0.09, 0.10), "#2b2320")
            g.ball((0.07, 0, -0.14), (0.21, 0.24, 0.12), "#2b2320", seg=20)


@figure("archer")
def archer(g: Fig) -> None:
    k = Look(robe=placket("#54603f", "#2f3626"), sleeve="#66724c", belt="#3a2f22", legs="#3f4034", boots="#2a241d", skin="#c99c78",
             hem=0.33, hem_z=0.33, shoulder=0.24, chest=0.22, arm=(0.08, 0.075), lean=6,
             hands=((0.50, 0.10, 0.93), (0.16, -0.32, 0.88 + 0.02 * g.wave())))
    j = body(g, k)
    with g.at((0, 0, j.bob), j.lean):
        def cloak(p: np.ndarray, a: np.ndarray, v: np.ndarray) -> np.ndarray:
            w = (1 - v) ** 1.4
            q = p.copy()
            q[..., 0] -= w * (0.16 + 0.05 * np.sin(TAU * (g.t * 2) + 2 * a))
            q[..., 1] += w * 0.05 * np.sin(TAU * g.t + a)
            return q
        g.lathe([(0.45, 0.34), (0.38, 0.62), (0.31, 0.90), (0.20, 1.08)], bands((0.09, "#35482f"), (1, "#4f6e43")),
                warp=cloak, keep=lambda u, v: np.abs((u + 0.5) % 1 - 0.5) > 0.17 + 0.10 * (1 - v), seg=60)
        h = j.left
        s = np.linspace(-1, 1, 25)[:, None]  # The bow bends to the front.
        arc = h + np.hstack([0.02 - 0.26 * s ** 2 + 0.05 * s ** 6, 0 * s, 0.68 * s])
        g.tube(arc, (0.022, 0.044, 0.054, 0.044, 0.022), "#bd8a48", seg=10)
        g.rod(arc[0], arc[-1], 0.010, "#cfc8b0", seg=6)
        g.ball(h, 0.08, k.skin, seg=14)
        g.rod((-0.30, -0.20, 0.72), (-0.26, 0.10, 1.18), 0.085, "#5d4129")
        for y in (0.06, 0.13, 0.20):
            g.blade((-0.27, y, 1.14), (-0.28, y + 0.06, 1.38), 0.08, "#c9c4b0", flat=(1, 0.3, 0), tip=0.1)
        with g.at(j.head, j.head_rot):
            hair(g, k.head, "#4f6e43", line=0.34, side=0.62, puff=1.15)
            g.rod((-0.24, 0, 0.18), (-0.52, 0, 0.13), (0.22, 0.02), "#4f6e43", same=True)
            g.ball((0.02, 0, 0.0), 0.352, "#3a2c22", keep=lambda u, v: v > 0.66, seg=32)


@figure("assassin")
def assassin(g: Fig) -> None:
    ph = g.wave()

    def wraps(u: np.ndarray, v: np.ndarray) -> np.ndarray:
        line = (v * 9 + 0.5 * np.sin(u * TAU)) % 1 < 0.2
        return np.where((line & (v > 0.5))[:, None], rgb("#686c80"), rgb("#424557"))
    k = Look(robe=wraps, belt="#6e2a33", sleeve=wraps, legs="#30323f", boots="#1b1c24", skin="#424557", hem=0.30, hem_z=0.36, eyes=None,
             shoulder=0.24, chest=0.21, waist=0.18, arm=(0.075, 0.065), lean=18, stride=0.27, lift=0.17, head=0.31, top=0.98,
             hands=((0.23, 0.42, 0.74 + 0.04 * ph), (0.02, -0.46, 0.72 - 0.04 * ph)), head_up=20, sway=1.3)
    j = body(g, k)
    with g.at((0, 0, j.bob), j.lean):
        for h, s in ((j.left, 1), (j.right, -1)):
            d = np.array([0.90, 0.20, 0.42]) if s > 0 else np.array([-0.70, -0.45, 0.50])
            g.rod(h - d * 0.09, h + d * 0.05, 0.034, "#1b1c24")
            g.blade(h + d * 0.04, h + d * 0.42, 0.125, "#b7c1cc", flat=(-0.4, 0, 1), curve=0.06, tip=0.5)
        for s, p in ((0.05, 0.0), (-0.05, 0.25)):
            g.ribbon(g.flow((-0.16, s, 0.62), (-0.40, s * 3, -0.12), 0.07, phase=p), (0.06, 0.09, 0.03), "#6e2a33")
        with g.at(j.head, j.head_rot):
            hair(g, k.head, "#505468", line=0.06, side=0.66, puff=1.1)
            g.ball((0.05, 0, -0.14), (0.29, 0.30, 0.19), "#505468")
            for s in (1, -1):
                a = np.radians(24 * s)
                g.ball(np.array([np.cos(a), np.sin(a), 0.04]) * 0.325, (0.03, 0.075, 0.036), "#ff3b34",
                       rot(yaw=24 * s) @ rot(roll=20 * s), kind=FLAT, seg=12)
            g.ribbon(g.flow((-0.30, 0.03, 0.05), (-0.46, 0.05, 0.04), 0.09), (0.08, 0.10, 0.03), "#505468")


@figure("jiangshi")
def jiangshi(g: Fig) -> None:
    up = max(0.0, np.sin(TAU * g.t)) ** 0.8  # In the air for the first half, on the ground for the second.
    land = max(0.0, np.sin(TAU * g.t - np.pi)) ** 2
    shake = 0.05 * land

    def robe(u: np.ndarray, v: np.ndarray) -> np.ndarray:
        front = np.abs((u + 0.5) % 1 - 0.5)
        out = np.where((v < 0.09)[:, None], rgb("#3f7f86"), rgb("#2f4256"))
        badge = (front < 0.10) & (np.abs(v - 0.72) < 0.09)
        core = (front < 0.055) & (np.abs(v - 0.72) < 0.045)
        out = np.where(badge[:, None], rgb("#b08c44"), out)
        return np.where(core[:, None], rgb("#7c3434"), out)
    k = Look(robe=robe, sleeve="#2f4256", cuff="#3f7f86", belt="#25303f", legs="#25303f", boots="#17191f", skin="#9db4a0",
             hem=0.36 + 0.05 * land, hem_z=0.22, arm=(0.095, 0.13), stride=0.0, lift=0.0, twist=0.0, lean=2 + 6 * land, eyes="#1a2420",
             top=1.06, hands=((0.62, 0.21, 0.98 - shake + 0.03 * up), (0.62, -0.21, 0.98 - shake + 0.03 * up)), sway=0.5)
    with g.at((0, 0, 0.30 * up), np.diag([1 + 0.06 * land, 1 + 0.06 * land, 1 - 0.09 * land])):
        j = body(g, k)
        with g.at((0, 0, 0), j.lean):
            for h in (j.left, j.right):
                g.ball(h + (0.06, 0, -0.01), (0.10, 0.07, 0.05), k.skin, seg=12)
            with g.at(j.head, j.head_rot):
                hair(g, k.head, "#1c1d25", line=0.25, side=0.62, puff=1.05)
                g.lathe([(0.40, 0.17), (0.43, 0.22), (0.40, 0.30)], "#1b1e28", rows=6)
                g.lathe([(0.36, 0.28), (0.33, 0.38), (0.16, 0.47), (0.03, 0.50)], "#8c3030")
                g.ball((0, 0, 0.52), 0.06, "#d0a548", seg=12)
                g.tube(g.flow((-0.34, 0, -0.05), (-0.16, 0, -0.56), 0.06, side=(1, 0, 0)), (0.05, 0.05, 0.02), "#1c1d25")
                flap = 0.10 * up + 0.02 * g.wave(0.1)
                s = np.linspace(0, 1, 10)[:, None]
                paper = np.hstack([0.365 + flap * s ** 2 + 0.0 * s, 0 * s - 0.0, 0.20 - 0.44 * s])

                def seal(u: np.ndarray, v: np.ndarray) -> np.ndarray:
                    mark = (np.abs(((v * 4) % 1) - 0.5) < 0.2) & (v > 0.12) & (v < 0.9)
                    side = np.abs(np.abs((u * 2) % 1 - 0.5)) < 0.22
                    return np.where((mark & side)[:, None], rgb("#b5372c"), rgb("#ecca55"))
                g.tube(paper, 0.10, seal, ry=0.012, up=(1, 0, 0), seg=24)


@figure("cultist")
def cultist(g: Fig) -> None:
    sw = 0.04 * g.wave()
    k = Look(robe=placket("#594370", "#33243f", hem="#7d9a3e"), sleeve="#664f7c", cuff="#33243f", belt="#33243f", legs="#2b2233", boots="#201926",
             skin="#8f9a78", hem=0.41, hem_z=0.21, arm=(0.09, 0.16), eyes=None, lean=9, stride=0.17,
             hands=(None, (0.46, -0.26, 0.90 + sw)), head=0.31)
    j = body(g, k)
    with g.at((0, 0, j.bob), j.lean):
        h = j.right + (0.06, 0, 0.05)
        g.ball(h + (0, 0, 0.05), 0.145, "#8a7a3a", seg=18)
        g.ball(h + (0.0, 0, 0.23), 0.09, "#9c8b45", seg=16)
        g.rod(h + (0, 0, 0.29), h + (0.03, 0, 0.37), 0.032, "#4c3a22")
        g.ball(h + (0.09, -0.05, -0.02), (0.075, 0.09, 0.09), "#9be33f", kind=FLAT, seg=14)
        for i in range(3):  # Drops fall in turn, and each one is gone when the loop ends.
            f = (g.t + i / 3) % 1
            r = 0.045 * min(1.0, f * 6) * (1 - 0.5 * f)
            g.ball(h + (0.10, -0.05, -0.10 - 0.52 * f ** 1.6), (r, r, r * 1.6), "#9be33f", kind=FLAT, seg=10)
        with g.at(j.head, j.head_rot):
            g.ball((0.03, 0, 0), (0.30, 0.30, 0.29), "#1d1524")
            hair(g, k.head, "#664f7c", line=0.40, side=0.66, puff=1.22)
            g.rod((-0.18, 0, 0.26), (-0.46, 0, 0.40), (0.23, 0.02), "#664f7c", same=True)
            for s in (1, -1):
                a = np.radians(23 * s)
                g.ball(np.array([np.cos(a), np.sin(a), -0.05]) * 0.325, (0.03, 0.045, 0.035), "#c8f060", kind=FLAT, seg=10)


@figure("spear")
def spear(g: Fig) -> None:
    def lamellar(u: np.ndarray, v: np.ndarray) -> np.ndarray:
        row = np.floor(v * 11)
        gap = ((v * 11) % 1 < 0.22) | (((u * 14 + 0.5 * (row % 2)) % 1) < 0.14)
        out = np.where(gap[:, None], rgb("#46525a"), rgb("#7f8f97"))
        return np.where((v < 0.10)[:, None], rgb("#6e2f2f"), out)
    sw = 0.03 * g.wave()
    k = Look(robe=lamellar, belt="#5a3428", sleeve=bands((0.45, "#6e2f2f"), (1, "#5d4a3a")), legs="#4a3b36", boots="#26231f", skin="#c49a78",
             hem=0.37, hem_z=0.32, waist=0.25, chest=0.28, shoulder=0.31, arm=(0.09, 0.08), lean=4, brow="#2a1c16", stride=0.19,
             hands=((0.46, 0.02, 0.80 + sw), (0.12, -0.42, 0.68 + sw)), ripple=0.015)
    j = body(g, k)
    with g.at((0, 0, j.bob), j.lean):
        for s in (1, -1):
            g.ball((0, s * 0.32, k.top - 0.06), (0.15, 0.13, 0.13), "#93a2a9", rot(roll=-25 * s))
        a = j.right + np.array([0.02, -0.03, 0.0])
        d = np.array([0.80, 0.50, 0.33])  # A level spear reads better than an upright one behind the helmet.
        g.rod(a - d * 0.74, a + d * 0.80, 0.036, "#a5743f")
        g.ball(a, 0.085, k.skin, seg=14)
        g.ball(j.left, 0.085, k.skin, seg=14)
        tip = a + d * 0.80
        g.tube(np.stack([tip - d * 0.03, tip - d * 0.10 - (0.03 + sw, 0, 0.05), tip - d * 0.18 - (0.08 + sw, 0, 0.10)]), (0.05, 0.09, 0.02),
               "#b23c3a")
        g.blade(tip, tip + d * 0.31, 0.19, "#ccd5da", flat=(-0.3, -0.2, 1), tip=0.8)
        with g.at(j.head, j.head_rot):
            hair(g, k.head, "#6f7e86", line=0.18, side=0.62, puff=1.13)
            g.lathe([(0.37, 0.10), (0.44, 0.09), (0.40, 0.17)], "#56636b", rows=6)
            g.rod((0, 0, 0.34), (0, 0, 0.46), (0.06, 0.03), "#b08c44")
            g.tube(g.flow((0, 0, 0.46), (-0.34, 0, 0.02), 0.05, drop=0.18), (0.04, 0.09, 0.02), "#b23c3a")
