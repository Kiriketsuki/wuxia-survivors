"""Blender side of the prop kit: mesh builders, one painterly material, moon light and data passes.

All shapes come from numpy. One material reads colour, top cover (moss or snow) and glow from the vertices.
"""
import json
import math
import os
from typing import Callable, Sequence

import bpy
import numpy as np
from numpy.typing import NDArray

V = NDArray[np.float64]
Col = Sequence[float]
TILT = math.acos(0.8)
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "vfx", "fonts", "MaShanZheng-Regular.ttf")
MOON = np.array([-0.62, 0.42, 0.78])


def unit(v: V) -> V:
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


def rot(v: V, axis: Sequence[float], ang: float) -> V:
    a = unit(np.asarray(axis, float))
    v = np.asarray(v, float)
    c, s = math.cos(ang), math.sin(ang)
    return v * c + np.cross(a, v) * s + a * (v @ a)[..., None] * (1 - c)


def linear(c: NDArray) -> NDArray:
    c = np.asarray(c, float) / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def wave(p: V, k: float, seed: int, octaves: int = 3) -> V:
    """Cheap smooth noise in about -1..1 for geometry. It adds sine waves in random directions."""
    r = np.random.default_rng(seed)
    out = np.zeros(len(p))
    for o in range(octaves):
        for _ in range(5):
            out += np.sin(p @ (unit(r.normal(size=3)) * k * 2 ** o * r.uniform(0.7, 1.4)) + r.uniform(0, 6.3)) * 0.36 / 2 ** o
    return out


class Kit:
    def __init__(self, cover: Col, samples: int = 48) -> None:
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o)
        self.sc = bpy.context.scene
        self.cloud: list[V] = []  # Vertices for the contact shadow.
        self._scene(samples)
        self.mat = self._material(linear(np.array(cover)))

    def _scene(self, samples: int) -> None:
        sc = self.sc
        sc.render.engine = "BLENDER_EEVEE"
        sc.eevee.taa_render_samples = samples
        bpy.context.view_layer.material_override = None
        for k, v in (("use_shadows", True), ("use_raytracing", False), ("use_fast_gi", True)):
            if hasattr(sc.eevee, k):
                setattr(sc.eevee, k, v)
        r = sc.render
        r.filter_size = 1.5
        r.film_transparent, r.dither_intensity, r.use_compositing, r.use_sequencer = True, 0, False, False
        im = r.image_settings
        im.file_format, im.color_mode, im.color_depth, im.exr_codec = "OPEN_EXR", "RGBA", "32", "ZIP"
        sc.view_settings.view_transform = "Raw"
        w = bpy.data.worlds.new("w")
        if not w.node_tree:
            w.use_nodes = True
        bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
        bg.inputs[0].default_value, bg.inputs[1].default_value = (0.42, 0.62, 0.68, 1), 0.42
        sc.world = w
        for d, e, c in ((MOON, 3.0, (0.78, 0.9, 1.0)), (np.array([0.5, -0.9, 0.7]), 0.62, (0.7, 0.88, 0.9))):
            self.sun(d, e, c)

    def sun(self, d: V, energy: float, colour: Col) -> None:
        import mathutils
        li = bpy.data.lights.new("s", "SUN")
        li.energy, li.color, li.angle = energy, colour, 0.12
        o = bpy.data.objects.new("s", li)
        o.rotation_euler = mathutils.Vector(tuple(d)).to_track_quat("Z", "Y").to_euler()
        self.sc.collection.objects.link(o)

    def lamp(self, loc: Sequence[float], energy: float, colour: Col, size: float = 0.1) -> None:
        li = bpy.data.lights.new("p", "POINT")
        li.energy, li.color, li.shadow_soft_size = energy, colour, size
        o = bpy.data.objects.new("p", li)
        o.location = tuple(loc)
        self.sc.collection.objects.link(o)

    def _material(self, cover: NDArray) -> bpy.types.Material:
        m = bpy.data.materials.new("paint")
        if not m.node_tree:
            m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        new, link = nt.nodes.new, nt.links.new

        def attr(name: str) -> bpy.types.Node:
            n = new("ShaderNodeAttribute")
            n.attribute_name = name
            return n

        def math_(op: str, a: object, b: object, c: object = None, clamp: bool = False) -> bpy.types.NodeSocket:
            n = new("ShaderNodeMath")
            n.operation, n.use_clamp = op, clamp
            for i, x in enumerate((a, b, c)):
                if x is None:
                    continue
                if isinstance(x, (int, float)):
                    n.inputs[i].default_value = x
                else:
                    link(x, n.inputs[i])
            return n.outputs[0]

        geo = new("ShaderNodeNewGeometry")
        noise = new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 3.2, 6
        link(geo.outputs["Position"], noise.inputs["Vector"])
        n = noise.outputs[0]
        sep = new("ShaderNodeSeparateXYZ")
        link(geo.outputs["Normal"], sep.inputs[0])
        col, top, glow = attr("col"), attr("top"), attr("glow")
        shade = math_("MULTIPLY_ADD", n, 1.5, 0.25)
        base = new("ShaderNodeVectorMath")
        base.operation = "SCALE"
        link(col.outputs["Color"], base.inputs[0])
        link(shade, base.inputs["Scale"])
        up = math_("MULTIPLY_ADD", n, 1.1, math_("ADD", sep.outputs[2], -1.05))
        mask = math_("MULTIPLY", math_("MULTIPLY", up, 5.5, clamp=True), top.outputs["Fac"], clamp=True)
        mix = new("ShaderNodeMix")
        mix.data_type = "RGBA"
        link(mask, mix.inputs["Factor"])
        ins = [s for s in mix.inputs if s.type == "RGBA"]
        link(base.outputs[0], ins[0])
        cov = new("ShaderNodeVectorMath")
        cov.operation = "SCALE"
        cov.inputs[0].default_value = tuple(cover)
        link(math_("MULTIPLY_ADD", n, 0.9, 0.55), cov.inputs["Scale"])
        link(cov.outputs[0], ins[1])
        out_col = [s for s in mix.outputs if s.type == "RGBA"][0]
        bump = new("ShaderNodeBump")
        bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.5, 0.12
        link(n, bump.inputs["Height"])
        dif = new("ShaderNodeBsdfDiffuse")
        link(out_col, dif.inputs[0])
        link(bump.outputs[0], dif.inputs["Normal"])
        em = new("ShaderNodeEmission")
        link(col.outputs["Color"], em.inputs[0])
        link(glow.outputs["Fac"], em.inputs[1])
        add = new("ShaderNodeAddShader")
        link(dif.outputs[0], add.inputs[0])
        link(em.outputs[0], add.inputs[1])
        out = new("ShaderNodeOutputMaterial")
        link(add.outputs[0], out.inputs[0])
        m.use_backface_culling = False
        return m

    def _data_material(self, second: bool) -> bpy.types.Material:
        """First pass: the camera normal and the depth. Second pass: the object number and the soft flag.

        EEVEE keeps half floats, so depth and object number do not fit in one channel.
        """
        m = bpy.data.materials.new("data")
        if not m.node_tree:
            m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        new, link = nt.nodes.new, nt.links.new
        join, emit, out = new("ShaderNodeCombineXYZ"), new("ShaderNodeEmission"), new("ShaderNodeOutputMaterial")
        if second:
            obj = new("ShaderNodeObjectInfo")
            sep = new("ShaderNodeSeparateColor")
            link(obj.outputs["Color"], sep.inputs[0])
            link(obj.outputs["Object Index"], join.inputs[0])
            link(sep.outputs[0], join.inputs[1])
        else:
            geo, cam, tr, sep = (new("ShaderNodeNewGeometry"), new("ShaderNodeCameraData"), new("ShaderNodeVectorTransform"),
                                 new("ShaderNodeSeparateXYZ"))
            tr.vector_type, tr.convert_from, tr.convert_to = "NORMAL", "WORLD", "CAMERA"
            link(geo.outputs["Normal"], tr.inputs[0])
            link(tr.outputs[0], sep.inputs[0])
            link(sep.outputs[0], join.inputs[0])
            link(sep.outputs[1], join.inputs[1])
            near = new("ShaderNodeMath")
            near.operation = "SUBTRACT"
            near.inputs[1].default_value = 60.0
            link(cam.outputs["View Z Depth"], near.inputs[0])
            link(near.outputs[0], join.inputs[2])
        link(join.outputs[0], emit.inputs[0])
        link(emit.outputs[0], out.inputs[0])
        return m

    # ------------------------------------------------------------ shapes
    def mesh(self, v: V, f: Sequence[Sequence[int]], col: Col | NDArray, top: float | V = 0.0, glow: float | V = 0.0,
             smooth: bool = True, shadow: bool = True, soft: bool = False) -> None:
        v = np.asarray(v, float)
        me = bpy.data.meshes.new("m")
        me.from_pydata(v.tolist(), [], [tuple(map(int, q)) for q in f])
        c = np.ones((len(v), 4), np.float32)
        c[:, :3] = linear(np.broadcast_to(np.asarray(col, float), (len(v), 3)))
        me.attributes.new("col", "FLOAT_COLOR", "POINT").data.foreach_set("color", c.ravel())
        for name, x in (("top", top), ("glow", glow)):
            me.attributes.new(name, "FLOAT", "POINT").data.foreach_set(
                "value", np.broadcast_to(np.asarray(x, np.float32), (len(v),)).astype(np.float32))
        if smooth:
            me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
        me.materials.append(self.mat)
        ob = bpy.data.objects.new("o", me)
        ob.color = (1.0 if soft else 0.0, 0, 0, 1)
        ob.pass_index = len(bpy.data.objects)
        self.sc.collection.objects.link(ob)
        if shadow:
            self.cloud.append(v[:: max(1, len(v) // 4000)])

    def tube(self, pts: V, r: float | V, col: Col, top: float = 0.0, seg: int = 12, glow: float = 0.0, flat: float = 1.0, smooth: bool = True) -> None:
        pts = np.asarray(pts, float)
        r = np.broadcast_to(np.asarray(r, float), (len(pts),))
        t = unit(np.gradient(pts, axis=0))
        n = unit(np.cross(t[0], (0.3, 0.9, 0.2) if abs(t[0][1]) < 0.8 else (1.0, 0.1, 0.1)))
        rings = []
        a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
        for p, d, q in zip(pts, t, r):
            n = unit(n - d * (n @ d))
            b = np.cross(d, n)
            rings.append(p + q * (np.cos(a)[:, None] * n + np.sin(a)[:, None] * b * flat))
        self._rings(np.concatenate(rings), len(pts), seg, col, top, glow, smooth)

    def _rings(self, v: V, n: int, seg: int, col: Col | NDArray, top: float, glow: float, smooth: bool) -> None:
        f = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(n - 1) for j in range(seg)]
        f += [tuple(range(seg))[::-1], tuple((n - 1) * seg + j for j in range(seg))]
        self.mesh(v, f, col, top, glow, smooth)

    def lathe(self, prof: Sequence[tuple[float, float]], col: Col, top: float = 0.0, seg: int = 32, loc: Sequence[float] = (0, 0, 0),
              smooth: bool = True, shape: Callable[[V], V] | None = None, turn: float = 0.0, glow: float = 0.0) -> None:
        """prof is a list of (radius, height). shape changes the points after the turn."""
        a = np.linspace(0, 2 * np.pi, seg, endpoint=False) + turn
        v = np.concatenate([np.stack([np.cos(a) * r, np.sin(a) * r, np.full(seg, z)], 1) for r, z in prof])
        if shape is not None:
            v = shape(v)
        self._rings(v + np.asarray(loc, float), len(prof), seg, col, top, glow, smooth)

    def box(self, size: Sequence[float], loc: Sequence[float], col: Col, top: float = 0.0, turn: tuple[float, float, float] = (0, 0, 0),
            rough: float = 0.0, seed: int = 0, bevel: float = 0.04, n: int = 7) -> None:
        """A box with soft edges. rough makes worn stone or old wood."""
        g = np.linspace(-1, 1, n)
        v, f = [], []
        for ax in range(3):
            for s in (-1, 1):
                b = len(v)
                for i in range(n):
                    for j in range(n):
                        p = [0.0, 0.0, 0.0]
                        p[ax], p[(ax + 1) % 3], p[(ax + 2) % 3] = s, g[i], g[j]
                        v.append(p)
                for i in range(n - 1):
                    for j in range(n - 1):
                        q = (b + i * n + j, b + (i + 1) * n + j, b + (i + 1) * n + j + 1, b + i * n + j + 1)
                        f.append(q if s > 0 else q[::-1])
        half = np.asarray(size, float) / 2
        p = np.asarray(v) * half
        core = np.clip(p, -(half - bevel), half - bevel)
        p = core + unit(p - core + 1e-9) * np.minimum(np.linalg.norm(p - core, axis=1, keepdims=True), bevel)
        p = p + unit(p) * (wave(p, 3.0, seed) * rough)[:, None]
        for ax_i, ang in enumerate(turn):
            p = rot(p, np.eye(3)[ax_i], ang)
        self.mesh(p + np.asarray(loc, float), f, col, top, smooth=False)

    @staticmethod
    def ball(n: int = 24) -> tuple[V, list[tuple[int, ...]]]:
        m = n // 2 + 1
        th, ph = np.linspace(0, 2 * np.pi, n, endpoint=False), np.linspace(0.02, np.pi - 0.02, m)
        v = np.stack([np.outer(np.sin(ph), np.cos(th)), np.outer(np.sin(ph), np.sin(th)), np.outer(np.cos(ph), np.ones(n))], -1).reshape(-1, 3)
        f = [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(m - 1) for j in range(n)]
        return v, f + [tuple(range(n)), tuple((m - 1) * n + j for j in range(n))[::-1]]

    def blob(self, r: Sequence[float], loc: Sequence[float], col: Col, top: float = 0.0, rough: float = 0.0, seed: int = 0, glow: float = 0.0,
             n: int = 24, k: float = 3.0) -> None:
        v, f = self.ball(n)
        v = v * (1 + rough * wave(v, k, seed))[:, None] * np.asarray(r, float)
        self.mesh(v + np.asarray(loc, float), f, col, top, glow)

    def rock(self, r: Sequence[float], loc: Sequence[float], col: Col, top: float, seed: int, cuts: int = 15, rough: float = 0.03) -> None:
        """Planes cut a ball into a faceted boulder."""
        g = np.random.default_rng(seed)
        v, f = self.ball(56)
        nrm = unit(g.normal(size=(cuts, 3)) * (1, 1, 0.8))
        d = g.uniform(0.6, 0.95, cuts)
        reach = np.min(np.where(v @ nrm.T > 0.05, d / np.maximum(v @ nrm.T, 0.05), 9), 1)
        v = v * np.minimum(reach, 1.05)[:, None]
        v = v * (1 + rough * wave(v, 6, seed + 1))[:, None] * np.asarray(r, float) + np.asarray(loc, float)
        self.mesh(v, f, col, top)

    def blades(self, p: V, d: V, ln: V | float, wd: V | float, col: NDArray, fold: float = 0.3, droop: float = 0.0, top: float = 0.0,
               shadow: bool = True) -> None:
        """Many leaves or needles in one mesh. Each has a base, a wide middle, and a sharp tip."""
        p, d = np.asarray(p, float), unit(d)
        n = len(p)
        ln, wd = (np.broadcast_to(np.asarray(x, float), (n,))[:, None] for x in (ln, wd))
        side = unit(np.cross(d, (0, 0.6, 0.8)) + 1e-6)
        up = np.cross(side, d)
        fall = np.array([0, 0, -1.0]) * droop * ln
        a, m, q = p, p + d * ln * 0.42 + fall * 0.2, p + d * ln + fall
        l, r = m + side * wd / 2 - up * wd * fold, m - side * wd / 2 - up * wd * fold
        v = np.stack([a, l, m, r, q], 1).reshape(-1, 3)
        b = np.arange(n) * 5
        f = np.concatenate([np.stack([b + i for i in t], 1) for t in ((0, 1, 2), (0, 2, 3), (1, 4, 2), (2, 4, 3))])
        c = np.repeat(np.broadcast_to(np.asarray(col, float), (n, 3)), 5, 0)
        self.mesh(v, f, c, top, smooth=False, shadow=shadow)

    def text(self, s: str, size: float, place: Callable[[V], V], col: Col, glow: float = 0.0, spacing: float = 1.0) -> None:
        """Brush characters. place turns the flat x, y points into world points."""
        cu = bpy.data.curves.new("t", "FONT")
        cu.body, cu.font = s, bpy.data.fonts.load(FONT, check_existing=True)
        cu.size, cu.align_x, cu.align_y, cu.resolution_u, cu.space_line = size, "CENTER", "CENTER", 3, spacing
        ob = bpy.data.objects.new("t", cu)
        self.sc.collection.objects.link(ob)
        bpy.context.view_layer.update()
        me = ob.to_mesh()
        v = np.array([x.co[:] for x in me.vertices])
        f = [tuple(q.vertices) for q in me.polygons]
        ob.to_mesh_clear()
        bpy.data.objects.remove(ob)
        self.mesh(place(v), f, col, 0, glow, smooth=False, shadow=False)

    def melt(self, parts: Sequence[tuple[V, list]], voxel: float, soften: int = 2) -> tuple[V, list]:
        """Joins overlapping parts into one skin, as a sculptor does with clay."""
        vs, fs, base = [], [], 0
        for v, f in parts:
            vs.append(v)
            fs += [tuple(int(i) + base for i in q) for q in f]
            base += len(v)
        me = bpy.data.meshes.new("melt")
        me.from_pydata(np.concatenate(vs).tolist(), [], fs)
        ob = bpy.data.objects.new("melt", me)
        self.sc.collection.objects.link(ob)
        r = ob.modifiers.new("r", "REMESH")
        r.mode, r.voxel_size = "VOXEL", voxel
        if soften:
            s = ob.modifiers.new("s", "SMOOTH")
            s.factor, s.iterations = 0.5, soften
        bpy.context.view_layer.update()
        ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        m = ev.to_mesh()
        v = np.empty(len(m.vertices) * 3)
        m.vertices.foreach_get("co", v)
        f = [tuple(q.vertices) for q in m.polygons]
        ev.to_mesh_clear()
        bpy.data.objects.remove(ob)
        return v.reshape(-1, 3), f

    # ------------------------------------------------------------ render
    def shoot(self, out: str, name: str, ppu: float) -> None:
        """Renders colour and data passes. The frame fits the shape, and the meta file keeps the ground point."""
        pts = np.concatenate(self.cloud)
        sx, sy = pts[:, 0], pts[:, 1] * 0.8 + pts[:, 2] * 0.6
        fall = np.clip(pts[:, 2], 0, 2.4)  # Room for the long shadow. The same lean is in props.py.
        sx = np.concatenate([sx, sx + 0.27 * fall + 0.1])
        sy = np.concatenate([sy, (pts[:, 1] - 0.19 * fall) * 0.8])
        pad = 0.55
        x0, x1, y0, y1 = sx.min() - pad, sx.max() + pad, sy.min() - pad, sy.max() + pad
        w, h = int(math.ceil((x1 - x0) * ppu / 2) * 2), int(math.ceil((y1 - y0) * ppu / 2) * 2)
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        self.sc.collection.objects.link(cam)
        self.sc.camera = cam
        cam.data.type, cam.data.sensor_fit, cam.data.ortho_scale, cam.data.clip_end = "ORTHO", "HORIZONTAL", w / ppu, 200
        cam.rotation_euler = (TILT, 0, 0)
        cam.location = (0, -60 * math.sin(TILT), 60 * math.cos(TILT))
        cam.data.shift_x = (x0 + w / ppu / 2) / (w / ppu)
        cam.data.shift_y = (y0 + h / ppu / 2) / (w / ppu)
        self.sc.render.resolution_x, self.sc.render.resolution_y, self.sc.render.resolution_percentage = w, h, 100
        self._pass(os.path.join(out, f"{name}_rgb"))
        self.sc.eevee.taa_render_samples = 1
        self.sc.render.filter_size = 0.01
        for i, tag in enumerate(("data", "id")):
            bpy.context.view_layer.material_override = self._data_material(i == 1)
            self._pass(os.path.join(out, f"{name}_{tag}"))
        np.save(os.path.join(out, f"{name}_cloud.npy"), pts.astype(np.float32))
        with open(os.path.join(out, f"{name}.json"), "w") as fh:
            json.dump({"w": w, "h": h, "ppu": ppu, "ox": -x0 * ppu, "oy": -y0 * ppu}, fh)

    def _pass(self, path: str) -> None:
        self.sc.render.filepath = path + ".exr"
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(path + ".exr")
        im.colorspace_settings.name = "Non-Color"
        w, h = im.size
        buf = np.empty(w * h * 4, np.float32)
        im.pixels.foreach_get(buf)
        np.save(path + ".npy", buf.reshape(h, w, 4)[::-1])
        bpy.data.images.remove(im)
        os.remove(path + ".exr")
