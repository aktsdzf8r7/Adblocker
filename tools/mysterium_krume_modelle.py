# -*- coding: utf-8 -*-
"""Models of Krume, see mysterium_krume.py. exec'd into the globals of tools/mysterium_models.py."""
# ruff: noqa: F821
import mysterium_krume as mk


def krume(rnd):
    """The asteroid, centred on z = 0: a potato with craters, level where something stands."""
    o = Vector((3.1, 7.7, 1.3))
    flats = [(Vector((-d[0], -d[2], d[1])), mk.SPOTS[n][2]) for n in mk.SPOTS for d in (mk.way(n),)]
    craters = []
    while len(craters) < 15:
        c, r = Vector([rnd.gauss(0, 1) for _ in range(3)]).normalized(), rnd.uniform(1.0, 3.2)
        if all(c.angle(f) * mk.RADIUS > r * 1.25 + s for f, s in flats) and all(c.angle(q) * mk.RADIUS > (r + s) * 0.9 for q, s in craters):
            craters.append((c, r))

    def height(n):
        h = 1.5 * noise.noise(n * 0.9 + o) * 2 + 0.55 * noise.noise(n * 2.6 + o) * 2
        fine = 0.16 * noise.noise(n * 8 + o) * 2 + 0.07 * noise.noise(n * 19 + o) * 2
        for c, r in craters:
            u = n.angle(c) * mk.RADIUS / r
            if u < 1.5:
                h += r * (0.30 * (min(u, 1.0) ** 2 - 1) + 0.13 * math.exp(-((u - 1.05) / 0.2) ** 2))
        for f, s in flats:      # level: the plane that touches the ball there
            u = n.angle(f) * mk.RADIUS / s
            if u < 1.7:
                k = max(0.0, min(1.0, (1.7 - u) / 0.7))
                k = k * k * (3 - 2 * k)
                h, fine = h * (1 - k) + (mk.RADIUS / max(0.3, n.dot(f)) - mk.RADIUS) * k, fine * (1 - 0.8 * k)
        return mk.RADIUS + h + fine
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=6, radius=1.0)
    for v in bm.verts:
        n = v.co.normalized()
        v.co = n * height(n)
    parts = [link("krume", bm, mat("Krumenfels"), smooth=True)]
    for i in range(64):     # pebbles, half sunk
        n = Vector([rnd.gauss(0, 1) for _ in range(3)]).normalized()
        s = rnd.uniform(0.10, 0.45) if i % 9 else rnd.uniform(0.6, 1.05)
        if any(n.angle(f) * mk.RADIUS < q + s for f, q in flats):
            continue
        b = boulder(f"stein{i}", s, "Fels" if i % 3 == 1 else "Krumenfels", rnd, (1.2, 0.95, 0.7), cuts=8, sub=2, rough=0.1)
        b.data.transform(Matrix.Translation(n * (height(n) - 0.05 * s)) @ n.to_track_quat("Z", "Y").to_matrix().to_4x4())
        parts.append(b)
    return parts


def vulkaechen(rnd, r, h, awake):
    """A knee-high volcano. awake: with a small lake of embers in it, else with a lid of cold stone."""
    o = Vector((rnd.uniform(0, 50),) * 3)
    prof = [(0, h * 0.70), (r * 0.17, h * 0.71), (r * 0.24, h * 0.97), (r * 0.31, h), (r * 0.42, h * 0.80), (r * 0.62, h * 0.42), (r * 0.86, h * 0.12), (r * 1.05, -0.12), (0, -0.15)]
    cone = lathe("kegel", prof, mat("Basalt"), 30)
    for v in cone.data.vertices:
        d = Vector((v.co.x, v.co.y, 0))
        if d.length > 1e-3 and v.co.z > -0.1:
            a = math.atan2(v.co.y, v.co.x)
            v.co += d.normalized() * 0.09 * r * (noise.noise(Vector((math.cos(a) * 2.2, math.sin(a) * 2.2, v.co.z * 2)) + o) * 2 + 0.4 * math.sin(a * 9 + v.co.z * 3))
    parts = [cone]
    if awake:
        parts.append(cylinder("glut", r * 0.21, r * 0.21, h * 0.70, h * 0.80, mat("Lava"), 20))
        a = rnd.uniform(0, TAU)     # a rivulet over the rim
        pts = [Vector((math.cos(a + 0.12 * math.sin(k * 2.0)) * q, math.sin(a + 0.12 * math.sin(k * 2.0)) * q, z)) for k, (q, z) in enumerate(((r * 0.15, h * 0.80), (r * 0.27, h * 1.0), (r * 0.42, h * 0.82), (r * 0.62, h * 0.45), (r * 0.84, h * 0.17)))]
        parts.append(tube("rinnsal", pts, 0.035, mat("Lava"), res=4, bevel=2))
    else:
        parts.append(at(boulder("pfropf", r * 0.25, "Fels", rnd, (1, 1, 0.6), cuts=7, sub=2, rough=0.1), (0, 0, h * 0.84), (0, 0, 0)))
    for k in range(5):
        a, q = rnd.uniform(0, TAU), r * rnd.uniform(1.05, 1.35)
        parts.append(at(boulder(f"krumen{k}", rnd.uniform(0.05, 0.12), "Basalt", rnd, cuts=6, sub=1), (q * math.cos(a), q * math.sin(a), 0.0), (0, 0, a)))
    return parts


def blume(M, rnd):
    """The flower without its petals (blatt): bent stem, two leaves, thorns, heart. The heart sits at z = 1.02."""
    stem = [Vector(p) for p in ((0, 0, -0.1), (0.02, 0.01, 0.25), (0.07, 0.0, 0.55), (0.03, 0.0, 0.82), (0, 0, 0.98))]
    parts = [tube("stiel", stem, 0.03, mat("Blattgruen"), res=10, bevel=3), lathe("erde", [(0, 0.10), (0.22, 0.07), (0.40, -0.05), (0, -0.06)], mat("Rinde"), 20),
             lathe("kelch", [(0, 0.93), (0.05, 0.93), (0.10, 0.99), (0.115, 1.03), (0, 1.04)], mat("Blattgruen"), 16), sphere("herz", 0.075, (0, 0, 1.06), mat("Zeichenlicht"), scale=(1, 1, 0.8), seg=16, rings=10)]
    for k in range(9):
        a = k * 2.4
        parts.append(tube(f"faden{k}", [Vector((0.03 * math.cos(a), 0.03 * math.sin(a), 1.08)), Vector((0.07 * math.cos(a), 0.07 * math.sin(a), 1.17))], 0.006, mat("Zeichenlicht"), res=1, bevel=1))
        parts.append(sphere(f"staub{k}", 0.014, (0.07 * math.cos(a), 0.07 * math.sin(a), 1.175), mat("Zeichenlicht"), seg=8, rings=5))
    for k, (z, a, s) in enumerate(((0.30, 0.5, 1.0), (0.48, 3.4, 0.8))):
        parts.append(blattflaeche(f"laub{k}", 0.40 * s, 0.10 * s, 0.10, mat("Blattgruen"), Matrix.Translation((0.05, 0, z)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(-0.5, 4, "Y")))
    for k, (z, a) in enumerate(((0.18, 1.8), (0.40, 4.6), (0.62, 0.2), (0.70, 2.9))):      # four thorns: that is all it has to defend itself
        p = Vector((0.045, 0.0, z))
        parts.append(cylinder(f"dorn{k}", 0.012, 0.001, 0, 0.055, mat("Rinde"), 6, matrix=Matrix.Translation(p) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(1.2, 4, "Y")))
    for k in range(7):      # a ring of pebbles around it
        a = k * TAU / 7 + 0.2
        parts.append(at(boulder(f"rund{k}", 0.075 + 0.02 * (k % 3), "FelsHell", rnd, (1.2, 0.9, 0.7), cuts=6, sub=2), (0.50 * math.cos(a), 0.50 * math.sin(a), 0.02), (0, 0, a)))
    return parts


def blattflaeche(name, length, wide, cup, m, T, n=9, w=6):
    """A petal or leaf from the origin along +x, two-sided, 4 mm thick"""
    bm = bmesh.new()
    grid = []
    for i in range(n + 1):
        u = i / n
        half = wide * math.sin(math.pi * min(1.0, u ** 0.75 * 0.97 + 0.03)) ** 0.8
        grid.append([bm.verts.new((length * u + 0.05 * length * (1 - (2 * j / w - 1) ** 2) * u * u, half * (2 * j / w - 1), cup * length * (u * u * 0.8) + 0.9 * half * (2 * j / w - 1) ** 2 * 0.5)) for j in range(w + 1)])
    for i in range(n):
        for j in range(w):
            bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = solidify(link(name, bm, m, smooth=True), 0.004) or bpy.data.objects[name]
    ob.data.transform(T)
    return ob


def blatt(M):
    """One petal, lying open along Blender -y; Flower (Krume.cs) lifts it around its foot."""
    return [blattflaeche("bluetenblatt", 0.30, 0.13, 0.35, mat("Bluete"), Matrix.Rotation(-math.pi / 2, 4, "Z"))]


def glocke(M, rnd):
    """The glass bell over the flower, a piece has broken out of its front (-y); the shards lie beside it."""
    prof = smooth_profile([(0.62, 0.0), (0.64, 0.6), (0.60, 1.15), (0.42, 1.52), (0.16, 1.70), (0.0, 1.74)], 16)
    glass = lathe("glas", prof, mat("Glas"), 48)
    bm = bmesh.new()
    bm.from_mesh(glass.data)
    cut_ = [f for f in bm.faces if (lambda c: c.y < 0 and abs(math.atan2(c.x, -c.y)) < 0.95 - 0.55 * c.z + 0.10 * math.sin(c.z * 23) + 0.06 * math.sin(c.z * 51))(f.calc_center_median())]
    bmesh.ops.delete(bm, geom=cut_, context="FACES")
    bm.to_mesh(glass.data)
    bm.free()
    parts = [glass, torus("fuss", 0.64, 0.035, 0.02, M["copper"], 56, 6), torus("reif", 0.645, 0.012, 0.6, M["copper"], 56, 5), sphere("knauf", 0.06, (0, 0, 1.79), M["copper"], seg=14, rings=8), cylinder("knaufhals", 0.03, 0.05, 1.70, 1.76, M["copper"], 12)]
    for k in range(4):
        a = 45 + 90 * k
        parts.append(tube(f"rippe{k}", [polar(r + 0.008, a, z) for r, z in prof], 0.014, M["copper"], res=1, bevel=2))
    for k in range(6):
        a, q, s = -math.pi / 2 + rnd.uniform(-0.7, 0.7), rnd.uniform(0.85, 1.35), rnd.uniform(0.05, 0.13)
        bm = bmesh.new()
        vs = [bm.verts.new((s * math.cos(t) * rnd.uniform(0.6, 1.2), s * math.sin(t) * rnd.uniform(0.6, 1.2), 0)) for t in (0.2, 1.9, 3.3, 4.9)]
        bm.faces.new(vs)
        ob = link(f"scherbe{k}", bm, mat("Glas"), smooth=False)
        parts.append(at(ob, (q * math.cos(a), q * math.sin(a), 0.03 + 0.01 * k), (rnd.uniform(-0.25, 0.25), rnd.uniform(-0.25, 0.25), rnd.uniform(0, 6))))
    return parts


def kinderstuhl(M, rnd, size=1.0):
    """A small Nomai chair with a back, someone looks at the horizon from it. Front to -y."""
    parts = [lathe("fuss", [(0, -0.05), (0.26, -0.05), (0.26, 0.04), (0.10, 0.12), (0.08, 0.26), (0.24, 0.36), (0.27, 0.42), (0.20, 0.41), (0, 0.38)], M["hull"], 20),
             torus("sitzrand", 0.265, 0.022, 0.41, M["copper"], 28, 5)]
    back = [Vector((0.24 * math.sin(a), 0.22 * math.cos(a), 0.0)) for a in (-1.1, -0.75, -0.4, 0, 0.4, 0.75, 1.1)]
    for k, h in enumerate((0.72, 0.88, 0.98, 1.02, 0.98, 0.88, 0.72)):
        parts.append(tube(f"lehne{k}", [back[k] + Vector((0, 0, 0.38)), back[k] * 1.12 + Vector((0, 0, h))], 0.014, M["copper"], res=1, bevel=2))
    parts.append(tube("lehnenbogen", [b * 1.12 + Vector((0, 0, h)) for b, h in zip(back, (0.72, 0.88, 0.98, 1.02, 0.98, 0.88, 0.72))], 0.026, M["hull"], res=5, bevel=3))
    parts.append(sphere("kissen", 0.2, (0, 0, 0.42), M["cloth"], scale=(1, 1, 0.28), seg=18, rings=8))
    for o in parts:
        o.data.transform(Matrix.Scale(size, 4))
    return parts


def kiste(M, rnd):
    """A box of old planks with three round holes. What is in it, one has to imagine."""
    W, D, H, t = 0.92, 0.58, 0.60, 0.035
    parts = []
    F = Matrix.Translation((0, -D / 2, H / 2)) @ FLAT
    front = box("vorn", (W, t, H - 0.02), (0, -D / 2, H / 2), mat("Holz"))
    for k, x in enumerate((-0.25, 0.0, 0.25)):
        c = cylinder(f"loch{k}", 0.075, 0.075, -0.1, 0.1, mat("Holz"), 20, matrix=F @ Matrix.Translation((x, 0.05, 0)))
        cut(front, [c])
        parts.append(torus(f"lochrand{k}", 0.08, 0.011, 0, M["copper"], 24, 5, matrix=Matrix.Translation((x, -D / 2 - t / 2, H / 2 + 0.05)) @ FLAT))
    parts += [front, box("dunkel", (W - 0.1, D - 0.12, H - 0.1), (0, 0.03, H / 2), mat("Zeichendunkel")), box("hinten", (W, t, H - 0.02), (0, D / 2, H / 2), mat("Holz")),
              box("boden", (W, D, t), (0, 0, 0.02), mat("Holz"))]
    for s in (-1, 1):
        parts.append(box(f"seite{s}", (t, D - t, H - 0.02), (s * (W - t) / 2, 0, H / 2), mat("Holz")))
        for y in (-1, 1):
            parts.append(box(f"kante{s}{y}", (0.06, 0.06, H + 0.01), (s * (W / 2), y * D / 2, H / 2), mat("Rinde")))
    for k in range(4):      # the lid, its planks a little askew
        parts.append(box(f"deckel{k}", (W + 0.08, 0.152, 0.035), (rnd.uniform(-0.01, 0.01), (k - 1.5) * 0.158, H + 0.012 + 0.004 * (k % 2)), mat("Holz"), (0, 0, rnd.uniform(-0.018, 0.018))))
    parts.append(tube("griff", [Vector((-0.12, 0, H + 0.03)), Vector((-0.10, 0, H + 0.10)), Vector((0.10, 0, H + 0.10)), Vector((0.12, 0, H + 0.03))], 0.016, M["copper"], res=6, bevel=2))
    return parts


def spross(rnd):
    """A very young Dark Bramble that has just found a place to grow."""
    parts = [lathe("riss", [(0, 0.05), (0.10, 0.045), (0.22, -0.03), (0, -0.04)], mat("Basalt"), 14)]
    for k in range(4):
        a, h = k * TAU / 4 + rnd.uniform(-0.4, 0.4), rnd.uniform(0.28, 0.62)
        pts = [Vector((0, 0, -0.03))]
        for j in range(1, 6):
            u = j / 5
            q = 0.05 + 0.30 * h * u ** 1.4 + 0.05 * math.sin(j * 2.1 + k)
            pts.append(Vector((q * math.cos(a + 0.8 * u), q * math.sin(a + 0.8 * u), h * (u - 0.28 * u ** 3))))
        parts.append(tube(f"ranke{k}", pts, 0.026, mat("Rinde"), res=6, bevel=2, radii=[1.3, 1.1, 0.9, 0.7, 0.45, 0.12]))
        for j in (2, 3, 4):
            parts.append(cylinder(f"stachel{k}{j}", 0.011, 0.001, 0, 0.09, mat("Rinde"), 5, matrix=Matrix.Translation(pts[j]) @ Matrix.Rotation(a + j * 2.2, 4, "Z") @ Matrix.Rotation(1.1, 4, "Y")))
    parts.append(sphere("keim", 0.045, (0, 0, 0.10), mat("Zeichenlicht"), seg=12, rings=8))
    return parts


def schaufel(M):
    """A child's shovel, stuck into the ground"""
    parts = [tube("stiel", [Vector((0, 0, 0.10)), Vector((0.02, 0, 0.45)), Vector((0, 0, 0.80))], 0.016, mat("Holz"), res=3, bevel=3), tube("griff", [Vector((-0.08, 0, 0.80)), Vector((0.08, 0, 0.80))], 0.018, M["copper"], res=1, bevel=3),
             box("blatt", (0.17, 0.018, 0.24), (0, 0, 0.03), M["copper"]), cylinder("tuelle", 0.03, 0.022, 0.12, 0.24, M["copper"], 12)]
    return parts


def besen(M, rnd):
    """A child's broom for sweeping volcanoes, dropped on the ground"""
    T = Matrix.Translation((-0.5, 0, 0.09)) @ Matrix.Rotation(1.62, 4, "Y")
    parts = [tube("stiel", [Vector((0, 0, 0.22)), Vector((0.01, 0, 0.6)), Vector((0, 0, 1.05))], 0.014, mat("Holz"), res=3, bevel=3), torus("band", 0.036, 0.012, 0.24, M["copper"], 16, 5), torus("band2", 0.044, 0.010, 0.19, M["copper"], 16, 5)]
    for k in range(26):
        a, q = k * 2.4, 0.034 * math.sqrt((k + 0.5) / 26)
        parts.append(tube(f"reis{k}", [Vector((q * math.cos(a), q * math.sin(a), 0.27)), Vector((1.3 * q * math.cos(a), 1.3 * q * math.sin(a), 0.17)), Vector((3.4 * q * math.cos(a) + rnd.uniform(-0.012, 0.012), 3.4 * q * math.sin(a), rnd.uniform(-0.02, 0.02)))], 0.006, mat("Stoff"), res=2, bevel=1))
    for o in parts:
        o.data.transform(T)
    return parts


def giesskanne(M):
    """A small watering can of copper"""
    parts = [solidify(lathe("bauch", smooth_profile([(0.10, 0.0), (0.125, 0.05), (0.12, 0.14), (0.085, 0.20), (0.09, 0.215)], 12), M["copper"], 28), 0.006) or bpy.data.objects["bauch"], cylinder("boden", 0.10, 0.10, -0.01, 0.012, M["copper"], 28), torus("rand", 0.09, 0.008, 0.215, M["hull"], 28, 5),
             tube("tuelle", [Vector((0.11, 0, 0.06)), Vector((0.20, 0, 0.12)), Vector((0.25, 0, 0.22))], 0.014, M["copper"], res=6, bevel=3), cylinder("brause", 0.016, 0.038, 0, 0.035, M["copper"], 16, matrix=Matrix.Translation((0.247, 0, 0.215)) @ Matrix.Rotation(0.6, 4, "Y")),
             tube("henkel", [Vector((-0.115, 0, 0.05)), Vector((-0.21, 0, 0.12)), Vector((-0.17, 0, 0.24)), Vector((-0.085, 0, 0.21))], 0.010, M["copper"], res=6, bevel=2)]
    return parts


KRUME = {
    "besen": lambda r: besen(K(), r), "giesskanne": lambda r: giesskanne(K()),
    "krume": krume, "vulkaechen_1": lambda r: vulkaechen(r, 1.15, 0.85, True), "vulkaechen_2": lambda r: vulkaechen(r, 1.0, 0.72, True), "vulkaechen_3": lambda r: vulkaechen(r, 1.1, 0.78, False),
    "blume": lambda r: blume(K(), r), "bluetenblatt": lambda r: blatt(K()), "glasglocke": lambda r: glocke(K(), r), "kinderstuhl": lambda r: kinderstuhl(K(), r), "grosser_stuhl": lambda r: kinderstuhl(K(), r, 1.55),
    "kiste": lambda r: kiste(K(), r), "spross_1": spross, "spross_2": spross, "schaufel": lambda r: schaufel(K()),
}
