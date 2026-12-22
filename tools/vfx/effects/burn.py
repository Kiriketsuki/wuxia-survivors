"""Burn. Small flames lick up round a burning enemy. The middle stays open, so the enemy shows."""
import numpy as np
from wx import *

META = dict(id="burn", size=(96, 128), frames=12, fps=14, view="tilt", span=1.6, palette="fire",
            anchor=(0.5, 0.15), loop=True, bloom=0.35, samples=32)


def m_tongue(n: Shader) -> None:
    """One flame drawn like a brush lick: dark red skin, orange flesh, pale heart near the root."""
    u, v = n.uv()
    c = n.clamp(1 - n.abs(v * 2 - 1))
    f = n.noise(u * 1.6 - n.param("flow"), v * 2.6, n.param("seed"), detail=4, rough=0.6, distort=0.5)
    f = n.smooth(0.3, 0.7, f)
    d = c + (f - 0.56) * (0.35 + 0.95 * u)
    skin = n.smooth(0.06, 0.20, d)
    flesh = n.smooth(0.22, 0.46, d - u * 0.10)
    heart = n.smooth(0.42, 1.0, d - u * 0.55)
    root = n.smooth(0.0, 0.22, u)
    e = n.attr()
    n.out(alpha=n.clamp(skin * 0.6 * root * e), body=(skin * 0.18 + flesh * 0.30 + heart * 0.62) * e * root,
          glow=(skin * 0.12 + flesh * 0.24 + heart * 0.85) * e * root)


def m_soot(n: Shader) -> None:
    """A stroke of soot behind each flame. It gives the light a dark ground to stand on."""
    u, v = n.uv()
    c = n.clamp(1 - n.abs(v * 2 - 1))
    f = n.smooth(0.3, 0.7, n.noise(u * 1.8, v * 5.0, 2.0, detail=4))
    n.out(alpha=n.smooth(0.15, 0.6, c * 0.8 + f * 0.45 - u * 0.25) * n.smooth(0.0, 0.3, c) * n.attr() * 0.75, body=0.03)


def build(fx: Fx) -> None:
    r = np.random.default_rng(6)
    n = 13
    fx.f = []
    for j in range(n):
        a = TAU * j / n + r.normal(0, 0.12)
        side = abs(math.cos(a))
        # Flames at the sides grow tall. Flames in front stay low and leave the enemy in view.
        h = (0.42 + 0.95 * side ** 2) if math.sin(a) < 0 else (0.95 + 0.55 * side)
        fx.f.append(dict(a=a, h=h * r.uniform(0.8, 1.15), ph=(j * 0.382) % 1.0, w=r.uniform(0.17, 0.26), k=r.uniform(-1, 1)))
        fx.mat(f"t{j}", m_tongue, seed=3.3 * j)
    fx.mat("soot", m_soot)
    fx.mat("mote", "orb", soft=3, hot=1.8, core=0.3)
    fx.mat("pool", "orb", soft=1.6, hot=0.0)
    m = 13
    fx.e = dict(x=r.uniform(-0.5, 0.5, m), z=r.uniform(0.2, 1.2, m), up=r.uniform(0.7, 1.4, m), ph=r.uniform(0, 1, m), s=r.uniform(0.045, 0.085, m), k=r.uniform(0, TAU, m))


def frame(fx: Fx, t: float, i: int) -> None:
    fx.set("pool", gain=0.14)
    fx.plane((0, 0, 0), 1.1, "pool")

    # Every tongue lives for one loop and starts at its own time, so the loop has no seam.
    for j, q in enumerate(fx.f):
        age = (t + q["ph"]) % 1.0
        grow = ease_out(remap(age, 0, 0.45), 2)
        lift = ease_in(remap(age, 0.35, 1.0), 1.6)  # The root lets go of the ground and the tip curls away.
        k = np.linspace(0, 1, 22)
        z0, z1 = 0.95 * q["h"] * lift, q["h"] * (0.25 + 0.95 * grow + 0.45 * lift)
        z = z0 + (z1 - z0) * k
        sway = 0.15 * np.sin(k * 5.2 - TAU * age + q["k"] * 3) * k ** 0.8 + 0.05 * q["k"] * k
        r = 0.45 - 0.10 * k * grow
        p = np.stack([r * math.cos(q["a"]) + sway, 0.6 * r * math.sin(q["a"]) + 0 * k, z], 1)
        w = q["w"] * (1.45 * np.sin(np.clip(k ** 0.72 * 0.93 + 0.07, 0, 1) * PI) + 0.005) * (0.45 + 0.55 * grow) * (1 - 0.75 * lift)
        fx.set(f"t{j}", flow=1.4 * age)
        on = float(ss(0, 0.12, age) * (1 - ss(0.72, 1.0, age)))
        fx.ribbon(p + np.array([0.03 * q["k"], 0.03, 0.10 + 0.12 * lift]) - fx.view * 3, w * 1.35, "soot", on)
        fx.ribbon(p, w, f"t{j}", on, cols=7)

    e = fx.e
    age = (t + e["ph"]) % 1.0
    p = np.stack([e["x"] + 0.07 * np.sin(5 * age + e["k"]), 0 * age - 0.5, e["z"] + e["up"] * age], 1)
    fx.dots(p, e["s"] * (1.2 - 0.6 * age), "mote", 1.7 * np.sin(age * PI) ** 1.2)
