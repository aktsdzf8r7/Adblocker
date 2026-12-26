# -*- coding: utf-8 -*-
"""
Renders the worlds of "Extra Planets" exactly as placements.json puts them together: to look for mistakes, for the ship
log pictures and for the map icons. Run with Blender 4.2 LTS:

    blender -b -P tools/extraplanets_vorschau.py -- path/to/Zeki.ExtraPlanets cameras.json out_folder [body ...] [--nur shot,shot] [--px 640]

cameras.json comes from  python tools/extraplanets_build.py --kameras cameras.json.  Every body also gets a view from
space (<body>.png, transparent background).
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

ARGS = sys.argv[sys.argv.index("--") + 1:]
MOD, CAMS, OUT = (os.path.abspath(a) for a in ARGS[:3])
REST = ARGS[3:]
ONLY = REST[REST.index("--nur") + 1].split(",") if "--nur" in REST else None
PX = int(REST[REST.index("--px") + 1]) if "--px" in REST else 640
BODIES = [a for a in REST if not a.startswith("--") and a not in (",".join(ONLY or []), str(PX))]
C = np.array([[-1.0, 0, 0], [0, 0, -1], [0, 1, 0]])      # Unity -> Blender (mirrors)
DATA = json.load(open(os.path.join(MOD, "assets/models/placements.json"), encoding="utf-8"))
IMAGES, MATS, MESHES = {}, {}, {}

VIEW = {"Zündler": (18, 28), "Kringel": (32, 20), "Kantstein": (30, 38), "Kehrseite": (48, 35), "Scheuling": (52, 20), "Klingstein": (24, 60), "Winzling": (40, 30), "Sausewind": (8, 8)}


def image(rel, data=False):
    if rel not in IMAGES:
        IMAGES[rel] = bpy.data.images.load(os.path.join(MOD, rel))
    return IMAGES[rel]


def nodes(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    return m, t, t.nodes.new("ShaderNodeOutputMaterial")


def surface(name, tex=None, col=(1, 1, 1), rough=0.85, metal=0.0, glow=None, tile=None):
    m, t, out = nodes(name)
    b = t.nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
    if tex:
        i = t.nodes.new("ShaderNodeTexImage")
        i.image = image(tex)
        mul = t.nodes.new("ShaderNodeMix")
        mul.data_type, mul.blend_type, mul.clamp_result = "RGBA", "MULTIPLY", False
        mul.inputs["Factor"].default_value = 1
        t.links.new(i.outputs["Color"], mul.inputs["A"])
        mul.inputs["B"].default_value = (*(c ** 2.2 for c in col), 1)
        last = mul.outputs["Result"]
        if tile:   # the ground tile New Horizons lays over the colour map
            uv, sc, j, k = t.nodes.new("ShaderNodeTexCoord"), t.nodes.new("ShaderNodeMapping"), t.nodes.new("ShaderNodeTexImage"), t.nodes.new("ShaderNodeMix")
            sc.inputs["Scale"].default_value = (*tile[1], 1)
            j.image = image(tile[0])
            k.data_type, k.blend_type, k.clamp_result = "RGBA", "MULTIPLY", False
            k.inputs["Factor"].default_value = 1
            t.links.new(uv.outputs["UV"], sc.inputs["Vector"])
            t.links.new(sc.outputs["Vector"], j.inputs["Vector"])
            t.links.new(last, k.inputs["A"])
            t.links.new(j.outputs["Color"], k.inputs["B"])
            last = k.outputs["Result"]
        t.links.new(last, b.inputs["Base Color"])
    else:
        b.inputs["Base Color"].default_value = (*(c ** 2.2 for c in col), 1)
    if glow:
        g = t.nodes.new("ShaderNodeTexImage")
        g.image = image(glow)
        t.links.new(g.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = 1.6
    t.links.new(b.outputs[0], out.inputs[0])
    return m


def material(slot):
    if slot not in MATS:
        d = DATA["materials"][slot]
        c = d["color"]
        if d["kind"] == "matt":
            MATS[slot] = surface(slot, d["texture"], c[:3], 1 - d["gloss"] * 0.8, d["metal"] * 0.6)
        else:
            m, t, out = nodes(slot)
            e = t.nodes.new("ShaderNodeEmission")
            e.inputs[0].default_value = (*(max(x, 0) ** 2.2 for x in c[:3]), 1)
            e.inputs[1].default_value = 1.25 if d["kind"] == "leuchten" else 0.8
            last = e
            if c[3] < 1:
                tr, mx = t.nodes.new("ShaderNodeBsdfTransparent"), t.nodes.new("ShaderNodeMixShader")
                mx.inputs[0].default_value = c[3]
                t.links.new(tr.outputs[0], mx.inputs[1])
                t.links.new(e.outputs[0], mx.inputs[2])
                last = mx
            t.links.new(last.outputs[0], out.inputs[0])
            MATS[slot] = m
    return MATS[slot]


def make_mesh(name, v, n, uv, faces):
    """Unity coordinates; faces {slot: (k, 3) corner indices}"""
    me = bpy.data.meshes.new(name)
    tri = np.concatenate(list(faces.values()))[:, ::-1]
    me.vertices.add(len(v))
    me.vertices.foreach_set("co", (v @ C.T).astype("f4").ravel())
    me.loops.add(tri.size)
    me.loops.foreach_set("vertex_index", tri.astype("i4").ravel())
    me.polygons.add(len(tri))
    me.polygons.foreach_set("loop_start", np.arange(0, tri.size, 3, dtype="i4"))
    me.polygons.foreach_set("material_index", np.repeat(np.arange(len(faces)), [len(f) for f in faces.values()]).astype("i4"))
    lay = me.uv_layers.new(name="UV")
    lay.data.foreach_set("uv", uv[tri.ravel()].astype("f4").ravel())
    me.update()
    me.validate(clean_customdata=False)
    if n is not None:
        me.normals_split_custom_set_from_vertices((n @ C.T).tolist())
    return me


def load(model):
    if model in MESHES:
        return MESHES[model]
    base = os.path.join(MOD, "assets/models", model)
    if model.startswith("welt_"):
        raw = open(base + ".netz", "rb").read()
        count, slots = np.frombuffer(raw, "<i4", 2, 4)
        o, arrays = 12, []
        for k in (3, 3, 2):
            arrays.append(np.frombuffer(raw[o:o + count * k * 4], "<f4").reshape(-1, k))
            o += count * k * 4
        faces = {}
        for _ in range(slots):
            ln = int(np.frombuffer(raw[o:o + 4], "<i4")[0])
            slot = raw[o + 4:o + 4 + ln].decode()
            o += 4 + ln
            size = int(np.frombuffer(raw[o:o + 4], "<i4")[0])
            faces[slot] = np.frombuffer(raw[o + 4:o + 4 + size * 4], "<i4").reshape(-1, 3)
            o += 4 + size * 4
        MESHES[model] = make_mesh(model, *arrays, faces), list(faces)
        return MESHES[model]
    v, vt, vn, corners, index, faces, slot = [], [], [], [], {}, {}, None
    for ln in open(base + ".obj", encoding="utf-8"):
        w = ln.split()
        if not w:
            continue
        if w[0] == "v":
            v.append((-float(w[1]), float(w[2]), float(w[3])))
        elif w[0] == "vt":
            vt.append((float(w[1]), float(w[2])))
        elif w[0] == "vn":
            vn.append((-float(w[1]), float(w[2]), float(w[3])))
        elif w[0] == "usemtl":
            slot = w[1]
        elif w[0] == "f":
            ids = []
            for q in w[1:]:
                if q not in index:
                    index[q] = len(corners)
                    corners.append([int(x) - 1 for x in q.split("/")])
                ids.append(index[q])
            for k in range(1, len(ids) - 1):
                faces.setdefault(slot, []).append((ids[0], ids[k + 1], ids[k]))
    c = np.array(corners)
    MESHES[model] = make_mesh(model, np.array(v)[c[:, 0]], np.array(vn)[c[:, 2]], np.array(vt)[c[:, 1]], {k: np.array(f) for k, f in faces.items()}), list(faces)
    return MESHES[model]


def rot(q):
    a, b, c, d = q["x"], q["y"], q["z"], q["w"]
    return np.array([[1 - 2 * (b * b + c * c), 2 * (a * b - c * d), 2 * (a * c + b * d)], [2 * (a * b + c * d), 1 - 2 * (a * a + c * c), 2 * (b * c - a * d)], [2 * (a * c - b * d), 2 * (b * c + a * d), 1 - 2 * (a * a + b * b)]])


def xyz(p):
    return np.array([p["x"], p["y"], p["z"]], float)


def heightmap(cfg, body):
    h = cfg["HeightMap"]
    img = image(h["heightMap"])
    img.colorspace_settings.name = "Non-Color"
    W, H = img.size
    px = np.array(img.pixels[:], "f4").reshape(H, W, -1)[..., 0]       # rows from the bottom, as the mapping wants them
    NX, NY = 640, 320
    u, v = np.meshgrid(np.linspace(0, 1, NX + 1), np.linspace(0, 1, NY + 1))
    lat, lon = v * math.pi, u * math.tau
    r = h["minHeight"] + (h["maxHeight"] - h["minHeight"]) * px[np.clip((v * H).astype(int), 0, H - 1), (u * W).astype(int) % W]
    P = np.stack([np.sin(lat) * np.cos(lon), -np.cos(lat), np.sin(lat) * np.sin(lon)], -1) * r[..., None]
    i = np.arange((NX + 1) * (NY + 1)).reshape(NY + 1, NX + 1)
    a, b, c, d = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel()
    me = make_mesh("boden", P.reshape(-1, 3), None, np.stack([u, v], -1).reshape(-1, 2), {"x": np.concatenate([np.stack([a, c, b], -1), np.stack([a, d, c], -1)])})
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    size = 0.5 * (h["minHeight"] + h["maxHeight"])
    tile = h.get("baseTile")
    me.materials.append(surface("boden", h["textureMap"], glow=h.get("emissionMap"), tile=(tile["textureTile"], (math.tau * size / tile["size"], math.pi * size / tile["size"])) if tile else None))
    bpy.context.collection.objects.link(bpy.data.objects.new("boden", me))


def ball(r, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=64, radius=r)
    ob = bpy.context.object
    bpy.ops.object.shade_smooth()
    ob.data.materials.append(mat)
    return ob


def setup(body):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    IMAGES.clear(), MATS.clear(), MESHES.clear()
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples, s.cycles.use_denoising, s.cycles.max_bounces, s.cycles.transparent_max_bounces = 20, True, 3, 12
    s.render.threads_mode, s.render.threads = "FIXED", 2
    s.render.film_transparent = True
    s.view_settings.view_transform = "Standard"
    s.world = bpy.data.worlds.new("w")
    s.world.use_nodes = True
    cfg = json.load(open(os.path.join(MOD, "planets", body.replace("ü", "ue") + ".json"), encoding="utf-8"))
    amb = cfg["AmbientLights"][0]
    k = amb["intensity"] * 0.5
    s.world.node_tree.nodes["Background"].inputs[0].default_value = (*(amb["tint"][c] / 255 for c in "rgb"), 1)
    s.world.node_tree.nodes["Background"].inputs[1].default_value = k
    if "HeightMap" in cfg:
        heightmap(cfg, body)
    if "Lava" in cfg:
        ball(cfg["Lava"]["size"], material("Lava"))
    if "Water" in cfg:
        ball(cfg["Water"]["size"] * (0.945 if "--ebbe" in REST else 1.0), material("Wasser"))
    clouds = cfg.get("Atmosphere", {}).get("clouds")
    if clouds:
        ob = ball(clouds["outerCloudRadius"], surface("wolken", clouds["texturePath"]))
        ob.rotation_euler[2] = math.pi
    missing = set()
    for q in DATA["props"]:
        if q["body"] != body:
            continue
        me, slots = load(q["model"])
        if not me.materials:
            for sl in slots:
                me.materials.append(material(sl))
        ob = bpy.data.objects.new(q["name"], me)
        bpy.context.collection.objects.link(ob)
        m = C @ rot(q["rotation"]) @ C.T * q.get("scale", 1.0)
        ob.matrix_world = Matrix.Translation(Vector(C @ xyz(q["position"]))) @ Matrix(m.tolist()).to_4x4()
        for i, sl in enumerate(slots):
            other = (q.get("slots") or {}).get(sl)
            if other:
                ob.material_slots[i].link = "OBJECT"
                ob.material_slots[i].material = material(other)
    # game props New Horizons copies: only their place is known, shown as small pink posts when looking for mistakes
    if "--marken" in REST:
        for kind, col in (("dialogue", (1, 0, 1)), ("translatorText", (0, 1, 1)), ("campfires", (1, 0.4, 0)), ("details", (0.6, 0, 1)), ("signals", (1, 1, 0))):
            for it in cfg["Props"].get(kind, []):
                if it["position"] != {"x": 0.0, "y": 0.0, "z": 0.0}:
                    b = ball(0.25, surface("marke_" + kind, None, col))
                    b.location = Vector(C @ xyz(it["position"]))
    for li in DATA["lights"]:
        if li["body"] == body:
            d = bpy.data.lights.new(li["name"], "POINT")
            d.energy, d.color, d.shadow_soft_size = li["intensity"] * li["range"] ** 2 * 0.9, tuple(li["color"].values()), 0.5
            d.use_shadow = False      # as in the game, LightShadows.None
            d.cycles.cast_shadow = False
            ob = bpy.data.objects.new(li["name"], d)
            ob.location = Vector(C @ xyz(li["position"]))
            bpy.context.collection.objects.link(ob)
    return cfg, missing


def aim(eye, look, up, fov, sun_dir=None):
    s = bpy.context.scene
    eye, look, up = (Vector(C @ np.array(a, float)) for a in (eye, look, up))
    f = (look - eye).normalized()
    r = f.cross(up).normalized()
    u = r.cross(f)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.angle, cam.data.clip_end, cam.data.clip_start = math.radians(fov), 5000, 0.05
    m = Matrix((r, u, -f)).transposed().to_4x4()
    m.translation = eye
    cam.matrix_world = m
    s.collection.objects.link(cam)
    s.camera = cam
    old = bpy.data.objects.get("sonne")
    if old:
        bpy.data.objects.remove(old)
    d = bpy.data.lights.new("sonne", "SUN")
    d.energy, d.angle, d.color = 3.4, 0.01, (1, 0.95, 0.86)
    ob = bpy.data.objects.new("sonne", d)
    # the sun stands behind the camera, up on the left
    way = (up * 0.75 - r * 0.55 - f * 0.5) if sun_dir is None else sun_dir
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = way.to_track_quat("Z", "Y")
    s.collection.objects.link(ob)


def render(name, w, h):
    s = bpy.context.scene
    s.render.resolution_x, s.render.resolution_y = w, h
    s.render.filepath = os.path.join(OUT, name + ".png")
    s.render.image_settings.color_mode = "RGBA"
    bpy.ops.render.render(write_still=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    shots = json.load(open(CAMS))
    for body in BODIES or sorted({c["body"] for c in shots}):
        cfg, _ = setup(body)
        if not ONLY or body in ONLY:
            pts = [np.linalg.norm(C @ np.array(o.matrix_world @ Vector(c))) for o in bpy.context.scene.objects if o.type == "MESH" for c in o.bound_box]
            R = max(pts) if "Kantstein" != body else 118
            R = min(R, {"Kringel": 172, "Kehrseite": 142, "Scherbenherz": 122, "Sausewind": 375}.get(body, R))
            la, lo = (math.radians(a) for a in VIEW.get(body, (22, 40)))
            d = np.array([math.cos(la) * math.cos(lo), math.sin(la), math.cos(la) * math.sin(lo)])
            aim(d * R / math.sin(math.radians(15)) * 1.02, (0, 0, 0), (0, 1, 0), 30)
            render(body, PX, PX)
        for c in shots:
            if c["body"] == body and (not ONLY or c["name"] in ONLY):
                aim(c["eye"], c["look"], c["up"], c["fov"])
                render(c["name"], PX, PX * 3 // 4)


main()
