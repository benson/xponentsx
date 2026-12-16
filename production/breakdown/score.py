"""Score in sixteenths. Guitar keyswitches 17 sustain, 20/21 mute down/up,
23 downward slide, 10 pinch harmonic, 28 slide out and 8 pick scrape. Bass uses 24/25.
"""

import math
import random

import mido as m

DURATION = 21.9


class Part:
    def __init__(self, name):
        self.name = name
        self.events = []
        self.strokes = []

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
# Six bars at 80 BPM. The snare goes to half-time in bar five.
times = [0.29 + 3 * i for i in range(7)]


def seconds(pos):
    j = min(int(pos // 16), 5)
    return times[j] + (pos - j * 16) * (times[j + 1] - times[j]) / 16


# Each quarter has a small shared push or pull, in ms. Bar lines stay put.
pocket = [
    0,
    6,
    -3,
    5,
    0,
    9,
    3,
    -4,
    0,
    4,
    -6,
    3,
    0,
    5,
    -2,
    -8,
    0,
    8,
    10,
    4,
    0,
    5,
    12,
    -4,
    0,
]


def groove(pos):
    beat, frac = divmod(pos, 4)
    i = min(23, int(beat))
    return seconds(pos) + (pocket[i] + (pocket[i + 1] - pocket[i]) * frac / 4) / 1000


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
    drums.note(groove(pos) + vary(-0.006, 0.005) + lag, 0.075, note, vel + vary(-6, 4))


# Right foot accents and quieter left-foot answers. Leave space under the
# backbeat, then put the feet in unison with the strings on the breakdown.
# fmt: off
feet = [
    [(0,125),(2,104),(5,93),(6,116),(8,125),(10,97),(14,111),(15,85)],
    [(0,126),(1,84),(2,107),(6,115),(7,98),(8,120),(10,96),(14,117)],
    [(0,124),(2,92),(5,112),(7,88),(8,124),(10,109),(12,119),(14,114),(15,97)],
    [(0,126),(1,96),(2,108),(5,96),(6,108),(8,123),(10,111)],
    [(0,126),(1,96),(2,117),(4,123),(6,119),(7,91),(10,116),(11,97),(12,125),(14,108)],
    [(0,126),(1,93),(2,120),(4,113),(6,126),(10,107),(12,120),(14,118),(15,100)],
]
for bar, pattern in enumerate(feet):
    for step, strength in pattern:
        left = step%2 if (bar,step) not in ((4,7),(2,15)) else 0
        hit(16*bar+step,35 if left else 36,strength)

# Stickings at eighth-note intervals. Swap hats for ride on the repeat.
cymbals = [
    [(49,125),(46,83),(46,117),(42,91),(46,126),(46,73),(57,118),(46,83)],
    [(57,125),(46,85),(46,119),(42,71),(49,124),(46,102),(46,120),(42,93)],
    [(57,127),(51,73),(53,112),(51,86),(53,114),(51,81),(53,118),(51,77)],
    [(57,123),(51,86),(53,121),(51,74),(52,119)],
    [(57,126),None,(46,110),None,(52,126),(46,94),(52,121)],
    [(49,126),None,(46,118),None,(49,125),None,(57,113)],
]
for bar, pattern in enumerate(cymbals):
    for eighth, strike in enumerate(pattern):
        if strike:
            hit(bar*16+eighth*2,*strike)
for pos, strength, lag in [
    (4,122,8),(12,118,11),(20,125,6),(28,114,10),
    (36,120,9),(44,125,6),(52,126,8),(72,126,12),(88,124,10)
]:
    hit(pos,38,strength,lag/1000)
for pos, strength in [(10.93,64),(13,52),(19,54),(26.97,71),(43,63),(45,49),(85,54)]:
    hit(pos,38,strength)

# Ease off on return strokes, especially the pickups into the next bar.
light = {
    2:16, 5:14, 6:6, 7:20, 10:9, 14:5, 15:19, 17:18, 18:6, 23:16,
    26:13, 34:23, 37:11, 38:18, 39:9, 42:9, 47:14, 49:19, 50:4,
    54:6, 55:14, 58:12, 65:11, 66:6, 71:18, 75:11, 78:4, 81:15, 90:7, 95:8,
}

# fmt: on


def play(pos, k, beats, attack=17, vel=124, voicing=7, bass=True):
    for j, p in enumerate(parts):
        if j == 2 and not bass:
            continue
        length, art = beats, attack
        isbass = j == 2
        start = groove(pos) + vary(-0.005, 0.005)
        # One player holds the root under the other player’s squeal.
        if j == 0 and pos == 28:
            art = 17
        if isbass:
            start += 0.003 if pos % 4 == 0 else -0.002
        else:
            # The left leads the pickup, the right pushes the return riff.
            lead = (-5, 4, 7, -4, 6, -4, 0)[int(pos // 16)]
            start += (lead if j == 0 else -lead) / 1000
            if art == 21:
                start += 0.003
            if j == 1 and pos in (6, 7, 26, 49, 75):
                continue
            if j == 1 and pos in (5, 24, 48, 74):
                length = {5: 2.94, 24: 3.92, 48: 1.92, 74: 1.93}[pos]
                art = 17 if pos in (5, 24) else 20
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
                duration = seconds(pos + 3.92 if pos < 64 else pos + 1.98) - seconds(
                    pos
                )
            if pos in (2, 34, 65, 81):
                continue
            if pos in (10 + 64, 10 + 80):
                duration *= 1.2
        if not isbass:
            p.strokes.append((pos, duration, len(p.events)))
        if pos in (4 + 16, 4 + 48, 68, 84) and j == 1:
            p.bend(start + 0.024, -1750)
            for step in range(1, 6):
                p.bend(start + 0.024 + step * 0.0136, -1750 + 276 * step)
            for step in range(1, 8):
                p.bend(start + 0.13 + (duration - 0.17) * step / 7, -370 - 180 * step)
        if pos in (24, 56) and j == 1:
            start += 0.008
        if j == 0 and pos in (12, 44, 78):
            start -= 0.009
            p.cc(start - 0.037, 26, 8)
        if not isbass and art in (20, 21, 17) and pos not in (20, 52, 68, 84):
            tuning = [-1900, -1590][j] + vary(-155, 155)
            p.bend(start - 0.002, tuning + vary(105, 420))
            p.bend(start + 0.039, tuning + 110)
            p.bend(start + 0.096, tuning)
        switch = art if not isbass else (25 if art in [21, 18] else 24)
        if j == 0 and pos in (12, 44, 78):
            switch = 23
        if isbass and pos == 30:
            for n in range(13):
                p.bend(start + 0.16 + n * 0.015, -1710 - 42 * n * n)
            p.bend(seconds(32) - 0.006, -1710)
        if not isbass and art in (20, 21):
            p.cc(start - 0.04, 22, round(vary(79, 124)))
        p.note(start - 0.034, 0.018, switch)
        key = 35 if pos == 28 and j != 1 else 35 + k
        interval = voicing
        if j == 1 and pos in (40, 42, 44, 92):
            key += 7
            interval = 5

        v = vel + vary(-6, 3) - (5 if art == 21 else 0) - light.get(pos, 0)
        if j == 1 and pos in (5, 24, 48, 74):
            v = 122
        if isbass and pos in (5, 14, 22, 37, 46, 54, 70):
            v = 117
        if isbass:
            v -= {
                10: 9,
                17: 11,
                26: 16,
                42: 11,
                49: 7,
                58: 9,
                75: 10,
                82: 7,
                95: 6,
            }.get(pos, 0)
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
        if n == 0:
            play(q, 0, 1.84, 20)
            play(q + 2, 0, 1.8, 20)
            play(q + 4, 1, 0.91)
            play(q + 5, 0, 0.87, 20)
            play(q + 6, 0, 0.9, 21)
            play(q + 7, 0, 0.91, 20)
            play(q + 8, 4, 1.8)
            play(q + 10, 3, 1.79)
            play(q + 12, 1, 1.8)
            play(q + 14, 0, 0.96, 20)
            play(q + 15, 0, 0.9, 21)
        else:
            play(q, 0, 0.91, 20)
            play(q + 1, 0, 0.94, 21)
            play(q + 2, 0, 1.92, 17)
            play(q + 4, 1, 1.75, 17, 126, 6)
            play(q + 6, 0, 0.9, 20)
            play(q + 7, 0, 0.9, 21)
            play(q + 8, 0, 1.83, 20)
            play(q + 10, 0, 0.86 if q == 48 else 1.88, 20)
            if q == 16:
                play(q + 12, 3, 1.94, 10, 123, 0)
                play(q + 14, 6, 1.85, 28, 120, 0)
            else:
                for j, drum_note, v in [
                    (11, 38, 121),
                    (11.5, 38, 80),
                    (12, 48, 117),
                    (12.5, 38, 101),
                    (13, 45, 124),
                    (13.67, 41, 126),
                ]:
                    hit(q + j, drum_note, v)
                hit(q + 14, 53, 125)
                play(q + 12.71, 0, 2.19, 8, 109, 0, False)
for q in [64, 80]:
    play(q, 0, 0.87, 20)
    play(q + 1, 0, 0.88, 21)
    play(q + 2, 0, 1.81, 20)
    play(q + 4, 1, 1.96, 17, 126, 6)
    if q == 64:
        play(q + 6, 0, 0.93, 20)
        play(q + 7, 0, 1.26, 21)
    else:
        play(q + 6, 0, 3.9, 17, 125)
    if q == 64:
        play(q + 10, 0, 0.96, 20)
        play(q + 11, 0, 1.19, 21)
    else:
        play(q + 10, 0, 1.85, 17, 125, 6)
    if q == 64:
        play(q + 12, 3, 1.82)
        play(q + 14, 1, 1.85)
    else:
        play(q + 12, 3, 1.26)
        play(q + 14, 1, 0.85, 20)
        play(q + 15, 1, 0.79, 21)
    if q == 80:
        hit(q + 3, 38, 46)
        hit(q + 12, 45, 95)
        hit(q + 14, 38, 122)
        hit(q + 15, 41, 124)
hit(96, 49, 126)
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


# The hats close between backbeats. Short doubles answer the muted guitar.
for step, note, strength in [
    (3, 46, 64),
    (7, 42, 72),
    (15, 46, 76),
    (25, 35, 92),
    (29, 38, 65),
    (30, 45, 111),
    (30.5, 47, 105),
    (31, 41, 119),
    (35, 51, 62),
    (39, 51, 78),
    (45.5, 38, 68),
    (46.5, 35, 86),
    (47.5, 35, 100),
    (51, 35, 88),
    (55, 51, 79),
    (57, 38, 61),
    (58.5, 35, 98),
    (61.33, 47, 104),
    (62.05, 36, 121),
    (64.04, 49, 110),
    (66, 46, 85),
    (69, 46, 76),
    (70.5, 35, 92),
    (71.5, 35, 112),
    (77, 38, 60),
    (78, 46, 101),
    (79, 42, 83),
    (82, 46, 86),
    (86, 52, 117),
    (87, 38, 74),
    (90, 48, 97),
    (91, 45, 104),
    (92.5, 35, 95),
    (93, 36, 107),
    (93.5, 35, 92),
    (93, 38, 98),
    (94.5, 38, 90),
]:
    hit(step, note, strength)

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


wash(0, 3.87, 17, [35, 42], 121)
wash(4, 4.87, 17, [36, 43], 119)
wash(8, 10, 17, [46, 51], 115)
wash(10, 12, 17, [45, 50], 114)
wash(12, 13.94, 17, [43, 48], 123)
wash(16, 19.83, 17, [35, 42], 121)
wash(20, 21.9, 17, [36, 42], 121)
wash(24, 28, 17, [35, 42], 121)
wash(28, 30, 17, [35, 42], 120)
wash(30, 31.55, 28, [42], 124)
wash(32, 35.87, 17, [35, 42], 124)
wash(36, 36.8, 17, [36, 43], 119)
wash(40, 44, 10, [51], 121)
wash(44, 45.87, 17, [43, 48], 122)
wash(48, 51.95, 17, [35, 42], 121)
wash(52, 53.96, 17, [36, 42], 121)
wash(56, 58.7, 17, [35, 42], 121)

for q in [64, 80]:
    wash(q, q + 3.86, 17, [35, 42], 125)
    wash(q + 4, q + 5.91, 17, [36, 42], 124)
    wash(q + 6, q + 7.74 if q == 64 else q + 9.9, 17, [35, 42], 123)
    wash(q + 10, q + 11.85, 17, [35, 42 if q == 64 else 41], 121)
    wash(q + 12, q + 13.92, 17, [38, 45], 120)
    wash(q + 14, q + 15.81, 17, [36, 43], 120)
wash(96, 110.9, 17, [35, 42, 47], 124)

tracks = parts + [kick, snare, metal, toms, ambient, overdub]
