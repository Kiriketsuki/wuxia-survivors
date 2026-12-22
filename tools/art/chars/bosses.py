"""The three bosses. Smaller heads and long bodies make them look tall. They carry more detail."""
from __future__ import annotations

import numpy as np

from cast import figure
from geo import FLAT, MIST, TAU, Fig, bez, rgb, rot
from rig import Look, bands, body, hair

BOSS = dict(w=256, h=272, span=4.2, line=1.25, fps=10)


def tiger(freq: float) -> object:
    """Orange fur with black stripes that taper, and a pale edge."""
    def paint(u: np.ndarray, v: np.ndarray) -> np.ndarray:
        x = (u * freq + 0.10 * np.sin(v * 17)) % 1
        w = 0.34 * np.abs(np.sin(v * 8 + np.floor(u * freq) * 2.1))
        out = np.where((np.abs(x - 0.5) < w * 0.5)[:, None], rgb("#2a1a16"), rgb("#d98632"))
        return np.where((v < 0.10)[:, None], rgb("#ead9b8"), out)
    return paint


@figure("boss_chief", scale=1.78, **BOSS)
def boss_chief(g: Fig) -> None:
    skin = "#b97f58"

    def cloth(u: np.ndarray, v: np.ndarray) -> np.ndarray:
        front = np.abs((u + 0.5) % 1 - 0.5)
        out = np.where((v < 0.5)[:, None], rgb("#54402f"), rgb("#6b4c34"))
        out = np.where(((front < 0.11) & (v > 0.52))[:, None], rgb(skin), out)
        out = np.where(((front < 0.085) & (v < 0.46))[:, None], rgb("#7c2b28"), out)
        return np.where((v < 0.07)[:, None], rgb("#2e221a"), out)
    k = Look(robe=cloth, belt="#c79a45", skin=skin, legs="#3b322b", boots="#241d19", hem=0.46, hem_z=0.28, waist=0.31, chest=0.36, belly=0.05,
             shoulder=0.44, top=1.22, arm=(0.145, 0.12), arm_len=0.52, head=0.27, lean=5, stride=0.20, brow="#1d1512", ripple=0.015,
             sleeve=bands((0.62, skin), (0.68, "#c79a45"), (1, "#3a2a20")), head_up=12,
             hands=(None, (0.10, -0.74, 0.96 + 0.025 * g.wave())))
    j = body(g, k)
    with g.at((0, 0, j.bob), j.lean):
        for h in (j.left, j.right):
            g.ball(h, 0.125, skin, seg=16)
        g.ball((0.32, 0, 0.76), (0.05, 0.10, 0.09), "#e8c15a", seg=16)

        def hide(p: np.ndarray, a: np.ndarray, v: np.ndarray) -> np.ndarray:
            w = (1 - v) ** 1.5
            q = p.copy()
            q[..., 0] -= w * (0.20 + 0.04 * np.sin(TAU * g.t * 2 + 2 * a))
            q[..., 1] += w * 0.05 * np.sin(TAU * g.t + a)
            q[..., 2] += 0.07 * w * np.cos(a * 7)
            return q
        g.lathe([(0.56, 0.50), (0.53, 0.82), (0.50, 1.08), (0.36, 1.24), (0.20, 1.29)], tiger(13), warp=hide, squash=0.82,
                keep=lambda u, v: np.abs((u + 0.5) % 1 - 0.5) > 0.13 + 0.12 * (1 - v), seg=130, rows=60)
        for s in (1, -1):  # Two paws hang down over the chest.
            g.tube(bez((0.20, s * 0.30, 1.20), (0.40, s * 0.26, 1.12), (0.38, s * 0.20, 0.92), 10), (0.085, 0.075, 0.085),
                   bands((0.3, "#d98632"), (0.42, "#2a1a16"), (0.62, "#d98632"), (0.72, "#2a1a16"), (1, "#ead9b8")))
        a = j.right + np.array([0.03, -0.03, 0.0])
        d = np.array([-0.16, -0.12, 0.98])
        g.rod(a - d * 0.66, a + d * 0.62, 0.036, bands((0.05, "#c79a45"), (0.93, "#6e2a26"), (1, "#c79a45")))
        g.ball(a, 0.115, skin, seg=14)
        top = a + d * 0.62
        g.ball(top, 0.075, "#e8c15a", seg=14)
        out = np.array([-0.74, -0.67, 0.0])  # The edge looks away from the body and flat to the camera.
        g.blade(top, top + d * 0.78 + out * 0.02, 0.26, "#d3dce1", flat=-out, curve=0.26, tip=0.5, grow=0.7, thick=0.03)
        g.blade(top + d * 0.16, top + d * 0.36 - out * 0.30, 0.11, "#d3dce1", flat=(0.2, 0, 1), tip=0.8)
        g.tube(g.flow(top, (-0.22, 0, -0.26), 0.05), (0.03, 0.07, 0.03), "#c23a36")
        with g.at(j.head, j.head_rot):
            g.ball((0.07, 0, -0.17), (0.21, 0.25, 0.17), "#1d1512", seg=20)
            g.rod((0.18, 0, -0.18), (0.24, 0, -0.44), (0.13, 0.02), "#1d1512", same=True)
            # The tiger head sits on top of his own, with the upper jaw above his brow.
            hair(g, k.head, tiger(9), line=0.34, side=0.62, puff=1.16)
            with g.at((-0.07, 0, 0.27), rot(pitch=-14)):
                def mask(u: np.ndarray, v: np.ndarray) -> np.ndarray:
                    f = np.abs((u + 0.5) % 1 - 0.5)  # Three bars on the brow and rings to the back.
                    bars = ((np.abs(f - 0.0) < 0.018) | (np.abs(f - 0.07) < 0.014 + 0.02 * (v - 0.6))) & (v > 0.66) & (v < 0.90)
                    rings = (((f * 13) % 1) < 0.42) & (f > 0.13) & (np.abs(((v * 4) % 1) - 0.5) < 0.38)
                    out = np.where((bars | rings)[:, None], rgb("#2a1a16"), rgb("#d98632"))
                    return np.where(((f < 0.17) & (v < 0.48))[:, None], rgb("#ead9b8"), out)
                g.ball((0, 0, 0), (0.31, 0.31, 0.22), mask, seg=120)
                for s in (1, -1):
                    g.ball((0.29, s * 0.065, -0.03), (0.09, 0.085, 0.07), "#f3e6c9", seg=16, same=s < 0)
                    g.ball((0.25, s * 0.135, 0.09), (0.045, 0.06, 0.028), "#ffd75e", rot(roll=24 * s), seg=12)
                    g.ball((0.29, s * 0.13, 0.09), (0.02, 0.018, 0.026), "#2a1a16", seg=8)
                    g.ball((-0.08, s * 0.23, 0.17), (0.05, 0.075, 0.085), "#d98632", seg=14)
                    g.ball((-0.045, s * 0.235, 0.17), (0.03, 0.045, 0.05), "#4a2a1c", seg=12)
                    g.rod((0.33, s * 0.075, -0.07), (0.34, s * 0.08, -0.20), (0.034, 0.005), "#fffbe8", seg=8)
                g.ball((0.375, 0, 0.02), (0.03, 0.045, 0.028), "#a8443c", seg=10)


def skull(g: Fig, c: np.ndarray, r: float, yaw: float, bone: str) -> None:
    with g.at(c, rot(yaw=yaw)):
        g.ball((0, 0, 0), r, bone, seg=16)
        g.ball((r * 0.35, 0, -r * 0.75), (r * 0.55, r * 0.6, r * 0.45), bone, seg=12, same=True)
        for s in (1, -1):
            g.ball((r * 0.80, s * r * 0.40, -r * 0.05), (r * 0.25, r * 0.28, r * 0.32), "#1c1420", seg=8)


@figure("boss_matron", scale=1.72, **BOSS)
def boss_matron(g: Fig) -> None:
    def cloth(u: np.ndarray, v: np.ndarray) -> np.ndarray:
        fold = np.abs(np.sin(u * TAU * 5 + v * 3)) < 0.16
        out = np.where((fold & (v < 0.5))[:, None], rgb("#a9a3ae"), rgb("#ddd8d6"))
        k = np.clip((0.22 - v) / 0.22, 0, 1)[:, None]
        out = out * (1 - k) + rgb("#8d6f7e") * k
        seam = np.abs((u - np.clip(v - 0.5, 0, 1) * 0.12 + 0.5) % 1 - 0.5) < 0.035
        return np.where((seam & (v > 0.5))[:, None], rgb("#7c2333"), out)
    sw = g.wave()
    k = Look(robe=cloth, belt="#7c2333", sleeve="#d6d0d0", cuff="#8d6f7e", skin="#e6e2dc", legs="#b9b2b4", boots="#5a4a55", hem=0.44, hem_z=0.10,
             waist=0.185, chest=0.215, shoulder=0.25, top=1.42, arm=(0.08, 0.21), arm_len=0.6, head=0.255, neck=0.05, lean=2, stride=0.12,
             lift=0.04, twist=3, torn=0.24, eyes="#1c1018", head_up=14, sway=1.4, folds=6,
             hands=((0.30, 0.50, 1.16 + 0.04 * sw), (0.40, -0.44, 1.10 - 0.04 * sw)))
    j = body(g, k)
    with g.at((0, 0, j.bob), j.lean):
        for h, s in ((j.left, 1), (j.right, -1)):
            for i in range(4):  # Long bone fingers.
                b = h + (0.05, s * (i - 1.5) * 0.035, 0.0)
                g.tube(bez(b, b + (0.13, s * (i - 1.5) * 0.03, 0.05), b + (0.23, s * (i - 1.5) * 0.045, -0.06), 8), (0.022, 0.02, 0.004), "#f4efe2",
                       seg=8, same=i > 0)
        for s, p in ((0.06, 0.0), (-0.06, 0.3)):
            g.ribbon(g.flow((0.17, s, 0.74), (0.02, s * 1.6, -0.52), 0.05, phase=p, side=(0, 1, 0)), (0.07, 0.09, 0.05), "#7c2333", flat=(0, 1, 0))
        with g.at(j.head, j.head_rot):
            hair(g, k.head, "#4a4454", line=0.42, side=0.58, puff=1.1)
            g.tube(g.flow((-0.18, 0, 0.05), (-0.34, 0, -1.15), 0.08, side=(1, 0, 0)), (0.22, 0.25, 0.20, 0.03), "#4a4454",
                   ry=(0.12, 0.10, 0.06, 0.02), up=(1, 0, 0))
            for s in (1, -1):
                g.tube(g.flow((0.10, s * 0.235, 0.02), (0.0, s * 0.06, -0.66), 0.04, phase=0.2 * s), (0.05, 0.05, 0.012), "#4a4454")
                a = np.radians(24 * s)
                g.ball(np.array([np.cos(a), np.sin(a), -0.09]) * k.head * 1.02, (0.022, 0.022, 0.030), "#ff4b5c", kind=FLAT, seg=8)
                g.rod((0.235, s * 0.06, -0.14), (0.225, s * 0.07, -0.23), (0.014, 0.008), "#7c2333", seg=6)
            g.lathe([(0.265, 0.12), (0.285, 0.15), (0.265, 0.18)], "#efe6cf", rows=5)
            for i in range(9):  # The crown is a ring of rib bones. The front ones stand taller.
                a = TAU * i / 9
                r = np.array([np.cos(a), np.sin(a), 0])
                t = 0.23 + 0.13 * (np.cos(a) + 1) / 2
                g.tube(bez(r * 0.265 + (0, 0, 0.15), r * 0.37 + (0, 0, 0.15 + t * 0.6), r * 0.29 + (0, 0, 0.17 + t), 8), (0.036, 0.032, 0.006),
                       "#efe6cf", seg=8)
            skull(g, np.array([0.28, 0, 0.21]), 0.075, 0, "#fff8e4")
    n = 8
    for i in range(n):  # The beads move on by one place in each loop, so the ring has no seam.
        a = TAU * (i + g.t) / n
        c = np.array([0.76 * np.cos(a), 0.76 * np.sin(a), 0.80 + 0.07 * np.sin(2 * a + TAU * g.t)])
        skull(g, c, 0.105, -48 + 40 * np.cos(a + 0.8), "#eee5cd")  # They all look out at the player.


@figure("boss_patriarch", scale=1.8, **BOSS)
def boss_patriarch(g: Fig) -> None:
    def cloth(u: np.ndarray, v: np.ndarray) -> np.ndarray:
        front = np.abs((u + 0.5) % 1 - 0.5)
        out = np.where((np.abs(np.sin(u * TAU * 4 + 1)) < 0.18)[:, None] & (v < 0.45)[:, None], rgb("#7c1420"), rgb("#b01f2b"))
        out = np.where((front < 0.055)[:, None], rgb("#241318"), out)
        out = np.where(((front > 0.055) & (front < 0.075))[:, None], rgb("#d9a94a"), out)
        k = np.clip((0.25 - v) / 0.25, 0, 1)[:, None]
        return out * (1 - k) + rgb("#4a0b16") * k
    sw = g.wave()
    k = Look(robe=cloth, belt="#241318", sleeve="#b01f2b", cuff="#6e111d", skin="#e3cdbf", hem=0.45, hem_z=0.02, waist=0.23, chest=0.28,
             shoulder=0.32, top=1.20, arm=(0.10, 0.25), arm_len=0.55, head=0.265, lean=2, stride=0.0, twist=2, feet=False, torn=0.30, eyes=None,
             head_up=14, sway=1.6, folds=5, hands=((0.24, 0.62, 1.06 + 0.04 * sw), (0.20, -0.70, 1.02 + 0.04 * sw)))
    for arm in range(3):  # Three arms of red mist turn below him. One third of a turn closes the loop.
        for i in range(11):
            f = i / 10
            a = TAU * (arm + g.t) / 3 - 2.3 * f
            q = 0.16 + 0.39 * f
            big = 0.15 * (1 - f) + 0.035
            g.ball((q * np.cos(a), q * np.sin(a), 0.20), (big, big, big * 0.6), "#8c1426" if i < 4 else "#c22238", kind=MIST, seg=14)
    with g.at((0, 0, 0.33 + 0.04 * g.wave(0.25))):
        j = body(g, k)
        with g.at((0, 0, 0), j.lean):
            for s in (1, -1):  # Stiff shoulder plates widen the outline.
                g.blade((0.0, s * 0.16, 1.20), (-0.06, s * 0.66, 1.34), 0.30, "#241318", flat=(1, 0, 0), tip=0.7, thick=0.05)
                g.blade((0.0, s * 0.16, 1.225), (-0.055, s * 0.58, 1.35), 0.17, "#d9a94a", flat=(1, 0, 0), tip=0.7, thick=0.05)
            for h, p in ((j.left, 0.0), (j.right, 0.5)):
                g.ball(h + (0.10, 0, 0.14), 0.095 + 0.008 * g.wave(p, 2), "#ff3b40", kind=FLAT, seg=16)
                g.ball(h + (0.15, -0.045, 0.20), 0.045, "#ffd9c8", kind=FLAT, seg=12)
                for i in range(3):
                    a = TAU * (g.t + i / 3)
                    g.ball(h + (0.10 + 0.17 * np.cos(a), 0.17 * np.sin(a), 0.14 + 0.05 * np.sin(a + i)), 0.024, "#ff6a5a", kind=FLAT, seg=8)
            with g.at(j.head, j.head_rot):
                hair(g, k.head, "#e6e8ee", line=0.36, side=0.60, puff=1.12)
                g.tube(g.flow((-0.18, 0, 0.05), (-1.02, -0.12, -0.62), 0.12, side=(0.3, 0, 1)), (0.22, 0.27, 0.24, 0.03), "#dfe2ea",
                       ry=(0.12, 0.11, 0.07, 0.02), up=(1, 0, 0))
                for s in (1, -1):
                    g.tube(g.flow((0.10, s * 0.24, 0.04), (-0.12, s * 0.16, -0.72), 0.06, phase=0.2 * s), (0.055, 0.06, 0.012), "#e6e8ee")
                    a = np.radians(24 * s)
                    d = np.array([np.cos(a), np.sin(a), 0])
                    g.ball((d + (0, 0, -0.06)) * k.head * 0.99, (0.025, 0.055, 0.030), "#ff2f36", rot(yaw=24 * s) @ rot(roll=18 * s), kind=FLAT, seg=10)
                    g.ball((d + (0, 0, 0.13)) * k.head * 0.99, (0.03, 0.09, 0.022), "#f4f5f8", rot(yaw=24 * s) @ rot(roll=26 * s), seg=10)
                    g.tube(bez((0.25, s * 0.04, -0.10), (0.31, s * 0.12, -0.14), (0.27, s * 0.14, -0.32), 8), (0.02, 0.022, 0.004), "#f4f5f8", seg=8)
                g.tube(g.flow((0.22, 0, -0.19), (0.05, 0, -0.44), 0.03), (0.085, 0.07, 0.01), "#e6e8ee", ry=(0.05, 0.05, 0.01), up=(1, 0, 0))
                g.lathe([(0.13, 0.25), (0.16, 0.30), (0.12, 0.40)], "#241318", rows=6)
                for i, (y, t) in enumerate(((0, 0.36), (0.11, 0.25), (-0.11, 0.25))):
                    g.blade((0.10, y, 0.26), (0.09, y * 1.9, 0.30 + t), 0.10, "#d9a94a", flat=(0, 1, 0), tip=0.8, thick=0.03)
                g.ball((0.15, 0, 0.36), 0.032, "#ff3b40", kind=FLAT, seg=10)
