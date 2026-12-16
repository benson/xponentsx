# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["numpy==2.4.6", "scipy==1.17.1", "mido==1.3.3", "pedalboard==0.9.26", "soundfile==0.14.0"]
# ///
"""Three parallel productions of the take 37 performance."""

import re
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal as sg

import render as r
import score as sc
from render import R, comp, drive, eq, hp, lp, norm, read
from timing import groups


def reamp():
    for side, level in [("left", 0.0136), ("right", 0.009), ("texture", 0.010)]:
        di = read("texturedi" if side == "texture" else "timed-" + side + "di")
        sf.write(side + "-send.wav", norm(di, level), R, subtype="FLOAT")
        subprocess.run(
            [
                r.amp / "build/render",
                r.amp / "xp38.nam",
                side + "-send.wav",
                side + "-recto.wav",
            ],
            check=True,
        )


N = round(sc.DURATION * R)
T = np.arange(N) / R
titles = ["Suffocating", "Punishing", "Absolutely Ignorant"]


def low(x, f):
    return sg.sosfiltfilt(sg.butter(2, f, fs=R, output="sos"), x, axis=0).astype("f")


def contour(times, values):
    return np.interp(T, times, values).astype("f")


def cabinet(y, j):
    impulse, rate = sf.read(
        r.lib / "cab" / ["1_Cookie_Monster.wav", "14_Cathode_Ray_Fleshburn.wav"][j],
        dtype="float32",
    )
    assert rate == R
    return norm(hp(sg.oaconvolve(y, impulse[:6000])[:N], 84))


def rectifier():
    stack = []
    # Cross-correlate against the two existing amp paths. Opposite
    # polarity on the 6505 side. Delays include the different cab mics.
    for j, (side, lag, sign) in enumerate([("left", 47, -1), ("right", 28, 1)]):
        y = cabinet(read(side + "-recto"), j)
        x = read("timed-" + side + "di")
        power = r.uniform_filter1d(norm(x).astype(float) ** 2, round(0.054 * R))
        gate = np.interp(
            power.clip(0) ** 0.5, [0, 0.016, 0.1, 0.35, 1], [0.025, 0.12, 0.71, 0.93, 1]
        )
        stack.append(sign * np.pad(y[:-lag], (lag, 0)) * gate)
    y = np.stack(stack, axis=1).astype("f")
    y = eq(eq(y, 2350, 2.6, -4.2), 325, 1.1, -5)
    y = eq(eq(y, 154, 1.5, 5.5), 650, 0.9, -3)
    center = cabinet(np.pad(read("texture-recto")[1488:], (0, 1488)), 0)
    return norm(y), norm(eq(hp(center, 143), 2360, 1.9, -5))


def hands(part):
    edge, bloom, slam = np.zeros((3, N), dtype="f")
    for (_, duration, _), (at, art, notes) in zip(
        part.strokes, groups(part), strict=True
    ):
        force = (max(v for _, _, v in notes) / 127) ** 3
        muted = art in (20, 21)
        start = round((at - 0.008) * R)
        end = start + round(min(0.46, duration + 0.039) * R)
        t = T[start:end] - at
        edge[start:end] += (
            force
            * (1 if muted else 0.38)
            * np.interp(t, [-0.008, 0.003, 0.018, 0.047], [0, 1, 0.83, 0])
        )
        if muted:
            bloom[start:end] += force * np.interp(
                t, [0.007, 0.041, 0.082, duration + 0.026], [0, 1, 0.83, 0]
            )
        else:
            slam[start:end] += force * np.interp(
                t, [-0.008, 0.009, 0.095, 0.42], [0, 1, 0.83, 0]
            )
    return edge, bloom, slam


def guitar(g, rect, center, i):
    edge, bloom, slam = np.stack([hands(p) for p in sc.parts[:2]], axis=-1)
    weight = [0.8, 0.23, 0.48][i] + [0.09, 0.24, 0.34][i] * slam
    x = norm(g * (1 - weight) + rect * weight)
    # Build the pick edge from the actual high strings on each side.
    x += hp(x, 1570) * edge * [0.33, 0.71, 0.55][i]
    wood = low(x, 202) - low(x, 92)
    x += wood * bloom * [0.87, 0.56, 1.36][i]
    x += center[:, None] * ([0.135, 0.065, 0.17][i] + slam * [0.16, 0.19, 0.39][i])
    x = eq(eq(x, 144, 1.3, [2.3, 2.7, 3.6][i]), 310, 1.05, [-6, -2, -3.3][i])
    x = eq(eq(x, 826, 0.9, [-4, -1.5, 0.4][i]), 3000, 1.4, [-1.6, 1.55, 0.7][i])
    x = norm(x)
    return norm(
        x.mean(1, keepdims=True)
        + [0.62, 1.07, 0.96][i] * (x - x.mean(1, keepdims=True))
    )


def drums(i, s, sr, k, kr):
    kd = read("drums/Kick")
    sd = read("drums/Snare")
    if i != 1:
        # Alternate shell tuning, same players, velocity and mic selection.
        body = eq(eq(hp(s, 124), [359, 220, 206][i], 2.1, [7, 0, 6][i]), 3400, 1, 6)
        sd = norm(comp(norm(body, 0.07), -17, 2.6, 9, 91), 0.113)
        sd = drive(sd, 0.96) + norm(hp(sr, 151), 0.042)
    if i == 2:
        head = eq(eq(hp(k, 31), 59, 2.9, 9), 288, 1.2, -6.3)
        kd = norm(comp(norm(head, 0.124), -14, 2.8, 17, 121), 0.25)
        kd = kd + norm(hp(k, 1900), 0.022)
        kd = drive(kd, 1.14) + norm(kr, 0.058)
    tom = sum(read("drums/Tom" + str(n)) for n in range(1, 5))
    metal = sum(
        read("drums/" + n)
        for n in (
            "CrashR",
            "CrashL",
            "China",
            "RideR",
            "RideRBell",
            "HihatClosed",
            "HihatOpen",
        )
    )
    # Room crush keeps the ghost strokes. Reinforce the center head
    # from the same takes only on the harder backbeats.
    air = hp(sr, 143) + hp(kr, 102) * 0.34
    air = norm(comp(norm(air, 0.15), -31, 9, 3.1, 124), 0.085)
    air = drive(air, 0.19)
    hit = r.accents(sc.snare, [0, 0.005, 0.031, 0.087], [0, 1, 0.78, 0], 0.004)[:, None]
    rim = eq(hp(s, 160), [863, 2300, 1210][i], 2, [9, 5, 7][i])
    sd += norm(rim, 0.053) * hit
    sd = eq(sd, [862, 220, 248][i], 2.3, [6, 2.3, 3.4][i])
    if i == 0:
        ping = eq(hp(s, 550), 793, 11, 14)
        sd = eq(sd, 5700, 0.89, -3.2)
        sd += norm(comp(norm(ping, 0.08), -25, 4, 1, 106), 0.069)
    sd = sd + air * [0.65, 0.46, 1.04][i]
    sd += read("drums/Parallel") * [0.14, 0.93, 0.37][i]
    sd = r.room(sd, [0.31, 0.092, 0.21][i], [0.46, 0.29, 0.36][i])
    strike = r.accents(sc.kick, [0, 0.005, 0.027, 0.067], [0, 1, 0.76, 0], 0.004)[
        :, None
    ]
    kd = kd + norm(hp(k, 1820), [0.024, 0.046, 0.016][i]) * strike
    kd = eq(kd, [64, 97, 69][i], 2.2, [3.4, 2.6, 4.5][i])
    kd += low(kd, 151) * strike * [0.22, 0.46, 0.35][i]
    if i == 2:
        # Drive a narrow cabinet resonance from the real beater.
        # Emphasize the tail on the hardest strokes.
        f, a = sg.iirpeak(49, 11, fs=R)
        push = r.accents(sc.kick, [0, 0.008, 0.068, 0.11], [0, 1, 0.74, 0], 0.003) ** 5
        tail = sg.lfilter(f, a, k[:, 0] * push)
        kd += norm(tail, 0.09)[:, None]
    kd = norm(kd, [0.256, 0.248, 0.315][i])
    return kd, sd * [0.95, 1.02, 1.19][i] + tom * [1, 1.15, 1.24][i] + metal * [
        0.73,
        0.91,
        0.88,
    ][i]


def pocket(b, kd, g, i):
    # Preserve pick placement and upper harmonics. Make space only
    # where partial cancellation would swallow a kick's leading waves.
    bottom = low(b, 104)
    sub = low(kd.mean(1), 104)
    gain = np.ones(N, dtype="f")
    for t, msg in sc.kick.events:
        if msg.type != "note_on":
            continue
        a = round(t * R)
        cut = slice(a, a + round(R * 0.05))
        x, y = bottom[cut], sub[cut]
        corr = (x * y).mean() / (x.std() * y.std() + 1e-8)
        depth = np.interp(corr, [-0.62, -0.1, 0.2], [0.68, 0.19, 0]) * [0.79, 1, 0.9][i]
        w = slice(a - 240, a + 4320)
        gain[w] -= depth * np.interp(
            T[w] - t, [-0.005, 0.005, 0.037, 0.09], [0, 1, 0.95, 0]
        )
    grind = norm(hp(b, 260))
    b = b + (gain - 1) * bottom + [0.08, 0.118, 0.24][i] * lp(grind, 2610)
    # Let the kick lead below the guitar cabinet's resonance.
    env = r.accents(sc.kick, [0, 0.006, 0.032, 0.073], [0, 1, 0.86, 0], 0.004)
    g -= low(g, 111) * env[:, None] * [0.27, 0.48, 0.31][i]
    if i == 2:
        grit = sg.resample_poly(np.tanh(2.6 * sg.resample_poly(b, 3, 1)), 1, 3)
        b += norm(hp(lp(grit, 1800), 137), 0.31)
    return norm(b), norm(g)


def blend(i, g, b, k, d):
    g, b, d = r.balance(g * [1.17, 1.20, 1.14][i], b * [0.8, 0.89, 1.13][i], k + d)
    # Clear the ringing strings in the trade, and choke the cymbal
    # wash before selected re-entries. The room stays open.
    pull = np.ones(N, dtype="f")
    for at, hold, back in [
        (9.88, 10.32, 10.40),
        (11.06, 11.12, 11.19),
        (12.16, 12.24, 12.275),
        (19.84, 20.10, 20.15),
        (22.69, 22.76, 22.8),
        (24.16, 24.23, 24.27),
    ]:
        pull -= (
            contour([at - 0.052, at + 0.014, hold, back], [0, 1, 1, 0])
            * [0.71, 0.47, 0.85][i]
        )
    g *= pull[:, None]
    b *= pull**0.63
    # Take the bass amp down under the sustained chord before
    # the bassist lets go. The sustained guitars carry the tail.
    b *= contour([28.48, 29.2, 29.49, 30.02], [1, 0.64, 0.19, 0])
    d *= pull[:, None] ** 0.67
    direct = g + b[:, None] + d
    return direct + (r.rehearsal(g, b, d) - direct) * [1.51, 0.64, 1.22][i]


def master(x, i):
    x = hp(x, [34, 36, 30][i])
    x = eq(eq(x, 326, 1.16, [-9, -3.4, -4.2][i]), 721, 1, [-5.7, -1.4, -1][i])
    x = eq(x, 4800, 1.1, [-4.1, 0.16, -0.32][i])
    # Complementary bands, flat at unity. Let the low attack
    # through, recover ahead of the following stroke.
    if i == 0:
        x -= 0.6 * (low(x, 1160) - low(x, 185))
        x += 0.26 * (low(x, 4100) - low(x, 1380))
    elif i == 1:
        x += 0.19 * (low(x, 191) - low(x, 91)) - 0.22 * (low(x, 460) - low(x, 210))
        x = eq(x, 2180, 1.15, 2.3)
    else:
        x = eq(eq(x, 2100, 1.5, 3.3), 845, 0.94, -2.8)
    x = norm(x, 0.43)
    lo = low(x, 178)
    hi = x - low(x, 3330)
    mid = x - lo - hi

    def band(z, amount, threshold, attack, release):
        y = comp(z, threshold, 3, attack, release)
        return (norm(y, z.std()) - z) * amount

    x += band(lo, [0.31, 0.69, 0.51][i], -13, [24, 16, 26][i], 94)
    x += band(mid, 0.32, -16, 13, 82) + band(hi, 0.47, -21, 7, 61)
    x += band(x, [0.38, 0.69, 0.5][i], -12, 18, 90)
    snap = r.accents(sc.snare, [0, 0.004, 0.014, 0.046], [0, 1, 0.7, 0], 0.003)
    x += hi * snap[:, None] * [0.07, 0.31, 0.46][i]
    x = norm(x, 0.43)
    x = x * 0.65 + 0.35 * drive(x, 0.78)
    x[:8200] = 0
    x[8200:11100] *= np.linspace(0, 1, 2900)[:, None]
    x[-104000:] *= np.cos(np.linspace(0, np.pi / 2, 104000))[:, None] ** 2
    x = drive(x, [1.08, 0.76, 0.87][i])
    return 0.834 * x / abs(x).max()


def measure(f):
    txt = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-nostats",
            "-i",
            f,
            "-af",
            "ebur128=peak=true",
            "-f",
            "null",
            "-",
        ],
        check=True,
        capture_output=True,
        text=True,
    ).stderr
    return float(re.findall(r"I:\s*(-?\d+\.\d+) LUFS", txt)[-1]), float(
        re.findall(r"Peak:\s*(-?\d+\.\d+) dBFS", txt)[-1]
    )


def export(i, x):
    title = titles[i]
    base = Path("out") / ("breakdown-38" + "abc"[i])
    credit = "MuldjordKit v1.0 by Lars Muldjord, SFZ mapping by kinwie, sequenced, retuned and mixed. https://github.com/sfzinstruments/DrumGizmo.MuldjordKit (CC BY 4.0 https://creativecommons.org/licenses/by/4.0/)"
    source = base.with_suffix(".wav")
    sf.write(source, x, R, subtype="PCM_24")
    level, _ = measure(source)
    for ext in ("flac", "mp3"):
        dest = base.with_suffix("." + ext)
        for _ in range(2):
            options = (
                ["-af", f"volume={-15 - level}dB", "-b:a", "320k"]
                if ext == "mp3"
                else ["-sample_fmt", "s32"]
            )
            subprocess.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-y",
                    "-i",
                    source,
                    "-metadata",
                    "artist=xPONENTSx",
                    "-metadata",
                    "title=Breakdown • " + title,
                    "-metadata",
                    "comment=" + credit,
                    *options,
                    dest,
                ],
                check=True,
            )
            lu, peak = measure(dest)
            if ext == "flac" or lu == -15:
                break
            level += lu + 15
        data, rate = sf.read(dest)
        print(dest.name, lu, "LUFS", peak, "dBTP", flush=True)
        assert rate == R and data.shape == (N, 2) and peak < -0.5
        if ext == "mp3":
            assert abs(lu + 15) < 0.16
        else:
            assert sf.info(dest).subtype == "PCM_24"
            assert np.array_equal(data, sf.read(source)[0])
    source.unlink()


if __name__ == "__main__":
    Path("out").mkdir(exist_ok=True)
    reamp()
    rect, center = rectifier()
    guitars = r.guitars(prefix="timed-", texture="timed-texture")
    bass = r.bass()
    for i, (snare, kick) in enumerate([(1.54, 0.858), (1.164, 0.858), (1.016, 0.689)]):
        g = guitar(guitars, rect, center, i)
        k, d = drums(i, *r.shells(snare, kick))
        b, g = pocket(bass, k, g, i)
        export(i, master(blend(i, g, b, k, d), i))
