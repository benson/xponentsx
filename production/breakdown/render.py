# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["numpy==2.4.6", "scipy==1.17.1", "mido==1.3.3", "pedalboard==0.9.26", "soundfile==0.14.0"]
# ///
"""Render in an empty scratch directory. See README.md for instruments."""

import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from itertools import pairwise
from pathlib import Path

import numpy as np
import pedalboard as pb
import soundfile as sf
from scipy import signal as sg

from score import DURATION, parts, snare, times, tracks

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
        y = norm(y, 0.009 if ch == 0 else 0.0115)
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


def kit():
    k = eq(eq(eq(hp(read("kick"), 36), 305, 1.2, -5), 3640, 1.25, 5.5), 83, 1.45, 3.4)
    k = compress_drum(k, 0.109, -9, 112)
    s = read("snare")
    for at, m in snare.events:
        if m.type == "note_on" and m.velocity < 85:
            start = round((at - 0.009) * R)
            s[start : start + 7900] *= np.interp(
                np.arange(7900), [0, 390, 5300, 7899], [1, 0.29, 0.29, 1]
            )[:, None]
    s = compress_drum(
        eq(eq(eq(s, 525, 2, -4.5), 4950, 1.1, 4.0), 205, 4, 3.6), 0.055, -11, 142
    )
    t = compress_drum(eq(read("toms"), 2750, 1, 4.5), 0.034, -12, 134)
    # Pull back the floor tom only on the closing crash.
    end = round(times[-1] * R)
    t[end - 2400 : end - 480] *= np.linspace(1, 0.63, 1920)[:, None]
    t[end - 480 :] *= 0.63
    cym = norm(hp(read("metal"), 570), 0.041)
    air = norm(hp(read("ambient"), 138), 0.060)
    return room(k + s + t, 0.12, 0.31) + air + cym


def guitars(looser=False, *, prefix=None, texture="textureamp"):
    if prefix is None:
        prefix = "loose-" if looser else ""
    gs = []
    for n, cap, trim in [("left", "UL_Cap", 1.272), ("right", "UR_Cap", 0.371)]:
        y = read(prefix + n + "amp")
        z = hp(cab(y, cap), 84)
        z = eq(z, 4080, 2.8, 2.7 if n == "left" else 3.5)
        z = eq(eq(z, 305, 1.12, -6.3), 1850, 1.3, trim)
        gs.append(norm(z))
    g = np.stack(gs, axis=1)
    extra = norm(lp(hp(cab(read(texture), "2xV30"), 180), 4700), 0.072)
    # A quieter room pickup shares some of the far speaker with each side.
    bleed = lp(hp(g[:, ::-1], 180), 5100)
    for tap, gain in [(0.007, 0.057), (0.0135, -0.046), (0.023, 0.035)]:
        lag = round(tap * R)
        g[lag:] += gain * bleed[:-lag]
    g = room(0.975 * g + 0.025 * g[:, ::-1] + extra[:, None], 0.104, 0.29)
    g = eq(eq(g, 148, 1.72, 5.25), 655, 0.87, -7.4)
    g = eq(eq(g, 3320, 2.8, -2.9), 5950, 1.65, -8.2)
    g = eq(eq(g, 1060, 1.42, -2.7), 2220, 1.82, -1.4)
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
            weight / body.std(), [0.12, 0.48, 1.1, 1.7], [-0.38, -0.22, 0.018, 0.075]
        )[:, None]
    )
    return norm(g, 1.01)


def bass():
    x = tune(read("bass")[:, 0])
    clean = lp(hp(x, 44), 300)
    grit = hp(x, 175)
    # Oversample the driven channel, keeping a separate clean low end.
    grit = sg.resample_poly(np.tanh(sg.resample_poly(grit, 3, 1) * 22), 1, 3)
    grit = lp(eq(grit, 750, 1.6, -3.2), 3120)
    y = norm(eq(clean, 98, 1.25, 3)) + 0.69 * norm(grit)
    return norm(comp(y * 0.13, -19, 3.2, 19, 180))


def mix(g, b, d):
    t = np.arange(len(g)) / R
    g *= np.interp(
        t,
        [
            0,
            5.21,
            5.49,
            5.95,
            6.28,
            11.10,
            11.53,
            12.01,
            12.21,
            12.28,
            18.43,
            19.88,
            21.9,
        ],
        [1, 1, 1.14, 1.11, 1, 1, 0.82, 0.62, 0.67, 1.025, 1.025, 0.94, 0.54],
    )[:, None]
    x = g * 0.208 + b[:, None] * 0.127 + d[: len(g)] * 1.029
    x = hp(eq(x, 335, 1.6, -1.8), 34)
    x[:8200] = 0
    x[8200:11100] *= np.linspace(0, 1, 2900)[:, None]
    x[-64600:] *= np.cos(np.linspace(0, np.pi / 2, 64600))[:, None] ** 2
    # A single gain for the entire take preserves the dynamics between hits.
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
    return mix(g.copy(), np.zeros(len(g)), np.zeros_like(g))


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(sample, tracks[2:]))
    render("texture", "5150", 0)
