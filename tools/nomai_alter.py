# -*- coding: utf-8 -*-
"""
281,000 years: wear and tear for every Nomai model of all mods. exec'd into the globals of the model scripts after
tools/nomai_kit.py; their join() calls altern(ob) as its last step before the texture coordinates are laid out.

What it does to a finished model, piece by piece (a piece = whatever hangs together in the mesh):
  hull    chips knocked out of the edges, bites out of eaves and cornices (rough stone inside: slot *Bruch), plates that
          have fallen off, plates that were replaced by others (slot *Alt)
  copper  some parts green all over (slot *Patina; soft patches come with the skin), sections of bands and railings missing with crumpled ends
  lights  some lamps are dead, stretches of light lines have gone out (slot *Tot)
  cloth   torn edges
  all     walls that have settled a little; stones below the places they broke out of
and lays a skin of dirt over it, which goes into <model>.alt: soot in the corners, streaks below ledges, damp at the foot,
branching cracks. The DLL draws that skin as a dark see-through layer (Alterung.cs), so it works on the game's materials.
"""
import struct

import numpy as np
from mathutils import noise as _mn
from mathutils.bvhtree import BVHTree as _BVH

ALT = {}           # object name -> skin
ALTER_HULL = ("NomaiHuelle", "VesselHuelle")
ALTER_COPPER = ("NomaiKupfer", "VesselKupfer")
ALTER_GLOW = ("NomaiLeuchten", "VesselLeuchten")
ALTER_CLOTH = ("Stoff", "StoffGrau")
_PREVIEW = {"Bruch": (0.26, 0.22, 0.18), "Alt": (0.36, 0.30, 0.25), "Patina": (0.27, 0.32, 0.26), "Tot": (0.10, 0.12, 0.15)}


def _alter_mat(base, tail):
    name = base + tail
    return bpy.data.materials.get(name) or material(name, _PREVIEW[tail], 0.0, 0.85)


def _slot(me, m):
    for i, x in enumerate(me.materials):
        if x is not None and x.name == m.name:
            return i
    me.materials.append(m)
    return len(me.materials) - 1


def _islands(bm):
    seen, out = set(), []
    for f in bm.faces:
        if f.index in seen:
            continue
        seen.add(f.index)
        todo, part = [f], []
        while todo:
            g = todo.pop()
            part.append(g)
            for v in g.verts:
                for h in v.link_faces:
                    if h.index not in seen:
                        seen.add(h.index)
                        todo.append(h)
        out.append(part)
    return out


def _rock(bm, c, r, rnd, slot):
    """A crooked stone, used to knock chips out and as rubble."""
    q = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    turn = Matrix.Rotation(rnd.uniform(0, TAU), 3, Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1.01))).normalized())
    s = Vector((rnd.uniform(0.8, 1.35), rnd.uniform(0.65, 1.0), rnd.uniform(0.55, 0.9)))
    for v in q["verts"]:
        k = rnd.uniform(0.78, 1.12)
        v.co = c + turn @ Vector((v.co.x * s.x, v.co.y * s.y, v.co.z * s.z)) * (r * k)
        for f in v.link_faces:
            f.material_index, f.smooth = slot, False
    return q["verts"]


def _volume(me):
    bm = bmesh.new()
    bm.from_mesh(me)
    v = abs(bm.calc_volume())
    bad = sum(1 for e in bm.edges if not e.is_manifold)
    bm.free()
    return v, bad


def _outwards(me, what=""):
    """Turns a closed body round whose faces look inwards: the game would show and feel it from inside only."""
    bm = bmesh.new()
    bm.from_mesh(me)
    if bm.faces and bm.calc_volume(signed=True) < -1e-4 and all(e.is_manifold for e in bm.edges):
        print("    nach innen gekehrt:", what)
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.to_mesh(me)
    bm.free()


def _chip(part_mesh, base, rnd, strength, budget, fallen):
    """Knocks chips and bites out of one closed piece of hull. Returns the new mesh or None."""
    bm = bmesh.new()
    bm.from_mesh(part_mesh)
    if any(not e.is_manifold for e in bm.edges):
        bm.free()
        return None
    runs = []
    for e in bm.edges:
        L = e.calc_length()
        if L > 0.35 and e.is_convex and e.calc_face_angle(0.0) > 0.6:
            runs.append((e.verts[0].co.copy(), e.verts[1].co.copy(), sum((f.normal for f in e.link_faces), Vector()).normalized(), L))
    size = max((max(v.co[i] for v in bm.verts) - min(v.co[i] for v in bm.verts)) for i in range(3))
    thin = min((max(v.co[i] for v in bm.verts) - min(v.co[i] for v in bm.verts)) for i in range(3))
    bm.free()
    if not runs or size < 0.7:
        return None
    total = sum(r[3] for r in runs)
    want = min(budget[0], 18, int(total * 0.16 * strength / max(1.0, size / 9.0) + rnd.random()))
    cutters, spots = bmesh.new(), []
    for _ in range(want * 3):
        if len(spots) >= want:
            break
        a, b, n, L = rnd.choices(runs, weights=[r[3] for r in runs])[0]
        r = min(rnd.uniform(0.10, 0.26) * max(0.8, size / 5.0) ** 0.7, size * 0.11, L * 0.6)
        if rnd.random() < 0.14 and thin > 0.3:
            r *= 2.1
        c = a.lerp(b, rnd.uniform(0.06, 0.94)) + n * r * rnd.uniform(0.18, 0.42)
        if any((c - q).length < (r + s) * 1.35 for q, s, _ in spots):
            continue
        spots.append((c, r, n))
        _rock(cutters, c, r, rnd, 0)
    if not spots:
        cutters.free()
        return None
    ob = bpy.data.objects.new("alter_teil", part_mesh)
    bpy.context.collection.objects.link(ob)
    cm = bpy.data.meshes.new("alter_schnitt")
    cutters.to_mesh(cm)
    cutters.free()
    cm.materials.append(_alter_mat(base, "Bruch"))
    co = bpy.data.objects.new("alter_schnitt", cm)
    bpy.context.collection.objects.link(co)
    before, _ = _volume(part_mesh)
    m = ob.modifiers.new("b", "BOOLEAN")
    m.object, m.operation, m.solver, m.material_mode = co, "DIFFERENCE", "EXACT", "TRANSFER"
    dg = bpy.context.evaluated_depsgraph_get()
    new = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    _outwards(new, "Abplatzer")
    bpy.data.objects.remove(ob)
    bpy.data.objects.remove(co)
    bm = bmesh.new()
    bm.from_mesh(new)
    bm.faces.index_update()
    parts = sorted(_islands(bm), key=len, reverse=True)

    def reach(fs):
        return max(max(v.co[i] for f in fs for v in f.verts) - min(v.co[i] for f in fs for v in f.verts) for i in range(3))
    crumbs = [f for q in parts[1:] if reach(q) < size * 0.3 for f in q]
    if crumbs:
        bmesh.ops.delete(bm, geom=crumbs, context="FACES")
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        bm.to_mesh(new)
    bm.free()
    after, bad = _volume(new)
    if not new.polygons or bad or not before * 0.72 < after <= before * 1.001:
        bpy.data.meshes.remove(new)
        return None
    budget[0] -= len(spots)
    fallen += [(c, r, n) for c, r, n in spots if r > 0.24]
    return new


def _bite(bm, faces, rnd, r, slot, crumple):
    """Tears a section out of a thin piece (band, rail, cloth) and closes the ends."""
    c = rnd.choice(faces).calc_center_median()
    gone = [f for f in faces if (f.calc_center_median() - c).length < r * rnd.uniform(0.85, 1.15)]
    if not gone or len(gone) > len(faces) * 0.4:
        return
    rim = {v for f in gone for v in f.verts}
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    rim = [v for v in rim if v.is_valid and v.link_faces]
    edges = [e for e in {e for v in rim for e in v.link_edges} if e.is_boundary]
    if edges:
        new = bmesh.ops.holes_fill(bm, edges=edges, sides=0)["faces"]
        for f in new:
            f.material_index = slot
    for v in rim:
        v.co += Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1.3, 0.5))) * crumple


def _fall_off(bm, part, others):
    """After the bites: drops the ends of a torn piece that no longer hang on anything. others: BVH of the rest."""
    seen, ends = set(), []
    for start in part:
        if not start.is_valid or start in seen:
            continue
        seen.add(start)
        todo, end = [start], []
        while todo:         # over all faces, so that the new caps of the torn ends go along
            f = todo.pop()
            end.append(f)
            for v in f.verts:
                for g in v.link_faces:
                    if g not in seen:
                        seen.add(g)
                        todo.append(g)
        ends.append(end)
    if len(ends) < 2:
        return
    ends.sort(key=len, reverse=True)

    def hangs(end):
        return any((others.find_nearest(v.co, 0.1)[0] is not None) for f in end for v in f.verts)
    keep = [e for e in ends if hangs(e)] or ends[:1]
    gone = [f for e in ends if e not in keep for f in e]
    if gone:
        bmesh.ops.delete(bm, geom=gone, context="FACES")
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")


def _patches(p, wave, seed):
    return _mn.fractal(p / wave + Vector((seed, seed * 0.7, -seed)), 0.9, 2.1, 4)


def altern(ob, strength=1.0, ground=None, keep=(), seed=None, breaks=1.0, rubble=False):
    """ground: height of the ground the model stands on (rubble lies there), None for things in space.
    keep: material names that must stay as they are. breaks: how readily copper bands lose a section.
    rubble: stones lie on the floors of the model itself, never on the ground around it."""
    rnd = random_for(ob, seed)
    me = ob.data
    names = [m.name if m else "" for m in me.materials]
    kind = {}
    for i, n in enumerate(names):
        for tag, group in (("hull", ALTER_HULL), ("copper", ALTER_COPPER), ("glow", ALTER_GLOW), ("cloth", ALTER_CLOTH)):
            if n in group and n not in keep:
                kind[i] = (tag, n)
    hulls = [n for t, n in kind.values() if t == "hull"]
    if not kind:
        return ob
    sd = rnd.uniform(0, 50)
    span = max(ob.dimensions) or 1.0
    fallen, budget = [], [int(150 * strength)]

    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.index_update()
    pieces = _islands(bm)
    # ---- hull: closed pieces are cut one by one
    swap = []
    for part in pieces:
        k = kind.get(part[0].material_index)
        if not k or k[0] != "hull" or budget[0] <= 0 or len(part) > 9000:
            continue
        index = {}
        for f in part:
            for v in f.verts:
                index.setdefault(v, len(index))
        pm = bpy.data.meshes.new("alter_teil")
        pm.from_pydata([v.co[:] for v in index], [], [[index[v] for v in f.verts] for f in part])
        pm.polygons.foreach_set("material_index", [f.material_index for f in part])
        pm.polygons.foreach_set("use_smooth", [f.smooth for f in part])
        for m in me.materials:
            pm.materials.append(m)
        new = _chip(pm, k[1], rnd, strength, budget, fallen)
        if new is not None:
            swap.append((part, new))
    bmesh.ops.delete(bm, geom=list({f for part, _ in swap for f in part}), context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    for _, new in swap:
        remap = [_slot(me, m) if m else 0 for m in new.materials]
        idx = [remap[p.material_index] for p in new.polygons]
        new.polygons.foreach_set("material_index", idx)
        bm.from_mesh(new)
        bpy.data.meshes.remove(new)

    # ---- plates that fell off or were replaced
    for base in set(hulls):
        broken, other = _slot(me, _alter_mat(base, "Bruch")), _slot(me, _alter_mat(base, "Alt"))
        home = names.index(base)
        plates = [f for f in bm.faces if f.material_index == home and len(f.verts) == 4 and 0.35 < f.calc_area() < max(14.0, (span / 14) ** 2)]
        off = []
        for f in plates:
            x = rnd.random() + 0.25 * _patches(f.calc_center_median(), 3.0 + span / 12, sd)
            if x < 0.035 * strength:
                off.append(f)
            elif x < 0.15 * strength:
                f.material_index = other
        if off:
            depth = {f: min(0.05, 0.012 * math.sqrt(f.calc_area()) + 0.012) for f in off}
            normal = {f: f.normal.copy() for f in off}
            bmesh.ops.inset_individual(bm, faces=off, thickness=0.012, depth=0.0, use_even_offset=True)
            for f in off:
                f.material_index = broken
                for v in f.verts:
                    v.co -= normal[f] * depth[f]

    # ---- copper, light lines, cloth
    soft = {i for i, (t, _) in kind.items() if t != "hull"}
    unit = max(0.22, span / 90)
    long_ = [e for e in bm.edges if e.calc_length() > unit * 1.5 and e.link_faces and all(f.material_index in soft for f in e.link_faces)]
    if long_:
        by = {}
        for e in long_:
            by.setdefault(min(30, int(e.calc_length() / unit)), []).append(e)
        for cuts, es in by.items():
            es = [e for e in es if e.is_valid]
            bmesh.ops.subdivide_edges(bm, edges=es, cuts=cuts, use_grid_fill=False)
    bm.faces.index_update()
    pieces, bitten = _islands(bm), []
    whose, corners, sides = [], [], []       # everything before the bites, and which piece each face belongs to
    for i, part in enumerate(pieces):
        for f in part:
            sides.append([len(corners) + j for j in range(len(f.verts))])
            corners += [v.co.copy() for v in f.verts]
            whose.append(i)
    for number, part in enumerate(pieces):
        k = kind.get(part[0].material_index)
        if not k or k[0] == "hull":
            continue
        tag, base = k
        pts = [v.co for f in part for v in f.verts]
        box = sorted(max(p[i] for p in pts) - min(p[i] for p in pts) for i in range(3))
        if tag == "copper":
            green = _slot(me, _alter_mat(base, "Patina"))
            if rnd.random() < 0.10 * strength and box[2] < 6:      # gone green all over; patches elsewhere: _skin
                for f in part:
                    f.material_index = green
            hangs = max(max(p[i] for p in pts) - min(p[i] for p in pts) for i in (0, 1)) < 0.2       # chains hold lamps
            if box[2] > 1.6 and len(part) > 24 and not hangs and rnd.random() < 0.34 * strength * breaks:
                area = sum(f.calc_area() for f in part)
                thick = max(0.03, min(area / (box[2] * 6.3), box[2] * 0.08))
                for _ in range(1 + (box[2] > 8)):
                    live = [f for f in part if f.is_valid]
                    if live:
                        _bite(bm, live, rnd, rnd.uniform(2.2, 5.0) * thick + 0.18 + unit * 0.5, green, thick * 0.35)
                bitten.append(number)
        elif tag == "glow":
            dead = _slot(me, _alter_mat(base, "Tot"))
            lamp = box[2] < 2.2 and box[2] < 3.2 * max(box[0], 1e-3)
            if lamp:
                if rnd.random() < 0.22 * strength:
                    for f in part:
                        f.material_index = dead
            elif box[2] > 1.0:
                for f in part:
                    if _patches(f.calc_center_median(), 1.6 + span / 40, sd + 9) > 0.24:
                        f.material_index = dead
        elif tag == "cloth" and box[2] > 1.0:
            for _ in range(2 + int(box[2])):
                live = [f for f in part if f.is_valid and f.calc_area() > 1e-4]
                if live:
                    _bite(bm, live, rnd, rnd.uniform(0.12, 0.3), live[0].material_index, 0.02)
            bitten.append(number)
    for number in bitten:
        rest = [s for s, w in zip(sides, whose) if w != number]
        _fall_off(bm, pieces[number], _BVH.FromPolygons(corners, rest))

    # ---- rubble below the big bites
    if (ground is not None or rubble) and hulls:
        broken = _slot(me, _alter_mat(hulls[0], "Bruch"))
        whole = names.index(hulls[0])
        tree = _BVH.FromBMesh(bm)
        rnd.shuffle(fallen)
        for c, r, n in fallen[:26]:
            for _ in range(rnd.randint(1, 3)):
                out = Vector((n.x, n.y, 0))
                p = c + (out.normalized() if out.length > 0.1 else Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0))) * rnd.uniform(0.5, 1.6) + Vector((rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5), 0))
                hit = tree.ray_cast(p, Vector((0, 0, -1)))
                z = hit[0].z if hit[0] is not None and hit[1].z > 0.7 else ground
                if z is None:
                    continue
                if ground is not None:
                    z = max(z, ground)
                s = r * rnd.uniform(0.35, 0.75)
                _rock(bm, Vector((p.x, p.y, z + s * 0.25)), s, rnd, broken if rnd.random() < 0.6 else whole)

    # ---- whatever is still open gets closed: a surface without a back is see-through from behind (tools/wand_check.py)
    rim = [e for e in bm.edges if e.is_boundary]
    if rim:
        slot = {v: e.link_faces[0].material_index for e in rim for v in e.verts}
        for f in bmesh.ops.holes_fill(bm, edges=rim, sides=0)["faces"]:
            f.material_index = slot.get(f.verts[0], 0)
            near = next((e.link_faces for e in f.edges if len(e.link_faces) == 2), None)
            if near:        # turned like its neighbours: along a shared edge the two run against each other
                e = next(e for e in f.edges if len(e.link_faces) == 2)
                a, b = [next(q for q in g.loops if q.edge == e).vert for g in e.link_faces]
                if a == b:
                    f.normal_flip()

    # ---- everything has settled a little (the same field for all pieces, so nothing comes apart)
    amp = min(0.035, 0.0022 * span) * strength
    for v in bm.verts:
        q = v.co / max(3.5, span / 8) + Vector((sd, 0, 0))
        v.co += (Vector(_mn.noise_vector(q)) + 0.4 * Vector(_mn.noise_vector(q * 3.1))) * amp
    bmesh.ops.dissolve_degenerate(bm, dist=0.0015, edges=bm.edges)
    # the settled plates are no longer flat: split them here, so that the skin lies on the very same triangles
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.update()
    ALT[ob.name] = _skin(me, rnd, strength, span, ground)
    return ob


def random_for(ob, seed):
    import random as _r
    return _r.Random(seed if seed is not None else sum(ord(c) * 17 ** (i % 5) for i, c in enumerate(ob.name)))


# ------------------------------------------------------------------------------------------ the skin of dirt
def _skin(me, rnd, strength, span, ground):
    """[(positions, uv, alpha, triangles)] for walls, floors, cracks and verdigris, in Blender coordinates."""
    dirty = {i for i, m in enumerate(me.materials) if m and m.name.startswith(ALTER_HULL)}
    bm = bmesh.new()
    bm.from_mesh(me)
    tree = _BVH.FromBMesh(bm)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index not in dirty or f.calc_area() < 0.0008 * max(1, span / 12) ** 2], context="FACES")
    if not bm.faces:
        bm.free()
        return None
    bmesh.ops.triangulate(bm, faces=bm.faces)
    fine = max(0.75, span / 34)
    for _ in range(6):
        es = [e for e in bm.edges if e.calc_length() > fine]
        if not es or len(bm.verts) > 70000:
            break
        bmesh.ops.subdivide_edges(bm, edges=es, cuts=1, use_grid_fill=False)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bm.normal_update()
    low = min(v.co.z for v in bm.verts) if ground is None else ground
    reach = min(2.4, 0.5 + span * 0.08)
    lift = 0.004 + span * 0.00008
    rays = [Vector((math.cos(k * 2.4) * math.sqrt(1 - z * z), math.sin(k * 2.4) * math.sqrt(1 - z * z), z)) for k, z in enumerate((0.15, 0.3, 0.45, 0.6, 0.75, 0.88, 0.98))]
    shade = {}

    def alpha(v, n):
        key = (v.index, round(n.x, 1), round(n.y, 1), round(n.z, 1))
        if key in shade:
            return shade[key]
        p = v.co + n * 0.02
        t = n.to_track_quat("Z", "Y").to_matrix()
        closed = 0.0
        for r in rays:
            hit = tree.ray_cast(p, t @ r, reach)
            if hit[0] is not None:
                closed += (1 - hit[3] / reach) * (0.6 + 0.4 * r.z)
        ao = min(1.0, closed / 2.6)
        side = 1 - abs(n.z)
        drip = 0.0
        if side > 0.5:              # below a ledge water has run down
            hit = tree.ray_cast(p + n * 0.05, UPWARD, 3.5)
            if hit[0] is not None:
                drip = 0.55 * (1 - hit[3] / 3.5)
        foot = 0.5 * max(0.0, 1 - (v.co.z - low) / 1.6) if ground is not None else 0.0
        spots = max(0.0, _patches(v.co, 1.7 + span / 30, 4.0) + 0.10) * 0.95
        under = 0.25 if n.z < -0.6 else 0.0
        a = shade[key] = max(0.0, min(0.88, (0.04 + 0.66 * ao + 0.8 * drip * side + 0.8 * foot + 0.8 * spots + under) * (0.5 + 0.45 * strength)))
        return a

    bm.verts.index_update()
    out = []
    tile = 3.2 * max(1.0, span / 40)
    for floor in (False, True):
        pos, uv, al, tri, index = [], [], [], [], {}
        for f in bm.faces:
            n = f.normal
            if (abs(n.z) > 0.72) != floor:
                continue
            axis = 2 if floor else (0 if abs(n.x) > abs(n.y) else 1)
            ids = []
            for v in f.verts:
                k = (v.index, axis, round(n.x, 1), round(n.y, 1), round(n.z, 1))
                if k not in index:
                    index[k] = len(pos)
                    pos.append(v.co + n * lift)
                    c = v.co
                    uv.append((c.x / tile, c.y / tile) if axis == 2 else ((c.y if axis == 0 else c.x) / tile, c.z / tile))
                    al.append(alpha(v, n))
                ids.append(index[k])
            tri += [(ids[0], ids[i], ids[i + 1]) for i in range(1, len(ids) - 1)]
        out.append((pos, uv, al, tri))
    out.append(_cracks(bm, tree, rnd, strength, span, lift))
    bm.free()
    out.append(_verdigris(me, tree, rnd, strength, span, lift))
    return out


def _verdigris(me, tree, rnd, strength, span, lift):
    """Green tarnish on the copper: thick where water stands, in soft patches everywhere."""
    copper = {i for i, m in enumerate(me.materials) if m and m.name in ALTER_COPPER}
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index not in copper], context="FACES")
    bm.normal_update()
    bm.faces.index_update()
    pos, uv, al, tri = [], [], [], []
    seed = rnd.uniform(0, 40)
    for part in _islands(bm):
        pts = [v.co for f in part for v in f.verts]
        box = sorted(max(p[i] for p in pts) - min(p[i] for p in pts) for i in range(3))
        if box[2] < 0.35 * max(1.0, span / 25) or len(pos) > 60000:
            continue
        level = rnd.uniform(-0.12, 0.22)
        index = {}
        for f in part:
            for v in f.verts:
                if v not in index:
                    index[v] = len(pos)
                    pos.append(v.co + v.normal * (lift + 0.001))
                    uv.append(((v.co.x + v.co.y) / 1.1, (v.co.z + 0.6 * v.co.y) / 1.1))
                    wet = 0.22 * max(0.0, v.normal.z)
                    al.append(max(0.0, min(0.95, (_patches(v.co, 0.7 + span / 90, seed) - level + wet) * 3.2)) * min(1.0, 0.5 + 0.5 * strength))
            ids = [index[v] for v in f.verts]
            tri += [(ids[0], ids[i], ids[i + 1]) for i in range(1, len(ids) - 1)]
    bm.free()
    return pos, uv, al, tri


UPWARD = Vector((0, 0, 1))


def _cracks(bm, tree, rnd, strength, span, lift):
    """Branching cracks: ribbons that crawl over the hull."""
    pos, uv, al, tri = [], [], [], []
    faces = [f for f in bm.faces if f.calc_area() > 0.02]
    weights = [f.calc_area() for f in faces]
    if not faces:
        return pos, uv, al, tri
    k = max(1.0, span / 26)
    count = min(110, int(sum(weights) / (15.0 * k * k) * strength) + 1)

    def crawl(p, n, way, length, width, depth):
        prev = None
        done, step = 0.0, 0.13 * k
        while done < length:
            hit = tree.find_nearest(p, 0.25 * k)
            if hit[0] is None or hit[1].dot(n) < 0.6:
                return
            q, n2 = hit[0], hit[1]
            n = n2
            side = n.cross(way)
            if side.length < 0.1:
                return
            side.normalize()
            w = width * (1 - done / length) ** 0.7 * rnd.uniform(0.6, 1.3)
            i = len(pos)
            pos.extend((q + n * (lift + 0.003) + side * w, q + n * (lift + 0.003) - side * w))
            uv.extend(((0.5, 0.5), (0.5, 0.5)))
            al.extend((0.88, 0.88))
            if prev is not None:
                tri.extend(((prev, prev + 1, i), (prev + 1, i + 1, i)))
            prev = i
            turn = rnd.gauss(0, 0.42)
            way = (way * math.cos(turn) + side * math.sin(turn)).normalized()
            way = (way - n * way.dot(n)).normalized()
            p = q + way * step
            done += step
            if depth < 2 and rnd.random() < 0.13:
                a = rnd.choice((-1, 1)) * rnd.uniform(0.5, 1.1)
                crawl(q, n, way * math.cos(a) + side * math.sin(a), (length - done) * rnd.uniform(0.35, 0.7), w * 0.7, depth + 1)

    for f in rnd.choices(faces, weights=weights, k=count):
        n = f.normal.copy()
        a = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))
        a = a - n * a.dot(n)
        if a.length > 0.1:
            crawl(f.calc_center_median(), n, a.normalized(), rnd.uniform(0.7, 3.0) * k, rnd.uniform(0.008, 0.02) * k, 0)
    return pos, uv, al, tri


def write_alt(name, path):
    """Unity coordinates. "ALTR", then for walls, floors, cracks and verdigris: vertices, corners, positions, uv, alpha, indices."""
    skin = ALT.get(name)
    if not skin:
        if os.path.exists(path):
            os.remove(path)
        return 0
    with open(path, "wb") as f:
        f.write(b"ALTR")
        for pos, uv, al, tri in skin:
            f.write(struct.pack("<ii", len(pos), 3 * len(tri)))
            f.write(np.array([(-p.x, p.z, -p.y) for p in pos], "<f4").tobytes())
            f.write(np.array(uv, "<f4").tobytes())
            f.write((np.array(al, "f4") * 255).astype("u1").tobytes())
            f.write(np.array(tri, "<i4").tobytes())
    return sum(len(s[0]) for s in skin)
