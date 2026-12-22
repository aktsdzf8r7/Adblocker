# -*- coding: utf-8 -*-
"""
The three walkable side modules of the ISAE, exec'd into the globals of tools/isae_models.py (after nomai_kit.py).

  Kontrollmodul     a round command hall: ring of consoles, the pedestal of the main switch, a model of the cannon
  Startmodul        a long launch shed on eight sides: the assembly cradle with the spare probe, crane, tool benches
  Navigationsmodul  an observatory: tall ribbed dome with a slit, star basin, ring gallery with instruments

Frame of a module: origin = centre of its floor, Blender +y = away from the cannon (the entrance with its landing deck),
-y = the arm the module sits on. Every module has a sunken pit for a projection pool; the pool itself is the game's
own (New Horizons puts it on the anchor "becken"), its surround, the stone's stand and all furniture are modelled here.
"""
MODUL_FLOOR = -5.0        # the floor lies this far below the axis of the arm
MODUL_OUT = 20.0          # distance of a module's centre from the end of its arm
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


def console(name, r, az, width, M, rnd, z=0.0, kind=0):
    """A curved Nomai console against the wall: stepped foot, slanted desk with an orb track, glyph plates, a raised
    back with a screen of light rings. r = radius of its front edge, width in degrees; it faces the centre."""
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


def modul_kontrolle(M):
    """The command hall. The main switch stands on the round pedestal in the middle."""
    import random
    rnd = random.Random(71)
    R = 13.0
    prof = smooth_profile([(R, 0.0), (R + 0.9, 3.0), (R + 0.7, 6.2), (R - 1.4, 9.4), (R - 5.6, 12.0), (3.0, 13.2), (0.0, 13.5)], 18)
    win = [90 + s * a for a in (45, 75, 105) for s in (-1, 1)]
    parts = hall("kontrolle", R, prof, M, 48, win, 24)
    # the crown outside: a copper ring, a mast with vanes that look at the cannon
    parts.append(torus("krone", 5.3, 0.3, 12.35, M["copper"], 72, 8))
    parts += spire("mast", (0, 0, 13.2), 7.0, 0.8, M, rings=5)
    for k in range(6):
        parts.append(fin(f"kronenblatt{k}", [(4.9, 12.4), (6.0, 12.3), (6.9, 14.2), (6.6, 16.0), (6.1, 14.4), (5.3, 13.0)], 0.3, k * 60, M["hull"]))
        parts.append(sphere(f"kronenlicht{k}", 0.2, polar(6.62, k * 60, 16.1), M["nomai_glow"], scale=(1, 1, 1.5), seg=10, rings=6))
    # the switch pedestal: three steps, an inlaid ring of light, six kneeling claws
    parts.append(lathe("podest", [(0, 0), (3.4, 0), (3.4, 0.22), (2.9, 0.22), (2.9, 0.44), (2.4, 0.44), (2.4, 0.62), (0, 0.62)], M["hull"], 48, smooth=False))
    for r, z in ((3.42, 0.17), (2.92, 0.39), (2.42, 0.57)):
        parts.append(torus(f"podest_band{r}", r, 0.05, z, M["copper"], 72, 5))
    parts.append(flat_ring("podest_licht", 2.02, 2.12, 0.6, 0.05, M["ember"], 72))
    for k in range(6):
        parts += petal(f"podest_kralle{k}", [(3.2, 0.2), (3.5, 1.0), (3.35, 2.0), (2.8, 2.7)], [(2.65, 2.45), (3.05, 1.8), (3.15, 1.0), (2.8, 0.25)], 0.32, 30 + k * 60, M, edge=0.12)
    # the ceiling lamp over it: rings hanging from the crown
    for k, (r, z) in enumerate(((1.4, 9.4), (2.3, 10.2), (3.2, 11.0))):
        parts.append(torus(f"luester{k}", r, 0.13, z, M["copper"], 48, 6))
        parts.append(torus(f"luester_licht{k}", r, 0.07, z - 0.16, M["nomai_glow"], 48, 5))
        for j in range(4):
            a = j * 90 + k * 30
            parts.append(tube(f"luester_kette{k}_{j}", [polar(r, a, z), polar(r + 0.1, a, 12.35)], 0.035, M["copper"], res=1, bevel=1))
    # consoles between the windows, the big one at the back
    for k, (az, wd) in enumerate(((270, 44), (222, 26), (318, 26), (187, 20), (353, 20))):
        parts += console(f"pult{k}", R - 2.65, az, wd, M, rnd, kind=k)
    for k, (r, az) in enumerate(((8.6, 262), (8.7, 279), (8.6, 222), (8.6, 318))):
        parts += stool(f"hocker{k}", polar(r, az), M)
    # the model of the cannon above the main console: hull, rails, the three modules and the focus cannons
    c = polar(R - 1.35, 270, 5.6)
    axis = Matrix.Translation(c) @ Matrix.Rotation(math.pi / 2, 4, "Y")
    model = [lathe("km_rumpf", [(0, -2.0), (0.18, -1.7), (0.3, -0.6), (0.62, -0.35), (0.72, 0), (0.62, 0.35), (0.22, 0.6), (0, 0.62)], M["copper"], 24, at=(0, 0, 0)),
             cylinder("km_strahl", 0.04, 0.04, 0.5, 3.6, M["ember"], 8)]
    for k in range(3):
        model.append(tube(f"km_schiene{k}", [polar(0.32, k * 120, 0.4), polar(0.3, k * 120, 3.4), polar(0.12, k * 120, 4.0)], 0.05, M["copper"], res=4, bevel=2))
        model.append(sphere(f"km_modul{k}", 0.16, polar(1.05, k * 120 + 60, 0), M["nomai_glow"], seg=12, rings=8))
        model.append(tube(f"km_arm{k}", [polar(0.6, k * 120 + 60, 0), polar(1.0, k * 120 + 60, 0)], 0.04, M["copper"], res=1, bevel=1))
        model.append(sphere(f"km_fokus{k}", 0.13, polar(1.35, k * 120 + 20, 1.7), M["ember"], seg=12, rings=8))
    for k in range(5):
        model.append(torus(f"km_ring{k}", 0.42, 0.03, 0.9 + k * 0.5, M["copper"], 28, 5))
    model.append(torus("km_kreis", 1.35, 0.018, 1.7, M["ember"], 60, 4))
    for ob in model:
        ob.data.transform(axis)
    parts += model
    for s in (-1, 1):
        parts.append(tube(f"km_halter{s}", [c + Vector((s * 1.1, 0, 0.25)), c + Vector((s * 1.2, -0.7, 0.9)), polar(R + 0.0, 270 + s * 6, 6.9)], 0.06, M["copper"], res=5, bevel=2))
    # lamps, shelves, the pit
    for k, az in enumerate((62, 118, 160, 20, 240, 300)):
        parts += bracket(f"leuchter{k}", polar(R + 0.1, az, 4.2), az + 180, M)
    parts += shelf("regal0", polar(R - 1.05, 32), 32, M, rnd, w=2.0)
    parts += pool_pit("becken", polar(7.95, 152), M)
    parts += stone_stand("steinhalter", polar(10.6, 118), M)
    obj = join("Modul_Kontrolle", parts, uv_size=6.0)
    G = "kontrolle"
    anchor(G, "schalter", (0, 0, 0.62), face=(0, 10, 0))
    anchor(G, "computer", polar(6.4, 300), face=(0, 0, 0))
    anchor(G, "recorder", polar(6.4, 240), face=(0, 0, 0))
    anchor(G, "becken", polar(7.95, 152), face=(0, 0, 0))
    anchor(G, "stein", polar(10.6, 118, 1.0), face=(0, 0, 0))
    anchor(G, "licht0", (0, 0, 8.6))
    anchor(G, "licht1", polar(9.5, 270, 4.6))
    ANCHORS[G].update(radius=R, hoehe=13.0)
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
    R = 13.6
    prof = [(R, 0.0), (R + 0.3, 1.2), (R + 0.3, 7.2), (R - 0.5, 8.4), (R - 4.0, 11.4), (R - 7.6, 13.0), (4.6, 13.2), (4.6, 15.4), (3.6, 16.4), (0, 16.8)]
    win = [90 + s * 45 for s in (-1, 1)] + [90 + s * 90 for s in (-1, 1)]
    parts = hall("start", R, prof, M, 8, win, 16, smooth=False, wh=(2.0, 4.2), wz=1.7)
    apo = math.cos(math.pi / 8)
    for k in range(8):   # corner pilasters outside with lights, cornice brackets
        a = 90 + 22.5 + k * 45
        parts.append(tube(f"eckpfeiler{k}", [polar(R + 0.35, a, 0), polar(R + 0.65, a, 1.2), polar(R + 0.65, a, 7.2), polar(R - 0.15, a, 8.45), polar(R - 3.8, a, 11.5)], 0.3, M["copper"], res=2, bevel=3))
        parts.append(fin(f"eckfluegel{k}", [(R + 0.7, 5.6), (R + 2.0, 7.4), (R + 2.3, 9.6), (R + 1.3, 8.6), (R - 0.2, 8.2)], 0.35, a, M["hull"]))
        parts.append(sphere(f"ecklicht{k}", 0.22, polar(R + 2.32, a, 9.8), M["nomai_glow"], scale=(1, 1, 1.5), seg=10, rings=6))
    # the assembly cradle: a stepped dais, three ribs that hold the probe upright, the probe's hull half open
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
    # the crane: a rail ring under the roof, a trolley and the second hull half hanging from it
    parts.append(torus("kran_ring", 6.6, 0.22, 9.4, M["copper"], 72, 8))
    parts.append(torus("kran_ring2", 6.0, 0.12, 9.4, M["hull"], 72, 6))
    for k in range(8):
        a = 90 + 22.5 + k * 45
        parts.append(tube(f"kran_halter{k}", [polar(6.7, a, 9.45), polar(8.2, a, 10.4), polar(9.2, a, 11.2)], 0.12, M["copper"], res=5, bevel=2))
    t = polar(6.3, 200, 9.2)
    parts.append(eased(box("kran_katze", (1.4, 1.1, 0.5), t, M["hull"], (0, 0, math.radians(200))), 0.08))
    parts.append(tube("kran_seil", [t, t - Vector((0, 0, 3.6))], 0.04, M["copper"], res=1, bevel=1))
    # the missing sail hangs from the crane
    leaf = [ob for ob in probe_parts(M, "kransegel") if any(w in ob.name for w in ("segel1", "segelrand1", "ader1", "segelspirale1", "segelspirale21", "segelspitze1"))]
    for ob in [o for o in bpy.data.objects if o.name.startswith("kransegel") and o not in leaf]:
        bpy.data.objects.remove(ob, do_unlink=True)
    swing = Matrix.Translation(t - Vector((0, 0, 7.1))) @ Matrix.Rotation(math.radians(35), 4, "Z") @ Matrix.Rotation(0.06, 4, "X") @ Matrix.Scale(0.4, 4) @ Matrix.Translation(-polar(2.2, 210))
    for ob in leaf:
        ob.data.transform(swing)
    parts += leaf
    for k in range(3):
        parts.append(tube(f"kran_gurt{k}", [t - Vector((0, 0, 3.5)), t - Vector((0, 0, 4.72)) + polar(0.12, k * 120 + 30)], 0.03, M["copper"], res=1, bevel=1))
    # the launch rail through the roof: three guides from the cradle up into the lantern
    for k in range(3):
        a = k * 120 + 30
        parts.append(tube(f"fuehrung{k}", [polar(2.2, a, 0.55), polar(2.3, a, 7.0), polar(1.9, a, 13.0), polar(1.4, a, 16.0)], 0.09, M["copper"], res=6, bevel=2))
        for j in range(6):
            parts.append(sphere(f"fuehrung_licht{k}_{j}", 0.09, polar(2.16, a, 7.0 + j * 0.95), M["ember"], seg=8, rings=6))
    # work benches and racks of nose cones, fins and coils
    for k, (az, wd) in enumerate(((270, 34), (225, 26))):
        parts += console(f"pult{k}", R * apo - 2.7, az, wd, M, rnd, kind=k + 1)
    parts += stool("hocker0", polar(8.9, 263), M) + stool("hocker1", polar(8.8, 222), M)
    F = frame_at(polar(R * apo - 1.75, 315), -polar(1, 315))
    parts.append(eased(box("gestell", (5.0, 1.3, 0.35), F @ Vector((0, 0, 0.35)), M["hull"], (0, 0, math.radians(315 + 90))), 0.06))
    for s in (-1, 0, 1):
        q = F @ Vector((s * 1.6, 0, 0.52))
        parts.append(lathe(f"ersatznase{s}", [(0, 0), (0.62, 0), (0.6, 0.35), (0.4, 1.1), (0.15, 1.7), (0, 1.8)], M["copper"], 24, at=q))
        parts.append(torus(f"ersatznase_ring{s}", 0.62, 0.05, 0.05, M["hull"], 28, 5, matrix=Matrix.Translation(q)))
    for s in (-1, 1):
        parts.append(tube(f"gestell_bogen{s}", [F @ Vector((s * 2.4, -0.5, 0.3)), F @ Vector((s * 2.4, -0.5, 2.8)), F @ Vector((0, -0.5, 3.4))], 0.08, M["copper"], res=8, bevel=2))
    for k in range(5):
        G = F @ Matrix.Translation((-1.6 + k * 0.8, -0.42, 2.72)) @ Matrix.Rotation(math.pi / 2, 4, "X")
        parts.append(torus(f"spule{k}", 0.28, 0.05, 0, M["copper" if k % 2 else "hull"], 24, 6, matrix=G))
    parts += shelf("regal0", polar(R * apo - 0.98, 38), 38, M, rnd, w=2.0)
    for k, az in enumerate((66, 114, 196, 344, 247, 293)):
        parts += bracket(f"leuchter{k}", polar((R + 0.3) * apo - 0.3, az, 4.4), az + 180, M)
    parts += pool_pit("becken", polar(7.7, 157.5), M)
    parts += stone_stand("steinhalter", polar(10.8, 120), M)
    obj = join("Modul_Start", parts, uv_size=6.0)
    G = "start"
    anchor(G, "computer", polar(6.3, 290), face=(0, 0, 0))
    anchor(G, "recorder", polar(6.3, 250), face=(0, 0, 0))
    anchor(G, "becken", polar(7.7, 157.5), face=(0, 0, 0))
    anchor(G, "stein", polar(10.8, 120, 1.0), face=(0, 0, 0))
    anchor(G, "licht0", (0, 2.6, 7.6))
    anchor(G, "licht1", polar(9.0, 280, 4.8))
    ANCHORS[G].update(radius=R * apo, hoehe=13.0)
    return obj


def modul_navigation(M):
    """The observatory: the star basin in the middle, a ring gallery with instruments, a slit in the ribbed dome."""
    import random
    rnd = random.Random(73)
    R = 12.6
    prof = smooth_profile([(R, 0.0), (R + 0.2, 2.6), (R + 0.1, 5.6), (R - 0.2, 8.0), (R - 1.0, 10.6), (R - 3.4, 13.8), (5.0, 16.4), (0.0, 17.2)], 21)
    win = [90 + s * a for a in (60, 105) for s in (-1, 1)]
    parts = hall("navi", R, prof, M, 48, win, 20, wh=(1.4, 3.4), wz=1.8)
    shell = next(p for p in parts if p.name.startswith("navi") and len(p.data.vertices) and p.name == "navi")
    # the slit of the dome, looking away from the cannon, framed in copper; the telescope looks through it
    slit = box("schlitz", (2.4, 9.0, 9.0), (0, 8.0, 14.6), M["hull"], (0.0, 0, 0))
    cut(shell, [slit])
    for s in (-1, 1):
        pts = [Vector((s * 1.25, math.sqrt(max(r * r - 1.5, 0)) + 0.02, z)) for r, z in prof if z >= 10.1 and r > 3.6]
        parts.append(tube(f"schlitz_rand{s}", pts, 0.2, M["copper"], res=3, bevel=3))
    parts.append(tube("schlitz_unten", [Vector((-1.25, wall_radius(prof, 10.1), 10.1)), Vector((1.25, wall_radius(prof, 10.1), 10.1))], 0.2, M["copper"], res=1, bevel=3))
    parts.append(torus("kuppelkranz", R - 0.05, 0.32, 9.0, M["copper"], 96, 8))
    parts += spire("spitze", (0, 0, 16.9), 4.6, 0.6, M, rings=3)
    # an armillary ring standing around the dome
    for k, (rr, tilt) in enumerate(((R + 2.2, 0.42), (R + 2.8, -0.35))):
        rot = Matrix.Translation((0, 0, 9.4)) @ Matrix.Rotation(k * 1.3, 4, "Z") @ Matrix.Rotation(tilt, 4, "X")
        band = lathe(f"armill{k}", [(rr - 0.16, -0.3), (rr + 0.16, -0.3), (rr + 0.16, 0.3), (rr - 0.16, 0.3)], M["hull" if k else "copper"], 120, closed=True, smooth=False)
        band.data.transform(rot)
        parts.append(band)
        for j in range(12):
            parts.append(sphere(f"armill_licht{k}_{j}", 0.17, rot @ polar(rr + 0.18, j * 30), M["nomai_glow"], seg=8, rings=6))
    for k in range(4):
        a = 45 + k * 90
        rot0 = [R + 2.2, R + 2.8]
        z0 = 9.4 + (rot0[0]) * math.sin(math.radians(a)) * math.sin(0.42)
        parts.append(tube(f"armill_halter{k}", [polar(R - 0.1, a, 9.0), polar(R + 1.2, a, (9.0 + z0) / 2 + 0.3), polar(rot0[0] * math.sqrt(math.cos(math.radians(a)) ** 2 + (math.sin(math.radians(a)) * math.cos(0.42)) ** 2), a, z0)],
                          0.14, M["copper"], res=6, bevel=2))
    # the star basin: a rimmed bowl on a stepped foot; the hologram (sternkarte) floats above it
    parts.append(lathe("sternbecken", [(0, 0), (3.2, 0), (3.2, 0.2), (2.75, 0.2), (2.75, 0.4), (1.5, 0.5), (1.3, 0.8), (2.0, 1.15), (3.0, 1.4), (3.1, 1.52), (2.9, 1.52), (1.8, 1.24), (0, 1.12)], M["hull"], 64, smooth=False))
    for r, z in ((3.22, 0.14), (2.77, 0.34), (3.08, 1.5), (1.34, 0.82)):
        parts.append(torus(f"becken_band{z}", r, 0.055, z, M["copper"], 72, 5))
    parts.append(torus("becken_licht", 2.35, 0.045, 1.42, M["nomai_glow"], 72, 5))
    for k in range(24):   # degree marks on the rim
        parts.append(box(f"becken_grad{k}", (0.3 if k % 6 else 0.5, 0.05, 0.05), polar(2.72, k * 15, 1.5), M["copper" if k % 6 else "nomai_glow"], (0, -0.3, math.radians(k * 15))))
    # the gallery: a ring walk half way up on pillars, open towards the slit, with a ramp up along the wall
    g_in, g_out, gz = R - 3.3, R - 0.62, 6.2
    a0, a1 = 128.0, 412.0
    n = 72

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
    ramp_a = 74.0                                                  # the ramp covers this many degrees
    sector("galerie", walk, a0 + ramp_a, a1 - 14, lambda t: gz, "hull")
    sector("rampe", walk, a0, a0 + ramp_a, lambda t: 0.02 + (gz - 0.02) * t, "hull", 28)
    zed = lambda a: gz if a >= a0 + ramp_a else 0.02 + (gz - 0.02) * (a - a0) / ramp_a  # noqa: E731
    edge = [polar(g_in + 0.12, a0 + 3 + (a1 - 14 - a0 - 3) * i / 90, zed(a0 + 3 + (a1 - 14 - a0 - 3) * i / 90)) for i in range(91)]
    parts += railing("galerie_gelaender", edge, M, h=1.1, spacing=1.5)
    parts.append(tube("galerie_rand", [p - Vector((0, 0, 0.1)) for p in edge], 0.07, M["copper"], res=1, bevel=2))
    parts.append(tube("galerie_licht", [p - Vector((0, 0, 0.36)) + Vector((p.x, p.y, 0)).normalized() * 0.4 for p in edge], 0.04, M["nomai_glow"], res=1, bevel=1))
    for k in range(6):
        a = a0 + ramp_a + 4 + k * 38
        parts += pillar(f"galerie_pfeiler{k}", polar(g_in + 0.5, a), gz - 0.55, 0.22, M)[:3]
    # the telescope on the gallery's floor below the slit: a long tube on a fork
    foot = polar(g_in + 1.2, 200, gz)
    aim = (Vector((0, R + 6.0, 21.0)) - (foot + Vector((0, 0, 2.2)))).normalized()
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
    for k, (az, wd) in enumerate(((270, 30), (308, 22))):
        parts += console(f"pult{k}", R - 2.75, az, wd, M, rnd, kind=k + 2)
    parts += stool("hocker0", polar(8.4, 270), M) + stool("hocker1", polar(8.4, 309), M)
    parts += shelf("regal0", polar(R - 1.05, 235), 235, M, rnd) + shelf("regal1", polar(R - 1.05, 222), 222, M, rnd)
    for k, az in enumerate((62, 118, 252, 289, 328)):
        parts += bracket(f"leuchter{k}", polar(R - 0.55, az, 3.6), az + 180, M)
    parts += pool_pit("becken", polar(7.65, 22), M)
    parts += stone_stand("steinhalter", polar(9.6, 60), M)
    obj = join("Modul_Navigation", parts, uv_size=6.0)
    G = "navigation"
    anchor(G, "karte", (0, 0, 3.6))
    anchor(G, "computer", polar(5.6, 282), face=(0, 0, 0))
    anchor(G, "recorder", polar(g_in + 1.4, 245, gz), face=(0, 0, gz))
    anchor(G, "becken", polar(7.65, 22), face=(0, 0, 0))
    anchor(G, "stein", polar(9.6, 60, 1.0), face=(0, 0, 0))
    anchor(G, "licht0", (0, 0, 9.5))
    anchor(G, "licht1", polar(8.0, 270, 4.0))
    ANCHORS[G].update(radius=R, hoehe=16.5)
    return obj
