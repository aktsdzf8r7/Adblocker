# -*- coding: utf-8 -*-
"""
Schwermut's gas: the numbers and pictures for GasGiant.cs, and the same sums as in Logic/Gas.cs so that
mysterium_vorschau.py can show the fog (--gas) the way the game should.

New Horizons' own planet fog is stretched over the whole radius (invisible on a giant) and multiplies its tint in twice
(dark grey becomes black in front of black space). It stays in as a faint base; what one sees is built here.
"""
import math
import os

import numpy as np

CLOUD = 7000.0              # radius of Schwermut's clouds
GAS = {
    "body": "Schwermut", "cloud": CLOUD, "core": 176.0, "fine": 38.0, "coarse": 115.0, "tile": 820.0,
    "sightCore": 210.0, "sight": 105.0, "lampSight": 330.0,
    "mistFirst": 15.0, "mistLast": 260.0, "mistLayers": 13, "mistCore": 125.0, "mist": 72.0,
    "coreColor": [0.34, 0.35, 0.40], "deepColor": [0.24, 0.24, 0.275], "topColor": [0.47, 0.47, 0.51],
    "haze": [70.0, 200.0, 380.0, 620.0, 930.0, 1320.0, 1800.0, 2400.0], "hazeScale": 1000.0, "hazeStrength": 0.27,
    "rimEnd": 1.5, "rimStrength": 0.96, "wisps": 150, "wispBox": 460.0, "wispStrength": 0.42, "wind": 9.0, "arrival": 13600.0,
    "gasTexture": "assets/textures/gas.png", "hazeTexture": "assets/textures/dunst.png", "wispTexture": "assets/textures/schwaden.png", "lampTexture": "assets/textures/lampe.png",
}


# ------------------------------------------------------------------------------------------ pictures
def spectrum(n, power, seed, stretch=1.0, low=1.0):
    """Cloudy noise that repeats without a seam, 0..1, evenly spread."""
    rng = np.random.default_rng(seed)
    fy, fx = np.meshgrid(np.fft.fftfreq(n) * n, np.fft.rfftfreq(n) * n, indexing="ij")
    f = np.hypot(fx * stretch, fy)
    amp = np.where(f < low, 0, 1 / np.maximum(f, 1) ** power)
    a = np.fft.irfft2(amp * np.exp(2j * math.pi * rng.random(f.shape)), (n, n))
    order = np.argsort(np.argsort(a.ravel())) / a.size
    return order.reshape(n, n)


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def save(mod, rel, rgb, alpha):
    from PIL import Image       # Blender, which imports this file for the preview, does not have it
    a = np.concatenate([np.broadcast_to(rgb, (*alpha.shape, 3)), alpha[..., None]], -1)
    path = os.path.join(mod, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype("u1"), "RGBA").save(path, optimize=True)


def pictures(mod, noise):
    """noise: et.Noise, for the haze that spans the whole globe."""
    n = 512
    big, small = spectrum(n, 1.7, 11, 2.2), spectrum(n, 1.25, 12, 1.6, 4)
    billow = 0.68 * big + 0.32 * small
    # billows in light and dark grey; never quite empty, so that the fog stays closed
    tone = 0.62 + 0.62 * smooth(0.15, 0.9, billow)
    save(mod, GAS["gasTexture"], (tone[..., None] * [1.0, 1.0, 1.03]) / 1.27, 0.62 + 0.38 * smooth(0.2, 0.75, billow))
    # wisps: a torn soft blot
    y, x = np.mgrid[-1:1:256j, -1:1:256j]
    a, b = spectrum(256, 1.6, 21, 1.8), spectrum(256, 1.2, 22, 1.4, 3)
    r = np.hypot(x, y) + 0.34 * (a - 0.5) + 0.12 * (b - 0.5)
    save(mod, GAS["wispTexture"], (0.8 + 0.2 * b)[..., None], (1 - smooth(0.05, 0.86, r)) * (0.45 + 0.55 * a) * (1 - smooth(0.8, 0.98, np.hypot(x, y))))
    # the lamps' glow: a bright heart, a wide soft halo
    r = np.hypot(x, y)
    save(mod, GAS["lampTexture"], np.ones(3), np.clip(np.exp(-(r * 9) ** 2) + 0.55 * np.exp(-r * 6.5), 0, 1) * (1 - smooth(0.6, 1, r)))
    # haze of the whole globe: torn bands
    W = 1024
    lon, lat = np.meshgrid((np.arange(W) + 0.5) / W * math.tau, (np.arange(W // 2) + 0.5) / (W // 2) * math.pi - math.pi / 2)
    d = np.stack([np.cos(lat) * np.cos(lon), np.sin(lat), np.cos(lat) * np.sin(lon)], -1)
    warp = 0.12 * noise.fbm(d * [1, 2.5, 1], 4, 2.0)
    v = 0.5 + 0.9 * noise.fbm(d * [0.7, 6, 0.7] + warp[..., None] * 3, 6, 2.2) + 0.35 * noise.fbm(d + 3, 5, 8.0)
    v = v[::-1]             # picture rows from the top, latitude from the bottom
    save(mod, GAS["hazeTexture"], (0.8 + 0.2 * smooth(0.2, 0.8, v))[..., None], 0.35 + 0.65 * smooth(0.22, 0.78, v))


# ------------------------------------------------------------------------------------------ the sums of Logic/Gas.cs
def shells():
    g, r, out = GAS, GAS["core"], []
    while r < g["cloud"] - g["coarse"] * 0.4:
        out.append(r)
        r += g["fine"] + (g["coarse"] - g["fine"]) * float(smooth(g["core"], g["core"] * 3, r))
    return out


def sight(r):
    return GAS["sightCore"] + (GAS["sight"] - GAS["sightCore"]) * float(smooth(GAS["core"] * 1.3, GAS["core"] * 4, r))


def shell_alpha(spacing, s, d):
    return (1 - math.exp(-spacing / s)) * float(smooth(0, spacing, abs(d)))


def mist(r):
    """Radii and opacities of the fog around the camera."""
    g = GAS
    s = g["mistCore"] + (g["mist"] - g["mistCore"]) * float(smooth(g["core"] * 1.3, g["core"] * 4, r))
    q = [g["mistFirst"] * (g["mistLast"] / g["mistFirst"]) ** (i / (g["mistLayers"] - 1)) for i in range(g["mistLayers"])]
    return q, [1 - math.exp(-(b - a) / s) for a, b in zip([0.0] + q, q)]


def tone(r):
    g = GAS
    a, b, c = (np.array(g[k]) for k in ("coreColor", "deepColor", "topColor"))
    deep = a + (b - a) * float(smooth(g["core"], g["core"] * 4, r))
    return deep + (c - deep) * float(smooth(g["cloud"] * 0.45, g["cloud"], r))


def day(c):
    return 0.07 + 0.93 * smooth(-0.35, 0.75, c)


def limb(f):
    return smooth(0.03, 0.42, np.abs(f))


def rim(b, end):
    b = np.asarray(b, float)
    return np.where(b <= 1, 1, np.exp(-(b - 1) / (0.27 * (end - 1))) * (1 - smooth(1 + (end - 1) * 0.6, end, b)))


def rim_front(b):
    """The rim in front of the planet, so that its edge melts into the haze."""
    return np.clip((np.asarray(b, float) - 0.5) / 0.5, 0, 1) ** 3.6


def under_sun(r, cos_sun):
    """Gas near the clouds is darker on the night side; deep down it is always the same twilight."""
    return 1 - 0.6 * float(smooth(GAS["cloud"] * 0.5, GAS["cloud"], r)) * (1 - float(day(cos_sun)))


def wisp_fade(d, box):
    return smooth(27, 80, d) * (1 - smooth(box * 0.32, box * 0.5, d))
