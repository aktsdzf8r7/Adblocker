# -*- coding: utf-8 -*-
"""
Everything one hears in the mod: the wind in Schwermut's gas, quiet music for the three worlds and the voices of the three
sisters on the signalscope. All of it is made here from scratch.

The song: Zank (loud, plucked, low), Stumm (a soft pipe) and the knocking of the third sister have the same beat (one bar is
six seconds, the time between two knocks) and the same six chords. Whoever points the signalscope so that all three can be
heard hears one song. Its notes are those of the plates in the laboratory. The music of the worlds is made of pieces of it.

Every sound is written into a ring, echo included: the end runs into the beginning without a seam.

Usage:  python tools/mysterium_klang.py path/to/Zeki.BinaeresMysterium
"""
import math
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

RATE, BAR = 32000, 6.0
BEAT = BAR / 8
TAU = math.tau
CHORDS = [("H", (47, 54, 59, 62, 66)), ("G", (43, 50, 59, 62, 67)), ("D", (50, 57, 62, 66, 69)), ("A", (45, 52, 61, 64, 69)), ("E", (40, 52, 59, 64, 67)), ("F#", (42, 54, 57, 61, 66))]
# (beat, length in beats, note): the children's song of Grauwacht
MELODY = [(0, 2, 71), (2, 1, 74), (3, 1, 73), (4, 2, 71), (6, 2, 66), (8, 2, 67), (10, 1, 71), (11, 1, 69), (12, 2, 67), (14, 2, 62), (16, 2, 66), (18, 2, 69), (20, 3, 74),
          (24, 2, 73), (26, 1, 71), (27, 1, 69), (28, 4, 64), (32, 2, 67), (34, 1, 66), (35, 1, 64), (36, 2, 67), (38, 2, 71), (40, 2, 69), (42, 2, 66), (44, 3, 61)]


def hertz(note):
    return 440.0 * 2 ** ((note - 69) / 12)


class Ring:
    """A stereo loop."""

    def __init__(self, seconds, seed):
        self.n = int(round(seconds * RATE))
        self.a = np.zeros((2, self.n))
        self.rng = np.random.default_rng(seed)

    def put(self, start, sound, loud=1.0, pan=0.0):
        """pan: -1 left .. 1 right"""
        i = (int(start * RATE) + np.arange(len(sound))) % self.n
        for k, side in enumerate((math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4))):
            np.add.at(self.a[k], i, sound * loud * side)
        return self

    def noise(self, shape, swell=(), wide=0.7):
        """Noise with this spectrum (a function of the frequency). swell: (times per loop, depth, phase), wide: how different the ears are"""
        f = np.fft.rfftfreq(self.n, 1 / RATE)
        amp = shape(np.maximum(f, 1e-3))
        make = lambda: np.fft.irfft(amp * np.exp(2j * math.pi * self.rng.random(len(f))), self.n)      # noqa: E731
        both = make()
        x = np.arange(self.n) / self.n * TAU
        out = []
        for k in range(2):
            s = both * (1 - wide) + make() * wide
            gust = 1 + sum(d * np.sin(m * x + p + k * 0.7 * wide) for m, d, p in swell)
            out.append(s / s.std() * np.maximum(gust, 0))
        return np.array(out)

    def hall(self, seconds, wet, dark=2500.0):
        """Echo of a large room, in a circle."""
        t = np.arange(self.n) / RATE
        f = np.fft.rfftfreq(self.n, 1 / RATE)
        for k in range(2):
            h = self.rng.normal(size=self.n) * np.exp(-6.9 * t / seconds) * np.minimum(1, t / 0.03)
            H = np.fft.rfft(h / math.sqrt((h ** 2).sum())) / (1 + (f / dark) ** 2)
            self.a[k] = self.a[k] * (1 - wet) + np.fft.irfft(np.fft.rfft(self.a[k]) * H, self.n) * wet
        return self

    def save(self, mod, name, level, quality=4):
        """level: loudness (RMS). OGG has no gap at the seam, unlike MP3."""
        a = self.a - self.a.mean(1, keepdims=True)
        a = a / math.sqrt((a ** 2).mean()) * level
        a = np.where(np.abs(a) > 0.7, np.sign(a) * (0.7 + 0.28 * np.tanh((np.abs(a) - 0.7) / 0.28)), a)
        path = os.path.join(mod, "assets/audio", name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", str(RATE), "-ac", "2", "-i", "-", "-c:a", "libvorbis", "-q:a", str(quality), "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact", path],
                       input=(a.T * 32767).astype("<i2").tobytes(), check=True)
        return name


# ------------------------------------------------------------------------------------------ instruments
def time(seconds):
    return np.arange(int(seconds * RATE)) / RATE


def swell(t, up, down):
    """In and out, with round ends"""
    e = np.clip(np.minimum(t / up, (t[-1] - t) / down), 0, 1)
    return e * e * (3 - 2 * e)


def pad(note, seconds, bright=5.0, seed=0):
    """Soft strings: several slightly mistuned voices, their upper harmonics come and go"""
    t, rng = time(seconds), np.random.default_rng(note * 31 + seed)
    out = np.zeros_like(t)
    for voice in range(4):
        f = hertz(note) * 2 ** (rng.normal(0, 4.5) / 1200)
        for k in range(1, 9):
            if f * k > 9000:
                break
            out += np.sin(TAU * f * k * t + rng.random() * TAU + 0.6 * np.sin(TAU * (0.05 + 0.09 * rng.random()) * t)) * math.exp(-(k - 1) / bright * 2) / k * (0.75 + 0.25 * np.sin(TAU * 0.07 * k * t + rng.random() * TAU))
    return out / 4 * swell(t, seconds * 0.35, seconds * 0.4)


def pipe(note, seconds, breath=0.05, seed=0):
    """A clay pipe with a little air in it"""
    t, rng, f = time(seconds + 0.35), np.random.default_rng(note + seed * 100), hertz(note)
    bend = 1 - 0.012 * np.exp(-t * 14) + 0.0035 * np.sin(TAU * 4.8 * t) * np.clip((t - 0.35) * 2, 0, 1)
    ph = TAU * f * np.cumsum(bend) / RATE
    air = np.fft.irfft(np.fft.rfft(rng.normal(size=len(t))) * np.exp(-((np.fft.rfftfreq(len(t), 1 / RATE) - 2 * f) / (0.5 * f)) ** 2), len(t))
    s = np.sin(ph) + 0.16 * np.sin(2 * ph + 0.4) + 0.07 * np.sin(3 * ph) + air / air.std() * breath
    return s * np.minimum(1, t / 0.07) * np.clip((t[-1] - t) / 0.35, 0, 1) ** 1.5


def pluck(note, seconds, hard=1.0):
    """A thick, slack string that rattles a bit"""
    t, f = time(seconds), hertz(note)
    s = np.zeros_like(t)
    for k in range(1, 16):
        fk = f * k * math.sqrt(1 + 0.0004 * k * k)
        if fk < 8000:
            s += np.sin(TAU * fk * t) * abs(math.sin(k * 0.61)) / k ** (1.35 / hard ** 0.5) * np.exp(-t * (1.1 + 0.55 * k))
    return np.tanh(s * 1.8 * hard) * np.minimum(1, t * 500) * np.clip((t[-1] - t) / 0.1, 0, 1)


def glass(note, seconds=6.0):
    """A struck glass or a far bell"""
    t, f = time(seconds), hertz(note)
    return sum(a * np.sin(TAU * f * r * t) * np.exp(-t * d) for r, a, d in ((1, 1, 0.9), (2.005, 0.35, 1.5), (2.76, 0.22, 2.6), (5.4, 0.10, 5.0))) * np.minimum(1, t * 250) * np.clip((t[-1] - t) / 0.5, 0, 1)


def thump(f=48.0, seconds=2.0):
    """A blow far below"""
    t = time(seconds)
    return np.sin(TAU * (f * t + 1.6 * (1 - np.exp(-t * 18)))) * np.exp(-t * 3.2) * np.minimum(1, t * 300) * np.clip((seconds - t) / 0.2, 0, 1)


# ------------------------------------------------------------------------------------------ the voices of the sisters
def voice_stumm(mod):
    r = Ring(6 * BAR, 1)
    for at, long_, note in MELODY:
        r.put(at * BEAT, pipe(note, long_ * BEAT * 0.94), 0.8 + 0.2 * (at % 8 == 0), -0.1)
    return r.hall(2.2, 0.3).save(mod, "stimme_stumm.ogg", 0.13)


def voice_zank(mod):
    r = Ring(6 * BAR, 2)
    for bar, (_, c) in enumerate(CHORDS):
        for beat, note, loud in ((0, c[0], 1.0), (1.5, c[1], 0.6), (2, c[2], 0.75), (3, c[1], 0.7), (4, c[0], 0.95), (5, c[3], 0.6), (5.5, c[2], 0.6), (6, c[1], 0.8), (7, c[2], 0.5), (7.5, c[1], 0.45)):
            r.put(bar * BAR + beat * BEAT, pluck(note, 1.7, 1.25), loud, 0.15 * (-1) ** int(beat))
    return r.hall(1.2, 0.18).save(mod, "stimme_zank.ogg", 0.13)


def voice_gauge(mod):
    """Distel's wind gauge: the wind whistles two notes on it"""
    r = Ring(4 * BAR, 3)
    r.a += r.noise(lambda f: 1 / (1 + (f / 140) ** 2) * (f > 40), ((1, 0.4, 0), (3, 0.25, 1))) * 0.25
    for note, m, p in ((78, 1, 0.0), (81, 2, 2.0), (85, 3, 4.0)):
        f = hertz(note)
        r.a += r.noise(lambda x: np.exp(-((x - f) / 7) ** 2) + 0.2 * np.exp(-((x - 2 * f) / 12) ** 2), ((m, 0.7, p), (m + 4, 0.3, p + 1)), 0.4) * 0.3
    for k in range(16):       # its cups tick around
        r.put(k * 1.5 + 0.2 * math.sin(k * 0.8), glass(95, 0.8), 0.18, 0.3)
    return r.save(mod, "stimme_windmesser.ogg", 0.11)


def voice_station(mod, k):
    """A listening station: the hum of its horn, and after every blow of the hammer the one tone it has caught"""
    r, note = Ring(2 * BAR, 20 + k), (62, 59, 64)[k]
    r.a += r.noise(lambda f: np.exp(-(np.log(f / (240 + 60 * k)) / 0.5) ** 2) / f ** 0.5, ((1, 0.35, k), (3, 0.3, 1)), 0.6) * 0.16
    for bar in range(2):
        r.put(bar * BAR + 1.2 + 0.75 * k, glass(note, 5.5), 1.0, -0.1).put(bar * BAR + 1.2 + 0.75 * k, pipe(note, 2.2, 0.12, k), 0.25, 0.2)
        r.put(bar * BAR + 3.8 + 0.5 * k, glass(note + 12, 3), 0.14, 0.5)
    return r.hall(3.5, 0.4).save(mod, f"stimme_warte_{k + 1}.ogg", 0.10)


def voice_station_1(mod):
    return voice_station(mod, 0)


def voice_station_2(mod):
    return voice_station(mod, 1)


def voice_station_3(mod):
    return voice_station(mod, 2)


def voice_crumb(mod):
    """Krume: a flower that hums the children's song to itself, very softly, with pauses"""
    r = Ring(8 * BAR, 31)
    for at, long_, note in MELODY:
        start = at * BEAT * 1.1 + 0.02 * math.sin(at * 2.3)
        r.put(start, glass(note + 12, 3.5), 0.6, 0.25 * math.sin(at))
        r.put(start, pipe(note + 12, long_ * BEAT * 0.9, 0.09, 4), 0.16, -0.2)
    return r.hall(2.8, 0.35, 4000).save(mod, "stimme_krume.ogg", 0.09)


# ------------------------------------------------------------------------------------------ wind
def voice_ship(mod):
    """The Edelweiss calls: three glass notes upwards and a pause, over the hum of a sleeping ship"""
    r = Ring(4 * BAR, 41)
    for k in range(4):
        r.put(k * BAR - 1, pad((47, 43, 50, 45)[k], BAR + 3, 2.5, k), 0.5, 0.3 * (-1) ** k)
        for j, note in enumerate((66, 71, 78) if k % 2 == 0 else (67, 71, 74)):
            r.put(k * BAR + 1.5 + 0.5 * j, glass(note, 5), 0.7 - 0.12 * j, -0.3 + 0.3 * j)
    return r.hall(3.5, 0.4, 4200).save(mod, "stimme_edelweiss.ogg", 0.10)


def music_ship(mod):
    """Aboard the Edelweiss: the sisters' chords as somebody heard them who came from very far away, a creaking hull"""
    r = Ring(12 * BAR, 42)
    for k in range(6):
        for j, note in enumerate(CHORDS[k][1][1:]):
            r.put(k * 2 * BAR - 2, pad(note, 2 * BAR + 5, 3, k + 7), 0.34, (-0.6, 0.5, -0.2, 0.3)[j])
    r.put(0, pad(35, 12 * BAR, 2), 0.7)
    for bar, notes in ((0, (66, 71, 78)), (2, (67, 71, 74)), (4, (69, 74, 78)), (7, (66, 71, 78)), (9, (67, 71, 76)), (11, (66, 69, 73))):
        for j, note in enumerate(notes):
            r.put(bar * BAR + 1.5 + 1.5 * j, glass(note, 7), 0.42, -0.4 + 0.4 * j)
    for at, long_, note in MELODY:
        if at < 16:
            r.put(5 * BAR + at * BEAT * 1.5, pipe(note, long_ * BEAT * 1.3, 0.1, 9), 0.09, 0.5)
    for at, f in ((9.0, 61), (31.0, 54), (52.5, 66)):
        r.put(at, thump(f, 1.8), 0.22, 0.6)
    return r.hall(5, 0.45, 2600).save(mod, "musik_edelweiss.ogg", 0.08)


def wind_gas(mod):
    """In the gas of Schwermut: broad deep gusts, air that rushes past, now and then a howl far away"""
    r = Ring(48, 4)
    r.a += r.noise(lambda f: (f > 28) / (1 + (f / 85) ** 1.9), ((1, 0.25, 0), (3, 0.28, 1.2), (7, 0.15, 3)), 0.6)
    r.a += r.noise(lambda f: np.exp(-(np.log(f / 420) / 0.75) ** 2) / f ** 0.5, ((2, 0.45, 2), (5, 0.35, 0.5), (11, 0.18, 1)), 0.9) * 0.50
    r.a += r.noise(lambda f: np.exp(-(np.log(f / 1900) / 0.6) ** 2) / f ** 0.5, ((3, 0.6, 4), (8, 0.35, 2)), 1.0) * 0.12
    for f, m, p in ((196, 2, 0.4), (247, 3, 2.2), (311, 5, 4.0)):
        r.a += r.noise(lambda x: np.exp(-((x - f) / 13) ** 2), ((m, 0.95, p), (m * 2 + 1, 0.4, p)), 0.8) * 0.16
    return r.save(mod, "gaswind.ogg", 0.13)


def wind_core(mod):
    """On the iron core: the storm is only a rumble overhead, the iron under it groans"""
    r = Ring(48, 5)
    r.a += r.noise(lambda f: (f > 24) / (1 + (f / 60) ** 2.4), ((1, 0.3, 1), (4, 0.25, 0)), 0.5)
    r.a += r.noise(lambda f: np.exp(-(np.log(f / 260) / 0.6) ** 2) / f ** 0.5, ((3, 0.5, 2), (7, 0.3, 0.5)), 0.9) * 0.30
    for at, f, pan in ((5, 82, -0.6), (17.5, 65, 0.5), (29, 98, 0.1), (40.5, 73, -0.3)):
        t = time(5.0)
        ph = TAU * f * np.cumsum(1 + 0.10 * np.sin(TAU * 0.21 * t) + 0.02 * np.sin(TAU * 3.1 * t)) / RATE
        r.put(at, sum(np.sin(ph * k + k) * a for k, a in ((1, 1), (2.76, 0.5), (4.1, 0.35), (6.3, 0.2))) * swell(t, 1.6, 2.6) * (1 + 0.4 * np.sin(TAU * 11 * t)), 0.55, pan)
    return r.hall(4, 0.35, 1500).save(mod, "kernwind.ogg", 0.11)


def wind_ash(mod):
    """Stumm: a dry thin wind, ash that trickles against stone"""
    r = Ring(40, 6)
    r.a += r.noise(lambda f: np.exp(-(np.log(f / 300) / 0.8) ** 2) / f ** 0.5, ((1, 0.4, 0), (4, 0.4, 2), (9, 0.15, 1)), 0.9)
    r.a += r.noise(lambda f: np.exp(-(np.log(f / 4200) / 0.45) ** 2) / f ** 0.5, ((2, 0.7, 1), (7, 0.5, 3), (23, 0.3, 0)), 1.0) * 0.16
    r.a += r.noise(lambda f: np.exp(-((f - 523) / 16) ** 2), ((3, 0.9, 2), (5, 0.5, 0)), 0.7) * 0.10
    return r.save(mod, "aschewind.ogg", 0.09)


def heat_zank(mod):
    """Zank: a deep boiling, blows under the crust, hiss"""
    r = Ring(40, 7)
    r.a += r.noise(lambda f: (f > 24) / (1 + (f / 55) ** 2.2), ((2, 0.3, 0), (5, 0.3, 1), (13, 0.2, 2)), 0.5)
    r.a += r.noise(lambda f: np.exp(-(np.log(f / 2600) / 0.6) ** 2) / f ** 0.5, ((3, 0.5, 1), (8, 0.5, 2)), 1.0) * 0.12
    for k in range(170):        # bubbles
        f, t = 60 + 170 * r.rng.random() ** 2, time(0.35)
        r.put(r.rng.random() * 40, np.sin(TAU * f * (t + 0.9 * t * t)) * np.exp(-t * 16) * np.minimum(1, t * 120), 0.5 + 0.9 * r.rng.random(), r.rng.uniform(-0.9, 0.9))
    for k in range(9):
        r.put(r.rng.random() * 40, thump(34 + 14 * r.rng.random(), 2.4), 2.2 + r.rng.random(), r.rng.uniform(-0.6, 0.6))
    return r.hall(2.5, 0.25, 1800).save(mod, "glutgrollen.ogg", 0.11)


# ------------------------------------------------------------------------------------------ music
def music_schwermut(mod):
    """Falling through the gas: long chords, a drone, the song from very far away, broken off again and again"""
    r = Ring(12 * BAR, 8)
    for k, which in enumerate((0, 1, 4, 5)):
        c = CHORDS[which][1]
        for j, note in enumerate(c):
            r.put(k * 3 * BAR - 3, pad(note, 3 * BAR + 7, 4 + j, k), 0.5 if j else 0.8, (-0.7, 0.6, -0.3, 0.4, 0.0)[j])
    r.put(0, pad(35, 6 * BAR + 6, 3), 1.0).put(6 * BAR, pad(35, 6 * BAR + 6, 3, 1), 1.0)
    for bar, first, last in ((1, 0, 8), (4, 8, 13), (7, 0, 5), (10, 40, 48)):
        for at, long_, note in MELODY:
            if first <= at < last:
                r.put(bar * BAR + (at - first) * BEAT * 1.5, glass(note, 7), 0.30, 0.5 * math.sin(at))
    return r.hall(7, 0.6, 1800).save(mod, "musik_schwermut.ogg", 0.085)


def music_core(mod):
    """On the core: she knocks, and very slowly the others answer"""
    r = Ring(12 * BAR, 9)
    for k in range(6):
        c = CHORDS[k][1]
        for j, note in enumerate(c[:4]):
            r.put(k * 2 * BAR - 2, pad(note, 2 * BAR + 5, 3.5, k), 0.55, (-0.5, 0.5, -0.2, 0.3)[j])
    for bar in range(12):       # the same double blow as the hammer
        r.put(bar * BAR, thump(46), 1.5).put(bar * BAR + 0.62, thump(43), 0.7)
    for at, long_, note in MELODY:
        r.put(at * BEAT * 2, pipe(note - 12, long_ * BEAT * 1.7, 0.08), 0.20, -0.35)
        if at % 8 == 0:
            r.put(at * BEAT * 2 + BEAT, glass(note + 12, 6), 0.12, 0.6)
    return r.hall(5, 0.5, 1700).save(mod, "musik_kern.ogg", 0.085)


def music_stumm(mod):
    """Grauwacht under the ash: single glass notes of the children's song, much air between them"""
    r = Ring(12 * BAR, 10)
    for k in range(6):
        for j, note in enumerate(CHORDS[k][1][1:]):
            r.put(k * 2 * BAR - 2, pad(note + (12 if j == 3 else 0), 2 * BAR + 4, 2.5, k), 0.26, (-0.6, 0.6, -0.2, 0.2)[j])
    for at, long_, note in MELODY:
        if long_ > 1 or at % 8 == 2:
            r.put(at * BEAT * 2 + 0.03 * math.sin(at * 3), glass(note, 6), 0.42, 0.35 * math.sin(at * 1.3))
    for at in (1, 5, 9):        # a second child joins in, late
        r.put(at * BAR + 4.5, glass(78 - at % 3 * 4, 6), 0.14, -0.7)
    return r.hall(5.5, 0.5, 3200).save(mod, "musik_stumm.ogg", 0.075)


def music_zank(mod):
    """Zank: restless strings over low blows"""
    r = Ring(12 * BAR, 11)
    for bar in range(12):
        c = CHORDS[bar % 6][1]
        r.put(bar * BAR - 1, pad(c[0], BAR + 3, 6, bar), 0.8).put(bar * BAR - 1, pad(c[1], BAR + 3, 5, bar), 0.45, 0.4)
        quiet = bar in (4, 5, 10, 11)
        for beat, loud in ((0, 1.0), (1.5, 0.5), (3, 0.8), (4, 0.55), (6, 0.8), (6.75, 0.4)):
            if not quiet or beat == 0:
                r.put(bar * BAR + beat * BEAT, thump(52 if beat % 3 else 41, 1.4), 1.1 * loud, 0.3 * math.sin(beat))
        for k in range(16):
            if (k * 5 + bar) % 8 in (0, 3, 5) and not (quiet and k > 6):
                r.put((bar * 8 + k / 2) * BEAT, pluck(c[k % 4], 1.2), 0.16 + 0.10 * (k % 8 == 0), 0.55 * math.sin(k * 1.9))
    return r.hall(2.8, 0.36, 2200).save(mod, "musik_zank.ogg", 0.085)


ALL = [voice_ship, music_ship, voice_stumm, voice_zank, voice_gauge, voice_station_1, voice_station_2, voice_station_3, voice_crumb, wind_gas, wind_core, wind_ash, heat_zank, music_schwermut, music_core, music_stumm, music_zank]

FILES = ["stimme_edelweiss.ogg", "musik_edelweiss.ogg", "stimme_stumm.ogg", "stimme_zank.ogg", "stimme_windmesser.ogg", "stimme_warte_1.ogg", "stimme_warte_2.ogg", "stimme_warte_3.ogg", "stimme_krume.ogg", "gaswind.ogg", "kernwind.ogg", "aschewind.ogg", "glutgrollen.ogg", "musik_schwermut.ogg", "musik_kern.ogg", "musik_stumm.ogg", "musik_zank.ogg"]


def write_all(mod):
    """Half a minute of work: only when this file has changed since."""
    made = [os.path.join(mod, "assets/audio", n) for n in FILES]
    if all(os.path.exists(p) and os.path.getmtime(p) > os.path.getmtime(__file__) for p in made):
        return
    with ProcessPoolExecutor(3) as pool:
        names = [f.result() for f in [pool.submit(x, mod) for x in ALL]]
    assert names == FILES, names
    print("Klang:", ", ".join(names))


if __name__ == "__main__":
    write_all(sys.argv[1])
