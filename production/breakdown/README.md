# xPONENTSx • breakdown

## Take 38 • three productions

These use one fresh render of the take 37 performance. All three MP3s start together and run 31.35 seconds at −15.0 LUFS. The 24-bit, 48 kHz FLACs retain their individual mastering levels. Turn down before switching from a preview to a master.

| Mix | Matched preview | Master | Master LUFS | True peak |
| --- | --- | --- | ---: | ---: |
| A · Suffocating | [MP3](breakdown-38a.mp3) | [FLAC](breakdown-38a.flac) | −11.2 | −1.3 dBTP |
| B · Punishing | [MP3](breakdown-38b.mp3) | [FLAC](breakdown-38b.flac) | −7.7 | −1.3 dBTP |
| C · Absolutely Ignorant | [MP3](breakdown-38c.mp3) | [FLAC](breakdown-38c.flac) | −9.3 | −1.6 dBTP |

At 0:09.66 the guitars start trading stops with the kit and bass. The band comes back together at 0:12.29. Listen for the snare run at 0:17.93, the gap before 0:20.18 and the last chord at 0:24.29.

- **A** leans on the Rectifier, brings the guitars closer together in stereo and cuts a wide band of low mids. A high snare rings over the dark room return.
- **B** keeps more of the 6505 and 5150. More pick edge, a shorter room, the original shell tuning and a firmer stereo master keep the doubles distinct.
- **C** pushes the third guitar up on accents, drives a parallel bass channel and tunes both heads lower. The kick recording excites a 49 Hz resonance strongest on the hardest strokes. The band pulls back further before the big hits.

### Listening and checks

I compared four sets of mixes. The first set sounded too similar at equal volume. Separate shell tunings and different amounts of room made a bigger difference than further EQ on the guitars. The last pass brought the high snare back down in A, gave the kick a little extra weight in B, and brought out the lower snare in C. The bass fades under the last guitar chord to soften a release around 0:29.5. My pick is B for the way the kick comes through the chords. I checked stereo, mono and a filtered mono approximation of small speakers. I did not test on physical playback devices.

I revisited [these reference passages](references-37.csv) for this pass, including Chaos Collected, Mindless Obliteration, Death At Work (All Null), D.O.M., Monomanic, Paid In Blood, Abhorrent Form, Suffer Alone, Crush and Wish Death. The two Final Resting Place excerpts had especially little energy from 200 to 520 Hz. The Division of Mind excerpts held more level between hits. The references supplied listening and measurement targets only.

Each side has its own reamp delay and polarity. Each mute has a short pick accent followed by a rise in the cabinet low end. The first 50 ms of each of the 58 kicks determine how much of the bass below 104 Hz to pull back. The pick and higher harmonics keep their original timing. The snare attack uses the same sampled head and room recordings throughout, with extra emphasis on harder hits. Three complementary bands feed parallel compression and oversampled saturation. All three final MP3s decoded to 1,504,800 stereo frames with zero measured lag against their respective lossless masters.

### Rebuilding take 38

Follow the [rebuild steps](#rebuild) through the timing render. Install FFmpeg with libmp3lame and add these assets to the external instrument folder.

- Save [Mesa Dual Rectifier, Ch 3 Walt Heavy](https://raw.githubusercontent.com/ElectricGuitarInnovationLab/Puke-Amp/43f488bd8af338c05406f61351d7a5e081575716/Models/Amp/Mesa%20Dual%20Rectifier%20-%20Ch%203%20Walt%20Heavy.nam) as `amps/xp38.nam`. Puke Amp Asset Library © 2026 the RATLab, [CC BY 4.0](https://github.com/ElectricGuitarInnovationLab/Puke-Amp/blob/43f488bd8af338c05406f61351d7a5e081575716/ASSETS_LICENSE.md).
- Copy `1_Cookie_Monster.wav` and `14_Cathode_Ray_Fleshburn.wav` from the 48 kHz folder of [Jester’s Brutal Pack 1.0](https://www.jester-dyne-productions.com/brutal-ir-pack/) directly into `cab`. These are SM57 captures of an oversized modified Behringer BG412S with Vintage 30 speakers, Bastian Karschewski, Jester Dyne Productions, CC0.

Run this in the same scratch directory. It writes three pairs under `out`.

```sh
uv run --python 3.11 /path/to/production/breakdown/masters.py
```

## Take 37

[Take 37](breakdown-37.mp3) · [Lossless](breakdown-37.flac) · [Guitars](guitars-37.mp3) · [Drums](kit-37.mp3) · [Bass](bass-37.mp3) · [Bass and drums](rhythm-section-37.mp3)

[Before · Take 36](matched-36.mp3) · [After · Take 37](matched-37.mp3)

Both comparison files play the full 31.35 seconds from the same starting point at −15 LUFS. Use the same timestamp in either player to compare a passage.

### Performance and sound

- **Pick travel.** Some downstrokes had 20–26 ms of scrape before the main attack. Aligning the stroke to that attack keeps the lead-in audible while letting the low string speak first. A fresh stroke damps the strings as the pick crosses them. I tried four initial passes, then brought more low string through the palm in the full mix.
- **Bass and kick.** I compared the original timing, a push and a delay against the actual kick pattern. I liked the push in the first three bars, then the original half-time feel. Across 12 close pairs before 0:10.6, the median scheduled bass start went from 1.7 ms behind the kick to 4.7 ms ahead. The largest individual move was 12.3 ms. The four-note snare run and bass slide around 0:18 keep their original relationship.
- **Kit.** The 146 hits keep their placements. On a repeated hit the close head loses some old vibration while the room and overheads ring on. The ride bell and bow share motion. I compared four kit blends, accounting for lighter stick returns and movement down the toms. The final fill leaves roughly 193 ms between the snare and the crash for one hand while the other reaches the floor tom.
- **Room.** Short reflections arrive at the stereo mics from the two cabinets and the kit. The mix includes snare spill on the tom mics, cabinet-driven resonances, a low amp noise floor and gentle peak saturation. I compared three room levels with the previous room, then three drive settings. A little more room and pick edge come through in the exposed exchange around 0:10. The shared space is simulated. The solo prints omit the full-band room and have separate listening levels.
- **Continuity.** Pressure and pick angle carry across strokes and relax with time. One hard pick can sharpen the attack, change the chord sweep and affect the following mute. The bassist also carries part of each timing adjustment into the next note. The same seeds repeat these gestures on rebuild.

### Listening tests and references

[Measurements, sources and offsets](references-37.csv) cover four songs from each of the six bands. I listened to each recording and analyzed 11 seconds per song, beginning at the listed offset in seconds, against the first 24 seconds of each study. No reference audio enters the render. The different arrangements, vocals and mastering all affect the results.

| Full mix measurement | Reference median | Take 36 | Take 37 |
| --- | ---: | ---: | ---: |
| 100–260 Hz level relative to mix | −4.51 dB | −5.28 dB | −4.81 dB |
| 1.8–5 kHz level relative to mix | −9.39 dB | −9.30 dB | −10.15 dB |
| Sample peak above RMS | 8.90 dB | 11.64 dB | 10.15 dB |
| Stereo side relative to mid | −5.07 dB | −4.78 dB | −4.77 dB |

The extra low-mid weight costs some upper bite. The side signal varies more through the stops. The range columns compare the 10th and 90th percentiles in 50 ms frames. The side range uses 1.2–4.3 kHz and excludes very quiet frames. The timing columns use six-source Demucs estimates. They match nearest bass and kick candidates within 40 ms and separate successive kicks under 235 ms from wider gaps. Blank medians mean fewer than three matches. The separated bass detector missed many known attacks and estimated a roughly 28 ms lag on both studies. I used actual note starts, isolated parts and listening tests for timing decisions.

The tests were my own shuffled, level-matched auditions. In the first comparison I preferred take 36 in two of three passages. The heavier revision won the opening and ending in the next shuffle. The middle needed another pass on the isolated guitar reply. These preferences do not establish how listeners would rate realism. The final mix repeated exactly, the 14 drum tracks summed within 0.000001 of the bus, and the lossless master matched the 24-bit print. The MP3 measures −9.4 LUFS and −1.0 dBTP.

To rerun the analysis, give `benchmark.py` a directory containing the stereo WAV excerpts named for the last component of each track URL. Optional files ending in `-dr.wav` and `-bass.wav` supply separated parts. Additional arguments name local study WAVs without the extension. The script reads the source list from the adjacent CSV and writes results to standard output.

### Previous take

[Take 36](breakdown-36.mp3) · [Lossless](breakdown-36.flac) · [Guitars](guitars-36.mp3) · [Bass](bass-36.mp3)

Each comparison plays take 35 first and switches to take 36 at 0:15. The two halves repeat the same excerpts at matched loudness, measured after encoding.

| Comparison | First excerpt | Second excerpt | LUFS per half |
| --- | --- | --- | --- |
| [Band](comparison-35-36.mp3) | 0:10.44–0:17.94 | 0:23.85–0:31.35 | −15.0 |
| [Guitars](guitars-35-36.mp3) | 0:00–0:07.50 | 0:23.85–0:31.35 | −16.0 |
| [Bass](bass-35-36.mp3) | 0:03.10–0:10.60 | 0:11.05–0:18.55 | −20.0 |

### Guitar sustain and bass attacks

I auditioned six mixes against 20-second passages of Paid In Blood, Chaos Collected, Death At Work (All Null), Abhorrent Form, Conditioned For Terror and Crush, starting at the offsets in the take 24 table. I compared the mixes, isolated our own instruments, and used six-source Demucs to estimate guitar and bass parts from the records and both of our mixes. These estimates have bleed. All instrument recordings in take 36 come from the existing libraries.

- The last chord of our study starts at 0:24.29. The old separate high harmonic took over as the low strings died away. I tried a broad gain lift, independent sustain for the low strings and upper partials, then resonances driven by the chord itself. The last approach kept more of the roughness I heard in the hold around 1:34 of Paid In Blood. In the guitar solos, 3.1–5.6 kHz energy dropped about 10 dB in take 35 and 2 dB here, comparing 0:24.30–0:24.80 with 0:26.30–0:26.80 using a Hann window on each channel. I also used harder low-string takes and kept more of the pick edge on the shorter held chords.
- The bare bass in Abhorrent Form around 0:30 separates a short metallic hit from the low note. I tried shaping the distortion alone, blending in recorded dead-string contact, then giving the softer returns their own decay. The exposed run has a hammer-on at 0:11.73 and a pull-off at 0:12.10. Each slide now uses one continuous recording without the second programmed dive. Across 28 open-string notes, the 10th–90th percentile spread of attack levels at 720–1600 Hz grew from about 1.5 to 7.5 dB, measured 5–55 ms after each onset with a third-order Butterworth bandpass.
- The guitar and bass have slightly more weight in the mix. All note starts, the eight bars and the 31.35-second length are unchanged. The isolated drum render matched take 35 sample for sample. The lossless master matches the 24-bit render. The full MP3 measures −10.7 LUFS and −1.0 dBTP.

### Previous take

[Take 35](breakdown-35.mp3) · [Lossless](breakdown-35.flac) · [Guitars](guitars-35.mp3) · [Bass](bass-35.mp3) · [Drums](kit-35.mp3)

[Matched comparison](comparison-34-35.mp3) plays take 34 first and switches to 35 at 0:15. Each half uses 0:00–0:07.50 and 0:09.18–0:16.68 from the study and measures −15.0 LUFS after encoding. The full take is 31.35 seconds, with the same eight bars and ringing chord. The solo prints have their own playback levels.

### What changed

I compared six variations against the second tracks in the take 24 table. I used 20 seconds each of Paid In Blood, Mindless Obliteration, D.O.M., Abhorrent Form and Wish Death, plus the last 15 seconds of Suffer Alone from the listed offset. I listened to the released mixes and estimated parts from six-source Demucs. Some bleed remains in those parts. No reference audio went into the recording.

- At 0:02.2 the bass follows the guitars down a fret in one stroke. Its strongest low harmonic now falls from about 70 to 66 Hz. It used to hang near 71 Hz through the change. Three bass entrances shifted by 3–8 ms. Lower compression and gentler ducking under each kick leave more of the note audible.
- The bass rotates through neighboring low-string recordings, with pick pressure and damping tied to the previous stroke and the next fret. Of the 1,378 possible pairs of bass attacks, 88 had very similar high-frequency waveforms in take 34 and 20 do in take 35. I compared 7,000 samples per attack at 48 kHz after a 1 kHz high-pass, counting normalized cross-correlation above 0.95 within ±5 ms. This measures repetition. Realism still needs a listening comparison.
- The two guitars have less preamp saturation, with the treble following the clean pick attack. The right cabinet blends a second mic angle. Short wound-string noises follow position changes, and the second descending slide at 0:08.5 has a different approach.
- All 146 drum strokes retain their original timing and velocities. The close snare gives way to the drum body, especially on the loud accents. The kick and toms include spill from the bottom snare mic recorded on the same strikes. A short compressed room sound brings the players together. Listen through the stop at 0:10 and the descent at 0:23.5.

### Checks

Across the first 24 seconds the stereo mix gained body at 100–260 Hz. The RMS level in that band relative to the whole mix went from −7.1 to −5.4 dB using a forward and reverse third-order Butterworth bandpass. The six reference excerpts spanned −5.4 to −4.1 dB. The 14 drum tracks summed to within 0.000001 of the drum bus. The lossless master matches the 24-bit render. The full MP3 measures −10.9 LUFS and −1.0 dBTP. The sustained guitar and the most exposed bass attacks still reveal the limited source recordings.

### Previous take

[Take 34](breakdown-34.mp3) keeps the eight bars, pitches, beat and 31.35-second length of take 33. [Lossless mix](breakdown-34.flac) · [Kit](kit-34.mp3) · [Guitars](guitars-34.mp3) · [Bass](bass-34.mp3)

[Matched comparison](comparison-33-34.mp3) switches at 0:15. Both halves play 0:04.90–0:12.40 and 0:16.94–0:24.44, each at −15 LUFS after MP3 encoding.

### Instrument checks

[The listening pack](instruments-34.zip) contains 45 MP3s. The first three folders use the study's timeline. Each clip has its own listening level, so the clips won't sum back to the master.

| Folder | Contents |
| --- | --- |
| 01 Players | Lead, rhythm and overdub after their cabinets, plus the amplified bass |
| 02 Kit | 13 voices plus the shared room and parallel compression return |
| 03 Direct strings | Three active strings per guitar part before the amp, plus the low bass string |
| 04 String tests | One short amplified exercise per string, including the strings silent in the study |

[Drum check](drum-check-34.mp3) gives each voice two seconds in this order — kick, snare, toms 1–4, closed hat, open hat, ride bow, ride bell, left crash, right crash, china. [Lead](lead-strings-34.mp3) and [rhythm](rhythm-strings-34.mp3) give each string one three-second bar from low to high. [Bass](bass-strings-34.mp3) gives each string 3.95 seconds in the same order. These exercises stay outside the breakdown.

### Performance

I compared three kit blends, four guitar passes and five bass versions. I listened to approximate guitar, drum and bass parts separated with six-source Demucs from the same six 20-second passages used in take 32. Separation leaves bleed and cannot identify individual strings. No reference audio enters the renders.

- All 146 drum strokes keep their placements and velocities. Each tom now uses matching direct, overhead and room mics from the same hit. Lighter cymbal returns keep some of the recorded level variation. The hats tighten as the foot closes them. The kick and snare solos match take 33 within 24-bit rounding. The 14 floating-point stems sum to the new kit within 0.000001.
- The right guitar carries the higher answers, pinches and bends. I assigned it A–D–G–C–E–A so the bent note of the tritone is fretted. The left guitar and quiet overdub use A–E–A–D–F♯–B. A pitch-indexed library supplies the recordings, so these are modeled fingerings. The two main guitars have 191 note attacks across 92 strokes. I varied string pressure, contact and release, moved the opening lift to a staggered hammer-on, and let the upper string bend independently. The strings feed one amp per player. The upper three strings are silent in the score. The added string checks use the same pitch and pick paths and a single cabinet for each player.
- The 53 bass notes stay on the lowest string of a five-string bass, tuned to approximately A–D–G–C–F. The file labels B, E, A, D and G follow the sample library before the common tuning shift. The new renderer uses the low-register pick recordings, allows downstrokes and upstrokes to decay into their releases, and hands both slides to recorded glissandos. Two missing low fret samples use neighboring pitches. The bass fader and the brief dip under the kick are unchanged.

### Previous take

[Take 33](breakdown-33.mp3) gives the snare a higher tuning and a different recorded stroke for each hit. [Lossless mix](breakdown-33.flac) · [Snare alone](snare-33.mp3) · [Drums](kit-33.mp3)

[Snare comparison](snares-32-33.mp3) and [full mix comparison](comparison-32-33.mp3) switch from take 32 to 33 at 0:15. Each half plays 0:00.74–0:08.24 and 0:16.26–0:23.76. The snare comparison uses the snare microphones before the shared drum processing. The halves measure within 0.1 LU of each other after MP3 encoding.

### Snare articulation

I auditioned eight versions. The first changed only the sample choices. I then compared higher and lower tunings, different balances of the top, bottom, overhead and room mics, and changes to the timing and force of the ghost notes, roll and flam. I kept the seventh version. It draws out the ring of the head and the sound of the wires separately. The kick and guitar bounces match take 32 sample for sample. The bass, toms and cymbals retain their parts.

The old snare repeated several recordings. I compared the first 30 ms of each strong strike on the isolated snare, summing to mono and high-passing at 1.6 kHz. Of the 120 pairs among the 16 hits at velocity 113 or higher in each take, 17 pairs in take 32 had a correlation above 0.9. None did in take 33.

I also listened to six snare accents from each of the six reference passages listed under take 31. I used six-source Demucs on the 20-second excerpts and both full mixes. The Division of Mind and Crush Your Soul accents had a lower note than the sharper, higher accents in Discontent and Final Resting Place. For the same six accents in our mixes (1.08, 2.58, 4.07, 7.06, 13.84 and 19.83 seconds), median 1.35–5.3 kHz power relative to 150–360 Hz rose from −9.8 to −4.8 dB. I measured mono drum estimates in 60 ms windows starting 20 ms before each marker. Cymbals and bleed affect those readings. The references were used for comparison only.

### Previous take

[Take 32](breakdown-32.mp3) varies the kick doubles while keeping the riff at 80 BPM. [Lossless mix](breakdown-32.flac) · [Isolated kick](kick-32.mp3) · [Drums](kit-32.mp3)

[Kick comparison](kicks-31-32.mp3) and [full mix comparison](comparison-31-32.mp3) switch from take 31 to 32 at 0:15. Each half plays 0:05.68–0:13.18 then 0:15.12–0:22.62. The isolated kick includes the close and room paths before the shared drum processing. Each half measures −20 LUFS for the kick and about −15 LUFS for the band.

### Kick doubles

I tried seven versions, starting with lighter compression alone, then changing the accents, moving the second pedal closer to the next downstroke and comparing different blends of the kit microphones. The final version keeps all 60 kick strokes. The left foot sets up three quick pairs at 6.18, 16.33 and 20.81 seconds. The original guitar, bass and hand parts stay in place. The bass still dips under the new kick attacks.

The earlier compressor made the quieter pedal sound nearly identical across hits. On the processed close path, the first 16 ms of each of the 15 left strokes spanned 1.4 dB on take 31 and 3.8 dB on take 32, measured as RMS after a 1.6 kHz high-pass filter. The decay now uses the room and overhead recordings from the same strike. I removed the extra floor tom underneath the kick.

I listened to short clusters in the six-source Demucs drum estimates from the same six passages listed under take 31, extending each to 20 seconds. I compared the first 24 seconds of both of our mixes the same way. For a timing check I looked for peaks in 36–110 Hz energy, smoothed over 40 ms, and estimated each onset from its leading edge. I kept adjacent onsets 80–215 ms apart with less than 6 dB difference in the first 70 ms of low-band energy. The central 80% of these gaps covered 179–196 ms on take 31 and 108–203 ms on take 32. Division of Mind and Discontent both had short bursts alongside longer gaps. The songs have different tempos and subdivisions, and this method can pick up toms and bleed. These are listening guides, not transcriptions. None of the reference audio is in the renders.

### Previous take

[Take 31](breakdown-31.mp3) revises the drum performance and the microphone blend. [Lossless mix](breakdown-31.flac) · [Drums alone](kit-31.mp3)

[Drum comparison](drums-30-31.mp3) and [full mix comparison](comparison-30-31.mp3) switch from take 30 to 31 at 0:15. Each half plays 0:09.18–0:24.18. The drum halves measure −17 LUFS each and the full mixes −15 LUFS each. The drum solos come directly from the kit, through the same mix processing with the other instruments muted.

### Drum phrasing and cymbal decay

I auditioned four versions. The final one leaves the opening backbeat clear, changes how the hands lead into fills, and gives isolated kick pickups to the main foot. The hats close over the earlier open strikes. The ride takes over on the repeat, and the china carries most of the halftime pulse. Each cymbal hit uses matching overhead and room recordings. I raised the snare tuning, reduced the artificial room sound and brought the cymbal decays up. The guitar and bass notes are unchanged. The bass still dips briefly under each kick, including the new pickups.

I separated drums with six-source Demucs on the first 24 seconds of both mixes and 16 seconds from the first track listed for each band in the take 24 table. The following values measure the median change in high-frequency level between 0–50 ms and 250–300 ms after a peak.

| Passage | Change |
| --- | ---: |
| xWeaponx · People Like You 1:15 | −4.1 dB |
| Final Resting Place · Chaos Collected 3:00 | −3.0 dB |
| Division of Mind · Death At Work (All Null) 1:59 | −2.9 dB |
| Sin Against Sin · BEHEADING 2:19 | −1.3 dB |
| Discontent · Conditioned For Terror 0:01 | +0.2 dB |
| Crush Your Soul · Crush 0:34 | −6.5 dB |
| Take 30 | −11.6 dB |
| Take 31 | −4.8 dB |

I measured stereo power in 10 ms frames after a 6.2 kHz high-pass filter at 48 kHz. Peaks had at least 6 dB prominence and 320 ms spacing, above the 82nd percentile, with 450 ms left to measure. I averaged frame levels in dB in each window. This describes how the top end fills the spaces between accents. Other strikes, tempo, bleed and separation artifacts all affect the result. No reference audio was used in the performance.

### Previous take

[Take 30](breakdown-30.mp3) pulls the bass back and adds more distortion to its sustained notes. [Lossless mix](breakdown-30.flac) · [Bass and drums](rhythm-30.mp3)

[Matched comparison](comparison-29-30.mp3) plays 0:09.18–0:24.18 of take 29, then take 30 at 0:15. Both halves measure −15 LUFS after MP3 encoding.

### Bass tone

I lowered the bass by 3.4 dB and cut back the clean pick attack. I tried a level change alone, fuzz and two amp captures. The final blend runs the mids through a 6505+ capture and an Eminence Legend cabinet impulse alongside a separate saturated signal. The dry string controls how quickly the amp fades into the rests. The guitar and drum parts and their processing are unchanged.

### Previous take

[Take 29](breakdown-29.mp3) keeps the groove and guitar parts from take 28. [Lossless mix](breakdown-29.flac) · [Bass and drums](rhythm-29.mp3)

[Matched comparison](comparison-28-29.mp3) switches to take 29 at 0:15. Both halves play 0:09.18–0:24.18 and measure −15 LUFS after encoding.

### Kick decay and bass weight

I tried six blends. The final one uses a lower kick and snare tuning, louder toms and a compressed blend of the room and close microphones. A filtered floor tom adds resonance under the kick. Its decay shortens automatically before the next pedal stroke. The bass has a second driven channel to bring out the harmonics of the low strings. I backed off the bass from the loudest trial to keep the guitars audible through the doubles.

I matched the complete lossless mixes to −16 LUFS for analysis, then measured the first 24 seconds with 8,192-sample Hann windows and 50% overlap. Average stereo power in the 50–75 Hz band rose about 2.5 dB from take 28. The isolated guitars in fresh renders of both versions matched sample for sample.

### Previous take

[Take 28](breakdown-28.mp3) brings the kick, snare and picked bass forward over the same guitar performance. [Lossless mix](breakdown-28.flac) · [Bass and drums](rhythm-28.mp3)

[Level-matched comparison](comparison-27-28.mp3) plays 0:09.18–0:24.18 from each take, starting with 27 and switching to 28 at 0:15. Both halves measure −15 LUFS after MP3 encoding.

### Rhythm section

I auditioned six mixes. Reversing the bottom snare mic restored body that the two close mics were cancelling. I processed the kick beater separately from the shell so the louder low frequencies could no longer flatten the attack. Bass comes in 13 ms earlier to compensate for the pick lead-in. Its lowest frequencies dip briefly with each kick while the midrange keeps ringing. The exposed bass fill has less pick clatter. The score and guitar processing are unchanged.

To check how the hits stand out, I compared stereo RMS in the first 50 ms after each scheduled attack with the 90–155 ms window in each full lossless mix. The table gives the median difference. Several instruments often strike together, so these figures describe the mix at those moments.

| Scheduled attack | Take 27 | Take 28 |
| --- | ---: | ---: |
| 38 kicks at velocity 113 and above | 2.9 dB | 4.6 dB |
| 14 snares at velocity 113 and above | 2.7 dB | 3.6 dB |
| 53 bass notes | 2.1 dB | 3.4 dB |

### Previous take

[Take 27](breakdown-27.mp3) changes the phrasing of the two rhythm guitars. [Lossless mix](breakdown-27.flac) · [Guitars alone](guitars-27.mp3)

[Opening comparison](comparison-26-27.mp3) plays the first 12 seconds of take 26 followed by the same passage from take 27. Both halves measure −15 LUFS after encoding.

### A longer opening phrase

Both rhythm guitars in take 26 started with eight straight eighth notes at 80 BPM. The time between strokes was about 375 ms. The renderer generally began releasing the low string just before the next stroke. On the left, 58 of 63 strokes before the closing chord reached that point within 400 ms. On the right it was 56 of 61. The upper strings, distortion and room sound can remain audible after release begins.

I tried sustaining one part over the original picking, tying notes across both parts, trading the pickups between players, and finally letting the pitch move through several changes without another attack. The last version opens with a single stroke lasting about 1.1 seconds, followed by two short muted strokes. On the way down, the left guitar slides through a change that the right picks. The two parts have 44 and 48 strokes including the closing chord, down from 64 and 62. The bass, drums and quieter guitar overdub keep their take 26 scores.

### Previous take

[Take 26](breakdown-26.mp3) keeps take 25’s riff and drum performance. [Lossless mix](breakdown-26.flac) · [Guitars alone](guitars-26.mp3)

[Level-matched comparison](comparison-25-26.mp3) switches from take 25 to 26 at 0:12. Each half plays 0:06.20–0:12.20 and 0:18.20–0:24.20. Both halves measure −15 LUFS after encoding. The full mix includes the extended ending at 0:24.29.

### String decay and distortion

I tried extra amp drive on its own, longer releases on their own, then several combinations with parallel fuzz and ringing harmonics. Extra gain left the abrupt gaps intact. Take 25 stacked several fades on the same chord. In take 26 the low string damps first, the upper strings keep sounding through the next attack, and the two players let go at different times. A parallel fuzz signal goes through a second speaker impulse on each side. The bass holds across more of the stops. The closing chord has just over seven seconds to decay.

I checked the scored guitar, bass and drum attacks against take 25. The times, notes and velocities match. To check the decay I measured stereo RMS on the isolated guitar MP3s at four exposed stops. The figures compare the 400–500 ms window with the first 100 ms from each listed time. They describe these particular stops, including room sound.

| Start in seconds | Take 25 | Take 26 |
| --- | ---: | ---: |
| 9.660 | −21.4 dB | −2.2 dB |
| 10.790 | −19.9 dB | −1.3 dB |
| 19.600 | −25.7 dB | −5.5 dB |
| 22.415 | −23.4 dB | −3.1 dB |

### Previous take

[Take 25](breakdown-25.mp3) expands the riff to eight bars in 4/4 at 80 BPM. [Lossless mix](breakdown-25.flac) · [Guitars](guitars-25.mp3) · [Bass and drums](rhythm-25.mp3)

[Level-matched comparison](comparison-24-25.mp3) plays the first six bars of each take, from 0:00.18 to 0:18.18. Take 25 starts at 0:18. Both halves measure −18 LUFS after encoding.

### How the band plays together

In take 24 all 47 bass attacks were within 20 ms of the left guitar and 41 were that close to a kick. In take 25 the counts are 43 and 34 out of 53. These are scheduled starts, before sample lead-ins and string attack. Listen at 0:10.4 for the left guitar alone, the band accent, then the bass answering before the half-time entrance at 0:12.29. One guitar and bass hold across the snare around 0:16.8. The next two snare accents have much more space.

I compared 14-second sections of eight mixes, using six-source Demucs to help hear the parts. Separation can leave other instruments audible. I revisited Death At Work (All Null), Chaos Collected, People Like You and Crush at the starting times in the take 24 table, and added these four passages.

| Artist | Passage | What I listened for |
| --- | --- | --- |
| Foundation | [Failure Breeds Failure](https://foundationatl.bandcamp.com/track/failure-breeds-failure-2) at 0:04 | Short guitar answers between long chords and low-end stops |
| Never Ending Game | [Outcry](https://bbbrecords.bandcamp.com/track/outcry) at 2:31 | Bass carrying through exposed chugs as the cymbals recede |
| Inclination | [Epidemic](https://inclinationstraightedge.bandcamp.com/track/epidemic) at 2:41 | A high, moving guitar voice over a slower rhythm |
| No Cure | [No Cure Straight Edge Die Slow Fuck You](https://nocurexxx.bandcamp.com/track/no-cure-straight-edge-die-slow-fuck-you) at 2:36 | Guitar pickup ahead of the low end, with the cymbal wash delayed |

I auditioned seven passes. The last one keeps the exposed bass run and removes a distracting pick scrape. The guitarists lean into different strokes and one bends the upper note of selected chords while the root stays put. Kick and snare use matching close and room recordings for each strike. The tails overlap freely. The earlier mix turned down the entire snare channel around quiet hits. The new mix controls peaks on individual drums and on the full band. The reference recordings are excluded from the renders.

### Previous take

[Take 24](breakdown-24.flac) keeps take 23’s drums, bass, riff and 80 BPM tempo. [Listen to the full mix](breakdown-24.mp3) or [just the guitars](guitars-24.mp3).

[Full-band comparison](comparison-23-24.mp3) starts with take 23 and switches to take 24 at 0:12. Each half plays 0:00.18–0:06.18 followed by 0:12.18–0:18.18, matched to −18 LUFS.

### Listening across six bands

I compared the full mixes, their stereo difference signals and approximate guitar stems separated with six-source Demucs. The following links go to the artists’ or labels’ streams. Times mark the starts of the 13-second excerpts. None of the reference audio is in the release.

| Artist | First excerpt | Second excerpt |
| --- | --- | --- |
| xWeaponx | [People Like You](https://xweaponx.bandcamp.com/track/people-like-you) (1:15) | [Paid In Blood](https://dazestyle.bandcamp.com/track/xweaponx-paid-in-blood) (1:19) |
| Final Resting Place | [Chaos Collected](https://dazestyle.bandcamp.com/track/chaos-collected) (3:00) | [Mindless Obliteration](https://dazestyle.bandcamp.com/track/mindless-obliteration) (1:02) |
| Division of Mind | [Death At Work (All Null)](https://bbbrecords.bandcamp.com/track/death-at-work-all-null) (1:59) | [D.O.M.](https://bbbrecords.bandcamp.com/track/d-o-m) (0:40) |
| Sin Against Sin | [BEHEADING](https://streetsofhateny.bandcamp.com/track/beheading) (2:19) | [ABHORRENT FORM](https://streetsofhateny.bandcamp.com/track/abhorrent-form) (0:15) |
| Discontent | [Conditioned For Terror](https://streetsofhateny.bandcamp.com/track/conditioned-for-terror) (0:01) | [Suffer Alone](https://streetsofhateny.bandcamp.com/track/suffer-alone) (1:37) |
| Crush Your Soul | [Crush](https://streetsofhateny.bandcamp.com/track/crush) (0:34) | [Wish Death](https://streetsofhateny.bandcamp.com/track/wish-death) (0:14) |

Take 23 had less relative energy in the 1.9–2.7 kHz band than any of the 12 separated guitar excerpts. I used the middle 12 seconds of each excerpt and 18 seconds from the first downbeat of our study. I summed stereo spectral energy in 40 ms Hann windows, excluding frames more than 10 dB below median power, and expressed that band relative to 65 Hz–8.5 kHz. Take 23 measured −14.4 dB, take 24 measured −9.7 dB and the reference median was −9.9 dB. The stereo difference signals in the mixed recordings showed a similar change. Separation can leave bleed, and the arrangements and tuning differ.

I auditioned seven variations. Restoring the upper mids helped the pick cut through. With more drive the accents ran together. Tighter stops gave the chugs more definition but shortened the phrases too much. The final version uses separate string recordings for most power chords, with the low string damping ahead of the top two. The right guitar lets a harmonic rise through the closing chord. The recordings and tempo of the rhythm section stay fixed.

### Previous take

[Take 23](breakdown-23.flac) changes the two rhythm guitar performances over the same bass, drums and 80 BPM score. [Listen to the mix](breakdown-23.mp3) or [the guitars alone](guitars-23.mp3).

[Transition comparison](transitions-22-23.mp3) plays take 22 for eight seconds and then take 23. Each half includes the opening 3.64 seconds and the half-time entrance from 12.245 to 16.525. Both halves measure −15 LUFS.

### Guitar transitions

I tried shorter releases, recorded slides, a split between sliding and picking, and three variations on palm pressure and the decay of individual chord tones. Take 22 sometimes bent a chord down before triggering another slide into the same note. In take 23 the left guitarist slides into selected changes, while the right guitarist strikes the destination chord. Short contact sounds follow the outgoing note. The palm lets the string open briefly on the stroke and dampens the low end as the next change approaches.

I separated both mixes and [Division of Mind’s Monomanic](https://bbbrecords.bandcamp.com/track/monomanic) with six-source Demucs. I compared 18 estimated reference attacks around 1:18–1:24 to 40 selected transitions across the study, using 20 ms windows of energy from 1.7 to 4.7 kHz. The median envelope peaked in the first 20 ms of take 22. In take 23 the energy stayed near its peak through the first 60 ms, closer to the slower rise in the reference. These are listening aids. The riffs and tempos differ, and the separation and estimated attack times are imperfect. No reference audio was used in the performance.

### Previous take

[Take 22](breakdown-22.flac) keeps the 80 BPM riff from take 21. [Listen to the mix](breakdown-22.mp3), [guitars](guitars-22.mp3) or [drums](kit-22.mp3). There are new hi-hat closures, a rolling tom fill, short double-kick runs and a ride bell leading into half-time.

[Isolated palm mutes](mutes-21-22.mp3) plays take 21 first and switches to take 22 at 0:06. Each half features 2.80–5.80 and 12.10–15.10, with open chords and the third guitar removed before mixing. The two mute-only performances were reamped separately, then matched to −15 LUFS each.

### Palm mute comparison

I compared 1:18–1:24 of [Monomanic](https://bbbrecords.bandcamp.com/track/monomanic) to 0:12.29–0:18.29 of each mix. I used six-source Demucs for all three and checked the two xPONENTSx guitar parts directly. In the separated guitars, the 10th to 90th percentile spread of 2.3–3.4 kHz energy in 10 ms windows was about 7 dB on Monomanic, 5 dB on take 21 and 7 dB on take 22. The riffs differ, and some bleed remains in the separated parts.

To check for repeating attacks, I compared the unamplified rhythm guitars in fresh renders. I took 65 ms per low B mute starting 10 ms before each scheduled pick, high-passed at 2.2 kHz, divided each window by its Euclidean norm and took the maximum cross-correlation with each other window on the same guitar. With a threshold of 0.90, 26 of 65 strokes in take 21 had a close match. In take 22, 4 did. This measures waveform similarity, not perceived realism.

I tested lower gain, individual dry mutes, a more sustained blend and several combinations of pick contact and damping. The final version retunes recordings from neighboring frets, rotates through upstrokes and downstrokes independently, lets a little unmuted string through the initial attack and dampens the pickups more quickly. The amplifier receives the assembled performance. The reference audio is excluded from the renders.

### Earlier groove tests

[Take 21](breakdown-21.flac) keeps the 80 BPM pulse. The kick leaves room for the backbeat in the first four bars. The right guitarist holds through several runs that the left keeps picking. The two players trade the lead into each phrase. The guitar render carries the slides and bend returns through to the end of each stroke. The mix brings up the drum room microphones and eases off the kick click.

[Volume-matched comparison](groove-20-21.mp3) starts with take 20 and switches to [take 21](breakdown-21.mp3) at 0:22. Both excerpts measure −17.5 LUFS. In take 20 all 60 pitched attacks on the left guitar fell within 12 ms of a kick trigger and all 61 kicks used the hardest velocity layer. Take 21 has 52 kicks, with 34 in that layer. The kit rotates between multiple recordings within each layer.

[Take 20](breakdown-20.flac) is in 4/4 at 80 BPM. The cymbals mark the quarters, with the snare on two and four until the half-time section at 0:12.29. The kick and guitar accents use straight sixteenths. The pick scrape floats over the fill.

[Take 19](breakdown-19.mp3) keeps take 18’s syncopation at the same steady 80 BPM. In take 18 the six measures run at 83.0, 84.2, 85.6, 77.6, 67.4 and 65.4 BPM.

### Earlier timing test

[Take 18](breakdown-18.flac) keeps the riff, bass, drum parts and amp settings from take 15. Each rhythm stroke is sampled separately, timed from the pick sound and allowed to overlap the next stroke before amplification. Small slides connect the descending chords. The deliberate rests at the drum fill and the half-time snare remain.

[Timing comparison](timing-15-18.mp3) plays 11.80–19.60 of take 15, then take 18 at 0:08. Both excerpts measure −16 LUFS. The [isolated guitars](guitars-18.mp3) include both rhythm parts and the quieter overdub.

To check the timing, I measured the sharpest increase in 1.4–6.7 kHz energy in each direct guitar signal within 40 ms before to 60 ms after shared kick triggers. Across 111 individual muted and sustained strokes the median absolute offset fell from 28 ms to 6 ms. This estimates pick timing and depends on how the pick moves across the strings.

### Earlier articulation test

[Take 15](breakdown-15.flac) keeps the same notes, timing, drums and bass as take 14. On the two rhythm guitars a small amount of the matching sustained downstroke or upstroke comes through each mute before the amp. The amount changes with the stroke. The amp input has less sub-bass and the guitar EQ favors the pick around 4 kHz over the fizz above it.

[Matched guitar comparison](guitars-14-15.mp3) plays 11.80–19.60 from [take 14](guitars-14.mp3) followed by [take 15](guitars-15.mp3) at 0:08. Both excerpts measure −15 LUFS. These are direct guitar renders, including the quieter third part.

### Listening notes

I used the passage from 1:18 to 1:25 of [Division of Mind’s Monomanic](https://bbbrecords.bandcamp.com/track/monomanic) for comparison with 11.93–19.16 seconds of each take. I separated all three mixes with the six-source Demucs model and checked the finding against the stereo difference signal of the original records and the direct guitar renders. Separation leaves some bleed. The passages differ in rhythm and the numbers describe these excerpts only.

The pick sound faded into a low thump on take 14. To check that impression, I measured the guitar stem’s stereo RMS in 10 ms windows after a third-order Butterworth bandpass from 1.9 to 4.7 kHz. The difference between the 90th and 10th percentile levels was 6.5 dB on Monomanic, 12.9 dB on take 14 and 6.8 dB on take 15. The direct guitar renders measured 11.3 and 6.1 dB respectively. The reference still has more variation in the pick scrape from stroke to stroke.

### Previous takes

[Take 14](breakdown-14.flac) is a 22.8-second instrumental study, separate from the EP. The four opening bars push forward before a fill and a ride bell lead into two bars at about 66 BPM. Two rhythm guitars use separate patches, picking directions, voicings and releases. A quieter third guitar holds chords over the mutes. The bass sustains across groups of pick strokes. The kit has a separate room pass.

[Matched comparison](comparison-11-14.mp3) plays [take 11](breakdown-11.flac) first and take 14 at 0:24. Both measure −15.1 LUFS. Take 14 keeps the same riff and timing, releases each bass note before the next attack and uses fixed output gain. The kick, snare, toms and bass have individual dynamics processing.

The earlier versions are at 22a24d2 for take 11 and 43e0b3c for [take 5](breakdown.flac). The [first comparison](comparison.mp3) switches from take 5 to take 11 at 0:22.

## Recording credits

Drums from [MuldjordKit v1.0](https://github.com/sfzinstruments/DrumGizmo.MuldjordKit) by Lars Muldjord, SFZ mapping by kinwie, under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Hits were sequenced, retuned, equalized, compressed and mixed. Guitar and picked bass use UNREAL INSTRUMENTS. No audio from the reference records or the Gemini example is in the mix.

## Rebuild

Use an empty working directory outside the checkout. The first pass renders the sustained guitar one string at a time. For older source versions use da80156 for take 36, 7a13ab0 for take 35, 661a520 for take 34, 3fbc897 for take 33, b093682 for take 32, 95ab4e8 for take 31, 7eba75e for take 30, dbb1b27 for take 29, f3e12ea for take 28, bc7700a for take 27, d12d071 for take 26, 0806f8b for take 25, eeec355 for take 24, 9f39132 for take 23, ad725a8 for take 22, 8fa9c2c for take 21, 980f6b0 for take 20, f2b748d for take 19 or 591b604 for take 18. Sample selection can vary between renders.

```sh
uv run --python 3.11 /path/to/production/breakdown/render.py
```

In the same directory, render the full band and then the listening parts. Keep the Python files together in the source directory. The drums folder holds full-level float tracks for mixing. Lower the gain before listening to those individually.

```sh
uv run --python 3.11 /path/to/production/breakdown/timing.py
uv run --python 3.11 /path/to/production/breakdown/auditions.py
```

The external instrument folder defaults to `~/Library/Caches/xponentsx`. Set `XP_INSTRUMENTS` to use another folder. Keep the samples, model weights and executables outside the repository.

- `play` is a link to sfizz_render from [sfizz 1.2.3](https://github.com/sfztools/sfizz/releases/tag/1.2.3).
- Extract [METAL-GTX](https://unreal-instruments.wixsite.com/unreal-instruments/metal-gtx) into `gtr` and [Standard Bass V2](https://unreal-instruments.wixsite.com/unreal-instruments/standard-bass) into `bass`. Keep their original folders and the Full and KSOP patches.
- Use the MuldjordKit repository above as `drums`, with its DrumGizmo folder directly inside.
- Extract [Guitar on Demand pack 01](https://guitar-on-demand.de/downloads/free_impulse_response_pack_01.zip) into `cab`. The rhythm guitars use the upper left and upper right speaker captures of a Marshall 1960A. The overdub uses the V30 pair. The bass uses the Eminence Legend v12.
- Create `amps` and run the following there in zsh with the macOS compiler tools. The [Helga B amp captures](https://github.com/pelennor2170/NAM_models/tree/944ca6718581c60cc5365586d2f378d740e181f3) model the 6505+ and 5150 signal paths.
```zsh
git clone https://github.com/sdatkinson/NeuralAmpModelerCore.git core
mkdir -p build
(
  cd core
  git checkout a17870c3b0dfc0a3a49dc053d6f34d6bd2e7a018
  git submodule update --init --recursive
  clang++ -std=c++20 -O3 -ffast-math -I. -IDependencies/eigen -IDependencies/nlohmann -IDependencies/AudioDSPTools/dsp tools/render.cpp NAM/**/*.cpp Dependencies/AudioDSPTools/dsp/wav.cpp -o ../build/render
)
base=https://raw.githubusercontent.com/pelennor2170/NAM_models/944ca6718581c60cc5365586d2f378d740e181f3
curl -fLsS "$base/Helga%20B%206505%2B%20Red%20ch%20-%20MXR%20Drive%20V2.nam" -o 6505mxr.nam
curl -fLsS "$base/Helga%20B%205150%20BlockLetter%20-%20Boosted.nam" -o 5150.nam
```
