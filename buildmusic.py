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


def lay(y, pos, pan=0):
    k = int(sr * pos)
    n = min(len(y), N - k)
    if n < 0:
        return
    music[k : k + n, 0] += y[:n] * (1 - pan) ** 0.5
    music[k : k + n, 1] += y[:n] * (1 + pan) ** 0.5


def brown(t, lo, hi):
    noise = rng.normal(0, 1, len(t)).astype("f")
    y = sig.sosfilt(
        sig.butter(2, [lo, hi], fs=sr, btype="bandpass", output="sos"), noise
    ).astype("f")
    return y / rms(y)


def ring(pos, n, v=0.03, d=3.6, pan=0, style="lute"):
    t = span(d)
    f = 440 * 2 ** ((n - 69) / 12)
    w = t * 2 * pi * f
    if style == "lute":
        y = (1 - np.exp(-t * 146)) * (
            np.sin(w) * np.exp(-t * 5.4 / d)
            + 0.42 * np.sin(2.0006 * w + 0.2) * np.exp(-t * 8 / d)
            + 0.24 * np.sin(3.002 * w + 0.4) * np.exp(-t * 11 / d)
            + 0.105 * np.sin(4.017 * w) * np.exp(-t * 16 / d)
            + 0.074 * np.sin(w * 6.025) * np.exp(-t * 27 / d)
        )
        y += 0.048 * brown(t, 1700, 5200) * np.exp(-t * 65)
    elif style == "bell":
        y = (
            (
                np.sin(w)
                + 0.32 * np.sin(2.008 * w)
                + 0.19 * np.sin(3.98 * w)
                + 0.068 * np.sin(w * 6.31)
            )
            * (1 - np.exp(-t * 50))
            * np.exp(-t * 6 / d)
        )
    else:
        y = 0
        for i, k in enumerate([0.9977, 1.0011, 1.0034]):
            u = (
                w * k
                + 2.4 * i
                + np.sin(t * 31 + i) * 0.090
                + np.sin(t * 8.4 + i) * 0.25
            )
            y += (
                np.sin(u)
                + 0.28 * np.sin(2 * u)
                + 0.125 * np.sin(3 * u)
                + 0.064 * np.sin(4 * u)
                + 0.038 * np.sin(5 * u)
            ) * 0.53
        y *= (
            np.minimum(1, t / 1.55)
            * np.minimum(1, (d - t) / 1.67)
            * (0.81 + 0.19 * np.sin(t * 2.9))
        )
    lay(y * v, pos, pan)


def chord(pos, ns, d=6, v=0.014):
    for j, n in enumerate(ns):
        ring(
            pos + j * 0.06,
            n,
            v * [1, 0.8, 0.63, 0.6][j],
            d,
            [-0.12, 0.45, -0.4, 0.05][j],
            "strings",
        )


patterns = [
    (
        0,
        24,
        1.02,
        [
            62,
            69,
            74,
            None,
            76,
            74,
            69,
            None,
            67,
            69,
            62,
            None,
            59,
            62,
            66,
            69,
            None,
            66,
            64,
            None,
        ],
        0.031,
    ),
    (
        24,
        42,
        0.95,
        [59, None, 62, 66, None, 64, 62, 57, None, 59, None, 54, None, 52, None, 47],
        0.027,
    ),
    (
        43,
        67,
        0.89,
        [
            64,
            None,
            66,
            69,
            71,
            None,
            69,
            None,
            66,
            64,
            62,
            None,
            59,
            None,
            62,
            59,
            57,
            None,
            54,
        ],
        0.023,
    ),
    (67, 79, 0.86, [62, 66, 69, None, 71, None, 74, 69, None, 62], 0.028),
    (
        79,
        102,
        1.18,
        [
            71,
            None,
            74,
            78,
            76,
            None,
            74,
            71,
            69,
            None,
            66,
            None,
            64,
            62,
            None,
            59,
            None,
        ],
        0.024,
    ),
    (103, 110, 1.75, [59, 54, 47], 0.023),
    (119, 131, 1.13, [62, 69, 74, None, 76, 74, None, 69, 62], 0.034),
    (
        131,
        156,
        0.73,
        [
            59,
            62,
            64,
            66,
            None,
            69,
            71,
            None,
            74,
            76,
            74,
            71,
            69,
            None,
            74,
            69,
            67,
            66,
            None,
            64,
            62,
            None,
        ],
        0.029,
    ),
    (
        156,
        184,
        0.8,
        [62, 64, 66, 69, None, 66, 64, None, 59, None, 62, 66, 69, None, 67, 62],
        0.024,
    ),
    (184, 195, 1.06, [57, 62, 66, 69, 67, None, 64, 62, None], 0.025),
    (
        205,
        224,
        0.83,
        [
            62,
            69,
            74,
            None,
            76,
            74,
            69,
            None,
            67,
            69,
            71,
            74,
            76,
            78,
            None,
            76,
            74,
            69,
            None,
            62,
            None,
        ],
        0.034,
    ),
]
for start, end, step, m, vol in patterns:
    for j, pos in enumerate(np.arange(start + 0.32, end - 0.4, step)):
        if m[j % len(m)] is None:
            continue
        n = m[j % len(m)]
        ring(
            pos + rng.uniform(-0.025, 0.025),
            n,
            vol * rng.uniform(0.76, 1.19),
            3.1 + 0.48 * sin(j * 2.3),
            0.26 * sin(j * 13),
        )
        if j % 4 == 0:
            ring(pos + 0.008, n - 12, vol * 0.73, 4.6, -0.11)
        if j in [2, 14] and start in [0, 119, 131, 205]:
            ring(pos + 0.05, n + 12, vol * 0.18, 3.1, 0.36, "bell")
A = [38, 45, 54, 62]
B = [35, 42, 50, 57]
C = [31, 43, 50, 59]
D = [33, 45, 52, 61]
E1 = [40, 47, 55, 62]
for start, end, pulse, seq, v in [
    (0, 24, 6, [A, B, C, D], 0.019),
    (24, 43, 6.3, [B, E1, B], 0.016),
    (43, 67, 6, [E1, B, C, D], 0.018),
    (67, 79, 6, [A, B], 0.015),
    (79, 103, 6, [C, A, E1, B], 0.015),
    (102, 109, 6, [B], 0.011),
    (118.8, 131, 6, [A, C], 0.016),
    (131, 156, 4.1, [B, C, D, A, C, A], 0.024),
    (156, 184, 5.6, [A, C, B, D, C], 0.016),
    (184, 194, 5, [C, A], 0.013),
    (204.8, 225, 5, [A, C, D, A], 0.023),
]:
    for i, ns in enumerate(seq):
        chord(start + pulse * i, ns, pulse + 1.85, v)
for a, n in [
    (0, 86),
    (12, 78),
    (24, 62),
    (43, 76),
    (67, 69),
    (79, 83),
    (89.9, 90),
    (119.4, 78),
    (148, 86),
    (156, 78),
    (184, 81),
    (195.9, 74),
    (204.8, 86),
    (211.4, 78),
    (224.3, 86),
]:
    ring(a + 0.03, n, 0.016 if n > 76 else 0.024, 4.6, 0.32, "bell")
chord(223.5, A, 6, 0.017)
for a, n in [(224, 50), (224.4, 57), (224.8, 66), (225, 74)]:
    ring(a, n, 0.023, 4.8, 0.05)
print("score", rms(music), flush=True)


def ambience(start, stop, lo, hi, amp):
    t = span(stop - start)
    gain = np.minimum(1, t / 1.6) * np.minimum(1, (stop - start - t) / 1.6)
    for pan, k in [(-0.74, 0), (0.74, 1)]:
        lay(
            brown(t, lo, hi)
            * gain
            * (0.63 + 0.18 * np.sin(0.71 * t + k) + 0.16 * np.sin(1.34 * t + 0.6 * k))
            * 0.8
            * amp,
            start,
            pan,
        )


ambience(0, 13, 100, 582, 0.007)
ambience(25, 44, 91, 681, 0.007)
ambience(30, 44, 380, 2020, 0.007)
ambience(41.8, 57.7, 139, 720, 0.022)
ambience(42, 56, 769, 1658, 0.006)
ambience(53.8, 68.7, 130, 971, 0.009)
ambience(108, 120, 144, 695, 0.0058)
ambience(130, 156, 113, 768, 0.0075)
ambience(173.2, 185, 75, 703, 0.007)
ambience(210, 224, 118, 754, 0.0083)
for start, end in [(0, 11.6), (24, 67), (131, 156), (211, 223)]:
    for j, a in enumerate(np.arange(start + 0.35, end, 0.78)):
        t = span(0.42)
        z = 0.6 + 0.4 * sin(j * 0.8) ** 2
        y = (
            np.exp(-t * 18)
            * (1 - np.exp(-t * 137))
            * (brown(t, 55, 180) * 0.032 + brown(t, 700, 3000) * 0.008)
            + brown(t, 180, 1250) * np.exp(-(((t - 0.129) / 0.053) ** 2)) * 0.008
        )
        lay(y * z, a + 0.04 * sin(j), 0.25 if j % 2 else -0.25)
for a in [11.91, 23.9, 119.14, 156.22, 162.13, 184.11, 195.95]:
    t = span(0.85)
    y = (brown(t, 590, 8100) * 0.007 + brown(t, 183, 1107) * 0.012) * (
        np.exp(-(((t - 0.21) / 0.13) ** 2))
        + 0.53 * np.exp(-(((t - 0.43) / 0.081) ** 2))
    )
    lay(y, a, 0.19)
for a in [120.5, 124.7, 125.8, 167.8, 170.8]:
    t = span(0.7)
    y = (
        brown(t, 1400, 5400)
        * 0.009
        * np.sin(t * pi / 0.7) ** 2
        * (0.54 + 0.46 * np.cos(15 * t))
    )
    lay(y, a, 0.23)
# chamber
for ch in range(2):
    t = span(1.91)
    ir = (
        rng.normal(0, 1, len(t)).astype("f")
        * np.exp(-4.33 * t)
        * np.minimum(1, t / 0.042)
    )
    ir[: E(0.024)] = 0
    ir *= 0.25 / np.sqrt(np.sum(ir * ir))
    music[:, ch] += sig.oaconvolve(music[:, ch], ir)[:N]
print("music and wind", rms(music), flush=True)
np.save("scoredata.npy", music)
