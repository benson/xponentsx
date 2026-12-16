# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["numpy==2.4.6", "scipy==1.17.1", "mido==1.3.3", "pedalboard==0.9.26", "soundfile==0.14.0"]
# ///
"""Render in an empty scratch directory. See README.md for instruments."""

import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from functools import lru_cache
from itertools import pairwise
from pathlib import Path

import numpy as np
import pedalboard as pb
import soundfile as sf
from scipy import signal as sg

from score import DURATION, bass_part, ghost, kick, parts, snare, times, tracks

lib = Path(
    os.environ.get("XP_INSTRUMENTS", Path.home() / "Library/Caches/xponentsx")
).resolve()
amp = lib / "amps"
R = 48000


def instrument(pattern):
    matches = list(lib.glob(pattern))
    if len(matches) != 1:
        raise ValueError(f"Expected one match for {lib / pattern}, got {matches}")
    return matches[0]


def sample(part, output=None):
    name = output or part.name
    path = (
        "gtr/*/Programs/01-*.sfz"
        if part.name in ("left", "right", "texture")
        else "bass/*/*KSOP/#*.sfz"
        if part.name == "bass"
        else "drums/DrumGizmo/MuldjordKit/Stereo/*.sfz"
    )
    part.save(name=name)
    cmd = [
        lib / "play",
        "--midi",
        name + ".mid",
        "--sfz",
        instrument(path),
        "--wav",
        name + ".wav",
        "-s",
        str(R),
        "-b",
        "128",
        "--use-eot",
    ]
    with open(name + ".log", "w") as log:
        subprocess.run(cmd, stdout=log, stderr=log, check=True)


def tune(x):
    return sg.resample_poly(x, 12, 11)[: round(DURATION * R)]


def render(name, model, ch):
    x, s = sf.read(name + ".wav", dtype="float32")
    y = tune(x[:, ch])
    amplify(name, model, ch, y, s)


def amplify(name, model, ch, y, s):
    if name.startswith("timed-"):
        y = hp(y, 105 if ch == 0 else 89)
        y = eq(y, 1120 if ch == 0 else 910, 1.2, 3 if ch == 0 else 1.6)
        y = norm(y, 0.0118 if ch == 0 else 0.0133)
    else:
        y = norm(y, 0.010 if ch == 0 else 0.012)
    sf.write(name + "di.wav", y, s, subtype="FLOAT")
    subprocess.run(
        [
            str(amp / "build/render"),
            str(amp / (model + ".nam")),
            name + "di.wav",
            name + "amp.wav",
        ],
        check=True,
    )


def read(f):
    return sf.read(f + ".wav", dtype="float32")[0]


def norm(x, a=1):
    return x * a / (x.std() + 1e-10)


def filt(x, f, typ, n=2):
    return sg.sosfilt(sg.butter(n, f, typ, fs=R, output="sos"), x, axis=0).astype("f")


def eq(x, f, q, db):
    b, a = sg.iirpeak(f, q, fs=R)
    return x + (10 ** (db / 20) - 1) * sg.lfilter(b, a, x, axis=0).astype("f")


def hp(x, f):
    return filt(x, f, "highpass")


def lp(x, f):
    return filt(x, f, "lowpass")


def cab(y, n):
    ir, s = sf.read(
        instrument("cab/*/*/*/*" + n + "*.wav"), dtype="float32", always_2d=True
    )
    ir = sg.resample_poly(ir[:, 0], R, s)
    return norm(sg.oaconvolve(y, ir[:6000])[: len(y)])


def comp(x, db=-18, ratio=3, atk=15, rel=85):
    return pb.Compressor(db, ratio, atk, rel)(x.T, R).T


def room(x, amt, size=0.27):
    wet = pb.Reverb(room_size=size, damping=0.7, wet_level=1, dry_level=0, width=1)(
        x.T, R
    ).T
    return x + norm(lp(hp(wet, 155), 6800), amt * x.std())


def compress_drum(x, level, threshold, release):
    # Only touch the drum that made the peak.
    y = norm(x, level)
    return norm(comp(y, threshold, 2.9, 2.4, release), level)


def drive(x, knee):
    # Soft peaks above the knee with a linear region below it.
    y = sg.resample_poly(x, 2, 1, axis=0)
    over = (abs(y) - knee).clip(0)
    w = 0.43 * knee
    y += np.sign(y) * (w * np.tanh(over / w) - over)
    return sg.resample_poly(y, 1, 2, axis=0)[: len(x)]


def shells(snare_speed=0.918, kick_speed=0.91):
    # Read each strike across the same set of mics. Overlap full decays,
    # including grace notes and the ringing snare under the next kick.

    root = lib / "drums/DrumGizmo/MuldjordKit/Samples"
    output = np.zeros((round(DURATION * R), 6), dtype="f")
    rng = np.random.default_rng(4759)

    @lru_cache(maxsize=72)
    def take(piece, index):
        def mic(label):
            return sf.read(
                root / piece / f"{index}-{piece}-{label}.flac", dtype="float32"
            )[0]

        if piece == "Snare":
            # Reverse the bottom mic so the snare body adds across the two heads.
            close = mic("Snare_top") - 0.75 * mic("Snare_bottom")
            speed = snare_speed
        else:
            close = mic(piece)
            speed = kick_speed
        x = np.stack([close, mic("AmbL"), mic("AmbR")], axis=1)
        return sg.resample_poly(x, 160, round(147 * speed), axis=0)

    last = {}
    for at, msg in sorted(
        kick.events + snare.events + ghost.events, key=lambda e: e[0]
    ):
        if msg.type != "note_on":
            continue
        piece = {38: "Snare", 35: "KdrumL", 36: "KdrumR"}[msg.note]
        v = msg.velocity
        if piece == "Snare":
            choices = (
                range(48, 57)
                if v >= 115
                else range(35, 48)
                if v >= 84
                else range(17, 35)
            )
            col = 0
        else:
            top = 25 if msg.note == 35 else 27
            choices = range(top - 5, top + 1) if v >= 112 else range(12, 22)
            col = 3
        index = int(
            rng.choice(
                [
                    u
                    for u in choices
                    if u != last.get(piece) and not (piece == "KdrumR" and u == 19)
                ]
            )
        )
        last[piece] = index
        raw = take(piece, index)
        i = round(at * R)
        length = min(len(raw), len(output) - i)
        output[i : i + length, col : col + 3] += raw[:length] * (v / 124) ** 1.55
    return output[:, 0:1], output[:, 1:3], output[:, 3:4], output[:, 4:6]


def kit():
    s, sr, k, kr = shells()
    # Keep the beater and shell separate so the first low half-cycle
    # doesn't trigger compression on the beater attack.
    click = hp(k, 1250)
    click = norm(comp(norm(eq(click, 3470, 1.4, 4.2), 0.065), -16, 4, 0.94, 62), 0.032)
    body = lp(eq(eq(hp(k, 46), 320, 1.28, -7.4), 73, 3.3, 8.5), 1350)
    body = norm(comp(norm(eq(body, 118, 2, 2.2), 0.14), -16, 3.5, 8, 96), 0.175)
    # Saturate the shell independently, leaving the beater clear.
    punch = sg.resample_poly(
        np.tanh(3.7 * sg.resample_poly(body, 3, 1, axis=0)), 1, 3, axis=0
    )
    k = drive(0.73 * body + 0.27 * punch + click, 0.66)
    # Accentuate the downbeats without turning every heel stroke up.
    strength = accents(kick, [0, 0.006, 0.041, 0.098, 0.148], [0, 1, 1, 0.25, 0], 0.004)
    k *= 0.73 + 0.39 * strength[:, None]
    s = eq(eq(eq(hp(s, 112), 525, 1.3, -6), 4150, 1, 7.9), 193, 2.3, 4.3)
    s = drive(norm(comp(norm(s, 0.081), -15, 3.1, 9, 117), 0.089), 0.495)
    sr = eq(hp(sr, 148), 720, 0.85, -4)
    sr = norm(comp(norm(sr, 0.105), -21, 5, 5, 97), 0.047)
    kr = norm(comp(norm(hp(kr, 58), 0.1), -17, 3.8, 9, 114), 0.03)
    t = compress_drum(eq(read("toms")[: len(s)], 2750, 1, 3.6), 0.039, -12, 112)
    end = round(times[-1] * R)
    t[end - 2400 : end - 480] *= np.linspace(1, 0.63, 1920)[:, None]
    t[end - 480 :] *= 0.63
    cym = norm(hp(read("metal")[: len(s)], 540), 0.045)
    air = norm(hp(read("ambient")[: len(s)], 205), 0.030)
    shell = k + s + t
    crushed = comp(hp(sr + kr + shell * 0.5, 68), -28, 7, 4, 95)
    return room(shell, 0.103, 0.31) + sr + kr + air + cym + norm(crushed, 0.038)


def guitars(looser=False, *, prefix=None, texture="textureamp"):
    if prefix is None:
        prefix = "loose-" if looser else ""
    gs = []
    for n, cap, trim in [("left", "UL_Cap", 1.272), ("right", "UR_Cap", 0.371)]:
        y = read(prefix + n + "amp")
        # Parallel fuzz into a lower speaker. Push the quieter string noise
        # harder here and leave the attack on the main mic intelligible.
        dry = read(prefix + n + "di")
        pre = eq(hp(dry, 132), 840, 0.72, 3.5)
        pushed = sg.resample_poly(pre, 4, 1) * 480
        dirt = np.tanh(pushed + 0.18) - np.tanh(0.18)
        dirt = sg.resample_poly(dirt, 1, 4)[: len(dry)]
        bottom = cab(hp(dirt, 92), "LR_Cap" if n == "right" else "LL_Cap")
        z = hp(cab(y, cap), 84)
        z += norm(lp(hp(bottom, 155), 5080), 0.46)
        z = eq(z, 4080, 2.8, 2.7 if n == "left" else 3.5)
        z = eq(eq(z, 305, 1.12, -6.3), 1850, 1.3, trim)
        # The driven amp flattens the level difference between return
        # strokes and accents. Ride the quiet answers back down.
        p = parts[len(gs)]
        gain = np.ones(len(z))
        for step, duration, index in p.strokes:
            start, switch = next(
                (at, msg) for at, msg in p.events[index:] if msg.type == "note_on"
            )
            art = switch.note
            if art not in (20, 21):
                continue
            first = round((start + 0.034) * R)
            count = round(duration * R)
            level = (
                0.78
                if art == 21
                else 0.86
                if step in (2, 14, 22, 26, 34, 50, 66, 74, 98, 114)
                else 1
            )
            stop = (
                0.93
                if step in (2, 14, 26, 34, 50, 66, 74, 86, 98, 103, 114, 118)
                else 0.96
            )
            gain[first - 600 : first + count + 1600] *= np.interp(
                np.arange(-600, count + 1600),
                [-600, 0, count * 0.48, count, count + 1600],
                [1, level, level, stop * level, 1],
            )
        gs.append(norm(z * gain))
    g = np.stack(gs, axis=1)
    extra = norm(lp(hp(cab(read(texture), "2xV30"), 180), 4700), 0.129)
    # A quieter room pickup shares some of the far speaker with each side.
    bleed = lp(hp(g[:, ::-1], 180), 5100)
    for tap, gain in [(0.007, 0.057), (0.0135, -0.046), (0.023, 0.035)]:
        lag = round(tap * R)
        g[lag:] += gain * bleed[:-lag]
    g = room(0.975 * g + 0.025 * g[:, ::-1] + extra[:, None], 0.226, 0.4)
    g = eq(eq(g, 148, 1.72, 4.35), 655, 0.87, -3.2)
    g = eq(eq(g, 3320, 2.8, -2.1), 5950, 1.65, -7.4)
    g = eq(eq(g, 1060, 1.42, -0.8), 2220, 1.82, -2.25)
    # Ease the cabinet resonance back between downstrokes.
    body = sg.sosfiltfilt(sg.butter(2, 320, fs=R, output="sos"), g, axis=0)
    weight = np.sqrt(
        np.maximum(
            0, sg.sosfilt(sg.butter(1, 9, fs=R, output="sos"), np.mean(body**2, axis=1))
        )
    )
    g += (
        body
        * np.interp(
            weight / body.std(), [0.12, 0.48, 1.1, 1.7], [-0.08, -0.04, 0.018, 0.075]
        )[:, None]
    )
    return norm(g, 1.01)


def accents(track, times, gains, lead=0):
    # Overlapping pedal hits share the stronger envelope.
    shape = np.interp(np.arange(round(times[-1] * R)) / R, times, gains)
    env = np.zeros(round(DURATION * R), dtype="f")
    for at, msg in track.events:
        if msg.type != "note_on" or msg.note < 35:
            continue
        i = round((at - lead) * R)
        window = env[i : i + len(shape)]
        np.maximum(
            window, shape[: len(window)] * (msg.velocity / 127) ** 1.8, out=window
        )
    return env


def bass():
    x = tune(read("bass")[:, 0])
    # Compensate for lead-in on the picked bass samples.
    lead = round(0.013 * R)
    x = np.pad(x[lead:], (0, lead))
    body = lp(hp(x, 47), 238)
    body = norm(comp(norm(eq(body, 107, 1.35, 4.4), 0.13), -18, 4, 20, 105))
    # Leave room for the first cycles of the kick. Keep the midrange
    # and the sound of the pick present throughout each hit.
    strike = accents(kick, [0, 0.01, 0.03, 0.066, 0.112], [0, 1, 1, 0.37, 0], 0.004)
    low = sg.sosfiltfilt(sg.butter(2, 105, fs=R, output="sos"), body)
    body -= low * 0.38 * strike
    # Bring out the low mids so the bass carries on smaller speakers.
    pre = eq(hp(x, 115), 980, 1.15, 3.2)
    grit = sg.resample_poly(
        np.tanh(sg.resample_poly(pre, 3, 1) * 42 + 0.16) - np.tanh(0.16), 1, 3
    )
    grit = eq(lp(hp(grit, 170), 3300), 690, 1.3, -2.5)
    pick = hp(x, 1030)
    pick = norm(comp(norm(pick, 0.068), -22, 3.4, 9, 88))
    accent = accents(
        bass_part, [0, 0.024, 0.068, 0.135, 0.2], [0, 1, 0.9, 0.23, 0], 0.009
    )
    # Ease the metallic attacks on the exposed fill and the sixth bar.
    edge = np.interp(
        np.arange(len(x)) / R,
        [11.08, 11.15, 11.88, 12.08, 15.70, 15.8, 15.95, 16.06],
        [1, 0.72, 0.72, 1, 1, 0.75, 0.75, 1],
    )
    return norm(
        (body + edge * (0.77 * norm(grit) + 0.126 * pick)) * (1 + 0.32 * accent)
    )


def mix(g, b, d, *, knee=0.97):
    t = np.arange(len(g)) / R

    def curve(points):
        return np.interp(t, *zip(*points))[:, None]

    strings = curve(
        [
            (0, 1),
            (5.37, 1),
            (5.52, 1.08),
            (6.25, 1),
            (10.1, 1),
            (10.31, 1.09),
            (10.72, 1.09),
            (10.79, 1),
            (11, 1),
            (11.56, 0.78),
            (12.16, 0.77),
            (12.275, 1.12),
            (12.53, 1),
            (15.25, 1),
            (15.37, 1.09),
            (16, 1),
            (18.22, 1),
            (18.28, 1.1),
            (18.56, 1),
            (24.45, 1),
            (26, 0.98),
            (28, 0.89),
            (29.85, 0.62),
            (31.35, 0.34),
        ]
    )
    drums = curve(
        [
            (0, 1),
            (11.7, 1),
            (12.1, 0.76),
            (12.274, 1.12),
            (12.6, 1),
            (23, 1),
            (24.10, 0.81),
            (24.274, 1.09),
            (24.56, 1),
        ]
    )
    bass_ride = curve(
        [
            (0, 1),
            (11.03, 1),
            (11.15, 1.18),
            (11.86, 1.12),
            (12.17, 0.83),
            (12.28, 1.04),
            (12.6, 1),
        ]
    )
    b = b + hp(b, 520) * 0.62 * (bass_ride[:, 0] - 1)
    x = g * strings * 0.205 + b[:, None] * 0.165 * bass_ride + d[: len(g)] * drums
    x = hp(eq(x, 340, 1.6, -1.4), 33)
    x = room(x, 0.098, 0.38)
    x[:8200] = 0
    x[8200:11100] *= np.linspace(0, 1, 2900)[:, None]
    x[-104000:] *= np.cos(np.linspace(0, np.pi / 2, 104000))[:, None] ** 2
    y = comp(x, -10, 1.8, 24, 125)
    x = drive(0.35 * x + 0.65 * norm(y, x.std()), knee)
    return x * 0.86 / abs(x).max()


def loose_mutes(channel):
    """Let a little of the same stroke ring through each muted note."""
    part = parts[channel]
    name = "loose-" + part.name
    ringing = deepcopy(part)
    for _, msg in ringing.events:
        if msg.type in ("note_on", "note_off") and msg.note in (20, 21):
            msg.note -= 3
    sample(ringing, name)
    dry = tune(read(part.name)[:, channel])
    sustain = tune(read(name)[:, channel])
    # The articulation switches precede their strums by 34 ms in the score.
    strokes = [
        (t + 0.034, msg.note)
        for t, msg in part.events
        if msg.type == "note_on" and msg.note < 30
    ]
    wet = np.zeros_like(dry)
    for i, ((at, art), (end, _)) in enumerate(pairwise(strokes)):
        if art not in (20, 21):
            continue
        start = int((at + 0.009) * R)
        duration = end - at
        time = np.arange(int(duration * R)) / R
        depth = (
            [0.14, 0.08, 0.18, 0.07, 0.19][(i + channel * 2) % 5]
            if art == 20
            else [0.15, 0.105][channel]
        )
        wet[start : start + len(time)] = (
            0.58
            * depth
            * np.interp(
                time, [0, 0.017, 0.077, duration - 0.012, duration], [0, 0.4, 1, 1, 0]
            )
        )
    signal = hp(dry + wet * hp(sustain, 140), 64)
    amplify(name, ("6505mxr", "5150")[channel], channel, signal, R)


def solo(g):
    return mix(g.copy(), np.zeros(len(g)), np.zeros_like(g), knee=0.69)


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(sample, tracks[2:]))
    render("texture", "5150", 0)
