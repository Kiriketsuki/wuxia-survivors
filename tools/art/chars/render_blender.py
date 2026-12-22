"""Blender entry point. make.py starts it: blender -b -P render_blender.py -- '<json args>'.

Blender writes flat colour, light, part id and depth. ink.py turns them into toon tones and ink lines.
"""
import json
import os
import sys
import traceback

import bpy
import numpy as np
import OpenImageIO as oiio

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
ELEVATION = 40.0  # Degrees above the horizon. The game looks from 53, but 40 keeps faces readable.
KEY = (0.42, -0.62, 0.72)  # Points to the light.
AOVS = ("col", "dat")


def scene(size: tuple[int, int], span: float, anchor: tuple[float, float]) -> None:
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    r = sc.render
    r.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 4
    sc.eevee.use_raytracing = False
    sc.eevee.use_shadows = True
    r.resolution_x, r.resolution_y, r.resolution_percentage = size[0], size[1], 100
    r.film_transparent = True
    r.filter_size = 0.0  # Part ids must not blend. ink.py removes the jagged edges when it shrinks the frame.
    r.dither_intensity = 0
    r.use_compositing = r.use_sequencer = False
    im = r.image_settings
    if hasattr(im, "media_type"):
        im.media_type = "MULTI_LAYER_IMAGE"
    im.file_format, im.color_depth, im.exr_codec = "OPEN_EXR_MULTILAYER", "32", "ZIP"
    sc.view_settings.view_transform = "Raw"
    sc.world = bpy.data.worlds.new("w")
    for name in AOVS:
        a = bpy.context.view_layer.aovs.add()
        a.name, a.type = name, "COLOR"
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type, cam.data.sensor_fit = "ORTHO", "HORIZONTAL"
    cam.data.ortho_scale = span
    cam.data.shift_x = 0.5 - anchor[0]
    cam.data.shift_y = (0.5 - anchor[1]) * size[1] / size[0]
    e = np.radians(ELEVATION)
    cam.rotation_euler = (np.pi / 2 - e, 0, 0)
    cam.location = (0, -20 * np.cos(e), 20 * np.sin(e))
    cam.data.clip_end = 60
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle = np.pi, 0.0
    sc.collection.objects.link(sun)
    from mathutils import Vector
    sun.rotation_euler = Vector(KEY).to_track_quat("Z", "Y").to_euler()


def material() -> bpy.types.Material:
    m = bpy.data.materials.new("toon")
    if not m.node_tree:
        m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    new, link = nt.nodes.new, nt.links.new
    col, dat = new("ShaderNodeAttribute"), new("ShaderNodeAttribute")
    col.attribute_name, dat.attribute_name = "col", "dat"
    dif, s2r = new("ShaderNodeBsdfDiffuse"), new("ShaderNodeShaderToRGB")
    dif.inputs["Color"].default_value = (1, 1, 1, 1)
    link(dif.outputs[0], s2r.inputs[0])
    sep, com, cam = new("ShaderNodeSeparateColor"), new("ShaderNodeCombineColor"), new("ShaderNodeCameraData")
    link(dat.outputs["Color"], sep.inputs[0])
    link(sep.outputs[0], com.inputs[0])  # part id
    link(cam.outputs["View Z Depth"], com.inputs[1])
    link(sep.outputs[1], com.inputs[2])  # kind
    a, b = new("ShaderNodeOutputAOV"), new("ShaderNodeOutputAOV")
    a.aov_name, b.aov_name = AOVS
    link(col.outputs["Color"], a.inputs["Color"])
    link(com.outputs[0], b.inputs["Color"])
    em, out = new("ShaderNodeEmission"), new("ShaderNodeOutputMaterial")
    link(s2r.outputs[0], em.inputs[0])
    link(em.outputs[0], out.inputs[0])
    return m


def draw(d: dict[str, np.ndarray], mat: bpy.types.Material, path: str) -> np.ndarray:
    me = bpy.data.meshes.new("fig")
    me.from_pydata(d["v"].tolist(), [], [list(dict.fromkeys(f)) for f in d["f"].tolist()])
    n = len(me.polygons)
    me.polygons.foreach_set("use_smooth", np.ones(n, bool))
    one = np.ones((n, 1))
    for name, x in (("col", d["c"]), ("dat", np.stack([d["p"], d["k"], d["k"] * 0], 1))):
        at = me.attributes.new(name, "FLOAT_COLOR", "CORNER")  # Corner colours stay sharp at part borders.
        size = np.empty(n, int)
        me.polygons.foreach_get("loop_total", size)
        at.data.foreach_set("color", np.repeat(np.hstack([x, one]), size, 0).astype(np.float32).ravel())
    me.materials.append(mat)
    ob = bpy.data.objects.new("fig", me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    chans: dict[str, np.ndarray] = {}
    f = oiio.ImageInput.open(path)
    part = 0
    while f.seek_subimage(part, 0):
        s = f.spec()
        px = f.read_image(part, 0, 0, s.nchannels, "float").reshape(s.height, s.width, s.nchannels)
        for i, c in enumerate(s.channelnames):
            chans[c] = px[..., i]
        part += 1
    f.close()
    os.remove(path)

    def pick(layer: str, c: str) -> np.ndarray:
        hit = [k for k in chans if k.endswith(f"{layer}.{c}")]
        if not hit:
            raise KeyError(f"{layer}.{c} is not in {sorted(chans)}")
        return chans[hit[0]]

    return np.stack([pick("col", c) for c in "RGB"] + [pick("dat", "R"), pick("dat", "G") - 20, pick("dat", "B")]
                    + [pick("Combined", c) for c in "RA"], -1).astype(np.float16)  # The depth starts near 0, so half floats keep it exact enough.


def main() -> None:
    import cast

    args = json.loads(sys.argv[sys.argv.index("--") + 1])
    sup = args["super"]
    for name in args["ids"]:
        s = cast.CAST[name]
        for o in list(bpy.context.view_layer.aovs):
            bpy.context.view_layer.aovs.remove(o)
        scene((s.w * sup, s.h * sup), s.span, s.anchor)
        mat = material()
        frames = [draw(cast.pose(name, i / s.n), mat, os.path.join(args["out"], f"_{name}.exr"))
                  for i in args.get("only") or range(s.n)]
        np.save(os.path.join(args["out"], name + ".npy"), np.stack(frames))
    print("CHARS_OK")


try:
    main()
except Exception:
    traceback.print_exc()
