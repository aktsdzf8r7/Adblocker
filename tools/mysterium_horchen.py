# -*- coding: utf-8 -*-
"""
Models of the third sister's answer: three splinters of iron that float in Schwermut's gas, the listening station of the
Nomai on each of them, and the chamber around her heart. exec'd into the globals of tools/mysterium_models.py.
"""
# ruff: noqa: F821


def scherbe(rnd, R, depth, stretch):
    """A splinter of the third sister, floating around z = 0: level on top where one walks, crags along the edge, below
    a torn root of iron blades. R: radius, depth: how far it reaches down."""
    o = Vector((rnd.uniform(0, 99), rnd.uniform(0, 99), rnd.uniform(0, 99)))
    turn = rnd.uniform(0, TAU)
    crags = [(rnd.uniform(0, TAU), rnd.uniform(0.25, 0.5), rnd.uniform(3.0, 8.0)) for _ in range(6)]
    folds = [(Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 0.6))).normalized(), rnd.uniform(0.70, 0.95)) for _ in range(12)]

    def edge(a):
        return R * (1 + 0.16 * math.cos(2 * (a - turn)) * stretch + 0.10 * noise.noise(Vector((math.cos(a) * 1.6, math.sin(a) * 1.6, 3)) + o) * 2 + 0.05 * noise.noise(Vector((math.cos(a) * 5, math.sin(a) * 5, 7)) + o) * 2)

    def top(x, y):
        r, a = math.hypot(x, y), math.atan2(y, x)
        u = r / edge(a)
        z = -0.12 + 0.10 * noise.noise(Vector((x, y, 0)) * 0.15 + o)
        z -= 1.4 * max(0.0, (u - 0.72) / 0.28) ** 2
        for b, w, h in crags:
            d = abs((a - b + math.pi) % TAU - math.pi) / w
            if d < 1 and u > 0.70:
                z += h * (1 - d * d) * min(1.0, (u - 0.70) / 0.16) * (1 - 0.55 * max(0.0, u - 0.9) / 0.1) * (0.7 + 0.6 * abs(noise.noise(Vector((x, y, 0)) * 0.22 + o)))
        return z
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1.0)
    for v in bm.verts:
        n = v.co.normalized()
        a = math.atan2(n.y, n.x)
        flat = math.hypot(n.x, n.y)
        if n.z >= 0:        # evenly spread over the top, seen from above
            u = math.acos(min(1.0, n.z)) / (math.pi / 2)
            x, y = edge(a) * u * math.cos(a), edge(a) * u * math.sin(a)
            v.co = Vector((x, y, top(x, y)))
        else:
            t = -n.z
            q = Vector((n.x, n.y, n.z * 1.3))
            for d, far in folds:    # broken along straight planes
                q -= d * max(0, q.dot(d) - far) * 0.8
            k = (1 - 0.30 * t) * (1 + (0.20 * noise.noise(n * 2.6 + o) + 0.10 * noise.noise(n * 7 + o)) * min(1.0, t * 6))
            rim = top(edge(a) * math.cos(a), edge(a) * math.sin(a))
            v.co = Vector((q.x * edge(a) * k, q.y * edge(a) * k, rim * (1 - t) ** 3 + q.z / 1.3 * depth * (0.8 + 0.35 * noise.noise(n * 1.7 + o) * 2 * t)))
        if flat < 1e-6 and n.z > 0:
            v.co = Vector((0, 0, top(0, 0)))
    ob = link("scherbe", bm, mat("Eisen"), smooth=False)
    ob.data.materials.append(mat("Basalt"))
    for p in ob.data.polygons:      # level ground is dark crust, everything steep is bare iron
        p.material_index = 1 if p.normal.z > 0.80 and p.center.z > -2.5 else 0
    parts = [ob]

    def blade_(name, base, d, h, r):
        parts.append(spike(name, tuple(base), tuple(d), h, r, "EisenRost" if rnd.random() < 0.28 else "Eisen", rnd, sides=rnd.choice((4, 5, 6)), tip=rnd.uniform(0.6, 0.85)))
    for i in range(20):     # the torn root
        a, t = rnd.uniform(0, TAU), rnd.uniform(0.15, 0.95)
        rr = edge(a) * 0.78 * math.sqrt(1 - t * t)
        blade_(f"wurzel{i}", (rr * math.cos(a), rr * math.sin(a), -depth * t * 0.72), (math.cos(a) * (1.05 - t), math.sin(a) * (1.05 - t), -0.55 - t), rnd.uniform(0.28, 0.62) * depth, rnd.uniform(0.045, 0.10) * R)
    for i, (b, w, h) in enumerate(crags):       # crystals in the crags
        for j in range(4):
            a = b + rnd.uniform(-0.8, 0.8) * w
            r = edge(a) * rnd.uniform(0.80, 0.94)
            blade_(f"zacke{i}{j}", (r * math.cos(a), r * math.sin(a), top(r * math.cos(a), r * math.sin(a)) - 0.6), (math.cos(a) * rnd.uniform(0.1, 0.9), math.sin(a) * rnd.uniform(0.1, 0.9), 1), h * rnd.uniform(0.6, 1.3), h * rnd.uniform(0.07, 0.13))
    for i in range(14):     # loose stones
        a, r = rnd.uniform(0, TAU), R * rnd.uniform(0.62, 0.78)
        x, y, s = r * math.cos(a), r * math.sin(a), rnd.uniform(0.35, 1.1)
        parts.append(at(boulder(f"stein{i}", s, ("Basalt", "Eisen", "EisenRost")[i % 3], rnd, (1.2, 0.9, 0.75), cuts=12, sub=2, rough=0.12), (x, y, top(x, y) + 0.05 * s), (0, 0, a)))
    return parts


# ------------------------------------------------------------------------------------------ the listening stations
def wohnlich(M, rnd, half, z, table=True):
    """What someone needs who listens for months: a bed, a shelf, a desk with its seat."""
    parts = moved(liege(M), (-half * 0.5, half * 0.16, z), 90)
    parts += shelf("regal", Vector((half * 0.12, half * 0.74, z)), 90, M, rnd, w=1.8, h=2.3, d=0.5)
    if table:
        T = Matrix.Translation((half * 0.52, half * 0.05, z))
        parts += [lathe("pult", [(0, 0), (0.5, 0), (0.2, 0.15), (0.15, 0.6), (0.8, 0.76), (0.8, 0.84), (0, 0.84)], M["hull"], 24, at=T.translation), torus("pultrand", 0.8, 0.03, 0.82, M["copper"], 32, 5, matrix=T),
                  sphere("pultlicht", 0.13, T @ Vector((0.3, 0.2, 1.08)), M["nomai_glow"], seg=12, rings=8), tube("pultlampe", [T @ Vector((0.3, 0.2, 0.8)), T @ Vector((0.3, 0.2, 1.0))], 0.04, M["copper"], res=1, bevel=1)]
        parts += stool("sitz", T.translation + Vector((-0.2, -1.3, 0)), M)
    return parts


def trichter(name, T, mouth, throat, length, M, ribs=8):
    """A listening horn along local -z: its mouth at -length, its throat at 0. Hull 0.14 m thick, ribs and hoops of copper."""
    prof = smooth_profile([(throat, 0.0), (throat * 1.15, -length * 0.35), (mouth * 0.42, -length * 0.66), (mouth * 0.72, -length * 0.88), (mouth, -length)], 18)
    shell = solidify(lathe(name, prof, M["hull"], 48), 0.14)
    parts = [shell]
    for k, (r, z) in enumerate(((mouth + 0.02, -length), (wall_at(prof, -length * 0.8) + 0.05, -length * 0.8), (wall_at(prof, -length * 0.5) + 0.05, -length * 0.5), (throat * 1.12, -length * 0.1))):
        parts.append(torus(f"{name}_reif{k}", r, 0.13 if k == 0 else 0.08, z, M["copper"], 56, 6))
    parts.append(torus(f"{name}_ader", mouth * 0.93, 0.05, -length * 0.965, M["nomai_glow"], 56, 5))
    for k in range(ribs):
        a = 360.0 * k / ribs
        parts.append(tube(f"{name}_rippe{k}", [polar(r + 0.06, a, z) for r, z in prof[::3]], 0.06, M["copper"], res=2, bevel=2))
    for o in parts:
        o.data.transform(T)
    return parts


def wall_at(prof, z):
    """Radius of a profile (radius, height) at this height."""
    q = sorted((p[1], p[0]) for p in prof)
    for (z0, r0), (z1, r1) in zip(q, q[1:]):
        if z0 <= z <= z1:
            return r0 + (r1 - r0) * (z - z0) / max(1e-6, z1 - z0)
    return q[0][1] if z < q[0][0] else q[-1][1]


def horchwarte_1(M, rnd):
    """The outermost station, Enzian's: a house at the edge and a crane whose arm holds a horn out over the abyss (+x side)."""
    parts = nomai_deck("deck", 7.6, M, z=0.35, thick=1.6, spokes=8, inlays=(0.5, 0.86))
    parts += ring_railing("gelaender", (0, 0, 0), 7.35, 0.4, M, gaps=[(270, 22), (0, 24), (150, 20)])
    parts += moved(nomai_house("haus", (0, 0, 0), 4.0, FRONT, M, sides=6, H=4.4, tiers=1, style=1), (0, 1.6, 0.1))
    parts += moved(wohnlich(M, rnd, 3.46, 0.4), (0, 1.6, 0.0))
    # the crane: foot, mast, arm, stays, counterweight
    foot = Vector((9.6, 0.5, 0))
    parts += [lathe("kranfuss", [(0, -1.6), (2.2, -1.6), (2.2, 0.35), (1.8, 0.55), (1.2, 0.7), (0.9, 1.4), (0, 1.5)], M["hull"], 8, at=foot, smooth=False), torus("kranring", 1.95, 0.08, 0.5, M["nomai_glow"], 40, 6, matrix=Matrix.Translation(foot))]
    parts += [tube("mast", [foot + UP * 0.6, foot + UP * 6, foot + Vector((-0.5, 0, 12.4))], 0.5, M["hull"], res=6, bevel=4, radii=[1.3, 0.95, 0.6])]
    for k, z in enumerate((2.4, 5.0, 7.8, 10.6)):
        parts.append(torus(f"mastreif{k}", 0.72 - 0.05 * k, 0.1, 0, M["copper"], 28, 6, matrix=Matrix.Translation(foot + Vector((-0.02 * z * z / 6, 0, z)))))
    tip = foot + Vector((17.5, 0, 9.4))
    arm = [foot + Vector((-4.5, 0, 9.0)), foot + Vector((-0.3, 0, 10.2)), foot + Vector((8, 0, 10.9)), tip]
    parts.append(tube("arm", arm, 0.34, M["hull"], res=10, bevel=4, radii=[1.1, 1.25, 0.9, 0.7]))
    parts.append(tube("armkante", [p + UP * 0.40 for p in arm], 0.08, M["copper"], res=10, bevel=2))
    parts += [sphere("gegengewicht", 1.15, arm[0] - UP * 0.5, M["iron"], scale=(1, 1, 1.2), seg=20, rings=12), torus("gewichtband", 1.18, 0.1, 0, M["copper"], 36, 6, matrix=Matrix.Translation(arm[0] - UP * 0.5))]
    for s in (-1, 1):
        parts.append(tube(f"seil{s}", [foot + Vector((-0.5, s * 0.15, 12.3)), foot + Vector((8, s * 0.2, 11.2))], 0.05, M["copper"], res=1, bevel=1))
        parts.append(tube(f"rueckseil{s}", [foot + Vector((-0.5, s * 0.15, 12.3)), arm[0] + Vector((0, s * 0.3, 0.5))], 0.05, M["copper"], res=1, bevel=1))
    parts.append(tube("strebe", [foot + UP * 6.6, foot + Vector((3.8, 0, 8.2)), foot + Vector((7.0, 0, 10.7))], 0.17, M["copper"], res=8, bevel=3))
    parts += [sphere("mastlicht", 0.42, foot + Vector((-0.5, 0, 12.9)), M["nomai_glow"], scale=(1, 1, 1.4), seg=14, rings=8)]
    # the horn on its gimbal at the tip, its tube runs back along the arm to the house
    parts.append(tube("gehaenge", [tip + UP * 0.1, tip - UP * 1.1], 0.16, M["copper"], res=1, bevel=3))
    parts.append(torus("gehaengering", 0.9, 0.1, 0, M["copper"], 32, 6, matrix=Matrix.Translation(tip - UP * 1.6) @ FLAT))
    parts += trichter("horn", Matrix.Translation(tip - UP * 1.4), 3.3, 0.55, 8.0, M)
    parts.append(tube("schallrohr", [tip - UP * 1.45 + Vector((0, 0.5, 0)), tip + Vector((-2.0, 0.55, -0.7)), foot + Vector((8, 0.5, 10.2)), foot + Vector((1.0, 0.95, 9.2)), foot + Vector((0.55, 1.15, 5.0)), foot + Vector((0.0, 1.5, 2.2)), Vector((5.6, 2.2, 1.6)), Vector((3.2, 2.0, 1.7))], 0.13, M["copper"], res=8, bevel=3))
    return parts


def horchwarte_2(M, rnd):
    """The middle station, Fenchel's: a tower whose crown is a bowl that catches the sound; a piece of the bowl has broken out."""
    parts = nomai_deck("deck", 8.2, M, z=0.35, thick=1.6, spokes=8, inlays=(0.55, 0.88))
    parts += nomai_house("turm", (0, 0, 0.1), 4.6, FRONT, M, sides=8, H=5.2, tiers=1, style=0)
    parts += wohnlich(M, rnd, 4.25, 0.4)
    z0 = 6.6
    parts += [lathe("hals", [(2.6, z0 - 1.6), (2.3, z0), (1.25, z0 + 1.8), (1.0, z0 + 3.6), (1.3, z0 + 4.4), (0, z0 + 4.6)], M["hull"], 8, smooth=False)]
    for k in range(4):
        parts.append(tube(f"halsrippe{k}", [polar(2.6, 90 * k + 45, z0 - 1.2), polar(2.32, 90 * k + 45, z0), polar(1.27, 90 * k + 45, z0 + 1.8), polar(1.02, 90 * k + 45, z0 + 3.6)], 0.1, M["copper"], res=5, bevel=2))
    # the yoke and the bowl, tilted towards the core over the front edge
    C = Vector((0, 0, z0 + 7.2))
    for s in (-1, 1):
        parts.append(tube(f"gabel{s}", [Vector((0, 0, z0 + 4.1)), Vector((s * 3.4, 0, z0 + 4.6)), Vector((s * 5.5, 0, z0 + 5.6)), C + Vector((s * 5.75, 0, 0))], 0.3, M["hull"], res=8, bevel=4))
        parts.append(sphere(f"zapfen{s}", 0.55, C + Vector((s * 5.75, 0, 0)), M["copper"], seg=16, rings=10))
    T = Matrix.Translation(C) @ Matrix.Rotation(math.radians(38), 4, "X")
    bowl = solidify(lathe("schale", smooth_profile([(0.5, -2.3), (2.0, -2.05), (3.8, -1.2), (5.0, 0.0), (5.55, 1.3)], 16), M["hull"], 64), 0.18)
    bow = [bowl, torus("schalenrand", 5.6, 0.15, 1.3, M["copper"], 72, 6), torus("schalenring", 3.85, 0.07, -1.12, M["copper"], 64, 6), torus("schalenlicht", 5.05, 0.05, 0.12, M["nomai_glow"], 64, 5)]
    for k in range(12):
        a = 30 * k
        bow.append(tube(f"schalenrippe{k}", [polar(0.6, a, -2.42), polar(2.05, a, -2.18), polar(3.9, a, -1.32), polar(5.12, a, -0.08), polar(5.66, a, 1.25)], 0.08, M["copper"], res=5, bevel=2))
    for k in range(3):
        bow.append(tube(f"ohrbein{k}", [polar(5.0, 120 * k + 30, 0.0), polar(2.4, 120 * k + 30, 2.6), polar(0.3, 120 * k + 30, 3.7)], 0.09, M["copper"], res=6, bevel=2))
    bow += [sphere("ohr", 0.62, (0, 0, 3.8), M["iron"], seg=18, rings=12), torus("ohrring", 0.66, 0.06, 3.8, M["nomai_glow"], 32, 5), cylinder("nabe", 0.55, 0.55, -2.7, -2.1, M["copper"], 20)]
    for o in bow:
        o.data.transform(T)
    parts += bow
    # it is held on both sides
    for s in (-1, 1):
        parts.append(tube(f"achse{s}", [C + Vector((s * 5.75, 0, 0)), T @ Vector((s * 5.0, 0, 0.0))], 0.2, M["copper"], res=1, bevel=3))
    parts.append(tube("schallrohr", [T @ Vector((0, 0, -2.6)), T @ Vector((0, 0.2, -3.6)), Vector((0, 1.0, z0 + 4.6)), Vector((0, 0.6, z0 + 3.9))], 0.14, M["copper"], res=6, bevel=3))
    return parts


def horchwarte_3(M, rnd):
    """The innermost station, Holunder's: a harp. Two ribs lean together, their strings go down into the splinter's own iron;
    some have snapped."""
    parts = nomai_deck("deck", 6.6, M, z=0.35, thick=1.6, spokes=6, inlays=(0.5, 0.86), at=(-6.0, 1.0, 0))
    parts += moved(nomai_house("haus", (0, 0, 0), 3.7, FRONT, M, sides=5, H=4.0, tiers=2, style=2) + wohnlich(M, rnd, 3.0, 0.3), (-6.0, 1.4, 0.1))
    parts.append(flat_ring("stufe", 0.0, 3.4, 0.0, 0.22, M["hull"], 48, at=(6.0, 0, 0)))
    parts.append(flat_ring("stufenband", 3.0, 3.15, 0.2, 0.05, M["copper"], 48, at=(6.0, 0, 0)))
    H = 15.0
    top = Vector((6.0, 0, H))
    left = [Vector((-0.3, 0, -1.0)), Vector((-0.6, 0, 4.0)), Vector((1.2, 0, 10.0)), Vector((5.4, 0, H - 0.4))]
    right = [Vector((12.3, 0, -1.0)), Vector((12.6, 0, 4.0)), Vector((10.8, 0, 10.0)), Vector((6.6, 0, H - 0.4))]
    for n_, pts in (("l", left), ("r", right)):
        parts.append(tube(f"rippe{n_}", pts, 0.5, M["hull"], res=14, bevel=5, radii=[1.5, 1.2, 0.9, 0.6]))
        parts.append(tube(f"rippenkante{n_}", [p + Vector((0.0, -0.52, 0)) for p in pts], 0.09, M["copper"], res=14, bevel=2))
        parts.append(lathe(f"rippenfuss{n_}", [(0, -1.4), (1.7, -1.4), (1.7, 0.25), (1.3, 0.5), (1.0, 1.0), (0, 1.1)], M["hull"], 8, at=(pts[0].x, 0, 0), smooth=False))
    parts += [sphere("schlussstein", 0.95, top, M["copper"], scale=(1.3, 0.8, 0.8), seg=20, rings=12), sphere("harfenlicht", 0.4, top + UP * 1.1, M["nomai_glow"], scale=(1, 1, 1.4), seg=14, rings=8)]
    # cross beam with the pegs; under it the strings
    beam = [Vector((1.45, 0, 10.4)), Vector((6.0, 0, 11.2)), Vector((10.55, 0, 10.4))]
    parts.append(tube("joch", beam, 0.24, M["copper"], res=12, bevel=4))
    parts += [lathe("resonator", [(0, -1.6), (3.0, -1.6), (3.0, 0.2), (2.6, 0.5), (1.6, 0.9), (0, 1.0)], M["iron"], 40, at=(6.0, 0, 0)), torus("resonatorring", 2.62, 0.08, 0.5, M["copper"], 56, 6, matrix=Matrix.Translation((6.0, 0, 0))), torus("resonatorlicht", 2.05, 0.05, 0.74, M["nomai_glow"], 48, 5, matrix=Matrix.Translation((6.0, 0, 0)))]
    for k in range(9):
        u = k / 8
        x = 2.4 + 7.2 * u
        z = 10.55 + 0.62 * (1 - ((x - 6.0) / 4.5) ** 2)
        foot = Vector((6.0 + (x - 6.0) * 0.58, 0, 0.62 + 0.28 * (1 - abs(x - 6.0) / 3.6)))
        parts.append(sphere(f"wirbel{k}", 0.17, (x, -0.1, z), M["copper"], seg=10, rings=6))
        if k in (2, 6, 7):      # snapped: a stump hangs down, the rest lies curled on the resonator
            parts.append(tube(f"saite{k}", [Vector((x, 0, z)), Vector((x + 0.08, 0.05, z - 1.8)), Vector((x + 0.35, 0.2, z - 3.2 - 0.4 * (k % 3)))], 0.035, M["copper"], res=6, bevel=1))
            parts.append(tube(f"saitenrest{k}", [foot - UP * 0.1, foot + Vector((0.1, 0.05, 0.9)), foot + Vector((0.5, 0.5, 1.25)), foot + Vector((0.8, 0.9, 0.8))], 0.035, M["copper"], res=6, bevel=1))
        else:
            parts.append(tube(f"saite{k}", [Vector((x, 0, z)), foot - UP * 0.1], 0.035 + 0.006 * (8 - k), M["copper"], res=1, bevel=1))
    return parts


# ------------------------------------------------------------------------------------------ the chamber around the heart
def herzkammer(M, rnd):
    """The chamber in the scar on the far side of the core: a low twelve-sided hall that the iron has grown around. Floor at
    z = 0, inner radius about 10; the door's opening is 3.4 x 5 m, the door itself is the model herztor."""
    R = 11.0
    prof = [(R, 0.0), (R + 0.5, 1.6), (R + 0.5, 5.8), (R - 0.6, 7.6), (R - 4.4, 10.4), (3.6, 12.2), (3.2, 13.6), (1.6, 14.4), (0, 14.6)]
    parts = grounded_hall("kammer", R, prof, M, 12, [], 12, smooth=False)
    for k in range(12):
        a = 90 + 15 + 30 * k
        parts.append(tube(f"grat{k}", [polar(R + 0.75, a, -0.6), polar(R + 0.8, a, 1.6), polar(R + 0.75, a, 5.9), polar(R - 0.4, a, 7.8), polar(R - 4.25, a, 10.6), polar(3.75, a, 12.3)], 0.26, M["copper"], res=3, bevel=3))
    # blades of iron that grew around it since: like fingers that hold it
    for k in range(17):
        a = 90 + 24 + (360 - 48) * (k + 0.5) / 17 + rnd.uniform(-4, 4)
        h, lean = rnd.uniform(9.0, 17.0), rnd.uniform(0.25, 0.55)
        base = polar(R + rnd.uniform(2.6, 4.6), a, -2.0)
        parts.append(spike(f"finger{k}", tuple(base), tuple(polar(-lean, a, 1.0)), h, rnd.uniform(0.7, 1.35), "EisenRost" if k % 4 == 1 else "Eisen", rnd, sides=rnd.choice((4, 5, 6)), tip=rnd.uniform(0.62, 0.85)))
        for j in range(2):
            b = a + rnd.uniform(-7, 7)
            parts.append(spike(f"splitter{k}{j}", tuple(polar(R + rnd.uniform(3.0, 6.0), b, -0.8)), tuple(polar(rnd.uniform(-0.3, 0.5), b, 1.0)), rnd.uniform(2.0, 5.5), rnd.uniform(0.25, 0.55), "Eisen" if j else "EisenRost", rnd, sides=5, tip=0.75))
    # some of them came in through the walls
    for k, a in enumerate((90 + 78, 90 + 128, 90 - 100, 90 - 150)):
        for j in range(3):
            b = a + (j - 1) * 5.5
            parts.append(spike(f"dorn{k}{j}", tuple(polar(R + 0.4, b, 1.2 + 1.3 * j)), tuple(polar(-1.0, b + rnd.uniform(-20, 20), rnd.uniform(-0.1, 0.5))), rnd.uniform(1.6, 3.2), rnd.uniform(0.18, 0.34), "Eisen", rnd, sides=5, tip=0.78))
    # the hearth in the middle: steps, three arms that hold the heart (its own model, centre 3.4 m up)
    parts += [lathe("stufen", [(0, -0.3), (3.6, -0.3), (3.6, 0.2), (3.0, 0.2), (3.0, 0.42), (2.3, 0.42), (2.3, 0.66), (0, 0.66)], M["hull"], 12, smooth=False), flat_ring("stufenband", 2.5, 2.65, 0.40, 0.05, M["nomai_glow"], 48),
              flat_ring("glutring", 1.5, 1.62, 0.64, 0.05, M["ember"], 48)]
    for k in range(3):
        a = 90 + 60 + 120 * k
        parts.append(tube(f"halter{k}", [polar(1.95, a, 0.5), polar(2.6, a, 1.7), polar(2.55, a, 3.2), polar(1.75, a, 4.3)], 0.17, M["copper"], res=10, bevel=4, radii=[1.4, 1.1, 0.9, 0.35]))
        parts.append(torus(f"halterring{k}", 0.26, 0.05, 0, M["hull"], 20, 5, matrix=Matrix.Translation(polar(2.62, a, 2.4))))
    # seats in a half circle, someone sat here and listened; lamps on the walls
    for k in range(5):
        parts += stool(f"hocker{k}", polar(5.6, 90 + (k - 2) * 24), M)
    for k in range(6):
        parts += bracket(f"leuchter{k}", polar((R - 0.3) * math.cos(math.pi / 12) - 0.35, 60 * k + 30, 3.2), 60 * k + 30 + 180, M)
    return turned_round(parts)


def herztor(M):
    """The door of the chamber: a pointed slab that fills the portal, with her sign on it - a closed ring that only gets an
    opening in the middle - and three lamps, one for each tone. Stands with its foot at z = 0, front to -y."""
    F = frame_at((0, 0, 0), (0, -1, 0))
    parts = [eased(lancet_solid("blatt", 3.75, 5.35, -0.28, 0.22, F, M["hull"], z0=-0.12), 0.05)]
    for w, h, r in ((2.95, 4.35, 0.07), (2.55, 3.9, 0.04)):
        parts.append(tube(f"leiste{w}", [F @ Vector((x, 0.24, z + 0.2)) for x, z in lancet_outline(w, h)] + [F @ Vector((w / 2, 0.24, 0.2))], r, M["copper"], res=2, bevel=2))
    C = F @ Matrix.Translation((0, 0.24, 2.0))
    parts += [torus("ring", 0.86, 0.075, 0, M["copper"], 56, 6, matrix=C @ FLAT), torus("ring2", 0.62, 0.035, 0, M["nomai_glow"], 48, 5, matrix=C @ FLAT), sphere("kern", 0.3, C.translation, M["iron"], scale=(1, 0.5, 1), seg=20, rings=10)]
    for k in range(12):
        d = Vector((math.cos(k * TAU / 12), 0, math.sin(k * TAU / 12)))
        parts.append(tube(f"strahl{k}", [C @ (d * 0.92), C @ (d * (1.10 if k % 2 else 1.2))], 0.035, M["copper"], res=1, bevel=1))
    for k in range(3):
        L = F @ Matrix.Translation(((k - 1) * 0.52, 0.22, 3.62 - 0.12 * abs(k - 1)))
        parts += [cylinder(f"lampe{k}", 0.15, 0.15, -0.06, 0.09, M["plate"], 20, matrix=L @ FLAT), torus(f"lampenring{k}", 0.18, 0.035, 0, M["copper"], 24, 5, matrix=L @ Matrix.Translation((0, 0.07, 0)) @ FLAT)]
    return parts


def herz(rnd):
    """The heart of the third sister, centred on z = 0: a glowing core in a burr of iron blades that do not quite close."""
    parts = [ball("glut", 0.95, (0, 0, 0), "Herzlicht", seg=28, rings=18)]
    N = 46
    for k in range(N):
        z = 1 - 2 * (k + 0.5) / N
        a, r = k * math.pi * (3 - math.sqrt(5)), math.sqrt(1 - z * z)
        d = Vector((r * math.cos(a), r * math.sin(a), z)) + Vector((rnd.gauss(0, 0.10), rnd.gauss(0, 0.10), rnd.gauss(0, 0.10)))
        d.normalize()
        side = d.cross(Vector((0.3, 0.2, 1))).normalized()
        lean = (d + side * 0.55).normalized()       # all of them lean the same way, like a whirl
        parts.append(spike(f"klinge{k}", tuple(d * 0.72), tuple(lean), rnd.uniform(0.75, 1.35), rnd.uniform(0.12, 0.21), "EisenRost" if k % 5 == 0 else "Eisen", rnd, sides=4, tip=0.7))
    for k in range(3):
        parts.append(torus(f"ader{k}", 1.02 + 0.03 * k, 0.05, 0, mat("Herzlicht"), 48, 6, matrix=Matrix.Rotation(k * 1.1 + 0.3, 4, "X") @ Matrix.Rotation(k * 0.8, 4, "Y")))
    return parts


HORCHEN = {
    "scherbe_1": lambda r: scherbe(r, 33.0, 46.0, 1.0), "scherbe_2": lambda r: scherbe(r, 30.0, 34.0, -0.6), "scherbe_3": lambda r: scherbe(r, 27.0, 26.0, 0.5),
    "horchwarte_1": lambda r: horchwarte_1(K(), r), "horchwarte_2": lambda r: horchwarte_2(K(), r), "horchwarte_3": lambda r: horchwarte_3(K(), r),
    "herzkammer": lambda r: herzkammer(K(), r), "herztor": lambda r: herztor(K()), "herz": herz,
    "zeichen_dritte": lambda r: zeichen(K(), [a ^ b for a, b in zip(ZANK, STUMM)], "dritte"), "zeichen_dritte_zu": lambda r: zeichen(K(), [0] * 8, "dritte"),
}
HORCHEN_RUIN = {
    "horchwarte_1": ([ring_at(3.6, 140, 6.6, 1.9), ring_at(7.4, 215, 0.9, 1.7), bruch(29.6, 0.6, -0.2, 1.7, drop=False)], [(0, -5, 2.4), (0, 1.6, 2.2)]),
    "horchwarte_2": ([bruch(3.9, 3.0, 15.4, 2.5, drop=False), ring_at(4.6, 200, 4.4, 1.7), ring_at(8.0, 130, 0.4, 1.7)], [(0, -6, 2.4), (0, 0, 2.2)]),
    "horchwarte_3": ([bruch(-8.4, 3.4, 5.2, 2.0), bruch(-10.8, -1.6, 0.4, 1.8)], [(-6, -5, 2.4), (-6, 1.0, 1.8), (6, -4, 3.0)]),
    # only small holes: nobody may get in without the answer (scratch check: a ball of 0.4 m must not fit through)
    "herzkammer": ([ring_at(11.2, 200, 7.4, 0.62), ring_at(8.6, 214, 9.4, 0.55), ring_at(3.5, 60, 13.6, 0.6), ring_at(9.4, 318, 8.6, 0.6)], [(0, 0, 4.2), (0, -9, 4.5), (0, 6.5, 4.0), (6.5, 0, 2)]),
}
