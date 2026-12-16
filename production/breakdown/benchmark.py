"""Compare stereo excerpts and optional separated stems. See README for input names."""

import csv
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal as sg


def audio(f):
    x, r = sf.read(f, always_2d=True)
    return x[: 24 * r], r


def db(y):
    return 10 * np.log10(y + 1e-14)


def rms(x):
    return np.sqrt(np.mean(x * x))


def band(x, r, lo, hi):
    sos = sg.butter(3, [lo, hi], btype="band", fs=r, output="sos")
    return sg.sosfiltfilt(sos, x, axis=0)


def spread(x):
    a, b = np.percentile(x, [10, 90])
    return b - a


def frames(x, r, width=0.05):
    n = round(width * r)
    return x[: len(x) // n * n].reshape(-1, n)


def attacks(path, dr):
    x, r = audio(path)
    x = x.mean(1)
    hop = round(r * 0.002)
    n = round(r * (0.044 if dr else 0.060))
    f, t, p = sg.stft(x, r, nperseg=n, noverlap=n - hop, nfft=n * 2)
    a = np.abs(p)
    lf = a[(f > 40) & (f < 120)].sum(0)
    mf = a[(f > 130) & (f < 450)].sum(0)
    hf = a[(f > 480) & (f < 2350)].sum(0)
    q = (
        (lf / max(1e-12, np.percentile(lf, 97))) ** 1.4
        if dr
        else np.sqrt(
            (hf / max(1e-12, np.percentile(hf, 97))) * 0.8
            + (mf / max(1e-12, np.percentile(mf, 97))) * 0.2
        )
    )
    v = q[10:] - q[:-10]
    # Keep only strong rises. These are estimates, not individual played notes.
    z = sg.find_peaks(
        v,
        distance=round((0.071 if dr else 0.121) * r / hop),
        height=0.38 if dr else 0.15,
        prominence=0.12,
    )[0]
    hit = t[z] + 0.01
    return hit[(hit > 0.055) & (hit < len(x) / r - 0.05)]


def pairs(k, b):
    events = []
    for i, at in enumerate(k):
        if not len(b):
            break
        j = np.argmin(abs(b - at))
        delta = b[j] - at
        if abs(delta) > 0.04 or np.argmin(abs(k - b[j])) != i:
            continue
        after = i > 0 and at - k[i - 1] < 0.235
        events.append((at, delta * 1000, after))
    return events


def measure(folder, n):
    x, r = audio(folder / (n + ".wav"))
    m = x.mean(1)
    s = (x[:, 0] - x[:, 1]) / 2
    energy = rms(x)

    def level(lo, hi):
        return db((rms(band(x, r, lo, hi)) / energy) ** 2)

    e = frames(m, r)
    side = frames(band(s, r, 1200, 4300), r)
    power = db(np.mean(e**2, axis=1))
    motion = db(np.mean(side**2, axis=1))
    active = power > np.percentile(power, 90) - 16
    stats = {
        "body_db": level(100, 260),
        "attack_db": level(1800, 5000),
        "side_mid_db": db((rms(s) / rms(m)) ** 2),
        "crest_db": db((np.max(abs(x)) / energy) ** 2),
        "side_range_db": spread(motion[active]),
        "mix_range_db": spread(power),
    }
    if all((folder / (n + ext + ".wav")).exists() for ext in ("-dr", "-bass")):
        k, b = [
            attacks(folder / (n + suffix + ".wav"), suffix == "-dr")
            for suffix in ("-dr", "-bass")
        ]
        matches = pairs(k, b)
        stats.update(kick_candidates=len(k), matched=len(matches))
        for tag, values in [
            ("lag", [v for _, v, a in matches]),
            ("quick", [v for _, v, a in matches if a]),
            ("spaced", [v for _, v, a in matches if not a]),
        ]:
            if len(values) >= 3:
                stats[tag + "_ms"] = np.median(values)
                if tag == "lag":
                    stats["spread_ms"] = spread(values)
    return {
        k: round(float(v), 2) if not isinstance(v, int) else v for k, v in stats.items()
    }


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    rows = []
    with Path(__file__).with_name("references-37.csv").open() as stream:
        tracks = [
            (
                row["url"].rsplit("/", 1)[1],
                row["band"],
                row["track"],
                row["url"],
                row["start"],
            )
            for row in csv.DictReader(stream)
            if row["url"]
        ]
    for n, band_name, title, url, t in tracks + [
        [a, "xPONENTSx", a, "", 0] for a in sys.argv[2:]
    ]:
        row = {"band": band_name, "track": title, "url": url, "start": t}
        row.update(measure(folder, n))
        rows.append(row)
    writer = csv.DictWriter(
        sys.stdout,
        lineterminator="\n",
        fieldnames=list(dict.fromkeys(k for row in rows for k in row)),
    )
    writer.writeheader()
    writer.writerows(rows)
