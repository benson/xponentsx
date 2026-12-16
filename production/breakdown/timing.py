# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["numpy==2.4.6", "scipy==1.17.1", "mido==1.3.3", "pedalboard==0.9.26", "soundfile==0.14.0"]
# ///
"""Take 37. Run after render.py in the same scratch directory."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy

import numpy as np
import soundfile as sf
from scipy import ndimage as ndi
from scipy import signal as sg

import render as r
import score as sc
from fretboard import OPEN, fingering, process_strings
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
            p.note(last + t - at, 1.02 if i < len(chords) - 1 else 6.55, key, v)
        last += 1.52
    p.cc(last + 6.5, 1, 0)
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


def slide(j, notes, t, *, reprise=False):
    # The 3ST samples span three consecutive fret positions. For a single
    # fret, start halfway through the recorded movement.
    y = np.zeros((len(t), len(notes)))
    for k, (_, key, _) in enumerate(notes):
        name = ("c", "c#", "d", "d#", "e", "f", "f#", "g", "g#", "a", "a#", "b")[
            key % 12
        ] + str(key // 12 - 1)
        file = root / "Slide_Down" / "3ST" / f"{name}_Slide_Down_3ST.flac"
        x, s = sf.read(file, frames=42000, always_2d=True)
        phase = (t - 0.003 * k) * s * 11 / 12 * 2 ** ((-0.45 + 0.066 * j) / 12)
        # On the repeat let the low string arrive first. Take more of
        # the recorded slide into the chord, with a slower last finger.
        if reprise:
            phase += s * (0.018 - k * 0.007 + np.clip(t, -0.06, 0.06) * 0.15)
        z = np.interp(phase + 0.105 * s, np.arange(len(x)), x[:, j], left=0, right=0)
        y[:, k] = z * (0.162, 0.107, 0.073)[k]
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


def wrist(j, chords):
    # Carry pick angle and palm pressure across consecutive strokes. Recovery
    # depends on time since the last stroke, its width and the direction change.
    rng = np.random.default_rng(6402 + j)
    pressure = angle = 0
    last, direction, width = -2, 17, 1
    for at, art, notes in chords:
        recovery = np.exp(-(at - last) / 0.48)
        returning = art == 21
        cross = direction == 17 and art == 20
        pressure = np.clip(
            recovery * (pressure + (0.56 if cross else -0.34 if returning else 0))
            + rng.normal(0, 0.33),
            -1,
            1,
        )
        angle = np.clip(
            recovery * (angle - 0.23 * (width - 1)) + rng.normal(0, 0.49), -1, 1
        )
        yield pressure, angle
        last, direction, width = at, art, len(notes)


def power_chord(j, pos, notes, t, deck, release, space, *, lanes=None, grip=0, rake=0):
    # Roll over the strings faster on accents. On passing chords only
    # brush the octave, letting the lower two strings carry the pitch.
    push = pos in (8, 40, 68, 76, 86, 92)
    catch = pos in (10, 36)
    spacing = (0.68 if push else 1.27 if catch else 1) * (
        1.45 if j and pos in (70, 92, 108) else 1
    )
    y = np.zeros((len(t), len(notes)))
    if lanes is None:
        lanes = fingering([key for _, key, _ in notes], j)
    hard = {0: (2, 4), 32: (1, 3), 70: (3, 1), 96: (4, 2), sc.END: (4, 2)}
    for k, (at, key, v) in enumerate(notes):
        lane = lanes[k]
        fret = key - OPEN[j][lane]
        stroke = deck.get((lane, key), 0)
        deck[(lane, key)] = stroke + 1
        take = (stroke + j + k) % 3 + 1
        # Alternate neighboring recorded frets on repeated voicings and
        # restore the written pitch before the attack settles.
        offset = (0, 0, 0, 1, -1, 1, 0, -1, 1)[stroke % 9] if pos != sc.END else 0
        if pos in hard and key == 35 and k == 0:
            offset = 0
            raw, onset = recording("Sus_EX", key, hard[pos][j], j, full=pos == sc.END)
        else:
            raw, onset = recording(
                "Sus_Down", key + offset, take, j, full=pos == sc.END
            )
        landing = (at - notes[0][0]) * spacing
        if pos != sc.END:
            # The tip accelerates through the chord. Keep adjacent strings in
            # order even on a shallow stroke and lean into the lowest string.
            sweep = (0, 0.0053, 0.0095)[k] * (1 - 0.29 * grip + 0.21 * rake)
            landing = 0.34 * landing + 0.66 * spacing * sweep
        u = t - landing
        cents = -47 + 6 * j + (-2, 2, 0)[take - 1]
        cents -= 100 * offset
        force = np.clip((v - 85) / 41, 0.14, 1)
        cents += (
            (1.0, 0.66, 0.50, 0.47, 0.41, 0.37)[lane]
            * ((20 if push else 14) + 10 * grip)
            * force
            * np.exp(-np.maximum(u, 0) / (0.065 - 0.009 * lane))
        )
        cents += (0, -3, -1.5, 0.5, 1, 1.5)[lane] + min(fret, 5) * 0.55
        if fret and pos != sc.END:
            cents += np.clip((u - 0.078) * 45, 0, 6.5) * np.sin(
                u * (32 + 4 * rake) + lane * 0.53 + j + grip
            )
        if k == 1 and j and pos in (20, 68, 84, 92, 100):
            # Pull the tritone towards the fifth with the ring finger,
            # leaving the index finger planted on the root.
            depth = {20: 43, 68: 63, 84: 44, 92: 95, 100: 54}[pos]
            cents += (
                np.interp(
                    u,
                    [0.03, 0.17, 0.26, 0.43, 0.65, 0.8],
                    [0, 0.18, 0.47, 0.92, 1, 0.72],
                )
                * depth
            )
            cents += np.sin(u * 34) * np.clip(u * 20 - 3, 0, 12)

        # Shift the sounding chord without a second pick. Let the strings
        # change position a few milliseconds apart.
        if pos in sc.shifts[j]:
            fall = np.clip(
                (u - 0.279 - 0.009 * j - 0.002 * k) / (0.119 + 0.009 * j), 0, 1
            )
            cents -= 100 * fall * fall * (3 - 2 * fall)
        if pos == sc.END:
            cents += np.interp(u, [0.0, 0.19, 1.1, 2.6, 5.8], [0, 0, -4, -9, -12])
            cents += np.sin(u * (6.55 + k * 0.35) + j) * np.clip(u * 3.1, 0, 4.5)
        if pos in (76, 108):
            fall = np.clip((u - 0.267 - 0.012 * j - 0.003 * k) / 0.143, 0, 1)
            cents -= 200 * fall * fall * (3 - 2 * fall)
        if fret and pos in (0, 14, 22, 46, 70, 80, 86, 92, 96, 112):
            cents += np.sin(u * 29 + 1.8 * j) * np.clip((u - 0.14) * 21, 0, 10)
        phase = np.cumsum(11 / 12 * 2 ** (cents / 1200))
        phase -= phase[np.argmin(abs(u))]
        string = np.interp(phase + onset, np.arange(len(raw)), raw, left=0, right=0)
        if pos in (0, 112):
            # Fret the ringing chord one string at a time. Crossfade into
            # the next fret past the attack so there's no second pick.
            hammer = 0.70 + 0.012 * j + 0.006 * k
            new, start = recording("Sus_Down", key + 1, 1 + take % 3, j)
            rebound = np.interp(
                start + (u - hammer + 0.068) * R * 0.893,
                np.arange(len(new)),
                new,
                left=0,
                right=0,
            )
            w = np.clip((u - hammer) / 0.016, 0, 1) * np.pi / 2
            string = string * np.cos(w) + 0.89 * rebound * np.sin(w)
        # The palm settles on the low string. The upper strings keep
        # ringing until the fretting fingers lift or move to the next chord.
        shift = (0, 0.018, 0.032)[k] * (1.6 if j else 1)
        linger = (0.043, 0.058, 0.071)[k] if space else (0.010, 0.017, 0.023)[k]
        age = np.maximum(0, t - release - shift)
        level = np.exp(-age / linger) * (0.254, 0.162, 0.108 if not catch else 0.06)[k]
        if k == 1 and j == 1 and pos in (8, 40, 68):
            level *= 1.37
        # The treble edge of the pick catches different amounts of the
        # upper notes as its angle changes between downstrokes.
        angle = np.sin(1.37 * pos + j * 0.91) if pos == sc.END else rake
        if pos != sc.END:
            level *= (1 + 0.23 * grip) * (1 + 0.18 * rake * k)
        level *= 1 + (0.025, 0.13, 0.24, 0.18, 0.14, 0.10)[lane] * angle
        if lane and pos != sc.END:
            level *= 1 - (0.18 if lane == 1 else 0.28) * np.exp(
                -np.maximum(u, 0) / 0.044
            )
        if pos != sc.END:
            # The pick releases at a different angle from the position
            # where it first touched the string. Preserve that scrape.
            string += (
                r.hp(string, 1700) * (0.45 + 0.36 * rake) * np.exp(-abs(u) / 0.016)
            )
        y[:, k] = string * level * (v / 120) ** 1.6
    return r.eq(r.hp(y, 78), 1460, 1, 3.3)


def sustain(wave, u, j):
    # Restore the slowly dying upper partials independently of the low
    # strings. Use the level just after contact as the sustained tone.
    age = np.maximum(0, u)

    def support(x, ceiling, amount):
        rms = np.sqrt(ndi.uniform_filter1d(x**2, round(0.21 * R), axis=0).clip(0))
        reference = rms[(u > 0.095) & (u < 0.17)].mean(axis=0)
        gain = np.clip(reference / (rms + 1e-10), 0.9, ceiling)
        return x * (
            1 + (gain * amount - 1) * np.clip((age - 0.11) / 0.36, 0, 1)[:, None]
        )

    def treble(f):
        return sg.sosfiltfilt(
            sg.butter(2, f, fs=R, btype="high", output="sos"), wave, axis=0
        )

    mid, edge = treble(550), treble(1850)
    wave = (
        support(wave - mid, 7, 1)
        + support(mid - edge, 50, 1.45)
        + support(
            edge, 100, np.interp(age, [1.2, 3.6, 5.4], [1.38, 1.91, 2.4])[:, None]
        )
    )
    # Feed some of the chord back through the resonant strings. Excite
    # each overtone with the recorded chord, letting the strings beat.
    drive = r.hp(wave.sum(1), 175)
    for k, f in enumerate((55, 82.41, 110)):
        signal = np.zeros_like(drive)
        for harmonic in (3, 5, 7, 9, 12, 15, 18):
            b, a = sg.iirpeak(
                f * harmonic * (0.996 if j == 0 else 1.004), 55 + harmonic * 3, fs=R
            )
            signal += sg.lfilter(b, a, drive)
        lag = (245, 418)[j]
        wave[lag:, k] += (
            signal[:-lag]
            * np.interp(
                age[lag:], [0.25, 1.5, 3.5, 5.5, 6.6], [0, 0.15, 0.32, 0.58, 0.12]
            )
            * (0.8, 0.54, 0.36)[k]
        )
    return wave


def ring_through(dry, j):
    # A little open-string resonance survives where the hand clamps
    # the bottom string. Let it excite the same amp as the next chord.
    name = "b2" if j == 0 else "b4"
    raw, s = sf.read(
        root / "Natural_Harmonics" / f"{name}_Natural_Harmonics{j + 2}.flac",
        always_2d=True,
    )
    for pos, duration, level in [
        (0, 0.72, 0.009),
        (16, 0.86, 0.012),
        (24, 0.76, 0.010),
        (50, 0.79, 0.010),
        (56, 1.26, 0.007),
        (70, 0.89, 0.014),
        (86, 0.79, 0.012),
        (103, 0.61, 0.018),
        (118, 0.77, 0.012),
    ]:
        at = round(sc.groove(pos) * R)
        t = np.arange(round(duration * R)) / R
        rate = 11 / 12 * 2 ** ((-0.45 + 0.061 * j + 0.042 * np.sin(26 * t)) / 12)
        h = np.interp(
            np.cumsum(rate) * s / R + s * (0.22 + 0.045 * (pos % 9)),
            np.arange(len(raw)),
            raw[:, j],
            right=0,
        )
        env = np.interp(
            t / duration, [0, 0.1, 0.23, 0.38, 0.64, 1], [0, 0.14, 0.74, 1, 0.27, 0]
        )
        dry[at : at + len(t)] += h * env * level * (0.76 if j else 0.8)


def fret_motion(dry, j, end, move, take):
    # Brief contact with a wound string during the position change.
    x, rate = sf.read(
        root / "Noise" / "Slide_Noise" / f"Slide_Noise{take}.flac", always_2d=True
    )
    duration = 0.078 + 0.012 * min(abs(move), 6)
    t = np.arange(round(duration * R)) / R
    y = np.interp(t / duration * 0.166 * rate, np.arange(len(x)), x[:, j])
    y = r.hp(y, 680) * np.sin(t * np.pi / duration) ** 2
    i = round((end + 0.006) * R) - len(y)
    dry[i : i + len(t)] += y * (0.013 if move < 0 else 0.008)


def play_channel(j):
    bus = np.zeros((round(sc.DURATION * R), 6), dtype=np.float32)
    dry = bus[:, 0]
    starts = rhythm(j)
    chords = groups(sc.parts[j])
    hands = list(wrist(j, chords))
    deck = {20: picks(j), 21: picks(j + 2)}
    count = 0
    strings = {}
    glides = sc.slides if j == 0 else {}
    shifts = (
        {7: 2, 28: 5, 39: 6, 70: 13, 92: 7, 106: 9, 122: 15},
        {7: 11, 10: 4, 24: 10, 37: 3, 40: 16, 76: 12, 80: 8, 90: 14, 92: 1, 106: 2},
    )

    if len(starts) != len(sc.parts[j].strokes) + 1 or np.any(np.diff(starts) <= 0):
        raise ValueError("Guitar strokes must be in playing order")
    for i, stroke in enumerate(material(j)):
        _, art, notes, x, d = stroke
        begin, end = starts[i : i + 2]
        pos, length, _ = sc.parts[j].strokes[i]
        grip, rake = hands[i] if pos != sc.END else (0, 0)
        following, other = chords[i + 1][1:] if i + 1 < len(chords) else (0, notes)
        muted = art in (20, 21)
        next_mute = following in (20, 21)
        move = other[0][1] - notes[0][1]
        # Keep the strings live up to the next stroke. A change of
        # position needs more room than picking a string a second time.
        gap = (0.017 if move else 0.008) + (0.006 if not j else 0)
        gap *= 1 + 0.32 * grip + 0.23 * rake
        space = pos != sc.END and end - begin - length > 0.16
        if space:
            extension = {
                50: (0.057, 0.124),
                56: (0.073, 0.131),
                103: (0.075, 0.168),
                118: (0.109, 0.207),
            }
            stop = begin + length + extension.get(pos, (0.05, 0.08))[j]
        else:
            stop = end - gap
        if art == 17 and pos != sc.END:
            d = 48
        if pos in glides:
            d = 72 if glides[pos] == 1 else 125
        steps = (
            glides.get(sc.parts[j].strokes[i + 1][0]) if i + 1 < len(chords) else None
        )
        if steps:
            stop = end - (0.041 if steps == 1 else 0.076)
        if pos == sc.END:
            stop = end
        # Preserve the original recording through the release. Damping
        # happens before distortion so the last sound still drives the amp.
        tail = (0.28 if space else 0.119) if art == 17 else (0.235 if space else 0.075)
        a = round(begin * R) - 48 * d
        b = min(round((stop + tail) * R), len(dry))
        t = np.arange(a, b) / R
        rise = np.clip((t - t[0]) / max(0.001, begin - 0.004 - t[0]), 0, 1)
        env = np.sin(rise * np.pi / 2) ** 2
        env *= np.clip((t[-1] - t) / 0.018, 0, 1) ** 2
        age = np.maximum(0, t - stop)
        if art == 17 and pos not in glides:
            wave = power_chord(
                j,
                pos,
                notes,
                t - begin,
                strings,
                stop - begin,
                space,
                grip=grip,
                rake=rake,
            )
            if pos != sc.END and length > 0.60:
                hold = np.interp(
                    t - begin, [0.08, 0.27, 0.54, 0.89], [0, 0.28, 0.61, 0.88]
                )
                wave += r.hp(wave, 1120) * hold[:, None] * 1.37
                wave *= 1 + 0.17 * hold[:, None]
            if pos == sc.END:
                wave *= x[: len(t)].std() / wave.sum(axis=1).std()
        elif pos in glides:
            wave = (
                slide(j, notes, t - begin, reprise=pos == 44)
                * np.exp(-age / 0.024)[:, None]
            )
            env *= np.minimum(1, (t - t[0]) / 0.035)
        elif muted:
            wave = palm(j, count, pos, art, notes, t - begin, deck, grip, rake)
            count += 1
            if pos in (32, 48, 64):
                wave *= (1 + 0.36 * np.exp(-np.maximum(t - begin, 0) / 0.052))[:, None]
            if space:
                # Relax the grip over a longer stretch of string travel.
                # Lose the rasp first and let the low string die away last.
                rest = np.maximum(t - stop + 0.091, 0)
                wave -= r.hp(wave, 1380) * (1 - np.exp(-rest / 0.065))[:, None] * 0.74
                wave *= np.exp(-rest / (0.093 if j else 0.072) - age / 0.105)[:, None]
            else:
                wave *= np.exp(-age / (0.014 if move else 0.009))[:, None]
        else:
            wave = (x[: b - a] * np.exp(-age / 0.018))[:, None]
        if pos == sc.END:
            wave = sustain(wave, t - begin, j)
        if pos in (10, 34, 38, 55, 65):
            wave = wave * (0.67 if j == 0 else 0.68)
        if pos in (20, 34, 39, 55, 66, 84):
            contact(dry, j, stop - 0.009, "stop", i, notes[0][1], 0.036)
        if muted and pos in (34, 37, 38, 55, 65):
            # Let the heel deaden the fundamental while the pick still rasps.
            body = sg.sosfiltfilt(sg.butter(2, 420, fs=R, output="sos"), wave, axis=0)
            wave -= (
                body
                * np.interp(t - begin, [0, 0.035, 0.109], [0.04, 0.19, 0.44])[:, None]
            )
        if muted and not space:
            # Give the next downstroke a little space to speak.
            settle = np.maximum(0, t - begin - 0.093)
            pressure = 1.55 if j else 2.85
            if pos in (96, 97, 98):
                pressure *= 1.85
            wave *= np.exp(-settle * pressure)[:, None]
        if muted and pos in (32, 48, 64, 96):
            wave *= 1.19
        lanes = fingering([note[1] for note in notes], j)
        if art in (17, 20, 21) and pos != sc.END:
            # Picking a still vibrating string damps its previous motion.
            # The adjacent strings ring untouched until the pick reaches them.
            for k, lane in enumerate(lanes):
                arrival = (0.0045 + 0.0014 * rake) * k
                settle = np.clip((t - begin - arrival + 0.006) / 0.010, 0, 1)
                bus[a:b, lane] *= 1 - settle
        bus[a:b, lanes] += wave * env[:, None]
        # A real release carries the contact of the muting hand through the
        # gap. Use the outgoing key for the short pitched component.
        if pos in shifts[j]:
            fret_motion(dry, j, end, move, shifts[j][pos])
        if j == 1 and pos in (8, 10, 40, 86, 90):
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

    ring_through(bus[:, 2], j)
    bus = process_strings(bus, j)
    sf.write(sc.parts[j].name + "-strings.wav", bus, R, subtype="FLOAT")
    y = r.hp(bus.sum(axis=1), 64)
    r.amplify("timed-" + sc.parts[j].name, ("6505mxr", "5150")[j], j, y, R)


if __name__ == "__main__":
    amp = r.read("textureamp")
    # The quiet sustained guitar has 31 ms of pick lead-in.
    sf.write("timed-texture.wav", np.pad(amp[1488:], (0, 1488)), R, subtype="FLOAT")
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(make, range(2)))
        list(pool.map(play_channel, range(2)))
    guitars = r.guitars(looser=True, prefix="timed-", texture="timed-texture")
    sf.write("take37-guitars.wav", r.solo(guitars), R, subtype="PCM_24")
    bass = r.bass()
    sf.write("bass-37.wav", bass * (0.87 / abs(bass).max()), R, subtype="PCM_24")
    drums = r.export_kit_stems("drums")
    sf.write(
        "take37-rhythm.wav",
        r.mix(np.zeros_like(guitars), bass, drums),
        R,
        subtype="PCM_24",
    )
    sf.write(
        "kit-37.wav",
        r.mix(np.zeros_like(guitars), np.zeros_like(bass), drums),
        R,
        subtype="PCM_24",
    )
    sf.write("breakdown-37.wav", r.mix(guitars, bass, drums), R, subtype="PCM_24")
