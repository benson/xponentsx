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


def source(n, repeat, v):
    # There are no picked D and Eb samples at the bottom of the range.
    # Favor the heavy low string's C# over pitching down the next string.
    target = 37 if n in (38, 39) else n
    if target in (35, 36, 37) and repeat % 4 == 3 and v < 0.98:
        target = {35: 36, 36: 37, 37: 36}[target]
    if n == 35 and v < 0.83:
        target = 36
    order = (2, 1, 3, 1, 2, 3, 1) if n == 35 else (3, 1, 2, 1, 2, 3, 2)
    return target, order[repeat % len(order)]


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
        step = previous.get((n, direction), 0)
        previous[n, direction] = step + 1
        target, take = source(n, step, v)
        x, rate = recording(folder, direction, target, take)
        bend = wheel[1, np.searchsorted(wheel[0], t + sec, side="right") - 1]
        travel = np.cumsum(11 / 12 * 2 ** (bend / (4096 * 12))) / R
        # The C takes run a little sharper than the neighboring B and C#.
        ratio = 2 ** ((n - target - (0.14 if target == 36 else 0)) / 12)
        y = playback(x, rate, travel * ratio)
        y *= (0.45 / max(0.20, x[: int(rate * 0.38)].std())) ** 0.76
        y *= np.minimum(1, sec / 0.0017)
        y += (bite if fret == 0 else bite * 0.35) * high(y, 810)
        y *= (
            1
            - np.interp(sec, [0, 0.026, 0.094, 0.23], [0, 0, 0.35, 1]) * (1 - v) * 0.45
        )
        age = sec - (off - t)
        if art == 34:
            # Start the slide on the scored fret and hand over to a recorded
            # descending string, without a second attack.
            slide, sr = recording(folder, "Glissando_Tail", n, "")
            motion = playback(slide, sr, travel + 3000 / sr)
            y += (motion - y) * np.interp(sec, [0.032, 0.096, 0.153], [0, 0.53, 1])
        else:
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
