"""Guitar voices, low to high. Keys are before the common varispeed shift."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy

import numpy as np
import soundfile as sf

import render as r
import score as sc

# The upper answer uses standard intervals over the same low A.
# This puts its bent fifth two frets above the open string.
OPEN = ((35, 42, 47, 52, 56, 61), (35, 40, 45, 50, 54, 59))


def fingering(keys, j=0):
    # Use the middle strings for inverted fifths. The pinches and the
    # downward glissando of the low string are both played up the neck.
    first = (
        0
        if keys[0] < 42
        else 1
        if len(keys) > 1
        else max(i for i, key in enumerate(OPEN[j]) if key <= keys[0])
    )
    slots = range(first, first + len(keys))
    if not all(0 <= key - OPEN[j][i] <= 24 for key, i in zip(keys, slots)):
        raise ValueError(f"Unplayable voicing {keys}")
    return slots


def texture_strings():
    # Split the third guitar before amplification. Each pass retains the
    # original bends, articulation switches and individual note releases.
    part = sc.overdub
    slots = {}
    keys = []
    for i, (t, m) in enumerate(part.events):
        if m.type != "note_on":
            continue
        if m.note < 30:
            keys = []
            continue
        keys.append(m.note)
        slots[i] = slots[i + 1] = fingering(keys)[-1]

    def voice(k):
        p = deepcopy(part)
        p.events = [e for i, e in enumerate(p.events) if slots.get(i, k) == k]
        name = f"texture-{6 - k}"
        r.sample(p, name)
        return r.tune(r.read(name)[:, 0])

    x = np.zeros((round(sc.DURATION * r.R), 6), dtype="f")
    with ThreadPoolExecutor(3) as pool:
        for k, wave in zip(range(3), pool.map(voice, range(3))):
            x[:, k] = wave
    sf.write("texture-strings.wav", x, r.R, subtype="FLOAT")
    r.amplify("texture", "5150", 0, x.sum(axis=1), r.R)


if __name__ == "__main__":
    texture_strings()


def process_strings(bus, j):
    # Each winding has its own attack and bearing on the pickup.
    # Use only the other strings' recorded motion for sympathetic ringing.
    from scipy import signal as sg

    out = np.zeros_like(bus)
    for k, key in enumerate(OPEN[j]):
        x = bus[:, k]
        if not x.any():
            continue
        focus = (890, 1510, 1960, 2540, 3200, 3900)[k]
        y = r.eq(x, focus, 1.35, (0.8, 1.5, 1.8, 1.4, 1.1, 0.9)[k])
        out[:, k] = (
            y
            * ((1, 0.94, 0.85, 0.8, 0.79, 0.74), (1, 1.04, 1.09, 0.97, 0.93, 0.9))[j][k]
        )
        f = 440 * 2 ** ((key - 69 + (-0.47 + 0.06 * j)) / 12) * 11 / 12
        other = bus.sum(axis=1) - x
        for partial, weight in [(2, 0.072), (3, 0.044)]:
            b, a = sg.iirpeak(f * partial, 36 + 8 * k, fs=r.R)
            out[:, k] += weight * sg.lfilter(b, a, other)
    return out
