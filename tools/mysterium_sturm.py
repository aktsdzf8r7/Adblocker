# -*- coding: utf-8 -*-
"""
Schwermut's storm and rings: numbers and pictures for Storm.cs and Rings.cs, and the same sums as in Logic/Whirl.cs so that
mysterium_vorschau.py can show both.

The storm stands over the wound where the third sibling fell in. Seen from space it is a disc of cloud arms around a towering
wall with a dark eye; the eye is a clear shaft that leads down to the core, where the storm stands as a great tornado among
smaller ones. The rings are what was torn off her.
"""
import math

import numpy as np

import mysterium_gas as mg
from mysterium_gas import CLOUD, GAS, save, smooth, spectrum

TAU = math.tau
unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)      # noqa: E731


def direction(lat, lon):
    la, lo = math.radians(lat), math.radians(lon)
    return np.array([math.cos(la) * math.cos(lo), math.sin(la), math.cos(la) * math.sin(lo)])


# The sun stands at longitude -105 (see the orbit of Schwermut), the buoys at latitude 42, longitude -5: whoever comes from
# the sun sees the storm in front and the rings above it.
SPOT = (-20.0, -70.0)
AXIS = direction(*SPOT)
STORM = {
    "axis": dict(zip("xyz", AXIS.round(6).tolist())), "radius": 2700.0, "eye": 330.0, "wall": 620.0, "height": 560.0,
    "shaftTop": 330.0, "shaftBottom": 210.0, "bottom": 1500.0, "foot": 26.0, "end": 121.0, "windWall": 80.0, "windEye": 75.0, "windMax": 13.0,
    "sight": 1500.0, "spin": -1.1, "discTexture": "assets/textures/sturm.png", "veilTexture": "assets/textures/sturm_schleier.png", "wallTexture": "assets/textures/sturm_wand.png",
}
NORMAL = np.array([math.sin(math.radians(26)) * math.cos(math.radians(105)), math.cos(math.radians(26)), math.sin(math.radians(26)) * math.sin(math.radians(105))])
RING = {
    "normal": dict(zip("xyz", NORMAL.round(6).tolist())), "inner": 9100.0, "outer": 12900.0, "tilesAround": 10.0, "thickness": 55.0, "color": [0.66, 0.65, 0.66],
    "rocks": ["ringbrocken_1", "ringbrocken_2", "ringbrocken_3"], "cell": 125.0, "reach": 860.0, "smallCell": 46.0, "smallReach": 270.0, "dust": 70, "dustBox": 520.0,
    "texture": "assets/textures/ringe.png", "farName": "ZEKIBM_Ringe", "fact": "ZEKIBM_RINGE_FOUND",
}


# ------------------------------------------------------------------------------------------ the sums of Logic/Whirl.cs
def height(p):
    """Height of the storm's cloud top above the giant's clouds, p metres from the axis."""
    s = STORM
    inner = smooth(s["eye"], s["wall"], p)
    outer = np.exp(-np.maximum(0, np.asarray(p, float) - s["wall"]) / 520.0)
    return 25 + s["height"] * inner * (0.86 * outer + 0.14) * (1 - 0.75 * smooth(s["radius"] * 0.6, s["radius"], p))


def shaft(r):
    """Radius of the eye's shaft at this distance from the core."""
    s = STORM
    if r < s["bottom"]:
        return s["foot"] + (s["shaftBottom"] - s["foot"]) * (max(0.0, r - s["end"]) / (s["bottom"] - s["end"])) ** 1.3
    return s["shaftBottom"] + (s["shaftTop"] - s["shaftBottom"]) * float(smooth(s["bottom"], CLOUD, r))


def clear(eye):
    """1: the camera is in the clear air of the eye."""
    r = np.linalg.norm(eye)
    p = math.sqrt(max(0.0, r * r - float(eye @ AXIS) ** 2))
    if eye @ AXIS <= 0:
        return 0.0
    return float(1 - smooth(0.72, 1.0, p / shaft(r)))


def ring_light(p, sun):
    """Sunlight at points of the ring: 0.05 in the giant's shadow."""
    along = p @ sun
    off = np.sqrt(np.maximum(0, (p * p).sum(-1) - along ** 2))
    return np.where(along >= 0, 1.0, 0.05 + 0.95 * smooth(CLOUD - 250, CLOUD + 550, off))


def basis(axis):
    """e1, axis, e2: the frame Quaternion.FromToRotation(up, axis) gives, as columns."""
    a = unit(axis)
    k = np.cross([0, 1, 0], a)
    s, c = np.linalg.norm(k), a[1]
    k = k / s
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + s * K + (1 - c) * K @ K


def point(turn, up=0.0):
    """A place in the middle of the ring's fullest part, `turn` 0..1 around it, metres above it."""
    r, a = RING["inner"] + 0.93 * (RING["outer"] - RING["inner"]), turn * TAU
    return basis(NORMAL) @ np.array([r * math.cos(a), up, r * math.sin(a)])


# ------------------------------------------------------------------------------------------ pictures
def unwind(d):
    """Where the gas at these directions comes from: the storm has wound the giant's own bands around its axis, tightly at
    the eye and not at all at its edge. That is what makes it one with the planet, close by and from far away."""
    m = basis(AXIS)
    q = d @ m
    p = np.arccos(np.clip(q[..., 1], -1, 1)) * CLOUD
    near = p < STORM["radius"] * 1.3
    t = p[near] / STORM["radius"]
    a = np.arctan2(q[..., 2][near], q[..., 0][near]) + WOUND * np.log((t + 0.10) / 1.4) * (1 - smooth(0.6, 1.3, t))
    s, c = np.sin(p[near] / CLOUD), np.cos(p[near] / CLOUD)
    out = np.array(d, float)
    out[near] = np.stack([s * np.cos(a), c, s * np.sin(a)], -1) @ m.T
    return out


WOUND = 2.6


def pictures(mod, noise, bands):
    """bands: the colours (0..255) of the giant's clouds in given directions, see clouds() in mysterium_build.py."""
    g = np.array([1.0, 1.0, 1.03])

    def polar(W, H, wind=0.0):
        """angle, distance from the axis 0..1 (rows from the edge to the middle) and direction on the giant"""
        a, t = np.meshgrid((np.arange(W) + 0.5) / W * TAU, 1 - (np.arange(H) + 0.5) / H)
        s, c, b = np.sin(t * STORM["radius"] / CLOUD), np.cos(t * STORM["radius"] / CLOUD), a + wind
        return a, t, np.stack([s * np.cos(b), c, s * np.sin(b)], -1) @ basis(AXIS).T
    # -- the disc: the giant's own bands, wound up; billows of the same gas on them; it fades into the clouds around it
    a, t, d = polar(2048, 640)
    p = t * STORM["radius"]
    col = bands(unwind(d))
    mean = col.mean(-1)
    puff = noise.fbm(unwind(d) + 4, 6, 9.0)
    v = mean / 120 + 0.55 * puff
    slope = np.gradient(v, axis=1) * 5 - np.gradient(v, axis=0) * 5
    tone = (col / 255 * 0.72 + 0.27) * (1 + 0.62 * puff + np.clip(slope * 1.5, -0.17, 0.17))[..., None]
    inside = smooth(STORM["eye"] * 0.55, STORM["wall"] * 1.0, p)
    tone = tone * (0.30 + 0.70 * inside)[..., None]
    alpha = 1 - smooth(0.50, 0.97, t + 0.45 * puff * smooth(0.3, 0.6, t))
    save(mod, STORM["discTexture"], np.clip(tone, 0.015, 1), alpha)
    # -- the veil that races above it: a thinner layer of the same, torn open
    a, t, d = polar(1024, 512, 2.0)
    p = t * STORM["radius"]
    puff = noise.fbm(unwind(d) + 21, 6, 5.0)
    al = smooth(0.02, 0.42, puff) * smooth(STORM["eye"] * 1.1, STORM["wall"] * 1.1, p) * (1 - smooth(0.45, 0.95, t)) * 0.5
    save(mod, STORM["veilTexture"], (0.78 + 0.3 * puff)[..., None] * g, al)
    # -- the shaft's wall, and that of the tornadoes: soft billows that climb around it. Repeats both ways
    n = 1024
    big, fine = spectrum(n, 2.3, 51, 1.7), spectrum(n, 1.9, 52, 2.2, 4)
    rows = (np.arange(n)[:, None] + np.arange(n)[None]) % n       # sheared by one whole tile: climbs, still seamless
    v = 0.74 * big[rows, np.arange(n)[None]] + 0.26 * fine[rows, np.arange(n)[None]]
    ridge = (np.roll(v, -2, 0) - np.roll(v, 2, 0)) * 3.2
    save(mod, STORM["wallTexture"], np.clip(0.46 + 0.42 * smooth(0.15, 0.9, v) + np.clip(ridge, -0.09, 0.09), 0, 1)[..., None] * g, 0.25 + 0.75 * smooth(0.28, 0.6, v))
    # -- the rings: across (u) hundreds of ringlets and two gaps, along (v) faint clumps
    col, al = ringlets(1024)
    long_ = np.stack([spectrum(256, 1.0, 62, 1.0, 1)[:, k % 256] for k in range(1024)], 1)
    mix = 0.82 + 0.36 * long_
    save(mod, RING["texture"], col[None] * (0.93 + 0.14 * long_)[..., None], np.clip(al[None] * mix, 0, 1))
    # -- the same for New Horizons, which shows it from beyond 50 km: the middle of the picture is the ring's inner edge
    y, x = np.mgrid[-1:1:1024j, -1:1:1024j]
    r = np.hypot(x, y)
    k = np.clip(r * 1023, 0, 1023).astype(int)
    save(mod, "planets/assets/ringe_fern.png", col[k] * np.array(RING["color"]) * 0.8, al[k] * (r <= 1))


def ringlets(n):
    u = (np.arange(n) + 0.5) / n

    def line(power, low, seed):
        f = np.fft.rfftfreq(n) * n
        amp = np.where(f < low, 0, 1 / np.maximum(f, 1) ** power)
        v = np.fft.irfft(amp * np.exp(2j * math.pi * np.random.default_rng(seed).random(len(f))), n)
        return np.argsort(np.argsort(v)) / n
    broad, fine = line(1.4, 2, 72), line(0.55, 20, 73)
    al = 0.30 + 0.75 * smooth(0.12, 0.75, 0.62 * broad + 0.38 * fine)
    for at, width, left in ((0.36, 0.020, 0.04), (0.71, 0.045, 0.02), (0.885, 0.008, 0.1), (0.13, 0.010, 0.2)):
        al = al * (left + (1 - left) * smooth(width * 0.8, width * 1.25, np.abs(u - at)))
    al = al * smooth(0, 0.05, u) * (1 - smooth(0.965, 1.0, u)) * (0.42 + 0.58 * smooth(0.0, 0.42, u))
    col = np.stack([np.interp(broad * 0.7 + fine * 0.3, [0, 0.45, 0.8, 1], c) for c in ((0.34, 0.58, 0.80, 0.98), (0.32, 0.54, 0.76, 0.95), (0.33, 0.52, 0.73, 0.92))], -1)
    rust = np.exp(-((u - 0.5) / 0.05) ** 2) + 0.7 * np.exp(-((u - 0.79) / 0.03) ** 2)       # iron
    col = col * (1 - rust[:, None] * [0.0, 0.13, 0.22])
    return col, np.clip(al, 0, 0.96)


def density():
    """How full the ring is, for the rocks: a coarse copy of the picture's opacity."""
    al = ringlets(1024)[1]
    return al.reshape(64, 16).mean(1).round(3).tolist()


def paint(d, col):
    """The storm in the giant's cloud picture, for the map and for whoever is too far away to see the real one: its bands
    are wound up already (unwind), here it gets its dark eye and the bright wall around it."""
    p = np.arccos(np.clip(d @ AXIS, -1, 1)) * CLOUD
    wall = np.exp(-((p - STORM["wall"] * 1.05) / 330) ** 2)
    eye = 1 - smooth(STORM["eye"] * 0.6, STORM["wall"] * 0.95, p)
    return col * (1 + 0.35 * wall - 0.80 * eye)[..., None]


# ------------------------------------------------------------------------------------------ tornadoes, from the core to the clouds
def twister(lat, lon, wander, period, foot, top, tall, reach, throw, spin, **kw):
    return {"axis": dict(zip("xyz", direction(lat, lon).round(6).tolist())), "wander": wander, "period": period, "foot": foot, "top": top, "tall": tall, "reach": reach,
            "throwSpeed": throw, "spin": spin, "calm": 0.0, "hold": 1.1, "debris": 12, "fact": "ZEKIBM_KERN_TORNADO", **kw}


# The first one is the great storm itself, which reaches down to the core: calm inside, its wall stands around Distel's
# camp; above 560 m its wind is that of StormWind. The others stand on the core and end in the clouds, their feet roam.
# checks() makes sure that none comes near the laboratory, the cannon, the ship or the splinters.
TALL = CLOUD - STORM["end"] + 40.0
TORNADOES = [
    twister(*SPOT, 0.0, 60.0, STORM["foot"], 88.0, 560.0, 48.0, 85.0, -34.0, calm=0.72, hold=1.5, debris=16),
    twister(0, -36, 5.0, 47.0, 8.0, 260.0, TALL, 36.0, 62.0, -62.0),
    twister(-5, 155, 22.0, 95.0, 14.0, 420.0, TALL, 52.0, 76.0, -44.0),
    twister(-50, 15, 18.0, 83.0, 11.0, 340.0, TALL, 46.0, 70.0, -52.0),
    twister(45, -95, 17.0, 88.0, 12.0, 360.0, TALL, 46.0, 72.0, -50.0),
    twister(50, 80, 11.0, 71.0, 8.0, 280.0, TALL, 40.0, 64.0, -60.0),
]


def funnel(t, h):
    """Radius of a tornado h metres above the ground."""
    return t["foot"] + (t["top"] - t["foot"]) * (np.maximum(0, h) / t["tall"]) ** 0.8 + t["foot"] * 0.45 * np.exp(-np.maximum(0, h) / 5.0)


def sway(h, which, time=0.0):
    """How far the column bends to the side."""
    h = np.maximum(0, h)
    most = 42 * (1 - np.exp(-h * h / (h + 60) / 420))
    turn = h / (61 + 0.06 * h)
    return most * np.sin(turn - time * 0.55 + which), most * np.cos(turn * 0.77 - time * 0.43 + which * 2)


def rung(t, low, eye, high):
    """Heights of the drawn rings, close together at the camera's height."""
    eye = max(low, min(high, eye))
    below, above = math.log(1 + (eye - low) / 14), math.log(1 + (high - eye) / 14)
    q = t * (below + above) - below
    return eye + np.sign(q) * 14 * (np.exp(np.abs(q)) - 1)


GAS["storm"], GAS["ring"], GAS["tornadoes"] = STORM, RING, TORNADOES
RING["density"] = density()
assert mg.CLOUD == CLOUD
