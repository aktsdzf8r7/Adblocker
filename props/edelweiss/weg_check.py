# -*- coding: utf-8 -*-
"""
Walks a figure (0.45 m radius, 1.9 m tall) through the Edelweiss and reports where it would get stuck or fall.

    blender -b edelweiss.blend -P props/edelweiss/weg_check.py
"""
import math

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

v, f, names = [], [], []
for o in bpy.data.objects:
    if o.type == "MESH":
        n = len(v)
        v += [o.matrix_world @ p.co for p in o.data.vertices]
        f += [[i + n for i in p.vertices] for p in o.data.polygons]
        names += [o.name] * len(o.data.polygons)
tree = BVHTree.FromPolygons(v, f)
DECK, UPPER, HELM, STAIR, R = -1.7, 3.2, 7.6, Vector((-3.34, -1.6, 0)), 0.45


def line(*keys):
    for a, b in zip(keys, keys[1:]):
        a, b = Vector(a), Vector(b)
        n = max(1, int((b - a).length / 0.2))
        yield from (a.lerp(b, k / n) for k in range(n))


def stair(k0, k1):
    for k in range(k0, k1 + 1):
        t = math.radians(26 * k)
        z = DECK + (UPPER - DECK) * k / 16 if k <= 16 else UPPER + (HELM - UPPER) * (k - 16) / 14
        yield STAIR + Vector((0.92 * math.cos(t), 0.92 * math.sin(t), z))


e1, e2 = (Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0)) for a in (56, 60))
WAYS = {
    "Tor - Halle": line((-6.19, -12.0, DECK), (-6.19, 1.0, DECK)),
    "Halle - Bug - Kanzel": line((-6.19, 1.0, DECK), (-9, 0.4, DECK), (-19, 0, DECK), (-46, 0, DECK), (-48.4, 0, DECK)),
    "Halle - Heck": line((-6.19, 1.0, DECK), (1, 1.6, DECK), (7, 1.6, DECK), (10, 0, DECK), (35.4, 0, DECK)),
    "Oberdeck": line(STAIR + e1 * 2.5 + Vector((0, 0, UPPER)), (0, 2.0, UPPER), (7.6, 2.4, UPPER), (8.8, 0.2, UPPER), (13, 0, UPPER)),
    "Bruecke": line(STAIR + e2 * 2.5 + Vector((0, 0, HELM)), (-5.6, 1.4, HELM), (-5.6, 0.6, HELM)),
}
bad = 0
for name, way in WAYS.items():
    hits, falls, narrow, n = [], [], 9.0, 0
    for p in way:
        n += 1
        for h in (0.75, 1.1, 1.5):
            q = tree.find_nearest(p + Vector((0, 0, h)))
            narrow = min(narrow, q[3])
            if q[3] < R:
                hits.append((tuple(round(c, 1) for c in p), h, names[q[2]], round(q[3], 2)))
        d = tree.ray_cast(p + Vector((0, 0, 0.6)), Vector((0, 0, -1)), 1.5)
        if d[0] is None or abs(d[0].z - p.z) > 0.35:
            falls.append(tuple(round(c, 1) for c in p))
    bad += len(hits) + len(falls)
    print(f"WEG {name:22s} {n:4d} Punkte, engste Stelle {narrow:.2f} m, Anstoss {len(hits)} {hits[:3]}, kein Boden {len(falls)} {falls[:4]}")
low = []
for k, p in enumerate(stair(1, 30), 1):
    up = tree.ray_cast(p + Vector((0, 0, 0.15)), Vector((0, 0, 1)), 9)
    room = up[3] + 0.15 if up[0] else 9
    if room < 1.95:
        low.append((k, round(room, 2)))
bad += len(low)
print("WEG Wendeltreppe: 30 Stufen, zu niedrig:", low)
print("WEG Ergebnis:", "frei" if not bad else f"{bad} Probleme")
