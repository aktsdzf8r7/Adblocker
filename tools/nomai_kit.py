# -*- coding: utf-8 -*-
"""
Nomai building kit, shared by tools/verdornt_models.py and tools/isae_models.py. It is exec'd into their globals
after their helpers (link, tube, torus, sphere, cylinder, box, cut, select, polar, TAU, bmesh, Matrix, Vector).

Modelled after the Nomai architecture of the game (Sunless City, Hanging City, the gravity cannons, the
Southern Observatory, the Quantum Shrine):
  * tall pointed doorways in a thick portal that stands out of the wall - the Nomai are about 3 m tall
  * bulb-shaped huts drawn in towards the crown, with copper ribs along the meridians, round portholes,
    a stepped plinth and a finial with a small light on top
  * decks with concentric and radial copper inlays, a raised stepped rim and a tapering keel below
  * curved copper railings on knobbed posts, slender pillars with ring capitals, spires with rings
  * orb tracks: an open copper channel with glowing sockets, the way the Nomai roll their orbs
Lamps, doorways, computers, furniture and pottery are NOT modelled: the build scripts copy the game's own
(their spots are exported as anchors).
"""

DOOR_W, DOOR_H = 2.6, 4.2      # a Nomai doorway
HUT_PLINTH = 0.3               # the floor of a hut lies this far above the ground it stands on


# ------------------------------------------------------------------------------------------ basic shapes
def lathe(name, profile, mat, seg=48, at=(0, 0, 0), closed=False, smooth=True):
    """A surface of revolution around local z. profile: (radius, z) points; a point with radius 0 lies on the
    axis (a cap). closed: the last ring joins the first again (a ring with a closed cross-section)."""
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        if r < 1e-4:
            rings.append([bm.verts.new((at[0], at[1], at[2] + z))])
        else:
            rings.append([bm.verts.new((at[0] + r * math.cos(TAU * i / seg), at[1] + r * math.sin(TAU * i / seg), at[2] + z))
                          for i in range(seg)])
    pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if closed else [])
    for A, B in pairs:
        if len(A) == 1 and len(B) == 1:
            continue
        if len(B) == 1:
            for i in range(seg):
                bm.faces.new((A[i], A[(i + 1) % seg], B[0]))
        elif len(A) == 1:
            for i in range(seg):
                bm.faces.new((A[0], B[(i + 1) % seg], B[i]))
        else:
            for i in range(seg):
                bm.faces.new((A[i], A[(i + 1) % seg], B[(i + 1) % seg], B[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link(name, bm, mat, smooth=smooth)


def flat_ring(name, r1, r2, z, h, mat, seg=96, at=(0, 0, 0)):
    """A flat annulus of height h lying on z (inlays, bands)."""
    return lathe(name, [(r1, z), (r2, z), (r2, z + h), (r1, z + h)], mat, seg, at=at, closed=True, smooth=False)


def solidify(ob, thickness):
    m = ob.modifiers.new("dicke", "SOLIDIFY")
    m.thickness = thickness
    m.offset = -1.0
    m.use_even_offset = True
    select(ob)
    bpy.ops.object.modifier_apply(modifier="dicke")
    return ob


def frame_at(p, outward):
    """Local frame at p: y along outward (horizontal), z up, x = y cross z."""
    y = Vector((outward[0], outward[1], 0)).normalized()
    z = Vector((0, 0, 1))
    x = y.cross(z)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = Vector(p)
    return m


def arc(c, r, a0, a1, z, step=6.0):
    """Points on a horizontal arc around c, from azimuth a0 to a1 (degrees)."""
    n = max(2, int(abs(a1 - a0) / step) + 1)
    return [Vector(c) + polar(r, a0 + (a1 - a0) * i / (n - 1), z) for i in range(n)]


# ------------------------------------------------------------------------------------------ doorways
def lancet_outline(w, h, n=10):
    """Outline (x, z) of a Nomai doorway: straight jambs, then two arcs of radius w meeting in a point at height h.
    Runs from the bottom right over the top to the bottom left."""
    half = w / 2
    spring = max(0.0, h - w * math.sqrt(3) / 2)
    pts = [(half, 0.0)] + [(half, spring * k / 4) for k in range(1, 5)]
    for i in range(1, n + 1):
        a = math.radians(60 * i / n)
        pts.append((-half + w * math.cos(a), spring + w * math.sin(a)))
    for i in range(1, n + 1):
        a = math.radians(120 + 60 * i / n)
        pts.append((half + w * math.cos(a), spring + w * math.sin(a)))
    pts += [(-half, spring * k / 4) for k in range(3, -1, -1)]
    return pts


def lancet_solid(name, w, h, y0, y1, frame, mat, z0=0.0):
    """A prism with the doorway outline, from local y0 to y1 (y = through the wall)."""
    bm = bmesh.new()
    pts = [(x, z + z0) for x, z in lancet_outline(w, h)]
    pts = [p for i, p in enumerate(pts) if i == 0 or (abs(p[0] - pts[i - 1][0]) + abs(p[1] - pts[i - 1][1])) > 1e-4]
    front = [bm.verts.new((x, y0, z)) for x, z in pts]
    back = [bm.verts.new((x, y1, z)) for x, z in pts]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[i], front[j], back[j], back[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.transform(bm, matrix=frame, verts=bm.verts)
    return link(name, bm, mat, smooth=False)


def portal(name, frame, M, w=DOOR_W, h=DOOR_H, y0=-1.0, y1=1.0, rim=0.45, glow="nomai_glow", z0=0.0):
    """A Nomai doorway portal at frame (local y = out of the wall): a thick pointed frame with the opening cut
    through, a copper rim on its outer face and a light in the point. Returns (parts, cutter); the cutter is the
    opening, to cut it through the wall the portal stands in."""
    shell = lancet_solid(name, w + 2 * rim, h + rim * 1.6, y0, y1, frame, M["hull"], z0=z0 - 0.05)
    cut(shell, [lancet_solid(name + "_loch", w, h, y0 - 0.5, y1 + 0.5, frame, M["hull"], z0=z0 - 0.3)])
    outline = [frame @ Vector((x * (w + rim) / w, y1 + 0.06, z0 + z * (h + rim * 0.8) / h)) for x, z in lancet_outline(w, h)]
    parts = [shell, tube(name + "_rand", outline, 0.12, M["copper"], res=2, bevel=2)]
    inner = [frame @ Vector((x, y1 + 0.03, z0 + z)) for x, z in lancet_outline(w, h)]
    parts.append(tube(name + "_innen", inner, 0.06, M[glow], res=2, bevel=1))
    apex = frame @ Vector((0, y1 + 0.15, z0 + h + rim * 0.95))
    parts.append(sphere(name + "_schlussstein", 0.22, apex, M[glow], scale=(1, 1, 1.5), seg=12, rings=8))
    # a little wider than the frame's opening: the wall's cut faces then lie inside the frame, not on its reveal
    cutter = lancet_solid(name + "_durchbruch", w + 0.12, h + 0.08, y0 - 0.3, y1 + 0.2, frame, M["hull"], z0=z0 - 0.3)
    return parts, cutter


def arch_between(name, a, b, z0, rise, M, r=0.16):
    """A pointed arch from pillar head a to pillar head b (Blender points), as a copper-rimmed band."""
    a, b = Vector(a), Vector(b)
    mid = (a + b) / 2 + Vector((0, 0, rise))
    pts = []
    for i in range(9):
        t = i / 8
        # two arcs meeting in the point: sine bulge with a sharpened top
        s = 1 - abs(2 * t - 1)
        pts.append(a.lerp(b, t) + Vector((0, 0, rise * (1 - (1 - s) ** 1.6))))
    pts[4] = mid
    return [tube(name, pts, r, M["copper"], res=4, bevel=3)]


# ------------------------------------------------------------------------------------------ huts and halls
def smooth_profile(keys, n=14):
    """Catmull-Rom through the (radius, z) key points: a smooth silhouette with n rows (the last key ends it)."""
    pts = [keys[0]] + list(keys) + [keys[-1]]
    out = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        steps = max(1, round(n / (len(keys) - 1)))
        for k in range(steps):
            t = k / steps
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in range(2)))
    out.append(keys[-1])
    return out


def bulb_profile(r, H, bulge=1.04, neck=0.6):
    keys = [(r, 0.0), (r * bulge, 0.2 * H), (r * 1.0, 0.42 * H), (r * 0.86, 0.64 * H), (r * neck, 0.83 * H), (r * neck * 0.45, 0.96 * H), (0.0, H)]
    return smooth_profile(keys, 14)


def nomai_spiral(name, frame, r, mat, turns=2.6, z0=0.0, y=0.0, radius=0.035):
    """The Nomai writing motif: a flat golden spiral of copper on a wall (frame: local y = out of the wall)."""
    pts = []
    n = int(turns * 18)
    for i in range(n + 1):
        t = i / n
        a = TAU * turns * t
        rr = r * math.exp(-2.2 * (1 - t)) * (0.15 + 0.85 * t)
        pts.append(frame @ Vector((rr * math.cos(a), y, z0 + rr * math.sin(a))))
    return tube(name, pts, radius, mat, res=2, bevel=1)


def panel_pass(ob, names=("NomaiHuelle", "VesselHuelle"), seed=0, max_edge=6.0, depth_cap=1.5):
    """Game-style hull plating: every larger hull face becomes a plate with a seam groove around it, each plate
    set a few millimetres deeper or shallower than its neighbours, so the light breaks over the hull the way it
    does on the real Nomai walls (their scratches come from the game's own textures the DLL puts on)."""
    import random as _r
    rnd = _r.Random(seed or sum(map(ord, ob.name)))
    me = ob.data
    idx = {i for i, m in enumerate(me.materials) if m is not None and m.name in names}
    if not idx:
        return
    bm = bmesh.new()
    bm.from_mesh(me)
    faces = []
    for f in bm.faces:
        if f.material_index not in idx or len(f.verts) != 4:
            continue
        lens = [e.calc_length() for e in f.edges]
        if min(lens) >= 0.45 and max(lens) <= max_edge and f.calc_area() >= 0.3:
            faces.append(f)
    if faces:
        # seams and depths grow with the plate: 4 cm / 1-3 cm on a hut, a few decimetres on the cannon
        groups = {}
        for f in faces:
            groups.setdefault(min(8, int(min(e.calc_length() for e in f.edges) / 1.5)), []).append(f)
        for g, fs in groups.items():
            scale = 1.0 + g * 1.2
            normals = {f: f.normal.copy() for f in fs}
            bmesh.ops.inset_individual(bm, faces=fs, thickness=0.04 * scale, depth=0.0, use_even_offset=True)
            for f in fs:
                d = -rnd.choice((0.004, 0.008, 0.012, 0.012, 0.018)) * min(scale, depth_cap)
                for v in f.verts:
                    v.co += normals[f] * d
    bm.to_mesh(me)
    bm.free()
    me.update()


def bulb_hut(name, at, r, door_az, M, H=None, ribs=10, portholes=3, thickness=0.35, plinth=HUT_PLINTH, door_w=None, door_h=None, style=0):
    """A Nomai hut: a bulb on a stepped plinth with copper ribs, a pointed portal facing door_az, round portholes
    and a finial. at: centre of the hut on the ground. Returns the parts; the floor inside is the plinth's top,
    plinth metres above at."""
    ground = Vector(at)
    at = ground + Vector((0, 0, plinth))
    # style: no two huts alike (bulge, neck, rib count, finial, crown)
    st = style % 4
    bulge, neck = ((1.04, 0.6), (1.08, 0.52), (1.0, 0.66), (1.06, 0.56))[st]
    if style:
        ribs = ribs + (0, 2, -2, 4)[st]
    H = (H or r * 1.2) * (1.0, 1.08, 0.94, 1.03)[st]
    h_door = door_h or min(DOOR_H, H * 0.78)
    w_door = door_w or min(DOOR_W, r * 0.7)
    parts = [lathe(name + "_sockel", [(0, -plinth - 0.43), (r + 1.45, -plinth - 0.43), (r + 1.45, -plinth * 0.5), (r + 1.0, -plinth * 0.5),
                                      (r + 1.0, 0.0), (0, 0.0)], M["hull"], 64, at=at, smooth=False),
             flat_ring(name + "_sockel_band", r + 1.05, r + 1.4, -plinth * 0.5, 0.05, M["copper"], 64, at=at)]
    shell = solidify(lathe(name, bulb_profile(r, H, bulge, neck), M["hull"], 40, at=at), thickness)
    out = polar(1, door_az)
    F = frame_at(at + out * (r - 0.2), out)
    door, cutter = portal(name + "_portal", F, M, w=w_door, h=h_door, y0=-r * 0.5, y1=1.1)
    cutters = [cutter]
    # portholes: round windows between the ribs, half way up
    for k in range(portholes):
        az = door_az + (360 / ribs) * round((k + 1) * ribs / (portholes + 1))   # between two ribs
        z = H * 0.48
        rad = r * 0.98
        d = polar(1, az)
        rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        cutters.append(cylinder(f"{name}_fenster{k}_loch", 0.48, 0.48, -1.0, 1.0, M["hull"], 24,
                                matrix=Matrix.Translation(at + d * rad + Vector((0, 0, z))) @ rot))
        parts.append(torus(f"{name}_fenster{k}", 0.56, 0.1, 0, M["copper"], 20, 5,
                           matrix=Matrix.Translation(at + d * (rad + 0.12) + Vector((0, 0, z))) @ rot))
    cut(shell, cutters)
    parts.append(shell)
    parts += door
    # meridian ribs, leaving the portal free
    prof = bulb_profile(r + 0.08, H + 0.08, bulge, neck)
    for k in range(ribs):
        az = door_az + 360 * (k + 0.5) / ribs
        if abs((az - door_az + 180) % 360 - 180) < 22:
            continue
        d = polar(1, az)
        pts = [at + d * pr + Vector((0, 0, pz)) for pr, pz in prof[:-1]]
        parts.append(tube(f"{name}_rippe{k}", pts, 0.11, M["copper"], res=3, bevel=1))
    # crown and finial (four finial styles)
    parts.append(torus(name + "_krone", r * neck + 0.08, 0.16, 0.83 * H, M["copper"], 48, 8, matrix=Matrix.Translation(at)))
    if st in (1, 3):
        parts.append(torus(name + "_krone2", r * neck * 0.78 + 0.06, 0.1, 0.89 * H, M["copper"], 40, 6, matrix=Matrix.Translation(at)))
    fin_prof = ([(0, H - 0.2), (0.42, H - 0.05), (0.3, H + 0.3), (0.12, H + 1.2), (0.26, H + 1.45), (0.1, H + 1.75), (0, H + 1.9)],
                [(0, H - 0.2), (0.5, H - 0.05), (0.5, H + 0.15), (0.22, H + 0.4), (0.16, H + 1.6), (0.34, H + 1.7), (0.08, H + 2.3), (0, H + 2.4)],
                [(0, H - 0.2), (0.38, H - 0.05), (0.18, H + 0.5), (0.28, H + 0.75), (0.1, H + 1.1), (0, H + 1.4)],
                [(0, H - 0.2), (0.45, H - 0.05), (0.28, H + 0.35), (0.3, H + 0.9), (0.12, H + 1.25), (0.22, H + 1.55), (0.06, H + 2.0), (0, H + 2.1)])[st]
    parts.append(lathe(name + "_spitze", fin_prof, M["copper"], 16, at=at))
    top = fin_prof[-1][1]
    parts.append(sphere(name + "_spitzlicht", 0.2, at + Vector((0, 0, top + 0.15)), M["nomai_glow"], scale=(1, 1, 1.6), seg=12, rings=8))
    # door details: a threshold step, two light sconces beside the portal and the Nomai spiral above it
    Fd = frame_at(ground + out * (r + 0.95), out)
    parts.append(box(name + "_schwelle", (w_door + 0.9, 1.1, plinth + 0.02), Fd @ Vector((0, 0.15, (plinth + 0.02) / 2 - 0.01)), M["hull"],
                     rot=(0, 0, math.atan2(out.y, out.x) - math.pi / 2)))
    wall = bulb_profile(r, H, bulge, neck)
    def rad(z):  # outer radius of the bulb at height z (above the floor)
        for (r0, z0), (r1, z1) in zip(wall, wall[1:]):
            if z0 <= z <= z1:
                return r0 + (r1 - r0) * (z - z0) / ((z1 - z0) or 1)
        return wall[-1][0]
    def on_wall(side, z):  # a frame on the outer wall beside the portal, side metres to the side of its axis
        a = door_az + math.degrees(side / max(rad(z), 0.5))
        d = polar(1, a)
        return frame_at(at + d * rad(z) + Vector((0, 0, z)), d)
    for sx in (-1, 1):
        Fs = on_wall(sx * (w_door / 2 + 0.95), 2.4)
        parts.append(tube(f"{name}_leuchter{sx}", [Fs @ Vector((0, -0.05, 0)), Fs @ Vector((0, 0.28, 0.15)), Fs @ Vector((0, 0.36, 0.45))], 0.05,
                          M["copper"], res=2, bevel=1))
        parts.append(sphere(f"{name}_leuchter_licht{sx}", 0.11, Fs @ Vector((0, 0.36, 0.56)), M["nomai_glow"], scale=(1, 1, 1.5), seg=8, rings=6))
    parts.append(nomai_spiral(name + "_spirale", on_wall(w_door / 2 + 2.1, 1.55), 0.5, M["copper"], y=0.05))
    # inside: a glowing ring under the dome and an inlay in the floor
    parts.append(torus(name + "_licht", r * 0.5, 0.07, H * 0.72, M["nomai_glow"], 48, 6, matrix=Matrix.Translation(at)))
    parts.append(flat_ring(name + "_bodenring", r * 0.55, r * 0.62, 0.0, 0.03, M["copper"], 64, at=at))
    return parts


def _turned(ob, at, az_deg):
    """Turn a part built around the local axis at `at` by az_deg about z (lathes start their seams at 0 deg)."""
    T = Matrix.Translation(Vector(at)) @ Matrix.Rotation(math.radians(az_deg), 4, "Z") @ Matrix.Translation(-Vector(at))
    ob.data.transform(T)
    return ob


def nomai_house(name, at, r, door_az, M, sides=6, H=4.4, tiers=1, plinth=HUT_PLINTH, door_w=None, door_h=None, style=0):
    """A Nomai house in the style of the Sunless City and the Hanging City: a polygonal hall whose walls lean
    inwards, a copper cornice, pilasters on the corners, pointed windows on the faces, a pointed portal on the
    face towards door_az, a shallow roof with a lantern; tiers=2 sets a smaller storey on the roof.
    r: radius of the corners. The floor inside is the plinth's top, plinth metres above at."""
    ground = Vector(at)
    at = ground + Vector((0, 0, plinth))
    k = sides
    half = 180.0 / k
    turn = door_az - half            # a face (not a corner) towards the door
    apo = math.cos(math.radians(half))
    lean = 0.1 if style % 2 == 0 else 0.14
    h_door = door_h or min(DOOR_H, H * 0.82)
    w_door = door_w or min(DOOR_W, r * apo * 0.7)
    parts = []
    sock = lathe(name + "_sockel", [(0, -plinth - 0.43), (r + 1.45, -plinth - 0.43), (r + 1.45, -plinth * 0.5), (r + 1.0, -plinth * 0.5),
                                    (r + 1.0, 0.0), (0, 0.0)], M["hull"], k, at=at, smooth=False)
    parts.append(_turned(sock, at, turn))
    parts.append(_turned(flat_ring(name + "_sockel_band", r + 1.05, r + 1.4, -plinth * 0.5, 0.05, M["copper"], k, at=at), at, turn))

    def storey(tag, R, z0, h, windows, door):
        top = R * (1 - lean)
        wall = solidify(lathe(f"{name}_{tag}", [(R, z0), (R * (1 - lean * 0.5), z0 + h * 0.5), (top, z0 + h)], M["hull"], k, at=at, smooth=False), 0.35)
        _turned(wall, at, turn)
        cutters = []
        out = []
        for i in range(k):
            az = door_az + i * 360.0 / k
            d = polar(1, az)
            if i == 0 and door:
                F = frame_at(at + d * (R * apo - 0.15) + Vector((0, 0, z0)), d)
                frame, cutter = portal(f"{name}_{tag}_portal", F, M, w=w_door, h=h_door, y0=-0.8, y1=0.75)
                out += frame
                cutters.append(cutter)
                continue
            if not windows:
                continue
            ww, wh = min(0.9, R * apo * 0.32), h * 0.46
            zc = z0 + h * 0.3
            rr = R * apo * (1 - lean * 0.3) - 0.17
            F = frame_at(at + d * rr + Vector((0, 0, zc)), d)
            cutters.append(lancet_solid(f"{name}_{tag}_fenster{i}_loch", ww, wh, -0.8, 0.8, F, M["hull"]))
            rim = [F @ Vector((x * (ww + 0.16) / ww, 0.12, z * (wh + 0.12) / wh)) for x, z in lancet_outline(ww, wh)]
            out.append(tube(f"{name}_{tag}_fenster{i}_rand", rim, 0.05, M["copper"], res=2, bevel=1))
            out.append(box(f"{name}_{tag}_fenster{i}_bank", (ww + 0.4, 0.3, 0.1), F @ Vector((0, 0.12, -0.05)), M["hull"],
                           rot=(0, 0, math.radians(az) - math.pi / 2)))
        cut(wall, cutters)
        out.append(wall)
        # corner pilasters and the cornice
        for i in range(k):
            a = turn + i * 360.0 / k
            out.append(tube(f"{name}_{tag}_pfeiler{i}", [at + polar(R + 0.06, a, z0), at + polar(R * (1 - lean * 0.5) + 0.06, a, z0 + h * 0.5),
                                                          at + polar(top + 0.06, a, z0 + h)], 0.16, M["copper"], res=3, bevel=1))
        out.append(_turned(lathe(f"{name}_{tag}_gesims", [(top - 0.4, z0 + h - 0.02), (top + 0.45, z0 + h - 0.02), (top + 0.55, z0 + h + 0.12),
                                                           (top + 0.45, z0 + h + 0.32), (top - 0.4, z0 + h + 0.32)], M["hull"], k, at=at,
                                 closed=True, smooth=False), at, turn))
        out.append(_turned(flat_ring(f"{name}_{tag}_gesims_band", top + 0.46, top + 0.58, z0 + h + 0.06, 0.08, M["copper"], k, at=at), at, turn))
        out.append(torus(f"{name}_{tag}_licht", top * 0.55, 0.06, z0 + h - 0.35, M["nomai_glow"], 48, 6, matrix=Matrix.Translation(at)))
        for i in range(6):      # the ring of light hangs from the ceiling on copper hooks
            q = at + polar(top * 0.55, 60 * i + 30, z0 + h)
            out.append(tube(f"{name}_{tag}_lichthaken{i}", [q + Vector((0, 0, -0.44)), q + Vector((0, 0, 0.4))], 0.045, M["copper"], res=1, bevel=2))
        return out, top

    walls, top = storey("halle", r, 0.0, H, True, True)
    parts += walls
    zr = H + 0.32
    if tiers > 1:
        R2 = top * 0.62
        parts.append(_turned(lathe(name + "_dach", [(top + 0.3, zr), (R2 + 0.4, zr + 0.35), (0, zr + 0.35)], M["hull"], k, at=at, smooth=False), at, turn))
        upper, top2 = storey("aufsatz", R2, zr + 0.35, H * 0.55, True, False)
        parts += upper
        zr, top = zr + 0.35 + H * 0.55 + 0.32, top2
    # shallow roof and the lantern on it
    roof = [(top + 0.3, zr), (top * 0.55, zr + top * 0.18), (top * 0.3, zr + top * 0.22), (0, zr + top * 0.22)]
    parts.append(_turned(lathe(name + "_dachflaeche", roof, M["hull"], k, at=at, smooth=False), at, turn))
    lz = zr + top * 0.22
    parts.append(lathe(name + "_laterne", [(0.5, lz - 0.05), (0.55, lz + 0.3), (0.32, lz + 0.9), (0.18, lz + 1.3), (0, lz + 1.45)], M["copper"], 16, at=at))
    parts.append(sphere(name + "_laternenlicht", 0.3, at + Vector((0, 0, lz + 0.55)), M["nomai_glow"], scale=(1, 1, 1.4), seg=12, rings=8))
    # inside: floor inlay; outside: the Nomai spiral beside the door
    parts.append(_turned(flat_ring(name + "_bodenring", r * 0.42, r * 0.48, 0.0, 0.03, M["copper"], k * 4, at=at), at, turn))
    dd = polar(1, door_az + 360.0 / k * 0.0)
    side = Vector((-dd.y, dd.x, 0))
    Fs = frame_at(at + dd * (r * apo * (1 - lean * 0.25)) + side * (w_door / 2 + 0.8) + Vector((0, 0, 1.6)), dd)
    parts.append(nomai_spiral(name + "_spirale", Fs, 0.45, M["copper"], y=0.06))
    return parts


def pillar(name, at, h, r, M, glow=None):
    """A slender Nomai pillar: flared foot, a shaft that thins upwards, ring capital and a bulb on top."""
    prof = [(0, 0), (r * 1.7, 0), (r * 1.7, 0.18), (r * 1.15, 0.45), (r, 0.9), (r * 0.82, h * 0.82), (r * 1.25, h * 0.9),
            (r * 1.25, h * 0.95), (r * 0.9, h), (r * 0.55, h + r * 0.8), (0, h + r * 1.4)]
    parts = [lathe(name, prof, M["hull"], 20, at=at)]
    parts.append(torus(name + "_ring", r * 1.08, r * 0.22, h * 0.6, M["copper"], 24, 6, matrix=Matrix.Translation(at)))
    parts.append(torus(name + "_kapitell", r * 1.32, r * 0.2, h * 0.925, M["copper"], 24, 6, matrix=Matrix.Translation(at)))
    if glow is not None:
        parts.append(sphere(name + "_licht", r * 0.7, Vector(at) + Vector((0, 0, h + r * 1.7)), glow, scale=(1, 1, 1.5), seg=12, rings=8))
    return parts


def spire(name, at, h, r, M, rings=4, glow="nomai_glow"):
    """A Nomai spire: a tapered column with copper rings and a light in a cage at the top."""
    at = Vector(at)
    prof = [(0, 0), (r * 1.6, 0), (r * 1.6, 0.5), (r, 1.2), (r * 0.62, h * 0.55), (r * 0.36, h * 0.9), (r * 0.18, h), (0, h + 0.4)]
    parts = [lathe(name, prof, M["hull"], 24, at=at)]
    for i in range(rings):
        z = 1.6 + (h * 0.88 - 1.6) * (i + 0.5) / rings
        rr = r * (1.0 - 0.6 * z / h) + 0.25
        parts.append(torus(f"{name}_ring{i}", rr, 0.11, z, M["copper"], 32, 6, matrix=Matrix.Translation(at)))
        for k in range(3):      # what carries the ring
            parts.append(tube(f"{name}_ringarm{i}{k}", [at + polar(r * 0.15, k * 120 + i * 40, z - 0.12), at + polar(rr, k * 120 + i * 40, z)], 0.05, M["copper"], res=1, bevel=1))
    top = at + Vector((0, 0, h + 0.9))
    parts.append(sphere(name + "_licht", 0.55, top, M[glow], scale=(1, 1, 1.4), seg=16, rings=8))
    for k in range(3):
        a = k * 120
        parts.append(tube(f"{name}_kaefig{k}", [at + polar(0.2, a, h + 0.1), top + polar(0.75, a, -0.3), top + polar(0.05, a, 1.1)],
                          0.05, M["copper"], res=3, bevel=2))
    return parts


# ------------------------------------------------------------------------------------------ decks and railings
def nomai_deck(name, r, M, z=0.0, thick=1.4, keel=0.0, spokes=6, inlays=(0.42, 0.78), glow="nomai_glow", at=(0, 0, 0)):
    """A round Nomai deck with its top surface at z: a raised stepped rim, concentric copper inlays, radial spokes
    and a glowing centre ring. keel: depth of the tapering keel below (0 = none)."""
    at = Vector(at)
    top = [(rr, z) for rr in [r - 0.3 - 1.7 * k for k in range(1, int((r - 0.3) / 1.7))]]   # rings of floor plates
    parts = [lathe(name, [(0, z - thick), (r * 0.94, z - thick), (r + 0.35, z - thick * 0.45), (r + 0.35, z + 0.22),
                          (r - 0.3, z + 0.22), (r - 0.3, z)] + top + [(0, z)], M["hull"], 96, at=at, smooth=False),
             flat_ring(name + "_rand", r - 0.26, r + 0.31, z + 0.22, 0.05, M["copper"], 96, at=at),
             flat_ring(name + "_unterband", r + 0.3, r + 0.4, z - thick * 0.55, 0.22, M["copper"], 96, at=at)]
    for k, f in enumerate(inlays):
        parts.append(flat_ring(f"{name}_intarsie{k}", r * f - 0.09, r * f + 0.09, z - 0.06, 0.09, M["copper"], 96, at=at))
    parts.append(flat_ring(name + "_mitte", r * 0.13, r * 0.16, z - 0.06, 0.095, M[glow], 64, at=at))
    for k in range(spokes):
        a = k * 360 / spokes
        mid = (inlays[0] + inlays[-1]) / 2 * r
        parts.append(box(f"{name}_speiche{k}", (r * (inlays[-1] - inlays[0]), 0.14, 0.082), at + polar(mid, a, z - 0.019), M["copper"],
                         rot=(0, 0, math.radians(a))))
        parts.append(box(f"{name}_speiche_innen{k}", (r * (inlays[0] - 0.16), 0.08, 0.085), at + polar(r * (inlays[0] + 0.16) / 2, a + 180 / spokes, z - 0.018),
                         M["copper"], rot=(0, 0, math.radians(a + 180 / spokes))))
    if keel > 0:
        b = z - thick
        parts.append(lathe(name + "_kiel", [(0, b), (r * 0.62, b), (r * 0.42, b - keel * 0.3), (r * 0.16, b - keel * 0.75), (0.4, b - keel),
                                            (0, b - keel - 0.6)], M["hull"], 48, at=at))
        parts.append(torus(name + "_kiel_licht", r * 0.36, 0.22, b - keel * 0.42, M[glow], 64, 6, matrix=Matrix.Translation(at)))
        parts.append(torus(name + "_kiel_band", r * 0.52, 0.16, b - keel * 0.15, M["copper"], 64, 6, matrix=Matrix.Translation(at)))
    return parts


def railing(name, points, M, h=1.1, spacing=3.0):
    """A Nomai railing along a path of floor points: knobbed copper posts that lean outwards a little, a top rail
    and a thin middle rail."""
    pts = [Vector(p) for p in points]
    length = sum((b - a).length for a, b in zip(pts, pts[1:]))
    n = max(2, int(length / spacing) + 1)
    def point(t):
        d = t * length
        for a, b in zip(pts, pts[1:]):
            l = (b - a).length
            if d <= l or b is pts[-1]:
                return a.lerp(b, min(1.0, d / l if l else 0))
            d -= l
        return pts[-1]
    parts = []
    for i in range(n):
        p = point(i / (n - 1))
        parts.append(cylinder(f"{name}_pfosten{i}", 0.07, 0.05, 0, h, M["copper"], 6, at=(p.x, p.y, p.z)))
        parts.append(sphere(f"{name}_knauf{i}", 0.1, p + Vector((0, 0, h + 0.05)), M["copper"], seg=6, rings=4))
    top = [p + Vector((0, 0, h)) for p in pts]
    parts.append(tube(name + "_handlauf", top, 0.055, M["copper"], res=2, bevel=1))
    parts.append(tube(name + "_mittellauf", [p + Vector((0, 0, h * 0.52)) for p in pts], 0.03, M["copper"], res=2, bevel=1))
    return parts


def ring_railing(name, c, r, z, M, gaps=(), h=1.1):
    """A railing around a deck edge (c = centre), leaving gaps: (azimuth, half width in degrees) pairs."""
    gaps = sorted(gaps)
    spans = []
    if not gaps:
        spans = [(0, 360)]
    else:
        for i, (g, w) in enumerate(gaps):
            ng, nw = gaps[(i + 1) % len(gaps)]
            a0, a1 = g + w, ng - nw + (360 if i == len(gaps) - 1 else 0)
            if a1 > a0:
                spans.append((a0, a1))
    parts = []
    for k, (a0, a1) in enumerate(spans):
        parts += railing(f"{name}{k}", arc(c, r, a0, a1, z, step=7.0), M, h=h)
    return parts


# ------------------------------------------------------------------------------------------ orb tracks
def orb_channel(name, points, slots, M, up=Vector((0, 0, 1)), radius=0.55):
    """The visible part of a marble tube: an open copper channel the orb rolls in - two side rails and a keel
    rail under the orb's path - with a glowing socket ring at every slot and copper clasps between."""
    pts = [Vector(p) for p in points]
    def side(i):
        a, b = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
        d = (b - a).normalized()
        s = d.cross(up)
        return d, (s.normalized() if s.length > 1e-6 else Vector((1, 0, 0)))
    left, right, keel = [], [], []
    for i, p in enumerate(pts):
        d, s = side(i)
        left.append(p + s * (radius + 0.05) - up * 0.18)
        right.append(p - s * (radius + 0.05) - up * 0.18)
        keel.append(p - up * (radius + 0.12))
    parts = [tube(name + "_schiene_l", left, 0.09, M["copper"], res=3, bevel=2),
             tube(name + "_schiene_r", right, 0.09, M["copper"], res=3, bevel=2),
             tube(name + "_kiel", keel, 0.12, M["hull"], res=3, bevel=2)]
    for i in range(0, len(pts), 3):
        d, s = side(i)
        rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        clasp = [left[i], pts[i] + s * (radius * 0.75) - up * (radius * 0.75), keel[i], pts[i] - s * (radius * 0.75) - up * (radius * 0.75), right[i]]
        parts.append(tube(f"{name}_spange{i}", clasp, 0.05, M["copper"], res=2, bevel=1))
    for k, i in slots.items():
        p = pts[i]
        d, s = side(i)
        rot = up.to_track_quat("Z", "Y").to_matrix().to_4x4()
        parts.append(torus(f"{name}_sockel_{k}", radius + 0.12, 0.07, 0, M["nomai_glow"], 32, 6,
                           matrix=Matrix.Translation(p - up * (radius - 0.05)) @ rot))
        parts.append(sphere(f"{name}_mulde_{k}", 0.2, p - up * (radius + 0.2), M["nomai_glow"], seg=12, rings=6))
    return parts
