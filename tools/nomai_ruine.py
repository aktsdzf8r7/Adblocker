# -*- coding: utf-8 -*-
"""
Real damage for buildings that have stood empty for 281,000 years: walls and roofs that broke out, snapped columns. What
broke out lies below as the very pieces that are missing above. exec'd into the globals of a model script after
tools/nomai_alter.py (which does the small wear afterwards); works on the list of parts before they are joined.

    ruin(parts, [bruch(x, y, z, r), ...], rnd, ground=0.0, clear=[(x, y, r), ...])

A break is a jagged lump of radius r at (x, y, z): everything inside is cut away with rough edges. Hull that is cut out
comes apart into blocks which fall straight down or outwards. Whatever has lost its hold falls down or is gone.
clear: spots (doors, texts, plates) where nothing may lie.
"""
_CORE = {"NomaiHuelle": "NomaiHuelleBruch", "VesselHuelle": "VesselHuelleBruch", "NomaiKupfer": "NomaiKupferPatina", "VesselKupfer": "VesselKupferPatina",
         "NomaiLeuchten": "NomaiLeuchtenTot", "VesselLeuchten": "VesselLeuchtenTot"}


def bruch(x, y, z, r, flat=1.0, out=None, drop=True, jag=0.0):
    """flat: height of the lump relative to its width. out: (x, y) the blocks fall towards, default: away from the middle.
    jag: metres of splinters in the cut, for columns that are thin compared with the lump."""
    return {"c": Vector((x, y, z)), "r": r, "flat": flat, "out": out, "drop": drop, "jag": jag}


def _main_mat(o):
    me = o.data
    if not me.materials:
        return ""
    count = {}
    for p in me.polygons:
        count[p.material_index] = count.get(p.material_index, 0) + p.area
    m = me.materials[max(count, key=count.get)] if count else None
    return m.name if m else ""


def _core(o):
    name = _CORE.get(_main_mat(o))
    if not name:
        return next((m for m in o.data.materials if m), None) or bpy.data.materials.get("Fels") or _alter_mat("NomaiHuelle", "Bruch")
    for tail in ("Bruch", "Patina", "Tot"):
        if name.endswith(tail):
            return _alter_mat(name[:-len(tail)], tail)


def _box(o):
    v = [p.co for p in o.data.vertices]
    return Vector([min(p[i] for p in v) for i in range(3)]), Vector([max(p[i] for p in v) for i in range(3)])


def _lump(b, rnd):
    """Broken masonry: big flat facets, stepped like courses of stone."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=5 if b["jag"] else 3, radius=1.0)
    s = rnd.uniform(0, 99)
    fine = b["jag"] / b["r"]
    for v in bm.verts:
        k = 0.92 + 0.34 * _mn.noise(v.co * 1.7 + Vector((s, 0, 0))) + 0.16 * _mn.noise(v.co * 5.3 + Vector((0, s, 0))) + rnd.uniform(-0.04, 0.04)
        if fine:
            k = 0.94 + 0.12 * _mn.noise(v.co * 1.7 + Vector((s, 0, 0))) + fine * (_mn.noise(v.co / (fine * 1.3) + Vector((s, s, 0))) + rnd.uniform(-0.25, 0.25))
        v.co = Vector((v.co.x, v.co.y, v.co.z * b["flat"])) * (b["r"] * k)
    bm.transform(Matrix.Translation(b["c"]))
    me = bpy.data.meshes.new("bruch")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("bruch", me)
    bpy.context.collection.objects.link(ob)
    return ob


def _bool(o, cutter, how):
    m = o.modifiers.new("b", "BOOLEAN")
    m.object, m.operation, m.solver, m.material_mode = cutter, how, "EXACT", "TRANSFER"
    m.use_self = True
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    o.modifiers.remove(m)
    _outwards(me, o.name + " " + how)
    return me


def _closed(me):
    bm = bmesh.new()
    bm.from_mesh(me)
    ok = all(e.is_manifold for e in bm.edges)
    bm.free()
    return ok


def seal(parts):
    """Closes every open end: roofs get an underside, shafts a foot, bars their ends. A surface without a back is
    see-through from behind in the game and lets the player through (tools/wand_check.py looks for that)."""
    for o in parts:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        rim = [e for e in bm.edges if e.is_boundary]
        if rim:
            mat = {e: e.link_faces[0].material_index for e in rim}
            for f in bmesh.ops.holes_fill(bm, edges=rim, sides=0)["faces"]:
                f.material_index = next((mat[e] for e in f.edges if e in mat), 0)
                f.smooth = False
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bm.to_mesh(o.data)
            _outwards(o.data, o.name)
        bm.free()
    return parts


def _pieces(objs):
    """[(object, vertex indices, BVH, lowest point)] for everything that hangs together"""
    out = []
    for o in objs:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.faces.index_update()
        bm.verts.index_update()
        for part in _islands(bm):
            index = {}
            for f in part:
                for v in f.verts:
                    index.setdefault(v.index, len(index))
            co = [o.data.vertices[i].co.copy() for i in index]
            sides = [[index[v.index] for v in f.verts] for f in part]
            tree = _BVH.FromPolygons(co, sides, epsilon=0.03)
            lo, hi = Vector([min(p[i] for p in co) for i in range(3)]), Vector([max(p[i] for p in co) for i in range(3)])
            out.append((o, set(index), tree, lo, hi, co, _BVH.FromPolygons(co, sides)))      # the last one without the margin
        bm.free()
    return out


def _inside(tree, p):
    """Is p inside the closed body? (odd number of walls on the way out)"""
    way, n, at = Vector((0.31, 0.27, 0.912)).normalized(), 0, p
    while n < 60:
        hit = tree.ray_cast(at, way)
        if hit[0] is None:
            break
        n += 1
        at = hit[0] + way * 1e-4
    return n % 2 == 1


def _touch(pa, pb):
    if any(pa[3][i] > pb[4][i] + 0.06 or pb[3][i] > pa[4][i] + 0.06 for i in range(3)):
        return False
    if pa[2].overlap(pb[2]):
        return True
    # one inside the other or nearly touching; a room inside its own wall belongs to it, however thick the wall
    few, tree, exact = (pa[5], pb[2], pb[6]) if len(pa[5]) < len(pb[5]) else (pb[5], pa[2], pa[6])
    for p in few[::max(1, len(few) // 40)]:
        hit = tree.find_nearest(p, 3.0)
        if hit[0] is not None and (hit[3] < 0.06 or hit[3] < (3.0 if pa[0] == pb[0] else 0.6) and _inside(exact, p)):
            return True
    return False


def _held(pieces, level):
    """Indices of the pieces that rest on the ground, directly or through others."""
    n = len(pieces)
    held = {i for i in range(n) if pieces[i][3].z < level}
    todo = list(held)
    while todo:
        a = todo.pop()
        for b in range(n):
            if b not in held and _touch(pieces[a], pieces[b]):
                held.add(b)
                todo.append(b)
    return held


def fasten(parts, mat, ground=0.0):
    """Nothing hangs in the air: what touches nothing that stands on the ground gets short copper holders to the nearest
    part that does."""
    level = max(min(_box(o)[0].z for o in parts) + 0.05, ground + 0.1)
    pieces = _pieces(parts)
    held = _held(pieces, level)
    loose = [i for i in range(len(pieces)) if i not in held]
    if not loose:
        return parts
    groups, fast = [], [i for i in range(len(pieces)) if i not in held]
    while loose:
        group, todo = [], [loose.pop(0)]
        while todo:
            a = todo.pop()
            group.append(a)
            for b in [b for b in loose if _touch(pieces[a], pieces[b])]:
                loose.remove(b)
                todo.append(b)
        groups.append(group)
    sides = {}
    for o in parts:
        for p in o.data.polygons:
            sides.setdefault((o.name, p.vertices[0]), []).append(tuple(p.vertices))

    def body(idx, verts, faces):
        for i in idx:
            o, own = pieces[i][0], pieces[i][1]
            k = {v: len(verts) + q for q, v in enumerate(own)}
            verts += [o.data.vertices[v].co.copy() for v in own]
            for v in own:
                faces += [[k[c] for c in f] for f in sides.get((o.name, v), ())]
    verts, faces, n = [], [], 0
    body(held, verts, faces)
    limits = [0.5, 0.5, 1.0, 1.0, 2.0, 2.0, 3.0, 3.0, 3.0]
    while groups and limits:        # the nearest first: a lamp hangs on its chain, the chain on the roof, the roof on the arches
        limit, rest, wait = limits.pop(0), _BVH.FromPolygons(verts, faces), []
        for group in groups:
            pts = [p for i in group for p in pieces[i][5]]
            size = (Vector([max(p[k] for p in pts) for k in range(3)]) - Vector([min(p[k] for p in pts) for k in range(3)])).length
            near = sorted(((h[3], p, h[0]) for p in pts for h in [rest.find_nearest(p, limit)] if h[0] is not None), key=lambda x: x[0])
            if not near:
                wait.append(group)
                continue
            got = []
            heavy = any("Huelle" in _main_mat(pieces[i][0]) for i in group) and size > 4
            for d, p, h in near:
                if d > near[0][0] * 1.7 + 0.15 or len(got) >= (8 if size > 3 else 3):
                    break
                if any((p - q).length < max(0.25, size * 0.24) for q in got):
                    continue
                way = (h - p).normalized() if d > 1e-4 else Vector((0, 0, 1))
                got.append(p)
                parts.append(tube(f"halter{n}", [p - way * 0.05, h + way * 0.07], 0.12 if heavy else min(0.05, 0.012 + size * 0.02), mat, res=1, bevel=2))  # noqa: F821
                n += 1
            body(group, verts, faces)
        groups = wait
    for o in {pieces[i][0] for g in groups for i in g}:       # too far from everything: it has fallen long ago
        idx = {v for g in groups for i in g if pieces[i][0] == o for v in pieces[i][1]}
        print("    ohne Halt entfernt:", o.name)
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.verts[i] for i in idx], context="VERTS")
        bm.to_mesh(o.data)
        bm.free()
    parts = [o for o in parts if o.data.polygons]
    seal([o for o in parts if o.name.startswith("halter")])
    print(f"    {n} Halter gesetzt an:", ", ".join(sorted({pieces[g][0].name.rstrip("0123456789") for g in fast})))
    return parts


def _shards(me, rnd, count):
    """Breaks a lump of wall into blocks along random planes."""
    todo = [bmesh.new()]
    todo[0].from_mesh(me)
    for _ in range(count):
        todo.sort(key=lambda b: b.calc_volume() if b.faces else 0, reverse=True)
        big = todo.pop(0)
        if len(big.faces) < 4:
            todo.append(big)
            break
        pts = [v.co for v in big.verts]
        mid = sum(pts, Vector()) / len(pts)
        ext = Vector([max(p[i] for p in pts) - min(p[i] for p in pts) for i in range(3)])
        axis = max(range(3), key=lambda i: ext[i])
        n = Vector([rnd.uniform(-0.45, 0.45) + (1.0 if i == axis else 0.0) for i in range(3)]).normalized()
        slot = me["core"]
        halves = []
        for side in (1, -1):
            q = big.copy()
            res = bmesh.ops.bisect_plane(q, geom=q.verts[:] + q.edges[:] + q.faces[:], plane_co=mid, plane_no=n * side, clear_outer=True)
            cut = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
            if cut:
                for f in bmesh.ops.holes_fill(q, edges=cut, sides=0)["faces"]:
                    f.material_index = slot
            halves.append(q)
        big.free()
        todo += halves
    return todo


def ruin(parts, breaks, rnd, ground=0.0, clear=(), door=True):
    parts = [o for o in parts if o is not None]
    if not breaks:
        return parts
    level = max(min(_box(o)[0].z for o in parts) + 0.05, ground + 0.1)
    before = _pieces(parts)
    held = _held(before, level)
    was = {p[0].name for i, p in enumerate(before) if i in held}
    del before
    fall = []       # (bmesh, materials, centre, direction)
    for b in breaks:
        cutter = _lump(b, rnd)
        lo, hi = _box(cutter)
        for o in list(parts):
            a, z = _box(o)
            far = 0.6 * b["r"] if "Leuchten" in _main_mat(o) else 0.0
            if any(a[i] > hi[i] + far or z[i] < lo[i] - far for i in range(3)):
                continue
            if (z - a).length < b["r"] * 0.7 and ((a + z) / 2 - b["c"]).length < b["r"] * 0.9:
                parts.remove(o)         # small things go with the wall
                bpy.data.objects.remove(o)
                continue
            if "Leuchten" in _main_mat(o):      # light lines tear off well beyond the hole: nothing holds them there
                bm = bmesh.new()
                bm.from_mesh(o.data)
                bmesh.ops.delete(bm, geom=[f for f in bm.faces if (f.calc_center_median() - b["c"]).length < b["r"] * 1.55], context="FACES")
                bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
                ends = [e for e in bm.edges if e.is_boundary]
                if ends:
                    bmesh.ops.holes_fill(bm, edges=ends, sides=0)
                bm.to_mesh(o.data)
                bm.free()
                if not o.data.polygons:
                    parts.remove(o)
                    bpy.data.objects.remove(o)
                continue
            core = _core(o)
            cutter.data.materials.clear()
            cutter.data.materials.append(core)
            if _closed(o.data):
                chunk = _bool(o, cutter, "INTERSECT") if b["drop"] and any(t in _main_mat(o) for t in ("Huelle", "Eisen")) else None
                new = _bool(o, cutter, "DIFFERENCE")
                if chunk is not None and len(chunk.polygons) > 3:
                    chunk["core"] = next((i for i, m in enumerate(chunk.materials) if m == core), 0)
                    vol, _ = _volume(chunk)
                    if vol > 0.05:
                        out = Vector((*b["out"], 0)) if b["out"] else Vector((b["c"].x, b["c"].y, 0))
                        out = out.normalized() if out.length > 0.2 else Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0)).normalized()
                        for q in _shards(chunk, rnd, max(2, min(9, int(vol ** 0.4 * 3)))):
                            fall.append((q, list(chunk.materials), out))
                old = o.data
                o.data = new
                bpy.data.meshes.remove(old)
            else:
                bm = bmesh.new()
                bm.from_mesh(o.data)
                gone = [f for f in bm.faces if (Vector(((f.calc_center_median() - b["c"]).x, (f.calc_center_median() - b["c"]).y, (f.calc_center_median() - b["c"]).z / b["flat"]))).length < b["r"] * 0.9]
                bmesh.ops.delete(bm, geom=gone, context="FACES")
                bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
                bm.to_mesh(o.data)
                bm.free()
            if not o.data.polygons:
                parts.remove(o)
                bpy.data.objects.remove(o)
        bpy.data.objects.remove(cutter)
    # ---- what has lost its hold
    now = _pieces(parts)
    held = _held(now, level)
    lost, dropped, names = {}, 0, []
    for i, p in enumerate(now):
        if i in held:
            continue
        if p[0].name in was:        # what never touched anything (paper worlds on threads) stays where it is
            lost.setdefault(p[0], set()).update(p[1])
            dropped += 1
            names.append(p[0].name)
    for o, idx in lost.items():
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.verts[i] for i in idx], context="VERTS")
        bm.to_mesh(o.data)
        bm.free()
    for o in [o for o in parts if not o.data.polygons]:
        parts.remove(o)
        bpy.data.objects.remove(o)
    # ---- the blocks come down
    verts, faces = [], []
    for o in parts:
        k = len(verts)
        verts += [v.co.copy() for v in o.data.vertices]
        faces += [[k + i for i in p.vertices] for p in o.data.polygons]
    tree = _BVH.FromPolygons(verts, faces)
    lying, n = [], 0
    for q, mats, out in fall:
        pts = [v.co for v in q.verts]
        if len(pts) < 4 or abs(q.calc_volume()) < 0.004:
            q.free()
            continue
        mid = sum(pts, Vector()) / len(pts)
        ext = [max(p[i] for p in pts) - min(p[i] for p in pts) for i in range(3)]
        size = max(ext) / 2
        # on its flattest side, a little askew
        thin = min(range(3), key=lambda i: ext[i])
        turn = Vector([1.0 if i == thin else 0.0 for i in range(3)]).rotation_difference(Vector((0, 0, 1))).to_matrix()
        turn = Matrix.Rotation(rnd.uniform(-0.3, 0.3), 3, "X") @ Matrix.Rotation(rnd.uniform(0, TAU), 3, "Z") @ turn
        shape = [turn @ (p - mid) for p in pts]
        foot = min(p.z for p in shape)
        side = Vector((-out.y, out.x, 0))
        for _ in range(14):
            way = rnd.uniform(0.4, 1.0) * (1.2 + mid.z * 0.22) * (1 if rnd.random() < 0.7 else -0.6)
            p = Vector((mid.x, mid.y, 0)) + out * way + side * rnd.uniform(-1.6, 1.6)
            if door and abs(p.x) < 1.7 + size and p.y < 1.0:
                continue
            if any((p - Vector((x, y, 0))).length < r + size for x, y, r in clear) or any((p - c).length < 0.6 * (size + s) for c, s in lying):
                continue
            hit = tree.ray_cast(Vector((p.x, p.y, mid.z - ext[2] * 0.5 - 0.1)), Vector((0, 0, -1)))
            level = hit[0].z if hit[0] is not None and hit[1].z > 0.55 else None
            if level is None:
                if hit[0] is not None:
                    continue            # it would hang on a slope or an edge
                level = ground
            # it must lie, not lean over an edge
            rim = [tree.ray_cast(Vector((p.x + size * 0.6 * math.cos(a), p.y + size * 0.6 * math.sin(a), level + 1.5)), Vector((0, 0, -1)), 2.6)[0] for a in (0, 1.57, 3.14, 4.71)]
            if any(abs((h.z if h is not None else ground) - level) > 0.35 for h in rim):
                continue
            for v, s in zip(q.verts, shape):
                v.co = Vector((p.x, p.y, level - foot - 0.12 * min(1.0, size))) + s
            me = bpy.data.meshes.new(f"brocken{n}")
            bmesh.ops.recalc_face_normals(q, faces=q.faces)
            q.to_mesh(me)
            for m in mats:
                me.materials.append(m)
            o = bpy.data.objects.new(f"brocken{n}", me)
            bpy.context.collection.objects.link(o)
            parts.append(o)
            lying.append((p, size))
            n += 1
            break
        q.free()
    print(f"    {len(breaks)} Einstürze: {n} von {len(fall)} Brocken liegen, {dropped} Teile ohne Halt abgefallen", *names)
    return parts
