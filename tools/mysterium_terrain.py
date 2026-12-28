# -*- coding: utf-8 -*-
"""
Terrain and textures of "Das Binäre Mysterium" (Zeki.BinaeresMysterium), computed with the tools of
tools/extraplanets_terrain.py:

  Stumm   grey world of ridges and basins under the ash; in the biggest basin the city Grauwacht on four levels
  Zank    lava world: plates of basalt, rifts down to the lava, volcanoes; its great crater faces Stumm
  Kern    the core of Schwermut: bare iron, etched like a meteorite (Widmanstaetten pattern)

tools/mysterium_build.py imports this module to stand things exactly on the ground.

Usage:  python tools/mysterium_terrain.py [path/to/Zeki.BinaeresMysterium] [stumm|zank|kern|kacheln ...]
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if not (len(sys.argv) > 1 and os.path.isdir(sys.argv[1])):
    sys.argv.insert(1, os.path.join(os.path.dirname(HERE), "Zeki.BinaeresMysterium"))
sys.path.insert(0, HERE)
import extraplanets_terrain as et  # noqa: E402  (takes the mod folder from sys.argv[1])
from extraplanets_terrain import Noise, RoundWorld, Site, SphereCells, Tile, mix, save, unit  # noqa: E402
from schleier_build import direction, norm, ramp, smoothstep  # noqa: E402

TAU = math.tau
# radius of the ash on Stumm and on Zank: before the stream starts and after it has ended
ASH_STUMM = (222.0, 171.0)
ASH_ZANK = (177.6, 200.0)      # starts right below the lava (178) and ends below the lookout (202)


def spot(lat, lon, e, n, R):
    """(lat, lon) of the point e metres east and n metres north of a place on a ball of radius R."""
    s = Site(lat, lon, None, 0, 0)
    d = norm(s.c * R + s.east * e + s.north * n)
    return math.degrees(math.asin(d[1])), math.degrees(math.atan2(d[2], d[0]))


class PlaneWorld(RoundWorld):
    """The levelled sites are really level, not parts of a ball: on worlds this small a wide building would otherwise
    hang in the air at its edges. The streets of Grauwacht (BENT) follow the ball, their houses are small."""
    BENT = ("gassen",)

    def flattened(self, d):
        h = self.height(d)
        for name, s in self.sites.items():
            if s.level is None:
                continue
            c = np.clip(d @ s.c, -1, 1)
            w = 1 - smoothstep(s.r_in, s.r_out, np.arccos(c) * s.level)
            h = h * (1 - w) + (s.level if name in self.BENT else s.level / np.maximum(c, 0.5)) * w
        return np.clip(h, self.hmin, self.hmax)

    def at(self, site, e=0.0, n=0.0, up=0.0):
        p, u = super().at(site, e, n)
        s = self.sites[site]
        if site not in self.BENT and math.hypot(e, n) < s.r_in:
            u = s.c
        return p + u * up, u


class Stumm(PlaneWorld):
    """Zank always stands above latitude 0, longitude 0; the city lies at the edge of that side."""
    key, hmin, hmax, W, CW = "stumm", 168.0, 238.0, 2048, 3072
    tile = {"base": ("asche", 9.0)}
    CITY = (24.0, 68.0)
    # name -> (east, north of the city's centre, level, flat radius, radius where it has blended into the land)
    PLACES = {"gassen": (0, 0, 198.0, 38, 56), "markt": (-47, 8, 210.5, 15, 24), "schacht": (32, -44, 176.0, 20.0, 29), "landeplatz": (6, 70, 226.0, 17, 30)}

    def setup(self):
        self.n = Noise(301)
        self.plates = SphereCells(34, 302, 0.2, 3.0)
        for name, (e, n, level, a, b) in self.PLACES.items():
            self.sites[name] = Site(*spot(*self.CITY, e, n, 200.0), level, a, b)

    def height(self, d):
        n = self.n
        edge, who = self.plates(d)
        base = 193 + 9 * n.fbm(d, 5, 2.4) + 3.0 * n.fbm(d + 3, 4, 9.0) + 7 * (self.plates.tone[who] - 0.5)
        # sharp combs along the seams between the basins: the highest of them stick out of the ash from the start
        comb = np.exp(-(edge * 205 / 7.5) ** 1.3)
        base = base + comb * (24 + 26 * smoothstep(-0.15, 0.45, n.fbm(d + 11, 3, 3.0))) * (0.75 + 0.5 * n.ridged(d + 5, 4, 7.0))
        # dry river beds and terraces left by the stream of earlier times
        bed = smoothstep(0.05, 0.0, np.abs(n.fbm(d + 21, 4, 3.2)))
        base = base - bed * 7
        step = 4.0
        k = np.floor(base / step)
        f = base / step - k
        terraced = (k + smoothstep(0.55, 0.95, f)) * step
        w = smoothstep(-0.1, 0.25, n.fbm(d + 31, 3, 2.0)) * 0.7
        base = base * (1 - w) + terraced * w
        # the crown of the city basin
        s = Site(*self.CITY, None, 0, 0)
        arc = np.arccos(np.clip(d @ s.c, -1, 1)) * 205
        rim = np.exp(-((arc - 74) / 11) ** 2) * (24 + 7 * n.fbm(d + 41, 3, 8.0))
        return np.maximum(base * (1 - np.exp(-(arc / 80) ** 4) * 0.0), 0) + rim * (1 - smoothstep(100, 120, arc))

    def colours(self, d, h, slope):
        n = self.n
        g = n.fbm(d, 5, 9.0)
        col = ramp((h - 172) / 62, [(0, (74, 70, 72)), (0.25, (96, 90, 90)), (0.5, (120, 114, 112)), (0.8, (142, 137, 134)), (1, (166, 162, 158))])
        # layers of ash in the slopes, dark rock where it is steep, rust where water once ran
        layer = np.sin(h * 1.9 + 2.5 * g)
        col = mix(col, (62, 58, 62), smoothstep(26, 48, slope) * (0.55 + 0.25 * layer))
        col = mix(col, (112, 84, 68), smoothstep(0.05, 0.0, np.abs(n.fbm(d + 21, 4, 3.2))) * 0.45)
        col = mix(col, (182, 178, 176), smoothstep(0.2, 0.55, g) * (slope < 20) * 0.5)
        flat = self.plaza(d)
        # paving of the city: rings and spokes of slabs around each place
        for s in self.sites.values():
            x, y = d @ s.east * s.level, d @ s.north * s.level
            r, a = np.hypot(x, y), np.arctan2(y, x)
            on = (1 - smoothstep(s.r_in * 0.92, s.r_in * 1.02, r)) * (d @ s.c > 0)
            ring = np.abs((r / 2.4) % 1 - 0.5)
            count = np.maximum(np.round(TAU * np.floor(r / 2.4 + 1) * 2.4 / 3.2), 6)
            spoke = np.abs((a / TAU * count + np.floor(r / 2.4) * 0.5) % 1 - 0.5) * TAU * r / count
            joint = np.maximum(smoothstep(0.44, 0.48, ring), 1 - smoothstep(0.06, 0.16, 0.5 * TAU * r / count - spoke))
            worn = 0.5 + 0.5 * smoothstep(-0.3, 0.2, n.fbm(d + 51, 4, 16.0))
            slab = mix(np.broadcast_to(np.array((146.0, 128, 108)), col.shape) * (1 + 0.16 * g)[..., None], (72, 64, 60), joint * 0.75)
            band = smoothstep(0.35, 0.2, np.abs(r - s.r_in * 0.86)) + smoothstep(0.35, 0.2, np.abs(r - s.r_in * 0.45))
            slab = mix(slab, (176, 112, 66), np.clip(band, 0, 1) * 0.8)
            col = mix(col, 0, on * worn) + slab * (on * worn)[..., None]
        return mix(col, (126, 120, 118), flat * 0.12) * (1 + 0.2 * g)[..., None], None


class Zank(PlaneWorld):
    """Its great crater (latitude 0, longitude 0) always faces Stumm and swallows the stream of ash."""
    key, hmin, hmax, W, CW = "zank", 164.0, 240.0, 2048, 3072
    LAVA = 178.0
    tile = {"base": ("basalt", 7.0)}
    glows = True
    # (latitude, longitude, rim height, foot radius, crater radius); the first swallows the stream and does not spit
    VOLCANOES = [(0, 0, 214, 72, 25), (30, 42, 226, 40, 7.5), (-34, 34, 220, 36, 6.5), (14, -46, 230, 46, 9.0), (-26, -38, 216, 32, 6.0), (38, -18, 218, 34, 6.5), (-52, -4, 222, 38, 7.0),
                 (12, 120, 218, 38, 7.0), (-40, 160, 224, 42, 8.0), (48, 205, 216, 34, 6.0), (-10, 240, 226, 44, 8.0)]
    FACING = range(1, 7)

    def setup(self):
        self.n = Noise(311)
        self.plates = SphereCells(120, 312, 0.16, 4.0)
        self.fine = SphereCells(620, 313, 0.10, 9.0)
        self.sites["glutwarte"] = Site(64, 28, 206.0, 25.0, 42.0)
        self.sites["aussicht"] = Site(-14, 78, 202.0, 9.0, 20.0)

    def parts(self, d):
        R = 190.0
        edge, who = self.plates(d)
        fine, _ = self.fine(d)
        shape = d.shape[:-1]
        cone, big, rivers, crater = (np.zeros(shape) for _ in range(4))
        for k, (lat, lon, top, foot, cr) in enumerate(self.VOLCANOES):
            s = Site(lat, lon, None, 0, 0)
            near = d @ s.c > math.cos(foot * 1.7 / R)
            if not near.any():
                continue
            q = d[near]
            arc = np.arccos(np.clip(q @ s.c, -1, 1)) * R
            az = np.arctan2(q @ s.north, q @ s.east)
            ribs = 0.07 * np.sin(az * 9 + 2.2 * self.n.fbm(q * 1.3 + k, 2, 6.0) * 6) + 0.05 * np.sin(az * 19 + k)
            r = arc * (1 + ribs * smoothstep(cr, foot, arc))
            t = np.clip((r - cr) / (foot - cr), 0, 1)
            rise = top - 187.0
            rim = (1 - t) ** 1.6 * rise + 2.0 * np.exp(-((r - cr) / 2.2) ** 2)
            bowl = smoothstep(cr * 0.45, cr * 1.05, arc)
            here = np.where(r < cr, rise * (0.7 + 0.3 * bowl), rim) if k else np.where(r < cr, rise * (0.12 + 0.88 * smoothstep(cr * 0.35, cr, arc) ** 1.4), rim)
            cone[near] = np.maximum(cone[near], here)
            if k:
                crater[near] = np.maximum(crater[near], 1 - smoothstep(cr * 0.6, cr * 0.95, arc))
            big[near] = np.maximum(big[near], 1 - smoothstep(foot * 0.55, foot * 1.05, arc))
            for j in range(3 if k % 3 == 0 else 2):
                if k == 0:
                    break
                bend = 0.5 * self.n(q * 9.0 + 3 * k + j) + 0.25 * self.n(q * 21.0 + j)
                off = np.abs((az - (1.3 + j * 2.25 + k * 1.7) - bend + math.pi) % TAU - math.pi) * np.maximum(arc, 3.0)
                w = 1.4 + 2.0 * smoothstep(cr, foot, arc)
                rivers[near] = np.maximum(rivers[near], (1 - smoothstep(w * 0.5, w, off)) * smoothstep(cr * 0.8, cr * 1.1, arc) * (1 - smoothstep(foot * 1.15, foot * 1.35, arc)))
        return edge * R, who, fine * R, cone, big, rivers, crater

    def height(self, d):
        edge, who, fine, cone, big, rivers, crater = self.parts(d)
        level = 186 + 9.0 * self.plates.tone[who] + 3.5 * self.n.fbm(d, 4, 4.0) + 1.8 * self.n.ridged(d + 5, 4, 12.0)
        rift = 2.6 + 3.4 * smoothstep(-0.1, 0.35, self.n.fbm(d + 9, 2, 2.2))
        open_ = 1 - big
        deep = (1 - smoothstep(rift * 0.55, rift * 1.25, edge)) * open_
        lip = np.exp(-((edge - rift * 1.7) / 1.6) ** 2) * 2.2 * open_
        h = (level + lip) * (1 - deep) + 169.0 * deep
        h = h - (1 - smoothstep(0.2, 0.95, fine)) * 1.9 * open_ * (1 - deep)
        lake = (self.plates.tone[who] < 0.12) & (big < 0.3)
        h = np.where(lake, h - smoothstep(rift, rift + 9.0, edge) * 22.0, h)
        return np.maximum(h, 166) + cone - rivers * 2.0

    def colours(self, d, h, slope):
        edge, who, fine, cone, big, rivers, crater = self.parts(d)
        n = self.n.fbm(d, 5, 14.0)
        flat = self.plaza(d)
        col = ramp((h - 178) / 52, [(0, (46, 32, 32)), (0.15, (64, 54, 56)), (0.45, (82, 68, 66)), (0.8, (106, 68, 56)), (1, (128, 74, 56))])
        # the great crater is coated with the ash of earlier streams
        pale = np.exp(-(np.arccos(np.clip(d @ direction(0, 0), -1, 1)) * 190 / 58) ** 4)
        col = mix(col, (134, 130, 130), np.clip(pale * (0.75 + n), 0, 1) * (slope < 48) * 0.8)
        col = mix(col, (124, 114, 108), smoothstep(0.1, 0.5, n) * 0.35 * (slope < 30))
        col = mix(col, (192, 150, 60), smoothstep(0.3, 0.5, self.n.fbm(d + 31, 4, 15.0)) * smoothstep(0.2, 0.8, big) * (1 - pale) * 0.55)
        col = mix(col, (38, 32, 36), smoothstep(30, 52, slope) * 0.7)
        col = mix(col, (118, 106, 98), flat * 0.6)
        near = np.clip(1 - (h - self.LAVA) / 4.5, 0, 1) ** 1.6 * (1 - big * 0.6)
        hair = (1 - smoothstep(0.05, 0.6, fine + 0.3 * n)) * smoothstep(0.0, 0.28, self.n.fbm(d + 17, 3, 3.0)) * (1 - big) * (1 - flat)
        glow = np.clip(np.maximum.reduce([near, hair * 0.9, rivers ** 0.8, crater]), 0, 1) * (1 - pale)
        em = np.stack([255 * np.clip(glow * 1.5, 0, 1), 165 * glow ** 1.9, 46 * glow ** 4], -1) * (0.85 + 0.3 * n)[..., None]
        return mix(col, (30, 14, 11), glow * 0.7) * (1 + 0.25 * n)[..., None], em


class Kern(PlaneWorld):
    """Pure iron: crystal plates that cross at three angles, polished places, molten pits from its wild youth."""
    key, hmin, hmax, W, CW = "kern", 112.0, 140.0, 1024, 3072
    tile = {"base": ("eisen", 11.0)}
    smooth = 0.3

    def setup(self):
        self.n = Noise(321)
        self.grains = SphereCells(26, 322, 0.05, 3.0)
        # three directions 60 degrees apart in the plane of each grain, so the bands run straight across it
        rng = np.random.default_rng(323)
        east = unit(np.cross(self.grains.pts, rng.normal(size=(26, 3))))
        north = np.cross(self.grains.pts, east)
        self.axes = np.stack([east * math.cos(k * math.pi / 3) + north * math.sin(k * math.pi / 3) for k in range(3)], 1)
        self.sites["labor"] = Site(18, 0, 122.0, 30.0, 40.0)
        self.sites["kanone"] = Site(*spot(18, 0, 66, 4, 122.0), 121.0, 19.0, 26.0)
        self.sites["shuttle"] = Site(*spot(18, 0, 70, 46, 122.0), 121.0, 8.5, 14.0)     # well clear of the cannon's rim
        self.sites["landung"] = Site(*spot(18, 0, -8, 56, 122.0), 121.5, 13.0, 20.0)
        self.sites["auge"] = Site(-20, -70, 121.5, 10.0, 17.0)       # under the eye of the storm, see mysterium_sturm.SPOT
        self.sites["herz"] = Site(-58, -135, 113.0, 24.0, 40.0)      # a scar on the far side, with the chamber in it

    def lamellae(self, d):
        """0..1: the bands of the etched iron; every grain of the metal has its own three directions"""
        edge, who = self.grains(d)
        v = np.zeros(d.shape[:-1])
        for k in range(3):
            x = np.einsum("...i,...i->...", d, self.axes[who, k])
            t = x * 46 + 1.1 * self.n(d * 5 + k) + 0.35 * self.n(d * 17 + k)
            keep = smoothstep(0.1, 0.5, np.sin(np.floor(t) * 12.9898 + k * 4.1) * 0.5 + 0.5)
            v = np.maximum(v, (1 - smoothstep(0.28, 0.44, np.abs(t % 1 - 0.5))) * keep * (1 - 0.18 * k))
        return v, edge * 120

    def height(self, d):
        v, edge = self.lamellae(d)
        pits = smoothstep(0.32, 0.6, self.n.fbm(d + 7, 3, 3.4))
        h = 121.5 + 4.5 * self.n.fbm(d, 4, 2.6) + 1.1 * v - pits * 6.0
        # folds where the plates were pressed against each other
        return h + np.exp(-(edge / 2.4) ** 2) * (3 + 7 * smoothstep(0.0, 0.4, self.n.fbm(d + 3, 3, 4.0)))

    def colours(self, d, h, slope):
        v, edge = self.lamellae(d)
        n = self.n.fbm(d, 5, 12.0)
        col = ramp((h - 114) / 18, [(0, (58, 60, 66)), (0.4, (92, 95, 102)), (0.75, (124, 128, 136)), (1, (156, 160, 168))])
        col = col * (0.80 + 0.42 * v + 0.10 * self.n.fbm(d * 1.7 + 41, 4, 9.0))[..., None]
        col = mix(col, (128, 78, 50), smoothstep(0.12, 0.5, self.n.fbm(d + 13, 4, 6.0)) * 0.5)      # rust
        col = mix(col, (72, 88, 122), smoothstep(0.2, 0.55, self.n.fbm(d + 23, 3, 3.0)) * 0.35)     # annealed blue
        col = mix(col, (34, 34, 38), np.exp(-(edge / 0.7) ** 2) * 0.7)
        return col * (1 + 0.16 * n)[..., None], None


def write_tiles():
    tiles = et.tile_textures()
    t = Tile(51)
    drift = np.sin((t.y * 11 + t.fbm(3, 5) * 3.4) * TAU) * (0.4 + 0.6 * smoothstep(-0.25, 0.3, t.fbm(2, 3)))
    grain = t.rng.normal(0, 1, (t.N, t.N))
    ash = np.asarray((132, 129, 130), float) * (1 + 0.05 * drift + 0.26 * t.fbm(5, 6) + 0.06 * grain)[..., None]
    t = Tile(52)
    # grains of metal, each brushed in its own direction (whole numbers, so the strokes meet at the edges)
    d1, d2, who = t.cells(22)
    v = np.zeros((t.N, t.N))
    ways = ((58, 11), (19, 55), (-41, 43), (55, -27), (7, 61), (-59, 17))
    for k, (a, b) in enumerate(ways):
        u = t.x * a + t.y * b + 0.5 * t.fbm(4, 4)
        fine = 0.5 + 0.12 * np.sin(u * TAU) + 0.10 * np.sin(u * 2 * TAU + 1.3) + 0.16 * (t.rng.random() - 0.5)
        v = np.where(who % len(ways) == k, fine, v)
    v = v * (0.8 + 0.2 * smoothstep(0.0, 0.006, d2 - d1)) + 0.3 * t.fbm(6, 6)
    iron = np.asarray((118, 122, 130), float) * (0.62 + 0.6 * v + 0.12 * t.fbm(8, 5))[..., None]
    tiles.update({"asche": ash, "eisen": mix(iron, (124, 80, 54), smoothstep(0.3, 0.8, t.fbm(3, 5)) * 0.55)})
    for name in ("fels", "fels_hell", "basalt", "rinde", "metall", "nomai", "stoff", "holz", "asche", "eisen"):
        save(tiles[name], f"assets/textures/{name}.jpg", 88)
    for name in ("asche", "basalt", "eisen"):       # brightness only, New Horizons multiplies it with the colour map
        g = np.clip(tiles[name], 0, 255).mean(axis=-1)
        g = g / g.mean()
        save(np.repeat((np.clip(g, 0.45, 1.35) / 1.35 * 255)[..., None], 3, axis=-1), f"planets/assets/tiles/{name}.jpg", 88)
        dx, dy = (np.roll(g, -1, 1) - np.roll(g, 1, 1)) * 2.2, (np.roll(g, -1, 0) - np.roll(g, 1, 0)) * 2.2
        save((unit(np.stack([-dx, dy, np.ones_like(g)], -1)) * 0.5 + 0.5) * 255, f"planets/assets/tiles/{name}_n.jpg", 90)


WORLDS = {"stumm": Stumm, "zank": Zank, "kern": Kern}

if __name__ == "__main__":
    for name in sys.argv[2:] or ["kacheln", *WORLDS]:
        write_tiles() if name == "kacheln" else WORLDS[name]().write()
        print(name, "fertig", flush=True)
