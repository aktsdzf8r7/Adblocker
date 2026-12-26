# -*- coding: utf-8 -*-
"""
Build script for "Extra Planets" (Zeki.ExtraPlanets): eleven new worlds for the game's own solar system.
Design: docs/superpowers/specs/2026-12-22-extra-planets-design.md

Order: tools/extraplanets_terrain.py (ground), tools/extraplanets_models.py (Blender), then this script, which stands
everything on the ground (assets/models/placements.json for the DLL) and writes the New Horizons configs, texts, ship
log and manifests. Pictures come from tools/extraplanets_vorschau.py.

Usage:  python tools/extraplanets_build.py [path/to/Zeki.ExtraPlanets] [--kameras cameras.json]
"""
import glob
import json
import math
import os
import random
import re
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import extraplanets_terrain as et  # noqa: E402
import extraplanets_texts as tx  # noqa: E402
import schleier_build as sb  # noqa: E402
from nh_props import P  # noqa: E402
from schleier_build import NH, color, direction, norm, vec, write_json  # noqa: E402

MOD = sb.MOD = et.MOD
VERSION = "0.1.0"
FREQUENCY = "Quarz' Funkbaken"
BEACON = "assets/audio/funkbake.wav"
UP = np.array([0.0, 1, 0])
PREFIX = "ZEKIEP_"       # tools/mysterium_build.py uses World with its own

# ============================================================================================ materials
T = "assets/textures/"


def matt(tex, col=(1, 1, 1), gloss=0.1, metal=0.0, nomai=-1):
    return {"kind": "matt", "color": [*col, 1], "texture": T + tex + ".jpg" if tex else None, "gloss": gloss, "metal": metal, "nomai": nomai}


def glow(*c):
    return {"kind": "leuchten", "color": [*c[:3], c[3] if len(c) > 3 else 1], "texture": None}


def glass(*c):
    return {"kind": "glas", "color": list(c), "texture": None}


MATERIALS = {
    # terrain
    "Boden_Kringel": matt("boden_kringel"), "Boden_Kehrseite_aussen": matt("boden_kehrseite_aussen"), "Boden_Kehrseite_innen": matt("boden_kehrseite_innen"),
    **{"Boden_" + f: matt("boden_" + f, gloss=0.55 if f == "eis" else 0.35 if f == "kristall" else 0.08) for f in et.Kantstein.FACES},
    "Scherbe_oben": matt("scherbe", (1.25, 1.1, 1.0)), "Scherbe_seite": matt("scherbe"), "Scherbe_unten": matt("scherbe", (1.5, 0.75, 0.5)),
    "Insel_gras": matt("gras"), "Insel_erde": matt("erde"), "Insel_fels": matt("fels_hell"),
    # stone
    "Fels": matt("fels"), "FelsHell": matt("fels_hell"), "FelsRot": matt("fels_rot"), "FelsDunkel": matt("dunkelfels"), "FelsEis": matt("eis", gloss=0.6),
    "FelsBasalt": matt("basalt"), "FelsScherbe": matt("scherbe"), "FelsMoos": matt("gras", (0.75, 0.85, 0.7)), "FelsKringel": matt("erde", (1.35, 1.05, 0.85)),
    "Kohle": matt("basalt", (0.6, 0.55, 0.55)), "Lava": glow(1.0, 0.42, 0.08),
    # crystals
    "Kristall": matt("kristall", gloss=0.8, metal=0.1), "KristallLila": matt("kristall_lila", gloss=0.8, metal=0.1), "KristallEis": matt("eis", gloss=0.85),
    "KristallLicht": glow(0.62, 0.92, 1.0), "KristallLichtLila": glow(0.82, 0.6, 1.0),
    "Bunt1": matt("kristall", (1.5, 0.5, 0.5), 0.7), "Bunt2": matt("kristall", (0.5, 1.3, 0.55), 0.7), "Bunt3": matt("kristall", (1.7, 1.25, 0.4), 0.7), "Bunt4": matt("kristall", (0.6, 0.9, 1.6), 0.7),
    "Bunt": matt("kristall", gloss=0.7),
    # plants
    "Rinde": matt("rinde"), "Nadeln": matt("nadeln"), "Laub": matt("laub"), "LaubRot": matt("laub_rot"), "Gras": matt("gras"), "GrasGelb": matt("gras", (1.8, 1.35, 0.7)),
    "Bluete1": matt(None, (0.93, 0.80, 0.30)), "Bluete2": matt(None, (0.72, 0.42, 0.86)), "Bluete3": matt(None, (0.92, 0.45, 0.42)),
    "PilzHut": matt("pilzhut", gloss=0.35), "PilzHutBlau": matt("pilzhut_blau", gloss=0.35), "PilzHutGelb": matt("pilzhut_gelb", gloss=0.35), "PilzStiel": matt("pilzstiel"),
    "Lamellen": matt("pilzstiel", (0.86, 0.72, 0.66)), "Pilzlicht": glow(1.0, 0.93, 0.62), "Leuchthut": glow(0.35, 0.92, 0.82), "LeuchthutLila": glow(0.68, 0.45, 1.0),
    "Dunkelblatt": matt("nadeln", (0.45, 0.5, 0.85)), "Scheulicht": glow(0.72, 0.95, 1.0),
    "Koralle": matt("koralle"), "KoralleBlau": matt("koralle", (0.45, 0.75, 1.3)), "KoralleGelb": matt("koralle", (1.1, 1.35, 0.6)), "Tang": matt("nadeln", (1.0, 0.95, 0.45)),
    # crafted
    "Holz": matt("holz"), "Schindel": matt("holz", (0.62, 0.5, 0.45)), "Stoff": matt("stoff"), "StoffBlau": matt("stoff", (0.42, 0.72, 1.1)), "Papier": matt(None, (0.90, 0.85, 0.72)),
    "Metall": matt("metall", gloss=0.4, metal=0.5), "Kupfer": matt("metall", (1.3, 0.78, 0.45), 0.5, 0.6), "Glas": glass(0.55, 0.78, 0.9, 0.45), "Wasser": glass(0.16, 0.42, 0.5, 0.72),
    "Laternenlicht": glow(1.0, 0.84, 0.46), "Laternenmatt": matt(None, (0.95, 0.72, 0.25)), "Fensterlicht": glass(1.0, 0.82, 0.46, 0.8),
    "NomaiHuelle": matt("nomai", nomai=0), "NomaiKupfer": matt("metall", (1.3, 0.78, 0.45), 0.5, 0.6, nomai=1), "NomaiLeuchten": glow(0.55, 0.85, 1.0),
    # special
    "Stegdunkel": matt("kristall", (0.45, 0.65, 1.0), 0.7), "StegdunkelLicht": glow(0.30, 0.66, 1.0), "Steghell": matt("fels_hell", (1.25, 1.0, 0.55), 0.6, 0.3), "SteghellLicht": glow(1.0, 0.80, 0.30),
    "Marke": glow(0.8, 0.85, 1.0, 0.8), "Wind": glass(0.86, 0.96, 1.0, 0.30), "Sonne": glow(1.0, 0.93, 0.68), "Herzglut": glow(1.0, 0.30, 0.16),
    "Globus": matt("fels"), "GlobusLand": matt("gras"),
}
GLOBES = {   # key -> (ball, land) on the orrery
    "ZUENDLER": ("Kohle", "Lava"), "ATEMSEE": ("KoralleBlau", "GrasGelb"), "KRINGEL": ("FelsKringel", "Bluete3"), "KLINGSTEIN": ("Kristall", "KristallLila"), "KANTSTEIN": ("FelsRot", "Gras"),
    "SCHEULING": ("FelsDunkel", "StegdunkelLicht"), "SAUSEWIND": ("StoffBlau", "Papier"), "KEHRSEITE": ("Fels", "Laub"), "HUEPFLING": ("Gras", "PilzHut"), "SCHERBENHERZ": ("FelsScherbe", "Herzglut")}


# ============================================================================================ rotations
def yaw_matrix(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def from_to(a, b):
    """The shortest turn from a to b; also when b points almost exactly the other way."""
    a, b = norm(a), norm(b)
    return np.diag([1.0, -1.0, -1.0]) if b[1] < -0.999999 and a[1] == 1 else sb.from_to(a, b)


def stand(up, yaw=0.0):
    """Upright on the ground, turned by yaw."""
    return from_to(UP, up) @ yaw_matrix(yaw)


def looking(up, forward):
    """Upright with the model's +z towards `forward`."""
    up = norm(up)
    f = np.asarray(forward, float)
    f = f - up * (f @ up)
    f = norm(f) if np.linalg.norm(f) > 1e-6 else norm(np.cross(up, [0.3, 0.9, 0.31]))
    return np.stack([np.cross(up, f), up, f], -1)


def quat(m):
    t = np.trace(m)
    if t > 0:
        s = math.sqrt(t + 1) * 2
        q = [(m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, s / 4]
    else:
        i = int(np.argmax(np.diag(m)))
        j, k = (i + 1) % 3, (i + 2) % 3
        s = math.sqrt(1 + m[i, i] - m[j, j] - m[k, k]) * 2
        q = [0.0] * 4
        q[i], q[j], q[k], q[3] = s / 4, (m[j, i] + m[i, j]) / s, (m[k, i] + m[i, k]) / s, (m[k, j] - m[j, k]) / s
    return dict(zip("xyzw", (round(float(v), 5) for v in q)))


def euler(m):
    """Unity's Euler angles (turned around z, then x, then y)."""
    x = math.asin(max(-1.0, min(1.0, -m[1, 2])))
    if abs(m[1, 2]) < 0.99999:
        y, z = math.atan2(m[0, 2], m[2, 2]), math.atan2(m[1, 0], m[1, 1])
    else:
        y, z = math.atan2(-m[2, 0], m[0, 0]), 0.0
    return [math.degrees(v) for v in (x, y, z)]


# ============================================================================================ worlds
DATA = {"materials": MATERIALS, "props": [], "lights": [], "fields": [], "winds": []}
SIZES = {}
CAMERAS = []


def extent(model):
    """(radius around the up axis at the foot, height) of a prop from its OBJ."""
    if model not in SIZES:
        v = np.array([[float(x) for x in ln.split()[1:4]] for ln in open(os.path.join(MOD, "assets/models", model + ".obj"), encoding="utf-8") if ln.startswith("v ")])
        low = v[v[:, 1] < 1.2]
        SIZES[model] = (float(np.hypot(low[:, 0], low[:, 2]).max()) if len(low) else 0.5, float(v[:, 1].max()))
    return SIZES[model]


class World:
    """Collects what stands on one body. ground(spot, e, n) -> (position, up); a spot is whatever the terrain uses."""

    def __init__(self, key, name, ground, seed):
        self.key, self.name, self.ground = key, name, ground
        self.rnd = random.Random(seed)
        self.taken = []
        self.props, self.volumes = {}, {}

    # -- bookkeeping
    def free(self, p, r):
        return all(float(np.dot(p - q, p - q)) > (r + s) ** 2 for q, s in self.taken)

    def take(self, p, r):
        self.taken.append((np.asarray(p, float), r))

    # -- models
    def put(self, model, p, m, name=None, scale=1.0, take=None, **kw):
        q = {"model": model, "name": PREFIX + (name or model), "body": self.name, "position": vec(p), "rotation": quat(m)}
        if scale != 1.0:
            q["scale"] = round(scale, 3)
        q.update({k: v for k, v in kw.items() if v is not None})
        DATA["props"].append(q)
        if take:
            self.take(p, take)
        return q

    def on(self, spot, e, n, model, yaw=0.0, face=None, up=0.0, sink=None, **kw):
        """Stands a model on the ground. face: (e, n) of the point its +z looks at. sink: footprint radius whose
        lowest point it goes down to."""
        p, u = self.ground(spot, e, n)
        if sink:
            low = min(float((self.ground(spot, e + sink * math.cos(a), n + sink * math.sin(a))[0] - p) @ u) for a in np.linspace(0, math.tau, 6, endpoint=False))
            p = p + u * min(0.0, low)
        if face is not None:
            m = looking(u, self.ground(spot, *face)[0] - p) @ yaw_matrix(yaw)
        else:
            m = stand(u, yaw)
        return p + u * up, m, self.put(model, p + u * up, m, **kw)

    def scatter(self, spots, models, count, steep=0.75, gap=0.3, scale=(0.8, 1.25), ok=None, collider=None, slots=None, detail=True, small=False, tilt=0.0, role=None):
        """Strews models over random spots: only where the ground is even enough, sunk to the lowest point below them,
        never into each other (small things only avoid big ones)."""
        done = 0
        for _ in range(count * 25):
            if done >= count:
                break
            spot = spots()
            model = self.rnd.choice(models)
            s = self.rnd.uniform(*scale)
            r = extent(model)[0] * s
            foot = min(r, 2.5)
            p, u = self.ground(spot, 0, 0)
            if ok and not ok(p, u):
                continue
            if not self.free(p, (0.4 * r if small else r) + gap):
                continue
            around = [float((self.ground(spot, foot * 0.7 * math.cos(a), foot * 0.7 * math.sin(a))[0] - p) @ u) for a in (0.3, 1.87, 3.44, 5.0)]
            if max(around) - min(around) > steep * 1.4 * foot:
                continue
            m = stand(u, self.rnd.uniform(0, 360))
            if tilt:
                a = random_unit(self.rnd) * tilt
                m = from_to(u, norm(u + a)) @ m
            pick = slots(self.rnd) if callable(slots) else slots
            hard = collider if collider is not None else not small
            self.put(model, p + u * min(0.0, min(around)) * 0.8, m, scale=s, collider=hard or None, slots=pick, detail=detail or None, role=role, take=None if small else r)
            done += 1
        if done < count * 0.6:
            print(f"  {self.name}: nur {done} von {count} {models[0]} untergebracht")
        return done

    def light(self, p, col, reach, strength=1.0, name="Licht"):
        DATA["lights"].append({"name": PREFIX + name, "body": self.name, "position": vec(p), "color": vec(col), "range": reach, "intensity": strength})

    # -- New Horizons props and volumes
    def shot(self, name, spot, eye, look, fov=62):
        """A camera for tools/extraplanets_vorschau.py; eye and look are (east, north, height) at a spot."""
        def place(e, n, h):
            p, u = self.ground(spot, e, n)
            return p + u * h
        a, b = place(*eye), place(*look)
        CAMERAS.append({"name": name, "body": self.name, "eye": list(map(float, a)), "look": list(map(float, b)), "up": list(map(float, self.ground(spot, 0, 0)[1])), "fov": fov})

    def nh(self, kind, p, m=None, **kw):
        item = {"position": vec(p)}
        if m is not None:
            item.update({"rotation": vec(euler(m), 2), "alignRadial": False})
        item.update(kw)
        self.props.setdefault(kind, []).append(item)
        return item

    def volume(self, kind, p, radius, **kw):
        self.volumes.setdefault(kind, []).append({"position": vec(p), "radius": radius, **kw})

    def reveal(self, p, radius, *facts):
        self.volume("revealVolumes", p, radius, revealOn="enter", reveals=list(facts))

    def note(self, xml, p, radius=0.9):
        self.nh("dialogue", p, xmlFile=f"planets/dialogue/{tx.plain(xml)}.xml", radius=radius, range=2.5, rename=PREFIX + "Notiz_" + xml)

    def computer(self, xml, p, m):
        self.nh("translatorText", p, m, type="computer", xmlFile=f"planets/text/{tx.plain(xml)}.xml", rename=PREFIX + "Rechner_" + xml)

    def camp(self, spot, style, yaw=0.0, e=0.0, n=0.0):
        """Quarz's camp (models lager_1..3) with fire, note and beacon."""
        p, u = self.ground(spot, e, n)
        m = stand(u, yaw)
        self.put(f"lager_{style}", p, m, "Lager", collider=True, take=7.0)

        def spot_at(x, z, h=0.0):   # a place in the camp, brought down onto the ground
            q = p + m @ np.array([x, 0, z])
            return q + u * h
        self.nh("campfires", spot_at(0, 2.2, -0.05), m, initialState="smoldering", rename="ZEKIEP_Lagerfeuer")
        self.note(f"Quarz_{self.name}", spot_at(-2.4, 0.6, 1.1))
        self.beacon(spot_at(-2.6, -2.3, 5.0))
        self.light(spot_at(-2.35, 1.1, 1.7), (1.0, 0.78, 0.45), 9, 0.9, "Laterne")
        self.nh("entryLocation", spot_at(0, 0, 2), id=f"ZEKIEP_{self.key}")
        return p, m

    def beacon(self, p):
        self.nh("signals", p, name=self.name, frequency=FREQUENCY, audio=BEACON, sourceRadius=3, detectionRadius=350, identificationRadius=60, volume=0.6, rename="ZEKIEP_Funkbake",
                reveals=f"ZEKIEP_{self.key}_FOUND" if self.key != "WINZLING" else "ZEKIEP_WINZLING_FOUND")


def random_unit(rnd):
    while True:
        v = np.array([rnd.uniform(-1, 1) for _ in range(3)])
        if 0.1 < v @ v <= 1:
            return norm(v)


def round_ground(terrain):
    """Ground function of a height-mapped world: spot = site name or direction."""
    def ground(spot, e=0.0, n=0.0):
        if isinstance(spot, str):
            return terrain.at(spot, e, n)
        c = np.asarray(spot, float)
        R = 0.5 * (terrain.hmin + terrain.hmax)
        east = norm(np.cross(c, UP) if abs(c[1]) < 0.999 else np.array([1.0, 0, 0]))
        return terrain.surface(c * R + east * e + np.cross(east, c) * n)
    return ground


def anywhere(w):
    return lambda: random_unit(w.rnd)


def among(w, *choices):
    """Material slots by chance: among(w, {"Fels": "FelsRot"}, None)"""
    return lambda rnd: rnd.choice(choices)


SYSTEM_ROW = {k: i for i, k in enumerate(["SCHERBENHERZ", "ZUENDLER", "ATEMSEE", "WINZLING", "KRINGEL", "KLINGSTEIN", "HUEPFLING", "KANTSTEIN", "KEHRSEITE", "SAUSEWIND", "SCHEULING"])}


def config(w, size, gravity, orbit, tint, extra=None, base=None, scale=1.0):
    key = w.key.lower()
    cfg = sb.body_header(w.name, "SolarSystem")
    i = SYSTEM_ROW[w.key]
    cfg.update({
        "canShowOnTitle": False,
        "Base": {"surfaceSize": size, "surfaceGravity": gravity, "gravityFallOff": "linear", **(base or {})},
        "Orbit": {"eccentricity": 0, "tint": color(*tint), **orbit},
        "MapMarker": {"enabled": True},
        # the solar system's map in the ship log is laid out by hand: the new worlds get a row of their own below it
        "ShipLog": {"xmlFile": f"planets/shiplogs/{tx.plain(w.name)}.xml", "spriteFolder": "planets/assets/shiplog/entries",
                    "mapMode": {"revealedSprite": f"planets/assets/shiplog/map/{key}.png", "outlineSprite": f"planets/assets/shiplog/map/{key}_umriss.png",
                                "manualPosition": {"x": -1300 + 260 * i, "y": -800}, "manualNavigationPosition": {"x": i, "y": 12}, "scale": scale}},
        "Props": w.props, "Volumes": w.volumes,
    })
    for k, v in (extra or {}).items():
        cfg[k] = {**cfg[k], **v} if isinstance(cfg.get(k), dict) else v
    write_json(f"planets/{tx.plain(w.name)}.json", cfg)
    CONFIGS[w.name] = cfg


CONFIGS = {}


def ambient(size, strength, tint, inner=None):
    return [{"outerRadius": size * 1.6, "innerRadius": inner or size, "intensity": strength, "tint": color(*tint)}]


# ------------------------------------------------------------------------------------------ Zündler
def zuendler():
    t = et.Zuendler()
    w = World("ZUENDLER", "Zündler", round_ground(t), 1)
    basalt = {"Fels": "FelsBasalt"}
    w.camp("lager", 1, 200)
    w.take(w.ground("aussicht")[0], 5)
    w.on("aussicht", 0, 0, "schild", 40, take=1.0, collider=True)
    for k, (lat, lon, top, foot, cr) in enumerate(t.volcanoes):
        c = direction(lat, lon)
        p, u = w.ground(c)
        lift = (top - 91.0) * 0.075 + 0.6
        m = stand(u, 37 * k)
        w.put("lavasee", p + u * lift, m, f"Kratersee_{k}", cr * 0.92, spin=2.0 if k % 2 else -1.5)
        w.take(p, foot * 0.62)
        w.light(p + u * (lift + 5), (1.0, 0.45, 0.14), 26 + cr * 3, 1.6, "Kraterglut")
        w.volume("hazardVolumes", p + u * (lift - 0.6), cr * 0.85, type="heat", damagePerSecond=45, rename=f"ZEKIEP_Kraterhitze_{k}")
        big = k == 0
        w.nh("volcanoes", p + u * (lift + 0.5), m, rename="ZEKIEP_Grosse_Esse" if big else f"ZEKIEP_Esse_{k}", scale=1.0 if big else 0.45,
             minInterval=25 if big else 12, maxInterval=45 if big else 34, minLaunchSpeed=60 if big else 15, maxLaunchSpeed=75 if big else 26,
             lavaTint=color(255, 120, 30), stoneTint=color(70, 58, 56))
    esse = w.ground(direction(*t.ESSE))
    w.reveal(esse[0] + esse[1] * 6, 26, "ZEKIEP_ESSE_FOUND", "ZEKIEP_ESSE_RUMOR")
    w.nh("entryLocation", esse[0] + esse[1] * 14, id="ZEKIEP_ESSE")
    dry = lambda p, u: np.linalg.norm(p) > t.LAVA + 2.2  # noqa: E731
    w.scatter(anywhere(w), ["schlot"], 13, 0.55, 2.0, (0.7, 1.3), dry, slots=basalt, detail=False)
    w.scatter(anywhere(w), ["basalt_1", "basalt_2"], 26, 0.8, 0.5, (0.6, 1.1), dry, slots=basalt, detail=False)
    w.scatter(anywhere(w), ["fels_3", "felsnadel"], 20, 0.9, 0.5, (0.6, 1.2), dry, slots=basalt)
    w.scatter(anywhere(w), ["totbaum_1", "totbaum_2"], 18, 0.5, 1.0, (0.7, 1.2), dry)
    w.scatter(anywhere(w), ["fels_1", "fels_2", "lavabombe"], 90, 0.9, 0.2, (0.5, 1.2), dry, slots=basalt)
    # light from the rifts
    for _ in range(400):
        if sum(1 for x in DATA["lights"] if x["name"] == "ZEKIEP_Rissglut") >= 14:
            break
        p, u = w.ground(random_unit(w.rnd))
        if np.linalg.norm(p) < t.LAVA - 2 and w.free(p, 16):
            w.take(p, 9)
            w.light(u * (t.LAVA + 4), (1.0, 0.40, 0.12), 24, 1.3, "Rissglut")
    w.reveal([0, 0, 0], 190, "ZEKIEP_ZUENDLER_FOUND")
    DATA["meteors"] = {"body": "Zündler", "launcher": "ZEKIEP_Grosse_Esse", "target": "TimberHearth", "speed": 130, "targetRadius": 254, "keepOut": 50}
    w.shot("ZEKIEP_ESSE", direction(*t.ESSE), (52, 26, 52), (0, 0, 14))
    w.shot("lager_zuendler", "lager", (14, -12, 5), (0, 0, 1.5))
    config(w, 92, 5, {"primaryBody": "TIMBER_HEARTH", "isMoon": True, "semiMajorAxis": 1210, "inclination": -12, "longitudeOfAscendingNode": 20, "trueAnomaly": 250,
                      "isTidallyLocked": True, "alignmentAxis": vec(direction(*t.ESSE))}, (255, 120, 50), {
        "HeightMap": {**t.module(), "emissionColor": color(255, 255, 255)},
        "Lava": {"size": t.LAVA, "tint": color(255, 110, 30)},
        "Atmosphere": {"size": 150, "useAtmosphereShader": False, "fogTint": color(120, 46, 20, 160), "fogSize": 135, "fogDensity": 0.28},
        "AmbientLights": ambient(100, 0.7, (255, 150, 100)),
        "ParticleFields": [{"type": "embers", "rename": "ZEKIEP_Funken"}],
    }, scale=0.7)


# ------------------------------------------------------------------------------------------ Atemsee
def atemsee():
    t = et.Atemsee()
    w = World("ATEMSEE", "Atemsee", round_ground(t), 2)
    w.camp("lager", 3, 150)
    p, m, _ = w.on("pegel", 0, 0, "pegelturm", 30, name="Pegelturm", collider=True, take=5)
    w.light(p + m @ np.array([-1.9, 10.4, -1.9]), (1.0, 0.8, 0.45), 30, 1.3, "Pegellampe")
    p, m, _ = w.on("versunken", 0, 0, "ruine", 60, name="Versunkenes_Haus", collider=True, take=9.5)
    w.reveal(p + norm(p) * 2, 4.5, "ZEKIEP_VERSUNKEN_FOUND", "ZEKIEP_VERSUNKEN_RUMOR")
    w.nh("entryLocation", p + norm(p) * 4, id="ZEKIEP_VERSUNKEN")
    w.light(p + norm(p) * 3, (0.5, 0.85, 1.0), 16, 1.2, "Hauslicht")
    nh_detail(w, "vase_thick", "versunken", 1.6, 1.4)
    nh_detail(w, "skeleton", "versunken", -1.5, 1.2)
    # a boat pulled ashore below the camp, another one drowned
    beach = next(p for a in range(0, 360, 10) for r in (18, 22, 26, 30, 34) for p in [("lager", r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))]
                 if 107.6 < np.linalg.norm(w.ground(*p)[0]) < 109.2)
    w.on(*beach, "boot", 70, name="Boot", collider=True, take=3, sink=1.0)
    R = lambda p: float(np.linalg.norm(p))  # noqa: E731
    land, reef = lambda p, u: R(p) > 109.3, lambda p, u: 93.5 < R(p) < 104.5  # noqa: E731
    top = lambda p, u: R(p) > 112  # noqa: E731
    w.on("felsen", 0, 0, "bogen", 20, name="Felsentor", collider=True, take=7, sink=5.0, slots={"Fels": "FelsHell"})
    w.scatter(anywhere(w), ["palme_1", "palme_2"], 46, 0.6, 0.4, (0.8, 1.2), land)
    w.scatter(anywhere(w), ["fels_1", "fels_3", "felsnadel"], 24, 1.0, 0.4, (0.6, 1.3), lambda p, u: R(p) > 100, slots={"Fels": "FelsHell"})
    w.scatter(anywhere(w), ["koralle_1", "koralle_2", "koralle_3"], 120, 0.8, 0.2, (0.8, 2.0), reef, slots=among(w, None, {"Koralle": "KoralleBlau"}, {"Koralle": "KoralleGelb"}))
    w.scatter(anywhere(w), ["tang"], 60, 0.9, 0.2, (0.6, 1.1), lambda p, u: R(p) < 97, small=True)
    w.scatter(anywhere(w), ["farn", "gras_2", "gras_1", "blumen_1"], 170, 0.9, 0.1, (0.8, 1.4), land, small=True)
    w.scatter(anywhere(w), ["laubbaum_3", "farn"], 24, 0.7, 0.5, (0.8, 1.3), top)
    w.reveal([0, 0, 0], 210, "ZEKIEP_ATEMSEE_FOUND")
    mid = (t.LOW + t.HIGH) / 2
    tide = [{"time": round(k * 0.25, 3), "value": round(1 + (t.HIGH - mid) / mid * math.sin(k * 0.25 / 3 * math.tau), 5)} for k in range(0, 4 * 30 + 1)]
    w.shot("lager_atemsee", "lager", (17, -15, 9), (0, 0, 1))
    w.shot("ZEKIEP_VERSUNKEN", "versunken", (15, 14, 6), (0, 0, 2.5))
    w.shot("pegel", "pegel", (-13, -16, 14), (0, 0, 2))
    config(w, 105, 7, {"primaryBody": "SUN", "semiMajorAxis": 10150, "inclination": 25, "longitudeOfAscendingNode": 100, "trueAnomaly": 40}, (90, 190, 220), {
        "HeightMap": t.module(),
        "Water": {"size": mid, "tint": color(90, 200, 215), "density": 30, "buoyancy": 1.0, "curve": tide},
        "Atmosphere": {"size": 170, "atmosphereTint": color(130, 200, 230), "hasOxygen": True, "hasTrees": True, "fogTint": color(150, 205, 225, 90), "fogSize": 150, "fogDensity": 0.15},
        "AmbientLights": ambient(125, 0.8, (170, 215, 235)),
        "ParticleFields": [{"type": "plankton", "rename": "ZEKIEP_Plankton"}],
    }, scale=0.8)


def nh_detail(w, key, spot, e, n, yaw=0.0, scale=1.0):
    """A small prop of the game itself (vases, benches ...)."""
    p, u = w.ground(spot, e, n)
    w.nh("details", p - u * 0.05, stand(u, yaw), path=P[key], scale=scale, rename="ZEKIEP_" + key)


# ------------------------------------------------------------------------------------------ Kringel
def kringel():
    t = et.Kringel()

    def ground(spot, e=0.0, n=0.0):
        if isinstance(spot, str):
            return t.at(spot, e, n)
        return t.surface(spot[0] + math.degrees(e / max(40, t.R + t.r * math.cos(math.radians(spot[1])))), spot[1] + math.degrees(n / t.r))
    w = World("KRINGEL", "Kringel", ground, 3)
    w.camp("lager", 2, 120)
    w.on("loch", 0, 0, "schild", 10, collider=True, take=1)
    w.on("aussen", 0, 0, "bogen", 80, name="Kringeltor", collider=True, take=7, sink=5, slots={"Fels": "FelsKringel"})

    def spots():
        u = w.rnd.uniform(0, 360)
        return u, w.rnd.uniform(0, 360)

    iced = lambda s: float(t.icing(np.array(math.radians(s[0])), np.array(math.radians(s[1])))) > 0.08  # noqa: E731

    def top():
        while not iced(s := spots()):
            pass
        return s

    def crust():
        while iced(s := spots()):
            pass
        return s
    colours = [{"Bunt": f"Bunt{k}", "KristallLicht": "Laternenlicht"} for k in (1, 2, 3, 4)]
    w.scatter(top, ["splitter"], 150, 0.9, 0.6, (1.6, 3.6), slots=among(w, *colours), tilt=0.5, detail=False)
    w.scatter(top, ["laubbaum_1", "laubbaum_2"], 24, 0.6, 1.0, (0.8, 1.2), slots={"Laub": "LaubRot"})
    w.scatter(top, ["gras_1", "blumen_1", "blumen_2", "farn"], 170, 0.9, 0.1, (0.8, 1.5), small=True, slots=among(w, None, {"Bluete1": "Bluete3"}))
    w.scatter(crust, ["fels_1", "fels_2", "fels_3", "felsnadel"], 70, 1.0, 0.4, (0.6, 1.3), slots={"Fels": "FelsKringel"})
    w.scatter(crust, ["pilzgruppe_1", "pilzgruppe_2", "kristall_3"], 60, 0.9, 0.3, (0.8, 1.8))
    w.reveal([0, 0, 0], 330, "ZEKIEP_KRINGEL_FOUND")
    w.reveal([0, 0, 0], 12, "ZEKIEP_KRINGEL_MITTE")
    DATA["fields"].append({"body": "Kringel", "shape": "torus", "gravity": 8, "a": t.R, "b": t.r, "reach": 480})
    w.shot("lager_kringel", "lager", (18, -16, 8), (0, 0, 1))
    w.shot("loch", "loch", (-10, 14, 5), (12, -10, 6), 75)
    config(w, 160, 8, {"primaryBody": "SUN", "semiMajorAxis": 13500, "inclination": 8, "longitudeOfAscendingNode": 200, "trueAnomaly": 160}, (255, 160, 190), {
        "Atmosphere": {"size": 230, "useAtmosphereShader": False, "hasOxygen": True, "hasTrees": True},
        "AmbientLights": ambient(200, 0.9, (255, 220, 225)),
        "ParticleFields": [{"type": "pollen", "rename": "ZEKIEP_Pollen"}],
    }, scale=1.1)


# ------------------------------------------------------------------------------------------ Kantstein
def kantstein():
    t = et.Kantstein()
    w = World("KANTSTEIN", "Kantstein", lambda s, e=0.0, n=0.0: t.at(*((s, e, n) if isinstance(s, str) else (s[0], s[1] + e, s[2] + n))), 4)
    # the town: a square with the fountain, houses facing it, towers at the corners
    p, m, _ = w.on("stadt", 0, 0, "nomaibrunnen", name="Brunnen", collider=True, take=5)
    w.light(p + m @ np.array([0, 4.3, 0]), (0.6, 0.85, 1.0), 34, 1.4, "Brunnenlicht")
    w.reveal(p, 46, "ZEKIEP_STADT_FOUND", "ZEKIEP_STADT_RUMOR")
    w.nh("entryLocation", p + m @ np.array([0, 9, 0]), id="ZEKIEP_STADT")
    houses = ((0, 24, "nomaihaus_2"), (25, 1, "nomaihaus_1"), (-25, -2, "nomaihaus_3"), (17, -26, "nomaihaus_1"), (-16, -27, "nomaihaus_2"), (-30, 27, "nomaihaus_3"), (31, 27, "nomaihaus_1"))
    for k, (e, n, model) in enumerate(houses):
        q, mm, _ = w.on("stadt", e, n, model, face=(0, 0) if k < 3 else (0, n * 0.4), name=f"Stadthaus_{k}", collider=True, take=7.5, up=-0.05)
        w.light(q + mm @ np.array([0, 3, 0]), (0.7, 0.86, 1.0), 11, 1.0, "Hauslicht")
    for e, n in ((40, 0), (-41, 3), (0, 43), (0, -42)):
        w.on("stadt", e, n, "nomaiturm", 45, collider=True, take=3)
    for k in range(8):
        a = math.tau * (k + 0.5) / 8
        q, mm, _ = w.on("stadt", 13.5 * math.cos(a), 13.5 * math.sin(a), "nomailampe", collider=True, take=1)
    q, u = w.ground("stadt", 7.5, 5.0)
    w.computer("Kantstein_Stadtrechner", q, looking(u, w.ground("stadt", 0, 0)[0] - q))
    w.take(q, 2)
    for key, e, n in (("bench", -7, 6), ("bench", 8, -6), ("treepot", 11, 16), ("treepot", -11, 16), ("vase_thick", 18, 6), ("vase_thin", -18, 5), ("staff", -8.5, -7)):
        nh_detail(w, key, "stadt", e, n, w.rnd.uniform(0, 360))
    w.nh("details", [0, 0, 0], path="", rename="ZEKIEP_Materialvorlagen", keepLoaded=True)
    for name, key in (("Nomai_Tor", "gateway"), ("Nomai_Schrein", "shrine")):   # hidden in the core: the DLL takes their materials
        w.nh("details", [0, 0, 0], path=P[key], parentPath="Sector/ZEKIEP_Materialvorlagen", isRelativeToParent=True, rename=name, keepLoaded=True)

    def face(name, half=58):
        return lambda: (name, w.rnd.uniform(-half, half), w.rnd.uniform(-half, half))
    # meadow with the camp
    w.camp("wiese", 1, 60, -24, 26)
    dry = lambda p, u: p[0] > et.Kantstein.HALF - 1.0  # noqa: E731
    w.scatter(face("wiese"), ["laubbaum_1", "laubbaum_2", "tanne_1", "tanne_2"], 44, 0.6, 0.8, ok=dry)
    w.scatter(face("wiese"), ["fels_1", "fels_2"], 16, 0.9, 0.4, slots={"Fels": "FelsMoos"})
    w.scatter(face("wiese"), ["gras_1", "gras_2", "blumen_1", "blumen_2", "farn"], 150, 0.9, 0.1, ok=dry, small=True)
    # desert
    w.on("wueste", 12, -8, "bogen", 30, name="Wuestentor", collider=True, take=7, sink=5, slots={"Fels": "FelsHell"}, scale=1.4)
    w.scatter(face("wueste"), ["kaktus"], 26, 0.7, 1.0, (0.8, 1.5))
    w.scatter(face("wueste"), ["fels_1", "fels_3", "felsnadel"], 20, 1.0, 0.8, slots={"Fels": "FelsHell"})
    w.scatter(face("wueste"), ["gras_1", "totbaum_2"], 30, 0.9, 0.4, small=True, slots={"Gras": "GrasGelb", "Kohle": "Rinde"})
    # ice
    ice = {"Kristall": "KristallEis", "Fels": "FelsEis", "KristallLicht": "KristallLicht"}
    w.scatter(face("eis"), ["kristall_1", "kristall_2"], 26, 1.0, 1.0, (0.8, 1.8), slots=ice, detail=False)
    w.scatter(face("eis"), ["fels_1", "fels_3", "kristall_3"], 34, 1.0, 0.5, slots=ice)
    w.scatter(face("eis"), ["tanne_2"], 10, 0.8, 1.0, (0.6, 0.9), slots={"Nadeln": "FelsEis"})
    # red canyon: arches across it, needles above
    for n in (-34, 6, 40):
        e = 13 * math.sin(n / 21)
        q, u = w.ground("schlucht", e, n)
        right = t.axes("schlucht")[0]
        w.put("bogen", q - u * 1.0, looking(u, np.cross(right, u)), f"Schluchtbogen_{n}", 1.7, take=6, collider=True, slots={"Fels": "FelsRot"})
    w.scatter(face("schlucht"), ["felsnadel", "fels_3", "fels_1"], 44, 1.0, 0.6, (0.7, 1.5), slots={"Fels": "FelsRot"})
    w.scatter(face("schlucht"), ["totbaum_2", "kaktus"], 16, 0.7, 0.8, slots={"Kohle": "Rinde"})
    # crystals below
    lila = {"Kristall": "KristallLila", "KristallLicht": "KristallLichtLila", "Fels": "FelsDunkel"}
    w.scatter(face("kristall"), ["kristall_1", "kristall_2", "kristall_3"], 62, 1.0, 0.5, (0.8, 2.0), slots=lila, detail=False)
    w.scatter(face("kristall"), ["leuchtpilz"], 22, 0.9, 0.4, (0.7, 1.4), slots={"Leuchthut": "LeuchthutLila"})
    for e, n in ((-30, -30), (28, 24), (-26, 32), (34, -30), (0, 0)):
        q, u = w.ground("kristall", e, n)
        w.light(q + u * 6, (0.7, 0.45, 1.0), 34, 1.3, "Kristallglanz")
    w.reveal([0, 0, 0], 240, "ZEKIEP_KANTSTEIN_FOUND")
    DATA["fields"].append({"body": "Kantstein", "shape": "wuerfel", "gravity": 9, "a": 75, "b": 0, "reach": 420})
    w.shot("ZEKIEP_STADT", "stadt", (30, -40, 20), (0, 2, 3))
    w.shot("stadt_platz", "stadt", (9, -12, 3), (-3, 14, 4), 72)
    w.shot("wiese", "wiese", (-2, 4, 9), (-26, 27, 1))
    w.shot("schlucht", "schlucht", (13, -58, 12), (0, 0, 2), 70)
    w.shot("eis", "eis", (30, 30, 9), (0, 0, 2))
    config(w, 85, 9, {"primaryBody": "SUN", "semiMajorAxis": 24500, "inclination": -20, "longitudeOfAscendingNode": 40, "trueAnomaly": 60}, (220, 190, 150), {
        "Atmosphere": {"size": 190, "useAtmosphereShader": False, "hasOxygen": True, "hasTrees": True},
        "AmbientLights": ambient(140, 1.0, (225, 225, 235)),
    }, base={"soiOverride": 700}, scale=0.9)


# ------------------------------------------------------------------------------------------ Kehrseite
def kehrseite():
    t = et.Kehrseite()

    def ground(spot, e=0.0, n=0.0):
        if isinstance(spot, str):
            return t.at(spot, e, n)
        d, outside = spot
        east = norm(np.cross(d, UP) if abs(d[1]) < 0.999 else np.array([1.0, 0, 0]))
        return t.surface(d * 120 + east * e + np.cross(east, d) * n, outside)
    w = World("KEHRSEITE", "Kehrseite", ground, 5)
    w.camp("lager", 2, 30)
    w.put("innensonne", [0, 0, 0], np.eye(3), "Kleine_Sonne", spin=3.0, take=14)
    w.light([0, 0, 0], (1.0, 0.92, 0.72), 260, 4.0, "Sonnenlicht")
    w.volume("hazardVolumes", [0, 0, 0], 10, type="heat", damagePerSecond=30, rename="ZEKIEP_Sonnenhitze")
    w.reveal([0, 0, 0], 100, "ZEKIEP_SONNE_FOUND", "ZEKIEP_SONNE_RUMOR", "ZEKIEP_KEHRSEITE_FOUND")
    w.nh("entryLocation", [0, -15, 0], id="ZEKIEP_SONNE")
    # Linum's station inside, with a fence and benches
    p, m, _ = w.on("dorf", 0, 0, "nomaihaus_2", 0, name="Innenhaus", collider=True, take=7.5, up=-0.1)
    front = m @ np.array([0, 0, 1])
    w.light(p + m @ np.array([0, 3, 0]), (0.7, 0.86, 1.0), 12, 1.0, "Hauslicht")
    w.computer("Kehrseite_Innenrechner", p + m @ np.array([2.2, 0.15, -1.8]), m @ yaw_matrix(-25))
    for e, n, y in ((9.5, 6, 20), (-9.5, 6, 160), (12, -4, 100)):
        w.on("dorf", e, n, "zaun", y, sink=2.5, collider=True, take=3, detail=True)
    for e, n in ((6.5, 9), (-6.5, 9)):
        w.on("dorf", e, n, "nomailampe", collider=True, take=1)
    # the pond
    c = direction(*t.sites["see"][:2])
    w.put("teich", c * (t.IN + 1.4), stand(-c), "Teich", 17.5)
    w.on("see", 13, 9, "boot", 20, name="Boot", collider=True, take=3, up=0.2)
    w.take(c * (t.IN + 2), 11)
    clear = lambda margin: lambda p, u: t.near_hole(norm(p)) > margin  # noqa: E731
    pond = lambda p: np.linalg.norm(p - c * t.IN) < 17.5  # noqa: E731
    inside, outside = lambda: (random_unit(w.rnd), False), lambda: (random_unit(w.rnd), True)  # noqa: E731
    dry = lambda p, u: t.near_hole(norm(p)) > 7 and not pond(p)  # noqa: E731
    w.scatter(inside, ["laubbaum_1", "laubbaum_2", "tanne_1", "tanne_3", "tanne_2"], 150, 0.6, 1.0, ok=dry, slots=among(w, None, None, {"Laub": "LaubRot"}), detail=False)
    w.scatter(inside, ["fels_1", "fels_2", "fels_3"], 40, 0.9, 0.5, ok=dry, slots={"Fels": "FelsMoos"})
    w.scatter(inside, ["gras_1", "gras_2", "farn", "blumen_1", "blumen_2", "pilzgruppe_1"], 330, 0.9, 0.1, ok=dry, small=True)
    w.scatter(outside, ["fels_1", "fels_2", "fels_3", "felsnadel"], 90, 1.0, 0.5, (0.7, 1.7), ok=clear(6))
    w.scatter(outside, ["kristall_3", "totbaum_2"], 24, 0.9, 0.5, ok=clear(6), slots={"Kohle": "Rinde"})
    w.reveal([0, 0, 0], 260, "ZEKIEP_KEHRSEITE_FOUND")
    DATA["fields"].append({"body": "Kehrseite", "shape": "schale", "gravity": 7, "a": t.OUT, "b": t.IN, "reach": 460})
    assert front is not None
    w.shot("ZEKIEP_SONNE", "innen", (0, 0, 6), (30, 30, 60), 85)
    w.shot("dorf", "dorf", (17, 20, 6), (0, 0, 2.5))
    w.shot("lager_kehrseite", "lager", (20, -10, 9), (0, 0, 1))
    config(w, 130, 7, {"primaryBody": "SUN", "semiMajorAxis": 26500, "inclination": 9, "longitudeOfAscendingNode": 300, "trueAnomaly": 200}, (150, 200, 120), {
        "Atmosphere": {"size": 145, "useAtmosphereShader": False, "hasOxygen": True, "hasTrees": True},
        "AmbientLights": ambient(150, 0.55, (235, 225, 205)),
        "ParticleFields": [{"type": "fireflies", "rename": "ZEKIEP_Gluehwuermchen"}],
    })


# ------------------------------------------------------------------------------------------ Hüpfling
PADS = {"pilz_klein": (1.6, 2.4, 0.36), "pilz_mittel": (3.0, 3.4, 0.34), "pilz_gross": (6.0, 4.6, 0.32)}


def pad(model, scale=1.0):
    """Trigger of a bouncing mushroom: a sphere that reaches 0.6 m above the middle of its cap."""
    h, R, flat = PADS[model]
    r = 0.85 * R
    return {"role": "pilz", "triggerRadius": round(r, 2), "triggerHeight": round(h + R * flat + 0.6 - r, 2)}


def huepfling():
    t = et.Huepfling()
    w = World("HUEPFLING", "Hüpfling", round_ground(t), 6)
    w.camp("lager", 1, 90)
    hats = [None, {"PilzHut": "PilzHutBlau"}, {"PilzHut": "PilzHutGelb"}]
    p, m, _ = w.on("turm", 0, 0, "riesenpilz", name="Riesenpilz", collider=True, take=8)
    top = lambda x, y, z: p + m @ np.array([x, y, z])  # noqa: E731
    w.put("wimpel", top(0, 34.15, 0), m, "Gipfelfahne", collider=True)
    w.note("Quarz_Riesenpilz", top(0, 35.4, 0))
    w.reveal(top(0, 35, 0), 5, "ZEKIEP_RIESENPILZ_RUMOR")
    w.nh("entryLocation", top(0, 38, 0), id="ZEKIEP_RIESENPILZ")
    w.light(top(0, 27, 7), (1.0, 0.9, 0.6), 26, 1.0, "Pilzlicht")
    w.light(top(0, 27, -7), (1.0, 0.9, 0.6), 26, 1.0, "Pilzlicht")
    # a ring of large mushrooms around the giant: the way up
    for k in range(5):
        a = math.tau * k / 5
        model, s = (("pilz_gross", 1.1), ("pilz_mittel", 1.0))[k % 2]
        w.on("turm", 16 * math.cos(a), 16 * math.sin(a), model, name=f"Sprungpilz_{k}", scale=s, collider=True, take=5, value=12.8, slots=hats[k % 3], sink=1.0, **pad(model))
    for model, count, s, v in (("pilz_gross", 13, (0.8, 1.2), 12.8), ("pilz_mittel", 26, (0.7, 1.25), 12.0), ("pilz_klein", 34, (0.8, 1.3), 10.5)):
        before = len(DATA["props"])
        w.scatter(anywhere(w), [model], count, 0.5, 1.6 if model != "pilz_klein" else 0.8, s, slots=lambda r: r.choice(hats), detail=False)
        for q in DATA["props"][before:]:
            q.update(pad(model), value=v)
    w.scatter(anywhere(w), ["pilzgruppe_1", "pilzgruppe_2"], 60, 0.9, 0.2, (0.8, 1.8), slots=among(w, None, {"PilzHut": "PilzHutGelb"}))
    w.scatter(anywhere(w), ["leuchtpilz"], 16, 0.9, 0.4, (0.7, 1.2))
    w.scatter(anywhere(w), ["fels_1", "fels_2"], 22, 0.9, 0.4, slots={"Fels": "FelsMoos"})
    w.scatter(anywhere(w), ["gras_1", "farn", "blumen_2", "blumen_1"], 170, 0.9, 0.1, (0.8, 1.6), small=True)
    w.reveal([0, 0, 0], 170, "ZEKIEP_HUEPFLING_FOUND")
    w.shot("ZEKIEP_RIESENPILZ", "turm", (34, 26, 9), (0, 0, 15), 70)
    w.shot("lager_huepfling", "lager", (15, -13, 6), (0, 0, 1))
    config(w, 70, 4.5, {"primaryBody": "GIANTS_DEEP", "isMoon": True, "semiMajorAxis": 1700, "inclination": 28, "longitudeOfAscendingNode": 70, "trueAnomaly": 200}, (170, 230, 150), {
        "HeightMap": t.module(),
        "Atmosphere": {"size": 130, "atmosphereTint": color(170, 220, 190), "hasOxygen": True, "hasTrees": True, "fogTint": color(170, 215, 190, 90), "fogSize": 110, "fogDensity": 0.18},
        "AmbientLights": ambient(90, 0.8, (210, 235, 210)),
        "ParticleFields": [{"type": "pollen", "rename": "ZEKIEP_Sporen"}],
    }, scale=0.6)


# ------------------------------------------------------------------------------------------ Scherbenherz
def scherbenherz():
    t = et.Scherbenherz()
    w = World("SCHERBENHERZ", "Scherbenherz", lambda s, e=0.0, n=0.0: t.at(s[0], s[1] + e, s[2] + n), 7)
    w.put("herz", [0, 0, 0], np.eye(3), "Herz", role="herz", collider=True, take=55)
    w.light([0, 0, 0], (1.0, 0.35, 0.18), 170, 2.2, "Herzlicht")
    w.volume("hazardVolumes", [0, 0, 0], 37, type="heat", damagePerSecond=30, rename="ZEKIEP_Herzhitze")
    w.camp((0, 0.0, 0.0), 2, 75)
    p, u = w.ground((4, 0.0, 0.0))
    m = stand(u, 40)
    w.put("nomaihaus_1", p - u * 0.1, m, "Messstation", collider=True, take=7)
    w.computer("Scherbenherz_Restrechner", p + m @ np.array([0, 0.1, -1.2]), m)
    w.light(p + u * 3, (0.7, 0.86, 1.0), 12, 1.1, "Hauslicht")
    w.nh("entryLocation", [0, 46, 0], id="ZEKIEP_HERZ")
    scherbe = {"Fels": "FelsScherbe"}

    def spots():
        k = w.rnd.randrange(t.COUNT)
        a = w.rnd.uniform(0, math.tau)
        r = t.R * float(t.edge(k, np.array(a))) * 0.84 * math.sqrt(w.rnd.random())
        return k, r * math.cos(a), r * math.sin(a)
    w.scatter(spots, ["fels_1", "fels_2", "fels_3", "felsnadel"], 80, 1.0, 0.5, (0.6, 1.3), slots=scherbe)
    w.scatter(spots, ["totbaum_1", "totbaum_2"], 34, 0.7, 0.8, (0.7, 1.2))
    w.scatter(spots, ["kristall_1", "kristall_3"], 34, 1.0, 0.6, (0.8, 1.6), slots={"Kristall": "Bunt1", "KristallLicht": "Herzglut", "Fels": "FelsScherbe"})
    w.scatter(spots, ["gras_1"], 50, 0.9, 0.1, small=True, slots={"Gras": "GrasGelb"})
    # crumbs of the crust between the shards: stepping stones in mid-air
    n = 0
    while n < 34:
        d = random_unit(w.rnd)
        k = int(np.argmax(t.seeds @ d))
        c, x, y = t.frame(k)
        out = math.acos(min(1.0, float(d @ c))) / float(t.edge(k, np.array(math.atan2(d @ y, d @ x))))
        q = d * w.rnd.uniform(82, 116)
        if out < 1.10 or not w.free(q, 2.5):
            continue
        w.put(w.rnd.choice(["fels_1", "fels_2"]), q, looking(random_unit(w.rnd), random_unit(w.rnd)), "Brocken", w.rnd.uniform(0.5, 1.1), take=2.0, collider=True, slots=scherbe)
        n += 1
    w.reveal([0, 0, 0], 240, "ZEKIEP_SCHERBENHERZ_FOUND")
    DATA["fields"].append({"body": "Scherbenherz", "shape": "kugel", "gravity": 7, "a": 100, "b": 0, "reach": 330, "period": 40, "beat": 12, "low": 0.08})
    w.shot("lager_scherbenherz", (0, 0.0, 0.0), (20, -18, 8), (0, 0, 1))
    w.shot("messstation", (4, 0.0, 0.0), (18, 18, 6), (0, 0, 2))
    # the heart, seen through the widest crack: the direction farthest from all shard centres
    dirs = [random_unit(w.rnd) for _ in range(4000)]
    crack = min(dirs, key=lambda d: float((t.seeds @ d).max()))
    CAMERAS.append({"name": "ZEKIEP_HERZ", "body": w.name, "eye": (crack * 128).tolist(), "look": [0, 0, 0], "up": norm(np.cross(crack, dirs[0])).tolist(), "fov": 55})
    config(w, 100, 7, {"primaryBody": "SUN", "semiMajorAxis": 4000, "inclination": -14, "longitudeOfAscendingNode": 150, "trueAnomaly": 310}, (255, 110, 80), {
        "Atmosphere": {"size": 160, "useAtmosphereShader": False},
        "AmbientLights": ambient(130, 0.7, (255, 170, 140)),
        "ParticleFields": [{"type": "embers", "rename": "ZEKIEP_Funken"}],
    }, scale=0.9)


# ------------------------------------------------------------------------------------------ Scheuling
def scheuling():
    t = et.Scheuling()
    w = World("SCHEULING", "Scheuling", round_ground(t), 8)
    w.camp("lager", 1, 180)
    p, u = w.ground(UP)
    top = UP * (float(p[1]) + 0.2)
    w.put("nadelkrone", top, np.eye(3), "Nadelkrone", collider=True, take=5)
    w.light(top + UP * 3.1, (0.72, 0.95, 1.0), 40, 1.5, "Nadellicht")
    w.note("Quarz_Nadel", top + np.array([0, 2.0, 0]), 1.2)
    w.reveal(top + UP * 2, 5.5, "ZEKIEP_NADEL_FOUND", "ZEKIEP_NADEL_RUMOR")
    w.nh("entryLocation", top + UP * 5, id="ZEKIEP_NADEL")
    # the walkway from the edge of the moat to the needle, a slight zigzag, rising
    a = np.asarray(w.ground("steg")[0])
    path_len = math.acos(norm(a)[1])
    kinds = "ddhhdhdhhdhd"
    lon0 = math.atan2(a[2], a[0])
    first, last = path_len - 5.5 / 95, 7.6 / 105
    for i, kind in enumerate(kinds):
        f = i / (len(kinds) - 1)
        polar = first * (1 - f) + last * f
        side = (2.2 if i % 2 else -2.2) * math.sin(math.pi * f) / 95 / max(0.08, math.sin(polar))
        d = np.array([math.sin(polar) * math.cos(lon0 + side), math.cos(polar), math.sin(polar) * math.sin(lon0 + side)])
        r = np.linalg.norm(a) * (1 - f) + (top[1] + 0.1) * f + 0.15
        w.put("steg_dunkel" if kind == "d" else "steg_hell", d * r, stand(d, 51 * i), f"Steg_{i}", role="steg_dunkel" if kind == "d" else "steg_hell", collider=True, take=2.8)
        w.put("stegmarke", d * (r + 0.55), stand(d), f"Stegmarke_{i}", spin=30.0, slots={"Marke": "StegdunkelLicht" if kind == "d" else "SteghellLicht"})
    dark = {"Fels": "FelsDunkel", "Kristall": "KristallLila", "KristallLicht": "KristallLichtLila"}
    rim = lambda p, u: math.acos(min(1, p[1] / np.linalg.norm(p))) * 94 > 66  # noqa: E731
    w.scatter(anywhere(w), ["felsnadel", "fels_3", "fels_1", "fels_2"], 70, 1.0, 0.5, (0.7, 1.5), rim, slots=dark)
    w.scatter(anywhere(w), ["kristall_1", "kristall_3"], 24, 1.0, 0.6, (0.8, 1.6), slots=dark, detail=False)
    w.scatter(anywhere(w), ["scheublume"], 110, 0.9, 0.4, (0.8, 1.6), collider=False, role="scheu")
    w.scatter(anywhere(w), ["leuchtpilz"], 60, 0.9, 0.4, (0.7, 1.3), collider=False, role="scheu", slots=among(w, None, {"Leuchthut": "LeuchthutLila"}))
    w.scatter(anywhere(w), ["farn", "gras_1"], 90, 0.9, 0.1, small=True, slots={"Laub": "Dunkelblatt", "Gras": "Dunkelblatt"})
    for k in range(5):   # a faint shine in the moat
        d = direction(66 - 4 * (k % 2), 72 * k + 30)
        q, u = w.ground(d)
        w.light(q + u * 5, (0.25, 0.6, 0.8), 26, 0.9, "Grabenlicht")
    w.reveal([0, 0, 0], 200, "ZEKIEP_SCHEULING_FOUND")
    w.shot("ZEKIEP_NADEL", "steg", (-24, -4, 26), (0, 40, 5), 68)
    w.shot("lager_scheuling", "lager", (15, -13, 6), (0, 0, 1))
    config(w, 94, 6, {"primaryBody": "SUN", "semiMajorAxis": 33000, "inclination": 6, "longitudeOfAscendingNode": 20, "trueAnomaly": 280}, (120, 110, 200), {
        "HeightMap": {**t.module(), "emissionColor": color(255, 255, 255)},
        "Atmosphere": {"size": 150, "useAtmosphereShader": False, "fogTint": color(40, 36, 76, 170), "fogSize": 140, "fogDensity": 0.35},
        "AmbientLights": ambient(110, 0.35, (150, 140, 230)),
        "ParticleFields": [{"type": "fireflies", "rename": "ZEKIEP_Gluehwuermchen"}],
    }, scale=0.7)


# ------------------------------------------------------------------------------------------ Sausewind
WINDS = ((0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (0, 7), (2, 8), (4, 9))


def sausewind():
    t = et.Sausewind()
    w = World("SAUSEWIND", "Sausewind", lambda s, e=0.0, n=0.0: t.at(s[0], s[1] + e, s[2] + n), 9)
    w.camp((0, 0.0, 0.0), 2, 200)
    # the weather station on the highest island
    p, m, _ = w.on((6, 0.0, 0.0), 4, 2, "huette", 20, name="Windwarte", collider=True, take=7, sink=3)
    w.light(p + m @ np.array([0, 2.9, 0]), (1.0, 0.8, 0.5), 10, 1.1, "Huettenlicht")
    w.note("Quarz_Wetterbuch", p + m @ np.array([1.35, 2.5, 0.4]))
    w.reveal(p, 24, "ZEKIEP_WARTE_FOUND", "ZEKIEP_WARTE_RUMOR")
    w.nh("entryLocation", p + norm(p) * 5, id="ZEKIEP_WARTE")
    q, mm, _ = w.on((6, 0.0, 0.0), -13, -7, "windrad", 130, name="Windrad", collider=True, take=3, sink=1.7)
    # the wheel turns around its own up axis: that one points out of the tower's head
    hub = q + mm @ np.array([0, 9.25, 0.85])
    w.put("windrad_fluegel", hub, np.stack([mm[:, 0], mm[:, 2], -mm[:, 1]], -1), "Windradfluegel", spin=70.0)
    for k in range(1, 6):
        lim = t.ISLANDS[k][3]
        w.on((k, 0.0, 0.0), 0.35 * lim, -0.35 * lim, "wimpel", w.rnd.uniform(0, 360), collider=True, take=1)
    # updrafts from island to island
    for a, b in WINDS:
        (oa, xa, ua, fa), (ob, xb, ub, fb) = t.frame(a), t.frame(b)
        way = ob - oa
        ea, na = way @ xa, way @ fa
        s = math.hypot(ea, na)
        la = float(t.edge(a, np.array(math.atan2(na, ea))))
        start = w.ground((a, ea / s * la * 0.72, na / s * la * 0.72))[0] + ua * 0.5
        eb, nb = -way @ xb, -way @ fb
        s = math.hypot(eb, nb)
        lb = float(t.edge(b, np.array(math.atan2(nb, eb))))
        rim = ob + (xb * eb + fb * nb) / s * (lb + 4.0)
        goal = rim + ub * 9.0
        DATA["winds"].append({"body": "Sausewind", "from": vec(start), "to": vec(goal), "radius": 5.5, "speed": 17})
        w.take(start, 5)
        d = goal - start
        L = float(np.linalg.norm(d))
        for k in range(max(1, round(L / 10))):
            w.put("wirbel", start + d * (k / max(1, round(L / 10))) - d / L * 0.5, looking(d / L, UP + 0.01), f"Wirbel_{a}_{b}_{k}", spin=-140.0 - 15 * (k % 3))

    def spots(which=None):
        def one():
            k = w.rnd.choice(which or range(len(t.ISLANDS)))
            a = w.rnd.uniform(0, math.tau)
            r = float(t.edge(k, np.array(a))) * 0.86 * math.sqrt(w.rnd.random())
            return k, r * math.cos(a), r * math.sin(a)
        return one
    w.scatter(spots(), ["tanne_1", "tanne_2", "laubbaum_2", "laubbaum_1"], 70, 0.6, 0.8, (0.6, 1.0), slots=among(w, None, {"Laub": "LaubRot"}))
    w.scatter(spots(), ["fels_1", "fels_2", "fels_3"], 45, 1.0, 0.4, (0.6, 1.2), slots={"Fels": "FelsHell"})
    w.scatter(spots(), ["gras_1", "gras_2", "farn", "blumen_1", "blumen_2"], 230, 1.0, 0.1, small=True)
    w.reveal([0, 0, 0], 480, "ZEKIEP_SAUSEWIND_FOUND")
    w.volume("destructionVolumes", [0, 0, 0], 150, deathType="crushed", rename="ZEKIEP_Tiefe")
    clouds()
    w.shot("ZEKIEP_WARTE", (6, 0.0, 0.0), (22, -16, 9), (-2, 0, 3))
    w.shot("lager_sausewind", (0, 0.0, 0.0), (-20, -20, 9), (6, 8, 3), 75)
    config(w, 225, 6, {"primaryBody": "SUN", "semiMajorAxis": 29000, "inclination": 14, "longitudeOfAscendingNode": 250, "trueAnomaly": 110}, (240, 200, 160), {
        "Atmosphere": {"size": 400, "atmosphereTint": color(240, 200, 170), "hasOxygen": True, "hasTrees": True, "fogTint": color(226, 176, 140, 200), "fogSize": 235, "fogDensity": 0.8,
                       "clouds": {"cloudsPrefab": "basic", "texturePath": "planets/assets/wolken.jpg", "outerCloudRadius": 225, "innerCloudRadius": 200, "tint": color(196, 132, 104),
                                  "hasLightning": True, "fluidType": "cloud", "rotationSpeed": 0.8}},
        "AmbientLights": ambient(330, 0.8, (245, 225, 210), 240),
        "ParticleFields": [{"type": "leaves", "rename": "ZEKIEP_Blaetter"}],
    }, base={"soiOverride": 1100}, scale=1.7)


def clouds():
    """Bands of cloud with eddies."""
    n = et.Noise(121)
    W = 2048
    LON, LAT = np.meshgrid((np.arange(W) + 0.5) / W * math.tau, (W // 2 - np.arange(W // 2) - 0.5) / (W // 2) * math.pi - math.pi / 2)
    d = np.stack([np.cos(LAT) * np.cos(LON), np.sin(LAT), np.cos(LAT) * np.sin(LON)], -1)
    warp = 0.10 * n.fbm(d * [1, 2.5, 1], 5, 2.5) + 0.035 * n.fbm(d, 4, 9.0)
    lat = d[..., 1] + warp
    band = 0.5 + 0.32 * np.sin(lat * 21) + 0.18 * np.sin(lat * 47 + 1.3) + 0.35 * n.fbm(d * [0.5, 5, 0.5] + warp[..., None] * 3, 5, 3.0)
    col = sb.ramp(band, [(0, (150, 84, 70)), (0.35, (206, 140, 104)), (0.6, (236, 196, 156)), (0.85, (250, 232, 206)), (1, (222, 214, 214))])
    eye = np.arccos(np.clip(d @ direction(-18, 140), -1, 1)) * 8
    swirl = np.exp(-(eye * 1.3) ** 2)
    col = et.mix(col, (176, 70, 58), swirl * (0.75 + 0.25 * np.sin(eye * 14)))
    et.save(col, "planets/assets/wolken.jpg", 92)


# ------------------------------------------------------------------------------------------ Klingstein
def klingstein():
    t = et.Klingstein()
    w = World("KLINGSTEIN", "Klingstein", round_ground(t), 10)
    w.camp("lager", 1, 0)
    p, m, _ = w.on("platz", 0, 0, "domsockel", name="Domsockel", collider=True, take=9, up=0.1)
    at = lambda x, y, z: p + m @ np.array([x, y, z])  # noqa: E731
    n = 7
    for k in range(n):
        y = 360 * k / n
        r = yaw_matrix(y)
        w.put("domblatt", p + m @ (r @ np.array([0, 0.1, 6.2])), m @ r, f"Domblatt_{k}", role="domblatt", collider=True)
    w.put("spieluhr", at(0, 0.1, 0), m, "Spieluhr", 0.8, role="spieluhr", collider=True)
    w.light(at(0, 5.5, 0), (0.62, 0.9, 1.0), 14, 1.2, "Spieluhrlicht")
    w.computer("Klingstein_Domrechner", at(0, 0.12, 3.6), m)
    w.nh("entryLocation", at(0, 10, 0), id="ZEKIEP_DOM")
    colours = [{"Kristall": f"Bunt{k}"} for k in (4, 2, 3, 1)] + [{"Kristall": "KristallLila"}]
    for k in range(5):
        a = math.tau * k / 5
        e, nn = 17.5 * math.cos(a), 17.5 * math.sin(a)
        q, mm, _ = w.on("platz", e, nn, "glockenbogen", face=(0, 0), name=f"Glockenbogen_{k}", collider=True, take=4.5, up=0.05)
        w.put("glocke", q + mm @ np.array([0, 7.4, 0]), mm, f"Glocke_{k}", role="glocke", index=k, slots=colours[k], triggerHeight=-6.6, triggerRadius=1.7)
    DATA["bells"] = {"body": "Klingstein", "melody": [0, 2, 1, 4, 3], "tones": [440.0, 493.88, 587.33, 659.26, 783.99], "openFact": "ZEKIEP_DOM_OFFEN", "solvedFact": "ZEKIEP_DOM_OFFEN"}
    pick = among(w, None, {"Kristall": "KristallLila", "KristallLicht": "KristallLichtLila"}, {"Kristall": "KristallEis"})
    dom = p
    far = lambda p, u: np.linalg.norm(p - dom) > 27  # noqa: E731
    w.scatter(anywhere(w), ["kristall_2", "kristall_1"], 75, 1.1, 0.4, (0.7, 1.9), far, slots=pick, detail=False)
    w.scatter(anywhere(w), ["kristall_3", "splitter"], 80, 1.1, 0.2, (0.8, 1.8), far, slots=among(w, None, {"Bunt": "KristallLila"}))
    w.scatter(anywhere(w), ["fels_1", "felsnadel"], 20, 1.0, 0.4, ok=far, slots={"Fels": "Kristall"})
    w.reveal([0, 0, 0], 180, "ZEKIEP_KLINGSTEIN_FOUND")
    w.shot("ZEKIEP_DOM", "platz", (27, 20, 13), (0, 0, 3))
    w.shot("lager_klingstein", "lager", (-9, 8, 6), (0, 0, 1))
    config(w, 74, 6, {"primaryBody": "SUN", "semiMajorAxis": 22400, "inclination": 78, "longitudeOfAscendingNode": 130, "trueAnomaly": 80}, (150, 200, 255), {
        "HeightMap": {**t.module(), "emissionColor": color(200, 200, 200)},
        "Atmosphere": {"size": 130, "useAtmosphereShader": False, "fogTint": color(130, 160, 220, 80), "fogSize": 115, "fogDensity": 0.12},
        "AmbientLights": ambient(95, 0.8, (190, 210, 255)),
        "ParticleFields": [{"type": "crystalMotes", "rename": "ZEKIEP_Kristallstaub"}],
    }, scale=0.6)


# ------------------------------------------------------------------------------------------ Winzling
def orrery_arm(i):
    """Same as uhr_arm() in tools/extraplanets_models.py, in the model's Unity coordinates."""
    a = i * 2.3999632
    r = 1.05 + 0.2 * i
    return np.array([-math.cos(a) * r, 1.45 + 0.13 * ((i * 3) % 5), -math.sin(a) * r])


def winzling():
    t = et.Winzling()
    w = World("WINZLING", "Winzling", round_ground(t), 11)
    p, m, _ = w.on("haus", 0, 0, "winzhaus", face=(5.3, -2.7), name="Quarz_Haus", collider=True, take=2.9)
    w.light(p + m @ np.array([0, 2.1, 0]), (1.0, 0.8, 0.5), 7, 1.1, "Stubenlicht")
    w.note("Quarz_Weltenliste", p + m @ np.array([1.35, 1.35, 0.4]))
    w.reveal([0, 0, 0], 40, "ZEKIEP_WINZLING_FOUND")
    w.nh("entryLocation", p + m @ np.array([0, 2, 0]), id="ZEKIEP_LISTE")
    q, mm, _ = w.on("uhr", 0, 0, "planetenuhr", name="Planetenuhr", collider=True, take=3.6)
    for i, key in enumerate(tx.ROUTE):
        ball, land = GLOBES[key]
        w.put("globus", q + mm @ orrery_arm(i), mm, "Globus_" + tx.WORLDS[key], role="globus", index=i, slots={"Globus": ball, "GlobusLand": land})
    w.put("uhrstein", q + mm @ np.array([0, 2.35, 0]), mm, "Uhrstein", role="uhrstein")
    w.reveal(q, 6, "ZEKIEP_UHR_FOUND", "ZEKIEP_UHR_RUMOR")
    w.nh("entryLocation", q + norm(q) * 2, id="ZEKIEP_UHR")
    DATA["setsConditions"] = ["ZEKIEP_DOM_OFFEN", "ZEKIEP_UHR_FERTIG"]   # what the DLL reveals (tools/nh_validate.py)
    DATA["orrery"] = {"body": "Winzling", "facts": [f"ZEKIEP_{k}_FOUND" for k in tx.ROUTE], "doneFact": "ZEKIEP_UHR_FERTIG"}
    f, u = w.ground("feuer")
    w.nh("campfires", f - u * 0.05, stand(u), initialState="lit", rename="ZEKIEP_Lagerfeuer")
    w.take(f, 1.6)
    b, _, _ = w.on(direction(38, 170), 0, 0, "funkmast", name="Funkmast", collider=True, take=1.3, sink=0.6)
    w.beacon(b + norm(b) * 4.4)
    w.on(direction(-20, 40), 0, 0, "laubbaum_3", 50, name="Hausbaum", scale=0.95, collider=True, take=1.4)
    w.on(direction(-28, 118), 0, 0, "laubbaum_3", 200, name="Apfelbaum", scale=0.75, collider=True, take=1.2, slots={"Laub": "LaubRot"})
    w.on(direction(30, 330), 0, 0, "teleskop", 0, name="Teleskop", collider=True, take=0.7)
    w.put("teich", direction(-5, 250) * 11.83, stand(direction(-5, 250)), "Teich", 2.35)
    w.take(direction(-5, 250) * 11.8, 2.3)
    for k in range(3):   # a fence around the pond, bent with the ground
        c, r = direction(-5, 250), 3.2
        east = norm(np.cross(c, UP))
        a = math.tau * (k * 0.17 + 0.05)
        d = norm(c * 12 + east * r * math.cos(a) + np.cross(east, c) * r * math.sin(a))
        g, u = w.ground(d)
        w.put("zaun", g - u * 0.05, looking(u, g - c * 12), f"Zaun_{k}", 0.45, collider=True, take=1.0)
    w.scatter(anywhere(w), ["fels_2"], 7, 1.0, 0.2, (0.35, 0.7))
    w.scatter(anywhere(w), ["gras_1", "blumen_1", "blumen_2", "farn"], 70, 1.0, 0.05, (0.5, 0.9), small=True, detail=False)
    w.shot("ZEKIEP_LISTE", "haus", (10.2, 0.2, 6), (0, 0, 1))
    w.shot("ZEKIEP_UHR", "uhr", (5, 5, 3.4), (0, 0, 1.2))
    config(w, 12.3, 7, {"primaryBody": "BRITTLE_HOLLOW", "isMoon": True, "semiMajorAxis": 1280, "inclination": -20, "longitudeOfAscendingNode": 90, "trueAnomaly": 30}, (190, 230, 130), {
        "HeightMap": {**t.module(), "resolution": 100},
        "Atmosphere": {"size": 30, "atmosphereTint": color(160, 205, 235), "hasOxygen": True, "hasTrees": True},
        "AmbientLights": ambient(16, 0.9, (225, 225, 210)),
    }, base={"soiOverride": 120}, scale=0.35)


# ============================================================================================ system
CARDS = {   # ship log: the list in the middle, the worlds in the order of Quarz's route around it
    "ZEKIEP_LISTE": (0, 0), "ZEKIEP_UHR": (0, -330),
    "ZEKIEP_ZUENDLER": (-1200, 420), "ZEKIEP_ATEMSEE": (-600, 420), "ZEKIEP_KRINGEL": (0, 420), "ZEKIEP_KLINGSTEIN": (600, 420), "ZEKIEP_KANTSTEIN": (1200, 420),
    "ZEKIEP_SCHEULING": (1200, -420), "ZEKIEP_SAUSEWIND": (600, -420), "ZEKIEP_KEHRSEITE": (0, -760), "ZEKIEP_HUEPFLING": (-600, -420), "ZEKIEP_SCHERBENHERZ": (-1200, -420),
    "ZEKIEP_ESSE": (-1500, 760), "ZEKIEP_VERSUNKEN": (-600, 780), "ZEKIEP_DOM": (600, 780), "ZEKIEP_STADT": (1550, 160), "ZEKIEP_NADEL": (1500, -760), "ZEKIEP_WARTE": (760, -780),
    "ZEKIEP_SONNE": (0, -1110), "ZEKIEP_RIESENPILZ": (-760, -780), "ZEKIEP_HERZ": (-1550, -160)}
OFFSET = (4600, -1400)   # below and right of the game's cards; the DLL moves the group further if something is there


def system():
    assert set(CARDS) == set(tx.all_entries()), set(CARDS) ^ set(tx.all_entries())
    write_json("systems/SolarSystem.json", {
        "$schema": NH + "star_system_schema.json",
        "curiosities": [{"id": "ZEKIEP_LISTE", "color": color(235, 150, 70), "highlightColor": color(255, 210, 140)}],
        "entryPositions": [{"id": k, "position": {"x": x + OFFSET[0], "y": y + OFFSET[1]}} for k, (x, y) in CARDS.items()],
    })


def beacon_sound():
    """Quarz's beacon: a tin whistle signal with a little echo, 6.4 s, loops."""
    rate, L = 22050, 6.4
    out = np.zeros(int(rate * L))

    def tone(start, f, dur, loud):
        n = int(rate * dur)
        x = np.arange(n) / rate
        env = np.minimum(1, x * 30) * np.exp(-x * 3.2)
        s = (np.sin(math.tau * f * x + 0.5 * np.sin(math.tau * 5.5 * x)) + 0.35 * np.sin(math.tau * 2 * f * x) + 0.12 * np.sin(math.tau * 3 * f * x)) * env * loud
        i = (int(start * rate) + np.arange(n)) % len(out)
        np.add.at(out, i, s)
    for start, f in ((0.0, 587.33), (0.35, 739.99), (0.7, 880.0), (1.4, 739.99), (2.1, 987.77), (3.2, 880.0), (3.9, 587.33)):
        for k in range(4):
            tone(start + 0.42 * k, f, 1.2, 0.5 * 0.38 ** k)
    out = out / np.abs(out).max() * 0.7
    path = os.path.join(MOD, BEACON)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes((out * 32767).astype("<i2").tobytes())


def manifests():
    write_json("manifest.json", {
        "$schema": "https://raw.githubusercontent.com/ow-mods/owml/master/schemas/manifest_schema.json",
        "filename": "ZekiExtraPlanets.dll", "author": "Zeki", "name": "Extra Planets", "uniqueName": "Zeki.ExtraPlanets", "version": VERSION, "owmlVersion": "2.15.5",
        "dependencies": ["xen.NewHorizons"]})
    write_json("default-config.json", {"$schema": "https://raw.githubusercontent.com/ow-mods/owml/master/schemas/config_schema.json", "enabled": True, "settings": {}})
    write_json("addon-manifest.json", {
        "$schema": NH + "addon_manifest_schema.json", "credits": ["Zeki"],
        "popupMessage": "Extra Planets: Elf neue Welten sind im Sonnensystem verteilt. Mit dem Signalskop hörst du auf der Frequenz „Quarz' Funkbaken“, wo sie sind."})


# ============================================================================================ checks
VANILLA = {   # body -> orbit around its primary, radius that must stay clear
    "Sanduhrzwillinge": ({"semiMajorAxis": 5000}, 700), "TIMBER_HEARTH": ({"semiMajorAxis": 8593}, 254), "BRITTLE_HOLLOW": ({"semiMajorAxis": 11690}, 300),
    "GIANTS_DEEP": ({"semiMajorAxis": 16458}, 900), "Dark Bramble": ({"semiMajorAxis": 20000}, 900), "ISAE": ({"semiMajorAxis": 6400, "inclination": 62}, 500), "Treibsamen": ({"semiMajorAxis": 18000, "inclination": 4}, 300)}
MOONS = {"Attlerock": ("TIMBER_HEARTH", 900, 80), "Schleiersignal": ("TIMBER_HEARTH", 2100, 72), "Hollow's Lantern": ("BRITTLE_HOLLOW", 1000, 100), "Orbitalkanone": ("GIANTS_DEEP", 1200, 200)}
# From Zeki's other mods: their own spot must stay free, but a planet's whole neighbourhood is not kept clear of them.
# There the paths come close at two points at most, and both would have to be there in the same moment.
OTHER_MODS = {"Schleiersignal", "Treibsamen", "ISAE"}


def shells():
    """Nobody meets: moons around the same planet and planets around the sun keep apart on every possible phase
    (distance of the orbit radii, or of the inclined circles where the radii are close)."""
    def circle(o, n=720):
        a = np.linspace(0, math.tau, n, endpoint=False)
        i, node = math.radians(o.get("inclination", 0)), math.radians(o.get("longitudeOfAscendingNode", 0))
        p = np.stack([np.cos(a), np.sin(a) * math.sin(i), np.sin(a) * math.cos(i)], -1) * o["semiMajorAxis"]
        c, s = math.cos(node), math.sin(node)
        return p @ np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])
    sun, moons = {k: v for k, v in VANILLA.items()}, {k: v for k, v in MOONS.items()}
    reach = {"Kringel": 170, "Kantstein": 130, "Kehrseite": 140, "Sausewind": 400, "Scherbenherz": 130}
    for name, cfg in CONFIGS.items():
        o, r = cfg["Orbit"], reach.get(name, cfg["Base"]["surfaceSize"] * 1.3)
        if o["primaryBody"] == "SUN":
            sun[name] = (o, r)
        else:
            moons[name] = (o["primaryBody"], o["semiMajorAxis"], r)
    worst = []
    # a planet takes its moons along
    span = {k: max([r] + [a + mr for n, (p, a, mr) in moons.items() if p == k and n not in OTHER_MODS]) for k, (o, r) in sun.items()}
    names = list(sun)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if a in VANILLA and b in VANILLA:
                continue
            A, B = circle(sun[a][0]), circle(sun[b][0])
            wide = not {a, b} & OTHER_MODS
            d = min(float(np.linalg.norm(B - q, axis=1).min()) for q in A[::4]) - (span[a] if wide else sun[a][1]) - (span[b] if wide else sun[b][1])
            worst.append((d, a, b))
    for a, (pa, ra, sa) in moons.items():
        for b, (pb, rb, sb_) in moons.items():
            if a < b and pa == pb and not (a in MOONS and b in MOONS):
                worst.append((abs(ra - rb) - sa - sb_, a, b))
    worst.sort()
    print("engste Bahnen:", ", ".join(f"{a}/{b} {d:.0f} m" for d, a, b in worst[:8]))
    assert worst[0][0] > 90, worst[0]


def checks():
    for folder, _, files in os.walk(MOD):
        assert all(f.isascii() for f in files), (folder, [f for f in files if not f.isascii()])
    used = set()
    for path in glob.glob(os.path.join(MOD, "assets/models/*.obj")):
        used |= {ln.split()[1] for ln in open(path, encoding="utf-8") if ln.startswith("usemtl")}
    for path in glob.glob(os.path.join(MOD, "assets/models/*.netz")):
        used |= set(et.read_net(os.path.basename(path)[:-5])[3])
    for q in DATA["props"]:
        used |= set((q.get("slots") or {}).values())
        assert os.path.exists(os.path.join(MOD, "assets/models", q["model"] + (".netz" if q["model"].startswith("welt_") else ".obj"))), q["model"]
    assert used <= set(MATERIALS), f"Materialien fehlen: {used - set(MATERIALS)}"
    for name, m in MATERIALS.items():
        assert not m.get("texture") or os.path.exists(os.path.join(MOD, m["texture"])), name
    told = set()
    for path in glob.glob(os.path.join(MOD, "planets/**/*.*"), recursive=True):
        if path.endswith((".json", ".xml")) and "shiplogs" not in path:
            told |= set(re.findall(r"ZEKIEP_[A-Z0-9]+(?:_[A-Z0-9]+)+", open(path, encoding="utf-8").read()))
    told |= {DATA["bells"]["solvedFact"], DATA["orrery"]["doneFact"]}
    lost = tx.all_facts() - told
    assert not lost, f"nie enthüllt: {lost}"
    spots = {e["id"] for c in CONFIGS.values() for e in c["Props"].get("entryLocation", [])}
    assert spots == set(tx.all_entries()), spots ^ set(tx.all_entries())
    # rotations: the Euler angles for New Horizons and the quaternions for the DLL describe the same turn
    rnd = random.Random(5)
    for _ in range(200):
        m = looking(random_unit(rnd), random_unit(rnd))
        x, y, z = (math.radians(a) for a in euler(m))
        rx = np.array([[1, 0, 0], [0, math.cos(x), -math.sin(x)], [0, math.sin(x), math.cos(x)]])
        rz = np.array([[math.cos(z), -math.sin(z), 0], [math.sin(z), math.cos(z), 0], [0, 0, 1]])
        assert np.allclose(yaw_matrix(math.degrees(y)) @ rx @ rz, m, atol=1e-6)
        a, b, c, d = quat(m).values()
        q = np.array([[1 - 2 * (b * b + c * c), 2 * (a * b - c * d), 2 * (a * c + b * d)], [2 * (a * b + c * d), 1 - 2 * (a * a + c * c), 2 * (b * c - a * d)], [2 * (a * c - b * d), 2 * (b * c + a * d), 1 - 2 * (a * a + b * b)]])
        assert np.allclose(q, m, atol=1e-3)


def terrain_props():
    for name, models in (("Kringel", ["kringel"]), ("Kantstein", ["kantstein_" + f for f in et.Kantstein.FACES]), ("Kehrseite", ["kehrseite_aussen", "kehrseite_innen"]),
                         ("Scherbenherz", [f"scherbe_{k}" for k in range(et.Scherbenherz.COUNT)])):
        for m in models:
            DATA["props"].append({"model": "welt_" + m, "name": "ZEKIEP_Boden_" + m, "body": name, "position": vec([0, 0, 0]), "rotation": quat(np.eye(3)), "collider": True})
    s = et.Sausewind()
    for k in range(len(s.ISLANDS)):
        o, x, u, f = s.frame(k)
        DATA["props"].append({"model": f"welt_insel_{k}", "name": f"ZEKIEP_Insel_{k}", "body": "Sausewind", "position": vec(o), "rotation": quat(np.stack([x, u, f], -1)), "collider": True})


def main():
    tx.write_all(MOD)
    terrain_props()
    for build in (zuendler, atemsee, kringel, kantstein, kehrseite, huepfling, scherbenherz, scheuling, sausewind, klingstein, winzling):
        before = len(DATA["props"])
        build()
        print(f"{build.__name__:14s} {len(DATA['props']) - before:4d} Modelle")
    system()
    beacon_sound()
    manifests()
    path = os.path.join(MOD, "assets/models/placements.json")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("{\n" + ",\n".join(f"{json.dumps(k)}: " + ("[\n" + ",\n".join(json.dumps(x, ensure_ascii=False) for x in v) + "\n]" if isinstance(v, list) else json.dumps(v, ensure_ascii=False)) for k, v in DATA.items()) + "\n}\n")
    checks()
    shells()
    if "--kameras" in sys.argv:
        with open(sys.argv[sys.argv.index("--kameras") + 1], "w", encoding="utf-8") as f:
            json.dump(CAMERAS, f)
    print(f"Extra Planets {VERSION}: {len(CONFIGS)} Welten, {len(DATA['props'])} Modelle, {len(DATA['lights'])} Lichter")


if __name__ == "__main__":
    main()
