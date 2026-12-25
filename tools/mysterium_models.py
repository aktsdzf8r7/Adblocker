# -*- coding: utf-8 -*-
"""
Blender models of "Das Binäre Mysterium" (Zeki.BinaeresMysterium). Run with Blender 4.2 LTS:

    blender -b -P tools/mysterium_models.py -- path/to/Zeki.BinaeresMysterium [model ...]

Reuses the shapes of tools/extraplanets_models.py (rocks, trees, lava), the Nomai kit (tools/nomai_kit.py) and the halls
of tools/isae_module.py. Writes <mod>/assets/models/<name>.obj, loaded by the DLL (Models.cs).

Coordinates: Blender Z-up -> Unity (-x, z, -y). 1 unit = 1 metre. Models stand with their foot at z = 0 and reach a
little below. Whatever has a front looks towards Blender -y, which is Unity +z (looking() in the build script).
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from mysterium_zeichen import STUMM, ZANK  # noqa: E402

_E = os.path.join(HERE, "extraplanets_models.py")
with open(_E, encoding="utf-8") as _f:
    _src = _f.read()
exec(compile(_src[:_src.index("\nMODELS = {")], _E, "exec"))  # noqa: S102
_I = os.path.join(HERE, "isae_module.py")
with open(_I, encoding="utf-8") as _f:
    MODUL_FLOOR, MODUL_OUT = -5.0, 20.0
    exec(compile(_f.read(), _I, "exec"))  # noqa: S102

Kit.NAMES = {"hull": "NomaiHuelle", "copper": "NomaiKupfer", "nomai_glow": "NomaiLeuchten", "dark": "Dunkelmetall", "ember": "Glut", "iron": "Eisen", "cloth": "Stoff",  # noqa: F821
             "lit": "Zeichenlicht", "unlit": "Zeichendunkel", "plate": "Plattenlicht", "glass": "Glas"}
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # noqa: F821
import netz  # noqa: E402
_R = os.path.join(HERE, "nomai_ruine.py")
with open(_R, encoding="utf-8") as _f:
    exec(compile(_f.read(), _R, "exec"))  # noqa: S102

UP = Vector((0, 0, 1))  # noqa: F821
# wear and tear (nomai_alter.py): rubble lies on the ground; what the puzzle needs stays legible, what moves stays whole
ALTER = {"strength": 1.0, "ground": -0.05}
_FEST = {"strength": 0.55, "breaks": 0.0, "ground": None}
ALTER_FOR = {**{n: _FEST for n in ("werk", "hammer", "werkring_1", "werkring_2", "werkring_3", "boje", "schlagplatte", *(f"platte_{k}" for k in range(1, 9)))},
             "zeichen_zank": {"strength": 0.8, "breaks": 0.0, "keep": ("NomaiLeuchten",)}, "zeichen_stumm": {"strength": 0.8, "breaks": 0.0, "keep": ("NomaiLeuchten",)},
             "brunnen": {"breaks": 0.0}, "tafel": {"breaks": 0.0}, "truemmer": {"strength": 1.4}, "glutwarte": {"strength": 1.2}}
FLAT = Matrix.Rotation(math.pi / 2, 4, "X")  # noqa: F821     a torus or disc around z -> facing local y
FRONT = -90.0


def turned_round(parts):
    """Half a turn about z: the halls of isae_module.py have their portal at +y."""
    for o in parts:
        o.data.transform(Matrix.Rotation(math.pi, 4, "Z"))  # noqa: F821
    return parts


def moved(parts, p=(0, 0, 0), yaw=0.0):
    T = Matrix.Translation(Vector(p)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")  # noqa: F821
    for o in parts:
        o.data.transform(T)
    return parts


def grounded_hall(name, *args, **kw):
    """A hall that stands on the ground instead of hanging on an arm: without neck, struts and keels."""
    parts = []
    for o in hall(name, *args, **kw):  # noqa: F821
        if any(o.name.startswith(name + t) for t in ("_hals", "_strebe", "_stegkiel", "_boden_kiel")):
            bpy.data.objects.remove(o)  # noqa: F821
        else:
            parts.append(o)
    return parts


def dots(name, F, r, n, mat, size=0.075, gap=0.23, per=4):
    """n studs in rows of four around the point r out of F's centre (F: x to the right, z up, y towards the viewer)."""
    out = []
    rows = [min(per, n - k) for k in range(0, n, per)]
    for j, count in enumerate(rows):
        for i in range(count):
            q = r + Vector(((i - (count - 1) / 2) * gap, 0.05, ((len(rows) - 1) / 2 - j) * gap))  # noqa: F821
            out.append(sphere(f"{name}_{j}_{i}", size, F @ q, mat, seg=10, rings=6))  # noqa: F821
    return out


# ------------------------------------------------------------------------------------------ the two signs
def zeichen(M, marks, lord):
    """The sign of a world: a pointed slab on steps with eight eyes in a ring, open (light) or shut (dark), each with
    its number in dots; in the middle the world itself. Read clockwise from the top, starting at the arrow."""
    parts = [lathe("stufen", [(0, -1.0), (4.3, -1.0), (4.3, 0.22), (3.7, 0.22), (3.7, 0.46), (0, 0.46)], M["hull"], 8, smooth=False),  # noqa: F821
             flat_ring("stufenband", 3.35, 3.5, 0.44, 0.06, M["copper"], 8)]  # noqa: F821
    F = frame_at((0, 0, 0.4), (0, -1, 0))  # noqa: F821
    slab = lancet_solid("platte", 6.4, 8.6, -0.5, 0.2, F, M["hull"])  # noqa: F821
    parts.append(eased(slab, 0.08))  # noqa: F821
    for y, w, rad in ((0.22, 6.4, 0.11), (-0.5, 6.4, 0.11), (0.22, 5.8, 0.05)):
        parts.append(tube(f"saum{y}{w}", [F @ Vector((x * w / 6.4, y, z * (w + 2.2) / 8.6)) for x, z in lancet_outline(6.4, 8.6)], rad, M["copper"], res=2, bevel=2))  # noqa: F821
    C = F @ Matrix.Translation((0, 0.2, 3.75))  # noqa: F821
    parts += [torus("bahn", 2.0, 0.045, 0, M["copper"], 72, 6, matrix=C @ FLAT), torus("bahn2", 2.72, 0.035, 0, M["copper"], 72, 6, matrix=C @ FLAT)]  # noqa: F821
    for i, on in enumerate(marks):
        a = math.pi / 2 + i * TAU / 8  # noqa: F821     (local x runs to the viewer's left, so this is clockwise)
        d = Vector((math.cos(a), 0, math.sin(a)))  # noqa: F821
        E = C @ Matrix.Translation(d * 2.0)  # noqa: F821
        parts.append(cylinder(f"auge{i}", 0.42, 0.42, -0.1, 0.1, M["dark"], 28, matrix=E @ FLAT))  # noqa: F821
        parts.append(torus(f"lid{i}", 0.43, 0.06, 0, M["copper"], 32, 6, matrix=E @ Matrix.Translation((0, 0.09, 0)) @ FLAT))  # noqa: F821
        if on:
            parts.append(sphere(f"blick{i}", 0.33, E @ Vector((0, 0.1, 0)), M["lit"], scale=(1, 0.35, 1), seg=20, rings=12))  # noqa: F821
        else:       # shut: a slit and two lashes
            parts.append(sphere(f"blick{i}", 0.33, E @ Vector((0, 0.08, 0)), M["unlit"], scale=(1, 0.3, 1), seg=20, rings=12))  # noqa: F821
            parts.append(tube(f"schlitz{i}", [E @ Vector((x, 0.2 - x * x, 0.10 * (x / 0.3) ** 2 - 0.05)) for x in (-0.3, -0.15, 0, 0.15, 0.3)], 0.035, M["copper"], res=3, bevel=1))  # noqa: F821
        parts += dots(f"zahl{i}", C, d * 1.13 + Vector((0, 0.0, 0)), i + 1, M["nomai_glow"], 0.052, 0.155)  # noqa: F821
    parts.append(raw("pfeil", [C @ Vector(p) for p in ((-0.17, 0.02, 3.12), (0.17, 0.02, 3.12), (0, 0.02, 2.82), (-0.17, 0.12, 3.12), (0.17, 0.12, 3.12), (0, 0.12, 2.82))],
                     [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], "NomaiLeuchten"))
    # the turning direction: a curved arrow outside the ring
    arc_ = [C @ Vector((math.cos(a) * 2.98, 0.06, math.sin(a) * 2.98)) for a in [math.pi / 2 + 0.12 + 0.1 * k for k in range(1, 6)]]  # noqa: F821
    parts.append(tube("drehsinn", arc_, 0.03, M["nomai_glow"], res=2, bevel=1, taper=True))  # noqa: F821
    if lord == "zank":      # a ball of lava with cracks and tongues of fire
        parts.append(sphere("welt", 0.46, C @ Vector((0, 0.03, 0)), M["ember"], scale=(1, 0.4, 1), seg=20, rings=12))  # noqa: F821
        for k in range(9):
            a = k * TAU / 9  # noqa: F821
            d, s = Vector((math.cos(a), 0, math.sin(a))), Vector((-math.sin(a), 0, math.cos(a)))  # noqa: F821
            parts.append(tube(f"zunge{k}", [C @ (d * 0.46), C @ (d * 0.6 + s * 0.07), C @ (d * (0.74 + 0.07 * (k % 2)) - s * 0.03)], 0.045, M["copper"], res=4, bevel=1, taper=True))  # noqa: F821
    elif lord == "dritte":  # nobody knows what she looked like: a rim around a splinter of iron
        parts += [torus("weltring", 0.52, 0.05, 0, M["copper"], 48, 6, matrix=C @ Matrix.Translation((0, 0.05, 0)) @ FLAT), sphere("welt", 0.15, C @ Vector((0, 0.05, 0)), M["iron"], scale=(1, 0.6, 1), seg=8, rings=5)]  # noqa: F821
    else:                   # a ball half sunk in ash: three level lines and a falling grain
        parts.append(sphere("welt", 0.46, C @ Vector((0, 0.03, 0)), M["hull"], scale=(1, 0.4, 1), seg=20, rings=12))  # noqa: F821
        parts.append(torus("weltring", 0.6, 0.035, 0, M["copper"], 40, 5, matrix=C @ Matrix.Translation((0, 0.06, 0)) @ FLAT))  # noqa: F821
        for k, w in enumerate((0.36, 0.42, 0.32)):
            parts.append(tube(f"asche{k}", [C @ Vector((x * w, 0.24 - 0.1 * abs(x), 0.16 - 0.17 * k + 0.03 * math.sin(x * 5 + k))) for x in (-1, -0.5, 0, 0.5, 1)], 0.03, M["copper"], res=3, bevel=1))  # noqa: F821
    for s in (-1, 1):       # reliefs and lamps beside the ring
        parts.append(nomai_spiral(f"spirale{s}", F @ Matrix.Translation((s * 2.3, 0.22, 0.95)), 0.42, M["copper"], turns=2.5, radius=0.035))  # noqa: F821
        parts += pillar(f"wache{s}", (s * 3.65, -1.1, 0.2), 3.4, 0.24, M, M["nomai_glow"])  # noqa: F821
    parts += [torus("spitzenring", 0.42, 0.05, 0, M["copper"], 28, 5, matrix=C @ Matrix.Translation((0, 0.04, 3.62)) @ FLAT),  # noqa: F821
              sphere("spitzenlicht", 0.17, C @ Vector((0, 0.06, 3.62)), M["nomai_glow"], seg=12, rings=8)]  # noqa: F821
    return parts


# ------------------------------------------------------------------------------------------ the throttle
def platte(M, n):
    """Plate n of the throttle: a low stepped drum; the ring around it lights up when it sounds."""
    parts = [lathe("sockel", [(0, -0.5), (1.5, -0.5), (1.5, 0.06), (1.32, 0.1), (0, 0.1)], M["hull"], 40, smooth=False),  # noqa: F821
             torus("saum", 1.42, 0.05, 0.08, M["copper"], 48, 6), flat_ring("licht", 1.1, 1.26, 0.08, 0.07, M["plate"], 48),  # noqa: F821
             lathe("tritt", [(0, 0.0), (1.02, 0.0), (1.02, 0.2), (0.92, 0.26), (0, 0.26)], M["copper"], 40, smooth=False),  # noqa: F821
             flat_ring("tritt_innen", 0.6, 0.68, 0.24, 0.04, M["plate"], 40)]  # noqa: F821
    for k in range(16):     # flutes in the drum
        a = k * 22.5
        parts.append(box(f"kerbe{k}", (0.16, 0.05, 0.05), polar(0.8, a, 0.262), M["dark"], (0, 0, math.radians(a))))  # noqa: F821
    return parts + dots("zahl", flat_frame(0.24), Vector((0, 0, 0)), n, M["nomai_glow"], 0.07, 0.22)  # noqa: F821


def flat_frame(z):
    """Lies on the floor; its 'up' (local z) points away from the front (-y), so dots read right when standing there."""
    return Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, z), (0, 0, 0, 1)))  # noqa: F821


def schlagplatte(M):
    """The plate that drops the hammer: bigger, with glowing embers in its star."""
    parts = [lathe("sockel", [(0, -0.5), (2.0, -0.5), (2.0, 0.08), (1.75, 0.14), (0, 0.14)], M["hull"], 8, smooth=False),  # noqa: F821
             flat_ring("saum", 1.7, 1.85, 0.1, 0.08, M["copper"], 8), torus("glutring", 1.42, 0.06, 0.17, M["ember"], 48, 6),  # noqa: F821
             lathe("tritt", [(0, 0), (1.25, 0), (1.25, 0.24), (1.1, 0.32), (0, 0.32)], M["copper"], 8, smooth=False)]  # noqa: F821
    for k in range(8):
        a = k * 45
        parts.append(box(f"strahl{k}", (0.7 if k % 2 else 0.95, 0.07, 0.05), polar(0.52, a, 0.32), M["ember"], (0, 0, math.radians(a))))  # noqa: F821
        parts.append(sphere(f"knauf{k}", 0.1, polar(1.78, a + 22.5, 0.2), M["copper"], seg=10, rings=6))  # noqa: F821
    return parts


# ------------------------------------------------------------------------------------------ the tide work
def werk(M):
    """The frame of the tide work: an anvil on steps, four curved legs that carry the crown, the guide rails."""
    parts = [lathe("stufen", [(0, -0.6), (5.6, -0.6), (5.6, 0.2), (4.9, 0.2), (4.9, 0.42), (4.2, 0.42), (4.2, 0.66), (0, 0.66)], M["hull"], 48, smooth=False)]  # noqa: F821
    for k, (r, z) in enumerate(((5.3, 0.18), (4.55, 0.4), (3.85, 0.64))):
        parts.append(flat_ring(f"band{k}", r, r + 0.13, z, 0.05, M["copper" if k != 1 else "nomai_glow"], 64))  # noqa: F821
    anvil = smooth_profile([(2.9, 0.6), (2.5, 0.95), (1.7, 1.35), (1.75, 1.6), (2.45, 1.9), (2.5, 2.1), (2.3, 2.2), (0.0, 2.2)], 18)  # noqa: F821
    parts += [lathe("amboss", anvil, M["iron"], 48), torus("ambossring", 1.78, 0.12, 1.45, M["copper"], 48, 8), torus("ambosslicht", 2.05, 0.05, 2.2, M["ember"], 48, 6)]  # noqa: F821
    for k in range(4):
        a = 45 + 90 * k
        pts = [polar(4.6, a, 0.3), polar(5.1, a, 3.0), polar(4.7, a, 7.0), polar(3.2, a, 11.0), polar(1.4, a, 13.6)]  # noqa: F821
        parts.append(tube(f"bein{k}", pts, 0.42, M["hull"], res=8, bevel=4, radii=[1.5, 1.05, 0.9, 0.8, 0.7]))  # noqa: F821
        parts.append(tube(f"beinband{k}", [p + polar(0.44, a) for p in pts], 0.1, M["copper"], res=8, bevel=2))  # noqa: F821
        parts.append(tube(f"beinader{k}", [p - polar(0.42, a) for p in pts], 0.05, M["nomai_glow"], res=8, bevel=2))  # noqa: F821
        parts.append(lathe(f"beinfuss{k}", [(0, 0), (1.0, 0), (1.0, 0.25), (0.75, 0.5), (0.6, 1.0), (0, 1.1)], M["copper"], 20, at=polar(4.6, a, 0.2)))  # noqa: F821
        for j, z in enumerate((2.2, 5.0, 8.4)):
            r = (5.05, 5.0, 4.25)[j]
            parts.append(torus(f"beinschelle{k}{j}", 0.5, 0.1, 0, M["copper"], 24, 6, matrix=Matrix.Translation(polar(r, a, z))))  # noqa: F821
        b = 90 * k      # rails the hammer slides on
        parts.append(tube(f"schiene{k}", [polar(1.95, b, 1.9), polar(1.95, b, 12.9)], 0.09, M["copper"], res=1, bevel=2))  # noqa: F821
        parts.append(tube(f"arm{k}", [polar(1.95, b, 7.4), polar(3.0, b + 15, 7.9), polar(4.55, b + 45, 7.4)], 0.09, M["copper"], res=6, bevel=2))  # noqa: F821
    parts += [lathe("krone", [(1.2, 12.6), (2.3, 12.7), (2.5, 13.3), (1.9, 14.0), (0.9, 14.5), (0.5, 16.0), (0, 16.4)], M["hull"], 40),  # noqa: F821
              torus("kronenring", 2.45, 0.13, 13.2, M["copper"], 48, 8), torus("kronenlicht", 2.0, 0.07, 12.68, M["ember"], 48, 6)]  # noqa: F821
    for k in range(8):
        parts.append(fin(f"kronenblatt{k}", [(2.2, 13.0), (3.0, 13.4), (3.3, 14.8), (2.6, 14.2), (1.8, 13.9)], 0.16, k * 45 + 22.5, M["copper"]))  # noqa: F821
    return parts


def hammer(M):
    """The hammer itself, its face at z = 0: iron from the core, copper collars, a heart of embers, the rod up."""
    prof = [(0, 0), (1.35, 0), (1.55, 0.2), (1.55, 1.1), (1.2, 1.35), (1.2, 1.75), (1.6, 2.05), (1.6, 3.0), (1.25, 3.4), (0.55, 3.8), (0.4, 4.1), (0.4, 7.6), (0, 7.6)]
    parts = [lathe("kopf", prof, M["iron"], 8, smooth=False), torus("herzglut", 1.24, 0.1, 1.55, M["ember"], 48, 8)]  # noqa: F821
    for k, (r, z) in enumerate(((1.58, 0.32), (1.58, 0.98), (1.63, 2.2), (1.63, 2.86), (0.5, 4.2), (0.46, 5.6), (0.46, 7.2))):
        parts.append(_turned(lathe(f"kragen{k}", [(r - 0.12, z - 0.09), (r + 0.07, z - 0.05), (r + 0.07, z + 0.05), (r - 0.12, z + 0.09)], M["copper"], 8, closed=True, smooth=False), (0, 0, 0), 0))  # noqa: F821
    for k in range(8):
        a = k * 45 + 22.5
        rr = 1.6 * math.cos(math.pi / 8)
        parts.append(nomai_spiral(f"rune{k}", frame_at(polar(rr, a, 2.53), polar(1, a)), 0.27, M["copper" if k % 2 else "nomai_glow"], turns=2.2, radius=0.022, y=0.02))  # noqa: F821
        parts.append(sphere(f"niete{k}", 0.09, polar(1.47, a, 0.65), M["copper"], seg=8, rings=6))  # noqa: F821
        if k % 2 == 0:
            parts.append(box(f"schuh{k}", (0.42, 0.34, 0.5), polar(1.76, k * 45, 2.53), M["copper"], (0, 0, math.radians(k * 45))))  # noqa: F821
    return parts


def werk_ring(M, r, n, kind):
    """A turning ring of the tide work, centred on z = 0: two bands with weights between them."""
    parts = [torus("reif_oben", r, 0.11, 0.32, M["copper"], 96, 8), torus("reif_unten", r, 0.11, -0.32, M["copper"], 96, 8), torus("ader", r, 0.045, 0, M["nomai_glow"], 96, 6)]  # noqa: F821
    for k in range(n):
        a = k * 360 / n
        if k % 3 == 0:
            q = polar(r, a)  # noqa: F821
            parts.append(sphere(f"gewicht{k}", 0.46, q, M["iron" if kind else "hull"], scale=(1, 1, 1.35), seg=20, rings=12))  # noqa: F821
            parts.append(torus(f"gewichtband{k}", 0.47, 0.05, 0, M["copper"], 28, 6, matrix=Matrix.Translation(q)))  # noqa: F821
            parts.append(tube(f"dorn{k}", [q + UP * 0.5, q + UP * 1.1], 0.09, M["copper"], res=1, bevel=2, taper=True))  # noqa: F821
        else:
            parts.append(tube(f"sprosse{k}", [polar(r, a, -0.32), polar(r + 0.12, a + 2, 0), polar(r, a, 0.32)], 0.05, M["copper"], res=4, bevel=1))  # noqa: F821
    return parts


# ------------------------------------------------------------------------------------------ buildings
def labor(M, rnd):
    """The laboratory on the iron core: an eight-sided hall for the tide work with a crown of vanes, galleries of
    consoles, sleeping niche and reading corner. Floor at z = 0, inner radius about 16."""
    R = 17.0
    prof = [(R, 0.0), (R + 0.4, 1.4), (R + 0.4, 8.0), (R - 0.4, 9.2), (R - 5.0, 13.6), (R - 9.4, 16.6), (6.4, 17.4), (6.4, 20.4), (5.2, 22.0), (2.0, 23.0), (0, 23.2)]
    win = [90 + s * a for s in (-1, 1) for a in (45, 90, 135)]
    parts = grounded_hall("labor", R, prof, M, 8, win, 16, smooth=False, wh=(2.6, 5.2), wz=1.8)
    apo = math.cos(math.pi / 8)
    for k in range(8):
        a = 90 + 22.5 + k * 45
        parts.append(tube(f"pfeiler{k}", [polar(R + 0.9, a, -0.4), polar(R + 0.95, a, 1.4), polar(R + 0.85, a, 8.0), polar(R - 0.1, a, 9.4), polar(R - 4.8, a, 13.8), polar(R - 9.1, a, 16.8)], 0.42, M["copper"], res=3, bevel=3))  # noqa: F821
        parts.append(lathe(f"pfeilerfuss{k}", [(0, -0.6), (1.3, -0.6), (1.3, 0.3), (0.9, 0.8), (0.55, 1.9), (0, 2.0)], M["hull"], 12, at=polar(R + 0.95, a), smooth=False))  # noqa: F821
        parts.append(fin(f"finne{k}", [(R + 0.6, 6.2), (R + 3.0, 8.4), (R + 3.6, 12.0), (R + 1.6, 10.4), (R - 0.6, 9.4)], 0.4, a, M["hull"]))  # noqa: F821
        parts.append(tube(f"finnenkante{k}", [polar(R + 0.7, a, 6.2), polar(R + 3.05, a, 8.4), polar(R + 3.65, a, 12.05)], 0.1, M["copper"], res=4, bevel=2))  # noqa: F821
        parts.append(sphere(f"finnenlicht{k}", 0.27, polar(R + 3.66, a, 12.4), M["nomai_glow"], scale=(1, 1, 1.6), seg=12, rings=8))  # noqa: F821
        if k != 0 and k != 7:   # wall lamps left and right of the corners, inside
            parts += bracket(f"leuchter{k}", polar((R - 0.35), a, 3.4), a + 180, M)  # noqa: F821
        # lantern storey: lancets of light
        b = 90 + k * 45
        F = frame_at(polar(6.4 * apo + 0.02, b, 17.7), polar(1, b))  # noqa: F821
        parts.append(lancet_solid(f"laternenfenster{k}", 1.7, 2.3, -0.05, 0.07, F, M["nomai_glow"]))  # noqa: F821
        parts.append(tube(f"laternenrahmen{k}", [F @ Vector((x * 1.1, 0.1, z * 1.06)) for x, z in lancet_outline(1.7, 2.3)], 0.08, M["copper"], res=2, bevel=1))  # noqa: F821
    # vanes on the roof that lean out towards the twins
    parts += spire("mast", (0, 0, 23.0), 9.0, 0.9, M, rings=5)  # noqa: F821
    for k in range(3):
        parts.append(torus(f"mastring{k}", 2.6 - 0.6 * k, 0.1, 25.0 + 1.7 * k, M["copper"], 48, 6))  # noqa: F821
        for j in range(4):
            parts.append(tube(f"mastspeiche{k}{j}", [polar(0.5, j * 90 + k * 30, 25.0 + 1.7 * k), polar(2.6 - 0.6 * k, j * 90 + k * 30, 25.0 + 1.7 * k)], 0.05, M["copper"], res=1, bevel=1))  # noqa: F821
    # inside: consoles on both sides, shelves at the back, floor inlays towards the tide work
    for i, a in enumerate((-55, -125, 5, 175)):
        parts += console(f"pult{i}", 12.3, a, 26, M, rnd, kind=i)  # noqa: F821
        parts += stool(f"hocker{i}", polar(11.3, a + 5), M)  # noqa: F821
    for i, a in enumerate((-80, -100)):
        parts += shelf(f"regal{i}", polar(14.6, a), a, M, rnd, w=3.2, h=3.2)  # noqa: F821
    for k in range(8):
        parts.append(box(f"leitung{k}", (4.6, 0.22, 0.05), polar(8.0, 22.5 + 45 * k, 0.0), M["nomai_glow" if k % 2 else "copper"], (0, 0, math.radians(22.5 + 45 * k))))  # noqa: F821
    # a sleeping niche: whoever works here stays for months
    for s in (-1, 1):
        q = polar(13.2, 90 + s * 62)  # noqa: F821
        parts += moved(liege(M), q, 90 + s * 62 + 90)
    return turned_round(parts)


def liege(M):
    """A Nomai bed: a dished body on two feet, a cover of cloth and a roll for the head."""
    parts = [lathe("fuss1", [(0, 0), (0.42, 0), (0.42, 0.06), (0.16, 0.16), (0.16, 0.4), (0, 0.4)], M["copper"], 16, at=(-0.8, 0, 0)),  # noqa: F821
             lathe("fuss2", [(0, 0), (0.42, 0), (0.42, 0.06), (0.16, 0.16), (0.16, 0.4), (0, 0.4)], M["copper"], 16, at=(0.8, 0, 0)),  # noqa: F821
             sphere("mulde", 1.0, (0, 0, 0.52), M["hull"], scale=(1.35, 0.62, 0.2), seg=28, rings=10),  # noqa: F821
             sphere("decke", 1.0, (0.25, 0, 0.6), M["cloth"], scale=(0.98, 0.52, 0.17), seg=24, rings=10),  # noqa: F821
             cylinder("rolle", 0.16, 0.16, -0.42, 0.42, M["cloth"], 14, matrix=Matrix.Translation((-0.95, 0, 0.75)) @ Matrix.Rotation(math.pi / 2, 4, "X"))]  # noqa: F821
    parts.append(tube("rand", [Vector((1.36 * math.cos(a), 0.63 * math.sin(a), 0.55)) for a in [k * TAU / 24 for k in range(25)]], 0.04, M["copper"], res=1, bevel=1))  # noqa: F821
    return parts


def tafel(M):
    """A slate on a stand with the three siblings: Zank, Stumm and the one that Schwermut swallowed."""
    F = frame_at((0, 0, 1.0), (0, -1, 0)) @ Matrix.Rotation(-0.12, 4, "X")  # noqa: F821
    parts = [eased(lancet_solid("tafel", 2.6, 2.5, -0.08, 0.06, F, M["dark"]), 0.03)]  # noqa: F821
    parts.append(tube("rahmen", [F @ Vector((x, 0.06, z)) for x, z in lancet_outline(2.6, 2.5)] + [F @ Vector((1.3, 0.06, 0))], 0.07, M["copper"], res=2, bevel=2))  # noqa: F821
    for s in (-1, 1):
        parts.append(tube(f"bein{s}", [F @ Vector((s * 1.0, 0, 0.5)), Vector((-s * 1.15, 0.1, -0.1))], 0.07, M["copper"], res=2, bevel=2))  # noqa: F821
        parts.append(tube(f"stuetze{s}", [F @ Vector((s * 0.7, -0.05, 1.3)), Vector((-s * 0.8, 0.95, -0.1))], 0.05, M["copper"], res=2, bevel=1))  # noqa: F821
    parts += drei_geschwister(M, F @ Matrix.Translation((0, 0.08, 1.05)), 1.0)  # noqa: F821
    return parts


def textwand(M):
    """A free-standing wall for Nomai writing (its field is 5.4 x 3.6 m, centred 3.0 m up): a dark slate between two
    pillars, a copper frame, a pointed crown with the twins."""
    parts = [lathe("stufe", [(0, -1.2), (1.0, -1.2), (1.0, 0.18), (0.8, 0.3), (0, 0.3)], M["hull"], 4, smooth=False)]  # noqa: F821
    parts[0].data.transform(Matrix.Diagonal((5.9, 1.35, 1.0, 1.0)) @ Matrix.Rotation(math.pi / 4, 4, "Z"))  # noqa: F821
    parts.append(eased(box("mauer", (6.9, 0.55, 5.0), (0, 0.12, 2.7), M["hull"]), 0.08))  # noqa: F821
    parts.append(box("schiefer", (6.1, 0.12, 4.2), (0, -0.16, 3.0), M["dark"]))  # noqa: F821
    F = frame_at((0, -0.2, 3.0), (0, -1, 0))  # noqa: F821
    for z in (-2.12, 2.12):
        parts.append(tube(f"leiste{z}", [F @ Vector((-3.1, 0.02, z)), F @ Vector((3.1, 0.02, z))], 0.08, M["copper"], res=1, bevel=2))  # noqa: F821
    for s in (-1, 1):
        parts.append(tube(f"seite{s}", [F @ Vector((s * 3.1, 0.02, -2.12)), F @ Vector((s * 3.1, 0.02, 2.12))], 0.08, M["copper"], res=1, bevel=2))  # noqa: F821
        parts += pillar(f"wache{s}", (s * 3.75, 0.1, 0.1), 5.7, 0.36, M, M["nomai_glow"])  # noqa: F821
        parts.append(tube(f"giebel{s}", [Vector((s * 3.45, 0.1, 5.1)), Vector((s * 2.0, 0.1, 5.75)), Vector((s * 0.62, 0.1, 6.2))], 0.14, M["copper"], res=8, bevel=3))  # noqa: F821
        parts.append(nomai_spiral(f"ranke{s}", F @ Matrix.Translation((s * 1.55, 0.05, 2.55)), 0.26, M["copper"], turns=2.3, radius=0.03))  # noqa: F821
    C = frame_at((0, 0.1, 6.45), (0, -1, 0))  # noqa: F821
    parts += [torus("krone", 0.62, 0.09, 0, M["copper"], 40, 8, matrix=C @ FLAT), sphere("zank", 0.24, C @ Vector((0.27, 0, 0.1)), M["ember"], seg=14, rings=8), sphere("stumm", 0.24, C @ Vector((-0.27, 0, -0.1)), M["hull"], seg=14, rings=8)]  # noqa: F821
    parts.append(eased(box("sims", (7.2, 0.8, 0.2), (0, 0.12, 5.2), M["hull"]), 0.05))  # noqa: F821
    return parts


def drei_geschwister(M, C, k):
    """Three worlds on a ring; the third one is only an outline, drawn into a big spiral."""
    parts = [torus("bahn", 0.62 * k, 0.018 * k, 0, M["copper"], 48, 5, matrix=C @ FLAT)]  # noqa: F821
    for i, (a, mat) in enumerate(((150, "ember"), (30, "hull"), (270, None))):
        q = Vector((0.62 * k * math.cos(math.radians(a)), 0.02 * k, 0.62 * k * math.sin(math.radians(a))))  # noqa: F821
        parts.append(torus(f"geschwister{i}", 0.2 * k, 0.022 * k, 0, M["copper" if mat else "nomai_glow"], 28, 5, matrix=C @ Matrix.Translation(q) @ FLAT))  # noqa: F821
        if mat:
            parts.append(sphere(f"kugel{i}", 0.17 * k, C @ q, M[mat], scale=(1, 0.35, 1), seg=16, rings=10))  # noqa: F821
        else:
            parts.append(sphere("kern", 0.07 * k, C @ q, M["iron"], scale=(1, 0.6, 1), seg=12, rings=8))  # noqa: F821
    return parts


def tiefkammer(M, rnd):
    """The deep shelter of Grauwacht: a low, heavy dome without windows. The mural of the three siblings at the back,
    beds along the walls, a table in the middle. Floor at z = 0, radius 10.5; the door's point ends 5.9 m up."""
    R = 10.5
    prof = smooth_profile([(R, 0.0), (R + 0.7, 2.6), (R + 0.3, 5.4), (R - 1.7, 8.0), (R - 5.2, 10.2), (2.4, 11.2), (0.0, 11.5)], 18)  # noqa: F821
    parts = grounded_hall("tief", R, prof, M, 48, [], 16)
    parts += [torus("krone", 3.6, 0.3, 10.7, M["copper"], 64, 8)]  # noqa: F821
    for k in range(8):      # buttresses against the weight of the ash
        a = 90 + 22.5 + 45 * k
        parts.append(fin(f"strebepfeiler{k}", [(R + 0.3, -0.8), (R + 3.4, -0.8), (R + 2.6, 3.4), (R + 0.9, 6.8), (R - 0.6, 7.0)], 0.9, a, M["hull"]))  # noqa: F821
        parts.append(tube(f"strebekante{k}", [polar(R + 3.45, a, -0.2), polar(R + 2.65, a, 3.45), polar(R + 0.9, a, 6.9)], 0.13, M["copper"], res=4, bevel=2))  # noqa: F821
    # the mural
    F = frame_at((0, -R + 0.9, 0.0), (0, 1, 0))  # noqa: F821
    parts.append(eased(lancet_solid("bildwand", 6.6, 6.6, -0.35, 0.12, F, M["dark"]), 0.06))  # noqa: F821
    parts.append(tube("bildrahmen", [F @ Vector((x, 0.14, z)) for x, z in lancet_outline(6.6, 6.6)], 0.14, M["copper"], res=2, bevel=2))  # noqa: F821
    parts += drei_geschwister(M, F @ Matrix.Translation((0, 0.16, 3.1)), 2.1)  # noqa: F821
    parts.append(nomai_spiral("riese", F @ Matrix.Translation((0, 0.14, 3.1)), 0.75, M["nomai_glow"], turns=3.4, radius=0.045))  # noqa: F821
    for s in (-1, 1):       # two crowds reach for each other below the worlds
        for j in range(5):
            q = F @ Vector((s * (2.75 - 0.42 * j), 0.15, 0.35))  # noqa: F821
            parts.append(tube(f"figur{s}{j}", [q, q + UP * (0.55 + 0.1 * (j % 2)), q + UP * 0.8 + Vector((-s * 0.2, 0, 0.12))], 0.045, M["copper"], res=3, bevel=1))  # noqa: F821
            parts.append(sphere(f"kopf{s}{j}", 0.1, q + UP * (0.78 + 0.1 * (j % 2)), M["copper"], scale=(1, 0.5, 1.2), seg=10, rings=6))  # noqa: F821
    # a round table with a lamp, seats, beds, provisions
    parts += [lathe("tisch", [(0, 0), (0.9, 0), (0.9, 0.08), (0.35, 0.25), (0.25, 0.7), (1.5, 0.86), (1.55, 0.96), (0, 0.96)], M["hull"], 32), torus("tischrand", 1.54, 0.05, 0.93, M["copper"], 48, 6),  # noqa: F821
              lathe("lampe", [(0, 0.96), (0.3, 0.96), (0.12, 1.1), (0.08, 1.5), (0.22, 1.6), (0, 1.62)], M["copper"], 16), sphere("lampenlicht", 0.2, (0, 0, 1.85), M["nomai_glow"], seg=14, rings=8)]  # noqa: F821
    for k in range(6):
        parts += stool(f"hocker{k}", polar(2.5, 60 * k + 30), M)  # noqa: F821
    for i, a in enumerate((-15, 20, 195, 160)):
        parts += moved(liege(M), polar(8.0, a), a + 90)  # noqa: F821
    for s in (-1, 1):
        parts += shelf(f"vorrat{s}", polar(9.0, 90 + s * 42 + 180), 90 + s * 42 + 180, M, rnd, w=2.4, h=2.6)  # noqa: F821
    for k in range(6):
        a = 90 + 60 * k + 30
        parts += bracket(f"leuchter{k}", polar(R - 0.05, a, 2.7), a + 180, M)  # noqa: F821
    return turned_round(parts)


def turmhaus(M, r=4.6, H=26.0, style=0, n=8, levels=4, hollow=None):
    """A tower house of Grauwacht. When the ash rose, they built upwards: floor upon floor, and the newest room on top."""
    parts = nomai_house("fuss", (0, 0, 0), r + 0.8, FRONT, M, sides=n, H=5.0, style=style)  # noqa: F821
    z0, r0 = 5.3, r * 0.74
    for k in range(levels):
        z1 = z0 + (H - 5.3) / levels
        r1 = r0 * 0.94
        turn = 180 / n + (k % 2) * 180 / n
        parts.append(_turned(lathe(f"schaft{k}", [(r0, z0 - 0.1), (r1, z1 - 0.7), (r1 + 0.5, z1 - 0.35), (r1 + 0.5, z1), (0, z1)], M["hull"], n, smooth=False), (0, 0, 0), turn))  # noqa: F821
        # a room on every floor: where the wall has broken one looks into it, and steps along its wall lead out again
        seal(parts[-1:])  # noqa: F821
        open_top = hollow is not None and z1 > hollow       # where the tower has snapped: its stairwell
        lo, hi = (max(hollow, z0 - 1.0), z1 + 1.0) if open_top else (z0 + 0.25, z1 - 1.0)
        cut(parts[-1], [_turned(lathe(f"raum{k}", [(0, lo), (r0 - 0.6, lo), (r1 - 0.6, hi), (0, hi)], M["hull"], n, smooth=False), (0, 0, 0), turn)])  # noqa: F821
        lo, hi = max(lo, z0 + 0.25), min(hi, z1 - 1.0)
        for i in range(int((hi - lo) / 0.45)):
            b = turn + 180 / n + 110 * k + 24 * i
            parts.append(box(f"stufe{k}{i}", (0.95, 0.42, 0.12), polar((r1 - 0.6) * math.cos(math.pi / n) - 0.3, b, lo + 0.4 + 0.45 * i), M["hull"], (0, 0, math.radians(b))))  # noqa: F821
        parts.append(_turned(flat_ring(f"schaftband{k}", r1 + 0.42, r1 + 0.62, z1 - 0.28, 0.12, M["copper"], n), (0, 0, 0), turn))  # noqa: F821
        apo = math.cos(math.pi / n)
        for i in range(n):
            a = turn + 360 / n * i
            parts.append(tube(f"kante{k}{i}", [polar(r0 + 0.03, a, z0), polar(r1 + 0.03, a, z1 - 0.7)], 0.1, M["copper"], res=1, bevel=1))  # noqa: F821
            b = a + 180 / n
            if (i + k) % 2 == 0:
                F = frame_at(polar((r0 + r1) / 2 * apo, b, (z0 + z1) / 2 - 1.2), polar(1, b))  # noqa: F821
                parts.append(lancet_solid(f"fenster{k}{i}", 0.7, 1.9, -0.2, 0.06, F, M["dark"]))  # noqa: F821
                parts.append(tube(f"fensterrand{k}{i}", [F @ Vector((x * 1.14, 0.09, z * 1.05)) for x, z in lancet_outline(0.7, 1.9)], 0.06, M["copper"], res=2, bevel=1))  # noqa: F821
        # outside steps wind around the shaft: rungs of copper
        for i in range(9):
            a = -90 + 80 * k + i * 9
            zz = z0 + 0.4 + i * (z1 - z0 - 1.0) / 8
            inner = r1 * apo - 0.18         # rooted in the wall, whether on a corner or in the middle of a side
            parts.append(box(f"tritt{k}{i}", (r0 + 0.9 - inner, 0.36, 0.1), polar((r0 + 0.9 + inner) / 2, a, zz), M["copper"], (0, 0, math.radians(a))))  # noqa: F821
        z0, r0 = z1, r1
    parts += nomai_deck("altan", r0 + 2.6, M, z=H + 0.3, thick=0.7, inlays=(0.55, 0.85))  # noqa: F821
    for i in range(8):
        a = 45 * i
        parts.append(tube(f"kragarm{i}", [polar(r0 * 0.98, a, H - 2.6), polar(r0 + 1.0, a, H - 1.4), polar(r0 + 2.3, a, H - 0.3)], 0.13, M["copper"], res=5, bevel=2))  # noqa: F821
    parts += ring_railing("altangelaender", (0, 0, 0), r0 + 2.35, H + 0.3, M, gaps=[(FRONT % 360, 16)])  # noqa: F821
    parts += nomai_house("stube", (0, 0, H + 0.02), r0 + 0.3, FRONT, M, sides=6 if style else 8, H=3.6, door_w=1.7, door_h=3.0, style=style + 1)  # noqa: F821
    top = H + 0.3 + 3.6 + 1.6
    parts.append(tube("fahnenmast", [(0, 0, top), (0, 0, top + 4.6)], 0.07, M["copper"], res=1, bevel=2))  # noqa: F821
    for j in range(3):      # paper streamers: they showed the children the wind over the ash
        pts = [Vector((0.05 + 0.5 * i, 0.12 * math.sin(i * 1.3 + j), top + 4.4 - 0.55 * j - 0.05 * i * i)) for i in range(6)]  # noqa: F821
        parts.append(raw(f"band{j}", [p + UP * s for p in pts for s in (0.09, -0.09)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(5)], "Stoff", True, 0.02))
    return parts


def markthalle(M, rnd):
    """The market of Grauwacht: an open eight-sided hall of pointed arches with stalls under awnings, a well of light
    in the roof."""
    R, H = 9.5, 6.2
    parts = [lathe("boden", [(0, -1.2), (R + 2.2, -1.2), (R + 2.2, -0.05), (R + 1.4, -0.05), (R + 1.4, 0.2), (0, 0.2)], M["hull"], 8, smooth=False),  # noqa: F821
             flat_ring("bodenband", R + 0.9, R + 1.05, 0.19, 0.05, M["copper"], 8), flat_ring("bodenring", 3.0, 3.15, 0.19, 0.05, M["copper"], 48), flat_ring("bodenlicht", 2.6, 2.7, 0.19, 0.05, M["nomai_glow"], 48)]  # noqa: F821
    heads = []
    for k in range(8):
        a = 45 * k
        parts += pillar(f"saeule{k}", polar(R, a, 0.1), H, 0.42, M)  # noqa: F821
        heads.append(polar(R, a, H * 0.62))  # noqa: F821
    for k in range(8):
        parts += arch_between(f"bogen{k}", heads[k], heads[(k + 1) % 8], H * 0.62, 2.3, M, r=0.17)  # noqa: F821
    zr = H + 0.55
    roof = solidify(lathe("dach", [(R + 1.9, zr), (R + 0.6, zr + 0.8), (5.6, zr + 2.9), (3.0, zr + 4.0)], M["hull"], 8, smooth=False), 0.35)  # noqa: F821
    parts += [roof, flat_ring("traufe", R + 1.7, R + 2.05, zr - 0.06, 0.2, M["copper"], 8)]  # noqa: F821
    for k in range(8):
        a = 45 * k
        parts.append(tube(f"grat{k}", [polar(R + 1.95, a, zr + 0.05), polar(R + 0.6, a, zr + 0.88), polar(5.6, a, zr + 2.98), polar(3.0, a, zr + 4.1)], 0.13, M["copper"], res=3, bevel=2))  # noqa: F821
        parts.append(tube(f"laterne{k}", [polar(2.9, a, zr + 3.9), polar(2.5, a, zr + 5.6)], 0.11, M["copper"], res=1, bevel=2))  # noqa: F821
        parts.append(tube(f"kette{k}", [polar(5.0, a + 22.5, zr + 2.4), polar(5.0, a + 22.5, zr - 0.2)], 0.025, M["copper"], res=1, bevel=1))  # noqa: F821
        parts.append(sphere(f"ampel{k}", 0.2, polar(5.0, a + 22.5, zr - 0.4), M["nomai_glow"], scale=(1, 1, 1.4), seg=12, rings=8))  # noqa: F821
        parts.append(torus(f"ampelring{k}", 0.24, 0.035, zr - 0.4, M["copper"], 20, 5, matrix=Matrix.Translation(polar(5.0, a + 22.5))))  # noqa: F821
    parts += [solidify(lathe("haube", [(3.3, zr + 5.5), (2.4, zr + 6.4), (0.6, zr + 7.2), (0.25, zr + 8.6), (0, zr + 8.9)], M["hull"], 8, smooth=False), 0.18), torus("haubenlicht", 2.3, 0.09, zr + 5.45, M["nomai_glow"], 48, 6)]  # noqa: F821
    for i, a in enumerate((45, 135, 225 - 4, 315 + 4, 90)):      # stalls: a counter, goods and an awning
        F = Matrix.Translation(polar(6.7, a, 0.2)) @ Matrix.Rotation(math.radians(a - 90), 4, "Z")  # noqa: F821
        stall = [eased(box("theke", (3.0, 0.9, 0.12), (0, 0, 0.95), M["hull"]), 0.03), box("thekenband", (3.04, 0.94, 0.05), (0, 0, 0.88), M["copper"])]  # noqa: F821
        for s in (-1, 1):
            stall.append(lathe(f"thekenfuss{s}", [(0, -0.1), (0.4, -0.1), (0.4, 0.06), (0.15, 0.2), (0.13, 0.6), (0.36, 0.9), (0, 0.9)], M["hull"], 14, at=(s * 1.0, 0, 0)))  # noqa: F821
            stall.append(tube(f"stange{s}", [Vector((s * 1.45, 0.5, 0)), Vector((s * 1.45, 0.5, 2.6))], 0.05, M["copper"], res=1, bevel=2))  # noqa: F821
        n = 9
        v = [Vector((-1.7 + 3.4 * x / (n - 1), y, 2.62 - 0.32 * j - 0.1 * math.sin(math.pi * x / (n - 1)) * (j + 1) + 0.03 * math.sin(x * 2.0 + i))) for j, y in enumerate((0.55, -0.25, -1.05)) for x in range(n)]  # noqa: F821
        stall.append(raw("plane", v, [(j * n + x, j * n + x + 1, (j + 1) * n + x + 1, (j + 1) * n + x) for j in range(2) for x in range(n - 1)], "Stoff" if i % 2 else "StoffGrau", True, 0.03))
        for j in range(6):
            x = -1.2 + j * 0.48
            kind = rnd.randrange(3)
            if kind == 0:
                stall.append(lathe(f"krug{j}", [(0, 0), (0.12, 0), (0.2, 0.14), (0.16, 0.32), (0.08, 0.38), (0.12, 0.46), (0, 0.44)], M["copper" if j % 2 else "hull"], 14, at=(x, 0.05, 1.01)))  # noqa: F821
            elif kind == 1:
                stall += [cylinder(f"rolle{j}{t}", 0.07, 0.07, -0.26, 0.26, M["cloth"], 10, matrix=Matrix.Translation((x + dx, 0, 1.08 + dz)) @ Matrix.Rotation(math.pi / 2, 4, "X")) for t, (dx, dz) in enumerate(((0, 0), (0.15, 0), (0.07, 0.13)))]  # noqa: F821
            else:
                stall += [sphere(f"frucht{j}{t}", 0.09, (x + 0.12 * (t % 2), -0.12 + 0.12 * t, 1.1), M["ember" if t == 1 else "hull"], seg=10, rings=6) for t in range(3)]  # noqa: F821
        for o in stall:
            o.data.transform(F)
        parts += stall
    return parts


def brunnen(M):
    """The well on the square: dry since the ash; above it the twins circle each other."""
    parts = [lathe("becken", [(0, -0.8), (3.4, -0.8), (3.4, 0.2), (3.0, 0.2), (2.9, 0.75), (3.15, 0.95), (2.75, 1.0), (2.5, 0.8), (2.3, 0.3), (0, 0.25)], M["hull"], 48),  # noqa: F821
             torus("rand", 3.02, 0.08, 1.0, M["copper"], 64, 6), torus("beckenlicht", 2.42, 0.04, 0.7, M["nomai_glow"], 64, 5),  # noqa: F821
             lathe("saeule", [(0, 0.2), (0.9, 0.2), (0.6, 0.6), (0.3, 1.4), (0.25, 2.8), (0.5, 3.1), (0, 3.2)], M["hull"], 24), turned("asche", [(0, 0.62), (1.2, 0.52), (2.38, 0.4), (2.38, 0.2), (0, 0.2)], "Asche", 40)]  # noqa: F821
    C = Matrix.Translation((0, 0, 4.6)) @ Matrix.Rotation(0.4, 4, "X")  # noqa: F821
    parts += [torus("bahn", 1.5, 0.05, 0, M["copper"], 64, 6, matrix=C), torus("bahn2", 1.72, 0.03, 0, M["nomai_glow"], 64, 5, matrix=C),  # noqa: F821
              sphere("zank", 0.42, C @ Vector((1.5, 0, 0)), M["ember"], seg=18, rings=12), sphere("stumm", 0.46, C @ Vector((-1.5, 0, 0)), mat("Asche"), seg=18, rings=12)]  # noqa: F821
    for s in (-1, 1):
        parts.append(tube(f"halter{s}", [Vector((0, 0, 3.0)), Vector((s * 0.8, 0.1, 3.5)), C @ Vector((s * 1.5, 0, -0.35))], 0.06, M["copper"], res=6, bevel=2))  # noqa: F821
        parts.append(torus(f"fassung{s}", 0.48, 0.045, 0, M["copper"], 28, 5, matrix=C @ Matrix.Translation((s * 1.5, 0, 0))))  # noqa: F821
    for k in range(3):
        parts.append(tube(f"mitte{k}", [Vector((0, 0, 3.1)), C @ (Matrix.Rotation(k * TAU / 3, 4, "Z") @ Vector((0.5, 0, 0.4))), C @ Vector((0, 0, 1.0))], 0.04, M["copper"], res=6, bevel=1))  # noqa: F821
    return parts


def glutwarte(M, rnd):
    """The watch on Zank: a squat house behind a fan of heat shields, a gallery all around and the great eye that looks
    into the crater. Gallery and floor at z = 1.0, reached over a ramp in front."""
    parts = nomai_deck("galerie", 13.0, M, z=1.0, thick=2.4, inlays=(0.62, 0.9), spokes=12)  # noqa: F821
    parts += ring_railing("galeriegelaender", (0, 0, 0), 12.6, 1.0, M, gaps=[(270, 12)])  # noqa: F821
    parts += nomai_house("warte", (0, 0, 0.75), 6.8, FRONT, M, sides=6, H=5.6, tiers=2, style=1)  # noqa: F821
    # the ramp with ribs to walk on
    v = [Vector((x, y, z)) for y, z in ((-12.4, 1.02), (-19.5, -0.15), (-19.5, -1.4), (-12.4, -1.4)) for x in (-2.0, 2.0)]  # noqa: F821
    parts.append(raw("rampe", v, [(0, 2, 3, 1), (2, 4, 5, 3), (4, 6, 7, 5), (6, 0, 1, 7), (0, 6, 4, 2), (1, 3, 5, 7)], "NomaiHuelle"))
    for k in range(8):
        t = (k + 0.5) / 8
        parts.append(box(f"rampenrippe{k}", (3.5, 0.1, 0.06), (0, -12.6 - 6.7 * t, 1.0 - 1.12 * t), M["copper"], (math.atan2(1.17, 7.1), 0, 0)))  # noqa: F821
    for s in (-1, 1):
        parts.append(tube(f"rampenrand{s}", [Vector((s * 2.0, -12.6, 1.08)), Vector((s * 2.0, -19.4, -0.05))], 0.09, M["copper"], res=1, bevel=2))  # noqa: F821
        parts += pillar(f"rampenlicht{s}", (s * 2.8, -18.6, -0.6), 3.6, 0.3, M, M["nomai_glow"])  # noqa: F821
    # heat shields behind the house, towards the crater: a fan of blades, scorched, on struts
    for k in range(9):
        a = 90 + (k - 4) * 19
        F = frame_at(polar(11.6, a, 0.8), polar(1, a)) @ Matrix.Rotation(-0.16, 4, "X")  # noqa: F821
        h = 8.6 - 0.42 * abs(k - 4) * 1.6
        parts.append(eased(lancet_solid(f"schild{k}", 3.3, h, -0.14, 0.14, F, M["iron"]), 0.05))  # noqa: F821
        parts.append(tube(f"schildrand{k}", [F @ Vector((x * 1.02, 0, z * 1.01)) for x, z in lancet_outline(3.3, h)], 0.14, M["copper"], res=2, bevel=2))  # noqa: F821
        parts.append(tube(f"schildrippe{k}", [F @ Vector((0, -0.2, 0.1)), F @ Vector((0, -0.2, h * 0.92))], 0.1, M["copper"], res=1, bevel=2))  # noqa: F821
        for j in range(3):
            parts.append(tube(f"schildfeder{k}{j}", [F @ Vector((-1.35 + 0.1 * j, -0.17, 1.2 + 1.7 * j)), F @ Vector((0, -0.2, 2.0 + 1.7 * j)), F @ Vector((1.35 - 0.1 * j, -0.17, 1.2 + 1.7 * j))], 0.05, M["copper"], res=4, bevel=1))  # noqa: F821
        parts.append(tube(f"schildstrebe{k}", [polar(8.9, a, 1.0), F @ Vector((0, -0.2, 3.4))], 0.12, M["copper"], res=1, bevel=2))  # noqa: F821
    # the eye: a long glass on a fork, set beside the house, that looks between two shields
    Q = Matrix.Translation((8.7, 3.4, 1.0))  # noqa: F821
    eye = [lathe("sockel", [(0, 0), (1.3, 0), (1.3, 0.16), (0.8, 0.4), (0.45, 1.2), (0.55, 1.9), (0, 1.95)], M["hull"], 28), torus("sockelring", 1.0, 0.07, 0.32, M["copper"], 36, 6)]  # noqa: F821
    T = Matrix.Translation((0, 0, 2.9)) @ Matrix.Rotation(math.radians(-28), 4, "Z") @ Matrix.Rotation(math.radians(-62), 4, "X")  # noqa: F821
    for s in (-1, 1):
        eye.append(tube(f"gabel{s}", [Vector((0, 0, 1.8)), Vector((s * 0.75, 0, 2.2)), Vector((s * 0.72, 0, 2.95))], 0.11, M["copper"], res=6, bevel=2))  # noqa: F821
    eye += [lathe("rohr", [(0, -2.2), (0.3, -2.2), (0.36, -1.6), (0.5, -0.4), (0.62, 1.2), (0.85, 2.6), (0.85, 2.9), (0.7, 2.9), (0.6, 2.3), (0, 2.2)], M["hull"], 28), sphere("linse", 0.6, T @ Vector((0, 0, 2.35)), M["ember"], seg=18, rings=10)]  # noqa: F821
    eye[-2].data.transform(T)
    for k, (r, z) in enumerate(((0.4, -1.6), (0.54, -0.3), (0.64, 1.0), (0.88, 2.75))):
        eye.append(torus(f"rohrring{k}", r, 0.06, z, M["copper"], 32, 6, matrix=T))  # noqa: F821
    for o in eye:
        o.data.transform(Q)
    parts += eye
    # inside: one long desk, shelves, a bed
    inner = console("pult", 3.7, 90, 62, M, rnd, z=1.05, kind=2) + shelf("regal", Vector((-4.0, 1.4, 1.05)), 160, M, rnd, w=2.2, h=2.4) + moved(liege(M), (3.9, -0.9, 1.05), 90)  # noqa: F821
    return parts + inner


def landeplatz(M):
    """The landing place on the rim: a broad deck with a compass of copper, pylons with lights, a bent mast with a
    wind bag. Top at z = 0.4."""
    parts = nomai_deck("deck", 14.0, M, z=0.4, thick=2.2, spokes=16, inlays=(0.36, 0.6, 0.86))  # noqa: F821
    parts.append(lathe("stufe", [(14.2, -1.2), (16.0, -1.2), (16.0, 0.12), (14.2, 0.12)], M["hull"], 96, closed=True, smooth=False))  # noqa: F821
    for k in range(8):
        a = 22.5 + 45 * k
        parts += pillar(f"pylon{k}", polar(15.1, a, 0.1), 4.6, 0.36, M, M["nomai_glow"])  # noqa: F821
        parts.append(raw(f"pfeil{k}", [polar(9.7, a - 4, 0.42), polar(9.7, a + 4, 0.42), polar(7.2, a, 0.42), polar(9.7, a - 4, 0.47), polar(9.7, a + 4, 0.47), polar(7.2, a, 0.47)],  # noqa: F821
                         [(2, 1, 0), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], "NomaiKupfer"))
    parts += ring_railing("gelaender", (0, 0, 0), 15.75, 0.12, M, gaps=[(0, 14), (90, 14), (180, 14), (270, 22)])  # noqa: F821
    m = polar(14.9, 112, 0.1)  # noqa: F821
    parts += [tube("mast", [m, m + UP * 4, m + Vector((0.4, 0.2, 7.4)), m + Vector((1.3, 0.5, 8.6))], 0.14, M["copper"], res=8, bevel=2), torus("sackring", 0.5, 0.05, 0, M["copper"], 28, 5, matrix=Matrix.Translation(m + Vector((1.6, 0.6, 8.6))) @ Matrix.Rotation(math.pi / 2, 4, "Y"))]  # noqa: F821
    rings = []
    for k in range(7):
        c, r = m + Vector((1.6 + 0.62 * k, 0.6 + 0.1 * k, 8.6 - 0.07 * k * k)), 0.48 - 0.045 * k  # noqa: F821
        rings.append([c + Vector((0, math.cos(j * TAU / 12) * r, math.sin(j * TAU / 12) * r)) for j in range(12)])  # noqa: F821
    parts.append(raw("windsack", [p for ring in rings for p in ring], [(k * 12 + j, k * 12 + (j + 1) % 12, (k + 1) * 12 + (j + 1) % 12, (k + 1) * 12 + j) for k in range(6) for j in range(12)], "Stoff", True, 0.02))
    return parts


def boje(M):
    """A guide buoy in the clouds of Schwermut, 9 m tall, floating around z = 0: a drop with fins, a cage with a lamp,
    below it a chain of weights. The arrow ring on its waist points down."""
    prof = smooth_profile([(0.02, -2.4), (0.6, -1.5), (1.15, -0.2), (1.2, 0.8), (0.85, 1.9), (0.55, 2.4), (0.55, 2.7), (0, 2.7)], 20)  # noqa: F821
    parts = [lathe("leib", prof, M["hull"], 36), torus("taille", 1.2, 0.09, 0.4, M["copper"], 48, 6), torus("ader", 1.24, 0.05, 0.1, M["nomai_glow"], 48, 6), torus("hals", 0.6, 0.09, 2.6, M["copper"], 32, 6)]  # noqa: F821
    for k in range(5):
        a = 72 * k
        parts.append(tube(f"kaefig{k}", [polar(0.5, a, 2.6), polar(0.95, a, 3.4), polar(0.7, a, 4.4), polar(0.06, a, 5.0)], 0.06, M["copper"], res=6, bevel=2))  # noqa: F821
        parts.append(fin(f"flosse{k}", [(0.95, 1.2), (2.1, 1.6), (2.5, 0.2), (1.9, -0.9), (1.05, -0.5)], 0.12, a + 36, M["hull"]))  # noqa: F821
        parts.append(tube(f"flossenrand{k}", [polar(1.0, a + 36, 1.25), polar(2.12, a + 36, 1.65), polar(2.55, a + 36, 0.2), polar(1.93, a + 36, -0.95)], 0.06, M["copper"], res=4, bevel=1))  # noqa: F821
        d = polar(1.17, a, -0.45)  # noqa: F821
        parts.append(raw(f"abwaerts{k}", [d + polar(0.12, a) + p for p in (polar(0.2, a + 90), polar(0.2, a - 90), UP * -0.55 - polar(0.12, a))] + [d + p for p in (polar(0.2, a + 90), polar(0.2, a - 90), UP * -0.55 - polar(0.2, a))], [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], "NomaiLeuchten"))  # noqa: F821
    parts += [sphere("lampe", 0.52, (0, 0, 3.55), M["lit"], scale=(1, 1, 1.3), seg=20, rings=12), lathe("spitze", [(0, 4.9), (0.2, 4.95), (0.07, 5.3), (0.05, 6.2), (0, 6.4)], M["copper"], 14)]  # noqa: F821
    z = -2.4
    for k in range(3):
        parts.append(tube(f"kette{k}", [Vector((0, 0, z)), Vector((0.05, 0.03, z - 0.7))], 0.045, M["copper"], res=1, bevel=1))  # noqa: F821
        parts.append(sphere(f"gewicht{k}", 0.24 - 0.05 * k, (0.05, 0.03, z - 0.85), M["copper" if k % 2 else "iron"], scale=(1, 1, 1.3), seg=14, rings=8))  # noqa: F821
        z -= 1.05
    return parts


def windmesser(M):
    """Distel's wind gauge on the core, 8 m tall, pointing up into the eye: a stepped foot, a mast in three pieces, a wheel of cups
    with one arm torn off, a vane, and a ring of eight little sails that shows how the wind turns."""
    parts = [lathe("fuss1", [(0.0, -0.5), (2.0, -0.5), (2.0, 0.22), (1.86, 0.32), (0.0, 0.32)], M["hull"], 8), lathe("fuss2", [(0.0, 0.2), (1.45, 0.2), (1.45, 0.62), (1.3, 0.74), (0.0, 0.74)], M["hull"], 8), torus("fussring", 1.62, 0.06, 0.34, M["nomai_glow"], 48, 6),  # noqa: F821
             lathe("mast", [(0.0, 0.5), (0.5, 0.6), (0.34, 1.0), (0.24, 1.7), (0.2, 3.2), (0.27, 3.3), (0.27, 3.5), (0.16, 3.6), (0.13, 5.4), (0.2, 5.5), (0.2, 5.75), (0.1, 5.85), (0.08, 7.3), (0.0, 7.4)], M["copper"], 20)]  # noqa: F821
    for k in range(4):
        a = 45 + 90 * k
        parts.append(tube(f"strebe{k}", [polar(1.2, a, 0.6), polar(0.75, a, 1.5), polar(0.16, a, 2.6)], 0.07, M["copper"], res=6, bevel=2))  # noqa: F821
        parts.append(sphere(f"niete{k}", 0.13, polar(1.2, a, 0.68), M["hull"], seg=12, rings=8))  # noqa: F821
    # the wheel of cups: four arms, the last one is a stump
    for k in range(4):
        a = 20 + 90 * k
        end = 1.55 if k < 3 else 0.55
        parts.append(tube(f"arm{k}", [polar(0.1, a, 5.62), polar(end * 0.6, a, 5.7), polar(end, a, 5.62 if k < 3 else 5.35)], 0.05, M["copper"], res=5, bevel=2))  # noqa: F821
        if k < 3:
            cup = lathe(f"schale{k}", [(0.0, -0.36), (0.2, -0.3), (0.34, -0.12), (0.38, 0.06), (0.33, 0.06), (0.29, -0.1), (0.16, -0.25), (0.0, -0.3)], M["hull"], 20)  # noqa: F821
            cup.data.transform(Matrix.Rotation(math.pi / 2, 4, "X"))  # noqa: F821
            parts.append(at(cup, tuple(polar(1.62, a, 5.62)), (0, 0, math.radians(a))))  # noqa: F821
    # the ring of sails
    parts.append(torus("segelring", 1.15, 0.05, 3.4, M["copper"], 56, 6))  # noqa: F821
    for k in range(8):
        a = 45 * k
        if k % 2 == 0:
            parts.append(tube(f"speiche{k}", [polar(0.2, a, 3.4), polar(1.15, a, 3.4)], 0.04, M["copper"], res=2, bevel=1))  # noqa: F821
        if k != 5:
            parts.append(fin(f"segel{k}", [(1.13, 3.42), (1.75, 3.3 + 0.05 * (k % 3)), (1.62, 4.15 - 0.12 * (k % 2)), (1.13, 4.0)], 0.05, a, M["hull" if k % 3 else "copper"]))  # noqa: F821
    # the vane, and the light on top
    parts += [fin("fahne", [(0.05, 6.35), (1.3, 6.1), (1.75, 6.55), (1.3, 7.0), (0.05, 6.75)], 0.06, 200, M["hull"]), fin("pfeil", [(0.05, 6.45), (0.7, 6.45), (0.7, 6.25), (1.1, 6.55), (0.7, 6.85), (0.7, 6.65), (0.05, 6.65)], 0.06, 20, M["copper"]),  # noqa: F821
              sphere("auge", 0.2, (0, 0, 7.5), M["nomai_glow"], seg=18, rings=12), torus("augenring", 0.3, 0.04, 7.42, M["copper"], 28, 6)]  # noqa: F821
    for k in range(3):
        a = 120 * k + 15
        parts.append(tube(f"halter{k}", [polar(0.05, a, 7.2), polar(0.3, a, 7.42)], 0.03, M["copper"], res=2, bevel=1))  # noqa: F821
    return parts


# ------------------------------------------------------------------------------------------ nature
def eisenkristalle(rnd, n, h):
    """Blades of meteoric iron: flat crystals pushed through each other."""
    parts = []
    for i in range(n):
        a = rnd.uniform(0, TAU)  # noqa: F821
        r = 0 if i == 0 else rnd.uniform(0.1, 0.32) * h
        d = Vector((math.cos(a) * 0.5 * (i > 0), math.sin(a) * 0.5 * (i > 0), 1.0))  # noqa: F821
        ob = spike(f"klinge{i}", (0, 0, 0), (0, 0, 1), h * (1.0 if i == 0 else rnd.uniform(0.4, 0.8)), h * rnd.uniform(0.1, 0.15), "Eisen" if i % 3 else "EisenRost", rnd, sides=4, tip=0.8)  # noqa: F821
        ob.data.transform(Matrix.Diagonal((1.0, 0.45, 1.0, 1.0)))  # noqa: F821
        at(ob, (math.cos(a) * r, math.sin(a) * r, -0.15 * h), (0, 0, rnd.uniform(0, 3)))  # noqa: F821
        ob.data.transform(Matrix.Translation((0, 0, 0)) @ UP.rotation_difference(d.normalized()).to_matrix().to_4x4())  # noqa: F821
        parts.append(ob)
    for i in range(n):
        a, r = rnd.uniform(0, TAU), rnd.uniform(0.35, 0.6) * h  # noqa: F821
        parts.append(at(boulder(f"brocken{i}", 0.09 * h, "Eisen", rnd, (1.2, 0.9, 0.7), cuts=14, sub=2, rough=0.05), (math.cos(a) * r, math.sin(a) * r, 0.0), (0, 0, a)))  # noqa: F821
    return parts


def ringbrocken(rnd, kind):
    """A lump of the third sibling, about 2 m in radius and whole on every side: a crust of torn rock with dents from the others,
    split open in one place so that the iron shows, and blades of iron that grew out of it."""
    shape = ((1.3, 0.95, 0.8), (1.6, 0.75, 0.9), (1.0, 1.1, 0.95))[kind]
    ball = lambda: Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()  # noqa: E731,F821
    o, gash = Vector((rnd.uniform(0, 99), rnd.uniform(0, 99), rnd.uniform(0, 99))), ball()  # noqa: F821
    chips, dents = [(ball(), rnd.uniform(0.72, 1.0)) for _ in range(16)], [(ball(), rnd.uniform(0.16, 0.42)) for _ in range(9)]

    def crust(name, r, slot, iron):
        bm = bmesh.new()  # noqa: F821
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)  # noqa: F821
        for v in bm.verts:
            n = v.co.normalized()
            h = 1 + 0.42 * noise.noise(n * 1.4 + o) + 0.24 * noise.noise(n * 3.3 + o) + 0.10 * noise.noise(n * 7.5 + o)  # noqa: F821
            if not iron:
                for d, w in dents:      # a bowl with a raised rim
                    x = (n - d).length / w
                    h -= 0.30 * w * max(0, 1 - x * x) - 0.10 * w * math.exp(-((x - 1.1) / 0.25) ** 2)
                h -= 0.34 * max(0, 1 - ((n - gash).length / 0.62) ** 2) ** 0.5
            q = n * h
            for d, far in chips:
                q -= d * max(0, q.dot(d) - far) * 0.9
            v.co = Vector((q.x * shape[0], q.y * shape[1], q.z * shape[2])) * r  # noqa: F821
        return link(name, bm, mat(slot), smooth=False)  # noqa: F821

    parts = [crust("kruste", 1.75, "Basalt" if kind != 1 else "Fels", False), crust("eisen", 1.52, "Eisen", True)]
    g = Vector((gash.x * shape[0], gash.y * shape[1], gash.z * shape[2]))  # noqa: F821
    for i in range(5):
        p, d = g * 0.9 + ball() * 0.45, (gash + ball() * 0.75).normalized()
        parts.append(spike(f"klinge{i}", tuple(p), tuple(d), rnd.uniform(0.7, 1.5), rnd.uniform(0.13, 0.27), "Eisen" if i % 3 else "EisenRost", rnd, sides=4, tip=0.75))  # noqa: F821
    for i in range(3 + kind):       # stones that came to rest on it
        d = ball()
        parts.append(at(boulder(f"stein{i}", rnd.uniform(0.2, 0.42), ("Basalt", "EisenRost", "Fels")[i % 3], rnd, (1.2, 0.9, 0.8), cuts=12, sub=2, rough=0.2, foot=9), (d.x * shape[0] * 1.6, d.y * shape[1] * 1.6, d.z * shape[2] * 1.6), (rnd.uniform(0, 3), 0, rnd.uniform(0, 3))))  # noqa: F821
    return parts


def eisenstufen(rnd):
    """Iron that has grown in steps, like bismuth: square terraces around a hollow."""
    parts = []
    for i in range(4):
        q = Matrix.Translation((rnd.uniform(-1.2, 1.2) * (i > 0), rnd.uniform(-1.2, 1.2) * (i > 0), -0.3)) @ Matrix.Rotation(rnd.uniform(0, 3), 4, "Z") @ Matrix.Rotation(rnd.uniform(-0.3, 0.3), 4, "X")  # noqa: F821
        s = 1.7 if i == 0 else rnd.uniform(0.6, 1.1)
        for k in range(6):
            w, t = s * (1 - 0.13 * k), 0.13 * s
            for j, (dx, dy, lx, ly) in enumerate(((0, 1, 1, 0), (0, -1, 1, 0), (1, 0, 0, 1), (-1, 0, 0, 1))):
                if (k + j + i) % 5 == 4:
                    continue
                o = box(f"stufe{i}{k}{j}", (2 * w * lx + t, 2 * w * ly + t, 0.24 * s + 0.2 * s * k), (dx * w, dy * w, 0.12 * s + 0.1 * s * k), mat("Eisen" if (i + k) % 3 else "EisenRost"))  # noqa: F821
                o.data.transform(q)
                parts.append(o)
    return parts


def aschewehe(rnd):
    """A drift of ash, long and low, with a sharp crest; it lies against walls."""
    n, m = 26, 14
    v = []
    for j in range(m):
        y = j / (m - 1)
        for i in range(n):
            x = i / (n - 1) * 2 - 1
            crest = 0.62 + 0.12 * math.sin(x * 3 + 1)
            prof = (y / crest) ** 1.7 if y < crest else max(0.0, 1 - (y - crest) / (1 - crest)) ** 0.8
            h = 1.5 * prof * max(0.0, 1 - x * x) ** 0.8
            h += 0.05 * math.sin(y * 34 + 3 * x) * prof + 0.09 * noise.noise(Vector((x * 4, y * 4, 1.7)))  # noqa: F821
            v.append((x * 5.0 * (1 - 0.15 * y), (y - 0.5) * 4.4 + 0.7 * x * x, 1.25 * h - 0.5))
    f = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(m - 1) for i in range(n - 1)]
    k = len(v)
    v += [(x, y, -1.0) for x, y, _ in v]
    f += [tuple(k + q for q in reversed(t)) for t in f]
    rim = [i for i in range(n)] + [j * n + n - 1 for j in range(1, m)] + [(m - 1) * n + i for i in range(n - 2, -1, -1)] + [j * n for j in range(m - 2, 0, -1)]
    f += [(a, k + a, k + b, b) for a, b in zip(rim, rim[1:] + rim[:1])]
    return [raw("wehe", v, f, "Asche", True)] + [at(boulder(f"s{i}", rnd.uniform(0.15, 0.35), "Fels", rnd, sub=2), (rnd.uniform(-3.5, 3.5), rnd.uniform(-1.2, 1.4), 0.25)) for i in range(5)]  # noqa: F821


def truemmer(rnd, M):
    """What Zank's stones have made of a house: a corner of wall, roof slabs, a bent rib, ash in between."""
    parts = [at(boulder(f"quader{i}", rnd.uniform(0.35, 0.95), "NomaiHuelle", rnd, (1.5, 0.85, 0.55), cuts=16, sub=2, rough=0.04), (rnd.uniform(-3.2, 3.2), rnd.uniform(-2.4, 2.4), 0.12), (rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4), rnd.uniform(0, 3))) for i in range(16)]  # noqa: F821
    for s, h in ((-1, 3.4), (1, 2.1)):
        w = raw(f"wand{s}", [(0, 0, -0.6), (3.2, 0, -0.6), (3.2, 0, h * 0.35), (2.5, 0, h * 0.42), (2.2, 0, h * 0.75), (1.2, 0, h * 0.7), (0.8, 0, h), (0, 0, h * 1.08)], [tuple(range(8))], "NomaiHuelle", thick=0.4)
        parts.append(at(w, (0.4, 1.4, 0), (0, 0, 0.3 if s > 0 else 2.0)))  # noqa: F821
    for i in range(3):
        x = -1.5 + 1.5 * i
        parts.append(tube(f"rippe{i}", [Vector((x, -1.6, -0.2)), Vector((x + 0.3, -1.2, 1.6 - 0.3 * i)), Vector((x + 0.9, -0.2, 2.3 - 0.5 * i)), Vector((x + 1.4, 0.7, 1.7 - 0.6 * i))], 0.13, M["copper"], res=6, bevel=2))  # noqa: F821
    parts.append(at(aschewehe(rnd)[0], (0, 0.4, 0), (0, 0, 0.4), 0.72))  # noqa: F821
    return parts


def anbau(M, key, half, H, rnd):
    """What makes each house of Grauwacht its own: an arbour, a side chamber, a stove with a tall flue, a pottery."""
    parts = []
    x0 = half + 1.45
    if key == "1":          # an arbour with a cloth roof, a bench swing below it
        for i, (x, y) in enumerate(((x0 + 0.5, -2.2), (x0 + 0.5, 2.0), (x0 + 3.6, -2.2), (x0 + 3.6, 2.0))):
            parts += pillar(f"laube{i}", (x, y, -0.4), 3.6, 0.18, M)  # noqa: F821
        for i, y in enumerate((-2.2, 2.0)):
            parts.append(tube(f"laubenbogen{i}", [Vector((x0 + 0.5, y, 2.7)), Vector((x0 + 2.05, y, 3.6)), Vector((x0 + 3.6, y, 2.7))], 0.08, M["copper"], res=8, bevel=2))  # noqa: F821
        n = 9
        v = [Vector((x0 + 0.2 + 3.7 * i / (n - 1), y, 2.75 + 0.95 * math.sin(math.pi * i / (n - 1)) - 0.12 * (y == -0.1))) for y in (-2.6, -0.1, 2.4) for i in range(n)]  # noqa: F821
        parts.append(raw("laubentuch", v, [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(2) for i in range(n - 1)], "Stoff", True, 0.03))
        parts.append(eased(box("schaukel", (0.5, 2.4, 0.09), (x0 + 2.05, -0.1, 0.55), M["hull"]), 0.03))  # noqa: F821
        for y in (-1.2, 1.0):
            parts.append(tube(f"seil{y}", [Vector((x0 + 2.05, y, 0.55)), Vector((x0 + 2.05, y, 3.55))], 0.025, M["copper"], res=1, bevel=1))  # noqa: F821
        parts.append(tube("firststange", [Vector((x0 + 2.05, -2.6, 3.58)), Vector((x0 + 2.05, 2.4, 3.58))], 0.06, M["copper"], res=1, bevel=2))  # noqa: F821
    elif key == "2":        # a round side chamber with a pointed roof
        c = (half + 2.0, 0.6, 0)
        parts += [lathe("kammer", [(0, -0.45), (2.5, -0.45), (2.5, 0.2), (2.15, 0.3), (1.95, 2.9), (0, 2.9)], M["hull"], 24, at=c), lathe("kammerdach", [(2.45, 2.85), (1.9, 3.3), (0.7, 4.6), (0.15, 5.6), (0, 5.7)], M["hull"], 24, at=c),  # noqa: F821
                  torus("kammerband", 2.42, 0.08, 2.88, M["copper"], 48, 6, matrix=Matrix.Translation(c)), torus("kammersockel", 2.4, 0.06, 0.24, M["copper"], 48, 6, matrix=Matrix.Translation(c)), sphere("kammerlicht", 0.16, (c[0], c[1], 5.85), M["nomai_glow"], seg=12, rings=8)]  # noqa: F821
        for i in range(3):
            az = -75 + 60 * i
            F = frame_at(Vector(c) + polar(2.03, az, 1.0), polar(1, az))  # noqa: F821
            parts.append(lancet_solid(f"kammerfenster{i}", 0.7, 1.5, -0.2, 0.06, F, M["dark"]))  # noqa: F821
            parts.append(tube(f"kammerrand{i}", [F @ Vector((x * 1.14, 0.09, z * 1.05)) for x, z in lancet_outline(0.7, 1.5)], 0.055, M["copper"], res=2, bevel=1))  # noqa: F821
        for i in range(8):
            parts.append(tube(f"kammergrat{i}", [Vector(c) + polar(2.42, 45 * i, 2.9), Vector(c) + polar(1.92, 45 * i, 3.34), Vector(c) + polar(0.72, 45 * i, 4.64), Vector(c) + polar(0.16, 45 * i, 5.6)], 0.05, M["copper"], res=3, bevel=1))  # noqa: F821
    elif key == "3":        # a stove outside with a tall bent flue, wood of ash trees beside it
        c = (half + 0.8, 0.9, 0)
        parts += [lathe("ofen", [(0, -0.45), (1.1, -0.45), (1.15, 0.5), (0.95, 1.5), (0.5, 2.1), (0.42, 2.4), (0, 2.4)], M["hull"], 20, at=c), torus("ofenband", 1.12, 0.07, 0.75, M["copper"], 36, 6, matrix=Matrix.Translation(c)),  # noqa: F821
                  tube("rohr", [Vector((c[0], c[1], 2.2)), Vector((c[0] + 0.1, c[1], 4.4)), Vector((c[0] - 0.25, c[1], 7.4)), Vector((c[0], c[1], 10.6))], 0.3, M["copper"], res=8, bevel=3), lathe("rohrhaube", [(0.7, 10.5), (0.55, 10.9), (0.1, 11.4), (0, 11.4)], M["copper"], 16, at=(c[0], c[1], 0.1))]  # noqa: F821
        for i, z in enumerate((3.4, 5.3, 7.2, 9.0)):
            parts.append(torus(f"rohrring{i}", 0.36, 0.05, z, M["copper"], 24, 5, matrix=Matrix.Translation((c[0] - 0.02 - 0.05 * i, c[1], 0))))  # noqa: F821
        E = frame_at(Vector(c) + polar(1.1, -20, 0.1), polar(1, -20))  # noqa: F821
        parts += [lancet_solid("ofentuer", 0.75, 0.95, -0.2, 0.06, E, M["ember"]), tube("ofenrand", [E @ Vector((x * 1.12, 0.1, z * 1.06)) for x, z in lancet_outline(0.75, 0.95)], 0.05, M["copper"], res=2, bevel=1)]  # noqa: F821
        for i in range(9):
            j, k = i % 4, i // 4
            parts.append(cylinder(f"scheit{i}", 0.12, 0.1, -0.7, 0.7, M["dark"], 8, matrix=Matrix.Translation((c[0] + 0.4 + 0.25 * j, c[1] - 2.6, -0.02 + 0.2 * k)) @ Matrix.Rotation(math.pi / 2, 4, "X")))  # noqa: F821
    else:                   # a pottery: wheel, shelf with jugs, awning on two bent poles
        c = Vector((x0 + 1.4, 0.2, 0))  # noqa: F821
        parts += [lathe("scheibe", [(0, -0.45), (0.8, -0.45), (0.8, 0.1), (0.2, 0.2), (0.15, 0.75), (0.6, 0.82), (0.6, 0.9), (0, 0.9)], M["hull"], 24, at=c), torus("scheibenrand", 0.6, 0.035, 0.87, M["copper"], 32, 5, matrix=Matrix.Translation(c)),  # noqa: F821
                  lathe("rohling", [(0, 0.88), (0.2, 0.88), (0.32, 1.1), (0.22, 1.35), (0.27, 1.45), (0, 1.38)], M["cloth"], 18, at=c)]  # noqa: F821
        parts += stool("toepfersitz", c + Vector((0.1, -1.25, -0.1)), M)  # noqa: F821
        for i in range(7):
            q = c + Vector((-0.9 + 0.42 * (i % 5) + 0.1 * (i // 5), 1.35 - 0.45 * (i // 5), -0.25))  # noqa: F821
            k = rnd.uniform(0.8, 1.5)
            parts.append(lathe(f"krug{i}", [(0, 0), (0.14 * k, 0), (0.26 * k, 0.25 * k), (0.2 * k, 0.5 * k), (0.1 * k, 0.58 * k), (0.15 * k, 0.7 * k), (0, 0.66 * k)], M["copper" if i % 3 == 0 else "hull"], 14, at=q))  # noqa: F821
        for s in (-1, 1):
            parts.append(tube(f"vordachstange{s}", [c + Vector((1.5, s * 1.9, -0.45)), c + Vector((1.55, s * 1.9, 1.7)), c + Vector((1.1, s * 1.9, 2.75)), Vector((half * 0.93, s * 1.5, 3.3))], 0.07, M["copper"], res=8, bevel=2))  # noqa: F821
        n = 7
        v = [Vector((half * 0.93, -1.5 + 3.0 * i / (n - 1), 3.32)) for i in range(n)] + [c + Vector((0.4, -1.8 + 3.6 * i / (n - 1), 2.95 - 0.12 * math.sin(math.pi * i / (n - 1)))) for i in range(n)] + [c + Vector((1.7, -2.05 + 4.1 * i / (n - 1), 2.1 - 0.1 * (i % 2))) for i in range(n)]  # noqa: F821
        parts.append(raw("vordach", v, [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(2) for i in range(n - 1)], "StoffGrau", True, 0.03))
    return parts


def haus(M, key):
    sides, r, H, tiers, style = {"1": (6, 5.4, 4.8, 2, 0), "2": (8, 5.8, 4.8, 1, 1), "3": (4, 5.0, 4.6, 2, 1), "4": (5, 5.2, 5.2, 1, 2)}[key]
    parts = nomai_house("haus", (0, 0, 0), r, FRONT, M, sides=sides, H=H, tiers=tiers, style=style)  # noqa: F821
    rnd = random.Random(int(key) * 7)
    half = r * math.cos(math.pi / sides)
    # lived in: bed, table with two seats, a shelf; outside a bench, jars, lamps beside the door, spirals on the walls
    parts += moved(liege(M), (-half * 0.48, half * 0.28, 0.3), 90)
    parts += [lathe("tisch", [(0, 0.3), (0.5, 0.3), (0.2, 0.45), (0.15, 0.9), (0.85, 1.05), (0.85, 1.12), (0, 1.12)], M["hull"], 24, at=(half * 0.38, 0, 0)), torus("tischrand", 0.85, 0.03, 1.1, M["copper"], 32, 5, matrix=Matrix.Translation((half * 0.38, 0, 0)))]  # noqa: F821
    for s in (-1, 1):
        parts += stool(f"sitz{s}", Vector((half * 0.38, s * 1.35, 0.3)), M)  # noqa: F821
    parts += shelf("regal", Vector((half * 0.1, half * 0.72, 0.3)), 90, M, rnd, w=1.8, h=2.3, d=0.5)  # noqa: F821
    front = -(r + 1.45) * math.cos(math.pi / sides)      # outer edge of the plinth
    parts += [eased(box("bank", (2.0, 0.5, 0.12), (2.6, front - 0.75, 0.5), M["hull"]), 0.03)]  # noqa: F821
    for s in (-1, 1):
        parts.append(box(f"bankfuss{s}", (0.14, 0.42, 0.95), (2.6 + s * 0.75, front - 0.75, 0.0), M["copper"]))  # noqa: F821
    for i, (x, k) in enumerate(((-2.5, 1.0), (-3.3, 0.72), (-2.75, 0.55))):
        y = front - 0.75 - 0.75 * (i == 2)
        parts += [lathe(f"tonne{i}", [(0, -0.45), (0.42 * k, -0.45), (0.55 * k, 0.4 * k), (0.42 * k, 0.95 * k), (0.5 * k, 1.05 * k), (0.4 * k, 1.0 * k), (0, 0.9 * k)], M["hull"], 20, at=(x, y, 0)), torus(f"tonnenband{i}", 0.55 * k, 0.04, 0.4 * k, M["copper"], 28, 5, matrix=Matrix.Translation((x, y, 0)))]  # noqa: F821
    door = min(2.6, half * 0.7) / 2 + 0.75
    if half * math.tan(math.pi / sides) > door + 0.3:
        parts += bracket("tuerlampe", Vector((-door, -half * 0.985, 2.6)), -90, M)  # noqa: F821
    for i in range(1, sides):       # a carved frieze under the cornice, a big spiral on every other wall
        az = FRONT + i * 360 / sides
        w = half * math.tan(math.pi / sides) * 0.8
        F = frame_at(polar(half * 0.915, az, 0.3 + H * 0.86), polar(1, az))  # noqa: F821
        parts.append(tube(f"fries{i}", [F @ Vector((x * w, 0.06, 0.13 * math.sin(x * w * 5.2))) for x in [j / 16 - 1 for j in range(33)]], 0.04, M["copper"], res=1, bevel=1))  # noqa: F821
    return parts + anbau(M, key, half, H, rnd)


def schule(M):
    parts = nomai_house("schule", (0, 0, 0), 7.0, FRONT, M, sides=8, H=5.4, tiers=2, style=0)  # noqa: F821
    parts += moved(tafel(M), (0, 4.2, 0.3), 0)
    for row in range(2):
        for i in range(4 - row):
            q = Vector(((i - (3 - row) / 2) * 1.5, 0.6 - 1.6 * row, 0.3))  # noqa: F821
            parts += stool(f"kind{row}{i}", q, M)  # noqa: F821
    for k in range(5):      # paper worlds the children have hung up
        q = Vector((-3.2 + 1.6 * k, 2.2 - 0.5 * abs(k - 2), 4.0 - 0.25 * (k % 2)))  # noqa: F821
        parts.append(tube(f"faden{k}", [q, q + UP * 1.6], 0.012, M["copper"], res=1, bevel=1))  # noqa: F821
        parts.append(sphere(f"papierwelt{k}", 0.2 + 0.04 * (k % 3), q, M[("cloth", "ember", "hull", "iron", "nomai_glow")[k]], seg=14, rings=8))  # noqa: F821
    return parts


K = Kit
MODELS = {
    "fels_1": lambda r: fels(r, 1.0), "fels_2": lambda r: fels(r, 0.65), "fels_3": lambda r: fels(r, 1.6), "felsnadel": felsnadel, "basalt_1": lambda r: basaltsaeulen(r, 2), "basalt_2": lambda r: basaltsaeulen(r, 4),  # noqa: F821
    "schlot": schlot, "lavabombe": lavabombe, "einschlag": einschlag, "lavasee": lavasee, "totbaum_1": lambda r: totbaum(r, 6.0), "totbaum_2": lambda r: totbaum(r, 9.0),  # noqa: F821
    "eisen_1": lambda r: eisenkristalle(r, 6, 3.2), "eisen_2": lambda r: eisenkristalle(r, 9, 6.0), "eisen_3": eisenstufen, "aschewehe": aschewehe, "truemmer": lambda r: truemmer(r, K()),
    "zeichen_zank": lambda r: zeichen(K(), ZANK, "zank"), "zeichen_stumm": lambda r: zeichen(K(), STUMM, "stumm"),
    **{f"platte_{n}": (lambda n: lambda r: platte(K(), n))(n) for n in range(1, 9)}, "schlagplatte": lambda r: schlagplatte(K()),
    "werk": lambda r: werk(K()), "hammer": lambda r: hammer(K()), "werkring_1": lambda r: werk_ring(K(), 6.2, 24, 1), "werkring_2": lambda r: werk_ring(K(), 5.4, 18, 0), "werkring_3": lambda r: werk_ring(K(), 4.4, 15, 1),
    "labor": lambda r: labor(K(), r), "tiefkammer": lambda r: tiefkammer(K(), r), "glutwarte": lambda r: glutwarte(K(), r), "landeplatz": lambda r: landeplatz(K()), "markthalle": lambda r: markthalle(K(), r),
    "brunnen": lambda r: brunnen(K()), "schule": lambda r: schule(K()), "turmhaus_1": lambda r: turmhaus(K(), 4.6, 25.0, 0), "turmhaus_2": lambda r: turmhaus(K(), 4.4, 21.0, 1, 6, 3),
    "haus_1": lambda r: haus(K(), "1"), "haus_2": lambda r: haus(K(), "2"), "haus_3": lambda r: haus(K(), "3"), "haus_4": lambda r: haus(K(), "4"),
    "turmhaus_3": lambda r: turmhaus(K(), 4.6, 25.0, 0, hollow=11.0), "spitze_2": lambda r: spire("turm", (0, 0, 0), 30.0, 1.9, K(), rings=9), "nomailampe_2": nomailampe,  # noqa: F821
    "spitze": lambda r: spire("turm", (0, 0, 0), 30.0, 1.9, K(), rings=9), "nomailampe": nomailampe, "boje": lambda r: boje(K()), "windmesser": lambda r: windmesser(K()), **{f"ringbrocken_{k + 1}": (lambda k: lambda r: ringbrocken(r, k))(k) for k in range(3)}, "tafel": lambda r: tafel(K()), "textwand": lambda r: textwand(K()),  # noqa: F821
}


def ring_at(r, a, z, *rest, **kw):
    a = math.radians(a)
    return bruch(r * math.cos(a), r * math.sin(a), z, *rest, **kw)  # noqa: F821


# What has collapsed in 281,000 years (nomai_ruine.py): the places, and where nothing may lie because the player walks,
# reads or solves there. The deep chamber lost buttresses only: with a hole in its dome the ash would fill it.
_PLATES = [(9.0 * math.cos(math.radians(247.5 - 45 * k)), 9.0 * math.sin(math.radians(247.5 - 45 * k)), 2.0) for k in range(8)]
RUIN = {
    "labor": ([ring_at(11.5, 40, 13.6, 3.7), ring_at(9.0, 215, 16.0, 2.4), ring_at(17.4, 180, 6.6, 3.1), ring_at(19.6, 112.5, 10.6, 2.2)],
              [(0, 0, 5.8), (0, -11.6, 2.2), (-11.6, 6.7, 3.6), (10.0, 5.8, 1.8), (3.6, -12.4, 1.6), (0, 12.2, 2.0), *_PLATES]),
    "tiefkammer": ([ring_at(13.6, 22.5, 4.0, 2.4), ring_at(13.4, 157.5, 2.6, 2.3), ring_at(13.4, 247.5, 4.6, 1.8)], []),
    "glutwarte": ([ring_at(4.4, 30, 8.6, 2.4), ring_at(6.2, 205, 5.4, 2.3), ring_at(13.4, 222, 0.4, 2.2), ring_at(11.8, 128, 6.6, 2.4), ring_at(11.8, 166, 3.6, 2.2)],
                  [(-2.4, 2.4, 1.6), (6.7, 2.4, 1.5), (6.9, 4.6, 1.3), (1.9, -1.4, 1.3), (0, -16, 3.4), (8.7, 3.4, 1.6)]),
    "landeplatz": ([ring_at(15.0, 200, -0.2, 2.8), ring_at(15.1, 292.5, 3.8, 1.5), ring_at(15.1, 22.5, 3.0, 1.7)], [(-5.6, 7, 4), (6.2, 6, 4), (1.2, 7, 2)]),
    "markthalle": ([ring_at(8.2, 205, 8.2, 3.9), ring_at(9.5, 225, 3.4, 1.7), ring_at(10.2, 15, 7.4, 2.4), ring_at(2.6, 80, 12.6, 1.6)], [(0, 2.2, 4.2), (0, -6, 2.0)]),
    "schule": ([ring_at(6.4, 20, 5.6, 2.5), ring_at(3.6, 140, 9.6, 2.1)], [(0, 4.2, 2.4), (0, -0.4, 2.2)]),
    "turmhaus_1": ([ring_at(3.5, 160, 14.0, 1.5), ring_at(5.4, 60, 5.2, 1.9), ring_at(5.6, 215, 25.0, 1.9), ring_at(2.6, 100, 29.8, 1.5)], [(0.9, 0.6, 1.1)]),
    "turmhaus_2": ([ring_at(2.3, 30, 24.0, 2.5), ring_at(3.1, 250, 10.4, 1.4), ring_at(5.0, 130, 4.8, 2.1)], []),
    "turmhaus_3": ([bruch(2.4, 0.8, 26.6, 11.6, out=(0.8, 0.6), jag=1.3)], []),  # noqa: F821
    "haus_1": ([ring_at(4.5, 130, 5.2, 2.2), ring_at(3.0, 330, 8.4, 1.5)], []),
    "haus_2": ([ring_at(4.9, 200, 4.4, 2.8)], []),
    "haus_3": ([ring_at(4.4, 225, 4.8, 2.3), ring_at(2.6, 60, 8.6, 1.5)], []),
    "haus_4": ([ring_at(4.9, 108, 4.6, 3.1)], []),
    "brunnen": ([ring_at(3.1, 60, 0.9, 0.8)], []),
    "spitze_2": ([bruch(0.8, 0.3, 27.5, 11.0, out=(1, 0.4), jag=0.9)], []),  # noqa: F821
    "nomailampe_2": ([bruch(0.15, 0, 3.2, 1.6, out=(1, 0.2), jag=0.22)], []),  # noqa: F821
}


_H = os.path.join(HERE, "mysterium_horchen.py")
with open(_H, encoding="utf-8") as _f:
    exec(compile(_f.read(), _H, "exec"))  # noqa: S102
MODELS.update(HORCHEN)  # noqa: F821
RUIN.update(HORCHEN_RUIN)  # noqa: F821
_H = os.path.join(HERE, "mysterium_krume_modelle.py")
with open(_H, encoding="utf-8") as _f:
    exec(compile(_f.read(), _H, "exec"))  # noqa: S102
MODELS.update(KRUME)  # noqa: F821
ALTER_FOR.update({**{n: _FEST for n in ("blume", "bluetenblatt", "glasglocke", "kinderstuhl", "grosser_stuhl", "kiste", "schaufel", "besen", "giesskanne")}, "herztor": _FEST, "zeichen_dritte": ALTER_FOR["zeichen_zank"], "zeichen_dritte_zu": ALTER_FOR["zeichen_zank"]})


def main():
    wanted = [a for a in ARGS[1:] if a in MODELS] or list(MODELS)  # noqa: F821
    os.makedirs(OUT, exist_ok=True)  # noqa: F821
    for name in wanted:
        reset()  # noqa: F821
        SLOTS.clear()  # noqa: F821
        seed = sum(ord(c) * 31 ** i for i, c in enumerate(name)) % 100003
        random.seed(seed)
        parts = seal([o for o in MODELS[name](random.Random(seed)) if o is not None])  # noqa: F821
        if name in RUIN:
            print(name)
            parts = ruin(parts, RUIN[name][0], random.Random(seed + 1), -0.25, RUIN[name][1])  # noqa: F821
        if name in RUIN or name in ("spitze", "truemmer", "werk", "windmesser"):
            parts = fasten(parts, K()["copper"], -0.25)  # noqa: F821
        ob = join(name, parts, 1.4 if name.startswith("ringbrocken") else 6.0)  # noqa: F821  lumps are scaled up a lot
        export(ob, name + ".obj")  # noqa: F821
        mtl = os.path.join(OUT, name + ".mtl")  # noqa: F821
        if os.path.exists(mtl):
            os.remove(mtl)
        netz.convert(os.path.join(OUT, name + ".obj"))      # noqa: F821  what the game loads; the OBJ stays for the checks


main()
