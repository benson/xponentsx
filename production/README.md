# Carry the One — second mix

The original 48 kHz FLACs at 9759282 are the source for the vocals and drums. The mix uses only those two stems from each song. The guitar and bass parts are written out in one.py through five.py. Each string in a bar divides that time interval evenly, with one character per subdivision. The parts follow the tempo changes of the original takes.

Work in a temporary directory outside the checkout. Use Python 3.11 with numpy, scipy, soundfile, mutagen, demucs, torch and torchaudio 2.8, and FFmpeg. Extract the first release separately before separating it. Use the original source for every revision to avoid repeated separation artifacts. For example, from the temporary directory with ep pointing to an isolated output checkout and the standard Demucs model installed:

```sh
git -C ep archive 9759282 masters | tar xf -
python -m demucs -n htdemucs --float32 masters/*.flac
```

The original render used the single htdemucs checkpoint 955717e8. Separation can vary slightly between runs. The renderer reads separated/*/0N*/drums.wav and vocals.wav at 44.1 kHz. Keep just one set of stems in the work directory.

Link G to the Samples folder of [METAL-GTX](https://unreal-instruments.wixsite.com/unreal-instruments/metal-gtx) and B to the Samples folder of [Standard Bass V2](https://unreal-instruments.wixsite.com/unreal-instruments/standard-bass). Unzip the [Guitar on Demand cabinet pack](https://guitar-on-demand.de/free-guitar-cabinet-irs/) under cab. These libraries stay outside the project. The left and right amp chains use the Marshall 1960A upper right and upper left SM57 captures.

Render from the temporary directory. The last step replaces the MP3 and FLAC files in the output checkout with the new mixes and preserves the lyrics, tags and artwork.

```sh
for part in one two three four five; do python ep/production/$part.py || exit 1; done
python ep/production/final.py
```
