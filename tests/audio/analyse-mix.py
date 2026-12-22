"""Measures the mixes: python tests/audio/analyse-mix.py [mix folder] [plot.png]"""
import glob
import os
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import lfilter, resample_poly, spectrogram


def k_weight(x):
    x = lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, 0.73248077421585], x, axis=0)
    return lfilter([1, -2, 1], [1, -1.99004745483398, 0.99007225036621], x, axis=0)


def windows(x, fs, win, hop):
    p = np.concatenate([[0], np.cumsum((k_weight(x) ** 2).sum(1))])
    n, h = int(win * fs), int(hop * fs)
    s = np.arange(0, len(x) - n + 1, h)
    return -0.691 + 10 * np.log10((p[s + n] - p[s]) / n + 1e-12)


def integrated(x, fs):
    m = windows(x, fs, 0.4, 0.1)
    m = m[m > -70]
    if not len(m):
        return -99.0
    gate = 10 * np.log10(np.mean(10 ** (m / 10))) - 10
    return 10 * np.log10(np.mean(10 ** (m[m > gate] / 10)))


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else "build/audio/mix"
    files = sorted(glob.glob(folder + "/*.wav"))
    rows = []
    print(f"{'scene':13}{'sec':>5}{'peak':>7}{'>.95':>7}{'jump':>7}{'LUFS':>7}{'M max':>7}{'S min':>7}{'S max':>7}{'cent':>6}{'<300':>6}{'2k+':>6}{'width':>6}  short term each tenth")
    for path in files:
        fs, x = wavfile.read(path)
        x = resample_poly(x.astype(float), 3, 2, axis=0) if fs == 32000 else x.astype(float)
        fs = 48000
        name = os.path.basename(path)[:-4]
        mono = x.mean(1)
        s = np.abs(np.fft.rfft(mono)) ** 2
        f = np.fft.rfftfreq(len(mono), 1 / fs)
        st = windows(x, fs, 3, 0.5)
        tenth = [f"{v:.0f}" for v in st[np.linspace(0, len(st) - 1, 10).astype(int)]]
        side = np.sqrt(((x[:, 0] - x[:, 1]) ** 2).mean() / ((x[:, 0] + x[:, 1]) ** 2).mean())
        print(f"{name:13}{len(x) / fs:5.0f}{np.abs(x).max():7.3f}{(np.abs(x) > 0.95).sum():7d}{np.abs(np.diff(mono)).max():7.3f}{integrated(x, fs):7.1f}{windows(x, fs, 0.4, 0.05).max():7.1f}{st[1:].min():7.1f}{st.max():7.1f}"
              f"{(f * np.sqrt(s)).sum() / np.sqrt(s).sum():6.0f}{s[f < 300].sum() / s.sum():6.2f}{s[f > 2000].sum() / s.sum():6.2f}{side:6.2f}  {' '.join(tenth)}")
        rows.append((name, mono, fs))
    if len(sys.argv) > 2:
        plot(rows, sys.argv[2])


def plot(rows, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(-(-len(rows) // 2), 2, figsize=(20, 2.6 * -(-len(rows) // 2)))
    for a, (name, x, fs) in zip(ax.flat, rows):
        f, t, s = spectrogram(x, fs, nperseg=4096, noverlap=2048)
        a.pcolormesh(t, f, 10 * np.log10(s / s.max() + 1e-9), vmin=-75, vmax=0, cmap="magma", shading="auto")
        a.set_yscale("log")
        a.set_ylim(40, 14000)
        a.set_title(name, fontsize=9)
    fig.tight_layout()
    fig.savefig(out, dpi=75)


main()
