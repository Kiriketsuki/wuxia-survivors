"""Landmarks and local frames of the statue, shared by the sculptor and the point placer.

Units are metres. x grows to the figure's left (the viewer's right in the front view),
-y is the front, z is up. The figure is symmetric, so only x >= 0 is described.
"""
import numpy as np

Vec = np.ndarray


def v3(*a: float) -> Vec:
    return np.array(a, float)


def unit(a: Vec) -> Vec:
    return a / np.linalg.norm(a)


# One camera serves both views. The back view is the same camera turned round the z axis.
CAM_SPAN = 2.09      # image height in metres
CAM_Z = 0.887        # height of the image centre
IMG_W, IMG_H = 720, 1280

# Arms hang about 20 degrees from the body so that the hands clear the thighs.
SHOULDER = v3(0.187, 0.012, 1.432)
ELBOW = v3(0.298, 0.022, 1.135)
WRIST = v3(0.374, -0.010, 0.888)

HIP = v3(0.092, 0.006, 0.930)
ANKLE = v3(0.118, 0.022, 0.085)
LEG_TURN = np.radians(14)
FOOT_TURN = np.radians(27)
# The spirit floats with its toes down, like the figures on old channel charts.
# The front view then shows the back of the foot and the back view shows the sole.
FOOT_DROP = np.radians(50)


class Frame:
    """A point with three axes. at(a, b, c) walks along them."""

    def __init__(self, o: Vec, a: Vec, b: Vec, c: Vec):
        self.o, self.a, self.b, self.c = o, a, b, c

    def at(self, a: float, b: float, c: float) -> Vec:
        return self.o + a * self.a + b * self.b + c * self.c


def limb(p: Vec, q: Vec, front: Vec) -> Frame:
    """Axes: down the bone, towards the front, and to the lateral side."""
    d = unit(q - p)
    f = unit(front - d * (front @ d))
    lat = np.cross(f, d)
    return Frame(p, d, f, lat if lat[0] > 0 else -lat)


UPPER_ARM = limb(SHOULDER, ELBOW, v3(0, -1, 0))
FOREARM = limb(ELBOW, WRIST, v3(0, -1, 0))
LEG = limb(HIP, ANKLE, v3(np.sin(LEG_TURN), -np.cos(LEG_TURN), 0))


def _hand() -> Frame:
    d = unit(v3(0.21, -0.10, -1.0))
    return limb(WRIST, WRIST + d, v3(0.10, -1, 0))


# HAND axes: towards the fingers, out of the palm, towards the thumb.
HAND = _hand()


def _foot() -> Frame:
    out = v3(np.sin(FOOT_TURN), -np.cos(FOOT_TURN), 0)
    fwd = out * np.cos(FOOT_DROP) + v3(0, 0, -np.sin(FOOT_DROP))
    up = out * np.sin(FOOT_DROP) + v3(0, 0, np.cos(FOOT_DROP))
    med = np.cross(up, fwd)
    return Frame(ANKLE, fwd, up, med if med[0] < 0 else -med)


# FOOT axes: heel to toe, up to the instep, towards the big toe.
FOOT = _foot()

# name: base, tip, radius at the base, radius at the tip, in HAND axes (along, palm, thumb side).
FINGERS = {
    "index": ((0.088, 0.000, 0.0325), (0.176, 0.012, 0.0430), 0.0110, 0.0086),
    "middle": ((0.092, 0.002, 0.0110), (0.190, 0.014, 0.0140), 0.0112, 0.0087),
    "ring": ((0.088, 0.001, -0.0108), (0.179, 0.014, -0.0160), 0.0108, 0.0084),
    "little": ((0.080, -0.001, -0.0315), (0.150, 0.012, -0.0430), 0.0098, 0.0076),
}
THUMB = ((0.018, 0.006, 0.0220), (0.066, 0.016, 0.0510), (0.116, 0.018, 0.0690))

# name: base, tip, radius, in FOOT axes (along, up, medial side).
TOES = {
    "big": ((0.150, -0.050, 0.0290), (0.202, -0.054, 0.0270), 0.0138),
    "second": ((0.150, -0.049, 0.0070), (0.203, -0.056, 0.0030), 0.0094),
    "third": ((0.144, -0.050, -0.0100), (0.193, -0.057, -0.0165), 0.0088),
    "fourth": ((0.134, -0.052, -0.0250), (0.179, -0.058, -0.0345), 0.0084),
    "small": ((0.122, -0.054, -0.0390), (0.161, -0.059, -0.0510), 0.0084),
}
