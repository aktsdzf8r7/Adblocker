"""Lays out Nomai writing so that it stays on its board.

New Horizons strews the spirals of a text at random and gives up silently when one runs over the edge. Here every block
gets its place, turn and mirroring up front ("arcInfo"): each spiral grows out of the one it answers, none touch, and all
stay on the field whatever curl the game gives them.

    arcs(xml, field, seed)  ->  (seed, arcInfo) for the planet config; field = (min x, max x, min y, max y) around the text's origin

The shapes follow New Horizons' NomaiTextArcBuilder; `draws` follows the order in which it asks Unity for random numbers,
so the branches meet the right point of their parent. Should Unity ever draw differently, the writing still stays on the field."""
import functools
import math
import os
import random
import re

import numpy as np

#          b (how tight)  arc length at the tip  scale    half width
PROFILE = {"adult": (0.5, (0.3, 0.6), (0.0, 50.0), 0.0075, 0.05), "child": (0.9, (0.17, 0.4), (35.0, 25.0), 0.008, 0.10)}
START, POINTS = 342.8796, 51
SLATE = (-2.75, 2.75, -0.67, 2.92)      # the wall "textwand": its slate is 6.1 x 4.2 m; New Horizons' box for reading is centred 1.125 m above the origin
SLATE_UP = 3.0 - 1.125                  # so high above the wall's foot the origin has to be
BOARD = (-1.95, 1.95, -0.75, 2.15)      # the game's own whiteboard


class Unity:
    """UnityEngine.Random"""
    def __init__(self, seed):
        s = [seed & 0xffffffff]
        for _ in range(3):
            s.append((s[-1] * 1812433253 + 1) & 0xffffffff)
        self.s = s

    def value(self):
        x, y, z, w = self.s
        t = (x ^ (x << 11)) & 0xffffffff
        self.s = [y, z, w, (w ^ (w >> 19) ^ t ^ (t >> 8)) & 0xffffffff]
        return (self.s[3] & 0x7fffff) / 8388607.0

    def between(self, lo, hi):
        v = self.value()
        return lo * v + hi * (1 - v)


def spiral(kind, b, end):
    """The 51 points of a spiral, starting at (0, 0) and growing upwards."""
    a, _, _, scale, _ = PROFILE[kind]
    turn = lambda s: math.log(1 + s / (a / b * math.sqrt(b * b + 1))) / b     # noqa: E731
    t = np.linspace(turn(START), turn(end), POINTS)
    p = np.stack([a * np.exp(b * t) * np.cos(t), a * np.exp(b * t) * np.sin(t)], -1)
    p = (p - p[0]) * scale
    w = math.pi / 2 - math.atan2(p[1, 1], p[1, 0])
    c, s = math.cos(w), math.sin(w)
    return p @ np.array([[c, s], [-s, c]])


def draws(kinds, seed):
    """b and the end of every spiral, as the game will draw them"""
    r, out = Unity(seed), []
    for i, kind in enumerate(kinds):
        _, b, end, _, _ = PROFILE[kind]
        for again in range(2):      # drawn once when it is created and once more before it is drawn
            r.value()
            shape = (r.between(*b), r.between(*end))
            r.value(), r.value(), r.value()
            if not again:
                r.value()
        r.value(), r.value()        # turn and mirroring, which arcInfo replaces
        if i:
            r.value()               # the place on its parent, likewise
        out.append(shape)
    return out


def placed(p, at, turn, mirror):
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    q = p * (-1, 1) if mirror else p
    return q @ np.array([[c, s], [-s, c]]) + at


def branch(points, j):
    """place and turn for a spiral that grows out of point j of its (already placed) parent"""
    d = points[min(j + 1, POINTS - 1)] - points[max(j - 1, 0)]
    return points[j], math.degrees(math.atan2(d[1], d[0]))


@functools.lru_cache(None)
def all_shapes(kind):
    _, b, end, _, _ = PROFILE[kind]
    return np.concatenate([spiral(kind, b_, e) for b_ in np.linspace(*b, 7) for e in np.linspace(*end, 3)])


def over(kind, at, turn, mirror, field):
    """how far the writing leaves the field at worst, over every shape the game may choose (<= 0: never)"""
    p = placed(all_shapes(kind), at, turn, mirror)
    w = PROFILE[kind][4]
    return max(field[0] - p[:, 0].min(), p[:, 0].max() - field[1], field[2] - p[:, 1].min(), p[:, 1].max() - field[3]) + w


def read(xml):
    x = open(xml, encoding="utf-8").read()
    return [(int(a), int(b) if b else None) for a, b in re.findall(r"<TextBlock>\s*<ID>(\d+)</ID>\s*(?:<ParentID>(\d+)</ParentID>)?", x)]


def arcs(xml, field=SLATE, seed=1, kinds=None):
    blocks = read(xml)
    ids = [b[0] for b in blocks]
    kinds = kinds or ["adult"] * len(blocks)
    rnd = random.Random(seed)
    best = None
    for s in range(seed, seed + 12):
        shapes = [spiral(k, *d) for k, d in zip(kinds, draws(kinds, s))]
        for _ in range(12):
            got = attempt(blocks, ids, kinds, shapes, field, rnd)
            if got and (best is None or got[0] > best[0]):
                best = (got[0], s, got[1])
        if best and s >= seed + 3:
            break
    assert best, f"{xml}: passt nicht auf {field}"
    _, s, out = best
    return s, [{"type": k, "position": {"x": round(float(at[0]), 3), "y": round(float(at[1]), 3)}, "zRotation": round(turn % 360, 1), "mirror": m} for k, (at, turn, m) in zip(kinds, out)]


def attempt(blocks, ids, kinds, shapes, field, rnd):
    done, lines, used = [], [], set()
    air = 9.0
    for i, (_, parent) in enumerate(blocks):
        options = []
        if parent is None:
            for _ in range(20):
                options.append((np.array([rnd.uniform(field[0], field[1]) * 0.75, rnd.uniform(field[2], field[2] + 0.45 * (field[3] - field[2]))]), rnd.uniform(-70, 70), rnd.random() < 0.5, None))
        else:
            k = ids.index(parent)
            for j in range(4, 27):
                if not any((k, j + o) in used for o in range(-4, 5)):
                    at, turn = branch(lines[k], j)
                    # on a mirrored spiral New Horizons grows the answer on the other side, both look alike
                    options += [(at, turn + side, m, (k, j)) for side in (0, 180) for m in (False, True)]
        rnd.shuffle(options)
        for at, turn, m, key in options:
            if over(kinds[i], at, turn, m, field) > 0:
                continue
            line = placed(shapes[i], at, turn, m)
            gap = 9.0
            for other in lines:
                far = line[5:] if key and other is lines[key[0]] else line       # it does touch its parent where it begins
                gap = min(gap, np.linalg.norm(far[:, None] - other[None], axis=-1).min())
            if gap < 0.17:
                continue
            done.append((at, turn, m))
            lines.append(line)
            used.add(key)
            air = min(air, gap)
            break
        else:
            return None
    return air, done


def board(mod, xml):
    """seed and arcInfo for a text on the game's own whiteboard"""
    path = os.path.join(mod, "planets/text", xml)
    seed, info = arcs(path, BOARD)
    check(path, info, BOARD)
    return {"seed": seed, "arcInfo": info}


def check(xml, info, field):
    """for the build: every block has its place, and none leaves the field"""
    assert len(info) == len(read(xml)), xml
    worst = max(over(a["type"], np.array([a["position"]["x"], a["position"]["y"]]), a["zRotation"], a["mirror"], field) for a in info)
    assert worst < 0.005, (xml, worst)
    return worst


def picture(items, path, columns=4):
    """items: (name, xml, seed, info, field) - what will stand on the boards"""
    from PIL import Image, ImageDraw
    k, W, H = 70, 460, 330
    rows = -(-len(items) // columns)
    im = Image.new("RGB", (W * columns, H * rows), (28, 32, 44))
    d = ImageDraw.Draw(im)
    for n, (name, _, seed, info, f) in enumerate(items):
        ox, oy = W * (n % columns) + W / 2 - (f[0] + f[1]) / 2 * k, H * (n // columns) + H / 2 + 8 + (f[2] + f[3]) / 2 * k
        d.rectangle([ox + f[0] * k, oy - f[3] * k, ox + f[1] * k, oy - f[2] * k], fill=(52, 50, 58), outline=(190, 120, 70), width=3)
        kinds = [a["type"] for a in info]
        for i, (a, s) in enumerate(zip(info, draws(kinds, seed))):
            p = placed(spiral(a["type"], *s), np.array([a["position"]["x"], a["position"]["y"]]), a["zRotation"], a["mirror"])
            d.line([(ox + x * k, oy - y * k) for x, y in p], fill=((240, 190, 110), (130, 200, 255), (160, 235, 190), (220, 160, 240), (255, 150, 150))[i % 5], width=4, joint="curve")
        d.text((W * (n % columns) + 8, H * (n // columns) + 4), name, fill=(255, 255, 0))
    im.save(path)
