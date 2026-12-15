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
from scipy import signal as sg
from score import tracks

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
        if part.name in ("left", "right")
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


def render(name, model, ch):
    x, s = sf.read(name + ".wav", dtype="float32")
    y = x[:, ch]
    y *= 0.105 / y.std()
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


def drum():
    k = eq(eq(eq(read("kick"), 3820, 1.4, 9), 330, 1.2, -6), 85, 1.7, 5)
    k = norm(comp(norm(k, 0.135), -17, 5, 13, 110), 0.109)
    s = eq(eq(read("snare"), 540, 1.9, -4.3), 4600, 1.3, 5)
    s = eq(s, 252, 6, 5)
    s = norm(comp(norm(s, 0.094), -22, 4, 8, 119), 0.061)
    tm = norm(eq(read("toms"), 2890, 1, 5), 0.032)
    c = norm(hp(read("metal"), 485), 0.04)
    kit = s + k + tm + c
    return kit + norm(comp(hp(kit, 155), -29, 9, 4, 114), 0.024)


def gt():
    gs = []
    for n, cap, edge in [("left", "UR_Cap", "UR_Edge"), ("right", "UL_Cap", "2xV30")]:
        y = read(n + "amp")
        z = cab(y, cap) * 0.65 + cab(y, edge) * 0.35
        z = eq(eq(hp(z, 74), 345, 1.3, -3), 116, 1.6, 5.2)
        z = eq(eq(z, 990, 1, -1.6), 3620, 1.6, 0.8)
        gs.append(norm(z))
    return np.array(gs).T


def bottom():
    x = hp(read("bass")[:, 0], 26)
    c = lp(hp(np.tanh(x * 18 + 0.33), 57), 255)
    c = eq(c, 113, 1.3, 4)
    z = lp(np.tanh(hp(x, 120) * 37), 2550)
    y = norm(c) + norm(eq(z, 1120, 1.2, -4)) * 0.63
    return norm(comp(y * 0.19, -18, 5, 8, 90))


def finish(g, b, d):
    g = g * 0.88 + g[:, ::-1] * 0.12
    grp = g * 0.206 + b[:, None] * 0.135 + d * 1.135
    wet = pb.Reverb(room_size=0.23, damping=0.63, wet_level=1, dry_level=0, width=1)(
        grp.T, R
    ).T
    grp += lp(hp(wet, 170), 6000) * 0.195
    grp = eq(eq(grp, 343, 1.9, -1.75), 97, 1.8, 1.5)
    grp = comp(grp, -13, 2.2, 15, 87)
    grp = np.tanh(norm(grp, 0.47)) * 0.934
    grp[:8600] = 0
    grp[8600:11200] *= np.linspace(0, 1, 2600)[:, None]
    grp[-17500:] *= np.linspace(1, 0, 17500)[:, None]
    return grp


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(sample, tracks))
        list(pool.map(render, ("left", "right"), ("6505mxr", "5150"), (0, 1)))
    sf.write("breakdown.wav", finish(gt(), bottom(), drum()), R, subtype="PCM_24")
