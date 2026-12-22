"""Checks that each pitched instrument sample is in tune: python tests/audio/tuning.py [bank folder]"""
import sys

import numpy as np
from scipy.io import wavfile

WANT = {"qinLow": 43, "qin": 62, "harm": 81, "pipa": 69, "xiao": 69, "dizi": 77, "erhu": 69, "bell": 69, "drone": 38}
folder = sys.argv[1] if len(sys.argv) > 1 else "build/audio/bank"
for name, midi in WANT.items():
    fs, x = wavfile.read(f"{folder}/inst_{name}.wav")
    f0 = 440 * 2 ** ((midi - 69) / 12)
    seg = x[int(0.1 * fs):int(1.1 * fs)].astype(float) * np.hanning(int(1.1 * fs) - int(0.1 * fs))
    spec = np.abs(np.fft.rfft(seg, 1 << 19))
    f = np.fft.rfftfreq(1 << 19, 1 / fs)
    out = []
    for h in (1, 2, 3):
        band = (f > f0 * h * 0.94) & (f < f0 * h * 1.06)
        k = spec[band].argmax()
        out.append(f"h{h} {1200 * np.log2(f[band][k] / (f0 * h)):+.0f}c {20 * np.log10(spec[band][k] / spec.max()):.0f}dB")
    print(f"{name:8}", "  ".join(out))
