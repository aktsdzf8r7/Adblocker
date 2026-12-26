# -*- coding: utf-8 -*-
"""
Walks the player (0.5 m radius, 2 m tall) over the Edelweiss as the game sees it: only what has a collider counts (the thinned out
collision mesh, the stone, the three plates). Also looks whether one can stand in front of every text.

    blender -b -P tools/mysterium_edelweiss_weg.py -- path/to/Zeki.BinaeresMysterium
"""
import json
import math
import os
import sys

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

MOD = sys.argv[sys.argv.index("--") + 1]
R, DECK, UPPER, HELM, STAIR = 0.5, -1.7, 3.2, 7.6, Vector((-3.34, -1.6, 0))
data = json.load(open(os.path.join(MOD, "assets/models/placements.json"), encoding="utf-8"))
cfg = json.load(open(os.path.join(MOD, "planets/Edelweiss.json"), encoding="utf-8"))


def matrix(q):
    a, b, c, d = q["x"], q["y"], q["z"], q["w"]
    return np.array([[1 - 2 * (b * b + c * c), 2 * (a * b - c * d), 2 * (a * c + b * d)], [2 * (a * b + c * d), 1 - 2 * (a * a + c * c), 2 * (b * c - a * d)], [2 * (a * c - b * d), 2 * (b * c + a * d), 1 - 2 * (a * a + b * b)]])


def xyz(p):
    return np.array([p["x"], p["y"], p["z"]], float)


props = [p for p in data["props"] if p["body"] == "Edelweiss"]
SHIP = matrix(next(p for p in props if p["model"] == "edelweiss_stoss")["rotation"])


def aboard(p):
    """Game (body) -> the ship's own axes as in Blender: bow -x, starboard -y, up z"""
    q = np.atleast_2d(p) @ SHIP
    return np.stack([-q[:, 0], -q[:, 2], q[:, 1]], 1)


v, f, names = [], [], []
for p in props:
    if not p.get("collider"):
        continue
    points, faces = [], []
    for row in open(os.path.join(MOD, "assets/models", p["model"] + ".obj"), encoding="utf-8"):
        if row.startswith("v "):
            points.append(list(map(float, row.split()[1:4])))
        elif row.startswith("f "):
            c = [int(k.split("/")[0]) - 1 for k in row.split()[1:]]
            faces += [(c[0], c[i], c[i + 1]) for i in range(1, len(c) - 1)]
    points = np.array(points) * [-1, 1, 1] * p.get("scale", 1.0)      # the loader mirrors x
    points = aboard(points @ matrix(p["rotation"]).T + xyz(p["position"]))
    f += [tuple(k + len(v) for k in t) for t in faces]
    v += [tuple(q) for q in points]
    names += [p["name"]] * len(faces)
tree = BVHTree.FromPolygons(v, f)
print(f"{len(f)} Dreiecke, x {min(q[0] for q in v):.1f}..{max(q[0] for q in v):.1f}")


def line(*keys):
    for a, b in zip(keys, keys[1:]):
        a, b = Vector(a), Vector(b)
        n = max(1, int((b - a).length / 0.1))
        yield from (a.lerp(b, k / n) for k in range(n))


def stair(k0, k1):
    for i in range(k0 * 4, k1 * 4 + 1):
        k = i / 4
        t = math.radians(26 * k)
        z = DECK + (UPPER - DECK) * k / 16 if k <= 16 else UPPER + (HELM - UPPER) * (k - 16) / 14
        yield STAIR + Vector((0.85 * math.cos(t), 0.85 * math.sin(t), z))


e1, e2 = (Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0)) for a in (56, 60))
WAYS = {
    "Landeplatz - Tor - Halle": line((-5.2, -29, DECK), (-5.4, -17, DECK), (-6.1, -14, DECK), (-6.1, 1.0, DECK)),
    "Halle - Bug - Kanzel": line((-6.19, 1.0, DECK), (-9, 0.4, DECK), (-19, 0, DECK), (-46, 0, DECK), (-48.0, 0, DECK)),
    "Halle - Maschinenraum": line((-6.19, 1.0, DECK), (1, 1.6, DECK), (7, 1.6, DECK), (10, 0, DECK), (34.3, 0, DECK)),
    "Halle - Oberdeck": stair(1, 15),
    "Oberdeck - Bruecke": stair(17, 29),
    "Oberdeck": line(STAIR + e1 * 2.5 + Vector((0, 0, UPPER)), (0, 2.0, UPPER), (7.6, 2.4, UPPER), (8.8, 0.2, UPPER), (13, 0, UPPER)),
    "Bruecke": line(STAIR + e2 * 2.5 + Vector((0, 0, HELM)), (-5.6, 1.4, HELM), (-5.9, 0.05, HELM)),
}


def room(p):
    """How much air is around a player whose feet are at p, and what is nearest"""
    near = min((tree.find_nearest(p + Vector((0, 0, h))) for h in (0.8, 1.15, 1.5)), key=lambda q: q[3])
    return near[3], names[near[2]], near[0]


bad = 0
for name, way in WAYS.items():
    hits, falls, narrow, n, last = [], [], 9.0, 0, None
    for p in way:
        n += 1
        d = tree.ray_cast(p + Vector((0, 0, 0.9)), Vector((0, 0, -1)), 2.0)
        if d[0] is None or (last is not None and abs(d[0].z - last) > 0.4):
            falls.append(tuple(round(c, 1) for c in p) + (None if d[0] is None else round(d[0].z, 2),))
        last = d[0].z if d[0] else last
        r, what, where = room(Vector((p.x, p.y, last if last is not None else p.z)))
        narrow = min(narrow, r)
        if r < R:
            hits.append((tuple(round(c, 1) for c in p), what, round(r, 2), tuple(round(c, 1) for c in where)))
    bad += len(hits) + len(falls)
    print(f"WEG {name:26s} {n:4d} Punkte, engste Stelle {narrow:.2f} m, Anstoss {len(hits)} {hits[:3]}, kein Boden {len(falls)} {falls[:4]}")
for t in cfg["Props"].get("translatorText", []):
    q = Vector(aboard(xyz(t["position"]))[0])
    best = max(((room(q + Vector((r * math.cos(a), r * math.sin(a), 0)))[0], r, round(math.degrees(a))) for r in (1.0, 1.4, 1.8) for a in np.arange(0, 6.28, 0.26)
                if tree.ray_cast(q + Vector((r * math.cos(a), r * math.sin(a), 0.9)), Vector((0, 0, -1)), 1.5)[0]), default=(0, 0, 0))
    ground = tree.ray_cast(q + Vector((0, 0, 0.5)), Vector((0, 0, -1)), 3)[0]
    around = tree.find_nearest(q + Vector((0, 0, 0.55)))[3]
    print(f"TEXT {t.get('rename', '?'):34s} {tuple(round(c, 2) for c in q)} Boden {'-' if ground is None else round(ground.z - q.z, 2)} m, Luft um den Text {around:.2f} m, Platz davor {best[0]:.2f} m")
    bad += best[0] < R
print("ERGEBNIS:", "frei" if not bad else f"{bad} Stellen")
