"""Measures the one-shots: python tests/audio/analyse.py [bank folder] [plot prefix]

Loudness follows ITU-R BS.1770 (K weighting), as the loudest 100 ms and as a 400 ms window.
The code in src/audio/finish.ts uses its own simpler meter, so this one is an independent check.
"""
import glob
import os
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import lfilter, spectrogram, resample_poly


def k_weight(x, fs):
    if fs != 48000:
        x = resample_poly(x, 3, 2) if fs == 32000 else resample_poly(x, 160, 147)
    x = lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, 0.73248077421585], x)
    return lfilter([1, -2, 1], [1, -1.99004745483398, 0.99007225036621], x), 48000


def loudest(x, fs, win):
    n = int(win * fs)
    p = np.concatenate([x, np.zeros(n)]) ** 2
    c = np.concatenate([[0], np.cumsum(p)])
    return -0.691 + 10 * np.log10(max((c[n:] - c[:-n]).max() / n, 1e-12))


def measure(path):
    fs, x = wavfile.read(path)
    x = x.astype(float)
    k, kf = k_weight(x, fs)
    env = np.sqrt(np.convolve(x**2, np.ones(fs // 200) / (fs // 200), "same"))
    db = 20 * np.log10(env / env.max() + 1e-9)
    on = np.where(db > -40)[0]
    spec = np.abs(np.fft.rfft(x * 1.0)) ** 2
    f = np.fft.rfftfreq(len(x), 1 / fs)
    cum = np.cumsum(spec) / spec.sum()
    centroid = (f * np.sqrt(spec)).sum() / np.sqrt(spec).sum()
    speaker = spec[f > 300].sum() / spec.sum()
    return dict(
        name=os.path.basename(path)[:-4], sec=len(x) / fs, peak=np.abs(x).max(), l100=loudest(k, kf, 0.1), l400=loudest(k, kf, 0.4),
        cent=centroid, med=f[np.searchsorted(cum, 0.5)], r85=f[np.searchsorted(cum, 0.85)], over300=speaker,
        attack=env.argmax() / fs * 1000, length=(on[-1] - on[0]) / fs * 1000,
        # A click shows as a first or last sample that is far from zero, or as a jump that the sound does not explain.
        first=abs(x[0]), last=np.abs(x[-3:]).max(), dc=abs(x.mean()), x=x, fs=fs,
    )


def bands(m):
    """A small fingerprint: energy in 12 log bands by 8 time steps, for the likeness check."""
    f, t, s = spectrogram(m["x"], m["fs"], nperseg=512, noverlap=384)
    edges = np.geomspace(60, 14000, 17)
    b = np.stack([s[(f >= a) & (f < c)].sum(0) if ((f >= a) & (f < c)).any() else np.zeros(s.shape[1]) for a, c in zip(edges[:-1], edges[1:])])
    grid = np.linspace(0, 1.0, 41)
    out = np.stack([np.interp(grid, t, r, right=0) for r in b])
    v = np.log10(out / (out.max() + 1e-20) + 1e-4) + 4
    return v.ravel() / np.linalg.norm(v)


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else "build/audio/bank"
    ms = [measure(p) for p in sorted(glob.glob(folder + "/*.wav"))]
    print(f"{'name':18}{'sec':>5}{'peak':>6}{'L100':>7}{'L400':>7}{'cent':>6}{'med':>6}{'r85':>6}{'>300':>6}{'atk':>6}{'len':>6}{'first':>8}{'last':>8}{'dc':>8}")
    for m in ms:
        print(f"{m['name']:18}{m['sec']:5.2f}{m['peak']:6.2f}{m['l100']:7.1f}{m['l400']:7.1f}{m['cent']:6.0f}{m['med']:6.0f}{m['r85']:6.0f}{m['over300']:6.2f}{m['attack']:6.0f}{m['length']:6.0f}{m['first']:8.4f}{m['last']:8.4f}{m['dc']:8.4f}")
    first = [m for m in ms if m["name"].startswith("sfx_") and m["name"].endswith("_0")]
    v = np.stack([bands(m) for m in first])
    sim = v @ v.T
    pairs = sorted(((sim[i, j], first[i]["name"][4:-2], first[j]["name"][4:-2]) for i in range(len(first)) for j in range(i)), reverse=True)
    print("most alike:", ", ".join(f"{a}/{b} {s:.2f}" for s, a, b in pairs[:14]))
    if len(sys.argv) > 2:
        plot(ms, sys.argv[2])


def plot(ms, prefix):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    for kind in ("sfx", "inst"):
        some = [m for m in ms if m["name"].startswith(kind) and (kind == "inst" or m["name"].endswith("_0"))]
        cols = 7
        rows = -(-len(some) // cols)
        fig, ax = plt.subplots(rows, cols, figsize=(cols * 2.7, rows * 2.1))
        for a in ax.flat:
            a.axis("off")
        for a, m in zip(ax.flat, some):
            a.axis("on")
            f, t, s = spectrogram(m["x"], m["fs"], nperseg=512, noverlap=448, nfft=1024)
            a.pcolormesh(t, f, 10 * np.log10(s / s.max() + 1e-9), vmin=-70, vmax=0, cmap="magma", shading="auto")
            a.set_yscale("symlog", linthresh=500)
            a.set_ylim(40, 16000)
            a.set_yticks([100, 500, 2000, 8000], ["100", "500", "2k", "8k"], fontsize=6)
            a.tick_params(axis="x", labelsize=6)
            a.set_title(f"{m['name']}  {m['l100']:.0f} LU", fontsize=8)
        fig.tight_layout()
        fig.savefig(f"{prefix}_{kind}.png", dpi=80)


main()
