# -*- coding: utf-8 -*-
"""
Ship log pictures and map icons of "Extra Planets", made from the renders of tools/extraplanets_vorschau.py.

Usage:  python tools/extraplanets_logbuch.py path/to/renders [path/to/Zeki.ExtraPlanets]
"""
import os
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import extraplanets_texts as tx  # noqa: E402

SRC = sys.argv[1] if len(sys.argv) > 1 else ""
MOD = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Zeki.ExtraPlanets")
SIZE = 512
WORLDS = {**tx.WORLDS, "WINZLING": "Winzling"}


def load(name):
    return Image.open(os.path.join(SRC, name + ".png")).convert("RGBA")


def sky(seed):
    """A night sky: dark blue, a little brighter below, with a few stars."""
    rnd = random.Random(seed)
    im = Image.new("RGBA", (SIZE, SIZE))
    d = ImageDraw.Draw(im)
    for y in range(SIZE):
        t = y / SIZE
        d.line([(0, y), (SIZE, y)], fill=(int(12 + 22 * t), int(13 + 24 * t), int(26 + 40 * t), 255))
    for _ in range(90):
        x, y, r, a = rnd.randrange(SIZE), rnd.randrange(SIZE), rnd.choice([0.6, 0.9, 1.6]), rnd.randrange(110, 255)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(a, a, min(255, a + 20), 255))
    return im


def painted(im):
    """Like the drawings in the ship log: flat strokes, not a photo."""
    im = ImageEnhance.Color(im.convert("RGB")).enhance(1.12).filter(ImageFilter.MedianFilter(5))
    im = ImageEnhance.Contrast(im).enhance(1.08)
    return im.quantize(200, dither=Image.Dither.NONE).convert("RGBA")


def entry(eid):
    whole = eid.replace("ZEKIEP_", "") in WORLDS
    im = load(WORLDS[eid.replace("ZEKIEP_", "")] if whole else eid)
    back = sky(eid)
    if whole:
        im = im.crop(im.getbbox())
        k = SIZE * 0.86 / max(im.size)
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
        back.alpha_composite(im, ((SIZE - im.width) // 2, (SIZE - im.height) // 2))
    else:
        s = im.height
        im = im.crop(((im.width - s) // 2, 0, (im.width + s) // 2, s)).resize((SIZE, SIZE), Image.LANCZOS)
        back.alpha_composite(im)
    return painted(back)


def icon(name):
    im = load(name)
    im = im.crop(im.getbbox())
    k = 232 / max(im.size)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    out = Image.new("RGBA", (256, 256))
    out.alpha_composite(im, ((256 - im.width) // 2, (256 - im.height) // 2))
    a = out.getchannel("A").point(lambda v: 255 if v > 90 else 0)
    edge = ImageChops.subtract(a.filter(ImageFilter.MaxFilter(5)), a.filter(ImageFilter.MinFilter(3))).filter(ImageFilter.GaussianBlur(0.7))
    line = Image.new("RGBA", (256, 256), (255, 255, 255, 0))
    line.putalpha(edge)
    return out, line


def main():
    base = os.path.join(MOD, "planets/assets/shiplog")
    for sub in ("map", "entries"):
        os.makedirs(os.path.join(base, sub), exist_ok=True)
    ids = [e["id"] if isinstance(e, dict) else e for e in tx.all_entries()]
    for eid in ids:
        entry(eid).save(os.path.join(base, "entries", eid + ".png"), optimize=True)
    for key, name in WORLDS.items():
        a, b = icon(name)
        a.save(os.path.join(base, "map", key.lower() + ".png"), optimize=True)
        b.save(os.path.join(base, "map", key.lower() + "_umriss.png"), optimize=True)
    print(len(ids), "Logbuchbilder,", len(WORLDS), "Kartenbilder")


if __name__ == "__main__":
    main()
