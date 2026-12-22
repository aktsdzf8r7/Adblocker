# -*- coding: utf-8 -*-
"""
Blender models of "Extra Planets" (Zeki.ExtraPlanets). Run with Blender 4.2 LTS:

    blender -b -P tools/extraplanets_models.py -- path/to/Zeki.ExtraPlanets [model ...]

Reuses the helpers of tools/verdornt_models.py and tools/nomai_kit.py. Writes <mod>/assets/models/<name>.obj, loaded by
the DLL (Models.cs). Terrain is not made here but in tools/extraplanets_terrain.py.

Coordinates: Blender Z-up -> Unity (-x, z, -y). 1 unit = 1 metre. Every model stands with its foot at z = 0 and reaches
a little below, so it never floats on uneven ground. Material names are described in tools/extraplanets_build.py.
"""
import math
import os
import random
import sys

_HELPERS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "verdornt_models.py")
with open(_HELPERS, encoding="utf-8") as _f:
    _src = _f.read()
exec(compile(_src[:_src.index("the bodies\n")].rsplit("\n", 1)[0], _HELPERS, "exec"))  # noqa: S102
exec(compile(_src[_src.index("def export("):_src.index("def scene_setup():")], _HELPERS, "exec"))  # noqa: S102

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector, noise  # noqa: E402

V = Vector
SLOTS = {}


def mat(name):
    """Plain grey stand-ins: only the names count, colours and textures come from placements.json."""
    if name not in SLOTS:
        SLOTS[name] = material(name, (0.5, 0.5, 0.5))  # noqa: F821
    return SLOTS[name]


class Kit(dict):
    """The material table the Nomai kit expects."""
    NAMES = {"hull": "NomaiHuelle", "copper": "NomaiKupfer", "nomai_glow": "NomaiLeuchten"}

    def __missing__(self, key):
        self[key] = mat(self.NAMES[key])
        return self[key]


# ------------------------------------------------------------------------------------------ shapes
def at(ob, pos=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    s = scale if isinstance(scale, (tuple, list)) else (scale,) * 3
    ob.data.transform(Matrix.LocRotScale(V(pos), Matrix.Rotation(rot[2], 3, "Z") @ Matrix.Rotation(rot[1], 3, "Y") @ Matrix.Rotation(rot[0], 3, "X"), V(s)))
    return ob


def raw(name, verts, faces, slot, smooth=False, thick=0.0):
    """A mesh from lists; thick > 0 turns a sheet (leaf, cloth) into a thin body seen from both sides."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(mat(slot))
    for p in me.polygons:
        p.use_smooth = smooth
    if thick:
        modifier(ob, "SOLIDIFY", thickness=thick, offset=0.0)  # noqa: F821
    return ob


def boulder(name, r, slot, rnd, squash=(1, 1, 1), cuts=9, sub=3, rough=0.16, foot=0.3):
    """A boulder: a lumpy ball with chipped flat sides."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    o = V((rnd.uniform(0, 99), rnd.uniform(0, 99), rnd.uniform(0, 99)))
    planes = [(random_axis(rnd), rnd.uniform(0.62, 0.92)) for _ in range(cuts)]  # noqa: F821
    for v in bm.verts:
        p = v.co * (1 + rough * noise.noise(v.co * 1.3 + o) * 2)
        for n, d in planes:
            over = p.dot(n) - d
            if over > 0:
                p -= n * over * 0.92
        p *= 1 + 0.05 * noise.noise(v.co * 6 + o)
        v.co = V((p.x * squash[0], p.y * squash[1], max(p.z, -foot) * squash[2])) * r
    ob = link(name, bm, mat(slot), smooth=True)  # noqa: F821
    return ob


def clump(name, r, slot, rnd, squash=(1, 1, 0.8), sub=3, rough=0.35):
    """A ball of leaves: strongly lobed."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    o = V((rnd.uniform(0, 99), rnd.uniform(0, 99), rnd.uniform(0, 99)))
    for v in bm.verts:
        k = 1 + rough * (noise.noise(v.co * 2.2 + o) + 0.6 * noise.noise(v.co * 5.0 + o))
        v.co = V((v.co.x * squash[0], v.co.y * squash[1], v.co.z * squash[2])) * r * k
    return link(name, bm, mat(slot), smooth=True)  # noqa: F821


def blade(name, base, az, length, width, bend, slot, seg=4, tilt=0.15, thick=0.012, tip=0.05):
    """A bent leaf blade from base in direction az."""
    d, s = V((math.cos(az), math.sin(az), 0)), V((-math.sin(az), math.cos(az), 0))
    verts, faces = [], []
    p, a = V(base), math.pi / 2 - tilt
    for i in range(seg + 1):
        t = i / seg
        w = width * (0.55 + 0.45 * math.sin(math.pi * min(1, t * 1.4 + 0.15))) * (1 - t) ** 0.6 + tip * width
        verts += [p - s * w / 2, p + s * w / 2]
        p = p + (d * math.cos(a) + V((0, 0, 1)) * math.sin(a)) * length / seg
        a -= bend / seg
    for i in range(seg):
        faces.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    return raw(name, verts, faces, slot, True, thick)


def spike(name, base, d, h, r, slot, rnd, sides=6, tip=0.72):
    """A crystal: a six-sided prism with a slanted point."""
    d = V(d).normalized()
    q = V((0, 0, 1)).rotation_difference(d)
    turn = rnd.uniform(0, TAU)  # noqa: F821
    rad = [r * rnd.uniform(0.75, 1.15) for _ in range(sides)]
    ring = lambda z, k: [q @ V((math.cos(turn + TAU * i / sides) * rad[i] * k, math.sin(turn + TAU * i / sides) * rad[i] * k, z)) + V(base) for i in range(sides)]  # noqa: E731,F821
    top = q @ V((rnd.uniform(-0.3, 0.3) * r, rnd.uniform(-0.3, 0.3) * r, h)) + V(base)
    verts = ring(-0.25 * h, 0.8) + ring(0.35 * h, 1.0) + ring(tip * h, 0.88) + [top]
    faces = [tuple(reversed(range(sides)))]
    for k in range(2):
        faces += [(k * sides + i, k * sides + (i + 1) % sides, (k + 1) * sides + (i + 1) % sides, (k + 1) * sides + i) for i in range(sides)]
    faces += [(2 * sides + i, 2 * sides + (i + 1) % sides, 3 * sides) for i in range(sides)]
    return raw(name, verts, faces, slot)


def tb(name, pts, r, slot, radii=None, res=4, bevel=2):
    return tube(name, [V(p) for p in pts], r, mat(slot), res=res, bevel=bevel, radii=radii)  # noqa: F821


def bx(name, size, pos, slot, rot=(0, 0, 0)):
    return box(name, size, pos, mat(slot), rot)  # noqa: F821


def cy(name, r1, r2, z0, z1, slot, seg=16, pos=(0, 0, 0), m=None):
    return cylinder(name, r1, r2, z0, z1, mat(slot), seg, pos, matrix=m)  # noqa: F821


def ball(name, r, pos, slot, scale=(1, 1, 1), seg=16, rings=10):
    return sphere(name, r, pos, mat(slot), scale, seg, rings)  # noqa: F821


def turned(name, profile, slot, seg=32, pos=(0, 0, 0), wob=0.0, rnd=None, smooth=True):
    """A lathe body; wob makes it uneven (mushrooms, chimneys of rock)."""
    ob = lathe(name, profile, mat(slot), seg, at=(0, 0, 0), smooth=smooth)  # noqa: F821
    if wob:
        o = rnd.uniform(0, 99)
        for v in ob.data.vertices:
            k = 1 + wob * noise.noise(V((v.co.x * 0.7 + o, v.co.y * 0.7, v.co.z * 0.5)))
            v.co = V((v.co.x * k, v.co.y * k, v.co.z))
    return at(ob, pos)


# ------------------------------------------------------------------------------------------ stones
def fels(rnd, big):
    parts = [boulder("a", 1.6 * big, "Fels", rnd, (1.1, 0.9, 0.95))]
    for i in range(rnd.randint(3, 5)):
        a = rnd.uniform(0, TAU)  # noqa: F821
        r = rnd.uniform(0.25, 0.75) * big
        parts.append(at(boulder(f"b{i}", r, "Fels", rnd, (1.2, 0.9, 0.8), sub=2), (math.cos(a) * 1.75 * big, math.sin(a) * 1.6 * big, 0.05), (0, 0, a)))
    return parts


def felsnadel(rnd):
    parts, z = [], 0.0
    r = 2.0
    for i in range(6):
        h = rnd.uniform(1.0, 1.7)
        parts.append(at(boulder(f"s{i}", 1.0, "Fels", rnd, (r, r * 0.9, h), cuts=11, foot=0.8), (rnd.uniform(-0.25, 0.25), rnd.uniform(-0.25, 0.25), z + 0.4)))
        z += h * 1.15
        r *= 0.83
    return parts + [at(o, (2.2, 0.5, 0)) for o in fels(rnd, 0.5)]


def bogen(rnd):
    """A rock arch, 11 m wide."""
    pts = [(-5.2, 0, -1), (-5.0, 0.2, 2.6), (-3.0, 0.3, 5.6), (0.3, 0, 6.8), (3.4, -0.3, 5.4), (5.0, -0.2, 2.4), (5.4, 0, -1)]
    ob = tb("bogen", pts, 1.25, "Fels", [1.5, 1.15, 0.95, 0.8, 0.95, 1.2, 1.6], res=9, bevel=6)
    o = V((rnd.uniform(0, 50), 3, 7))
    for v in ob.data.vertices:
        v.co += v.normal * (0.55 * noise.noise(v.co * 0.6 + o) + 0.2 * noise.noise(v.co * 1.9 + o)) + V((0, 0, 0.12 * math.sin(v.co.z * 4)))
    return [ob] + [at(o2, (-4.4, 1.7, 0)) for o2 in fels(rnd, 0.55)] + [at(o2, (4.9, -1.9, 0)) for o2 in fels(rnd, 0.45)]


def basaltsaeulen(rnd, n):
    parts = []
    for q in range(-n, n + 1):
        for r in range(-n, n + 1):
            d = max(abs(q), abs(r), abs(q + r))
            if d > n or rnd.random() < 0.10 * d:
                continue
            x, y = 0.98 * (q + r / 2), 0.98 * r * 0.866
            h = max(0.35, (n + 1.2 - d) * 1.35 + rnd.uniform(-0.9, 0.9))
            ob = cy(f"b{q}_{r}", 0.55, 0.54, -0.7, h, "Fels", 6)
            modifier(ob, "BEVEL", width=0.05, segments=1)  # noqa: F821
            for p in ob.data.polygons:
                p.use_smooth = False
            parts.append(at(ob, (x, y, 0), (rnd.uniform(-0.04, 0.04) + y * 0.03, rnd.uniform(-0.04, 0.04) - x * 0.03, math.pi / 6)))
    return parts


def schlot(rnd):
    """A steaming vent of lava rock, glowing inside."""
    parts = [turned("schlot", [(2.7, -0.6), (2.1, 0.4), (1.5, 1.6), (1.05, 2.9), (0.95, 3.4), (0.62, 3.35), (0.55, 2.6), (0.5, 2.2)], "Fels", 22, wob=0.5, rnd=rnd)]
    parts.append(cy("glut", 0.6, 0.6, 2.3, 2.62, "Lava", 14))
    for i in range(6):
        a = TAU * i / 6 + rnd.uniform(-0.3, 0.3)  # noqa: F821
        parts.append(tb(f"riss{i}", [(math.cos(a + 0.12 * k * rnd.choice((-1, 1))) * r, math.sin(a + 0.1 * k) * r, z) for k, (r, z) in enumerate(((1.02, 3.05), (1.3, 2.2), (1.62, 1.35), (2.05, 0.5)))], 0.07, "Lava", [0.6, 1.2, 1.0, 0.3], res=3, bevel=1))
    return parts + [at(o, (2.5, -0.8, 0)) for o in fels(rnd, 0.4)]


def lavabombe(rnd):
    parts = [boulder("bombe", 1.1, "Fels", rnd, (1.2, 0.95, 0.85))]
    for i in range(7):
        d = random_axis(rnd)  # noqa: F821
        d.z = abs(d.z)
        parts.append(at(boulder(f"glut{i}", 0.3, "Lava", rnd, (1.4, 0.4, 0.5), sub=1), d * 0.82, (0, 0, rnd.uniform(0, 3))))
    return parts


def einschlag(rnd):
    """The crater a meteor leaves on Timber Hearth: a wall of torn earth, scorched stones, a glowing bottom."""
    prof = [(0, -0.35), (1.3, -0.3), (2.2, 0.15), (2.9, 0.75), (3.6, 0.5), (4.8, 0.08), (5.8, -0.35)]
    ob = turned("wall", prof, "Kohle", 40, wob=0.35, rnd=rnd)
    for v in ob.data.vertices:
        v.co.z += 0.35 * noise.noise(v.co * 1.4) * (v.co.x ** 2 + v.co.y ** 2 > 1.5)
    parts = [ob, cy("glut", 2.05, 1.8, -0.25, 0.06, "Lava", 26)]
    parts.append(at(boulder("meteor", 0.9, "Kohle", rnd, (1.1, 1, 0.8)), (0.2, -0.1, 0.1)))
    for i in range(11):
        a = TAU * i / 11 + rnd.uniform(-0.2, 0.2)  # noqa: F821
        r = rnd.uniform(2.9, 5.6)
        parts.append(at(boulder(f"s{i}", rnd.uniform(0.18, 0.5), "Kohle", rnd, sub=2), (math.cos(a) * r, math.sin(a) * r, 0.25 if r < 4 else 0.0), (0, 0, a)))
        parts.append(tb(f"spalt{i}", [(math.cos(a) * 1.9, math.sin(a) * 1.9, 0.1), (math.cos(a + 0.1) * 2.6, math.sin(a + 0.1) * 2.6, 0.58), (math.cos(a) * 3.3, math.sin(a) * 3.3, 0.66)], 0.06, "Lava", [1.5, 1, 0.2], res=2, bevel=1))
    return parts


def lavasee(rnd):
    """The boiling lake in a crater, radius 1 (scaled): crust floes on glowing lava."""
    parts = [turned("glut", [(0, 0), (0.5, 0.01), (1.0, 0), (1.0, -0.12), (0, -0.12)], "Lava", 40)]
    for i in range(24):
        a, r = rnd.uniform(0, TAU), 0.92 * math.sqrt(rnd.random())  # noqa: F821
        k = rnd.randint(5, 7)
        s = rnd.uniform(0.06, 0.15)
        v = [(math.cos(TAU * j / k) * s * rnd.uniform(0.7, 1.2), math.sin(TAU * j / k) * s * rnd.uniform(0.7, 1.2), 0.0) for j in range(k)]  # noqa: F821
        parts.append(at(raw(f"scholle{i}", v, [tuple(range(k))], "Kohle", thick=0.03), (math.cos(a) * r, math.sin(a) * r, 0.015), (0.05, 0.05, a)))
    return parts


# ------------------------------------------------------------------------------------------ crystals
def kristalle(rnd, n, size, slot="Kristall", foot=True):
    parts = [at(boulder("fuss", 0.75 * size, "Fels", rnd, (1.3, 1.1, 0.45)), (0, 0, 0.0))] if foot else []
    for i in range(n):
        a = TAU * i / n * 1.618 * 2 + rnd.uniform(-0.3, 0.3)  # noqa: F821
        lean = 0.12 if i == 0 else rnd.uniform(0.25, 0.85)
        h = size * (2.7 if i == 0 else rnd.uniform(0.9, 2.0))
        d = V((math.cos(a) * lean, math.sin(a) * lean, 1))
        parts.append(spike(f"k{i}", V((math.cos(a), math.sin(a), 0)) * (0 if i == 0 else 0.4 * size) + V((0, 0, 0.1)), d, h, size * rnd.uniform(0.14, 0.26) * (1.3 if i == 0 else 1), slot, rnd))
        if i % 3 == 1:
            parts.append(spike(f"kern{i}", V((math.cos(a), math.sin(a), 0)) * 0.62 * size + V((0, 0, 0.1)), d + V((0, 0, 0.4)), h * 0.5, size * 0.08, "KristallLicht", rnd, 5))
    return parts


# ------------------------------------------------------------------------------------------ plants
def wurzeln(parts, r, rnd, n=5, slot="Rinde"):
    for i in range(n):
        a = TAU * i / n + rnd.uniform(-0.3, 0.3)  # noqa: F821
        L = r * rnd.uniform(3.0, 4.6)
        parts.append(tb(f"w{i}", [(math.cos(a) * r * 0.4, math.sin(a) * r * 0.4, r * 2.2), (math.cos(a) * r * 1.3, math.sin(a) * r * 1.3, r * 0.6), (math.cos(a + 0.2) * L, math.sin(a + 0.2) * L, -0.25)], r * 0.5, slot, [1.0, 0.8, 0.25], res=3, bevel=2))


def tanne(rnd, h):
    """A fir in the manner of Timber Hearth: tiers of drooping boughs, each one a jagged skirt."""
    r0 = h * 0.028
    parts = [tb("stamm", [(0, 0, -0.5), (rnd.uniform(-0.1, 0.1), 0, h * 0.4), (0, 0, h * 0.95)], r0, "Rinde", [1.5, 1.0, 0.25], res=5, bevel=3)]
    wurzeln(parts, r0, rnd)
    tiers = int(h / 1.15)
    for k in range(tiers):
        t = k / (tiers - 1)
        z = h * (0.2 + 0.74 * t)
        R = h * 0.235 * (1 - t) ** 0.85 + 0.22
        n = max(7, int(15 - 7 * t))
        off = rnd.uniform(0, TAU)  # noqa: F821
        verts, faces = [V((0, 0, z + R * 0.62))], []
        for i in range(2 * n):
            a = off + math.pi * i / n
            far = R * (rnd.uniform(0.92, 1.1) if i % 2 == 0 else 0.58)
            verts += [V((math.cos(a) * far * 0.55, math.sin(a) * far * 0.55, z + R * 0.22)), V((math.cos(a) * far, math.sin(a) * far, z - R * (0.22 if i % 2 == 0 else -0.02) + rnd.uniform(-0.05, 0.05)))]
        for i in range(2 * n):
            a, b = 1 + 2 * i, 1 + 2 * ((i + 1) % (2 * n))
            faces += [(0, a, b), (a, a + 1, b + 1, b)]
        # the underside, so the tier is closed
        verts.append(V((0, 0, z + R * 0.12)))
        c = len(verts) - 1
        faces += [(c, 2 + 2 * ((i + 1) % (2 * n)), 2 + 2 * i) for i in range(2 * n)]
        parts.append(raw(f"t{k}", verts, faces, "Nadeln"))
    return parts


def laubbaum(rnd, h, slot="Laub"):
    r0 = h * 0.045
    lean = rnd.uniform(-0.6, 0.6)
    crown = V((lean, 0.3, h * 0.55))
    parts = [tb("stamm", [(0, 0, -0.5), (lean * 0.2, 0.25, h * 0.25), crown], r0, "Rinde", [1.5, 1.0, 0.75], res=5, bevel=3)]
    wurzeln(parts, r0, rnd)
    n = rnd.randint(4, 6)
    for i in range(n):
        a = TAU * i / n + rnd.uniform(-0.4, 0.4)  # noqa: F821
        far = h * rnd.uniform(0.18, 0.30)
        tip = crown + V((math.cos(a) * far, math.sin(a) * far, h * rnd.uniform(0.08, 0.3)))
        parts.append(tb(f"ast{i}", [crown - V((0, 0, h * 0.08)), crown.lerp(tip, 0.5) + V((0, 0, -0.05 * h)), tip], r0 * 0.6, "Rinde", [1, 0.7, 0.35], res=3))
        parts.append(at(clump(f"laub{i}", h * rnd.uniform(0.14, 0.2), slot, rnd), tip))
    parts.append(at(clump("krone", h * 0.22, slot, rnd), crown + V((0, 0, h * 0.27))))
    parts.append(tb("ast_o", [crown, crown + V((0, 0, h * 0.2))], r0 * 0.55, "Rinde", [1, 0.5], res=2))
    return parts


def totbaum(rnd, h, slot="Kohle"):
    parts = []

    def grow(p, d, length, r, depth):
        mid = p + d * length * 0.5 + V((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0)) * length * 0.08
        end = p + d * length
        parts.append(tb(f"a{len(parts)}", [p, mid, end], r, slot, [1, 0.8, 0.55], res=3))
        if depth == 0:
            return
        for _ in range(rnd.randint(2, 3)):
            nd = (d + random_axis(rnd) * 0.75 + V((0, 0, 0.25))).normalized()  # noqa: F821
            grow(end, nd, length * rnd.uniform(0.5, 0.72), r * 0.55, depth - 1)

    grow(V((0, 0, -0.4)), V((0.08, 0.05, 1)).normalized(), h * 0.45, h * 0.035, 3)
    wurzeln(parts, h * 0.035, rnd, 5, slot)
    return parts


def palme(rnd, h):
    bow = rnd.uniform(0.8, 1.8)
    top = V((bow, 0, h))
    pts = [V((0, 0, -0.5)), V((bow * 0.12, 0, h * 0.35)), V((bow * 0.5, 0, h * 0.72)), top]
    parts = [tb("stamm", pts, 0.2, "Rinde", [1.5, 1.0, 0.85, 0.7], res=6, bevel=3)]
    for k in range(9):   # leaf scars
        t = (k + 1) / 10
        p = pts[0].lerp(pts[1], t * 3) if t < 1 / 3 else pts[1].lerp(pts[2], t * 3 - 1) if t < 2 / 3 else pts[2].lerp(pts[3], t * 3 - 2)
        parts.append(torus(f"ring{k}", 0.19 - 0.05 * t, 0.045, 0, mat("Rinde"), 10, 5, matrix=Matrix.Translation(p)))  # noqa: F821
    for i in range(11):
        a = TAU * i / 11 + rnd.uniform(-0.15, 0.15)  # noqa: F821
        L, drop = rnd.uniform(2.6, 3.4), rnd.uniform(1.5, 2.3)
        d, s = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        verts, faces = [], []
        p, el = top.copy(), rnd.uniform(0.5, 1.0)
        for j in range(9):
            t = j / 8
            w = 0.62 * math.sin(math.pi * min(1, t * 0.85 + 0.12)) * (1.0 if j % 2 else 0.55)
            verts += [p + s * w - V((0, 0, w * 0.45)), p, p - s * w - V((0, 0, w * 0.45))]
            p = p + (d * math.cos(el) + V((0, 0, math.sin(el)))) * L / 8
            el -= drop / 8
        for j in range(8):
            faces += [(3 * j, 3 * j + 1, 3 * j + 4, 3 * j + 3), (3 * j + 1, 3 * j + 2, 3 * j + 5, 3 * j + 4)]
        parts.append(raw(f"wedel{i}", verts, faces, "Gras", True, 0.02))
    for i in range(4):
        a = i * 1.7
        parts.append(ball(f"nuss{i}", 0.17, top + V((math.cos(a) * 0.24, math.sin(a) * 0.24, -0.2)), "Rinde", (1, 1, 1.2), 10, 7))
    return parts


def kaktus(rnd):
    def arm(name, pts, r):
        ob = tb(name, pts, r, "Nadeln", res=6, bevel=5)
        for v in ob.data.vertices:
            v.co += v.normal * 0.035 * math.sin(math.atan2(v.co.y, v.co.x) * 9)
        return [ob, ball(name + "_kopf", r * 0.99, pts[-1], "Nadeln", (1, 1, 1.1), 14, 9)]
    parts = arm("stamm", [(0, 0, -0.4), (0.03, 0, 1.6), (0, 0, 3.3)], 0.34)
    for i, a in enumerate((0.4, 2.7, 4.5)):
        c, s, z = math.cos(a), math.sin(a), 0.9 + 0.45 * i
        parts += arm(f"arm{i}", [(c * 0.2, s * 0.2, z), (c * 0.75, s * 0.75, z + 0.1), (c * 0.95, s * 0.95, z + 0.5), (c * 0.95, s * 0.95, z + 1.2 - 0.2 * i)], 0.2)
        for k in range(5):
            parts.append(at(blade(f"b{i}{k}", (0, 0, 0), k * 1.26, 0.2, 0.1, 0.6, "Laub", 2, 0.7), (c * 0.95, s * 0.95, z + 1.38 - 0.2 * i)))
    return parts


def gras(rnd, n, h, slot="Gras"):
    return [blade(f"h{i}", (rnd.gauss(0, 0.16), rnd.gauss(0, 0.16), -0.06), rnd.uniform(0, TAU), h * rnd.uniform(0.55, 1.2), 0.075 * h / 0.7, rnd.uniform(0.5, 1.5), slot, 4) for i in range(n)]  # noqa: F821


def farn(rnd, n=8, L=1.2):
    parts = []
    for i in range(n):
        a = TAU * i / n + rnd.uniform(-0.2, 0.2)  # noqa: F821
        d, s = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        verts, faces = [], []
        p, el = V((0, 0, -0.05)), 1.25
        for j in range(12):
            t = j / 11
            w = L * 0.24 * math.sin(math.pi * min(1, 0.1 + t * 0.92)) * (1 if j % 2 else 0.4)
            verts += [p + s * w + d * w * 0.4, p, p - s * w + d * w * 0.4]
            p = p + (d * math.cos(el) + V((0, 0, math.sin(el)))) * L / 11
            el -= 0.17
        for j in range(11):
            faces += [(3 * j, 3 * j + 1, 3 * j + 4, 3 * j + 3), (3 * j + 1, 3 * j + 2, 3 * j + 5, 3 * j + 4)]
        parts.append(raw(f"w{i}", verts, faces, "Laub", True, 0.012))
    return parts


def blumen(rnd, slot, n=5, h=0.6):
    parts = gras(rnd, 6, 0.35)
    for i in range(n):
        x, y = rnd.gauss(0, 0.28), rnd.gauss(0, 0.28)
        k = h * rnd.uniform(0.7, 1.2)
        tip = V((x * 1.3, y * 1.3, k))
        parts.append(tb(f"s{i}", [(x, y, -0.05), (x * 1.1, y * 1.1, k * 0.5), tip], 0.013, "Gras", res=2, bevel=1))
        m = rnd.randint(5, 7)
        for j in range(m):
            parts.append(at(blade(f"b{i}_{j}", (0, 0, 0), TAU * j / m, 0.17, 0.11, 0.9, slot, 3, 1.1, 0.008), tip))  # noqa: F821
        parts.append(ball(f"m{i}", 0.038, tip + V((0, 0, 0.012)), "Laternenmatt", seg=8, rings=5))
    return parts


# ------------------------------------------------------------------------------------------ mushrooms
def pilz(rnd, h, R, slot, flat=0.42, tag="", gills=True):
    """A mushroom: bulgy stalk with a ragged ring, cap with rolled rim, gills below."""
    r = R * 0.22
    parts = [turned(tag + "stiel", [(0, -0.12 * h), (r * 1.6, -0.12 * h), (r * 1.45, h * 0.06), (r, h * 0.3), (r * 0.82, h * 0.62), (r * 1.05, h * 0.9), (0, h * 0.9)], "PilzStiel", 22, wob=0.25, rnd=rnd)]
    H = R * flat
    cap = [(0, h + H), (R * 0.35, h + H * 0.96), (R * 0.66, h + H * 0.76), (R * 0.88, h + H * 0.42), (R, h + H * 0.05), (R * 0.985, h - H * 0.12), (R * 0.9, h - H * 0.14), (R * 0.5, h - H * 0.02), (r * 0.8, h - H * 0.06)]
    parts.append(turned(tag + "hut", cap, slot, 36, wob=0.07, rnd=rnd))
    if gills:
        for i in range(26):
            a = TAU * i / 26  # noqa: F821
            c, s = math.cos(a), math.sin(a)
            pts = [(r * 0.8, h - H * 0.02), (R * 0.5, h + H * 0.02), (R * 0.93, h - H * 0.08), (R * 0.86, h - H * 0.26), (R * 0.45, h - H * 0.22), (r * 0.85, h - H * 0.32)]
            parts.append(raw(f"{tag}l{i}", [(c * x, s * x, z) for x, z in pts], [tuple(range(6))], "Lamellen", thick=0.02 * R))
    ruff = [(r * 0.95, h * 0.66), (r * 1.7, h * 0.60), (r * 1.95, h * 0.54), (r * 1.55, h * 0.58), (r * 0.9, h * 0.61)]
    parts.append(turned(tag + "manschette", ruff, "PilzStiel", 22, wob=0.35, rnd=rnd))
    return parts


def pilzgruppe(rnd, slot):
    parts = []
    for i in range(rnd.randint(4, 6)):
        a, r = TAU * i / 5 + rnd.uniform(-0.3, 0.3), 0 if i == 0 else rnd.uniform(0.35, 0.8)  # noqa: F821
        h = rnd.uniform(0.35, 0.7) * (1.5 if i == 0 else 1)
        parts += [at(o, (math.cos(a) * r, math.sin(a) * r, 0), (rnd.uniform(-0.15, 0.15), rnd.uniform(-0.15, 0.15), 0)) for o in pilz(rnd, h, h * rnd.uniform(0.45, 0.65), slot, 0.6, f"p{i}_", gills=False)]
    return parts


def riesenpilz(rnd):
    """The mushroom tower: 34 m, with shelves up the stalk and a hollow with a rim on top."""
    H = 34.0
    parts = [turned("stiel", [(0, -2), (5.4, -2), (4.4, 1.0), (3.0, 6), (2.4, 14), (2.2, 24), (2.8, 31), (0, 31)], "PilzStiel", 40, wob=0.22, rnd=rnd)]
    cap = [(0, H + 0.2), (4.4, H + 0.25), (5.2, H + 0.55), (6.3, H + 1.0), (8.6, H + 0.2), (10.3, H - 1.9), (10.9, H - 4.0), (10.4, H - 4.5), (6.0, H - 3.4), (2.4, H - 3.4)]
    parts.append(turned("hut", cap, "PilzHut", 56, wob=0.05, rnd=rnd))
    for i in range(44):
        a = TAU * i / 44  # noqa: F821
        c, s = math.cos(a), math.sin(a)
        pts = [(2.4, H - 3.4), (6.0, H - 3.4), (10.2, H - 4.4), (8.8, H - 5.0), (5.0, H - 4.8), (2.4, H - 6.4)]
        parts.append(raw(f"l{i}", [(c * x, s * x, z) for x, z in pts], [tuple(range(6))], "Lamellen", thick=0.1))
    for i in range(13):      # shelf mushrooms spiral up; they are steps too
        a, z = i * 1.05, 2.4 + i * 2.05
        r = 2.55 if z > 8 else 3.2
        R = rnd.uniform(1.5, 2.1)
        ob = turned(f"k{i}", [(0, 0.42), (R * 0.6, 0.4), (R * 0.95, 0.18), (R, 0.0), (R * 0.9, -0.12), (R * 0.4, -0.5), (0, -0.7)], "PilzHutGelb" if i % 2 else "PilzHutBlau", 24, wob=0.2, rnd=rnd)
        parts.append(at(ob, (math.cos(a) * r, math.sin(a) * r, z)))
    for i in range(30):      # dew drops under the rim
        a = TAU * i / 30  # noqa: F821
        z = rnd.uniform(0.4, 2.2)
        p = V((math.cos(a) * 9.6, math.sin(a) * 9.6, H - 4.4))
        parts.append(tb(f"f{i}", [p, p - V((0, 0, z))], 0.025, "Lamellen", res=1, bevel=1))
        parts.append(ball(f"t{i}", 0.13, p - V((0, 0, z)), "Pilzlicht", (1, 1, 1.4), 8, 6))
    return parts


def leuchtpilz(rnd):
    parts = []
    for i in range(6):
        a, r = TAU * i / 6 + rnd.uniform(-0.4, 0.4), 0.1 if i == 0 else rnd.uniform(0.5, 1.0)  # noqa: F821
        h = rnd.uniform(0.8, 1.6) * (1.6 if i == 0 else 1)
        x, y = math.cos(a) * r, math.sin(a) * r
        tip = V((x * 1.4, y * 1.4, h))
        parts.append(tb(f"s{i}", [(x, y, -0.15), (x * 1.05, y * 1.05, h * 0.6), tip], 0.05, "PilzStiel", [1.6, 0.9, 0.7], res=3, bevel=2))
        R = h * 0.3
        parts.append(turned(f"h{i}", [(0, R * 1.15), (R * 0.45, R), (R * 0.85, R * 0.45), (R, -R * 0.15), (R * 0.9, -R * 0.1), (R * 0.3, R * 0.3), (0, R * 0.35)], "Leuchthut", 18, tip, 0.1, rnd))
        for k in range(8):
            b = TAU * k / 8  # noqa: F821
            parts.append(tb(f"f{i}_{k}", [tip + V((math.cos(b) * R * 0.8, math.sin(b) * R * 0.8, 0)), tip + V((math.cos(b) * R * 0.75, math.sin(b) * R * 0.75, -R * rnd.uniform(0.7, 1.4)))], 0.012, "Leuchthut", res=1, bevel=1))
    return parts


def scheublume(rnd):
    """A night flower; it closes in the light of a lamp (the DLL shrinks it)."""
    top = V((0.25, 0, 1.7))
    parts = [tb("stiel", [(0, 0, -0.2), (-0.12, 0.05, 0.8), top], 0.06, "Dunkelblatt", [1.4, 1, 0.8], res=5, bevel=2)]
    for ring, (n, L, tilt, slot) in enumerate(((8, 0.95, 1.15, "Dunkelblatt"), (7, 0.75, 0.7, "Scheulicht"), (5, 0.5, 0.35, "Scheulicht"))):
        for i in range(n):
            parts.append(at(blade(f"b{ring}_{i}", (0, 0, 0), TAU * i / n + ring * 0.3, L, L * 0.36, 0.5 - 0.9 * (ring > 0), slot, 5, tilt, 0.015), top))  # noqa: F821
    parts.append(ball("kern", 0.12, top + V((0, 0, 0.18)), "Scheulicht", seg=10, rings=7))
    for i in range(6):
        parts.append(at(blade(f"g{i}", (0, 0, 0), i * 1.05, 0.9, 0.2, 1.3, "Dunkelblatt", 5, 0.8, 0.012), (0, 0, -0.04)))
    return parts


# ------------------------------------------------------------------------------------------ sea
def koralle_ast(rnd):
    parts = [boulder("fuss", 0.5, "Fels", rnd, (1.3, 1.2, 0.5))]

    def grow(p, d, L, r, depth):
        end = p + d * L
        parts.append(tb(f"a{len(parts)}", [p, p.lerp(end, 0.5) + random_axis(rnd) * L * 0.08, end], r, "Koralle", [1, 0.9, 0.8], res=3, bevel=2))  # noqa: F821
        parts.append(ball(f"k{len(parts)}", r * 0.95, end, "Koralle", seg=8, rings=6))
        if depth:
            for _ in range(rnd.randint(2, 3)):
                grow(end, (d + random_axis(rnd) * 0.8 + V((0, 0, 0.35))).normalized(), L * 0.72, r * 0.72, depth - 1)  # noqa: F821

    for i in range(3):
        a = TAU * i / 3  # noqa: F821
        grow(V((math.cos(a) * 0.2, math.sin(a) * 0.2, 0.1)), V((math.cos(a) * 0.5, math.sin(a) * 0.5, 1)).normalized(), 0.75, 0.13, 3)
    return parts


def koralle_roehren(rnd):
    parts = [boulder("fuss", 0.6, "Fels", rnd, (1.4, 1.2, 0.5))]
    for i in range(12):
        a, r = i * 2.4, 0.16 * math.sqrt(i)
        h, R = rnd.uniform(0.7, 2.0) * (1 - 0.03 * i), rnd.uniform(0.12, 0.2)
        ob = turned(f"r{i}", [(R * 0.7, -0.2), (R, h * 0.5), (R * 1.25, h), (R * 1.05, h + 0.03), (R * 0.75, h * 0.8), (0, h * 0.7)], "Koralle", 14, wob=0.3, rnd=rnd)
        parts.append(at(ob, (math.cos(a) * r, math.sin(a) * r, 0), (rnd.uniform(-0.2, 0.2), rnd.uniform(-0.2, 0.2), 0)))
    return parts


def koralle_hirn(rnd):
    ob = clump("hirn", 1.0, "Koralle", rnd, (1.3, 1.1, 0.75), 4, 0.12)
    for v in ob.data.vertices:
        p = v.co * 5.5
        v.co += v.normal * 0.055 * math.sin(6 * noise.noise(p * 0.55) + p.x)
        v.co.z = max(v.co.z, -0.3)
    return [ob]


def tang(rnd):
    parts = []
    for i in range(6):
        x, y = rnd.gauss(0, 0.35), rnd.gauss(0, 0.35)
        h = rnd.uniform(3.0, 5.2)
        a0, verts, faces = rnd.uniform(0, 6), [], []
        for j in range(15):
            t = j / 14
            w = 0.2 * math.sin(math.pi * (0.12 + 0.86 * t)) * (1.25 if j % 2 else 0.8)
            c = V((x + 0.35 * math.sin(a0 + t * 4), y + 0.3 * math.cos(a0 + t * 3), -0.2 + h * t))
            s = V((math.cos(a0 + 2 * t), math.sin(a0 + 2 * t), 0))
            verts += [c - s * w, c + s * w]
        faces = [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(14)]
        parts.append(raw(f"t{i}", verts, faces, "Tang", True, 0.02))
    return parts


def boot(rnd):
    """A rowing boat with ribs, thwarts and oars."""
    verts, faces = [], []
    N = 13
    prof = ((0.0, -0.05), (0.45, 0.02), (0.78, 0.28), (0.95, 0.62))
    for i in range(N):
        t = i / (N - 1) * 2 - 1
        w = (1 - abs(t) ** 2.6) * 0.95 + 0.02
        sheer = 0.28 * t * t
        ring = [V((-x * w, t * 2.3, z + sheer)) for x, z in reversed(prof)] + [V((x * w, t * 2.3, z + sheer)) for x, z in prof[1:]]
        verts += ring
    k = 7
    for i in range(N - 1):
        faces += [(i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j) for j in range(k - 1)]
    parts = [raw("rumpf", verts, faces, "Holz", False, 0.06)]
    for s in (-1, 1):
        parts.append(tb(f"rand{s}", [verts[i * k + (0 if s < 0 else k - 1)] for i in range(N)], 0.05, "Holz", res=2))
    for y in (-1.0, 0.1, 1.2):
        w = (1 - abs(y / 2.3) ** 2.6) * 1.55
        parts.append(bx(f"bank{y}", (w, 0.3, 0.06), (0, y, 0.4), "Holz"))
    for s in (-1, 1):
        parts.append(tb(f"ruder{s}", [(s * 0.35, -1.3, 0.5), (s * 0.95, 0.2, 0.72), (s * 1.55, 1.7, 0.5)], 0.035, "Holz", res=1))
        parts.append(at(bx(f"blatt{s}", (0.2, 0.62, 0.035), (0, 0, 0), "Holz"), (s * 1.66, 1.98, 0.46), (0.12, 0, -0.38 * s)))
    return parts


def pegelturm(rnd):
    """A timber tide gauge: legs, braces, platform with railing, a tall rod with coloured rings and a bell buoy."""
    parts = []
    legs = [V((sx * 2.4, sy * 2.4, -7.0)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    tops = [V((sx * 1.7, sy * 1.7, 6.5)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for i in range(4):
        parts.append(tb(f"bein{i}", [legs[i], tops[i]], 0.17, "Holz", [1.2, 0.9], res=1, bevel=2))
        j = (i + 1) % 4
        for a, b in ((0.05, 0.45), (0.5, 0.95)):
            parts.append(tb(f"x{i}{a}", [legs[i].lerp(tops[i], a), legs[j].lerp(tops[j], b)], 0.08, "Holz", res=1, bevel=1))
            parts.append(tb(f"y{i}{a}", [legs[j].lerp(tops[j], a), legs[i].lerp(tops[i], b)], 0.08, "Holz", res=1, bevel=1))
    for i in range(11):
        parts.append(bx(f"brett{i}", (0.42, 5.0, 0.09), (-2.3 + 0.46 * i, rnd.uniform(-0.08, 0.08), 6.5), "Holz"))
    rail = [(-2.4, -2.4), (2.4, -2.4), (2.4, 2.4), (-2.4, 2.4)]
    for i in range(4):
        a, b = V((*rail[i], 0)), V((*rail[(i + 1) % 4], 0))
        for t in (0, 0.33, 0.66):
            parts.append(tb(f"pf{i}{t}", [a.lerp(b, t) + V((0, 0, 6.4)), a.lerp(b, t) + V((0, 0, 7.55))], 0.05, "Holz", res=1, bevel=1))
        if i != 0:
            for z in (7.05, 7.5):
                parts.append(tb(f"h{i}{z}", [a + V((0, 0, z)), b + V((0, 0, z))], 0.045, "Holz", res=1, bevel=1))
    parts.append(tb("pegel", [(-3.1, 0, -9), (-3.1, 0, 9.5)], 0.13, "Metall", res=1, bevel=3))
    for i in range(17):
        parts.append(cy(f"m{i}", 0.2, 0.2, -8 + i, -7.6 + i, ("PilzHut", "Papier")[i % 2], 12, (-3.1, 0, 0)))
    parts.append(tb("arm", [(-3.1, 0, 7.2), (-1.7, 0, 6.6)], 0.06, "Metall", res=1, bevel=1))
    # a ladder up the open side
    for s in (-0.3, 0.3):
        parts.append(tb(f"l{s}", [(s, -3.6, -4.5), (s, -2.45, 7.4)], 0.05, "Holz", res=1, bevel=1))
    for i in range(24):
        t = i / 24
        parts.append(tb(f"sp{i}", [(-0.3, -3.6 + 1.15 * t, -4.5 + 11.9 * t), (0.3, -3.6 + 1.15 * t, -4.5 + 11.9 * t)], 0.03, "Holz", res=1, bevel=1))
    parts.append(tb("mast", [(1.9, 1.9, 6.4), (1.9, 1.9, 10.2)], 0.06, "Metall", res=1, bevel=1))
    parts.append(ball("lampe", 0.26, (1.9, 1.9, 10.35), "Laternenlicht"))
    parts.append(raw("fahne", [(1.9, 1.9, 9.8), (1.9, 1.9, 9.0), (3.2, 2.3, 9.15), (3.0, 2.3, 9.45), (3.2, 2.3, 9.75)], [(0, 1, 2, 3, 4)], "Stoff", thick=0.02))
    return parts


# ------------------------------------------------------------------------------------------ Quarz's camps
def laterne(p, h=1.6):
    p = V(p)
    parts = [tb("l_pf", [p + V((0, 0, -0.3)), p + V((0, 0, h))], 0.04, "Holz", res=1, bevel=1), tb("l_arm", [p + V((0, 0, h)), p + V((0.18, 0, h + 0.1)), p + V((0.34, 0, h - 0.02))], 0.025, "Metall", res=3, bevel=1)]
    q = p + V((0.34, 0, h - 0.32))
    parts += [cy("l_deckel", 0.13, 0.04, 0.2, 0.28, "Metall", 10, q), cy("l_boden", 0.12, 0.13, -0.06, 0.0, "Metall", 10, q), ball("l_licht", 0.085, q + V((0, 0, 0.1)), "Laternenlicht", (1, 1, 1.15), 10, 8)]
    parts += [tb(f"l_g{i}", [q + V((math.cos(i * 1.57) * 0.11, math.sin(i * 1.57) * 0.11, 0)), q + V((math.cos(i * 1.57) * 0.11, math.sin(i * 1.57) * 0.11, 0.2))], 0.009, "Metall", res=1, bevel=1) for i in range(4)]
    return parts


def kiste(rnd, s=0.8):
    parts = [bx("k", (s * 0.94, s * 0.94, s * 0.94), (0, 0, s / 2), "Holz")]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(bx(f"e{sx}{sy}", (0.1 * s, 0.1 * s, s * 1.02), (sx * s * 0.47, sy * s * 0.47, s / 2), "Holz"))
    for z in (0.05, 0.95):
        for a in (0, 1):
            for q in (-1, 1):
                parts.append(bx(f"l{z}{a}{q}", (s, 0.07 * s, 0.1 * s) if a else (0.07 * s, s, 0.1 * s), (0, q * s * 0.48, z * s) if a else (q * s * 0.48, 0, z * s), "Holz"))
    parts.append(bx("band", (s * 0.97, 0.16 * s, 0.02), (0, 0, s * 0.985), "Metall"))
    return parts


def fass():
    parts = [turned("f", [(0, 0), (0.3, 0), (0.37, 0.28), (0.39, 0.5), (0.37, 0.72), (0.3, 1.0), (0.26, 0.96), (0, 0.96)], "Holz", 14)]
    return parts + [torus(f"r{z}", r, 0.022, z, mat("Metall"), 20, 5) for z, r in ((0.16, 0.345), (0.5, 0.395), (0.84, 0.345))]  # noqa: F821


def zelt(rnd, w=2.6, d=3.4, h=2.0):
    """A ridge tent: sagging cloth, open flaps, poles, ropes and pegs, a bedroll inside."""
    parts = []
    for s in (-1, 1):
        verts, faces = [], []
        N, K = 9, 7
        for i in range(N):
            y = (i / (N - 1) - 0.5) * d
            sag = 0.12 * math.cos((i / (N - 1) - 0.5) * math.pi)
            for j in range(K):
                t = j / (K - 1)
                verts.append(V((s * (w / 2) * t, y, (h - sag * (1 - t)) * (1 - t) - 0.10 * math.sin(math.pi * t) + 0.05 * math.sin(i * 2.1) * t)))
        faces = [(i * K + j, i * K + j + 1, (i + 1) * K + j + 1, (i + 1) * K + j) for i in range(N - 1) for j in range(K - 1)]
        parts.append(raw(f"plane{s}", verts, faces, "Stoff", True, 0.025))
        # the back wall and the turned-back flap at the front
        parts.append(raw(f"rueck{s}", [(0, d / 2 - 0.03, h - 0.02), (s * w / 2 * 0.97, d / 2 - 0.03, 0.0), (0, d / 2 + 0.05, 0.0)], [(0, 1, 2)], "Stoff", thick=0.02))
        parts.append(raw(f"klappe{s}", [(s * 0.02, -d / 2, h - 0.05), (s * w / 2 * 0.98, -d / 2, 0), (s * (w / 2 + 0.28), -d / 2 - 0.42, 0.05), (s * 0.42, -d / 2 - 0.16, h * 0.62)], [(0, 1, 2, 3)], "Stoff", thick=0.02))
        for y in (-d / 2, 0, d / 2):
            a, b = V((s * w * 0.27, y, h * 0.47)), V((s * (w / 2 + 0.75), y, -0.05))
            parts.append(tb(f"seil{s}{y}", [a, b], 0.012, "Papier", res=1, bevel=1))
            parts.append(tb(f"hering{s}{y}", [b + V((s * 0.05, 0, 0.16)), b + V((-s * 0.06, 0, -0.2))], 0.025, "Holz", res=1, bevel=1))
    for y in (-d / 2 + 0.05, d / 2 - 0.05):
        parts.append(tb(f"stange{y}", [(0, y, -0.25), (0, y, h + 0.12)], 0.04, "Holz", res=1, bevel=2))
    parts.append(tb("first", [(0, -d / 2 - 0.25, h), (0, d / 2 + 0.2, h)], 0.035, "Holz", res=1, bevel=2))
    parts.append(bx("matte", (0.85, 2.1, 0.09), (0.3, 0.2, 0.07), "StoffBlau"))
    parts.append(cy("rolle", 0.16, 0.16, -0.42, 0.42, "StoffBlau", 14, m=Matrix.Translation((0.3, 1.2, 0.24)) @ Matrix.Rotation(math.pi / 2, 4, "Y")))
    return parts


def teleskop():
    m = Matrix.Translation((0, 0, 1.35)) @ Matrix.Rotation(math.radians(52), 4, "X")
    parts = [cy("rohr", 0.13, 0.15, -0.55, 0.75, "Metall", 18, m=m), cy("ring", 0.18, 0.18, 0.68, 0.8, "Kupfer", 18, m=m), cy("okular", 0.055, 0.055, -0.8, -0.5, "Kupfer", 12, m=m), cy("linse", 0.14, 0.14, 0.77, 0.79, "Glas", 18, m=m)]
    for i in range(3):
        a = TAU * i / 3 + 0.5  # noqa: F821
        parts.append(tb(f"b{i}", [(0, 0, 1.3), (math.cos(a) * 0.55, math.sin(a) * 0.55, -0.1)], 0.03, "Holz", res=1, bevel=1))
    parts.append(ball("kopf", 0.09, (0, 0, 1.32), "Kupfer", seg=10, rings=7))
    return parts


def funkmast(rnd, h=6.0):
    """The beacon one hears with the signalscope: a lattice mast with a dish and a blinking lamp."""
    parts = []
    feet = [V((math.cos(TAU * i / 3) * 0.55, math.sin(TAU * i / 3) * 0.55, -0.3)) for i in range(3)]  # noqa: F821
    top = V((0, 0, h))
    for i in range(3):
        parts.append(tb(f"m{i}", [feet[i], feet[i].lerp(top, 0.97)], 0.035, "Metall", res=1, bevel=1))
        for k in range(7):
            a, b = k / 7.4, (k + 1) / 7.4
            parts.append(tb(f"d{i}{k}", [feet[i].lerp(top, a), feet[(i + 1) % 3].lerp(top, b)], 0.016, "Metall", res=1, bevel=1))
            parts.append(tb(f"q{i}{k}", [feet[i].lerp(top, b), feet[(i + 1) % 3].lerp(top, b)], 0.016, "Metall", res=1, bevel=1))
    dish = turned("schale", [(0.0, 0.0), (0.3, 0.04), (0.6, 0.18), (0.8, 0.36), (0.82, 0.34), (0.6, 0.13), (0.3, -0.01), (0, -0.05)], "Metall", 26)
    parts.append(at(dish, (0.28, -0.2, h * 0.72), (math.radians(68), 0, 0.6)))
    parts.append(tb("strahler", [(0.28, -0.2, h * 0.72), V((0.28, -0.2, h * 0.72)) + Matrix.Rotation(0.6, 3, "Z") @ Matrix.Rotation(math.radians(68), 3, "X") @ V((0, 0, 0.55))], 0.02, "Kupfer", res=1, bevel=1))
    parts.append(tb("antenne", [(0, 0, h * 0.95), (0, 0, h + 1.3)], 0.018, "Kupfer", res=1, bevel=1))
    parts.append(ball("blinker", 0.13, (0, 0, h + 0.05), "Herzglut", seg=12, rings=8))
    parts += [at(o, (0.85, 0.5, 0), (0, 0, 0.3)) for o in kiste(rnd, 0.55)]
    parts.append(tb("kabel", [(0.6, 0.35, 0.4), (0.35, 0.2, 0.1), (0.25, 0.1, 1.2)], 0.02, "Kohle", res=5, bevel=1))
    return parts


def pult(rnd):
    """Where Quarz leaves the notes: a little slanted desk with a map, pencils and a lantern. Height 1.05 m."""
    parts = []
    for sx in (-0.42, 0.42):
        for sy in (-0.22, 0.22):
            parts.append(tb(f"b{sx}{sy}", [(sx * 1.15, sy * 1.3, -0.25), (sx, sy, 0.95 + sy * 0.4)], 0.03, "Holz", res=1, bevel=1))
    parts.append(at(bx("platte", (1.1, 0.72, 0.05), (0, 0, 0), "Holz"), (0, 0, 1.0), (0.35, 0, 0)))
    parts.append(at(bx("karte", (0.78, 0.5, 0.012), (0, 0, 0), "Papier"), (-0.06, -0.02, 1.035), (0.35, 0, 0.06)))
    parts.append(at(bx("zettel", (0.24, 0.3, 0.012), (0, 0, 0), "Papier"), (0.33, 0.05, 1.05), (0.35, 0, -0.22)))
    for i, a in enumerate((0.4, 1.4, 2.2)):
        parts.append(at(cy(f"stift{i}", 0.011, 0.011, -0.09, 0.09, ("PilzHut", "Kupfer", "StoffBlau")[i], 6), (-0.3 + 0.16 * i, -0.24, 0.965), (math.pi / 2, 0, a)))
    parts.append(at(cy("rolle", 0.045, 0.045, -0.4, 0.4, "Papier", 10), (0, 0.33, 1.17), (0, math.pi / 2, 0)))
    return parts + laterne((0.75, 0.1, 0), 1.5)


def lager(rnd, style):
    """Quarz's camp, about 9 m across. The fire goes to (0, -2.2) (New Horizons), the desk stands at (2.4, -0.6)."""
    parts = [at(o, (-1.6, 1.4, 0), (0, 0, 0.5 + 0.3 * style)) for o in zelt(rnd, 2.6 + 0.2 * style)]
    parts += [at(o, (2.4, -0.6, 0), (0, 0, -1.2)) for o in pult(rnd)]
    parts += [at(o, (2.6, 2.3, 0)) for o in funkmast(rnd, 5.5 + style)]
    for i, (x, y, s) in enumerate(((-3.6, -0.6, 0.8), (-3.4, -1.5, 0.6), (-3.62, -0.62, 0.55))):
        parts += [at(o, (x, y, 0.8 if i == 2 else 0), (0, 0, 0.35 * i)) for o in kiste(rnd, s)]
    parts += [at(o, (1.1, 2.9, 0)) for o in fass()]
    for i, a in enumerate((3.6, 5.8)):       # logs to sit on
        p = V((math.cos(a) * 1.9, -2.2 + math.sin(a) * 1.9, 0.2))
        d = V((-math.sin(a), math.cos(a), 0)) * 0.75
        parts.append(tb(f"stamm{i}", [p - d, p + d], 0.24, "Rinde", res=1, bevel=4))
    if style == 0:
        parts += [at(o, (0.6, 1.0, 0)) for o in teleskop()]
    elif style == 1:                          # washing on a line
        a, b = V((-3.4, 3.6, 0)), V((0.6, 4.2, 0))
        for p in (a, b):
            parts.append(tb(f"wp{p.x}", [p + V((0, 0, -0.3)), p + V((0, 0, 1.9))], 0.04, "Holz", res=1))
        parts.append(tb("leine", [a + V((0, 0, 1.85)), a.lerp(b, 0.5) + V((0, 0, 1.6)), b + V((0, 0, 1.85))], 0.012, "Papier", res=6, bevel=1))
        for i, (t, w, h) in enumerate(((0.25, 0.7, 0.9), (0.5, 0.5, 0.6), (0.74, 0.8, 0.75))):
            p = a.lerp(b, t) + V((0, 0, 1.68))
            d = (b - a).normalized() * w / 2
            parts.append(raw(f"tuch{i}", [p - d, p + d, p + d * 0.95 + V((0.05, -0.12, -h)), p - d * 0.95 + V((0.02, 0.1, -h))], [(0, 1, 2, 3)], ("Stoff", "StoffBlau", "Papier")[i], thick=0.015))
    else:                                     # a board with pinned maps
        for s in (-0.8, 0.8):
            parts.append(tb(f"tp{s}", [(0.4 + s, 1.5, -0.3), (0.4 + s, 1.5, 2.0)], 0.05, "Holz", res=1))
        parts.append(bx("tafel", (1.7, 0.07, 1.1), (0.4, 1.5, 1.35), "Holz"))
        for i in range(5):
            parts.append(at(bx(f"blatt{i}", (rnd.uniform(0.3, 0.5), 0.012, rnd.uniform(0.25, 0.4)), (0, 0, 0), "Papier"), (-0.2 + 0.3 * i, 1.455, 1.15 + 0.4 * (i % 2)), (0, rnd.uniform(-0.15, 0.15), 0)))
    return parts


# ------------------------------------------------------------------------------------------ houses of wood
def holzhaus(rnd, w=5.0, d=5.6, h=2.6, stilts=0.0, chimney=True):
    """A Hearthian cabin one can walk into: plank walls, shingled roof, windows with frames, stove, bed and shelf.
    The door is on the -y side."""
    t = 0.14
    z0 = stilts + 0.25
    parts = []
    base = bx("boden", (w + 0.5, d + 0.5, 0.25), (0, 0, z0 - 0.125), "Holz")
    parts.append(base)
    walls = [("v", (w, t, h), (0, -d / 2, z0 + h / 2)), ("h", (w, t, h), (0, d / 2, z0 + h / 2)), ("l", (t, d, h), (-w / 2, 0, z0 + h / 2)), ("r", (t, d, h), (w / 2, 0, z0 + h / 2))]
    for tag, size, pos in walls:
        ob = bx("wand_" + tag, size, pos, "Holz")
        if tag == "v":
            cut(ob, [bx("tuer", (1.5, 1.0, 2.25), (0.6, -d / 2, z0 + 1.125), "Holz"), bx("f1", (0.9, 1.0, 0.8), (-1.45, -d / 2, z0 + 1.5), "Holz")])  # noqa: F821
        elif tag in "lr":
            cut(ob, [bx("f2", (1.0, 1.1, 0.9), (pos[0], 0.3, z0 + 1.5), "Holz")])  # noqa: F821
        parts.append(ob)
    # battens over the plank joints, corner posts
    for i in range(int(w / 0.55) + 1):
        x = -w / 2 + 0.55 * i
        parts.append(bx(f"lh{i}", (0.07, 0.05, h), (x, d / 2 + t / 2 + 0.02, z0 + h / 2), "Holz"))
        if not (-0.35 < x < 1.55) and not (-2.0 < x < -0.9):
            parts.append(bx(f"lv{i}", (0.07, 0.05, h), (x, -d / 2 - t / 2 - 0.02, z0 + h / 2), "Holz"))
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(tb(f"eck{sx}{sy}", [(sx * w / 2, sy * d / 2, -0.6), (sx * w / 2, sy * d / 2, z0 + h)], 0.15, "Rinde", res=1, bevel=2))
    # frames, sills and warm panes
    for (x, y, sx, sy) in ((-1.45, -d / 2 - 0.05, 0.9, 0), (-w / 2 - 0.05, 0.3, 0, 1.1), (w / 2 + 0.05, 0.3, 0, 1.1)):
        hh = 0.8 if sx else 0.9
        for s in (-1, 1):
            parts.append(bx(f"rs{x}{s}", (0.1, 0.16, hh + 0.2) if sx else (0.16, 0.1, hh + 0.2), (x + s * sx / 2, y + s * sy / 2, z0 + 1.5), "Rinde"))
            parts.append(bx(f"rq{x}{s}", (sx + 0.2, 0.2, 0.1) if sx else (0.2, sy + 0.2, 0.1), (x, y, z0 + 1.5 + s * hh / 2), "Rinde"))
        parts.append(bx(f"kreuz{x}", (0.05, 0.05, hh), (x, y, z0 + 1.5), "Rinde"))
        parts.append(bx(f"scheibe{x}", (sx, 0.02, hh) if sx else (0.02, sy, hh), (x, y * 0.985 if sx else y, z0 + 1.5), "Fensterlicht"))
    for s in (-0.8, 0.8):
        parts.append(bx(f"ts{s}", (0.12, 0.24, 2.3), (0.6 + s, -d / 2, z0 + 1.15), "Rinde"))
    parts.append(bx("tq", (1.85, 0.24, 0.14), (0.6, -d / 2, z0 + 2.32), "Rinde"))
    # the door stands open
    parts.append(at(bx("tuerblatt", (1.4, 0.07, 2.15), (0.7, 0, 0), "Holz"), (1.38, -d / 2 - 0.12, z0 + 1.1), (0, 0, -1.9)))
    # gables and a roof of overlapping shingle rows
    rise = w * 0.42
    for y in (-d / 2, d / 2):
        parts.append(raw(f"giebel{y}", [(-w / 2, y, z0 + h), (w / 2, y, z0 + h), (0, y, z0 + h + rise)], [(0, 1, 2)], "Holz", thick=t))
    slope = math.atan2(rise, w / 2)
    L = math.hypot(rise, w / 2) + 0.55
    rows = int(L / 0.42)
    for s in (-1, 1):
        for i in range(rows):
            u = (i + 0.5) / rows * L - 0.05
            y = -d / 2 - 0.45
            while y < d / 2 + 0.45:
                b = rnd.uniform(0.42, 0.62)
                x = s * (math.cos(slope) * u)
                z = z0 + h + rise + 0.16 - math.sin(slope) * u
                parts.append(at(bx(f"sch{s}{i}{y:.2f}", (0.52, b * 0.95, 0.055), (0, 0, 0), "Schindel"), (x, y + b / 2, z), (0, s * (slope + 0.07) + rnd.uniform(-0.02, 0.02), 0)))
                y += b
        parts.append(raw(f"dach{s}", [(0, -d / 2 - 0.4, z0 + h + rise + 0.05), (0, d / 2 + 0.4, z0 + h + rise + 0.05), (s * math.cos(slope) * L, d / 2 + 0.4, z0 + h + rise + 0.05 - math.sin(slope) * L), (s * math.cos(slope) * L, -d / 2 - 0.4, z0 + h + rise + 0.05 - math.sin(slope) * L)], [(0, 1, 2, 3)], "Holz", thick=0.06))
    parts.append(tb("first", [(0, -d / 2 - 0.55, z0 + h + rise + 0.22), (0, d / 2 + 0.55, z0 + h + rise + 0.22)], 0.13, "Rinde", res=1, bevel=2))
    # inside: stove with pipe, bed, table, shelf
    if chimney:
        parts += [at(o, (-w / 2 + 0.7, d / 2 - 0.75, z0)) for o in fass()]
        parts.append(tb("rohr", [(-w / 2 + 0.7, d / 2 - 0.75, z0 + 0.9), (-w / 2 + 0.7, d / 2 - 0.75, z0 + h + rise + 0.9)], 0.11, "Metall", res=1, bevel=3))
        parts.append(cy("haube", 0.24, 0.05, z0 + h + rise + 1.0, z0 + h + rise + 1.2, "Metall", 12, (-w / 2 + 0.7, d / 2 - 0.75, 0)))
        parts.append(bx("klappe", (0.02, 0.2, 0.16), (-w / 2 + 1.08, d / 2 - 0.75, z0 + 0.45), "Lava"))
    parts += [bx("bett", (0.95, 2.0, 0.35), (w / 2 - 0.65, d / 2 - 1.2, z0 + 0.2), "Holz"), bx("matratze", (0.88, 1.92, 0.16), (w / 2 - 0.65, d / 2 - 1.2, z0 + 0.44), "Stoff"),
              bx("kissen", (0.6, 0.35, 0.14), (w / 2 - 0.65, d / 2 - 0.45, z0 + 0.57), "Papier")]
    parts.append(bx("tisch", (0.75, 1.1, 0.06), (-w / 2 + 0.6, -0.4, z0 + 0.78), "Holz"))
    for a in (-0.3, 0.3):
        for b in (-0.45, 0.45):
            parts.append(bx(f"tb{a}{b}", (0.06, 0.06, 0.78), (-w / 2 + 0.6 + a, -0.4 + b, z0 + 0.39), "Holz"))
    for k in range(2):
        parts.append(bx(f"bord{k}", (1.7, 0.28, 0.05), (0.2, d / 2 - 0.25, z0 + 1.35 + 0.5 * k), "Holz"))
        x = -0.55
        while x < 0.9:
            b = rnd.uniform(0.05, 0.1)
            parts.append(bx(f"buch{k}{x:.2f}", (b, 0.18, rnd.uniform(0.22, 0.34)), (x, d / 2 - 0.24, z0 + 1.53 + 0.5 * k), rnd.choice(("Stoff", "StoffBlau", "PilzHut", "Kupfer"))))
            x += b + rnd.uniform(0.01, 0.12)
    # steps to the door
    n = max(1, round(z0 / 0.25))
    for i in range(n):
        parts.append(bx(f"stufe{i}", (1.7, 0.34, 0.12), (0.6, -d / 2 - 0.35 - 0.32 * (i + 0.5), z0 - 0.1 - (z0 / n) * (i + 0.5)), "Holz"))
    if stilts:
        for s in (-1, 1):
            parts.append(tb(f"kreuz{s}", [(s * w / 2, -d / 2, 0.1), (s * w / 2, d / 2, z0 - 0.3)], 0.07, "Rinde", res=1, bevel=1))
        for s in (-0.35, 1.55):
            parts.append(tb(f"gel{s}", [(s, -d / 2 - 0.2, z0 + 0.9), (s, -d / 2 - 0.4 - 0.32 * n, 0.9)], 0.04, "Rinde", res=1, bevel=1))
            parts.append(tb(f"gelp{s}", [(s, -d / 2 - 0.4 - 0.32 * n, -0.3), (s, -d / 2 - 0.4 - 0.32 * n, 0.95)], 0.05, "Rinde", res=1, bevel=1))
    return parts + [at(o, (-0.75, -d / 2 - 0.2, z0 - 0.02)) for o in laterne((0, 0, 0), 2.0)]


def windrad(rnd):
    """A wind pump: braced tower, tail vane. The wheel is a model of its own and turns."""
    parts = []
    for i in range(4):
        a, b = TAU * (i + 0.5) / 4, TAU * (i + 1.5) / 4  # noqa: F821
        f, g = V((math.cos(a) * 1.7, math.sin(a) * 1.7, -0.5)), V((math.cos(b) * 1.7, math.sin(b) * 1.7, -0.5))
        t, u = V((math.cos(a) * 0.3, math.sin(a) * 0.3, 9)), V((math.cos(b) * 0.3, math.sin(b) * 0.3, 9))
        parts.append(tb(f"b{i}", [f, t], 0.09, "Holz", res=1, bevel=1))
        for k in range(4):
            parts.append(tb(f"x{i}{k}", [f.lerp(t, k / 4), g.lerp(u, (k + 1) / 4)], 0.04, "Holz", res=1, bevel=1))
            parts.append(tb(f"q{i}{k}", [f.lerp(t, (k + 1) / 4), g.lerp(u, (k + 1) / 4)], 0.045, "Holz", res=1, bevel=1))
    parts += [bx("kopf", (0.5, 1.1, 0.45), (0, 0, 9.25), "Metall"), tb("ausleger", [(0, 0.4, 9.3), (0, 2.6, 9.4)], 0.05, "Metall", res=1, bevel=1),
              raw("fahne", [(0, 2.0, 9.4), (0, 3.6, 10.0), (0, 3.4, 9.4), (0, 3.6, 8.8)], [(0, 1, 2, 3)], "Stoff", thick=0.03)]
    return parts


def windrad_fluegel(rnd):
    """The wheel, turning around its own z (placed with that axis level)."""
    parts = [cy("nabe", 0.18, 0.1, -0.15, 0.25, "Kupfer", 12)]
    for i in range(12):
        a = TAU * i / 12  # noqa: F821
        c, s = math.cos(a), math.sin(a)
        rad, tan = V((c, s, 0)), V((-s, c, 0))
        parts.append(raw(f"f{i}", [rad * 0.5 - tan * 0.12 + V((0, 0, 0.1)), rad * 2.3 - tan * 0.34 + V((0, 0, 0.24)), rad * 2.3 + tan * 0.3 - V((0, 0, 0.12)), rad * 0.5 + tan * 0.1 - V((0, 0, 0.05))], [(0, 1, 2, 3)], "Stoff" if i % 2 else "Papier", thick=0.025))
        parts.append(tb(f"s{i}", [rad * 0.1, rad * 2.25], 0.03, "Metall", res=1, bevel=1))
    parts.append(torus("reif", 1.55, 0.03, 0.04, mat("Metall"), 40, 5))  # noqa: F821
    return parts


def wimpel(rnd):
    parts = [tb("mast", [(0, 0, -0.4), (0.05, 0, 2), (0, 0, 4.2)], 0.05, "Holz", [1.3, 1, 0.7], res=2, bevel=2), ball("knauf", 0.09, (0, 0, 4.25), "Kupfer", seg=10, rings=7)]
    for k, slot in enumerate(("Stoff", "StoffBlau", "PilzHut")):
        z = 4.0 - 0.6 * k
        verts, faces = [], []
        for j in range(10):
            t = j / 9
            x, y = 0.05 + 2.0 * t, 0.22 * math.sin(5 * t + k) * t
            w = 0.24 * (1 - t) + 0.02
            verts += [(x, y, z - w - 0.12 * t), (x, y, z + w - 0.12 * t)]
        faces = [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(9)]
        parts.append(raw(f"band{k}", verts, faces, slot, True, 0.015))
    return parts


def wirbel(rnd):
    """12 m of an updraft: ribbons of wind that screw upwards when the piece turns."""
    parts = []
    for k in range(7):
        R = rnd.uniform(1.6, 4.4)
        a0, turns, w = rnd.uniform(0, 6), rnd.uniform(0.55, 0.95), rnd.uniform(0.07, 0.2)
        z0, L = rnd.uniform(0, 4), rnd.uniform(5, 8)
        verts = []
        for j in range(25):
            t = j / 24
            a = a0 + TAU * turns * t  # noqa: F821
            ww = w * math.sin(math.pi * t)
            verts += [(math.cos(a) * R, math.sin(a) * R, z0 + L * t - ww), (math.cos(a) * R, math.sin(a) * R, z0 + L * t + ww)]
        parts.append(raw(f"b{k}", verts, [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(24)], "Wind", True, 0.02))
    return parts


# ------------------------------------------------------------------------------------------ Nomai
def nomaihaus(rnd, sides, r, H, tiers, style):
    return nomai_house("haus", (0, 0, 0), r, -90, Kit(), sides=sides, H=H, tiers=tiers, style=style)  # noqa: F821


def ruine(rnd):
    """The drowned house of Atemsee: a Nomai hall with corals on its base, one corner fallen."""
    parts = nomaihaus(rnd, 8, 5.2, 4.6, 1, 0)
    for i in range(7):
        a = TAU * i / 7 + 0.6  # noqa: F821
        if abs((math.degrees(a) + 90 + 180) % 360 - 180) < 28:
            continue
        f = (koralle_ast, koralle_roehren, koralle_hirn)[i % 3](rnd)
        parts += [at(o, (math.cos(a) * 6.2, math.sin(a) * 6.2, 0.1), (0, 0, a), rnd.uniform(0.6, 1.0)) for o in f]
    for i in range(5):
        parts.append(at(boulder(f"quader{i}", rnd.uniform(0.4, 0.8), "NomaiHuelle", rnd, (1.3, 0.8, 0.7), cuts=12, sub=2), (rnd.uniform(6.5, 8.5), rnd.uniform(-3, 3), 0.1), (0, 0, rnd.uniform(0, 3))))
    return parts


def nomaiturm(rnd):
    return spire("turm", (0, 0, 0), 15.0, 1.7, Kit(), rings=5)  # noqa: F821


def nomailampe(rnd):
    return pillar("saeule", (0, 0, 0), 4.2, 0.28, Kit(), glow=mat("NomaiLeuchten"))  # noqa: F821


def nomaibrunnen(rnd):
    """The middle of the town on Kantstein: a small cube in rings, floating over a basin."""
    M = Kit()
    parts = [lathe("becken", [(0, -0.6), (3.6, -0.6), (3.6, 0.55), (3.35, 0.7), (3.0, 0.6), (2.9, 0.15), (0, 0.1)], M["hull"], 48)]  # noqa: F821
    parts.append(flat_ring("rand", 3.15, 3.5, 0.66, 0.06, M["copper"], 48))  # noqa: F821
    parts.append(cy("wasser", 2.95, 2.95, 0.2, 0.42, "Glas", 40))
    parts += pillar("stuetze", (0, 0, 0), 2.6, 0.32, M)  # noqa: F821
    c = V((0, 0, 4.3))
    for i, r in enumerate((1.5, 1.72, 1.94)):
        m = Matrix.Translation(c) @ Matrix.Rotation(0.5 + i * 0.9, 4, "X") @ Matrix.Rotation(i * 1.1, 4, "Y")
        parts.append(torus(f"reif{i}", r, 0.055, 0, M["copper"], 48, 6, matrix=m))  # noqa: F821
    parts.append(tb("dorn", [(0, 0, 2.8), (0, 0, 3.5)], 0.07, "NomaiKupfer", res=1))
    ob = bx("wuerfel", (1.35, 1.35, 1.35), c, "NomaiHuelle", (0.62, 0.62, 0.3))
    modifier(ob, "BEVEL", width=0.12, segments=3)  # noqa: F821
    parts.append(ob)
    parts.append(ball("kern", 0.9, c, "NomaiLeuchten", seg=20, rings=14))
    return parts


def glockenbogen(rnd):
    """The arch a bell hangs in, with the plate one steps on right below it."""
    M = Kit()
    parts = [lathe("platte", [(0, -0.5), (2.6, -0.5), (2.6, 0.08), (2.3, 0.2), (0, 0.2)], M["hull"], 40)]  # noqa: F821
    parts.append(flat_ring("ring", 1.5, 1.75, 0.2, 0.03, mat("KristallLicht"), 48))  # noqa: F821
    parts.append(flat_ring("rand", 2.15, 2.3, 0.2, 0.05, M["copper"], 48))  # noqa: F821
    for s in (-1, 1):
        pts = [(s * 3.3, 0, -0.6), (s * 3.2, 0, 2.6), (s * 2.5, 0, 5.4), (s * 1.0, 0, 7.3), (0, 0, 7.7)]
        parts.append(tb(f"bogen{s}", pts, 0.34, "NomaiHuelle", [1.5, 1.0, 0.8, 0.65, 0.6], res=8, bevel=4))
        parts.append(tb(f"zier{s}", [V(p) + V((0, -0.3, 0)) for p in pts[:-1]], 0.06, "NomaiKupfer", res=8, bevel=1))
        for k in range(4):
            parts.append(spike(f"k{s}{k}", (s * 3.3, 0.1, 0), (s * rnd.uniform(0.2, 0.9), rnd.uniform(-0.8, 0.8), 1), rnd.uniform(0.8, 1.7), 0.2, "Kristall", rnd))
    parts.append(ball("schluss", 0.42, (0, 0, 7.7), "NomaiKupfer"))
    return parts


def glocke(rnd):
    """The bell itself, hanging from its origin."""
    parts = [tb("kette", [(0, 0, 0.1), (0, 0, -1.4)], 0.06, "NomaiKupfer", res=1)]
    prof = [(0.12, -1.3), (0.5, -1.45), (0.78, -1.9), (0.92, -2.7), (1.12, -3.3), (1.42, -3.7), (1.32, -3.72), (1.0, -3.3), (0.8, -2.7), (0.66, -1.95), (0.4, -1.58), (0.12, -1.5)]
    ob = lathe("glocke", prof, mat("Kristall"), 12, smooth=False)  # noqa: F821
    parts.append(ob)
    parts.append(torus("band", 1.13, 0.05, -3.28, mat("NomaiKupfer"), 36, 6))  # noqa: F821
    parts.append(torus("band2", 0.8, 0.04, -1.95, mat("NomaiKupfer"), 36, 6))  # noqa: F821
    parts.append(tb("kloeppel", [(0, 0, -1.5), (0, 0, -3.5)], 0.05, "NomaiKupfer", res=1))
    parts.append(ball("kugel", 0.24, (0, 0, -3.6), "KristallLicht"))
    return parts


DOM_R, DOM_H, DOM_N = 6.2, 8.2, 7


def domblatt(rnd):
    """One of seven crystal leaves; the hinge is the origin, the dome's middle lies at +y (Unity -z), so the leaf opens
    towards Unity +z."""
    verts, faces = [], []
    half = math.pi / DOM_N * 0.985
    NZ, NA = 12, 6
    for i in range(NZ + 1):
        t = i / NZ
        r = DOM_R * math.cos(t * math.pi / 2) ** 0.85
        z = DOM_H * math.sin(t * math.pi / 2)
        for j in range(NA + 1):
            a = -math.pi / 2 + half * (2 * j / NA - 1)
            verts.append(V((math.cos(a) * r, math.sin(a) * r + DOM_R, z)))
    faces = [(i * (NA + 1) + j, i * (NA + 1) + j + 1, (i + 1) * (NA + 1) + j + 1, (i + 1) * (NA + 1) + j) for i in range(NZ) for j in range(NA)]
    parts = [raw("blatt", verts, faces, "Kristall", False, 0.22)]
    for j, r in ((0, 0.1), (NA, 0.1), (NA // 2, 0.07)):
        parts.append(tb(f"rippe{j}", [verts[i * (NA + 1) + j] + (verts[i * (NA + 1) + j] - V((0, DOM_R, 1))).normalized() * 0.12 for i in range(NZ + 1)], r, "NomaiKupfer", res=2, bevel=1))
    parts.append(tb("angel", [verts[0], verts[NA]], 0.2, "NomaiKupfer", res=1, bevel=3))
    return parts


def domsockel(rnd):
    M = Kit()
    r = DOM_R + 0.9
    parts = [lathe("sockel", [(0, -0.8), (r + 0.7, -0.8), (r + 0.7, -0.05), (r + 0.3, 0.12), (0, 0.12)], M["hull"], 56)]  # noqa: F821
    parts.append(flat_ring("ring", DOM_R - 0.5, DOM_R + 0.35, 0.12, 0.04, M["copper"], 56))  # noqa: F821
    parts.append(flat_ring("licht", 2.7, 2.85, 0.12, 0.03, M["nomai_glow"], 56))  # noqa: F821
    for i in range(DOM_N):
        a = TAU * i / DOM_N  # noqa: F821
        parts.append(tb(f"s{i}", [(math.cos(a) * 2.9, math.sin(a) * 2.9, 0.14), (math.cos(a) * (DOM_R - 0.5), math.sin(a) * (DOM_R - 0.5), 0.14)], 0.05, "NomaiKupfer", res=1, bevel=1))
    for i in range(5):
        a = TAU * (i + 0.5) / 5  # noqa: F821
        parts += [at(o, (math.cos(a) * 4.3, math.sin(a) * 4.3, 0.1)) for o in kristalle(rnd, 4, 0.42, foot=False)]
    return parts


def spieluhr(rnd):
    """The pillar whose crystal plays the melody."""
    M = Kit()
    parts = [lathe("fuss", [(0, -0.6), (1.9, -0.6), (1.9, 0.25), (1.5, 0.45), (0, 0.45)], M["hull"], 32)]  # noqa: F821
    parts += pillar("saeule", (0, 0, 0.4), 5.4, 0.5, M)  # noqa: F821
    for i in range(5):
        a = TAU * i / 5  # noqa: F821
        parts.append(tb(f"kralle{i}", [(math.cos(a) * 0.5, math.sin(a) * 0.5, 5.6), (math.cos(a) * 1.05, math.sin(a) * 1.05, 6.6), (math.cos(a) * 0.62, math.sin(a) * 0.62, 7.9)], 0.09, "NomaiKupfer", [1.2, 1, 0.3], res=6, bevel=2))
    parts.append(spike("kristall", (0, 0, 6.6), (0, 0, 1), 2.3, 0.55, "KristallLicht", rnd))
    parts.append(at(spike("unten", (0, 0, 0), (0, 0, -1), 0.9, 0.52, "KristallLicht", rnd), (0, 0, 6.5)))
    return parts


# ------------------------------------------------------------------------------------------ special things
def steg(rnd, slot):
    """A walkway stone of Scheuling, 5 m across: glowing pattern on a crystal slab."""
    k = 7
    out = [V((math.cos(TAU * i / k) * 2.55 * rnd.uniform(0.92, 1.05), math.sin(TAU * i / k) * 2.55 * rnd.uniform(0.92, 1.05), 0)) for i in range(k)]  # noqa: F821
    verts = out + [p * 0.93 - V((0, 0, 0.3)) for p in out] + [V((0, 0, -1.3))]
    faces = [tuple(range(k))] + [(i, k + i, k + (i + 1) % k, (i + 1) % k) for i in range(k)] + [(k + i, 2 * k, k + (i + 1) % k) for i in range(k)]
    parts = [raw("platte", verts, faces, slot)]
    lit = slot + "Licht"
    parts.append(tb("rand", [p * 0.9 + V((0, 0, 0.02)) for p in out + out[:1]], 0.06, lit, res=1, bevel=1))
    for i in range(k):
        parts.append(tb(f"s{i}", [out[i] * 0.3 + V((0, 0, 0.02)), out[i] * 0.86 + V((0, 0, 0.02))], 0.035, lit, res=1, bevel=1))
    parts.append(tb("mitte", [p * 0.3 + V((0, 0, 0.02)) for p in out + out[:1]], 0.045, lit, res=1, bevel=1))
    return parts


def stegmarke(rnd):
    """What stays when the stone is gone: a little splinter in the middle of its place."""
    return [spike("o", (0, 0, 0), (0, 0, 1), 0.35, 0.1, "Marke", rnd, 5), spike("u", (0, 0, 0), (0, 0, -1), 0.45, 0.1, "Marke", rnd, 5)]


def nadelkrone(rnd):
    """The shrine on Scheuling's needle: a ring of leaning pillars around a dark lantern."""
    M = Kit()
    parts = [lathe("boden", [(0, -1.4), (4.6, -1.4), (4.6, 0.0), (4.2, 0.15), (0, 0.15)], M["hull"], 40)]  # noqa: F821
    parts.append(flat_ring("ring", 3.1, 3.3, 0.15, 0.04, M["copper"], 48))  # noqa: F821
    for i in range(6):
        a = TAU * (i + 0.5) / 6  # noqa: F821
        c, s = math.cos(a), math.sin(a)
        parts.append(tb(f"p{i}", [(c * 3.8, s * 3.8, 0), (c * 3.9, s * 3.9, 2.4), (c * 3.0, s * 3.0, 4.6), (c * 1.3, s * 1.3, 5.9)], 0.24, "NomaiHuelle", [1.3, 1, 0.8, 0.6], res=6, bevel=3))
        parts.append(tb(f"z{i}", [(c * 4.05, s * 4.05, 0.3), (c * 4.15, s * 4.15, 2.4), (c * 3.2, s * 3.2, 4.75)], 0.05, "NomaiKupfer", res=6, bevel=1))
    parts.append(torus("kranz", 1.35, 0.16, 5.9, M["copper"], 40, 8))  # noqa: F821
    parts += pillar("mitte", (0, 0, 0.1), 1.9, 0.3, M)  # noqa: F821
    parts.append(ball("laterne", 0.6, (0, 0, 3.1), "Scheulicht", (1, 1, 1.25), 20, 14))
    for i in range(4):
        parts.append(torus(f"kaefig{i}", 0.78, 0.035, 0, M["copper"], 32, 6, matrix=Matrix.Translation((0, 0, 3.1)) @ Matrix.Rotation(math.pi / 4 * i, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X")))  # noqa: F821
    return parts


def innensonne(rnd):
    """The little sun in the middle of Kehrseite, radius 7, held by three turning rings."""
    M = Kit()
    parts = [ball("sonne", 7.0, (0, 0, 0), "Sonne", seg=40, rings=28)]
    for i, r in enumerate((9.2, 10.4, 11.6)):
        m = Matrix.Rotation(0.4 + i * 1.0, 4, "X") @ Matrix.Rotation(i * 0.8, 4, "Y")
        prof = [(r - 0.22, -0.5), (r + 0.22, -0.5), (r + 0.3, 0), (r + 0.22, 0.5), (r - 0.22, 0.5)]
        ob = lathe(f"ring{i}", prof, M["hull"], 96, closed=True)  # noqa: F821
        ob.data.transform(m)
        parts.append(ob)
        parts.append(torus(f"band{i}", r + 0.26, 0.09, 0, M["copper"], 96, 6, matrix=m))  # noqa: F821
        for k in range(6):
            a = TAU * k / 6  # noqa: F821
            p = m @ V((math.cos(a) * (r + 0.5), math.sin(a) * (r + 0.5), 0))
            parts.append(ball(f"knoten{i}{k}", 0.55, p, "NomaiKupfer", seg=12, rings=8))
    return parts


def herz(rnd):
    """The heart of Scherbenherz, radius 34: plates of cooled crust over the glow."""
    parts = [ball("glut", 31.5, (0, 0, 0), "Herzglut", seg=48, rings=32)]
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
    seeds = [random_axis(rnd) for _ in range(70)]  # noqa: F821
    who = {f.index: max(range(70), key=lambda i: f.calc_center_median().normalized().dot(seeds[i])) for f in bm.faces}
    verts, faces = [], []
    for k in range(70):
        mine = [f for f in bm.faces if who[f.index] == k]
        if not mine:
            continue
        c = seeds[k]
        lift = rnd.uniform(32.6, 34.6)
        idx = {}
        for f in mine:
            for v in f.verts:
                if v.index not in idx:
                    idx[v.index] = len(verts)
                    d = (v.co.normalized().lerp(c, 0.10)).normalized()
                    r = lift + 0.7 * noise.noise(d * 7)
                    verts += [d * r, d * 29.0]
        edges = {}
        for f in mine:
            ids = [idx[v.index] for v in f.verts]
            faces.append(tuple(ids))
            for a, b in zip(ids, ids[1:] + ids[:1]):
                edges[(a, b)] = True
        for (a, b) in edges:
            if (b, a) not in edges:
                faces.append((b, a, a + 1, b + 1))
    parts.append(raw("kruste", verts, faces, "Scherbe_seite"))
    bm.free()
    for i in range(9):      # veins that reach for the shards
        d = random_axis(rnd)  # noqa: F821
        s = d.cross(random_axis(rnd)).normalized()  # noqa: F821
        parts.append(tb(f"ader{i}", [d * 30, (d * 38 + s * 4), (d * 46 + s * 1.5), (d * 53 + s * 6)], 1.1, "Herzglut", [1.6, 1.0, 0.6, 0.1], res=6, bevel=2))
    return parts


def globus(rnd):
    parts = [ball("kugel", 0.34, (0, 0, 0), "Globus", seg=24, rings=16), torus("ring", 0.42, 0.018, 0, mat("Kupfer"), 32, 6)]  # noqa: F821
    for i in range(5):
        d = random_axis(rnd)  # noqa: F821
        parts.append(at(boulder(f"land{i}", 0.17, "GlobusLand", rnd, (1.2, 1, 0.5), sub=2), d * 0.27, d.to_track_quat("Z", "Y").to_euler()[:]))
    return parts


UHR_ARMS = 10


def planetenuhr(rnd):
    """The orrery's frame: a round table with a brass scale and ten bent arms of different height."""
    parts = [turned("tisch", [(0, -0.6), (3.5, -0.6), (3.5, 0.0), (3.35, 0.14), (3.1, 0.18), (0, 0.18)], "Holz", 40, smooth=False)]
    for i, r in enumerate((3.0, 2.35, 1.7, 1.05)):
        parts.append(torus(f"skala{i}", r, 0.03, 0.19, mat("Kupfer"), 72, 5))  # noqa: F821
    for i in range(60):
        a = TAU * i / 60  # noqa: F821
        L = 0.3 if i % 5 == 0 else 0.14
        parts.append(at(bx(f"strich{i}", (L, 0.025, 0.02), (0, 0, 0), "Kupfer"), (math.cos(a) * (3.0 - L / 2), math.sin(a) * (3.0 - L / 2), 0.195), (0, 0, a)))
    parts.append(turned("saeule", [(0.0, 0.1), (0.62, 0.15), (0.45, 0.35), (0.2, 0.6), (0.17, 1.4), (0.3, 1.55), (0.42, 1.75), (0.3, 1.85), (0, 1.86)], "Kupfer", 24))
    for i in range(UHR_ARMS):
        p, a = uhr_arm(i)
        c, s = math.cos(a), math.sin(a)
        r = math.hypot(p.x, p.y)
        z = 0.62 + 0.075 * i
        parts.append(tb(f"arm{i}", [(c * 0.15, s * 0.15, z), (c * r * 0.6, s * r * 0.6, z - 0.06), (c * r, s * r, z), (c * r, s * r, p.z - 0.45)], 0.035, "Kupfer", res=5, bevel=2))
        parts.append(torus(f"huelse{i}", 0.2, 0.035, z, mat("Kupfer"), 18, 5))  # noqa: F821
        parts.append(turned(f"teller{i}", [(0, 0), (0.12, 0.0), (0.2, 0.09), (0.17, 0.09), (0, 0.04)], "Kupfer", 14, (c * r, s * r, p.z - 0.47)))
    return parts


def uhr_arm(i):
    """Where the globe of arm i floats (Blender coordinates)."""
    a = i * 2.3999632
    r = 1.05 + 0.2 * i
    return V((math.cos(a) * r, math.sin(a) * r, 1.45 + 0.13 * ((i * 3) % 5))), a


def uhrstein(rnd):
    return [spike("o", (0, 0, 0), (0, 0, 1), 0.55, 0.2, "Laternenlicht", rnd), spike("u", (0, 0, 0), (0, 0, -1), 0.35, 0.2, "Laternenlicht", rnd), torus("ring", 0.34, 0.025, 0, mat("Kupfer"), 30, 6)]  # noqa: F821


def teich(rnd):
    """A sheet of water, radius 1 (scaled)."""
    return [turned("wasser", [(0, 0.004), (0.6, 0.002), (1.0, 0), (1.0, -0.02), (0, -0.02)], "Wasser", 48)]


def schild(rnd):
    parts = [tb("pfahl", [(0, 0, -0.4), (0.03, 0, 1.9)], 0.06, "Holz", res=1, bevel=2)]
    for i, (z, a) in enumerate(((1.65, 0.3), (1.25, 2.7))):
        v = [(-0.45, 0, -0.14), (0.45, 0, -0.14), (0.66, 0, 0), (0.45, 0, 0.14), (-0.45, 0, 0.14)]
        parts.append(at(raw(f"brett{i}", v, [(0, 1, 2, 3, 4)], "Holz", thick=0.05), (0.1 * math.cos(a), 0.1 * math.sin(a) - 0.05, z), (0, rnd.uniform(-0.08, 0.08), a)))
    return parts


def zaun(rnd):
    """6 m of crooked fence."""
    parts = []
    for i in range(5):
        x = -3 + 1.5 * i
        parts.append(tb(f"p{i}", [(x, 0, -0.4), (x + rnd.uniform(-0.08, 0.08), 0, 1.1)], 0.06, "Holz", res=1, bevel=1))
    for z in (0.45, 0.85):
        parts.append(tb(f"q{z}", [(-3.15, 0.05, z), (0, 0.07, z + rnd.uniform(-0.08, 0.08)), (3.15, 0.05, z)], 0.045, "Holz", res=3, bevel=1))
    return parts


MODELS = {
    "fels_1": lambda r: fels(r, 1.0), "fels_2": lambda r: fels(r, 0.65), "fels_3": lambda r: fels(r, 1.6), "felsnadel": felsnadel, "bogen": bogen,
    "basalt_1": lambda r: basaltsaeulen(r, 2), "basalt_2": lambda r: basaltsaeulen(r, 4), "schlot": schlot, "lavabombe": lavabombe, "einschlag": einschlag, "lavasee": lavasee,
    "kristall_1": lambda r: kristalle(r, 6, 1.0), "kristall_2": lambda r: kristalle(r, 9, 2.2), "kristall_3": lambda r: kristalle(r, 5, 0.5), "splitter": lambda r: kristalle(r, 3, 0.45, "Bunt", False),
    "tanne_1": lambda r: tanne(r, 9.0), "tanne_2": lambda r: tanne(r, 6.0), "tanne_3": lambda r: tanne(r, 12.0), "laubbaum_1": lambda r: laubbaum(r, 7.0), "laubbaum_2": lambda r: laubbaum(r, 5.0), "laubbaum_3": lambda r: laubbaum(r, 3.4),
    "totbaum_1": lambda r: totbaum(r, 6.0), "totbaum_2": lambda r: totbaum(r, 4.0), "palme_1": lambda r: palme(r, 6.5), "palme_2": lambda r: palme(r, 4.6), "kaktus": kaktus,
    "gras_1": lambda r: gras(r, 16, 0.7), "gras_2": lambda r: gras(r, 22, 1.3), "farn": farn, "blumen_1": lambda r: blumen(r, "Bluete1"), "blumen_2": lambda r: blumen(r, "Bluete2", 7, 0.45),
    "pilz_klein": lambda r: pilz(r, 1.6, 2.4, "PilzHut", 0.36), "pilz_mittel": lambda r: pilz(r, 3.0, 3.4, "PilzHut", 0.34), "pilz_gross": lambda r: pilz(r, 6.0, 4.6, "PilzHut", 0.32),
    "pilzgruppe_1": lambda r: pilzgruppe(r, "PilzHut"), "pilzgruppe_2": lambda r: pilzgruppe(r, "PilzHutBlau"), "riesenpilz": riesenpilz, "leuchtpilz": leuchtpilz, "scheublume": scheublume,
    "koralle_1": koralle_ast, "koralle_2": koralle_roehren, "koralle_3": koralle_hirn, "tang": tang, "boot": boot, "pegelturm": pegelturm, "ruine": ruine,
    "lager_1": lambda r: lager(r, 0), "lager_2": lambda r: lager(r, 1), "lager_3": lambda r: lager(r, 2), "pult": pult, "funkmast": lambda r: funkmast(r, 4.5), "teich": teich, "teleskop": lambda r: teleskop(), "schild": schild, "zaun": zaun,
    "huette": lambda r: holzhaus(r, 5.0, 5.6, 2.6, 1.2), "winzhaus": lambda r: holzhaus(r, 3.9, 4.2, 2.45), "windrad": windrad, "windrad_fluegel": windrad_fluegel, "wimpel": wimpel, "wirbel": wirbel,
    "nomaihaus_1": lambda r: nomaihaus(r, 6, 4.6, 4.4, 1, 0), "nomaihaus_2": lambda r: nomaihaus(r, 8, 5.4, 4.6, 2, 1), "nomaihaus_3": lambda r: nomaihaus(r, 4, 4.4, 4.2, 2, 0), "nomaiturm": nomaiturm, "nomailampe": nomailampe, "nomaibrunnen": nomaibrunnen,
    "glockenbogen": glockenbogen, "glocke": glocke, "domblatt": domblatt, "domsockel": domsockel, "spieluhr": spieluhr,
    "steg_dunkel": lambda r: steg(r, "Stegdunkel"), "steg_hell": lambda r: steg(r, "Steghell"), "stegmarke": stegmarke, "nadelkrone": nadelkrone,
    "innensonne": innensonne, "herz": herz, "globus": globus, "planetenuhr": planetenuhr, "uhrstein": uhrstein,
}


def main():
    wanted = [a for a in ARGS[1:] if a in MODELS] or list(MODELS)  # noqa: F821
    os.makedirs(OUT, exist_ok=True)  # noqa: F821
    for name in wanted:
        reset()  # noqa: F821
        SLOTS.clear()
        seed = sum(ord(c) * 31 ** i for i, c in enumerate(name)) % 100003
        random.seed(seed)
        ob = join(name, MODELS[name](random.Random(seed)), 6.0 if not name.startswith(("lager", "globus", "winzhaus", "planetenuhr", "schild", "zaun")) else 3.0)  # noqa: F821
        export(ob, name + ".obj")  # noqa: F821
        mtl = os.path.join(OUT, name + ".mtl")  # noqa: F821
        if os.path.exists(mtl):
            os.remove(mtl)


main()
