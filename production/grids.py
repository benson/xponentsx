import numpy as np, scipy.signal as sig, soundfile as sf, glob, sys

R = 44100


def stem(i, s="drums"):
    return sf.read(glob.glob(f"separated/*/0{i}*/{s}.wav")[0], dtype="float32")[0]
