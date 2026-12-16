"""Picked five-string bass. Keys follow Standard Bass V2's transposing map."""

from functools import lru_cache

import numpy as np
import soundfile as sf
from scipy import signal as sg

R = 48000
# Open key before varispeed, damping time in seconds, release gain, pick EQ.
STRINGS = {
    "B": (35, 0.073, 0.155, 0.52),
    "E": (40, 0.064, 0.140, 0.24),
    "A": (45, 0.056, 0.126, 0.11),
    "D": (50, 0.050, 0.114, -0.04),
    "G": (55, 0.046, 0.102, -0.10),
}


def key(n):
    return ["c", "c#", "d", "d#", "e", "f", "f#", "g", "g#", "a", "a#", "b"][
        n % 12
    ] + str(n // 12 - 1)


def performance(part):
    art = 24
    for i, (t, m) in enumerate(part.events):
        if m.type != "note_on":
            continue
        if m.note < 35:
            art = m.note
            continue
        off, release = part.events[i + 1]
        assert release.type == "note_off" and release.note == m.note
        yield t, off, m.note, m.velocity, art


@lru_cache(maxsize=64)
def recording(folder, art, n, take):
    return sf.read(folder / art / f"{key(n)}_{art}{take}.flac")


def source(n, repeat):
    # Cycle through neighboring positions on the low string. The library
    # has no picked low D or Eb, so stay nearest the C# for those notes.
    if n == 35:
        deck = [
            (35, 2),
            (35, 1),
            (36, 3),
            (35, 3),
            (37, 1),
            (36, 2),
            (35, 2),
            (36, 1),
            (37, 3),
            (35, 3),
            (37, 2),
            (35, 1),
        ]
        return deck[repeat % len(deck)]
    if n == 36:
        deck = [
            (36, 3),
            (37, 2),
            (36, 1),
            (35, 3),
            (36, 2),
            (37, 1),
            (35, 2),
            (37, 3),
            (35, 1),
        ]
        return deck[repeat % len(deck)]
    return (37 if n in (38, 39) else n), (3, 1, 2)[repeat % 3]


def playback(x, rate, cursor):
    return np.interp(cursor * rate, np.arange(len(x)), x, left=0.0, right=0.0)


def high(x, hz):
    return sg.sosfilt(sg.butter(2, hz, "high", fs=R, output="sos"), x)


def pluck(folder, string, events, wheel, size):
    """Play one physical string at a time, preserving the score's hand-offs."""
    opened, damping, noise, bite = STRINGS[string]
    out = np.zeros(size)
    previous = {}
    for i, (t, off, n, velocity, art) in enumerate(events):
        fret = n - opened
        if not 0 <= fret <= 24:
            raise ValueError(f"Unplayable key {n} on string {string}")
        next_t, _, next_n, *_ = (
            events[i + 1] if i + 1 < len(events) else (off + 1, 0, n)
        )
        # On a re-pick the old vibration is arrested by the plectrum.
        tail = min(
            damping / (1 + 0.028 * fret),
            next_t - off + (0.008 if next_n == n else 0.016),
        )
        start = round(t * R)
        count = min(size - start, round((off - t + tail) * R))
        sec = np.arange(count) / R
        v = (velocity / 127) ** 1.7
        direction = "Sus_Up" if art == 25 else "Sus_Down"
        if art == 26:
            direction = "Hammer-On"
        elif art == 27:
            direction = "Pull-Off"
        step = previous.get((n, direction), 0)
        previous[n, direction] = step + 1
        target, take = source(n, step)
        if n == 35 and art == 25:
            target, take = 35, (2, 1, 3)[step % 3]
        bend = wheel[1, np.searchsorted(wheel[0], t + sec, side="right") - 1]
        # A heavy pick pulls the note sharp briefly. The same note
        # already in motion needs less force on the return.
        pressure = 0.12 * (v - 0.68) / 0.32
        if i and events[i - 1][2] == n:
            pressure -= 0.065
        if art == 25:
            pressure -= 0.046
        pull = pressure * np.exp(-sec / (0.056 + 0.011 * take))
        travel = np.cumsum(11 / 12 * 2 ** ((bend / 4096 + pull) / 12)) / R
        age = sec - (off - t)
        if art == 34:
            # Use one continuous recorded descent, including its attack.
            slide, sr = recording(folder, "Glissando_Tail", n, "")
            y = playback(slide, sr, travel)
            dark = sg.sosfilt(sg.butter(2, 470, fs=R, output="sos"), y)
            y += (dark - y) * np.interp(sec, [0.007, 0.056, 0.18], [0, 0.76, 0.96])
            y *= np.minimum(1, sec / 0.002)
        else:
            x, rate = recording(folder, direction, target, take)
            # Match the settled harmonics of the low string takes to the
            # guitar octave. Leave the initial sharp attack in the recording.
            trim = {35: 0.14, 36: 0.29, 37: 0.31, 41: 0.04}.get(target, 0)
            ratio = 2 ** ((n - target - trim) / 12)
            y = playback(x, rate, travel * ratio)
            y *= (0.45 / max(0.20, x[: int(rate * 0.38)].std())) ** 0.53
            if target <= 37 and art in (24, 25):
                # The pick meets more resistance on an upstroke and on
                # short pickups. Carry its scrape into the open string.
                contact, sr = recording(
                    folder, direction.replace("Sus", "Mute"), target, 1 + (i + step) % 3
                )
                muted = playback(contact, sr, travel * ratio)
                touch = 0.63 if art == 25 else 0.47 if off - t < 0.37 else 0.23
                edge = np.interp(sec, [0, 0.012, 0.061, 0.133], [1, 1, 0.48, 0]) * touch
                y += high(muted - y, 720) * edge
            if string == "B" and art in (24, 25):
                # A muted low string supplies the unpitched fret contact.
                raw, sr = sf.read(
                    folder / "Ghost" / f"Low_Ghost{1 + (i * 7 + step) % 16}.flac"
                )
                clank = playback(raw, sr, sec * (0.90 + 0.04 * take))
                y += high(clank, 1400) * v**2 * (0.052 if art == 25 else 0.163)
            y *= np.minimum(1, sec / 0.0017)
            y += (bite if fret == 0 else bite * 0.35) * high(y, 810)
            y *= (
                1
                - np.interp(sec, [0, 0.026, 0.094, 0.23], [0, 0, 0.35, 1])
                * (1 - v)
                * 0.45
            )
            # The hand settles earlier on an upstroke or to change positions.
            # Keep the held pedal tones open.
            if off - t < 1:
                touch = 0.54 if art == 25 else 0.38 if n != next_n else 0.21
                rest = np.clip((sec - (off - t) + 0.137) / 0.148, 0, 1)
                y *= 1 - touch * rest**1.45
            release, rr = recording(folder, "Release", target, 1 + i % 3)
            rel = playback(release, rr, age * 11 / 12 * ratio)
            y += high(rel, 190) * noise * np.interp(age, [0, 0.006, tail], [0, 1, 1])
        y *= np.cos(np.pi / 2 * np.clip(age / tail, 0, 1)) ** 2
        out[start : start + count] += y * v
    return out.astype("f")


def play(folder, part, duration):
    bends = sorted((t, m.pitch) for t, m in part.events if m.type == "pitchwheel")
    wheel = np.asarray(bends).T
    # Positions 0, 1, 3, 4, 6 live on the same low string. Keep both
    # descending slides there rather than jumping strings at the fifth fret.
    di = pluck(folder, "B", list(performance(part)), wheel, round(duration * R))
    return di * (0.075 / di.std())


def auditions(folder, sample_dir, amp, duration):
    """Separate test phrase per string, never part of the score."""
    folder.mkdir(exist_ok=True, parents=True)
    from score import Part

    part = Part("bass")
    sequence = np.zeros(round(duration * R), dtype="f")
    size = round(3.95 * R)
    for i, (string, (opened, *_)) in enumerate(STRINGS.items()):
        events = [
            (t, t + hold, opened + fret, velocity, art)
            for t, hold, fret, velocity, art in [
                (0.10, 0.72, 0, 127, 24),
                (0.85, 0.33, 1, 117, 24),
                (1.225, 0.32, 0, 114, 25),
                (1.60, 0.70, 4, 122, 24),
                (2.35, 0.34, 3, 120, 34),
                (2.725, 0.94, 0, 126, 24),
            ]
        ]
        x = pluck(sample_dir, string, events, np.array([[0], [-1700]]), round(3.95 * R))
        for t, off, n, velocity, art in events:
            part.note(i * size / R + t - 0.034, 0.018, art)
            part.note(i * size / R + t, off - t, n, velocity)
        sequence[i * size : (i + 1) * size] = x * 0.075 / x.std()
    processed = amp(sequence, part)
    for label, data in (("di", sequence), ("amp", processed)):
        data = 0.85 * data / np.max(abs(data))
        for i, string in enumerate(STRINGS):
            sf.write(
                folder / f"bass-{string}-{label}.wav",
                data[i * size : (i + 1) * size],
                R,
                subtype="PCM_24",
            )
