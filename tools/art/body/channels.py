"""Where each acupoint sits and how each vessel runs.

A spot is (side, origin, direction). A ray leaves the origin inside the body and the spot is
where it breaks the skin. An origin of None marks a spot that is seen straight from the camera.

One cun is a body measure, so it changes with the part: the elbow crease to the wrist crease is
12 cun, the knee crease to the ankle 16, the navel to the pubic bone 5, the breastbone to the
navel 8, nipple to nipple 8. The front view shows the figure's left half on the viewer's right.
The back view shows the right half there. The figure is symmetric, so one set of x values serves.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import frames as F  # noqa: E402
from frames import Vec, v3  # noqa: E402

Spot = tuple[str, Vec | None, Vec]

CUN_X = 0.025        # across the chest, belly and back
CUN_BELLY = 0.0266   # navel to pubic bone
CUN_RIB = 0.0234     # breastbone to navel
CUN_ARM = 0.0218     # elbow to wrist
CUN_LEG = 0.0259     # knee crease to ankle
NAVEL, PUBIS, NIPPLE = 1.078, 0.945, 1.315
KNEE, MALLEOLUS = 0.500, 0.085


def P(side: str, x: float, z: float) -> Spot:
    """A spot on the trunk, given as the camera sees it."""
    return side, None, v3(x, 0, z)


def H(side: str, x: float, z: float) -> Spot:
    """A spot on the head, in the units of the head sculpt."""
    k, z0 = 1.06, 1.575
    return side, None, v3(x * k, 0, z0 + (z - z0) * k)


def _ring(side: str, fr: F.Frame, along: float, deg: float) -> Spot:
    """A spot round a limb. 0 is the front, 90 the outer side, 180 the back, -90 the inner side."""
    a = np.radians(deg)
    return side, fr.at(along, 0, 0), np.cos(a) * fr.b + np.sin(a) * fr.c


def U(side: str, along: float, deg: float) -> Spot:
    return _ring(side, F.UPPER_ARM, along, deg)


def R(side: str, cun: float, deg: float) -> Spot:
    """On the forearm, in cun above the wrist crease."""
    return _ring(side, F.FOREARM, 0.262 - cun * CUN_ARM, deg)


def L(side: str, z: float, deg: float) -> Spot:
    """On the leg, by height."""
    return _ring(side, F.LEG, (F.HIP[2] - z) / -F.LEG.a[2], deg)


def HN(side: str, o: tuple[float, float, float], palm: float, thumb: float) -> Spot:
    return side, F.HAND.at(*o), F.unit(palm * F.HAND.b + thumb * F.HAND.c)


def FT(side: str, o: tuple[float, float, float], up: float, medial: float) -> Spot:
    return side, F.FOOT.at(*o), F.unit(up * F.FOOT.b + medial * F.FOOT.c)


def _along(a: tuple[float, ...], b: tuple[float, ...], t: float) -> tuple[float, float, float]:
    x, y, z = np.array(a) * (1 - t) + np.array(b) * t
    return float(x), float(y), float(z)


def finger(side: str, name: str, t: float, palm: float, thumb: float) -> Spot:
    a, b, _, _ = F.FINGERS[name]
    return HN(side, _along(a, b, t), palm, thumb)


def toe(side: str, name: str, t: float, up: float, medial: float) -> Spot:
    a, b, _ = F.TOES[name]
    return FT(side, _along(a, b, t), up, medial)


f, b = "front", "back"
cx = CUN_X

POINTS: dict[str, Spot] = {
    # Lung: from under the collarbone, down the thumb side of the inner arm, to the thumb.
    "LU1": P(f, 6 * cx, 1.395), "LU5": R(f, 12, 32), "LU7": R(f, 1.5, 70), "LU9": R(f, 0, 48),
    "LU11": HN(f, _along(F.THUMB[1], F.THUMB[2], 0.80), 0.0, 1.0),
    # Large intestine: from the index finger, up the thumb side of the outer arm, to the nose.
    "LI1": finger(b, "index", 0.88, -0.5, 1.0), "LI4": HN(b, (0.054, 0.0, 0.034), -1.0, 0.25),
    "LI10": R(b, 10, 112), "LI11": R(b, 12, 104), "LI20": H(f, 0.0185, 1.6440),
    # Stomach: from under the eye, down the front, to the second toe.
    "ST1": H(f, 0.0320, 1.6715), "ST25": P(f, 2 * cx, NAVEL), "ST36": L(f, KNEE - 0.015 - 3 * CUN_LEG, 26),
    "ST40": L(f, MALLEOLUS + 8 * CUN_LEG, 42), "ST45": toe(f, "second", 0.86, 1.0, -0.45),
    # Spleen: from the big toe, up the inner leg, to the side of the chest.
    "SP1": toe(f, "big", 0.86, 0.6, 0.8), "SP3": FT(f, (0.126, -0.050, 0.020), 0.15, 1.0),
    "SP6": L(f, MALLEOLUS + 3 * CUN_LEG, -72), "SP9": L(f, 0.447, -70), "SP21": P(f, 0.150, 1.238),
    # Heart: from the armpit, down the little finger side of the inner arm, to the little finger.
    "HT1": P(f, 0.180, 1.322), "HT3": R(f, 12, -62), "HT5": R(f, 1, -48), "HT7": R(f, 0, -46),
    "HT9": finger(f, "little", 0.88, 0.0, 1.0),
    # Small intestine: from the little finger, up the outer arm, over the shoulder blade, to the ear.
    "SI1": finger(b, "little", 0.88, -0.5, -1.0), "SI3": HN(b, (0.070, 0.0, -0.032), -0.25, -1.0),
    "SI6": R(b, 1, -145), "SI11": P(b, 0.104, 1.388), "SI19": H(f, 0.0665, 1.6790),
    # Bladder: from the inner eye, over the head, down the back in the 1.5 cun line, to the small toe.
    "BL1": H(f, 0.0165, 1.6870), "BL13": P(b, 1.5 * cx, 1.434), "BL23": P(b, 1.5 * cx, 1.112),
    "BL40": L(b, KNEE, 180), "BL67": toe(b, "small", 0.84, 0.5, -1.0),
    # Kidney: from the sole, round the inner ankle, up the inner leg and the front of the trunk.
    "KI1": FT(b, (0.098, -0.052, 0.003), -1.0, 0.0), "KI3": FT(f, (-0.020, -0.004, 0.005), 0.0, 1.0),
    "KI6": FT(f, (0.004, -0.030, 0.005), 0.0, 1.0), "KI10": L(f, KNEE, -98), "KI27": P(f, 2 * cx, 1.440),
    # Pericardium: from beside the nipple, down the middle of the inner arm, to the palm.
    "PC1": P(f, 5 * cx, NIPPLE), "PC3": R(f, 12, -14), "PC6": R(f, 2, 0), "PC7": R(f, 0, 0),
    "PC8": HN(f, (0.064, 0.0, 0.012), 1.0, 0.0),
    # Triple burner: from the ring finger, up the middle of the outer arm, round the ear, to the brow.
    "TE1": finger(b, "ring", 0.88, -1.0, -0.6), "TE4": R(b, 0, 190), "TE5": R(b, 2, 180),
    "TE17": H(b, 0.0610, 1.6500), "TE23": H(f, 0.0530, 1.7060),
    # Gallbladder: from the outer eye, round the head, down the side, to the fourth toe.
    "GB1": H(f, 0.0540, 1.6840), "GB20": H(b, 0.0330, 1.6370), "GB30": P(b, 0.120, 0.925),
    "GB34": L(f, KNEE - 2 * CUN_LEG, 66), "GB44": toe(f, "fourth", 0.86, 1.0, -0.45),
    # Liver: from the big toe, up the inner leg, to the ribs.
    "LR1": toe(f, "big", 0.80, 1.0, -0.45), "LR3": FT(f, (0.098, -0.045, 0.014), 1.0, 0.0),
    "LR8": L(f, 0.516, -80), "LR13": P(f, 0.119, 1.118), "LR14": P(f, 4 * cx, 1.250),
    # Belt vessel.
    "GB26": P(f, 0.127, NAVEL), "GB27": P(f, 0.117, NAVEL - 3 * CUN_BELLY),
    "GB28": P(f, 0.106, NAVEL - 3.45 * CUN_BELLY), "LR13b": P(f, 0.119, 1.118),
    # Heel vessels.
    "KI6b": FT(f, (0.004, -0.030, 0.005), 0.0, 1.0), "KI8": L(f, MALLEOLUS + 2 * CUN_LEG, -84),
    "ST12": P(f, 4 * cx, 1.474), "BL1b": H(f, 0.0165, 1.6870),
    "BL62": FT(b, (-0.002, -0.032, -0.005), 0.0, -1.0), "BL59": L(b, MALLEOLUS + 3 * CUN_LEG, 142),
    "SI10": P(b, 0.166, 1.424), "GB20b": H(b, 0.0330, 1.6370),
    # Penetrating vessel.
    "ST30": P(f, 2 * cx, PUBIS), "KI11": P(f, 0.5 * cx, PUBIS), "KI16": P(f, 0.5 * cx, NAVEL),
    "KI21": P(f, 0.5 * cx, NAVEL + 6 * CUN_RIB),
    # Linking vessels.
    "KI9": L(f, MALLEOLUS + 5 * CUN_LEG, -96), "SP13": P(f, 4 * cx, PUBIS + 0.7 * CUN_BELLY),
    "SP15": P(f, 4 * cx, NAVEL), "CV23": P(f, 0.0, 1.545),
    "BL63": FT(b, (0.036, -0.044, -0.010), 0.0, -1.0), "GB35": L(b, MALLEOLUS + 7 * CUN_LEG, 112),
    "GB21": P(b, 0.092, 1.516), "GV15": H(b, 0.0, 1.6190),
    # Conception vessel, on the front midline.
    "CV1": P(f, 0.0, 0.866), "CV4": P(f, 0.0, NAVEL - 3 * CUN_BELLY), "CV6": P(f, 0.0, NAVEL - 1.5 * CUN_BELLY),
    "CV8": P(f, 0.0, NAVEL), "CV12": P(f, 0.0, NAVEL + 4 * CUN_RIB), "CV17": P(f, 0.0, NIPPLE),
    "CV22": P(f, 0.0, 1.476), "CV24": H(f, 0.0, 1.5980),
    # Governing vessel, on the back midline and over the head.
    "GV1": P(b, 0.0, 0.890), "GV4": P(b, 0.0, 1.112), "GV9": P(b, 0.0, 1.345), "GV14": P(b, 0.0, 1.497),
    "GV16": H(b, 0.0, 1.6370), "GV20": H(b, 0.0, 1.7900), "GV24": H(f, 0.0, 1.7680), "GV26": H(f, 0.0, 1.6300),
}

# Each run is one stroke on one side of the figure. The runs follow the flow of qi.
# A name is an acupoint. The other entries are places the channel passes on the way.
PATHS: dict[str, list[list[str | Spot]]] = {
    "LU": [["LU1", P(f, 6.3 * cx, 1.425), P(f, 0.196, 1.402), U(f, 0.10, 42), U(f, 0.22, 36), "LU5", R(f, 8, 42), R(f, 5, 52),
            "LU7", "LU9", HN(f, (0.040, 0.008, 0.036), 1.0, 1.0), "LU11"]],
    "LI": [["LI1", finger(b, "index", 0.35, -0.6, 1.0), HN(b, (0.076, 0.0, 0.034), -1.0, 0.3), "LI4", R(b, 0, 128), R(b, 5, 116),
            "LI10", "LI11", U(b, 0.20, 112), U(b, 0.08, 122), P(b, 0.182, 1.482)],
           [P(f, 0.184, 1.482), P(f, 0.120, 1.494), P(f, 0.052, 1.530), P(f, 0.045, 1.575), H(f, 0.0400, 1.6080), H(f, 0.0260, 1.6190),
            H(f, 0.0150, 1.6290), "LI20"]],
    "ST": [["ST1", H(f, 0.0330, 1.6440), H(f, 0.0290, 1.6150), H(f, 0.0360, 1.5960), P(f, 0.040, 1.560), P(f, 0.036, 1.510), P(f, 0.058, 1.476),
            P(f, 0.092, 1.462), P(f, 4 * cx, 1.400), P(f, 4 * cx, NIPPLE), P(f, 0.088, 1.262), P(f, 0.056, 1.215), P(f, 2 * cx, 1.150),
            "ST25", P(f, 2 * cx, 1.000), P(f, 2 * cx, PUBIS), P(f, 0.094, 0.880), L(f, 0.72, 24), L(f, 0.58, 22), L(f, 0.485, 24),
            "ST36", "ST40", L(f, 0.17, 24), FT(f, (0.030, 0.0, -0.002), 1.0, 0.0), FT(f, (0.100, -0.045, -0.002), 1.0, 0.0), "ST45"]],
    "SP": [["SP1", toe(f, "big", 0.1, 0.2, 1.0), "SP3", FT(f, (0.060, -0.030, 0.015), 0.4, 1.0), FT(f, (0.022, -0.010, 0.010), 0.4, 1.0),
            "SP6", L(f, 0.300, -68), "SP9", L(f, 0.560, -50), L(f, 0.700, -40), P(f, 0.074, 0.880), P(f, 3.5 * cx, PUBIS),
            P(f, 4 * cx, 0.985), P(f, 4 * cx, NAVEL), P(f, 4 * cx, 1.160), P(f, 0.128, 1.260), P(f, 6 * cx, 1.340), P(f, 0.158, 1.300), "SP21"]],
    "HT": [["HT1", U(f, 0.13, -62), U(f, 0.23, -60), "HT3", R(f, 8, -56), R(f, 4, -52), "HT5", "HT7",
            HN(f, (0.050, 0.0, -0.024), 1.0, 0.0), HN(f, (0.080, 0.0, -0.025), 1.0, 0.0), "HT9"]],
    "SI": [["SI1", finger(b, "little", 0.25, -0.5, -1.0), "SI3", HN(b, (0.025, 0.0, -0.022), -0.6, -1.0), "SI6", R(b, 6, -140), R(b, 11.4, -148),
            U(b, 0.22, -152), U(b, 0.10, -168), P(b, 0.166, 1.392), P(b, 0.164, 1.428), "SI11", P(b, 0.110, 1.434), P(b, 0.074, 1.462),
            P(b, 0.052, 1.520), P(b, 0.054, 1.575)],
           [P(f, 0.052, 1.545), P(f, 0.053, 1.590), H(f, 0.0470, 1.6330), H(f, 0.0500, 1.6600), H(f, 0.0590, 1.6720), "SI19"]],
    "BL": [["BL1", H(f, 0.0140, 1.7080), H(f, 0.0150, 1.7400), H(f, 0.0200, 1.7720), H(f, 0.0230, 1.7920)],
           [H(b, 0.0240, 1.7900), H(b, 0.0260, 1.7300), H(b, 0.0240, 1.6700), H(b, 0.0190, 1.6200), P(b, 0.022, 1.540), P(b, 0.032, 1.480),
            "BL13", P(b, 1.5 * cx, 1.345), P(b, 1.5 * cx, 1.230), "BL23", P(b, 0.036, 1.030), P(b, 0.042, 0.960), P(b, 0.078, 0.856),
            L(b, 0.68, 178), "BL40", L(b, 0.360, 180), L(b, 0.250, 170), L(b, 0.160, 142), FT(b, (-0.014, -0.012, -0.004), 0.0, -1.0),
            FT(b, (0.050, -0.048, -0.016), 0.0, -1.0), FT(b, (0.112, -0.055, -0.034), 0.1, -1.0), "BL67"]],
    "KI": [["KI1", FT(b, (0.070, -0.050, 0.014), -1.0, 0.4), FT(b, (0.036, -0.046, 0.016), -1.0, 0.9)],
           [FT(f, (0.050, -0.034, 0.012), 0.1, 1.0), FT(f, (0.020, -0.026, 0.008), 0.2, 1.0), "KI3", FT(f, (-0.022, -0.026, 0.004), 0.0, 1.0),
            "KI6", FT(f, (0.012, -0.004, 0.006), 0.2, 1.0), L(f, 0.150, -90), L(f, 0.215, -92), L(f, 0.340, -92), "KI10", L(f, 0.640, -78), L(f, 0.780, -62),
            P(f, 0.022, 0.900), P(f, 0.5 * cx, PUBIS), P(f, 0.5 * cx, NAVEL), P(f, 0.5 * cx, 1.200), P(f, 0.026, 1.250), P(f, 2 * cx, 1.300),
            P(f, 2 * cx, 1.380), "KI27"]],
    "PC": [["PC1", P(f, 0.146, 1.350), P(f, 0.178, 1.358), U(f, 0.12, -14), U(f, 0.22, -12), "PC3", R(f, 8, -6), R(f, 5, 0), "PC6", "PC7",
            HN(f, (0.034, 0.0, 0.006), 1.0, 0.0), "PC8"]],
    "TE": [["TE1", finger(b, "ring", 0.3, -1.0, -0.2), HN(b, (0.066, 0.0, -0.017), -1.0, 0.0), "TE4", "TE5", R(b, 7, 176), R(b, 12, 176),
            U(b, 0.20, 164), U(b, 0.09, 152), P(b, 0.186, 1.472), P(b, 0.120, 1.500), P(b, 0.064, 1.545), H(b, 0.0560, 1.6100), "TE17",
            H(b, 0.0690, 1.6780), H(b, 0.0660, 1.7050)],
           [H(f, 0.0700, 1.7010), H(f, 0.0650, 1.6990), H(f, 0.0590, 1.7020), "TE23"]],
    "GB": [["GB1", H(f, 0.0620, 1.6750), H(f, 0.0670, 1.6920), H(f, 0.0630, 1.7220), H(f, 0.0500, 1.7450), H(f, 0.0370, 1.7440), H(f, 0.0310, 1.7540), H(f, 0.0330, 1.7720), H(f, 0.0360, 1.7850)],
           [H(b, 0.0360, 1.7830), H(b, 0.0430, 1.7350), H(b, 0.0420, 1.6800), "GB20", P(b, 0.046, 1.560), P(b, 0.062, 1.522), P(b, 0.092, 1.512),
            P(b, 0.140, 1.478)],
           [P(f, 0.170, 1.350), P(f, 0.156, 1.295), P(f, 0.128, 1.225), P(f, 0.136, 1.150), P(f, 0.127, NAVEL), P(f, 0.117, 0.998), P(f, 0.106, 0.980), P(f, 0.128, 0.945)],
           [P(b, 0.142, 0.965), "GB30", P(b, 0.148, 0.860), L(b, 0.700, 106), L(b, 0.560, 104)],
           [L(f, 0.555, 84), L(f, 0.500, 78), "GB34", L(f, 0.300, 74), L(f, 0.170, 72), FT(f, (0.012, -0.006, -0.018), 0.7, -1.0),
            FT(f, (0.080, -0.044, -0.022), 1.0, -0.2), "GB44"]],
    "LR": [["LR1", toe(f, "big", 0.05, 1.0, -0.5), "LR3", FT(f, (0.030, -0.006, 0.016), 1.0, 0.5), L(f, 0.150, -52), L(f, 0.260, -56), L(f, 0.400, -72),
            "LR8", L(f, 0.660, -62), L(f, 0.800, -46), P(f, 0.040, 0.900), P(f, 0.030, 0.940), P(f, 0.066, 0.990), P(f, 0.108, 1.055), "LR13", P(f, 0.114, 1.185), "LR14"]],
    "DAI": [[P(f, -0.138, 1.108), P(f, -0.127, NAVEL), P(f, -0.110, 0.990), P(f, -0.055, 0.968), P(f, 0.0, 0.962), P(f, 0.055, 0.968), "GB28", "GB27", "GB26", "LR13b", P(f, 0.133, 1.128)],
            [P(b, -0.134, 1.124), P(b, -0.075, 1.114), P(b, 0.0, 1.110), P(b, 0.075, 1.114), P(b, 0.134, 1.124)]],
    "YINQ": [["KI6b", FT(f, (0.004, -0.008, 0.006), 0.2, 1.0), "KI8", L(f, 0.300, -84), L(f, 0.500, -80), L(f, 0.700, -58), P(f, 0.050, 0.890), P(f, 0.070, 0.980),
              P(f, 0.078, 1.120), P(f, 0.080, 1.300), P(f, 0.090, 1.410), "ST12", P(f, 0.050, 1.505), P(f, 0.038, 1.555), H(f, 0.0390, 1.6050), H(f, 0.0270, 1.6420), H(f, 0.0170, 1.6650), "BL1b"]],
    "YANGQ": [["BL62", FT(b, (-0.014, -0.010, -0.004), 0.0, -1.0), "BL59", L(b, 0.300, 128), L(b, 0.500, 122), L(b, 0.700, 124), P(b, 0.142, 0.900), P(b, 0.128, 1.000),
               P(b, 0.118, 1.120), P(b, 0.128, 1.260), P(b, 0.150, 1.360), "SI10", P(b, 0.170, 1.472)],
              [P(f, 0.170, 1.478), P(f, 0.110, 1.488), P(f, 0.050, 1.535), H(f, 0.0430, 1.6000), H(f, 0.0270, 1.6150), H(f, 0.0240, 1.6500), H(f, 0.0170, 1.6860), H(f, 0.0220, 1.7200),
               H(f, 0.0360, 1.7550), H(f, 0.0420, 1.7820)],
              [H(b, 0.0420, 1.7800), H(b, 0.0500, 1.7300), H(b, 0.0460, 1.6800), "GB20b"]],
    "CHONG": [[P(f, 0.0, 0.868), P(f, 0.032, 0.905), "ST30", P(f, 0.032, 0.938), "KI11", P(f, 0.5 * cx, 1.010), "KI16", P(f, 0.5 * cx, 1.150), "KI21",
               P(f, 0.020, 1.300), P(f, 0.026, 1.400), P(f, 0.022, 1.490), P(f, 0.020, 1.550), H(f, 0.0260, 1.5950), H(f, 0.0270, 1.6200), H(f, 0.0120, 1.6290)]],
    "YINW": [["KI9", L(f, 0.330, -84), L(f, 0.500, -72), L(f, 0.690, -44), P(f, 0.080, 0.890), "SP13", P(f, 0.104, 1.020), "SP15", P(f, 0.102, 1.150), P(f, 0.096, 1.250),
              P(f, 0.080, 1.360), P(f, 0.040, 1.450), P(f, 0.010, 1.490), "CV23"]],
    "YANGW": [["BL63", FT(b, (0.006, -0.020, -0.006), 0.0, -1.0), L(b, 0.170, 112), "GB35", L(b, 0.420, 104), L(b, 0.600, 104), P(b, 0.150, 0.860), P(b, 0.140, 0.980), P(b, 0.130, 1.120),
               P(b, 0.146, 1.260), P(b, 0.166, 1.370), P(b, 0.160, 1.450), "GB21", P(b, 0.058, 1.535), H(b, 0.0400, 1.5980), H(b, 0.0270, 1.6200), H(b, 0.0130, 1.6235), "GV15"]],
    "REN": [["CV1", "CV4", "CV6", "CV8", "CV12", "CV17", "CV22", P(f, 0.0, 1.530), "CV24"]],
    "DU": [["GV1", "GV4", "GV9", "GV14", P(b, 0.0, 1.570), "GV16", H(b, 0.0, 1.7100), "GV20"],
           [H(f, 0.0, 1.7940), "GV24", H(f, 0.0, 1.7200), H(f, 0.0, 1.6700), "GV26"]],
}
