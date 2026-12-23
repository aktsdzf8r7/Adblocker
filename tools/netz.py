# -*- coding: utf-8 -*-
"""Turns exported OBJ files into the compact binary meshes the DLL loads (.netz; the format is the one of Mesh.write in
tools/extraplanets_terrain.py). The game reads them many times faster than text, and they are a fraction of the size.

    python tools/netz.py file.obj [...]        writes file.netz next to each

Numbers are rounded to steps of 1/4096 m, 1/128 for normals and 1/1024 for texture coordinates: nobody sees it, and it
halves the zip."""
import struct
import sys

import numpy as np


def convert(path):
    v, vt, vn, corners, slots, slot_of = [], [], [], [], [], []
    slot = 0
    for ln in open(path, encoding="utf-8"):
        t = ln.split()
        if not t:
            continue
        if t[0] == "v":
            v.append(t[1:4])
        elif t[0] == "vt":
            vt.append(t[1:3])
        elif t[0] == "vn":
            vn.append(t[1:4])
        elif t[0] == "usemtl":
            if t[1] not in slots:
                slots.append(t[1])
            slot = slots.index(t[1])
        elif t[0] == "f":
            assert len(t) == 4, path
            # Blender (right-handed) -> Unity (left-handed): x is mirrored below, so the winding turns round
            corners += [t[1], t[3], t[2]]
            slot_of.append(slot)
    names, index = np.unique(np.array(corners), return_inverse=True)
    ids = np.array([[int(x) - 1 for x in n.split("/")] for n in names])
    flip = np.array([-1.0, 1, 1])
    step = lambda a, n: (np.round(np.array(a, float) * n) / n).astype("<f4")  # noqa: E731
    pos, uv, nor = step(v, 4096)[ids[:, 0]] * flip, step(vt, 1024)[ids[:, 1]], step(vn, 128)[ids[:, 2]] * flip
    tri, slot_of = index.reshape(-1, 3), np.array(slot_of)
    keep = [k for k in range(len(slots)) if (slot_of == k).any()]
    out = path[:-4] + ".netz"
    with open(out, "wb") as f:
        f.write(b"NETZ" + struct.pack("<ii", len(pos), len(keep)))
        f.write(pos.astype("<f4").tobytes() + nor.astype("<f4").tobytes() + uv.tobytes())
        for k in keep:
            t = tri[slot_of == k].astype("<i4")
            raw = slots[k].encode()
            f.write(struct.pack("<i", len(raw)) + raw + struct.pack("<i", t.size) + t.tobytes())
    return out, len(pos), len(tri)


if __name__ == "__main__":
    for p in sys.argv[1:]:
        print("%s: %d Ecken, %d Dreiecke" % convert(p))
