# xPONENTSx • breakdown

[Take 14](breakdown-14.flac) is a 22.8-second instrumental study, separate from the EP. The four opening bars push forward before a fill and a ride bell lead into two bars at about 66 BPM. Two rhythm guitars use separate patches, picking directions, voicings and releases. A quieter third guitar holds chords over the mutes. The bass sustains across groups of pick strokes. The kit has a separate room pass.

[Matched comparison](comparison-11-14.mp3) plays [take 11](breakdown-11.flac) first and take 14 at 0:24. Both measure −15.1 LUFS. Take 14 keeps the same riff and timing, releases each bass note before the next attack and uses fixed output gain. The kick, snare, toms and bass have individual dynamics processing.

The score and renderer produce take 14. The earlier versions are at 22a24d2 for take 11 and 43e0b3c for [take 5](breakdown.flac). The [first comparison](comparison.mp3) switches from take 5 to take 11 at 0:22.

## Recording credits

Drums from [MuldjordKit v1.0](https://github.com/sfzinstruments/DrumGizmo.MuldjordKit) by Lars Muldjord, SFZ mapping by kinwie, under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Hits were sequenced, retuned, equalized, compressed and mixed. Guitar and picked bass use UNREAL INSTRUMENTS. No audio from the reference records or the Gemini example is in the mix.

## Rebuild

Use an empty working directory outside the checkout. The renderer writes the nine MIDI parts, logs, dry tracks, amp outputs and 24-bit stereo master there. Sample selection can vary between renders.

```sh
uv run --python 3.11 /path/to/production/breakdown/render.py
```

The external instrument folder defaults to `~/Library/Caches/xponentsx`. Set `XP_INSTRUMENTS` to use another folder. Keep the samples, model weights and executables outside the repository.

- `play` is a link to sfizz_render from [sfizz 1.2.3](https://github.com/sfztools/sfizz/releases/tag/1.2.3).
- Extract [METAL-GTX](https://unreal-instruments.wixsite.com/unreal-instruments/metal-gtx) into `gtr` and [Standard Bass V2](https://unreal-instruments.wixsite.com/unreal-instruments/standard-bass) into `bass`. Keep their original folders and the Full and KSOP patches.
- Use the MuldjordKit repository above as `drums`, with its DrumGizmo folder directly inside.
- Extract [Guitar on Demand pack 01](https://guitar-on-demand.de/downloads/free_impulse_response_pack_01.zip) into `cab`. The left guitar blends a Marshall 1960A with a Laney Ironheart. The right uses two Marshall speakers. The overdub uses the V30 pair.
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
