import numpy as np, os, math
from scipy.io import wavfile as wav
from scipy import signal as sig
from math import sin, cos, pi

sr = 44100
N = 230 * sr
rng = np.random.default_rng(3642)
music = np.zeros((N, 2), np.float32)
spoken = np.zeros(N, np.float32)
env = np.ones(N, np.float32)


def E(t):
    return int(t * sr)


def span(d):
    return np.arange(E(d), dtype=np.float32) / sr


def rms(x):
    return (np.mean(x * x) + 1e-11) ** 0.5


music = np.load("scoredata.npy")
for i, line in enumerate(open("lines.txt")):
    a, b, words = line.strip().split()
    a = float(a)
    b = float(b)
    rate, x = wav.read("selected/%02d.wav" % i)
    assert rate == sr
    x = sig.sosfilt(sig.butter(2, 82, btype="highpass", fs=sr, output="sos"), x).astype(
        "f"
    )
    x = x * (0.126 / rms(x))
    x = np.tanh(x * 1.26) * 0.83
    L = len(x)
    u = E(a + min(0.64, max(0.16, (b - a - L / sr) * 0.36)))
    x[:650] *= np.linspace(0, 1, 650)
    x[-750:] *= np.linspace(1, 0, 750)
    spoken[u : u + L] = x
    env[u : u + L] = 0.65
    assert u + L < E(b) + 500
for ch in range(2):
    t = span(0.26)
    ir = rng.normal(0, 1, len(t)).astype("f") * np.exp(-22 * t)
    ir[: E(0.022)] = 0
    ir *= 0.056 / np.sqrt(np.sum(ir * ir))
    music[:, ch] += sig.oaconvolve(spoken, ir)[:N]
e = np.interp(
    np.arange(0, N), np.arange(0, N, 441), sig.savgol_filter(env[::441], 85, 2)
).astype("f")
music *= e[:, None]
music[-E(2) :] *= np.linspace(1, 0, E(2))[:, None]
music[: E(0.52)] *= np.linspace(0, 1, E(0.52))[:, None]
print("levels before limiter", rms(spoken), rms(music))
total = music + spoken[:, None]
total = np.tanh(total * 1.18) * 0.927
print("peak and rms", np.max(abs(total)), rms(total))
wav.write("mix.wav", sr, (total * 32767).astype("int16"))
