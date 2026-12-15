# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["numpy==2.4.6", "scipy==1.17.1", "mido==1.3.3", "pedalboard==0.9.26", "soundfile==0.14.0"]
# ///
"""Render in an empty scratch directory. See README.md for instruments."""

import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pedalboard as pb
import soundfile as sf
from scipy import ndimage as ndi
from scipy import signal as sg

from score import DURATION, snare, tracks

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


def sample(part):
    path = (
        "gtr/*/Programs/01-*.sfz"
        if part.name in ("left", "right", "texture")
        else "bass/*/*KSOP/#*.sfz"
        if part.name == "bass"
        else "drums/DrumGizmo/MuldjordKit/Stereo/*.sfz"
    )
    part.save()
    cmd = [
        lib / "play",
        "--midi",
        part.name + ".mid",
        "--sfz",
        instrument(path),
        "--wav",
        part.name + ".wav",
        "-s",
        str(R),
        "-b",
        "128",
        "--use-eot",
    ]
    with open(part.name + ".log", "w") as log:
        subprocess.run(cmd, stdout=log, stderr=log, check=True)


def tune(x):
    return sg.resample_poly(x, 12, 11)[: round(DURATION * R)]


def render(name, model, ch):
    x, s = sf.read(name + ".wav", dtype="float32")
    y = tune(x[:, ch])
    y *= (0.015 if ch == 0 else 0.018) / y.std()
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


def kit():
    k = eq(eq(eq(read("kick"), 3760, 1.55, 10), 330, 1, -6), 89, 1.6, 6.4)
    k = norm(comp(norm(k, 0.135), -16, 4, 9, 110), 0.119)
    # Ease back snare ghost notes before parallel compression.
    sn = read("snare")
    for at, msg in snare.events:
        if msg.type == "note_on" and msg.velocity < 85:
            start = int((at - 0.009) * R)
            sn[start : start + 7900] *= np.interp(
                np.arange(7900), [0, 390, 5300, 7899], [1, 0.35, 0.35, 1]
            )[:, None]
    s = eq(eq(sn, 534, 2, -4), 5150, 1.1, 5.5)
    s = eq(s, 202, 4, 4.35)
    s = norm(comp(norm(s, 0.1), -21, 5, 5, 135), 0.067)
    t = norm(eq(read("toms"), 2950, 1.2, 5), 0.028)
    c = norm(hp(read("metal"), 570), 0.040)
    shell = k + s + t
    thick = norm(comp(hp(shell, 110), -32, 10, 2, 130), 0.026)
    air = eq(hp(read("ambient"), 95), 425, 1.25, -3)
    air = norm(comp(norm(air, 0.16), -24, 7, 4, 142), 0.034)
    return room(shell, 0.163, 0.26) + thick * 0.57 + c + air


def guitars():
    gs = []
    for n, cap, edge in [
        ("left", "UR_Cap", "I_GOD_Ironheart"),
        ("right", "UL_Cap", "LL_Cap"),
    ]:
        y = read(n + "amp")
        z = cab(y, cap) * 0.55 + cab(y, edge) * 0.45
        z = eq(eq(hp(z, 69), 353, 1.2, -5.1), 109, 1.6, 4.3)
        z = eq(eq(z, 825, 1, -3.9), 3210, 1.7, 2.6)
        gs.append(norm(comp(norm(z, 0.22), -16, 2.2, 14, 73)))
    g = np.stack(gs, axis=1)
    g = g * 0.893 + g[:, ::-1] * 0.107
    extra = cab(read("textureamp"), "2xV30")
    extra = norm(lp(hp(extra, 115), 4400), 0.222)
    return room(g + extra[:, None], 0.13, 0.21)


def bass():
    x = hp(tune(read("bass")[:, 0]), 31)
    smooth = eq(lp(hp(np.tanh(x * 12 + 0.24), 52), 270), 98, 1.25, 3.5)
    z = lp(np.tanh(hp(x, 126) * 28), 2750)
    y = norm(smooth) + norm(eq(z, 875, 1.25, -3)) * 0.51
    return norm(comp(y * 0.19, -19, 4, 6, 128))


def limit(x, level=0.333):
    # Link both channels. Blend three release times to keep the kick from pumping.
    x = norm(x, level)
    peak = np.max(np.abs(x), axis=1)
    ceiling = 0.85
    env = np.minimum(1, ceiling / np.maximum(peak, 0.001))
    gain = np.ones_like(peak)
    for window, f in [(720, 0.77), (2400, 0.16), (7200, 0.07)]:
        m = ndi.minimum_filter1d(env, window, origin=window // 2 - 271)
        m = ndi.uniform_filter1d(m, 430)
        gain -= f * (1 - m)
    x *= gain[:, None]
    return x * 0.855 / np.abs(x).max()


def mix(g, b, d):
    t = np.arange(len(g)) / R
    # Ride the harmonic, leave room for the bell, and lean into the half-time downbeat.
    g *= np.interp(
        t,
        [
            0,
            4.97,
            5.19,
            5.73,
            6.00,
            10.71,
            11.08,
            11.58,
            11.72,
            11.918,
            11.935,
            12.47,
            15.48,
            15.73,
            19.13,
            19.18,
            20.7,
            22.78,
        ],
        [
            1,
            1,
            1.16,
            1.12,
            1,
            0.98,
            0.80,
            0.80,
            0.36,
            0.40,
            1.12,
            1.04,
            1.03,
            1.05,
            1.02,
            1.10,
            0.89,
            0.47,
        ],
    )[:, None]
    b *= np.interp(
        t,
        [0, 11.7, 11.93, 12.25, 15.46, 15.81, 19.13, 19.19, 19.96, 22.78],
        [1, 1, 1.44, 1.12, 1.06, 1.18, 1.07, 1.23, 1, 0.45],
    )
    x = g * 0.205 + b[:, None] * 0.127 + d * 1.07
    x = eq(eq(x, 356, 1.6, -2.65), 93, 1.7, 1.6)
    x = comp(hp(x, 31), -13, 2, 25, 119)
    x[:8600] = 0
    x[8600:11200] *= np.linspace(0, 1, 2600)[:, None]
    x[-64600:] *= np.cos(np.linspace(0, np.pi / 2, 64600))[:, None] ** 2
    return limit(x)


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(sample, tracks))
        list(
            pool.map(
                render,
                ("left", "right", "texture"),
                ("6505mxr", "5150", "5150"),
                (0, 1, 0),
            )
        )

    sf.write("breakdown-11.wav", mix(guitars(), bass(), kit()), R, subtype="PCM_24")
