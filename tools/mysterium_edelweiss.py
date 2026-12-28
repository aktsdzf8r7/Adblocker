# -*- coding: utf-8 -*-
"""
The spaceship Edelweiss (props/edelweiss/edelweiss.py) as models for "Das Binäre Mysterium": the same ship, plus the landing
stage at its gate, the stone of Zank in its hall and the plates that wake it.

    blender -b -P tools/mysterium_edelweiss.py -- path/to/Zeki.BinaeresMysterium/assets/models [model ...]

Writes edelweiss_bug, _mitte, _heck, _anleger (what one sees, cut where the lights are switched on one after another),
_fein (small things), _stoss (what one walks on and bumps into: the large parts and a ramp for the winding stair), edelweiss_stein
and bordplatte. Afterwards:  tools/wand_check.py <model>.obj --boden -999 --fix, tools/lose_check.py, tools/netz.py.
"""
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
__file__ = os.path.join(TOOLS, "..", "props", "edelweiss", "edelweiss.py")      # the ship looks for its helpers from there
_ship = open(__file__, encoding="utf-8").read()
exec(_ship[:_ship.index("\nVIEWS = {")], globals())  # noqa: S102
sys.path.insert(0, TOOLS)
import netz  # noqa: E402

SLOTS = {"Rumpf": "WeissKeramik", "Kupfer": "Silber", "Dach": "Nachtblau", "Spanten": "Bordspant", "Licht": "Bordlicht", "Innen": "Bordwand", "Glas": "Bordglas"}
TILE = {"WeissKeramik": 5.0, "Silber": 2.2, "Nachtblau": 5.0, "Bordspant": 2.6, "Bordwand": 4.0, "Basalt": 2.4}
PAD, PAD_R = Vector((GATE, -23.2, DECK)), 9.4        # the landing stage: middle and radius
# exec'd in a room of its own, for the skin of dirt
AGE = {"bpy": bpy, "bmesh": bmesh, "Vector": Vector, "Matrix": Matrix, "math": math, "os": os, "random": random}
exec(open(os.path.join(TOOLS, "nomai_alter.py"), encoding="utf-8").read(), AGE)  # noqa: S102
AGE.update(ALTER_HULL=("WeissKeramik", "Nachtblau", "Bordwand"), ALTER_COPPER=())


# ------------------------------------------------------------------------------------------------ the landing stage
def stage_():
    """A round landing stage before the gate: here the ship's boat stood until its crew left in it. Its clamps are open."""
    c, R = PAD, PAD_R
    p = lambda r, a, z=0.0: c + Vector((r * math.cos(a), r * math.sin(a), z))        # noqa: E731
    n = 12
    broken = {(1, 7), (1, 8)}
    for row, (r0, r1) in enumerate(((2.35, 5.7), (5.8, 9.2))):
        for k in range(n * (row + 1)):
            m = n * (row + 1)
            a, b = TAU * (k + 0.03) / m, TAU * (k + 0.97) / m
            if (row, k) in broken:
                continue
            near = any((row, (k + s) % m) in broken for s in (-1, 1))
            blue = k % 4 == 1 if row else k % 3 == 0
            slab(BLUE if blue else WHITE, [p(r0, a), p(r1, a), p(r1, b), p(r0, b)], 0.24, Vector((0, 0, 1)), 0.5 + rnd.uniform(-0.13, 0.13), (6, 5), 0.02,
                 [(1, 0 if k == 9 else 1, 1.0)] if near else ([(rnd.choice((0, 1)), rnd.choice((0, 1)), 0.45)] if rnd.random() < 0.25 else ()))
    turned(WHITE, [(2.25, -0.24), (2.3, -0.02), (2.2, 0.0), (0.02, 0.0)], Matrix.Translation(c), 48)
    ring(SILVER, c + Vector((0, 0, -0.03)), (0, 0, 1), 2.3, 0.07, 48, 6)
    for q in range(9):          # the ship's sign lies in the middle
        t = TAU * q / 9
        d, e = Vector((math.cos(t), math.sin(t), 0)), Vector((-math.sin(t), math.cos(t), 0))
        ln = 1.9 if q % 2 else 1.5
        v = [d * 0.35, d * ln * 0.55 + e * 0.3, d * ln, d * ln * 0.55 - e * 0.3]
        BLUE.add([c + o + Vector((0, 0, h)) for h in (-0.05, 0.025) for o in v], [(3, 2, 1, 0), (4, 5, 6, 7)] + [(j, (j + 1) % 4, (j + 1) % 4 + 4, j + 4) for j in range(4)], 0.6)
    turned(GLOW, [(0.28, -0.05), (0.28, 0.03), (0.02, 0.04)], Matrix.Translation(c), 20)
    # beams below
    for r in (2.6, 5.75, 8.9):
        ring(FRAME, c + Vector((0, 0, -0.42)), (0, 0, 1), r, 0.2, 60, 7)
    for k in range(n):
        a = TAU * (k + 0.5) / n
        tube(FRAME, [p(1.2, a, -0.5), p(R + 0.1, a, -0.42)], 0.17, 7)
    for a0, a1 in ((-1.92, 3.55), (3.72, 3.95)):         # the rim, torn at the broken place
        pts = [p(R, a0 + (a1 - a0) * k / 60, -0.18) for k in range(61)]
        tube(SILVER, pts, 0.24, 10, torn=True)
    for k in range(20):         # lights around the edge, some of them are gone
        a = TAU * (k + 0.5) / 20
        if k in (11, 12, 17) or abs(a - TAU / 4) < 0.25:
            continue
        turned(SILVER, [(0.17, -0.06), (0.15, 0.06), (0.1, 0.1)], Matrix.Translation(p(R, a, 0.02)), 10)
        turned(GLOW, [(0.1, 0.05), (0.09, 0.16), (0.02, 0.2)], Matrix.Translation(p(R, a, 0.02)), 10)
    # a keel in the middle and two arms to the hull
    turned(WHITE, [(2.7, -0.6), (2.5, -1.1), (1.3, -1.9), (0.75, -3.0), (0.3, -3.9), (0.02, -4.1)], Matrix.Translation(c), 12)
    ring(SILVER, c + Vector((0, 0, -1.15)), (0, 0, 1), 2.5, 0.12, 44, 7)
    ring(SILVER, c + Vector((0, 0, -3.0)), (0, 0, 1), 0.78, 0.09, 28, 6)
    turned(GLOW, [(0.05, -4.05), (0.16, -4.2), (0.03, -4.7)], Matrix.Translation(c), 10)
    for s in (-1, 1):
        a, na = surf(GATE + s * 5.2, 4, 0.45, -0.3)
        pts = curve([a, a + na * 1.6, Vector((GATE + s * 4.9, -14.5, DECK - 3.6)), Vector((GATE + s * 3.6, -18.6, DECK - 1.7)), Vector((GATE + s * 2.2, -21.6, DECK - 0.85))], 30)
        tube(WHITE, pts, [0.62 - 0.009 * k for k in range(30)], 12)
        for k in (3, 10, 17, 24):
            ring(SILVER, pts[k], pts[k + 1] - pts[k - 1], 0.66 - 0.009 * k, 0.1, 24, 6)
        turned(SILVER, [(1.15, -0.25), (1.05, 0.15), (0.7, 0.3)], look(a, na), 16)
        tube(BLUE, [q + Vector((0, 0, 0.55 - 0.009 * k)) for k, q in enumerate(pts)][4:26], 0.09, 6)
    # the walk from the gate
    slab(FRAME, [Vector((GATE - 1.7, -12.3, DECK - 0.03)), Vector((GATE - 1.7, -14.5, DECK - 0.03)), Vector((GATE + 1.7, -14.5, DECK - 0.03)), Vector((GATE + 1.7, -12.3, DECK - 0.03))], 0.24, Vector((0, 0, 1)), 0.6, (6, 8), 0.0)
    for s in (-1, 1):
        tube(SILVER, [Vector((GATE + s * 1.72, -12.2, DECK - 0.12)), Vector((GATE + s * 1.72, -14.4, DECK - 0.12))], 0.14, 8)
        tube(FRAME, [Vector((GATE + s * 1.2, -11.8, DECK - 0.36)), Vector((GATE + s * 1.2, -18.0, DECK - 0.5))], 0.15, 7)
    # open clamps of the boat; one is snapped off
    for k, a in enumerate((0.42, math.pi - 0.42, math.pi + 0.55, -0.55)):
        d = Vector((math.cos(a), math.sin(a), 0))
        f = c + d * 7.6
        turned(WHITE, [(0.75, -0.1), (0.7, 0.18), (0.45, 0.32)], Matrix.Translation(f), 14)
        ring(SILVER, f + Vector((0, 0, 0.2)), (0, 0, 1), 0.66, 0.06, 26, 6)
        arm = curve([f + Vector((0, 0, 0.1)), f + d * 0.25 + Vector((0, 0, 0.8)), f + d * 0.9 + Vector((0, 0, 1.5)), f + d * 0.75 + Vector((0, 0, 2.3)), f + d * 0.2 + Vector((0, 0, 2.7))], 18)
        cut_ = 8 if k == 2 else 18
        tube(SILVER, arm[:cut_], [0.24 - 0.007 * j for j in range(cut_)], 9, torn=k == 2)
        if k != 2:
            turned(BLUE, [(0.03, -0.12), (0.24, -0.02), (0.2, 0.14), (0.03, 0.2)], look(arm[-1], arm[-1] - arm[-2]), 12)
        else:                   # its upper half lies on the plates
            q = f - d * 1.6 + Vector((0.3, 0.2, 0))
            tube(SILVER, curve([q + Vector((-0.8, 0.2, 0.1)), q + Vector((0, -0.1, 0.13)), q + Vector((0.7, 0.35, 0.1))], 12), 0.15, 9, torn=True)
    # lamps at the walk; one hangs
    for s in (-1, 1):
        f = Vector((GATE + s * 2.6, -15.2, DECK))
        turned(WHITE, [(0.4, -0.1), (0.34, 0.12), (0.12, 0.3)], Matrix.Translation(f), 12)
        top = f + (Vector((0, 0, 3.0)) if s < 0 else Vector((0.75, -0.35, 2.55)))
        pole = curve([f, f.lerp(top, 0.5) + Vector((0, 0, 0.0 if s < 0 else 0.25)), top], 10)
        tube(SILVER, pole, 0.075, 8)
        F = look(top, pole[-1] - pole[-2])
        turned(SILVER, [(0.08, -0.05), (0.3, 0.0), (0.26, 0.08)], F, 12)
        turned(GLOW, [(0.2, 0.06), (0.24, 0.3), (0.16, 0.6), (0.03, 0.75)], F, 12)
        turned(SILVER, [(0.2, 0.72), (0.06, 0.8), (0.02, 1.1)], F, 10)


def boulder_():
    """The stone of Zank that came through the port side and lies in the hall ever since."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1.0)
    folds = [(Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized(), rnd.uniform(0.62, 0.92)) for _ in range(16)]
    for v in bm.verts:
        q = v.co.copy()
        for d, far in folds:
            q -= d * max(0, q.dot(d) - far) * 0.85
        q *= 1 + 0.10 * noise.noise(v.co * 2.2) + 0.05 * noise.noise(v.co * 6) + 0.02 * noise.noise(v.co * 17)
        v.co = Vector((q.x * 1.55, q.y * 1.35, q.z * 1.2))
    return bm


def plate_():
    """A round plate one steps on; the glow in it is the flower of the ship."""
    I = Matrix.Identity(4)
    turned(WHITE, [(1.15, -0.05), (1.15, 0.03), (1.05, 0.09), (0.98, 0.1), (0.02, 0.1)], I, 40)
    ring(SILVER, (0, 0, 0.07), (0, 0, 1), 1.08, 0.05, 48, 6)
    ring(SILVER, (0, 0, 0.1), (0, 0, 1), 0.22, 0.025, 24, 5)
    for q in range(9):
        t = TAU * q / 9
        d, e = Vector((math.cos(t), math.sin(t), 0)), Vector((-math.sin(t), math.cos(t), 0))
        ln = 0.92 if q % 2 else 0.74
        v = [d * 0.27, d * ln * 0.58 + e * 0.14, d * ln, d * ln * 0.58 - e * 0.14]
        GLOW.add([o + Vector((0, 0, h)) for h in (0.06, 0.125) for o in v], [(3, 2, 1, 0), (4, 5, 6, 7)] + [(j, (j + 1) % 4, (j + 1) % 4 + 4, j + 4) for j in range(4)], 0.6)
    turned(GLOW, [(0.16, 0.05), (0.16, 0.13), (0.02, 0.15)], I, 20)


# ------------------------------------------------------------------------------------------------ taking it apart
def islands(mesh):
    """the connected pieces of a mesh: (faces, vertex numbers, low corner, high corner, mean tint)"""
    parent = list(range(len(mesh.v)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for f in mesh.f:
        a = root(f[0])
        for i in f[1:]:
            parent[root(i)] = a
    out = {}
    for f in mesh.f:
        out.setdefault(root(f[0]), []).append(f)
    v = np.array([tuple(p) for p in mesh.v])
    for fs in out.values():
        ids = sorted({i for f in fs for i in f})
        yield fs, ids, v[ids].min(0), v[ids].max(0), float(np.mean([mesh.c[i] for i in ids]))


def build(name, pieces, skin=0.0, smooth_=38, plain=0.0):
    """One object of all these (slot, mesh, faces) with texture coordinates; written as .obj (and .alt with its dirt)."""
    slots = sorted({s for s, _, _ in pieces})
    v, f, mat, at = [], [], [], {}
    for slot, mesh, faces in pieces:
        for face in faces:
            row = []
            for i in face:
                k = (id(mesh), i)
                if k not in at:
                    at[k] = len(v)
                    v.append(tuple(mesh.v[i]))
                row.append(at[k])
            f.append(row)
            mat.append(slots.index(slot))
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    for s in slots:
        me.materials.append(bpy.data.materials.get(s) or bpy.data.materials.new(s))
    me.polygons.foreach_set("material_index", mat)
    me.validate(clean_customdata=False)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=0.0015)
    bmesh.ops.triangulate(bm, faces=[p for p in bm.faces if len(p.verts) > 3])
    bmesh.ops.delete(bm, geom=[p for p in bm.faces if p.calc_area() < 1e-7], context="FACES")
    if plain:           # nobody sees it: fewer triangles, one normal for each corner
        bm.to_mesh(me)
        ob = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(ob)
        ob.modifiers.new("weniger", "DECIMATE").ratio = plain
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(ob)
        bm.clear()
        bm.from_mesh(me)
        bmesh.ops.triangulate(bm, faces=[p for p in bm.faces if len(p.verts) > 3])
        bmesh.ops.delete(bm, geom=[p for p in bm.faces if p.calc_area() < 1e-6], context="FACES")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for p in bm.faces:
        p.smooth = True
    for e in bm.edges:
        e.smooth = bool(plain) or (len(e.link_faces) == 2 and e.calc_face_angle(4) < math.radians(smooth_))
    uv = bm.loops.layers.uv.new("UVMap")
    for p in bm.faces:
        n = p.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        k = 1 / next((t for s, t in TILE.items() if slots[p.material_index].startswith(s)), 4.0)
        for lp in p.loops:
            a, b = [lp.vert.co[i] for i in range(3) if i != ax]
            lp[uv].uv = (0, 0) if plain else (a * k, b * k)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    for o in bpy.context.selected_objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    if skin:
        r = random.Random(sum(map(ord, name)))
        layers = AGE["_skin"](me, r, skin, 14.0, None)       # as on a house: cracks grow with the size
        if layers:
            AGE["ALT"][name] = layers
            AGE["write_alt"](name, os.path.join(OUT, name + ".alt"))
    path = os.path.join(OUT, name + ".obj")
    bpy.ops.wm.obj_export(filepath=path, export_selected_objects=True, forward_axis="NEGATIVE_Z", up_axis="Y", export_triangulated_mesh=True, export_uv=True, export_normals=True, apply_modifiers=True,
                          export_materials=True, export_colors=False, path_mode="STRIP")
    mtl = path[:-4] + ".mtl"
    if os.path.exists(mtl):
        os.remove(mtl)
    netz.convert(path)
    print(f"  {name:20s} {len(me.vertices):7d} Ecken {len(me.polygons):7d} Dreiecke", flush=True)
    bpy.data.objects.remove(ob)


def ramp():
    """What one really walks on in the winding stair: a smooth ramp just at the edges of its steps, with both sides"""
    m = Mesh("Rampe")
    del BUILT["Rampe"]
    rows = []
    for j in range(121):
        k = 30.4 * j / 120
        t = math.radians(26 * (k + 0.45))
        z = DECK + (UPPER - DECK) * k / 16 if k <= 16 else UPPER + (HELM - UPPER) * (min(k, 30) - 16) / 14
        rows.append([STAIR + Vector((r * math.cos(t), r * math.sin(t), z + h)) for h in (0.0, -0.12) for r in (0.1, 1.58)])
    v = [p for row in rows for p in row]
    f = []
    for j in range(120):
        a, b = 4 * j, 4 * j + 4
        f += [(a, a + 1, b + 1, b), (a + 2, b + 2, b + 3, a + 3), (a + 1, a + 3, b + 3, b + 1), (a, b, b + 2, a + 2)]
    m.add(v, f + [(0, 2, 3, 1), (480, 481, 483, 482)])
    return m


def main():
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for part in (hulls, nose, spine, drives, inside, gate, wounds, flower, details):
        part()
    ship = {k: len(m.v) for k, m in BUILT.items()}
    random.seed(5)
    stage_()
    look_, fine, solid = {"bug": [], "mitte": [], "heck": [], "anleger": []}, [], []
    dice = random.Random(77)
    for key, mesh in BUILT.items():
        slot = SLOTS[key]
        for faces, ids, lo, hi, tint in islands(mesh):
            mid, long_ = (lo + hi) / 2, float(np.linalg.norm(hi - lo))
            where = "anleger" if ids[0] >= ship[key] else "bug" if mid[0] < -19 else "heck" if mid[0] > 18 else "mitte"
            s = slot
            if slot in ("WeissKeramik", "Nachtblau") and tint < 0.415:
                s += "Alt"
            if slot == "Bordlicht" and 0.3 < long_ < 6 and mid[2] > -9 and dice.random() < 0.16:
                s += "Tot"
            if slot == "Bordspant" and hi[2] - lo[2] < 0.5 and hi[0] - lo[0] > 5 and hi[1] - lo[1] > 2.5:
                s = "Bordboden"
            piece = (s, mesh, faces)
            small = long_ < 1.25 and slot not in ("Bordlicht", "Bordglas")
            (fine if small else look_[where]).append(piece)
            stairs = math.hypot(mid[0] - STAIR.x, mid[1] - STAIR.y) < 1.75 and long_ < 9 and -1.65 < mid[2] < 7.7 and not (slot == "WeissKeramik" and long_ > 8)
            collar = slot == "Silber" and 3 < long_ < 6 and hi[2] - lo[2] < 1
            if not small and slot != "Bordlicht" and (not stairs or collar) and not (slot == "Bordspant" and sorted(hi - lo)[1] < 0.5 and long_ < 3):
                solid.append(("Bordwand", mesh, faces))
    r = ramp()
    solid.append(("Bordwand", r, r.f))
    want = [a for a in ARGS[1:] if not a.startswith("--")]
    todo = [("edelweiss_" + k, p, 0.5) for k, p in look_.items()] + [("edelweiss_fein", fine, 0.0), ("edelweiss_stoss", solid, 0.0)]
    for name, pieces, skin in todo:
        if not want or name in want:
            build(name, pieces, skin, plain=0.38 if name.endswith("stoss") else 0.0)
    if want and "bordplatte" not in want:
        return
    stone = Mesh("Stein")
    bm = boulder_()
    stone.add([v.co for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces])
    build("edelweiss_stein", [("Basalt", stone, stone.f)], 0.0, 28)
    for m in BUILT.values():
        m.v, m.f, m.c = [], [], []
    plate_()
    build("bordplatte", [({"Licht": "Plattenlicht"}.get(k, SLOTS.get(k)), m, m.f) for k, m in BUILT.items() if m.f and k in SLOTS])


main()
