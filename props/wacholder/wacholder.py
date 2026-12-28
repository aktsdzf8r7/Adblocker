# -*- coding: utf-8 -*-
"""
The "Wacholder", an original Nomai ship for these mods: a long keeled hull that carries a hall, a tower and a bridge, built
the way the Nomai of these mods build their houses. Own name, own shape; not a copy of any ship of the game.

    blender -b -P props/wacholder/wacholder.py -- out_folder [--obj]                                   builds wacholder.blend
    blender -b -P props/wacholder/wacholder.py -- out_folder --nur-bilder [--bilder name,name] [--px 960]   renders it

The bow points to -x, z is up, the deck lies at z = 0, metres. 104 m long.
"""
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

ARGS = sys.argv[sys.argv.index("--") + 1:]
OUT = os.path.abspath(ARGS[0])
opt = lambda k, d: ARGS[ARGS.index(k) + 1] if k in ARGS else d     # noqa: E731
rnd = random.Random(1207)
TAU = math.tau
BUILT = {}


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------------------------------------ mesh helpers
class Mesh:
    """Collects vertices and faces of one material; `tint` is a grey value per vertex (dirt, age, variation)."""
    def __init__(self, name):
        self.name, self.v, self.f, self.c = name, [], [], []
        BUILT[name] = self

    def add(self, verts, faces, tint=0.5):
        n = len(self.v)
        self.v += [tuple(p) for p in verts]
        self.c += list(tint) if hasattr(tint, "__len__") else [tint] * len(verts)
        self.f += [tuple(i + n for i in f) for f in faces]


STONE, COPPER, ROOF, FRAME, GLOW, DARK, PANE = (Mesh(n) for n in ("Rumpf", "Kupfer", "Dach", "Spanten", "Licht", "Innen", "Glas"))


def frames(points):
    """parallel transport: tangent, normal, binormal at every point"""
    p = [Vector(q) for q in points]
    t = [(p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]).normalized() for i in range(len(p))]
    n = t[0].orthogonal().normalized()
    out = []
    for i, a in enumerate(t):
        n = (n - a * n.dot(a)).normalized()
        out.append((p[i], a, n, a.cross(n)))
    return out


def tube(mesh, points, radius, seg=10, tint=0.5, squash=1.0, torn=False):
    """radius: number or one per point. torn: the end is ripped open, with long splinters, and hollow."""
    fr = frames(points)
    rad = [radius] * len(fr) if isinstance(radius, (int, float)) else list(radius)
    v, f = [], []
    for (p, a, n, b), r in zip(fr, rad):
        v += [p + n * (r * math.cos(TAU * k / seg)) + b * (r * squash * math.sin(TAU * k / seg)) for k in range(seg)]
    for i in range(len(fr) - 1):
        f += [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k) for k in range(seg)]
    f.append(tuple(reversed(range(seg))))
    last = (len(fr) - 1) * seg
    if not torn:
        f.append(tuple(last + k for k in range(seg)))
    else:
        p, a, n, b = fr[-1]
        r = rad[-1]
        jag = [r * (0.3 + 1.9 * rnd.random() ** 2) for _ in range(seg)]
        o = len(v)
        for k in range(seg):
            w = TAU * k / seg
            v.append(p + a * jag[k] + (n * math.cos(w) + b * math.sin(w)) * r * rnd.uniform(0.9, 1.25))
        for k in range(seg):
            w = TAU * k / seg
            v.append(p + a * jag[k] * 0.92 + (n * math.cos(w) + b * math.sin(w)) * r * 0.78)
        for k in range(seg):
            w = TAU * k / seg
            v.append(p - a * r * 1.6 + (n * math.cos(w) + b * math.sin(w)) * r * 0.74)
        v.append(p - a * r * 1.6)
        for k in range(seg):
            m = (k + 1) % seg
            f += [(last + k, last + m, o + m, o + k), (o + k, o + m, o + seg + m, o + seg + k),
                  (o + seg + k, o + seg + m, o + 2 * seg + m, o + 2 * seg + k), (o + 2 * seg + k, o + 2 * seg + m, o + 3 * seg)]
    mesh.add(v, f, tint)
    return fr


def curve(keys, n):
    """Catmull-Rom through the keys"""
    k = [Vector(q) for q in keys]
    k = [k[0] * 2 - k[1]] + k + [k[-1] * 2 - k[-2]]
    out = []
    for i in range(n):
        t = i / (n - 1) * (len(k) - 3)
        j = min(int(t), len(k) - 4)
        u = t - j
        a, b, c, d = k[j:j + 4]
        out.append(((b * 2) + (c - a) * u + (a * 2 - b * 5 + c * 4 - d) * u * u + (b * 3 - a - c * 3 + d) * u ** 3) * 0.5)
    return out


def ring(mesh, centre, axis, r, thick, seg=40, sec=8, tint=0.5, squash=1.0, a0=0.0, a1=TAU):
    axis = Vector(axis).normalized()
    u = axis.orthogonal().normalized()
    w = axis.cross(u)
    full = abs(a1 - a0 - TAU) < 1e-6
    v, f = [], []
    n = seg if full else seg + 1
    for i in range(n):
        a = a0 + (a1 - a0) * i / seg
        d = u * math.cos(a) + w * math.sin(a)
        for k in range(sec):
            b = TAU * k / sec
            v.append(Vector(centre) + d * (r + thick * math.cos(b)) + axis * (thick * squash * math.sin(b)))
    for i in range(seg):
        j = (i + 1) % n
        f += [(i * sec + k, j * sec + k, j * sec + (k + 1) % sec, i * sec + (k + 1) % sec) for k in range(sec)]
    if not full:
        f += [tuple(range(sec)), tuple((n - 1) * sec + k for k in reversed(range(sec)))]
    mesh.add(v, f, tint)


def turned(mesh, profile, frame, seg=24, tint=0.5):
    """profile (radius, height) around the frame's z"""
    v, f = [], []
    for r, h in profile:
        v += [frame @ Vector((r * math.cos(TAU * k / seg), r * math.sin(TAU * k / seg), h)) for k in range(seg)]
    for i in range(len(profile) - 1):
        f += [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k) for k in range(seg)]
    f += [tuple(reversed(range(seg))), tuple((len(profile) - 1) * seg + k for k in range(seg))]
    mesh.add(v, f, tint)


def sheet(mesh, grid, thick, normal, keep=None, tint=None):
    """A solid plate from a grid[i][j] of points. normal(i, j) points outwards; keep(i, j) decides which cells remain."""
    I, J = len(grid), len(grid[0])
    cells = {(i, j) for i in range(I - 1) for j in range(J - 1) if keep is None or keep(i, j)}
    used = sorted({(i + a, j + b) for i, j in cells for a in (0, 1) for b in (0, 1)})
    at = {q: k for k, q in enumerate(used)}
    n = len(used)
    v = [grid[i][j] for i, j in used] + [grid[i][j] - normal(i, j) * thick for i, j in used]
    f = []
    for i, j in cells:
        a, b, c, d = at[i, j], at[i + 1, j], at[i + 1, j + 1], at[i, j + 1]
        f += [(a, b, c, d), (d + n, c + n, b + n, a + n)]
        for p, q, near in ((b, a, (i, j - 1)), (c, b, (i + 1, j)), (d, c, (i, j + 1)), (a, d, (i - 1, j))):
            if near not in cells:
                f.append((p, q, q + n, p + n))
    t = [tint(i, j) for i, j in used] if tint else [0.5] * n
    mesh.add(v, f, t + [x * 0.6 for x in t])


def pieces(I, J, keep):
    """the connected pieces of a sheet, as sets of cells"""
    left = {(p, q) for p in range(I - 1) for q in range(J - 1) if keep(p, q)}
    while left:
        piece, todo = set(), [left.pop()]
        while todo:
            p, q = todo.pop()
            piece.add((p, q))
            for o in ((p + 1, q), (p - 1, q), (p, q + 1), (p, q - 1)):
                if o in left:
                    left.remove(o)
                    todo.append(o)
        yield piece


def look(p, z, x=None):
    z = Vector(z).normalized()
    x = Vector(x) if x is not None else z.orthogonal()
    x = (x - z * x.dot(z)).normalized()
    return Matrix.Translation(p) @ Matrix((x, z.cross(x), z)).transposed().to_4x4()


def spiral(p, n, size, up=(0, 0, 1), turns=2.4, mesh=COPPER):
    F = look(p, n, up)
    pts = []
    for k in range(46):
        q = k / 45
        r = size * (1 - q) ** 1.25 + 0.04 * size
        pts.append(F @ Vector((r * math.cos(q * turns * TAU), r * math.sin(q * turns * TAU), 0.0)))
    tube(mesh, pts, [0.06 * size * (1 - 0.6 * k / 45) + 0.015 for k in range(46)], 6, 0.55)


# ------------------------------------------------------------------------------------------------ the hull
X0, X1 = -52.0, 46.0


def beam(x):
    """half the width at the deck"""
    u = (x - X0) / (X1 - X0)
    return 9.2 * smooth(-0.02, 0.42, u) ** 0.8 * (1 - 0.32 * smooth(0.72, 1.0, u)) + 0.25


def depth(x):
    u = (x - X0) / (X1 - X0)
    return 9.6 * smooth(-0.06, 0.36, u) ** 0.75 * (1 - 0.42 * smooth(0.70, 1.0, u)) + 0.6


def sheer(x):
    """the deck rises towards the bow and a little towards the stern"""
    return 5.2 * smooth(-22, -56, x) ** 1.3 + 1.2 * smooth(28, 48, x)


def hull(x, t, off=0.0):
    """t = 0 at the port edge of the deck, 0.5 at the keel, 1 at the starboard edge"""
    a = math.pi * t
    c, s = math.cos(a), math.sin(a)
    w, d = beam(x), depth(x)
    y = w * math.copysign(abs(c) ** 0.72, c) * (1 + 0.05 * s)
    z = sheer(x) - d * s ** 1.15
    p = Vector((x, y, z))
    return p + hull_normal(x, t) * off if off else p


def hull_normal(x, t):
    e, t = 1e-3, min(max(t, 0.004), 0.996)
    n = (hull(x, t + e) - hull(x, t - e)).cross(hull(x + 0.05, t) - hull(x - 0.05, t))
    n.normalize()
    mid = Vector((x, 0, sheer(x) - depth(x) * 0.35))
    return n if n.dot(hull(x, t) - mid) > 0 else -n


HOLES = [(12.0, 0.16, 8.5, 0.15), (-17.0, 0.82, 6.5, 0.13), (31.0, 0.74, 5.5, 0.16), (-34.0, 0.30, 4.0, 0.12)]     # x, t, size along, size around


def hole(x, t):
    """> 0 where the hull is broken open"""
    v = max(1 - math.hypot((x - a) / la, (t - b) / lb) for a, b, la, lb in HOLES)
    p = hull(x, t)
    return v + 0.35 * noise.noise(p * 0.28) + 0.15 * noise.noise(p * 0.9)


def slab(mesh, corners, thick, normal, tone=0.5, n=(5, 5), bevel=0.06, gone=(), rough=0.0):
    """A dressed plate between four corners, slightly rounded off; gone: corners that broke away."""
    I, J = n
    g = []
    for i in range(I):
        g.append([])
        for j in range(J):
            s, t = i / (I - 1), j / (J - 1)
            p = corners[0].lerp(corners[1], s).lerp(corners[3].lerp(corners[2], s), t)
            edge = i in (0, I - 1) or j in (0, J - 1)
            g[-1].append(p - normal * (bevel if edge else 0.0) + normal * (rough * noise.noise(p * 1.3)))

    def keep(i, j):
        for a, b, r in gone:
            q = g[i][j].lerp(g[i + 1][j + 1], 0.5)
            c = corners[0].lerp(corners[1], a).lerp(corners[3].lerp(corners[2], a), b)
            if (q - c).length < r + 0.25 * noise.noise(q * 2.1):
                return False
        return True
    sheet(mesh, g, thick, lambda i, j: normal, keep, lambda i, j: tone + 0.14 * noise.noise(g[i][j] * 0.6))


def the_hull():
    rows = 22                       # courses from edge to edge, the panels of neighbouring courses are staggered
    for r in range(rows):
        t0, t1 = r / rows + 0.0012, (r + 1) / rows - 0.0012
        x = X0 + 0.6 + (r % 2) * 1.9
        while x < X1 - 0.4:
            ln = rnd.choice((3.2, 3.8, 4.6))
            e = min(x + ln, X1)
            xm, tm = (x + e) / 2, (t0 + t1) / 2
            w = hole(xm, tm)
            if w > 0.10 or (w > -0.12 and rnd.random() < 0.3) or rnd.random() < 0.012:
                x = e
                continue
            loose = w > -0.3 and rnd.random() < 0.45
            I, J = 9, 5
            tone = 0.5 + rnd.uniform(-0.13, 0.13)
            tip = rnd.uniform(0.1, 0.45) if loose else rnd.uniform(0, 0.03)
            g = []
            for i in range(I):
                g.append([])
                for j in range(J):
                    s, q = i / (I - 1), j / (J - 1)
                    xx, tt = x + 0.05 + (e - x - 0.1) * s, t0 + (t1 - t0) * q
                    edge = i in (0, I - 1) or j in (0, J - 1)
                    g[-1].append(hull(xx, tt, 0.16 - (0.05 if edge else 0) + tip * s * s))
            nm = hull_normal(xm, tm)
            chip = rnd.choice(((0, 0), (0, J - 2), (I - 2, 0), (I - 2, J - 2))) if rnd.random() < 0.28 else (-9, -9)
            sheet(STONE, g, 0.16, lambda i, j, nm=nm: nm, lambda i, j, chip=chip: abs(i - chip[0]) / 2 + abs(j - chip[1]) > 0.9, lambda i, j, g=g, tone=tone: tone + 0.18 * noise.noise(g[i][j] * 0.45))
            x = e
    I, J = 230, 110                 # inner skin with ragged holes

    def skin(i, j):
        x, t = X0 + 0.8 + (X1 - X0 - 1.0) * i / (I - 1), 0.002 + 0.996 * j / (J - 1)
        if abs(hole(x, t) - 0.16) < 0.3 and 0 < j < J - 1:
            x += 0.25 * noise.noise(Vector((i * 1.3, j * 1.3, 4)))
            t += 0.0035 * noise.noise(Vector((j * 1.3, i * 1.3, 9)))
        return hull(x, t, -0.12)
    g = [[skin(i, j) for j in range(J)] for i in range(I)]
    sheet(DARK, g, 0.16, lambda i, j: hull_normal(X0 + 0.8 + (X1 - X0 - 1.0) * i / (I - 1), j / (J - 1)),
          lambda i, j: hole(X0 + 0.8 + (X1 - X0 - 1.0) * (i + 0.5) / (I - 1), (j + 0.5) / (J - 1)) < 0.16, lambda i, j: 0.45 + 0.2 * noise.noise(g[i][j] * 0.4))
    for k in range(27):             # frames
        x = X0 + 4.5 + k * 3.5
        run, runs = [], []
        for j in range(81):
            t = j / 80
            if hole(x, t) > 0.62:
                runs.append(run)
                run = []
                continue
            run.append(hull(x, t, -0.5 - 0.5 * max(0, hole(x, t))))
        for q in runs + [run]:
            if len(q) > 4:
                tube(FRAME, q, 0.26, 8, 0.5, 1.5, torn=bool(runs))
    for t in (0.0, 1.0):            # copper gunwale along the deck, inlays along the flanks
        for off, r in ((0.12, 0.42), (0.34, 0.16)):
            tube(COPPER, [hull(X0 + 0.4 + (X1 - X0 - 0.4) * k / 119, t) + Vector((0, (1 if t == 0 else -1) * off, 0.05 + off * 0.7)) for k in range(120)], r, 10, 0.5)
    for t in (0.136, 0.864, 0.318, 0.682):
        run = []
        for k in range(161):
            x = X0 + 1.5 + (X1 - X0 - 2.2) * k / 160
            if k == 160 or hole(x, t) > -0.02:
                if len(run) > 4:
                    tube(COPPER, run, 0.15, 7, 0.5, torn=True)
                run = []
            else:
                run.append(hull(x, t, 0.2))
    # the keel: a deep fin of copper with crystals in brackets that carry the ship
    kx = [X0 + 0.4 + (X1 - X0 - 3) * k / 79 for k in range(80)]
    low = [hull(x, 0.5) - Vector((0, 0, 0.3)) for x in kx]
    tube(COPPER, low, [0.45 + 0.35 * smooth(0, 14, k) for k in range(80)], 12, 0.45, 1.0)
    stem = curve([hull(X0 + 0.5, 0.5), Vector((X0 - 2.2, 0, 5.0)), Vector((X0 - 4.6, 0, 9.2)), Vector((X0 - 3.6, 0, 12.4)), Vector((X0 - 1.6, 0, 12.6)), Vector((X0 - 1.3, 0, 11.2))], 60)
    tube(COPPER, stem, [0.8 - 0.0105 * k for k in range(60)], 14, 0.55)
    tube(STONE, [p + Vector((0.5, 0, -0.1)) for p in stem[:26]], [0.95 - 0.02 * k for k in range(26)], 12, 0.5)
    for k in range(9):
        x = -30 + 7.6 * k
        p = hull(x, 0.5) + Vector((0, 0, -0.6))
        if k == 5:
            continue
        turned(COPPER, [(1.2, 0.5), (1.35, 0.1), (1.0, -0.35), (0.75, -0.5)], Matrix.Translation(p), 20, 0.5)
        for w in range(4):
            a = TAU * (w + 0.5) / 4
            tube(COPPER, curve([p + Vector((0.9 * math.cos(a), 0.9 * math.sin(a), -0.3)), p + Vector((1.25 * math.cos(a), 1.25 * math.sin(a), -1.5)), p + Vector((0.45 * math.cos(a), 0.45 * math.sin(a), -2.7))], 10), 0.11, 6, 0.5)
        ring(COPPER, p + Vector((0, 0, -2.65)), (0, 0, 1), 0.46, 0.12, 20, 6)
        turned(GLOW if k not in (2, 6) else PANE, [(0.05, -0.3), (0.55, -0.7), (0.75, -1.5), (0.4, -2.5), (0.04, -3.2)], Matrix.Translation(p), 6)


# ------------------------------------------------------------------------------------------------ deck
def the_deck():
    y_, x = 1.55, X0 + 3
    while x < X1 - 0.4:
        e = min(x + 2.6, X1 - 0.2)
        half = min(beam(x), beam(e)) - 0.15
        n = max(1, int(half * 2 / y_ / 1.5))
        for k in range(n):
            a, b = -half + 2 * half * k / n + 0.03, -half + 2 * half * (k + 1) / n - 0.03
            m = Vector(((x + e) / 2, (a + b) / 2, 0))
            d = min(math.hypot((m.x - 12) / 6.5, (m.y - 7.6) / 3.6), math.hypot((m.x + 17) / 4.5, (m.y + 7.5) / 3.0), math.hypot((m.x - 37) / 3.2, (m.y - 3.5) / 2.4)) + 0.25 * noise.noise(m * 0.5)
            if d < 0.85 or (d < 1.15 and rnd.random() < 0.3):
                continue
            z = [Vector((0, 0, sheer(q) + 0.12 + rnd.uniform(-0.02, 0.02))) for q in (x, e)]
            slab(STONE, [Vector((x + 0.03, a, 0)) + z[0], Vector((e - 0.03, a, 0)) + z[1], Vector((e - 0.03, b, 0)) + z[1], Vector((x + 0.03, b, 0)) + z[0]], 0.2, Vector((0, 0, 1)), 0.42 + rnd.uniform(-0.12, 0.12), (4, 4), 0.03,
                 [(rnd.choice((0, 1)), rnd.choice((0, 1)), 0.5)] if rnd.random() < 0.2 or d < 1.4 else ())
        x = e
    for k in range(27):             # beams under the deck
        x = X0 + 4.5 + k * 3.5
        w = beam(x) - 0.2
        tube(FRAME, [Vector((x, y, sheer(x) - 0.32)) for y in np.linspace(-w, w, 6)], 0.24, 6, 0.5)
    for y in (-0.42, 0.0, 0.42):       # stringers below the planks
        tube(FRAME, [Vector((x, y * beam(x) * 1.2, sheer(x) - 0.25)) for x in np.linspace(X0 + 4, X1 - 1, 60)], 0.2, 6, 0.5)
    # lower deck, seen through the holes
    I, J = 80, 14
    g = [[Vector((-38 + 78 * i / (I - 1), (2 * j / (J - 1) - 1) * (beam(-38 + 78 * i / (I - 1)) * 0.93 - 0.3), sheer(-38 + 78 * i / (I - 1)) - 3.9)) for j in range(J)] for i in range(I)]
    sheet(DARK, g, 0.22, lambda i, j: Vector((0, 0, 1)), None, lambda i, j: 0.55 + 0.25 * noise.noise(g[i][j] * 0.7))
    for k in range(9):              # columns between the decks, with lamps
        for s in (-1, 1):
            x = -28 + 7.5 * k
            p = Vector((x, s * beam(x) * 0.5, sheer(x) - 3.9))
            turned(FRAME, [(0.5, 0), (0.45, 0.25), (0.25, 0.5), (0.22, 2.9), (0.4, 3.3), (0.5, 3.7)], Matrix.Translation(p), 12)
            if (k + s) % 3 == 0:
                turned(GLOW, [(0.02, 0), (0.2, 0.15), (0.24, 0.5), (0.02, 0.75)], Matrix.Translation(p + Vector((0.0, -s * 0.34, 2.0))), 10)
    for side in (-1, 1):            # railing with gaps
        run = []
        for k in range(121):
            x = X0 + 4 + (X1 - X0 - 5) * k / 120
            y = side * (beam(x) - 0.45)
            out = k == 120 or hole(x, 0.03 if side > 0 else 0.97) > -0.25 or (side > 0 and -9.5 < x < -4.5) or 88 < k < 93
            if not out:
                run.append(Vector((x, y, sheer(x) + 0.1)))
                continue
            if len(run) > 3:
                for h, r in ((1.25, 0.09), (0.75, 0.045), (0.4, 0.045)):
                    tube(COPPER, [p + Vector((0, 0, h)) for p in run], r, 7, 0.5)
                for p in run[::3] + [run[-1]]:
                    turned(COPPER, [(0.2, 0), (0.18, 0.12), (0.08, 0.22), (0.075, 1.1), (0.15, 1.2), (0.15, 1.36), (0.03, 1.55)], Matrix.Translation(p), 10, 0.5)
            run = []


# ------------------------------------------------------------------------------------------------ houses
def lancet(w, h, n=8):
    """outline of a pointed arch, foot in the middle: from the right foot over the point to the left foot"""
    spring = h - w * 0.92
    r = w * 1.06
    pts = [(w / 2, 0.0), (w / 2, spring)]
    top = math.acos((r - w / 2) / r)
    for k in range(1, n + 1):
        a = top * k / n
        pts.append((w / 2 - r + r * math.cos(a), spring + r * math.sin(a) * (h - spring) / (r * math.sin(top))))
    return pts + [(-x, z) for x, z in reversed(pts[:-1])]


def window(F, w, h, kind="licht"):
    """F: origin at the sill, z outwards, x up. A lancet with two frames, a mullion and glass."""
    o = lancet(w, h)
    at = lambda x, z, d, m=1.0: F @ Vector((z * (1 + (m - 1) * w / h) - (m - 1) * w * 0.35, x * m, d))        # noqa: E731
    tube(STONE, [at(x, z, 0.12, 1.42) for x, z in o] + [at(*o[0], 0.12, 1.42)], 0.2, 8, 0.55)
    tube(COPPER, [at(x, z, 0.2, 1.12) for x, z in o] + [at(*o[0], 0.2, 1.12)], 0.1, 7, 0.5)
    (GLOW if kind == "licht" else DARK).add([at(x, z, 0.06) for x, z in o], [tuple(range(len(o)))], 0.4)
    tube(COPPER, [at(0, 0, 0.13), at(0, h * 0.98, 0.13)], 0.05, 6)
    for q in (0.33, 0.62):
        tube(COPPER, [at(-w / 2, h * q, 0.12), at(w / 2, h * q, 0.12)], 0.04, 5)
    tube(COPPER, [at(-w * 0.85, -0.16, 0.2), at(w * 0.85, -0.16, 0.2)], 0.15, 8)


def wall(a, b, z0, z1, lean, out, windows=(), broken=None, course=1.15):
    """A wall of dressed stones from a to b (x, y), leaning in by `lean`. windows: (place 0..1, sill, width, height, kind)."""
    a, b, out = Vector((*a, 0)), Vector((*b, 0)), Vector((*out, 0)).normalized()
    ln = (b - a).length
    rows = max(1, round((z1 - z0) / course))
    at = lambda s, z: a.lerp(b, s) - out * (lean * (z - z0) / (z1 - z0)) + Vector((0, 0, z))      # noqa: E731
    n = (out * (z1 - z0) + Vector((0, 0, lean))).normalized()
    for r in range(rows):
        lo, hi = z0 + (z1 - z0) * r / rows, z0 + (z1 - z0) * (r + 1) / rows
        s, first = 0.0, True
        while s < 0.999:
            d = rnd.uniform(1.5, 2.5) / ln
            e = min(1.0, s + (d * 0.55 if first and r % 2 else d))
            if 1 - e < 0.7 / ln:
                e = 1.0
            first = False
            m = at((s + e) / 2, (lo + hi) / 2)
            gone = broken(m) if broken else -1
            if gone > 0:
                s = e
                continue
            chips = [(rnd.choice((0, 1)), rnd.choice((0, 1)), rnd.uniform(0.25, 0.6))] if rnd.random() < 0.18 or gone > -0.35 else ()
            off = n * rnd.uniform(-0.02, 0.03)
            slab(STONE, [at(s, lo) + off, at(e, lo) + off, at(e, hi) + off, at(s, hi) + off], 0.55, n, 0.52 + rnd.uniform(-0.12, 0.12), (6, 5), 0.05, chips)
            s = e
    for place, sill, w, h, kind in windows:
        m = at(place, z0 + sill + h / 2)
        if broken and broken(m) > -0.25:
            continue
        window(look(at(place, z0 + sill), n, (0, 0, 1)), w, h, kind)
    return at, n


def band(points, r=0.22, mesh=COPPER, tone=0.5):
    tube(mesh, points, r, 8, tone)


def the_hall():
    """the long hall amidships under a pointed vault; its roof has fallen in on one side"""
    x0, x1, w, h, lean = -10.0, 22.0, 5.6, 5.4, 0.5

    def lost(m):
        return 1 - math.hypot((m.x - 14.5) / 5.2, (m.y - 5.5) / 3.0, (m.z - 7.0) / 4.6) + 0.35 * noise.noise(m * 0.45)
    side = [(0.09 + 0.1365 * k, 1.3, 1.25, 3.1, "licht" if k not in (2, 5) else "dunkel") for k in range(7)]
    wall((x0, w), (x1, w), 0.1, h, lean, (0, 1), side, lost)
    wall((x1, -w), (x0, -w), 0.1, h, lean, (0, -1), side, None)
    for x, s in ((x0, -1), (x1, 1)):
        wall((x, -w * s * -1), (x, w * s * -1), 0.1, h, 0.0, (s, 0), [(0.18, 1.3, 1.1, 2.8, "licht"), (0.82, 1.3, 1.1, 2.8, "licht")])
    # vault: pointed ribs of copper with roof plates between them
    prof = [(p, z) for p, z in lancet((w - lean) * 2 + 0.7, 7.4, 12) if z >= 1.0]
    prof = [(p, z - prof[0][1]) for p, z in prof]
    N = len(prof)
    nr = 11
    for k in range(nr):
        x = x0 + (x1 - x0) * k / (nr - 1)
        pts = [Vector((x, p, h + z)) for p, z in prof]
        keep = [p for i, p in enumerate(pts) if not (lost(p) > 0.42)]
        if len(keep) < len(pts):        # broken ribs: what is left on both sides
            cut = next(i for i, p in enumerate(pts) if lost(p) > 0.42)
            end = len(pts) - next(i for i, p in enumerate(reversed(pts)) if lost(p) > 0.42)
            for part in (pts[:cut], list(reversed(pts[end:]))):
                if len(part) > 2:
                    tube(COPPER, part, 0.27, 9, 0.5, torn=True)
        else:
            tube(COPPER, pts, 0.27, 9, 0.5)
        for q in (pts[0], pts[-1]):
            turned(STONE, [(0.55, -0.7), (0.5, -0.3), (0.4, 0.1), (0.3, 0.3)], Matrix.Translation(q), 12, 0.55)
    for k in range(nr - 1):
        a, b = x0 + (x1 - x0) * k / (nr - 1) + 0.12, x0 + (x1 - x0) * (k + 1) / (nr - 1) - 0.12
        for i in range(0, N - 1, 2):
            i2 = min(i + 2, N - 1)
            p, q = prof[i], prof[i2]
            nm = Vector((0, q[1] - p[1], -(q[0] - p[0]))).normalized()
            if nm.dot(Vector((0, p[0], p[1] + 0.5))) < 0:
                nm = -nm
            for half in range(2):
                xa, xb = a + (b - a) * half / 2 + 0.02, a + (b - a) * (half + 1) / 2 - 0.02
                m = Vector(((xa + xb) / 2, (p[0] + q[0]) / 2, h + (p[1] + q[1]) / 2))
                v = lost(m)
                if v > 0 or rnd.random() < 0.03:
                    continue
                o = nm * (0.05 + rnd.uniform(0, 0.04) + (rnd.uniform(0.0, 0.3) if v > -0.4 else 0))
                slab(ROOF, [Vector((xa, p[0], h + p[1])) + o, Vector((xb, p[0], h + p[1])) + o, Vector((xb, q[0], h + q[1])) + o, Vector((xa, q[0], h + q[1])) + o], 0.14, nm, 0.5 + rnd.uniform(-0.15, 0.15), (5, 5), 0.04,
                     [(rnd.choice((0, 1)), rnd.choice((0, 1)), 0.5)] if v > -0.5 or rnd.random() < 0.12 else ())
    for x, s in ((x0, -1), (x1, 1)):    # gables: a stone field behind copper tracery with a round window
        o = [Vector((x, p * 0.985, h + z * 0.985)) for p, z in prof]
        STONE.add(o + [q - Vector((s * 0.5, 0, 0)) for q in o], [tuple(range(N)), tuple(reversed(range(N, 2 * N)))] + [(i, i + N, (i + 1) % N + N, (i + 1) % N) for i in range(N)], 0.55)
        c = Vector((x + s * 0.12, 0, h + 2.9))
        ring(COPPER, c, (1, 0, 0), 1.7, 0.2, 48, 8)
        ring(COPPER, c, (1, 0, 0), 0.6, 0.1, 30, 7)
        turned(GLOW, [(1.66, -0.05), (1.66, 0.02), (0.02, 0.05)], look(c - Vector((s * 0.05, 0, 0)), (s, 0, 0)), 48)
        for k in range(8):
            a = TAU * k / 8
            d = Vector((0, math.cos(a), math.sin(a)))
            tube(COPPER, [c + d * 0.6, c + d * 1.7], 0.08, 6)
        spiral(c + Vector((s * 0.1, 0, 0)), (s, 0, 0), 0.5)
    ridge = [Vector((x, 0, h + max(z for _, z in prof) + 0.12)) for x in np.linspace(x0 - 0.5, x1 + 0.5, 40)]
    tube(COPPER, ridge, 0.24, 9, 0.55)
    for k in range(1, 40, 3):
        turned(COPPER, [(0.24, 0), (0.12, 0.3), (0.17, 0.5), (0.05, 0.95)], Matrix.Translation(ridge[k]), 8, 0.5)
    for y, z in ((w + 0.06, 0.55), (-w - 0.06, 0.55)):
        band([Vector((x, y, z)) for x in np.linspace(x0, x1, 20)], 0.17)
    for y in (w - lean + 0.05, lean - w - 0.05):
        run = []
        for x in np.linspace(x0 - 0.3, x1 + 0.3, 50):
            p = Vector((x, y, h + 0.02))
            if y > 0 and lost(p) > -0.05:
                if len(run) > 3:
                    tube(COPPER, run, 0.3, 9, 0.5, torn=True)
                run = []
            else:
                run.append(p)
        tube(COPPER, run, 0.3, 9, 0.5)
    for k in range(8):              # buttresses between the windows
        for s in (1, -1):
            x = x0 + 0.5 + (x1 - x0 - 1.0) * k / 7
            if s > 0 and lost(Vector((x, w, 4.0))) > -0.1:
                h_ = 2.2
            else:
                h_ = 5.0
            v = []
            for d in (-0.32, 0.32):
                v += [Vector((x + d, s * q, z)) for q, z in ((w - 0.5, 0.0), (w + 1.15, 0.0), (w + 0.95, h_ * 0.55), (w + 0.25, h_), (w - 0.6, h_))]
            STONE.add(v, [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)] + [(j, j + 5, (j + 1) % 5 + 5, (j + 1) % 5) for j in range(5)], 0.5 + rnd.uniform(-0.1, 0.1))
            tube(COPPER, [Vector((x, s * q, z)) for q, z in ((w + 1.2, 0.05), (w + 1.0, h_ * 0.55), (w + 0.28, h_))], 0.09, 6)
    # inside: floor glow, tables, what fell down
    for k in range(20):
        p = Vector((rnd.uniform(9, 19), rnd.uniform(0.5, 8.2), 0.1))
        s = rnd.uniform(0.35, 1.1)
        q = Matrix.Translation(p + Vector((0, 0, s * 0.3))) @ Matrix.Rotation(rnd.uniform(0, TAU), 4, "Z") @ Matrix.Rotation(rnd.uniform(-0.5, 0.5), 4, "X")
        if math.hypot((p.x - 12) / 6.5, (p.y - 7.6) / 3.6) < 1.1:
            continue
        c = [q @ Vector((a * s, b * s * 0.7, 0)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        slab(STONE if k % 3 else ROOF, c, s * 0.6, q.to_3x3() @ Vector((0, 0, 1)), 0.5, (6, 6), 0.05, [(rnd.choice((0, 1)), rnd.choice((0, 1)), s * 0.7), (rnd.random(), rnd.choice((0, 1)), s * 0.4)])


def the_tower():
    """the tower abaft the hall: three storeys, each one narrower, a lantern on top that has lost half its cage"""
    cx, tiers, z = 32.5, [(6.2, 0.1, 6.4), (4.8, 6.4, 12.0), (3.5, 12.0, 17.0)], 0

    def lost(m):
        return 1 - math.hypot((m.x - 37.0) / 3.6, (m.y - 4.2) / 3.6, (m.z - 11.5) / 5.0) + 0.35 * noise.noise(m * 0.5)
    for t, (r, z0, z1) in enumerate(tiers):
        n, lean = 8, 0.45
        cor = [(cx + r * 1.082 * math.cos(TAU * (k + 0.5) / n), r * 1.082 * math.sin(TAU * (k + 0.5) / n)) for k in range(n)]
        for k in range(n):
            a, b = cor[k - 1], cor[k]
            o = Vector(((a[0] + b[0]) / 2 - cx, (a[1] + b[1]) / 2, 0)).normalized()
            if t == 0 and k == 4:       # the door towards the hall
                wins = ()
            else:
                wins = [(0.5, 1.4, 1.2 - 0.15 * t, (z1 - z0) * 0.52, "dunkel" if rnd.random() < 0.25 else "licht")]
            wall(b, a, z0, z1, lean, (o.x, o.y), wins, lost, 1.1) if False else wall(a, b, z0, z1, lean, (o.x, o.y), wins, lost, 1.1)
            p0, p1 = Vector((*a, z0)), Vector((cx + (a[0] - cx) * (1 - lean / r), a[1] * (1 - lean / r), z1))
            if lost((p0 + p1) / 2) < -0.05:
                tube(COPPER, [p0, p1], 0.2, 8, 0.5)     # copper on every edge
        q = (r - lean) * 1.082 + 0.28
        run = [Vector((cx + q * math.cos(TAU * (k + 4) / 64), q * math.sin(TAU * (k + 4) / 64), z1 + 0.05)) for k in range(65)]
        good = [p for p in run]
        seg = []
        for p in good:
            if lost(p) > -0.1:
                if len(seg) > 3:
                    tube(COPPER, seg, 0.34, 10, 0.5, torn=True)
                seg = []
            else:
                seg.append(p)
        if len(seg) > 3:
            tube(COPPER, seg, 0.34, 10, 0.5)
        I, J = 9, 65                    # the roof ledge between the storeys
        inner = tiers[t + 1][0] if t < 2 else 0.4
        g = [[Vector((cx + (q + (inner - 0.6 - q) * i / (I - 1)) * math.cos(TAU * j / (J - 1)), (q + (inner - 0.6 - q) * i / (I - 1)) * math.sin(TAU * j / (J - 1)), z1 + 0.12 + (0.0 if t < 2 else 1.6 * (i / (I - 1)) ** 1.4))) for j in range(J)] for i in range(I)]
        sheet(ROOF, g, 0.2, lambda i, j: Vector((0, 0, 1)), lambda i, j, g=g: lost(g[i][j]) < 0.05, lambda i, j, g=g: 0.5 + 0.2 * noise.noise(g[i][j]))
        if t < 2:                       # a little gallery on every ledge
            pr = q - 0.25
            pts = [Vector((cx + pr * math.cos(TAU * k / 48), pr * math.sin(TAU * k / 48), z1 + 0.15)) for k in range(49)]
            seg = []
            for k, p in enumerate(pts + [None]):
                if p is None or lost(p) > -0.35 or k in (30, 31):
                    if len(seg) > 2:
                        tube(COPPER, [v + Vector((0, 0, 1.1)) for v in seg], 0.07, 6)
                        tube(COPPER, [v + Vector((0, 0, 0.6)) for v in seg], 0.04, 5)
                        for v in seg[::3] + [seg[-1]]:
                            turned(COPPER, [(0.13, 0), (0.06, 0.15), (0.06, 1.0), (0.12, 1.1), (0.03, 1.35)], Matrix.Translation(v), 8)
                    seg = []
                else:
                    seg.append(p)
    # lantern: the light that shows the way
    top = Vector((cx, 0, 18.6))
    turned(STONE, [(1.9, -0.4), (1.9, 0.0), (1.4, 0.35), (1.3, 0.7)], Matrix.Translation(top), 24, 0.55)
    turned(GLOW, [(0.05, 0.7), (0.75, 1.1), (0.95, 2.0), (0.6, 3.1), (0.05, 3.9)], Matrix.Translation(top), 20)
    for k in range(8):
        a = TAU * k / 8
        d = Vector((math.cos(a), math.sin(a), 0))
        pts = curve([top + d * 1.3 + Vector((0, 0, 0.6)), top + d * 1.65 + Vector((0, 0, 2.0)), top + d * 1.1 + Vector((0, 0, 3.8)), top + Vector((0, 0, 5.2))], 26)
        if k in (1, 2):
            pts = pts[:12 - 4 * (k - 1)]
        tube(COPPER, pts, 0.12, 7, 0.5, torn=k in (1, 2))
    ring(COPPER, top + Vector((0, 0, 0.75)), (0, 0, 1), 1.38, 0.15, 40, 8)
    turned(COPPER, [(0.35, 5.0), (0.42, 5.3), (0.2, 5.6), (0.14, 6.6), (0.3, 6.9), (0.1, 7.2), (0.07, 9.6), (0.02, 10.2)], Matrix.Translation(top), 12)


def the_bridge():
    """an open hall of pointed arches at the bow, with the helm in it"""
    cx, r, z = -25.5, 5.0, sheer(-25.5) + 0.1
    turned(STONE, [(r + 1.0, -0.5), (r + 1.0, 0.25), (r + 0.55, 0.28), (r + 0.55, 0.6), (0.02, 0.62)], Matrix.Translation((cx, 0, z)), 48, 0.5)
    ring(COPPER, (cx, 0, z + 0.62), (0, 0, 1), r + 0.3, 0.12, 72, 7)
    ring(COPPER, (cx, 0, z + 0.63), (0, 0, 1), 2.4, 0.09, 56, 6)
    n, top = 10, z + 5.2
    posts = [Vector((cx + (r - 0.1) * math.cos(TAU * (k + 0.5) / n), (r - 0.1) * math.sin(TAU * (k + 0.5) / n), z + 0.6)) for k in range(n)]
    dead = 7
    for k, p in enumerate(posts):
        prof = [(0.55, 0), (0.55, 0.25), (0.38, 0.4), (0.3, 0.7), (0.26, 2.6), (0.34, 2.9), (0.3, 3.1), (0.5, 3.5), (0.5, 3.8)]
        if k == dead:
            tube(STONE, [p, p + Vector((0, 0, 0.8)), p + Vector((0.03, 0.02, 1.7))], [0.42, 0.32, 0.29], 14, 0.55, torn=True)
            q = p + Vector((0.4, -1.6, 0))
            tube(STONE, [q + Vector((-0.4, 0.3, -0.18)), q + Vector((0.7, -0.8, -0.2)), q + Vector((1.5, -1.6, -0.3))], [0.3, 0.27, 0.3], 14, 0.55, torn=True)
        else:
            turned(STONE, prof, Matrix.Translation(p), 14, 0.55)
            for h in (0.45, 2.85, 3.55):
                ring(COPPER, p + Vector((0, 0, h)), (0, 0, 1), 0.36 if h < 3 else 0.5, 0.07, 20, 6)
        q = posts[(k + 1) % n]
        if dead in (k, (k + 1) % n):
            continue
        m = (p + q) / 2
        o = Vector((m.x - cx, m.y, 0)).normalized() * 0.12
        up = Vector((0, 0, 3.2))
        tube(COPPER, curve([p + up, p.lerp(m, 0.45) + up + o + Vector((0, 0, 1.0)), m + up + o + Vector((0, 0, 1.75))], 12), 0.16, 8)
        tube(COPPER, curve([q + up, q.lerp(m, 0.45) + up + o + Vector((0, 0, 1.0)), m + up + o + Vector((0, 0, 1.75))], 12), 0.16, 8)
    seg = 80
    crown = lambda a: any(abs((math.degrees(a) - 360 * (dead + 0.5) / n + 180) % 360 - 180) < 27 + 9 * noise.noise(Vector((a * 9, h_, 0))) for h_ in (0,))      # noqa: E731
    I = 16                          # the roof, a flat pointed dome of plates between copper ribs
    prof = curve([(r + 0.9, 0, 0), (r + 0.5, 0.55, 0), (r * 0.72, 2.0, 0), (r * 0.36, 3.3, 0), (0.25, 4.6, 0)], I)
    g = [[Vector((cx + q.x * math.cos(TAU * j / seg), q.x * math.sin(TAU * j / seg), top - 0.35 + q.y)) for j in range(seg + 1)] for q in prof]
    hole_ = lambda i, j: crown(TAU * (j + 0.5) / seg) and i < 9 + 3 * noise.noise(Vector((j * 0.7, 1, 1)))        # noqa: E731
    sheet(ROOF, g, 0.18, lambda i, j: (g[i][j] - Vector((cx, 0, top - 2.5))).normalized(), lambda i, j: not hole_(i, j), lambda i, j: 0.5 + 0.12 * ((i // 2 + j // 4) % 2) + 0.2 * noise.noise(g[i][j] * 0.9))
    for k in range(n * 2):
        a = TAU * k / (n * 2)
        pts = [Vector((cx + (q.x + 0.05) * math.cos(a), (q.x + 0.05) * math.sin(a), top - 0.31 + q.y)) for q in prof]
        if crown(a):
            pts = list(reversed(pts[9:]))
        tube(COPPER, pts, 0.11 if k % 2 else 0.16, 7, 0.5, torn=crown(a))
    rim = [j for j in range(seg + 1) if not crown(TAU * j / seg)]
    cut = next(i for i in range(len(rim) - 1) if rim[i + 1] - rim[i] > 1)
    order = rim[cut + 1:-1] + rim[:cut + 1]
    for zz, rr in ((-0.35, r + 0.9), (-0.8, r + 0.15)):
        tube(COPPER, [Vector((cx + rr * math.cos(TAU * j / seg), rr * math.sin(TAU * j / seg), top + zz)) for j in order], 0.24, 9, 0.5, torn=True)
    turned(COPPER, [(0.5, 3.95), (0.55, 4.25), (0.25, 4.6), (0.2, 5.4), (0.4, 5.7), (0.12, 6.0), (0.05, 8.0)], Matrix.Translation((cx, 0, top)), 14)
    # the helm: a ring on a pillar, a bench around it, an orb in its bowl
    c = Vector((cx - 1.2, 0, z + 0.6))
    turned(STONE, [(0.9, 0), (0.8, 0.2), (0.35, 0.5), (0.3, 1.1), (0.75, 1.4), (0.85, 1.6), (0.7, 1.62), (0.1, 1.45)], Matrix.Translation(c), 24, 0.55)
    turned(GLOW, [(0.03, 1.4), (0.3, 1.55), (0.34, 1.8), (0.2, 2.05), (0.02, 2.12)], Matrix.Translation(c), 16)
    ring(COPPER, c + Vector((-0.1, 0, 2.1)), (1, 0, 0.35), 1.05, 0.09, 44, 7)
    for s in (-1, 1):
        tube(COPPER, curve([c + Vector((0.1, s * 0.75, 1.5)), c + Vector((0, s * 1.05, 1.75)), c + Vector((-0.08, s * 1.05, 2.1))], 10), 0.08, 6)
    ring(STONE, (cx, 0, z + 1.0), (0, 0, 1), 3.5, 0.3, 50, 8, 0.5, 0.7, a0=math.pi * 0.62, a1=math.pi * 1.38)
    for k in range(6):
        a = math.pi * (0.66 + 0.136 * k)
        u = Vector((0, 0, 1)).orthogonal().normalized()
        w = Vector((0, 0, 1)).cross(u)
        q = Vector((cx, 0, z + 0.6)) + (u * math.cos(a) + w * math.sin(a)) * 3.5
        turned(STONE, [(0.3, 0), (0.2, 0.12), (0.22, 0.4)], Matrix.Translation(q), 10, 0.5)


# ------------------------------------------------------------------------------------------------ engines, skids, ways in
def the_engines():
    """three barrels at the stern; the starboard one has been torn from its strut"""
    F = look(Vector((X1 - 0.6, 0, sheer(X1) - 2.9)), (1, 0, 0), (0, 0, 1))
    I, J = 9, 41                    # transom
    g = [[hull(X1 - 0.3, j / (J - 1)).lerp(Vector((X1 - 0.3, 0, sheer(X1) - 1.6)), i / (I - 1) * 0.98) for j in range(J)] for i in range(I)]
    sheet(STONE, g, 0.4, lambda i, j: Vector((1, 0, 0)), None, lambda i, j: 0.5 + 0.15 * noise.noise(g[i][j] * 0.7))
    top = [hull(X1 - 0.3, t) for t in (0, 1)]
    tube(COPPER, [top[0].lerp(top[1], q / 9) + Vector((0.1, 0, 0)) for q in range(10)], 0.4, 10)
    for y, z, r, whole in ((0, sheer(X1) - 2.7, 2.1, True), (11.6, -1.4, 1.75, True), (-11.6, -1.4, 1.75, False)):
        x = X1 - 1.0 if y == 0 else 33.0
        E = look(Vector((x, y, z)), (1, 0, 0), (0, 0, 1))
        if y:
            s = math.copysign(1, y)
            for dx in (-3.0, 2.2):      # struts with copper edges
                a, b = Vector((x + dx, s * (beam(x + dx) - 1.2), -1.0)), Vector((x + dx, y - s * r * 0.75, z))
                if not whole:
                    b = a.lerp(b, 0.72)
                tube(STONE, [a, a.lerp(b, 0.5), b], 0.72, 12, 0.5, 0.42, torn=not whole)
                tube(COPPER, [a + Vector((0.75, 0, 0)), b + Vector((0.75, 0, 0))], 0.13, 7, torn=not whole)
                tube(COPPER, [a - Vector((0.75, 0, 0)), b - Vector((0.75, 0, 0))], 0.13, 7, torn=not whole)
                if not whole:
                    for k in range(7):
                        p = b + Vector((rnd.uniform(-0.5, 0.5), 0, rnd.uniform(-0.2, 0.2)))
                        tube(DARK if k % 3 else COPPER, curve([p - Vector((0, -s * 1.5, 0)), p + Vector((0, s * 0.8, 0.1)), p + Vector((rnd.uniform(-0.5, 0.5), s * rnd.uniform(1.0, 2.2), -rnd.uniform(0.8, 3.2)))], 12), rnd.uniform(0.05, 0.11), 6, 0.4)
            if not whole:
                continue
        turned(STONE, [(0.35, -6.4), (r * 0.55, -5.9), (r * 0.9, -4.2), (r, -2.0), (r, 1.6), (r * 0.9, 2.6)], E, 30, 0.5)
        turned(COPPER, [(0.05, -7.6), (0.22, -7.0), (0.42, -6.3), (0.4, -6.0)], E, 14)
        for h, k in ((-4.2, 0.92), (-2.0, 1.02), (0.0, 1.02), (1.6, 1.02), (2.6, 0.93)):
            ring(COPPER, E @ Vector((0, 0, h)), (1, 0, 0), r * k, 0.17, 44, 8)
        for k in range(10):
            a = TAU * k / 10
            tube(COPPER, [E @ Vector((q * math.cos(a), q * math.sin(a), h)) for q, h in ((r * 0.58, -5.9), (r * 0.93, -4.2), (r * 1.02, -2.0), (r * 1.02, 1.6))], 0.08, 6)
        bell = [(r * 0.72, 2.5), (r * 0.66, 3.1), (r * 0.8, 4.1), (r * 1.06, 5.3), (r * 1.12, 5.6), (r * 1.02, 5.6), (r * 0.72, 4.1), (r * 0.55, 3.1)]
        turned(COPPER, bell, E, 36, 0.42)
        turned(GLOW, [(r * 0.56, 3.0), (r * 0.5, 3.35), (0.03, 3.7)], E, 24)
        for h, k in ((3.1, 0.7), (4.7, 0.96), (5.6, 1.1)):
            ring(COPPER, E @ Vector((0, 0, h)), (1, 0, 0), r * k, 0.12, 40, 7)


def the_skids():
    for s in (-1, 1):
        y, z = s * 8.6, -14.0
        pts = curve([(-33, y, z + 3.6), (-29.5, y, z + 0.9), (-24, y, z), (0, y, z), (24, y, z), (31, y, z + 0.9), (33.5, y, z + 2.4)], 90)
        tube(COPPER, pts, 0.62, 12, 0.45, 0.8)
        tube(STONE, [p + Vector((0, 0, 0.45)) for p in pts[10:-8]], 0.42, 10, 0.5, 0.8)
        for k in range(6):
            x = -22 + 9 * k
            a = hull(x, 0.22 if s > 0 else 0.78, -0.5)
            b = Vector((x, y, z + 0.4))
            m = a.lerp(b, 0.5) + Vector((0, s * 0.5, 0))
            if s < 0 and k == 1:                # one strut is broken
                tube(STONE, [a, a.lerp(m, 0.7)], 0.5, 12, 0.5, torn=True)
                tube(STONE, [b, b.lerp(m, 0.5) + Vector((0.3, 0, 0))], 0.5, 12, 0.5, torn=True)
                continue
            tube(STONE, curve([a, m, b], 14), [0.62 - 0.012 * j for j in range(14)], 12, 0.5)
            ring(COPPER, m, b - a, 0.62, 0.12, 24, 7)
            ring(COPPER, b.lerp(a, 0.06), b - a, 0.62, 0.18, 24, 7)
            ring(COPPER, hull(x, 0.22 if s > 0 else 0.78, 0.15), hull_normal(x, 0.22 if s > 0 else 0.78), 1.0, 0.16, 26, 7)
            if k < 5 and not (s < 0 and k == 0):
                q = Vector((x + 9, y, z + 0.5))
                tube(COPPER, [a.lerp(b, 0.3), q], 0.1, 6)


def the_details():
    # the gangway at the port side, some steps are missing
    top = Vector((-7.0, beam(-7) + 0.2, 0.1))
    end = Vector((-7.0, beam(-7) + 17.5, -14.1))
    side = Vector((1.5, 0, 0))
    for k in range(29):
        if k in (9, 17, 18):
            continue
        c = top.lerp(end, k / 28)
        v = [c + side * a + Vector((0, y, z)) for z in (-0.14, 0.06) for a, y in ((-1, -0.3), (1, -0.3), (1, 0.33), (-1, 0.33))]
        STONE.add(v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], 0.5 + rnd.uniform(-0.15, 0.15))
    for s in (-1, 1):
        tube(COPPER, [top + side * s, end + side * s], 0.18, 8)
        rail = [top.lerp(end, q / 20) + side * s + Vector((0, 0, 1.15)) for q in range(21)]
        rail = rail if s < 0 else rail[:13]
        tube(COPPER, rail, 0.07, 7, torn=s > 0)
        for q in range(0, len(rail), 2):
            tube(COPPER, [rail[q] - Vector((0, 0, 1.15)), rail[q]], 0.055, 6)
    # portholes low in the hull, pointed like everything they build
    for x in (-26, -20.5, -13, -7, -1, 5, 18.5, 24.5):
        for t in (0.23, 0.77):
            if hole(x, t) < -0.3:
                window(look(hull(x, t, 0.05) - Vector((0, 0, 0.7)), hull_normal(x, t), (0, 0, 1)), 0.95, 1.7, "licht" if rnd.random() < 0.7 else "dunkel")
    # the ship's sign at the bow: a sprig of juniper with three berries
    for s in (1, -1):
        t = 0.115 if s > 0 else 0.885
        x = -40.0
        p, n = hull(x, t, 0.2), hull_normal(x, t)
        turned(COPPER, [(2.1, -0.3), (2.1, 0.12), (1.95, 0.2), (1.85, 0.12), (0.02, 0.14)], look(p, n, (0, 0, 1)), 48, 0.35)
        F = look(p + n * 0.2, n, (0, 0, 1))
        tube(COPPER, curve([F @ Vector((-1.5, -0.3, 0)), F @ Vector((0, 0.1, 0.05)), F @ Vector((1.5, 0.5, 0))], 14), 0.09, 6, 0.8)
        for k in range(9):
            for m in (-1, 1):
                a = F @ Vector((-1.2 + 0.3 * k, -0.22 + 0.075 * k, 0))
                tube(COPPER, [a, F @ Vector((-0.85 + 0.3 * k, -0.22 + 0.075 * k + m * (0.75 - 0.05 * k), 0.05))], [0.06, 0.02], 5, 0.8)
        for a, b in ((-0.5, 0.55), (0.25, -0.6), (0.6, 0.85)):
            turned(GLOW, [(0.02, -0.1), (0.2, 0.05), (0.2, 0.2), (0.02, 0.34)], F @ Matrix.Translation((a, b, 0)), 14)
    # lamps along the deck on crooked posts, vents, chests, coiled lines
    for x, s in ((-38, 1), (-38, -1), (-16, 1), (-14, -1), (25.5, 1), (25.5, -1), (43, 1), (43, -1)):
        p = Vector((x, s * (beam(x) - 1.5), sheer(x) + 0.1))
        tilt = Vector((rnd.uniform(-0.25, 0.25), rnd.uniform(-0.25, 0.25), 0))
        pts = curve([p, p + Vector((0, 0, 1.8)) + tilt * 0.6, p + Vector((0, -s * 0.2, 3.2)) + tilt * 1.4, p + Vector((0, -s * 0.9, 3.7)) + tilt * 2], 20)
        turned(STONE, [(0.4, -0.1), (0.38, 0.25), (0.2, 0.5)], Matrix.Translation(p), 12)
        tube(COPPER, pts, 0.1, 7)
        q = pts[-1]
        turned(COPPER, [(0.3, -0.12), (0.26, 0.0), (0.06, 0.2)], Matrix.Translation(q), 12)
        turned(GLOW, [(0.02, -0.75), (0.17, -0.55), (0.2, -0.3), (0.12, -0.08)], Matrix.Translation(q), 10)
    for x, y, r in ((-14.2, 3.8, 0.9), (-13.6, -3.4, 0.7), (26.0, -6.6, 0.6), (41.5, -3.5, 0.9), (-33.5, 2.2, 0.6)):
        p = Vector((x, y, sheer(x) + 0.1))
        turned(STONE, [(r, -0.1), (r * 1.1, 0.4), (r * 0.8, 1.0), (r * 0.5, 1.3), (r * 0.55, 1.45), (r * 0.4, 1.45), (r * 0.35, 1.0)], Matrix.Translation(p), 18, 0.55)
        ring(COPPER, p + Vector((0, 0, 0.42)), (0, 0, 1), r * 1.1, 0.06, 26, 6)
    # two torn hoses hang out of every hole
    for k in range(24):
        a, b, la, lb = HOLES[k % 4]
        for _ in range(500):
            x, t = a + rnd.uniform(-1.2, 1.2) * la, b + rnd.uniform(-1.2, 1.2) * lb
            if 0.03 < t < 0.97 and -0.05 < hole(x, t) < 0.1:
                break
        p = hull(x, t, -0.18)
        q = p + Vector((rnd.uniform(-0.8, 0.8), rnd.uniform(-0.4, 0.4), -rnd.uniform(1.5, 4.5)))
        tube(DARK if k % 3 else COPPER, curve([p, (p + q) / 2 + hull_normal(x, t) * 0.7, q], 12), rnd.uniform(0.05, 0.1), 6, 0.4)


# ------------------------------------------------------------------------------------------------ materials, light, pictures
def material(name, col, rough, metal=0.0, wear=None, glow=0.0, alpha=1.0, scale=0.6, stain=(0.05, 0.05, 0.045), stained=0.55):
    m = bpy.data.materials.new("Wacholder_" + name)
    m.use_nodes = True
    t = m.node_tree
    N, K = t.nodes, t.links
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
    if glow:
        b.inputs["Base Color"].default_value = (*col, 1)
        b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (*col, 1), glow
        return m
    at = N.new("ShaderNodeVertexColor")
    at.layer_name = "Alter"
    shade = N.new("ShaderNodeMix")
    shade.data_type = "RGBA"
    shade.inputs[6].default_value, shade.inputs[7].default_value = (*(c * 0.45 for c in col), 1), (*(min(1, c * 1.5) for c in col), 1)
    K.new(at.outputs["Color"], shade.inputs[0])
    out = shade.outputs[2]
    pos = N.new("ShaderNodeNewGeometry")

    def blend(fac, colour, last):
        x = N.new("ShaderNodeMix")
        x.data_type = "RGBA"
        x.inputs[7].default_value = (*colour, 1)
        K.new(last, x.inputs[6])
        K.new(fac, x.inputs[0])
        return x.outputs[2]

    def patches(sc, lo, hi, top, stretch=(1, 1, 1)):
        mp = N.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = stretch
        n = N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value = sc, 9, 0.66
        r = N.new("ShaderNodeMapRange")
        r.inputs[1].default_value, r.inputs[2].default_value, r.inputs[4].default_value = lo, hi, top
        K.new(pos.outputs["Position"], mp.inputs[0])
        K.new(mp.outputs[0], n.inputs[0])
        K.new(n.outputs[0], r.inputs[0])
        return r.outputs[0], n.outputs[0]
    f, _ = patches(scale, 0.5, 0.72, stained)
    out = blend(f, stain, out)
    f, _ = patches(1.5, 0.52, 0.75, stained * 0.8, (1, 1, 0.12))      # streaks that ran down
    out = blend(f, tuple(c * 0.7 for c in stain), out)
    if wear:
        r = N.new("ShaderNodeMapRange")
        r.inputs[1].default_value, r.inputs[2].default_value, r.inputs[4].default_value = 0.52, 0.60, 0.85
        K.new(pos.outputs["Pointiness"], r.inputs[0])
        out = blend(r.outputs[0], wear, out)
    K.new(out, b.inputs["Base Color"])
    _, n = patches(5.0, 0, 1, 1)
    bp = N.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.35, 0.05
    K.new(n, bp.inputs["Height"])
    K.new(bp.outputs[0], b.inputs["Normal"])
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        b.inputs["Coat Weight"].default_value = 0.5
    return m


MATERIALS = {
    "Rumpf": lambda: material("Rumpf", (0.44, 0.41, 0.35), 0.72, 0.0, wear=(0.74, 0.71, 0.63), stained=0.6, stain=(0.10, 0.09, 0.075)),
    "Kupfer": lambda: material("Kupfer", (0.50, 0.22, 0.10), 0.36, 0.9, wear=(0.95, 0.58, 0.34), stain=(0.10, 0.27, 0.21), stained=0.8),
    "Dach": lambda: material("Dach", (0.10, 0.20, 0.18), 0.55, 0.35, wear=(0.36, 0.46, 0.40), stain=(0.05, 0.07, 0.06)),
    "Spanten": lambda: material("Spanten", (0.22, 0.17, 0.13), 0.6, 0.3, wear=(0.5, 0.38, 0.27)),
    "Licht": lambda: material("Licht", (1.0, 0.72, 0.38), 0.4, glow=5.0),
    "Innen": lambda: material("Innen", (0.06, 0.055, 0.05), 0.8, 0.1, wear=(0.2, 0.18, 0.16)),
    "Glas": lambda: material("Glas", (0.16, 0.22, 0.24), 0.12, 0.0, stained=0.4),
}


def make():
    root_ = bpy.data.objects.new("Wacholder", None)
    bpy.context.collection.objects.link(root_)
    for name, m in BUILT.items():
        me = bpy.data.meshes.new("Wacholder_" + name)
        me.from_pydata(m.v, [], m.f)
        me.validate()
        at = me.color_attributes.new("Alter", "FLOAT_COLOR", "POINT")
        c = np.clip(np.array(m.c, dtype=np.float32), 0, 1)
        at.data.foreach_set("color", np.stack([c, c, c, np.ones_like(c)], -1).ravel())
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(MATERIALS[name]())
        ob = bpy.data.objects.new("Wacholder_" + name, me)
        ob.parent = root_
        bpy.context.collection.objects.link(ob)
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        bpy.ops.object.shade_auto_smooth(angle=math.radians(38))
        ob.select_set(False)
        print(f"{name:12s} {len(me.vertices):8d} Punkte {sum(len(p.vertices) - 2 for p in me.polygons):8d} Dreiecke", flush=True)


VIEWS = {   # eye, look, lens
    "gesamt": ((-78, 92, 34), (-3, 0, 1.5), 34),
    "bug": ((-66, 24, 11), (-24, 0, 3.5), 32),
    "halle": ((30, 40, 22), (9, 2, 4.5), 32),
    "heck": ((78, -42, 13), (30, 0, 4), 34),
    "turm": ((54, 30, 20), (31, 0, 11), 34),
    "deck": ((-14.5, 6.6, 2.1), (6, 4.0, 4.6), 20),
    "szene": ((-88, 56, -10.0), (-4, -2, 3.5), 30),
}


def stage():
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples, s.cycles.use_denoising, s.cycles.max_bounces, s.cycles.transparent_max_bounces = int(opt("--samples", 24)), True, 4, 12
    s.view_settings.view_transform, s.view_settings.look = "AgX", "AgX - Medium High Contrast"
    w = bpy.data.worlds.new("Welt")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.045, 0.06, 0.085, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 1.1
    s.world = w
    for name, rot, power, col, size in (("Sonne", (50, 8, 155), 4.2, (1, 0.9, 0.76), 1.5), ("Gegenlicht", (62, 0, -35), 2.0, (0.55, 0.72, 1.0), 12), ("Aufhellung", (120, 0, 60), 0.5, (0.8, 0.85, 1), 40)):
        d = bpy.data.lights.new(name, "SUN")
        d.energy, d.color, d.angle = power, col, math.radians(size)
        o = bpy.data.objects.new(name, d)
        o.rotation_euler = [math.radians(r) for r in rot]
        bpy.context.collection.objects.link(o)
    for p, e in (((13, 1.0, 5.0), 2200), ((-3, 0, 5.0), 1500), ((-25.5, 0, 8.0), 900), ((12, 3, -2.0), 1500), ((-17, -3, -2.0), 1100), ((32.5, 0, 9.0), 1200), ((32.5, 0, 24.0), 1500)):
        d = bpy.data.lights.new("Glutlicht", "POINT")
        d.energy, d.color, d.shadow_soft_size = e, (1.0, 0.55, 0.22), 0.8
        o = bpy.data.objects.new("Glutlicht", d)
        o.location = p
        bpy.context.collection.objects.link(o)
    cam = bpy.data.objects.new("Kamera", bpy.data.cameras.new("Kamera"))
    cam.data.clip_end = 2000
    bpy.context.collection.objects.link(cam)
    s.camera = cam
    return s, cam


def ground():
    """the plain it stands on, only for the picture "szene" """
    n, size = 260, 700.0
    v, f = [], []
    for i in range(n):
        for j in range(n):
            x, y = (i / (n - 1) - 0.5), (j / (n - 1) - 0.5)
            x, y = size * x * (0.25 + 3 * x * x), size * y * (0.25 + 3 * y * y)
            d = math.hypot(x - 5, y)
            h = 1.1 * noise.fractal(Vector((x, y, 0)) * 0.045, 0.8, 2.1, 5) * smooth(4, 40, d) + 0.16 * noise.fractal(Vector((x, y, 3)) * 0.35, 0.7, 2.2, 4) + 0.00035 * max(0, d - 60) ** 2 * (0.6 + noise.noise(Vector((x, y, 9)) * 0.011))
            v.append((x + 5, y, -14.35 + h))
    f = [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(n - 1) for j in range(n - 1)]
    me = bpy.data.meshes.new("Boden")
    me.from_pydata(v, [], f)
    me.polygons.foreach_set("use_smooth", [True] * len(f))
    at = me.color_attributes.new("Alter", "FLOAT_COLOR", "POINT")
    at.data.foreach_set("color", np.full(len(v) * 4, 0.5, dtype=np.float32))
    me.materials.append(material("Boden", (0.16, 0.13, 0.12), 0.95, stained=0.6, scale=0.12, stain=(0.07, 0.06, 0.065)))
    bpy.context.collection.objects.link(bpy.data.objects.new("Boden", me))
    w = bpy.context.scene.world.node_tree
    t, r = w.nodes.new("ShaderNodeTexCoord"), w.nodes.new("ShaderNodeSeparateXYZ")
    c = w.nodes.new("ShaderNodeValToRGB")
    c.color_ramp.elements[0].position, c.color_ramp.elements[0].color = 0.0, (0.75, 0.33, 0.13, 1)
    c.color_ramp.elements[1].position, c.color_ramp.elements[1].color = 0.55, (0.02, 0.03, 0.07, 1)
    e = c.color_ramp.elements.new(0.16)
    e.color = (0.24, 0.15, 0.16, 1)
    w.links.new(t.outputs["Generated"], r.inputs[0])
    w.links.new(r.outputs[2], c.inputs[0])
    w.links.new(c.outputs[0], w.nodes["Background"].inputs[0])
    sun = bpy.data.objects["Sonne"]
    sun.rotation_euler, sun.data.energy, sun.data.color = [math.radians(a) for a in (76, 0, 118)], 5.0, (1.0, 0.68, 0.42)


def shoot(s, cam, names):
    px = int(opt("--px", 960))
    s.render.resolution_x, s.render.resolution_y = px, px * 9 // 16
    for name in names:
        eye, at, lens = VIEWS[name]
        if name == "szene":
            ground()
        cam.location, cam.data.lens = eye, lens
        cam.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
        s.render.filepath = os.path.join(OUT, f"wacholder_{name}.png")
        bpy.ops.render.render(write_still=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    blend = os.path.join(OUT, "wacholder.blend")
    if "--nur-bilder" in ARGS:
        bpy.ops.wm.open_mainfile(filepath=blend)
        s = bpy.context.scene
        s.cycles.samples = int(opt("--samples", 24))
        return shoot(s, s.camera, opt("--bilder", ",".join(VIEWS)).split(","))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for part in (the_hull, the_deck, the_hall, the_tower, the_bridge, the_engines, the_skids, the_details):
        part()
    make()
    s, cam = stage()
    eye, at, cam.data.lens = VIEWS["gesamt"]
    cam.location, cam.rotation_euler = eye, (Vector(at) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True)
    print("gespeichert", os.path.getsize(blend) // 1024, "kB", flush=True)
    if "--obj" in ARGS:         # one mesh for tools/lose_check.py
        bpy.ops.wm.obj_export(filepath=os.path.join(OUT, "wacholder.obj"), export_uv=False)


main()
