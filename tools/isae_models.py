# -*- coding: utf-8 -*-
"""
Blender models of "Die Aussendungseinheit" (Zeki.ISAE). Run with Blender 4.2 LTS:

    blender -b -P tools/isae_models.py -- path/to/Zeki.ISAE [path/to/previews]
    blender -b -P tools/isae_models.py -- path/to/Zeki.ISAE --nur modul_start,sonde     only these models; several runs side by side
    blender -b -P tools/isae_models.py -- path/to/Zeki.ISAE [previews] --bilder         only the pictures and the .blend, from the exported models
                                                                            (with --bild KERN,START only those pictures)

The centrepiece is built here: a huge, menacing descendant of the Orbital Probe Cannon in the style of the
Nomai Vessel - an armoured core whose plates glow at the seams, a 1.2 km railgun of three serrated rails
around a glowing core beam, spiked accelerator rings, pincer claws at the muzzle and swept tail blades.
Inside the core sits a walkable chamber. The three walkable side modules are built in tools/isae_module.py. The
emitter frame of the focus cannons is modelled; the gravity cannon inside it is the game's own.

Everything small that exists in the game (projection pools, computers, recorders, crystals, the Vessel interface, the Nomai
probe, lamps, archways) is NOT modelled; New Horizons copies those into the spots this script exports.

Outputs
  * <mod>/assets/models/*.netz (+.alt)    - the DLL loads them at runtime (Models.cs), also on the title screen;
                                            the *.obj beside them are only for the checks and are not shipped
  * <mod>/assets/models/anchors.json      - spots on the models (Unity coordinates) for isae_build.py
  * <mod>/planets/assets/shiplog/...       - ship log photos and the map sprite, rendered with Cycles
  * Zeki.ISAE.Source/blender/ISAE.blend   - the editable scene
  * previews (optional second argument)

Coordinates: Blender is Z-up and right-handed, Unity is Y-up and left-handed. A Blender point (x, y, z)
ends up at Unity (-x, z, -y): the OBJ export (forward -Z, up Y) plus the x-mirror in the DLL's loader.
The cannon fires along Blender +Z = Unity +y; the DLL turns that axis towards the sun. 1 unit = 1 metre.

Material names are the contract with the DLL: VesselHuelle, VesselKupfer, VesselDunkel (opaque, taken from
the Vessel in game), VesselGlut (red-orange glow) and VesselLeuchten (blue glow).
"""
import json
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import netz  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ARGS = ARGS[:next((i for i, a in enumerate(ARGS) if a.startswith("--")), len(ARGS))]
MOD = os.path.abspath(ARGS[0] if ARGS else os.path.join(os.path.dirname(__file__), "..", "Zeki.ISAE"))
PREVIEWS = os.path.abspath(ARGS[1]) if len(ARGS) > 1 else None
OUT = os.path.join(MOD, "assets", "models")
SHIPLOG = os.path.join(MOD, "planets", "assets", "shiplog")
BLEND = os.path.join(os.path.dirname(MOD), "Zeki.ISAE.Source", "blender", "ISAE.blend")

TAU = math.tau
ANCHORS = {}

# ------------------------------------------------------------------------------------------ dimensions
HUB_R = 70.0                       # armoured core
RAIL_AZ = (90.0, 210.0, 330.0)     # the three rails
ARM_AZ = (30.0, 150.0, 270.0)      # arms to the three modules (between the rails)
RAIL_START, RAIL_END = 40.0, 700.0
LENS_Z = 770.0                     # the focus lens between the claws
MUZZLE_Z = 960.0
TAIL_Z = -300.0
ARM_END = 150.0                    # radius where a module is mounted
RINGS_Z = (140, 230, 320, 410, 500, 590)
CHAMBER_R, CHAMBER_FLOOR = 34.0, -14.0
TUNNEL_AZ, TUNNEL_Z = 90.0, -7.5          # tunnel floor flush with the chamber floor
FOCUS_RADIUS, FOCUS_Z = 420.0, 300.0
MODULES = (("kontrolle", "Kontrollmodul", 30.0), ("start", "Startmodul", 150.0), ("navigation", "Navigationsmodul", 270.0))
FOCUS = (("A", "Alpha", 0.0), ("B", "Beta", 120.0), ("C", "Gamma", 240.0))
PROBE_Z = 795.0                    # the interstellar probe waits in a cradle between the claws, in front of the lens
PULS_AT = (13.5, 340.0)            # Pulskern on the chamber floor (radius, azimuth)
KEIM_PLATFORM = (0.0, -60.0, -10.0)  # research platform in the seed dimension (the heart floats at the origin)
KEIM_PYLONS = (60.0, 120.0, 300.0)    # the pylons of the platform carry the arms of the heart frame
KEIM_PYLON_H = 9.5

# ------------------------------------------------------------------------------------------ helpers
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def material(name, color, metallic=0.0, rough=0.5, emission=None, strength=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough
    if emission:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1)
        bsdf.inputs["Emission Strength"].default_value = strength
    m.diffuse_color = (*color, 1)
    return m


def glass(name, color):
    m = material(name, color, 0.0, 0.05)
    m.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.16
    return m


def materials():
    # preview colours close to the Vessel; in game the DLL uses the Vessel's own materials for the opaque ones
    return {
        "hull": material("VesselHuelle", (0.46, 0.36, 0.28), 0.5, 0.45),
        "copper": material("VesselKupfer", (0.72, 0.43, 0.22), 0.8, 0.35),
        "dark": material("VesselDunkel", (0.10, 0.09, 0.10), 0.4, 0.6),
        "glow": material("VesselLeuchten", (0.5, 0.82, 1.0), 0.0, 0.3, (0.4, 0.78, 1.0), 7.0),
        "nomai_glow": material("VesselLeuchten", (0.5, 0.82, 1.0), 0.0, 0.3, (0.4, 0.78, 1.0), 7.0),
        "ember": material("VesselGlut", (1.0, 0.35, 0.12), 0.0, 0.3, (1.0, 0.28, 0.06), 9.0),
        # bramble: bark of the Dark Bramble vines in game, and the pale green light of a seed
        "glass": glass("VesselGlas", (0.75, 0.9, 1.0)),
        "scratch": material("VesselSprung", (0.9, 0.95, 1.0), 0.0, 0.5),
        "wood": material("Duerrholz", (0.23, 0.18, 0.14), 0.0, 0.9),
        "bark": material("Dornranke", (0.075, 0.07, 0.045), 0.0, 0.9),
        "seed": material("Keimlicht", (0.7, 1.0, 0.75), 0.0, 0.3, (0.55, 1.0, 0.6), 8.0),
    }


def reload(key, M):
    """An exported model back as an object with the materials of this script (for the pictures)."""
    bpy.ops.wm.obj_import(filepath=os.path.join(OUT, key + ".obj"), forward_axis="NEGATIVE_Z", up_axis="Y")
    ob = bpy.context.view_layer.objects.active
    ob.name = ob.data.name = key
    select(ob)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    # the backs tools/wand_check.py has added lie exactly on their fronts: the game draws one of the two, Cycles stumbles. The added one
    # is the side somebody sees
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    seen, twins = {}, []
    for f in bm.faces:
        spot = frozenset(tuple(round(c, 3) for c in v.co) for v in f.verts)
        if spot in seen:
            twins.append(seen[spot])
        seen[spot] = f
    bmesh.ops.delete(bm, geom=twins, context="FACES")
    bm.to_mesh(ob.data)
    bm.free()
    known = {m.name.split(".")[0]: m for m in M.values()}
    for slot in ob.material_slots:
        name = slot.material.name.split(".")[0]
        kind = next((k for k in ("Bruch", "Patina", "Tot", "Alt") if name.endswith(k)), "")
        slot.material = known.get(name) or _alter_mat(name[:len(name) - len(kind)], kind)
    return ob


def link(name, bm, mat, smooth=True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(mat)
    for p in ob.data.polygons:
        p.use_smooth = smooth
    return ob


def cylinder(name, r1, r2, z0, z1, mat, seg=32, at=(0, 0, 0), cap=True, matrix=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=cap, segments=seg, radius1=r1, radius2=r2, depth=z1 - z0,
                          matrix=Matrix.Translation((at[0], at[1], at[2] + (z0 + z1) / 2)))
    if matrix is not None:
        bmesh.ops.transform(bm, matrix=matrix, verts=bm.verts)
    return link(name, bm, mat)


def torus(name, R, r, z, mat, seg=64, ring=12, matrix=None):
    bm = bmesh.new()
    rings = []
    for i in range(seg):
        a = TAU * i / seg
        c, s = math.cos(a), math.sin(a)
        rings.append([bm.verts.new(((R + r * math.cos(b)) * c, (R + r * math.cos(b)) * s, z + r * math.sin(b)))
                      for b in (TAU * j / ring for j in range(ring))])
    for i in range(seg):
        A, B = rings[i], rings[(i + 1) % seg]
        for j in range(ring):
            bm.faces.new((A[j], B[j], B[(j + 1) % ring], A[(j + 1) % ring]))
    if matrix is not None:
        bmesh.ops.transform(bm, matrix=matrix, verts=bm.verts)
    return link(name, bm, mat)


def sphere(name, r, at, mat, scale=(1, 1, 1), seg=32, rings=16, keep=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
    bmesh.ops.scale(bm, vec=scale, verts=bm.verts)
    if keep is not None:
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if not keep(f.calc_center_median())], context="FACES")
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bmesh.ops.translate(bm, vec=at, verts=bm.verts)
    return link(name, bm, mat)


def box(name, size, at, mat, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    m = Matrix.Translation(at) @ (Matrix.Rotation(rot[2], 4, "Z") @ Matrix.Rotation(rot[1], 4, "Y") @ Matrix.Rotation(rot[0], 4, "X"))
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return link(name, bm, mat, smooth=False)


def tube(name, points, radius, mat, res=10, bevel=4):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = bevel
    cu.resolution_u = res
    cu.use_fill_caps = True
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(points) - 1)
    for bp, p in zip(sp.bezier_points, points):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = "AUTO"
    ob = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(ob)
    select(ob)
    bpy.ops.object.convert(target="MESH")
    ob = bpy.context.view_layer.objects.active
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def fin(name, profile, thickness, azimuth, mat):
    """A flat blade: profile is a list of (radius, z) points, extruded around the azimuth direction."""
    bm = bmesh.new()
    a = math.radians(azimuth)
    d, s = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
    front = [bm.verts.new(d * r + Vector((0, 0, z)) + s * thickness / 2) for r, z in profile]
    back = [bm.verts.new(d * r + Vector((0, 0, z)) - s * thickness / 2) for r, z in profile]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    n = len(profile)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[j], front[i], back[i], back[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link(name, bm, mat, smooth=False)


def select(ob):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


def modifier(ob, kind, **settings):
    select(ob)
    m = ob.modifiers.new(kind.lower(), kind)
    for k, v in settings.items():
        setattr(m, k, v)
    bpy.ops.object.modifier_apply(modifier=m.name)


def cut(ob, cutters):
    for c in cutters:
        modifier(ob, "BOOLEAN", object=c, operation="DIFFERENCE", solver="EXACT")
        bpy.data.objects.remove(c, do_unlink=True)


# settings of the wear pass; None: models stay new. In space nothing falls to the ground.
_WHOLE = {"strength": 0.5, "breaks": 0.0}      # what turns, floats or belongs to a riddle stays whole
ALTER, ALTER_FOR = {"strength": 0.9}, {**{n: _WHOLE for n in ("Laufringe", "Kernringe", "Pulsglut", "Samenkern", "Sternkarte", "Sonde", "Pulskern", "Herzringe")},
                                       **{n: {"strength": 0.9, "rubble": True} for n in ("Modul_Kontrolle", "Modul_Navigation", "Modul_Start", "Kernkammer")}}


def join(name, objs, uv_size=6.0):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = ob.data.name = name
    # world-scaled box mapping, so the tiling textures of the game's Vessel materials keep a sensible size
    # boolean cuts (portals, portholes) leave tiny slivers whose normals can flip
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.dissolve_degenerate(threshold=0.004)
    bpy.ops.object.mode_set(mode="OBJECT")
    panel_pass(ob, max_edge=16.0, depth_cap=12.0 if name in ("Hauptkanone", "Laufringe") else 1.5)   # hull plating (nomai_kit)
    if ALTER is not None:
        altern(ob, **{**ALTER, **ALTER_FOR.get(name, {})})   # wear and tear (nomai_alter)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.cube_project(cube_size=uv_size, scale_to_bounds=False)
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    return ob


def polar(r, a_deg, z=0.0):
    a = math.radians(a_deg)
    return Vector((r * math.cos(a), r * math.sin(a), z))


def unity(p):
    return {"x": round(-p[0], 3), "y": round(p[2], 3), "z": round(-p[1], 3)}


def unity_dir(d):
    return {"x": round(-d[0], 4), "y": round(d[2], 4), "z": round(-d[1], 4)}


def yaw_to(p, target):
    """Unity yaw (degrees around +y) that turns a prop's +z from p towards target (Blender points)."""
    dx, dz = -(target[0] - p[0]), -(target[1] - p[1])
    return round(math.degrees(math.atan2(dx, dz)) % 360, 1)


def anchor(group, name, p, face=None, normal=None, **extra):
    a = {"position": unity(p)}
    if face is not None:
        a["yaw"] = yaw_to(p, face)
    if normal is not None:
        a["normal"] = unity_dir(normal)
    a.update(extra)
    ANCHORS.setdefault(group, {})[name] = a


def link_multi(name, bm, mats):
    """Mesh with several materials; faces carry their material_index."""
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    for m in mats:
        ob.data.materials.append(m)
    return ob


def cone_along(name, base, direction, length, r1, r2, mat, seg=16):
    """A cone from base along direction (spikes)."""
    d = Vector(direction).normalized()
    rot = Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()
    return cylinder(name, r1, r2, 0, length, mat, seg, matrix=Matrix.Translation(base) @ rot)


def prism(name, profile, zs, az, mats, inner_mat=None, outer_mat=None):
    """Extrude a cross-section (radial, tangential) along z at the given azimuth - used for the rails."""
    a = math.radians(az)
    d, s = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
    bm = bmesh.new()
    loops = [[bm.verts.new(d * r + s * t + Vector((0, 0, z))) for r, t in profile] for z in zs]
    n = len(profile)
    for i in range(len(zs) - 1):
        for j in range(n):
            f = bm.faces.new((loops[i][j], loops[i][(j + 1) % n], loops[i + 1][(j + 1) % n], loops[i + 1][j]))
            f.material_index = inner_mat if (j == 0 and inner_mat is not None) else (outer_mat if (j == 3 and outer_mat is not None) else 0)
    bm.faces.new(list(reversed(loops[0])))
    bm.faces.new(loops[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link_multi(name, bm, mats)


# the Nomai building kit (doorways, huts, decks, railings, pillars, orb tracks)
_KIT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "nomai_kit.py")
with open(_KIT, encoding="utf-8") as _kf:
    exec(compile(_kf.read(), _KIT, "exec"))  # noqa: S102

# 281,000 years of wear and tear (called by join)
_ALTER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "nomai_alter.py")
with open(_ALTER, encoding="utf-8") as _kf:
    exec(compile(_kf.read(), _ALTER, "exec"))  # noqa: S102

# real damage: holes, snapped columns and what fell out of them (called by the models that are ruins)
_RUINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "nomai_ruine.py")
with open(_RUINE, encoding="utf-8") as _kf:
    exec(compile(_kf.read(), _RUINE, "exec"))  # noqa: S102


# ------------------------------------------------------------------------------------------ the cannon
_MODULE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "isae_module.py")
exec(compile(open(_MODULE, encoding="utf-8").read(), _MODULE, "exec"), globals())


def hub(M):
    """The core of the cannon in the style of the Orbital Probe Cannon: a smooth Nomai hull of revolution with
    stepped bands, copper ribs and a blue seam light at the equator; the tunnel hatch is cut through it."""
    prof = [(0.0, -HUB_R - 4), (18, -HUB_R - 2), (36, -64), (52, -52), (63, -36), (68.5, -20), (HUB_R, -6), (HUB_R, 6),
            (68.5, 20), (63, 36), (54, 50), (42, 60), (28, 67), (14, 71), (0.0, 72)]
    shell = lathe("hub", prof, M["hull"], 72)
    door_dir = polar(1, TUNNEL_AZ)
    rot = Matrix.Rotation(math.radians(TUNNEL_AZ), 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y")
    cut(shell, [cylinder("hub_luke", 7.3, 7.3, -6, 12, M["hull"], 32, matrix=Matrix.Translation(door_dir * (HUB_R - 6) + Vector((0, 0, TUNNEL_Z))) @ rot)])
    parts = [shell]
    # stepped bands: a copper torus on every step of the profile, blue light in the equator seam
    for z, r in ((-36, 63.2), (-20, 68.7), (20, 68.7), (36, 63.2), (50, 54.2)):
        parts.append(torus(f"hub_band{z}", r + 0.6, 1.1, z, M["copper"], 96, 8))
    parts.append(torus("hub_naht_oben", HUB_R + 0.4, 0.8, 6, M["copper"], 120, 8))
    parts.append(torus("hub_naht_unten", HUB_R + 0.4, 0.8, -6, M["copper"], 120, 8))
    parts.append(torus("hub_licht", HUB_R + 0.2, 0.55, 0, M["glow"], 120, 6))
    # meridian ribs between the arms and rails, leaving the hatch free
    for k in range(12):
        az = k * 30 + 15
        if abs((az - TUNNEL_AZ + 180) % 360 - 180) < 16:
            continue
        pts = [polar(r + 0.7, az, z) for r, z in prof[2:-2]]
        parts.append(tube(f"hub_rippe{k}", pts, 0.9, M["copper"], res=3, bevel=1))
    # the hatch: a copper ring with a light, in a pointed Nomai surround
    hatch = door_dir * (HUB_R + 0.6) + Vector((0, 0, TUNNEL_Z))
    m = Matrix.Translation(hatch) @ rot
    parts.append(torus("luke_ring", 8.4, 1.1, 0, M["copper"], 48, 8, matrix=m))
    parts.append(torus("luke_licht", 9.8, 0.35, 0, M["glow"], 48, 6, matrix=m))
    F = frame_at(door_dir * (HUB_R - 1.8) + Vector((0, 0, TUNNEL_Z - 11.5)), door_dir)
    frame, _ = portal("luke_portal", F, M, w=22.0, h=21.0, y0=-1.2, y1=2.8, rim=1.8, glow="glow")
    parts += frame
    # the collar the barrel rises from
    parts.append(lathe("hals", [(44, 56), (40, 62), (34, 62), (30, 70), (24, 70), (21, 84), (17, 92), (15.5, 100), (0, 100)], M["hull"], 72, smooth=False))
    parts.append(torus("hals_band", 34.6, 1.0, 62.5, M["copper"], 96, 8))
    parts.append(torus("hals_band2", 24.4, 0.9, 70.5, M["copper"], 96, 8))
    parts.append(torus("hals_licht", 17.6, 0.5, 91, M["glow"], 72, 6))
    return parts


def barrel(M):
    """The barrel: the glowing beam inside three rounded Nomai rails with copper crests, held together by banded
    clamps between the accelerator rings."""
    parts = [cylinder("beam", 7.0, 6.0, 20, LENS_Z - 10, M["ember"], 32)]
    rail = [(13, -3.2), (13, 3.2), (19, 5.6), (28, 5.0), (34, 2.6), (35.2, 0.0), (34, -2.6), (28, -5.0), (19, -5.6)]
    crest = [(34.6, -1.3), (34.6, 1.3), (37.0, 1.0), (37.0, -1.0)]
    clamps = [(RINGS_Z[i] + RINGS_Z[i + 1]) / 2 for i in range(len(RINGS_Z) - 1)] + [95, RINGS_Z[-1] + 55]
    for k, az in enumerate(RAIL_AZ):
        parts.append(prism(f"rail{k}", rail, [RAIL_START, 200, 400, 600, RAIL_END], az, [M["hull"]]))
        parts.append(prism(f"rail_kamm{k}", crest, [RAIL_START + 6, RAIL_END - 4], az, [M["copper"]]))
        # small blue lights along the inner edge, as on the probe cannon's barrel
        for i, z in enumerate(range(120, int(RAIL_END) - 30, 90)):
            parts.append(sphere(f"rail_licht{k}_{i}", 1.2, polar(12.6, az, z), M["glow"], scale=(1, 1, 2.2), seg=10, rings=6))
    for i, z in enumerate(clamps):
        parts.append(lathe(f"klammer{i}", [(14.5, z - 4), (39.0, z - 3.2), (40.2, z), (39.0, z + 3.2), (14.5, z + 4)], M["hull"], 72, closed=True,
                           smooth=False))
        parts.append(torus(f"klammer_band{i}", 40.4, 0.8, z, M["copper"], 96, 6))
        parts.append(torus(f"beam_ring{i}", 7.8, 0.7, z, M["copper"], 32, 6))
        for k, az in enumerate(RAIL_AZ):        # the clamp holds the ring that keeps the beam together
            parts.append(tube(f"beam_halter{i}_{k}", [polar(8.0, az + 60, z), polar(16, az + 60, z)], 0.45, M["copper"], res=1, bevel=2))
    return parts


def muzzle(M):
    """The muzzle: three curved Nomai petals with copper edges hold the focus lens and the probe's cradle."""
    parts = []
    petal = [(14, 662), (34, 664), (48, 712), (54, 790), (47, 876), (24, 946), (11, 956), (29, 884), (36, 792), (33, 724), (22, 690)]
    edge = [(34, 666), (48, 712), (54, 790), (47, 876), (24, 946), (12, 955), (22.6, 944), (45.4, 875), (52.2, 790), (46.4, 714), (32.8, 670)]
    for k, az in enumerate(RAIL_AZ):
        parts.append(fin(f"blatt{k}", petal, 9, az, M["hull"]))
        parts.append(fin(f"blatt_kante{k}", edge, 10, az, M["copper"]))
        for side in (-1, 1):        # on both faces of the petal
            parts.append(sphere(f"blatt_licht{k}{side}", 1.6, polar(42, az, 760) + polar(4.6 * side, az + 90), M["glow"], scale=(1, 1, 1.8), seg=12, rings=8))
        parts.append(tube(f"linse_halter{k}", [polar(11.4, az, LENS_Z), polar(20, az, LENS_Z), polar(36, az, LENS_Z - 3)], 0.9, M["copper"], res=6, bevel=3))
    parts.append(lathe("krone", [(26, 694), (34, 698), (35, 706), (27, 710)], M["hull"], 96, closed=True, smooth=False))
    parts.append(torus("krone_band", 35.3, 0.9, 702, M["copper"], 96, 6))
    parts.append(sphere("lens", 12, (0, 0, LENS_Z), M["ember"], seg=40, rings=20))
    parts.append(torus("lens_halo", 20, 1.4, LENS_Z, M["copper"], 72, 8))
    parts.append(torus("lens_licht", 17.5, 0.6, LENS_Z, M["ember"], 72, 6))
    # the cradle of the interstellar probe between the petals
    parts.append(torus("probe_cradle", 3.4, 0.45, PROBE_Z, M["copper"], 32, 8))
    for k, az in enumerate(RAIL_AZ):
        parts.append(tube(f"cradle_strut{k}", [polar(3.6, az, PROBE_Z), polar(14, az, PROBE_Z - 6), polar(38, az, PROBE_Z - 4)], 0.5, M["copper"]))
    return parts


def tail(M):
    """The tail: a tapering spine of stepped Nomai segments, three swept fins and the exhaust ring."""
    z1 = TAIL_Z + 20
    prof = [(34, -58), (34, -76), (30, -84), (30, -130), (25, -138), (25, -185), (19, -193), (19, -240), (13, -248), (13, z1 + 12), (7, z1), (0, z1)]
    parts = [lathe("spine", prof, M["hull"], 64, smooth=False)]
    for r, z in ((34, -76), (30, -130), (25, -185), (19, -240)):
        parts.append(torus(f"spine_band{z}", r + 0.5, 1.0, z, M["copper"], 96, 6))
        # in the slope below the step
        parts.append(torus(f"spine_licht{z}", r - (7 / 8) * (4 if r == 34 else 5 if r == 30 else 6) + 0.2, 0.45, z - 7, M["glow"], 96, 6))
    parts.append(lathe("duese", [(7, z1 + 1), (12, z1 - 4), (10, z1 - 9), (5, z1 - 4)], M["copper"], 48, closed=True, smooth=False))
    parts.append(torus("exhaust", 7.3, 0.9, z1 - 6.8, M["ember"], 48, 8))
    for k, az in enumerate(RAIL_AZ):
        parts.append(fin(f"flosse{k}", [(30, -60), (82, -150), (104, -262), (90, -300), (60, -250), (24, -190)], 7, az, M["hull"]))
        parts.append(fin(f"flosse_kante{k}", [(82, -150), (104, -262), (90, -300), (88, -296), (101.6, -261), (80, -153)], 8, az, M["copper"]))
        for side in (-1, 1):
            parts.append(sphere(f"flosse_licht{k}{side}", 1.5, polar(88, az, -262) + polar(3.6 * side, az + 90), M["glow"], seg=12, rings=8))
    return parts


def arms(M):
    """The three arms to the modules: a banded boom with two side rails on short pylons, and a mounting collar."""
    parts = []
    for key, _, az in MODULES:
        d = polar(1, az)
        rot = Matrix.Rotation(math.radians(az), 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y")
        parts.append(cylinder(f"arm_{key}", 5.2, 4.2, 0, ARM_END - 3 - (HUB_R - 8), M["hull"], 32,
                              matrix=Matrix.Translation(d * (HUB_R - 8)) @ rot))
        for dz in (-7, 7):
            parts.append(tube(f"arm_schiene_{key}{dz}", [polar(HUB_R - 4, az, dz), polar(ARM_END - 6, az, dz)], 1.2, M["copper"], res=4, bevel=2))
        r0 = HUB_R + 4
        while r0 < ARM_END - 8:
            parts.append(torus(f"arm_band_{key}{int(r0)}", 5.1, 0.6, 0, M["copper"], 32, 6, matrix=Matrix.Translation(d * r0) @ rot))
            for dz in (-7, 7):
                parts.append(tube(f"arm_pylon_{key}{int(r0)}{dz}", [polar(r0, az, dz * 0.55), polar(r0, az, dz)], 0.7, M["hull"], res=3, bevel=1))
            r0 += 14
        parts.append(torus(f"collar_{key}", 13, 2.6, 0, M["copper"], 48, 10, matrix=Matrix.Translation(polar(ARM_END - 3, az)) @ rot))
        parts.append(torus(f"collar_licht_{key}", 10.2, 0.6, 0, M["glow"], 48, 6, matrix=Matrix.Translation(polar(ARM_END - 4.5, az)) @ rot))
        for k in range(4):      # the collar sits on the end of the boom
            out = rot @ polar(1, 45 + k * 90)
            parts.append(tube(f"collar_halter_{key}{k}", [polar(ARM_END - 4.2, az) + out * 3.6, polar(ARM_END - 4.2, az) + out * 12], 0.6, M["copper"], res=1, bevel=2))
        # the frame of the module: the centre of its floor, Unity -z away from the cannon (tools/isae_module.py)
        anchor("isae", f"modul_{key}", polar(ARM_END + MODUL_OUT, az, MODUL_FLOOR), face=(0, 0, 0), normal=polar(1, az))
    return parts


def hauptkanone(M):
    """The cannon, game-accurate Nomai: smooth hull of revolution, copper trim, blue lights; the red glow only
    where the cannon's energy runs (beam, lens, exhaust)."""
    parts = hub(M) + barrel(M) + muzzle(M) + tail(M) + arms(M)
    obj = join("Hauptkanone", parts, uv_size=12.0)

    anchor("isae", "kern", (0, 0, 0))
    anchor("isae", "linse", (0, 0, LENS_Z))
    anchor("isae", "muendung", (0, 0, LENS_Z + 25))
    anchor("isae", "sonde", (0, 0, PROBE_Z))
    anchor("isae", "heck", (0, 0, TAIL_Z + 15))
    anchor("isae", "luke", polar(HUB_R + 14, TUNNEL_AZ, TUNNEL_Z))
    for letter, _, az in FOCUS:
        anchor("isae", f"fokus_{letter}", polar(FOCUS_RADIUS, az, FOCUS_Z))
    ANCHORS["isae"]["laenge"] = MUZZLE_Z - TAIL_Z
    return obj


def laufringe(M):
    """The accelerator rings around the rails, spun by the DLL around the firing axis: Nomai rings with a copper
    inner band, a blue light and three pointed vanes."""
    parts = []
    for i, z in enumerate(RINGS_Z):
        parts.append(lathe(f"ring{i}", [(48.5, z - 4.2), (55.5, z - 3.4), (57.0, z), (55.5, z + 3.4), (48.5, z + 4.2)], M["hull"], 120, closed=True,
                           smooth=False))
        parts.append(torus(f"ring_band{i}", 48.3, 0.9, z, M["copper"], 120, 6))
        parts.append(torus(f"ring_glow{i}", 57.2, 0.5, z, M["glow"], 120, 6))
        for k in range(3):
            a = k * 120 + 60 + i * 20
            parts.append(fin(f"ring_fluegel{i}_{k}", [(56, z - 3), (66, z - 1.5), (72, z + 4), (56, z + 3)], 2.4, a, M["hull"]))
            parts.append(sphere(f"ring_licht{i}_{k}", 0.9, polar(70.5, a, z + 3.2), M["glow"], seg=10, rings=6))
    return join("Laufringe", parts, uv_size=12.0)


def kernkammer(M):
    """The walkable chamber inside the core: the burning heart of the unit and Sedum's last place."""
    door_dir = polar(1, TUNNEL_AZ)
    shell = sphere("chamber", CHAMBER_R, (0, 0, 0), M["hull"], seg=64, rings=32)
    modifier(shell, "SOLIDIFY", thickness=2.0, offset=-1.0)
    cut(shell, [box("door", (10, 13, 13), door_dir * (CHAMBER_R - 1) + Vector((0, 0, TUNNEL_Z)), M["dark"], (0, 0, math.radians(TUNNEL_AZ)))])
    parts = [shell]
    floor_r = math.sqrt((CHAMBER_R - 2) ** 2 - CHAMBER_FLOOR ** 2) + 0.3
    floor = nomai_deck("floor", floor_r - 0.35, M, z=CHAMBER_FLOOR, thick=1.2, spokes=12, inlays=(0.4, 0.72), glow="ember")
    floor[0].data.materials[0] = M["dark"]
    parts += floor
    parts.append(torus("floor_glow", floor_r - 2, 0.15, CHAMBER_FLOOR + 0.02, M["ember"], 96, 6))
    parts += reactor(M)
    parts += chamber_walls(M)
    # tunnel from the chamber to the hatch in the armour
    tunnel = cylinder("tunnel", 6.5, 6.5, 0, HUB_R + 3 - (CHAMBER_R - 1.5), M["hull"], 32, cap=False,
                      matrix=Matrix.Translation(door_dir * (CHAMBER_R - 1.5) + Vector((0, 0, TUNNEL_Z))) @ Matrix.Rotation(math.radians(TUNNEL_AZ), 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y"))
    modifier(tunnel, "SOLIDIFY", thickness=0.8, offset=1.0)
    parts.append(tunnel)
    obj = join("Kernkammer", parts, uv_size=6.0)

    floor = lambda r, a: polar(r, a, CHAMBER_FLOOR)  # noqa: E731
    centre = Vector((0, 0, CHAMBER_FLOOR))
    anchor("kammer", "boden", centre)
    anchor("kammer", "sedum", floor(19, 205), face=centre)
    anchor("kammer", "computer", floor(19, 160), face=centre)
    anchor("kammer", "recorder", floor(19, 250), face=centre)
    for i, a in enumerate((300, 20, 130)):
        anchor("kammer", f"lampe{i + 1}", floor(26, a))
    anchor("kammer", "licht", (0, 0, -5))
    anchor("kammer", "pulskern", polar(PULS_AT[0], PULS_AT[1], CHAMBER_FLOOR))
    anchor("kammer", "pulskern_mitte", polar(PULS_AT[0], PULS_AT[1], CHAMBER_FLOOR + 2.6))
    anchor("kammer", "projektion", floor(19, 55), face=centre)
    anchor("kammer", "stein", floor(17, 35), face=centre)
    ANCHORS["kammer"]["bodenRadius"] = round(floor_r, 2)
    ANCHORS["kammer"]["hoehe"] = round(CHAMBER_R - 2 - CHAMBER_FLOOR, 2)
    return obj


F = CHAMBER_FLOOR


def petal(name, outer, inner, thick, az, M, edge=0.3, light=True):
    """A Nomai petal blade around the azimuth az: hull body with a copper rim along its outer edge and a blue
    light at its tip. outer runs base -> tip, inner tip -> base, both as (radius, z)."""
    tip = (Vector(outer[-1]) + Vector(inner[0])) / 2
    outer, inner = smooth_profile(outer, 15), smooth_profile(inner, 15)
    parts = [fin(name, outer + inner, thick, az, M["hull"])]
    rim = outer[1:] + [(r - edge, z) for r, z in reversed(outer[1:])]
    parts.append(fin(name + "_rand", rim, thick + 0.12, az, M["copper"]))
    if light:
        # the light sits in a copper collar on the tip
        parts.append(sphere(name + "_fassung", thick * 0.62, polar(tip.x, az, tip.y), M["copper"], scale=(1, 1, 0.7), seg=14, rings=8))
        parts.append(sphere(name + "_licht", thick * 0.45, polar(tip.x, az, tip.y + thick * 0.45), M["glow"], scale=(1, 1, 1.5), seg=12, rings=8))
    return parts


def reactor(M):
    """The reactor in the middle of the core chamber, the way the Nomai build their energy cores: a stepped plinth
    with copper bands and ember seams, a chalice of six copper-rimmed petals around the burning heart, a column
    hanging from the dome that answers it, and a banded conduit from the Pulskern."""
    parts = []
    # the plinth: three steps, then a waisted column that flares into the cradle of the heart
    prof = [(0, F), (7.5, F), (7.5, F + 0.6), (6.6, F + 0.75), (6.6, F + 1.35), (5.2, F + 1.5), (5.2, F + 2.1), (4.0, F + 2.3),
            (3.1, F + 3.6), (2.5, F + 5.4), (2.6, F + 6.6), (3.4, F + 7.2), (4.4, F + 7.6), (4.4, F + 7.95), (0, F + 7.95)]
    parts.append(lathe("sockel", prof, M["hull"], 48, smooth=False))
    for k, (r, z) in enumerate(((7.52, F + 0.3), (6.62, F + 1.05), (5.22, F + 1.8))):
        parts.append(torus(f"sockel_band{k}", r, 0.12, z, M["copper"], 96, 6))
    for k, (r, z) in enumerate(((6.95, F + 0.69), (5.55, F + 1.46), (4.35, F + 2.24))):   # on the sloping steps
        parts.append(flat_ring(f"sockel_glut{k}", r - 0.1, r + 0.1, z - 0.04, 0.09, M["ember"], 96))
    parts.append(torus("sockel_hals", 2.65, 0.22, F + 4.6, M["copper"], 48, 8))
    parts.append(torus("sockel_hals2", 2.6, 0.12, F + 5.3, M["copper"], 48, 6))
    parts.append(torus("wiege", 2.6, 0.3, F + 8.1, M["copper"], 48, 8))
    for k in range(12):   # ribs up the column
        a = k * 30.0 + 15
        parts.append(tube(f"sockel_rippe{k}", [polar(4.05, a, F + 2.35), polar(3.15, a, F + 3.6), polar(2.55, a, F + 5.4), polar(2.65, a, F + 6.6)],
                          0.11, M["copper"], res=6, bevel=2))
    # the heart and the chalice of petals around it
    parts.append(sphere("heart", 5.0, (0, 0, 0), M["ember"], seg=40, rings=20))
    parts.append(torus("heart_halo", 6.1, 0.07, 0, M["ember"], 96, 4))
    outer = [(3.2, -6.4), (6.2, -5.6), (8.2, -3.4), (9.1, -0.4), (9.0, 2.6), (8.2, 4.6)]
    inner = [(7.7, 4.2), (8.2, 2.4), (8.1, -0.4), (7.2, -3.0), (5.4, -4.9), (3.0, -5.7)]
    for k in range(6):
        parts += petal(f"kelch{k}", outer, inner, 0.9, k * 60.0 + 30, M)
    for k in range(3):      # every other petal holds the halo
        parts.append(tube(f"halo_halter{k}", [polar(6.05, k * 120.0 + 30, 0), polar(8.4, k * 120.0 + 30, 0)], 0.09, M["copper"], res=1, bevel=2))
    parts.append(torus("kelch_ring", 6.4, 0.18, -5.3, M["copper"], 96, 6))
    # the column hanging from the top of the dome down towards the heart, with a thread of energy between them
    top = CHAMBER_R - 1.6
    hang = [(0, top + 0.6), (5.2, top + 0.6), (5.2, top - 0.8), (3.6, top - 1.4), (3.0, top - 6.0), (3.8, top - 6.6), (3.8, top - 7.2),
            (2.4, top - 7.8), (1.8, top - 15.0), (2.6, top - 15.6), (2.6, top - 16.2), (1.4, top - 16.8), (1.0, top - 21.0),
            (1.6, top - 21.6), (0.9, top - 22.4), (0, 7.6)]
    parts.append(lathe("saeule", hang, M["hull"], 32, smooth=False))
    for k, z in enumerate((top - 6.9, top - 15.9, top - 1.1)):
        parts.append(torus(f"saeule_band{k}", 3.85 if k == 0 else 2.65 if k == 1 else 5.25, 0.14, z, M["copper"], 64, 6))
    parts.append(torus("saeule_glut", 1.62, 0.1, top - 21.6, M["ember"], 32, 6))
    for k in range(3):
        parts += petal(f"saeule_blatt{k}", [(1.0, 10.6), (2.6, 10.2), (3.6, 8.6)], [(3.2, 8.8), (2.2, 9.6), (0.9, 9.9)], 0.35, k * 120.0, M)
    parts.append(cylinder("faden", 0.22, 0.22, 4.8, 7.8, M["ember"], 12))
    # the conduit: a hull pipe on the floor with copper bands and an ember seam, from the plinth to the Pulskern
    a = PULS_AT[1]
    p0, p1 = polar(7.3, a, F + 0.55), polar(PULS_AT[0] - 1.0, a, F + 0.55)
    parts.append(tube("leitung", [p0, p1], 0.5, M["hull"], res=2))
    parts.append(tube("leitung_naht", [p0 + Vector((0, 0, 0.47)), p1 + Vector((0, 0, 0.47))], 0.1, M["ember"], res=2))
    for k in range(4):
        q = p0.lerp(p1, (k + 0.6) / 5.4)
        parts.append(torus(f"leitung_band{k}", 0.56, 0.08, 0, M["copper"], 24, 6,
                           matrix=Matrix.Translation(q) @ (p1 - p0).normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()))
    return parts


def chamber_walls(M):
    """Copper ribs up the inside of the dome to a ring round the top, a gallery band and an ember seam."""
    parts = []
    inner = CHAMBER_R - 2.0 - 0.3
    for k in range(16):
        a = k * 22.5
        if abs((a - TUNNEL_AZ + 180) % 360 - 180) < 14:
            continue                                         # the tunnel comes in here
        pts = []
        for i in range(13):
            el = math.radians(-26.5 + i * (66.5 / 12))           # from the floor to the top ring
            pts.append(polar(inner * math.cos(el), a, inner * math.sin(el)))
        parts.append(tube(f"wandrippe{k}", pts, 0.32, M["copper"], res=8, bevel=3))
    # between the ribs: a copper spiral in two rings on every second panel, a lit lozenge with a copper rim on the others
    for k in range(16):
        a = k * 22.5 + 11.25
        if abs((a - TUNNEL_AZ + 180) % 360 - 180) < 26:
            continue
        frame = frame_at(polar(inner + 0.12, a, 0.0), -polar(1, a))
        if k % 2:
            parts.append(nomai_spiral(f"wandspirale{k}", frame, 2.1, M["copper"], turns=2.8, radius=0.09))
            loops = ((2.6, 0.12, "copper"), (2.95, 0.05, "ember"))
        else:
            loops = ((1.5, 0.1, "copper"), (1.15, 0.06, "glow"), (0.5, 0.1, "copper"))
            for j in range(6):   # rays, the eye of the panel
                d = Vector((math.cos(j * TAU / 6), 0, math.sin(j * TAU / 6)))
                parts.append(tube(f"wandstrahl{k}_{j}", [frame @ (d * 1.6), frame @ (d * 2.7)], 0.08, M["copper"], res=1, bevel=2))
        for j, (R, r, mat) in enumerate(loops):
            parts.append(torus(f"wandkreis{k}_{j}", R, r, 0, M[mat], 40, 5, matrix=frame @ Matrix.Rotation(math.pi / 2, 4, "X")))
    for z, mat, r in ((4.0, "copper", 0.28), (4.7, "copper", 0.1), (-4.0, "copper", 0.2), (-4.5, "ember", 0.09), (12.5, "copper", 0.2)):
        parts.append(torus(f"wandband{z}", math.sqrt(inner ** 2 - z * z) - 0.1, r, z, M[mat], 128, 6))
    ztop = inner * math.sin(math.radians(40))
    parts.append(torus("kuppelring", inner * math.cos(math.radians(40)), 0.4, ztop, M["copper"], 96, 8))
    return parts


def kernringe(M):
    """The gyroscope around the heart (it spins in game): three Nomai rings of banded hull with copper edges and
    glowing knots, each on its own sphere so they never touch, tilted to keep clear of the plinth and the column."""
    parts = []
    for k, (R, tilt, turn) in enumerate(((10.6, 0.3, 0.0), (12.6, -0.55, 1.1), (14.4, 0.8, 2.3))):
        rot = Matrix.Rotation(turn, 4, "Z") @ Matrix.Rotation(tilt, 4, "X")
        band = lathe(f"ring{k}", [(R - 0.35, -0.45), (R + 0.35, -0.45), (R + 0.35, 0.45), (R - 0.35, 0.45)], M["hull"], 96, closed=True, smooth=False)
        band.data.transform(rot)
        parts.append(band)
        for z in (-0.5, 0.5):
            edge = torus(f"ring{k}_kante{z}", R + 0.36, 0.08, z, M["copper"], 96, 4)
            edge.data.transform(rot)
            parts.append(edge)
        seam = torus(f"ring{k}_naht", R - 0.37, 0.07, 0, M["ember"], 96, 4)
        seam.data.transform(rot)
        parts.append(seam)
        for j in range(6):
            knot = sphere(f"ring{k}_knoten{j}", 0.55, polar(R, j * 60 + k * 20, 0), M["glow"], scale=(1, 1, 1.3), seg=12, rings=8)
            knot.data.transform(rot)
            parts.append(knot)
            at_ = j * 60 + k * 20 + 7
            clamp = torus(f"ring{k}_klammer{j}", 0.64, 0.1, 0, M["copper"], 24, 6,
                          matrix=Matrix.Translation(polar(R, at_, 0)) @ polar(1, at_ + 90).to_track_quat("Z", "Y").to_matrix().to_4x4())
            clamp.data.transform(rot)
            parts.append(clamp)
    return join("Kernringe", parts, uv_size=3.0)


def fokusgeruest(M):
    """The emitter frame of a focus cannon. Origin = top of the gravity cannon's launch platform (the DLL
    shifts the game's gravity cannon there). Three spiked prongs carry the emitter that aims at the sun."""
    parts = [
        # keel underneath: an inverted spire, so the floating cannon is not bare from below
        cylinder("keel", 0.8, 24, -66, -1.4, M["hull"], 48),
        torus("keel_glow", 16.5, 1.0, -22, M["ember"], 64, 8),
        cylinder("keel_platform", 6, 6, -67.4, -65.4, M["hull"], 32),
        torus("keel_platform_glow", 6, 0.2, -67.4, M["ember"], 48, 6),
        # emitter at the top, with a small platform below it
        sphere("emitter", 5, (0, 0, 113), M["ember"], seg=32, rings=16),
        torus("emitter_crown", 9, 1.1, 112, M["copper"], 48, 8),
        torus("emitter_halo", 12, 0.4, 112, M["ember"], 64, 6),
        cylinder("top_platform", 7, 7, 99.2, 100.0, M["hull"], 32),
        torus("top_platform_glow", 7, 0.2, 100.0, M["ember"], 48, 6),
    ]
    # the deck: a Nomai deck with an ember inlay (nomai_kit)
    parts += nomai_deck("disk", 40, M, z=-0.2, thick=1.2, spokes=12, inlays=(0.35, 0.7), glow="ember")
    parts.append(flat_ring("disk_glow", 36.8, 37.2, -0.26, 0.1, M["ember"], 128))
    for k in range(3):
        a = k * 120.0
        prong = [polar(40, a, -0.5), polar(48, a, 40), polar(30, a, 85), polar(8, a, 108)]
        parts.append(tube(f"prong{k}", prong, 2.6, M["hull"]))
        # copper bands and a blue light where the prong bends outwards (Nomai, instead of the old spikes)
        for i, t in enumerate((0.2, 0.45, 0.7)):
            q = prong[1].lerp(prong[2], t) if t > 0.3 else prong[0].lerp(prong[1], t * 3)
            parts.append(sphere(f"prong_band{k}_{i}", 3.0, q, M["copper"], scale=(1, 1, 0.35), seg=16, rings=6))
        parts.append(sphere(f"prong_licht{k}", 1.4, prong[1] + polar(2.4, a, 0), M["glow"], scale=(1, 1, 1.6), seg=12, rings=8))
        # claws that hold the emitter, its crown and its halo
        parts.append(tube(f"kralle{k}", [polar(8, a, 106.5), polar(9.6, a, 109.5), polar(9, a, 112)], 0.9, M["copper"], res=6, bevel=3))
        parts.append(tube(f"kralle_quer{k}", [polar(4.7, a, 112), polar(12.2, a, 112)], 0.4, M["copper"], res=1, bevel=2))
        parts.append(tube(f"top_strut{k}", [polar(6.5, a, 99.6), polar(16, a, 100.4)], 0.6, M["copper"]))
        parts.append(fin(f"keel_fin{k}", [(10, -8), (30, -20), (26, -45), (6, -56)], 2.0, a + 60, M["hull"]))
        parts.append(fin(f"keel_fin_kante{k}", [(30, -20), (26, -45), (6, -56), (6.4, -54.6), (24.8, -44.4), (28.6, -20.6)], 2.4, a + 60, M["copper"]))
    # the three gates on the deck: free-standing Nomai portals (they were the game's doorway before)
    for i, a in enumerate((90, 210, 330)):
        gate, _ = portal(f"tor{i}", frame_at(polar(36, a, -0.2), polar(1, a)), M, w=3.0, h=4.6, y0=-0.7, y1=0.7, rim=0.55, glow="glow")
        parts += gate
    obj = join("Fokusgeruest", parts, uv_size=8.0)

    centre = Vector((0, 0, 0))
    A = "fokus"
    anchor(A, "deck", centre)
    anchor(A, "koppler_deck", polar(26, 300), face=centre)
    anchor(A, "computer", polar(29, 60), face=centre)
    anchor(A, "recorder", polar(29, 180), face=centre)
    for i, a in enumerate((90, 210, 330)):
        anchor(A, f"tor{i + 1}", polar(36, a), face=centre)
    for i, a in enumerate((30, 150, 270)):
        anchor(A, f"lampe{i + 1}", polar(33, a))
    anchor(A, "emitter", (0, 0, 113))
    anchor(A, "oben", (0, 0, 100.0))
    anchor(A, "koppler_oben", polar(3.0, 0, 100.0), face=(0, 0, 100.0))
    anchor(A, "unten", (0, 0, -67.4))
    ANCHORS[A]["deckRadius"] = 40.0
    return obj


def sternkarte(M):
    """Hologram of the target star and the stars around it (navigation module), spins in game."""
    parts = [sphere("target", 0.32, (0, 0, 0), M["glow"])]
    for k, (r, tilt) in enumerate(((0.9, 0.0), (1.4, 0.5), (1.9, -0.35))):
        parts.append(torus(f"orbit{k}", r, 0.025, 0, M["glow"], 64, 4, matrix=Matrix.Rotation(tilt, 4, "X")))
    for k in range(14):
        a, z = k * 137.5, math.sin(k * 1.7) * 0.9
        r = 1.0 + (k % 5) * 0.28
        parts.append(sphere(f"star{k}", 0.07 + 0.03 * (k % 3), polar(r, a, z), M["glow"], seg=8, rings=4))
    parts.append(tube("path", [(0, 0, 0), (0.8, 0.4, 0.6), (1.6, 1.2, 0.9), (2.3, 2.0, 0.6)], 0.03, M["copper"]))
    return join("Sternkarte", parts, uv_size=1.0)


def pulskern(M):
    """The pulsing core on the chamber floor, open for the Samenkern (its socket floats at 2.6 m): a stepped Nomai
    plinth with copper bands and an ember seam, and a tulip of three copper-rimmed petals. Origin = floor."""
    prof = [(0, 0), (2.2, 0), (2.2, 0.25), (1.9, 0.35), (1.9, 0.6), (1.35, 0.75), (1.0, 1.15), (1.25, 1.35), (1.25, 1.45), (0, 1.45)]
    parts = [lathe("sockel", prof, M["hull"], 36, smooth=False)]
    parts.append(torus("band0", 2.22, 0.07, 0.13, M["copper"], 48, 6))
    parts.append(torus("band1", 1.92, 0.07, 0.48, M["copper"], 48, 6))
    parts.append(flat_ring("glut", 1.95, 2.1, 0.22, 0.06, M["ember"], 48))
    parts.append(torus("kelchring", 1.28, 0.09, 1.4, M["copper"], 32, 6))
    outer = [(1.0, 1.3), (1.75, 1.7), (2.05, 2.6), (1.85, 3.6), (1.3, 4.3)]
    inner = [(1.15, 4.0), (1.58, 3.5), (1.75, 2.6), (1.5, 1.85), (0.95, 1.5)]
    for k in range(3):
        parts += petal(f"blatt{k}", outer, inner, 0.26, k * 120.0 + 60, M, edge=0.12)
    return join("Pulskern", parts, uv_size=2.0)


def pulsglut(M):
    """The glowing heart inside the Pulskern cage (the DLL lets it pulse). Origin = its centre."""
    return join("Pulsglut", [sphere("glow", 0.8, (0, 0, 0), M["ember"], seg=24, rings=12), torus("halo", 1.05, 0.04, 0, M["ember"], 32, 4)], uv_size=1.0)


def samenkern(M):
    """The heart of every bramble seed - the item the player carries. About 0.8 m across, origin = centre."""
    parts = [sphere("core", 0.22, (0, 0, 0), M["seed"], seg=24, rings=12)]
    for k in range(6):
        a = k * 60.0
        d = polar(1, a, 0.35 if k % 2 else -0.35).normalized()
        parts.append(cone_along(f"petal{k}", d * 0.18, d, 0.32, 0.11, 0.01, M["bark"], 10))
    parts.append(torus("vein", 0.27, 0.018, 0, M["seed"], 32, 4, matrix=Matrix.Rotation(0.6, 4, "X")))
    parts.append(torus("vein2", 0.25, 0.015, 0, M["seed"], 32, 4, matrix=Matrix.Rotation(-0.9, 4, "Y")))
    return join("Samenkern", parts, uv_size=0.5)


def torn_pipe(name, a, b, r, M, rnd, ends=(True, True), wall=0.1, jag=0.9):
    """A straight hull pipe from a to b whose ends are torn off: hollow, with long splinters, bent in and out. ends: which."""
    n, rows = 36, 7
    along = (b - a).normalized()
    T = Matrix.Translation(a) @ along.to_track_quat("Z", "Y").to_matrix().to_4x4()
    length = (b - a).length

    def rim():      # how far the pipe reaches at every angle: a few long teeth, a deep notch, small splinters
        teeth = [(rnd.uniform(0, 360), rnd.uniform(25, 60), rnd.uniform(0.4, 1.0)) for _ in range(4)]
        return [jag * (max(max(0.0, 1 - abs((q * 360 / n - c + 180) % 360 - 180) / w) * h for c, w, h in teeth) + rnd.uniform(-0.12, 0.12)) for q in range(n)]
    lo, hi = (rim() if e else [0.0] * n for e in ends)
    bend = [[rnd.uniform(-0.05, 0.13) for _ in range(n)] for _ in range(2)]
    bm = bmesh.new()

    def skin(rad):
        g = []
        for i in range(rows):
            t = (0.0, 0.06, 0.12, 0.5, 0.88, 0.94, 1.0)[i]
            ring = []
            for q in range(n):
                z0, z1 = -lo[q], length + hi[q]
                out = rad + (bend[0][q] if i == 0 and ends[0] else bend[1][q] if i == rows - 1 and ends[1] else 0.0)
                w = TAU * q / n
                ring.append(bm.verts.new(T @ Vector((out * math.cos(w), out * math.sin(w), z0 + (z1 - z0) * t))))
            g.append(ring)
        return g
    outer, inner = skin(r), skin(r - wall)
    for i in range(rows - 1):
        for q in range(n):
            w = (q + 1) % n
            bm.faces.new((outer[i][q], outer[i][w], outer[i + 1][w], outer[i + 1][q]))
            bm.faces.new((inner[i][q], inner[i + 1][q], inner[i + 1][w], inner[i][w])).material_index = 1
    for i in (0, rows - 1):
        for q in range(n):
            w = (q + 1) % n
            bm.faces.new((outer[i][q], inner[i][q], inner[i][w], outer[i][w])).material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link_multi(name, bm, [M["hull"], _alter_mat("VesselHuelle", "Bruch")])


def heart_ring(name, r, rot, M):
    """One banded copper ring of the gyroscope around the seed heart. r: outer radius."""
    band = lathe(name, [(r - 0.5, -0.32), (r, -0.32), (r, 0.32), (r - 0.5, 0.32)], M["copper"], 72, closed=True, smooth=False)
    edges = [torus(f"{name}_kante{z}", r, 0.06, z, M["hull"], 72, 4) for z in (-0.36, 0.36)]
    for o in (band, *edges):
        o.data.transform(rot)
    return [band, *edges]


def herzringe(M):
    """The two upright rings of the heart frame. They turn (the DLL spins them) inside the level ring of herzgeruest: the
    glowing knots on their equator run along its inner side."""
    parts = heart_ring("quer0", 4.66, Matrix.Rotation(math.pi / 2, 4, "X"), M) + heart_ring("quer1", 4.66, Matrix.Rotation(math.pi / 2, 4, "Y"), M)
    for k, d in enumerate(((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))):
        parts.append(sphere(f"knoten{k}", 0.42, Vector(d) * 4.5, M["seed"], seg=12, rings=8))
    return join("Herzringe", parts, uv_size=3.0)


def herzgeruest(M):
    """Nomai containment frame around the seed heart in the middle of the dimension: a level ring the turning rings run in
    (herzringe), an outer ring on copper spokes, and three arms anchoring it to the platform. A ruin: the outer ring has
    a gap, one spoke is gone, and the longest arm has snapped (its end lies on the platform, on the shrine)."""
    parts = heart_ring("ring0", 5.25, Matrix.Identity(4), M)
    parts.append(lathe("outer", [(8.05, -0.45), (8.95, -0.45), (8.95, 0.45), (8.05, 0.45)], M["hull"], 96, closed=True, smooth=False))
    parts.append(torus("outer_kante_o", 8.98, 0.1, 0.0, M["copper"], 96, 6))
    parts.append(torus("outer_kante_i", 8.02, 0.08, 0.0, M["copper"], 96, 6))
    for k in range(6):
        a = k * 60.0
        parts.append(tube(f"spoke{k}", [polar(5.3, a, 0), polar(8.05, a, 0)], 0.15, M["copper"]))
        parts.append(sphere(f"spoke_knauf{k}", 0.24, polar(8.0, a, 0), M["copper"], seg=10, rings=6))
    # three arms carry the frame: from the outer ring down to the tops of the platform's pylons, a copper band
    # and a glowing collar where they grip the ring and the pylon
    o = Vector(KEIM_PLATFORM)
    for k, a in enumerate(KEIM_PYLONS):
        top = o + polar(22, a, KEIM_PYLON_H - 0.2)
        flat = Vector((top.x, top.y, 0)).normalized()
        start = flat * 8.6
        snapped = k == 2
        c1 = flat * 22 + Vector((0, 0, 3))
        c2 = top + Vector((0, 0, 9))
        arm = [start * (1 - s) ** 3 + c1 * 3 * s * (1 - s) ** 2 + c2 * 3 * s * s * (1 - s) + top * s ** 3 for s in (i / 10 for i in range(11))]
        if snapped:
            arm = arm[:5]
            tip = (arm[4] - arm[3]).normalized()
            parts.append(torn_pipe("arm_bruch", arm[4] - tip * 0.6, arm[4] + tip * 1.6, 0.462, M, random.Random(8), ends=(False, True), jag=1.5))
        parts.append(tube(f"arm{k}", arm, 0.45, M["hull"]))
        parts.append(tube(f"arm{k}_kamm", [p + Vector((0, 0, 0.42)) for p in arm[1:(None if snapped else -1)]], 0.09, M["copper"]))
        for j, s in enumerate((2,) if snapped else (2, 5, 8)):
            d = (arm[s + 1] - arm[s - 1]).normalized()
            parts.append(torus(f"arm{k}_band{j}", 0.52, 0.1, 0, M["copper"], 24, 6,
                               matrix=Matrix.Translation(arm[s]) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()))
        parts.append(sphere(f"arm{k}_griff", 0.75, start, M["copper"], seg=14, rings=8))
        if not snapped:
            parts.append(torus(f"arm{k}_glut", 0.62, 0.08, 0, M["seed"], 24, 6, matrix=Matrix.Translation(top + Vector((0, 0, 0.5)))))
    gap = polar(8.5, 100)
    parts = [o for o in parts if o.name.split(".")[0] not in ("spoke2", "spoke_knauf2")]
    parts = ruin(seal(parts), [bruch(gap.x, gap.y, 0, 2.3, drop=False)], random.Random(41), ground=99.0)
    return join("Herzgeruest", parts, uv_size=3.0)


def copper_eye(name, frame, M):
    """The Eye of the Universe as the Nomai cast it for their shrines: a ring, the lids, the iris and rays. frame: matrix
    whose x/z plane holds the emblem, the origin is its middle."""
    parts = [torus(name + "_ring", 1.0, 0.075, 0, M["copper"], 48, 8, matrix=frame @ Matrix.Rotation(math.pi / 2, 4, "X"))]
    for s in (-1, 1):
        lid = [frame @ Vector((x, 0, s * 0.42 * (1 - (x / 0.98) ** 2))) for x in (i / 6 * 0.98 for i in range(-6, 7))]
        parts.append(tube(f"{name}_lid{s}", lid, 0.05, M["copper"], res=2, bevel=2))
        for x in (-0.45, 0.0, 0.45):
            parts.append(tube(f"{name}_strahl{s}{x}", [frame @ Vector((x, 0, s * 0.42 * (1 - (x / 0.98) ** 2))), frame @ Vector((x * 1.35, 0, s * math.sqrt(1 - (x * 1.35) ** 2)))],
                              0.035, M["copper"], res=1, bevel=2))
    parts.append(torus(name + "_iris", 0.27, 0.05, 0, M["copper"], 24, 6, matrix=frame @ Matrix.Rotation(math.pi / 2, 4, "X")))
    parts.append(tube(name + "_steg", [frame @ Vector((0, 0, -0.42)), frame @ Vector((0, 0, 0.42))], 0.035, M["copper"], res=1, bevel=2))
    return parts


def forschungsplattform(M):
    """The Nomai research platform in the seed dimension, with a railed walkway towards the heart. Origin = deck top."""
    parts = nomai_deck("deck", 24, M, z=0.0, thick=1.6, keel=20, spokes=8, inlays=(0.45, 0.875), glow="seed")
    parts.append(flat_ring("inlay", 20.85, 21.15, -0.06, 0.1, M["seed"], 128))
    # walkway from the deck edge towards the heart (the heart floats at -KEIM_PLATFORM): a Nomai bridge of plates
    # it runs up to the outer ring of the heart frame and ends under it, the ring resting on its last plate
    heart = -Vector(KEIM_PLATFORM)
    flat = Vector((heart.x, heart.y, 0)).normalized()
    start = flat * 23.2 + Vector((0, 0, -0.3))
    end = heart - flat * 8.3 + Vector((0, 0, -0.62))
    run = (end - start).length / 3
    c1, c2 = start + flat * run, end - flat * run
    path = [start * (1 - t) ** 3 + c1 * 3 * t * (1 - t) ** 2 + c2 * 3 * t * t * (1 - t) + end * t ** 3 for t in (i / 16 for i in range(17))]
    left, right = [], []
    for i, (a, b) in enumerate(zip(path, path[1:])):
        d = b - a
        yaw = math.atan2(d.y, d.x) - math.pi / 2
        pitch = math.atan2(d.z, Vector((d.x, d.y, 0)).length)
        parts.append(box(f"steg{i}", (2.6, d.length + 0.08, 0.35), (a + b) / 2, M["hull"], rot=(pitch, 0, yaw)))
        parts.append(box(f"steg_band{i}", (2.7, 0.12, 0.05), a + Vector((0, 0, 0.2)), M["copper"], rot=(pitch, 0, yaw)))
    for p_ in path:
        i = path.index(p_)
        d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        side = d.cross(Vector((0, 0, 1))).normalized()
        left.append(p_ + side * 1.2 + Vector((0, 0, 0.17)))
        right.append(p_ - side * 1.2 + Vector((0, 0, 0.17)))
    parts += railing("steg_gelaender_l", left, M, h=1.05)
    parts += railing("steg_gelaender_r", right, M, h=1.05)
    for k, a in enumerate(KEIM_PYLONS):
        parts += pillar(f"pylon{k}", polar(22, a, 0.0), KEIM_PYLON_H, 0.4, M, glow=M["seed"])
    # the stand of the research warp core: a Nomai pedestal with a copper cup the core stands in
    stand = polar(12, 100)
    parts.append(lathe("kernstand", [(0, 0), (0.62, 0), (0.62, 0.1), (0.44, 0.2), (0.3, 0.55), (0.42, 0.68), (0.46, 0.75), (0, 0.75)],
                       M["hull"], 24, at=stand, smooth=False))
    parts.append(lathe("kernstand_kelch", [(0.3, 0.74), (0.46, 0.74), (0.5, 1.0), (0.44, 1.0), (0.38, 0.8), (0.3, 0.8)], M["copper"], 32,
                       at=stand, closed=True, smooth=False))
    parts.append(torus("kernstand_glut", 0.47, 0.035, 0.4, M["seed"], 32, 6, matrix=Matrix.Translation(stand)))
    # the research shrine: a Nomai hut, its portal towards the computer (it was the game's Quantum Shrine before)
    hut_at, look = polar(4, 200), polar(20, 20)
    door = math.degrees(math.atan2(look.y - hut_at.y, look.x - hut_at.x))
    parts += nomai_house("schrein", hut_at, 4.8, door, M, sides=6, H=4.2, tiers=2, style=1)

    # 281,000 years later: the third arm of the heart frame has snapped (herzgeruest) and come down on the shrine. It broke
    # the upper storey and a wall, its far end took the third pylon and a piece of the deck along
    def by(r, a, z=0.0):
        return hut_at + polar(r, a, z)
    lee = lambda a: tuple(polar(1, a))[:2]      # noqa: E731
    keep = [(0.6, 0.2, 2.4)] + [(q.x, q.y, r) for q, r in ((polar(14, 20), 2.0), (polar(14, 330), 2.4), (polar(11.4, 330), 1.6), (polar(15, 75), 2.0), (polar(15, 140), 3.6),
                                                          (polar(13, 165), 1.4), (polar(12, 100), 1.3), (polar(12, 220), 1.4), (polar(12, 340), 1.8), (hut_at, 1.7))]
    keep += [(*polar(21, a + 30)[:2], 0.9) for a in range(0, 360, 60)]
    p3 = polar(22, KEIM_PYLONS[2])
    mid = path[9]
    breaks = [
        bruch(*by(1.9, 300, 8.2), 2.9, out=lee(290)), bruch(*by(4.1, 297, 4.0), 2.35, out=lee(300)), bruch(*by(4.4, 142, 1.9), 1.55, out=lee(142)),
        bruch(*by(4.6, 215, 5.2), 1.3, out=lee(215)),
        # the front: the corner beside the door with its cornice, the wall under the window on the other side, the upper eaves
        bruch(*by(4.7, 52, 4.7), 1.75, out=lee(58)), bruch(*by(4.3, 338, 2.9), 1.5, out=lee(332)), bruch(*by(2.9, 32, 7.9), 1.35, out=lee(40)),
        bruch(3.6, -14.2, 0.35, 1.7, flat=0.45, drop=False), bruch(*polar(17.5, 200, 0.3), 2.2, flat=0.4, drop=False),
        bruch(p3.x, p3.y, 8.6, 4.2, out=lee(135), jag=0.5),
        bruch(*polar(24.6, 312, -0.4), 3.3, drop=False), bruch(*polar(24.4, 232, -0.3), 2.5, drop=False), bruch(*polar(24.6, 176, -0.5), 1.7, drop=False),
        bruch(path[5].x + 1.9, path[5].y, path[5].z + 0.4, 1.5, drop=False), bruch(mid.x - 2.0, mid.y, mid.z + 0.3, 1.7, drop=False),
        bruch(path[13].x + 1.8, path[13].y, path[13].z + 0.6, 1.3, drop=False),
    ]
    parts = ruin(seal(parts), breaks, random.Random(77), 0.0, keep, door=False)
    # the end of the arm, from the broken storey down to the deck; the copper crest came off its last third
    top, low = by(1.0, 122, 5.55), Vector((3.6, -14.2, 0.16))
    along = (low - top).normalized()
    parts.append(torn_pipe("balken", top, low, 0.45, M, random.Random(5), jag=1.1))
    parts.append(tube("balken_kamm", [top.lerp(low, t) + Vector((0, 0, 0.44)) for t in (0.12, 0.4, 0.66)], 0.09, M["copper"], res=3))
    for j, t in enumerate((0.3, 0.72)):
        parts.append(torus(f"balken_band{j}", 0.52, 0.1, 0, M["copper"], 24, 6, matrix=Matrix.Translation(top.lerp(low, t)) @ along.to_track_quat("Z", "Y").to_matrix().to_4x4()))
    # the copper eye that crowned the shrine: it fell with the lantern and leans on the wall, beside the way to the door
    lean = frame_at(by(5.0, 80, HUT_PLINTH + 0.02), polar(1, 80)) @ Matrix.Rotation(math.radians(17), 4, "X") @ Matrix.Translation((0, 0, 1.05))
    parts += copper_eye("auge", lean, M)
    parts = fasten(parts, M["copper"], 0.0)
    obj = join("Forschungsplattform", parts, uv_size=6.0)

    o = Vector(KEIM_PLATFORM)
    centre = o.copy()
    A = "keim"
    anchor(A, "herz", (0, 0, 0))
    anchor(A, "plattform", o)
    anchor(A, "schrein", o + polar(4, 200), face=o + polar(20, 20))
    anchor(A, "computer", o + polar(14, 20), face=centre)
    anchor(A, "recorder", o + polar(14, 330), face=centre)
    anchor(A, "tafel", o + polar(15, 75), face=centre)
    anchor(A, "projektion", o + polar(15, 140), face=centre)
    anchor(A, "stein", o + polar(13, 165), face=centre)
    for i, a in enumerate((0, 60, 120, 180, 240, 300)):
        anchor(A, f"lampe{i + 1}", o + polar(21, a + 30))
    for i, a in enumerate((100, 220, 340)):
        anchor(A, f"technik{i + 1}", o + polar(12, a), face=centre)   # clear of the shrine hut
    anchor(A, "warpkern", o + polar(12, 100, 0.76), face=centre)       # bottom of the core, in the cup of its stand
    anchor(A, "babysamen", polar(70, 250, 25))
    ANCHORS[A]["deckRadius"] = 24.0
    return obj


def babysamen(M):
    """A baby bramble seed, 2 m across (the DLL scales it): dark husk, thorns, pale green light."""
    parts = [sphere("husk", 1.0, (0, 0, 0), M["bark"], seg=32, rings=16), torus("band", 1.02, 0.08, 0, M["seed"], 48, 6)]
    for k in range(14):
        a, z = k * 137.5, math.sin(k * 2.1) * 0.8
        d = (polar(1, a, 0) + Vector((0, 0, z))).normalized()
        parts.append(cone_along(f"thorn{k}", d * 0.95, d, 0.7, 0.14, 0.01, M["bark"], 10))
    parts.append(sphere("glow", 0.42, (0, 0, 1.0), M["seed"], seg=16, rings=8))
    return join("Babysamen", parts, uv_size=1.0)


# The roots are NOT exported as meshes: in game the DLL lays the real Dark Bramble vines (and the real bramble
# seed) along these paths. The meshes built here only serve the renders and the .blend.
RECORD = None   # list of {"punkte": [...], "dicke": r} while a root model is built
KNOTS = None    # list of {"position": ..., "groesse": d}


def record(points, radius):
    if RECORD is not None:
        RECORD.append({"punkte": [unity(p) for p in points], "dicke": round(radius, 3)})


def thorned_tube(name, points, radius, mat, thorn_every=3, res=4, rec=True):
    """A bramble vine through points, with thorns."""
    if rec:
        record(points, radius)
    parts = [tube(name, points, radius, mat, res=res, bevel=2)]
    for i in range(1, len(points) - 1, thorn_every):
        p, q = Vector(points[i]), Vector(points[i + 1])
        side = (q - p).cross(Vector((0, 0, 1)))
        if side.length < 0.01:
            side = Vector((1, 0, 0))
        side.normalize()
        for sgn in (1, -1):
            parts.append(cone_along(f"{name}_thorn{i}{sgn}", p + side * sgn * radius * 0.8, side * sgn + (q - p).normalized() * 0.4,
                                    radius * 2.4, radius * 0.45, 0.05, mat, 6))
    return parts


def vine(name, points, r0, r1, mat, thorn_every=3, chunks=3):
    """A vine that tapers from r0 to r1 (split into a few tubes of falling radius)."""
    record(points, (r0 + r1) / 2)
    parts, n = [], len(points)
    for c in range(chunks):
        a = c * (n - 1) // chunks
        b = min(n, (c + 1) * (n - 1) // chunks + 2)
        r = r0 + (r1 - r0) * c / max(1, chunks - 1)
        parts += thorned_tube(f"{name}_{c}", points[a:b], r, mat, thorn_every, rec=False)
    return parts


def knot(name, at, r, mat, seed_mat):
    """A thick, thorny knot where roots meet, with a little seed light (in game: the real bramble seed)."""
    at = Vector(at)
    if KNOTS is not None:
        KNOTS.append({"position": unity(at), "groesse": round(2.6 * r, 2)})
    parts = [sphere(name, r, at, mat, scale=(1, 1, 0.8), seg=16, rings=8)]
    for k in range(10):
        a, z = k * 137.5, math.sin(k * 1.9) * 0.7
        d = (polar(1, a, 0) + Vector((0, 0, z))).normalized()
        parts.append(cone_along(f"{name}_dorn{k}", at + d * r * 0.85, d, r * 1.3, r * 0.3, 0.05, mat, 6))
    parts.append(sphere(f"{name}_licht", r * 0.3, at + Vector((0, 0, r * 0.75)), seed_mat, seg=12, rings=6))
    return parts


def wurzeln(M):
    """Bramble roots that swallow the cannon (Verwurzelt). The DLL grows them from the core outwards."""
    global RECORD, KNOTS
    RECORD, KNOTS = [], []
    bark, parts = M["bark"], []
    # along the rails, two thick roots winding around each rail
    for k, az in enumerate(RAIL_AZ):
        for j in range(2):
            pts = []
            for i in range(44):
                t = i / 43
                z = 20 + 640 * t
                a = az + 34 * math.sin(5 * math.pi * t + k + j * math.pi)
                r = 47 + 7 * math.sin(8 * math.pi * t + j)
                pts.append(polar(r, a, z))
            parts += vine(f"rail_root{k}{j}", pts, 6.5 - 2 * j, 2.6, bark, 3)
        # into the claws, and around them
        parts += vine(f"claw_root{k}", [polar(48, az, 640), polar(52, az + 8, 700), polar(56, az - 6, 760), polar(48, az + 5, 830),
                                        polar(36, az - 4, 880)], 4.2, 1.8, bark, 1, chunks=2)
        # along the tail blades
        parts += vine(f"tail_root{k}", [polar(62, az + 12, -30), polar(86, az + 5, -120), polar(108, az - 4, -210), polar(116, az, -280)],
                      5.0, 2.2, bark, 1, chunks=2)
        parts += knot(f"rail_knot{k}", polar(52, az + 10, 330 + 60 * k), 11, bark, M["seed"])
    # around the armoured core, a thick net
    for k in range(9):
        tilt, phase = 0.3 + k * 0.19, k * 41.0
        pts = []
        for i in range(25):
            u = math.tau * i / 24
            v = Vector((math.cos(u), math.sin(u), 0))
            v = Matrix.Rotation(tilt, 3, "X") @ v
            v = Matrix.Rotation(math.radians(phase), 3, "Z") @ v
            pts.append(v * (HUB_R + 6 + 3 * math.sin(5 * u + k)))
        parts += thorned_tube(f"core_root{k}", pts, 4.6, bark, 2)
    for k, az in enumerate((60, 180, 300)):
        parts += knot(f"core_knot{k}", polar(HUB_R + 8, az, 25 - 20 * k), 14, bark, M["seed"])
    # along the arms to the modules
    for key, _, az in MODULES:
        parts += vine(f"arm_root_{key}", [polar(HUB_R + 4, az, 10), polar(95, az + 4, 14), polar(120, az - 3, 8), polar(ARM_END - 6, az + 2, 12)],
                      4.0, 2.0, bark, 1, chunks=2)
    # loose roots reaching out into space
    for k in range(12):
        az, z = k * 137.5, -120 + (k * 97) % 760
        base = polar(HUB_R if z < 60 else 50, az, z)
        out = polar(1, az, 0)
        pts = [base + out * (i * 26) + Vector((0, 0, 14 * math.sin(i * 1.3 + k))) + polar(1, az + 90, 0) * (10 * math.sin(i * 0.9 + k)) for i in range(7)]
        parts += vine(f"loose_root{k}", pts, 3.2, 1.0, bark, 1, chunks=2)
    # inside the chamber: from the Pulskern up the walls
    puls = polar(PULS_AT[0], PULS_AT[1], CHAMBER_FLOOR)
    for k in range(6):
        a = PULS_AT[1] + k * 60
        parts += thorned_tube(f"chamber_root{k}", [puls + Vector((0, 0, 1)), polar(20, a, CHAMBER_FLOOR + 1), polar(30, a + 10, 4),
                                                    polar(24, a + 25, 20), polar(10, a + 40, 30)], 0.8, bark, 1)
    parts.append(sphere("seedling_light", 1.2, puls + Vector((0, 0, 2.6)), M["seed"], seg=16, rings=8))
    ANCHORS["wurzeln"] = {"pfade": RECORD, "knoten": KNOTS}
    RECORD, KNOTS = None, None
    return join("Wurzeln", parts, uv_size=8.0)


def sternwurzeln(M):
    """Roots growing out of a baby bramble core where the sun was (Verwurzelt), also the thorns of the Keimdorn.
    Unit size, the DLL scales it."""
    global RECORD
    RECORD = []
    parts = []
    for k in range(18):
        a, z = k * 137.5, math.sin(k * 1.3) * 0.9
        d = (polar(1, a, 0) + Vector((0, 0, z))).normalized()
        side = d.cross(Vector((0, 0, 1)))
        if side.length < 0.01:
            side = Vector((1, 0, 0))
        side.normalize()
        pts = [d * (1.0 + 0.6 * i) + side * 0.25 * math.sin(i * 1.7 + k) for i in range(8)]
        parts += thorned_tube(f"tendril{k}", pts, 0.16 - 0.004 * k, M["bark"], 2)
        anchor("keimdorn", f"spitze{k}", pts[-1])
    ANCHORS["sternwurzeln"] = {"pfade": RECORD}
    RECORD = None
    return join("Sternwurzeln", parts, uv_size=1.0)


# ------------------------------------------------------------------------------------------ export / render
def export(obj, filename):
    select(obj)
    bpy.ops.wm.obj_export(filepath=os.path.join(OUT, filename), export_selected_objects=True, forward_axis="NEGATIVE_Z", up_axis="Y",
                          export_triangulated_mesh=True, export_materials=True, export_uv=True, export_normals=True,
                          apply_modifiers=True, export_colors=False, path_mode="STRIP")
    tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    dirt = write_alt(obj.name, os.path.join(OUT, os.path.splitext(filename)[0] + ".alt"))
    netz.convert(os.path.join(OUT, filename))      # what the game loads; the OBJ stays for the checks
    print(f"  {filename:24s} {len(obj.data.vertices):7d} verts {tris:7d} tris {dirt:7d} dirt")


def scene_setup():
    scn = bpy.context.scene
    cam = bpy.data.objects.new("Kamera", bpy.data.cameras.new("Kamera"))
    scn.collection.objects.link(cam)
    sun = bpy.data.objects.new("Sonne", bpy.data.lights.new("Sonne", "SUN"))
    sun.data.energy = 4.5
    sun.data.color = (1.0, 0.82, 0.66)
    scn.collection.objects.link(sun)
    fill = bpy.data.objects.new("Fuelllicht", bpy.data.lights.new("Fuelllicht", "SUN"))
    fill.data.energy = 1.0
    fill.data.color = (0.6, 0.72, 1.0)
    fill.rotation_euler = (math.radians(-60), math.radians(-20), math.radians(150))
    scn.collection.objects.link(fill)
    world = bpy.data.worlds.new("All")
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    bg = nodes["Background"]
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 900.0
    noise.inputs["Detail"].default_value = 0.0
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.8
    ramp.color_ramp.elements[0].color = (0.006, 0.005, 0.012, 1)
    ramp.color_ramp.elements[1].position = 0.83
    ramp.color_ramp.elements[1].color = (1.4, 1.4, 1.6, 1)
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bg.inputs["Color"])
    scn.world = world
    scn.camera = cam
    scn.render.engine = "CYCLES"
    scn.cycles.device = "CPU"
    scn.cycles.samples = 40
    scn.cycles.use_denoising = True
    scn.view_settings.view_transform = "AgX"
    scn.view_settings.look = "AgX - Punchy"
    return cam


def render(cam, path, cam_loc, target, size=(512, 512), lens=35, show=None, key_light=True):
    if "--bild" in sys.argv and not any(n in os.path.basename(path) for n in sys.argv[sys.argv.index("--bild") + 1].split(",")):
        return
    sun = bpy.data.objects["Sonne"]
    if key_light:  # light from over the camera's shoulder
        d = Vector(target) - (Vector(cam_loc) + Vector((0, 0, 0.3)) * (Vector(cam_loc) - Vector(target)).length
                              + (Vector(cam_loc) - Vector(target)).cross(Vector((0, 0, 1))).normalized() * 0.3 * (Vector(cam_loc) - Vector(target)).length)
        sun.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    for o in bpy.context.scene.objects:
        if o.type == "MESH":
            o.hide_render = show is not None and o.name not in show
    cam.data.lens = lens
    cam.data.clip_start = 0.5
    cam.data.clip_end = 20000
    cam.location = cam_loc
    cam.rotation_euler = (Vector(target) - Vector(cam_loc)).to_track_quat("-Z", "Y").to_euler()
    scn = bpy.context.scene
    scn.render.resolution_x, scn.render.resolution_y = size
    scn.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main():
    reset()
    os.makedirs(OUT, exist_ok=True)
    M = materials()
    only = sys.argv[sys.argv.index("--nur") + 1].split(",") if "--nur" in sys.argv else None
    if only:   # just these models, no pictures: several runs can share the work
        for key in only:
            export(globals()[key](M), key + ".obj")
        import fcntl
        with open(os.path.join(OUT, "anchors.json"), "r+", encoding="utf-8", newline="\n") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            known = json.load(f)
            for k, v in ANCHORS.items():
                known.setdefault(k, {}).update(v)
            f.seek(0)
            f.truncate()
            json.dump(known, f, ensure_ascii=False, indent=2)
            f.write("\n")
        return
    pictures = "--bilder" in sys.argv
    for f in os.listdir(OUT) if not pictures else ():
        if f.endswith((".obj", ".mtl", ".alt", ".netz")):
            os.remove(os.path.join(OUT, f))
    if pictures:
        models = {key: reload(key, M) for key in (n[:-4] for n in sorted(os.listdir(OUT)) if n.endswith(".obj"))}
        models.update(wurzeln=wurzeln(M), sternwurzeln=sternwurzeln(M), babysamen=babysamen(M))
    else:
        models = {
            "hauptkanone": hauptkanone(M),
            "laufringe": laufringe(M),
            "kernkammer": kernkammer(M),
            "kernringe": kernringe(M),
            "fokusgeruest": fokusgeruest(M),
            "sternkarte": sternkarte(M),
            "pulskern": pulskern(M),
            "pulsglut": pulsglut(M),
            "samenkern": samenkern(M),
            "herzgeruest": herzgeruest(M),
            "herzringe": herzringe(M),
            "forschungsplattform": forschungsplattform(M),
            "babysamen": babysamen(M),
            "wurzeln": wurzeln(M),
            "sternwurzeln": sternwurzeln(M),
            "sonde": sonde(M),
            "modul_kontrolle": modul_kontrolle(M),
            "modul_start": modul_start(M),
            "modul_navigation": modul_navigation(M),
        }
    print("OBJ export:")
    for key, obj in models.items() if not pictures else ():
        # roots and seeds come from the game (real Dark Bramble vines and seed); only their paths are exported
        if key not in ("wurzeln", "sternwurzeln", "babysamen"):
            export(obj, key + ".obj")
    if pictures:
        with open(os.path.join(OUT, "anchors.json"), encoding="utf-8") as f:
            ANCHORS.update(json.load(f))
    with open(os.path.join(OUT, "anchors.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(ANCHORS, f, ensure_ascii=False, indent=2)
        f.write("\n")

    # pictures: the whole ensemble with the three focus cannons at their places
    focus = models["fokusgeruest"]
    copies = []
    for letter, _, az in FOCUS:
        c = focus.copy()
        c.location = polar(FOCUS_RADIUS, az, FOCUS_Z)
        bpy.context.collection.objects.link(c)
        copies.append(c)
    models["sternkarte"].location = (5000, 5000, 5000)
    mods = [models[f"modul_{key}"] for key, _, _ in MODULES]

    def mount(on):   # the modules at the ends of the arms for the pictures of the whole cannon, else at the origin
        for ob, (_, _, az) in zip(mods, MODULES):
            ob.location = polar(ARM_END + MODUL_OUT, az, MODUL_FLOOR) if on else (0, 0, 0)
            ob.rotation_euler = (0, 0, math.radians(az - 90) if on else 0)
    mount(True)
    models["sonde"].location, models["sonde"].scale = (0, 0, PROBE_Z), (PROBE_SCALE,) * 3
    ensemble = [models["hauptkanone"].name, models["laufringe"].name] + [m.name for m in mods] + [models["sonde"].name] + [c.name for c in copies]
    cam = scene_setup()
    E = os.path.join(SHIPLOG, "entries")
    os.makedirs(E, exist_ok=True)
    render(cam, os.path.join(E, "ZEKISAE_ISAE.png"), (1500, -1300, 900), (0, 0, 280), lens=38, show=ensemble)
    render(cam, os.path.join(E, "ZEKISAE_FOKUS.png"), (120, -150, 70), (0, 0, 30), lens=35, show=[focus.name])
    render(cam, os.path.join(E, "ZEKISAE_KERN.png"), polar(25, TUNNEL_AZ - 25, CHAMBER_FLOOR + 6), (0, 0, -2), lens=20,
           show=[models["kernkammer"].name, models["kernringe"].name], key_light=False)
    # 1.5: the Pulskern in the chamber, the seed chamber and the rooted cannon
    puls, glut = models["pulskern"], models["pulsglut"]
    puls.location = polar(PULS_AT[0], PULS_AT[1], CHAMBER_FLOOR)
    glut.location = polar(PULS_AT[0], PULS_AT[1], CHAMBER_FLOOR + 2.6)
    kammer = [models["kernkammer"].name, models["kernringe"].name, puls.name, glut.name]
    render(cam, os.path.join(E, "ZEKISAE_PULSKERN.png"), polar(PULS_AT[0] + 9, PULS_AT[1] + 40, CHAMBER_FLOOR + 5),
           polar(PULS_AT[0], PULS_AT[1], CHAMBER_FLOOR + 2), lens=28, show=kammer, key_light=False)
    plattform, herz, kern = models["forschungsplattform"], models["herzgeruest"], models["samenkern"]
    plattform.location = KEIM_PLATFORM
    kern.scale = (4, 4, 4)
    baby = models["babysamen"]
    baby.location = polar(70, 250, 25)
    baby.scale = (3, 3, 3)
    ringe = models["herzringe"]
    keim = [plattform.name, herz.name, ringe.name, kern.name, baby.name]
    render(cam, os.path.join(E, "ZEKISAE_SAMENKAMMER.png"), (9.5, -80, -4.6), (-0.6, -60, -5.0), lens=25, show=keim)
    render(cam, os.path.join(E, "ZEKISAE_SAMENKERN.png"), (9, -14, 5), (0, 0, 0), lens=40, show=[herz.name, ringe.name, kern.name])
    roots = models["wurzeln"]
    rooted = ensemble[:6] + [roots.name]
    render(cam, os.path.join(E, "ZEKISAE_WURZELN.png"), (900, -800, 700), (0, 0, 250), lens=38, show=rooted)
    mount(False)
    sun = bpy.data.objects["Sonne"].data
    for (key, _, _), ob, eye, look in zip(MODULES, mods, ((7.5, 17, 3.2), (2.5, 19, 2.8), (19, 1, 10.4)), ((-3, 2, 4.2), (-1, -3, 6.2), (-6, -2, 8.8))):
        lamps = []
        for spot, watt in (("licht0", 5200), ("licht1", 1400)):
            p = ANCHORS[key][spot]["position"]
            lamp = bpy.data.objects.new(spot, bpy.data.lights.new(spot, "POINT"))
            lamp.data.energy, lamp.data.color, lamp.data.use_shadow, lamp.location = watt, (1.0, 0.86, 0.68), False, (-p["x"], -p["z"], p["y"])
            bpy.context.scene.collection.objects.link(lamp)
            lamps.append(lamp)
        show = [ob.name]
        if key == "navigation":
            models["sternkarte"].location, models["sternkarte"].scale = (0, 0, ANCHORS[key]["karte"]["position"]["y"]), (3, 3, 3)
            show.append(models["sternkarte"].name)
        sun.energy = 0.6
        render(cam, os.path.join(E, dict(kontrolle="ZEKISAE_KONTROLLE", start="ZEKISAE_START", navigation="ZEKISAE_NAVI")[key] + ".png"), eye, look, lens=17, show=show, key_light=False)
        sun.energy = 4.5
        for lamp in lamps:
            bpy.data.objects.remove(lamp, do_unlink=True)
    models["sternkarte"].location, models["sternkarte"].scale = (5000, 5000, 5000), (1, 1, 1)
    mount(True)
    scn = bpy.context.scene
    scn.render.film_transparent = True
    os.makedirs(os.path.join(SHIPLOG, "map"), exist_ok=True)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 1300
    cam.location, cam.rotation_euler = (0, -3000, 330), (math.radians(90), 0, 0)
    for o in scn.objects:
        if o.type == "MESH":
            o.hide_render = o.name not in ensemble[:6]
    scn.render.resolution_x = scn.render.resolution_y = 256
    scn.render.filepath = os.path.join(SHIPLOG, "map", "isae.png")
    bpy.ops.render.render(write_still=True)
    cam.data.type = "PERSP"
    scn.render.film_transparent = False
    if PREVIEWS:
        os.makedirs(PREVIEWS, exist_ok=True)
        render(cam, os.path.join(PREVIEWS, "isae_gesamt.png"), (1700, -1500, 1000), (0, 0, 300), (1600, 1000), lens=36, show=ensemble)
        render(cam, os.path.join(PREVIEWS, "isae_kern_aussen.png"), (260, -230, 120), (0, 0, 20), (1600, 1000), lens=32, show=ensemble[:2])
        render(cam, os.path.join(PREVIEWS, "isae_muendung.png"), (200, -260, 1000), (0, 0, 780), (1600, 1000), lens=32, show=ensemble[:2])
        render(cam, os.path.join(PREVIEWS, "fokuskanone.png"), (130, -160, 80), (0, 0, 30), (1600, 1000), lens=32, show=[focus.name])
        render(cam, os.path.join(PREVIEWS, "kernkammer.png"), polar(25, TUNNEL_AZ - 25, CHAMBER_FLOOR + 6), (0, 0, -2), (1600, 1000), lens=20,
               show=[models["kernkammer"].name, models["kernringe"].name], key_light=False)
        render(cam, os.path.join(PREVIEWS, "pulskern.png"), polar(PULS_AT[0] + 9, PULS_AT[1] + 40, CHAMBER_FLOOR + 5),
               polar(PULS_AT[0], PULS_AT[1], CHAMBER_FLOOR + 2), (1600, 1000), lens=28, show=kammer, key_light=False)
        render(cam, os.path.join(PREVIEWS, "samenkammer.png"), (70, -95, 30), (0, -25, -15), (1600, 1000), lens=30, show=keim)
        render(cam, os.path.join(PREVIEWS, "samenkern.png"), (9, -14, 5), (0, 0, 0), (1600, 1000), lens=40, show=[herz.name, ringe.name, kern.name])
        render(cam, os.path.join(PREVIEWS, "verwurzelt.png"), (900, -800, 700), (0, 0, 250), (1600, 1000), lens=38, show=rooted)
        render(cam, os.path.join(PREVIEWS, "sonde_wiege.png"), (60, -80, 830), (0, 0, 795), (1600, 1000), lens=32, show=ensemble[:6])
        stern = models["sternwurzeln"]
        baby.location, baby.scale = (0, 0, 0), (1, 1, 1)
        render(cam, os.path.join(PREVIEWS, "sternwurzeln.png"), (9, -12, 6), (0, 0, 0), (1600, 1000), lens=35, show=[stern.name, baby.name])
    mount(False)
    models["sonde"].location, models["sonde"].scale = (0, 0, 0), (1, 1, 1)
    for o in (puls, glut, plattform, baby):
        o.location = (0, 0, 0)
    kern.scale = baby.scale = (1, 1, 1)
    for c in copies:
        bpy.data.objects.remove(c, do_unlink=True)
    models["sternkarte"].location = (0, 0, 0)
    if pictures:      # normals and box-mapped UVs are most of the size, and Blender can work them out itself
        for ob in models.values():
            while ob.data.uv_layers:
                ob.data.uv_layers.remove(ob.data.uv_layers[0])
            select(ob)
            bpy.ops.mesh.customdata_custom_splitnormals_clear()
    bpy.data.orphans_purge(do_recursive=True)
    os.makedirs(os.path.dirname(BLEND), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True)
    print("saved", BLEND)


main()
