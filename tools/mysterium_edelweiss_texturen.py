# -*- coding: utf-8 -*-
"""Textures of the spaceship Edelweiss: glazed white ceramic, brushed silver, midnight blue enamel and the panels inside.

    python tools/mysterium_edelweiss_texturen.py path/to/Zeki.BinaeresMysterium"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image

MOD = sys.argv[1]
sys.argv = sys.argv[:2]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nomai_alter_texturen import Fine, scratches  # noqa: E402
from schleier_build import smoothstep  # noqa: E402


def mix(a, b, t):
    t = np.clip(t, 0, 1)[..., None]
    return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


def crazing(t, n, width):
    """The net of hairline cracks of an old glaze"""
    d1, d2 = t.cells(n)[:2]
    return 1 - smoothstep(0.0, width, d2 - d1)


def ceramic():
    t = Fine(201)
    c = mix((214, 219, 223), (236, 238, 238), 0.5 + t.fbm(3, 5) * 1.2)
    c = mix(c, (176, 186, 196), 0.55 * smoothstep(0.05, 0.5, t.fbm(5, 6, 0.62)))
    c = mix(c, (150, 142, 128), 0.42 * smoothstep(0.12, 0.5, t.fbm(16, 5, fy=2)))                                 # rust-brown runs
    fine = crazing(t, 280, 0.0018) * smoothstep(-0.12, 0.25, t.fbm(3, 4))
    c = mix(c, (98, 104, 112), 0.55 * fine + 0.75 * crazing(t, 30, 0.0014) * smoothstep(0.0, 0.3, t.fbm(2, 4)))
    pits = smoothstep(0.34, 0.42, t.fbm(60, 3, 0.6))
    c = mix(c, (112, 112, 112), 0.7 * pits)
    chips = smoothstep(0.30, 0.33, t.fbm(12, 6, 0.6)) * smoothstep(0.0, 0.2, t.fbm(3, 3))                          # the glaze is off, bare clay
    c = mix(c, (158, 150, 140), chips)
    return mix(c, (250, 250, 250), 0.5 * scratches(t, 70, 0.06, 0.0009, 2.0))


def silver():
    t = Fine(202)
    brushed = t.fbm(3, 6, 0.75, fy=110)
    c = mix((116, 124, 134), (186, 194, 203), 0.5 + brushed * 1.3)
    c = mix(c, (62, 66, 74), 0.75 * smoothstep(0.02, 0.45, t.fbm(5, 7, 0.62)))                                    # tarnish
    c = mix(c, (128, 112, 86), 0.35 * smoothstep(0.18, 0.45, t.fbm(8, 5)))
    return mix(c, (232, 238, 244), 0.8 * scratches(t, 120, 0.05, 0.001, 3.0))


def enamel():
    t = Fine(203)
    c = mix((23, 34, 74), (36, 52, 104), 0.5 + t.fbm(4, 5) * 1.3)
    c = mix(c, (14, 18, 34), 0.6 * smoothstep(0.0, 0.5, t.fbm(6, 6)))
    c = mix(c, (92, 104, 128), 0.4 * smoothstep(0.15, 0.5, t.fbm(20, 5, fy=2)))
    c = mix(c, (12, 14, 24), 0.6 * crazing(t, 200, 0.0018) * smoothstep(-0.1, 0.2, t.fbm(3, 4)))
    edge = t.fbm(10, 6, 0.6)
    chips = smoothstep(0.27, 0.29, edge) * smoothstep(0.0, 0.2, t.fbm(3, 3))
    c = mix(c, (196, 202, 208), smoothstep(0.24, 0.27, edge) * smoothstep(0.0, 0.2, t.fbm(3, 3)))                 # white ground below the blue
    c = mix(c, (120, 122, 126), chips)
    return mix(c, (150, 164, 196), 0.6 * scratches(t, 90, 0.05, 0.0009, 2.5))


def panels():
    """Inner walls: long panels with a rounded groove between them and rows of small studs"""
    t = Fine(204)
    u, v = (t.x * 6) % 1, (t.y * 2 + 0.5 * (np.floor(t.x * 6) % 2)) % 1
    edge = np.minimum(np.minimum(u, 1 - u) / 6, np.minimum(v, 1 - v) / 2)
    tone = 0.5 + 0.5 * np.sin(np.floor(t.x * 6) * 7.1 + np.floor(t.y * 2 + 0.5 * (np.floor(t.x * 6) % 2)) * 3.7)
    c = mix((104, 113, 124), (138, 146, 156), 0.6 * tone + 0.5 * t.fbm(4, 5) + 0.15)
    c = mix(c, (170, 178, 186), 0.5 * smoothstep(0.010, 0.006, np.abs(edge - 0.008)))
    c = mix(c, (30, 34, 40), 0.95 * smoothstep(0.005, 0.002, edge))
    stud = np.hypot((u - 0.5) / 6, (((v * 5) % 1) - 0.5) / 10)
    c = mix(c, (62, 68, 76), smoothstep(0.0085, 0.0065, stud))
    c = mix(c, (176, 184, 192), smoothstep(0.0055, 0.0035, stud))
    c = mix(c, (58, 58, 58), 0.6 * smoothstep(0.05, 0.5, t.fbm(5, 7, 0.62)))
    c = mix(c, (112, 98, 78), 0.4 * smoothstep(0.15, 0.45, t.fbm(18, 5, fy=2)))
    return mix(c, (190, 196, 204), 0.5 * scratches(t, 60, 0.05, 0.001, 2.0))


def save(job):
    name, make = job
    Image.fromarray(np.clip(make(), 0, 255).astype(np.uint8)).save(os.path.join(MOD, f"assets/textures/{name}.jpg"), quality=88)
    return name


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as pool:
        print(*pool.map(save, (("keramik", ceramic), ("silber", silver), ("emaille", enamel), ("bordwand", panels))))
