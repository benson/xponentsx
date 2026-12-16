# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["numpy==2.4.6", "scipy==1.17.1", "mido==1.3.3", "pedalboard==0.9.26", "soundfile==0.14.0"]
# ///
"""Take 18. Run after render.py in the same scratch directory."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy

import numpy as np
import soundfile as sf
from scipy import ndimage as ndi
from scipy import signal as sg

import render as r
import score as sc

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


def bank(part, open_strings):
    p = deepcopy(part)
    p.events = [(t, m) for t, m in p.events if t < 0.03]
    slots = []
    last = 0.20
    chords = groups(part)
    for i, (at, art, notes) in enumerate(chords):
        slots.append(last)
        p.note(
            last - 0.034, 0.018, art - 3 if open_strings and art in [20, 21] else art
        )
        for t, m in part.events:
            if (m.type == "control_change" and abs(t - at + 0.04) < 0.002) or (
                m.type == "pitchwheel" and at - 0.004 <= t < at + 0.12
            ):
                p.events.append((last + t - at, m))
        if art == 10:
            for t, m in part.events:
                if m.type == "pitchwheel" and at + 0.12 <= t < at + 0.5:
                    p.events.append((last + t - at, m))
        for t, key, v in notes:
            p.note(last + t - at, 1.02 if i < len(chords) - 1 else 4.1, key, v)
        last += 1.52
    p.cc(last + 3, 1, 0)
    return p, slots


def make(pair):
    j, op = pair
    p, _ = bank(sc.parts[j], op)
    r.sample(p, ("open" if op else "muted") + str(j))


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


def material(j, op=False):
    y = sg.resample_poly(r.read(("open" if op else "muted") + str(j))[:, j], 12, 11)
    _, slots = bank(sc.parts[j], op)
    for (t, art, notes), slot in zip(groups(sc.parts[j]), slots):
        sample = y[
            round(slot * R) : round((slot + 1.21) * R) if slot != slots[-1] else None
        ]
        delay = detect(sample, art)
        yield t, art, notes, sample, delay


def rhythm(j):
    kicks = [t for t, m in sc.kick.events if m.type == "note_on"]
    times = []
    for i, (t, art, notes) in enumerate(groups(sc.parts[j])):
        k = min(kicks, key=lambda x: abs(t - x))
        base = k if abs(k - t) < 0.07 else t + [0.021, 0.014][j]
        # Let the two hands lead into the fast runs, then lean back into the slower riff.
        if i in (8, 29):
            base = (
                min(
                    (at for at, msg in sc.snare.events if msg.type == "note_on"),
                    key=lambda x: abs(t - x),
                )
                - 0.015
            )
        offset = (-0.004 if j == 0 else 0.004) + (0.004 if art == 21 else 0)
        pull = 0.25 if i < 41 else 0.18
        if i in (3, 4, 5, 24, 25, 26):
            offset -= 0.005
        if i in (41, 51, 60):
            offset -= 0.003
        if i in (44, 49, 54, 55, 56, 57):
            offset += 0.002
        times.append(
            (1 - pull) * base
            + pull * (t + [0.021, 0.014][j])
            + offset
            + 0.003 * np.sin(i * 1.76 + j)
        )
    return times + [sc.DURATION]


def play_channel(j):
    dry = np.zeros(round(sc.DURATION * R), dtype=np.float32)
    loose = np.zeros_like(dry)
    starts = rhythm(j)
    for i, (stroke, ring) in enumerate(zip(material(j), material(j, True))):
        _, art, _notes, x, d = stroke
        begin, end = starts[i : i + 2]
        # Leave the drum fill, scrape and half-time snare clear.
        if i == 39:
            end = begin + [0.32, 0.38][j]
        if i == 40:
            end = begin + [0.54, 0.56][j]
        if i == 46:
            end = begin + [0.48, 0.506][j]
        fast = end - begin < 0.24
        join = 0.035 if fast else 0.051
        stop = end - [0.005, -0.006][j]
        if art in (17, 23) and i in (2, 8, 14, 23, 29, 35, 44, 50, 54, 57):
            stop -= 0.019 if j == 0 else 0.009
        if art in (20, 21) and not fast:
            stop -= 0.015 if j else 0.022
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
        if i in (6, 7, 27, 28, 49) and j == 0:
            interval = {6: -1, 7: -2, 27: -1, 28: -2, 49: -2}[i]
            sweep = np.clip((t - stop + 0.058) / 0.052, 0, 1)
            step = 2 ** (interval * (sweep * sweep * (3 - 2 * sweep)) / 12)
            wave = np.interp(np.cumsum(step) - 1, np.arange(len(x)), x)
        dry[a:b] += wave * env
        if art in (20, 21):
            y, delay = ring[-2:]
            depth = (
                [0.14, 0.08, 0.18, 0.07, 0.19][(i + j * 2) % 5]
                if art == 20
                else [0.15, 0.105][j]
            )
            a = round(begin * R) - delay * 48
            t = np.arange(a, b) / R
            env = np.interp(
                t - begin,
                [0, 0.017, 0.072, stop - begin - 0.025, stop - begin + 0.035],
                [0, 0.4, 1, 0.88, 0],
            )
            loose[a:b] += y[: b - a] * env * depth * 0.58
    y = r.hp(dry + r.hp(loose, 140), 64)
    r.amplify("timed-" + sc.parts[j].name, ("6505mxr", "5150")[j], j, y, R)


if __name__ == "__main__":
    amp = r.read("textureamp")
    # The quiet sustained guitar has 31 ms of pick lead-in.
    sf.write("timed-texture.wav", np.pad(amp[1488:], (0, 1488)), R, subtype="FLOAT")
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(make, [(0, False), (1, False), (0, True), (1, True)]))
        list(pool.map(play_channel, range(2)))
    guitars = r.guitars(looser=True, prefix="timed-", texture="timed-texture")
    sf.write("take18-guitars.wav", r.solo(guitars), R, subtype="PCM_24")
    sf.write("breakdown-18.wav", r.mix(guitars, r.bass(), r.kit()), R, subtype="PCM_24")
