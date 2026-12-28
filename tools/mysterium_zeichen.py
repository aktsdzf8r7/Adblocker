# -*- coding: utf-8 -*-
"""The puzzle of "Das Binäre Mysterium", used by the models, the build script and the texts: eight marks per world,
light (1) or dark (0). The plate with n dots belongs to the mark with n dots; it must sound where the worlds differ."""
ZANK = [1, 0, 1, 1, 0, 0, 1, 0]
STUMM = [0, 0, 1, 0, 1, 0, 1, 1]
TONES = [196.0, 220.0, 246.94, 293.66, 329.63, 392.0, 440.0, 493.88]
assert len(ZANK) == len(STUMM) == len(TONES) == 8
