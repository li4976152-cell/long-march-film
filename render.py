import film as f, numpy as np, sys, subprocess, time, os

cuts = [
    0,
    12,
    24,
    31,
    43,
    55,
    67,
    79,
    92,
    103,
    111,
    119,
    131,
    136,
    142,
    148,
    156,
    162,
    174,
    184,
    196,
    205,
    211,
    224,
    230,
]


def raw(s, t):
    if s in (0, 24, 31, 43, 55, 111, 131, 136, 142, 148, 174, 211):
        f.scenic(s, t, t - s)
    else:
        f.objects(s, t, t - s)


def frame(t):
    i = next(i for i in range(len(cuts) - 1) if cuts[i + 1] > t)
    s = cuts[i]
    d = t - s
    dur = 1.5 if s == 111 else (0.56 if s in (103, 31, 136, 142) else 0.91)
    raw(s, t)
    if i and d < dur:
        if s not in last:
            last.clear()
            last[s] = f.pic(lambda: raw(cuts[i - 1], s - 1 / 24))
        f.put(last[s], a=1 - f.ease(d / dur))
    f.put(f.veil)
    f.caption(t)
    if t > 228.9:
        f.rect(0, 0, f.W, f.H, f.alpha("0f1f20", f.fade(t, 228.9, 1)))
    f.g.flush()


last = {}
if __name__ == "__main__":
    f.setup()
    for s in map(int, sys.argv[1:]):
        m = cuts[cuts.index(s) + 1]
        now = time.time()
        cmd = (
            "ffmpeg -nostdin -loglevel error -y -f rawvideo -pixel_format bgra -video_size 1920x1080 -framerate 24 -i - -an -c:v libx264 -threads 2 -preset veryfast -crf 18 -g 72 -pix_fmt yuv420p -vf scale=out_color_matrix=bt709 -colorspace bt709 -color_trc bt709 -color_primaries bt709".split()
            + ["takes/%03d.mp4" % s]
        )
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        for n in range(s * 24, m * 24):
            frame(n / 24)
            p.stdin.write(f.arr)
        p.stdin.close()
        assert p.wait() == 0
        print(s, "to", m, "elapsed", round(time.time() - now, 2), flush=True)
