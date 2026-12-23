# -*- coding: utf-8 -*-
"""
Renders the worlds of "Das Binäre Mysterium" exactly as placements.json puts them together: to look for mistakes, for the
ship log pictures and for the map icons. Run with Blender 4.2 LTS:

    blender -b -P tools/mysterium_vorschau.py -- path/to/Zeki.BinaeresMysterium cameras.json out_folder [body ...] [--nur shot,shot] [--px 640]

cameras.json comes from  python tools/mysterium_build.py --kameras cameras.json.  Every body also gets a view from
space (<body>.png, transparent background). --asche 210: the ash at this radius; --samples 12; --gas: with the fog of GasGiant.cs.
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mysterium_gas as mg  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:]
MOD, CAMS, OUT = (os.path.abspath(a) for a in ARGS[:3])
REST = ARGS[3:]
ONLY = REST[REST.index("--nur") + 1].split(",") if "--nur" in REST else None
ASH = float(REST[REST.index("--asche") + 1]) if "--asche" in REST else None
PX = int(REST[REST.index("--px") + 1]) if "--px" in REST else 640
BODIES = [a for k, a in enumerate(REST) if not a.startswith("--") and (k == 0 or not REST[k - 1].startswith("--") or REST[k - 1] == "--marken")]
C = np.array([[-1.0, 0, 0], [0, 0, -1], [0, 1, 0]])      # Unity -> Blender (mirrors)
DATA = json.load(open(os.path.join(MOD, "assets/models/placements.json"), encoding="utf-8"))
IMAGES, MATS, MESHES = {}, {}, {}

VIEW = {"Stumm": (34, 80), "Zank": (30, 45), "Schwermut": (14, 40)}
AGED = {"Bruch": (0.45, 0.42, 0.38), "Alt": (0.78, 0.74, 0.7), "Patina": (0.3, 0.42, 0.33), "Tot": (0.12, 0.14, 0.18)}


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
        end = next((a for a in AGED if slot.endswith(a) and slot not in DATA["materials"]), None)
        if end:     # what Zeki.Gemeinsam/Alterung.cs makes of the slot
            if end == "Tot":
                MATS[slot] = surface(slot, None, AGED[end], 0.5)
            else:
                b = DATA["materials"][slot[:-len(end)]]
                MATS[slot] = surface(slot, {"Bruch": "assets/textures/bruch.jpg", "Patina": "assets/textures/patina.jpg"}.get(end, b["texture"]), AGED["Alt"] if end == "Alt" else (1, 1, 1), 0.9)
            return MATS[slot]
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


def skin(model):
    """The dirt of Alterung.cs: walls, floors, cracks, verdigris as see-through layers"""
    key = model + ".alt"
    path = os.path.join(MOD, "assets/models", key)
    if key in MESHES or not os.path.exists(path):
        return MESHES.get(key)
    raw, o, layers = open(path, "rb").read(), 4, []
    for k in range(4):
        n, t = np.frombuffer(raw, "<i4", 2, o)
        o += 8
        P = np.frombuffer(raw, "<f4", 3 * n, o).reshape(-1, 3)
        U = np.frombuffer(raw, "<f4", 2 * n, o + 12 * n).reshape(-1, 2)
        A = np.frombuffer(raw, "u1", n, o + 20 * n) / 255
        T = np.frombuffer(raw, "<i4", t, o + 21 * n).reshape(-1, 3)
        o += 21 * n + 4 * t
        if not n:
            continue
        me = make_mesh(f"haut{k}", P, None, U, {"x": T})
        c = me.color_attributes.new("a", "FLOAT_COLOR", "POINT")
        c.data.foreach_set("color", np.repeat(A[:, None], 4, 1).astype("f4").ravel())
        name = f"haut{k}"
        if name not in MATS:
            m, nt, out = nodes(name)
            mx, tr, di, at = (nt.nodes.new("ShaderNode" + x) for x in ("MixShader", "BsdfTransparent", "BsdfDiffuse", "Attribute"))
            di.inputs[0].default_value = (0.03, 0.025, 0.02, 1) if k < 3 else (0.09, 0.2, 0.14, 1)
            at.attribute_name = "a"
            last = at.outputs["Fac"]
            if k != 2:
                im, mu = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeMath")
                im.image = image("assets/textures/schmutz_%s.png" % ("wand", "boden", "", "boden")[k])
                im.image.colorspace_settings.name = "Non-Color"
                mu.operation = "MULTIPLY"
                nt.links.new(im.outputs[0], mu.inputs[0])
                nt.links.new(last, mu.inputs[1])
                last = mu.outputs[0]
            nt.links.new(last, mx.inputs[0])
            nt.links.new(tr.outputs[0], mx.inputs[1])
            nt.links.new(di.outputs[0], mx.inputs[2])
            nt.links.new(mx.outputs[0], out.inputs[0])
            MATS[name] = m
        me.materials.append(MATS[name])
        layers.append(me)
    MESHES[key] = layers
    return layers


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


def place(props, body):
    for q in props:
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
        for layer in skin(q["model"]) or ():
            sk = bpy.data.objects.new("haut", layer)
            sk.matrix_world = ob.matrix_world
            bpy.context.collection.objects.link(sk)
        for i, sl in enumerate(slots):
            other = (q.get("slots") or {}).get(sl)
            if other:
                ob.material_slots[i].link = "OBJECT"
                ob.material_slots[i].material = material(other)


def gas_part(name, P, uv, faces, colors, alphas, picture):
    """An unlit see-through part as Sprites/Default draws it: picture * colour, picture alpha * alpha. Colours per point."""
    key = "gas" + str(picture)
    if key not in MATS:
        m, t, out = nodes(key)
        mx, tr, em, at = (t.nodes.new("ShaderNode" + x) for x in ("MixShader", "BsdfTransparent", "Emission", "Attribute"))
        at.attribute_name = "c"
        col, al = at.outputs["Color"], at.outputs["Alpha"]
        if picture:
            im, mc, ma = t.nodes.new("ShaderNodeTexImage"), t.nodes.new("ShaderNodeVectorMath"), t.nodes.new("ShaderNodeMath")
            im.image = image(picture)
            im.image.alpha_mode = "CHANNEL_PACKED"
            mc.operation = ma.operation = "MULTIPLY"
            t.links.new(im.outputs[0], mc.inputs[0])
            t.links.new(col, mc.inputs[1])
            t.links.new(im.outputs[1], ma.inputs[0])
            t.links.new(al, ma.inputs[1])
            col, al = mc.outputs[0], ma.outputs[0]
        t.links.new(col, em.inputs[0])
        t.links.new(al, mx.inputs[0])
        t.links.new(tr.outputs[0], mx.inputs[1])
        t.links.new(em.outputs[0], mx.inputs[2])
        t.links.new(mx.outputs[0], out.inputs[0])
        MATS[key] = m
    me = make_mesh(name, P, None, uv, {"x": faces})
    c = me.color_attributes.new("c", "FLOAT_COLOR", "POINT")
    c.data.foreach_set("color", np.concatenate([np.broadcast_to(np.maximum(colors, 0) ** 2.2, (len(P), 3)), np.broadcast_to(np.reshape(alphas, (-1, 1)), (len(P), 1))], 1).astype("f4").ravel())
    me.materials.append(MATS[key])
    ob = bpy.data.objects.new("gas_" + name, me)
    ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False
    bpy.context.collection.objects.link(ob)


def gas(eye, sun):
    """The fog of GasGiant.cs for a camera at this point (Unity coordinates, sun: direction)."""
    for ob in [o for o in bpy.data.objects if o.name.startswith("gas_")]:
        bpy.data.objects.remove(ob)
    g, rng = mg.GAS, np.random.default_rng(281)
    eye, R = np.array(eye, float), g["cloud"]
    r = np.linalg.norm(eye)
    NX, NY = 48, 24
    u, v = np.meshgrid(np.linspace(0, 1, NX + 1), np.linspace(0, 1, NY + 1))
    D = np.stack([np.sin(v * math.pi) * np.cos(u * math.tau), -np.cos(v * math.pi), np.sin(v * math.pi) * np.sin(u * math.tau)], -1).reshape(-1, 3)
    i = np.arange((NX + 1) * (NY + 1)).reshape(NY + 1, NX + 1)
    a, b, c, d = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel()
    F = np.concatenate([np.stack([a, d, b], -1), np.stack([b, d, c], -1)])
    uv = np.stack([u, v], -1).reshape(-1, 2)
    pole = mg.smooth(0.02, 0.3, np.sin(uv[:, 1] * math.pi))
    radii = mg.shells()
    above = next((k for k, x in enumerate(radii) if x > r), len(radii))
    for k, x in enumerate(radii):
        q = rng.normal(size=4)
        turn = rot(dict(zip("xyzw", q / np.linalg.norm(q))))
        if r < R + 150 and above - 11 <= k < above + 11:
            step = radii[k + 1] - x if k + 1 < len(radii) else x - radii[k - 1]
            tiles = max(2, round(math.tau * x / g["tile"]))
            gas_part(f"schicht{k}", D @ turn.T * x, uv * [tiles, max(1, round(tiles / 2))], F, mg.tone(x) * mg.under_sun(x, eye @ sun / r), mg.shell_alpha(step, mg.sight(x), x - r) * pole, g["gasTexture"])
    if r > R - 400:
        for h in g["haze"]:
            t = rng.random() * math.tau
            n = D @ np.array([[math.cos(t), 0, math.sin(t)], [0, 1, 0], [-math.sin(t), 0, math.cos(t)]]).T
            ray = eye - n * (R + h)
            ray /= np.linalg.norm(ray, axis=1, keepdims=True)
            al = g["hazeStrength"] * math.exp(-h / g["hazeScale"]) * float(mg.smooth(0, 220, abs(r - R - h)))
            gas_part(f"dunst{h:.0f}", n * (R + h), uv, F, mg.tone(R) * mg.day(n @ sun)[:, None], al * mg.limb((n * ray).sum(1)), g["hazeTexture"])
        k = g["rimStrength"] * float(mg.smooth(R * 1.06, R * 1.3, r))
        if k > 0.001:
            ax = eye / r
            side = np.cross(ax, [0, 1, 0])
            side /= np.linalg.norm(side)
            up = np.cross(ax, side)
            end = min(g["rimEnd"], 0.96 * r / R)
            q = np.linspace(0, math.tau, 97)
            n = np.cos(q)[:, None] * side + np.sin(q)[:, None] * up
            P, col, al = [], [], []
            for b in np.sin(np.radians(np.linspace(30, 90, 20))):
                way = math.sqrt(r * r - (b * R) ** 2) - math.sqrt((R + 40) ** 2 - (b * R) ** 2)
                p = ax * (r - way * math.sqrt(1 - (b * R / r) ** 2)) + n * way * b * R / r
                P.append(p), col.append(mg.day(p @ sun / np.linalg.norm(p, axis=1))), al.append(np.full(97, k * mg.rim_front(b)))
            for b in np.linspace(1, end, 13):
                P.append(n * b * R / math.sqrt(1 - (b * R / r) ** 2)), col.append(mg.day(n @ sun)), al.append(np.full(97, k * mg.rim(b, end)))
            i = np.arange(97 * 33).reshape(33, 97)
            a, b, c, d = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel()
            gas_part("rand", np.concatenate(P), np.zeros((97 * 33, 2)), np.concatenate([np.stack([a, b, c], -1), np.stack([a, c, d], -1)]),
                     mg.tone(R) * 1.15 * np.concatenate(col)[:, None], np.concatenate(al), None)

    def cards(name, centres, sizes, turns, colors, alphas, picture):
        cam = bpy.context.scene.camera.matrix_world.to_3x3()
        right, up = (C.T @ np.array(cam.col[j]) for j in (0, 1))
        A = (right * np.cos(turns)[:, None] + up * np.sin(turns)[:, None]) * sizes[:, None]
        B = (up * np.cos(turns)[:, None] - right * np.sin(turns)[:, None]) * sizes[:, None] * (0.7 if name == "schwaden" else 1)
        P = np.stack([centres - A - B, centres + A - B, centres + A + B, centres - A + B], 1).reshape(-1, 3)
        k = np.arange(len(centres))[:, None] * 4
        gas_part(name, P, np.tile([[0.0, 0], [1, 0], [1, 1], [0, 1]], (len(centres), 1)), np.concatenate([k + [0, 2, 1], k + [0, 3, 2]]), np.repeat(colors, 4, 0), np.repeat(alphas, 4), picture)

    if r < R + 900:
        n, box = g["wisps"], g["wispBox"]
        q = (rng.random((n, 3)) * box - eye + box / 2) % box - box / 2
        force = g["wispStrength"] * (0.55 + 0.45 * float(mg.smooth(g["core"], g["core"] * 2.5, r))) * (1 - float(mg.smooth(R + 350, R + 900, r)))
        cards("schwaden", eye + q, 45 + 60 * rng.random(n), np.arange(n) * 2.4, mg.tone(r) * 1.3 * mg.under_sun(r, eye @ sun / r) * (0.8 + 0.4 * (np.arange(n) % 5)[:, None] / 4), force * mg.wisp_fade(np.linalg.norm(q, axis=1), box), g["wispTexture"])
    buoys = [p for p in DATA["props"] if p["model"] == "boje"]
    q = np.array([xyz(p["position"]) + rot(p["rotation"]) @ [0, 3.55 * p["scale"], 0] for p in buoys])
    dist = np.linalg.norm(q - eye, axis=1)
    size, al = 9 + 36 * mg.smooth(20, 260, dist), np.exp(-dist / g["lampSight"]) * 0.75
    if r > R:
        size[0], al[0] = max(60, dist[0] * 0.022), 1.0
    near = dist < 40000
    cards("lampen", q[near], size[near], np.zeros(int(near.sum())), np.tile([0.66, 0.84, 1.0], (int(near.sum()), 1)), al[near], g["lampTexture"])


def setup(body):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    IMAGES.clear(), MATS.clear(), MESHES.clear()
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples, s.cycles.use_denoising, s.cycles.max_bounces, s.cycles.transparent_max_bounces = int(REST[REST.index("--samples") + 1]) if "--samples" in REST else 16, True, 2, 96 if "--gas" in REST else 16
    s.render.threads_mode, s.render.threads = "FIXED", 2
    s.render.film_transparent = True
    s.view_settings.view_transform = "Standard"
    s.world = bpy.data.worlds.new("w")
    s.world.use_nodes = True
    cfg = json.load(open(os.path.join(MOD, "planets", body + ".json"), encoding="utf-8"))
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
    if ASH and "Sand" in cfg:
        ball(ASH, surface("sand", "assets/textures/asche.jpg", (1, 1, 1)))
    if clouds:
        ob = ball(clouds["outerCloudRadius"], surface("wolken", clouds["texturePath"]))
        ob.rotation_euler[2] = math.pi
        ob.name = "wolken"
    place(DATA["props"], body)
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
    return cfg


def aim(eye, look, up, fov, sun_dir=None):
    s = bpy.context.scene
    eye, look, up = (Vector(C @ np.array(a, float)) for a in (eye, look, up))
    f = (look - eye).normalized()
    r = f.cross(up).normalized()
    u = r.cross(f)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.angle, cam.data.clip_end, cam.data.clip_start = math.radians(fov), 90000, 0.05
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
        cfg = setup(body)
        if not ONLY or body in ONLY:
            pts = [np.linalg.norm(C @ np.array(o.matrix_world @ Vector(c))) for o in bpy.context.scene.objects if o.type == "MESH" for c in o.bound_box]
            R = max(pts)
            la, lo = (math.radians(a) for a in VIEW.get(body, (22, 40)))
            d = np.array([math.cos(la) * math.cos(lo), math.sin(la), math.cos(la) * math.sin(lo)])
            aim(d * R / math.sin(math.radians(15)) * 1.02, (0, 0, 0), (0, 1, 0), 30)
            render(body, PX, PX)
        if "wolken" in bpy.data.objects and "--gas" not in REST:        # the shots below are deep inside them
            bpy.data.objects.remove(bpy.data.objects["wolken"])
        for c in shots:
            if c["body"] == body and (not ONLY or c["name"] in ONLY):
                before = set(bpy.data.objects)
                place(c.get("props", []), body)
                aim(c["eye"], c["look"], c["up"], c["fov"], Vector(C @ np.array(c["sun"], float)) if "sun" in c else None)
                if "--gas" in REST:
                    deep = np.linalg.norm(c["eye"]) < mg.CLOUD
                    if "wolken" in bpy.data.objects:
                        bpy.data.objects["wolken"].hide_render = deep
                    bpy.data.objects["sonne"].hide_render = deep     # New Horizons puts the sun out under the clouds
                    bpy.context.scene.render.film_transparent = False
                    # black space: the surrounding light is there for the ground only
                    for ob in bpy.data.objects:
                        if ob.name.startswith("wolken"):
                            ob.visible_diffuse = False
                    bpy.context.scene.world.node_tree.nodes["Background"].inputs[1].default_value = cfg["AmbientLights"][0]["intensity"] * 0.5 if deep else 0.02
                    gas(c["eye"], np.array(c.get("sun", [0, 1, 0]), float) / np.linalg.norm(c.get("sun", [0, 1, 0])))
                render(c["name"], PX, PX * 3 // 4)
                for ob in set(bpy.data.objects) - before - {bpy.data.objects.get("sonne"), bpy.data.objects.get("cam")}:
                    bpy.data.objects.remove(ob)


main()
