"""Score in sixteenths. Guitar keyswitches 17 sustain, 20/21 mute down/up,
23 downward slide, 10 pinch harmonic, 28 slide out and 8 pick scrape. Bass uses 24/25.
"""

import math
import random

import mido as m

DURATION = 22.8


class Part:
    def __init__(self, name):
        self.name = name
        self.events = []

    def note(self, start, length, n, v=120):
        self.events.extend(
            [
                (start, m.Message("note_on", note=n, velocity=min(127, round(v)))),
                (start + length, m.Message("note_off", note=n, velocity=0)),
            ]
        )

    def cc(self, t, n, v):
        self.events.append((t, m.Message("control_change", control=n, value=v)))

    def bend(self, t, n):
        self.events.append((t, m.Message("pitchwheel", pitch=int(n))))

    def save(self, end=DURATION, name=None):
        self.cc(end, 1, 0)
        # Speed up the string parts before varispeed tuning in the amp chain.
        rate = 11 / 12 if self.name in ("left", "right", "texture", "bass") else 1
        mid = m.MidiFile(type=0, ticks_per_beat=5000)
        track = m.MidiTrack()
        mid.tracks.append(track)
        t0 = 0
        for sec, msg in sorted(self.events, key=lambda e: e[0]):
            t = max(0, round(sec * 10000 * rate))
            track.append(msg.copy(time=t - t0))
            t0 = t
        track.append(
            m.MetaMessage("end_of_track", time=max(0, round(end * 10000) - t0))
        )
        mid.save((name or self.name) + ".mid")


rng = random.Random(22007)
vary = rng.uniform
# Four bars pushing forward, a fill and two slower bars.
times = [0.29, 3.182, 6.034, 8.838, 11.93, 15.49, 19.16]


def seconds(pos):
    j = min(int(pos // 16), 5)
    return times[j] + (pos - j * 16) * (times[j + 1] - times[j]) / 16


def groove(pos):
    pulse = [
        0,
        0.007,
        -0.003,
        0.011,
        0.013,
        0.014,
        0.001,
        0.008,
        -0.006,
        0.004,
        -0.005,
        0.003,
        0.007,
        0.012,
        0.002,
        0.005,
    ]
    return seconds(pos) + pulse[int(pos) % 16]


parts = [Part(k) for k in ("left", "right", "bass")]
bass_part = parts[2]
kick = Part("kick")
snare = Part("snare")
metal = Part("metal")
toms = Part("toms")
for drums in [kick, snare, metal, toms]:
    drums.cc(0.005, 42, 8)
    drums.cc(0.005, 45, 29 if drums != kick else 20)
    drums.cc(0.005, 44, 60 if drums != kick else 46)
    drums.cc(0.005, 46, 0)


snare.bend(0.006, -4780)
for j, p in enumerate(parts):
    if j == 1:
        p.cc(0.005, 23, 96)
    for n, v in [(7, 100), (25, 92), (48, 80), (22, 89), (30, 61), (46, 77)]:
        p.cc(0.005, n, v)
    p.bend(0.01, -1910 + j * 100)


def hit(pos, note, vel=120, lag=0):
    drums = (
        kick
        if note in (35, 36)
        else snare
        if note == 38
        else toms
        if note in [41, 45, 47, 48]
        else metal
    )
    drums.note(groove(pos) + vary(-0.006, 0.005) + lag, 0.14, note, vel + vary(-6, 4))


def play(pos, k, length, art=17, vel=124, voicing=7, bass=True):
    for j, p in enumerate(parts):
        if j == 2 and not bass:
            continue
        isbass = j == 2
        start = groove(pos) + vary(-0.004, 0.006) + [-0.021, -0.014, 0.001][j]
        duration = seconds(pos + length) - seconds(pos)
        if art in (17, 18):
            duration += 0.042 if j == 1 else 0.024
        if art in (20, 21):
            duration += 0.012 if j == 0 else 0.036
        if isbass:
            if pos in (5, 37, 14, 46, 22, 54, 70):
                duration = seconds(pos + (2.91 if pos in (5, 37) else 1.97)) - seconds(
                    pos
                )
            if pos in (6, 7, 38, 39, 15, 47, 23, 55, 71):
                continue
            if pos in (0, 32, 64, 80):
                duration = seconds(pos + 2.69 if pos < 64 else pos + 2.42) - seconds(
                    pos
                )
            if pos in (1.5, 33.5, 65, 81):
                continue
            if pos in (9.5 + 64, 9.5 + 80):
                duration *= 1.2
        if j == 1 and pos == 86:
            start += 0.011
        if pos in (4 + 16, 4 + 48, 68, 84) and j == 1:
            p.bend(start + 0.024, -1750)
            p.bend(start + 0.092, -370)
            p.bend(start + duration - 0.021, -1620)
        if pos in (24, 56) and j == 1:
            start += 0.008
        if not isbass and pos in (12, 44, 78):
            p.cc(start - 0.037, 26, 8)
        if not isbass and art in (20, 21, 17) and pos not in (20, 52, 68, 84):
            tuning = [-1900, -1590][j] + vary(-155, 155)
            p.bend(start - 0.002, tuning + vary(105, 420))
            p.bend(start + 0.039, tuning + 110)
            p.bend(start + 0.096, tuning)
        switch = art if not isbass else (25 if art in [21, 18] else 24)
        if j == 0 and pos in (12, 44, 78):
            switch = 23
            start -= 0.018
        if not isbass and art in (20, 21):
            p.cc(start - 0.04, 22, round(vary(79, 124)))
        p.note(start - 0.034, 0.018, switch)
        key = 35 if isbass and art == 10 else 35 + k
        interval = voicing
        if j == 1 and pos == 27:
            key += 12
        if j == 1 and pos in (40, 42, 44, 92, 94):
            key += 7
            interval = 5

        v = vel + vary(-8, 3) - (6 if art == 21 else 0)
        p.note(start, duration * vary(0.96, 1.038), key, v)
        if (
            not isbass
            and interval
            and (
                art in (17, 18)
                or (art == 20 and (pos % 4 == 0 or (j == 0 and pos % 2 == 0)))
            )
        ):
            p.note(start + vary(0.002, 0.007), duration * 0.98, key + interval, v - 4)
            if art in (17, 18) and interval == 7:
                p.note(start + vary(0.006, 0.011), duration * 0.967, key + 12, v - 7)
        if not isbass and art == 10:
            for step in range(31):
                p.bend(
                    start + step * duration / 31,
                    -1750 + 1800 * math.sin(step * 0.61) * min(1, step / 8),
                )
            p.bend(start + duration, -1750)


for i in range(2):
    base = 32 * i
    for n in (0, 16):
        q = base + n
        for j in range(0, 16, 2):
            if q == 48 and j >= 10:
                continue
            hit(
                q + j,
                {
                    0: [49, 46, 46, 46, 57, 46, 46, 46],
                    16: [52, 46, 52, 46, 49, 46, 46, 46],
                    32: [57, 51, 53, 51, 49, 51, 57, 51],
                    48: [52, 46, 52, 46, 57],
                }[q][j // 2],
                119 if j % 4 == 0 else 88,
            )
        for j in [4, 12]:
            if q == 48 and j == 12:
                continue
            hit(q + j, 38, 124, 0.015)
        if q == 0:
            hit(11.1, 38, 65)
            hit(13, 38, 54)
        if q == 16:
            hit(19, 38, 56)
            hit(27.12, 38, 79)
        if q == 32:
            hit(42.96, 38, 68)
            hit(45.25, 38, 61)
        if n == 0:
            for j in (0, 1.5, 3, 5, 6, 7, 8, 10, 11, 14, 15):
                hit(
                    q + j,
                    35 if j in [1.5, 6, 11, 15] else 36,
                    121 if j % 2 == 0 else 111,
                )
            play(q, 0, 1.15, 20)
            play(q + 1.5, 0, 1, 20)
            play(q + 3, 1, 1.82)
            play(q + 5, 0, 0.87, 20)
            play(q + 6, 0, 0.9, 21)
            play(q + 7, 0, 0.91, 20)
            play(q + 8, 4, 1.8)
            play(q + 10, 3, 1.79)
            play(q + 12, 1, 1.8)
            play(q + 14, 0, 0.96, 20)
            play(q + 15, 0, 0.9, 21)
        else:
            for j in (0, 1, 2, 4, 6, 7, 8, 9.5, 11, 13, 14, 15):
                if q == 48 and j > 10:
                    continue
                hit(
                    q + j,
                    35 if j in [1, 7, 9.5, 14] else 36,
                    122 if j % 2 == 0 else 113,
                )
            play(q, 0, 0.91, 20)
            play(q + 1, 0, 0.94, 21)
            play(q + 2, 0, 1.92, 17)
            play(q + 4, 1, 1.75, 17, 126, 6)
            play(q + 6, 0, 0.9, 20)
            play(q + 7, 0, 0.9, 21)
            play(q + 8, 0, 1.15, 20)
            play(q + 9.5, 0, 1.03, 20)
            if q == 16:
                play(q + 11, 3, 2.8, 10, 123, 0)
                play(q + 14, 6, 1.85, 28, 120, 0)
            else:
                for j, drum_note, v in [
                    (11, 38, 117),
                    (11.5, 38, 92),
                    (12, 48, 117),
                    (12.5, 47, 114),
                    (13, 45, 124),
                    (13.5, 41, 126),
                ]:
                    hit(q + j, drum_note, v)
                hit(q + 14.18, 53, 125)
                play(q + 12.71, 0, 2.19, 8, 109, 0, False)
for q in [64, 80]:
    for j in [0, 4, 8, 12]:
        hit(
            q + j,
            [57, 49, 52, 57, 49, 52, 57, 52][(q + j - 64) // 4],
            106 if j == 4 else 123,
        )
        if j == 0:
            hit(q + j + 0.03, 52, 115)
        if j == 8:
            hit(q + j + 2, 46, 71)
    hit(q + 8, 38, 124, 0.012)
    for j in (0, 1, 2.5, 4, 6, 7, 9.5, 10.5, 12, 14, 15):
        if (q == 64 and j == 15) or (q == 80 and j in (7, 10.5)):
            continue
        hit(
            q + j,
            35 if j in [1, 7, 10.5, 15] else 36,
            112 if j in [1, 7, 10.5] else 125,
        )
    play(q, 0, 0.87, 20)
    play(q + 1, 0, 0.88, 21)
    play(q + 2.5, 0, 1.41, 20)
    play(q + 4, 1, 1.96, 17, 126, 6)
    if q == 64:
        play(q + 6, 0, 0.93, 20)
        play(q + 7, 0, 1.26, 21)
    else:
        play(q + 6, 0, 2.96, 17, 125)
    if q == 64:
        play(q + 9.5, 0, 0.96, 20)
        play(q + 10.5, 0, 1.19, 21)
    else:
        play(q + 9.5, 0, 1.85, 17, 125, 6)
    if q == 64:
        play(q + 12, 3, 1.82)
        play(q + 14, 1, 1.85)
    else:
        play(q + 12, 3, 1.26)
        play(q + 14, 1, 0.85, 20)
        play(q + 15, 1, 0.79, 21)
    if q == 80:
        hit(q + 3.4, 38, 52)
        hit(q + 11, 45, 95)
        hit(q + 14, 38, 119)
        hit(q + 15, 38, 125)
hit(96, 49, 126)
hit(96.04, 57, 120)
hit(96, 36, 126)
hit(96, 41, 120)
play(96, 0, 14.6, 17, 126)
for j, p in enumerate(parts):
    for i in range(80):
        p.bend(
            seconds(97) + i * 0.032,
            -1870 + 100 * j + math.sin(i * 0.21 + j) * 80 - i * 3,
        )


# Each bass release cuts all active bass voices, including a newly picked note.
# The guitars can overlap different pitches, but must release repeated notes.
for p in parts:
    next_on = {}
    for i in range(len(p.events) - 2, -1, -1):
        t, msg = p.events[i]
        if msg.type != "note_on" or msg.note < 30:
            continue
        off, release = p.events[i + 1]
        voice = 0 if p is bass_part else msg.note
        if voice in next_on:
            p.events[i + 1] = (min(off, next_on[voice] - 0.008), release)
        next_on[voice] = t


ambient = Part("ambient")
for cc, value in [(42, 0), (43, 0), (44, 0), (45, 76), (46, 0)]:
    ambient.cc(0.005, cc, value)
for track in [kick, snare, toms, metal]:
    ambient.events.extend(
        (t, msg) for t, msg in track.events if msg.type in ("note_on", "note_off")
    )

overdub = Part("texture")
overdub.cc(0.01, 25, 94)
overdub.cc(0.01, 30, 40)
overdub.cc(0.01, 46, 65)


# A third take lets open chords ring across the two palm-muted parts.
def wash(at, end, art, keys, velocity):
    start = seconds(at) + 0.006
    overdub.note(start - 0.037, 0.012, art)
    overdub.bend(start - 0.01, -1720)
    for j, key in enumerate(keys):
        overdub.note(start + j * 0.005, seconds(end) - start, key, velocity - 4 * j)
    if art in (17, 10):
        for i in range(1, 46):
            overdub.bend(
                start + (seconds(end) - start) * i / 46,
                -1790 + i * 9 + math.sin(i * 0.41) * i * 8,
            )


wash(0, 2.71, 17, [35, 42], 121)
wash(3, 4.87, 17, [36, 43], 119)
wash(8, 10, 17, [46, 51], 115)
wash(10, 12, 17, [45, 50], 114)
wash(12, 13.94, 17, [43, 48], 123)
wash(16, 19.83, 17, [35, 42], 121)
wash(20, 21.9, 17, [36, 42], 121)
wash(24, 27, 17, [35, 42], 121)
wash(27, 30, 17, [38, 45], 120)
wash(30, 31.55, 28, [42], 124)
wash(32, 34.74, 17, [35, 42], 124)
wash(35, 36.8, 17, [36, 43], 119)
wash(40, 44, 10, [51], 121)
wash(44, 45.87, 17, [43, 48], 122)
wash(48, 51.95, 17, [35, 42], 121)
wash(52, 53.96, 17, [36, 42], 121)
wash(56, 58.7, 17, [35, 42], 121)
wash(60, 62, 28, [47], 121)
for q in [64, 80]:
    wash(q, q + 3.86, 17, [35, 42], 125)
    wash(q + 4, q + 5.91, 17, [36, 42], 124)
    wash(q + 6, q + 8.24 if q == 64 else q + 9.22, 17, [35, 42], 123)
    wash(q + 9.5, q + 11.85, 17, [35, 42 if q == 64 else 41], 121)
    wash(q + 12, q + 13.92, 17, [38, 45], 120)
    wash(q + 14, q + 15.81, 17, [36, 43], 120)
wash(96, 110.9, 17, [35, 42, 47], 124)

tracks = parts + [kick, snare, metal, toms, ambient, overdub]
