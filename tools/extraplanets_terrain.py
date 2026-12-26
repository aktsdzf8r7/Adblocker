# -*- coding: utf-8 -*-
"""
Terrain and textures of "Extra Planets" (Zeki.ExtraPlanets). Everything here is computed, nothing is painted by hand:

  * tiling textures for the models (assets/textures) and for the ground close to the player (planets/assets/tiles)
  * height, colour and emission maps of the round worlds (planets/assets/terrain); New Horizons builds those
  * meshes with baked colour maps for the worlds that are not balls (assets/models): the ring Kringel, the cube
    Kantstein, the hollow shell Kehrseite, the nine shards of Scherbenherz and the islands of Sausewind

tools/extraplanets_build.py imports this module to stand things exactly on the ground: every world has
`at(site, e, n, up)` / `surface(d)` returning a position and the "up" there (Unity coordinates).

Usage:  python tools/extraplanets_terrain.py [path/to/Zeki.ExtraPlanets] [world ...]
"""
import math
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import schleier_build  # noqa: E402
from schleier_build import direction, norm, ramp, smoothstep  # noqa: E402

try:   # compiled, the maps take seconds; without numba (pure numpy) the same numbers take minutes
    import numba

    @numba.njit(parallel=True, fastmath=True, cache=True)
    def _gradient_noise(p, perm, grad):
        out = np.empty(p.shape[0])
        for i in numba.prange(p.shape[0]):
            x, y, z = p[i, 0], p[i, 1], p[i, 2]
            xi, yi, zi = int(np.floor(x)), int(np.floor(y)), int(np.floor(z))
            fx, fy, fz = x - xi, y - yi, z - zi
            u, v, w = fx**3 * (fx * (fx * 6 - 15) + 10), fy**3 * (fy * (fy * 6 - 15) + 10), fz**3 * (fz * (fz * 6 - 15) + 10)
            xi, yi, zi = xi & 255, yi & 255, zi & 255
            total = 0.0
            for dx in range(2):
                for dy in range(2):
                    for dz in range(2):
                        h = perm[perm[perm[xi + dx] + yi + dy] + zi + dz]
                        k = (u if dx else 1 - u) * (v if dy else 1 - v) * (w if dz else 1 - w)
                        total += k * (grad[h, 0] * (fx - dx) + grad[h, 1] * (fy - dy) + grad[h, 2] * (fz - dz))
            out[i] = total
        return out

    @numba.njit(parallel=True, fastmath=True, cache=True)
    def _two_nearest(q, pts):
        a, b, who = np.empty(len(q)), np.empty(len(q)), np.empty(len(q), np.int64)
        for i in numba.prange(len(q)):
            m1, m2, w = -2.0, -2.0, 0
            for j in range(len(pts)):
                c = q[i, 0] * pts[j, 0] + q[i, 1] * pts[j, 1] + q[i, 2] * pts[j, 2]
                if c > m1:
                    m1, m2, w = c, m1, j
                elif c > m2:
                    m2 = c
            a[i], b[i], who[i] = np.arccos(min(1.0, m1)), np.arccos(min(1.0, m2)), w
        return a, b, who
except ImportError:
    _gradient_noise = _two_nearest = None


class Noise(schleier_build.Noise):
    def __call__(self, p):
        p = np.asarray(p, float)
        if _gradient_noise is None or p.ndim < 2:
            return super().__call__(p)
        return _gradient_noise(np.ascontiguousarray(p.reshape(-1, 3)), self.perm, self.grad).reshape(p.shape[:-1])

MOD = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 and os.path.isdir(sys.argv[1]) else os.path.join(os.path.dirname(__file__), "..", "Zeki.ExtraPlanets"))
TAU = math.tau


def save(arr, rel, quality=90):
    path = os.path.join(MOD, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img = arr if isinstance(arr, Image.Image) else Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    img.save(path, **({"quality": quality, "subsampling": 0} if rel.endswith(".jpg") else {"optimize": True}))


def mix(a, b, w):
    w = np.asarray(w)[..., None]
    return a * (1 - w) + np.asarray(b, float) * w


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


# ============================================================================================ tiles
class Tile:
    """Periodic noise on a square."""
    N = 512

    def __init__(self, seed):
        self.rng = np.random.default_rng(seed)
        y, x = np.mgrid[0:self.N, 0:self.N] / self.N
        self.x, self.y = x, y

    def perlin(self, fx, fy=None):
        fy = fy or fx
        a = self.rng.uniform(0, TAU, (fy, fx))
        gx, gy = np.cos(a), np.sin(a)
        X, Y = self.x * fx, self.y * fy
        xi, yi = np.floor(X).astype(int), np.floor(Y).astype(int)
        xf, yf = X - xi, Y - yi
        u, v = xf ** 3 * (xf * (xf * 6 - 15) + 10), yf ** 3 * (yf * (yf * 6 - 15) + 10)

        def g(dx, dy):
            i, j = (yi + dy) % fy, (xi + dx) % fx
            return gx[i, j] * (xf - dx) + gy[i, j] * (yf - dy)

        return (g(0, 0) * (1 - u) + g(1, 0) * u) * (1 - v) + (g(0, 1) * (1 - u) + g(1, 1) * u) * v

    def fbm(self, f, octaves=5, gain=0.55, fy=None):
        fy = fy or f
        t, a, s = 0, 1.0, 0
        for k in range(octaves):
            t = t + a * self.perlin(f << k, fy << k)
            s += a
            a *= gain
        return t / s * 1.6

    def cells(self, n):
        """Distances to the nearest and second nearest of n points, and the nearest one's number."""
        pts = self.rng.uniform(0, 1, (n, 2))
        d1 = np.full((self.N, self.N), 9.0)
        d2 = d1.copy()
        who = np.zeros((self.N, self.N), int)
        for i, (px, py) in enumerate(pts):
            dx = np.abs(self.x - px)
            dy = np.abs(self.y - py)
            d = np.hypot(np.minimum(dx, 1 - dx), np.minimum(dy, 1 - dy))
            closer = d < d1
            d2 = np.where(closer, d1, np.minimum(d2, d))
            who = np.where(closer, i, who)
            d1 = np.where(closer, d, d1)
        return d1, d2, who

    def strokes(self, n, length, width, angle, spread, base, shade):
        """Thin tapering strokes (grass, needles, fibres), wrapping at the edges."""
        img = base.copy()
        N = self.N
        for _ in range(n):
            x, y = self.rng.uniform(0, N, 2)
            a = angle + self.rng.normal(0, spread)
            L = length * self.rng.uniform(0.5, 1.3)
            k = self.rng.uniform(-shade, shade)
            steps = int(L)
            t = np.linspace(0, 1, steps)
            bend = self.rng.normal(0, 0.25)
            px = x + np.cos(a + bend * t) * L * t
            py = y - np.sin(a + bend * t) * L * t
            for w in range(-width, width + 1):
                keep = np.abs(w) <= width * (1 - t) + 0.3
                img[np.round(py[keep]).astype(int) % N, np.round(px[keep] + w).astype(int) % N] = k + 0.25 * shade * t[keep]
        return img


def tile_textures():
    """name -> RGB array. Neutral `*_boden` tiles are multiplied with the big colour map by New Horizons (mean near white)."""
    out = {}

    def shade(col, v, amount=0.35):
        return np.asarray(col, float) * (1 + amount * v)[..., None]

    # -- rock: strata, blotches and a net of cracks
    def rock(seed, col, col2, cracks=26, strata=0.35):
        t = Tile(seed)
        n = t.fbm(4, 6)
        layers = np.sin((t.y * 9 + t.fbm(2, 3) * 0.9) * TAU) * strata
        d1, d2, who = t.cells(cracks)
        edge = smoothstep(0.0, 0.012, d2 - d1 + t.fbm(16, 3) * 0.006)
        tone = t.rng.uniform(-0.4, 0.4, cracks)[who]
        img = mix(shade(col, n * 1.2 + layers + tone * 0.5), col2, smoothstep(0.1, 0.7, t.fbm(3, 4)) * 0.6)
        img *= (0.45 + 0.55 * edge)[..., None]
        return img * (1 + 0.18 * t.fbm(64, 2))[..., None]

    out["fels"] = rock(1, (118, 112, 106), (92, 84, 80))
    out["fels_hell"] = rock(2, (164, 154, 140), (138, 122, 106), strata=0.6)
    out["fels_rot"] = rock(3, (150, 84, 58), (112, 56, 42), cracks=14, strata=0.9)
    out["basalt"] = rock(4, (58, 53, 55), (38, 34, 38), cracks=40, strata=0.1)
    t = Tile(5)
    holes = smoothstep(0.012, 0.022, t.cells(240)[0])
    out["basalt"] = out["basalt"] * (0.6 + 0.4 * holes)[..., None]
    out["dunkelfels"] = rock(6, (48, 46, 66), (34, 30, 50), cracks=30)
    out["scherbe"] = rock(7, (86, 66, 62), (54, 38, 40), cracks=34, strata=0.5)

    # -- ground
    t = Tile(10)
    base = t.fbm(4, 5) * 0.5
    g = t.strokes(5200, 34, 1, math.pi / 2, 0.5, base, 0.9)
    out["gras"] = mix(shade((74, 116, 48), g, 0.5), (118, 142, 62), smoothstep(0.2, 0.9, t.fbm(3, 3)) * 0.5)
    t = Tile(11)
    g = t.strokes(5200, 26, 1, math.pi / 2, 0.9, t.fbm(5, 5) * 0.5, 0.9)
    out["moos_rosa"] = mix(shade((206, 112, 146), g, 0.35), (236, 164, 176), smoothstep(0.1, 0.8, t.fbm(4, 4)) * 0.6)
    t = Tile(12)
    ripple = np.sin((t.y * 22 + t.fbm(3, 4) * 1.6) * TAU)
    out["sand"] = shade((214, 178, 118), ripple * 0.45 + t.fbm(32, 3) * 0.6, 0.22)
    t = Tile(13)
    d1, d2, who = t.cells(120)
    out["erde"] = shade((104, 76, 50), t.fbm(6, 5) + t.rng.uniform(-0.5, 0.5, 120)[who] * smoothstep(0.02, 0.0, d1 - 0.02), 0.42)
    t = Tile(14)
    d1, d2, _ = t.cells(16)
    crack = 1 - smoothstep(0.0, 0.008, d2 - d1 + t.fbm(12, 3) * 0.01)
    out["eis"] = mix(shade((158, 200, 224), t.fbm(3, 6), 0.22), (238, 248, 255), crack * 0.8)
    t = Tile(15)
    out["schnee"] = shade((232, 238, 246), t.fbm(5, 6), 0.08)

    # -- plants
    t = Tile(20)
    ridge = np.sin((t.x * 16 + t.fbm(4, 4, fy=2) * 1.8) * TAU)
    out["rinde"] = shade((92, 66, 46), ridge * 0.8 + t.fbm(16, 4, fy=4) * 1.2, 0.42)
    t = Tile(21)
    g = t.strokes(7000, 22, 1, -math.pi / 2, 0.45, t.fbm(6, 4) * 0.6 - 0.2, 1.0)
    out["nadeln"] = mix(shade((44, 84, 54), g, 0.55), (92, 128, 70), smoothstep(0.4, 1.0, g) * 0.5)
    t = Tile(22)
    d1, d2, who = t.cells(420)
    leaf = t.rng.uniform(-0.8, 0.8, 420)[who] - smoothstep(0.03, 0.0, d2 - d1) * 0.6
    out["laub"] = shade((104, 142, 58), leaf, 0.45)
    out["laub_rot"] = shade((186, 88, 52), leaf, 0.42)
    t = Tile(23)
    d1, _, who = t.cells(26)
    size = t.rng.uniform(0.03, 0.075, 26)[who]
    spots = 1 - smoothstep(size * 0.85, size, d1 + t.fbm(8, 3) * 0.008)
    cap = shade((188, 74, 96), t.fbm(4, 5), 0.3)
    out["pilzhut"] = mix(cap, (248, 226, 200), spots)
    out["pilzhut_blau"] = mix(shade((56, 118, 168), t.fbm(4, 5), 0.3), (186, 240, 238), spots)
    out["pilzhut_gelb"] = mix(shade((220, 158, 60), t.fbm(4, 5), 0.25), (255, 240, 190), spots)
    t = Tile(24)
    out["pilzstiel"] = shade((226, 208, 180), np.sin((t.x * 40 + t.fbm(4, 3) * 2) * TAU) * 0.4 + t.fbm(4, 4), 0.14)
    t = Tile(25)
    d1, d2, who = t.cells(300)
    out["koralle"] = shade((226, 122, 104), smoothstep(0.0, 0.03, d1) * 1.4 - 0.7 + t.fbm(4, 3) * 0.5, 0.3)

    # -- crafted
    t = Tile(30)
    plank = np.floor(t.x * 6)
    grain = np.sin((t.x * 60 + t.fbm(3, 4, fy=1) * 3 + plank * 0.37) * TAU)
    seam = 1 - smoothstep(0.0, 0.05, np.abs((t.x * 6) % 1 - 0.5) * -1 + 0.5)
    out["holz"] = shade((150, 104, 62), grain * 0.35 + t.rng.uniform(-0.5, 0.5, 6)[plank.astype(int)] + t.fbm(8, 3, fy=2) * 0.6, 0.35) * (1 - 0.55 * seam)[..., None]
    t = Tile(31)
    weave = np.sin(t.x * 128 * TAU) * np.sin(t.y * 128 * TAU)
    stripe = smoothstep(0.42, 0.44, np.abs((t.x * 4) % 1 - 0.5))
    out["stoff"] = mix(shade((198, 116, 56), weave * 0.5 + t.fbm(3, 4), 0.2), (232, 206, 160), stripe * 0.9)
    t = Tile(32)
    plate = 1 - smoothstep(0.006, 0.012, np.minimum(np.minimum((t.x * 3) % 1, 1 - (t.x * 3) % 1), np.minimum((t.y * 2) % 1, 1 - (t.y * 2) % 1)) / 3)
    rust = smoothstep(0.25, 0.8, t.fbm(4, 6))
    out["metall"] = mix(shade((132, 136, 140), t.fbm(2, 3, fy=64) * 0.8, 0.2), (140, 82, 48), rust * 0.7) * (1 - 0.5 * plate)[..., None]
    # Nomai masonry: courses of slabs with copper-coloured lines (only used if the game's own material is not found)
    t = Tile(33)
    row = np.floor(t.y * 5)
    off = (row % 2) * 0.5
    bx, by = (t.x * 3 + off) % 1, (t.y * 5) % 1
    gap = smoothstep(0.0, 0.03, np.minimum(np.minimum(bx, 1 - bx), np.minimum(by, 1 - by)))
    out["nomai"] = shade((150, 122, 98), t.fbm(5, 5) + np.sin(row * 7.3) * 0.3, 0.25) * (0.55 + 0.45 * gap)[..., None]
    t = Tile(34)
    d1, d2, who = t.cells(40)
    facet = t.rng.uniform(-1, 1, 40)[who] + (d1 / np.maximum(d2, 1e-4)) * 0.7
    out["kristall"] = shade((120, 176, 214), facet, 0.4)
    out["kristall_lila"] = shade((158, 112, 208), facet, 0.4)
    return out


def write_tiles():
    tiles = tile_textures()
    for name, img in tiles.items():
        save(img, f"assets/textures/{name}.jpg", 88)
    # ground tiles for New Horizons: brightness only, mean 1 (they are multiplied with the colour map), plus normals
    for name in ("fels", "basalt", "gras", "sand", "dunkelfels", "kristall", "erde"):
        g = np.clip(tiles[name], 0, 255).mean(axis=-1)
        g = g / g.mean()
        save(np.repeat((np.clip(g, 0.45, 1.35) / 1.35 * 255)[..., None], 3, axis=-1), f"planets/assets/tiles/{name}.jpg", 88)
        dx, dy = (np.roll(g, -1, 1) - np.roll(g, 1, 1)) * 2.2, (np.roll(g, -1, 0) - np.roll(g, 1, 0)) * 2.2
        n = unit(np.stack([-dx, dy, np.ones_like(g)], -1))
        save((n * 0.5 + 0.5) * 255, f"planets/assets/tiles/{name}_n.jpg", 90)


# ============================================================================================ shared noise
class SphereCells:
    """Voronoi cells on the unit sphere, slightly crooked."""

    def __init__(self, n, seed, warp=0.12, warp_freq=5.0):
        rng = np.random.default_rng(seed)
        i = np.arange(n) + 0.5
        phi, th = np.arccos(1 - 2 * i / n), math.pi * (1 + 5 ** 0.5) * i
        self.pts = unit(np.stack([np.cos(th) * np.sin(phi), np.cos(phi), np.sin(th) * np.sin(phi)], -1) + rng.normal(0, 0.55 / math.sqrt(n), (n, 3)))
        self.tone = rng.uniform(0, 1, n)
        self.noise = [Noise(seed + k + 1) for k in range(3)]
        self.warp, self.freq = warp, warp_freq

    def __call__(self, d):
        """(distance to the border in radians, number of the cell)"""
        w = np.stack([n.fbm(d, 3, self.freq) for n in self.noise], -1) * self.warp
        q = unit(d + w)
        if _two_nearest is not None:
            a, b, who = _two_nearest(np.ascontiguousarray(np.atleast_2d(q).reshape(-1, 3)), self.pts)
            return ((b - a) / 2).reshape(d.shape[:-1]), who.reshape(d.shape[:-1])
        dots = np.clip(q.reshape(-1, 3) @ self.pts.T, -1, 1)
        idx = np.argpartition(-dots, 1, axis=1)[:, :2]
        a = np.take_along_axis(dots, idx, 1)
        order = np.argsort(-a, axis=1)
        a = np.arccos(np.take_along_axis(a, order, 1))
        who = np.take_along_axis(idx, order, 1)[:, 0]
        return ((a[:, 1] - a[:, 0]) / 2).reshape(d.shape[:-1]), who.reshape(d.shape[:-1])


class Site:
    """A levelled spot: direction, height above the centre (None: as it comes) and radii of the flat part."""

    def __init__(self, lat, lon, level, r_in, r_out):
        self.c = direction(lat, lon)
        self.level, self.r_in, self.r_out = level, r_in, r_out
        self.east = norm(np.cross(self.c, [0, 1, 0]) if abs(self.c[1]) < 0.999 else np.array([1.0, 0, 0]))
        self.north = np.cross(self.east, self.c)


class RoundWorld:
    """A world New Horizons builds from a height map. Subclasses give height(d) in metres and colours(...)."""
    key, hmin, hmax, W, CW = "", 0.0, 1.0, 1024, 2048
    tile = {"base": ("fels", 7.0)}
    smooth = 0.08

    def __init__(self):
        self.sites = {}
        self.setup()
        self._map = None

    def grid(self, W):
        H = W // 2
        lon = (np.arange(W) + 0.5) / W * TAU
        phi = (H - 1 - np.arange(H) + 0.5) / H * math.pi - math.pi / 2   # rows bottom-up, as NH reads them
        LON, PHI = np.meshgrid(lon, phi)
        return np.stack([np.cos(PHI) * np.cos(LON), np.sin(PHI), np.cos(PHI) * np.sin(LON)], -1), PHI

    def flattened(self, d):
        h = self.height(d)
        for s in self.sites.values():
            if s.level is None:
                continue
            arc = np.arccos(np.clip(d @ s.c, -1, 1)) * s.level
            w = 1 - smoothstep(s.r_in, s.r_out, arc)
            h = h * (1 - w) + s.level * w
        return np.clip(h, self.hmin, self.hmax)

    def plaza(self, d):
        """1 on the levelled spots"""
        m = np.zeros(d.shape[:-1])
        for s in self.sites.values():
            if s.level is not None:
                m = np.maximum(m, 1 - smoothstep(s.r_in * 0.6, s.r_out, np.arccos(np.clip(d @ s.c, -1, 1)) * s.level))
        return m

    @property
    def map(self):
        if self._map is None:
            d, _ = self.grid(self.W)
            self._map = np.round((self.flattened(d) - self.hmin) / (self.hmax - self.hmin) * 255).astype(np.uint8)
        return self._map

    def surface(self, d):
        """Position on the ground in direction d (as New Horizons samples it) and the up there."""
        d = norm(d)
        H = self.W // 2
        lon = math.degrees(math.atan2(d[2], d[0])) % 360
        lat = math.degrees(math.acos(max(-1.0, min(1.0, -d[1]))))
        # the mesh interpolates between vertices about as far apart as the pixels: average a little
        c, r = int(self.W * lon / 360), int(H * lat / 180)
        vals = [int(self.map[H - 1 - min(max(r + j, 0), H - 1), (c + i) % self.W]) for i in (-1, 0, 1) for j in (-1, 0, 1)]
        return d * (self.hmin + sum(vals) / 9 / 255 * (self.hmax - self.hmin)), d

    def at(self, site, e=0.0, n=0.0, up=0.0):
        s = self.sites[site]
        R = s.level or 0.5 * (self.hmin + self.hmax)
        p, u = self.surface(s.c * R + s.east * e + s.north * n)
        return p + u * up, u

    def slope(self, h, phi):
        W = h.shape[1]
        R = 0.5 * (self.hmin + self.hmax)
        dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * TAU * R * np.maximum(np.cos(phi), 0.05) / W)
        dy = np.vstack([h[1:2] - h[:1], h[2:] - h[:-2], h[-1:] - h[-2:-1]]) / (2 * math.pi * R / h.shape[0])
        return np.degrees(np.arctan(np.hypot(dx, dy)))

    def write(self):
        save(Image.fromarray(self.map, "L"), f"planets/assets/terrain/{self.key}_height.png")
        d, phi = self.grid(self.CW)
        h = self.flattened(d)
        col, em = self.colours(d, h, self.slope(h, phi))
        # soft self-shadowing: hollows are darker, ridges lighter
        k = np.zeros_like(h)
        for s in (3, 9, 27):
            k += h - (np.roll(h, s, 0) + np.roll(h, -s, 0) + np.roll(h, s, 1) + np.roll(h, -s, 1)) / 4
        col = col * np.clip(1 + k * 0.11, 0.62, 1.3)[..., None]
        save(col, f"planets/assets/terrain/{self.key}_farbe.jpg", 91)
        if em is not None:
            save(em, f"planets/assets/terrain/{self.key}_glut.jpg", 91)

    def module(self):
        m = {"heightMap": f"planets/assets/terrain/{self.key}_height.png", "textureMap": f"planets/assets/terrain/{self.key}_farbe.jpg",
             "minHeight": self.hmin, "maxHeight": self.hmax, "resolution": 204, "smoothness": self.smooth}
        if self.glows:
            m["emissionMap"] = f"planets/assets/terrain/{self.key}_glut.jpg"
        for chan, (name, size) in self.tile.items():
            m[chan + "Tile"] = {"size": size, "textureTile": f"planets/assets/tiles/{name}.jpg", "normalTile": f"planets/assets/tiles/{name}_n.jpg", "normalStrength": 0.8}
        return m

    glows = False


# ============================================================================================ round worlds
class Zuendler(RoundWorld):
    """The lava moon: plates of basalt, between them rifts down to the lava; volcanoes with rivers of lava."""
    key, hmin, hmax = "zuendler", 74.0, 130.0
    LAVA = 84.0
    ESSE = (0.0, 0.0)          # latitude, longitude of the big volcano: always towards Timber Hearth
    tile = {"base": ("basalt", 6.0)}
    glows = True

    def setup(self):
        self.n = Noise(11)
        self.plates = SphereCells(46, 12, 0.16, 4.0)
        self.fine = SphereCells(260, 13, 0.10, 9.0)
        # (lat, lon, height of the rim, radius of the foot, radius of the crater)
        self.volcanoes = [(*self.ESSE, 126.0, 47.0, 8.5), (38, 95, 112.0, 27.0, 5.0), (-42, 60, 108.0, 23.0, 4.5), (18, 168, 115.0, 30.0, 6.0),
                          (-28, 215, 106.0, 20.0, 4.0), (62, 250, 109.0, 24.0, 4.5), (-58, 305, 111.0, 25.0, 5.0), (8, 292, 105.0, 19.0, 3.5)]
        self.sites["lager"] = Site(-14, 118, 95.0, 11.0, 19.0)
        self.sites["aussicht"] = Site(30, 40, 97.0, 6.0, 13.0)

    def parts(self, d):
        edge, who = self.plates(d)
        edge = edge * 92.0
        fine, _ = self.fine(d)
        big = np.zeros(d.shape[:-1])
        rivers = np.zeros(d.shape[:-1])
        crater = np.zeros(d.shape[:-1])
        cone = np.zeros(d.shape[:-1])
        for k, (lat, lon, top, foot, cr) in enumerate(self.volcanoes):
            s = Site(lat, lon, None, 0, 0)
            arc = np.arccos(np.clip(d @ s.c, -1, 1)) * 92.0
            az = np.arctan2(d @ s.north, d @ s.east)
            ribs = 0.06 * np.sin(az * 9 + 2.2 * self.n.fbm(d * 1.3 + k, 2, 6.0) * 6) + 0.05 * np.sin(az * 17 + k)
            r = arc * (1 + ribs * smoothstep(cr, foot, arc))
            t = np.clip((r - cr) / (foot - cr), 0, 1)
            rim = (1 - t) ** 1.55 * (top - 91.0) + 1.4 * np.exp(-((r - cr) / 1.6) ** 2)
            bowl = smoothstep(cr * 0.45, cr * 1.05, arc)
            here = np.where(r < cr, (top - 91.0) * (0.72 + 0.28 * bowl), rim)
            cone = np.maximum(cone, here)
            crater = np.maximum(crater, 1 - smoothstep(cr * 0.6, cr * 0.95, arc))
            big = np.maximum(big, 1 - smoothstep(foot * 0.55, foot * 1.05, arc))
            for j in range(3 if k == 0 else 2):   # lava runs down in crooked gullies
                a0 = 1.3 + j * 2.25 + k * 1.7
                bend = 0.5 * self.n(d * 9.0 + 3 * k + j) + 0.25 * self.n(d * 21.0 + j)
                off = np.abs((az - a0 - bend + math.pi) % TAU - math.pi) * np.maximum(arc, 3.0)
                w = 1.1 + 1.5 * smoothstep(cr, foot, arc)
                rivers = np.maximum(rivers, (1 - smoothstep(w * 0.5, w, off)) * smoothstep(cr * 0.8, cr * 1.1, arc) * (1 - smoothstep(foot * 1.15, foot * 1.35, arc)))
        return edge, who, fine * 92.0, cone, big, rivers, crater

    def height(self, d):
        edge, who, fine, cone, big, rivers, crater = self.parts(d)
        level = 90.5 + 5.0 * self.plates.tone[who] + 2.4 * self.n.fbm(d, 4, 4.0) + 1.1 * self.n.ridged(d + 5, 4, 9.0)
        rift = 2.0 + 2.2 * smoothstep(-0.1, 0.35, self.n.fbm(d + 9, 2, 2.2))
        open_ = 1 - big
        # steep walls into the rifts, a small burst-up lip along them
        deep = (1 - smoothstep(rift * 0.55, rift * 1.25, edge)) * open_
        lip = np.exp(-((edge - rift * 1.7) / 1.3) ** 2) * 1.5 * open_
        h = (level + lip) * (1 - deep) + 78.0 * deep
        # hairline cracks inside the plates
        h = h - (1 - smoothstep(0.15, 0.75, fine)) * 1.3 * open_ * (1 - deep)
        # some plates have sunk: lava lakes
        lake = (self.plates.tone[who] < 0.13) & (big < 0.3)
        h = np.where(lake, h - smoothstep(rift, rift + 7.0, edge) * 14.0, h)
        h = h + cone
        return h - rivers * 1.5

    def colours(self, d, h, slope):
        edge, who, fine, cone, big, rivers, crater = self.parts(d)
        n = self.n.fbm(d, 5, 10.0)
        flat = self.plaza(d)
        col = ramp((h - 84) / 40, [(0, (52, 38, 36)), (0.15, (74, 66, 68)), (0.45, (92, 80, 78)), (0.8, (112, 78, 66)), (1, (134, 82, 62))])
        col = mix(col, (128, 116, 108), smoothstep(0.1, 0.5, n) * 0.4 * (slope < 30))       # ash
        col = mix(col, (196, 158, 66), smoothstep(0.32, 0.5, self.n.fbm(d + 31, 4, 13.0)) * smoothstep(0.2, 0.8, big) * 0.55)  # sulphur
        col = mix(col, (44, 38, 42), smoothstep(30, 52, slope) * 0.7)
        col = mix(col, (112, 108, 106), flat * 0.5)
        near = np.clip(1 - (h - self.LAVA) / 3.2, 0, 1) ** 1.6 * (1 - big * 0.6)
        hair = (1 - smoothstep(0.05, 0.42, fine + 0.25 * n)) * smoothstep(0.02, 0.3, self.n.fbm(d + 17, 3, 3.0)) * (1 - big) * (1 - flat)
        glow = np.clip(np.maximum.reduce([near, hair * 0.9, rivers ** 0.8, crater]), 0, 1)
        em = np.stack([255 * np.clip(glow * 1.5, 0, 1), 190 * glow ** 1.9, 60 * glow ** 4], -1) * (0.85 + 0.3 * n)[..., None]
        return mix(col, (30, 16, 12), glow * 0.7) * (1 + 0.25 * n)[..., None], em


class Atemsee(RoundWorld):
    """A sea with a few islands; the tide lays bare the reef between them and floods it again."""
    key, hmin, hmax = "atemsee", 78.0, 132.0
    SEA, LOW, HIGH = 102.0, 96.0, 108.0
    tile = {"base": ("sand", 5.0)}

    def setup(self):
        self.n = Noise(21)
        # (lat, lon, height, radius)
        self.islands = [(12, 20, 23, 34), (-22, 78, 17, 24), (30, 130, 27, 30), (-10, 185, 15, 22), (-48, 240, 21, 27), (42, 285, 16, 22), (68, 30, 18, 24), (4, 325, 13, 17), (-70, 100, 15, 22)]
        self.sites["lager"] = Site(12, 20, 114.0, 10.0, 17.0)
        self.sites["pegel"] = Site(3.5, 6.5, 103.0, 5.0, 10.0)
        self.sites["versunken"] = Site(-3, 47, 97.2, 12.0, 22.0)
        self.sites["felsen"] = Site(30, 130, 118.0, 8.0, 15.0)

    def height(self, d):
        n = self.n.fbm(d, 5, 5.0)
        h = 90.0 + 5.0 * self.n.fbm(d + 3, 4, 2.6) * 2 + 1.5 * n
        reef = np.zeros(d.shape[:-1])
        for k, (lat, lon, top, r) in enumerate(self.islands):
            c = direction(lat, lon)
            arc = np.arccos(np.clip(d @ c, -1, 1)) * 105.0
            q = arc / (r * (1 + 0.45 * self.n.fbm(d + k, 3, 6.0)))
            h = np.maximum(h, 93 + (top + 105 - 93) * np.exp(-(q * 1.05) ** 2.6) + 2.2 * self.n.ridged(d + k, 4, 12.0) * (q < 1.4))
            reef = np.maximum(reef, np.exp(-((q - 1.55) / 0.5) ** 2))
        # the reef lies between low and high tide and joins the islands at low tide
        ridge = self.n.ridged(d + 7, 4, 4.0)
        band = smoothstep(0.62, 0.80, ridge)
        return np.maximum(h, 92.0 + reef * 5.0 + band * 6.6 + 1.2 * n)

    def colours(self, d, h, slope):
        n, n2 = self.n.fbm(d, 5, 12.0), self.n.fbm(d + 4, 3, 40.0)
        col = ramp((h - 78) / 54, [(0, (20, 46, 60)), (0.30, (38, 84, 90)), (0.36, (120, 126, 96)), (0.55, (196, 178, 132)), (0.585, (206, 188, 140)), (0.62, (104, 132, 66)), (0.8, (70, 108, 56)), (1, (124, 124, 108))])
        tidal = smoothstep(94, 97, h) * (1 - smoothstep(107, 109, h))
        col = mix(col, (74, 100, 66), tidal * smoothstep(0.0, 0.3, n) * 0.75)             # weed
        col = mix(col, (190, 104, 100), tidal * smoothstep(0.22, 0.4, self.n.fbm(d + 11, 4, 16.0)) * 0.7)   # coral crust
        col = mix(col, (112, 106, 98), smoothstep(32, 50, slope))
        return col * (1 + 0.3 * n + 0.15 * n2)[..., None], None


class Huepfling(RoundWorld):
    """A soft moon of moss and mushrooms with dells, humps and terraces."""
    key, hmin, hmax = "huepfling", 58.0, 84.0
    tile = {"base": ("gras", 5.0)}

    def setup(self):
        self.n = Noise(31)
        self.cells = SphereCells(34, 32, 0.12, 4.0)
        self.sites["lager"] = Site(20, 40, 70.0, 9.0, 16.0)
        self.sites["turm"] = Site(-6, 98, 71.0, 9.0, 17.0)

    def height(self, d):
        edge, who = self.cells(d)
        humps = np.clip(edge * 70 / 12, 0, 1)
        h = 65 + 7.5 * self.cells.tone[who] * smoothstep(0.0, 0.45, humps) + 3.0 * np.sqrt(humps) + 5.0 * self.n.fbm(d, 4, 3.0)
        return h + 0.7 * self.n.fbm(d + 2, 3, 16.0)

    def colours(self, d, h, slope):
        n = self.n.fbm(d, 5, 8.0)
        edge, who = self.cells(d)
        col = ramp((h - 60) / 20, [(0, (34, 66, 78)), (0.3, (48, 116, 108)), (0.6, (92, 160, 112)), (0.85, (164, 190, 118)), (1, (206, 196, 140))])
        col = mix(col, (150, 104, 170), smoothstep(0.1, 0.45, self.n.fbm(d + 8, 4, 5.0)) * 0.7)
        col = mix(col, (56, 48, 78), (1 - smoothstep(0.01, 0.045, edge)) * 0.75)            # mycelium in the dells
        col = mix(col, (96, 80, 92), smoothstep(34, 52, slope) * 0.7)
        speck = smoothstep(0.42, 0.5, self.n.fbm(d + 20, 2, 60.0))
        return mix(col, (240, 226, 170), speck * 0.5) * (1 + 0.3 * n)[..., None], None


class Scheuling(RoundWorld):
    """Dark rock with glowing veins; a needle stands in the middle of a deep moat."""
    key, hmin, hmax = "scheuling", 66.0, 112.0
    tile = {"base": ("dunkelfels", 6.0)}
    glows = True
    NEEDLE_TOP, RIM, MOAT_IN, MOAT_OUT = 106.0, 94.0, 9.0, 60.0

    def setup(self):
        self.n = Noise(41)
        self.needle = Site(90, 0, None, 0, 0)
        self.sites["lager"] = Site(38, 0, 93.0, 9.0, 15.0)
        self.sites["steg"] = Site(52.5, 0, 94.0, 4.0, 7.0)
        self.sites["hain"] = Site(-15, 130, 92.0, 8.0, 15.0)

    def moat(self, d):
        arc = np.arccos(np.clip(d[..., 1], -1, 1)) * 94.0
        return arc + 2.2 * self.n.fbm(d, 3, 7.0) * smoothstep(12, 30, arc)

    def height(self, d):
        arc = self.moat(d)
        h = 91.0 + 6.0 * self.n.fbm(d, 5, 3.0) + 4.5 * self.n.ridged(d + 1, 5, 4.5) * smoothstep(60, 80, arc)
        ledge = 1.2 * np.sin(arc * 1.1)
        rim = smoothstep(self.MOAT_OUT - 9, self.MOAT_OUT, arc)
        inside = 70.0 + 2.5 * self.n.fbm(d + 2, 3, 12.0)
        h = np.where(arc < self.MOAT_OUT + 3, inside + (np.maximum(h, 93.0) - inside) * rim + ledge * rim * (1 - rim) * 3, h)
        needle = 1 - smoothstep(self.MOAT_IN, self.MOAT_IN + 7.5, arc)
        ribs = 1.0 * np.sin(np.arctan2(d[..., 2], d[..., 0]) * 7) * needle * (1 - needle) * 4
        return np.where(arc < 20, inside + (self.NEEDLE_TOP - inside) * needle ** 0.8 + ribs, h)

    def colours(self, d, h, slope):
        n = self.n.fbm(d, 5, 9.0)
        col = ramp((h - 68) / 40, [(0, (22, 20, 36)), (0.4, (44, 42, 66)), (0.7, (66, 62, 92)), (1, (96, 90, 122))])
        col = mix(col, (34, 58, 70), smoothstep(0.05, 0.4, self.n.fbm(d + 6, 4, 4.0)) * 0.6)
        vein = smoothstep(0.965, 0.995, 1 - np.abs(self.n.fbm(d * 1.3 + 9, 3, 3.6))) * (1 - self.plaza(d))
        tint = ramp(smoothstep(-0.3, 0.3, self.n.fbm(d + 13, 2, 2.0)), [(0, (60, 220, 190)), (1, (150, 90, 255))])
        em = tint * (vein * (0.55 + 0.45 * smoothstep(-0.2, 0.4, n)))[..., None]
        floor = (1 - smoothstep(72, 80, h)) * smoothstep(0.0, 0.3, self.n.fbm(d + 15, 4, 14.0))
        em = np.maximum(em, np.array([40.0, 130, 170]) * (floor * 0.7)[..., None])
        return col * (1 + 0.35 * n)[..., None], em


class Klingstein(RoundWorld):
    """A crystal: flat facets at different heights with sharp steps."""
    key, hmin, hmax = "klingstein", 62.0, 88.0
    tile = {"base": ("kristall", 8.0)}
    smooth = 0.55
    glows = True

    def setup(self):
        self.n = Noise(51)
        self.cells = SphereCells(90, 52, 0.0)
        self.small = SphereCells(420, 53, 0.0)
        self.sites["platz"] = Site(18, 75, 74.0, 25.0, 31.0)
        self.sites["lager"] = Site(-22, 75, 73.0, 9.0, 13.0)
        rng = np.random.default_rng(54)
        self.tilt, self.tilt2 = rng.normal(0, 1, (90, 3)), rng.normal(0, 1, (420, 3))

    def height(self, d):
        _, a = self.cells(d)
        _, b = self.small(d)
        # every facet is a tilted plane
        ta = np.einsum("...i,...i", d - self.cells.pts[a], self.tilt[a]) * 14
        tb = np.einsum("...i,...i", d - self.small.pts[b], self.tilt2[b]) * 12
        return 68.0 + 11.0 * self.cells.tone[a] ** 1.6 + ta + 1.8 * self.small.tone[b] + tb

    def colours(self, d, h, slope):
        e1, a = self.cells(d)
        e2, b = self.small(d)
        n = self.n.fbm(d, 4, 10.0)
        col = ramp(self.cells.tone[a] * 0.7 + self.small.tone[b] * 0.3, [(0, (58, 84, 128)), (0.4, (92, 142, 178)), (0.7, (142, 128, 196)), (1, (206, 214, 236))])
        edge = 1 - smoothstep(0.002, 0.010, e2)
        col = mix(col, (226, 240, 255), edge * 0.45)
        flat = self.plaza(d)
        col = mix(col, (150, 156, 178), flat * 0.7)
        vein = (1 - smoothstep(0.003, 0.012, e1)) * (1 - flat)
        em = np.array([90.0, 190, 255]) * vein[..., None] * 0.8 + np.array([60.0, 50, 110]) * (self.cells.tone[a] > 0.8)[..., None] * 0.35 * (1 - flat)[..., None]
        return col * (1 + 0.2 * n)[..., None], em


class Winzling(RoundWorld):
    """The smallest world: twelve metres from the centre to the meadow."""
    key, hmin, hmax, CW = "winzling", 11.2, 14.2, 1024
    tile = {"base": ("gras", 2.5)}

    def setup(self):
        self.n = Noise(61)
        self.sites["haus"] = Site(78, 0, 12.3, 3.6, 5.6)
        self.sites["uhr"] = Site(-70, 180, 12.2, 4.2, 6.2)
        self.sites["feuer"] = Site(12, 60, 12.2, 1.8, 3.2)

    def height(self, d):
        h = 12.2 + 0.9 * self.n.fbm(d, 4, 1.6) * 1.6 + 0.15 * self.n.fbm(d, 3, 9.0)
        pond = np.arccos(np.clip(d @ direction(-5, 250), -1, 1)) * 12
        return h * smoothstep(1.0, 3.2, pond) + 11.45 * (1 - smoothstep(1.0, 3.2, pond))

    def path(self, d):
        """The trodden way from the house to the fire and on to the orrery."""
        ab = [self.sites[k].c for k in ("haus", "feuer", "uhr")]
        best = np.full(d.shape[:-1], 9.0)
        for a, b in zip(ab, ab[1:]):
            for t in np.linspace(0, 1, 26):
                best = np.minimum(best, np.linalg.norm(d - norm(a * (1 - t) + b * t), axis=-1))
        return 1 - smoothstep(0.045, 0.075, best + 0.02 * self.n.fbm(d, 2, 12.0))

    def colours(self, d, h, slope):
        n = self.n.fbm(d, 5, 6.0)
        col = ramp((h - 11.3) / 2.2, [(0, (62, 88, 74)), (0.12, (178, 160, 112)), (0.25, (88, 138, 60)), (0.7, (128, 166, 74)), (1, (156, 176, 96))])
        col = mix(col, (166, 134, 92), self.path(d) * 0.85)
        dots = smoothstep(0.36, 0.44, self.n.fbm(d + 5, 2, 30.0))
        return mix(col, (244, 236, 180), dots * 0.6) * (1 + 0.3 * n)[..., None], None


# ============================================================================================ meshes
class Mesh:
    """Collects triangles (Unity coordinates) and writes them as one binary mesh."""

    def __init__(self):
        self.v, self.n, self.t, self.f = [], [], [], {}
        self.count = 0

    def add(self, slot, pos, nrm, uv, tris):
        """tris: indices into pos, in any order; write() turns them to match the normals."""
        self.v.append(np.asarray(pos, float))
        self.n.append(np.asarray(nrm, float))
        self.t.append(np.asarray(uv, float))
        self.f.setdefault(slot, []).append(np.asarray(tris, int) + self.count)
        self.count += len(pos)

    def write(self, name):
        """<name>.netz, read by NetLoader in the DLL (little endian): "NETZ", vertex count, slot count; positions,
        normals (3 floats each) and texture coordinates (2 floats); per slot: length and UTF-8 name, index count, indices.
        Unity coordinates; triangles are clockwise seen from the side their normals point to."""
        v, n, t = (np.concatenate(x) for x in (self.v, self.n, self.t))
        n = unit(n)
        path = os.path.join(MOD, "assets", "models", name + ".netz")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tris = 0
        with open(path, "wb") as f:
            f.write(b"NETZ" + np.array([len(v), len(self.f)], "<i4").tobytes())
            for x in (v, n, t):
                f.write(x.astype("<f4").tobytes())
            for slot, parts in self.f.items():
                tri = np.concatenate(parts)
                g = np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]])
                # Unity's cross product is left-handed: a clockwise triangle's (b-a)x(c-a) points at the viewer
                flip = np.einsum("ij,ij->i", g, n[tri].sum(1)) < 0
                tri[flip] = tri[flip][:, ::-1]
                tri = tri[np.linalg.norm(g, axis=1) > 1e-7]
                tris += len(tri)
                raw = slot.encode()
                f.write(np.array([len(raw)], "<i4").tobytes() + raw + np.array([tri.size], "<i4").tobytes() + tri.astype("<i4").tobytes())
        print(f"  {name:22s} {len(v):7d} Ecken {tris:7d} Dreiecke")


def read_net(name):
    """(positions, normals, uv, {slot: triangles}) of a written mesh"""
    raw = open(os.path.join(MOD, "assets", "models", name + ".netz"), "rb").read()
    count, slots = np.frombuffer(raw, "<i4", 2, 4)
    o = 12
    arrays = []
    for k in (3, 3, 2):
        arrays.append(np.frombuffer(raw, "<f4", count * k, o).reshape(-1, k))
        o += count * k * 4
    faces = {}
    for _ in range(slots):
        ln = int(np.frombuffer(raw, "<i4", 1, o)[0])
        slot = raw[o + 4:o + 4 + ln].decode()
        o += 4 + ln
        size = int(np.frombuffer(raw[o:o + 4], "<i4")[0])
        faces[slot] = np.frombuffer(raw[o + 4:o + 4 + size * 4], "<i4").reshape(-1, 3)
        o += 4 + size * 4
    return (*arrays, faces)


def grid_tris(rows, cols):
    i = np.arange(rows * cols).reshape(rows, cols)
    a, b, c, d = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel()
    return np.concatenate([np.stack([a, b, c], -1), np.stack([a, c, d], -1)])


def grid_normals(P, wrap=(False, False)):
    def diff(axis):
        if wrap[axis]:   # first and last row are the same points
            Q = np.take(P, range(P.shape[axis] - 1), axis)
            D = np.roll(Q, -1, axis) - np.roll(Q, 1, axis)
            return np.concatenate([D, np.take(D, [0], axis)], axis)
        return np.gradient(P, axis=axis)
    return unit(np.cross(diff(0), diff(1)))


def cavity(h, strength):
    k = np.zeros_like(h)
    for s in (2, 6, 18):
        k += h - (np.roll(h, s, 0) + np.roll(h, -s, 0) + np.roll(h, s, 1) + np.roll(h, -s, 1)) / 4
    return np.clip(1 + k * strength, 0.6, 1.3)[..., None]


class Kringel:
    """The ring: baked brown below, pink moss on top that runs down its sides like icing, coloured crystals as sprinkles."""
    R, r = 120.0, 40.0

    def __init__(self):
        self.n = Noise(71)
        # sites: angle along the ring, angle around the tube (90 = top, 180 = in the hole), radius
        self.sites = {"lager": (20, 88, 10.0), "loch": (200, 178, 9.0), "unten": (110, 272, 8.0), "aussen": (300, 5, 8.0)}

    def circle(self, u):
        return np.stack([self.R * np.cos(u), np.zeros_like(u), self.R * np.sin(u)], -1)

    def out(self, u, v):
        return np.stack([np.cos(v) * np.cos(u), np.sin(v), np.cos(v) * np.sin(u)], -1)

    def icing(self, u, v):
        """> 0 where the moss lies; its rim hangs down in drops."""
        q = self.out(u, v) * self.r / 40 + self.circle(u) / 40
        drip = 0.30 * np.sin(u * 17 + 2 * np.sin(u * 5)) + 0.2 * np.sin(u * 31 + 1.7) + 0.5 * self.n.fbm(q, 3, 1.3)
        return np.sin(v) + 0.12 + 0.55 * drip

    def height(self, u, v):
        q = self.circle(u) / 40 + self.out(u, v)
        ice = smoothstep(-0.02, 0.09, self.icing(u, v))
        h = 2.6 * self.n.fbm(q, 5, 1.1) * 1.5 + 1.5 * self.n.ridged(q + 4, 4, 2.1) * (1 - ice) + ice * 1.9 + 0.25 * self.n.fbm(q, 3, 12.0)
        for su, sv, rad in self.sites.values():
            au, av = math.radians(su), math.radians(sv)
            du = (u - au + math.pi) % TAU - math.pi
            dv = (v - av + math.pi) % TAU - math.pi
            arc = np.hypot(du * (self.R + self.r * math.cos(av)), dv * self.r)
            w = 1 - smoothstep(rad * 0.8, rad * 1.9, arc)
            h = h * (1 - w) + 1.6 * w
        return h

    def point(self, u, v):
        return self.circle(u) + self.out(u, v) * (self.r + self.height(u, v))[..., None]

    def surface(self, u_deg, v_deg):
        u, v = np.array(math.radians(u_deg)), np.array(math.radians(v_deg))
        return self.point(u, v), self.out(u, v)

    def at(self, site, e=0.0, n=0.0, up=0.0):
        su, sv, _ = self.sites[site]
        p, o = self.surface(su + math.degrees(e / (self.R + self.r * math.cos(math.radians(sv)))), sv + math.degrees(n / self.r))
        return p + o * up, o

    def write(self):
        NU, NV = 420, 150
        u, v = np.meshgrid(np.linspace(0, TAU, NU + 1), np.linspace(0, TAU, NV + 1), indexing="ij")
        P = self.point(u, v)
        P[-1], P[:, -1] = P[0], P[:, 0]
        N = grid_normals(P, (True, True))
        if np.mean(np.einsum("...i,...i", N, self.out(u, v))) < 0:
            N = -N
        m = Mesh()
        m.add("Boden_Kringel", P.reshape(-1, 3), N.reshape(-1, 3), np.stack([u / TAU, v / TAU], -1).reshape(-1, 2), grid_tris(NU + 1, NV + 1))
        m.write("welt_kringel")
        W, H = 4096, 1536
        uu, vv = np.meshgrid((np.arange(W) + 0.5) / W * TAU, (H - np.arange(H) - 0.5) / H * TAU)
        q = self.circle(uu) / 40 + self.out(uu, vv)
        ice = self.icing(uu, vv)
        n, n2, n3 = self.n.fbm(q, 5, 3.0), self.n.fbm(q + 3, 4, 14.0), self.n.fbm(q + 7, 3, 45.0)
        crust = ramp(0.5 + 0.9 * self.n.fbm(q + 1, 5, 2.0), [(0, (112, 66, 38)), (0.4, (158, 102, 58)), (0.7, (192, 138, 84)), (1, (216, 172, 116))])
        crust = mix(crust, (88, 50, 32), smoothstep(0.25, 0.5, self.n.ridged(q + 4, 4, 6.0) - 0.45))
        moss = ramp(0.5 + 1.1 * n, [(0, (178, 78, 122)), (0.45, (218, 122, 158)), (0.8, (240, 168, 186)), (1, (250, 206, 206))])
        moss = mix(moss, (120, 158, 96), smoothstep(0.28, 0.45, self.n.fbm(q + 12, 4, 5.0)) * 0.55)
        w = smoothstep(-0.01, 0.03, ice)
        col = mix(crust, moss, w) * 1.0
        col = mix(col, (124, 52, 84), np.exp(-((ice - 0.03) / 0.02) ** 2) * 0.6)    # dark rim where it ends
        col = col * (1 + 0.28 * n2 + 0.16 * n3)[..., None] * cavity(self.height(uu, vv), 0.10)
        save(col, "assets/textures/boden_kringel.jpg", 88)


class Kantstein:
    """The cube. Every face is a landscape of its own; a frame of bare stone runs along the edges."""
    HALF = 75.0
    POWER = 8
    FACES = {"stadt": (0, 1, 0), "wiese": (1, 0, 0), "wueste": (-1, 0, 0), "eis": (0, 0, 1), "schlucht": (0, 0, -1), "kristall": (0, -1, 0)}

    def __init__(self):
        self.n = Noise(81)
        self.cells = SphereCells(200, 82, 0.05)

    def axes(self, face):
        """(right, forward) of a face, so that (e, n) are metres on it"""
        up = np.array(self.FACES[face], float)
        right = np.array([1.0, 0, 0]) if up[0] == 0 else np.array([0.0, 0, 1])
        return right, np.cross(up, right) * -1, up

    def base(self, d):
        return self.HALF / (np.abs(d) ** self.POWER).sum(-1) ** (1.0 / self.POWER)

    def rough(self, face, d, e, n):
        """Height over the smooth cube on a face; e, n in metres from its middle."""
        N = self.n
        q = d * 4
        # how close to the edge: 0 on the face, 1 at the edge
        rim = smoothstep(0.80, 0.93, np.maximum(np.abs(e), np.abs(n)) / self.HALF)
        if face == "stadt":
            step = np.maximum(np.abs(e), np.abs(n))
            h = 0.9 * (step < 46) + 0.9 * (step < 22) + 0.35 * N.fbm(q, 4, 3.0) * (step > 47)
        elif face == "wiese":
            h = 3.2 * N.fbm(q, 4, 0.9) * 1.6 + 0.4 * N.fbm(q, 3, 6.0)
            brook = np.abs(n - 14 * np.sin(e / 17) - 6 * np.sin(e / 7.3))
            h = h * smoothstep(3, 14, brook) - 1.6 * (1 - smoothstep(1.6, 4.5, brook))
        elif face == "wueste":
            s = (e * 0.8 + n * 0.6) / 15 + 0.9 * N.fbm(q, 3, 0.9)
            t = s % 1.0
            h = 4.2 * np.where(t < 0.72, (t / 0.72) ** 1.4, ((1 - t) / 0.28)) * (0.6 + 0.8 * N.fbm(q + 5, 2, 0.6)) + 0.15 * N.fbm(q, 3, 12.0)
        elif face == "eis":
            edge, who = self.cells(d)
            h = 2.4 * self.cells.tone[who] - 2.6 * (1 - smoothstep(0.004, 0.012, edge)) + 0.6 * N.fbm(q, 4, 3.0)
        elif face == "schlucht":
            way = np.abs(e - 13 * np.sin(n / 21) - 9 * N.fbm(q, 3, 0.8))
            wall = smoothstep(7, 11, way) * 0.45 + smoothstep(13, 16, way) * 0.3 + smoothstep(20, 23, way) * 0.25
            h = -11.0 + 13.5 * wall + 0.8 * N.fbm(q, 4, 3.0)
        else:
            edge, who = self.cells(d)
            h = 3.0 * self.cells.tone[who] ** 2 + 0.7 * N.fbm(q, 4, 3.0)
        frame = 1.6 + 1.1 * N.ridged(q + 2, 4, 2.4)
        return h * (1 - rim) + frame * rim

    def on_face(self, face, d):
        right, fwd, up = self.axes(face)
        k = self.HALF / np.maximum(d @ up, 1e-6)
        return (d @ right) * k, (d @ fwd) * k

    def surface_on(self, face, e, n):
        right, fwd, up = self.axes(face)
        d = unit(up * self.HALF + right * np.asarray(e, float)[..., None] + fwd * np.asarray(n, float)[..., None])
        return d * (self.base(d) + self.rough(face, d, e, n))[..., None]

    def normal(self, p):
        """The up of the cube's gravity (Logic/Fields.cs)."""
        a = np.abs(p) / np.abs(p).max(-1, keepdims=True)
        return unit(np.sign(p) * a ** (self.POWER - 1))

    def at(self, face, e=0.0, n=0.0, up=0.0):
        p = self.surface_on(face, np.array(float(e)), np.array(float(n)))
        u = self.normal(p)
        return p + u * up, u

    def write(self):
        for face in self.FACES:
            K = 150
            s = np.linspace(-self.HALF, self.HALF, K + 1)
            e, n = np.meshgrid(s, s, indexing="ij")
            P = self.surface_on(face, e, n)
            # normals from a slightly larger grid, so the seams of neighbouring faces fit
            N = grid_normals(P)
            smooth = self.normal(P)
            if np.mean(np.einsum("...i,...i", N, smooth)) < 0:
                N = -N
            w = smoothstep(0.9, 0.99, np.maximum(np.abs(e), np.abs(n)) / self.HALF)[..., None]
            N = unit(N * (1 - w) + smooth * w)
            m = Mesh()
            uv = np.stack([e / self.HALF, n / self.HALF], -1) * 0.5 + 0.5
            m.add("Boden_" + face, P.reshape(-1, 3), N.reshape(-1, 3), uv.reshape(-1, 2) * 0.998 + 0.001, grid_tris(K + 1, K + 1))
            m.write("welt_kantstein_" + face)
            self.paint(face)

    def paint(self, face):
        W = 1536
        s = (np.arange(W) + 0.5) / W * 2 * self.HALF - self.HALF
        e, n = np.meshgrid(s, -s)
        right, fwd, up = self.axes(face)
        d = unit(up * self.HALF + right * e[..., None] + fwd * n[..., None])
        N = self.n
        q = d * 4
        a, b, c = N.fbm(q, 5, 2.0), N.fbm(q + 5, 4, 9.0), N.fbm(q + 9, 3, 40.0)
        h = self.rough(face, d, e, n)
        rim = smoothstep(0.80, 0.93, np.maximum(np.abs(e), np.abs(n)) / self.HALF)
        if face == "stadt":
            step = np.maximum(np.abs(e), np.abs(n))
            slab = 4.0
            row = np.floor(n / slab)
            fx, fy = ((e + (row % 2) * slab / 2) / slab) % 1, (n / slab) % 1
            gap = smoothstep(0.0, 0.035, np.minimum(np.minimum(fx, 1 - fx), np.minimum(fy, 1 - fy)))
            tone = np.sin(np.floor((e + (row % 2) * slab / 2) / slab) * 12.9 + row * 78.2) * 0.5
            col = np.array([166.0, 140, 114]) * (1 + 0.10 * tone + 0.18 * a)[..., None] * (0.55 + 0.45 * gap)[..., None]
            for k in (22, 46):
                col = mix(col, (176, 108, 62), np.exp(-((step - k) / 0.7) ** 2))
            ring = np.abs(np.hypot(e, n) - 11)
            col = mix(col, (182, 112, 64), 1 - smoothstep(0.35, 0.5, ring))
            col = mix(col, (106, 126, 74), smoothstep(0.15, 0.4, N.fbm(q + 3, 4, 5.0)) * 0.6)
        elif face == "wiese":
            col = ramp(0.5 + a, [(0, (66, 100, 44)), (0.5, (98, 142, 58)), (1, (152, 174, 82))])
            col = mix(col, (150, 122, 84), 1 - smoothstep(-0.9, -0.2, h))
            for k, dot in enumerate(((240, 226, 120), (226, 130, 170), (240, 240, 244))):
                col = mix(col, dot, smoothstep(0.33, 0.4, N.fbm(q + 20 + k, 2, 50.0)) * smoothstep(-0.05, 0.2, N.fbm(q + 30 + k, 2, 3.0)))
        elif face == "wueste":
            col = ramp(0.35 + h / 8 + 0.5 * a, [(0, (176, 128, 74)), (0.5, (216, 172, 108)), (1, (242, 214, 154))])
            col = col * (1 + 0.07 * np.sin((e * 0.5 + n * 1.6) * 3.2 + 5 * b))[..., None]
        elif face == "eis":
            edge, who = self.cells(d)
            col = ramp(self.cells.tone[who] * 0.6 + 0.3 + a * 0.4, [(0, (112, 164, 204)), (0.6, (178, 214, 236)), (1, (240, 248, 255))])
            col = mix(col, (50, 104, 158), 1 - smoothstep(0.003, 0.011, edge))
        elif face == "schlucht":
            strata = np.sin(h * 2.3 + 1.4 * a)
            col = ramp(0.5 + 0.35 * strata + 0.2 * a, [(0, (122, 56, 40)), (0.5, (176, 92, 58)), (1, (216, 146, 94))])
            col = mix(col, (196, 158, 112), 1 - smoothstep(-10.5, -9.0, h))
        else:
            edge, who = self.cells(d)
            col = ramp(self.cells.tone[who] * 0.8 + 0.3 * a, [(0, (46, 36, 72)), (0.5, (84, 62, 122)), (1, (156, 112, 196))])
            col = mix(col, (188, 160, 236), (1 - smoothstep(0.002, 0.007, edge)) * 0.6)
        stone = np.array([124.0, 116, 108]) * (1 + 0.4 * a + 0.25 * b)[..., None]
        col = mix(col, stone, 0) if rim is None else col * (1 - rim[..., None]) + stone * rim[..., None]
        save(col * (1 + 0.16 * b + 0.14 * c)[..., None] * cavity(h, 0.10), f"assets/textures/boden_{face}.jpg", 88)


class Kehrseite:
    """The hollow world: bare rock outside, a green land inside, joined by four round holes."""
    OUT, IN = 130.0, 113.0
    # lat, lon, radius of the hole in metres
    HOLES = [(90, 0, 27.0), (-90, 0, 15.0), (8, 70, 13.0), (-14, 215, 14.0)]

    def __init__(self):
        self.n = Noise(91)
        self.cells = SphereCells(60, 92, 0.1)
        self.holes = [(direction(a, b), r / 122.0) for a, b, r in self.HOLES]
        self.sites = {"lager": (52, 20, True), "innen": (-30, 120, False), "see": (-48, 300, False), "dorf": (22, 250, False)}

    def near_hole(self, d):
        """Metres to the nearest rim (negative: in the hole)."""
        return np.min([(np.arccos(np.clip(d @ c, -1, 1)) - a) * 122.0 for c, a in self.holes], axis=0)

    def flat(self, d, outside, h):
        for lat, lon, out in self.sites.values():
            if out == outside:
                w = 1 - smoothstep(10, 20, np.arccos(np.clip(d @ direction(lat, lon), -1, 1)) * 120)
                h = h * (1 - w) + 0.8 * w
        return h

    def r_out(self, d):
        h = 4.0 * self.n.fbm(d, 5, 3.0) + 2.6 * self.n.ridged(d + 2, 4, 6.0)
        edge, who = self.cells(d)
        # craters
        bowl = np.where(self.cells.tone[who] > 0.45, smoothstep(0.0, 0.10, edge), 0)
        h = h - 3.4 * bowl + 1.3 * np.exp(-((edge - 0.012) / 0.012) ** 2) * (self.cells.tone[who] > 0.45)
        rim = np.exp(-(np.maximum(self.near_hole(d), 0) / 5.0) ** 2) * 2.6
        return self.OUT + self.flat(d, True, np.clip(h, -5, 7)) + rim

    def r_in(self, d):
        """Hills inside grow towards the centre."""
        h = 5.0 * self.n.fbm(d + 6, 5, 3.4) * 1.4 + 0.5 * self.n.fbm(d, 3, 18.0)
        lake = np.arccos(np.clip(d @ direction(-48, 300), -1, 1)) * 113
        w = 1 - smoothstep(9, 21, lake)
        h = self.flat(d, False, np.clip(h, -3, 9)) * (1 - w) - 3.4 * w
        rim = np.exp(-(np.maximum(self.near_hole(d), 0) / 5.0) ** 2) * 2.2
        return self.IN - h - rim

    def at(self, site, e=0.0, n=0.0, up=0.0):
        lat, lon, out = self.sites[site]
        c = direction(lat, lon)
        east = norm(np.cross(c, [0, 1, 0]))
        north = np.cross(east, c)
        return self.surface(c * 120 + east * e + north * n, out, up)

    def surface(self, d, outside, up=0.0):
        d = norm(d)
        r = float(self.r_out(d) if outside else self.r_in(d))
        u = d if outside else -d
        return d * r + u * up, u

    def write(self):
        K = 120
        s = np.tan(np.linspace(-1, 1, K + 1) * math.pi / 4)
        D, T, base = [], [], 0
        a, b = np.meshgrid(s, s, indexing="ij")
        for ax in range(3):
            for sign in (1, -1):
                v = np.zeros((K + 1, K + 1, 3))
                v[..., ax], v[..., (ax + 1) % 3], v[..., (ax + 2) % 3] = sign, a, b
                D.append(unit(v).reshape(-1, 3))
                T.append(grid_tris(K + 1, K + 1) + base)
                base += (K + 1) ** 2
        D, T = np.concatenate(D), np.concatenate(T)
        # one vertex per place (the six faces share their edges)
        _, first, inv = np.unique(np.round(D, 6), axis=0, return_index=True, return_inverse=True)
        D, T = D[first], inv.reshape(-1)[T]
        # cut the holes: drop what lies inside, pull the ragged rest onto the circle
        for c, ang in self.holes:
            th = np.arccos(np.clip(D @ c, -1, 1))
            T = T[~(th[T] < ang).all(1)]
            th = np.arccos(np.clip(D @ c, -1, 1))
            pull = th < ang
            side = unit(D[pull] - (D[pull] @ c)[:, None] * c)
            D[pull] = c * math.cos(ang) + side * math.sin(ang)
        used = np.unique(T)
        remap = np.full(len(D), -1)
        remap[used] = np.arange(len(used))
        D, T = D[used], remap[T]
        lon = (np.degrees(np.arctan2(D[:, 2], D[:, 0])) / 360) % 1.0
        lat = np.arccos(np.clip(-D[:, 1], -1, 1)) / math.pi

        def shell(radius, sign, slot, m):
            P = D * radius(D)[:, None]
            g = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
            g[np.einsum("ij,ij->i", g, D[T[:, 0]] * sign) < 0] *= -1
            N = np.zeros_like(P)
            for k in range(3):
                np.add.at(N, T[:, k], g)
            # vertices on the texture's seam exist twice
            tl = lon[T]
            cross = tl.max(1) - tl.min(1) > 0.5
            extra_t = T[cross].copy()
            low = lon[extra_t] < 0.5
            uniq, idx = np.unique(extra_t[low], return_inverse=True)
            extra_t[low] = len(P) + idx.reshape(-1)
            tri = np.concatenate([T[~cross], extra_t])
            uv = np.stack([np.concatenate([lon, lon[uniq] + 1]), np.concatenate([lat, lat[uniq]])], -1)
            m.add(slot, np.concatenate([P, P[uniq]]), np.concatenate([N, N[uniq]]), uv, tri)
            return P

        m = Mesh()
        A = shell(self.r_out, 1, "Boden_Kehrseite_aussen", m)
        m.write("welt_kehrseite_aussen")
        m = Mesh()
        B = shell(self.r_in, -1, "Boden_Kehrseite_innen", m)
        # the walls of the holes: every edge that belongs to only one triangle
        E = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1)
        e, cnt = np.unique(E, axis=0, return_counts=True)
        e = e[cnt == 1]
        rows = 7
        for c, ang in self.holes:
            mine = e[np.abs(np.arccos(np.clip(D[e[:, 0]] @ c, -1, 1)) - ang) < 0.02]
            P, N, UV, F = [], [], [], []
            for i, j in mine:
                o = len(P)
                for v in (i, j):
                    inward = unit(c * (D[v] @ c) - D[v])
                    x = norm(np.cross(c, [0.3, 0.5, 0.81]))
                    y = np.cross(c, x)
                    az = math.atan2(D[v] @ y, D[v] @ x)
                    for k in range(rows):
                        t = k / (rows - 1)
                        bulge = math.sin(t * math.pi) * (1.0 + 1.2 * float(self.n(D[v] * 30 + t * 2)))
                        P.append(A[v] * (1 - t) + B[v] * t + inward * bulge * (0 < k < rows - 1))
                        N.append(inward)
                        UV.append((az * ang * 122 / 6, t * 17 / 6))
                if abs(UV[o][0] - UV[o + rows][0]) > 3:   # where the angle wraps
                    full = TAU * ang * 122 / 6
                    for k in range(rows):
                        q = o + k + (0 if UV[o][0] < UV[o + rows][0] else rows)
                        UV[q] = (UV[q][0] + full, UV[q][1])
                for k in range(rows - 1):
                    F += [(o + k, o + k + 1, o + rows + k + 1), (o + k, o + rows + k + 1, o + rows + k)]
            m.add("Fels", P, N, UV, F)
        m.write("welt_kehrseite_innen")

        for inside in (False, True):
            W = 4096 if inside else 3072
            LON, LAT = np.meshgrid((np.arange(W) + 0.5) / W * TAU, (W // 2 - np.arange(W // 2) - 0.5) / (W // 2) * math.pi - math.pi / 2)
            d = np.stack([np.cos(LAT) * np.cos(LON), np.sin(LAT), np.cos(LAT) * np.sin(LON)], -1)
            a, b, c = self.n.fbm(d, 5, 4.0), self.n.fbm(d + 5, 4, 22.0), self.n.fbm(d + 9, 3, 90.0)
            rim = 1 - smoothstep(1.0, 6.0, self.near_hole(d))
            if inside:
                h = self.IN - self.r_in(d)
                col = ramp((h + 3.5) / 11, [(0, (52, 92, 96)), (0.12, (178, 164, 112)), (0.24, (86, 134, 62)), (0.6, (112, 156, 70)), (1, (168, 172, 104))])
                col = mix(col, (190, 110, 62), smoothstep(0.12, 0.4, self.n.fbm(d + 14, 4, 3.0)) * 0.55 * (h > -1))
                for k, dot in enumerate(((246, 232, 130), (214, 126, 196))):
                    col = mix(col, dot, smoothstep(0.36, 0.43, self.n.fbm(d + 20 + k, 2, 110.0)) * (h > -0.5) * 0.8)
            else:
                h = self.r_out(d) - self.OUT
                col = ramp((h + 5) / 13, [(0, (70, 66, 72)), (0.5, (118, 112, 112)), (1, (170, 160, 150))])
                col = mix(col, (134, 104, 88), smoothstep(0.05, 0.4, self.n.fbm(d + 3, 4, 2.0)) * 0.5)
            col = mix(col, (112, 104, 98), rim)
            save(col * (1 + 0.3 * a + 0.2 * b + 0.14 * c)[..., None] * cavity(h, 0.09), f"assets/textures/boden_kehrseite_{'innen' if inside else 'aussen'}.jpg", 87)


class Scherbenherz:
    """A burst world: nine shards of its crust float around the heart."""
    R, GAP, THICK = 100.0, 4.5, 24.0
    COUNT = 9

    def __init__(self):
        self.n = Noise(101)
        self.cells = SphereCells(self.COUNT, 107, 0.0)
        rng = np.random.default_rng(103)
        self.lift = rng.uniform(-6, 7, self.COUNT)
        self.lift[0] = 0
        self.seeds = self.cells.pts

    def frame(self, k):
        c = self.seeds[k]
        x = norm(np.cross(c, [0.0, 1, 0.13]))
        return c, x, np.cross(c, x)

    def edge(self, k, az):
        """Angle from the seed to the shard's jagged edge in direction az."""
        c, x, y = self.frame(k)
        t = np.cos(az)[..., None] * x + np.sin(az)[..., None] * y
        best = np.full(az.shape, 1.25)
        for j, s in enumerate(self.seeds):
            if j == k:
                continue
            # the bisector between two seeds: d . (c - s) = 0 with d = cos(a) c + sin(a) t
            A, B = 1 - c @ s, -(t @ s)
            ang = np.arctan2(A, -B)
            ang = np.where(ang < 0, ang + math.pi, ang)
            best = np.minimum(best, np.where(B < 0, ang, 9))
        rag = 0.030 * self.n(np.stack([np.cos(az) * 5 + k, np.sin(az) * 5, np.full(az.shape, k * 1.7)], -1)) + 0.012 * self.n(np.stack([np.cos(az) * 16, np.sin(az) * 16 + k, np.full(az.shape, 3.3 * k)], -1))
        return best - self.GAP / self.R + rag

    def top(self, k, d, frac):
        """Height of the upper side; frac 0 in the middle, 1 at the edge."""
        h = 3.2 * self.n.fbm(d, 5, 4.0) + 2.0 * self.n.ridged(d + 3, 4, 7.0) - 1.2 * smoothstep(0.86, 1.0, frac)
        if k in (0, 4):
            h = h * smoothstep(0.18, 0.42, frac) + 0.8 * (1 - smoothstep(0.18, 0.42, frac))
        return self.R + self.lift[k] + h

    def at(self, k, e=0.0, n=0.0, up=0.0):
        c, x, y = self.frame(k)
        d = norm(c * self.R + x * e + y * n)
        th = math.acos(min(1.0, float(d @ c)))
        az = np.array(math.atan2(d @ y, d @ x))
        return d * (float(self.top(k, d, np.array(th / float(self.edge(k, az))))) + up), d

    def write(self):
        for k in range(self.COUNT):
            c, x, y = self.frame(k)
            NA, NR = 150, 34
            az = np.linspace(0, TAU, NA + 1)
            lim = self.edge(k, az)
            lim[-1] = lim[0]
            m = Mesh()

            def point(th, r):
                d = np.cos(th)[..., None] * c + np.sin(th)[..., None] * (np.cos(az)[:, None] * x + np.sin(az)[:, None] * y)[None]
                return d, d * np.asarray(r)[..., None]

            frac = np.linspace(0, 1, NR + 1)[:, None] ** 0.9 * np.ones(NA + 1)
            d, _ = point(frac * lim, frac)
            rt = self.top(k, d, frac)
            P = d * rt[..., None]
            P[0] = P[0].mean(0)
            N = grid_normals(P, (False, True))
            N[0] = c
            if np.mean(np.einsum("...i,...i", N, d)) < 0:
                N = -N
            N[0] = c
            # tiling coordinates in metres
            uv = np.stack([d @ x, d @ y], -1) * self.R / 8
            m.add("Scherbe_oben", P.reshape(-1, 3), N.reshape(-1, 3), uv.reshape(-1, 2), grid_tris(NR + 1, NA + 1))
            # the broken side: layers that stick out by turns, thinning downwards to a keel
            layers = 15
            t = np.linspace(0, 1, layers)
            jut = np.array([[0.028 * self.n(np.array([math.cos(a) * 7 + k, math.sin(a) * 7, q * 9.0])) for a in az] for q in t])
            jut[:, -1] = jut[:, 0]
            w = (1 - 0.55 * t ** 1.5)[:, None] * lim[None] + jut * np.minimum(1, t * 6)[:, None]
            deep = (self.THICK * t ** 0.9)[:, None] * np.ones(NA + 1)
            ds, _ = point(w, deep)
            S = ds * (rt[-1][None] - deep)[..., None]
            Ns = grid_normals(S, (False, True))
            out = unit(ds - c)
            if np.mean(np.einsum("...i,...i", Ns, out)) < 0:
                Ns = -Ns
            along = np.cumsum(np.concatenate([[0], np.linalg.norm(np.diff(S[0], axis=0), axis=1)]))
            uvs = np.stack([np.repeat(along[None] / 8, layers, 0), deep / 8], -1)
            m.add("Scherbe_seite", S.reshape(-1, 3), Ns.reshape(-1, 3), uvs.reshape(-1, 2), grid_tris(layers, NA + 1))
            # the underside glows where it was torn from the heart
            f2 = np.linspace(1, 0, 14)[:, None] * np.ones(NA + 1)
            du, _ = point(f2 * w[-1], f2)
            rb = np.linalg.norm(S[-1], axis=-1)[None] - (1 - f2 ** 2) * 9 + 1.6 * self.n.ridged(du + k, 3, 8.0) * (1 - f2)
            U = du * rb[..., None]
            U[-1] = U[-1].mean(0)
            Nu = grid_normals(U, (False, True))
            if np.mean(np.einsum("...i,...i", Nu, -du)) < 0:
                Nu = -Nu
            Nu[-1] = -c
            m.add("Scherbe_unten", U.reshape(-1, 3), Nu.reshape(-1, 3), (np.stack([du @ x, du @ y], -1) * self.R / 8).reshape(-1, 2), grid_tris(14, NA + 1))
            m.write(f"welt_scherbe_{k}")


class Sausewind:
    """Islands above a gas giant, joined by updrafts. Each stands in its own coordinates (origin: middle of its top)."""
    CLOUDS = 225.0
    # latitude, longitude, height above the centre, radius
    ISLANDS = [(-20, 0, 262, 34), (-9, 11, 276, 19), (3, 5, 291, 23), (12, 18, 306, 17), (22, 6, 322, 21), (33, 20, 338, 18), (44, 5, 354, 31),
               (-28, 24, 268, 16), (8, -17, 296, 15), (28, -14, 330, 14)]

    def __init__(self):
        self.n = Noise(111)

    def frame(self, k):
        lat, lon, r, _ = self.ISLANDS[k]
        c = direction(lat, lon)
        x = norm(np.cross([0, 1, 0], c))
        return c * r, x, c, np.cross(x, c)     # origin, right, up, forward

    def edge(self, k, az):
        R = self.ISLANDS[k][3]
        q = np.stack([np.cos(az) * 1.4 + 9 * k, np.sin(az) * 1.4, np.full(np.shape(az), k * 2.3)], -1)
        return R * (1 + 0.42 * self.n.fbm(q, 4, 1.0) * 1.6)

    def top(self, k, x, z, frac):
        R = self.ISLANDS[k][3]
        q = np.stack([x / 14 + k * 5, z / 14, np.full(np.shape(x), k * 3.1)], -1)
        h = 3.4 * self.n.fbm(q, 4, 1.0) * 1.5 + 0.35 * self.n.fbm(q, 3, 6.0)
        mid = smoothstep(0.22, 0.6, np.hypot(x, z) / R)
        return h * mid - 1.8 * smoothstep(0.82, 1.0, frac)

    def at(self, k, e=0.0, n=0.0, up=0.0):
        o, x, u, f = self.frame(k)
        lim = float(self.edge(k, np.array(math.atan2(n, e))))
        h = float(self.top(k, np.array(float(e)), np.array(float(n)), np.array(min(1.0, math.hypot(e, n) / lim))))
        return o + x * e + f * n + u * (h + up), u

    def write(self):
        for k in range(len(self.ISLANDS)):
            R = self.ISLANDS[k][3]
            NA = 96
            az = np.linspace(0, TAU, NA + 1)
            lim = self.edge(k, az)
            lim[-1] = lim[0]
            ca, sa = np.cos(az), np.sin(az)
            m = Mesh()
            f = np.linspace(0, 1, 26)[:, None] * np.ones(NA + 1)
            X, Z = f * lim * ca, f * lim * sa
            P = np.stack([X, self.top(k, X, Z, f), Z], -1)
            N = grid_normals(P, (False, True))
            if N[..., 1].mean() < 0:
                N = -N
            N[0] = (0, 1, 0)
            uv = np.stack([X, Z], -1) / 7
            inner = 21
            m.add("Insel_gras", P[:inner + 1].reshape(-1, 3), N[:inner + 1].reshape(-1, 3), uv[:inner + 1].reshape(-1, 2), grid_tris(inner + 1, NA + 1))
            m.add("Insel_erde", P[inner:].reshape(-1, 3), N[inner:].reshape(-1, 3), uv[inner:].reshape(-1, 2), grid_tris(26 - inner, NA + 1))
            # below: a root of rock with several hanging tips
            rows = 20
            t = np.linspace(0, 1, rows)[:, None] * np.ones(NA + 1)
            q = np.stack([ca * 2.2 + k, sa * 2.2, np.zeros(NA + 1)], -1)[None] + np.stack([t * 0, t * 0, t * 2.5], -1)
            wob = 1 + 0.34 * self.n.fbm(q, 4, 1.4) * np.minimum(1, t * 5)
            wob[:, -1] = wob[:, 0]
            rr = lim * np.clip((1 - t) ** 0.75, 0, 1) * wob
            drop = P[-1][None, :, 1] - 1.55 * R * t ** 1.35 * (1 + 0.35 * self.n.fbm(q + 9, 3, 1.0) * (1 - t))
            drop[:, -1] = drop[:, 0]
            S = np.stack([rr * ca, drop, rr * sa], -1)
            S[-1] = S[-1].mean(0)
            Ns = grid_normals(S, (False, True))
            if np.mean(np.einsum("...i,...i", Ns, S - [0, -R * 0.3, 0])) < 0:
                Ns = -Ns
            Ns[-1] = (0, -1, 0)
            m.add("Insel_fels", S.reshape(-1, 3), Ns.reshape(-1, 3), np.stack([np.repeat((az * R / 8)[None], rows, 0), -S[..., 1] / 8], -1).reshape(-1, 2), grid_tris(rows, NA + 1))
            m.write(f"welt_insel_{k}")


ROUND = {"zuendler": Zuendler, "atemsee": Atemsee, "huepfling": Huepfling, "scheuling": Scheuling, "klingstein": Klingstein, "winzling": Winzling}
SHAPED = {"kringel": Kringel, "kantstein": Kantstein, "kehrseite": Kehrseite, "scherbenherz": Scherbenherz, "sausewind": Sausewind}


def main():
    wanted = [a for a in sys.argv[1:] if not os.path.isdir(a)] or ["kacheln", *ROUND, *SHAPED]
    for name in wanted:
        print(name, flush=True)
        if name == "kacheln":
            write_tiles()
        else:
            (ROUND | SHAPED)[name]().write()


if __name__ == "__main__":
    main()
