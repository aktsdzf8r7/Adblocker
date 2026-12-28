# -*- coding: utf-8 -*-
"""
Ship log pictures and map icons of "Das Binäre Mysterium", made from the renders of tools/mysterium_vorschau.py
(shots named like the cards, space views named like the bodies).

Usage:  python tools/mysterium_logbuch.py path/to/renders [path/to/Zeki.BinaeresMysterium] [ZEKIBM_CARD ...]   (only these cards)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import extraplanets_logbuch as el  # noqa: E402
import mysterium_texts as tx  # noqa: E402

MOD = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Zeki.BinaeresMysterium")


def main():
    base = os.path.join(MOD, "planets/assets/shiplog")
    for sub in ("map", "entries"):
        os.makedirs(os.path.join(base, sub), exist_ok=True)
    ids = [i for i in tx.cards() if i in sys.argv[3:] or not sys.argv[3:]]
    for eid in ids:
        # a card named like a world without a shot of its own gets the view from space
        world = eid.replace("ZEKIBM_", "").capitalize()
        shot = not os.path.exists(os.path.join(el.SRC, eid + ".png"))
        el.WORLDS = {eid.replace("ZEKIEP_", ""): world} if shot else {}
        el.entry(eid).save(os.path.join(base, "entries", eid + ".png"), optimize=True)
    worlds = [n for n in tx.WORLDS if not sys.argv[3:] or f"ZEKIBM_{n.upper()}" in ids]
    for name in worlds:
        a, b = el.icon(name)
        a.save(os.path.join(base, "map", name.lower() + ".png"), optimize=True)
        b.save(os.path.join(base, "map", name.lower() + "_umriss.png"), optimize=True)
    print(len(ids), "Logbuchbilder,", len(worlds), "Kartenbilder")


main()
