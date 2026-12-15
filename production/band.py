from grids import *
from functools import lru_cache
import scipy.ndimage as ndi
import random, os
from pathlib import Path


def filt(x, f, kind="bandpass", n=2):
    return sig.sosfilt(
        sig.butter(n, f, fs=R, btype=kind, output="sos"), x, axis=0
    ).astype("f")


def eq(x, f, q, gain):
    b, a = sig.iirpeak(f, q, fs=R)
    return x + (10 ** (gain / 20) - 1) * sig.lfilter(b, a, x, axis=0).astype("f")


def hp(x, f, n=2):
    return filt(x, f, "highpass", n)


def lp(x, f, n=2):
    return filt(x, f, "lowpass", n)


def norm(x, amp):
    b = x[: len(x) // 2205 * 2205].reshape(-1, 2205 * (x.shape[1] if x.ndim > 1 else 1))
    return x * (amp / (np.percentile(np.mean(b * b, axis=1) ** 0.5, 88) + 1e-8))


def ir(n):
    x, s = sf.read(
        glob.glob("cab/*/*/*/*" + n + "*.wav")[0], dtype="float32", always_2d=True
    )
    x = sig.resample_poly(x[:, 0], R, s)
    return x[:4800] / np.linalg.norm(x[:4800])


def amp(x, i):
    # tilt before distortion, separate the low end between gain stages
    a = hp(x, 130 + i * 20)
    a = eq(a, 930, 0.70, 5)
    a = lp(a, 6300)
    a = sig.resample_poly(a, 2, 1)
    y = np.tanh(a * 5.0 + 0.11) - np.tanh(0.11)
    y = hp(y, 48)
    y = np.tanh(y * 4.5 - 0.07) + np.tanh(0.07)
    y = lp(y, 4300)
    y = np.tanh(3.3 * hp(y, 34))
    y = sig.resample_poly(y, 1, 2)
    y = eq(y, 670, 0.82, -4.4)
    y = eq(y, 139, 1.4, 4.2)
    y = eq(y, 3320, 1.1, 3.5)
    z = sig.oaconvolve(y, ir(["UR_Cap", "UL_Cap"][i]))[: len(y)]
    z = eq(hp(z, 69), 320, 0.9, -4)
    return lp(norm(z, 0.156), 9600)


def bassamp(x):
    a = hp(x, 33)
    clip = np.tanh(hp(x, 340) * 14)
    clank = eq(lp(clip, 4750), 1200, 1.2, 4)
    return norm(lp(np.tanh(a * 2.1), 350) + clank * 0.51, 0.147)


def pname(n):
    return "c c# d d# e f f# g g# a a# b".split()[n % 12] + str(n // 12 - 1)


@lru_cache(maxsize=280)
def load(f):
    x, r = sf.read(f, always_2d=True, dtype="float32")
    assert r == R
    return x


def fade(x, n=140):
    n = min(len(x) // 2, n)
    if n:
        x[-n:] *= np.linspace(1, 0, n)
    return x


def put(track, t, x):
    a = round(t * R)
    if a >= len(track):
        return
    if a < 0:
        x = x[-a:]
        a = 0
    track[a : a + len(x)] += x[: len(track) - a]


def src(path, key, num, ch, duration, cents=0):
    if key is None:
        f = path
    else:
        for off in [0, -1, 1, -2, 2, -3, 3, -4, 4, -5, 5, 6, 7]:
            f = f"{path}/{pname(key + off)}_{path.split('/')[-1]}{num}.flac"
            if os.path.exists(f):
                break
        else:
            raise ValueError((path, key, num))
        cents -= off * 100
    x = load(f)
    x = x[:, ch % x.shape[1]]
    start = np.argmax(abs(x[:3000]) > max(0.003, np.max(abs(x[:6000])) * 0.04))
    start = max(0, start - 75)
    speed = 2 ** (cents / 1200)
    idx = np.arange(start, min(len(x) - 1, start + duration * R * speed), speed)
    y = np.interp(
        idx,
        np.arange(start, start + len(x[start : int(idx[-1]) + 2])),
        x[start : int(idx[-1]) + 2],
    ).astype("f")
    return y


def room(x, decay=0.28):
    out = []
    for c in range(2):
        n = int(decay * R)
        h = np.arange(n) / R
        ir = np.random.randn(n) * np.exp(-h * 5 / decay) * (h > 0.009)
        ir /= np.linalg.norm(ir)
        for dt in [0.016, 0.023, 0.035, 0.051]:
            ir[int(R * dt) + random.randint(0, 120)] += 0.51
        out.append(
            sig.oaconvolve(x[:, c] * 0.75 + x[:, 1 - c] * 0.25, ir.astype("f"))[
                : len(x)
            ]
        )
    return filt(np.array(out).T, [135, 7800])


class Band:
    def __init__(self, i, root, voices):
        self.i = i
        self.root = root
        self.events = []
        self.voices = voices
        random.seed(293 + i)
        np.random.seed(921 + i)

    def bar(self, start, end, pattern):
        # 0-9 open power chord, a-j chugs, x scratch, * pinch, / slide, _ ring, . stop
        pattern = pattern.replace(" ", "").replace("|", "")
        step = (end - start) / len(pattern)
        for j, t in enumerate(pattern):
            if t in "._":
                continue
            k = j + 1
            while k < len(pattern) and pattern[k] == "_":
                k += 1
            self.events.append((start + step * j, step * (k - j), t))

    def bars(self, s, e, *patterns):
        for n, p in enumerate(patterns):
            t = (e - s) / len(patterns)
            self.bar(s + n * t, s + (n + 1) * t, p)

    def track(self):
        drums = stem(self.i)
        voice = stem(self.i, "vocals")
        length = len(drums)
        mask = np.zeros(length, dtype="f")
        for a, b in self.voices:
            mask[int(a * R) : int(b * R)] = 1
        mask = ndi.gaussian_filter1d(mask[::44], 21)
        voice *= np.repeat(mask, 44)[: len(voice), None]
        # downward expansion between phrases
        vals = np.max(abs(voice[: len(voice) // 441 * 441].reshape(-1, 882)), axis=1)
        env = ndi.gaussian_filter1d(ndi.maximum_filter1d(vals, 9), 2)
        gate = np.clip((env - 0.105) * 5.1, 0.16, 1)
        voice *= np.interp(
            np.arange(len(voice)), np.arange(len(gate)) * 441, gate
        ).astype("f")[:, None]
        v = hp(voice, 89)
        v = eq(v, 370, 1, -2.1)
        v = eq(v, 1900, 1.15, 1.8)
        d = hp(drums, 37)
        d = eq(d, 285, 1.3, 2.1)
        d = eq(d, 8400, 1, 1)
        d = norm(d, 0.128)
        v = norm(v, 0.128)
        guitar = np.zeros_like(d)
        low = np.zeros(length, "f")
        last = [0, 0, 0]
        for j, (s, dur, t) in enumerate(sorted(self.events)):
            mute = t.islower()
            fret = ord(t) - 97 if mute else int(t) if t.isdigit() else 0
            if t in "x*/~^":
                fret = 0
            pick = "Up" if dur < 0.18 and j % 2 else "Down"
            rr = 1 + (last[0] + random.choice([1, 2])) % 3
            last[0] = rr
            bkey = self.root + fret
            if t not in "~x":
                y = src(
                    "B/Sus_" + pick,
                    max(35, bkey),
                    rr,
                    0,
                    dur + 0.01,
                    cents=min(0, bkey - 35) * 100,
                )
                y = fade(y, 650 if not mute else 1040)
                put(low, s + random.uniform(-0.003, 0.005), y * 0.85)
            for ch in range(2):
                at = s + random.uniform(-0.006, 0.005) + ch * 0.003
                pitch = (-4 if ch == 0 else 5) + random.uniform(-3, 3)
                vol = random.uniform(0.85, 1.05)
                if t in "x*/~^":
                    if t == "x":
                        y = src("G/Brush_Down", 47, rr, ch, dur, pitch - 450) * 0.45
                    if t == "*":
                        y = src("G/Picking_Harmonics", 37, rr, ch, dur, pitch)
                    if t == "/":
                        y = src("G/Slide_Out", self.root + 8, "", ch, dur, pitch)
                    if t == "~":
                        y = (
                            src(
                                f"G/Pick_Scratch/Pick_Scratch{1 + ch}.flac",
                                None,
                                1,
                                ch,
                                dur,
                                pitch - 120,
                            )
                            * 0.35
                        )
                    if t == "^":
                        y = src("G/Sus_Down", self.root + 13, rr, ch, dur, pitch)
                    put(guitar[:, ch], at, fade(y, 450) * vol)
                    continue
                for num, interval in enumerate(([0, 7] if mute else [0, 7, 12])):
                    k = bkey + interval
                    length_note = dur * (random.uniform(0.91, 1.04) if mute else 0.997)
                    pickdir = pick if mute else "Down"
                    y = src(
                        "G/" + ("Mute" if mute else "Sus") + "_" + pickdir,
                        k,
                        rr,
                        ch,
                        length_note,
                        pitch,
                    )
                    gain = [1, 0.63 if mute else 0.81, 0.55][num] * vol
                    if mute:
                        y *= np.exp(-np.arange(len(y)) / (R * 0.204))
                    put(
                        guitar[:, ch],
                        at + num * random.uniform(0.001, 0.005),
                        fade(y, 720 if mute else 460) * gain,
                    )
                if not mute and dur > 0.24:
                    z = src(
                        "G/Noise/Hard_Stop/Hard_Stop"
                        + str(random.randint(1, 8))
                        + ".flac",
                        None,
                        1,
                        ch,
                        0.069,
                    )
                    put(guitar[:, ch], at + dur - 0.004, fade(z, 1050) * 0.048)
        g = np.stack([amp(guitar[:, i], i) for i in range(2)], axis=1)
        b = bassamp(low)
        for name, data in [("g", g), ("b", b), ("v", v), ("d", d)]:
            sf.write(str(self.i) + name + ".wav", data, R, subtype="FLOAT")
        self.mix()

    def mix(self):
        g, b, v, d = [
            sf.read(str(self.i) + k + ".wav", dtype="float32")[0] for k in "gbvd"
        ]
        g = g * 0.91 + g[:, ::-1] * 0.09
        if self.i == 2:
            g[round(R * 53.7) : round(R * 63.89)] *= 0.013
            b[round(R * 53.7) : round(R * 63.89)] *= 1.31
        g = eq(g, 4650, 1.3, 2.7)
        b = eq(eq(b, 76, 1.15, -2.45), 1050, 0.74, 3.1)
        v = eq(v, 3400, 1.2, -1.1)
        x = g * 1.02 + b[:, None] * 0.90 + v * 0.93 + d * 1.04
        x += room(g * 0.62 + v + d * 1.32, 0.38) * 0.235
        x = eq(x, 120, 1.2, -1.6)
        x = eq(x, 2700, 1, 1.5)
        x = eq(eq(x, 53, 0.92, 2.8), 330, 1.2, -1.4)
        x = hp(x, 30)
        x = np.tanh(x * 1.57) * 0.88
        x[-4500:] *= np.linspace(1, 0, 4500)[:, None]
        sf.write(str(self.i) + "mix.wav", x, R, subtype="PCM_24")
