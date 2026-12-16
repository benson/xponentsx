# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["numpy==2.4.6", "scipy==1.17.1", "mido==1.3.3", "pedalboard==0.9.26", "soundfile==0.14.0"]
# ///
"""Render in an empty scratch directory. See README.md for instruments."""

import os
import subprocess
from copy import deepcopy
from functools import lru_cache
from itertools import pairwise
from pathlib import Path

import numpy as np
import pedalboard as pb
import soundfile as sf
from scipy import signal as sg
from scipy.ndimage import uniform_filter1d

from score import (
    DURATION,
    bass_part,
    ghost,
    kick,
    metal,
    parts,
    snare,
    times,
    toms,
)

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
    path = "gtr/*/Programs/01-*.sfz"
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
        y = norm(y, 0.0034 if ch == 0 else 0.00295)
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


def drive(x, knee):
    # Soft peaks above the knee with a linear region below it.
    y = sg.resample_poly(x, 2, 1, axis=0)
    over = (abs(y) - knee).clip(0)
    w = 0.43 * knee
    y += np.sign(y) * (w * np.tanh(over / w) - over)
    return sg.resample_poly(y, 1, 2, axis=0)[: len(x)]


def shells(snare_speed=1.164, kick_speed=0.858):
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
            top = mic("Snare_top")
            wire = -mic("Snare_bottom")
            close = top + 0.56 * lp(wire, 680) + 1.22 * hp(wire, 960)
            speed = snare_speed
        else:
            close = mic(piece)
            speed = kick_speed
        far = np.stack([mic("AmbL"), mic("AmbR")], axis=1)
        overhead = np.stack([mic("OHL"), mic("OHR")], axis=1)
        far += (12 if piece == "Snare" else 36) * hp(overhead, 295)
        if piece == "Snare":
            # Keep the two rack/floor mic responses to this very stroke.
            # Their sympathetic ring persists when the top head is hit again.
            spill = np.column_stack([mic("Tom1"), mic("Tom4")])
            far += 9 * lp(hp(spill, 100), 1900)
        else:
            # Carry the same pedal stroke through the underside mic.
            far -= 78 * hp(mic("Snare_bottom"), 830)[:, None]
        x = np.column_stack([close, far])
        return sg.resample_poly(x, 160, round(147 * speed), axis=0)

    # The close, overhead and room mics follow the same recorded stroke.
    # fmt: off
    snare_takes = [51,20,43,53,17,29,48,32,22,45,14,54,25,47,55,
                        46,35,56,26,49,40,24,38,44,52,31,50,41,36,42]
    # fmt: on
    if len(snare_takes) != sum(
        m.type == "note_on" for _, m in snare.events + ghost.events
    ):
        raise ValueError("Assign one snare recording to each stroke")
    snare_samples = iter(snare_takes)
    last = {}
    hits = sorted(
        (
            (at, msg)
            for at, msg in kick.events + snare.events + ghost.events
            if msg.type == "note_on"
        ),
        key=lambda e: e[0],
    )
    for pos, (at, msg) in enumerate(hits):
        piece = {38: "Snare", 35: "KdrumL", 36: "KdrumR"}[msg.note]
        v = msg.velocity
        if piece == "Snare":
            index = next(snare_samples)
            col = 0
        else:
            top = 25 if msg.note == 35 else 27
            choices = range(top - 5, top + 1) if v >= 116 else range(top - 12, top - 3)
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
        # The stick or beater interrupts the previous vibration on that head.
        # The room and the other pedal keep ringing through the new impact.
        force = (v / 124) ** (1.10 if piece == "Snare" else 1.02)
        strike = raw[:length] * force
        if piece == "Snare" and v < 117:
            # A lower stroke carries less direct attack than the raised stick.
            # Apply it only to this stroke, leaving the previous tail alone.
            reduction = min(0.32, (117 - v) / 105)
            strike[:3000, 0] *= 1 - reduction * np.interp(
                np.arange(min(length, 3000)), [0, 80, 790, 2999], [0, 1, 1, 0]
            )
        for next_at, following in hits[pos + 1 :]:
            gap = next_at - at
            if gap > 0.55:
                break
            if following.note != msg.note:
                continue
            tail = strike[round(gap * R) :, 0]
            pressure = (0.66 if piece == "Snare" else 0.42) * following.velocity / 127
            tail *= 1 - pressure * np.minimum(np.arange(len(tail)) / 220, 1)
            break
        output[i : i + length, col : col + 3] += strike
    return output[:, 0:1], output[:, 1:3], output[:, 3:4], output[:, 4:6]


def kit_voices():
    # Name, recordings in score order, relative strength, spot position.
    # The high and low toms follow their overhead image. On the ride use
    # the same mic and position for the bow and bell.
    voices = {
        48: ("Tom1", [9], 1.08, -0.39),
        47: ("Tom2", [10, 7], 1.05, -0.13),
        45: ("Tom3", [7, 8, 10], 1.04, 0.23),
        41: ("Tom4", [10, 9, 8, 11, 7], 0.96, 0.41),
        49: ("CrashL", [9, 8, 7, 9, 8, 7], 1.00, 0),
        57: ("CrashR", [9, 8, 10, 9, 10], 1.02, 0),
        52: ("China", [10, 7, 4, 9, 6, 8, 5, 10, 6, 9, 4, 7, 8, 5], 1.10, 0),
        46: ("HihatOpen", [11, 17, 13, 15, 18, 12, 16, 10, 17, 13, 18], 0.84, -0.27),
        42: ("HihatClosed", [20, 16], 0.73, -0.27),
        51: ("RideR", [6, 7, 9, 5, 6], 0.82, 0.32),
        53: ("RideRBell", [7, 8], 0.98, 0.32),
    }
    root = lib / "drums/DrumGizmo/MuldjordKit/Samples"
    events = sorted(
        (round(t * R), m.note, m.velocity)
        for t, m in metal.events + toms.events
        if m.type == "note_on"
    )

    @lru_cache(maxsize=20)
    def take(name, idx, key):
        # All channels from the same strike, with their original time of flight.
        labels = ["OHL", "OHR", "AmbL", "AmbR"]
        if name.startswith("Tom"):
            labels.extend([name, "Snare_bottom"])
        elif name.startswith("Hihat"):
            labels.append("Hihat")
        elif name.startswith("Ride"):
            labels.append("RideR")
        raw = [
            sf.read(root / name / f"{idx}-{name}-{m}.flac", dtype="float32")[0]
            for m in labels
        ]
        # Raise the two racks, separate the lower shells and darken the china.
        rate = {48: 161, 47: 159, 45: 140, 41: 141, 52: 132}.get(key, 147)
        return sg.resample_poly(np.column_stack(raw), 160, rate, axis=0)

    def unit(a):
        return a / a[:7200].std()

    # The bell and bow share a plate. Let the same motion carry into a
    # return stroke even if the player changes the stick contact point.
    previous = {}
    loading = {}
    for start, key, velocity in events:
        plate = 51 if key == 53 else key
        prior, strength = previous.get(plate, (-5 * R, 0))
        elapsed = (start - prior) / R
        damping = 0.46 if key in (42, 46) else 0.84
        loading[start, key] = np.exp(-elapsed / damping) * strength
        previous[plate] = start, velocity / 127
        if key == 42:
            previous.pop(46, None)

    tracks = {}
    for key, (name, strikes, level, pan) in voices.items():
        part = np.zeros((round(DURATION * R), 2), dtype="f")
        is_tom = name.startswith("Tom")
        hat = name.startswith("Hihat")
        strokes = [(t, v) for t, n, v in events if n == key]
        for (start, v), idx in zip(strokes, strikes, strict=True):
            x = take(name, idx, key)
            oh, far = x[:, :2], x[:, 2:4]
            if pan:
                spot = x[:, 4:5] * np.sqrt(np.array([1 - pan, 1 + pan], dtype="f"))
            if is_tom:
                # Preserve the full low ring on the direct mic. Let the live room
                # and overheads carry the stick through the fast descent.
                body = eq(eq(hp(spot, 47), 380, 1.1, -4.8), 4130, 1, 6.2)
                # Give the quieter traveling hand less close stick attack
                # while retaining the body heard in the overhead pair.
                reach = np.clip((123 - v) / 24, 0, 1)
                body = unit(body)
                body *= (
                    1
                    - 0.34
                    * reach
                    * np.interp(np.arange(len(body)), [0, 780, 3300], [1, 1, 0])[
                        :, None
                    ]
                )
                # Damp only the old direct mic when a player comes back
                # to the same head. Its overhead and room sound carries on.
                repeat = next((n - start for n, _ in strokes if n > start), len(body))
                tail = body[repeat:]
                tail *= 1 - 0.52 * np.minimum(np.arange(len(tail)) / 240, 1)[:, None]
                y = (
                    body
                    + 0.39 * unit(hp(oh, 275))
                    + 0.58 * unit(hp(far, 108))
                    - 0.14 * unit(hp(x[:, 5:6], 800))
                )
                if start > (times[-1] - 0.04) * R:
                    y *= 0.67
                y *= (v / 124) ** 1.32
            else:
                # The wide overheads carry the wash. Keep a little of the fast
                # stick transient on the close mics even on the lighter returns.
                y = unit(oh) + (0.60 if key == 52 else 0.43) * unit(far)
                if pan:
                    y += (0.90 if hat else 0.62) * unit(spot)
                # Retain some of the recorded force variation, particularly
                # the quieter rebounds off the flexible edge of the china.
                typical = {
                    49: -18,
                    57: -23,
                    52: -22,
                    46: -38,
                    42: -41,
                    51: -42,
                    53: -36,
                }[key]
                touch = (oh[:7200].std() / (10 ** (typical / 20))) ** 0.35
                y = unit(y) * touch
                y = 0.89 * y + 0.11 * y.mean(1, keepdims=True)
                t = np.arange(len(y)) / R
                rise = 6.3 if key == 52 else 4.9 if not pan else 2.4
                y *= 10 ** (
                    np.interp(t, [0, 0.038, 0.30, 0.73, 1.41], [0, 0, rise, rise, 0])[
                        :, None
                    ]
                    / 20
                )
                # A cymbal already in motion gives less resistance. Ease
                # the stick attack on the lighter rebounds. The metal still
                # blooms under the next stroke and the room carries through.
                pressure = loading[start, key] * np.clip((128 - v) / 36, 0, 1)
                rise_time = np.interp(
                    t, [0, 0.028, 0.118, 0.33, 0.72], [0, 0, 0.50, 1, 0]
                )
                y *= 1 + 0.56 * loading[start, key] * rise_time[:, None]
                y *= (
                    1
                    - 0.58
                    * pressure
                    * np.interp(t, [0, 0.035, 0.105, 0.25], [1, 1, 0.38, 0])[:, None]
                )
                if key == 46:
                    # Pressure from the foot tightens the open pair before
                    # contact. The previous hit dies across the closing stroke.
                    end = next((a for a, n, _ in events if n == 42 and a > start), None)
                    if end is not None:
                        y *= np.interp(
                            t - (end - start) / R,
                            [-0.089, -0.024, 0, 0.024, 0.112],
                            [1, 0.75, 0.31, 0.1, 0],
                        )[:, None]
                y *= (v / 124) ** (1.38 if hat else 1.55)
            size = min(len(y), len(part) - start)
            part[start : start + size] += y[:size] * level
        if is_tom:
            tracks[name] = part
        else:
            tracks[name] = eq(hp(part, 560 if not hat else 725), 8700, 0.9, 3.0)
    # Apply the same gain reduction across each family so the separate
    # prints add back to the exact bus, preserving quieter answers.
    for family, level, threshold, attack, release in [
        (True, 0.080, -11, 12, 137),
        (False, 0.082, -16, 17, 147),
    ]:
        keys = [n for n in tracks if n.startswith("Tom") == family]
        dry = sum(tracks[n] for n in keys)
        wet = norm(comp(norm(dry, level), threshold, 2.5, attack, release), level)
        gain = np.divide(wet, dry, out=np.ones_like(dry), where=np.abs(dry) > 1e-12)
        for n in keys:
            tracks[n] *= gain
    return tracks


def kit(*, kick_only=False, snare_only=False, stems=None):
    s, sr, k, kr = shells()
    # Keep the beater and shell separate so the first low half-cycle
    # doesn't trigger compression on the beater attack.
    click = hp(k, 1250)
    click = norm(comp(norm(eq(click, 3470, 1.4, 4.2), 0.027), -12, 2, 4.6, 58), 0.041)
    body = lp(eq(eq(hp(k, 43), 320, 1.28, -7.4), 69, 3.35, 7.5), 1350)
    body = norm(comp(norm(eq(body, 117, 1.8, 3.5), 0.11), -14, 2.3, 13, 94), 0.21)
    # Saturate the shell independently, leaving the beater clear.
    punch = sg.resample_poly(
        np.tanh(3.7 * sg.resample_poly(body, 3, 1, axis=0)), 1, 3, axis=0
    )
    k = drive(0.77 * body + 0.32 * punch + click, 0.99)
    # Accentuate the downbeats without turning every heel stroke up.
    strength = accents(kick, [0, 0.006, 0.041, 0.098, 0.148], [0, 1, 1, 0.25, 0], 0.004)
    k *= 0.79 + 0.29 * strength[:, None]
    # Carry the low resonance of each hit from the matching room mics.
    k += norm(lp(hp(kr.mean(1, keepdims=True), 42), 125), 0.033)
    kr = norm(comp(norm(hp(kr, 65), 0.1), -17, 3.8, 9, 114), 0.050)
    if kick_only:
        return k + kr
    s = eq(eq(eq(hp(s, 105), 543, 1.6, -1.9), 4100, 0.89, 7.1), 247, 1.3, 5.4)
    # Bring out the upper head's natural ring behind the initial crack.
    ring = lp(hp(s, 475), 1200)
    ring = norm(comp(norm(eq(ring, 880, 4, 4), 0.075), -28, 4, 1.4, 95), 0.012)
    # Parallel compression on the upper frequencies keeps the wires audible.
    wires = hp(s, 1950)
    sustain = norm(comp(norm(wires, 0.06), -24, 5, 1.2, 72), 0.010)
    s = drive(norm(comp(norm(s, 0.056), -15, 2.2, 8.5, 97), 0.126), 1.06)
    # Keep the initial crack in the room. Ease the close mic back on
    # full strokes without pulling down the ghost notes or wire decay.
    hit = accents(snare, [0, 0.006, 0.056, 0.153], [0, 1, 1, 0], 0.006)
    s *= 1 - 0.21 * hit[:, None]
    s += sustain + ring
    sr = eq(hp(sr, 148), 820, 0.85, -3.1)
    sr = norm(comp(norm(sr, 0.095), -21, 4.5, 4, 110), 0.042)
    if snare_only:
        return s + sr
    voices = kit_voices()
    t = sum(x for n, x in voices.items() if n.startswith("Tom"))
    cym = sum(x for n, x in voices.items() if not n.startswith("Tom"))
    shell = k + s + t
    crushed = comp(lp(hp(sr + kr + shell * 0.48, 93), 6400), -32, 10, 5, 125)
    crushed = drive(norm(crushed, 0.113), 0.29)
    shared = room(shell, 0.037, 0.3) - shell + norm(crushed, 0.045)
    if stems is not None:
        stems.update({"Kick": k + kr, "Snare": s + sr, **voices, "Parallel": shared})
    return shell + sr + kr + cym + shared


def export_kit_stems(folder, *, listen=False):
    """Write mix-gain float stems, or peak-matched 24-bit files for solo playback."""
    path = Path(folder)
    path.mkdir(parents=True, exist_ok=True)
    stems = {}
    drums = kit(stems=stems)
    for name, audio in stems.items():
        if listen:
            audio = audio * (0.87 / abs(audio).max())
        sf.write(
            path / (name + ".wav"), audio, R, subtype="PCM_24" if listen else "FLOAT"
        )
    return drums


def guitars(looser=False, *, prefix=None, texture="textureamp", separate=False):
    if prefix is None:
        prefix = "loose-" if looser else ""
    gs = []
    for n, cap, trim in [("left", "UL_Cap", 1.272), ("right", "UR_Cap", 0.371)]:
        y = read(prefix + n + "amp")
        # Parallel fuzz into a lower speaker. Push the quieter string noise
        # harder here and leave the attack on the main mic intelligible.
        dry = read(prefix + n + "di")
        pre = eq(hp(dry, 132), 840, 0.72, 3.5)
        pushed = sg.resample_poly(pre, 4, 1) * 600
        dirt = np.tanh(pushed + 0.18) - np.tanh(0.18)
        dirt = sg.resample_poly(dirt, 1, 4)[: len(dry)]
        bottom = cab(hp(dirt, 92), "LR_Cap" if n == "right" else "LL_Cap")
        # On the lead side blend the off-axis mic on the same speaker.
        # Both impulses peak at sample 32.
        main = cab(y, cap)
        if n == "right":
            main = norm(0.64 * main + 0.36 * cab(y, "UR_Edge"))
        z = hp(main, 84)
        z += norm(lp(hp(bottom, 155), 5080), 0.225)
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
        # Restore a little of the player's pick dynamics lost in the
        # flat portion of the high gain amp response.
        energy = np.sqrt(
            uniform_filter1d(dry.astype(float) ** 2, round(R * 0.044)).clip(0)
        )
        lift = np.interp(
            energy / dry.std(),
            [0, 0.15, 0.52, 1, 1.8, 3.5],
            [0.72, 0.78, 0.93, 1.0, 1.11, 1.19],
        )
        # The pick and the ringing chord have very different treble
        # envelopes before the amp. Use the clean pickup to follow them.
        edge = hp(dry, 1450)
        pick = (
            np.sqrt(uniform_filter1d(edge.astype(float) ** 2, round(R * 0.026)).clip(0))
            / edge.std()
        )
        bite = np.interp(
            pick, [0, 0.3, 0.65, 1.2, 2, 3.3], [-0.18, -0.13, -0.04, 0.05, 0.17, 0.26]
        )
        z += hp(z, 1270) * bite
        gs.append(norm(z * gain * lift))
    g = np.stack(gs, axis=1)
    extra = norm(lp(hp(cab(read(texture), "2xV30"), 180), 4700), 0.129)
    if texture == "timed-texture":
        # A high gain preamp can hold even a dying harmonic at full
        # volume. Let the winding down of the clean pickup shape the tail.
        pickup = read("texturedi")
        pickup = np.pad(pickup[1488:], (0, 1488))
        level = np.sqrt(
            uniform_filter1d(pickup.astype(float) ** 2, round(R * 0.084)).clip(0)
        )
        extra *= np.interp(
            level / pickup.std(),
            [0, 0.04, 0.19, 0.6, 1.4, 2.7],
            [0.35, 0.63, 0.75, 0.88, 1.0, 1.04],
        )
    if separate:
        return (*gs, extra)
    # A quieter room pickup shares some of the far speaker with each side.
    bleed = lp(hp(g[:, ::-1], 180), 5100)
    for tap, gain in [(0.007, 0.057), (0.0135, -0.046), (0.023, 0.035)]:
        lag = round(tap * R)
        g[lag:] += gain * bleed[:-lag]
    g = room(g + extra[:, None], 0.075, 0.32)
    g = eq(eq(g, 148, 1.6, 6.32), 655, 0.87, -2.9)
    g = eq(eq(g, 3320, 2.8, -2.1), 5950, 1.65, -5.9)
    g = eq(eq(g, 1060, 1.42, -0.8), 2220, 1.82, -2.1)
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
            weight / body.std(), [0.12, 0.48, 1.1, 1.7], [-0.18, -0.09, 0.07, 0.225]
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
    import picked

    x = picked.play(instrument("bass/*/Samples"), bass_part, DURATION)
    return bass_amp(x)


def bass_amp(x, exercise=None):
    body = eq(lp(hp(x, 23), 210), 31, 1.8, 5)
    body = norm(comp(norm(eq(body, 105, 1.28, 2.7), 0.13), -15, 2.35, 28, 99))
    # Leave room for the first cycles of the kick. Keep the midrange
    # and the sound of the pick present throughout each hit.
    strike = accents(kick, [0, 0.01, 0.03, 0.066, 0.112], [0, 1, 1, 0.37, 0], 0.004)
    if exercise is not None:
        strike = 0
    low = sg.sosfiltfilt(sg.butter(2, 105, fs=R, output="sos"), body)
    body -= low * 0.18 * strike
    # Blend the harmonics of the low strings under the existing pick channel.
    body = norm(eq(body, 147, 1.06, 8.8))
    weight = sg.resample_poly(
        np.tanh(sg.resample_poly(body, 3, 1) * 1.45 + 0.29) - np.tanh(0.29), 1, 3
    )
    weight = norm(lp(hp(weight, 135), 750))
    # Drive the mids hard, keeping the low end on the separate body path.
    pre = eq(lp(hp(x, 180), 5000), 1160, 1.1, 1)
    grit = sg.resample_poly(
        np.tanh(sg.resample_poly(pre, 3, 1) * 32 + 0.22) - np.tanh(0.22), 1, 3
    )
    grit = norm(eq(lp(hp(grit, 165), 2300), 670, 1, -1.5))
    amplify("grind", "6505mxr", 1, pre, R)
    stack = lp(hp(cab(read("grindamp"), "Eminence"), 200), 2960)
    stack = eq(eq(stack, 2470, 1.1, -3), 880, 1.25, -1.4)
    stack = eq(stack, 1580, 3.7, -5.3)
    # Follow the dry string through the rests so the amp doesn't lift hiss.
    env = np.sqrt(uniform_filter1d(x.astype(float) ** 2, round(R * 0.0625)).clip(0))
    stack = norm(
        stack
        * np.interp(
            env, [0, 0.0015, 0.009, 0.026, 0.1, 0.24], [0, 0.07, 0.39, 0.8, 1, 1.07]
        )
    )
    pick = lp(hp(x, 1840), 6500)
    pick = norm(comp(norm(pick, 0.068), -22, 3.4, 9, 88))
    accent = accents(
        exercise or bass_part,
        [0, 0.024, 0.068, 0.135, 0.2],
        [0, 1, 0.9, 0.23, 0],
        0.009,
    )
    # Let hard accents carry the grind. Pull the saturated mids back
    # on a lighter return without taking weight out of the note.
    import picked

    contact = np.ones_like(x)
    for at, off, _, v, art in picked.performance(exercise or bass_part):
        start = max(0, round((at - 0.005) * R))
        section = contact[start : round((off + 0.003) * R)]
        if not len(section):
            continue
        t = np.arange(len(section)) / R
        strength = np.interp(v, [98, 112, 121, 127], [0.38, 0.65, 0.90, 1.22])
        if art == 25:
            # Let the returning pick die away before the following downbeat.
            profile = [1, 0.83 * strength, 0.68 * strength, 0.41, 0.32]
        elif art in (26, 27):
            profile = [1, 0.68, 0.65, 0.84, 0.89]
        elif art == 34:
            profile = [1, 0.76, 0.64, 0.28, 0.33]
        else:
            profile = [1, strength, strength, 0.79, 0.91]
        section *= np.interp(t, [0, 0.005, 0.048, 0.125, 0.20], profile)
        # Ease out under the release, ahead of the next note.
        section += (1 - section) * np.clip((t - t[-1] + 0.012) / 0.012, 0, 1)
    return norm(
        (body + 0.25 * weight + (0.155 * grit + 0.269 * stack + 0.074 * pick) * contact)
        * (1 + 0.105 * accent)
    )


def rehearsal(guitar, bass, drums):
    # Separate close and room paths. Tap times in milliseconds include
    # the extra distance to each of the two room mics.
    x = guitar + bass[:, None] + drums
    if not np.any(drums) or not np.any(guitar):
        return x
    t = np.arange(len(x)) / R
    voltage = np.sin(2 * np.pi * 60 * t) + 0.48 * np.sin(2 * np.pi * 120 * t + 0.31)
    hiss = np.random.default_rng(37).standard_normal(x.shape).astype("f")
    idle = 0.00032 * voltage[:, None] + 0.00038 * lp(hp(hiss, 900), 8200)
    cabinets = guitar + bass[:, None] + idle
    # Close mic spill and early reflections of the four sources.
    bounce = np.zeros_like(x)
    for source, taps in [
        (cabinets[:, 0], [(4.6, 9.1, 0.86), (10.1, 15.3, 0.51), (19.8, 16.6, -0.32)]),
        (cabinets[:, 1], [(8.2, 5.3, 0.9), (13.7, 9.2, 0.48), (17.1, 22.7, -0.35)]),
        (drums.mean(1), [(7.8, 7.1, 0.62), (11.3, 13.2, -0.43), (23.2, 19.8, 0.36)]),
    ]:
        for left, right, gain in taps:
            for ch, delay in enumerate((left, right)):
                lag = round(delay * 0.001 * R)
                bounce[lag:, ch] += source[:-lag] * gain
    bounce = lp(hp(bounce, 124), 5250)
    # Cabinet pressure excites the two heads. Only the sympathetic sound
    # reaches the return, under the actual drum room microphones.
    for f, q in [(121, 23), (227, 32)]:
        b, a = sg.iirpeak(f, q, fs=R)
        bounce += 0.30 * sg.lfilter(b, a, cabinets, axis=0)
    diffuse = room(bounce, 1, 0.285) - bounce
    distant = norm(bounce + 0.87 * diffuse, 0.094)
    # Leave the room mics open during the trading of stops in bar four.
    send = np.interp(t, [9.6, 10.1, 11.4, 12.26], [0.86, 1.13, 1.21, 0.86])
    return x + send[:, None] * (
        idle + norm(comp(distant, -27, 4.3, 5, 87), 0.16 * x.std())
    )


def balance(g, b, d):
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
            (11.15, 1.07),
            (11.86, 1.03),
            (12.17, 0.83),
            (12.28, 1.04),
            (12.6, 1),
        ]
    )
    b = b + hp(b, 520) * 0.62 * (bass_ride[:, 0] - 1)
    # The left guitar answers alone here. Let its pick rasp come
    # through without turning up the low chord or the bass reply.
    answer = curve(
        [
            (0, 0),
            (9.47, 0),
            (9.69, 0.27),
            (10.32, 0.36),
            (10.72, 0.39),
            (10.8, 0.11),
            (11.3, 0),
            (12.15, 0),
            (12.27, 0.17),
            (12.72, 0),
        ]
    )
    g = g + hp(g, 1450) * answer
    return g * strings * 0.298, b * 0.165 * bass_ride[:, 0], d[: len(g)] * drums


def mix(g, b, d, *, knee=0.98):
    x = rehearsal(*balance(g, b, d))
    x = hp(eq(x, 340, 1.6, -1.4), 33)
    # Round peaks on the stereo preamp while preserving the dry attack.
    x = x * 0.65 + 0.35 * drive(x, 1.08)
    x[:8200] = 0
    x[8200:11100] *= np.linspace(0, 1, 2900)[:, None]
    x[-104000:] *= np.cos(np.linspace(0, np.pi / 2, 104000))[:, None] ** 2
    y = comp(x, -12, 2.2, 16, 96)
    x = drive(0.23 * x + 0.77 * norm(y, x.std()), knee)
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
    from fretboard import texture_strings

    texture_strings()
