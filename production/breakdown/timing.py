# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["numpy==2.4.6", "scipy==1.17.1", "mido==1.3.3", "pedalboard==0.9.26", "soundfile==0.14.0"]
# ///
"""Take 25. Run after render.py in the same scratch directory."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy

import numpy as np
import soundfile as sf
from scipy import ndimage as ndi
from scipy import signal as sg

import render as r
import score as sc
from palm import palm, picks, recording, root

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


def slide(j, notes, t):
    # The 3ST samples span three consecutive fret positions. For a single
    # fret, start halfway through the recorded movement.
    y = np.zeros(len(t))
    for k, (_, key, _) in enumerate(notes):
        name = ("c", "c#", "d", "d#", "e", "f", "f#", "g", "g#", "a", "a#", "b")[
            key % 12
        ] + str(key // 12 - 1)
        file = root / "Slide_Down" / "3ST" / f"{name}_Slide_Down_3ST.flac"
        x, s = sf.read(file, frames=42000, always_2d=True)
        phase = (t - 0.003 * k) * s * 11 / 12 * 2 ** ((-0.45 + 0.066 * j) / 12)
        z = np.interp(phase + 0.105 * s, np.arange(len(x)), x[:, j], left=0)
        y += z * (0.162, 0.107, 0.073)[k]
    return r.eq(r.hp(y, 73), 1250, 0.9, 3.8)


def contact(dry, j, at, kind, i, key, gain):
    take = (i * 3 + j * 5) % 8 + 1
    if kind == "lift":
        file = root / "Release3" / f"b1_Rel3_{take}.flac"
    else:
        file = root / "Noise" / "Hard_Stop" / f"Hard_Stop{take}.flac"
    x, s = sf.read(file, always_2d=True)
    t = np.arange(0, 0.108, 1 / R)
    rate = s * 11 / 12 * 2 ** ((key - 35 - 0.45) / 12)
    y = np.interp(t * rate, np.arange(len(x)), x[:, j % x.shape[1]])
    env = np.interp(t, [0, 0.004, 0.022, 0.046, 0.106], [0, 1, 0.89, 0.38, 0])
    a = round(R * at)
    dry[a : a + len(t)] += r.hp(y, 180) * env * gain


def power_chord(j, pos, notes, t, deck):
    # Roll over the strings faster on accents. On passing chords only
    # brush the octave, letting the lower two strings carry the pitch.
    push = pos in (8, 40, 68, 76, 86, 92)
    catch = pos in (4, 10, 36, 42)
    spacing = (0.68 if push else 1.27 if catch else 1) * (
        1.45 if j and pos in (4, 16, 28, 70, 92, 108, 116) else 1
    )
    y = np.zeros(len(t))
    for k, (at, key, v) in enumerate(notes):
        take = deck.get(key, (j + k) % 3) + 1
        deck[key] = take % 3
        raw, onset = recording("Sus_Down", key, take, j)
        landing = (at - notes[0][0]) * spacing
        u = t - landing
        cents = -47 + 6 * j + (-2, 2, 0)[take - 1]
        cents += (22 if push else 13) * np.exp(-np.maximum(u, 0) / 0.064)
        if k == 1 and j and pos in (20, 68, 84, 92, 100, 116):
            # Pull the tritone towards the fifth with the ring finger,
            # leaving the index finger planted on the root.
            depth = {20: 43, 68: 63, 84: 44, 92: 95, 100: 54, 116: 71}[pos]
            cents += (
                np.interp(
                    u,
                    [0.03, 0.17, 0.26, 0.43, 0.65, 0.8],
                    [0, 0.18, 0.47, 0.92, 1, 0.72],
                )
                * depth
            )
            cents += np.sin(u * 34) * np.clip(u * 20 - 3, 0, 12)
        if j and pos in (20, 68, 84):
            cents += np.interp(u, [0.008, 0.1, 0.16, 0.32], [0, 26, 23, 0])
        if k == 0 and pos in (8, 10, 40, 76, 108, 122, 124):
            # Start to move the fretting hand towards the next chord.
            cents -= np.clip((u - 0.21) / 0.1, 0, 1) ** 2 * (32 if j else 55)
        if pos in (16, 70, 80, 86, 92):
            cents += np.sin(u * 29 + 1.8 * j) * np.clip((u - 0.14) * 21, 0, 10)
        phase = np.cumsum(11 / 12 * 2 ** (cents / 1200))
        phase -= phase[np.argmin(abs(u))]
        string = np.interp(phase + onset, np.arange(len(raw)), raw, left=0)
        # The low string stops before the upper voices.
        end = t[-1] - (0.015 if k == 0 else 0.002)
        unfretted = np.clip((t - end + 0.049) / 0.046, 0, 1)
        level = (1 - 0.75 * unfretted**2) * (
            0.213,
            0.175,
            0.104 if not catch else 0.043,
        )[k]
        # The heel returns to the low string first on the moving chords.
        if k == 0 and pos in (4, 10, 20, 36, 68, 76, 84, 86):
            level *= np.exp(-np.maximum(0, u - 0.081) * (8.2 if j == 0 else 4.4))
        if k == 1 and j == 1 and pos in (8, 40, 42, 68):
            level *= 1.37
        y += string * level * (v / 120) ** 1.6
    return r.eq(r.hp(y, 78), 1460, 1, 3.3)


def harmonic(wave, pos, u):
    # Let the upper harmonic emerge from the sustained chord.
    early = pos != sc.END
    file = root / (
        "Picking_Harmonics/b2_Picking_Harmonics3.flac"
        if early
        else "Natural_Harmonics/b4_Natural_Harmonics1.flac"
    )
    harm, s = sf.read(file, always_2d=True)
    bend = np.interp(
        u, [0, 0.102, 0.24, 0.32, 0.41, 1, 2.6], [0, 0, 0.46, 0.29, 0.03, 0.05, -0.12]
    )
    offset = 3 if pos == 42 else 0
    rate = s / R * 11 / 12 * 2 ** ((offset - 0.43 + bend) / 12)
    h = np.interp(np.cumsum(rate) + s * 0.09, np.arange(len(harm)), harm[:, 1])
    if early:
        amount = np.interp(
            u, [0, 0.034, 0.124, 0.217, 0.35], [0, 0.032, 0.31, 0.265, 0.035]
        )
    else:
        amount = np.interp(
            u, [0, 0.61, 1.19, 2.08, 3.34], [0, 0.005, 0.058, 0.154, 0.218]
        )
    lose_grip = amount * (2 if early else 4)
    return wave * (1 - lose_grip) + h * amount


def play_channel(j):
    dry = np.zeros(round(sc.DURATION * R), dtype=np.float32)
    starts = rhythm(j)
    chords = groups(sc.parts[j])
    deck = {20: picks(j), 21: picks(j + 2)}
    count = 0
    strings = {}
    glides = sc.slides if j == 0 else {}
    if len(starts) != len(sc.parts[j].strokes) + 1 or np.any(np.diff(starts) <= 0):
        raise ValueError("Guitar strokes must be in playing order")
    for i, stroke in enumerate(material(j)):
        _, art, notes, x, d = stroke
        begin, end = starts[i : i + 2]
        pos, length, _ = sc.parts[j].strokes[i]
        following, other = chords[i + 1][1:] if i + 1 < len(chords) else (0, notes)
        muted = art in (20, 21)
        next_mute = following in (20, 21)
        move = other[0][1] - notes[0][1]
        # Let the pick catch the same string. Release the grip earlier when
        # the hand must travel, and lean the palm onto ringing chords.
        if not move:
            gap, fade = (0.010, 0.023) if muted else (0.009, 0.025)
        elif muted and not next_mute:
            gap, fade = 0.014, 0.023
        elif next_mute:
            gap, fade = 0.028, 0.020
        else:
            gap, fade = 0.010, 0.035
        if j:
            gap -= 0.006
        if pos in (2, 14, 22, 34, 46, 54, 66, 70, 74):
            gap += 0.012 if not j else 0.005
        if pos in (47, 55, 65):
            gap += 0.009
        stop = min(end - gap, begin + length + 0.022)
        join = fade
        if art == 17 and pos != sc.END:
            d = 39
        if pos in glides:
            d = 72 if glides[pos] == 1 else 125
        steps = (
            glides.get(sc.parts[j].strokes[i + 1][0]) if i + 1 < len(chords) else None
        )
        if steps:
            stop = end - (0.043 if steps == 1 else 0.088)
            join = 0.023
        if muted and pos in (2, 14, 22, 26, 34, 46, 54, 66, 74):
            stop -= 0.004 if j == 0 else 0.001
        if pos == sc.END:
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
        if art == 17 and pos != sc.END and pos not in glides:
            wave = power_chord(j, pos, notes, t - begin, strings)
        if pos in glides:
            wave = slide(j, notes, t - begin)
            fade_in = np.clip((t - a / R) / 0.033, 0, 1)
            env = (
                fade_in**0.8
                * np.cos(np.pi / 2 * np.clip((t - stop + join) / (2 * join), 0, 1)) ** 2
            )
        if muted:
            wave = palm(j, count, pos, art, notes, t - begin, deck)
            count += 1
            # Tighten the heel on the upstroke, leave the accent ringing.
            close = np.maximum(0, t - begin - (0.038 if art == 21 else 0.08))
            rate = 9 if art == 21 else 4 if pos % 4 else 1.6
            wave = wave * np.exp(-rate * close)
            if pos in (0, 24, 32, 48, 64, 74):
                wave = wave * (1 + 0.36 * np.exp(-np.maximum(t - begin, 0) / 0.052))
        if pos in (20, 68, 84, 86, 100, 116) and art == 17:
            # The chord opens on the accent. Let the right hand damp it
            # progressively instead of sustaining at full volume up to the cut.
            age = t - begin
            edge = r.hp(wave, 950)
            lean = np.interp(
                age, [0, 0.057, 0.168, 0.29, 0.55], [0, 0.05, 0.47, 0.76, 0.85]
            )
            amount = 0.79 if j == 0 else 0.46
            wave = (wave - edge * lean * 0.54) * (1 - lean * amount * 0.87)
        if art == 17 and pos in (8, 10, 20, 36, 40, 42, 68, 76, 84, 86):
            # Brush the low string with the heel of the picking hand before
            # the move, while the higher chord tones continue to ring.
            low = sg.sosfiltfilt(sg.butter(2, 270, fs=R, output="sos"), wave)
            rest = np.clip((t - stop + 0.122) / 0.105, 0, 1)
            wave = wave - low * 0.78 * rest
            wave = wave * (1 - (0.83 if j == 0 else 0.63) * rest**2)
        if not muted and following == 17 and move and pos not in glides:
            # Relax the fretting fingers just before the next chord.
            release = np.clip((t - stop + 0.056) / 0.055, 0, 1)
            wave = wave * (1 - 0.68 * release**2)
        if not muted and next_mute and pos not in (20, 68):
            rest = np.clip((t - stop + 0.082) / 0.068, 0, 1)
            wave = wave * (1 - 0.72 * rest) - r.hp(wave, 900) * 0.19 * rest
        if j and pos in (42, sc.END):
            wave = harmonic(wave, pos, t - begin)
        if pos in (2, 10, 26, 34, 38, 47, 55, 65):
            wave = wave * (0.67 if j == 0 else 0.68)
        if pos in (2, 20, 34, 39, 47, 55, 66, 84):
            contact(dry, j, stop - 0.009, "stop", i, notes[0][1], 0.036)
        if muted and pos in (2, 26, 34, 37, 38, 47, 49, 55, 65):
            # Let the heel deaden the fundamental while the pick still rasps.
            body = sg.sosfiltfilt(sg.butter(2, 420, fs=R, output="sos"), wave)
            wave -= body * np.interp(t - begin, [0, 0.035, 0.109], [0.04, 0.19, 0.44])
        if muted and pos in (0, 24, 32, 48, 64, 96, 112):
            wave *= 1.19
        if muted and end - stop > 0.075:
            # Leave a little string decay under the muting hand.
            rest = np.clip((t - stop + 0.11) / 0.13, 0, 1)
            wave = (wave - r.hp(wave, 1150) * rest * 0.45) * (1 - 0.86 * rest**2)
        dry[a:b] += wave * env
        # A real release carries the contact of the muting hand through the
        # gap. Use the outgoing key for the short pitched component.
        if j == 1 and pos in (8, 10, 40, 42, 86, 90):
            # Fret hand brushes the strings during the position change.
            x, at = recording("Mute_Fret_Down", 35, i % 6 + 1, j)
            u = np.arange(0, 0.092, 1 / R)
            y = np.interp(at + (u - 0.009) * R * 11 / 12, np.arange(len(x)), x, left=0)
            a = round((stop - 0.052) * R)
            dry[a : a + len(u)] += r.hp(y, 540) * np.interp(
                u, [0, 0.009, 0.043, 0.092], [0, 0.046, 0.028, 0]
            )
        if pos in (50, 56, 86, 103, 118):
            contact(dry, j, stop - 0.021, "stop", i, notes[0][1], 0.045)
        elif next_mute and not muted and art == 17:
            contact(dry, j, stop - 0.025, "lift", i, notes[0][1], 0.029)
        elif muted and following == 17:
            contact(dry, j, stop - 0.023, "lift", i, notes[0][1], 0.016)
        elif muted and next_mute:
            contact(
                dry,
                j,
                stop - 0.015,
                "stop",
                i,
                notes[0][1],
                0.013 if art == 20 else 0.021,
            )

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
    sf.write("take25-guitars.wav", r.solo(guitars), R, subtype="PCM_24")
    bass, drums = r.bass(), r.kit()
    sf.write(
        "take25-rhythm.wav",
        r.mix(np.zeros_like(guitars), bass, drums),
        R,
        subtype="PCM_24",
    )
    sf.write("breakdown-25.wav", r.mix(guitars, bass, drums), R, subtype="PCM_24")
