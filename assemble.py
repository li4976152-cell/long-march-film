from pathlib import Path
import json, subprocess
from render import cuts

v = [Path("takes") / ("%03d.mp4" % s) for s in cuts[:-1]]
with open("clips.txt", "w") as f:
    for i, k in enumerate(v):
        a = int(k.stem)
        b = int(v[i + 1].stem) if i + 1 < len(v) else 230
        n = int(
            subprocess.check_output(
                [
                    "ffprobe",
                    "-loglevel",
                    "error",
                    "-show_entries",
                    "stream=nb_frames",
                    "-of",
                    "csv=p=0",
                    str(k),
                ]
            ).strip()
        )
        assert n == (b - a) * 24, (k, n)
        print("file '%s'" % k, file=f)
with open("chapters.ffmeta", "w") as f:
    print(
        ";FFMETADATA1\ntitle=一张生死清单｜长征精神\ncomment=长征精神思政微课", file=f
    )
    for a, b, s in [
        (0, 24, "序 · 生死之间"),
        (24, 79, "壹 · 生存"),
        (79, 131, "贰 · 同行"),
        (131, 156, "叁 · 信念"),
        (156, 205, "肆 · 今天的选择"),
        (205, 224, "尾声 · 有些东西，永远不能划掉"),
        (224, 230, "延伸阅读"),
    ]:
        print(
            "[CHAPTER]\nTIMEBASE=1/1000\nSTART=%d\nEND=%d\ntitle=%s"
            % (a * 1000, b * 1000, s),
            file=f,
        )
