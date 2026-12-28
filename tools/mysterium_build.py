# -*- coding: utf-8 -*-
"""
Build script for "Das Binäre Mysterium" (Zeki.BinaeresMysterium): the gas giant Schwermut and its twins Stumm and Zank.
Design: docs/superpowers/specs/2026-12-22-binaeres-mysterium-design.md

Order: tools/mysterium_terrain.py (ground), tools/mysterium_models.py (Blender), then this script, which stands everything
on the ground (assets/models/placements.json for the DLL) and writes the New Horizons configs, texts, ship log, sound and
manifests. Pictures come from tools/mysterium_vorschau.py.

Usage:  python tools/mysterium_build.py [path/to/Zeki.BinaeresMysterium] [--kameras cameras.json]
"""
import glob
import json
import math
import os
import re
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mysterium_terrain as mt  # noqa: E402  (first: it sets the mod folder)
import extraplanets_build as eb  # noqa: E402
import extraplanets_terrain as et  # noqa: E402
import mysterium_texts as tx  # noqa: E402
import schleier_build as sb  # noqa: E402
from extraplanets_build import World, ambient, euler, from_to, glow, looking, matt, quat, random_unit, round_ground, stand, yaw_matrix  # noqa: E402
import mysterium_gas as gas  # noqa: E402
import mysterium_klang as klang  # noqa: E402
import mysterium_krume as mk  # noqa: E402
import mysterium_sturm as whirl  # noqa: E402
import nomai_schrift  # noqa: E402
from nh_props import P  # noqa: E402
from schleier_build import NH, color, direction, norm, vec, write_json  # noqa: E402

MOD = sb.MOD = et.MOD
VERSION = "0.1.10"
eb.PREFIX = "ZEKIBM_"
FREQUENCY = "Klopfen"
KNOCK, WIND = "assets/audio/klopfen.wav", "assets/audio/sturm.wav"
CLOUD = gas.CLOUD                # radius of Schwermut's clouds
# four and a half times as far out as Dark Bramble, and still within the 100 km up to which the game can target a planet
SUN_DISTANCE, TWIN_ORBIT, TWIN_GAP = 90000, 15000, 1040
# where the splinters float: distance from the core, from the chain of buoys and which way (checks() keeps them clear of the tornadoes)
SPLINTERS = [(3900.0, 520.0, 160.0), (2200.0, 620.0, 305.0), (900.0, 520.0, 315.0)]
ANSWER = [3, 1, 4]                # plates of the third sister's answer, outermost station first
ZANK = [1, 0, 1, 1, 0, 0, 1, 0]
STUMM = [0, 0, 1, 0, 1, 0, 1, 1]

MATERIALS = {
    "NomaiHuelle": matt("nomai", nomai=0), "NomaiKupfer": matt("metall", (1.3, 0.78, 0.45), 0.5, 0.6, nomai=1), "NomaiLeuchten": glow(0.55, 0.85, 1.0),
    "Dunkelmetall": matt("metall", (0.32, 0.32, 0.36), 0.4, 0.5), "Glut": glow(1.0, 0.40, 0.10), "Herzlicht": glow(1.0, 0.46, 0.16), "Lava": glow(1.0, 0.42, 0.08),
    "Eisen": matt("eisen", gloss=0.55, metal=0.7), "EisenRost": matt("eisen", (1.05, 0.62, 0.42), 0.25, 0.4),
    "Stoff": matt("stoff"), "StoffGrau": matt("stoff", (0.62, 0.7, 0.85)), "Rinde": matt("rinde", (0.55, 0.52, 0.52)), "Holz": matt("holz"),
    "Zeichenlicht": glow(1.0, 0.82, 0.45), "Zeichendunkel": matt(None, (0.05, 0.05, 0.07), 0.3), "Plattenlicht": glow(0.10, 0.12, 0.16),
    "Asche": matt("asche", (0.74, 0.72, 0.72)), "AscheDunkel": matt("asche", (0.5, 0.48, 0.47)), "Fels": matt("fels"), "FelsHell": matt("fels_hell"), "Basalt": matt("basalt"), "Kohle": matt("basalt", (0.6, 0.55, 0.55)),
    "Krumenfels": matt("asche", (1.18, 1.04, 0.88), 0.06), "Bluete": matt("stoff", (1.5, 0.22, 0.26), 0.25), "Blattgruen": matt("stoff", (0.36, 0.62, 0.30), 0.2), "Glas": eb.glass(0.62, 0.82, 1.0, 0.13),
    # the Edelweiss: older than the crash, so white, silver and midnight blue instead of clay and copper
    "WeissKeramik": matt("keramik", (0.96, 0.98, 1.0), 0.45), "Silber": matt("silber", gloss=0.55, metal=0.55), "Nachtblau": matt("emaille", (1.15, 1.2, 1.3), 0.6), "Bordspant": matt("silber", (0.74, 0.79, 0.86), 0.3, 0.1),
    "WeissKeramikAlt": matt("keramik", (0.80, 0.84, 0.89), 0.3), "NachtblauAlt": matt("emaille", (0.95, 1.1, 1.25), 0.35), "Bordboden": matt("bordwand", (0.95, 1.0, 1.06), 0.3, 0.05),
    "Bordwand": matt("bordwand", (1.15, 1.2, 1.26), 0.25, 0.05), "Bordlicht": glow(0.42, 0.98, 0.92), "Bordglas": eb.glass(0.45, 0.75, 0.85, 0.10),
}
AGED = ("Bruch", "Alt", "Patina", "Tot")     # Zeki.Gemeinsam/Alterung.cs makes these out of the slot in front of them
DATA = {"materials": MATERIALS, "props": [], "lights": [], "signalBody": "Schwermut", "setsConditions": ["ZEKIBM_LABOR_GELOEST", "ZEKIBM_RINGE_FOUND", "ZEKIBM_KERN_TORNADO", "ZEKIBM_TIEFKAMMER_STILLE", "ZEKIBM_HERZ_OFFEN", "ZEKIBM_HERZ_STILLE", "ZEKIBM_HERZ_ZEICHEN", "ZEKIBM_EDELWEISS_WACH"]}
eb.DATA = DATA
CONFIGS = {}


def extent(model, sizes={}):  # noqa: B006
    """(radius around the up axis at the foot, height)"""
    if model not in sizes:
        v = et.read_net(model)[0]
        low = v[v[:, 1] < 1.2]
        sizes[model] = (float(np.hypot(low[:, 0], low[:, 2]).max()) if len(low) else 0.5, float(v[:, 1].max()))
    return sizes[model]


eb.extent = extent


class Place(World):
    """World with Nomai texts, buildings and the points inside them (given in the models' Blender coordinates)."""
    fits = []

    def sound(self, name, radius, loud, priority=0, track="environment", layer=21):
        """A sound that fills a ball around the world; the one with the higher priority silences the other of its layer."""
        self.volume("audioVolumes", [0, 0, 0], radius, audio=f"assets/audio/{name}.ogg", track=track, volume=loud, loop=True, fadeSeconds=5, layer=layer, priority=priority, rename="ZEKIBM_" + name)

    def music(self, name, radius, loud, priority=0):
        self.sound(name, radius, loud, priority, "music", 22)

    def voice(self, name, p, audio, heard, known, fact):
        """A signal on the frequency of the knocking. Sisters.cs keeps their loops together."""
        self.nh("signals", p, name=name, frequency=FREQUENCY, audio=f"assets/audio/{audio}.ogg", sourceRadius=60, detectionRadius=heard, identificationRadius=known, volume=1.0, onlyAudibleToScope=True, reveals=fact, rename="ZEKIBM_Stimme_" + name)

    def building(self, spot, e, n, model, toward=None, r=None, up=0.12, yaw=0.0, **kw):
        """Stands a building with its door towards (e, n) of `toward`; notes how even the ground under it is."""
        r = r or extent(model)[0]
        p, u = self.ground(spot, e, n)
        around = [float((self.ground(spot, e + r * 0.85 * math.cos(a), n + r * 0.85 * math.sin(a))[0] - p) @ u) for a in np.linspace(0, math.tau, 12, endpoint=False)]
        Place.fits.append((model, self.name, min(around), max(around)))
        assert self.free(p, r * 0.8), (model, e, n, "steht in etwas anderem")
        m = looking(u, self.ground(spot, *toward)[0] - p) if toward is not None else stand(u, 0)
        m = m @ yaw_matrix(yaw)
        p = p + u * up
        self.put(model, p, m, collider=True, take=r, **kw)
        return p, m

    @staticmethod
    def inside(frame, x, y, z):
        """A point of the model, in Blender coordinates (front at -y)."""
        p, m = frame
        return p + m @ np.array([-x, z, -y])

    def text(self, kind, xml, p, m, **kw):
        if kind == "wall":      # every spiral gets its place, so that none runs over the frame
            path, field = os.path.join(MOD, f"planets/text/{xml}.xml"), nomai_schrift.SLATE
            kw["seed"], kw["arcInfo"] = nomai_schrift.arcs(path, field)
            nomai_schrift.check(path, kw["arcInfo"], field)
        self.nh("translatorText", p, None if kind == "wall" else m, type=kind, xmlFile=f"planets/text/{xml}.xml", rename="ZEKIBM_Text_" + xml, **kw)

    def reader(self, kind, xml, frame, at, toward):
        """A computer or recorder that faces a point of the room."""
        p, q = self.inside(frame, *at), self.inside(frame, *toward)
        self.text(kind, xml, p, looking(frame[1][:, 1], q - p))

    def wall(self, xml, p, m):
        """The writing wall with its text on the slate."""
        self.put("textwand", p, m, "Schriftwand_" + xml, collider=True, take=4.2)
        q = p + m @ np.array([0, nomai_schrift.SLATE_UP, 0.26])
        self.text("wall", xml, q, m, normal=vec(m[:, 2], 4))
        self.light(p + m @ np.array([0, 3.2, 3.0]), (0.62, 0.78, 1.0), 9, 0.8, "Schriftlicht")

    def sign(self, name, frame, fact):
        """The ship log picture of a world's sign, seen from right in front, and its reading for whoever stands there."""
        self.look(name, self.inside(frame, 0, -10.5, 4.6), self.inside(frame, 0, 0, 4.45), 58)
        self.reveal(self.inside(frame, 0, -3.5, 1.5), 6, fact)

    def look(self, name, eye, target, fov):
        """A camera for looking for mistakes, given in points."""
        eb.CAMERAS.append({"name": name, "body": self.name, "eye": list(map(float, eye)), "look": list(map(float, target)), "up": list(map(float, norm(eye))), "fov": fov})

    def vanilla(self, key, p, m, scale=1.0):
        self.nh("details", p, m, path=P[key], scale=scale, rename="ZEKIBM_" + key)


def spot_frame(w, spot, e, n, toward, up=0.0):
    p, u = w.ground(spot, e, n)
    return p + u * up, looking(u, w.ground(spot, *toward)[0] - p)


GATE_X = -6.19


def euler_matrix(axis, deg):
    """A turn around any axis"""
    a, (x, y, z) = math.radians(deg), norm(np.asarray(axis, float))
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + math.sin(a) * k + (1 - math.cos(a)) * k @ k


def orbit_place(r, inclination, node, anomaly):
    """Where New Horizons puts a body at the start (OrbitalParameters.FromTrueAnomaly, a circle)"""
    f, turn = math.radians(anomaly), euler_matrix(UP, node)
    return r * euler_matrix(turn @ np.array([-1.0, 0, 0]), inclination) @ turn @ np.array([math.cos(f), 0, math.sin(f)])


# ============================================================================================ Schwermut
def schwermut():
    t = mt.Kern()
    w = Place("SCHWERMUT", "Schwermut", round_ground(t), 1)
    # -- laboratory with the tide work; the door looks at the landing place
    lab = w.building("labor", 0, 0, "labor", (-8, 56), r=20, up=0.25)
    p, m = lab
    at = lambda x, y, z: w.inside(lab, x, y, z)     # noqa: E731
    w.put("werk", p, m, collider=True)
    w.put("hammer", at(0, 0, 2.2), m, role="hammer", collider=True)
    for k, (z, spin) in enumerate(((4.5, 9.0), (9.0, -13.0), (11.8, 21.0))):
        w.put(f"werkring_{k + 1}", at(0, 0, z), m, role="ring", spin=spin)
    for k in range(8):      # plate 1 left of the entrance, then clockwise like the signs
        a = math.radians(270 - 22.5 - 45 * k)
        q = np.array([9.0 * math.cos(a), 9.0 * math.sin(a)])
        w.put(f"platte_{k + 1}", at(*q, 0.0), looking(m[:, 1], at(*(q * 2), 0) - at(*q, 0)), role="platte", index=k, collider=True, triggerHeight=0.9, triggerRadius=1.25)
    w.put("schlagplatte", at(0, -11.6, 0), m, role="schlagplatte", collider=True, triggerHeight=0.8, triggerRadius=1.5)
    for a, r, z, reach, power, col in ((0, 0, 9.5, 30, 1.5, (1.0, 0.72, 0.45)), (270, 12, 5.5, 18, 1.1, (0.75, 0.85, 1.0)), (150, 11.5, 5.5, 18, 1.0, (0.75, 0.85, 1.0)), (30, 11.5, 5.5, 18, 1.0, (0.75, 0.85, 1.0)), (90, 12, 5.5, 18, 1.0, (1.0, 0.8, 0.55))):
        w.light(at(r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z), col, reach, power, "Laborlicht")
    c, s = math.cos(math.radians(150)), math.sin(math.radians(150))
    q = at(13.4 * c, 13.4 * s, 0)
    w.wall("Labor_Wand", q, looking(m[:, 1], at(0, 0, 0) - q))
    w.reader("computer", "Labor_Rechner", lab, (11.6 * -c, 11.6 * s, 0), (0, 0, 0))
    w.reader("recorder", "Labor_Linde", lab, (3.6, -12.4, 0), (0, -14, 0))
    w.reader("recorder", "Labor_Edelweiss", lab, (-3.6, -12.4, 0), (0, -14, 0))
    w.reader("computer", "Labor_Akelei", lab, (0, 12.2, 0), (0, 0, 0))
    for key, x, y in (("vase_thick", 2.6, 13.8), ("treepot", -14.2, 4.6), ("treepot", 14.2, 4.6), ("vase_thin", -2.6, 13.8), ("bench", 0, 14.4)):
        q = at(x, y, 0)
        w.vanilla(key, q, looking(m[:, 1], at(0, 0, 0) - q))
    # -- cannon and shuttle
    gun = spot_frame(w, "kanone", 0, 0, (-60, -4))
    w.take(gun[0], 14)

    def desk(turn, r=15.5):
        """A place on the cannon's rim whose front looks away from it: whoever stands there sees the cannon behind the desk."""
        e, n = r * math.cos(math.radians(turn)), r * math.sin(math.radians(turn))
        f = spot_frame(w, "kanone", e, n, (e * 2, n * 2), 0.05)
        assert f[1][:, 2] @ (f[0] - gun[0]) > 0.95 * r, turn
        return f
    q, k = desk(154), desk(206)
    w.nh("gravityCannons", gun[0] - gun[1][:, 1] * 0.3, gun[1], shuttleID="ZEKIBM_SHUTTLE", detailed=True, rename="ZEKIBM_Gravitationskanone",
         controls={"position": vec(q[0]), "rotation": vec(euler(q[1]), 2), "alignRadial": False},
         computer={"position": vec(k[0]), "rotation": vec(euler(k[1]), 2), "alignRadial": False})
    shuttle = spot_frame(w, "shuttle", 0, 0, (-4, -42), 0.1)
    assert np.linalg.norm(shuttle[0] - gun[0]) > 34, "das Shuttle steht im Rand der Kanone"
    w.take(shuttle[0], 8)
    w.nh("shuttles", shuttle[0], shuttle[1], id="ZEKIBM_SHUTTLE", rename="ZEKIBM_Shuttle")
    q = desk(247)
    w.text("computer", "Kanone_Flugbuch", *q)
    w.take(q[0], 1.5)
    # -- way from the landing place to the door, lamps, iron
    for e, n in ((-8, 56), (12, 44), (-16, 30), (4, 28), (30, 12), (36, -6), (44, 14), (50, -8)):
        q, u = w.ground("labor", e, n)
        if w.free(q, 0.6):
            w.on("labor", e, n, "nomailampe_2" if e in (-16, 36, 50) else "nomailampe", 20 * e, collider=True, take=0.8)
            w.light(q + u * 4.4, (0.62, 0.8, 1.0), 16, 0.9, "Weglampe")
    chamber(w)
    w.take(w.ground("landung")[0], 11)
    for s_, r_ in (("labor", 24), ("kanone", 18), ("shuttle", 9), ("herz", 31)):
        w.take(w.ground(s_)[0], r_)
    w.scatter(eb.anywhere(w), ["eisen_2"], 34, 1.0, 1.5, (0.8, 1.9), detail=False)
    w.scatter(eb.anywhere(w), ["eisen_1", "eisen_3"], 110, 1.1, 0.5, (0.5, 1.5), tilt=0.25)
    # -- buoys down through the gas, winding around the straight way to the landing place
    land, up = w.ground("landung")
    side = norm(np.cross(up, UPISH))
    other = np.cross(up, side)
    N, base = 34, np.linalg.norm(land)
    for k in range(N):      # the first one is the beacon above the clouds, the last one hangs 95 m over the landing place
        h = CLOUD - 120 - base - (CLOUD - 120 - base - 95) * ((k - 1) / (N - 2)) if k else CLOUD + 260 - base
        a = k * 0.55
        q = land + up * h + (side * math.cos(a) + other * math.sin(a)) * 24
        w.put("boje", q, stand(up, 40 * k), f"Lotsenboje_{k + 1}", scale=4.0 if k == 0 else 2.2, collider=True, spin=6.0)
        w.light(q + up * 6, (0.66, 0.84, 1.0), 170, 1.6, "Boje")
    first = land + up * (CLOUD + 260 - base)
    for k in range(3):
        splinter(w, k, up, side, other)
    w.reveal(first, 700, "ZEKIBM_SCHWERMUT_LOTSEN", "ZEKIBM_KERN_RUMOR")
    w.reveal([0, 0, 0], 14000, "ZEKIBM_SCHWERMUT_FOUND", "ZEKIBM_STURM_RUMOR", "ZEKIBM_RINGE_RUMOR")
    # -- the storm: its sound, its ship log, and where Distel measured the wind, right under the eye
    eye = whirl.AXIS
    w.reveal(eye * (CLOUD + 300), 3300, "ZEKIBM_STURM_FOUND")
    w.reveal(eye * 5200, 420, "ZEKIBM_STURM_AUGE", "ZEKIBM_KERN_RUMOR2")
    for r_, near, far, loud in ((CLOUD + 150, 500, 3600, 0.75), (4300, 350, 2600, 0.6), (1900, 200, 1500, 0.4)):
        w.nh("audioSources", eye * r_, audio=WIND, minDistance=near, maxDistance=far, volume=loud, track="environment", rename="ZEKIBM_Sturmklang")
    for k, tornado in enumerate(whirl.TORNADOES):
        near, far, loud = (30, 420, 0.8) if tornado["calm"] else (14, 230, 0.85)
        w.nh("audioSources", np.array(list(tornado["axis"].values())) * 135, audio=WIND, minDistance=near, maxDistance=far, volume=loud, track="environment", rename=f"ZEKIBM_Tornadoklang_{k}")
    mast = spot_frame(w, "auge", 0, 0, (30, 0))
    w.put("windmesser", *mast, collider=True, take=3.2)
    w.light(mast[0] + mast[1][:, 1] * 5.0, (0.62, 0.8, 1.0), 26, 1.2, "Windmesserlicht")
    w.text("recorder", "Auge_Distel", *spot_frame(w, "auge", 3.6, -1.2, (12, -4), 0.05))
    q, u = w.ground("auge", -4.6, 2.2)
    w.put("ringbrocken_2", q + u * 0.55, stand(u, 70), "Distels_Brocken", scale=0.62, collider=True, take=2.0)
    b = spot_frame(w, "auge", 4.6, 2.6, (0, 0))
    w.vanilla("bench", *b)
    for e, n in ((6.5, -4.5), (-2.5, -7.0)):
        q, u = w.ground("auge", e, n)
        w.on("auge", e, n, "nomailampe" if e > 0 else "nomailampe_2", 40 * e, collider=True, take=0.8)
        w.light(q + u * 4.4, (0.62, 0.8, 1.0), 16, 0.9, "Augenlampe")
    w.take(w.ground("auge")[0], 9)
    # -- what one hears: wind in all of the gas, a rumble above the iron, music from the rings down to the laboratory
    w.sound("gaswind", CLOUD + 800, 0.75)
    w.sound("kernwind", 650, 0.8, 1)
    w.music("musik_schwermut", 12500, 0.6)
    w.music("musik_kern", 420, 0.65, 1)
    w.voice("Windmesser", mast[0] + mast[1][:, 1] * 6, "stimme_windmesser", 14000, 90, "ZEKIBM_STURM_RUMOR2")
    w.reveal([0, 0, 0], 2500, "ZEKIBM_LABOR_RUMOR")
    w.reveal([0, 0, 0], 185, "ZEKIBM_KERN_FOUND")
    w.reveal(at(0, 0, 4), 18, "ZEKIBM_LABOR_FOUND")
    w.reveal(gun[0], 18, "ZEKIBM_KANONE_FOUND")
    w.nh("signals", at(0, 0, 4), name="Schwermut", frequency=FREQUENCY, audio=KNOCK, sourceRadius=220, detectionRadius=250000, identificationRadius=250000, volume=1.0,
         onlyAudibleToScope=True, reveals="ZEKIBM_SCHWERMUT_KLOPFEN", rename="ZEKIBM_Klopfen")
    for eid, q in (("SCHWERMUT", up * (CLOUD + 400)), ("KERN", land + up * 3), ("LABOR", at(0, -13, 2)), ("KANONE", shuttle[0] + up * 2), ("STURM", eye * (CLOUD + 900)), ("RINGE", whirl.point(0.55, 200.0))):
        w.nh("entryLocation", q, id="ZEKIBM_" + eid)
    DATA["heart"] = {"song": ANSWER, "tones": [220.0, 246.9, 277.2, 293.7, 329.6], "pullRadius": 64.0, "pull": 6.0, "openFact": "ZEKIBM_HERZ_OFFEN", "calmFact": "ZEKIBM_HERZ_STILLE", "signFact": "ZEKIBM_HERZ_ZEICHEN"}
    DATA["throttle"] = {"body": "Schwermut", "zank": ZANK, "stumm": STUMM, "tones": [220.0, 246.9, 277.2, 293.7, 329.6, 370.0, 440.0, 493.9], "solvedFact": "ZEKIBM_LABOR_GELOEST"}
    clouds()
    w.shot("ZEKIBM_LABOR", "labor", (-24, 52, 16), (0, 0, 9))
    w.shot("labor_werk", "labor", (-1.8, 12.6, 3.0), (1, -3, 5.0), 82)
    w.shot("labor_platten", "labor", (-9.5, 9.5, 8.5), (0, 1, 0.5), 82)
    w.shot("ZEKIBM_KANONE", "kanone", (-34, 4, 15), (4, 14, 2), 74)
    # only for the picture: the game's cannon and shuttle are not at hand here
    own, taken = len(DATA["props"]), len(w.taken)
    w.put("landeplatz", gun[0], gun[1], scale=0.45)
    w.put("boje", shuttle[0] + shuttle[1][:, 1] * 4.4, shuttle[1], scale=0.85)
    for a in range(4):
        x, z = math.cos(a * math.pi / 2 + 0.785), math.sin(a * math.pi / 2 + 0.785)
        w.put("spitze", gun[0] + gun[1] @ np.array([x * 6.4, 0, z * 6.4]), from_to(UP, norm(gun[1] @ np.array([-x * 0.12, 1, -z * 0.12]))), scale=0.5)
    eb.CAMERAS[-1]["props"] = DATA["props"][own:]
    del DATA["props"][own:]
    # the ship log pictures of storm and rings, taken from space (tools/mysterium_vorschau.py --gas)
    side = norm(np.cross(UP, eye))
    away = np.cross(eye, side)
    sun, ring = direction(0, -105), whirl.point(0.60, 260.0)
    for name, a, b, up_, fov in (("ZEKIBM_STURM", eye * 9900 + side * 1500 - away * 1300, eye * 7050 - side * 150, away, 62), ("ZEKIBM_RINGE", ring, ring * 0.55 + np.cross(whirl.NORMAL, ring) * 0.62, whirl.NORMAL, 66)):
        eb.CAMERAS.append({"name": name, "body": w.name, "eye": list(map(float, a)), "look": list(map(float, b)), "up": list(map(float, up_)), "fov": fov, "sun": list(map(float, sun))})
    w.shot("auge_unten", "auge", (-3, -14, 3.6), (0.5, 0, 3.2), 72)
    w.shot("ZEKIBM_KERN", "landung", (-70, 90, 70), (10, -40, -10), 60)
    w.look("innen_labor", at(-9, -9.5, 3), at(9, 7, 2.5), 90)
    w.look("innen_labor_tisch", at(5.5, 7.0, 3), at(-1.5, 14, 1.2), 90)
    config(w, 122, 13, {"primaryBody": "SUN", "semiMajorAxis": SUN_DISTANCE, "inclination": 4, "longitudeOfAscendingNode": 130, "trueAnomaly": 205}, (120, 122, 130), {
        "HeightMap": t.module(),
        # the shader's sky begins at "size": right on the clouds, not above them. NH multiplies the fog's tint in twice over a grey ramp, so it has to be light
        "Atmosphere": {"size": CLOUD, "atmosphereTint": color(150, 153, 170), "atmosphereSunIntensity": 1.0, "fogTint": color(178, 180, 192, 255), "fogSize": CLOUD, "fogDensity": 0.9,
                       "clouds": {"cloudsPrefab": "basic", "texturePath": "planets/assets/wolken.jpg", "outerCloudRadius": CLOUD, "innerCloudRadius": CLOUD - 260, "tint": color(58, 59, 66),
                                  "hasLightning": True, "fluidType": "cloud"},
                       "hasShockLayer": True, "minShockSpeed": 350, "maxShockSpeed": 900},
        # the DLL shows its own ring up close; this one is for the map's far view and for whoever is beyond 50 km
        "Rings": [{"innerRadius": whirl.RING["inner"], "outerRadius": whirl.RING["outer"], "inclination": 26, "longitudeOfAscendingNode": 82.5, "texture": "planets/assets/ringe_fern.png", "unlit": True, "rename": whirl.RING["farName"]}],
        "AmbientLights": [{"outerRadius": CLOUD * 2, "innerRadius": 200, "intensity": 0.6, "tint": color(120, 126, 150)}],
        "ParticleFields": [{"type": "fog", "rename": "ZEKIBM_Gas"}, {"type": "rockMotes", "rename": "ZEKIBM_Eisenstaub"}],
        "ReferenceFrame": {"bracketRadius": CLOUD * 1.1, "targetColliderRadius": CLOUD * 1.4, "maxTargetDistance": 200000, "targetWhenClose": True},
    }, base={"soiOverride": 18000}, scale=2.6, column=0)


def splinter(w, k, up, side, other):
    """One of the floating splinters with its listening station, and the buoys that lead there from the main chain."""
    r, off, turn = SPLINTERS[k]
    way = side * math.cos(math.radians(turn)) + other * math.sin(math.radians(turn))
    d = norm(up * math.sqrt(r * r - off * off) + way * off)
    p = d * r
    m = looking(d, up * r - p)            # its front looks back to the chain of buoys
    if "splitter" not in DATA:
        DATA["splitter"] = []
    DATA["splitter"].append(vec(p, 2))
    at = lambda x, y, z=0.0: p + m @ np.array([-x, z, -y])      # noqa: E731
    w.put(f"scherbe_{k + 1}", p, m, f"Splitter_{k + 1}", collider=True, role="scherbe")
    # station, its plate, the text in its house, the free place for the ship
    sx, sy = ((6.0, 5.0), (0.0, 8.0), (1.5, 6.5))[k]
    w.put(f"horchwarte_{k + 1}", at(sx, sy), m, f"Horchwarte_{k + 1}", collider=True)
    plate = ((-3.0, -4.6), (-4.2, -4.0), (0.6, -3.4))[k]
    w.put(f"platte_{ANSWER[k] + 1}", at(*plate), m, f"Horchplatte_{k + 1}", role="ton", index=ANSWER[k], collider=True, triggerHeight=0.9, triggerRadius=1.25)
    w.light(at(plate[0], plate[1], 3.2), (1.0, 0.78, 0.5), 12, 0.8, "Horchplattenlicht")
    house = ((sx, sy + 1.6), (sx, sy), (sx - 6.0, sy + 2.4))[k]
    if k == 1:
        w.text("computer", "Warte_Fenchel", at(house[0] - 0.4, house[1] + 2.6, 0.42), looking(d, at(*house) - at(house[0], house[1] + 3)))
    else:
        w.text("recorder", ("Warte_Enzian", "", "Warte_Holunder")[k], at(house[0] + (0.9 if k else 1.2), house[1] - (0.6 if k else 0.9), 0.42), looking(d, at(house[0], house[1] - 4) - at(*house)))
    w.light(at(house[0], house[1], 3.2), (1.0, 0.8, 0.55), 10, 1.1, "Wartenstube")
    w.light(at(sx, sy - 7.5, 4.5), (0.62, 0.8, 1.0), 20, 1.0, "Wartenlicht")
    for j, (x, y) in enumerate(((-13.5, -5.0), (5.5, -13.5), (-7.0, -16.0))):      # lamps around the landing place
        lamp = "nomailampe_2" if j == (k + 1) % 3 else "nomailampe"
        w.put(lamp, at(x, y, -0.35), m @ yaw_matrix(40 * j), "Splitterlampe", collider=True)
        if lamp == "nomailampe":
            w.light(at(x, y, 4.2), (0.62, 0.8, 1.0), 18, 1.0, "Splitterlicht")
    w.voice("Horchwarte " + ("Enzian", "Fenchel", "Holunder")[k], at(sx, sy, 8), f"stimme_warte_{k + 1}", 14000, 120, "ZEKIBM_WARTEN_RUMOR2")
    # the branch: buoys with a warm light, the last one beside the edge of the splinter
    start = up * r
    n = max(3, round((off - 60) / 125))
    for j in range(n):
        u = (60 + (off - 60 - 58) * j / (n - 1)) / off
        q = norm(start * (1 - u) + p * u) * (r + 14 + 8 * math.sin(j * 1.9))
        w.put("boje", q, stand(norm(q), 70 * j), f"Seitenboje_{k + 1}_{j + 1}", scale=1.5, collider=True, spin=-7.0)
        w.light(q + norm(q) * 5, (1.0, 0.72, 0.36), 110, 1.4, "Seitenbojenlicht")
    w.reveal(start, 150, "ZEKIBM_WARTEN_RUMOR2")
    w.reveal(p, 34, "ZEKIBM_WARTEN_FOUND")
    if k == 0:
        w.nh("entryLocation", at(-4, -9, 2), id="ZEKIBM_WARTEN")
    sun = direction(0, -105)
    for name, eye, look_, fov in ((f"warte{k + 1}", at(-19, -31, 12), at(4, 2, 4.5), 62), (f"warte{k + 1}_nah", at(-9, -13, 2.4), at(sx * 0.6, sy, 5), 82), (f"warte{k + 1}_innen", at(house[0] + 0.2, house[1] - 2.2, 2.2), at(house[0] - 0.2, house[1] + 2.5, 1.3), 95),
                                  (f"warte{k + 1}_unten", at(20, -52, -34), at(2, 0, -8), 70)):
        eb.CAMERAS.append({"name": "ZEKIBM_WARTEN" if name == "warte2" else name, "body": w.name, "eye": list(map(float, eye)), "look": list(map(float, look_)), "up": list(map(float, d)), "fov": fov, "sun": list(map(float, sun))})


def chamber(w):
    """The house in the scar on the far side of the core: five plates, the door, the heart."""
    house = w.building("herz", 0, 0, "herzkammer", (30, 12), r=12.5, up=0.3)
    p, m = house
    at = lambda x, y, z=0.0: w.inside(house, x, y, z)      # noqa: E731
    apo = 11.0 * math.cos(math.pi / 12) - 0.3
    w.put("herztor", at(0, -apo - 0.25), m, "Herztor", role="herztor", collider=True)
    w.put("herz", at(0, 0, 3.4), m, "Herz", role="herz", collider=False, triggerHeight=0.0, triggerRadius=4.4)
    # her sign at the back wall, once blind and once with open eyes (Heart.cs shows one of the two)
    sign = (at(0, 7.4, 0.0), looking(m[:, 1], at(0, -8) - at(0, 7.4)))
    for k, model in enumerate(("zeichen_dritte_zu", "zeichen_dritte")):
        w.put(model, *sign, f"Zeichen_Trost_{k}", role="schwesterzeichen", index=k, scale=0.72, collider=k == 0)
    w.light(at(0, 4.6, 5.2), (1.0, 0.85, 0.6), 9, 0.9, "Zeichenlampe")
    w.reader("recorder", "Herz_Akelei", house, (3.7, -3.9, 0.02), (0, -10, 0))
    for a in (30, 150, 210, 330):
        q = np.array([math.cos(math.radians(a)), math.sin(math.radians(a))]) * 9.2
        w.light(at(*q, 3.8), (0.62, 0.8, 1.0), 10, 0.8, "Kammerlampe")
    # the five plates in an arc before the door, the wall beside them. The ground is level out to 24 m
    s, middle = mt.Kern().sites["herz"], w.ground("herz")[0]

    def flat(x, y):
        q = at(x, y) - middle
        return w.ground("herz", q @ s.east, q @ s.north)
    for k in range(5):
        q, u = flat((-8.7, -4.9, 0.0, 4.9, 8.7)[k], -(22.6, 20.7, 16.7)[abs(k - 2)])      # around the end of the path
        away = q - at(0, 0)
        w.put(f"platte_{k + 1}", q + u * 0.04, looking(u, away), f"Schlossplatte_{k + 1}", role="schlossplatte", index=k, collider=True, triggerHeight=0.9, triggerRadius=1.25)
    q, u = flat(-13.2, -13.8)
    w.wall("Herz_Wand", q + u * 0.1, looking(u, at(-1, -21) - q))
    for x, y in ((11.8, -13.6), (9.5, -23.0), (-8.5, -22.5)):
        q, u = flat(x, y)
        lamp = "nomailampe_2" if 9 < x < 10 else "nomailampe"
        w.put(lamp, q, stand(u, 30 * x), "Narbenlampe", collider=True, take=0.9)
        if lamp == "nomailampe":
            w.light(q + u * 4.4, (0.62, 0.8, 1.0), 17, 1.0, "Narbenlicht")
    q, u = flat(0, -14.5)
    w.light(q + u * 5.5, (1.0, 0.62, 0.36), 20, 1.0, "Torlicht")
    w.reveal(p + m[:, 1] * 3, 40, "ZEKIBM_HERZ_FOUND")
    w.nh("entryLocation", at(0, -20, 2.5), id="ZEKIBM_HERZ")
    w.look("ZEKIBM_HERZ", at(-12, -33, 10), at(0.5, -6, 4.6), 66)
    w.look("herz_platten", at(4.0, -30, 6.0), at(-1, -14, 1.2), 75)
    w.look("herz_innen", at(-6.4, -7.2, 3.6), at(1.5, 3, 3.3), 92)
    w.look("herz_tuer", at(2.2, -19.0, 2.6), at(0, 0, 3.0), 72)


UP = np.array([0.0, 1, 0])
UPISH = np.array([0.31, 0.2, 0.93])


def clouds():
    """Bands of grey and black gas, wind sheared, with a dark eye and the great storm."""
    n = et.Noise(331)
    W = 4096
    LON, LAT = np.meshgrid((np.arange(W) + 0.5) / W * math.tau, (W // 2 - np.arange(W // 2) - 0.5) / (W // 2) * math.pi - math.pi / 2)
    d = np.stack([np.cos(LAT) * np.cos(LON), np.sin(LAT), np.cos(LAT) * np.sin(LON)], -1)
    et.save(whirl.paint(d, bands(n, whirl.unwind(d))), "planets/assets/wolken.jpg", 88)
    DATA["gas"] = gas.GAS
    gas.pictures(MOD, et.Noise(977))
    whirl.pictures(MOD, et.Noise(613), lambda q: bands(n, q))


def bands(n, d):
    """Colours of the clouds in these directions."""
    warp = 0.07 * n.fbm(d * [1, 2.8, 1], 5, 3.0) + 0.03 * n.fbm(d, 4, 11.0)
    eyes = []
    for lat, lon, size in ((41, 128, 9.0),):
        r = np.arccos(np.clip(d @ direction(lat, lon), -1, 1)) * size
        eyes.append(r)
        warp = warp + 0.10 * np.exp(-(r ** 2)) * np.sin(r * 5)
    lat = d[..., 1] + warp
    # broad and narrow bands without a beat, torn open by the wind
    ribbon = n.fbm(np.stack([lat * 5.5, lat * 0 + 0.37, lat * 0 + 0.11], -1), 5, 1.0)
    torn = n.fbm(d * [0.5, 7, 0.5] + warp[..., None] * 4, 7, 3.0)
    billow = n.fbm(d + 5 + warp[..., None], 6, 7.0)
    band = 0.40 + 1.05 * ribbon + 0.45 * torn + 0.38 * billow
    col = sb.ramp(band, [(0, (14, 14, 18)), (0.25, (38, 38, 44)), (0.5, (78, 78, 84)), (0.72, (124, 123, 126)), (1, (176, 173, 170))])
    for r in eyes:
        inner = np.exp(-(r * 1.5) ** 2)
        col = et.mix(col, (10, 10, 14), inner * (0.72 + 0.28 * np.sin(r * 16)))
        col = et.mix(col, (170, 168, 170), np.exp(-((r - 1.05) / 0.16) ** 2) * 0.35)
    return col


# ============================================================================================ Stumm
def stumm():
    t = mt.Stumm()
    w = Place("STUMM", "Stumm", round_ground(t), 2)
    city = "gassen"
    # -- deep chamber at the bottom of the shaft, its door towards the city
    deep = w.building("schacht", 1.7, -2.9, "tiefkammer", (-16, 28), r=14, up=0.9)
    w.reader("computer", "Tief_Rechner", deep, (-5.6, -3.4, 0), (0, 0, 0))
    w.reader("recorder", "Tief_Akelei", deep, (0, 3.6, 0), (0, -6, 0))
    for (x, y), look, key in (((2.4, 1.5), (0, 0), "skeleton"), ((-2.4, 1.5), (0, 0), "skeleton"), ((-6.6, 2.2), (0, 0), "skeleton"), ((1.0, 5.6), (0, 9), "skeleton_child"), ((-1.2, 5.8), (0, 9), "skeleton_child")):
        q = w.inside(deep, x, y, 0)
        w.vanilla(key, q, looking(deep[1][:, 1], w.inside(deep, *look, 0) - q))
    # the letters lie on the floor before the mural: a flat field of 5 x 3.4 m
    w.text("wall", "Tief_Wand", w.inside(deep, 0, -5.4, 0.07), deep[1], normal=vec(deep[1][:, 1], 4))
    for x, y, z, reach, power, col in ((0, 0, 4.5, 20, 1.3, (1.0, 0.8, 0.55)), (0, 7.0, 4.5, 11, 1.2, (0.65, 0.82, 1.0)), (0, -7, 3.5, 11, 0.9, (0.65, 0.82, 1.0))):
        w.light(w.inside(deep, x, y, z), col, reach, power, "Kammerlicht")
    # -- the lanes of the oldest streets around the well
    w.building(city, 0, 0, "brunnen", (0, -10), r=4.6)
    ring = lambda a, r: (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))     # noqa: E731
    houses = {}
    for a, r, model, name in ((-3, 26.5, "haus_4", None), (34, 26, "turmhaus_1", "Turmhaus_Kresse"), (70, 25.5, "haus_1", None), (105, 26, "turmhaus_2", None), (141, 22, "haus_3", None),
                              (211, 25, "turmhaus_3", "Turmhaus_Sued"), (250, 25.5, "schule", None)):
        e, n = ring(a, r)
        houses[name or model] = w.building(city, e, n, model, (0, 0), r=min(8.3, extent(model)[0]), name=name)
    q = houses["schule"]
    w.wall("Schule_Wand", *spot_frame(w, city, *ring(229, 13.5), (0, 0), 0.1))
    w.light(w.inside(q, 0, 0, 3.6), (1.0, 0.8, 0.55), 13, 1.1, "Schullicht")
    w.voice("Stumm", w.inside(q, 0, 0, 3), "stimme_stumm", 22000, 420, "ZEKIBM_STUMM_STIMME")
    w.sound("aschewind", 330, 0.7)
    w.music("musik_stumm", 420, 0.6)
    top = houses["Turmhaus_Kresse"]
    w.reader("recorder", "Turm_Kresse", top, (0.9, 0.6, 25.36), (0, -3, 25.36))
    w.light(w.inside(top, 0, 0, 27.6), (1.0, 0.8, 0.55), 9, 1.1, "Stubenlicht")
    for name, z in (("Turmhaus_Sued", 14.0), ("turmhaus_2", 23.6)):
        w.light(w.inside(houses[name], 0, 0, z), (1.0, 0.8, 0.55), 9, 1.0, "Stubenlicht")
    for name in ("haus_1", "haus_3", "haus_4"):
        w.light(w.inside(houses[name], 0, 0, 3.0), (1.0, 0.76, 0.5), 11, 1.0, "Hauslicht")
    # -- market on its terrace
    hall = w.building("markt", 0, 0, "markthalle", (40, -6), r=13.5, up=0.25)
    for x, y, z in ((0, 0, 5.0), (0, -8, 3.6)):
        w.light(w.inside(hall, x, y, z), (0.8, 0.86, 1.0), 16, 1.0, "Marktlicht")
    w.wall("Markt_Wand", w.inside(hall, 0, 2.2, 0.2), hall[1])
    # -- landing place on the rim: Zank's sign and those who waited beside it
    deck = w.building("landeplatz", 0, 0, "landeplatz", (0, -40), r=17, up=0.15)
    at = lambda x, y, z=0.4: w.inside(deck, x, y, z)     # noqa: E731
    q = at(-5.6, 7.0)
    zank_sign = (q, looking(deck[1][:, 1], at(1, -8) - q))
    w.put("zeichen_zank", *zank_sign, "Zeichen_Zank", collider=True)
    w.light(q + deck[1] @ np.array([0, 5, 6]), (1.0, 0.85, 0.6), 15, 1.1, "Zeichenlampe")
    q = at(6.2, 6.0)
    w.wall("Landeplatz_Wand", q, looking(deck[1][:, 1], at(-1, -8) - q))
    for x, y in ((0.4, 6.6), (2.0, 7.4)):
        q = at(x, y)
        w.vanilla("skeleton", q, looking(deck[1][:, 1], at(0, -10) - q))
    # -- city edges: spires on the combs, a house on the way out, lamps, rubble of Zank's stones, drifts
    for e, n, s in ((-46, -52, 1.0), (6, -76, 0.9), (44, 70, 1.1), (76, -8, 0.8), (-20, 78, 0.7)):
        w.on(city, e, n, "spitze_2" if e in (6, 76) else "spitze", 30 * e, scale=s, sink=3, collider=True, take=5, name="Turmspitze")
    w.on(city, 50, -2, "haus_2", 0, face=(0, 0), sink=6, collider=True, take=9)
    w.on(city, 57, 24, "haus_3", 0, face=(0, 0), sink=5, collider=True, take=8)
    for a, r in ((6, 12), (44, 14), (82, 13), (118, 14), (155, 14), (190, 13), (270, 14), (300, 15), (330, 14), (175, 24), (118, 34), (44, 35), (6, 35)):
        e, n = ring(a, r)
        q, u = w.ground(city, e, n)
        if w.free(q, 0.7):
            w.on(city, e, n, "nomailampe_2" if a % 3 == 1 else "nomailampe", 31 * a, collider=True, take=0.9)
            if a % 3 != 1:      # the snapped ones are dark
                w.light(q + u * 4.4, (0.62, 0.8, 1.0), 14, 0.9, "Strassenlampe")
    for key, e, n in (("vase_thick", 7, 6), ("vase_thin", 8, 5), ("bench", -7, 5), ("bench", 6, -7), ("treepot", -9, -4), ("vase_broken", 9, -3), ("staff", -6, 8)):
        q, u = w.ground(city, e, n)
        w.vanilla(key, q - u * 0.04, looking(u, w.ground(city, 0, 0)[0] - q))
    middle = w.ground(city)[0]

    def near(radius):
        def one():
            a, r = w.rnd.uniform(0, math.tau), radius * math.sqrt(w.rnd.random())
            return norm(w.ground(city, r * math.cos(a), r * math.sin(a))[0])
        return one
    w.scatter(near(36), ["truemmer"], 7, 0.8, 0.6, (0.6, 1.0), detail=False)
    w.scatter(near(100), ["truemmer"], 16, 1.4, 1.0, (0.7, 1.4), detail=False)
    w.scatter(near(60), ["aschewehe"], 34, 0.35, 0.2, (0.5, 1.1), slots={"Asche": "AscheDunkel"})
    outside = lambda p, u: np.linalg.norm(p - middle) > 62     # noqa: E731
    w.scatter(eb.anywhere(w), ["felsnadel", "fels_3"], 46, 1.2, 0.8, (1.0, 2.6), outside, detail=False)
    w.scatter(eb.anywhere(w), ["totbaum_1", "totbaum_2"], 60, 0.8, 0.8, (0.8, 1.6), outside, detail=False)
    w.scatter(eb.anywhere(w), ["fels_1", "fels_2"], 120, 1.2, 0.3, (0.6, 1.6), outside)
    w.scatter(eb.anywhere(w), ["aschewehe"], 90, 0.45, 0.3, (0.8, 2.0), outside, slots={"Asche": "AscheDunkel"})
    # -- hidden copies of real Nomai buildings: the DLL takes their materials
    w.nh("details", [0, 0, 0], path="", rename="ZEKIBM_Materialvorlagen", keepLoaded=True)
    for name, key in (("Nomai_Tor", "gateway"), ("Nomai_Schrein", "shrine")):
        w.nh("details", [0, 0, 0], path=P[key], parentPath="Sector/ZEKIBM_Materialvorlagen", isRelativeToParent=True, rename=name, keepLoaded=True)
    w.reveal([0, 0, 0], 330, "ZEKIBM_STUMM_FOUND")
    w.reveal(w.inside(top, 0, 0, 27), 9, "ZEKIBM_STUMM_ASCHE", "ZEKIBM_MARKT_RUMOR")
    w.reveal(w.inside(houses["Turmhaus_Sued"], 0, 0, 16), 9, "ZEKIBM_STUMM_ASCHE", "ZEKIBM_MARKT_RUMOR")
    w.reveal(deck[0] + deck[1][:, 1] * 2, 17, "ZEKIBM_LANDEPLATZ_FOUND")
    w.reveal(hall[0] + hall[1][:, 1] * 2, 10, "ZEKIBM_MARKT_FOUND")
    w.reveal(w.inside(houses["schule"], 0, 0, 2.4), 6.5, "ZEKIBM_SCHULE_FOUND")
    w.reveal(w.inside(deep, 0, 0, 2.5), 9, "ZEKIBM_TIEFKAMMER_FOUND")
    for eid, q in (("STUMM", w.ground(city)[0] * 1.2), ("LANDEPLATZ", at(0, -4, 2.4)), ("MARKT", w.inside(hall, 0, -6, 2)), ("SCHULE", w.inside(houses["schule"], 0, -9, 2)), ("TIEFKAMMER", w.inside(deep, 0, -7, 2))):
        w.nh("entryLocation", q, id="ZEKIBM_" + eid)
    a0, a1 = mt.ASH_STUMM
    z0, z1 = mt.ASH_ZANK
    # what the ash does left alone: slow first, so the market is free by minute 12 and the lanes by minute 17
    DATA["ash"] = {"start": 8, "end": 26, "speed": 6, "from": "Stumm", "into": "Zank", "tint": [0.42, 0.42, 0.45], "doneFact": "ZEKIBM_TIEFKAMMER_STILLE",
                   "fromRadius": [[0, a0], [8, a0], [12, 210], [16.5, 197], [22, 184.5], [26, a1]], "intoRadius": [[0, z0], [8, z0], [12, 186], [16.5, 191.5], [22, 196.5], [26, z1]],
                   "stream": [[0, 0], [8, 0], [8.4, 1], [25.6, 1], [26, 0]]}
    w.shot("ZEKIBM_STUMM", city, (70, 60, 90), (0, -4, 0), 62)
    w.sign("ZEKIBM_LANDEPLATZ", zank_sign, "ZEKIBM_LANDEPLATZ_ZEICHEN")
    w.shot("landeplatz_ganz", "landeplatz", (6, -17, 9), (0, 6, 3), 72)
    w.shot("ZEKIBM_MARKT", city, (-14, -10, 27), (-47, 8, 5), 62)
    w.shot("ZEKIBM_SCHULE", city, (6, 4, 5), ring(247, 26) + (4,), 75)
    w.shot("stadt_gassen", city, (12, -6, 3), (-4, 16, 6), 85)
    w.shot("ZEKIBM_TIEFKAMMER", "schacht", (-9, 15, 7), (1, -2, 4), 80)
    w.shot("stadt_oben", city, (-60, 60, 62), (4, 0, 4), 62)
    w.look("innen_tief", w.inside(deep, -4.5, -7.5, 3.4), w.inside(deep, 1.2, 5, 1.5), 90)
    w.look("stadt_mitte", w.ground(city, 9, -12)[0] * 1.045, w.inside(houses["Turmhaus_Sued"], 0, 0, 8), 80)
    w.look("stadt_mitte2", w.ground(city, -10, -6)[0] * 1.04, w.inside(houses["haus_1"], 0, 0, 5), 80)
    w.look("innen_turm", w.inside(top, -0.7, -1.3, 27.3), w.inside(top, 0.8, 0.9, 25.6), 95)
    w.look("innen_schule", w.inside(houses["schule"], 1.5, -4.4, 2.9), w.inside(houses["schule"], -0.5, 3, 1.6), 90)
    config(w, 205, 12, {"primaryBody": "Zwillingskreis", "semiMajorAxis": TWIN_GAP / 2, "isTidallyLocked": True, "alignmentAxis": vec([1, 0, 0])}, (150, 148, 150), {
        "HeightMap": t.module(),
        "Sand": {"size": a0, "tint": color(126, 124, 128), "curve": [{"time": m, "value": round(v / a0, 5)} for m, v in DATA["ash"]["fromRadius"]]},
        "Funnel": {"target": "Zank", "type": "sand", "tint": color(126, 124, 128), "curve": [{"time": m, "value": v} for m, v in DATA["ash"]["stream"]]},
        "Atmosphere": {"size": 330, "useAtmosphereShader": True, "atmosphereTint": color(140, 140, 150), "atmosphereSunIntensity": 0.6, "fogTint": color(206, 203, 212, 255), "fogSize": 285, "fogDensity": 0.35},
        "AmbientLights": ambient(225, 0.9, (190, 196, 216)),
        "ParticleFields": [{"type": "sandMotes", "rename": "ZEKIBM_Aschestaub"}],
    }, base={"soiOverride": 500}, scale=0.8, column=1)


# ============================================================================================ Zank
def zank():
    t = mt.Zank()
    w = Place("ZANK", "Zank", round_ground(t), 3)
    crater = direction(0, 0) * 200
    names = []
    for k, (lat, lon, top, foot, cr) in enumerate(t.VOLCANOES):
        d = direction(lat, lon)
        if k == 0:
            w.take(w.ground(d)[0], 46)
            continue
        p, u = w.ground(d)
        c = d * (np.linalg.norm(p) + (top - 187.0) * 0.075 + 0.6)
        m = stand(d, 37 * k)
        w.put("lavasee", c, m, f"Kratersee_{k}", scale=round(cr * 0.92, 2), spin=2.0 if k % 2 else -1.5)
        w.take(p, foot * 0.75)
        w.light(c + d * 5, (1.0, 0.45, 0.14), 28 + cr * 3, 1.7, "Kraterglut")
        w.volume("hazardVolumes", c - d * 0.6, cr * 0.85, type="heat", damagePerSecond=45, rename=f"ZEKIBM_Kraterhitze_{k}")
        facing = k in t.FACING
        names.append(f"ZEKIBM_Esse_{k}")
        w.nh("volcanoes", c + d * 0.5, m, rename=names[-1], scale=1.0 if facing else 0.5, minInterval=5 if facing else 12, maxInterval=14 if facing else 30,
             minLaunchSpeed=60 if facing else 15, maxLaunchSpeed=75 if facing else 26, lavaTint=color(255, 120, 30), stoneTint=color(72, 62, 60))
    launchers = [names[k - 1] for k in t.FACING]
    DATA["meteors"] = {"body": "Zank", "target": "Stumm", "launchers": launchers, "city": vec(direction(*mt.Stumm.CITY), 4), "speed": 130, "targetRadius": 212, "keepOut": 24}
    # -- the watch: back to the great crater, ramp away from it
    p, u = w.ground("glutwarte")
    back = crater - p
    back = norm(back - u * (back @ u))
    s = t.sites["glutwarte"]
    e, n = -back @ s.east, -back @ s.north
    watch = w.building("glutwarte", 0, 0, "glutwarte", (e * 30, n * 30), r=14, up=0.3)
    w.voice("Zank", w.inside(watch, 0, 0, 5), "stimme_zank", 22000, 420, "ZEKIBM_ZANK_STIMME")
    w.sound("glutgrollen", 330, 0.8)
    w.music("musik_zank", 420, 0.6)
    at = lambda x, y, z=0.0: w.inside(watch, x, y, z)     # noqa: E731

    def beside(x, y, look):
        """On the ground beside the ramp."""
        flat = at(x, y) - p
        g, gu = w.ground("glutwarte", flat @ s.east, flat @ s.north)
        return g, looking(gu, at(*look) - g)
    q, m = beside(9.0, -16.0, (1.0, -24))
    stumm_sign = (q + m[:, 1] * 0.15, m)
    w.put("zeichen_stumm", *stumm_sign, "Zeichen_Stumm", collider=True, take=5)
    w.light(q + m @ np.array([0, 5, 6]), (1.0, 0.85, 0.6), 15, 1.1, "Zeichenlampe")
    q, m = beside(-8.8, -16.2, (-1.0, -24))
    w.wall("Glut_Wand", q + m[:, 1] * 0.1, m)
    w.reader("computer", "Glut_Rechner", watch, (-2.4, 2.4, 1.05), (0, -2, 1.05))
    w.reader("recorder", "Glut_Kresse", watch, (6.7, 2.4, 1.02), (3, -8, 1.02))
    for x, y, look in ((6.9, 4.6, (12, 8)), (1.9, -1.4, (0, -6))):
        q = at(x, y, 1.02)
        w.vanilla("skeleton", q, looking(u, at(*look, 1.02) - q))
    for x, y, z, reach, power in ((0, 0, 4.2, 14, 1.3), (0, -10, 4, 14, 0.9)):
        w.light(at(x, y, z), (1.0, 0.78, 0.52), reach, power, "Wartenlicht")
    # -- the lookout
    q, u2 = w.ground("aussicht")
    a = crater - q
    s2 = t.sites["aussicht"]
    f = np.array([a @ s2.east, a @ s2.north])
    f = f / np.linalg.norm(f)
    w.wall("Aussicht_Wand", *spot_frame(w, "aussicht", *(-f * 4.0), tuple(f * 30), 0.1))
    for k in (-1, 1):
        g = -f * 2.0 + np.array([-f[1], f[0]]) * 6.2 * k
        w.on("aussicht", *g, "nomailampe", 0, collider=True, take=0.9)
        w.light(w.ground("aussicht", *g)[0] + u2 * 4.4, (0.62, 0.8, 1.0), 14, 0.9, "Aussichtslampe")
    b = spot_frame(w, "aussicht", *(f * 1.5), tuple(f * 30))
    w.vanilla("bench", *b)
    w.take(q, 9)
    w.take(p, 25)
    dry = lambda p, u: np.linalg.norm(p) > t.LAVA + 2.4     # noqa: E731
    basalt = {"Fels": "Basalt", "FelsHell": "Basalt"}
    w.scatter(eb.anywhere(w), ["schlot"], 26, 0.7, 2.0, (0.7, 1.7), dry, slots=basalt, detail=False)
    w.scatter(eb.anywhere(w), ["basalt_1", "basalt_2"], 60, 0.9, 0.5, (0.8, 1.8), dry, slots=basalt, detail=False)
    w.scatter(eb.anywhere(w), ["fels_3", "felsnadel"], 45, 1.0, 0.5, (0.8, 2.0), dry, slots=basalt, detail=False)
    w.scatter(eb.anywhere(w), ["totbaum_1", "totbaum_2"], 24, 0.6, 1.0, (0.7, 1.2), dry)
    w.scatter(eb.anywhere(w), ["fels_1", "fels_2", "lavabombe"], 170, 1.0, 0.2, (0.5, 1.5), dry, slots=basalt)
    count = 0
    for _ in range(600):        # light out of the rifts
        q, uq = w.ground(random_unit(w.rnd))
        if count < 22 and np.linalg.norm(q) < t.LAVA - 2 and w.free(q, 20):
            w.take(q, 9)
            w.light(uq * (t.LAVA + 5), (1.0, 0.40, 0.12), 32, 1.4, "Rissglut")
            count += 1
    w.reveal([0, 0, 0], 320, "ZEKIBM_ZANK_FOUND")
    w.reveal(at(0, -4, 3), 24, "ZEKIBM_GLUTWARTE_FOUND")
    w.nh("entryLocation", w.ground("aussicht")[0] * 1.12, id="ZEKIBM_ZANK")
    w.nh("entryLocation", at(0, -10, 3), id="ZEKIBM_GLUTWARTE")
    w.shot("ZEKIBM_ZANK", direction(20, 60), (120, 60, 70), (-40, -20, 0), 62)
    w.sign("ZEKIBM_GLUTWARTE", stumm_sign, "ZEKIBM_GLUTWARTE_ZEICHEN")
    w.shot("glutwarte_ganz", "glutwarte", tuple(np.array([e, n]) * 34 + np.array([-n, e]) * 16) + (12,), (e * 4, n * 4, 4), 62)
    w.shot("zank_aussicht", "aussicht", tuple(f * 11) + (4.5,), tuple(-f * 3) + (3,), 72)
    w.look("innen_warte", at(2.6, -3.6, 3.4), at(-1.6, 3, 1.8), 90)
    w.look("warte_rampe", at(2, -27, 3.6), at(0, -8, 2.4), 75)
    w.look("warte_auge", at(11.0, -6.5, 3.6), at(6.5, 4, 1.8), 80)
    config(w, 195, 12, {"primaryBody": "Zwillingskreis", "semiMajorAxis": TWIN_GAP / 2, "isTidallyLocked": True, "alignmentAxis": vec([1, 0, 0])}, (255, 110, 50), {
        "HeightMap": {**t.module(), "emissionColor": color(255, 255, 255)},
        "Lava": {"size": t.LAVA, "tint": color(255, 110, 30)},
        "Sand": {"size": mt.ASH_ZANK[1], "tint": color(126, 124, 128), "curve": [{"time": m, "value": round(v / mt.ASH_ZANK[1], 5)} for m, v in DATA["ash"]["intoRadius"]]},
        "Atmosphere": {"size": 310, "useAtmosphereShader": True, "atmosphereTint": color(190, 90, 50), "atmosphereSunIntensity": 0.6, "fogTint": color(228, 138, 92, 255), "fogSize": 270, "fogDensity": 0.32},
        "AmbientLights": ambient(210, 0.8, (255, 160, 115)),
        "ParticleFields": [{"type": "embers", "rename": "ZEKIBM_Funken"}],
    }, base={"soiOverride": 500}, scale=0.75, column=2)


# ============================================================================================ Krume, the easter egg
def krume():
    """The smallest world: one flower, three knee-high volcanoes, a box, two chairs and a sunset every minute."""
    v, _, _, faces = et.read_net("krume")
    tri = v[faces["Krumenfels"]]
    a, ab, ac = tri[:, 0], tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]

    def height(d):
        """Where a ray from the middle leaves the rock"""
        p = np.cross(d, ac)
        det = (ab * p).sum(1)
        det = np.where(np.abs(det) < 1e-12, 1e-12, det)
        u = -(a * p).sum(1) / det
        q = np.cross(-a, ab)
        w_, t = (q @ d) / det, (ac * q).sum(1) / det
        return float(t[(u > -1e-6) & (w_ > -1e-6) & (u + w_ < 1 + 1e-6) & (t > 0)].max())

    def ground(spot, e=0.0, n=0.0):
        c = np.array(mk.way(spot)) if isinstance(spot, str) else np.asarray(spot, float)
        east = norm(np.cross(c, UP))
        d = norm(c * mk.RADIUS + east * e + np.cross(east, c) * n)
        p = d * height(d)
        # the level places are planes, so what stands on them stands straight
        return p, (c if isinstance(spot, str) and math.hypot(e, n) < mk.SPOTS[spot][2] else d)
    def tilt(deg):
        """Lifts +z towards +y"""
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        return [[1, 0, 0], [0, c, s], [0, -s, c]]
    w = Place("KRUME", "Krume", ground, 5)
    w.put("krume", np.zeros(3), np.eye(3), "Krume", collider=True)
    p, u = ground("blume")
    m = looking(u, ground("blume", -0.3, -3)[0] - p)      # the hole in the bell looks at the chairs
    w.put("blume", p, m, "Blume", role="blume")
    w.put("glasglocke", p + u * 0.02, m, "Glasglocke", collider=True)
    for k in range(12):     # seven petals outside, five inside
        inner = k >= 7
        turn = yaw_matrix(k * 360 / 7 if not inner else (k - 7) * 72 + 20)
        w.put("bluetenblatt", p + u * (1.035 if inner else 1.02) + m @ turn @ np.array([0, 0, 0.045 if inner else 0.075]), m @ turn @ np.array(tilt(50 if inner else 20)), f"Bluetenblatt_{k}", role="bluetenblatt", index=k, scale=0.78 if inner else 1.0)
    for model, e, n, to in (("kinderstuhl", 1.7, -1.9, 9), ("grosser_stuhl", -1.8, -2.1, -9)):
        q = ground("blume", e, n)[0]
        w.put(model, q, looking(u, ground("blume", to * 0.4, n)[0] - q), model.capitalize(), collider=True)
    w.text("recorder", "Krume_Farn", *spot_frame(w, "blume", 0.0, -2.9, (0, 3), 0.02))
    w.put("spross_1", *(lambda q: (q, stand(u, 40)))(ground("blume", 3.0, 1.9)[0]), "Spross_Blume")
    for k in range(1, 4):
        q, u = ground(f"vulkan_{k}")
        w.put(f"vulkaechen_{k}", q, stand(u, 77 * k), f"Vulkaechen_{k}", collider=True)
        if k < 3:
            w.light(q + u * 1.3, (1.0, 0.45, 0.14), 6, 1.5, "Vulkanlicht")
    q, u = ground("vulkan_3", 1.75, -0.3)
    w.put("besen", q, looking(u, ground("vulkan_3")[0] - q) @ yaw_matrix(20), "Besen")
    q, u = ground("blume", 1.25, 0.55)
    w.put("giesskanne", q, stand(u, 160), "Giesskanne")
    q, u = ground("kiste")
    w.put("kiste", q, looking(u, ground("kiste", 3, -4)[0] - q), "Kiste", role="kiste", collider=True)
    for k, (e, n, s) in enumerate(((0, 0, 1.25), (1.1, 0.5, 0.8), (-0.8, 1.0, 0.95), (-0.6, -1.1, 0.7), (0.9, -0.9, 1.05))):
        q, u = ground("sprossen", e, n)
        w.put(f"spross_{1 + k % 2}", q, stand(u, 83 * k), f"Spross_{k + 1}", scale=s)
    q, u = ground("sprossen", 1.9, -0.2)
    w.put("schaufel", q, stand(norm(u + 0.2 * norm(ground("sprossen", 0, 0)[0] - q)), 25), "Schaufel")
    w.put("nomailampe_2", *(lambda c: (c[0], stand(c[1], 0)))(ground("landung", 0, 5.4)), "Krumenlampe", scale=0.5, collider=True)
    w.light(ground("landung", 0, 5.4)[0] * 1.17, (0.62, 0.8, 1.0), 12, 0.9, "Krumenlicht")
    w.nh("signals", p + (p / np.linalg.norm(p)) * 1.0, name="Krume", frequency=FREQUENCY, audio="assets/audio/stimme_krume.ogg", sourceRadius=8, detectionRadius=5000, identificationRadius=60, volume=1.0, onlyAudibleToScope=True, rename="ZEKIBM_Stimme_Krume")
    beats = [(at_, note) for at_, _, note in klang.MELODY]
    DATA["krume"] = {"beats": [float(b) for b, _ in beats], "tones": [round(klang.hertz(n_ + 12), 2) for _, n_ in beats], "beat": 0.55, "sunsets": 3}
    # -- pictures: the flower at sunset, from each side, from far
    f, up = p, norm(p)
    east = norm(np.cross(up, UP))
    north = np.cross(east, up)
    red = norm(east + up * 0.10)

    def view(name, eye, look_, fov, sun, u_=up):
        eb.CAMERAS.append({"name": name, "body": "Krume", "eye": list(map(float, eye)), "look": list(map(float, look_)), "up": list(map(float, u_)), "fov": fov, "sun": list(map(float, sun))})
    view("krume_blume", f + east * 0.35 - north * 2.5 + up * 1.75, f + up * 0.8, 52, norm(east * 0.7 - north * 0.6 + up * 0.7))
    view("krume_abend", f - east * 5.2 - north * 3.4 + up * 2.0, f + up * 0.7 - north * 0.7, 70, red)
    view("krume_ganz", norm(up + north * 0.35 + east * 0.5) * 44, np.zeros(3), 50, norm(up * 0.5 + east * 0.8 + north * 0.6))
    view("krume_hinten", norm(-up + north * 0.3 + east * 0.6) * 42, np.zeros(3), 50, norm(-up * 0.6 + east * 0.8 + north * 0.5))
    k_, ku = ground("vulkan_3")
    view("krume_vulkan", k_ + ku * 1.7 + norm(np.cross(ku, UP)) * 3.4, k_ + ku * 0.4, 55, norm(ku + np.cross(ku, UP)), ku)
    k_, ku = ground("kiste")
    view("krume_kiste", k_ + ku * 1.5 + norm(ground("kiste", 3, -4)[0] - k_) * 2.6, k_ + ku * 0.3, 60, norm(ku + norm(ground("kiste", 3, -4)[0] - k_) * 0.8), ku)
    s_, su = ground("sprossen")
    view("krume_sprossen", s_ + su * 2.0 + east * 3.6, s_ + su * 0.2, 65, norm(su + east * 0.7 + UP * 0.4), su)
    cfg = {**sb.body_header("Krume", "SolarSystem"), "canShowOnTitle": False,
           "Base": {"surfaceSize": mk.RADIUS, "surfaceGravity": 8, "gravityFallOff": "linear", "soiOverride": 75},
           "Orbit": {"primaryBody": "Schwermut", "semiMajorAxis": mk.ORBIT, "eccentricity": 0, "inclination": 7, "longitudeOfAscendingNode": 40, "trueAnomaly": 150, "siderealPeriod": mk.DAY, "isMoon": True, "showOrbitLine": False, "tint": color(150, 150, 160)},
           # a secret: on no map, only to be found by whoever is near or listens
           "ReferenceFrame": {"hideInMap": True, "maxTargetDistance": 3000, "targetColliderRadius": 60, "bracketRadius": 22}, "MapMarker": {"enabled": False}, "ShipLog": {"mapMode": {"remove": True}},
           "AmbientLights": ambient(30, 0.45, (170, 180, 215)), "Props": w.props}
    write_json("planets/Krume.json", cfg)
    CONFIGS["Krume"] = cfg


# ============================================================================================ the Edelweiss
DECK, UPPER, HELM, SHIP_ORBIT = -1.7, 3.2, 7.6, 17000.0      # the ship's three floors (tools/mysterium_edelweiss.py)
SHIP_LIGHTS = [     # stage that wakes it (1 stern, 2 middle, 3 bow, bridge and stage; 0: always), place, reach, strength, warm?
    (1, (29, 0, 2.2), 13, 1.0, 0), (1, (34.4, -3.2, 2.6), 11, 0.9, 1), (1, (38.2, 0, 3.6), 12, 1.2, 0), (1, (21.5, 0, 4.9), 16, 1.3, 0), (1, (21.5, 0, 1.4), 7, 0.6, 0),
    (2, (-14, 0, 2.2), 12, 0.95, 1), (2, (-1, 2.6, 2.3), 14, 1.05, 0), (2, (3.6, -2.2, 1.6), 9, 0.9, 0), (2, (13.5, 0, 2.2), 12, 0.9, 1), (2, (-8.6, 1.2, 6.4), 11, 0.9, 1), (2, (6.4, 0.4, 6.3), 12, 1.0, 0), (2, (13.6, 0, 6.2), 9, 0.7, 1),
    (3, (-6.4, 0.6, 10.1), 9, 0.9, 0), (3, (1.6, 0.4, 10.4), 9, 0.9, 1), (3, (-22.5, 0, 1.5), 9, 0.7, 0), (3, (-31.5, 0, 2.5), 13, 1.0, 1), (3, (-41.5, 0, 1.7), 11, 0.8, 0), (3, (-49.6, 0, 0.6), 8, 0.9, 0),
    (3, (-8.8, -15.2, 1.6), 13, 1.1, 0), (3, (-3.0, -15.5, 1.2), 11, 0.8, 0), (3, (-6.19, -31.0, 0.6), 12, 0.7, 0)]


def edelweiss():
    """A white ship that has been waiting for its crew for 281,000 years, far outside the twins. It has its own gravity and sleeps
    until somebody steps on its three plates, from the stern to the bridge; then it lights up and sends its message."""
    where = orbit_place(SHIP_ORBIT, 11, 0, 200)
    sun = -norm(orbit_place(SUN_DISTANCE, 4, 130, 205) + where)
    # adrift: it leans, with the open gate towards the sun
    up = norm(UP * math.cos(math.radians(24)) + norm(sun * [1, 0, 1]) * math.sin(math.radians(24)))
    m = looking(up, euler_matrix(up, -38) @ sun)
    w = Place("EDELWEISS", "Edelweiss", lambda *a: (np.zeros(3), up), 8)
    ship = (np.zeros(3), m)
    at = lambda x, y, z: w.inside(ship, x, y, z)        # noqa: E731
    for part, stage in (("heck", 1), ("mitte", 2), ("bug", 3), ("anleger", 3)):
        w.put("edelweiss_" + part, np.zeros(3), m, "Edelweiss_" + part.capitalize(), role="bordlicht", index=stage)
    w.put("edelweiss_fein", np.zeros(3), m, "Edelweiss_Kleinteile", detail=True)
    w.put("edelweiss_stoss", np.zeros(3), m, "Edelweiss_Stoss", collider=True, hidden=True)
    w.put("edelweiss_stein", at(1.7, 5.3, DECK + 0.72), m @ yaw_matrix(35), "Gast", collider=True)
    for k, (x, y, z, size) in enumerate(((34.3, 0, DECK, 1.0), (11.5, 0, UPPER, 1.0), (-5.9, 0.05, HELM, 0.8))):
        w.put("bordplatte", at(x, y, z), m, f"Bordplatte_{k + 1}", role="bordplatte", index=k, scale=size, collider=True, triggerHeight=0.9, triggerRadius=1.1)
    for stage, p, reach, strength, warm in SHIP_LIGHTS:
        w.light(at(*p), (1.0, 0.88, 0.72) if warm else (0.66, 0.95, 1.0), reach, strength, f"Bordlampe_{stage}")
        DATA["lights"][-1]["stage"] = stage
    # -- texts
    w.reader("recorder", "Edel_Arnika", ship, (-8.7, -4.9, DECK), (-6.2, -5.6, DECK))
    w.reader("recorder", "Edel_Thymian", ship, (-44.0, 1.7, DECK), (-44.4, 0, DECK))
    w.reader("recorder", "Edel_Primel", ship, (4.3, 1.0, UPPER), (3.0, 1.9, UPPER))
    w.reader("recorder", "Edel_Steinbrech", ship, (35.2, 1.8, DECK), (34.0, 0.2, DECK))
    w.reader("computer", "Edel_Bordbuch", ship, (-4.7, 2.7, HELM), (-4.9, 0.8, HELM))
    w.reader("computer", "Edel_Nachricht", ship, (-1.4, 2.7, HELM), (-1.6, 0.8, HELM))
    # -- its own gravity: one box around all decks, one over the landing stage; where both are, only the first one counts
    turn = vec(euler(m), 2)
    for name, middle, box, first in (("Decks", (-5.5, 0, 3.4), (89, 13.5, 21.5), 2), ("Anleger", (-6.19, -22.0, 7.0), (24, 20, 24), 1)):
        w.volumes.setdefault("forces", {}).setdefault("directionalVolumes", []).append({
            "position": vec(at(*middle)), "rotation": turn, "alignRadial": False, "normal": vec([0, -1, 0]), "force": 7.0, "priority": first, "alignmentPriority": first,
            "shape": {"type": "box", "size": vec(box)}, "playGravityCrystalAudio": False, "rename": "ZEKIBM_Bordschwerkraft_" + name})
    # -- found, heard
    w.reveal([0, 0, 0], 130, "ZEKIBM_EDELWEISS_FOUND")
    w.nh("entryLocation", at(GATE_X, -24, 1), id="ZEKIBM_EDELWEISS")
    w.voice("Edelweiß", at(-2.5, 0.9, 16), "stimme_edelweiss", 30000, 400, "ZEKIBM_EDELWEISS_RUMOR2")
    w.music("musik_edelweiss", 95, 0.6)
    DATA["edelweiss"] = {"body": w.name, "message": "ZEKIBM_Text_Edel_Nachricht", "wokenFact": "ZEKIBM_EDELWEISS_WACH", "tones": [185.0, 246.9, 370.0], "asleep": 0.22}
    # -- pictures
    s_ = list(map(float, sun))

    def view(name, eye, look_, fov):
        eb.CAMERAS.append({"name": name, "body": w.name, "eye": list(map(float, at(*eye))), "look": list(map(float, at(*look_))), "up": list(map(float, up)), "fov": fov, "sun": s_})
    view("ZEKIBM_EDELWEISS", (-72, -84, 26), (-17, -4, 0.5), 60)
    view("edel_anflug", (-34, -62, 26), (-5, -12, 0), 50)
    view("edel_anleger", (-19.5, -33, 6.5), (-5.5, -14, 0.5), 66)
    view("edel_unten", (-24, -40, -14), (-5, -12, -2), 55)
    view("edel_tor", (-6.19, -17.5, 0.1), (-6.19, 0, 0.2), 78)
    view("edel_halle", (-9.6, 2.2, 0.1), (6, 0.5, -0.4), 88)
    view("edel_gast", (-2.8, 1.0, 0.2), (3.0, 7, -0.6), 82)
    view("edel_heck", (27.0, 1.4, 0.2), (38, -0.6, -0.2), 82)
    view("edel_oberdeck", (13.6, 1.4, 5.0), (-4, -0.6, 4.2), 86)
    view("edel_bruecke", (1.9, 1.9, 9.6), (-8, -0.2, 8.7), 90)
    view("edel_kanzel", (-40.5, 0.3, 0.1), (-54, 0, -0.6), 82)
    view("edel_port", (8, 58, 14), (0, 0, 1), 55)
    cfg = {**sb.body_header("Edelweiss", "SolarSystem"), "canShowOnTitle": False,
           "Base": {"surfaceSize": 40, "surfaceGravity": 0, "gravityFallOff": "linear", "soiOverride": 110},
           "Orbit": {"primaryBody": "Schwermut", "semiMajorAxis": SHIP_ORBIT, "eccentricity": 0, "inclination": 11, "longitudeOfAscendingNode": 0, "trueAnomaly": 200, "isMoon": True, "showOrbitLine": False, "tint": color(190, 215, 225)},
           "ReferenceFrame": {"hideInMap": True, "maxTargetDistance": 20000, "targetColliderRadius": 90, "bracketRadius": 62}, "MapMarker": {"enabled": False}, "ShipLog": {"mapMode": {"remove": True}},
           "AmbientLights": ambient(60, 0.6, (165, 190, 215)), "Props": w.props, "Volumes": w.volumes}
    write_json("planets/Edelweiss.json", cfg)
    CONFIGS["Edelweiss"] = cfg


# ============================================================================================ configs
def config(w, size, gravity, orbit, tint, extra, base, scale, column):
    key = w.key.lower()
    cfg = {**sb.body_header(w.name, "SolarSystem"), "canShowOnTitle": False,
           "Base": {"surfaceSize": size, "surfaceGravity": gravity, "gravityFallOff": "linear", **base},
           "Orbit": {"eccentricity": 0, "tint": color(*tint), **orbit}, "MapMarker": {"enabled": True},
           "ShipLog": {"xmlFile": f"planets/shiplogs/{w.name}.xml", "spriteFolder": "planets/assets/shiplog/entries",
                       "mapMode": {"revealedSprite": f"planets/assets/shiplog/map/{key}.png", "outlineSprite": f"planets/assets/shiplog/map/{key}_umriss.png",
                                   "manualPosition": {"x": (900, 1330, 1580)[column], "y": -900}, "manualNavigationPosition": {"x": column, "y": 13}, "scale": scale}},
           "Props": w.props, "Volumes": w.volumes, **extra}
    write_json(f"planets/{w.name}.json", cfg)
    CONFIGS[w.name] = cfg


CARDS = {       # ship log, rumor mode: the tide work in the middle, Stumm left, Zank right, Schwermut above
    "ZEKIBM_LABOR": (0, 0), "ZEKIBM_KERN": (-330, 330), "ZEKIBM_SCHWERMUT": (0, 620), "ZEKIBM_KANONE": (330, 330), "ZEKIBM_STURM": (-470, 700), "ZEKIBM_RINGE": (470, 700), "ZEKIBM_WARTEN": (240, 1000), "ZEKIBM_HERZ": (-240, 1000),
    "ZEKIBM_STUMM": (-700, 60), "ZEKIBM_ZANK": (700, 60), "ZEKIBM_LANDEPLATZ": (-230, -360), "ZEKIBM_GLUTWARTE": (330, -360),
    "ZEKIBM_EDELWEISS": (700, 380), "ZEKIBM_MARKT": (-960, -330), "ZEKIBM_SCHULE": (-1020, 380), "ZEKIBM_TIEFKAMMER": (-540, -680)}
OFFSET = (4600, -1400)      # clear of the game's cards; the DLL moves the group further if something is there


def system():
    cards = tx.cards()
    assert set(CARDS) == set(cards), set(CARDS) ^ set(cards)
    write_json("systems/SolarSystem.json", {
        "$schema": NH + "star_system_schema.json",
        "curiosities": [{"id": "ZEKIBM_LABOR", "color": color(120, 126, 150), "highlightColor": color(196, 204, 232)}],
        "entryPositions": [{"id": k, "position": {"x": x + OFFSET[0], "y": y + OFFSET[1]}} for k, (x, y) in CARDS.items()]})
    write_json("planets/Zwillingskreis.json", {
        **sb.body_header("Zwillingskreis", "SolarSystem"), "canShowOnTitle": False, "FocalPoint": {"primary": "Zank", "secondary": "Stumm"},
        "Base": {"surfaceSize": 1, "surfaceGravity": 0, "gravityFallOff": "linear"}, "ReferenceFrame": {"enabled": False, "hideInMap": True}, "MapMarker": {"enabled": False},
        "Orbit": {"primaryBody": "Schwermut", "semiMajorAxis": TWIN_ORBIT, "eccentricity": 0, "inclination": 0, "trueAnomaly": 40, "tint": color(150, 150, 160)}})


def knock():
    """The hammer of the tide work, far away: a deep iron blow every six seconds, its echo in the gas. Loops."""
    rate, L = 22050, 6.0
    out, rnd = np.zeros(int(rate * L)), np.random.default_rng(5)

    def blow(start, loud, dull):
        x = np.arange(int(rate * 4.5)) / rate
        s = np.zeros_like(x)
        for f, a, decay in ((55, 1.0, 1.6), (110.7, 0.55, 2.2), (164.8, 0.32, 2.6), (233, 0.22, 3.6), (389, 0.16, 5.0), (621, 0.10, 8.0)):
            s += a * np.sin(math.tau * f * x) * np.exp(-x * decay * dull)
        hit = rnd.normal(0, 1, len(x)) * np.exp(-x * 90) * 0.7 / dull
        i = (int(start * rate) + np.arange(len(x))) % len(out)
        np.add.at(out, i, (s + hit) * np.minimum(1, x * 900) * loud)
    for t0, loud, dull in ((0.0, 1.0, 1.0), (0.62, 0.3, 1.3), (1.35, 0.14, 1.6), (2.2, 0.06, 2.0)):
        blow(t0, loud, dull)
    out = np.tanh(out * 0.9)
    out = out / np.abs(out).max() * 0.85
    path = os.path.join(MOD, KNOCK)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes((out * 32767).astype("<i2").tobytes())


def howl():
    """The storm: deep roaring that swells and sinks, with a thin whistle in it. Ten seconds, loops without a seam."""
    rate, n = 22050, 220500
    f, rng = np.fft.rfftfreq(n, 1 / rate), np.random.default_rng(19)

    def noise(shape):
        s = np.fft.irfft(shape * np.exp(2j * math.pi * rng.random(len(f))), n)
        return s / s.std()
    x = np.arange(n) / n * math.tau
    gust = lambda *k: 1 + sum(a * np.sin(x * m + p) for m, a, p in k)      # noqa: E731
    out = noise(np.where(f < 25, 0, 1 / (1 + (f / 90) ** 1.5))) * gust((1, 0.25, 0.3), (3, 0.15, 2.0))
    out += 0.45 * noise(np.exp(-((f - 330) / 160) ** 2)) * gust((2, 0.45, 1.1), (5, 0.25, 0.4))
    out += 0.10 * noise(np.exp(-((f - 880) / 45) ** 2)) * gust((1, 0.6, 4.0), (4, 0.35, 2.2))
    out = np.tanh(out * 0.45)
    with wave.open(os.path.join(MOD, WIND), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes((out / np.abs(out).max() * 0.55 * 32767).astype("<i2").tobytes())


def manifests():
    write_json("manifest.json", {
        "$schema": "https://raw.githubusercontent.com/ow-mods/owml/master/schemas/manifest_schema.json",
        "filename": "ZekiBinaeresMysterium.dll", "author": "Zeki", "name": "Das Binäre Mysterium", "uniqueName": "Zeki.BinaeresMysterium", "version": VERSION, "owmlVersion": "2.15.5",
        "dependencies": ["xen.NewHorizons"]})
    write_json("default-config.json", {"$schema": "https://raw.githubusercontent.com/ow-mods/owml/master/schemas/config_schema.json", "enabled": True, "settings": {}})
    write_json("addon-manifest.json", {
        "$schema": NH + "addon_manifest_schema.json", "credits": ["Zeki"],
        "popupMessage": "Das Binäre Mysterium: Sehr weit draußen klopft etwas. Mit dem Signalskop hörst du es auf der Frequenz „Klopfen“."})


# ============================================================================================ checks
def checks():
    for folder, _, files in os.walk(MOD):
        assert all(f.isascii() for f in files), (folder, [f for f in files if not f.isascii()])
    used = set()
    for path in glob.glob(os.path.join(MOD, "assets/models/*.netz")):
        used |= set(et.read_net(os.path.basename(path)[:-5])[3])
    placed = {q["model"] for q in DATA["props"]}
    for q in DATA["props"]:
        used |= set((q.get("slots") or {}).values())
        assert os.path.exists(os.path.join(MOD, "assets/models", q["model"] + ".netz")), q["model"]
    spare = {os.path.basename(p)[:-5] for p in glob.glob(os.path.join(MOD, "assets/models/*.netz"))} - placed - {"einschlag"}
    print("nicht aufgestellt:", ", ".join(sorted(spare)) or "-")
    base = {next((s[:-len(a)] for a in AGED if s.endswith(a)), s) for s in used}
    assert base <= set(MATERIALS), f"Materialien fehlen: {base - set(MATERIALS)}"
    for name, m in MATERIALS.items():
        assert not m.get("texture") or os.path.exists(os.path.join(MOD, m["texture"])), name
    told = set()
    for path in glob.glob(os.path.join(MOD, "planets/**/*.*"), recursive=True):
        if path.endswith((".json", ".xml")) and "shiplogs" not in path:
            told |= set(re.findall(r"ZEKIBM_[A-Z0-9]+(?:_[A-Z0-9]+)+", open(path, encoding="utf-8").read()))
    told |= {whirl.RING["fact"], whirl.TORNADOES[0]["fact"], DATA["throttle"]["solvedFact"], DATA["ash"]["doneFact"], DATA["edelweiss"]["wokenFact"]} | {DATA["heart"][k] for k in ("openFact", "calmFact", "signFact")}
    facts = {f for _, fs in tx.cards().values() for f in fs}
    assert not facts - told, f"nie enthüllt: {facts - told}"
    spots = {e["id"] for c in CONFIGS.values() for e in c["Props"].get("entryLocation", [])}
    assert spots == set(tx.cards()), spots ^ set(tx.cards())
    texts = {os.path.basename(e["xmlFile"])[:-4] for c in CONFIGS.values() for e in c["Props"].get("translatorText", [])}
    assert texts == set(tx.TEXTS), texts ^ set(tx.TEXTS)
    # no tornado ever reaches the laboratory, the cannon, the ship on its landing place or Distel's camp
    sites = mt.Kern().sites
    for t in whirl.TORNADOES[1:]:
        for name, size in (("labor", 26), ("kanone", 22), ("shuttle", 14), ("landung", 16), ("auge", 28), ("herz", 38)):
            arc = 122 * math.acos(float(np.clip(np.array(list(t["axis"].values())) @ sites[name].c, -1, 1)))
            left = arc - size - t["foot"] - t["reach"] * 0.6 - math.radians(t["wander"]) * 122
            assert left > 0, (name, t["axis"], round(left))
    # nor do the columns come near a splinter, at any height it reaches down to
    for spot in DATA["splitter"]:
        q = np.array(list(spot.values()))
        r = float(np.linalg.norm(q))
        for t in whirl.TORNADOES:
            a = np.array(list(t["axis"].values()))
            off = r * math.sin(math.acos(np.clip(q @ a / r, -1, 1))) if q @ a > 0 else 1e9
            wide = whirl.shaft(r) * 3 if t["calm"] else float(whirl.funnel(t, r - 122))
            assert off - wide - t["reach"] - 0.3 * wide - math.radians(t["wander"]) * 122 - 42 > 150, (r, t["axis"], off)
    assert ANSWER != sorted(ANSWER) and len(set(ANSWER)) == 3
    # the puzzle: some plates sound, some stay silent, and the signs differ from both
    rule = [a ^ b for a, b in zip(ZANK, STUMM)]
    assert 2 < sum(rule) < 6 and rule not in (ZANK, STUMM)
    names = [q["name"] for q in DATA["props"] if q.get("role")]
    assert len(names) == 13 + 3 + 3 + 5 + 4 + 14 + 4 + 3, names
    # Krume keeps clear of the rings and of the twins
    assert whirl.RING["outer"] + 500 < mk.ORBIT < TWIN_ORBIT - TWIN_GAP / 2 - 240 - 500, mk.ORBIT
    # the ash covers the lava from its first minute on, but never a text, a house or a bench of Zank
    zank_ = CONFIGS["Zank"]
    level = DATA["ash"]["intoRadius"]
    assert level[1][1] < zank_["Lava"]["size"] < level[1][1] + (level[2][1] - level[1][1]) / 4 and level[-1][1] == zank_["Sand"]["size"], level
    for kind in ("translatorText", "details"):
        for it in zank_["Props"][kind]:
            assert math.dist((0, 0, 0), it["position"].values()) > level[-1][1] + 1.5, it
    # the Edelweiss stays outside the twins and inside Schwermut's reach
    assert TWIN_ORBIT + TWIN_GAP / 2 + 240 + 600 < SHIP_ORBIT < 18000 - 600
    for model, body, low, high in Place.fits:
        flag = "  <-- schief" if low < -0.8 or high > 0.6 else ""
        print(f"  Boden unter {model:12s} {low:+.2f} .. {high:+.2f} m{flag}")


def main():
    tx.write_all(MOD)
    for build in (schwermut, stumm, zank, krume, edelweiss):
        before = len(DATA["props"])
        build()
        print(f"{build.__name__:10s} {len(DATA['props']) - before:4d} Modelle")
    system()
    knock()
    howl()
    klang.write_all(MOD)
    manifests()
    path = os.path.join(MOD, "assets/models/placements.json")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("{\n" + ",\n".join(f"{json.dumps(k)}: " + ("[\n" + ",\n".join(json.dumps(x, ensure_ascii=False) for x in v) + "\n]" if isinstance(v, list) else json.dumps(v, ensure_ascii=False)) for k, v in DATA.items()) + "\n}\n")
    checks()
    if "--kameras" in sys.argv:
        with open(sys.argv[sys.argv.index("--kameras") + 1], "w", encoding="utf-8") as f:
            json.dump(eb.CAMERAS, f)
    print(f"Das Binäre Mysterium {VERSION}: {len(CONFIGS) + 1} Körper, {len(DATA['props'])} Modelle, {len(DATA['lights'])} Lichter")


if __name__ == "__main__":
    main()
