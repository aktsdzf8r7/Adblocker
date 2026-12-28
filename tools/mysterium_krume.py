# -*- coding: utf-8 -*-
"""
Krume, the easter egg of "Das Binäre Mysterium": an asteroid of 26 metres between Schwermut's rings and the twins, with one
flower on it. Here are only the numbers that the models (Blender) and tools/mysterium_build.py share.
"""
import math

RADIUS, ORBIT, DAY = 13.0, 13600.0, 1.0      # metres, metres from Schwermut, minutes for one turn: a sunset every minute
# what stands where: latitude, longitude, radius of the level ground around it
SPOTS = {"blume": (6, 0, 4.2), "kiste": (34, -62, 1.5), "vulkan_1": (-22, 62, 1.7), "vulkan_2": (30, 96, 1.6), "vulkan_3": (-8, 168, 1.7), "sprossen": (-46, -40, 2.4), "landung": (4, -118, 5.0)}


def way(name):
    """Direction of a spot in Unity's axes"""
    la, lo = (math.radians(a) for a in SPOTS[name][:2])
    return math.cos(la) * math.cos(lo), math.sin(la), math.cos(la) * math.sin(lo)
