"""Wuxia VFX kit. This module runs inside Blender.

An effect file defines META, build(fx) and frame(fx, t, i). build() creates materials
once. frame() adds the geometry of one frame, and the kit removes it after the render.

The render has two channels, not colours. The game adds colour with a palette ramp.
  energy (E): light. 0.05 is a faint haze, 0.4 is a clear colour, 1.0 is bright, 3.0 is white hot.
  alpha  (A): cover. 0 adds light only. 1 hides the ground. Alpha 1 with energy 0 is black ink.

World axes: +x is the aim direction, +y is up on the screen, +z is height. One unit is
about one metre. A hero is 1.7 units tall.
"""
from __future__ import annotations

import json
import math
import os
from collections.abc import Callable, Sequence
from types import ModuleType

import bpy
import numpy as np

TAU = math.tau
Num = float | np.ndarray
Arr = Sequence | np.ndarray
PI = math.pi
TILT_SIN = 0.8  # The game camera looks down at 53 degrees, so ground circles squash to 0.8.
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "fonts", "MaShanZheng-Regular.ttf")


# ---------------------------------------------------------------- scalar helpers

def clamp(x: Num, a: Num = 0.0, b: Num = 1.0) -> Num:
    return np.minimum(np.maximum(x, a), b)


def lerp(a: Num, b: Num, t: Num) -> Num:
    return a + (b - a) * t


def ss(a: Num, b: Num, x: Num) -> Num:
    """Smoothstep. Works with a > b as a falling edge."""
    k = clamp((x - a) / (b - a if b != a else 1e-9))
    return k * k * (3 - 2 * k)


def remap(x: Num, a: Num, b: Num, c: Num = 0.0, d: Num = 1.0) -> Num:
    return c + (d - c) * clamp((x - a) / (b - a if b != a else 1e-9))


def ease_out(t: Num, p: Num = 3.0) -> Num:
    return 1 - (1 - clamp(t)) ** p


def ease_in(t: Num, p: Num = 3.0) -> Num:
    return clamp(t) ** p


def ease_io(t: Num) -> Num:
    return ss(0, 1, t)


def pulse(t: Num, a: Num, peak: Num, b: Num) -> float:
    """0 at a, 1 at peak, 0 at b."""
    return float(ss(a, peak, t) * (1 - ss(peak, b, t)))


def rot2(p: Arr, ang: float) -> np.ndarray:
    """Rotate an (n,3) array about z."""
    p = np.asarray(p, float)
    c, s = math.cos(ang), math.sin(ang)
    out = p.copy()
    out[..., 0] = p[..., 0] * c - p[..., 1] * s
    out[..., 1] = p[..., 0] * s + p[..., 1] * c
    return out


def rot_axis(p: Arr, axis: Arr, ang: float) -> np.ndarray:
    """Rotate an (n,3) array about any axis through the origin."""
    p = np.asarray(p, float)
    k = np.asarray(axis, float)
    k = k / (np.linalg.norm(k) + 1e-12)
    c, s = math.cos(ang), math.sin(ang)
    return p * c + np.cross(k, p) * s + np.outer(p @ k, k) * (1 - c)


def _hash(ix: np.ndarray, iy: np.ndarray, iz: np.ndarray, seed: int) -> np.ndarray:
    n = (ix * 374761393 + iy * 668265263 + iz * 2147483647 + seed * 1274126177) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def vnoise(x: Num, y: Num = 0.0, z: Num = 0.0, seed: int = 0) -> Num:
    """Smooth value noise in 0..1 for geometry. Accepts arrays."""
    x, y, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float), np.asarray(z, float))
    ix, iy, iz = (np.floor(v).astype(np.int64) for v in (x, y, z))
    fx, fy, fz = x - ix, y - iy, z - iz
    fx, fy, fz = (f * f * (3 - 2 * f) for f in (fx, fy, fz))
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (fx if dx else 1 - fx) * (fy if dy else 1 - fy) * (fz if dz else 1 - fz)
                out = out + w * _hash(ix + dx, iy + dy, iz + dz, seed)
    return out


def fbm(x: Num, y: Num = 0.0, z: Num = 0.0, seed: int = 0, oct: int = 4) -> Num:
    a, f, s, tot = 0.5, 1.0, 0.0, 0.0
    for o in range(oct):
        s = s + a * vnoise(np.asarray(x) * f, np.asarray(y) * f, np.asarray(z) * f, seed + o * 17)
        tot += a
        a *= 0.5
        f *= 2.03
    return s / tot


# ---------------------------------------------------------------- shader DSL

class Sk:
    """A shader socket that supports + - * / ** and unary minus."""

    __slots__ = ("n", "s")
    __array_priority__ = 1000

    def __init__(self, n: Shader, s: bpy.types.NodeSocket) -> None:
        self.n, self.s = n, s

    def __add__(self, o: Val) -> Sk: return self.n._m("ADD", self, o)
    def __radd__(self, o: Val) -> Sk: return self.n._m("ADD", o, self)
    def __sub__(self, o: Val) -> Sk: return self.n._m("SUBTRACT", self, o)
    def __rsub__(self, o: Val) -> Sk: return self.n._m("SUBTRACT", o, self)
    def __mul__(self, o: Val) -> Sk: return self.n._m("MULTIPLY", self, o)
    def __rmul__(self, o: Val) -> Sk: return self.n._m("MULTIPLY", o, self)
    def __truediv__(self, o: Val) -> Sk: return self.n._m("DIVIDE", self, o)
    def __rtruediv__(self, o: Val) -> Sk: return self.n._m("DIVIDE", o, self)
    def __pow__(self, o: Val) -> Sk: return self.n._m("POWER", self, o)
    def __neg__(self) -> Sk: return self.n._m("MULTIPLY", self, -1.0)
    def __abs__(self) -> Sk: return self.n._m("ABSOLUTE", self)


Val = "Sk | float"


class Shader:
    """Builds one material from expressions. See the presets for examples."""

    def __init__(self, name: str) -> None:
        self.mat = bpy.data.materials.new(name)
        if not self.mat.node_tree:
            self.mat.use_nodes = True
        self.nt = self.mat.node_tree
        self.nt.nodes.clear()
        self.params = {}
        self.done = False

    def _new(self, kind: str) -> bpy.types.Node:
        return self.nt.nodes.new(kind)

    def _in(self, sock: bpy.types.NodeSocket, x: Val | tuple[float, ...]) -> None:
        if isinstance(x, Sk):
            self.nt.links.new(x.s, sock)
        else:
            sock.default_value = x if isinstance(x, (tuple, list)) else float(x)

    def _m(self, op: str, a: Val, b: Val | None = None, c: Val | None = None, clamp: bool = False) -> Sk:
        nd = self._new("ShaderNodeMath")
        nd.operation, nd.use_clamp = op, clamp
        for i, x in enumerate((a, b, c)):
            if x is not None:
                self._in(nd.inputs[i], x)
        return Sk(self, nd.outputs[0])

    # inputs
    def uv(self) -> tuple[Sk, Sk]:
        nd = self._new("ShaderNodeUVMap")
        nd.uv_map = "uv"
        return self._sep(nd.outputs[0])[:2]

    def _sep(self, sock: bpy.types.NodeSocket) -> tuple[Sk, ...]:
        nd = self._new("ShaderNodeSeparateXYZ")
        self.nt.links.new(sock, nd.inputs[0])
        return tuple(Sk(self, o) for o in nd.outputs)

    def attr(self, name: str = "e") -> Sk:
        """Per-vertex float attribute. fx calls write 'e' for you, 1.0 by default."""
        nd = self._new("ShaderNodeAttribute")
        nd.attribute_name = name
        return Sk(self, nd.outputs["Factor"])

    def param(self, name: str, default: float = 0.0) -> Sk:
        """A number that frame() can change with fx.set(mat, name=value)."""
        if name not in self.params:
            nd = self._new("ShaderNodeValue")
            nd.outputs[0].default_value = default
            self.params[name] = nd
        return Sk(self, self.params[name].outputs[0])

    def pos(self) -> tuple[Sk, ...]:
        return self._sep(self._geo().outputs["Position"])

    def nrm(self) -> tuple[Sk, ...]:
        return self._sep(self._geo().outputs["Normal"])

    def _geo(self) -> bpy.types.Node:
        return self._new("ShaderNodeNewGeometry")

    def rim(self, blend: float = 0.5) -> Sk:
        """0 where the surface faces the camera, 1 at the silhouette."""
        nd = self._new("ShaderNodeLayerWeight")
        nd.inputs["Blend"].default_value = blend
        return Sk(self, nd.outputs["Facing"])

    # maths
    def sin(self, a: Val) -> Sk: return self._m("SINE", a)
    def cos(self, a: Val) -> Sk: return self._m("COSINE", a)
    def sqrt(self, a: Val) -> Sk: return self._m("SQRT", a)
    def exp(self, a: Val) -> Sk: return self._m("EXPONENT", a)
    def abs(self, a: Val) -> Sk: return self._m("ABSOLUTE", a)
    def fract(self, a: Val) -> Sk: return self._m("FRACT", a)
    def floor(self, a: Val) -> Sk: return self._m("FLOOR", a)
    def min(self, a: Val, b: Val) -> Sk: return self._m("MINIMUM", a, b)
    def max(self, a: Val, b: Val) -> Sk: return self._m("MAXIMUM", a, b)
    def atan2(self, y: Val, x: Val) -> Sk: return self._m("ARCTAN2", y, x)
    def gt(self, a: Val, b: Val) -> Sk: return self._m("GREATER_THAN", a, b)
    def pingpong(self, a: Val, s: Val = 1.0) -> Sk: return self._m("PINGPONG", a, s)
    def clamp(self, a: Val) -> Sk: return self._m("ADD", a, 0.0, clamp=True)
    def length(self, x: Val, y: Val) -> Sk: return self.sqrt(x * x + y * y)
    def mix(self, a: Val, b: Val, t: Val) -> Sk: return a + (b - a) * t if isinstance(b, Sk) or isinstance(a, Sk) else a + t * (b - a)

    def smooth(self, a: Val, b: Val, x: Val) -> Sk:
        """Smoothstep from edge a to edge b. a may be greater than b."""
        nd = self._new("ShaderNodeMapRange")
        nd.interpolation_type = "SMOOTHSTEP"
        nd.clamp = True
        self._in(nd.inputs[0], x)
        self._in(nd.inputs[1], a)
        self._in(nd.inputs[2], b)
        return Sk(self, nd.outputs[0])

    def _vec(self, x: Val, y: Val, z: Val) -> bpy.types.NodeSocket:
        nd = self._new("ShaderNodeCombineXYZ")
        for i, c in enumerate((x, y, z)):
            self._in(nd.inputs[i], c)
        return nd.outputs[0]

    # textures
    def noise(self, x: Val, y: Val = 0.0, z: Val = 0.0, w: Val | None = None, scale: Val = 1.0, detail: Val = 3.0, rough: Val = 0.55, distort: Val = 0.0, kind: str = "FBM") -> Sk:
        """Fractal noise, about 0..1 with mean 0.5. kind='RIDGED_MULTIFRACTAL' gives veins."""
        nd = self._new("ShaderNodeTexNoise")
        nd.noise_dimensions = "3D" if w is None else "4D"
        nd.noise_type = kind
        self.nt.links.new(self._vec(x, y, z), nd.inputs["Vector"])
        if w is not None:
            self._in(nd.inputs["W"], w)
        for k, val in (("Scale", scale), ("Detail", detail), ("Roughness", rough), ("Distortion", distort)):
            self._in(nd.inputs[k], val)
        return Sk(self, nd.outputs["Factor"])

    def voronoi(self, x: Val, y: Val = 0.0, z: Val = 0.0, w: Val | None = None, scale: Val = 1.0, feature: str = "F1", rand: float = 1.0) -> Sk:
        """Cell noise. feature='DISTANCE_TO_EDGE' gives cracks when you threshold it near 0."""
        nd = self._new("ShaderNodeTexVoronoi")
        nd.voronoi_dimensions = "3D" if w is None else "4D"
        nd.feature = feature
        self.nt.links.new(self._vec(x, y, z), nd.inputs["Vector"])
        if w is not None:
            self._in(nd.inputs["W"], w)
        self._in(nd.inputs["Scale"], scale)
        self._in(nd.inputs["Randomness"], rand)
        return Sk(self, nd.outputs["Distance"])

    def _emit(self, strength: Val) -> bpy.types.NodeSocket:
        nd = self._new("ShaderNodeEmission")
        nd.inputs["Color"].default_value = (1, 1, 1, 1)
        self._in(nd.inputs["Strength"], strength)
        return nd.outputs[0]

    def out(self, glow: Val = 0.0, body: Val = 0.0, alpha: Val = 0.0, opaque: bool = False) -> None:
        """glow adds light. body is the surface light where alpha covers the ground.

        opaque=True writes depth, so solid objects hide each other in the right order.
        """
        nt = self.nt
        out = self._new("ShaderNodeOutputMaterial")
        if opaque:
            self.mat.surface_render_method = "DITHERED"
            nt.links.new(self._emit(body + glow if isinstance(glow, Sk) or glow else body), out.inputs[0])
        else:
            self.mat.surface_render_method = "BLENDED"
            self.mat.use_transparency_overlap = True
            tr = self._new("ShaderNodeBsdfTransparent")
            mx = self._new("ShaderNodeMixShader")
            self._in(mx.inputs[0], alpha)
            nt.links.new(tr.outputs[0], mx.inputs[1])
            nt.links.new(self._emit(body), mx.inputs[2])
            add = self._new("ShaderNodeAddShader")
            nt.links.new(mx.outputs[0], add.inputs[0])
            nt.links.new(self._emit(glow), add.inputs[1])
            nt.links.new(add.outputs[0], out.inputs[0])
        self.mat.use_backface_culling = False
        self.done = True


# ---------------------------------------------------------------- material presets
# Each preset is a function of one Shader. Copy one into an effect file to change it.

def m_glow(n: Shader) -> None:
    """Soft light. Bright on the centre line of a ribbon, spark or disc uv strip."""
    u, v = n.uv()
    c = n.clamp(1 - n.abs(v * 2 - 1))
    n.out(glow=(c ** n.param("soft", 2.0)) * n.attr() * n.param("gain", 1.0))


def m_orb(n: Shader) -> None:
    """Round light for fx.plane. uv is 0..1 over the quad."""
    u, v = n.uv()
    r = n.length(u * 2 - 1, v * 2 - 1)
    core = n.clamp(1 - r)
    n.out(glow=((core ** n.param("soft", 3.0)) + n.smooth(n.param("core", 0.18), 0.0, r) * n.param("hot", 2.0))
          * n.attr() * n.param("gain", 1.0))


def _fibre(n: Shader, u: Sk, v: Sk) -> Sk:
    flow, seed = n.param("flow", 0.0), n.param("seed", 0.0)
    su, sv = n.param("su", 1.6), n.param("sv", 9.0)
    a = n.noise(u * su - flow, v * sv, seed, detail=5, rough=0.62, distort=0.25)
    b = n.noise(u * su * 2.7 - flow * 1.8, v * sv * 2.4, seed + 9.3, detail=3, rough=0.6)
    return n.smooth(0.30, 0.70, a * 0.6 + b * 0.4)  # Raw noise sits near 0.5, so this gives it contrast.


def m_streak(n: Shader) -> None:
    """Qi with long fibres. Symmetric across the ribbon. erode 0 is whole, 1 is gone."""
    u, v = n.uv()
    c = n.clamp(1 - n.abs(v * 2 - 1))
    f = _fibre(n, u, v)
    er = n.param("erode", 0.0)
    k = n.smooth(er * 1.25 - 0.18, er * 1.25 + 0.2, f + (c - 0.5) * n.param("solid", 0.45))
    core = c ** n.param("soft", 1.4)
    hot = (c ** 7.0) * n.param("hot", 1.6)
    n.out(glow=(core * (f * 1.5) + hot) * k * n.attr() * n.param("gain", 1.0))


def m_edge(n: Shader) -> None:
    """A blade of light. White hot and sharp at v=1, fibres fade towards v=0."""
    u, v = n.uv()
    f = _fibre(n, u, v)
    er = n.param("erode", 0.0)
    k = n.smooth(er * 1.3 - 0.2, er * 1.3 + 0.16, f + (v - 0.55) * n.param("solid", 0.55))
    lip = n.smooth(1.0, n.param("crisp", 0.965), v)
    body = (v ** n.param("soft", 2.4)) * (f * 1.7 + 0.06)
    nick = n.noise(u * 7.0 - n.param("flow", 0.0) * 0.5, v * 1.5, n.param("seed", 0.0) + 3.1, detail=4, rough=0.7)
    snap = n.smooth(er * 0.95 - 0.12, er * 0.95 + 0.1, nick)  # The edge breaks into dashes as it dies.
    rim = n.smooth(n.param("rim", 0.86), 0.985, v) * n.param("hot", 3.0) * snap
    n.out(glow=(body * k + rim) * lip * n.attr() * n.param("gain", 1.0))


def m_ink(n: Shader) -> None:
    """Dry brush ink. Dark cover with split bristles, no light."""
    u, v = n.uv()
    c = n.clamp(1 - n.abs(v * 2 - 1))
    f = _fibre(n, u, v)
    er = n.param("erode", 0.0)
    e = n.attr()
    k = n.smooth(er * 1.2 - 0.05, er * 1.2 + 0.1, f + (c - 0.5) * 0.5 + (e - 1) * 0.8)
    n.out(alpha=n.clamp(k * n.smooth(0.0, 0.25, c) * n.param("cover", 0.9)), body=n.param("lift", 0.0))


def m_solid(n: Shader) -> None:
    """Lit solid object with a bright rim. Use it for swords, rocks and petals."""
    nx, ny, nz = n.nrm()
    d = n.clamp(nx * n.param("lx", -0.45) + ny * n.param("ly", 0.55) + nz * n.param("lz", 0.70))
    r = n.rim(0.35)
    n.out(body=((d ** 1.4) * n.param("lit", 0.75) + n.param("dark", 0.06) + (r ** 2.2) * n.param("rim", 0.9))
          * n.attr() * n.param("gain", 1.0), opaque=True)


def m_ghost(n: Shader) -> None:
    """Spirit body. Bright silhouette, thin smoky inside. Use it for beasts and bells."""
    x, y, z = n.pos()
    r = n.rim(n.param("blend", 0.5).n and 0.5)
    s = n.noise(x, y, z, w=n.param("seed", 0.0), scale=n.param("grain", 2.2), detail=5, rough=0.65, distort=0.6)
    e = n.attr()
    er = n.param("erode", 0.0)
    k = n.smooth(er * 1.25 - 0.2, er * 1.25 + 0.12, s + 0.1)
    n.out(glow=((r ** n.param("sharp", 2.4)) * n.param("rim", 1.8) + s * n.param("fill", 0.28)) * k * e * n.param("gain", 1.0),
          alpha=n.clamp(k * n.param("cover", 0.25) * e))


def m_mist(n: Shader) -> None:
    """Rolling mist for fx.plane. Use r0 and r1 to make a disc or a ring."""
    u, v = n.uv()
    x, y = u * 2 - 1, v * 2 - 1
    r = n.length(x, y)
    t = n.param("time", 0.0)
    sc = n.param("grain", 2.4)
    s = n.noise(x * sc, y * sc, n.param("seed", 0.0), w=t, detail=6, rough=0.62, distort=0.9)
    band = n.smooth(n.param("r0", 0.0) - 0.22, n.param("r0", 0.0) + 0.06, r) * n.smooth(n.param("r1", 0.9), n.param("r1", 0.9) * 0.45, r)
    k = n.smooth(n.param("cut", 0.42), n.param("cut", 0.42) + 0.3, s) * band
    n.out(glow=k * n.param("gain", 0.5), alpha=n.clamp(k * n.param("cover", 0.0)), body=n.param("lift", 0.05))


def m_shock(n: Shader) -> None:
    """Shock ring for fx.plane. radius and width are in 0..1 of the half size."""
    u, v = n.uv()
    x, y = u * 2 - 1, v * 2 - 1
    r = n.length(x, y)
    a = n.atan2(y, x)
    rad, wd = n.param("radius", 0.5), n.param("width", 0.12)
    f = n.noise(n.cos(a) * 3.0, n.sin(a) * 3.0, n.param("seed", 0.0), detail=5, rough=0.6)
    rr = r + (f - 0.5) * n.param("rough", 0.06)
    lead = n.smooth(rad, rad - wd * 0.14, rr)
    tail = n.smooth(rad - wd, rad, rr)
    rays = n.noise(n.cos(a) * 14.0, n.sin(a) * 14.0, r * 1.2 - n.param("flow", 0.0), detail=3)
    lip = n.smooth(rad - wd * 0.3, rad - wd * 0.02, rr) * lead
    n.out(glow=((tail ** 2.0) * lead * (rays * 1.4) + lip * n.param("hot", 1.6)) * n.param("gain", 1.0))


PRESETS = {k[2:]: v for k, v in list(globals().items()) if k.startswith("m_") and callable(v)}


# ---------------------------------------------------------------- scene and geometry

class Fx:
    def __init__(self, meta: dict, scale: float = 1.0, samples: int | None = None) -> None:
        self.meta = meta
        self.scale = scale
        self.temp = []
        self.mats = {}
        self._scene(samples)

    def _scene(self, samples: int | None) -> None:
        sc = self.sc = bpy.context.scene
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o)
        w, h = self.meta["size"]
        sc.render.engine = "BLENDER_EEVEE"
        sc.eevee.taa_render_samples = samples or self.meta.get("samples", 16)
        for k, v in (("use_raytracing", False), ("use_shadows", False), ("use_fast_gi", False)):
            if hasattr(sc.eevee, k):
                setattr(sc.eevee, k, v)
        r = sc.render
        r.resolution_x, r.resolution_y = int(w * self.scale), int(h * self.scale)
        r.resolution_percentage = 100
        r.film_transparent = True
        r.dither_intensity = 0
        r.use_compositing = r.use_sequencer = False
        im = r.image_settings
        im.file_format, im.color_mode, im.color_depth, im.exr_codec = "OPEN_EXR", "RGBA", "16", "ZIP"
        sc.view_settings.view_transform = "Raw"
        world = bpy.data.worlds.new("w")
        sc.world = world
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        sc.collection.objects.link(cam)
        sc.camera = cam
        cam.data.type = "ORTHO"
        cam.data.sensor_fit = "HORIZONTAL"
        span = self.meta["span"]
        cam.data.ortho_scale = span
        cam.data.clip_end = 200
        ax, ay = self.meta.get("anchor", (0.5, 0.5))
        cam.data.shift_x = 0.5 - ax
        cam.data.shift_y = (0.5 - ay) * h / w
        phi = 0.0 if self.meta.get("view", "top") == "top" else math.acos(TILT_SIN)
        cam.rotation_euler = (phi, 0, 0)
        cam.location = (0, -60 * math.sin(phi), 60 * math.cos(phi))
        self.view = np.array([0, -math.sin(phi), math.cos(phi)])  # points from the ground to the camera
        self.up = np.array([0, math.cos(phi), math.sin(phi)])  # up on the screen

    # materials
    def mat(self, key: str, preset: str | Callable[[Shader], None] | None = None, **params: float) -> str:
        """Get or build a material. preset is a preset name or a function of one Shader."""
        if key not in self.mats:
            fn = preset or key
            fn = PRESETS[fn] if isinstance(fn, str) else fn
            sh = Shader(key)
            fn(sh)
            if not sh.done:
                raise ValueError(f"material {key}: the function must call n.out(...)")
            self.mats[key] = sh
        self.set(key, **params)
        return key

    def set(self, key: str, **params: float) -> None:
        sh = self.mats[key]
        for k, v in params.items():
            if k not in sh.params:
                raise KeyError(f"material {key} has no param {k}. It has {sorted(sh.params)}")
            sh.params[k].outputs[0].default_value = float(v)

    def light(self, loc: Arr, energy: float = 300, size: Num = 2.0, kind: str = "POINT") -> bpy.types.Object:
        """A real light for Principled materials. The game reads only its brightness."""
        d = bpy.data.lights.new("l", kind)
        d.energy = energy
        if hasattr(d, "shadow_soft_size"):
            d.shadow_soft_size = size
        o = bpy.data.objects.new("l", d)
        o.location = loc
        self.sc.collection.objects.link(o)
        self.temp.append((o, d))
        return o

    # raw mesh
    def mesh(self, verts: Arr, faces: Sequence[Sequence[int]], mat: str, uv: Arr | None = None, e: Num = 1.0, smooth: bool = False, loc: Arr = (0, 0, 0), rot: Arr = (0, 0, 0), scale: float | Arr = 1.0) -> bpy.types.Object | None:
        """verts (n,3), faces list of index tuples, uv (n,2), e a float or (n,)."""
        verts = np.asarray(verts, float)
        if len(verts) == 0 or len(faces) == 0:
            return None
        cen = verts.mean(0)
        me = bpy.data.meshes.new("m")
        me.from_pydata((verts - cen).tolist(), [], [tuple(map(int, f)) for f in faces])
        idx = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get("vertex_index", idx)
        lay = me.uv_layers.new(name="uv")
        uvv = np.zeros((len(verts), 2)) if uv is None else np.asarray(uv, float)
        lay.data.foreach_set("uv", uvv[idx].astype(np.float32).ravel())
        at = me.attributes.new("e", "FLOAT", "POINT")
        at.data.foreach_set("value", np.broadcast_to(np.asarray(e, np.float32), (len(verts),)).astype(np.float32))
        if smooth:
            me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
        me.materials.append(self.mats[mat].mat)
        ob = bpy.data.objects.new("o", me)
        import mathutils
        m = (mathutils.Matrix.Translation(loc) @ mathutils.Euler(rot).to_matrix().to_4x4()
             @ mathutils.Matrix.Diagonal((*((scale,) * 3 if np.isscalar(scale) else scale), 1)))
        ob.matrix_world = m @ mathutils.Matrix.Translation(cen)
        self.sc.collection.objects.link(ob)
        self.temp.append((ob, me))
        return ob

    @staticmethod
    def _grid(nu: int, nv: int, closed: bool = False) -> list[tuple[int, ...]]:
        f = []
        for i in range(nu - 1 if not closed else nu):
            j = (i + 1) % nu
            for k in range(nv - 1):
                f.append((i * nv + k, j * nv + k, j * nv + k + 1, i * nv + k + 1))
        return f

    def ribbon(self, pts: Arr, width: Num, mat: str, e: Num = 1.0, normal: Arr | None = None, u: Arr = (0.0, 1.0), bias: float = 0.5, cols: int = 5) -> bpy.types.Object | None:
        """A strip along pts (n,3). u runs along it, v across it. normal defaults to the camera.

        bias 0.5 centres the strip on pts. bias 0 puts v=0 on pts, bias 1 puts v=1 on pts.
        With the default normal, v=1 is on the left of the direction of travel.
        """
        p = np.asarray(pts, float)
        n = len(p)
        w = np.broadcast_to(np.asarray(width, float), (n,))
        e = np.broadcast_to(np.asarray(e, float), (n,))
        tan = np.gradient(p, axis=0)
        nor = np.asarray(self.view if normal is None else normal, float)
        side = np.cross(np.broadcast_to(nor, tan.shape), tan)
        side /= np.linalg.norm(side, axis=1, keepdims=True) + 1e-9
        v = np.linspace(0, 1, cols)
        vv = (p[:, None, :] + side[:, None, :] * ((v[None, :] - bias) * w[:, None])[..., None]).reshape(-1, 3)
        uu = np.linspace(u[0], u[1], n)
        uv = np.stack([np.repeat(uu, cols), np.tile(v, n)], 1)
        return self.mesh(vv, self._grid(n, cols), mat, uv, np.repeat(e, cols))

    def arc(self, r: Num, a0: float, a1: float, width: Num, mat: str, e: Num = 1.0, z: float = 0.0, n: int = 72, center: Arr = (0, 0), bias: float = 1.0, squash: float = 1.0, u: Arr = (0.0, 1.0)) -> bpy.types.Object | None:
        """A flat arc on the ground from angle a0 to a1 in radians. v=1 is the outer edge.

        r, width and e may be arrays of n values, from a0 to a1.
        """
        a = np.linspace(a0, a1, n)
        r = np.broadcast_to(np.asarray(r, float), (n,))
        w = np.broadcast_to(np.asarray(width, float), (n,))
        e = np.broadcast_to(np.asarray(e, float), (n,))
        v = np.linspace(0, 1, 5)
        rr = r[:, None] + (v[None, :] - bias) * w[:, None]
        x = center[0] + rr * np.cos(a)[:, None]
        y = center[1] + rr * np.sin(a)[:, None] * squash
        vv = np.stack([x, y, np.full_like(x, z)], -1).reshape(-1, 3)
        uv = np.stack([np.repeat(np.linspace(u[0], u[1], n), 5), np.tile(v, n)], 1)
        return self.mesh(vv, self._grid(n, 5), mat, uv, np.repeat(e, 5))

    def plane(self, center: Arr, size: float | tuple[float, float], mat: str, e: Num = 1.0, rot: float = 0.0, face: bool = False) -> bpy.types.Object | None:
        """A quad with uv 0..1 for painted shaders. face=True turns it to the camera."""
        w, h = (size, size) if np.isscalar(size) else size
        c = np.array([[-0.5, -0.5], [0.5, -0.5], [0.5, 0.5], [-0.5, 0.5]])
        q = np.stack([c[:, 0] * w, c[:, 1] * h, np.zeros(4)], 1)
        q = rot2(q, rot)
        if face:
            q = q[:, :1] * np.array([[1.0, 0, 0]]) + q[:, 1:2] * self.up[None]
        return self.mesh(q + np.asarray(center, float), [(0, 1, 2, 3)], mat, c + 0.5, e)

    def tube(self, pts: Arr, radius: Num, mat: str, e: Num = 1.0, seg: int = 14, smooth: bool = True, cap: bool = True, flat: float = 1.0) -> bpy.types.Object | None:
        """A round body along pts. u runs along it and v around it."""
        p = np.asarray(pts, float)
        n = len(p)
        rad = np.broadcast_to(np.asarray(radius, float), (n,))
        e = np.broadcast_to(np.asarray(e, float), (n,))
        tan = np.gradient(p, axis=0)
        tan /= np.linalg.norm(tan, axis=1, keepdims=True) + 1e-9
        up = np.array([0, 0, 1.0])
        side = np.cross(up, tan)
        bad = np.linalg.norm(side, axis=1) < 1e-3
        side[bad] = np.array([1.0, 0, 0])
        side /= np.linalg.norm(side, axis=1, keepdims=True)
        nor = np.cross(tan, side)
        a = np.linspace(0, TAU, seg, endpoint=False)
        ring = side[:, None] * np.cos(a)[None, :, None] + nor[:, None] * np.sin(a)[None, :, None] * flat
        vv = (p[:, None] + ring * rad[:, None, None]).reshape(-1, 3)
        f = []
        for i in range(n - 1):
            for k in range(seg):
                k2 = (k + 1) % seg
                f.append((i * seg + k, i * seg + k2, (i + 1) * seg + k2, (i + 1) * seg + k))
        if cap:
            f.append(tuple(range(seg - 1, -1, -1)))
            f.append(tuple((n - 1) * seg + k for k in range(seg)))
        uv = np.stack([np.repeat(np.linspace(0, 1, n), seg), np.tile(np.linspace(0, 1, seg), n)], 1)
        return self.mesh(vv, f, mat, uv, np.repeat(e, seg), smooth=smooth)

    def lathe(self, prof: Arr, mat: str, e: Num = 1.0, seg: int = 64, loc: Arr = (0, 0, 0), rot: Arr = (0, 0, 0), smooth: bool = True, wobble: Callable[[np.ndarray, np.ndarray], np.ndarray] | None = None) -> bpy.types.Object | None:
        """Spin a profile [(radius, z), ...] about z. u runs around and v runs up."""
        prof = np.asarray(prof, float)
        n = len(prof)
        a = np.linspace(0, TAU, seg, endpoint=False)
        r = prof[:, 0][None, :] * (np.ones((seg, n)) if wobble is None else wobble(a[:, None], prof[:, 1][None, :]))
        vv = np.stack([r * np.cos(a)[:, None], r * np.sin(a)[:, None], np.broadcast_to(prof[:, 1], (seg, n))], -1).reshape(-1, 3)
        uv = np.stack([np.repeat(a / TAU, n), np.tile(np.linspace(0, 1, n), seg)], 1)
        ee = np.broadcast_to(np.asarray(e, float), (n,))
        return self.mesh(vv, self._grid(seg, n, closed=True), mat, uv, np.tile(ee, seg), smooth, loc, rot)

    def sparks(self, pos: Arr, vel: Arr, mat: str, length: Num = 0.25, width: Num = 0.03, e: Num = 1.0) -> bpy.types.Object | None:
        """Many thin streaks in one mesh. Each lies along its velocity and faces the camera."""
        p, v = np.asarray(pos, float), np.asarray(vel, float)
        n = len(p)
        if n == 0:
            return None
        d = v / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-9)
        side = np.cross(np.broadcast_to(self.view, d.shape), d)
        side /= np.linalg.norm(side, axis=1, keepdims=True) + 1e-9
        ln = np.broadcast_to(np.asarray(length, float), (n,))[:, None]
        wd = np.broadcast_to(np.asarray(width, float), (n,))[:, None]
        e = np.broadcast_to(np.asarray(e, float), (n,))
        tail, head = p - d * ln * 0.75, p + d * ln * 0.25
        mid = p + d * ln * 0.02
        vv = np.stack([tail, mid + side * wd, head, mid - side * wd, mid], 1).reshape(-1, 3)
        uv = np.tile(np.array([[0, .5], [.7, 1], [1, .5], [.7, 0], [.7, .5]]), (n, 1))
        ee = np.stack([e * 0, e, e * 0.6, e, e], 1).ravel()
        f = []
        for i in range(n):
            b = i * 5
            f += [(b, b + 3, b + 4), (b, b + 4, b + 1), (b + 4, b + 3, b + 2), (b + 4, b + 2, b + 1)]
        return self.mesh(vv, f, mat, uv, ee)

    def dots(self, pos: Arr, size: Num, mat: str, e: Num = 1.0) -> bpy.types.Object | None:
        """Many camera-facing quads in one mesh. Use an orb material."""
        p = np.asarray(pos, float)
        n = len(p)
        if n == 0:
            return None
        s = np.broadcast_to(np.asarray(size, float), (n,))[:, None]
        e = np.broadcast_to(np.asarray(e, float), (n,))
        rx, uy = np.array([1.0, 0, 0]), self.up
        vv = np.stack([p + (-rx - uy) * s / 2, p + (rx - uy) * s / 2, p + (rx + uy) * s / 2, p + (-rx + uy) * s / 2], 1).reshape(-1, 3)
        uv = np.tile(np.array([[0, 0], [1, 0], [1, 1], [0, 1]]), (n, 1))
        return self.mesh(vv, [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(n)], mat, uv, np.repeat(e, 4))

    def bolt(self, p0: Arr, p1: Arr, seed: int, mat: str, width: float = 0.08, jag: float = 0.18, n: int = 26, e: Num = 1.0, forks: int = 3) -> np.ndarray:
        """Lightning from p0 to p1 with side forks."""
        rng = np.random.default_rng(int(seed))
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        s = np.linspace(0, 1, n)[:, None]
        L = np.linalg.norm(p1 - p0)
        off = np.zeros((n, 3))
        amp = jag * L
        step = n // 2
        while step >= 1:  # midpoint displacement keeps large bends and small teeth
            k = np.arange(0, n + step, step)
            r = rng.normal(size=(len(k), 3)) * amp * 0.5
            for c in range(3):
                off[:, c] += np.interp(np.arange(n), k, r[:, c])
            amp *= 0.52
            step //= 2
        off *= np.sin(s * PI) ** 0.5
        pts = p0 + (p1 - p0) * s + off
        self.ribbon(pts, width * (1 - 0.35 * s[:, 0]), mat, e)
        for _ in range(forks):
            i = int(rng.integers(n // 5, n - 4))
            d = (p1 - p0) * rng.uniform(0.15, 0.35) + rng.normal(size=3) * L * 0.16
            self.bolt(pts[i], pts[i] + d, rng.integers(1 << 30), mat, width * 0.5, jag * 1.2, max(8, n // 2), e * 0.6, 0)
        return pts

    def text(self, s: str, size: Num, mat: str, loc: Arr = (0, 0, 0), rot: Arr = (0, 0, 0), e: Num = 1.0, extrude: float = 0.0, face: bool = False) -> bpy.types.Object | None:
        """Brush characters as a mesh. face=True stands the text up towards the camera."""
        cu = bpy.data.curves.new("t", "FONT")
        cu.body = s
        cu.font = self._font()
        cu.size, cu.align_x, cu.align_y, cu.extrude, cu.resolution_u = size, "CENTER", "CENTER", extrude, 3
        ob = bpy.data.objects.new("t", cu)
        self.sc.collection.objects.link(ob)
        bpy.context.view_layer.update()
        me = ob.to_mesh()
        v = np.array([x.co[:] for x in me.vertices]).reshape(-1, 3)
        f = [tuple(q.vertices) for q in me.polygons]
        ob.to_mesh_clear()
        bpy.data.objects.remove(ob)
        bpy.data.curves.remove(cu)
        if len(v) == 0:
            return None
        if face:
            rot = (math.acos(TILT_SIN) if self.meta.get("view") == "tilt" else 0, 0, 0)
        uv = np.stack([np.full(len(v), 0.5), np.full(len(v), 0.5)], 1)
        return self.mesh(v, f, mat, uv, e, loc=loc, rot=rot)

    def _font(self) -> bpy.types.VectorFont:
        for f in bpy.data.fonts:
            if f.filepath and os.path.basename(f.filepath) == os.path.basename(FONT):
                return f
        return bpy.data.fonts.load(FONT)

    def sword(self, mat: str, length: float = 1.6, width: float = 0.12, loc: Arr = (0, 0, 0), direction: Arr = (1, 0, 0), roll: float = 0.0, e: Num = 1.0, guard: bool = True) -> bpy.types.Object | None:
        """A straight jian. The tip is at loc and points along direction."""
        L, w = length, width / 2
        bl = L * 0.76
        t = w * 0.42
        v = [(0, 0, 0)]
        for x, k in ((-0.09 * L, 1.0), (-bl, 1.12)):
            v += [(x, w * k, 0), (x, 0, t), (x, -w * k, 0), (x, 0, -t)]
        f = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1)]
        f += [(1 + a, 5 + a, 5 + (a + 1) % 4, 1 + (a + 1) % 4) for a in range(4)] + [(5, 8, 7, 6)]
        v, f = [np.array(q, float) for q in v], list(f)

        def box(x0: float, x1: float, hy: float, hz: float) -> bpy.types.Object | None:
            b = len(v)
            for x in (x0, x1):
                for y, z in ((hy, hz), (-hy, hz), (-hy, -hz), (hy, -hz)):
                    v.append(np.array([x, y, z], float))
            f.extend([(b, b + 1, b + 2, b + 3), (b + 7, b + 6, b + 5, b + 4)])
            f.extend((b + k, b + 4 + k, b + 4 + (k + 1) % 4, b + (k + 1) % 4) for k in range(4))

        if guard:
            box(-bl, -bl - L * 0.035, w * 2.7, w * 0.9)
            box(-bl - L * 0.035, -L * 0.96, w * 0.55, w * 0.55)
            box(-L * 0.96, -L, w * 1.0, w * 0.8)
        v = np.array(v)
        d = np.asarray(direction, float)
        d /= np.linalg.norm(d)
        v = rot_axis(v, (1, 0, 0), roll)
        x = np.array([1.0, 0, 0])
        ax = np.cross(x, d)
        if np.linalg.norm(ax) > 1e-6:
            v = rot_axis(v, ax, math.acos(float(np.clip(d[0], -1, 1))))
        elif d[0] < 0:
            v = rot_axis(v, (0, 0, 1), PI)
        return self.mesh(v + np.asarray(loc, float), f, mat, None, e)

    def clear(self) -> None:
        for ob, data in self.temp:
            bpy.data.objects.remove(ob)
            (bpy.data.lights if isinstance(data, bpy.types.Light) else bpy.data.meshes).remove(data)
        self.temp = []

    def shoot(self, path: str) -> np.ndarray:
        self.sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(path)
        im.colorspace_settings.name = "Non-Color"
        w, h = im.size
        buf = np.empty(w * h * 4, np.float32)
        im.pixels.foreach_get(buf)
        bpy.data.images.remove(im)
        os.remove(path)
        px = buf.reshape(h, w, 4)[::-1]
        return np.stack([px[..., :3].max(-1), px[..., 3]], -1).astype(np.float16)


def render(mod: ModuleType, out: str, scale: float = 1.0, step: int = 1, samples: int | None = None, only: Sequence[int] | None = None) -> None:
    """Render an effect module to out/raw.npy and out/meta.json."""
    meta = dict(mod.META)
    fx = Fx(meta, scale, samples)
    if hasattr(mod, "build"):
        mod.build(fx)
    n, loop = meta["frames"], meta.get("loop", False)
    sub = 1 if scale < 1 else meta.get("blur", 1)
    os.makedirs(out, exist_ok=True)
    idx = list(only) if only else list(range(0, n, step))
    frames = []
    for i in idx:
        acc = 0
        for s in range(sub):  # Averaged sub-frames give motion blur.
            k = i + (s / sub - (sub - 1) / (2 * sub) if sub > 1 else 0) * 0.8
            k = k % n if loop else min(max(k, 0), n - 1)
            t = k / n if loop else k / (n - 1)
            mod.frame(fx, t, i)
            acc = acc + fx.shoot(os.path.join(out, f"_{i}.exr")).astype(np.float32)
            fx.clear()
        frames.append((acc / sub).astype(np.float16))
    np.save(os.path.join(out, "raw.npy"), np.stack(frames))
    meta["index"] = idx
    with open(os.path.join(out, "meta.json"), "w") as fh:
        json.dump(meta, fh)
