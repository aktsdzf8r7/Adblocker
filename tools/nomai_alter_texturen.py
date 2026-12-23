# -*- coding: utf-8 -*-
"""Textures of the wear pass (nomai_alter.py), the same for every mod:

    python tools/nomai_alter_texturen.py path/to/Zeki.Mod [...]

schmutz_wand.png, schmutz_boden.png: how much dirt (grey), laid over the hull as a see-through layer.
bruch.jpg: rough stone where something broke off. patina.jpg: verdigris on copper."""
import math
import os
import sys

import numpy as np
from PIL import Image

MODS = sys.argv[1:]
sys.argv = sys.argv[:2]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extraplanets_terrain import Tile, mix  # noqa: E402
from schleier_build import smoothstep  # noqa: E402


class Fine(Tile):
    N = 1024


def scratches(t, n, length, width, lean=0.6):
    out = np.zeros((t.N, t.N))
    for _ in range(n):
        x, y, a = t.rng.uniform(0, 1), t.rng.uniform(0, 1), t.rng.normal(0, lean)
        L = length * t.rng.uniform(0.3, 1.0)
        dx, dy = (t.x - x + 0.5) % 1 - 0.5, (t.y - y + 0.5) % 1 - 0.5
        u, v = dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a) + 0.6 * dx * dx
        out = np.maximum(out, (np.abs(u) < L) * (1 - np.abs(u) / L) * np.clip(1.4 - np.abs(v) / (width * t.rng.uniform(0.5, 1.2)), 0, 1))
    return out


def wall():
    """Streaks that ran down, thicker at the top; clouds of soot; fine scratches. Row 0 is the top of the tile."""
    t = Fine(71)
    drips = smoothstep(0.02, 0.42, t.fbm(26, 5, fy=2) + 0.35 * t.fbm(5, 3, fy=2))
    thin = smoothstep(0.16, 0.42, t.fbm(70, 3, fy=2)) * smoothstep(-0.2, 0.3, t.fbm(4, 4))
    cloud = smoothstep(-0.35, 0.55, t.fbm(4, 7, 0.62))
    grain = smoothstep(-0.1, 0.5, t.fbm(40, 4, 0.7))
    a = 0.30 + 0.38 * cloud + 0.34 * drips * (0.4 + 0.6 * cloud) + 0.22 * thin + 0.16 * grain - 0.1
    return np.clip(np.maximum(a, 0.7 * scratches(t, 60, 0.05, 0.0011)), 0, 1)


def floor():
    """Dust trodden into the joints, puddle rims, scratches in every direction."""
    t = Fine(72)
    cloud = smoothstep(-0.4, 0.5, t.fbm(3, 7, 0.62))
    rim = smoothstep(0.05, 0.0, np.abs(t.fbm(4, 4, 0.5) - 0.12)) * 0.4
    d1, d2, _ = t.cells(90)[:3]
    cells = (1 - smoothstep(0.0, 0.006, d2 - d1)) * smoothstep(0.0, 0.3, t.fbm(3, 3))
    grain = smoothstep(-0.1, 0.5, t.fbm(48, 4, 0.7))
    return np.clip(np.maximum(0.20 + 0.45 * cloud + rim * cloud + 0.2 * grain + 0.5 * cells, 0.6 * scratches(t, 110, 0.05, 0.0011, 3.0)), 0, 1)


def broken():
    t = Tile(73)
    d1, d2, who = t.cells(130)[:3]
    tone = t.rng.uniform(-0.18, 0.18, 130)[who]
    h = t.fbm(6, 6, 0.65)
    col = np.asarray((122, 104, 84), float) * (1 + tone + 0.55 * h - 0.5 * (1 - smoothstep(0, 0.012, d2 - d1)))[..., None]
    return mix(col, (176, 158, 132), smoothstep(0.25, 0.6, t.fbm(18, 4)) * 0.5)


def verdigris():
    t = Tile(74)
    a, b = t.fbm(5, 6, 0.62), t.fbm(16, 5, 0.6)
    col = np.asarray((82, 104, 88), float) * (1 + 0.55 * b)[..., None]
    col = mix(col, (128, 154, 134), smoothstep(0.1, 0.5, a) * 0.6)
    col = mix(col, (104, 66, 38), smoothstep(0.12, 0.42, t.fbm(9, 5, 0.6)) * 0.85)
    drips = smoothstep(0.1, 0.4, t.fbm(30, 4, fy=2))
    return mix(col, (52, 66, 58), drips * 0.35)


if __name__ == "__main__":
    pics = {"schmutz_wand.png": wall(), "schmutz_boden.png": floor(), "bruch.jpg": broken(), "patina.jpg": verdigris()}
    for mod in MODS:
        folder = os.path.join(mod, "assets/textures")
        os.makedirs(folder, exist_ok=True)
        for name, p in pics.items():
            im = Image.fromarray((np.clip(p * (255 if p.ndim == 2 else 1), 0, 255)).astype("u1"))
            im = im.quantize(32).convert("L") if p.ndim == 2 else im
            im.save(os.path.join(folder, name), **({"quality": 88} if name.endswith("jpg") else {"optimize": True}))
            print(mod, name, os.path.getsize(os.path.join(folder, name)) // 1024, "kB")
