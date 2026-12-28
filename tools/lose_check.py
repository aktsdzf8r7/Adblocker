# -*- coding: utf-8 -*-
"""
Finds parts of exported models that hang on nothing: pieces that neither cut through nor come within GAP metres of the
rest. Exact (triangle against triangle), so it also works for the kilometre-long cannon.

Usage:  blender -b -P tools/lose_check.py -- model.obj [more.obj] [--fix]
--fix takes away loose splinters shorter than SPLINTER metres (left by the wear). Afterwards run tools/netz.py.
"""
import sys

from mathutils import Vector
from mathutils.bvhtree import BVHTree

GAP, SPLINTER = 0.12, 1.5      # splinters of a very large model may be larger, up to 0.25 % of it


def find(parent, i):
    while parent[i] != i:
        parent[i] = parent[parent[i]]
        i = parent[i]
    return i


def check(path, fix):
    lines = open(path, encoding="utf-8").read().split("\n")
    v, f, mats, at, mat = [], [], [], [], ""
    index, spots = {}, []
    for i, ln in enumerate(lines):
        if ln.startswith("v "):
            p = tuple(float(x) for x in ln.split()[1:4])
            key = tuple(round(x, 3) for x in p)
            if key not in index:
                index[key] = len(v)
                v.append(Vector(p))
            spots.append(index[key])
        elif ln.startswith("usemtl "):
            mat = ln.split()[1]
        elif ln.startswith("f "):
            t = [spots[int(q.split("/")[0]) - 1] for q in ln.split()[1:]]
            f.append(t)
            mats.append(mat)
            at.append(i)
    parent = list(range(len(v)))
    for t in f:
        for a in t[1:]:
            parent[find(parent, a)] = find(parent, t[0])
    tree = BVHTree.FromPolygons(v, f)
    # a second tree, moved by a hair: a tree against itself would leave out touching faces
    other = BVHTree.FromPolygons([p + Vector((0.0007, 0.0011, 0.0005)) for p in v], f)
    for a, b in tree.overlap(other):
        ra, rb = find(parent, f[a][0]), find(parent, f[b][0])
        if ra != rb:
            parent[ra] = rb
    groups = {}
    for i, t in enumerate(f):
        groups.setdefault(find(parent, t[0]), []).append(i)
    order = sorted(groups.values(), key=len, reverse=True)
    # what does not cut through: near enough? Repeated, as a loose part may hang on another loose part
    main, rest, gone = list(order[0]), order[1:], set()
    changed = True
    while changed and rest:
        changed = False
        big = BVHTree.FromPolygons(v, [f[i] for i in main])
        spots_main = None
        left = []
        for part in rest:
            corners = {a for i in part for a in f[i]}
            near = any(big.find_nearest(v[a], GAP)[0] is not None for a in corners)
            if not near:
                small = BVHTree.FromPolygons(v, [f[i] for i in part])
                lo = [min(v[a][k] for a in corners) - GAP for k in range(3)]
                hi = [max(v[a][k] for a in corners) + GAP for k in range(3)]
                if spots_main is None:
                    spots_main = {a for i in main for a in f[i]}
                near = any(small.find_nearest(v[a], GAP)[0] is not None for a in spots_main
                           if lo[0] < v[a].x < hi[0] and lo[1] < v[a].y < hi[1] and lo[2] < v[a].z < hi[2])
            if near:
                main += part
                changed = True
            else:
                left.append(part)
        rest = left
    whole = max(max(p[k] for p in v) - min(p[k] for p in v) for k in range(3))
    print("%-26s %d loose" % (path.split("/")[-1], len(rest)))
    for part in rest:
        corners = [v[a] for i in part for a in f[i]]
        lo, hi = (Vector([fn(c[k] for c in corners) for k in range(3)]) for fn in (min, max))
        small = max(hi - lo) < max(SPLINTER, whole * 0.0025)
        print("   ", [round(x, 1) for x in lo], [round(x, 1) for x in hi], mats[part[0]], len(part), "faces", "(splinter)" if small else "")
        if small:
            gone.update(at[i] for i in part)
    if fix and gone:
        open(path, "w", encoding="utf-8", newline="\n").write("\n".join(ln for i, ln in enumerate(lines) if i not in gone))
        print("    %d faces taken away" % len(gone))


args = sys.argv[sys.argv.index("--") + 1:]
for name in args:
    if not name.startswith("--"):
        check(name, "--fix" in args)
