# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["numpy==2.4.6", "scipy==1.17.1", "mido==1.3.3", "pedalboard==0.9.26", "soundfile==0.14.0"]
# ///
"""Short isolated exercises and part prints. Run after timing.py."""

from pathlib import Path

import numpy as np
import soundfile as sf

import picked
import render as r
import score as sc
from fretboard import OPEN, process_strings
from palm import recording
from timing import R, power_chord, slide


def write(path, x):
    if not np.isfinite(x).all() or np.max(abs(x)) < 1e-6:
        raise ValueError(f"Invalid voice {path}")
    sf.write(path, x * (0.85 / np.max(abs(x))), R, subtype="PCM_24")


def exercise(j, folder):
    # One bar per string. The same phrase exposes the pitch, pick,
    # response to a second attack, fret change and release.
    bus = np.zeros((18 * R, 6), dtype="f")
    for k, opened in enumerate(OPEN[j]):
        deck = {}
        for pos, at, fret, length, v in [
            (2, 0.09, 0, 0.69, 125),
            (3, 0.84, 2, 0.31, 116),
            (4, 1.215, 2, 0.30, 105),
            (5, 1.59, 3, 0.69, 124),
            (6, 2.34, 0, 0.46, 119),
        ]:
            time = np.arange(-1920, round((length + 0.158) * R)) / R
            piece = power_chord(
                j, pos, [(0, opened + fret, v)], time, deck, length, True, lanes=[k]
            )[:, 0]
            if pos in (3, 4):
                art = "Mute_Down" if pos == 3 else "Mute_Up"
                raw, attack = recording(art, opened + fret, 1 + (k + j + pos) % 3, j)
                rate = 11 / 12 * 2 ** ((-0.47 + 0.06 * j) / 12)
                muted = np.interp(
                    attack + time * R * rate, np.arange(len(raw)), raw, left=0, right=0
                )
                piece = 0.20 * piece + 0.18 * muted * np.exp(
                    -np.maximum(time - 0.073, 0) * (7 if pos == 3 else 11)
                )
            if pos == 5:
                gliss = slide(j, [(0, opened + fret, v)], time - 0.49)[:, 0]
                piece += (gliss - piece) * np.interp(
                    time, [0.35, 0.45, 0.54], [0, 0.45, 1]
                )
            piece *= np.clip((time + 0.04) / 0.031, 0, 1) * np.clip(
                (length + 0.158 - time) / 0.04, 0, 1
            )
            start = round((3 * k + at) * R) - 1920
            bus[start : start + len(time), k] += piece
    role = ("rhythm", "lead")[j]
    dry = r.hp(process_strings(bus, j).sum(axis=1), 64)
    name = "timed-test-" + role
    r.amplify(name, ("6505mxr", "5150")[j], j, dry, R)
    sound = r.hp(r.cab(r.read(name + "amp"), ("UL_Cap", "UR_Cap")[j]), 84)
    sound = r.eq(sound, 305, 1.12, -6.3)
    for k in range(6):
        clip = sound[k * 3 * R : (k + 1) * 3 * R].copy()
        clip[:960] *= np.linspace(0, 1, 960)
        clip[-1440:] *= np.linspace(1, 0, 1440)
        write(folder / f"{role}-{6 - k}.wav", clip)


def drum_reel():
    """Two seconds per solo voice in kit order."""
    voices = [
        ("Kick", sc.kick, 36),
        ("Snare", sc.snare, 38),
        ("Tom1", sc.toms, 48),
        ("Tom2", sc.toms, 47),
        ("Tom3", sc.toms, 45),
        ("Tom4", sc.toms, 41),
        ("HihatClosed", sc.metal, 42),
        ("HihatOpen", sc.metal, 46),
        ("RideR", sc.metal, 51),
        ("RideRBell", sc.metal, 53),
        ("CrashL", sc.metal, 49),
        ("CrashR", sc.metal, 57),
        ("China", sc.metal, 52),
    ]
    reel = []
    for name, part, note in voices:
        x = r.read("drums/" + name)
        t = min(t for t, m in part.events if m.type == "note_on" and m.note == note)
        i = round((t - 0.06) * R)
        z = x[i : i + 2 * R].copy()
        z[-12000:] *= np.linspace(1, 0, 12000)[:, None]
        reel.append(z * 0.62 / abs(z).max())
    sf.write("drums-test.wav", np.concatenate(reel), R, subtype="PCM_24")


def parts(folder):
    for name, signals in zip(
        ["rhythm", "lead", "overdub"],
        r.guitars(prefix="timed-", texture="timed-texture", separate=True),
    ):
        write(folder / f"{name}.wav", signals)
    for player, name in [("right", "lead"), ("left", "rhythm"), ("texture", "overdub")]:
        bus = r.read(player + "-strings")
        if player == "texture":
            bus = np.pad(bus[1488:], ((0, 1488), (0, 0)))
        for k, x in enumerate(bus.T):
            if np.any(x):
                write(folder / f"{name}-{6 - k}.wav", x)
    write(
        folder / "bass-low.wav",
        picked.play(r.instrument("bass/*/Samples"), r.bass_part, r.DURATION),
    )


if __name__ == "__main__":
    folder = Path("exercises")
    folder.mkdir(exist_ok=True)
    for j in (1, 0):
        exercise(j, folder)
    picked.auditions(folder, r.instrument("bass/*/Samples"), r.bass_amp, r.DURATION)
    folder = Path("parts")
    folder.mkdir(exist_ok=True)
    parts(folder)
    drum_reel()
