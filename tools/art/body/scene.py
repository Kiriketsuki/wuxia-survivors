"""Blender side: mesh the field, place the spots on the skin, render the raw views.

make.py starts it: blender -b -P scene.py -- <work folder> <samples>
"""
import json
import os
import sys

import bpy
import numpy as np
import openvdb
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import channels as C  # noqa: E402
import frames as F  # noqa: E402

WORK, SAMPLES = sys.argv[sys.argv.index("--") + 1], int(sys.argv[sys.argv.index("--") + 2])


def build_mesh() -> bpy.types.Object:
    z = np.load(os.path.join(WORK, "field.npz"))
    half, lo, h = z["d"], z["lo"], float(z["step"])
    full = np.concatenate([half[:0:-1], half], 0).clip(-4 * h, 4 * h)
    grid = openvdb.FloatGrid(4 * h)
    grid.copyFromArray(full)
    pts, _, quads = grid.convertToPolygons(isovalue=0.0, adaptivity=0.0)
    pts = pts * h + np.array([-(half.shape[0] - 1) * h, lo[1], lo[2]])
    me = bpy.data.meshes.new("body")
    me.from_pydata(pts.tolist(), [], quads.tolist())
    me.update()
    ob = bpy.data.objects.new("body", me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    # Marching leaves faint steps. A few passes of smoothing remove them.
    mod = ob.modifiers.new("smooth", "SMOOTH")
    mod.factor, mod.iterations = 0.5, 6
    bpy.ops.object.modifier_apply(modifier="smooth")
    vol = sum(p.area * p.center.dot(p.normal) for p in me.polygons)
    if vol < 0:
        me.flip_normals()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    return ob


def cameras() -> dict[str, bpy.types.Object]:
    out = {}
    for name, y, turn in (("front", -5.0, 0.0), ("back", 5.0, np.pi)):
        cam = bpy.data.cameras.new(name)
        cam.type, cam.ortho_scale, cam.sensor_fit = "ORTHO", F.CAM_SPAN, "VERTICAL"
        ob = bpy.data.objects.new(name, cam)
        ob.location, ob.rotation_euler = (0, y, F.CAM_Z), (np.pi / 2, 0, turn)
        bpy.context.scene.collection.objects.link(ob)
        out[name] = ob
    return out


def place(ob: bpy.types.Object, cams: dict[str, bpy.types.Object]) -> dict:
    """Finds each spot on the skin and projects it through the render camera."""
    sc = bpy.context.scene
    tree = BVHTree.FromObject(ob, bpy.context.evaluated_depsgraph_get())
    misses: list[str] = []

    def project(spot: C.Spot, name: str) -> dict:
        side, origin, d = spot
        # The back view shows the other half of the figure, so x changes sign there.
        flip = np.array([1.0 if side == "front" else -1.0, 1, 1])
        if origin is None:
            sign = -1 if side == "front" else 1
            hit = tree.ray_cast(Vector((d * flip) + [0, sign * 2.0, 0]), Vector((0, -sign, 0)))
        else:
            hit = tree.ray_cast(Vector(origin * flip), Vector(F.unit(d) * flip), 0.16)
        if hit[0] is None:
            misses.append(name)
            p = d * flip if origin is None else origin * flip
        else:
            p = np.array(hit[0])
        q = world_to_camera_view(sc, cams[side], Vector(p))
        # A spot that another part covers is on the wrong side of the body.
        eye = cams[side].location.y
        first = tree.ray_cast(Vector((p[0], eye, p[2])), Vector((0, -np.sign(eye), 0)))
        depth = abs(first[0].y - p[1]) if first[0] else -1.0
        return {"side": side, "x": q.x, "y": 1 - q.y, "hidden": round(float(depth), 4), "at": [float(v) for v in p]}

    pts = {k: project(s, k) for k, s in C.POINTS.items()}
    paths = {}
    for vid, runs in C.PATHS.items():
        paths[vid] = [[{"code": w, **pts[w]} if isinstance(w, str) else project(w, f"{vid}.{i}.{j}")
                       for j, w in enumerate(run)] for i, run in enumerate(runs)]
    return {"points": pts, "paths": paths, "misses": misses}


def glass() -> bpy.types.Material:
    """Black jade: almost no colour of its own, a clear coat that catches the moon."""
    m = bpy.data.materials.new("jade")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.010, 0.022, 0.024, 1)
    b.inputs["Roughness"].default_value = 0.42
    b.inputs["Specular IOR Level"].default_value = 0.35
    b.inputs["Coat Weight"].default_value = 0.5
    b.inputs["Coat Roughness"].default_value = 0.22
    return m


def normals() -> bpy.types.Material:
    """Writes the view normal as colour, for the rim light and the flow in finish.py."""
    m = bpy.data.materials.new("normal")
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    geo = t.nodes.new("ShaderNodeNewGeometry")
    vt = t.nodes.new("ShaderNodeVectorTransform")
    vt.vector_type, vt.convert_from, vt.convert_to = "NORMAL", "WORLD", "CAMERA"
    mad = t.nodes.new("ShaderNodeVectorMath")
    mad.operation = "MULTIPLY_ADD"
    mad.inputs[1].default_value = (0.5, 0.5, 0.5)
    mad.inputs[2].default_value = (0.5, 0.5, 0.5)
    em, out = t.nodes.new("ShaderNodeEmission"), t.nodes.new("ShaderNodeOutputMaterial")
    t.links.new(geo.outputs["Normal"], vt.inputs[0])
    t.links.new(vt.outputs[0], mad.inputs[0])
    t.links.new(mad.outputs[0], em.inputs[0])
    t.links.new(em.outputs[0], out.inputs[0])
    return m


def area(cam: bpy.types.Object, at: tuple[float, float, float], size: tuple[float, float], power: float, col: tuple[float, float, float]) -> None:
    """A soft light that belongs to the camera, so both views get the same moon."""
    li = bpy.data.lights.new("moon", "AREA")
    li.shape, li.size, li.size_y, li.energy, li.color = "RECTANGLE", size[0], size[1], power, col
    ob = bpy.data.objects.new("moon", li)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = cam
    ob.location = at
    ob.rotation_euler = (Vector((0, 0, -5)) - Vector(at)).to_track_quat("-Z", "Y").to_euler()


def render(ob: bpy.types.Object, cams: dict[str, bpy.types.Object]) -> None:
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = SAMPLES
    sc.render.resolution_x, sc.render.resolution_y = F.IMG_W * 2, F.IMG_H * 2
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "Raw"
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode, sc.render.image_settings.color_depth = "RGBA", "16"
    world = bpy.data.worlds.new("night")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.02, 0.035, 0.045, 1)
    sc.world = world
    jade, nrm = glass(), normals()
    for name, cam in cams.items():
        sc.camera = cam
        area(cam, (-2.4, 2.0, -3.6), (0.7, 2.6), 60, (0.70, 0.88, 1.0))
        area(cam, (2.2, 0.6, -6.6), (0.6, 2.6), 70, (0.45, 0.85, 0.95))
        area(cam, (-1.6, 1.4, -7.0), (0.6, 2.6), 60, (0.75, 0.90, 1.0))
        for kind, mat in (("lit", jade), ("normal", nrm)):
            ob.data.materials.clear()
            ob.data.materials.append(mat)
            sc.render.filepath = os.path.join(WORK, f"{kind}_{name}.png")
            bpy.ops.render.render(write_still=True)
        for o in list(cam.children):
            bpy.data.objects.remove(o)


bpy.ops.wm.read_factory_settings(use_empty=True)
body = build_mesh()
cams = cameras()
bpy.context.view_layer.update()
bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y = F.IMG_W, F.IMG_H
data = place(body, cams)
json.dump(data, open(os.path.join(WORK, "spots.json"), "w"))
print("MISSES", data["misses"])
print("HIDDEN", {k: v["hidden"] for k, v in data["points"].items() if v["hidden"] > 0.004})
if SAMPLES > 0:
    render(body, cams)
print("BODY_OK")
