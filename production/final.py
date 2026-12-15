from grids import *
from mutagen.flac import FLAC
from mutagen.id3 import ID3
from mutagen.mp3 import MP3
import subprocess, os

for i in range(1, 6):
    m = glob.glob("ep/masters/0%d*.flac" % i)[0]
    stream = glob.glob("ep/audio/0%d*.mp3" % i)[0]
    old = FLAC(m)
    tags = ID3(stream)
    x, r = sf.read(str(i) + "mix.wav", dtype="float32")
    assert r == 44100
    y = sig.resample_poly(x, 160, 147, axis=0)
    assert abs(len(y) - old.info.total_samples) < 5
    y = y[: old.info.total_samples]
    assert np.max(abs(y)) < 1
    print(
        i,
        y.shape,
        old.info.total_samples,
        old.info.sample_rate,
        np.max(abs(y)),
        round(20 * np.log10(y.std()), 1),
    )
    sf.write("final.flac", y, 48000, subtype="PCM_24")
    t = FLAC("final.flac")
    for k, v in old.items():
        t[k] = v
    for pic in old.pictures:
        t.add_picture(pic)
    t.save()
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-i",
            "final.flac",
            "-map",
            "0:a",
            "-map_metadata",
            "-1",
            "-b:a",
            "320k",
            "-codec:a",
            "libmp3lame",
            "final.mp3",
        ],
        check=True,
    )
    tags.save("final.mp3", v2_version=3)
    mp = MP3("final.mp3")
    assert (
        len(mp.tags.getall("USLT")) == 1
        and mp.tags.getall("APIC")[0].data == t.pictures[0].data
    )
    assert abs(mp.info.length - len(x) / r) < 0.1
    os.replace("final.mp3", stream)
    os.replace("final.flac", m)
