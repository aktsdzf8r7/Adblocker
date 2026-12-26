# -*- coding: utf-8 -*-
"""
The three walkable side modules of the ISAE, exec'd into the globals of tools/isae_models.py (after nomai_kit.py).

  Kontrollmodul     a round command hall under glass, 44 m wide: rings of consoles, the pedestal of the main switch, a model of the cannon
  Startmodul        a long launch shed on eight sides: the assembly cradle with the spare probe, crane, tool benches
  Navigationsmodul  an observatory: tall glass dome, star basin, ring gallery with instruments

Frame of a module: origin = centre of its floor, Blender +y = away from the cannon (the entrance with its landing deck),
-y = the arm the module sits on. Every module has a sunken pit for a projection pool; the pool itself is the game's
own (New Horizons puts it on the anchor "becken"), its surround, the stone's stand and all furniture are modelled here.

The walls are glass from the sill to the crown, like the modules of the Orbital Probe Cannon: glass_hall(). (hall() with
its closed walls is still used by tools/mysterium_models.py.)
"""
MODUL_FLOOR = -7.5        # the floor lies this far below the axis of the arm
MODUL_OUT = 31.0          # distance of a module's centre from the end of its arm
IRON = "dark"


def eased(ob, w=0.04):
    """Rounded edges on boxes, so nothing looks like a plain block."""
    modifier(ob, "BEVEL", width=w, segments=2, limit_method="ANGLE", angle_limit=0.7)
    return ob


def bracket(name, p, az, M, h=0.55, reach=0.8, glow="nomai_glow"):
    """A wall lamp: a copper arm out of a small escutcheon, a drop-shaped light in a claw. p = foot on the wall."""
    d = polar(1, az)
    rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    q = Vector(p) + d * reach + Vector((0, 0, h))
    parts = [cylinder(name + "_rosette", 0.3, 0.2, -0.05, 0.14, M["copper"], 16, matrix=Matrix.Translation(p) @ rot),
             tube(name + "_arm", [Vector(p), Vector(p) + d * reach * 0.55 - Vector((0, 0, 0.12)), Vector(p) + d * reach + Vector((0, 0, h * 0.35)), q - Vector((0, 0, 0.12))],
                  0.055, M["copper"], res=5, bevel=2),
             sphere(name + "_licht", 0.17, q + Vector((0, 0, 0.12)), M[glow], scale=(1, 1, 1.7), seg=12, rings=8)]
    for k in range(3):
        a = k * 120
        parts.append(tube(f"{name}_kralle{k}", [q - Vector((0, 0, 0.14)), q + polar(0.24, a, 0.08), q + polar(0.13, a, 0.42)], 0.025, M["copper"], res=3, bevel=1))
    return parts


def console(name, r, az, width, M, rnd, z=0.0, kind=0, free=False):
    """A curved Nomai console against the wall: stepped foot, slanted desk with an orb track, glyph plates, a raised
    back with a screen of light rings. r = radius of its front edge, width in degrees; it faces the centre.
    free: it stands in the room, so its back is worked too: framed panels, vents, pipes."""
    parts = []
    n = max(6, int(width / 4))
    prof = [(r + 0.35, 0.0), (r + 1.55, 0.0), (r + 1.55, 1.75), (r + 1.3, 1.9), (r + 1.12, 1.3), (r + 0.12, 1.0), (r, 0.9), (r + 0.12, 0.78), (r + 0.42, 0.7)]
    bm = bmesh.new()
    rings = []
    for i in range(n + 1):
        a = az - width / 2 + width * i / n
        rings.append([bm.verts.new(polar(pr, a, z + pz)) for pr, pz in prof])
    for A, B in zip(rings, rings[1:]):
        for j in range(len(prof)):
            k = (j + 1) % len(prof)
            bm.faces.new((A[j], B[j], B[k], A[k]))
    bm.faces.new(rings[0])
    bm.faces.new(list(reversed(rings[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    parts.append(link(name, bm, M["hull"], smooth=False))
    ar = lambda rr, h, m=0.0: [polar(rr, az - width / 2 + m + (width - 2 * m) * i / n, z + h) for i in range(n + 1)]  # noqa: E731
    parts.append(tube(name + "_kante", ar(r + 0.02, 0.93), 0.06, M["copper"], res=1, bevel=2))
    parts.append(tube(name + "_first", ar(r + 1.42, 1.86), 0.06, M["copper"], res=1, bevel=2))
    parts.append(tube(name + "_fuss", ar(r + 0.38, 0.1), 0.05, M["copper"], res=1, bevel=1))
    # the orb track along the desk with its sockets and the orb
    lay = lambda rr: 1.0 + (rr - r - 0.12) * 0.3   # height of the slanted desk  # noqa: E731
    parts.append(tube(name + "_bahn", ar(r + 0.42, lay(r + 0.42) + 0.015, 2.0), 0.035, M["dark"], res=1, bevel=1))
    slots = 3 + kind % 3
    for i in range(slots):
        a = az - width / 2 + 3 + (width - 6) * i / (slots - 1)
        q = polar(r + 0.42, a, z + lay(r + 0.42) + 0.03)
        parts.append(torus(f"{name}_fassung{i}", 0.13, 0.025, 0, M["copper"], 20, 5, matrix=Matrix.Translation(q)))
        parts.append(torus(f"{name}_ring{i}", 0.085, 0.014, 0.01, M["nomai_glow"], 16, 4, matrix=Matrix.Translation(q)))
    parts.append(sphere(name + "_kugel", 0.09, polar(r + 0.42, az - width / 2 + 3 + (width - 6) * (1 + kind % 2) / (slots - 1), z + lay(r + 0.42) + 0.1), M["copper"], seg=14, rings=8))
    # keys: small tilted plates in two rows, some lit
    count = int(width / 3.2)
    for row in range(2):
        for i in range(count):
            a = az - width / 2 + 2.6 + (width - 5.2) * (i + 0.5 * row) / count
            rr = r + 0.72 + row * 0.2
            lit = rnd.random() < 0.28
            parts.append(box(f"{name}_taste{row}_{i}", (0.13, 0.2 + 0.12 * rnd.random(), 0.035), polar(rr, a, z + lay(rr) + 0.012), M["nomai_glow" if lit else "copper"],
                             (0, -0.29, math.radians(a))))
    # the raised back: one big instrument between two spirals
    lean = Matrix.Rotation(math.radians(20), 4, "X")
    F = frame_at(polar(r + 1.2, az, z + 1.62), -polar(1, az)) @ lean
    upright = Matrix.Rotation(math.pi / 2, 4, "X")
    big = 0.34 + 0.05 * (kind % 2)
    parts.append(tube(name + "_mast", [polar(r + 1.4, az, z + 1.8), polar(r + 1.42, az, z + 2.35)], 0.07, M["copper"], res=2, bevel=2))
    G = frame_at(polar(r + 1.36, az, z + 2.35 + big), -polar(1, az))
    parts.append(torus(name + "_schirm", big + 0.1, 0.06, 0, M["copper"], 40, 6, matrix=G @ upright))
    parts.append(cylinder(name + "_scheibe", big + 0.08, big + 0.08, -0.02, 0.02, M["dark"], 32, matrix=G @ upright))
    for k, f in enumerate((1.0, 0.68, 0.34)):
        parts.append(torus(f"{name}_anzeige{k}", big * f - 0.03, 0.013, 0, M["nomai_glow"], 32, 4, matrix=G @ Matrix.Translation((0, 0.035, 0)) @ upright))
    for k in range(3 + kind % 4):
        a = 0.7 + k * 2.1 + kind
        parts.append(sphere(f"{name}_marke{k}", 0.03, G @ Vector((big * 0.8 * math.cos(a), 0.05, big * 0.8 * math.sin(a))), M["ember"], seg=8, rings=5))
    for s in (-1, 1):
        if width > 24:
            H = frame_at(polar(r + 1.34, az + s * width * 0.3, z + 2.12), -polar(1, az + s * width * 0.3))
            parts.append(nomai_spiral(f"{name}_spirale{s}", H, 0.22, M["copper"], turns=2.2, radius=0.022))
            parts.append(tube(f"{name}_stiel{s}", [H @ Vector((0, 0, -0.35)), H @ Vector((0, 0, -0.18))], 0.03, M["copper"], res=1, bevel=1))
    if free:
        parts += console_back(name, r + 1.55, az, width, M, z, kind)
        # the back of the big instrument: a cap with a boss and three clamps
        cap = lathe(name + "_kappe", [(0, 0.2), (0.12, 0.19), (0.16, 0.12), (big * 0.7, 0.09), (big + 0.05, 0.0), (0, 0.0)], M["hull"], 28)
        cap.data.transform(G @ upright @ Matrix.Translation((0, 0, 0.02)))
        parts.append(cap)
        for k in range(3):
            a = math.radians(90 + k * 120)
            parts.append(tube(f"{name}_klammer{k}", [G @ Vector((q * math.cos(a), -y, q * math.sin(a))) for q, y in ((0.1, 0.2), (big * 0.6, 0.16), (big + 0.14, 0.05))], 0.03, M["copper"], res=3, bevel=2))
    return parts


def console_back(name, r, az, width, M, z, kind):
    """The back of a free-standing console (radius r, 1.75 m high): pilasters, arched panels, vents, a pipe with clamps."""
    parts = []
    fields = max(2, round(math.radians(width) * r / 1.5))
    step = width / fields
    arc = lambda h, off, m=0.0: [polar(r + off, az - width / 2 + m + (width - 2 * m) * i / 24, z + h) for i in range(25)]  # noqa: E731
    parts.append(tube(name + "_sockelleiste", arc(0.12, 0.03), 0.07, M["copper"], res=1, bevel=2))
    parts.append(tube(name + "_kopfleiste", arc(1.62, 0.02), 0.05, M["copper"], res=1, bevel=2))
    parts.append(tube(name + "_leitung", arc(0.3, 0.09, 1.0), 0.045, M["hull"], res=1, bevel=2))
    parts.append(tube(name + "_fuge", arc(1.5, 0.0, 1.0), 0.022, M["nomai_glow"], res=1, bevel=1))
    for i in range(fields + 1):
        a = az - width / 2 + step * i + (0.7 if i == 0 else -0.7 if i == fields else 0)
        parts.append(tube(f"{name}_lisene{i}", [polar(r + 0.02, a, z + h) for h in (0.1, 0.8, 1.6)], 0.065, M["copper"], res=1, bevel=2))
        parts.append(sphere(f"{name}_lisenenknauf{i}", 0.09, polar(r + 0.03, a, z + 1.62), M["copper"], seg=10, rings=6))
        parts.append(torus(f"{name}_schelle{i}", 0.07, 0.022, 0, M["copper"], 12, 4, matrix=Matrix.Translation(polar(r + 0.09, a, z + 0.3)) @ Matrix.Rotation(math.radians(a), 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X")))
    for i in range(fields):
        a = az - width / 2 + step * (i + 0.5)
        H = frame_at(polar(r, a, z + 0.95), polar(1, a))
        up = Matrix.Rotation(math.pi / 2, 4, "X")
        if (i + kind) % 3 == 0:         # a grille
            for k in range(6):
                parts.append(box(f"{name}_lamelle{i}_{k}", (0.78, 0.05, 0.045), H @ Vector((0, 0.03, -0.35 + k * 0.13)), M["dark"], (0.5, 0, math.radians(a) - math.pi / 2)))
            rim = [H @ Vector((x, 0.03, h)) for x, h in ((-0.46, -0.45), (0.46, -0.45), (0.46, 0.42), (-0.46, 0.42), (-0.46, -0.45))]
            parts.append(tube(f"{name}_gitterrahmen{i}", rim, 0.03, M["copper"], res=1, bevel=1))
        elif (i + kind) % 3 == 1:       # a spiral in a ring
            parts.append(torus(f"{name}_rueckring{i}", 0.42, 0.035, 0, M["copper"], 32, 5, matrix=H @ Matrix.Translation((0, 0.03, 0)) @ up))
            parts.append(nomai_spiral(f"{name}_rueckspirale{i}", H @ Matrix.Translation((0, 0.05, 0)), 0.31, M["copper"], turns=2.6, radius=0.025))
        else:                           # a hatch under a pointed arch, with a handle and a sign of light
            arch = [(-0.4, -0.5), (-0.4, 0.05), (-0.3, 0.27), (0, 0.45), (0.3, 0.27), (0.4, 0.05), (0.4, -0.5), (-0.4, -0.5)]
            parts.append(tube(f"{name}_klappe{i}", [H @ Vector((x, 0.03, h)) for x, h in arch], 0.032, M["copper"], res=2, bevel=1))
            parts.append(tube(f"{name}_griff{i}", [H @ Vector((-0.14, 0.01, -0.12)), H @ Vector((-0.1, 0.11, -0.12)), H @ Vector((0.1, 0.11, -0.12)), H @ Vector((0.14, 0.01, -0.12))], 0.022, M["dark"], res=3, bevel=1))
            parts.append(torus(f"{name}_klappenlicht{i}", 0.09, 0.015, 0, M["nomai_glow"], 18, 4, matrix=H @ Matrix.Translation((0, 0.03, 0.13)) @ up))
    return parts


def stool(name, p, M):
    """A Nomai seat: a waisted column with a dished top."""
    prof = [(0, 0), (0.42, 0), (0.42, 0.07), (0.24, 0.16), (0.14, 0.42), (0.2, 0.62), (0.46, 0.7), (0.48, 0.77), (0.36, 0.75), (0, 0.72)]
    return [lathe(name, prof, M["hull"], 20, at=p), torus(name + "_rand", 0.47, 0.035, 0.75, M["copper"], 28, 5, matrix=Matrix.Translation(p)),
            torus(name + "_taille", 0.16, 0.03, 0.42, M["copper"], 16, 5, matrix=Matrix.Translation(p))]


def shelf(name, p, az, M, rnd, w=2.2, h=2.6, d=0.6):
    """A shelf with scrolls, tablets, jars and small instruments; its back to the direction az."""
    F = frame_at(p, -polar(1, az))
    parts = []

    def add(ob):
        ob.data.transform(F)
        parts.append(ob)
    for s in (-1, 1):
        add(fin(f"{name}_wange{s}", [(-d / 2, 0), (d / 2, 0), (d * 0.42, h * 0.7), (d * 0.1, h), (-d / 2, h)], 0.09, 90, M["hull"]))
        parts[-1].data.transform(F @ Matrix.Translation((s * w / 2, 0, 0)) @ F.inverted())
    rows = 4
    for k in range(rows):
        z = 0.18 + k * (h - 0.55) / (rows - 1)
        add(box(f"{name}_brett{k}", (w, d * 0.86, 0.06), (0, -0.02, z), M["hull"]))
        add(box(f"{name}_leiste{k}", (w, 0.03, 0.09), (0, d * 0.42, z), M["copper"]))
        x = -w / 2 + 0.2
        while x < w / 2 - 0.2 and k < rows - 1:
            kind, zz = rnd.randrange(5), z + 0.03
            if kind == 0:       # a stack of scrolls
                for j, (dx, dz) in enumerate(((0, 0.07), (0.15, 0.07), (0.075, 0.2))):
                    add(cylinder(f"{name}_rolle{k}_{x:.2f}_{j}", 0.07, 0.07, -0.22, 0.22, M["copper" if j == 2 else "hull"], 10,
                                 matrix=Matrix.Translation((x + dx, 0, zz + dz)) @ Matrix.Rotation(math.pi / 2, 4, "X")))
                x += 0.36
            elif kind == 1:     # leaning tablets
                for j in range(3):
                    add(box(f"{name}_tafel{k}_{x:.2f}_{j}", (0.05, 0.3, 0.4), (x + j * 0.1, 0, zz + 0.19), M["hull" if j % 2 else "copper"], (0, 0.18, 0)))
                x += 0.42
            elif kind == 2:     # a jar
                add(lathe(f"{name}_krug{k}_{x:.2f}", [(0, 0), (0.1, 0), (0.17, 0.12), (0.14, 0.27), (0.07, 0.33), (0.1, 0.4), (0, 0.38)], M["copper"], 14, at=(x + 0.08, 0, zz)))
                x += 0.4
            elif kind == 3:     # a small light sphere on a ring
                add(torus(f"{name}_ring{k}_{x:.2f}", 0.1, 0.025, zz + 0.02, M["copper"], 16, 5, matrix=Matrix.Translation((x + 0.08, 0, 0))))
                add(sphere(f"{name}_perle{k}_{x:.2f}", 0.1, (x + 0.08, 0, zz + 0.12), M["nomai_glow"], seg=12, rings=8))
                x += 0.36
            else:
                x += 0.3
    return parts


def pool_pit(name, p, M):
    """The surround of a projection pool: two broad steps in the floor, a copper lip, eight pointed lamps and
    inlaid rays. The game's own pool stands in the free circle in its middle (radius 3.27)."""
    p = Vector(p)
    parts = [lathe(name, [(3.3, 0.0), (3.3, 0.16), (3.78, 0.16), (3.78, 0.08), (4.2, 0.08), (4.2, 0.0)], M["hull"], 64, at=p, closed=True, smooth=False),
             flat_ring(name + "_lippe", 3.27, 3.45, 0.15, 0.05, M["copper"], 64, at=p), flat_ring(name + "_licht", 3.74, 3.83, 0.07, 0.06, M["nomai_glow"], 64, at=p),
             flat_ring(name + "_rand", 4.13, 4.25, 0.02, 0.09, M["copper"], 64, at=p)]
    for k in range(8):
        a = k * 45 + 22.5
        q = p + polar(3.61, a, 0.16)
        parts.append(lathe(f"{name}_lampe{k}", [(0, 0), (0.13, 0), (0.09, 0.08), (0.05, 0.22), (0.08, 0.3), (0, 0.32)], M["copper"], 10, at=q))
        parts.append(sphere(f"{name}_lampenlicht{k}", 0.07, q + Vector((0, 0, 0.4)), M["nomai_glow"], scale=(1, 1, 1.6), seg=8, rings=6))
        parts.append(box(f"{name}_strahl{k}", (0.26, 0.07, 0.03), p + polar(3.98, k * 45, 0.09), M["copper"], (0, 0, math.radians(k * 45))))
    return parts


def stone_stand(name, p, M):
    """The stand a projection stone lies on: a slender column that opens into three leaves. Top at 1.0 m."""
    prof = [(0, 0), (0.4, 0), (0.4, 0.08), (0.2, 0.2), (0.1, 0.5), (0.15, 0.8), (0.3, 0.95), (0.3, 1.0), (0, 1.0)]
    parts = [lathe(name, prof, M["hull"], 20, at=p), torus(name + "_ring", 0.31, 0.035, 0.98, M["copper"], 28, 5, matrix=Matrix.Translation(p)),
             torus(name + "_band", 0.13, 0.03, 0.5, M["copper"], 16, 5, matrix=Matrix.Translation(p))]
    for k in range(3):
        a = k * 120
        parts.append(tube(f"{name}_blatt{k}", [Vector(p) + polar(0.14, a, 0.7), Vector(p) + polar(0.4, a, 0.88), Vector(p) + polar(0.42, a, 1.12)], 0.03, M["copper"], res=5, bevel=2))
    return parts


def wall_radius(prof, z):
    for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
        if min(z0, z1) <= z <= max(z0, z1) and z1 != z0:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return prof[-1][0]


def hall(name, R, prof, M, seg, windows, ribs, smooth=True, wh=(1.5, 3.2), wz=2.0):
    """The shell of a module: a wall of revolution (prof: radius, height; from the floor to the crown) 0.6 m thick on a
    deck with a keel, the portal (+y), tall pointed windows with copper tracery, ribs outside and inside, and the neck
    onto the arm (-y). R = radius at the floor."""
    parts = nomai_deck(name + "_boden", R + 1.6, M, z=0.0, thick=1.3, keel=9.0, spokes=ribs, inlays=(0.5, 0.86))
    # the footing where the wall meets the deck, outside and inside
    shell = solidify(_turned(lathe(name, prof, M["hull"], seg, smooth=smooth), (0, 0, 0), 90 + 180.0 / seg if not smooth else 0), 0.6)
    apo = 1.0 if smooth else math.cos(math.pi / seg)
    F = frame_at(polar(R * apo - 0.3, 90), polar(1, 90))
    door, cutter = portal(name + "_portal", F, M, w=3.4, h=5.0, y0=-1.0, y1=1.5, rim=0.6)
    cutters = [cutter]
    parts += door
    for i, az in enumerate(windows):
        d = polar(1, az)
        rr = wall_radius(prof, wz + wh[1] * 0.45) * apo - 0.3
        G = frame_at(d * rr + Vector((0, 0, wz)), d)
        cutters.append(lancet_solid(f"{name}_fenster{i}_loch", wh[0], wh[1], -1.6, 1.6, G, M["hull"]))
        for side, y in (("a", 0.5), ("i", -0.5)):
            rim = [G @ Vector((x * (wh[0] + 0.26) / wh[0], y, z * (wh[1] + 0.2) / wh[1] - 0.05)) for x, z in lancet_outline(*wh)]
            parts.append(tube(f"{name}_fenster{i}{side}", rim, 0.1, M["copper"], res=2, bevel=2))
        # tracery: a mullion that forks into the point, a ring and a sill
        parts.append(tube(f"{name}_masswerk{i}", [G @ Vector((0, 0, 0)), G @ Vector((0, 0, wh[1] * 0.55))], 0.05, M["copper"], res=1, bevel=2))
        for s in (-1, 1):
            parts.append(tube(f"{name}_masswerk{i}{s}", [G @ Vector((0, 0, wh[1] * 0.5)), G @ Vector((s * wh[0] * 0.22, 0, wh[1] * 0.68)), G @ Vector((s * wh[0] * 0.36, 0, wh[1] * 0.74))],
                              0.04, M["copper"], res=4, bevel=1))
        parts.append(torus(f"{name}_rosette{i}", 0.2, 0.035, 0, M["copper"], 20, 5, matrix=G @ Matrix.Translation((0, 0, wh[1] * 0.78)) @ Matrix.Rotation(math.pi / 2, 4, "X")))
        parts.append(eased(box(f"{name}_bank{i}", (wh[0] + 0.7, 1.5, 0.16), G @ Vector((0, 0, -0.1)), M["hull"], (0, 0, math.radians(az) - math.pi / 2))))
    cut(shell, cutters)
    parts.append(shell)
    # ribs: outside in copper, inside a slender second skin; they skip portal, neck and windows
    for k in range(ribs):
        az = 90 + 360.0 * (k + 0.5) / ribs
        if any(abs((az - w + 180) % 360 - 180) < 6.5 for w in windows) or abs((az - 90 + 180) % 360 - 180) < 14:
            continue
        for tag, off, rad in (("a", 0.05, 0.16), ("i", -0.66, 0.1)):
            pts = [polar(max(r * (apo if not smooth else 1) + off, 0.3), az, z) for r, z in prof if r > 1.2]
            parts.append(tube(f"{name}_rippe{tag}{k}", pts, rad, M["copper"], res=2, bevel=2))
    # bands around the wall
    for k, (z, off, rad, mat) in enumerate(((0.45, 0.1, 0.16, "copper"), (0.42, -0.62, 0.1, "copper"), (wz + wh[1] + 1.0, -0.64, 0.09, "copper"), (wz + wh[1] + 1.28, -0.74, 0.05, "nomai_glow"),
                                            (wz + wh[1] + 1.0, 0.06, 0.16, "copper"))):
        r = wall_radius(prof, z) + off
        parts.append(torus(f"{name}_band{k}", r, rad, z, M[mat], seg if not smooth else 72, 6) if smooth else
                     _turned(lathe(f"{name}_band{k}", [(r - rad, z - rad), (r + rad, z - rad), (r + rad, z + rad), (r - rad, z + rad)], M[mat], seg, closed=True, smooth=False), (0, 0, 0), 90 + 180.0 / seg))
    # no band across the open portal: the frame covers it, the lowest bands are cut there
    gap = lancet_solid(name + "_tuerraum", 3.4, 5.0, -2.2, 2.2, F, M["hull"], z0=0.05)
    cut(parts[-5], [gap])
    gap = lancet_solid(name + "_tuerraum2", 3.4, 5.0, -2.2, 2.2, F, M["hull"], z0=0.05)
    cut(parts[-4], [gap])
    # reliefs on the inner wall between the ribs: spirals, eyes with rays, and rows of small lozenges
    n = ribs if smooth else seg
    for k in range(n):
        az = 90 + 360.0 * k / n
        if abs((az - 90 + 180) % 360 - 180) < 20:
            continue
        near = any(abs((az - w + 180) % 360 - 180) < 9 for w in windows)
        z = wz + wh[1] + 2.3
        zlow = 3.3
        for zz, size in ((z, 0.62),) + (() if near else ((zlow, 0.5),)):
            r = wall_radius(prof, zz) * apo - 0.66
            lean = math.atan2(wall_radius(prof, zz + 0.5) - wall_radius(prof, zz - 0.5), 1.0)   # follows the slope of the dome
            H = frame_at(polar(r, az, zz), -polar(1, az)) @ Matrix.Rotation(lean, 4, "X") @ Matrix.Translation((0, 0.08, 0))
            flat = Matrix.Rotation(math.pi / 2, 4, "X")
            if (k + (zz == z)) % 2:
                parts.append(nomai_spiral(f"{name}_relief{k}_{zz:.1f}", H, size, M["copper"], turns=2.7, radius=0.04))
                parts.append(torus(f"{name}_reliefring{k}_{zz:.1f}", size + 0.16, 0.035, 0, M["copper"], 36, 5, matrix=H @ flat))
            else:
                parts.append(torus(f"{name}_auge{k}_{zz:.1f}", size * 0.55, 0.045, 0, M["copper"], 32, 5, matrix=H @ flat))
                parts.append(torus(f"{name}_augenlicht{k}_{zz:.1f}", size * 0.36, 0.022, 0, M["nomai_glow"], 24, 4, matrix=H @ flat))
                for j in range(8):
                    a = j * TAU / 8 + TAU / 16
                    d = Vector((math.cos(a), 0, math.sin(a)))
                    parts.append(tube(f"{name}_strahl{k}_{zz:.1f}_{j}", [H @ (d * size * 0.68), H @ (d * size * (1.25 if j % 2 else 0.95))], 0.03, M["copper"], res=1, bevel=1))
    # the neck: a waisted collar along the arm, so the module grows out of the cannon
    L = MODUL_OUT + 3.0
    axis = Matrix.Translation((0, -L, -MODUL_FLOOR)) @ Matrix.Rotation(-math.pi / 2, 4, "X")
    r0 = wall_radius(prof, -MODUL_FLOOR)
    s1 = L - r0 + 0.35
    neck = lathe(name + "_hals", [(0, 0), (6.2, 0), (6.2, 0.6), (4.7, 1.2), (4.3, s1 * 0.5), (4.6, s1 - 1.2), (5.2, s1 - 0.7), (5.2, s1), (0, s1)], M["hull"], 48, smooth=False)
    neck.data.transform(axis)
    parts.append(neck)
    for k, (r, s) in enumerate(((6.25, 0.3), (4.62, 1.35), (4.4, s1 * 0.5), (4.7, s1 - 1.3), (5.25, s1 - 0.35))):
        b = torus(f"{name}_halsband{k}", r, 0.16, s, M["copper"], 64, 6)
        b.data.transform(axis)
        parts.append(b)
    # struts from the neck under the deck
    for sx in (-1, 1):
        parts.append(tube(f"{name}_strebe{sx}", [Vector((sx * 3.0, -L + 1.2, 1.6)), Vector((sx * 3.4, -L + 2.5, -1.2)), Vector((sx * 3.6, -R * 0.72, -2.6))], 0.35, M["copper"], res=8, bevel=3))
    # the landing deck in front of the portal, with railings, two pylons and guide lights
    y0, y1, w = R * apo - 0.2, R + 9.0, 5.2
    parts.append(eased(box(name + "_steg", (w, y1 - y0, 0.9), (0, (y0 + y1) / 2, -0.45), M["hull"]), 0.12))
    for sx in (-1, 1):
        parts.append(box(f"{name}_stegband{sx}", (0.12, y1 - R - 2.2, 0.05), (sx * (w / 2 - 0.3), (y1 + R + 2.0) / 2, 0.0), M["copper"]))
        parts += railing(f"{name}_gelaender{sx}", [Vector((sx * (w / 2 - 0.12), R + 2.1, 0)), Vector((sx * (w / 2 - 0.12), y1 - 0.3, 0))], M, h=1.15, spacing=1.7)
        parts += pillar(f"{name}_pylon{sx}", (sx * (w / 2 + 0.55), y1 - 0.2, -0.5), 3.6, 0.32, M, M["nomai_glow"])
        parts.append(eased(box(f"{name}_konsole{sx}", (1.5, 1.2, 0.5), (sx * (w / 2 + 0.35), y1 - 0.2, -0.7), M["hull"]), 0.08))
    for k in range(5):
        parts.append(flat_ring(f"{name}_stegring{k}", 0.2, 0.28, -0.02, 0.045, M["nomai_glow"], 20, at=(0, R + 2.4 + k * 1.45, 0)))
    parts.append(lathe(name + "_stegkiel", [(0, 0), (2.2, 0), (1.3, -1.3), (0.4, -3.0), (0, -3.3)], M["hull"], 24, at=(0, (R + y1) / 2 + 1.2, -0.88)))
    return parts


def glass_hall(name, R, prof, rows, M, rnd, ribs=20, seg=0, door=(4.4, 6.0), solid=27.0, broken=3):
    """A module of glass. prof: (radius, height) from the floor to the crown; rows: heights of the ring beams, the first
    is the sill, above the last the roof is hull. Between the beams and `ribs` pillars stand panes with pointed tracery;
    closed are only the panel of the portal (+y) and the sector where the neck joins (-y, +-solid degrees, below rows[2]).
    seg: 0 = round, else that many flat sides (one of them faces +y). broken: so many panes have been smashed."""
    side = 360.0 / seg if seg else 0.0

    def flat(az):          # how much nearer the wall is than its corners
        return math.cos(math.radians(side / 2)) / math.cos(math.radians((az - 90 + side / 2) % side - side / 2)) if seg else 1.0

    def P(az, z, off=0.0):
        return polar(wall_radius(prof, z) * flat(az) + off, az, z)
    front = P(90, 0).length
    parts = nomai_deck(name + "_boden", R + 2.0, M, z=0.0, thick=1.8, keel=14.0, spokes=ribs, inlays=(0.3, 0.6, 0.88))
    sill, top = rows[0], rows[-1]
    width = 360.0 / ribs
    panel = lambda k: (90 + width * k) % 360      # panel k is centred here, panel 0 holds the portal  # noqa: E731
    away = lambda a, b: abs((a - b + 180) % 360 - 180)      # noqa: E731

    def strip(tag, b0, b1, z0, z1, mat, thick, off=0.0, count=4, tall=4):
        bm = bmesh.new()
        g = [[bm.verts.new(P(b0 + (b1 - b0) * i / count, z0 + (z1 - z0) * j / tall, off)) for j in range(tall + 1)] for i in range(count + 1)]
        for i in range(count):
            for j in range(tall):
                bm.faces.new((g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        ob = link(tag, bm, mat, smooth=False)
        if ob.data.polygons[0].normal.dot(polar(1, (b0 + b1) / 2)) < 0:
            ob.data.flip_normals()
        return solidify(ob, thick)

    def ring(tag, z, r_off, half, high, mat, gap=0.0):      # a beam around the hall, open for `gap` degrees at the portal
        n = 96
        a0, a1 = 90 + gap, 450 - gap
        bm = bmesh.new()
        loops = [[bm.verts.new(P(a0 + (a1 - a0) * i / n, z, r_off + dr) + Vector((0, 0, dz))) for dr, dz in ((-half, -high), (half, -high), (half, high), (-half, high))] for i in range(n + (gap > 0))]
        for A, B in (zip(loops, loops[1:]) if gap else zip(loops, loops[1:] + loops[:1])):
            for j in range(4):
                bm.faces.new((A[j], B[j], B[(j + 1) % 4], A[(j + 1) % 4]))
        if gap:
            bm.faces.new(loops[0])
            bm.faces.new(loops[-1][::-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return link(tag, bm, mat, smooth=False)
    # the panel with the portal
    F = frame_at(polar(front - 0.3, 90), polar(1, 90))
    frame, cutter = portal(name + "_portal", F, M, w=door[0], h=door[1], y0=-1.3, y1=wall_radius(prof, rows[1]) - wall_radius(prof, 0) + 1.5, rim=0.7)
    parts += frame
    gate = strip(name + "_torwand", 90 - width / 2, 90 + width / 2, 0, rows[1], M["hull"], 0.7, 0.05, 6, 6)
    cut(gate, [cutter])
    parts.append(gate)
    # the closed wall at the neck, with reliefs
    back = [k for k in range(ribs) if away(panel(k), 270) < solid]
    low = [k for k in range(ribs) if k and k not in back]
    for k in back:
        for j, (z0, z1) in enumerate(zip([0] + rows[1:2], rows[1:3])):
            parts.append(strip(f"{name}_wand{k}_{j}", panel(k) - width / 2, panel(k) + width / 2, z0, z1, M["hull"], 0.7, 0.05, 4, 4))
        z = (rows[1] + rows[2]) / 2
        lean = math.atan2(wall_radius(prof, z + 0.5) - wall_radius(prof, z - 0.5), 1.0)
        t = P(panel(k) + 1, z) - P(panel(k) - 1, z)
        H = frame_at(P(panel(k), z, -0.66), Vector((-t.y, t.x, 0))) @ Matrix.Rotation(lean, 4, "X")
        up = Matrix.Rotation(math.pi / 2, 4, "X")
        parts.append(torus(f"{name}_reliefring{k}", 1.5, 0.07, 0, M["copper"], 48, 6, matrix=H @ up))
        parts.append(nomai_spiral(f"{name}_relief{k}", H, 1.15, M["copper"], turns=3.2, radius=0.06))
        for j in range(12):
            d = Vector((math.cos(j * TAU / 12), 0, math.sin(j * TAU / 12)))
            parts.append(tube(f"{name}_strahl{k}_{j}", [H @ (d * 1.7), H @ (d * (2.35 if j % 2 else 2.0))], 0.05, M["copper"], res=1, bevel=1))
    # the low wall under the panes, with a sill to lean on
    for k in low:
        a = panel(k)
        parts.append(strip(f"{name}_sockel{k}", a - width / 2, a + width / 2, 0, sill, M["hull"], 0.7, 0.05, 4, 1))
        parts.append(strip(f"{name}_feld{k}", a - width * 0.36, a + width * 0.36, sill * 0.28, sill * 0.72, M["copper"], 0.08, -0.62, 4, 1))
    # the panes
    glazed = [(k, j) for j in range(len(rows) - 1) for k in range(ribs) if not (k == 0 and j == 0) and not (k in back and j < 2)]
    smashed = set(rnd.sample([g for g in glazed if g[1] < 2 and g[0] not in (1, ribs - 1)], broken))
    cracked = set(rnd.sample([g for g in glazed if g not in smashed], broken * 2))
    for k, j in glazed:
        a, z0, z1 = panel(k), rows[j], rows[j + 1]
        b0, b1 = a - width / 2, a + width / 2
        q = lambda u, v, off=-0.28: P(b0 + (b1 - b0) * u, z0 + (z1 - z0) * v, off)      # noqa: E731
        cu, cv = rnd.uniform(0.35, 0.65), rnd.uniform(0.35, 0.65)
        if (k, j) in smashed:      # only the rim is left, in long teeth
            rim = [(i / 5, 0) for i in range(5)] + [(1, i / 5) for i in range(5)] + [(1 - i / 5, 1) for i in range(5)] + [(0, 1 - i / 5) for i in range(5)]
            bm = bmesh.new()
            outer = [bm.verts.new(q(u, v)) for u, v in rim]
            inner = []
            for i, (u, v) in enumerate(rim):
                t = rnd.uniform(0.05, 0.28) if i % 2 else rnd.uniform(0.3, 0.62)
                inner.append(bm.verts.new(q(u + (cu - u) * t, v + (cv - v) * t)))
            for i in range(20):
                bm.faces.new((outer[i], outer[(i + 1) % 20], inner[(i + 1) % 20], inner[i]))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            parts.append(solidify(link(f"{name}_scherben{k}_{j}", bm, M["glass"], smooth=False), 0.07))
            for i in range(14):      # and the rest lies on the floor
                p = P(b0 + (b1 - b0) * rnd.random(), 0, -rnd.uniform(1.0, 4.5))
                c = [Vector((rnd.uniform(-0.35, 0.35), rnd.uniform(-0.35, 0.35), 0)) for _ in range(3)]
                if (c[1] - c[0]).cross(c[2] - c[0]).length > 0.03:
                    bm = bmesh.new()
                    bm.faces.new([bm.verts.new(p + x + Vector((0, 0, 0.05 + 0.02 * i / 14))) for x in c])
                    parts.append(solidify(link(f"{name}_splitter{k}_{j}_{i}", bm, M["glass"], smooth=False), 0.03))
        else:
            parts.append(strip(f"{name}_scheibe{k}_{j}", b0, b1, z0, z1, M["glass"], 0.07, -0.25, 4, 4))
        if (k, j) in cracked:      # a star of cracks around the point of impact
            for i in range(11):
                t, line = i * TAU / 11 + rnd.uniform(-0.2, 0.2), []
                u, v = cu, cv
                for _ in range(rnd.randint(3, 7)):
                    line.append(q(u, v, -0.24))
                    t += rnd.uniform(-0.35, 0.35)
                    u, v = u + 0.075 * math.cos(t), v + 0.075 * math.sin(t)
                    if not (0.03 < u < 0.97 and 0.03 < v < 0.97):
                        break
                if len(line) > 1:
                    parts.append(tube(f"{name}_sprung{k}_{j}_{i}", line, 0.014, M["scratch"], res=1, bevel=0))
        # tracery: a pointed arch in each pane, a rose under its point, slender bars
        half = [(0.0, 0.42), (0.05, 0.62), (0.17, 0.79), (0.33, 0.91), (0.5, 0.985)]
        for side_ in (0, 1):
            arch = [q(abs(side_ - u), v, 0.02) for u, v in half]
            parts.append(tube(f"{name}_bogen{k}_{j}{side_}", arch, 0.1, M["hull"], res=4, bevel=2))
            parts.append(tube(f"{name}_bogenkante{k}_{j}{side_}", [q(abs(side_ - u), v, -0.36) for u, v in half], 0.06, M["copper"], res=4, bevel=2))
        if j < 2:
            mid = q(0.5, 0.78, -0.3)
            N = frame_at(mid, -polar(1, a)) @ Matrix.Rotation(math.pi / 2, 4, "X")
            parts.append(torus(f"{name}_rose{k}_{j}", 0.55, 0.06, 0, M["copper"], 28, 5, matrix=N))
            parts.append(torus(f"{name}_rosenlicht{k}_{j}", 0.38, 0.03, 0, M["nomai_glow"], 24, 4, matrix=N))
            parts.append(tube(f"{name}_stab{k}_{j}", [q(0.5, 0, -0.3), q(0.5, 0.35, -0.3), q(0.5, 0.78, -0.3) - Vector((0, 0, 0.55))], 0.055, M["copper"], res=3, bevel=2))
            for s in (-1, 1):
                parts.append(tube(f"{name}_ast{k}_{j}{s}", [q(0.5, 0.42, -0.3), q(0.5 + s * 0.14, 0.58, -0.3), q(0.5 + s * 0.2, 0.7, -0.3), q(0.5 + s * 0.29, 0.86, -0.3)], 0.04, M["copper"], res=5, bevel=1))
    # pillars from the floor to the crown: hull with a copper back outside and a line of light inside
    zs = [top * i / 26 for i in range(27)]
    for k in range(ribs):
        a = panel(k) + width / 2
        t = polar(1, a + 90)
        bm = bmesh.new()
        loops = []
        for z in zs:
            w = 0.34 - 0.12 * z / top
            foot = 0.9 * max(0.0, 1 - z / 1.6) ** 2
            loops.append([bm.verts.new(P(a, z, off) + t * s * w) for off, s in ((0.55 + foot * 0.4, 0.55), (0.55 + foot * 0.4, -0.55), (0.1, -1), (-0.75 - foot, -0.6), (-0.75 - foot, 0.6), (0.1, 1))])
        for A, B in zip(loops, loops[1:]):
            for i in range(6):
                bm.faces.new((A[i], B[i], B[(i + 1) % 6], A[(i + 1) % 6]))
        bm.faces.new(loops[0])
        bm.faces.new(loops[-1][::-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        parts.append(link(f"{name}_pfeiler{k}", bm, M["hull"], smooth=False))
        parts.append(tube(f"{name}_ruecken{k}", [P(a, z, 0.62) for z in zs[1:]], 0.13, M["copper"], res=1, bevel=2))
        parts.append(tube(f"{name}_ader{k}", [P(a, z, -0.8) for z in zs[2 if k % 2 else 5:-2 - 3 * (k % 2)]], 0.045, M["nomai_glow"], res=1, bevel=1))
        for z in rows[1:]:
            parts.append(sphere(f"{name}_knauf{k}_{z}", 0.32, P(a, z, 0.75), M["copper"], seg=12, rings=8))
        if k % 2 == 0:
            parts += bracket(f"{name}_leuchter{k}", P(a, 3.6, -0.75), a + 180, M, h=0.7, reach=1.0)
    # ring beams
    for i, z in enumerate(rows):
        gap = width / 2 if i == 0 else 0.0
        parts.append(ring(f"{name}_balken{i}", z, -0.1, 0.42, 0.16 if i == 0 else 0.24, M["hull"], gap))
        parts.append(ring(f"{name}_balkenband{i}", z, 0.36, 0.09, 0.09, M["copper"], gap))
        parts.append(ring(f"{name}_balkenkante{i}", z, -0.55, 0.06, 0.06, M["copper"], gap))
        if i:
            parts.append(ring(f"{name}_balkenlicht{i}", z - 0.27, -0.3, 0.05, 0.03, M["nomai_glow"], gap))
    # the roof above the panes
    crown = [(wall_radius(prof, top) + 0.3, top)] + [(r + 0.3, z) for r, z in prof if z > top and r > 0.05] + [(0, prof[-1][1])]
    roof = solidify(_turned(lathe(name, crown, M["hull"], seg or 64, smooth=not seg), (0, 0, 0), 90 + side / 2), 0.6)
    parts.append(roof)
    parts.append(ring(f"{name}_traufe", top + 0.1, 0.45, 0.3, 0.2, M["hull"]))
    # inlaid lights along the foot of the wall
    parts.append(ring(f"{name}_fusslicht", 0.03, -1.15, 0.05, 0.03, M["nomai_glow"], width / 2 + 2))
    # the neck: a waisted collar along the arm, so the module grows out of the cannon
    L = MODUL_OUT + 3.0
    axis = Matrix.Translation((0, -L, -MODUL_FLOOR)) @ Matrix.Rotation(-math.pi / 2, 4, "X")
    r0 = P(270, -MODUL_FLOOR).length
    r0 = math.hypot(P(270, -MODUL_FLOOR).x, P(270, -MODUL_FLOOR).y)
    s1 = L - r0 + 0.5
    neck = lathe(name + "_hals", [(0, 0), (6.4, 0), (6.4, 0.6), (4.9, 1.3), (4.7, s1 * 0.5), (5.4, s1 - 1.8), (6.9, s1 - 0.7), (6.9, s1), (0, s1)], M["hull"], 48, smooth=False)
    neck.data.transform(axis)
    parts.append(neck)
    for k, (r, s) in enumerate(((6.45, 0.3), (4.85, 1.5), (4.8, s1 * 0.5), (5.5, s1 - 1.9), (6.95, s1 - 0.35))):
        b = torus(f"{name}_halsband{k}", r, 0.18, s, M["copper"], 64, 6)
        b.data.transform(axis)
        parts.append(b)
    for sx in (-1, 1):
        parts.append(tube(f"{name}_strebe{sx}", [Vector((sx * 2.6, -L + 0.8, 2.7)), Vector((sx * 4.2, -L + 3.5, -1.6)), Vector((sx * 4.4, -R - 2.0, -3.6)), Vector((sx * 3.4, -(R + 2.0) * 0.47, -4.2))], 0.45, M["copper"], res=8, bevel=3))
        parts.append(tube(f"{name}_strebe2{sx}", [Vector((sx * 4.2, -L + 2.2, 9.5)), Vector((sx * 6.0, -L + 4.5, 13.0)), P(270 + sx * 20, rows[2], 0.5)], 0.35, M["copper"], res=8, bevel=3))
    # the landing deck in front of the portal, with railings, two pylons and guide lights
    y0, y1, w = front - 0.2, R + 9.0, 7.0
    parts.append(eased(box(name + "_steg", (w, y1 - y0, 0.9), (0, (y0 + y1) / 2, -0.45), M["hull"]), 0.12))
    for sx in (-1, 1):
        parts.append(box(f"{name}_stegband{sx}", (0.12, y1 - R - 2.6, 0.05), (sx * (w / 2 - 0.3), (y1 + R + 2.4) / 2, 0.0), M["copper"]))
        parts += railing(f"{name}_gelaender{sx}", [Vector((sx * (w / 2 - 0.12), R + 2.5, 0)), Vector((sx * (w / 2 - 0.12), y1 - 0.3, 0))], M, h=1.15, spacing=1.6)
        parts += pillar(f"{name}_pylon{sx}", (sx * (w / 2 + 0.55), y1 - 0.2, -0.5), 5.0, 0.42, M, M["nomai_glow"])
        parts.append(eased(box(f"{name}_konsole{sx}", (1.7, 1.4, 0.5), (sx * (w / 2 + 0.35), y1 - 0.2, -0.7), M["hull"]), 0.08))
    for k in range(4):
        parts.append(flat_ring(f"{name}_stegring{k}", 0.24, 0.34, -0.02, 0.045, M["nomai_glow"], 20, at=(0, R + 3.0 + k * 1.5, 0)))
    parts.append(lathe(name + "_stegkiel", [(0, 0), (3.0, 0), (1.8, -1.6), (0.5, -3.8), (0, -4.2)], M["hull"], 24, at=(0, (R + y1) / 2 + 1.2, -0.88)))
    return parts


def dead_plant(name, p, M, rnd, h=3.4):
    """What is left of the air garden: a stone tub with dry earth and a withered little tree."""
    p = Vector(p)
    parts = [lathe(name, [(0, 0), (0.9, 0), (0.75, 0.15), (1.0, 0.7), (1.15, 0.8), (1.15, 0.92), (0.98, 0.92), (0.95, 0.76), (0, 0.8)], M["hull"], 20, at=p, smooth=False),
             torus(name + "_reif", 1.1, 0.05, 0.86, M["copper"], 28, 5, matrix=Matrix.Translation(p)),
             lathe(name + "_erde", [(0, 0.86), (0.5, 0.84), (0.96, 0.78)], M["dark"], 14, at=p)]

    def grow(q, d, length, r, depth):
        pts = [q]
        for _ in range(4):
            d = (d + Vector((rnd.uniform(-0.35, 0.35), rnd.uniform(-0.35, 0.35), rnd.uniform(-0.12, 0.2)))).normalized()
            pts.append(pts[-1] + d * length / 4)
        parts.append(tube(f"{name}_ast{len(parts)}", pts, r, M["wood"], res=2, bevel=2))
        if depth:
            for _ in range(rnd.randint(2, 3)):
                a = rnd.uniform(0, TAU)
                grow(pts[rnd.choice((2, 3, 4))], (d * 0.7 + Vector((math.cos(a), math.sin(a), 0.35)) * 0.8).normalized(), length * 0.6, r * 0.55, depth - 1)
    grow(p + Vector((0, 0, 0.75)), Vector((0, 0, 1)), h * 0.55, 0.11, 2)
    return parts

def modul_kontrolle(M):
    """The command hall. The main switch stands on the round pedestal in the middle."""
    import random
    rnd = random.Random(71)
    R = 22.0
    prof = smooth_profile([(R, 0.0), (R + 1.4, 4.5), (R + 1.2, 10.0), (R - 1.6, 16.0), (R - 8.4, 21.0), (5.0, 23.6), (0.0, 24.2)], 24)
    parts = glass_hall("kontrolle", R, prof, [1.1, 7.6, 14.0, 20.0], M, rnd, ribs=20)
    # the crown outside: a copper ring, a mast with vanes that look at the cannon
    parts.append(torus("krone", 9.0, 0.4, 22.6, M["copper"], 72, 8))
    parts += spire("mast", (0, 0, 23.8), 10.0, 1.1, M, rings=6)
    for k in range(6):
        parts.append(fin(f"kronenblatt{k}", [(8.4, 22.4), (10.0, 22.2), (11.4, 25.0), (10.9, 27.8), (10.1, 25.4), (8.8, 23.4)], 0.45, k * 60, M["hull"]))
        parts.append(sphere(f"kronenlicht{k}", 0.3, polar(10.92, k * 60, 28.0), M["nomai_glow"], scale=(1, 1, 1.5), seg=10, rings=6))
    # the switch pedestal: three steps, an inlaid ring of light, six kneeling claws
    parts.append(lathe("podest", [(0, 0), (3.4, 0), (3.4, 0.22), (2.9, 0.22), (2.9, 0.44), (2.4, 0.44), (2.4, 0.62), (0, 0.62)], M["hull"], 48, smooth=False))
    for r, z in ((3.42, 0.17), (2.92, 0.39), (2.42, 0.57)):
        parts.append(torus(f"podest_band{r}", r, 0.05, z, M["copper"], 72, 5))
    parts.append(flat_ring("podest_licht", 2.02, 2.12, 0.6, 0.05, M["ember"], 72))
    for k in range(6):
        parts += petal(f"podest_kralle{k}", [(3.2, 0.2), (3.5, 1.0), (3.35, 2.0), (2.8, 2.7)], [(2.65, 2.45), (3.05, 1.8), (3.15, 1.0), (2.8, 0.25)], 0.32, 30 + k * 60, M, edge=0.12)
    # the ceiling lamp over it: rings hanging from the crown
    def roof(r):      # just inside the shell above radius r
        return max(z1 - (z1 - z0) * (r - r1) / max(r0 - r1, 1e-6) for (r0, z0), (r1, z1) in zip(prof, prof[1:]) if r1 <= r <= r0) - 0.2
    for k, (r, z) in enumerate(((2.2, 13.0), (3.8, 15.0), (5.4, 17.0))):
        parts.append(torus(f"luester{k}", r, 0.2, z, M["copper"], 48, 6))
        parts.append(torus(f"luester_licht{k}", r, 0.07, z - 0.16, M["nomai_glow"], 48, 5))
        for j in range(4):
            a = j * 90 + k * 30
            parts.append(tube(f"luester_kette{k}_{j}", [polar(r, a, z), polar(r + 0.1, a, roof(r))], 0.05, M["copper"], res=1, bevel=1))
    # consoles along the panes with the view, the big one at the back, and an inner ring around the pedestal
    for k, (az, wd) in enumerate(((270, 40), (216, 24), (324, 24), (186, 18), (354, 18), (22, 14))):
        parts += console(f"pult{k}", R - 3.4, az, wd, M, rnd, kind=k)
        parts += stool(f"hocker{k}", polar(R - 5.0, az + (4 if k % 2 else -4)), M)
    for k, az in enumerate((225, 315, 45)):
        parts += console(f"innenpult{k}", 8.6, az, 42, M, rnd, kind=k + 3, free=True)
        parts += stool(f"innenhocker{k}", polar(7.0, az + 8), M)
    # low steps lead from the ring walk down to the pedestal
    parts.append(flat_ring("laufring", 10.45, 10.75, 0.01, 0.05, M["copper"], 96))
    parts.append(flat_ring("laufring_licht", 10.92, 11.0, 0.01, 0.05, M["nomai_glow"], 96))
    for k, az in enumerate((66, 114, 200, 340)):
        parts += dead_plant(f"kuebel{k}", polar(R - 3.0, az), M, rnd)
    # the model of the cannon above the main console: hull, rails, the three modules and the focus cannons
    c = polar(R - 2.4, 270, 5.6)
    axis = Matrix.Translation(c) @ Matrix.Rotation(math.pi / 2, 4, "Y") @ Matrix.Scale(1.5, 4)
    model = [lathe("km_rumpf", [(0, -2.0), (0.18, -1.7), (0.3, -0.6), (0.62, -0.35), (0.72, 0), (0.62, 0.35), (0.22, 0.6), (0, 0.62)], M["copper"], 24, at=(0, 0, 0)),
             cylinder("km_strahl", 0.04, 0.04, 0.5, 3.6, M["ember"], 8)]
    for k in range(3):
        model.append(tube(f"km_schiene{k}", [polar(0.32, k * 120, 0.4), polar(0.3, k * 120, 3.4), polar(0.12, k * 120, 4.0)], 0.05, M["copper"], res=4, bevel=2))
        model.append(sphere(f"km_modul{k}", 0.16, polar(1.05, k * 120 + 60, 0), M["nomai_glow"], seg=12, rings=8))
        model.append(tube(f"km_arm{k}", [polar(0.6, k * 120 + 60, 0), polar(1.0, k * 120 + 60, 0)], 0.04, M["copper"], res=1, bevel=1))
        model.append(sphere(f"km_fokus{k}", 0.13, polar(1.35, k * 120 + 20, 1.7), M["ember"], seg=12, rings=8))
    for k in range(3):      # spokes from the rails to the circle of the focus cannons
        model.append(tube(f"km_speiche{k}", [polar(0.28, k * 120, 1.7), polar(1.35, k * 120, 1.7)], 0.018, M["copper"], res=1, bevel=1))
    for k in range(5):
        model.append(torus(f"km_ring{k}", 0.42, 0.03, 0.9 + k * 0.5, M["copper"], 28, 5))
    model.append(torus("km_kreis", 1.35, 0.018, 1.7, M["ember"], 60, 4))
    for ob in model:
        ob.data.transform(axis)
    parts += model
    for s in (-1, 1):
        parts.append(tube(f"km_halter{s}", [c + Vector((s * 1.6, 0, 0.35)), c + Vector((s * 1.8, -1.2, 1.3)), polar(R + 0.9, 270 + s * 6, 8.6)], 0.06, M["copper"], res=5, bevel=2))
    # shelves at the closed wall, the pit
    parts += shelf("regal0", polar(R - 1.5, 249), 249, M, rnd, w=3.0) + shelf("regal1", polar(R - 1.5, 291), 291, M, rnd, w=3.0)
    parts += pool_pit("becken", polar(15.4, 152), M)
    parts += stone_stand("steinhalter", polar(15.4, 127), M)
    obj = join("Modul_Kontrolle", parts, uv_size=6.0)
    G = "kontrolle"
    anchor(G, "schalter", (0, 0, 0.62), face=(0, 10, 0))
    anchor(G, "computer", polar(14.4, 288), face=(0, 0, 0))
    anchor(G, "recorder", polar(14.4, 252), face=(0, 0, 0))
    anchor(G, "becken", polar(15.4, 152), face=(0, 0, 0))
    anchor(G, "stein", polar(15.4, 127, 1.0), face=(0, 0, 0))
    anchor(G, "licht0", (0, 0, 11.6))
    anchor(G, "licht1", polar(15.5, 270, 5.6))
    ANCHORS[G].update(radius=R, hoehe=23.0)
    return obj


def probe_parts(M, tag="s", opened=False):
    """The interstellar probe, 16.4 m long, nose along +z, origin in its middle. A slender spindle hull whose vents
    glow blue, a caged blue heart in the waist, three copper-rimmed sails folded around it, an antenna nose of
    shrinking rings and a cluster of three drive bells. Widest at the waist (2.85), so it fits the cradle's ring.
    opened: one sail is left out and the heart lies bare (the spare probe on the bench)."""
    parts = []
    # the aft hull and the fore hull with the gap of the heart between them
    aft = [(0, -6.0), (0.75, -6.0), (1.0, -5.6), (0.92, -5.2), (1.25, -4.2), (1.55, -2.9), (1.6, -1.9), (1.42, -1.35), (1.05, -1.2), (0, -1.2)]
    fore = [(0, 1.2), (1.05, 1.2), (1.42, 1.35), (1.55, 1.9), (1.42, 3.0), (1.05, 4.3), (0.62, 5.3), (0.42, 5.7), (0, 5.7)]
    parts.append(lathe(tag + "_heck", aft, M["hull"], 36))
    parts.append(lathe(tag + "_bug", fore, M["hull"], 36))
    prof = {"heck": aft[3:8], "bug": fore[2:7]}
    # vents: long blue lights sunk between copper lips, six on each half; spirals between them
    for half, pr in prof.items():
        for k in range(6):
            a = k * 60 + 30
            line = [polar(r + 0.015, a, z) for r, z in pr[1:-1]]
            parts.append(tube(f"{tag}_schlitz{half}{k}", line, 0.075, M["glow"], res=5, bevel=2))
            for s in (-1, 1):
                lip = [polar(r + 0.02, a + s * math.degrees(0.16 / r), z) for r, z in pr[1:-1]]
                parts.append(tube(f"{tag}_lippe{half}{k}{s}", lip, 0.05, M["copper"], res=5, bevel=2))
        for r, z in (pr[0], pr[-1]):
            parts.append(torus(f"{tag}_reif{half}{z}", r + 0.04, 0.09, z, M["copper"], 40, 6))
    # the heart: a blue sphere in rings, eight pillars across the gap
    parts.append(sphere(tag + "_herz", 0.82, (0, 0, 0), M["glow"], seg=28, rings=16))
    for k, (R, tilt) in enumerate(((1.0, 0.5), (1.12, -0.6))):
        parts.append(torus(f"{tag}_herzring{k}", R, 0.05, 0, M["copper"], 48, 6, matrix=Matrix.Rotation(k * 1.1, 4, "Z") @ Matrix.Rotation(tilt, 4, "X")))
    parts.append(tube(tag + "_achse", [Vector((0, 0, -1.3)), Vector((0, 0, 1.3))], 0.07, M["copper"], res=1, bevel=2))
    for k, (R, tilt) in enumerate(((1.0, 0.5), (1.12, -0.6))):
        for s in (-1, 1):
            parts.append(tube(f"{tag}_zapfen{k}{s}", [polar(s * 0.7, math.degrees(k * 1.1)), polar(s * (R + 0.03), math.degrees(k * 1.1))], 0.05, M["copper"], res=1, bevel=2))
    for z in (-1.28, 1.28):
        parts.append(torus(f"{tag}_kragen{z}", 1.46, 0.13, z, M["copper"], 48, 8))
        parts.append(torus(f"{tag}_kragenlicht{z}", 1.2, 0.05, z * 0.9, M["glow"], 48, 6))
    for k in range(8):
        a = k * 45
        parts.append(tube(f"{tag}_stab{k}", [polar(1.36, a, -1.3), polar(1.52, a, 0), polar(1.36, a, 1.3)], 0.06, M["copper"], res=5, bevel=2))
    # the sails: three curved shells of 84 degrees, copper rims, blue ribs on the outside, on struts
    sail = [(1.75, -5.2), (2.3, -3.6), (2.68, -1.6), (2.72, 0.4), (2.42, 2.6), (1.8, 4.6), (1.2, 6.0)]
    rows = smooth_profile(sail, 24)
    for k in range(3):
        if opened and k == 0:
            continue
        mid = k * 120.0 + 90
        half_w = lambda t: 41.0 * math.sin(math.pi * min(1.0, 0.16 + 0.84 * t) * 0.93) ** 0.6   # a leaf: pointed fore, narrow aft  # noqa: E731
        n, m = len(rows), 12
        bm = bmesh.new()
        grid = [[bm.verts.new(polar(r, mid + half_w(1 - i / (n - 1)) * (2 * j / m - 1), z)) for j in range(m + 1)] for i, (r, z) in enumerate(rows)]
        for i in range(n - 1):
            for j in range(m):
                bm.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        parts.append(solidify(link(f"{tag}_segel{k}", bm, M["hull"]), 0.09))
        rim = [polar(r, mid - half_w(1 - i / (n - 1)), z) for i, (r, z) in enumerate(rows)] + [polar(r, mid + half_w(1 - i / (n - 1)), z) for i, (r, z) in reversed(list(enumerate(rows)))]
        parts.append(tube(f"{tag}_segelrand{k}", rim + [rim[0]], 0.075, M["copper"], res=2, bevel=2))
        for s in (-0.5, 0, 0.5):
            rib = [polar(r + 0.05, mid + s * half_w(1 - i / (n - 1)), z) for i, (r, z) in enumerate(rows) if (2 if s == 0 else 5) <= i <= n - (2 if s == 0 else 7)]
            parts.append(tube(f"{tag}_ader{k}{s}", rib, 0.045 if s == 0 else 0.03, M["glow"], res=2, bevel=2))
        if tag == "kransegel":      # it hangs open in the shed: ribs, stringers and light veins on its inner side
            for s in (-0.62, -0.31, 0, 0.31, 0.62):
                line = [polar(r - 0.12, mid + s * half_w(1 - i / (n - 1)), z) for i, (r, z) in enumerate(rows) if (1 if s == 0 else 4) <= i <= n - (2 if s == 0 else 6)]
                parts.append(tube(f"{tag}_segel{k}_holm{s}", line, 0.07 if s == 0 else 0.045, M["copper"], res=2, bevel=2))
            for i in range(3, n - 2, 3):
                r, z = rows[i]
                w = half_w(1 - i / (n - 1)) * 0.97
                parts.append(tube(f"{tag}_segel{k}_spant{i}", [polar(r - 0.10, mid + w * t / 6, z) for t in range(-6, 7)], 0.05, M["copper"], res=1, bevel=2))
                parts.append(sphere(f"{tag}_segel{k}_niete{i}", 0.12, polar(r - 0.14, mid, z), M["glow" if i % 2 else "copper"], seg=10, rings=6))
        F = frame_at(polar(2.74, mid + 10, 0.9), polar(1, mid + 10))
        parts.append(nomai_spiral(f"{tag}_segelspirale{k}", F, 0.27, M["copper"], y=0.05, radius=0.026))
        F = frame_at(polar(2.74, mid - 10, -1.2), polar(1, mid - 10))
        parts.append(nomai_spiral(f"{tag}_segelspirale2{k}", F, 0.27, M["copper"], y=0.05, radius=0.026))
        for z0, r0, z1, r1 in ((-3.2, 1.45, -2.6, 2.42), (2.4, 1.45, 2.0, 2.45)):
            for da in (-14, 14):
                parts.append(tube(f"{tag}_strebe{k}{z0}{da}", [polar(r0, mid + da * 0.6, z0), polar((r0 + r1) / 2, mid + da * 0.8, (z0 + z1) / 2 - 0.12), polar(r1, mid + da, z1)], 0.07, M["copper"], res=4, bevel=2))
        parts.append(sphere(f"{tag}_segelspitze{k}", 0.13, polar(1.22, mid, 6.08), M["glow"], scale=(1, 1, 1.5), seg=10, rings=6))
    # the nose: an antenna of shrinking rings around a needle, whiskers with lights
    parts.append(lathe(tag + "_nadel", [(0, 5.6), (0.36, 5.6), (0.2, 6.1), (0.12, 7.0), (0.16, 7.2), (0.05, 7.9), (0, 8.2)], M["copper"], 16))
    for k, (r, z) in enumerate(((0.62, 6.15), (0.48, 6.6), (0.36, 7.0), (0.25, 7.35))):
        parts.append(torus(f"{tag}_antenne{k}", r, 0.045, z, M["copper"], 32, 6))
        parts.append(torus(f"{tag}_antennenlicht{k}", r - 0.055, 0.022, z, M["glow"], 32, 4))
        for j in range(3):
            parts.append(tube(f"{tag}_speiche{k}{j}", [polar(0.1, j * 120 + k * 60, z), polar(r, j * 120 + k * 60, z)], 0.025, M["copper"], res=1, bevel=1))
    # the drive: three bells and their blue fire, an outer ring on fins
    for k in range(3):
        a = k * 120 + 30
        c = polar(0.62, a, -6.0)
        parts.append(lathe(f"{tag}_duese{k}", [(0.2, 0.15), (0.3, -0.1), (0.24, -0.4), (0.42, -1.0), (0.55, -1.35), (0.47, -1.35), (0.33, -0.95), (0.12, -0.5), (0.1, 0.15)], M["copper"], 24, at=c, closed=True))
        parts.append(sphere(f"{tag}_duesenlicht{k}", 0.3, c + Vector((0, 0, -0.98)), M["glow"], scale=(1, 1, 0.5), seg=16, rings=8))
        parts.append(torus(f"{tag}_duesenring{k}", 0.29, 0.04, 0, M["glow"], 24, 5, matrix=Matrix.Translation(c + Vector((0, 0, -0.38)))))
        parts.append(fin(f"{tag}_flosse{k}", [(1.1, -4.6), (1.95, -5.7), (2.45, -7.4), (2.1, -7.0), (1.5, -6.2), (0.9, -5.7)], 0.12, a + 60, M["hull"]))
        parts.append(tube(f"{tag}_flossenkante{k}", [polar(1.1, a + 60, -4.58), polar(1.97, a + 60, -5.68), polar(2.47, a + 60, -7.42)], 0.07, M["copper"], res=6, bevel=2))
        parts.append(sphere(f"{tag}_flossenlicht{k}", 0.12, polar(2.48, a + 60, -7.5), M["glow"], scale=(1, 1, 1.6), seg=10, rings=6))
    parts.append(torus(tag + "_heckring", 1.93, 0.09, -5.72, M["copper"], 56, 6))
    parts.append(torus(tag + "_hecklicht", 1.93, 0.035, -5.84, M["glow"], 56, 4))
    return parts


PROBE_SCALE = 4.0         # the model has the size of the game's Nomai probe; New Horizons and the endings scale it


def sonde(M):
    obj = join("Sonde", probe_parts(M), uv_size=3.0)
    obj.data.transform(Matrix.Scale(1 / PROBE_SCALE, 4))
    return obj


def modul_start(M):
    """The launch shed: the assembly cradle with the spare probe under a crane, benches, racks of probe parts."""
    import random
    rnd = random.Random(72)
    R = 23.0
    prof = [(R, 0.0), (R + 0.5, 1.2), (R + 0.5, 8.0), (R - 0.2, 14.0), (R - 5.4, 19.0), (R - 11.0, 22.0), (7.4, 22.6), (7.4, 26.0), (5.8, 27.6), (0, 28.2)]
    parts = glass_hall("start", R, prof, [1.1, 8.0, 14.0, 19.0], M, rnd, ribs=24, seg=8, solid=24.0, broken=4)
    apo = math.cos(math.pi / 8)
    for k in range(8):   # corner pilasters outside with lights, cornice brackets
        a = 90 + 22.5 + k * 45
        parts.append(tube(f"eckpfeiler{k}", [polar(R + 1.0, a, 0), polar(R + 1.5, a, 1.2), polar(R + 1.5, a, 8.0), polar(R + 0.8, a, 14.0), polar(R - 4.6, a, 19.4)], 0.42, M["copper"], res=2, bevel=3))
        parts.append(fin(f"eckfluegel{k}", [(R + 1.2, 9.6), (R + 3.6, 12.4), (R + 4.4, 16.4), (R + 2.4, 15.0), (R + 0.3, 14.0)], 0.5, a, M["hull"]))
        parts.append(sphere(f"ecklicht{k}", 0.22, polar(R + 4.42, a, 16.7), M["nomai_glow"], scale=(1, 1, 1.5), seg=10, rings=6))
    # the assembly cradle: a stepped dais, three ribs that hold the probe upright, the probe's hull half open
    cradle = len(parts)
    parts.append(lathe("wiege", [(0, 0), (3.4, 0), (3.4, 0.3), (2.95, 0.3), (2.95, 0.55), (1.6, 0.55), (1.2, 1.0), (1.6, 1.5), (1.45, 1.6), (0, 1.6)], M["hull"], 48, smooth=False))
    for r, z in ((3.42, 0.22), (2.97, 0.48), (1.25, 1.02), (1.6, 1.52)):
        parts.append(torus(f"wiege_band{r}{z}", r, 0.06, z, M["copper"], 64, 5))
    parts.append(flat_ring("wiege_licht", 2.4, 2.52, 0.54, 0.05, M["ember"], 64))
    spare = probe_parts(M, "ersatz", opened=True)
    fit = Matrix.Translation((0, 0, 4.75)) @ Matrix.Rotation(math.radians(-8), 4, "Z") @ Matrix.Scale(0.4, 4)
    for ob in spare:
        ob.data.transform(fit)
    parts += spare
    for k in range(3):
        a = k * 120 + 210
        parts.append(tube(f"wiege_arm{k}", [polar(3.15, a, 0.3), polar(3.05, a, 2.4), polar(2.1, a, 4.4), polar(0.62, a, 4.24)], 0.13, M["copper"], res=8, bevel=3))
        parts.append(sphere(f"wiege_gelenk{k}", 0.26, polar(3.05, a, 2.4), M["hull"], seg=12, rings=8))
    for ob in parts[cradle:]:
        ob.data.transform(Matrix.Scale(1.6, 4))
    # the crane: a rail ring under the roof, a trolley and the second hull half hanging from it
    parts.append(torus("kran_ring", 11.4, 0.34, 16.4, M["copper"], 72, 8))
    parts.append(torus("kran_ring2", 10.4, 0.2, 16.4, M["hull"], 72, 6))
    for k in range(8):
        a = 90 + 22.5 + k * 45
        parts.append(tube(f"kran_halter{k}", [polar(11.5, a, 16.5), polar(14.2, a, 17.8), polar(16.4, a, 19.2)], 0.2, M["copper"], res=5, bevel=2))
    t = polar(10.9, 200, 16.1)
    parts.append(eased(box("kran_katze", (2.4, 1.8, 0.8), t, M["hull"], (0, 0, math.radians(200))), 0.08))
    parts.append(tube("kran_seil", [t, t - Vector((0, 0, 6.6))], 0.04, M["copper"], res=1, bevel=1))
    # the missing sail hangs from the crane
    leaf = [ob for ob in probe_parts(M, "kransegel") if any(w in ob.name for w in ("segel1", "segelrand1", "ader1", "segelspirale1", "segelspirale21", "segelspitze1"))]
    for ob in [o for o in bpy.data.objects if o.name.startswith("kransegel") and o not in leaf]:
        bpy.data.objects.remove(ob, do_unlink=True)
    swing = Matrix.Translation(t - Vector((0, 0, 12.2))) @ Matrix.Rotation(math.radians(35), 4, "Z") @ Matrix.Rotation(0.06, 4, "X") @ Matrix.Scale(0.64, 4) @ Matrix.Translation(-polar(1.22, 210))
    for ob in leaf:
        ob.data.transform(swing)
    parts += leaf
    for k in range(3):
        parts.append(tube(f"kran_gurt{k}", [t - Vector((0, 0, 6.5)), swing @ polar((1.24, 1.42, 1.42)[k], 210 + (0, -8, 8)[k], (6.0, 5.5, 5.5)[k])], 0.03, M["copper"], res=1, bevel=1))
    # the launch rail through the roof: three guides from the cradle up into the lantern
    for k in range(3):
        a = k * 120 + 30
        parts.append(tube(f"fuehrung{k}", [polar(3.6, a, 0.85), polar(3.7, a, 12.0), polar(3.4, a, 21.0), polar(2.6, a, 27.2)], 0.16, M["copper"], res=6, bevel=2))
        for j in range(9):
            parts.append(sphere(f"fuehrung_licht{k}_{j}", 0.13, polar(3.45, a, 11.0 + j * 1.2), M["ember"], seg=8, rings=6))
    # work benches and racks of nose cones, fins and coils
    for k, (az, wd) in enumerate(((270, 32), (225, 22), (180, 20), (0, 20))):
        parts += console(f"pult{k}", R * apo - 3.3, az, wd, M, rnd, kind=k + 1)
        parts += stool(f"hocker{k}", polar(R * apo - 4.8, az - 5), M)
    # a second spare sail on trestles, crates with coils, the dead garden
    for k, (r, az) in enumerate(((15.6, 38), (16.4, 46), (15.2, 52))):
        q = polar(r, az)
        parts.append(eased(box(f"kiste{k}", (1.5, 1.1, 0.95 + 0.2 * k), q + Vector((0, 0, 0.5 + 0.1 * k)), M["hull"], (0, 0, 0.5 + k)), 0.06))
        parts.append(torus(f"kiste_spule{k}", 0.4, 0.09, 1.08 + 0.2 * k, M["copper"], 24, 6, matrix=Matrix.Translation(q)))
    for k, az in enumerate((72, 108, 202, 338)):
        parts += dead_plant(f"kuebel{k}", polar(R * apo - 3.0, az), M, rnd)
    F = frame_at(polar(R * apo - 2.6, 315), -polar(1, 315))
    parts.append(eased(box("gestell", (5.0, 1.3, 0.35), F @ Vector((0, 0, 0.35)), M["hull"], (0, 0, math.radians(315 + 90))), 0.06))
    for s in (-1, 0, 1):
        q = F @ Vector((s * 1.6, 0, 0.52))
        parts.append(lathe(f"ersatznase{s}", [(0, 0), (0.62, 0), (0.6, 0.35), (0.4, 1.1), (0.15, 1.7), (0, 1.8)], M["copper"], 24, at=q))
        parts.append(torus(f"ersatznase_ring{s}", 0.62, 0.05, 0.05, M["hull"], 28, 5, matrix=Matrix.Translation(q)))
    for s in (-1, 1):
        parts.append(tube(f"gestell_bogen{s}", [F @ Vector((s * 2.4, -0.5, 0.3)), F @ Vector((s * 2.4, -0.5, 2.8)), F @ Vector((0, -0.5, 3.4))], 0.08, M["copper"], res=8, bevel=2))
    for x in (-2.2, -0.75, 0.75, 2.2):
        for y in (-0.45, 0.45):
            parts.append(cylinder(f"gestell_fuss{x}{y}", 0.13, 0.09, -0.02, 0.22, M["copper"], 10, at=F @ Vector((x, y, 0))))
    parts.append(tube("gestell_stange", [F @ Vector((-2.36, -0.5, 2.95)), F @ Vector((2.36, -0.5, 2.95))], 0.045, M["copper"], res=1, bevel=2))
    for k in range(5):
        G = F @ Matrix.Translation((-1.6 + k * 0.8, -0.5, 2.68)) @ Matrix.Rotation(math.pi / 2, 4, "X")
        parts.append(torus(f"spule{k}", 0.28, 0.05, 0, M["copper" if k % 2 else "hull"], 24, 6, matrix=G))
    parts += shelf("regal0", polar(R * apo - 1.7, 252), 252, M, rnd, w=2.8) + shelf("regal1", polar(R * apo - 1.7, 288), 288, M, rnd, w=2.8)
    parts += pool_pit("becken", polar(14.2, 150), M)
    parts += stone_stand("steinhalter", polar(14.6, 126), M)
    obj = join("Modul_Start", parts, uv_size=6.0)
    G = "start"
    anchor(G, "computer", polar(12.6, 284), face=(0, 0, 0))
    anchor(G, "recorder", polar(12.6, 256), face=(0, 0, 0))
    anchor(G, "becken", polar(14.2, 150), face=(0, 0, 0))
    anchor(G, "stein", polar(14.6, 126, 1.0), face=(0, 0, 0))
    anchor(G, "licht0", (0, 6.0, 12.0))
    anchor(G, "licht1", polar(14.5, 280, 6.0))
    ANCHORS[G].update(radius=R * apo, hoehe=22.0)
    return obj


def modul_navigation(M):
    """The observatory: the star basin in the middle, a ring gallery with instruments, a slit in the ribbed dome."""
    import random
    rnd = random.Random(73)
    R = 21.5
    prof = smooth_profile([(R, 0.0), (R + 0.6, 4.0), (R + 0.5, 9.0), (R - 0.4, 14.0), (R - 3.0, 19.0), (R - 8.0, 24.0), (5.0, 27.6), (0.0, 28.4)], 28)
    parts = glass_hall("navi", R, prof, [1.1, 8.4, 14.6, 20.4, 25.4], M, rnd, ribs=20)
    parts += spire("spitze", (0, 0, 28.0), 7.0, 0.9, M, rings=4)
    # an armillary ring standing around the dome
    for k, (rr, tilt) in enumerate(((R + 3.2, 0.42), (R + 4.2, -0.35))):
        rot = Matrix.Translation((0, 0, 14.6)) @ Matrix.Rotation(k * 1.3, 4, "Z") @ Matrix.Rotation(tilt, 4, "X")
        band = lathe(f"armill{k}", [(rr - 0.24, -0.45), (rr + 0.24, -0.45), (rr + 0.24, 0.45), (rr - 0.24, 0.45)], M["hull" if k else "copper"], 120, closed=True, smooth=False)
        band.data.transform(rot)
        parts.append(band)
        for j in range(12):
            parts.append(sphere(f"armill_licht{k}_{j}", 0.26, rot @ polar(rr + 0.27, j * 30), M["nomai_glow"], seg=8, rings=6))
        # brackets where the ring passes the beams of the hall
        for z in (8.4, 14.6, 20.4):
            t0 = math.degrees(math.asin((z - 14.6) / (rr * math.sin(tilt))))
            for t in (t0, 180 - t0):
                end = rot @ polar(rr, t)
                az = math.degrees(math.atan2(end.y, end.x))
                parts.append(tube(f"armill_halter{k}_{z}_{t > 90}", [polar(wall_radius(prof, z) - 0.05, az, z), end], 0.2, M["copper"], res=1, bevel=2))
                parts.append(sphere(f"armill_schelle{k}_{z}_{t > 90}", 0.5, end, M["copper"], seg=12, rings=8))
    # the star basin: a rimmed bowl on a stepped foot; the hologram (sternkarte) floats above it
    basin = len(parts)
    parts.append(lathe("sternbecken", [(0, 0), (3.2, 0), (3.2, 0.2), (2.75, 0.2), (2.75, 0.4), (1.5, 0.5), (1.3, 0.8), (2.0, 1.15), (3.0, 1.4), (3.1, 1.52), (2.9, 1.52), (1.8, 1.24), (0, 1.12)], M["hull"], 64, smooth=False))
    for r, z in ((3.22, 0.14), (2.77, 0.34), (3.08, 1.5), (1.34, 0.82)):
        parts.append(torus(f"becken_band{z}", r, 0.055, z, M["copper"], 72, 5))
    parts.append(torus("becken_licht", 2.35, 0.045, 1.42, M["nomai_glow"], 72, 5))
    for k in range(24):   # degree marks on the rim
        parts.append(box(f"becken_grad{k}", (0.3 if k % 6 else 0.5, 0.05, 0.05), polar(2.72, k * 15, 1.5), M["copper" if k % 6 else "nomai_glow"], (0, -0.3, math.radians(k * 15))))
    for ob in parts[basin:]:
        ob.data.transform(Matrix.Diagonal((1.7, 1.7, 1.0, 1.0)))
    # the gallery: a ring walk half way up on pillars, open towards the slit, with a ramp up along the wall
    g_in, g_out, gz = R - 4.6, R - 0.72, 8.1
    a0, a1 = 128.0, 412.0
    n = 96

    def sector(tag, prof_, b0, b1, z_of, mat, count=n):
        bm = bmesh.new()
        rr = [[bm.verts.new(polar(r, b0 + (b1 - b0) * i / count, z_of(i / count) + dz)) for r, dz in prof_] for i in range(count + 1)]
        for A, B in zip(rr, rr[1:]):
            for j in range(len(prof_)):
                q = (j + 1) % len(prof_)
                bm.faces.new((A[j], B[j], B[q], A[q]))
        bm.faces.new(rr[0])
        bm.faces.new(list(reversed(rr[-1])))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        parts.append(link(tag, bm, M[mat], smooth=False))
    walk = [(g_in, 0), (g_out, 0), (g_out, -0.35), (g_in + 0.3, -0.35), (g_in, -0.2)]
    ramp_a = 58.0                                                  # the ramp covers this many degrees
    sector("galerie", walk, a0 + ramp_a, a1 - 14, lambda t: gz, "hull")
    sector("rampe", walk, a0, a0 + ramp_a, lambda t: 0.02 + (gz - 0.02) * t, "hull", 36)
    zed = lambda a: gz if a >= a0 + ramp_a else 0.02 + (gz - 0.02) * (a - a0) / ramp_a  # noqa: E731
    edge = [polar(g_in + 0.12, a0 + 3 + (a1 - 14 - a0 - 3) * i / 90, zed(a0 + 3 + (a1 - 14 - a0 - 3) * i / 90)) for i in range(91)]
    parts += railing("galerie_gelaender", edge, M, h=1.1, spacing=1.5)
    parts.append(tube("galerie_rand", [p - Vector((0, 0, 0.1)) for p in edge], 0.07, M["copper"], res=1, bevel=2))
    parts.append(tube("galerie_licht", [p - Vector((0, 0, 0.36)) + Vector((p.x, p.y, 0)).normalized() * 0.4 for p in edge], 0.04, M["nomai_glow"], res=1, bevel=1))
    for k in range(9):
        a = a0 + ramp_a + 3 + k * 26
        parts += pillar(f"galerie_pfeiler{k}", polar(g_in + 0.5, a), gz - 0.6, 0.3, M)[:3]
    # the telescope on the gallery's floor below the slit: a long tube on a fork
    foot = polar(g_in + 1.7, 225, gz)
    aim = (Vector((-18, R + 10.0, 40.0)) - (foot + Vector((0, 0, 2.2)))).normalized()
    T = Matrix.Translation(foot + Vector((0, 0, 2.2))) @ aim.to_track_quat("Z", "Y").to_matrix().to_4x4()
    tele = lathe("fernrohr", [(0, -1.7), (0.2, -1.7), (0.24, -1.3), (0.16, -1.2), (0.3, -0.9), (0.3, 0.6), (0.42, 0.8), (0.42, 2.6), (0.56, 2.8), (0.56, 3.2), (0.4, 3.2), (0.4, 2.9), (0, 2.9)], M["hull"], 28, smooth=False)
    tele.data.transform(T)
    parts.append(tele)
    for k, (r, z) in enumerate(((0.32, -0.2), (0.32, 0.4), (0.44, 1.2), (0.44, 2.2), (0.57, 3.0))):
        b = torus(f"fernrohr_band{k}", r, 0.05, z, M["copper"], 28, 5)
        b.data.transform(T)
        parts.append(b)
    lens = cylinder("fernrohr_linse", 0.4, 0.4, 2.95, 3.0, M["nomai_glow"], 24)
    lens.data.transform(T)
    parts.append(lens)
    parts.append(lathe("fernrohr_fuss", [(0, 0), (0.7, 0), (0.7, 0.12), (0.3, 0.3), (0.2, 1.0), (0.3, 1.3), (0, 1.35)], M["hull"], 20, at=foot))
    side = aim.cross(Vector((0, 0, 1))).normalized()
    for s in (-1, 1):
        parts.append(tube(f"fernrohr_gabel{s}", [foot + Vector((0, 0, 1.2)), foot + side * s * 0.5 + Vector((0, 0, 1.5)), foot + side * s * 0.42 + Vector((0, 0, 2.2))], 0.07, M["copper"], res=5, bevel=2))
    # ground floor: desk with charts, shelves under the gallery, lamps, the pit
    for k, (az, wd) in enumerate(((270, 30), (306, 20), (342, 18))):
        parts += console(f"pult{k}", R - 6.2, az, wd, M, rnd, kind=k + 2, free=True)
        parts += stool(f"hocker{k}", polar(R - 7.8, az + 3), M)
    parts += shelf("regal0", polar(R - 1.5, 248), 248, M, rnd, w=3.0) + shelf("regal1", polar(R - 1.5, 292), 292, M, rnd, w=3.0)
    for k, az in enumerate((66, 114, 216)):
        parts += dead_plant(f"kuebel{k}", polar(R - (3.0 if az < 128 else 6.6), az), M, rnd)
    parts += pool_pit("becken", polar(11.9, 24), M)
    parts += stone_stand("steinhalter", polar(12.6, 52), M)
    obj = join("Modul_Navigation", parts, uv_size=6.0)
    G = "navigation"
    anchor(G, "karte", (0, 0, 5.2))
    anchor(G, "computer", polar(9.6, 284), face=(0, 0, 0))
    anchor(G, "recorder", polar(g_in + 1.9, 262, gz), face=(0, 0, gz))
    anchor(G, "becken", polar(11.9, 24), face=(0, 0, 0))
    anchor(G, "stein", polar(12.6, 52, 1.0), face=(0, 0, 0))
    anchor(G, "licht0", (0, 0, 14.5))
    anchor(G, "licht1", polar(12.0, 270, 5.5))
    ANCHORS[G].update(radius=R, hoehe=27.0)
    return obj
