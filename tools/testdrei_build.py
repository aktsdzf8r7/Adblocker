# -*- coding: utf-8 -*-
"""
Zeki.TestDrei: three small asteroids that circle each other in the orbit of Timber Hearth. A test, nothing more.

New Horizons only knows pairs (FocalPoint). Here an invisible middle orbits Timber Hearth, and the three run around it on one
circle, 120 degrees apart. The middle pulls exactly as the other two would, so all three stay on their places for good.

    python tools/testdrei_build.py path/to/Zeki.TestDrei      writes terrain and configs, then plays 22 minutes of orbits
"""
import json
import math
import os
import shutil
import sys

import numpy as np
from PIL import Image

MOD = os.path.abspath(sys.argv[1])
TOOLS = os.path.dirname(os.path.abspath(__file__))
os.makedirs(os.path.join(MOD, "planets/assets"), exist_ok=True)
sys.path.insert(0, TOOLS)
from extraplanets_terrain import Noise, smoothstep  # noqa: E402

SCHEMA = "https://raw.githubusercontent.com/Outer-Wilds-New-Horizons/new-horizons/main/NewHorizons/Schemas/"
HOME, HOME_RADIUS, HOME_GRAVITY = 560.0, 254.0, 12.0        # the trio's way around Timber Hearth; the Attlerock is at 900
RING = 55.0                                                 # each asteroid to the middle: 95 m from one to the next
CORE, PULL = 30.0, 0.5                                      # size and gravity of the middle: one turn in about 90 seconds
SIZE, GRAVITY = 14.0, 4.0
#        name     colour           stretched along   own turn (minutes)
STONES = [("Test 1", (176, 98, 74), (1.22, 0.92, 0.95), 3.0), ("Test 2", (112, 142, 92), (0.92, 0.88, 1.24), -4.0), ("Test 3", (92, 120, 166), (1.0, 1.18, 0.88), 2.2)]


def write(rel, data):
    path = os.path.join(MOD, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def sphere(w):
    lat = (0.5 - (np.arange(w // 2) + 0.5) / (w // 2)) * math.pi
    lon = (np.arange(w) + 0.5) / w * math.tau
    lat, lon = np.meshgrid(lat, lon, indexing="ij")
    return np.stack([np.cos(lat) * np.cos(lon), np.sin(lat), np.cos(lat) * np.sin(lon)], -1)


def shape(k, d):
    """Height in metres: a crooked potato with craters; and how deep in a crater, how high on a rim"""
    n, rng = Noise(900 + k), np.random.default_rng(40 + k)
    h = SIZE * (np.linalg.norm(d / np.array(STONES[k][2]), axis=-1) ** -1 - 1) * 0.9 + SIZE + 2.2 * n.fbm(d + k, 3, 1.3) + 0.9 * n.fbm(d, 5, 4.5)
    pit, rim = np.zeros(d.shape[:-1]), np.zeros(d.shape[:-1])
    for _ in range(16):
        c = rng.normal(size=3)
        c /= np.linalg.norm(c)
        r = rng.uniform(1.0, 4.6) * rng.uniform(0.6, 1)
        q = np.arccos(np.clip(d @ c, -1, 1)) * SIZE / r * (1 + 0.12 * n.fbm(d * 1.5 + 7, 2, 5.0))
        bowl, edge = 1 - smoothstep(0.25, 1.0, q), np.exp(-((q - 1.05) / 0.2) ** 2)
        h = h - bowl * r * 0.36 + edge * r * 0.1
        pit, rim = np.maximum(pit, bowl), np.maximum(rim, edge)
    return h, pit, rim


def stone(k):
    name, colour, _, turn = STONES[k]
    slug = f"test{k + 1}"
    h = shape(k, sphere(512))[0]
    low, high = float(h.min()) - 0.01, float(h.max()) + 0.01
    Image.fromarray(np.round((h - low) / (high - low) * 65535).astype(np.uint16)).save(os.path.join(MOD, f"planets/assets/{slug}_height.png"))
    d = sphere(2048)
    fine, pit, rim = shape(k, d)
    n = Noise(950 + k)
    col = np.asarray(colour, float) * (0.86 + 0.5 * n.fbm(d, 6, 7.0) + 0.35 * n.fbm(d + 3, 4, 38.0) - 0.34 * pit + 0.34 * rim)[..., None]
    grey = smoothstep(0.02, 0.35, n.fbm(d + 11, 5, 3.0))[..., None] * 0.55
    col = col * (1 - grey) + np.array((112, 106, 102.0)) * (0.8 + 0.6 * n.fbm(d + 5, 5, 11.0))[..., None] * grey
    col = col * (1 - 0.6 * (1 - smoothstep(0.0, 0.05, np.abs(n.fbm(d + 21, 4, 5.0)))) * (1 - pit))[..., None]       # cracks
    Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).save(os.path.join(MOD, f"planets/assets/{slug}.jpg"), quality=90)
    write(f"planets/{slug}.json", {
        "$schema": SCHEMA + "body_schema.json", "name": name, "starSystem": "SolarSystem", "canShowOnTitle": False,
        "Base": {"surfaceSize": SIZE, "surfaceGravity": GRAVITY, "gravityFallOff": "inverseSquared", "soiOverride": 42},
        "Orbit": {"primaryBody": "Test Mitte", "isMoon": True, "semiMajorAxis": RING, "eccentricity": 0, "inclination": 0, "trueAnomaly": 120 * k, "siderealPeriod": turn,
                  "showOrbitLine": True, "tint": dict(zip("rgba", (*colour, 255)))},
        "HeightMap": {"heightMap": f"planets/assets/{slug}_height.png", "textureMap": f"planets/assets/{slug}.jpg", "minHeight": round(low, 3), "maxHeight": round(high, 3), "resolution": 128},
        "AmbientLights": [{"outerRadius": 40, "innerRadius": 0, "intensity": 0.35, "tint": {"r": 190, "g": 200, "b": 220, "a": 255}}],
        "ReferenceFrame": {"bracketRadius": 20, "targetColliderRadius": 32, "maxTargetDistance": 5000}, "ShipLog": {"mapMode": {"remove": True}}})
    return low, high


def orbits(top):
    """The game's own steps (60 a second, single precision) for one loop: how far do the three get from their places?"""
    f = np.float32
    ways = {n: json.load(open(os.path.join(MOD, f"planets/{n}.json"), encoding="utf-8")) for n in ("mitte", "test1", "test2", "test3")}
    a = np.radians([ways[f"test{k}"]["Orbit"]["trueAnomaly"] for k in (1, 2, 3)])
    out, on = np.stack([np.cos(a), 0 * a, np.sin(a)], 1), np.stack([-np.sin(a), 0 * a, np.cos(a)], 1)
    mu, home = PULL * CORE, HOME_GRAVITY * HOME_RADIUS
    c, vc = np.array([HOME, 0, 0], f), np.array([0, 0, math.sqrt(home)], f)
    p, v = (c + out * RING).astype(f), (vc + on * math.sqrt(mu)).astype(f)
    dt, seen = f(1 / 60), []
    for i in range(22 * 60 * 60):
        g = -c / (c @ c) * f(home)              # linear gravity; the three inherit it from their middle
        q = p - c
        v = v + (g - q / (q * q).sum(1, keepdims=True) * f(mu)) * dt
        vc = vc + g * dt
        p, c = p + v * dt, c + vc * dt
        if i % 30 == 0:
            seen.append([*np.linalg.norm(p - c, axis=1), *(np.linalg.norm(p[k] - p[k - 1]) for k in range(3)), np.linalg.norm(c)])
    seen = np.array(seen)
    print(f"22 Minuten: Abstand zur Mitte {seen[:, :3].min():.1f}..{seen[:, :3].max():.1f} m, untereinander {seen[:, 3:6].min():.1f}..{seen[:, 3:6].max():.1f} m, "
          f"zu Timber Hearth {seen[:, 6].min():.0f}..{seen[:, 6].max():.0f} m, ein Umlauf {math.tau * RING / math.sqrt(mu):.0f} s, freier Platz {seen[:, 3:6].min() - 2 * top:.0f} m")
    assert seen[:, 3:6].min() > 2 * top + 30 and np.ptp(seen[:, 3:6]) < 6
    # room between Timber Hearth's highest mountains and the Attlerock (900 +- 80)
    assert HOME_RADIUS + 120 < seen[:, 6].min() - RING - top and seen[:, 6].max() + RING + top < 900 - 80 - 60


def main():
    write("manifest.json", {"$schema": "https://raw.githubusercontent.com/ow-mods/owml/master/schemas/manifest_schema.json", "filename": "NewHorizonsConfig.dll", "author": "Zeki", "name": "Test: drei Asteroiden",
                            "uniqueName": "Zeki.TestDrei", "version": "0.0.1", "owmlVersion": "2.15.5", "dependencies": ["xen.NewHorizons"]})
    write("default-config.json", {"$schema": "https://raw.githubusercontent.com/ow-mods/owml/master/schemas/config_schema.json", "enabled": True})
    write("planets/mitte.json", {
        "$schema": SCHEMA + "body_schema.json", "name": "Test Mitte", "starSystem": "SolarSystem", "canShowOnTitle": False,
        "Base": {"surfaceSize": CORE, "surfaceGravity": PULL, "gravityFallOff": "linear", "soiOverride": 110, "gravityAlignmentRadiusOverride": 0, "hasFluidDetector": False},
        "Orbit": {"primaryBody": "TIMBER_HEARTH", "isMoon": True, "semiMajorAxis": HOME, "eccentricity": 0, "inclination": 28, "longitudeOfAscendingNode": 60, "trueAnomaly": 90, "showOrbitLine": False},
        "ReferenceFrame": {"enabled": False, "hideInMap": True}, "MapMarker": {"enabled": False}, "ShipLog": {"mapMode": {"remove": True}}})
    shutil.copy(os.path.join(TOOLS, "../Zeki.Schleiersystem/NewHorizonsConfig.dll"), MOD)
    heights = [stone(k) for k in range(3)]
    for (name, *_), (low, high) in zip(STONES, heights):
        print(f"{name}: Radius {low:.1f}..{high:.1f} m")
    orbits(max(h for _, h in heights))


if __name__ == "__main__":
    main()
