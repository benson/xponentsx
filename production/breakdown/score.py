"""Score in sixteenths. Guitar keyswitches 17 sustain, 20/21 mute down/up,
10 pinch harmonic, 28 slide out and 8 pick scrape. Bass uses 24/25.
"""

import math
import random

import mido as m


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

    def save(self, end=21):
        self.cc(end, 1, 0)
        mid = m.MidiFile(type=0, ticks_per_beat=5000)
        track = m.MidiTrack()
        mid.tracks.append(track)
        t0 = 0
        for sec, msg in sorted(self.events, key=lambda e: e[0]):
            t = max(0, round(sec * 10000))
            track.append(msg.copy(time=t - t0))
            t0 = t
        track.append(
            m.MetaMessage("end_of_track", time=max(0, round(end * 10000) - t0))
        )
        mid.save(self.name + ".mid")


rng = random.Random(22007)
vary = rng.uniform
# 4 measures pushing forward, an empty beat, then two slower measures
times = [0.29, 3.256, 6.198, 9.115, 12.08, 15.53, 19.03]


def seconds(pos):
    j = min(int(pos // 16), 5)
    return times[j] + (pos - j * 16) * (times[j + 1] - times[j]) / 16


def groove(pos):
    return seconds(pos) + (0.009 if pos % 4 == 3 else 0.004 if pos % 2 else 0)


parts = [Part(k) for k in ("left", "right", "bass")]
kick = Part("kick")
snare = Part("snare")
metal = Part("metal")
toms = Part("toms")
for drums in [kick, snare, metal, toms]:
    drums.cc(0.005, 42, 16)
    drums.cc(0.005, 45, 76 if drums != kick else 37)
    drums.cc(0.005, 44, 60 if drums != kick else 46)
    drums.cc(0.005, 46, 54)


snare.bend(0.006, 6700)
for j, p in enumerate(parts):
    for n, v in [(7, 100), (25, 106), (48, 80), (22, 89), (30, 40), (46, 38)]:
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
    drums.note(groove(pos) + vary(-0.006, 0.005) + lag, 0.067, note, vel + vary(-4, 4))


def play(pos, k, length, art=17, vel=124, voicing=7, bass=True):
    for j, p in enumerate(parts):
        if j == 2 and not bass:
            continue
        isbass = j == 2
        start = groove(pos) + vary(-0.005, 0.007) + [-0.018, -0.011, -0.005][j]
        duration = seconds(pos + length) - seconds(pos)
        if isbass:
            if pos in (0, 32, 64, 80):
                duration = seconds(pos + 2.4) - seconds(pos)
            if pos in (1.5, 33.5, 65, 81):
                continue
            if pos in (9.5 + 64, 9.5 + 80):
                duration *= 1.2
            if pos == 44:
                duration = seconds(pos + 1.2) - seconds(pos)
        if j == 1 and pos == 86:
            start += 0.011
        if pos in (4 + 16, 4 + 48, 68, 84) and j == 1:
            p.bend(start + 0.024, -1750)
            p.bend(start + 0.092, -370)
            p.bend(start + duration - 0.021, -1620)
        if pos in (24, 56) and j == 1:
            start += 0.008
        switch = art if not isbass else (25 if art in [21, 18] else 24)
        if not isbass and art in (20, 21):
            p.cc(start - 0.04, 22, round(vary(59, 106)))
        p.note(start - 0.034, 0.018, switch)
        key = 35 if isbass and art == 10 else 35 + k
        interval = voicing
        if j == 1 and pos in (40, 42, 44, 92, 94):
            key += 7
            interval = 5

        v = vel + vary(-6, 2)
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


def choke(pos):
    hit(pos, 62, 115)


for i in range(2):
    base = 32 * i
    for n in (0, 16):
        q = base + n
        for j in range(0, 16, 2):
            if q == 48 and j >= 10:
                continue
            hit(
                q + j,
                ([49, 46, 46, 46, 57, 46, 46, 46] if n == 0 else [52] * 8)[j // 2],
                123 if j % 4 == 0 else 94,
            )
        for j in [4, 12]:
            if q == 48 and j == 12:
                continue
            hit(q + j, 38, 124, 0.012)
        if q != 48:
            hit(q + 11.55, 38, 65)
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
            play(q + 2, 0, 1.72, 20)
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
                hit(q + 14, 53, 127)
                play(q + 13.25, 0, 2.72, 8, 109, 0, False)
for q in [64, 80]:
    for j in [0, 4, 8, 12]:
        hit(q + j, 52 if j or q == 80 else 57, 105 if j == 4 else 124)
    hit(q + 8, 38, 125, 0.026)
    for j in (0, 1, 2.5, 4, 6, 7, 9.5, 10.5, 12, 14, 15):
        if q == 80 and j == 7:
            continue
        hit(
            q + j,
            35 if j in [1, 7, 10.5, 15] else 36,
            112 if j in [1, 7, 10.5] else 125,
        )
    play(q, 0, 0.87, 20)
    play(q + 1, 0, 0.88, 21)
    play(q + 2.5, 0, 1.04, 20)
    play(q + 4, 1, 1.7, 17, 126, 6)
    if q == 64:
        play(q + 6, 0, 0.84, 20)
        play(q + 7, 0, 0.89, 21)
    else:
        play(q + 6, 0, 2.96, 17, 125)
    if q == 64:
        play(q + 9.5, 0, 0.73, 20)
        play(q + 10.5, 0, 0.64, 21)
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
hit(96, 36, 126)
hit(96, 41, 120)
play(96, 0, 6.8, 17, 126)
choke(99.5)

tracks = parts + [kick, snare, metal, toms]
