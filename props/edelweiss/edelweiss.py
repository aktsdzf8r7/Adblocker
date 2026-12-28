# -*- coding: utf-8 -*-
"""
The "Edelweiss", an original Nomai spaceship for these mods, built long before the crash: white ceramic, silver, midnight
blue, turquoise light. One long spindle cut into three sections on an open spine, the bridge grows out of its back.
Own name, own shape, own colours; not a copy of any ship of the game.

    blender -b -P props/edelweiss/edelweiss.py -- out_folder [--obj]                                    builds edelweiss.blend
    blender -b -P props/edelweiss/edelweiss.py -- out_folder --nur-bilder [--bilder name,name] [--px 960]   renders it

The bow points to -x, z is up, metres. About 110 m long. Uses the helpers of props/wacholder and props/raumschiff.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(HERE, "..", "raumschiff", "formen.py"), encoding="utf-8").read().split("\ndef form_a():")[0])

MATERIALS.update({
    "Rumpf": lambda: material("Rumpf", (0.80, 0.82, 0.84), 0.28, 0.0, wear=(0.36, 0.40, 0.45), stained=0.28, stain=(0.16, 0.17, 0.18), scale=0.35),
    "Kupfer": lambda: material("Silber", (0.42, 0.46, 0.52), 0.24, 0.95, wear=(0.90, 0.93, 0.97), stained=0.5, stain=(0.10, 0.12, 0.15)),
    "Dach": lambda: material("Nachtblau", (0.022, 0.045, 0.125), 0.25, 0.25, wear=(0.42, 0.47, 0.55), stained=0.4, stain=(0.02, 0.025, 0.04)),
    "Spanten": lambda: material("Spanten", (0.24, 0.27, 0.31), 0.45, 0.6, wear=(0.6, 0.64, 0.7)),
    "Licht": lambda: material("Licht", (0.16, 0.85, 0.80), 0.4, glow=2.4),
    "Innen": lambda: material("Innen", (0.36, 0.39, 0.43), 0.6, 0.1, wear=(0.6, 0.64, 0.7)),
    "Glas": lambda: material("Glas", (0.10, 0.26, 0.34), 0.06, 0.0, alpha=0.34, stained=0.3),
})
SILVER, WHITE, BLUE = COPPER, STONE, ROOF
CUTS = []       # openings with clean edges: doors, stairwells
rough_hole = torn
DECK, UPPER, HELM = -1.7, 3.2, 7.6          # the three floors
STAIR, GATE = Vector((-3.34, -1.6, 0)), -6.19


def torn(p):
    return 9.0 if any(c(p) for c in CUTS) else rough_hole(p)

W, H = 10.0, 8.6
PARTS = ((-46.0, -26.0, 7), (-19.0, 18.0, 13), (25.0, 42.0, 6))
WOUND.extend([((3, 10.5, 1.0), 7.6), ((-35, -7.5, -2.5), 5.2), ((34, 3.5, 7.5), 4.0)])


def size(x):
    """the spindle, drawn in at both ends of every section"""
    e = 0.12 + 0.88 * smooth(-60, -12, x) ** 0.72 - 0.30 * smooth(14, 44, x)
    for a, b, _ in PARTS:
        if a - 0.01 <= x <= b + 0.01:
            e *= (1 - 0.26 * smooth(b - 4.5, b, x)) * (1 if a < -40 else 1 - 0.26 * smooth(a + 4.5, a, x))
    return e


def section(x):
    return polygon(8, W * size(x), H * size(x))


def surf(x, k, s, off=0.3):
    """point and normal on side k: 7 is port, 0 above it, 1 the back, 2 and 3 starboard, 4 to 6 below"""
    P = lambda q, t: Vector((q, *section(q)[k % 8])).lerp(Vector((q, *section(q)[(k + 1) % 8])), t)       # noqa: E731
    n = (P(x + 0.2, 0.5) - P(x - 0.2, 0.5)).cross(P(x, 1) - P(x, 0)).normalized()
    n = n if n.dot(P(x, 0.5) - Vector((x, 0, 0))) > 0 else -n
    return P(x, s) + n * off, n


def half(x, z):
    """half the width inside the hull at height z"""
    w, h = W * size(x), H * size(x)
    q = abs(z) / h
    if q < 0.383:
        return 0.924 * w - 0.55
    return max(0.0, w * (0.924 - 0.541 * (q - 0.383) / 0.541) - 0.55) if q < 0.924 else 0.0


def drop(mesh, start, inside_):
    """takes away the faces added since `start` that lie in a room"""
    mesh.f[start:] = [f for f in mesh.f[start:] if not inside_(sum((Vector(mesh.v[i]) for i in f), Vector()) / len(f))]


def ell(x, t, f):
    return Vector((x, f * W * math.cos(t), f * H * math.sin(t)))


def box(mesh, F, a, b, c, tone=0.5):
    v = [F @ Vector((x * a / 2, y * b / 2, z)) for z in (0, c) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    mesh.add(v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], tone)


def hulls():
    CUTS[:] = [lambda p: p.z > 6.5 and abs(p.y) < 3.5 and -10.46 < p.x < 3.77, lambda p: p.y < -7 and abs(p.z) < 3.3 and abs(p.x - GATE) < 1.42]
    for a, b, n in PARTS:
        loft(steps(a, b, n), section, roof=(1, 5), copper=(0, 1, 2, 3, 4, 7), lit=(0, 2, 3, 7), ribs=2)
        del WHITE.f[-2:]                        # the ends are open towards the tunnel, only the stern is closed
        if b > 40:
            WHITE.f.append(tuple(range(len(WHITE.v) - 8, len(WHITE.v))))
        for i in range(1, n, 2):                # the windows seen from inside
            x = a + (b - a) * (i + 0.5) / n
            for k in (0, 2, 3, 7):
                p, m = surf(x, k, 0.5, -0.62)
                e = (surf(x, k, 1)[0] - surf(x, k, 0)[0])
                up = e.normalized() if e.z > 0 else -e.normalized()
                if e.length > 2.6 and torn(p) < -0.4 and abs(p.z - DECK) > 0.1:
                    window(look(p - up * min(1.5, e.length * 0.32), -m, up), 1.15, min(3.0, e.length * 0.62))
        for x in (a, b):                        # bulkheads with a heavy silver collar
            if x < 41:
                s = 1 if x == b else -1
                loop = [Vector((x + s * 0.1, *q)) for q in section(x)]
                tube(SILVER, loop + loop[:2], 0.5, 10)
                for k in range(8):
                    p, q = loop[k], loop[(k + 1) % 8]
                    c = Vector((x, 0, 0))
                    u, v = (c + (q_ - c).normalized() * 2.35 for q_ in (p, q))
                    slab(WHITE if k % 2 else BLUE, [p.lerp(c, 0.03), q.lerp(c, 0.03), v, u], 0.3, Vector((s, 0, 0)), 0.5, (6, 6), 0.05)
                    tube(SILVER, [u + Vector((s * 0.1, 0, 0)), v + Vector((s * 0.1, 0, 0))], 0.16, 8)
    before = len(FRAME.f)
    CUTS[:] = [lambda p: abs(p.y) < half(p.x, p.z), lambda p: -15.5 < p.x < -5.9 and p.z > 6.6 + 4.85 * top(p.x) * 0.95]
    top = lambda x: 0.10 + 0.90 * smooth(-19, -7, x) ** 0.8 * (1 - 0.80 * smooth(2, 17, x))       # noqa: E731
    loft(steps(-18, 16, 14), lambda x: polygon(6, 4.4 * top(x), 5.6 * top(x), 0.0), (0, 6.6), roof=(1,), copper=(0, 1, 2, 3), lit=(0, 2), ribs=2)
    drop(FRAME, before, lambda p: abs(p.y) < half(p.x, p.z))
    CUTS[:] = []
    row = lambda x: [Vector((x, q[0], 6.6 + q[1])) for q in polygon(6, 4.4 * top(x), 5.6 * top(x), 0.0)]       # noqa: E731
    xs = steps(-18, 16, 14)[1:6]                # the great window of the bridge, looking forward and up
    for a, b in zip(xs, xs[1:]):
        (p, q), (u, v) = row(a)[1:3], row(b)[1:3]
        n = (v - p).cross(u - q).normalized()
        n = n if n.z > 0 else -n
        slab(PANE, [p, u, v, q], 0.08, n, 0.5, (4, 4), 0.0)
        for t in (0.0, 0.25, 0.5, 0.75, 1.0):
            tube(SILVER, [p.lerp(q, t) + n * 0.05, u.lerp(v, t) + n * 0.05], 0.13 if t in (0, 1) else 0.08, 7)
        tube(SILVER, [p + n * 0.05, q + n * 0.05], 0.13, 7)


def nose():
    """the glass bow, with the helm behind it"""
    xs = [-46, -48.5, -51, -53.5, -56]
    r = lambda x: polygon(8, W * size(-46) * k_(x), H * size(-46) * k_(x))        # noqa: E731
    k_ = lambda x: 1 - 0.86 * smooth(-46, -58, x) ** 0.8                 # noqa: E731
    g = [[Vector((x, *q)) for q in r(x) + r(x)[:1]] for x in xs]
    for i in range(4):
        for k in range(8):
            c = [g[i][k], g[i + 1][k], g[i + 1][k + 1], g[i][k + 1]]
            o = (c[0] + c[1] + c[2] + c[3]) / 4
            nm = (c[2] - c[0]).cross(c[3] - c[1]).normalized()
            nm = nm if nm.dot(o - Vector((o.x, 0, 0))) > 0 else -nm
            broken = (i, k) in ((1, 0), (2, 0), (1, 7))
            slab(PANE, c, 0.07, nm, 0.5, (12, 12), 0.0, [(0.5, 0.5, 1.25 - 0.25 * i), (rnd.random(), rnd.random(), 0.7)] if broken else ())
    for i, row in enumerate(g):
        tube(SILVER, row + row[1:2], 0.2 if i else 0.42, 8)
    for k in range(8):
        tube(SILVER, [row[k] for row in g], 0.17, 8)
    turned(SILVER, [(0.75, -0.3), (0.85, 0.2), (0.5, 0.9), (0.3, 1.2), (0.25, 3.0), (0.42, 3.3), (0.12, 3.7), (0.04, 7.0)], look(Vector((-56, 0, 0)), (-1, 0, 0), (0, 0, 1)), 18)
    z = DECK
    w = min(q[0] for q in r(-46) if q[0] > 0) + 1.2
    slab(WHITE, [Vector((-45.6, -w, z)), Vector((-52.5, -w * 0.62, z)), Vector((-52.5, w * 0.62, z)), Vector((-45.6, w, z))], 0.25, Vector((0, 0, 1)), 0.5, (6, 6), 0.03)
    tube(FRAME, [Vector((-45.8, 0, z - 0.45)), Vector((-52.0, 0, z - 0.45)), Vector((-55.9, 0, -0.2))], 0.24, 8)
    c = Vector((-49.6, 0, z))
    turned(WHITE, [(0.7, 0), (0.6, 0.15), (0.25, 0.4), (0.22, 0.9), (0.6, 1.15), (0.65, 1.3), (0.1, 1.2)], Matrix.Translation(c), 20)
    turned(GLOW, [(0.03, 1.15), (0.24, 1.3), (0.26, 1.5), (0.03, 1.75)], Matrix.Translation(c), 14)
    for s in (-1, 1):                           # two seats
        F = Matrix.Translation(Vector((-47.6, s * 1.3, z)))
        turned(SILVER, [(0.35, 0), (0.12, 0.12), (0.12, 0.5)], F, 12)
        box(BLUE, F @ Matrix.Translation((0, 0, 0.45)), 0.9, 0.85, 0.18)
        box(BLUE, F @ Matrix.Translation((0.42, 0, 0.5)) @ Matrix.Rotation(0.2, 4, "Y"), 0.16, 0.85, 1.25)


def spine():
    for a, b, f in ((-26.0, -19.0, 0.60), (18.0, 25.0, 0.58)):
        m = (a + b) / 2
        for k in range(8):                      # crossed struts between the collars
            t0 = TAU * (k + 0.5) / 8
            t1 = t0 + (TAU / 8 if k % 2 else -TAU / 8)
            if (a, k) == (18.0, 1):             # one of them is snapped
                p, q = ell(a, t0, f), ell(b, t1, f)
                tube(WHITE, [p, p.lerp(q, 0.16), p.lerp(q, 0.32)], 0.42, 12, torn=True)
                tube(WHITE, [q, q.lerp(p, 0.12), q.lerp(p, 0.24)], 0.42, 12, torn=True)
                continue
            tube(WHITE, [ell(a - 0.2, t0, f), ell(b + 0.2, t1, f)], 0.42, 12)
            for w in (0.1, 0.5, 0.9):
                p = ell(a, t0, f).lerp(ell(b, t1, f), w)
                ring(SILVER, p, ell(b, t1, f) - ell(a, t0, f), 0.44, 0.09, 20, 6)
        xs = steps(a - 0.1, b + 0.1, 4)          # the glass tunnel you walk through
        oct_ = lambda x, r=2.35: [Vector((x, r * math.cos(TAU * (q + 0.5) / 8), r * math.sin(TAU * (q + 0.5) / 8))) for q in range(9)]       # noqa: E731
        for i in range(4):
            for q in range(8):
                u, v = oct_(xs[i]), oct_(xs[i + 1])
                slab(PANE if q not in (4, 5, 6) else BLUE, [u[q], v[q], v[q + 1], u[q + 1]], 0.08, ((u[q] + u[q + 1]) / 2 - Vector((xs[i], 0, 0))).normalized(), 0.5, (3, 3), 0.0)
        for x in xs:
            tube(SILVER, oct_(x, 2.4) + oct_(x, 2.4)[1:2], 0.15, 8)
        for q in range(8):
            tube(SILVER, [oct_(x, 2.42)[q] for x in xs], 0.09, 6)
        slab(FRAME, [Vector((a - 0.5, -1.75, DECK)), Vector((b + 0.5, -1.75, DECK)), Vector((b + 0.5, 1.75, DECK)), Vector((a - 0.5, 1.75, DECK))], 0.2, Vector((0, 0, 1)), 0.5, (12, 6), 0.0)
        for y in (-1.35, 1.35):
            tube(GLOW, [Vector((a, y, DECK + 0.03)), Vector((b, y, DECK + 0.03))], 0.05, 6)
        for k in range(10):                     # lines along the tunnel
            t = TAU * k / 10
            r = 3.0 if a < 0 else 2.75
            tube(FRAME if k % 3 else BLUE, curve([Vector((a - 0.2, r * math.cos(t), r * math.sin(t))), Vector((m, (r + (0.4 if a < 0 else 0)) * math.cos(t + 0.2), (r + (0.4 if a < 0 else 0)) * math.sin(t + 0.2))),
                 Vector((b + 0.2, r * math.cos(t), r * math.sin(t)))], 16), 0.15, 7)
    # the drive core: a burning ring around the tunnel before the stern
    c = Vector((21.5, 0, 0))
    F = look(c, (1, 0, 0), (0, 0, 1))
    ring(GLOW, c, (1, 0, 0), 3.35, 0.55, 60, 8)
    for h, r in ((-1.5, 3.2), (1.5, 3.2)):
        ring(SILVER, F @ Vector((0, 0, h)), (1, 0, 0), r, 0.22, 56, 8)
    for k in range(14):
        t = TAU * k / 14
        tube(SILVER, curve([F @ Vector((r * math.cos(t), r * math.sin(t), h)) for r, h in ((2.4, -2.4), (3.2, -1.5), (4.15, 0), (3.2, 1.5), (2.4, 2.4))], 20), 0.12, 7)
    # a ring of docking claws in the forward gap
    ring(SILVER, (-22.5, 0, 0), (1, 0, 0), 3.7, 0.26, 56, 8)
    for k in range(6):
        t = TAU * k / 6
        d = Vector((0, math.cos(t), math.sin(t)))
        tube(SILVER, [Vector((-22.5, 0, 0)) + d * 2.3, Vector((-22.5, 0, 0)) + d * 3.7], 0.18, 8)
        turned(GLOW, [(0.03, -0.1), (0.24, 0.05), (0.2, 0.4), (0.03, 0.6)], look(Vector((-22.5, 0, 0)) + d * 3.9, d), 10)


def drives():
    """one large engine and three small ones; the upper bell is torn"""
    for y, z, r, hurt in ((0, -0.4, 3.0, False), (0, 4.2, 1.35, True), (4.3, -2.9, 1.35, False), (-4.3, -2.9, 1.35, False)):
        E = look(Vector((42.6, y, z)), (1, 0, 0), (0, 0, 1))
        turned(WHITE, [(r * 0.8, -4.5), (r, -2.5), (r, 0.0), (r * 0.88, 0.8)], E, 32)
        for h, k in ((-0.4, 1.03), (0.3, 1.03), (0.85, 0.9)):
            ring(SILVER, E @ Vector((0, 0, h)), (1, 0, 0), r * k, 0.05 * r + 0.06, 44, 8)
        turned(GLOW, [(r * 0.62, 0.9), (r * 0.55, 1.25), (0.03, 1.6)], E, 28)
        J, I = 65, 13
        prof = curve([(0.68, 0.15, 0), (0.68, 1.1, 0), (0.84, 2.0, 0), (1.02, 2.9, 0), (1.10, 3.5, 0)], I)
        g = [[E @ Vector((r * q.x * math.cos(TAU * j / (J - 1)), r * q.x * math.sin(TAU * j / (J - 1)), r * 0.8 * q.y + 0.3)) for j in range(J)] for q in prof]
        gap = lambda i, j: hurt and i > 5 + 5 * noise.noise(Vector((j * 0.35, 2, 2))) and 6 < j < 34       # noqa: E731
        sheet(SILVER, g, 0.09 * r, lambda i, j, E=E, g=g: (g[i][j] - E @ Vector((0, 0, r * 0.8 * prof[i].y))).normalized(), lambda i, j: not gap(i, j), lambda i, j: 0.62 - 0.035 * i)
        for k in range(16):                     # ribs of the bell
            t = TAU * k / 16
            if hurt and 6 < k * 4 < 34:
                continue
            tube(BLUE, [E @ Vector((r * (q.x + 0.03) * math.cos(t), r * (q.x + 0.03) * math.sin(t), r * 0.8 * q.y + 0.3)) for q in prof], 0.035 * r + 0.02, 6)
        if not hurt:
            ring(WHITE, E @ Vector((0, 0, r * 2.8 + 0.3)), (1, 0, 0), r * 1.1, 0.06 * r + 0.03, 52, 8)
    for k in (0, 2, 4, 6):                      # four short fins on the stern
        pts = [surf(x, k, 0.5, 0.0) for x in (30.0, 41.5)]
        if torn(pts[0][0]) > -0.4:
            continue
        n = pts[1][1]
        a, b = pts[0][0], pts[1][0]
        t = Vector((1, 0, 0)).cross(n).normalized() * 0.22
        out = [a, a.lerp(b, 0.55) + n * 3.4, b + n * 4.6 + Vector((2.6, 0, 0)), b + n * 2.0 + Vector((0.8, 0, 0)), b]
        WHITE.add([p + t for p in out] + [p - t for p in out], [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)] + [(j, j + 5, (j + 1) % 5 + 5, (j + 1) % 5) for j in range(5)], 0.5)
        tube(SILVER, [out[0], out[1], out[2], out[3]], 0.2, 8)
        turned(GLOW, [(0.03, -0.1), (0.2, 0.1), (0.03, 0.6)], look(out[2], (1, 0, 0)), 8)


def rail(points, gap=()):
    """a balustrade through the points on a floor"""
    run = []
    for k, p in enumerate(list(points) + [None]):
        if p is None or k in gap or rough_hole(p) > 0.1:
            if len(run) > 1:
                tube(SILVER, [q + Vector((0, 0, 1.05)) for q in run], 0.06, 7)
                tube(GLOW, [q + Vector((0, 0, 0.6)) for q in run], 0.025, 5)
                for q in run[::2] + [run[-1]]:
                    turned(SILVER, [(0.1, 0), (0.05, 0.1), (0.05, 1.0), (0.09, 1.08), (0.02, 1.18)], Matrix.Translation(q), 8)
            run = []
        else:
            run.append(p)


def desk(x, y, z, turn, wide=1.9):
    F = Matrix.Translation((x, y, z)) @ Matrix.Rotation(turn, 4, "Z")
    turned(WHITE, [(0.6, 0), (0.45, 0.12), (0.22, 0.35), (0.3, 0.85)], F, 14)
    T = F @ Matrix.Translation((0, 0, 0.8)) @ Matrix.Rotation(-0.35, 4, "X")
    box(SILVER, T, wide, 1.0, 0.1)
    box(BLUE, T @ Matrix.Translation((0, 0, 0.09)), wide - 0.2, 0.8, 0.04)
    for q in (-0.5, 0.0, 0.5):
        turned(GLOW, [(0.15, 0), (0.15, 0.05), (0.02, 0.07)], T @ Matrix.Translation((q * wide / 1.9, 0, 0.12)), 12)
    turned(SILVER, [(0.35, 0), (0.1, 0.1), (0.1, 0.42), (0.36, 0.46), (0.36, 0.54), (0.02, 0.56)], F @ Matrix.Translation((0, -1.25, 0)), 14)


def inside():
    hole_ = lambda p, r: (p - STAIR).to_2d().length < r         # noqa: E731
    for a, b, zs in ((-19, 18, (DECK, UPPER)), (-46, -26, (DECK,)), (25, 42, (DECK,))):
        for z in zs:
            I, J = int((b - a) * 3) + 1, 44
            g = [[Vector((x, (2 * j / (J - 1) - 1) * (half(x, z) + 0.12), z)) for j in range(J)] for x in steps(a + 0.2, b - 0.2, I - 1)]
            sheet(FRAME, g, 0.26, lambda i, j: Vector((0, 0, 1)), lambda i, j, g=g, z=z: rough_hole((g[i][j] + g[i + 1][j + 1]) / 2) < 0.42 and not (z == UPPER and hole_((g[i][j] + g[i + 1][j + 1]) / 2, 1.6)),
                  lambda i, j, g=g: 0.62 + 0.12 * ((int(g[i][j].x // 1.4) + int(g[i][j].y // 1.4)) % 2) + 0.12 * noise.noise(g[i][j] * 0.8))
            for y in (-1.35, 1.35):             # guiding lights in the floor
                if z == DECK:
                    run = [Vector((x, y, z + 0.02)) for x in steps(a + 0.4, b - 0.4 if b < 40 else 36, 30)]
                    tube(GLOW, run, 0.045, 5)
            for k in range(int((b - a) / 5)):
                for s in (-1, 1):
                    x = a + 3.4 + 5 * k
                    p = Vector((x, s * half(x, z) * 0.62, z))
                    if rough_hole(p) > 0.15 or (abs(x - GATE) < 1.6 and s < 0) or hole_(p, 2.3):
                        continue
                    h = UPPER - DECK - 0.26 if (a, z) == (-19, DECK) else H * size(x) * (0.924 - 0.541 * max(0, abs(p.y) - 0.383 * W * size(x)) / (0.541 * W * size(x)) * 0.98) - z - 0.35
                    turned(WHITE, [(0.45, 0), (0.4, 0.2), (0.22, 0.4), (0.2, h - 0.6), (0.4, h - 0.2), (0.45, h)], Matrix.Translation(p), 14)
                    for q in (0.3, 0.64):
                        ring(GLOW if q > 0.5 else SILVER, p + Vector((0, 0, h * q)), (0, 0, 1), 0.25, 0.06, 18, 6)
    # floor of the bridge
    wide = lambda x: 4.4 * (0.10 + 0.90 * smooth(-19, -7, x) ** 0.8 * (1 - 0.80 * smooth(2, 17, x))) * 0.86 - 0.1     # noqa: E731
    g = [[Vector((x, (2 * j / 27 - 1) * wide(x), HELM)) for j in range(28)] for x in steps(-10.5, 3.8, 44)]
    sheet(FRAME, g, 0.24, lambda i, j: Vector((0, 0, 1)), lambda i, j: not hole_((g[i][j] + g[i + 1][j + 1]) / 2, 1.6), lambda i, j: 0.62 + 0.12 * ((int(g[i][j].x // 1.4) + int(g[i][j].y // 1.4)) % 2))
    # the winding stair through all three floors
    drop(FRAME, 0, lambda p: hole_(p, 1.75) and 6.6 < p.z < HELM - 0.05)
    turned(WHITE, [(0.42, 0), (0.3, 0.2), (0.17, 0.4), (0.17, HELM - DECK + 0.9), (0.3, HELM - DECK + 1.1), (0.05, HELM - DECK + 1.5)], Matrix.Translation(STAIR + Vector((0, 0, DECK))), 16)
    hand = []
    for k in range(1, 31):
        t = math.radians(26 * k)
        z = DECK + (UPPER - DECK) * k / 16 if k <= 16 else UPPER + (HELM - UPPER) * (k - 16) / 14
        v = [STAIR + Vector((r * math.cos(t + d), r * math.sin(t + d), z + h)) for h in (-0.09, 0.0) for r, d in ((0.12, -0.3), (1.52, -0.26), (1.55, 0.0), (1.52, 0.26), (0.12, 0.3))]
        WHITE.add(v, [(4, 3, 2, 1, 0), (5, 6, 7, 8, 9)] + [(j, (j + 1) % 5, (j + 1) % 5 + 5, j + 5) for j in range(5)], 0.55)
        tube(GLOW, [v[6] - Vector((0, 0, 0.1)), v[7] - Vector((0, 0, 0.1)), v[8] - Vector((0, 0, 0.1))], 0.025, 5)
        p = STAIR + Vector((1.45 * math.cos(t), 1.45 * math.sin(t), z))
        if k not in (15, 16, 17, 30):
            tube(SILVER, [p - Vector((0, 0, 0.03)), p + Vector((0, 0, 1.0))], 0.03, 6)
            hand.append(p + Vector((0, 0, 1.0)))
        if k in (15, 29):
            tube(SILVER, hand, 0.05, 7)
            hand = []
    for z, low in ((UPPER, 0.3), (HELM, 0.75)):
        turned(SILVER, [(1.6, -low), (1.72, -low), (1.72, 0.0), (1.9, 0.02), (1.9, 0.05), (1.6, 0.05), (1.6, -low)], Matrix.Translation(STAIR + Vector((0, 0, z))), 40)
        del SILVER.f[-2:]                       # an open collar, not a lid
        rail([STAIR + Vector((1.8 * math.cos(TAU * k / 24), 1.8 * math.sin(TAU * k / 24), z)) for k in range(25)], (2, 3, 4, 5))
    # pointed gates between the rooms
    for x, z, o in ((-10.46, DECK, lancet(4.2, 4.6)), (12.3, DECK, lancet(4.2, 4.6)), (-12.0, UPPER, lancet(3.2, 3.7)), (9.5, UPPER, lancet(3.2, 3.8)), (-36.0, DECK, lancet(3.2, 3.7)), (33.0, DECK, lancet(3.6, 4.2))):
        tube(SILVER, [Vector((x, y, z + q)) for y, q in o], 0.12, 8)
        tube(WHITE, [Vector((x, y * 1.12, z + q * 1.04)) for y, q in o], 0.26, 10)
        top = max(q for _, q in o)
        turned(GLOW, [(0.03, 0), (0.14, 0.12), (0.03, 0.4)], Matrix.Translation((x - 0.15, 0, z + top - 0.35)), 8)
    # the hall: a round table that shows the stars, benches around it
    c = Vector((3.6, -2.2, DECK))
    turned(WHITE, [(1.0, 0), (0.8, 0.15), (0.45, 0.35), (0.5, 0.75), (1.5, 0.95), (1.55, 1.05), (1.4, 1.1), (0.05, 1.0)], Matrix.Translation(c), 32)
    ring(GLOW, c + Vector((0, 0, 1.08)), (0, 0, 1), 1.2, 0.04, 40, 5)
    turned(GLOW, [(0.02, 1.0), (0.1, 1.1), (0.06, 1.75), (0.26, 1.95), (0.3, 2.15), (0.2, 2.38), (0.02, 2.45)], Matrix.Translation(c), 16)
    for r, tilt in ((0.7, 0.3), (1.0, -0.45), (1.3, 0.15)):
        ring(SILVER, c + Vector((0, 0, 2.15)), (math.sin(tilt), 0.2, math.cos(tilt)), r, 0.028, 44, 6)
        q = c + Vector((0, 0, 2.15))
        tube(SILVER, [q - Vector((0, 0, 1.1)) + Vector((0.12 * r, 0, 0)), q + Vector((r * 0.7, 0.0, -0.75)), q + Vector((0, 0, 0)) + Vector((math.sin(tilt), 0.2, math.cos(tilt))).orthogonal().normalized() * r], 0.02, 5)
    for k in range(5):
        t = TAU * (k + 0.2) / 5
        F = Matrix.Translation(c + Vector((2.5 * math.cos(t), 2.5 * math.sin(t), 0))) @ Matrix.Rotation(t, 4, "Z")
        turned(WHITE, [(0.3, 0), (0.18, 0.1), (0.2, 0.4)], F, 12)
        box(BLUE, F @ Matrix.Translation((0, 0, 0.38)), 0.7, 1.6, 0.14)
    for x, y, t in ((-15.5, 3.0, 0.0), (-15.0, -3.4, math.pi), (-7.8, 6.2, 0.0), (14.8, 3.2, 0.0), (14.8, -3.2, math.pi), (-41, 2.4, 0.0), (-41, -2.4, math.pi), (-32, 4.2, 0.0), (28.5, 3.6, 0.0)):
        desk(x, y, DECK, t)
    # upper floor: sleeping berths along the walls and a bed of plants
    for x, s in ((-9.5, 1), (0.8, -1), (5.2, -1), (13.0, 1), (13.0, -1), (-14.0, -1)):
        y = s * (half(x, UPPER) - 1.35)
        F = Matrix.Translation((x, y, UPPER))
        box(WHITE, F, 2.6, 1.7, 0.45)
        box(BLUE, F @ Matrix.Translation((0.0, 0, 0.44)), 2.4, 1.5, 0.2)
        turned(WHITE, [(0.25, 0), (0.3, 0.1), (0.05, 0.2)], F @ Matrix.Translation((-0.85, 0, 0.62)), 12)
        for q in (-1.3, 1.3):
            tube(SILVER, curve([F @ Vector((q, -s * 0.85, 0)), F @ Vector((q, -s * 0.7, 1.3)), F @ Vector((q, s * 0.1, 2.0))], 12), 0.07, 7)
        tube(SILVER, [F @ Vector((-1.3, s * 0.1, 2.0)), F @ Vector((1.3, s * 0.1, 2.0))], 0.07, 7)
        turned(GLOW, [(0.03, -0.35), (0.12, -0.2), (0.03, 0.02)], F @ Matrix.Translation((0, s * 0.1, 2.0)), 10)
    F = Matrix.Translation((6.2, 0.4, UPPER))
    turned(WHITE, [(1.1, 0), (1.25, 0.5), (1.15, 0.6), (1.0, 0.45), (0.05, 0.45)], F, 8)
    for k in range(26):
        t, r = rnd.uniform(0, TAU), rnd.uniform(0.1, 0.9)
        q = F @ Vector((r * math.cos(t), r * math.sin(t), 0.4))
        e = q + Vector((0.6 * r * math.cos(t), 0.6 * r * math.sin(t), rnd.uniform(0.5, 1.5)))
        tube(FRAME, curve([q, (q + e) / 2 + Vector((0, 0, 0.2)), e], 8), [0.035 - 0.003 * j for j in range(8)], 5)
        if k % 3 == 0:
            turned(WHITE, [(0.02, -0.03), (0.16, 0.05), (0.02, 0.07)], Matrix.Translation(e), 9)
    # the bridge: a curved desk below the forward windows, the captain's seat behind it
    for k in range(5):
        t = math.radians(-50 + 25 * k)
        desk(-5.9 - 2.6 * math.cos(t), 2.6 * math.sin(t), HELM, math.pi / 2 - t, 1.25)
    F = Matrix.Translation((0.2, 0, HELM))
    turned(WHITE, [(1.3, 0), (1.3, 0.2), (1.1, 0.25), (0.05, 0.25)], F, 8)
    box(BLUE, F @ Matrix.Translation((0, 0, 0.55)), 0.9, 1.0, 0.16)
    box(BLUE, F @ Matrix.Translation((0.45, 0, 0.6)) @ Matrix.Rotation(0.2, 4, "Y"), 0.16, 1.0, 1.4)
    turned(SILVER, [(0.4, 0.2), (0.14, 0.32), (0.14, 0.58)], F, 12)
    for s in (-1, 1):
        box(SILVER, F @ Matrix.Translation((-0.1, s * 0.58, 0.5)), 0.8, 0.14, 0.45)
        turned(GLOW, [(0.09, 0), (0.09, 0.06), (0.01, 0.08)], F @ Matrix.Translation((-0.35, s * 0.58, 0.94)), 10)
    # the engine room: a tall burner in a cage, pipes into the stern
    c = Vector((37.6, 0, DECK))
    turned(WHITE, [(1.5, 0), (1.5, 0.3), (1.15, 0.45), (1.05, 0.8)], Matrix.Translation(c), 12)
    turned(GLOW, [(0.7, 0.75), (0.85, 1.3), (0.85, 2.5), (0.6, 3.1)], Matrix.Translation(c), 12)
    turned(WHITE, [(1.0, 3.0), (1.15, 3.3), (1.0, 3.6), (0.8, 5.0)], Matrix.Translation(c), 12)
    for h in (1.0, 1.9, 2.8):
        ring(SILVER, c + Vector((0, 0, h)), (0, 0, 1), 1.02, 0.08, 36, 7)
    for k in range(8):
        t = TAU * k / 8
        d = Vector((math.cos(t), math.sin(t), 0))
        tube(SILVER, [c + d * 1.02 + Vector((0, 0, h)) for h in (0.7, 3.2)], 0.07, 7)
    for s in (-1, 1):
        for q in range(3):
            tube((SILVER, BLUE, WHITE)[q], curve([c + Vector((0.2, s * 1.0, 0.35 + 0.02 * q)), c + Vector((1.2, s * (1.7 + 0.5 * q), 0.5 + 0.6 * q)), c + Vector((4.2, s * (1.6 + 0.5 * q), 0.9 + 0.6 * q))], 20), 0.17, 8)
        rail([Vector((x, s * 2.4, DECK)) for x in steps(34.4, 39.4, 6)])


def gate():
    """the open gate on starboard: wall around it, frame, landing, a leaf slid aside"""
    y0, lo, hi = -W * 0.924, -3.35, 3.35
    o = lancet(2.2, 3.7)

    def free(y, z):             # inside the pointed opening?
        return 0 < z < 3.7 and abs(y) < max((abs(a) for a, q in o if q >= z), default=0)
    I, J = 25, 57
    g = [[Vector((GATE - 1.42 + 2.84 * i / (I - 1), y0 - 0.2, lo + (hi - lo) * j / (J - 1))) for j in range(J)] for i in range(I)]
    sheet(WHITE, g, 0.7, lambda i, j: Vector((0, -1, 0)), lambda i, j: not free((g[i][j].x + g[i + 1][j].x) / 2 - GATE, (g[i][j].z + g[i][j + 1].z) / 2 - DECK), lambda i, j: 0.55)
    at = lambda q, z, y, m=1.0: Vector((GATE + q * m, y, DECK + z * (1 + (m - 1) * 0.5)))         # noqa: E731
    for y in (y0 - 0.28, y0 + 0.55):
        tube(SILVER, [at(q, z, y) for q, z in o], 0.15, 8)
        tube(BLUE, [at(q, z, y, 1.2) for q, z in o], 0.13, 8)
    tube(GLOW, [at(q, z, y0 + 0.12, 0.985) for q, z in o], 0.035, 6)
    slab(FRAME, [Vector((GATE - 1.8, y0 + 0.9, DECK)), Vector((GATE - 1.8, y0 - 3.2, DECK)), Vector((GATE + 1.8, y0 - 3.2, DECK)), Vector((GATE + 1.8, y0 + 0.9, DECK))], 0.24, Vector((0, 0, 1)), 0.6, (8, 8), 0.0)
    for s in (-1, 1):
        tube(SILVER, [Vector((GATE + s * 1.8, y0 - 0.2, DECK - 0.1)), Vector((GATE + s * 1.8, y0 - 3.2, DECK - 0.1))], 0.14, 8)
        tube(SILVER, curve([Vector((GATE + s * 1.6, y0 - 2.8, DECK - 0.15)), Vector((GATE + s * 1.6, y0 - 1.3, DECK - 0.6)), Vector((GATE + s * 1.6, y0 + 0.2, DECK - 1.55))], 12), 0.13, 8)
        rail([Vector((GATE + s * 1.65, y0 - 0.4 - 0.45 * k, DECK)) for k in range(7)])
        turned(GLOW, [(0.03, 0), (0.15, 0.1), (0.15, 0.45), (0.03, 0.6)], Matrix.Translation((GATE + s * 1.65, y0 - 3.1, DECK + 1.1)), 10)


def wounds():
    """bent plates, torn lines and splinters around every hole"""
    for (c, r), sides in zip(WOUND, ((7, 0, 6), (3, 4, 2), (0, 1))):
        a, b = next((a, b) for a, b, _ in PARTS if a <= c[0] <= b)
        found = 0
        for _ in range(6000):
            x, k, s = rnd.uniform(max(a, c[0] - r * 1.2), min(b, c[0] + r * 1.2)), rnd.choice(sides), rnd.random()
            p, n = surf(x, k, s, 0.0)
            if not -0.02 < torn(p) < 0.07 or torn(p - (Vector(c) - p).normalized() * 0.9) > -0.05:
                continue
            found += 1
            if found > 34:
                break
            inward = Vector(c) - p
            inward = (inward - n * inward.dot(n)).normalized()
            if found % 2:
                side = n.cross(inward).normalized()
                w, ln, d = rnd.uniform(0.3, 0.8), rnd.uniform(0.7, 2.0), (inward * 0.55 + n * rnd.uniform(0.3, 1.1)).normalized()
                q = p - inward * 0.9 + n * 0.1
                m = d.cross(side).normalized()
                slab(WHITE if found % 3 else BLUE, [q - side * w, q + d * ln - side * w * 0.5, q + d * ln * 0.8 + side * w * 0.6, q + side * w], 0.14, m, 0.5, (6, 6), 0.03, [(1, rnd.choice((0, 1)), 0.4)])
            else:
                e = p + inward * rnd.uniform(0.6, 2.2) + Vector((0, 0, -rnd.uniform(0.8, 2.6)))
                tube(DARK if found % 4 else SILVER, curve([p - n * 0.2 - inward * 0.3, (p + e) / 2 + n * 0.5, e], 12), rnd.uniform(0.05, 0.11), 6)


def flower():
    """the ship's sign: nine pointed white petals around five lights"""
    for k in (7, 3):
        p, n = surf(-31.5, k, 0.5, 0.25)
        if torn(p) > -0.35:
            p, n = surf(-43.5, k, 0.5, 0.25)
        F = look(p, n, (0, 0, 1))
        r = 1.55 if p.x > -40 else 1.1
        turned(BLUE, [(r, -0.25), (r, 0.1), (r * 0.92, 0.16), (0.02, 0.17)], F, 40)
        ring(SILVER, F @ Vector((0, 0, 0.12)), n, r, 0.1, 48, 7)
        for q in range(9):
            t = TAU * q / 9
            d, e = Vector((math.cos(t), math.sin(t), 0)), Vector((-math.sin(t), math.cos(t), 0))
            ln = r * (0.86 if q % 2 else 0.7)
            v = [d * r * 0.16, d * ln * 0.55 + e * r * 0.15, d * ln, d * ln * 0.55 - e * r * 0.15]
            WHITE.add([F @ (o + Vector((0, 0, h))) for h in (0.12, 0.26) for o in v], [(3, 2, 1, 0), (4, 5, 6, 7)] + [(j, (j + 1) % 4, (j + 1) % 4 + 4, j + 4) for j in range(4)], 0.7)
        for q in range(5):
            t = TAU * q / 5
            turned(GLOW, [(0.09 * r, 0), (0.09 * r, 0.32), (0.01, 0.38)], F @ Matrix.Translation((0.13 * r * math.cos(t), 0.13 * r * math.sin(t), 0)), 10)


def details():
    for a, b, n in PARTS:
        d = (b - a) / n
        for i in range(0, n, 2):                # between the windows: vents, hatches, valves
            x = a + d * (i + 0.5)
            for k in (0, 2, 3, 7, 4, 6):
                p, n_ = surf(x, k, 0.5)
                if torn(p) > -0.45 or (abs(x + 31.5) < 2.2 and k in (3, 7)) or (k == 3 and a == -19 and i in (4, 10)):
                    continue
                F = look(p, n_, (0, 0, 1) if k in (0, 2, 3, 7) else (1, 0, 0))
                kind = rnd.choice(("vent", "hatch", "pipes", "dome")) if k in (0, 2, 3, 7) else rnd.choice(("dome", "vent"))
                if kind == "vent":
                    box(FRAME, F @ Matrix.Translation((0, 0, -0.1)), 1.9, 1.5, 0.16)
                    for q in range(6):
                        box(SILVER, F @ Matrix.Translation((-0.75 + 0.3 * q, 0, 0.02)) @ Matrix.Rotation(0.6, 4, "Y"), 0.07, 1.4, 0.28)
                elif kind == "hatch":
                    turned(WHITE, [(0.95, -0.15), (0.95, 0.12), (0.8, 0.2), (0.02, 0.22)], F, 8)
                    ring(SILVER, F @ Vector((0, 0, 0.2)), n_, 0.5, 0.06, 26, 6)
                    for q in range(8):
                        t = TAU * (q + 0.5) / 8
                        turned(SILVER, [(0.07, 0), (0.07, 0.24), (0.02, 0.27)], F @ Matrix.Translation((0.82 * math.cos(t), 0.82 * math.sin(t), 0)), 6)
                elif kind == "pipes":
                    for q in range(3):
                        y = -0.4 + 0.4 * q
                        tube(SILVER if q % 2 else BLUE, curve([F @ Vector((-1.1, y, -0.2)), F @ Vector((-0.85, y, 0.22)), F @ Vector((0.85, y, 0.22)), F @ Vector((1.1, y, -0.2))], 14), 0.11, 7)
                    for q in (-0.45, 0.45):
                        box(WHITE, F @ Matrix.Translation((q, 0, -0.1)), 0.18, 1.3, 0.38)
                else:
                    turned(WHITE, [(0.8, -0.15), (0.75, 0.15), (0.5, 0.5), (0.2, 0.62), (0.18, 0.85), (0.02, 0.9)], F, 18)
                    ring(SILVER, F @ Vector((0, 0, 0.12)), n_, 0.8, 0.07, 28, 6)
        for k, s in ((7, 0.06), (7, 0.94), (3, 0.06), (3, 0.94), (6, 0.5), (4, 0.5), (0, 0.9), (2, 0.1)):       # lines along the hull
            run = []
            for q in range(61):
                x = a + 0.6 + (b - a - 1.2) * q / 60
                p, _ = surf(x, k, s, 0.42)
                if torn(p) > -0.12 or q == 60:
                    if len(run) > 6:
                        tube(SILVER if k in (3, 7) else BLUE, run, 0.12, 7, torn=True)
                        for j in range(4, len(run) - 2, 9):
                            ring(SILVER, run[j], run[j + 1] - run[j - 1], 0.17, 0.06, 14, 5)
                    run = []
                else:
                    run.append(p)
    for x in (10.88,):                      # the gates on starboard, with a landing
        p, n = surf(x, 3, 0.5, 0.26)
        F = look(p - Vector((0, 0, 1.8)), n, (0, 0, 1))
        window(F, 2.0, 3.7, "dunkel")
        tube(SILVER, [F @ Vector((z * 1.1 - 0.05, y * 1.75, 0.3)) for y, z in lancet(2.0, 3.7)], 0.16, 8)
        box(WHITE, F @ Matrix.Translation((-0.35, 0, -0.3)), 0.25, 3.6, 2.2)
        for s in (-1, 1):
            turned(GLOW, [(0.03, -0.1), (0.14, 0.05), (0.14, 0.5), (0.03, 0.65)], F @ Matrix.Translation((0.9, s * 1.95, 0)), 10)
            tube(SILVER, curve([F @ Vector((-0.4, s * 1.6, 1.7)), F @ Vector((-1.0, s * 1.6, 1.0)), F @ Vector((-1.9, s * 1.6, -0.2))], 10), 0.12, 7)
    for x, ln, y in ((-6.0, 8.0, 0.0), (-2.5, 5.0, 0.9), (30.0, 6.0, -1.2), (-29.5, 4.5, 0.0)):        # antennae
        z = 6.6 + 4.7 if -19 < x < 10 else H * size(x) * 0.92
        p = Vector((x, y, z))
        turned(WHITE, [(0.6, -0.6), (0.55, 0.2), (0.25, 0.6)], Matrix.Translation(p), 14)
        tube(SILVER, [p, p + Vector((0.6, 0, ln * 0.5)), p + Vector((1.6, 0, ln))], [0.13, 0.09, 0.05], 8)
        for q in (0.35, 0.55, 0.75):
            c = p + Vector((0.6 * q * 2 if q < 0.5 else 0.6 + (q - 0.5) * 2, 0, ln * q))
            tube(SILVER, [c - Vector((0, 0.9 * (1.1 - q), 0)), c + Vector((0, 0.9 * (1.1 - q), 0))], 0.05, 6)
        turned(GLOW, [(0.02, -0.05), (0.12, 0.1), (0.02, 0.4)], Matrix.Translation(p + Vector((1.6, 0, ln))), 8)


VIEWS = {   # eye, look, lens
    "gesamt": ((-88, 84, 30), (-5, 0, 0.5), 35),
    "seite": ((-4, 130, 10), (-4, 0, 1), 36),
    "bug": ((-72, 21, 9), (-38, 0, 0.5), 33),
    "wunde": ((-3, 32, 8), (3, 4, 1.5), 32),
    "heck": ((72, 36, 17), (28, 0, 0.5), 32),
    "steuerbord": ((-62, -58, -16), (-8, 0, 0.5), 33),
    "tor": ((-15, -25, 3), (-5, -7, 0), 34),
    "halle": ((-9.6, 2.6, 0.7), (8, -2.6, 0.2), 16),
    "tunnel": ((-27.5, 0.3, 0.2), (-10, 0, -0.1), 17),
    "oberdeck": ((12.6, 0.8, 5.2), (-6, -1.4, 4.6), 16),
    "bruecke": ((1.9, 1.7, 9.9), (-9, -0.3, 9.3), 16),
    "maschinenraum": ((26.2, 1.4, 0.5), (39, -0.6, 0.6), 17),
    "kanzel": ((-41.5, 0.4, 0.5), (-54, 0, -0.5), 17),
    "weltall": ((-80, 66, -16), (-8, 0, 1), 32),
}


def space():
    """stars and a far sun, only for the picture "weltall" """
    t = bpy.context.scene.world.node_tree
    N, K = t.nodes, t.links
    co, v = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeTexVoronoi")
    v.inputs["Scale"].default_value = 160
    r = N.new("ShaderNodeMapRange")
    r.inputs[1].default_value, r.inputs[2].default_value, r.inputs[3].default_value, r.inputs[4].default_value = 0.03, 0.09, 1.0, 0.0
    m, n = N.new("ShaderNodeMath"), N.new("ShaderNodeMix")
    m.operation = "MULTIPLY"
    sp = N.new("ShaderNodeSeparateColor")
    n.data_type = "RGBA"
    n.inputs[6].default_value, n.inputs[7].default_value = (0.012, 0.016, 0.032, 1), (2.2, 2.3, 2.6, 1)
    K.new(co.outputs["Generated"], v.inputs["Vector"])
    K.new(v.outputs["Distance"], r.inputs[0])
    K.new(v.outputs["Color"], sp.inputs[0])
    K.new(r.outputs[0], m.inputs[0])
    K.new(sp.outputs[0], m.inputs[1])
    K.new(m.outputs[0], n.inputs[0])
    K.new(n.outputs[2], N["Background"].inputs[0])
    bpy.data.objects["Sonne"].rotation_euler = [math.radians(a) for a in (64, 0, 150)]


def pictures(s, cam, names):
    px = int(opt("--px", 960))
    s.render.resolution_x, s.render.resolution_y = px, px * 9 // 16
    for name in names:
        eye, at, cam.data.lens = VIEWS[name]
        if name == "weltall":
            space()
        cam.location, cam.rotation_euler = eye, (Vector(at) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
        s.render.filepath = os.path.join(OUT, f"edelweiss_{name}.png")
        bpy.ops.render.render(write_still=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    blend = os.path.join(OUT, "edelweiss.blend")
    if "--nur-bilder" in ARGS:
        bpy.ops.wm.open_mainfile(filepath=blend)
        s = bpy.context.scene
        s.cycles.samples = int(opt("--samples", 24))
        return pictures(s, s.camera, opt("--bilder", ",".join(VIEWS)).split(","))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for part in (hulls, nose, spine, drives, inside, gate, wounds, flower, details):
        part()
    make()
    for o in bpy.data.objects:
        o.name = o.name.replace("Wacholder", "Edelweiss")
    for m in bpy.data.materials:
        m.name = m.name.replace("Wacholder", "Edelweiss")
    s, cam = stage()
    spots = [(-14, 0, 2.2, 420), (0, 1.5, 2.2, 520), (8, 0, 2.2, 520), (15, 0, 2.2, 320), (-9, 0.5, 6.4, 380), (7.5, 0, 6.4, 420), (-6.0, 1.2, 10.0, 170), (1.5, 0.5, 10.4, 170),
             (-42, 0, 1.6, 220), (-32, 0, 2.6, 380), (29, 0, 2.6, 380), (34.5, 0, 3.0, 300), (-48.6, 0, 1.2, 90), (21.5, 0, 4.9, 120), (-22.5, 0, 1.6, 35), (21.5, 0, 1.6, 35)]
    sun = bpy.data.objects["Sonne"].data
    sun.color, sun.energy = (1.0, 0.975, 0.94), 3.4
    for o in [o for o in bpy.data.objects if o.name.startswith("Glutlicht")]:
        bpy.data.objects.remove(o)
    for i, (*p, power) in enumerate(spots):
        d = bpy.data.lights.new("Bordlicht", "POINT")
        d.energy, d.color, d.shadow_soft_size = power, (0.80, 0.95, 1.0) if i % 3 else (1.0, 0.90, 0.78), 0.35
        o = bpy.data.objects.new("Bordlicht", d)
        o.location = p
        bpy.context.collection.objects.link(o)
    eye, at, cam.data.lens = VIEWS["gesamt"]
    cam.location, cam.rotation_euler = eye, (Vector(at) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True)
    print("gespeichert", os.path.getsize(blend) // 1024, "kB", flush=True)
    if "--obj" in ARGS:         # one mesh for tools/lose_check.py
        bpy.ops.wm.obj_export(filepath=os.path.join(OUT, "edelweiss.obj"), export_uv=False)


main()
