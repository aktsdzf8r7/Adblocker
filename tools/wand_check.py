# -*- coding: utf-8 -*-
"""
Walls that exist from one side only. The game neither draws nor feels a surface from behind: seen from there it is
see-through, and one walks right through it, into the hollow of a wall or tower, and is caught there.

Every place a player can get to is found (a ball of 0.8 m rolled in from outside, through doors and holes), and every
face whose back can be seen from there is reported.

    python tools/wand_check.py model.netz|model.obj [...] [--boden y] [--liste]     exit code 1 if anything is left
    python tools/wand_check.py model.obj [...] --fix [--seed n]   gives every such face its missing back, in the file (and in the
                                                          .netz beside it)

--boden: nobody comes from below this height (default for the models of Zeki.BinaeresMysterium: 0).
Needs: numpy, scipy, trimesh, embreex.
"""
import os
import sys

import numpy as np
import trimesh
from scipy import ndimage
from trimesh.ray.ray_pyembree import RayMeshIntersector

RADIUS = 0.4            # of the player


def read(path):
    """(corner positions, triangles, slot of each triangle, slot names) in the game's coordinates"""
    if path.endswith(".netz"):
        raw = open(path, "rb").read()
        n, slots = np.frombuffer(raw, "<i4", 2, 4)
        pos, o = np.frombuffer(raw, "<f4", 3 * n, 12).reshape(-1, 3), 12 + 32 * n
        tris, ids, names = [], [], []
        for s in range(slots):
            ln = int(np.frombuffer(raw, "<i4", 1, o)[0])
            names.append(raw[o + 4:o + 4 + ln].decode())
            o += 4 + ln
            size = int(np.frombuffer(raw, "<i4", 1, o)[0])
            tris.append(np.frombuffer(raw, "<i4", size, o + 4).reshape(-1, 3))
            ids.append(np.full(len(tris[-1]), s))
            o += 4 + 4 * size
        return pos.astype(float), np.concatenate(tris), np.concatenate(ids), names
    v, f, ids, names, slot = [], [], [], [], 0
    for ln in open(path, encoding="utf-8"):
        t = ln.split()
        if not t:
            continue
        if t[0] == "v":
            v.append((-float(t[1]), float(t[2]), float(t[3])))
        elif t[0] == "usemtl":
            if t[1] not in names:
                names.append(t[1])
            slot = names.index(t[1])
        elif t[0] == "f":
            c = [int(x.split("/")[0]) - 1 for x in t[1:]]
            for i in range(1, len(c) - 1):
                f.append((c[0], c[i + 1], c[i]))
                ids.append(slot)
    return np.array(v), np.array(f), np.array(ids), names


def weld(pos):
    _, first, inv = np.unique(np.round(pos * 1000).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    return pos[first], inv.ravel()


def reach(pos, tri, ground, h=0.3):
    """Grid of the places the player's middle can get to: (mask, origin, cell size)"""
    lo, hi = pos.min(0) - 2.5, pos.max(0) + 2.5
    h = max(h, (np.prod(hi - lo) / 9e6) ** (1 / 3))
    shape = np.ceil((hi - lo) / h).astype(int) + 1
    a, b, c = (pos[tri[:, k]] for k in range(3))
    # points all over the surface, closer together than the cells
    size = np.maximum(np.linalg.norm(b - a, axis=1), np.maximum(np.linalg.norm(c - a, axis=1), np.linalg.norm(c - b, axis=1)))
    full = np.zeros(shape, bool)
    steps = np.maximum(1, np.ceil(size / (h * 0.7)).astype(int))
    for n in np.unique(steps):
        k = steps == n
        i, j = np.meshgrid(np.arange(n + 1), np.arange(n + 1))
        w = np.stack([i[i + j <= n], j[i + j <= n]], -1) / n
        for part in np.array_split(np.flatnonzero(k), max(1, int(k.sum() * len(w) / 4e6))):
            p = a[part, None] + (b - a)[part, None] * w[None, :, :1] + (c - a)[part, None] * w[None, :, 1:]
            q = np.round((p.reshape(-1, 3) - lo) / h).astype(int)
            full[q[:, 0], q[:, 1], q[:, 2]] = True
    free = ndimage.distance_transform_edt(~full, sampling=h) > RADIUS
    if ground is not None:
        free[:, np.arange(shape[1]) * h + lo[1] < ground + 0.2] = False
    lab, _ = ndimage.label(free)
    border = np.unique(np.concatenate([lab[0].ravel(), lab[-1].ravel(), lab[:, -1].ravel(), lab[:, :, 0].ravel(), lab[:, :, -1].ravel()]))
    return np.isin(lab, border[border > 0]), lo, h


def exposed(pos, tri, ground=None, rays=20, seed=1):
    """Indices of the triangles whose back a player can see, and the solid angle share of each."""
    pos, inv = weld(pos)
    tri = inv[tri]
    a, b, c = (pos[tri[:, k]] for k in range(3))
    n = np.cross(b - a, c - a)
    area = np.linalg.norm(n, axis=1) / 2
    n = n / np.maximum(area * 2, 1e-12)[:, None]
    mask, lo, h = reach(pos, tri, ground)
    # faces that already have a back: the same three corners the other way round
    turn = np.array([np.roll(t, -int(np.argmin(t))) for t in tri])
    have = {(x, y, z) for x, y, z in turn.tolist()}
    twin = np.array([(x, z, y) in have for x, y, z in turn.tolist()])
    todo = np.flatnonzero((area > 1e-5) & ~twin)
    scene = RayMeshIntersector(trimesh.Trimesh(pos, tri, process=False))
    rng, seen = np.random.default_rng(seed), np.zeros(len(tri))
    far = max(14.0, 40 * h)
    ts = np.arange(0.3, far, max(0.3, h))
    for part in np.array_split(todo, max(1, len(todo) * rays // 400000)):
        w = rng.random((len(part), rays, 2))
        w = np.where(w.sum(-1, keepdims=True) > 1, 1 - w, w) * 0.94 + 0.02
        p = a[part, None] + (b - a)[part, None] * w[..., :1] + (c - a)[part, None] * w[..., 1:] - n[part, None] * 0.003
        d = rng.normal(size=p.shape)
        d /= np.linalg.norm(d, axis=-1, keepdims=True)
        d = np.where((d * n[part, None]).sum(-1, keepdims=True) > 0, -d, d) - n[part, None] * 0.05
        d /= np.linalg.norm(d, axis=-1, keepdims=True)
        p, d = p.reshape(-1, 3), d.reshape(-1, 3)
        hit = np.full(len(p), far)
        loc, ray, _ = scene.intersects_location(p, d, multiple_hits=False)
        hit[ray] = np.linalg.norm(loc - p[ray], axis=1)
        ok = np.zeros(len(p), bool)
        for t in ts:
            k = np.flatnonzero((hit > t) & ~ok)
            if not len(k):
                break
            q = np.round((p[k] + d[k] * t - lo) / h).astype(int)
            inside = ((q >= 0) & (q < mask.shape)).all(1)
            ok[k[~inside]] = True if ground is None else False
            q, k = q[inside], k[inside]
            ok[k] = mask[q[:, 0], q[:, 1], q[:, 2]]
        seen[part] = ok.reshape(len(part), rays).mean(1)
    return seen, area, (a + b + c) / 3, n


def fix(path, ground, seed=7):
    """Adds the missing backs to an .obj: the same corners the other way round, with normals that point backwards."""
    lines = open(path, encoding="utf-8").read().split("\n")
    pos, tri, ids, names = read(path)
    back = np.flatnonzero(exposed(pos, tri, ground, rays=64, seed=seed)[0] > 0)
    want, at, slot, out, normals = set(back.tolist()), 0, None, {}, 0
    for ln in lines:
        if ln.startswith("vn "):
            normals += 1
        elif ln.startswith("usemtl "):
            slot = ln
        elif ln.startswith("f "):
            c = ln.split()[1:]
            for i in range(1, len(c) - 1):
                if at in want:
                    out.setdefault(slot, []).append((c[0], c[i + 1], c[i]))
                at += 1
    if not out:
        return 0
    turned, vn = {}, [ln.split()[1:4] for ln in lines if ln.startswith("vn ")]
    faces = []
    for slot, tris in out.items():
        faces.append(slot)
        for t in tris:
            c = []
            for x in t:
                v, vt, n = x.split("/")
                c.append(f"{v}/{vt}/{turned.setdefault(int(n), normals + len(turned) + 1)}")
            faces.append("f " + " ".join(c))
    new = ["vn " + " ".join("%.4f" % -float(x) for x in vn[n - 1]) for n in turned]
    while lines and not lines[-1].strip():
        lines.pop()
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines + new + faces) + "\n")
    if os.path.exists(path[:-4] + ".netz"):
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import netz
        netz.convert(path)
    return len(back)


def main():
    args, bad = sys.argv[1:], 0
    ground = float(args[args.index("--boden") + 1]) if "--boden" in args else None
    seed = int(args[args.index("--seed") + 1]) if "--seed" in args else 7      # another one finds other slivers
    for path in [x for x in args if x.endswith((".netz", ".obj"))]:
        g = 0.0 if ground is None and "BinaeresMysterium" in os.path.abspath(path) else ground
        if "--fix" in args:
            print(f"{os.path.basename(path):28s} {fix(path, g, seed):6d} Rückseiten ergänzt", flush=True)
            continue
        pos, tri, ids, names = read(path)
        seen, area, mid, _ = exposed(pos, tri, g)
        k = seen > 0.1          # less is a ray that slipped through along an edge
        total = area[k].sum()
        bad += total > 0.05
        print(f"{os.path.basename(path):28s} {len(tri):7d} Dreiecke, von hinten offen: {k.sum():6d} = {total:9.2f} m2 von {area.sum():9.0f}", flush=True)
        if "--liste" in args and k.any():
            for s, name in enumerate(names):
                m = k & (ids == s)
                if m.any():
                    print(f"      {name:22s} {area[m].sum():8.2f} m2")
    sys.exit(bad > 0)


if __name__ == "__main__":
    main()
