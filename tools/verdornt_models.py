# -*- coding: utf-8 -*-
"""
Blender models of "Verdornt" (Zeki.Verdornt). Run with Blender 4.2 LTS:

    blender -b -P tools/verdornt_models.py -- path/to/Zeki.Verdornt [path/to/previews]

Everything that exists in the game (Nomai computers, lamps, the bramble seed, nodes, vines of Dark Bramble) is
NOT modelled; New Horizons copies those. Modelled here are the bodies of Dornenkranz - each one "like Dark
Bramble, only different" - and the Nomai buildings of the three lost Nomai.

Outputs
  * <mod>/assets/models/*.obj (+.mtl)   loaded by the DLL (Models.cs)
  * <mod>/assets/models/anchors.json    spots on the models (Unity coordinates) for verdornt_build.py
  * <mod>/planets/assets/shiplog/...     ship log pictures rendered with Cycles
  * Zeki.Verdornt.Source/blender/Verdornt.blend
  * previews (optional second argument)

Coordinates: Blender Z-up -> Unity (-x, z, -y), as in tools/isae_models.py. 1 unit = 1 metre.
Material names are the contract with the DLL (Models.cs): DornRinde, DornEis, DornGlut, DornKristall,
NomaiHuelle, NomaiKupfer (opaque) and Keimlicht, Sternlicht, NomaiLeuchten (glow).
"""
import json
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
MOD = os.path.abspath(ARGS[0] if ARGS else os.path.join(os.path.dirname(__file__), "..", "Zeki.Verdornt"))
PREVIEWS = os.path.abspath(ARGS[1]) if len(ARGS) > 1 else None
OUT = os.path.join(MOD, "assets", "models")
SHIPLOG = os.path.join(MOD, "planets", "assets", "shiplog")
BLEND = os.path.join(os.path.dirname(MOD), "Zeki.Verdornt.Source", "blender", "Verdornt.blend")

TAU = math.tau
ANCHORS = {}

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


def tube(name, points, radius, mat, res=10, bevel=4, taper=False, radii=None):
    """A round tube along points. taper: thin out to a point at both ends (vines; no end caps needed).
    radii: one radius factor per point instead (roots: thick at the core, thin at the tip)."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = bevel
    cu.resolution_u = res
    cu.use_fill_caps = not taper
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(points) - 1)
    n = len(points)
    for i, (bp, p) in enumerate(zip(sp.bezier_points, points)):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = "AUTO"
        if radii is not None:
            bp.radius = radii[i]
        elif taper:
            bp.radius = max(0.02, min(1.0, min(i, n - 1 - i) / 3.0))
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


# settings of the wear pass; None: models stay new
ALTER, ALTER_FOR = {"strength": 1.0, "rubble": True}, {"Wortkern": {"strength": 0.5, "breaks": 0.0}, "Ausguck_Lift": {"strength": 0.6, "breaks": 0.0}}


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
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    # boolean cuts (portals, portholes) leave sub-millimetre slivers whose normals can flip
    bpy.ops.mesh.dissolve_degenerate(threshold=0.002)
    bpy.ops.object.mode_set(mode="OBJECT")
    panel_pass(ob)   # hull plating with seams (nomai_kit)
    if ALTER is not None:
        altern(ob, **{**ALTER, **ALTER_FOR.get(name, {})})   # wear and tear (nomai_alter)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.cube_project(cube_size=uv_size, scale_to_bounds=False)
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    # sharp edges (thorn bases, vine caps) keep their own normals; averaged normals there point backwards
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(50))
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


# ------------------------------------------------------------------------------------------ materials
def materials():
    """Preview colours; in game the DLL takes the bark from Dark Bramble's vines where it can (Models.cs)."""
    return {
        "bark": material("DornRinde", (0.075, 0.07, 0.045), 0.0, 0.9),
        "ice": material("DornEis", (0.55, 0.68, 0.78), 0.1, 0.25),
        "ember": material("DornGlut", (1.0, 0.3, 0.08), 0.0, 0.4, (1.0, 0.25, 0.05), 6.0),
        "crystal": material("DornKristall", (0.52, 0.35, 0.85), 0.2, 0.15, (0.45, 0.25, 0.9), 0.8),
        "hull": material("NomaiHuelle", (0.46, 0.36, 0.28), 0.5, 0.45),
        "copper": material("NomaiKupfer", (0.72, 0.43, 0.22), 0.8, 0.35),
        "seed": material("Keimlicht", (0.7, 1.0, 0.75), 0.0, 0.3, (0.55, 1.0, 0.6), 8.0),
        "star": material("Sternlicht", (1.0, 0.85, 0.5), 0.0, 0.3, (1.0, 0.8, 0.4), 12.0),
        "nomai_glow": material("NomaiLeuchten", (0.5, 0.82, 1.0), 0.0, 0.3, (0.4, 0.78, 1.0), 7.0),
        "glass": glass_material(),
    }


def glass_material():
    m = material("NomaiGlas", (0.75, 0.9, 1.0), 0.0, 0.05)
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Alpha"].default_value = 0.25
    m.blend_method = "BLEND"
    return m


# ------------------------------------------------------------------------------------------ bramble pieces
def random_axis(rnd):
    z = rnd.uniform(-1, 1)
    a = rnd.uniform(0, TAU)
    s = math.sqrt(1 - z * z)
    return Vector((s * math.cos(a), s * math.sin(a), z))


def thorned_tube(name, points, radius, mat, thorn_every=3, thorn_scale=2.4, rnd=None, res=5):
    """A bramble vine through points, with pairs of thorns."""
    parts = [tube(name, points, radius, mat, res=res, bevel=2, taper=True)]
    for i in range(1, len(points) - 1, thorn_every):
        p, q = Vector(points[i]), Vector(points[i + 1])
        side = (q - p).cross(Vector(p).normalized() if Vector(p).length > 0.01 else Vector((0, 0, 1)))
        if side.length < 0.01:
            side = Vector((1, 0, 0))
        side.normalize()
        for sgn in (1, -1):
            d = side * sgn + (q - p).normalized() * 0.4
            parts.append(cone_along(f"{name}_t{i}{sgn}", p + side * sgn * radius * 0.8, d, radius * thorn_scale, radius * 0.45, 0.05, mat, 6))
    return parts


def great_circle_vine(name, R, radius, mat, rnd, sink=0.3, waves=7, amp=0.04, n=64, arc=1.0, avoid=(), res=5):
    """A vine along a (partial) great circle around the body, bulging in and out of the surface.
    avoid: (direction, angular radius) areas the circle must stay clear of (camp, arrival seed)."""
    margin = radius / R + 0.05
    for _ in range(200):
        axis = random_axis(rnd)
        if all(abs(math.pi / 2 - axis.angle(d)) > w + margin for d, w in avoid):
            break
    ref = axis.cross(Vector((0, 0, 1)) if abs(axis.z) < 0.9 else Vector((1, 0, 0))).normalized()
    other = axis.cross(ref)
    start = rnd.uniform(0, TAU)
    phase = rnd.uniform(0, TAU)
    pts = []
    for i in range(n + (0 if arc < 1 else 1)):
        u = start + TAU * arc * i / n
        d = ref * math.cos(u) + other * math.sin(u)
        r = R * (1 + amp * math.sin(waves * u + phase)) + radius * (1 - 2 * sink)
        pts.append(d * r)
    return thorned_tube(name, pts, radius, mat, 3, res=res)


def surface_thorns(name, R, count, length, mat, rnd, exclude=(), base=0.12, skip=None):
    parts = []
    for k in range(count):
        d = random_axis(rnd)
        if any(d.angle(e) < w for e, w in exclude) or (skip is not None and skip(d)):
            continue
        L = length * rnd.uniform(0.5, 1.4)
        parts.append(cone_along(f"{name}{k}", d * R * 0.99, d + random_axis(rnd) * 0.25, L, L * base, 0.08, mat, 7))
    return parts


def displaced_ball(name, R, mat, strength, scale, seed, flats=(), subdiv=5):
    """An icosphere with cloudy displacement; areas in flats (direction, angular radius[, planar]) stay at exactly R,
    or, if planar, on the tangent plane at R (the camp is built flat, so the ground under it must be flat too)."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=R)
    ob = link(name, bm, mat)
    tex = bpy.data.textures.new(name + "_noise", "CLOUDS")
    tex.noise_scale = scale
    tex.noise_depth = 3
    random.seed(seed)
    m = ob.modifiers.new("disp", "DISPLACE")
    m.texture = tex
    m.strength = strength
    m.mid_level = 0.5
    m.texture_coords = "OBJECT"
    select(ob)
    bpy.ops.object.modifier_apply(modifier="disp")
    for v in ob.data.vertices:
        d = v.co.normalized()
        for f, w, *planar in flats:
            a = d.angle(f)
            if a < w * 1.6:
                k = 1.0 if a < w else 1 - (a - w) / (w * 0.6)
                k = k * k * (3 - 2 * k)
                level = R / math.cos(min(a, w)) if planar and planar[0] else R
                v.co = v.co.lerp(d * level, k)
    return ob


# ------------------------------------------------------------------------------------------ bramble cores and remains
def basis(c):
    """Two unit vectors perpendicular to c and to each other."""
    c = Vector(c).normalized()
    u = c.cross(Vector((0, 0, 1)) if abs(c.z) < 0.9 else Vector((1, 0, 0))).normalized()
    return u, c.cross(u)


def bramble_core(name, R, M, rnd, light):
    """The great bramble in the middle of a planet: 30-40 woven vines around a glowing sphere (0.7 R), whose
    light shows through the gaps."""
    parts = [sphere(name + "_licht", R * 0.7, (0, 0, 0), light, seg=32, rings=16)]
    for k in range(rnd.randint(30, 40)):
        # few points and a coarse ring: the cores are many vines, and the DLL reads every vertex at load time
        parts += great_circle_vine(f"{name}_ranke{k}", R * rnd.uniform(0.85, 1.05), R * rnd.uniform(0.04, 0.08), M["bark"], rnd,
                                   sink=0.5, waves=rnd.randint(5, 9), amp=0.07, n=48, arc=rnd.uniform(0.6, 1.0), res=2)
    return parts


def roots(name, R_core, targets, M, rnd, rise=4.0):
    """Roots from the core to every target: tapering, slightly bent, forked once, ending in 3-5 grip fingers that
    spread from the target and climb rise metres outwards (through and over the remains they hold)."""
    parts = []
    for k, t in enumerate(targets):
        t = Vector(t)
        start = t.normalized() * R_core * 0.9
        length = (t - start).length
        u, w = basis(t)
        bend = (u * math.cos(rnd.uniform(0, TAU)) + w * math.sin(rnd.uniform(0, TAU))).normalized() * length * 0.08
        n = 9
        pts = [start.lerp(t, i / (n - 1)) + bend * math.sin(math.pi * i / (n - 1)) for i in range(n)]
        r0 = 0.12 * R_core
        radii = [1.0 - 0.67 * i / (n - 1) for i in range(n)]
        parts.append(tube(f"{name}{k}", pts, r0, M["bark"], res=4, bevel=2, radii=radii))
        # the fork: a side branch from the middle, 30-60 % of the root's length
        mid = pts[n // 2]
        side = (u * rnd.uniform(-1, 1) + w * rnd.uniform(-1, 1)).normalized()
        tip = mid + (t - mid).normalized() * length * rnd.uniform(0.15, 0.3) + side * length * rnd.uniform(0.15, 0.3)
        branch = [mid.lerp(tip, i / 5) for i in range(6)]
        parts.append(tube(f"{name}{k}_ast", branch, r0 * 0.5, M["bark"], res=4, bevel=2, radii=[1 - 0.9 * i / 5 for i in range(6)]))
        # the grip: fingers along the sphere of the target, climbing outwards
        rt = t.length
        f = length * 0.25
        for j in range(rnd.randint(3, 5)):
            a = TAU * j / 5 + rnd.uniform(-0.3, 0.3)
            d = u * math.cos(a) + w * math.sin(a)
            finger = [(t.normalized() + d * (s / 5) * f / rt).normalized() * (rt + rise * min(1.0, s / 3)) for s in range(6)]
            parts.append(tube(f"{name}{k}_f{j}", finger, r0 * 0.4, M["bark"], res=3, bevel=2, radii=[1 - 0.85 * s / 5 for s in range(6)]))
    return parts


def crust_shard(name, R, centre_dir, ang, thickness, mat, rnd, flats=(), rough=0.04):
    """A piece of a planet's crust: a thick spherical-shell cap of angular radius ang (rad) around centre_dir,
    its top at R with displacement (rough x R), its bottom at R - thickness, its rim jagged (+-15 %). flats (direction, angle)
    stay at exactly R (building sites)."""
    c = Vector(centre_dir).normalized()
    u, w = basis(c)
    nr = max(8, int(ang * R / 5))
    ns = max(24, min(160, int(TAU * ang * R / 6)))
    ph = [rnd.uniform(0, TAU) for _ in range(3)]
    off = Vector((rnd.uniform(-50, 50), rnd.uniform(-50, 50), rnd.uniform(-50, 50)))
    bm = bmesh.new()

    def point(i, j, top):
        az = TAU * j / ns
        edge = ang * (1 + 0.1 * math.sin(3 * az + ph[0]) + 0.05 * math.sin(7 * az + ph[1]) + 0.03 * math.sin(13 * az + ph[2]))
        a = edge * i / nr
        d = c * math.cos(a) + (u * math.cos(az) + w * math.sin(az)) * math.sin(a)
        if top:
            r = R + rough * R * noise.noise(d * 3 + off)
            for f, fw in flats:
                fa = d.angle(Vector(f))
                if fa < fw * 1.6:
                    k = 1.0 if fa < fw else 1 - (fa - fw) / (fw * 0.6)
                    r = r + (R - r) * k
        else:
            r = R - thickness + 0.25 * thickness * noise.noise(d * 5 + off)
        return d * r

    tops = [[bm.verts.new(point(i, j, True)) for j in range(ns)] for i in range(1, nr + 1)]
    bots = [[bm.verts.new(point(i, j, False)) for j in range(ns)] for i in range(1, nr + 1)]
    ct, cb = bm.verts.new(point(0, 0, True)), bm.verts.new(point(0, 0, False))
    for j in range(ns):
        j2 = (j + 1) % ns
        bm.faces.new((ct, tops[0][j], tops[0][j2]))
        bm.faces.new((cb, bots[0][j2], bots[0][j]))
        for i in range(nr - 1):
            bm.faces.new((tops[i][j], tops[i + 1][j], tops[i + 1][j2], tops[i][j2]))
            bm.faces.new((bots[i][j2], bots[i + 1][j2], bots[i + 1][j], bots[i][j]))
        bm.faces.new((tops[-1][j], bots[-1][j], bots[-1][j2], tops[-1][j2]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link(name, bm, mat)


def direction(lat, lon):
    la, lo = math.radians(lat), math.radians(lon)
    return Vector((math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)))


def surface_anchor(group, name, R, d, up=0.0, face=None):
    """A spot on a body's surface, with the outward normal (Unity coordinates)."""
    p = d * (R + up)
    anchor(group, name, p, face=face, normal=d)


# ------------------------------------------------------------------------------------------ the bodies
# Every planet of Dornenkranz is a great bramble in the middle whose roots hold what is left of the planet
# (spec 2026-10-11, section 2). Each one is broken to a different degree.
PREVIEW_NEAR = {}   # key -> (camera position, target) for the close-up preview
SITES = {}          # "group.name" -> Blender point on the ground (stations are built there, in planet coordinates)


def top_anchor(group, name, ob, d, up=0.0):
    """An anchor on the outer surface of ob in direction d (a ray from far outside), with the radial normal."""
    d = Vector(d).normalized()
    hit, loc, _, _ = ob.ray_cast(d * 5000, -d)
    assert hit, f"{group}.{name}: no ground in that direction"
    surface_anchor(group, name, loc.length, d, up)
    SITES[f"{group}.{name}"] = Vector(loc)
    return loc


def site_frame(key, toward_point=None):
    """A frame standing on the ground at SITES[key]: local z outwards, local y towards toward_point (if given)."""
    p = SITES[key]
    up = p.normalized()
    if toward_point is None:
        return Matrix.Translation(p) @ up.to_track_quat("Z", "Y").to_matrix().to_4x4()
    fwd = Vector(toward_point) - p
    fwd = (fwd - up * fwd.dot(up)).normalized()
    x = fwd.cross(up).normalized()
    m = Matrix(((x.x, fwd.x, up.x, p.x), (x.y, fwd.y, up.y, p.y), (x.z, fwd.z, up.z, p.z), (0, 0, 0, 1)))
    return m


def toward(a, b, t):
    """The direction t radians from a on the great circle towards b."""
    a, b = Vector(a).normalized(), Vector(b).normalized()
    perp = (b - a * a.dot(b)).normalized()
    return (a * math.cos(t) + perp * math.sin(t)).normalized()


def place_caps(rnd, n, ang_range, gap, R, fixed=(), tries=20000):
    """Directions and angular radii of n caps on a sphere, gap metres apart at least."""
    caps = list(fixed)
    for _ in range(tries):
        if len(caps) >= n:
            break
        d, a = random_axis(rnd), rnd.uniform(*ang_range)
        if all(d.angle(c) > a + ca + gap / R for c, ca in caps):
            caps.append((d, a))
    assert len(caps) == n, f"only {len(caps)} of {n} caps fit"
    return caps


def shard_thorns(name, ob, c, ang, count, mat, rnd, tip=None, length=(8, 22)):
    """Thorns growing out of the top of a shard (optionally with glowing tips)."""
    parts = []
    for k in range(count):
        d = toward(c, random_axis(rnd), rnd.uniform(0.1, 0.8) * ang)
        hit, loc, _, _ = ob.ray_cast(d * 5000, -d)
        if not hit:
            continue
        L = rnd.uniform(*length)
        parts.append(cone_along(f"{name}{k}", loc - d * 0.5, d + random_axis(rnd) * 0.25, L, L * 0.13, 0.08, mat, 7))
        if tip is not None:
            parts.append(sphere(f"{name}{k}_spitze", L * 0.06, loc + d * L * 0.92, tip, seg=8, rings=4))
    return parts


# ---------------------------------------------------------------- Erstling: an ice crust torn by canyons
ERSTLING_R = 260.0
ERSTLING_LAGER = direction(32, 70)
ERSTLING_ANKUNFT = direction(26, 52)
ERSTLING_SHELL = 40.0      # thickness of the ice crust
ERSTLING_CORE = 100.0
CANYON_CLEAR = 0.35        # rad: no canyon comes this close to the camp or the arrival seed (Review Focus 2)


def arc_points(axis, start, arc, n):
    u, w = basis(axis)
    return [u * math.cos(start + arc * i / n) + w * math.sin(start + arc * i / n) for i in range(n + 1)]


def thick_shell(ob, inner):
    """Gives an open, displaced surface its thickness by pushing a copy of every vertex radially down to the radius
    inner, with straight radial walls along the open rims. Unlike solidify it cannot fold or twist."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    rim = [e for e in bm.edges if e.is_boundary]
    outer = list(bm.faces)
    low = {v: bm.verts.new(v.co.normalized() * inner) for v in list(bm.verts)}
    for f in outer:
        bm.faces.new([low[v] for v in reversed(f.verts)])
    for e in rim:
        f = e.link_faces[0]
        a, b = e.verts
        loop = list(f.verts)
        i = loop.index(a)
        if loop[(i + 1) % len(loop)] is not b:  # walk the rim the other way round than its face does
            a, b = b, a
        bm.faces.new((b, a, low[a], low[b]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()


def erstling_canyons(rnd):
    """Six canyons along great-circle arcs; the first is the widest (the lab lies below it)."""
    canyons = []
    for k in range(6):
        for _ in range(2000):
            width = 85.0 if k == 0 else rnd.uniform(35, 65)
            dirs = arc_points(random_axis(rnd), rnd.uniform(0, TAU), rnd.uniform(0.6, 1.2), 24)
            half = width / 2 / ERSTLING_R
            if any(d.angle(p) < CANYON_CLEAR + half for d in dirs for p in (ERSTLING_LAGER, ERSTLING_ANKUNFT)):
                continue
            if any(d.angle(e) < 0.3 for c in canyons for d in dirs[::3] for e in c["dirs"][::3]):
                continue
            break
        else:
            raise AssertionError("no room for canyon %d" % k)
        widths = [max(3.0, width * math.sin(math.pi * i / (len(dirs) - 1)) ** 0.5) for i in range(len(dirs))]
        canyons.append({"dirs": dirs, "widths": widths, "width": width})
    return canyons


def in_canyon(d, canyons, margin=8.0):
    return any(d.angle(e) < (w / 2 + margin) / ERSTLING_R for c in canyons for e, w in zip(c["dirs"], c["widths"]))


def erstling(M):
    """The arrival planet: an ice crust, still almost whole, torn by six canyons down to its glowing bramble core.
    Roots climb the canyon walls and grip the rims. The camp and the arrival seed keep their places."""
    rnd = random.Random(11)
    G = "erstling"
    flats = ((ERSTLING_LAGER, 0.19, True), (ERSTLING_ANKUNFT, 0.07))
    canyons = erstling_canyons(rnd)
    for c in canyons:  # Review Focus 2: the camp stands on solid crust
        for d in c["dirs"]:
            assert d.angle(ERSTLING_LAGER) >= CANYON_CLEAR and d.angle(ERSTLING_ANKUNFT) >= CANYON_CLEAR, "canyon under the camp"
    # the canyons are faces taken out of the crust; solidify then gives the crust its thickness and the canyons walls
    shell = displaced_ball("erstling_kruste", ERSTLING_R, M["ice"], 34, ERSTLING_R * 0.16, 11, flats, subdiv=7)
    bm = bmesh.new()
    bm.from_mesh(shell.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if in_canyon(f.calc_center_median().normalized(), canyons, 0.0)], context="FACES")
    # clean the canyon rims: no single triangles sticking out and no faces touching at a corner only (solidify
    # turns those into twisted walls)
    for _ in range(4):
        spikes = [f for f in bm.faces if sum(1 for e in f.edges if len(e.link_faces) == 1) >= 2]
        corners = {f for v in bm.verts if len(v.link_faces) and not v.is_manifold for f in v.link_faces}
        gone = set(spikes) | corners
        if not gone:
            break
        bmesh.ops.delete(bm, geom=list(gone), context="FACES")
    # round the jagged rims a little (keeping each vertex's height)
    rim = [v for v in bm.verts if v.is_boundary]
    for _ in range(4):
        r = {v: v.co.length for v in rim}
        bmesh.ops.smooth_vert(bm, verts=rim, factor=0.6, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        for v in rim:
            v.co = v.co.normalized() * r[v]
    bm.to_mesh(shell.data)
    bm.free()
    thick_shell(shell, ERSTLING_R - ERSTLING_SHELL)
    # the lab's root plate at the core, below the widest canyon
    lab = canyons[0]["dirs"][12]
    teller = crust_shard("labor_teller", ERSTLING_CORE + 18, lab, 0.2, 8, M["bark"], rnd, flats=((lab, 0.14),), rough=0.0)
    surface_anchor(G, "ankunft", ERSTLING_R, ERSTLING_ANKUNFT)
    surface_anchor(G, "lager", ERSTLING_R, ERSTLING_LAGER)
    top_anchor(G, "labor", teller, lab)
    top_anchor(G, "wortkern2", teller, toward(lab, canyons[0]["dirs"][14], 0.12))
    rim = canyons[1]["dirs"][12]
    across = rim.cross(canyons[1]["dirs"][13] - canyons[1]["dirs"][11]).normalized()
    top_anchor(G, "wortkern1", shell, (rim * ERSTLING_R + across * (canyons[1]["widths"][12] / 2 + 6)).normalized())
    rim2 = canyons[2]["dirs"][8]
    across2 = rim2.cross(canyons[2]["dirs"][9] - canyons[2]["dirs"][7]).normalized()
    top_anchor(G, "schrift1", shell, (rim2 * ERSTLING_R + across2 * (canyons[2]["widths"][8] / 2 + 5)).normalized())
    ANCHORS[G]["radius"] = ERSTLING_R

    parts = [shell, teller] + bramble_core("erstling_kern", ERSTLING_CORE, M, rnd, M["nomai_glow"])
    # roots under the crust (seen through the canyons), up the canyon walls, and under the lab plate
    under = [d * (ERSTLING_R - ERSTLING_SHELL - 12) for d in (random_axis(rnd) for _ in range(40)) if not in_canyon(d, canyons, 0)]
    parts += roots("erstling_wurzel", ERSTLING_CORE, under[:28], M, rnd, rise=0.0)
    walls = []
    for c in canyons:
        for i in (6, 12, 18):
            d, w = c["dirs"][i], c["widths"][i]
            side = d.cross(c["dirs"][i + 1] - c["dirs"][i - 1]).normalized() * (w / 2 - 2) * rnd.choice((-1, 1))
            walls.append((d * (ERSTLING_R - 14) + side))
    parts += roots("erstling_klammer", ERSTLING_CORE, walls, M, rnd, rise=16.0)
    parts += roots("erstling_teller", ERSTLING_CORE, [toward(lab, random_axis(rnd), 0.15) * (ERSTLING_CORE + 12) for _ in range(4)], M, rnd)
    # vines over the crust, spanning the canyons
    excl = [(f, w * 1.3) for f, w, *_ in flats]
    for k in range(6):
        parts += great_circle_vine(f"vine{k}", ERSTLING_R, rnd.uniform(7, 13), M["bark"], rnd, sink=0.35, arc=rnd.uniform(0.35, 0.8), avoid=excl)
    # ice: clusters of slanted crystal shards on the crust
    for k in range(60):
        c = random_axis(rnd)
        if any(c.angle(e) < w for e, w in excl) or in_canyon(c, canyons):
            continue
        for j in range(rnd.randint(4, 9)):
            d = (c + random_axis(rnd) * 0.06).normalized()
            L = rnd.uniform(8, 30)
            lean = (d + random_axis(rnd) * 0.6).normalized()
            parts.append(cone_along(f"eis{k}_{j}", d * (ERSTLING_R - 4), lean, L, L * rnd.uniform(0.25, 0.45), L * 0.03, M["ice"], 5))
    gone = lambda d: in_canyon(d, canyons)  # noqa: E731
    parts += surface_thorns("eisdorn", ERSTLING_R, 70, 38, M["ice"], rnd, excl, skip=gone)
    parts += surface_thorns("dorn", ERSTLING_R, 60, 26, M["bark"], rnd, excl, skip=gone)
    ob = join("Erstling", parts, uv_size=12.0)
    PREVIEW_NEAR["erstling"] = (lab * (ERSTLING_R + 160) + across * 120, lab * (ERSTLING_CORE + 20))
    return ob


# ---------------------------------------------------------------- Glutdorn: slabs hanging over the glowing core
GLUT_R = 220.0
GLUT_CORE = 90.0
GLUT_THICK = 25.0


def glutdorn(M):
    """Fourteen slabs of the broken crust hang on roots over a bramble core that glows like lava. Root bridges join
    some of them; the Glutwerk's own bridge spans the gap to the node slab."""
    rnd = random.Random(23)
    G = "glutdorn"
    werk = direction(20, 40)
    gap_m = 32.0
    knoten = toward(werk, direction(-10, 60), 0.32 + 0.26 + gap_m / GLUT_R)
    caps = place_caps(rnd, 14, (0.18, 0.3), 15, GLUT_R, fixed=((werk, 0.32), (knoten, 0.26)))
    # flat ground for the Glutwerk, the node, and the strip the bridge slides over
    flat = {0: ((werk, 0.09), (toward(werk, knoten, 0.32 * 0.7), 0.1)), 1: ((knoten, 0.09), (toward(knoten, werk, 0.26 * 0.75), 0.07))}
    slabs = [crust_shard(f"scholle{k}", GLUT_R, d, a, GLUT_THICK, M["bark"], rnd, rough=0.015, flats=flat.get(k, ()))
             for k, (d, a) in enumerate(caps)]
    # anchors: the Glutwerk, the node slab, the ends of the Glutwerk bridge, texts and word cores on other slabs
    top_anchor(G, "werk", slabs[0], werk)
    top_anchor(G, "knoten_scholle", slabs[1], knoten)
    top_anchor(G, "knoten", slabs[1], toward(knoten, werk, -0.08), up=40.0)
    top_anchor(G, "bruecke_ein", slabs[0], toward(werk, knoten, 0.32 * 0.88))
    top_anchor(G, "bruecke_aus", slabs[1], toward(knoten, werk, 0.26 * 0.88))
    for name, k in (("schrift1", 3), ("schrift2", 6), ("wortkern1", 9), ("wortkern2", 12)):
        top_anchor(G, name, slabs[k], caps[k][0])
    ANCHORS[G]["radius"] = GLUT_R
    parts = list(slabs) + bramble_core("glut_kern", GLUT_CORE, M, rnd, M["ember"])
    targets = []
    for d, a in caps:
        for j in range(2):
            targets.append(toward(d, random_axis(rnd), a * 0.4) * (GLUT_R - GLUT_THICK - 2))
    parts += roots("glut_wurzel", GLUT_CORE, targets, M, rnd, rise=GLUT_THICK + 3)
    # root bridges between neighbouring slabs (not across the Glutwerk gap: that bridge is the Glutwerk's own)
    pairs = sorted(((caps[i][0].angle(caps[j][0]) - caps[i][1] - caps[j][1], i, j) for i in range(len(caps)) for j in range(i + 1, len(caps))
                    if (i, j) != (0, 1)))
    for n, (_, i, j) in enumerate(pairs[:6]):
        (ci, ai), (cj, aj) = caps[i], caps[j]
        t0, t1 = ai * 0.85, ci.angle(cj) - aj * 0.85
        pts = [toward(ci, cj, t0 + (t1 - t0) * s / 10) * (GLUT_R - 2.5) for s in range(11)]
        parts.append(tube(f"bruecke{n}", pts, 3.5, M["bark"], res=4, bevel=3))
    # ember cracks over the slabs and glowing thorn tips
    for k, ((d, a), ob) in enumerate(zip(caps, slabs)):
        if k < 2:
            continue
        pts = []
        p, heading = d, random_axis(rnd)
        for i in range(12):
            hit, loc, _, _ = ob.ray_cast(p * 5000, -p)
            if not hit or (pts and (loc - pts[-1]).length > 10):
                break
            pts.append(loc + p * 0.4)
            heading = (heading + random_axis(rnd) * 0.15).normalized()
            q = toward(p, heading, 0.025)
            if q.angle(d) < a * 0.6:
                p = q
        if len(pts) > 2:
            parts.append(tube(f"riss{k}", pts, rnd.uniform(0.6, 1.0), M["ember"], res=2, bevel=1))
        parts += shard_thorns(f"glutdorn{k}_", ob, d, a, 5, M["bark"], rnd, tip=M["ember"], length=(10, 26))
    ob = join("Glutdorn", parts, uv_size=12.0)
    mid = toward(werk, knoten, (0.32 + werk.angle(knoten) - 0.26) / 2)
    PREVIEW_NEAR["glutdorn"] = (mid * (GLUT_R + 230) + werk.cross(knoten).normalized() * 90, mid * (GLUT_R - 40))
    return ob


# ---------------------------------------------------------------- Nebelranke: a ring of islands in the fog
NEBEL_R = 640.0
NEBEL_CORE = 220.0


def nebelranke(M):
    """The gas giant: deep in the green fog (New Horizons) a bramble core, around it a tilted ring of twelve islands
    of the old surface, held by roots; the giant drifting vines loop between them."""
    rnd = random.Random(37)
    G = "nebelranke"
    n = Vector((math.sin(math.radians(25)), 0, math.cos(math.radians(25))))
    u, w = basis(n)
    islands = []
    for k in range(12):
        az = math.radians(k * 30 + rnd.uniform(-8, 8))
        d = (u * math.cos(az) + w * math.sin(az) + n * rnd.uniform(-0.08, 0.08)).normalized()
        r = rnd.uniform(420, 560)
        across = 220 if k == 0 else rnd.uniform(130, 200)
        thick = rnd.uniform(25, 40)
        ob = crust_shard(f"insel{k}", r, d, across / 2 / r, thick, M["bark"], rnd, rough=0.01, flats=((d, 22 / r),) if k in (0, 3) else ())
        islands.append((d, r, thick, across / 2 / r, ob))
    top_anchor(G, "station", islands[0][4], islands[0][0])
    top_anchor(G, "knoten", islands[3][4], islands[3][0], up=40.0)
    for name, k in (("schrift1", 2), ("schrift2", 8), ("wortkern1", 5), ("wortkern2", 10)):
        top_anchor(G, name, islands[k][4], islands[k][0])
    ANCHORS[G]["radius"] = max(r for _, r, _, _, _ in islands) + 5
    parts = [i[4] for i in islands] + bramble_core("nebel_kern", NEBEL_CORE, M, rnd, M["seed"])
    targets = [toward(d, random_axis(rnd), a * 0.4) * (r - t - 2) for d, r, t, a, _ in islands for _ in range(2)]
    parts += roots("nebel_wurzel", NEBEL_CORE, targets, M, rnd, rise=8.0)
    for k, (d, r, t, a, ob) in enumerate(islands):
        parts += shard_thorns(f"inseldorn{k}_", ob, d, a, 4, M["bark"], rnd, length=(8, 18))
    for k in range(4):
        parts += great_circle_vine(f"ranke{k}", NEBEL_R * rnd.uniform(0.95, 1.15), rnd.uniform(8, 12), M["bark"], rnd,
                                   sink=0.5, waves=5, amp=0.12, n=72, arc=rnd.uniform(0.3, 0.75))
    for k in range(10):
        c = random_axis(rnd) * NEBEL_R * rnd.uniform(0.5, 1.0)
        parts.append(sphere(f"samenleuchte{k}", rnd.uniform(4, 9), c, M["seed"], seg=12, rings=6))
    ob = join("Nebelranke", parts, uv_size=16.0)
    d0, r0 = islands[0][0], islands[0][1]
    PREVIEW_NEAR["nebelranke"] = (d0 * (r0 + 260) + n * 260, d0 * r0)
    return ob


# ---------------------------------------------------------------- Hohlsamen: splinters of a husk in a root net
HOHL_R = 300.0
HOHL_CORE = 110.0


def hohlsamen(M):
    """A giant seed, almost eaten: only ten splinters of its husk and six broken ribs are left, caught in a dense net
    of roots around a crystal core; crystal thorns grow out of the core."""
    rnd = random.Random(41)
    G = "hohlsamen"
    obs = direction(15, 120)
    caps = place_caps(rnd, 10, (0.15, 0.27), 20, HOHL_R, fixed=((obs, 0.3),))
    splinters = [crust_shard(f"splitter{k}", HOHL_R, d, a, 22, M["bark"], rnd, rough=0.02, flats=((d, 0.1),) if k == 0 else ())
                 for k, (d, a) in enumerate(caps)]
    top_anchor(G, "observatorium", splinters[0], obs)
    for name, k in (("schrift1", 2), ("schrift2", 5), ("wortkern1", 7), ("wortkern2", 9)):
        top_anchor(G, name, splinters[k], caps[k][0])
    kn = toward(obs, direction(-30, 200), 0.6)
    surface_anchor(G, "knoten", HOHL_CORE + 60, kn)
    ANCHORS[G]["radius"] = HOHL_R
    parts = list(splinters) + bramble_core("hohl_kern", HOHL_CORE, M, rnd, M["crystal"])
    targets = [toward(d, random_axis(rnd), a * 0.4) * (HOHL_R - 24) for d, a in caps]
    parts += roots("hohl_halt", HOHL_CORE, targets, M, rnd, rise=26.0)
    free = [random_axis(rnd) * rnd.uniform(150, 290) for _ in range(30)]
    parts += roots("hohl_netz", HOHL_CORE, free, M, rnd, rise=0.0)
    for k, t in enumerate(free):
        parts.append(cone_along(f"netzdorn{k}", t, t.normalized() + random_axis(rnd) * 0.3, rnd.uniform(8, 18), 2.2, 0.05, M["bark"], 6))
    # broken ribs of the husk, hanging in the net
    for k in range(6):
        lon = rnd.uniform(0, 360)
        lat0 = rnd.uniform(-70, 40)
        pts = [direction(lat0 + i * rnd.uniform(5, 7), lon) * (HOHL_R - 6) for i in range(8)]
        parts.append(tube(f"rippe{k}", pts, rnd.uniform(5, 8), M["bark"], res=5, bevel=2, taper=True))
    for k in range(30):
        d = random_axis(rnd)
        L = rnd.uniform(40, 120)
        parts.append(cone_along(f"kristall{k}", d * HOHL_CORE * 0.95, d + random_axis(rnd) * 0.2, L, L * 0.1, 0.3, M["crystal"], 6))
    ob = join("Hohlsamen", parts, uv_size=12.0)
    PREVIEW_NEAR["hohlsamen"] = (obs * (HOHL_R + 40) + basis(obs)[0] * 200, Vector((0, 0, 0)))
    return ob


HERZ_R = 1100.0


def herzdorn_kaefig(M):
    """The sun-bramble: thick woven vines around the captive star; starlight veins run along some vines."""
    rnd = random.Random(53)
    parts = []
    for k in range(34):
        r = HERZ_R * rnd.uniform(0.93, 1.06)
        thick = rnd.uniform(28, 52)
        parts += great_circle_vine(f"geflecht{k}", r, thick, M["bark"], rnd, sink=0.5, waves=9, amp=0.05, n=80,
                                   arc=rnd.uniform(0.45, 1.0))
    for k in range(10):
        parts += great_circle_vine(f"ader{k}", HERZ_R * 0.9, rnd.uniform(4, 8), M["star"], rnd, sink=0.5, waves=9, amp=0.04, n=64,
                                   arc=rnd.uniform(0.3, 0.7))
    parts += surface_thorns("kronendorn", HERZ_R * 1.05, 60, 260, M["bark"], rnd, base=0.1)
    ob = join("Herzdorn_Kaefig", parts, uv_size=30.0)
    ANCHORS.setdefault("herzdorn", {})["radius"] = HERZ_R
    return ob


AUSGUCK_LANDING = -22.0


def ausguck(M):
    """The Nomai lookout high above the system: a deck with a keel, the system pool, a railing, the landing with the
    warp pad below and the lift shaft between them."""
    parts = nomai_deck("deck", 18, M, z=0.0, thick=1.2, keel=13, spokes=8, inlays=(0.5, 0.92))
    parts.append(flat_ring("deck_leuchtring", 14.85, 15.15, -0.06, 0.1, M["nomai_glow"], 128))
    # the lift comes up through a hole at the edge of the deck
    hole = polar(15.5, 180)
    holed = [p for p in parts if p.name in ("deck", "deck_rand", "deck_intarsie1", "deck_unterband", "deck_leuchtring")]
    for p in holed:
        cut(p, [cylinder(p.name + "_liftloch", 2.75, 2.75, -3, 2, M["hull"], 32, at=(hole.x, hole.y, 0))])
    parts.append(torus("liftloch_rand", 2.85, 0.12, 0.04, M["copper"], 48, 6, matrix=Matrix.Translation(hole)))
    parts += ring_railing("gelaender", (0, 0, 0), 17.55, 0.22, M, gaps=((180, 10),))
    landing = polar(12, 180, AUSGUCK_LANDING)
    parts += nomai_deck("landung", 6, M, z=0.0, thick=0.8, spokes=6, inlays=(0.42, 0.75), at=landing)
    parts.append(tube("strebe", [landing + Vector((3, 0, -0.8)), polar(4, 180, -8), polar(1, 180, -12)], 0.6, M["hull"], radii=[0.8, 1.0, 1.2]))
    for k in range(4):
        a = 180 + (k - 1.5) * 9
        parts.append(tube(f"schacht{k}", [polar(15.5 + 0.0, a, AUSGUCK_LANDING), polar(15.5, a, 3)], 0.16, M["copper"]))
        parts.append(sphere(f"schacht_knauf{k}", 0.22, polar(15.5, a, 3.15), M["copper"], seg=10, rings=6))
    ob = join("Ausguck", parts, uv_size=6.0)
    G = "ausguck"
    anchor(G, "becken", polar(7, 0), face=(0, 0, 0))
    anchor(G, "warp", landing)
    anchor(G, "steinplatz", polar(11, 300), face=(0, 0, 0))
    anchor(G, "lift_unten", polar(15.5, 180, AUSGUCK_LANDING))
    anchor(G, "lift_oben", polar(15.5, 180, 0))
    anchor(G, "landung", landing)
    for k in range(6):
        a = k * 60.0 + 30
        deko(G, f"torch_{k + 1}", polar(16.4, a), target=(0, 0, 0))
    deko(G, "torch_landung_a", landing + polar(4.8, 90), target=landing)
    deko(G, "torch_landung_b", landing + polar(4.8, 270), target=landing)
    deko(G, "potted_tree_1", polar(12.5, 60), target=(0, 0, 0))
    deko(G, "bench_1", polar(13.0, 120), target=(0, 0, 0))
    deko(G, "bench_2", polar(13.0, 240), target=(0, 0, 0))
    ANCHORS[G]["deckRadius"] = 18.0
    return ob


# ------------------------------------------------------------------------------------------ Nomai buildings
TUBE_R = 0.55   # inner radius of a marble tube (the marble is 0.45 m)


def record_tube(name, points, slots, frame=None):
    """Anchors of a marble tube: its path (Unity points, in the frame of the model) and the arc length of each slot."""
    lengths = [0.0]
    for a, b in zip(points, points[1:]):
        lengths.append(lengths[-1] + (Vector(b) - Vector(a)).length)
    ANCHORS["roehre_" + name] = {"pfad": [unity(p) for p in points], "mulden": {k: round(lengths[i], 3) for k, i in slots.items()},
                                 "rahmen": frame or "Koerper"}


def marble_tube(name, points, slots, M, frame=None, record_matrix=None):
    """An open Nomai orb track (copper channel, glowing sockets at the slots); the marble itself is the DLL's.
    record_matrix: the transform the finished model gets (its anchors must be in the exported frame)."""
    record_tube(name, [record_matrix @ Vector(p) for p in points] if record_matrix else points, slots, frame)
    return orb_channel(name, points, slots, M, radius=TUBE_R)


def dome(name, at, r, door_az, M, house=None, **kw):
    """A Nomai hut (nomai_kit.bulb_hut) or, with house=(sides, tiers), a polygonal Nomai house (nomai_kit.nomai_house):
    the floor inside lies HUT_PLINTH above at either way."""
    if house:
        sides, tiers = house
        return nomai_house(name, at, r * 1.1, door_az, M, sides=sides, tiers=tiers, style=kw.get("style", 0))
    return bulb_hut(name, at, r, door_az, M, **kw)


def deko(group, name, p, normal=None, target=None):
    """A spot for a prop the build script copies from the game (deko_<kind>_<n>: torch, shelf, vase_thick, ...).
    target: the point its front faces (Blender, same frame)."""
    extra = {"ziel": unity(target)} if target is not None else {}
    anchor(group, "deko_" + name, p, normal=normal, **extra)


def lager_frame():
    """Camp frame: local z = the outward normal at the camp spot on Erstling, origin on the surface."""
    d = ERSTLING_LAGER
    return Matrix.Translation(d * ERSTLING_R) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()


def to_planet(objs, frame):
    for o in objs:
        o.data.transform(frame)
    return objs


def lager(M):
    """The camp of Hyssop, Rue and Tansy on Erstling (built in a local frame, exported in planet coordinates):
    a Nomai deck with three huts, the core cave behind its gate and the orb track that opens it."""
    F = lager_frame()
    parts = nomai_deck("plattform", 26, M, z=0.0, thick=1.4, spokes=12, inlays=(0.3, 0.9))
    parts.append(flat_ring("plattform_leuchtring", 17.85, 18.15, -0.06, 0.1, M["nomai_glow"], 128))
    parts += ring_railing("gelaender", (0, 0, 0), 25.55, 0.22, M, gaps=((345, 8), (210, 11), (95, 12), (30, 12), (270, 12)))
    for i, az in enumerate((30, 150, 270)):
        parts += dome(f"huette{i}", polar(14, az), 6.0, az + 180, M, style=i, house=(None, (6, 2), (8, 1))[i])
    # walkway from the platform to the core cave
    steg_dir = polar(1, 345)
    steg_side = Vector((-steg_dir.y, steg_dir.x, 0))
    parts.append(box("steg", (5.7, 3.4, 0.5), polar(28.05, 345, -0.25), M["hull"], rot=(0, 0, math.radians(345))))
    for sx in (-1, 1):
        edge = [polar(25.4, 345) + steg_side * 1.55 * sx, polar(30.8, 345) + steg_side * 1.55 * sx]
        parts.append(box(f"steg_kante{sx}", (5.4, 0.16, 0.08), (edge[0] + edge[1]) / 2 + Vector((0, 0, 0.02)), M["copper"], rot=(0, 0, math.radians(345))))
        rail = [polar(25.6, 345) + steg_side * 1.62 * sx, polar(30.6, 345) + steg_side * 1.62 * sx]
        parts += railing(f"steg_gelaender{sx}", rail, M, h=1.05)
    # the core cave: a great Nomai dome half sunk into the ice, its portal facing the camp; the gate stands in the portal
    cave_c = polar(39.5, 345, -HUT_PLINTH)
    parts += bulb_hut("kernhoehle", cave_c, 7.5, 165, M, H=8.6, ribs=12, portholes=0, door_w=3.4, door_h=4.8)
    parts.append(lathe("kernhoehle_fundament", [(0, -7.0), (9.2, -7.0), (8.95, -HUT_PLINTH - 0.45), (0, -HUT_PLINTH - 0.45)], M["hull"], 64,
                       at=polar(39.5, 345)))
    parts.append(lathe("kernsockel", [(0, 0), (0.95, 0), (0.95, 0.15), (0.55, 0.35), (0.42, 0.85), (0.8, 1.0), (0.8, 1.1), (0, 1.1)],
                       M["copper"], 24, at=polar(41.0, 345)))
    # the orb track that opens the gate
    tor_pfad = [polar(21, a, 1.1) for a in range(318, 362, 4)]
    parts += marble_tube("tor", tor_pfad, {"ruhe": 0, "offen": len(tor_pfad) - 1}, M, record_matrix=F)
    for i, p in enumerate(tor_pfad[::3]):
        parts.append(cylinder(f"tor_stuetze{i}", 0.12, 0.16, 0.0, 0.5, M["copper"], 10, at=(p.x, p.y, 0)))
    # the return seed lies in a copper cradle
    parts.append(torus("ruecksamen_wiege", 1.6, 0.2, 0.4, M["copper"], 48, 6, matrix=Matrix.Translation(polar(19, 90))))
    for k in range(3):
        a = 90 + k * 120
        parts.append(tube(f"wiege_klaue{k}", [polar(19, 90) + polar(1.9, a, 0), polar(19, 90) + polar(1.75, a, 0.45), polar(19, 90) + polar(1.3, a, 0.9)],
                          0.09, M["copper"], res=3, bevel=2))
    to_planet(parts, F)
    ob = join("Lager", parts, uv_size=4.0)

    G = "lager"
    up = ERSTLING_LAGER
    def a(name, p, face=None):
        world = F @ Vector(p)
        anchor(G, name, world, face=(F @ Vector(face)) if face is not None else None, normal=up)
    def d(name, p, target):
        deko(G, name, F @ Vector(p), normal=up, target=F @ Vector(target))
    a("mitte", (0, 0, 0))
    a("computer", polar(2.5, 90), face=(0, 0, 0))
    for i, az in enumerate((30, 150, 270)):
        hc = polar(14, az)
        a(f"recorder{i + 1}", hc + polar(1.2, az + 180, HUT_PLINTH), face=hc)
        d(f"shelf_{i + 1}", hc + polar(4.3, az, HUT_PLINTH), hc)
        d(f"bench_{i + 1}", hc + polar(3.6, az + 60, HUT_PLINTH), hc)
        d(f"vase_thick_{i + 1}", hc + polar(4.0, az - 45, HUT_PLINTH), hc)
        d(f"potted_tree_{i + 1}", hc + polar(4.0, az + 120, HUT_PLINTH), hc)
        d(f"torch_tuer{i + 1}a", hc + polar(8.6, az + 180 + 14), hc)
        d(f"torch_tuer{i + 1}b", hc + polar(8.6, az + 180 - 14), hc)
    for i in range(6):
        a(f"lampe{i + 1}", polar(23.5, i * 60 + 15))
        d(f"torch_{i + 1}", polar(23.4, i * 60 + 15), (0, 0, 0))
    d("treepot_1", polar(7.0, 0), (0, 0, 0))
    d("treepot_2", polar(7.0, 240), (0, 0, 0))
    d("torch_hoehle_a", polar(41.0, 345) + polar(3.2, 75, 0.0), polar(41.0, 345))
    d("torch_hoehle_b", polar(41.0, 345) + polar(3.2, 255, 0.0), polar(41.0, 345))
    a("becken", polar(11, 210), face=(0, 0, 0))
    a("stein1", polar(12.5, 120), face=(0, 0, 0))
    a("ruecksamen", polar(19, 90, 0.4))
    a("torzu", polar(33.2, 345))
    a("torauf", polar(33.2, 345, -5.4))   # the gate sinks into the floor
    a("kern", polar(41.0, 345, 1.5))
    a("hoehle", polar(38.0, 345, 0.0))
    a("turm", polar(36, 210))
    ANCHORS[G]["rahmen"] = {"normal": unity_dir(ERSTLING_LAGER)}
    return ob


def lager_tor(M):
    """The gate of the core cave: a pointed Nomai door leaf with the eye of the Nomai on it; the DLL lifts it when
    the marble lies in the slot "offen". Origin = its bottom centre, the leaf in the x-z plane."""
    I = Matrix.Identity(4)
    parts = [lancet_solid("tor_blatt", 3.7, 5.1, -0.25, 0.25, I, M["hull"])]
    for y in (-0.27, 0.27):
        rim = [Vector((x * 0.94, y, z * 0.95 + 0.08)) for x, z in lancet_outline(3.7, 5.1)]
        parts.append(tube(f"tor_rand{y}", rim, 0.07, M["copper"], res=3, bevel=2))
    # the eye: two arcs around a glowing pupil, rays above it
    eye = Matrix.Translation((0, -0.3, 2.9)) @ Matrix.Rotation(math.pi / 2, 4, "X")
    for s in (-1, 1):
        lid = [eye @ Vector((x, s * 0.42 * math.cos(x / 0.95 * math.pi / 2), 0)) for x in (-0.95 + 0.19 * i for i in range(11))]
        parts.append(tube(f"tor_lid{s}", lid, 0.06, M["copper"], res=3, bevel=2))
    parts.append(sphere("tor_licht", 0.24, (0, -0.32, 2.9), M["nomai_glow"], seg=16, rings=8))
    parts.append(torus("tor_iris", 0.32, 0.05, 0, M["copper"], 24, 6, matrix=eye))
    for k in range(5):
        a = math.radians(50 + 20 * k)
        p0, p1 = Vector((math.cos(a) * 0.7, -0.29, 2.9 + math.sin(a) * 0.7)), Vector((math.cos(a) * 1.15, -0.29, 2.9 + math.sin(a) * 1.15))
        parts.append(tube(f"tor_strahl{k}", [p0, p1], 0.04, M["copper"], res=2, bevel=2))
    return join("Lager_Tor", parts, uv_size=3.0)


def warpturm(M):
    """A warp tower of the three: three columns twisting up around a copper needle, bound by rings, on a Nomai deck;
    the warp pad (NH) sits in the middle of the deck, the orb track winds around the foot. Built upright at the
    origin; the build script stands it on the surface."""
    parts = nomai_deck("sockel", 6.0, M, z=0.3, thick=1.3, spokes=6, inlays=(0.42, 0.72))
    for k in range(3):
        a = k * 120
        col = [polar(4.6, a, 0.3), polar(3.2, a + 20, 9), polar(1.6, a + 40, 19), polar(0.3, a + 60, 28)]
        parts.append(tube(f"saeule{k}", col, 0.38, M["hull"], res=8, bevel=4, radii=[1.25, 1.0, 0.85, 0.6]))
        parts.append(lathe(f"saeulenfuss{k}", [(0, 0.3), (0.85, 0.3), (0.85, 0.5), (0.55, 0.9), (0, 0.95)], M["copper"], 16, at=polar(4.6, a)))
    parts.append(lathe("nadel", [(0, 0.3), (0.45, 0.3), (0.3, 8), (0.22, 20), (0.14, 27.5), (0.35, 28.2), (0.2, 28.9), (0, 30.5)], M["copper"], 16))
    for i, z in enumerate((7, 13, 19, 25)):
        rr = 3.6 - z * 0.11
        parts.append(torus(f"ring{i}", rr, 0.16, z, M["copper"], 48, 6))
        parts.append(torus(f"ring_licht{i}", rr - 0.18, 0.05, z, M["nomai_glow"], 48, 6))
    parts.append(sphere("spitze", 0.9, (0, 0, 29.6), M["nomai_glow"], scale=(1, 1, 1.3), seg=16, rings=8))
    for k in range(3):
        a = k * 120 + 60
        parts.append(tube(f"kaefig{k}", [polar(0.25, a, 28.2), polar(1.2, a, 29.4), polar(0.15, a, 31.0)], 0.06, M["copper"], res=3, bevel=2))
    pfad = [polar(5.1, a, 1.0 + a / 300 * 1.6) for a in range(0, 301, 12)]
    parts += marble_tube("turm", pfad, {"ruhe": 0, "wach": len(pfad) - 1}, M, frame="Turm")
    for i, p in enumerate(pfad[::4]):
        parts.append(cylinder(f"bahn_stuetze{i}", 0.1, 0.14, 0.3, p.z - 0.6, M["copper"], 10, at=(p.x, p.y, 0)))
    ob = join("Warpturm", parts, uv_size=3.0)
    G = "turm"
    anchor(G, "warp", (0, 0, 0.35))
    anchor(G, "spitze", (0, 0, 29.6))
    anchor(G, "computer", polar(3.0, 300, 0.3), face=(0, 0, 0))
    return ob


def ausguck_lift(M):
    """The lift platform of the Ausguck with its own orb track (the DLL moves both). Origin = deck of the lift."""
    parts = nomai_deck("liftdeck", 2.4, M, z=0.0, thick=0.35, spokes=4, inlays=(0.45, 0.78))
    pfad = [polar(1.9, a, 1.0) for a in range(60, 121, 10)]
    parts += marble_tube("lift", pfad, {"unten": 0, "oben": len(pfad) - 1}, M, frame="Lift")
    for i, p in enumerate((pfad[0], pfad[-1])):
        parts.append(cylinder(f"lift_stuetze{i}", 0.1, 0.14, 0.0, 0.45, M["copper"], 10, at=(p.x, p.y, 0)))
    return join("Ausguck_Lift", parts, uv_size=2.0)


def strudel(M):
    """The thorn vortex in the middle of the Samenschlund: spiralling vines around a glowing eye."""
    rnd = random.Random(61)
    parts = [sphere("auge", 2.2, (0, 0, 0), M["seed"], seg=24, rings=12)]
    for k in range(7):
        phase = k * TAU / 7
        pts = []
        for i in range(40):
            t = i / 39
            r = 2.8 + 13 * t
            a = phase + t * 4.5
            pts.append(Vector((r * math.cos(a), r * math.sin(a), (t - 0.5) * 6 * math.sin(phase * 2))))
        parts += thorned_tube(f"spirale{k}", pts, 0.9 - 0.4 * (k % 2), M["bark"], 3, rnd=rnd)
    return join("Strudel", parts, uv_size=4.0)


def planetenkern(M, name, mat):
    """A planet core: the heart of a planet's seed (the item the player carries, about 0.8 m)."""
    parts = [sphere("kern", 0.24, (0, 0, 0), mat, seg=24, rings=12)]
    for k in range(8):
        d = direction((k % 2) * 50 - 25, k * 45)
        parts.append(cone_along(f"schuppe{k}", d * 0.2, d, 0.3, 0.1, 0.01, M["bark"], 8))
    parts.append(torus("ring", 0.3, 0.02, 0, mat, 32, 4, matrix=Matrix.Rotation(0.5, 4, "X")))
    return join(name, parts, uv_size=0.5)


def ground_disc(name, r_in, r_out, z, mat, rings, seg):
    """A flat ring on the ground, finely divided so the DLL can bend it onto the terrain. Normals point up."""
    bm = bmesh.new()
    grid = [[bm.verts.new(((r_in + (r_out - r_in) * i / rings) * math.cos(TAU * j / seg),
                           (r_in + (r_out - r_in) * i / rings) * math.sin(TAU * j / seg), z)) for j in range(seg)]
            for i in range(rings + 1)]
    for i in range(rings):
        for j in range(seg):
            bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][(j + 1) % seg], grid[i][(j + 1) % seg]))
    return link(name, bm, mat)


def ground_strip(name, a_deg, r0, r1, w0, w1, z, mat, steps=16):
    """A tapering streak on the ground from radius r0 to r1 in direction a_deg, divided along its length."""
    bm = bmesh.new()
    d = polar(1, a_deg)
    side = Vector((-d.y, d.x, 0))
    rows = []
    for k in range(steps + 1):
        t = k / steps
        c = d * (r0 + (r1 - r0) * t) + Vector((0, 0, z))
        w = w0 + (w1 - w0) * t
        rows.append((bm.verts.new(c + side * w), bm.verts.new(c - side * w)))
    for k in range(steps):
        (l0, r_0), (l1, r_1) = rows[k], rows[k + 1]
        bm.faces.new((l0, r_0, r_1, l1))
    return link(name, bm, mat, smooth=False)


def krater(M):
    """
    The crater the seed tore into Timber Hearth (origin = crater floor centre, about 75 m across with its ejecta):
    a torn rim of earth about 6 m high, a scorched floor with glowing cracks, peeled-up slabs, rubble, splinters and
    dark streaks of thrown earth. The ground parts are finely divided: in game the DLL bends the whole crater onto
    the terrain it measured (CrashSite.cs), so it lies on slopes instead of floating or vanishing in them.
    """
    rnd = random.Random(71)
    earth = material("Erdreich", (0.25, 0.18, 0.11), 0.0, 0.95)
    burnt = material("Brandspur", (0.06, 0.05, 0.045), 0.0, 1.0)
    parts = []
    # the rim: a real crater profile (steep inside, a long slope outside) swept around, its crest radius and height
    # wobbling so it looks torn, not turned. Profile order like torus(): outward, over the crest, inward, under.
    profile = [(17, -2.5), (17, -0.2), (13, 0.8), (9, 2.2), (5, 4.2), (2, 6.2), (0, 6.8), (-2, 6.0), (-5, 3.5),
               (-8, 0.5), (-10, -1.5), (-10, -2.5)]
    bm = bmesh.new()
    seg = 144
    ph = [rnd.uniform(0, TAU) for _ in range(4)]
    rows = []
    for i in range(seg):
        a = TAU * i / seg
        R = 30 + 1.8 * math.sin(3 * a + ph[0]) + 0.9 * math.sin(7 * a + ph[1])
        tall = 1 + 0.22 * math.sin(4 * a + ph[2]) + 0.12 * math.sin(13 * a + ph[3])
        row = []
        for dr, z in profile:
            z = z * tall + (rnd.uniform(-0.35, 0.35) if z > 0 else 0)
            rr = R + dr + (rnd.uniform(-0.4, 0.4) if -10 < dr < 17 else 0)
            row.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), z)))
        rows.append(row)
    ring = len(profile)
    for i in range(seg):
        A, B = rows[i], rows[(i + 1) % seg]
        for j in range(ring):
            bm.faces.new((A[j], B[j], B[(j + 1) % ring], A[(j + 1) % ring]))
    parts.append(link("rand", bm, earth))
    # the scorched floor and the glowing cracks running out from the seed
    parts.append(ground_disc("boden", 0.5, 27, 0.15, burnt, 26, 96))
    for k in range(9):
        a = k * 40 + rnd.uniform(-12, 12)
        parts.append(ground_strip(f"riss{k}", a, 15, rnd.uniform(22, 26), 0.45, 0.08, 0.3, M["seed"], 10))
    # thrown earth outside the rim
    for k in range(18):
        a = k * 20 + rnd.uniform(-8, 8)
        parts.append(ground_strip(f"streifen{k}", a, 34, rnd.uniform(52, 68), rnd.uniform(3, 5), 0.4, 0.12, burnt, 20))
    # slabs of ground, peeled up and leaning outwards
    for k in range(12):
        a = k * 30 + rnd.uniform(-10, 10)
        p = polar(rnd.uniform(33, 38), a, 1.5)
        parts.append(box(f"scholle{k}", (rnd.uniform(5, 9), rnd.uniform(3, 5), 1.2), p, earth,
                         rot=(0, math.radians(rnd.uniform(25, 50)), math.radians(a))))
    for k in range(110):
        a = rnd.uniform(0, 360)
        size = rnd.uniform(1.0, 5.0)
        parts.append(box(f"brocken{k}", (size, size * rnd.uniform(0.5, 1), size * rnd.uniform(0.4, 0.9)),
                         polar(rnd.uniform(26, 52), a, rnd.uniform(0, 1.5)), earth if k % 3 else M["bark"],
                         rot=(rnd.uniform(0, 1), rnd.uniform(0, 1), rnd.uniform(0, 6))))
    for k in range(20):
        a = rnd.uniform(0, 360)
        d = (polar(1, a, 0) + Vector((0, 0, rnd.uniform(0.4, 1.4)))).normalized()
        parts.append(cone_along(f"splitter{k}", polar(rnd.uniform(18, 34), a, 0), d, rnd.uniform(5, 12), 0.8, 0.05, M["bark"], 6))
    return join("Krater", parts, uv_size=4.0)


def absperrung(M):
    """A Hearthian barrier with a sign: wooden posts, a rope, a board. Origin = ground centre."""
    wood = material("HolzHearth", (0.45, 0.3, 0.18), 0.0, 0.8)
    parts = []
    posts = [polar(4.5, a) for a in (-40, -15, 15, 40)]
    for i, p in enumerate(posts):
        parts.append(cylinder(f"pfosten{i}", 0.12, 0.12, 0, 1.3, wood, 12, at=(p.x, p.y, 0)))
    parts.append(tube("seil", [p + Vector((0, 0, 1.1)) for p in posts], 0.03, wood))
    parts.append(box("schild", (1.6, 0.08, 0.9), polar(4.6, 0, 1.6), wood, rot=(0, 0, math.radians(90))))
    parts.append(cylinder("schildpfahl", 0.07, 0.07, 0, 1.2, wood, 8, at=tuple(polar(4.6, 0))))
    ob = join("Absperrung", parts, uv_size=1.0)
    anchor("absperrung", "schild", polar(4.6, 0, 1.6), face=(0, 0, 1.6))
    return ob


def eiszapfen(M):
    """A cluster of ice thorns for the Splittergang dimension (about 30 m). Origin = root."""
    rnd = random.Random(83)
    parts = [sphere("wurzel", 3.5, (0, 0, 0), M["bark"], scale=(1, 1, 0.7), seg=16, rings=8)]
    for k in range(16):
        d = random_axis(rnd)
        L = rnd.uniform(8, 26)
        parts.append(cone_along(f"zapfen{k}", d * 2.5, d, L, L * 0.14, 0.05, M["ice"], 6))
    return join("Eiszapfen", parts, uv_size=4.0)


# ------------------------------------------------------------------------------------------ the stations (0.2.0)
# Built like the camp: in a frame standing on the planet (site_frame), exported in planet coordinates, so the
# anchors can be used by New Horizons directly. Spec 2026-10-11, section 3.1.
def station_anchors(group, F, up):
    def a(name, p, face=None):
        anchor(group, name, F @ Vector(p), face=(F @ Vector(face)) if face is not None else None, normal=up)
    return a


def station_deko(group, F, up):
    def d(name, p, target=(0, 0, 0)):
        deko(group, name, F @ Vector(p), normal=up, target=F @ Vector(target))
    return d


def wurzellabor(M):
    """Hyssop's root lab on the root plate at Erstling's core: a Nomai hut the roots have grown into. A root breaks
    through the wall and holds the overgrown translator above the work table."""
    F = site_frame("erstling.labor")
    up = SITES["erstling.labor"].normalized()
    parts = nomai_deck("boden", 9.3, M, z=0.0, thick=0.6, spokes=12, inlays=(0.86, 0.93))
    parts += dome("huette", (0, 0, 0), 6.0, 270, M, style=3, house=(6, 1))
    root = [polar(17, 110, -7), polar(13, 106, 2), polar(8.5, 102, 5.2), polar(5, 100, 3.6), polar(2.9, 98, 1.6)]
    parts.append(tube("wurzel", root, 1.1, M["bark"], res=6, bevel=3, radii=[1.0, 0.9, 0.7, 0.45, 0.2]))
    for k in range(5):  # side roots creeping over the floor
        a0 = 110 + k * 12
        parts.append(tube(f"kriecher{k}", [polar(9.5, a0, -0.2), polar(7, a0 - 8, 0.15), polar(5.5, a0 - 20, 0.1)], 0.35, M["bark"],
                          res=4, bevel=2, radii=[1.0, 0.6, 0.15]))
    to_planet(parts, F)
    ob = join("Wurzellabor", parts, uv_size=3.0)
    a = station_anchors("wurzellabor", F, up)
    d = station_deko("wurzellabor", F, up)
    z = HUT_PLINTH
    a("mitte", (0, 0, 0))
    a("computer1", polar(3.6, 200, z), face=(0, 0, z))
    a("computer2", polar(8.6, 320), face=(0, 0, 0))
    a("computer3", polar(8.6, 62), face=(0, 0, 0))
    a("uebersetzer", polar(2.9, 98, 1.0))
    a("schrift", polar(12.5, 165), face=(0, 0, 0))
    d("table_1", polar(3.0, 75, z), (0, 0, z))
    d("shelf_1", polar(4.4, 150, z), (0, 0, z))
    d("vase_broken_1", polar(4.2, 25, z), (0, 0, z))
    d("bowl_1", polar(2.6, 45, z), (0, 0, z))
    d("staff_1", polar(4.6, 235, z), (0, 0, z))
    d("torch_tuer_a", polar(8.2, 255), (0, 0, 0))
    d("torch_tuer_b", polar(8.2, 285), (0, 0, 0))
    d("torch_1", polar(8.4, 0), (0, 0, 0))
    d("torch_2", polar(8.4, 180), (0, 0, 0))
    return ob


def glutwerk(M):
    """The Glutwerk on Glutdorn's largest slab: a Nomai heat tower with copper fins over the bulb of a boiler that
    drew the core's heat, on a deck with an ember inlay."""
    F = site_frame("glutdorn.werk", SITES["glutdorn.bruecke_ein"])
    up = SITES["glutdorn.werk"].normalized()
    parts = nomai_deck("sockel", 7.2, M, z=0.3, thick=1.3, spokes=8, inlays=(0.62, 0.86), glow="ember")
    parts.append(lathe("kessel", [(0, 0.3), (2.3, 0.3), (3.0, 1.4), (3.35, 3.1), (3.1, 4.9), (2.2, 6.3), (1.6, 6.8), (0, 6.95)], M["copper"], 48))
    for z, rr in ((1.5, 3.05), (3.1, 3.4), (4.9, 3.15)):
        parts.append(torus(f"kessel_band{z}", rr, 0.13, z, M["hull"], 48, 6))
    for k in range(4):
        a = k * 90 + 45
        parts.append(sphere(f"kessel_auge{k}", 0.45, polar(3.3, a, 3.1), M["ember"], scale=(1, 1, 1.4), seg=12, rings=8))
        parts.append(torus(f"kessel_augenrand{k}", 0.5, 0.08, 0, M["copper"], 24, 6,
                           matrix=Matrix.Translation(polar(3.36, a, 3.1)) @ polar(1, a).to_track_quat("Z", "Y").to_matrix().to_4x4()))
    parts.append(lathe("turm", [(0, 6.5), (1.75, 6.5), (1.6, 9.5), (1.25, 16.5), (1.05, 19.6), (1.55, 19.9), (1.65, 20.3), (0, 20.45)], M["hull"], 32))
    for k in range(8):
        az = k * 45 + 22.5
        parts.append(fin(f"rippe{k}", [(1.35, 8.0), (3.2, 9.2), (3.5, 15.2), (2.6, 19.0), (1.1, 19.4)], 0.2, az, M["copper"]))
    parts += [torus("krone", 2.2, 0.3, 20.2, M["copper"], 48, 6), sphere("glut", 1.2, (0, 0, 21.4), M["ember"], scale=(1, 1, 1.3), seg=16, rings=8)]
    for k in range(4):
        a = k * 90
        parts.append(tube(f"krone_kaefig{k}", [polar(2.0, a, 20.3), polar(1.6, a + 20, 21.6), polar(0.2, a + 40, 22.9)], 0.07, M["copper"], res=3, bevel=2))
    rohr = [Vector((0, 2.8, 3.0)), Vector((0, 6.5, 1.4)), Vector((0, 10, 0.4))]
    parts.append(tube("rohr", rohr, 0.45, M["copper"], res=6, bevel=3))
    for k, t in enumerate((0.3, 0.6)):
        p = Vector((0, 2.8 + 7.2 * t, 3.0 - 2.6 * t))
        parts.append(torus(f"rohr_flansch{k}", 0.6, 0.12, 0, M["hull"], 24, 6, matrix=Matrix.Translation(p) @ Matrix.Rotation(math.radians(-78), 4, "X")))
    to_planet(parts, F)
    ob = join("Glutwerk", parts, uv_size=3.0)
    a = station_anchors("glutwerk", F, up)
    d = station_deko("glutwerk", F, up)
    a("mitte", (0, 0, 0))
    a("computer1", polar(5.6, 200, 0.3), face=(0, 0, 0))
    a("computer2", polar(5.6, 330, 0.3), face=(0, 0, 0))
    a("recorder1", polar(5.6, 50, 0.3), face=(0, 0, 0))
    a("schrift", polar(11.5, 135), face=(0, 0, 0))
    for k, az in enumerate((150, 265, 15)):
        d(f"torch_{k + 1}", polar(6.3, az, 0.3), (0, 0, 0.3))
    d("container_1", polar(4.6, 120, 0.3), (0, 0, 0.3))
    d("box_1", polar(4.7, 235, 0.3), (0, 0, 0.3))
    return ob


def brueckenkopf(M):
    """The bridgehead at the edge of the Glutwerk slab: two Nomai pillars with ember lights, and the orb track that
    runs the bridge."""
    ein, aus = SITES["glutdorn.bruecke_ein"], SITES["glutdorn.bruecke_aus"]
    F = site_frame("glutdorn.bruecke_ein", aus)
    parts = [box("bett", (5.0, 4.0, 0.8), (0, -1.5, 0.0), M["hull"]),
             box("bett_kante", (5.1, 0.18, 0.1), (0, -3.45, 0.42), M["copper"]),
             box("bett_kante2", (5.1, 0.18, 0.1), (0, 0.45, 0.42), M["copper"])]
    for sx in (-1, 1):
        parts += pillar(f"pfeiler{sx}", (2.6 * sx, 0.2, 0.4), 3.9, 0.36, M, glow=M["ember"])
    pfad = [Vector((-3.2 + 6.4 * i / 9, -3.6, 1.2)) for i in range(10)]
    parts += marble_tube("glutbruecke", pfad, {"ein": 0, "aus": len(pfad) - 1}, M, record_matrix=F)
    for i, p in enumerate(pfad[::3]):
        parts.append(cylinder(f"stuetze{i}", 0.12, 0.16, 0.0, 0.55, M["copper"], 10, at=(p.x, p.y, 0)))
    to_planet(parts, F)
    ob = join("Brueckenkopf", parts, uv_size=3.0)
    # the gap the bridge spans, for the build script (the tube moves the deck by "luecke" metres towards "aus")
    gap = (aus - ein).length
    ANCHORS.setdefault("glutbruecke", {})["luecke"] = round(gap + 1.0, 3)
    anchor("glutbruecke", "richtung", ein + (aus - ein).normalized(), normal=(aus - ein).normalized())
    return ob


def glutbruecke(M):
    """The bridge deck, built retracted (pulled back over the slab); the orb track pushes it out over the gap.
    A Nomai walkway with copper railings, ember strips and a keel beam below."""
    ein, aus = SITES["glutdorn.bruecke_ein"], SITES["glutdorn.bruecke_aus"]
    F = site_frame("glutdorn.bruecke_ein", aus)
    gap = (aus - ein).length + 1.0
    length = gap + 4.0
    y0 = -gap - 2.0                   # retracted: the deck's front end lies 2 m past the bridgehead
    parts = [box("deck", (3.2, length, 0.5), (0, y0 + length / 2, 0.7), M["hull"]),
             box("kielbalken", (1.2, length - 0.6, 0.6), (0, y0 + length / 2, 0.2), M["hull"])]
    for sx in (-1, 1):
        parts += railing(f"gelaender{sx}", [Vector((1.45 * sx, y0 + 0.4, 0.95)), Vector((1.45 * sx, y0 + length - 0.4, 0.95))], M, h=1.0)
        parts.append(box(f"leuchtstreifen{sx}", (0.15, length - 1, 0.1), (1.2 * sx, y0 + length / 2, 0.98), M["ember"]))
        parts.append(box(f"kante{sx}", (0.12, length, 0.14), (1.62 * sx, y0 + length / 2, 0.88), M["copper"]))
    for k in range(int(length / 3)):
        parts.append(box(f"querband{k}", (3.25, 0.12, 0.03), (0, y0 + 1.5 + 3 * k, 0.965), M["copper"]))
    to_planet(parts, F)
    return join("Glutbruecke", parts, uv_size=3.0)


def treibstation(M):
    """Rue's drifting station on Nebelranke's largest island: a Nomai deck on stilts with a hut, a railing and tall
    lanterns in the fog."""
    F = site_frame("nebelranke.station")
    up = SITES["nebelranke.station"].normalized()
    parts = nomai_deck("plattform", 9, M, z=3.0, thick=0.5, spokes=6, inlays=(0.68, 0.88))
    parts += ring_railing("gelaender", (0, 0, 0), 8.85, 3.22, M, gaps=((0, 10),))
    for k in range(6):
        p = polar(7.5, k * 60 + 30)
        parts.append(lathe(f"stelze{k}", [(0, -2.6), (0.55, -2.6), (0.55, -2.3), (0.3, -1.9), (0.26, 2.0), (0.4, 2.5), (0, 2.55)], M["copper"], 12,
                           at=(p.x, p.y, 0)))
        parts.append(torus(f"stelze_ring{k}", 0.34, 0.07, 0.2, M["hull"], 16, 6, matrix=Matrix.Translation(p)))
    parts.append(box("rampe", (2.4, 7.0, 0.3), polar(12.0, 0, 1.4), M["hull"], rot=(math.radians(22), 0, math.radians(-90))))
    parts += dome("huette", (0, 0, 3.0), 4.0, 0, M, style=1, house=(8, 1))
    for k, az in enumerate((60, 180, 300)):
        p = polar(8.4, az)
        parts.append(lathe(f"laterne{k}_mast", [(0, 3.0), (0.3, 3.0), (0.3, 3.25), (0.12, 3.6), (0.08, 7.2), (0.2, 7.45), (0, 7.5)],
                           M["copper"], 12, at=(p.x, p.y, 0)))
        parts.append(sphere(f"laterne{k}_licht", 0.5, (p.x, p.y, 8.0), M["seed"], scale=(1, 1, 1.45), seg=12, rings=8))
        for j in range(3):
            b = j * 120
            parts.append(tube(f"laterne{k}_kaefig{j}", [Vector((p.x, p.y, 7.45)) + polar(0.15, b), Vector((p.x, p.y, 8.0)) + polar(0.72, b),
                                                        Vector((p.x, p.y, 8.75)) + polar(0.05, b)], 0.04, M["copper"], res=3, bevel=2))
    to_planet(parts, F)
    ob = join("Treibstation", parts, uv_size=3.0)
    a = station_anchors("treibstation", F, up)
    d = station_deko("treibstation", F, up)
    z = 3.0 + HUT_PLINTH
    a("mitte", (0, 0, 3.0))
    a("computer1", polar(1.8, 180, z), face=(0, 0, z))
    a("computer2", polar(6.8, 100, 3.0), face=(0, 0, 3.0))
    a("recorder1", polar(6.8, 260, 3.0), face=(0, 0, 3.0))
    for k, az in enumerate((60, 180, 300)):
        a(f"laterne{k + 1}", polar(8.4, az, 8.0))
    d("torch_tuer_a", polar(6.4, 16, 3.0), (0, 0, 3.0))
    d("torch_tuer_b", polar(6.4, -16, 3.0), (0, 0, 3.0))
    d("box_1", polar(2.6, 120, z), (0, 0, z))
    d("vase_thin_1", polar(2.8, 235, z), (0, 0, z))
    d("dry_tree_1", polar(6.6, 210, 3.0), (0, 0, 3.0))
    return ob


def kristallobservatorium(M):
    """Tansy's observatory on the largest husk splinter of Hohlsamen: a ring hall of slender Nomai pillars joined by
    pointed arches, open to the sky, crystals growing on its roof ring."""
    F = site_frame("hohlsamen.observatorium")
    up = SITES["hohlsamen.observatorium"].normalized()
    parts = nomai_deck("boden", 12, M, z=0.0, thick=0.8, spokes=12, inlays=(0.45, 0.8))
    parts.append(torus("becken_ring", 3.4, 0.2, 0.05, M["nomai_glow"], 64, 6))
    heads = []
    for k in range(12):
        p = polar(11.0, k * 30)
        parts += pillar(f"saeule{k}", (p.x, p.y, 0.0), 7.0, 0.42, M)
        heads.append(polar(11.0, k * 30, 7.7))
    for k in range(12):
        parts += arch_between(f"bogen{k}", heads[k], heads[(k + 1) % 12], 7.7, 1.15, M, r=0.2)
    parts.append(flat_ring("dach", 10.3, 11.7, 8.9, 0.55, M["hull"], 128))
    parts.append(torus("dach_kante", 11.75, 0.16, 9.2, M["copper"], 128, 6))
    parts.append(torus("dach_innenkante", 10.25, 0.12, 9.2, M["copper"], 128, 6))
    parts.append(torus("dach_licht", 10.4, 0.12, 8.85, M["crystal"], 128, 6))
    for k in range(6):
        p = polar(11.0, k * 60 + 15, 9.45)
        parts.append(cone_along(f"kristall{k}", p, Vector((0, 0, 1)) + polar(0.35, k * 60 + 15), 3.5 + k % 3, 0.6, 0.05, M["crystal"], 6))
    to_planet(parts, F)
    ob = join("Kristallobservatorium", parts, uv_size=3.0)
    a = station_anchors("kristallobservatorium", F, up)
    d = station_deko("kristallobservatorium", F, up)
    a("mitte", (0, 0, 0))
    a("becken", (0, 0, 0))
    for k in range(4):
        a(f"computer{k + 1}", polar(8.2, 45 + 90 * k), face=(0, 0, 0))
    a("stein", polar(5.0, 200), face=(0, 0, 0))
    for k in range(4):
        d(f"torch_{k + 1}", polar(9.4, 90 * k), (0, 0, 0))
    d("bench_1", polar(6.5, 110), (0, 0, 0))
    d("bench_2", polar(6.5, 290), (0, 0, 0))
    return ob


# ------------------------------------------------------------------------------------------ the bramble language (0.2.0)
def spiral(name, centre, r0, r1, turns, plane, mat, radius=0.03, n=60):
    """A glowing script spiral in a plane (plane: two Vectors spanning it)."""
    u, w = plane
    pts = [Vector(centre) + (u * math.cos(TAU * turns * i / n) + w * math.sin(TAU * turns * i / n)) * (r0 + (r1 - r0) * i / n)
           for i in range(n + 1)]
    return [tube(name, pts, radius, mat, res=3, bevel=2, taper=True)] + \
        [sphere(f"{name}_knoten{k}", radius * 2.2, pts[k], mat, seg=8, rings=4) for k in range(6, n, 11)]


def script_marks(prefix, centre, plane, normal, M, rnd):
    """The bramble script: one large spiral with two small ones and short glowing strokes between them, plus thorns."""
    u, w = plane
    parts = spiral(prefix + "_gross", centre, 0.05, 0.55, 2.6, plane, M["seed"])
    for k, (dx, dz) in enumerate(((-0.62, 0.42), (0.6, -0.38))):
        parts += spiral(f"{prefix}_klein{k}", Vector(centre) + u * dx + w * dz, 0.03, 0.22, 1.8, plane, M["seed"], radius=0.022, n=36)
    for k in range(5):
        a = rnd.uniform(0, TAU)
        p0 = Vector(centre) + (u * math.cos(a) + w * math.sin(a)) * rnd.uniform(0.62, 0.8)
        p1 = p0 + (u * math.cos(a + 1.2) + w * math.sin(a + 1.2)) * rnd.uniform(0.12, 0.25)
        parts.append(tube(f"{prefix}_strich{k}", [p0, (p0 + p1) / 2 + Vector(normal) * 0.02, p1], 0.02, M["seed"], res=2, bevel=1, taper=True))
    for k in range(6):
        a = rnd.uniform(0, TAU)
        base = Vector(centre) + (u * math.cos(a) + w * math.sin(a)) * rnd.uniform(0.3, 0.9) - Vector(normal) * 0.05
        parts.append(cone_along(f"{prefix}_dorn{k}", base, Vector(normal) + (u * math.cos(a) + w * math.sin(a)) * 0.5, 0.25, 0.05, 0.005, M["bark"], 5))
    return parts


def dornenschrift(M):
    """A standing slab of bark, about 2.2 x 1.6 m, on whose front (Unity +z) the bramble script grows and glows."""
    rnd = random.Random(91)
    parts = [box("platte", (2.2, 0.3, 1.6), (0, 0, 1.15), M["bark"]),
             tube("wurzel_l", [Vector((-1.0, 0.1, 0.0)), Vector((-0.9, 0.05, 0.5)), Vector((-0.8, 0.0, 0.5))], 0.14, M["bark"], radii=[1, 0.8, 0.3]),
             tube("wurzel_r", [Vector((1.0, 0.1, 0.0)), Vector((0.9, 0.05, 0.5)), Vector((0.8, 0.0, 0.5))], 0.14, M["bark"], radii=[1, 0.8, 0.3]),
             cylinder("fuss", 0.5, 0.7, -0.4, 0.4, M["bark"], 16)]
    parts += script_marks("schrift", (0, -0.17, 1.15), (Vector((1, 0, 0)), Vector((0, 0, 1))), (0, -1, 0), M, rnd)
    return join("Dornenschrift", parts, uv_size=1.0)


def dornenschrift_boden(M):
    """The bramble script grown flat on a disc of bark on the ground, about 2.2 m across."""
    rnd = random.Random(92)
    parts = [cylinder("scheibe", 1.1, 1.2, -0.3, 0.15, M["bark"], 32)]
    parts += script_marks("schrift", (0, 0, 0.17), (Vector((1, 0, 0)), Vector((0, 1, 0))), (0, 0, 1), M, rnd)
    return join("Dornenschrift_Boden", parts, uv_size=1.0)


def verbrambelter_uebersetzer(M):
    """Hyssop's translator, overgrown: a Nomai translator (grip with copper rings, a head of three prongs around the
    lens) with a thin vine wound round it, the lens glowing green. About 0.6 m; origin under the handle."""
    parts = [lathe("griff", [(0, 0), (0.042, 0), (0.038, 0.06), (0.03, 0.3), (0.05, 0.33), (0.034, 0.36), (0, 0.37)], M["hull"], 16)]
    for k, z in enumerate((0.08, 0.16, 0.24)):
        parts.append(torus(f"griffring{k}", 0.034, 0.008, z, M["copper"], 16, 4))
    head = Matrix.Translation((0, 0, 0.47)) @ Matrix.Rotation(math.radians(90), 4, "X")
    parts.append(torus("ring", 0.13, 0.022, 0, M["copper"], 32, 6, matrix=head))
    parts.append(torus("ring_innen", 0.095, 0.01, 0, M["copper"], 32, 4, matrix=head))
    parts.append(sphere("linse", 0.085, (0, 0, 0.47), M["seed"], scale=(1, 0.55, 1), seg=16, rings=8))
    for k in range(3):
        a = math.radians(-90 + k * 120)
        tip = Vector((0.13 * math.cos(a), 0, 0.47 + 0.13 * math.sin(a)))
        parts.append(tube(f"zinke{k}", [Vector((0, 0, 0.35)), tip * 0.6 + Vector((0, 0, 0.47 * 0.4)), tip], 0.011, M["copper"], res=3, bevel=2))
    vine = [Vector((0.06 * math.cos(t * 0.9), 0.06 * math.sin(t * 0.9), 0.02 + t * 0.03)) for t in range(16)]
    vine += [Vector((0.16 * math.cos(1.0 + t * 0.6), 0.03, 0.47 + 0.16 * math.sin(1.0 + t * 0.6))) for t in range(9)]
    parts.append(tube("ranke", vine, 0.012, M["bark"], res=3, bevel=2, taper=True))
    for k in range(5):
        p = vine[3 + k * 4]
        parts.append(cone_along(f"dorn{k}", p, p - Vector((0, 0, p.z)) + Vector((0.3, 0.2, 0.1)), 0.04, 0.008, 0.001, M["bark"], 4))
    return join("Verbrambelter_Uebersetzer", parts, uv_size=0.3)


def wortkern(M):
    """A word core: a small glowing seed held by four little claws of vine, about 0.35 m."""
    parts = [sphere("samen", 0.13, (0, 0, 0.2), M["seed"], scale=(1, 1, 1.35), seg=16, rings=8)]
    for k in range(4):
        a = k * 90 + 45
        parts.append(tube(f"klaue{k}", [polar(0.18, a, 0.0), polar(0.17, a, 0.14), polar(0.1, a, 0.3), polar(0.04, a, 0.37)], 0.02, M["bark"],
                          res=3, bevel=2, radii=[1, 0.8, 0.5, 0.15]))
    return join("Wortkern", parts, uv_size=0.3)


def buildings(M):
    return {
        "lager": lager(M),
        "lager_tor": lager_tor(M),
        "warpturm": warpturm(M),
        "ausguck_lift": ausguck_lift(M),
        "strudel": strudel(M),
        "planetenkern_erstling": planetenkern(M, "Planetenkern_Erstling", M["ice"]),
        "krater": krater(M),
        "absperrung": absperrung(M),
        "eiszapfen": eiszapfen(M),
        "wurzellabor": wurzellabor(M),
        "glutwerk": glutwerk(M),
        "brueckenkopf": brueckenkopf(M),
        "glutbruecke": glutbruecke(M),
        "treibstation": treibstation(M),
        "kristallobservatorium": kristallobservatorium(M),
        "dornenschrift": dornenschrift(M),
        "dornenschrift_boden": dornenschrift_boden(M),
        "verbrambelter_uebersetzer": verbrambelter_uebersetzer(M),
        "wortkern": wortkern(M),
    }


def preview_buildings(cam, models):
    F = lager_frame()
    centre = F @ Vector((0, 0, 0))
    up = ERSTLING_LAGER
    side = up.cross(Vector((0, 0, 1))).normalized()
    render(cam, os.path.join(PREVIEWS, "lager.png"), centre + up * 28 + side * 42, centre + up * 2, (1200, 800), lens=30,
           show=[models["lager"].name, models["erstling"].name, models["lager_tor"].name])
    for key, dist in (("wurzellabor", 30), ("glutwerk", 40), ("brueckenkopf", 40), ("treibstation", 30), ("kristallobservatorium", 40)):
        ob = models[key]
        c = sum((Vector(v) for v in ob.bound_box), Vector()) / 8
        up = c.normalized()
        side = up.cross(Vector((0, 0, 1))).normalized()
        show = [ob.name] + ([models["glutbruecke"].name] if key == "brueckenkopf" else [])
        render(cam, os.path.join(PREVIEWS, key + ".png"), c + up * dist * 0.6 + side * dist, c, (900, 600), lens=35, show=show)
    for key, loc, dist in (("warpturm", (40000, 0, 0), 30), ("strudel", (41000, 0, 0), 32), ("krater", (42000, 0, 0), 70),
                           ("absperrung", (43000, 0, 0), 9), ("eiszapfen", (44000, 0, 0), 55), ("ausguck_lift", (45000, 0, 0), 7),
                           ("planetenkern_erstling", (46000, 0, 0), 1.6), ("dornenschrift", (47000, 0, 0), 4.5),
                           ("dornenschrift_boden", (48000, 0, 0), 4), ("verbrambelter_uebersetzer", (49000, 0, 0), 1.3),
                           ("wortkern", (50000, 0, 0), 0.9)):
        models[key].location = loc
        target = Vector(loc) + Vector((0, 0, {"warpturm": 12, "dornenschrift": 1.1, "verbrambelter_uebersetzer": 0.3, "wortkern": 0.2}.get(key, 0)))
        render(cam, os.path.join(PREVIEWS, key + ".png"), target + Vector((dist * 0.8, -dist * 0.9, dist * 0.45)), target, (900, 600),
               lens=35, show=[models[key].name])
        models[key].location = (0, 0, 0)




# ------------------------------------------------------------------------------------------ export / render
def export(obj, filename):
    select(obj)
    bpy.ops.wm.obj_export(filepath=os.path.join(OUT, filename), export_selected_objects=True, forward_axis="NEGATIVE_Z", up_axis="Y",
                          export_triangulated_mesh=True, export_materials=True, export_uv=True, export_normals=True,
                          apply_modifiers=True, export_colors=False, path_mode="STRIP")
    tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    dirt = write_alt(obj.name, os.path.join(OUT, os.path.splitext(filename)[0] + ".alt"))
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
    for f in os.listdir(OUT):
        if f.endswith((".obj", ".mtl", ".alt")):
            os.remove(os.path.join(OUT, f))
    M = materials()
    models = {
        "erstling": erstling(M),
        "glutdorn": glutdorn(M),
        "nebelranke": nebelranke(M),
        "hohlsamen": hohlsamen(M),
        "herzdorn_kaefig": herzdorn_kaefig(M),
        "ausguck": ausguck(M),
    }
    models.update(buildings(M))
    print("OBJ export:")
    for key, obj in models.items():
        export(obj, key + ".obj")
    with open(os.path.join(OUT, "anchors.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(ANCHORS, f, ensure_ascii=False, indent=2)
        f.write("\n")
    # spread the bodies out for the pictures
    layout = {"erstling": (0, 0, 0), "glutdorn": (5000, 0, 0), "nebelranke": (10000, 0, 0), "hohlsamen": (15000, 0, 0),
              "herzdorn_kaefig": (25000, 0, 0), "ausguck": (32000, 0, 0)}
    for key, at in layout.items():
        models[key].location = at
    cam = scene_setup()
    if PREVIEWS:
        os.makedirs(PREVIEWS, exist_ok=True)
        for key, dist in {"erstling": 900, "glutdorn": 780, "nebelranke": 1900, "hohlsamen": 1000, "herzdorn_kaefig": 3600, "ausguck": 45}.items():
            at = Vector(layout[key])
            view = Vector((dist * 0.7, -dist * 0.75, dist * 0.35))
            name = f"planet_{key}_fern.png" if key in PREVIEW_NEAR else key + ".png"
            render(cam, os.path.join(PREVIEWS, name), at + view, at, (1200, 800), lens=35, show=[models[key].name])
            if key in PREVIEW_NEAR:
                eye, target = PREVIEW_NEAR[key]
                render(cam, os.path.join(PREVIEWS, f"planet_{key}_nah.png"), at + eye, at + target, (1200, 800), lens=30, show=[models[key].name])
        preview_buildings(cam, models)
    for key in layout:
        models[key].location = (0, 0, 0)
    os.makedirs(os.path.dirname(BLEND), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True)
    print("saved", BLEND)


main()
