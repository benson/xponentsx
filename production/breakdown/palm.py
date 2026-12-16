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
def recording(kind, note, take, side, *, full=False):
    name = ("c", "c#", "d", "d#", "e", "f", "f#", "g", "g#", "a", "a#", "b")[
        note % 12
    ] + str(note // 12 - 1)
    file = root / kind / f"{name}_{kind}{take}.flac"
    x, s = sf.read(file, dtype="float32", frames=-1 if full else 88200, always_2d=True)
    y = sg.resample_poly(x[:, side], R, s)
    noise = np.abs(r.hp(y[:4800], 1900))
    a = np.argmax(noise > 0.20 * noise.max())
    # A faint scratch may precede the actual pick release by over 20ms.
    # Align to the body of the attack and retain the lead-in on both sides.
    if not full and kind.startswith(("Sus_", "Mute_")) and "Fret" not in kind:
        edge = r.hp(y[: 48 * 58], 1000)
        energy = np.sum(edge.reshape(-1, 48) ** 2, axis=1)
        center = (
            np.argmax(energy)
            if kind.startswith("Mute")
            else np.argmax(energy >= energy.max() * 0.20)
        )
        a = 48 * center + np.argmax(abs(edge[48 * center : 48 * (center + 1)]))
    return y, a


def picks(side):
    # Exhaust the recorded variations in each direction before reusing one.
    rng = random.Random(511 + side)
    while True:
        choices = [(key, take) for key in (33, 34, 35, 36, 37) for take in (1, 2, 3)]
        rng.shuffle(choices)
        yield from choices


def palm(j, index, pos, art, notes, t, deck, grip=0, rake=0):
    key, vel = notes[0][1:]
    strong = pos % 4 == 0
    force = np.clip((vel - 90) / 36 + 0.29 * grip, 0, 1.25)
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
        return np.interp(loc, np.arange(len(wave)), wave, left=0, right=0)

    y = pick(kind, source, take) * (0.127 + 0.076 * force)
    # Change the contact point across a phrase. A little free string through
    # the palm brings back the ring between consecutive downstrokes.
    free = pick("Sus_Up" if art == 21 else "Sus_Down", source, (index + j) % 3 + 1)
    ring = 0.024 + 0.041 * force + (0.016 if pos in (2, 14, 34, 54, 66) else 0)
    # The wrist opens slightly as the pick clears the string and comes back
    # down sooner on the short return strokes. Leave the pick onset in place.
    landing = (0.025 if art == 21 else 0.044 if strong else 0.036) + 0.008 * j
    landing *= 1 - 0.40 * grip + 0.15 * rake
    ring *= 1 - 0.44 * grip
    ease = np.interp(
        t,
        [-0.01, 0.003, landing, landing + 0.031, landing + 0.086],
        [0, 0.12, 1, 0.56, 0],
    )
    if j and pos in (0, 6, 22, 34, 66, 74, 98, 106, 114):
        # One hand leaves the string looser through the end of the chug.
        ring += np.interp(t, [0.03, 0.115, 0.24, 0.32], [0, 0.04, 0.072, 0.031])
    # Keep the muted recording in front. Let more of the low
    # open string leak through the heel when the grip eases.
    leak = 0.50 - 0.14 * grip
    y += ((1 - leak) * r.lp(free, 650) + leak * free) * (
        ring + (0.064 + 0.095 * force) * ease
    )

    # On a planted downstroke more of the wound string survives the palm.
    if art == 20:
        y += (
            r.lp(free, 420)
            * np.interp(t, [0.01, 0.06, 0.13, 0.25], [0, 0.038, 0.045, 0.018])
            * force
        )
    # A deadened string brushes the pick on the way into the heavy strokes.
    if art == 20 and (strong or pos in (2, 22, 37, 46, 54, 74)):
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
        (t + 0.004 - 0.003 * rake) * R * (0.67 + 0.12 * force),
        np.arange(len(chip)),
        chip,
        left=0,
        right=0,
    )
    y += r.hp(rasp, 1100) * (0.023 if art == 21 else 0.044 if strong else 0.032)
    if art == 21:
        y *= np.exp(-np.maximum(0, t - 0.049) * 2.9)

    voices = np.zeros((len(t), len(notes)))
    voices[:, 0] = y
    if len(notes) > 1:
        fifth, at = recording("Mute_Down", 42, (index + j) % 3 + 1, j)
        # The fifth has its own pick pressure and the palm lands later.
        delay = (notes[1][0] - notes[0][0]) * (1 + 0.32 * rake - 0.20 * grip)
        u = np.cumsum(
            11
            / 12
            * 2 ** ((tuning - 0.024 + 0.11 * np.exp(-np.maximum(t, 0) / 0.038)) / 12)
        )
        u -= u[np.argmin(abs(t - delay))]
        voices[:, 1] = (
            np.interp(at + u, np.arange(len(fifth)), fifth, left=0, right=0)
            * (0.16 if strong else 0.095)
            * (1 + 0.35 * rake)
            * np.exp(-np.maximum(t - 0.079, 0) * 2.1)
        )
    # Scrape precedes the body, then the palm settles.
    y = r.eq(r.hp(voices, 75), 195, 0.81, 3.5)
    y = r.eq(y, 1700, 0.65, 2.1)
    release = 0.027 + 0.014 * force - 0.011 * grip
    y += (
        r.hp(y, 2200)
        * (0.12 + (1.05 + 0.45 * rake) * np.exp(-abs(t) / release))[:, None]
    )
    return y
