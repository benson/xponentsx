"""Palm strokes from the individual METAL-GTX clean guitar recordings."""

import random
from functools import lru_cache

import numpy as np
import soundfile as sf
from scipy import signal as sg

import render as r

R = r.R
root = next(r.lib.glob("gtr/*/Samples"))


@lru_cache(maxsize=96)
def recording(kind, note, take, side):
    name = ("c", "c#", "d", "d#", "e", "f", "f#", "g", "g#", "a", "a#", "b")[
        note % 12
    ] + str(note // 12 - 1)
    file = root / kind / f"{name}_{kind}{take}.flac"
    x, s = sf.read(file, dtype="float32", frames=54000, always_2d=True)
    y = sg.resample_poly(x[:, side], R, s)
    noise = np.abs(r.hp(y[:4800], 1900))
    a = np.argmax(noise > 0.20 * noise.max())
    return y, a


def picks(side):
    # Exhaust the recorded variations in each direction before reusing one.
    rng = random.Random(511 + side)
    while True:
        choices = [(key, take) for key in (33, 34, 35, 36, 37) for take in (1, 2, 3)]
        rng.shuffle(choices)
        yield from choices


def palm(j, index, pos, art, notes, t, deck):
    key, vel = notes[0][1:]
    strong = pos % 4 == 0
    force = np.clip((vel - 90) / 36, 0, 1)
    # Retune neighboring frets to the written pitch.
    kind = "Mute_Up" if art == 21 else "Mute_Down"
    source, take = next(deck[art])
    if j == 1 and pos in (0, 32, 64, 80):
        kind, source, take = "Mute_EX", 35, (0, 32, 64, 80).index(pos) + 1
    # Pick pressure briefly pulls the string sharp, with a lighter return stroke.
    tuning = -0.48 + 0.065 * j
    pressure = (0.10 + 0.20 * force) * np.exp(
        -np.maximum(t, 0) / (0.027 + 0.033 * force)
    )
    speed = 11 / 12 * 2 ** ((key - 35 + tuning + pressure) / 12)
    phase = np.cumsum(speed)
    phase -= phase[np.argmin(abs(t))]

    def pick(patch, n, take, delta=0):
        wave, at = recording(patch, n, take, j)
        loc = at + (phase - delta * R * speed) * 2 ** ((35 - n) / 12)
        return np.interp(loc, np.arange(len(wave)), wave, left=0)

    y = pick(kind, source, take) * (0.127 + 0.076 * force)
    # Change the contact point across a phrase. A little free string through
    # the palm brings back the ring between consecutive downstrokes.
    free = pick("Sus_Up" if art == 21 else "Sus_Down", source, (index + j) % 3 + 1)
    ring = 0.010 + 0.022 * force + (0.016 if pos in (2, 14, 34, 54, 66, 70, 82) else 0)
    y += free * (ring + (0.059 + 0.086 * force) * np.exp(-np.maximum(0, t) / 0.030))
    # A deadened string brushes the pick on the way into the heavy strokes.
    if art == 20 and (strong or pos in (2, 22, 37, 46, 54, 70, 74, 94)):
        brush = pick("Mute_Fret_Down", 35, (index + j * 3) % 6 + 1, -0.006)
        y += r.hp(brush, 550) * (0.16 if strong else 0.09)
    # Follow the stroke with the rasp of the pick travelling across the string.
    scratch = (
        root
        / "Noise"
        / "Picking_Noise"
        / f"Picking_Noise{1 + (index * 5 + j * 7) % 18}_Mono.flac"
    )
    chip, s = sf.read(scratch)
    chip = sg.resample_poly(chip, R, s)
    rasp = np.interp(
        (t + 0.011) * R * (0.81 + 0.15 * force),
        np.arange(len(chip)),
        chip,
        left=0,
        right=0,
    )
    y += r.hp(rasp, 1100) * (0.036 if art == 21 else 0.057 if strong else 0.044)
    if pos in (5, 7, 15, 23, 38, 47, 49, 55, 65, 71, 81, 95):
        y *= np.exp(-np.maximum(0, t - 0.049) * 7)

    if len(notes) > 1:
        fifth, at = recording("Mute_Down", 42, (index + j) % 3 + 1, j)
        u = phase - (notes[1][0] - notes[0][0]) * R * speed
        y += np.interp(at + u, np.arange(len(fifth)), fifth, left=0) * (
            0.16 if strong else 0.095
        )
    # Scrape precedes the body, then the palm settles.
    y = r.eq(r.hp(y, 85), 1700, 0.65, 3.2)
    y += r.hp(y, 2200) * (0.22 + 1.3 * np.exp(-abs(t) / 0.028))
    return y
