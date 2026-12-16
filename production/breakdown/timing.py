# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["numpy==2.4.6", "scipy==1.17.1", "mido==1.3.3", "pedalboard==0.9.26", "soundfile==0.14.0"]
# ///
"""Take 22. Run after render.py in the same scratch directory."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy

import numpy as np
import soundfile as sf
from scipy import ndimage as ndi
from scipy import signal as sg

import render as r
import score as sc
from palm import palm, picks

R = r.R


# Each stroke in its own space with time to ring out fully before recording the next one.
def groups(part):
    a = []
    for at, m in part.events:
        if m.type == "note_on" and m.note < 30:
            a.append((at + 0.034, m.note, []))
        if m.type == "note_on" and m.note >= 30:
            a[-1][2].append((at, m.note, m.velocity))
    return a


def bank(part):
    p = deepcopy(part)
    p.events = [(t, m) for t, m in p.events if t < 0.03]
    slots = []
    last = 0.20
    chords = groups(part)
    for i, (at, art, notes) in enumerate(chords):
        slots.append(last)
        p.note(last - 0.034, 0.018, art)
        # Keep every control with the stroke that generated it, including
        # returns from bends that fall near the next pick.
        start = part.strokes[i][2]
        end = part.strokes[i + 1][2] if i + 1 < len(chords) else len(part.events)
        for t, m in part.events[start:end]:
            if m.type in ("control_change", "pitchwheel"):
                p.events.append((last + t - at, m))
        for t, key, v in notes:
            p.note(last + t - at, 1.02 if i < len(chords) - 1 else 4.1, key, v)
        last += 1.52
    p.cc(last + 3, 1, 0)
    return p, slots


def make(j):
    p, _ = bank(sc.parts[j])
    r.sample(p, "muted" + str(j))


def detect(x, art):
    # Estimate the pick attack in milliseconds from the first 100 ms.
    y = r.hp(x[:4800], 1200)
    env = np.sqrt(
        ndi.uniform_filter1d(np.mean(y[:4800].reshape(-1, 48) ** 2, axis=1), 4).clip(0)
    )
    onset = int(np.argmax(env > env[:72].max() * 0.265))
    if art not in (17, 23):
        return onset
    # The pick rolls across several strings, so let the scratch fall just before the beat.
    y = sg.sosfilt(
        sg.butter(3, [1400, 6700], fs=R, btype="bandpass", output="sos"), x[:4800]
    )
    env = np.sqrt(
        ndi.uniform_filter1d(np.mean(y.reshape(-1, 48) ** 2, axis=1), 4).clip(0)
    )
    attack = int(np.argmax((env - np.roll(env, 5))[:65]))
    return onset + round(0.75 * np.clip(attack - onset, 4, 23))


def material(j):
    y = sg.resample_poly(r.read("muted" + str(j))[:, j], 12, 11)
    _, slots = bank(sc.parts[j])
    for (t, art, notes), slot in zip(groups(sc.parts[j]), slots):
        sample = y[
            round(slot * R) : round((slot + 1.21) * R) if slot != slots[-1] else None
        ]
        delay = 40 if art in (20, 21) else detect(sample, art)
        yield t, art, notes, sample, delay


def rhythm(j):
    return [at for at, _, _ in groups(sc.parts[j])] + [sc.DURATION]


def play_channel(j):
    dry = np.zeros(round(sc.DURATION * R), dtype=np.float32)
    starts = rhythm(j)
    deck = {20: picks(j), 21: picks(j + 2)}
    count = 0
    for i, stroke in enumerate(material(j)):
        _, art, notes, x, d = stroke
        begin, end = starts[i : i + 2]
        pos, length, _ = sc.parts[j].strokes[i]
        # Use the scored release, with room for the next pick to overlap.
        fast = end - begin < 0.24
        stop = min(begin + length, end + 0.012)
        join = (0.033 if fast else 0.054) if art in (20, 21) else 0.044
        if pos == 58:
            stop = begin + 0.20
        elif art == 8:
            stop = end - 0.058
        elif pos == 71:
            stop = begin + 0.154
        elif pos == 96:
            stop = end
        # Overlap decay with the next pick, before both go into the same amp.
        a = round(begin * R) - 48 * d
        b = min(round((stop + join) * R), len(dry))
        t = np.arange(a, b) / R
        env = (
            np.sin(
                np.interp(
                    t, [a / R, begin - 0.004, stop - join, stop + join], [0, 1, 1, 0]
                )
                * np.pi
                / 2
            )
            ** 2
        )
        wave = x[: b - a]
        # Slide between fretted chords, leaving open-string attacks alone.
        if pos in (8, 10, 40, 42, 76) and j == 0:
            interval = -1 if pos in (8, 40) else -2
            sweep = np.clip((t - stop + 0.058) / 0.052, 0, 1)
            step = 2 ** (interval * (sweep * sweep * (3 - 2 * sweep)) / 12)
            wave = np.interp(np.cumsum(step) - 1, np.arange(len(x)), x)
        if art in (20, 21):
            wave = palm(j, count, pos, art, notes, t - begin, deck)
            count += 1
        dry[a:b] += wave * env
    y = r.hp(dry, 64)
    r.amplify("timed-" + sc.parts[j].name, ("6505mxr", "5150")[j], j, y, R)


if __name__ == "__main__":
    amp = r.read("textureamp")
    # The quiet sustained guitar has 31 ms of pick lead-in.
    sf.write("timed-texture.wav", np.pad(amp[1488:], (0, 1488)), R, subtype="FLOAT")
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(make, range(2)))
        list(pool.map(play_channel, range(2)))
    guitars = r.guitars(looser=True, prefix="timed-", texture="timed-texture")
    sf.write("take22-guitars.wav", r.solo(guitars), R, subtype="PCM_24")
    sf.write("breakdown-22.wav", r.mix(guitars, r.bass(), r.kit()), R, subtype="PCM_24")
