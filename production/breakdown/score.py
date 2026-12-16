"""Score in sixteenths. Guitar keyswitches 17 sustain, 20/21 mute down/up,
23 downward slide, 10 pinch harmonic, 28 slide out. Bass uses 24/25 for picking,
26/27 for hammer-on and pull-off, and 34 for a slide out.
"""

import math
import random

import mido as m

END = 128
DURATION = 31.35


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
# The original 149 drum hits each took two draws before the string parts.
# Keep the players independent when moving or adding drum hits.
for _ in range(298):
    rng.random()
vary = rng.uniform
drum_vary = random.Random(4053).uniform

# Quarter notes stay at 80 bpm. Move the whole group through pickups and
# let the beat settle back when the snare moves to beat three.
times = [0.29 + 3 * i for i in range(9)]
pocket = (
    0,
    8,
    3,
    9,
    0,
    9,
    12,
    1,
    -6,
    4,
    -4,
    1,
    -9,
    4,
    10,
    6,
    0,
    13,
    19,
    7,
    0,
    11,
    22,
    12,
    0,
    9,
    13,
    4,
    -6,
    5,
    17,
    8,
    0,
)


def seconds(pos):
    return times[0] + pos * 0.1875


def groove(pos):
    i, frac = divmod(pos, 4)
    if i >= len(pocket) - 1:
        return seconds(pos)
    return (
        seconds(pos)
        + (pocket[int(i)] * (1 - frac / 4) + pocket[int(i) + 1] * frac / 4) / 1000
    )


parts = [Part(k) for k in ("left", "right", "bass")]
bass_part = parts[2]
kick = Part("kick")
snare = Part("snare")
metal = Part("metal")
toms = Part("toms")
ghost = Part("ghost")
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
        else ghost
        if note == 38 and vel < 85
        else snare
        if note == 38
        else toms
        if note in [41, 45, 47, 48]
        else metal
    )
    drums.note(
        groove(pos) + drum_vary(-0.0025, 0.0025) + lag / 1000,
        0.062,
        note,
        vel + drum_vary(-2, 2),
    )


# fmt: off
# Step, pedal (35 left, 36 right), strength and offset in ms.
# The left foot moves closer to the landing in bars two, six and seven.
feet = [
    [(0,36,126,0),(2,36,105,6),(6,36,118,3),(7,35,98,11),(8,36,126,-3),(11,36,102,6),(14,36,117,0)],
    [(0,36,125,0),(3,36,100,0),(6,36,115,0),(8,36,121,0),(10,36,96,6),(14,36,105,6),(15.5,35,109,-9)],
    [(0,36,127,-1),(2,36,117,0),(5,35,110,-7),(6,36,116,-1),(8,36,125,0),(14,36,120,5),(15,35,93,14)],
    [(0,36,126,0),(1,35,113,-10),(2,36,110,-4),(6,36,118,-7),(7,35,108,3),(8,36,126,-4),(14,36,100,9),(15,35,112,2)],
    [(0,36,127,-4),(1,35,103,8),(2,36,115,1),(4,36,123,0),(6,36,118,0),(10,36,123,0),(12,36,115,6),(14,36,105,0)],
    [(0,36,127,0),(5.5,35,105,-5),(6,36,126,-2),(10,36,118,-4),(11,35,116,-10),(12,36,123,3)],
    [(0,36,127,-2),(1,35,111,13),(2,36,109,5),(6,36,125,-6),(7,35,107,-13),(10,36,127,0),(12,36,117,7),(13.5,35,108,-9),(14,36,126,-1)],
    [(0,36,126,0),(2,36,107,6),(4,36,125,0),(6,36,115,0),(12,36,121,0),(13,35,108,-9),(15,35,112,6)],
]
for bar, pattern in enumerate(feet):
    for step, note, strength, offset in pattern:
        hit(16*bar + step, note, strength, offset)

# The hats open through the first answer. Stay on the same ride during
# the repeat, then play the edge of the china across the halftime bars.
cymbals=[
 [(0,49,125,-4),(2,46,89,9),(4,46,116,3),(6,46,90,-5),
  (8,57,121,1),(10,46,99,11),(12,46,120,5),(14,42,96,-9)],
 [(0,49,122,-8),(2,46,91,3),(4,46,119,6),(6,46,87,1),
  (8,46,114,-3),(10,46,92,10),(12,57,119,2)],
 [(0,57,125,3),(2,51,90,10),(4,53,117,1),(6,51,88,-4),
  (8,51,111,-6),(10,51,83,9),(12,53,124,-1),(14,51,84,-6)],
 [(0,49,125,-6),(4,46,116,8),(6,42,81,-7),(8,52,126,1)],
 [(0,57,126,1),(4,52,108,9),(6,52,98,-4),(8,52,125,6),(12,52,112,-3)],
 [(0,52,118,-5),(4,52,103,7),(8,52,124,10),(12,49,123,0)],
 [(0,57,127,2),(4,52,114,5),(8,52,126,3),(10,52,96,11),(12,52,109,-7)],
 [(0,52,125,-6),(4,52,113,5),(6,49,125,-2)],
]
for bar,pattern in enumerate(cymbals):
    for step,n,v,lag in pattern:
        hit(bar*16+step,n,v,lag)

for pos,strength,lag in [
 (4,125,8),(12,113,15),(20,126,8),(28,117,-3),(36,116,10),(44,127,2),
 (52,118,10),(72,127,14),(88,119,11),(104,127,7),(120,127,9)]:
    hit(pos,38,strength,lag)
for pos,v,lag in [(11,54,11),(21,44,-13),(27,66,-8),(35,57,10),
                  (39,50,-6),(45,54,-9),(87.5,66,15),(119.89,86,4)]:
    hit(pos,38,v,lag)

# Alternate hands down the toms, accelerating into the crash. Leave the
# first half of the bass reply clear, then lead back in with a drag.
for step,n,v,lag in [
 (29,38,81,8),(30,47,122,5),(30.5,45,102,3),(31,41,124,-5),
 (56,38,126,5),(62,38,120,2),(62.5,38,83,-8),(63,41,122,-8),
 (78,45,107,9),(79,41,118,2),(94,38,109,10),(94.5,38,69,4),(95,38,99,10),(95.5,38,119,1),
 (122,38,113,14),(123,38,86,4),(124,48,119,1),(124.5,47,108,-2),
 (125,45,123,-6),(126,41,126,-10),(127,38,124,-7),
 (END,49,127,1),(END,36,127,-2),(END,41,114,5)]:
    hit(step,n,v,lag)
# fmt: on


def play(pos, k, length, art=17, vel=124, voicing=7, side=None):
    for j, p in enumerate(parts[:2]):
        if side is not None and side != j:
            continue
        lead = (-5, 5, 7, -6, 4, -5, -7, 6, 0)[int(pos // 16)]
        lag = (lead if not j else -lead) + (4 if art == 21 else 0)
        # Lean into the onset of a run and drag the last heavy stroke.
        if pos in (8, 22, 37, 46, 54, 64, 76, 96, 106, 122):
            lag -= 9 if j == 0 else 6
        if pos in (12, 50, 66, 84, 98):
            lag += 5 if j == 0 else 10
        if pos in (39, 55, 103, 126, 127):
            lag -= 8
        start = groove(pos) + lag / 1000 + vary(-0.004, 0.004)
        duration = length * 0.1875 + (0.014 if j else 0)
        p.strokes.append((pos, duration, len(p.events)))
        switch = 23 if not j and pos in slides else art
        p.note(start - 0.034, 0.018, switch)
        key = 35 + k
        v = vel + vary(-4, 3)
        p.note(start, duration, key, v)
        if art == 20 and (pos in (32, 64, 96) or (j and pos in (50, 106, 118))):
            p.note(start + 0.004, duration, key + 7, v - 6)
        if voicing and art == 17:
            p.note(start + vary(0.002, 0.007), duration, key + voicing, v - 4)
            if voicing == 7:
                p.note(start + vary(0.007, 0.012), duration, key + 12, v - 8)
        if art == 10:
            for i in range(41):
                u = i / 41
                bend = (2300 * min(1, u * 5) if pos == 80 else 0) + 1450 * math.sin(
                    duration * u * 32
                ) * min(1, u * 6)
                p.bend(start + u * duration, -1750 + bend)
            p.bend(start + duration, -1750)


# fmt: off
slides={12:2,44:2}
shifts=({8,40,122},{40})


def pair(at):
    play(at,0,.92,20,126)
    play(at+1,0,.87,21,102)

# The opening chord runs through the first snare. Two short chugs answer it.
play(0,0,5.93)
pair(6)
play(8,4,3.91,side=0)
play(8,4,1.88,side=1)
play(10,3,1.91,17,111,7,1)
play(12,1,1.88)
play(14,0,5.91)
play(20,1,1.89,17,126,6)
play(22,0,5.9,side=0)
play(22,0,1.85,20,121,side=1)
play(24,0,3.88,side=1)
play(28,0,1.86,side=0)
play(28,3,1.95,10,126,0,1)
play(30,6,1.80,28,124,0)

# On the repeat the two players trade the short pickups.
play(32,0,3.93,side=0)
play(32,0,1.88,20,126,side=1)
play(34,0,1.28,20,108,side=1)
play(36,1,.94)
play(37,0,2.91,side=1)
play(37,0,.93,20,118,side=0)
play(38,0,.91,21,104,side=0)
play(39,0,.89,20,110,side=0)
play(40,4,3.92,side=0)
play(40,11,3.93,17,119,5,1)
play(44,1,1.85,side=0)
play(44,8,1.89,17,119,5,1)
play(46,0,3.88,side=0)
play(46,0,1.82,20,115,side=1)
play(48,0,1.92,20,126,side=1)
play(50,0,1.09,20)
play(54,0,.88,20,117,side=0)
play(55,0,.87,21,101,side=0)
play(56,0,1.27)

pair(64)
play(66,0,1.94)
play(68,1,1.83,17,126,6)
play(70,0,5.93)
play(76,3,3.91)
play(80,0,3.9,side=0)
play(80,5,3.95,10,126,0,1)
play(84,1,1.81,17,125,6)
play(86,0,5.93,side=0)
play(86,0,3.93,side=1)
play(90,0,1.82,20,122,side=1)
play(92,3,3.93,17,124,6)
play(96,0,3.9,side=0)
play(96,0,.92,20,126,side=1)
play(97,0,.87,21,102,side=1)
play(98,0,1.83,20,115,side=1)
play(100,1,1.83,17,126,6)
pair(102)
play(106,0,1.4,20,123)
play(108,3,3.91)
play(112,0,5.87)
play(118,0,1.06,20,127)
play(122,4,3.91,side=0)
play(122,4,1.92,side=1)
play(124,3,1.90,17,120,7,1)
pair(126)
play(END,0,34.4,17,126)

# The bass has its own phrasing, holding pedal tones under the moving
# guitars. The short run in bar four answers a single unaccompanied guitar.
# Base timing in milliseconds before listening to the pedals.
bass_offset = {
    0: 11.393, 4: 8.0541, 6: -5.0683, 8: 5.4575, 12: 7.4698, 14: -3.8044,
    15: 1.1686, 16: 2.0235, 20: 3.8795, 22: -0.2556, 27: -5.7428, 28: 7.0208,
    30: -6.7268, 32: 4.9226, 36: 2.3317, 37: -5.0729, 40: 3.071, 42: -1.0,
    44: 9.7891, 46: -3.4565, 48: 4.3037, 56: 11.9248, 58: 1.1696, 60: 8.8059,
    61: 1.3296, 63: -0.0689, 64: 8.573, 68: 7.2731, 70: 3.1, 73: -3.7149,
    74: -3.1557, 76: 6.1146, 78: 1.0228, 80: 5.6295, 83: 1.2687, 84: 11.7107,
    86: 3.4, 90: -5.4214, 92: 5.1466, 94: -5.4634, 96: 7.5576, 100: 3.3417,
    102: -6.0709, 106: -2.4789, 108: 9.1884, 110: -5.6042, 112: 6.5299, 116: 2.9566,
    118: -6.5507, 122: 1.0064, 124: 11.5356, 126: -3.4722, 128: 2.5498,
}

# fmt: on


# The bassist leans into a fast foot change. Ease the hand back across
# the next stroke instead of treating every note as a new timing error.
def follow_pedals():
    beats = [t for t, m in kick.events if m.type == "note_on"]
    last = -1
    carry = 0
    for pos, offset in bass_offset.items():
        at = groove(pos)
        i = min(range(len(beats)), key=lambda j: abs(beats[j] - at))
        carry *= math.exp(-(at - last) / 0.48)
        # Settle into the original half-time pocket after the fill.
        if pos < 56 and abs(beats[i] - at) < 0.04:
            quick = i > 0 and beats[i] - beats[i - 1] < 0.235
            target = -0.012 if quick else -0.004
            if pos == 0:
                target = 0.004
            delta = beats[i] + target - (at + offset / 1000)
            carry = 0.34 * carry + 0.66 * delta
        yield pos, at + offset / 1000 + carry
        last = at


bass_times = dict(follow_pedals())


# fmt: off
def low(pos,k,length,v=122,art=24):
    t=bass_times[pos]
    bass_part.note(t-.034,.018,art)
    bass_part.note(t,length*.1875,35+k,v)
    bass_part.bend(t-.005,-1700)
    if pos == 8:
        # Follow both guitars down one fret during the sustained note.
        for i in range(25):
            u = i / 24
            bass_part.bend(t + .277 + .005*i, -1700 - 4096*u*u*(3 - 2*u))

for note in [
 (0,0,3.96,127),(4,1,1.87),(6,0,1.90,115),(8,4,3.84),(12,1,1.7),(14,0,1.0,111),(15,1,.85,104,25),
 (16,0,3.9,127),(20,1,1.97),(22,0,4.85),(27,0,.95,109,25),(28,0,1.94),(30,6,1.92,121,34),
 (32,0,3.95,126),(36,1,.92),(37,0,2.94,116),(40,4,1.93),(42,3,1.94),(44,1,1.89),(46,0,1.95),
 (48,0,3.83,126),(56,0,1.85,127),(58,0,1.96,122),(60,3,1.01,125),(61,4,1.88,121,26),(63,3,.84,117,27),
 (64,0,3.91,127),(68,1,1.96),(70,0,3.01,125),(73,0,.93,102,25),(74,0,1.81),(76,3,1.91),(78,1,1.94),
 (80,0,3.04,127),(83,0,.92,111,25),(84,1,1.91),(86,0,3.77,126),(90,0,1.93),(92,3,1.9),(94,3,1.89,118,34),
 (96,0,3.91,126),(100,1,1.92),(102,0,2.82),(106,0,1.9,125),(108,3,1.9),(110,1,1.92),
 (112,0,3.9,126),(116,1,1.92),(118,0,2.38),(122,4,1.94),(124,3,1.93),(126,0,1.92),(END,0,27.8,127)
]:
    low(*note)
# fmt: on

for j, p in enumerate(parts):
    for i in range(80):
        p.bend(
            seconds(END + 1) + i * 0.032,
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


wash(8, 10, 17, [46, 51], 115)
wash(10, 12, 17, [45, 50], 114)
wash(12, 13.81, 17, [43, 48], 118)
wash(16, 19.87, 17, [35, 42], 123)
wash(28, 30, 17, [35, 42], 121)
wash(40, 44, 10, [51], 121)
wash(64, 67.32, 17, [35, 42], 118)
wash(70, 73.86, 17, [35, 42], 124)
wash(80, 83.9, 17, [35, 42], 125)
wash(92, 95.96, 17, [38, 44], 116)
wash(END, END + 29.4, 17, [35, 42, 47], 124)

tracks = parts + [overdub]
