"""Regenerate selected Mandarin cues into a staging directory for review."""

import sys
from pathlib import Path
import sherpa_onnx as so
import numpy as np
from scipy.io import wavfile

base = Path("vits-melo-tts-zh_en")
out = Path("new-voice")
out.mkdir(exist_ok=True)
lex = (base / "lexicon.txt").read_text().replace("嚼 j ve 2 2", "嚼 j iao 2 2")
engines = {}


def engine(marked):
    if marked in engines:
        return engines[marked]
    data = lex
    if marked:
        # Two input placeholders stand for pauses in this particular voice.
        data = data.replace("呐 n a 4 4", "呐 _ , 0 0").replace("喔 OO o 1 1", "喔 , 0")
    target = out / f"lexicon-{int(marked)}.txt"
    target.write_text(data)
    vits = so.OfflineTtsVitsModelConfig(
        model=str(base / "model.onnx"),
        lexicon=str(target),
        tokens=str(base / "tokens.txt"),
        dict_dir=str(base / "dict"),
        noise_scale=0.52,
        noise_scale_w=0.51,
    )
    cfg = so.OfflineTtsConfig(
        model=so.OfflineTtsModelConfig(vits=vits, num_threads=2),
        rule_fsts="" if marked else str(base / "new_heteronym.fst"),
    )
    engines[marked] = so.OfflineTts(cfg)
    return engines[marked]


requested = set(map(int, sys.argv[1:]))
for i, line in enumerate(Path("lines.txt").read_text().splitlines()):
    if requested and i not in requested:
        continue
    start, end, text = line.split()
    emphasis = i in {1, 6, 18, 28, 29}
    marked = emphasis or i in {2, 11, 14, 26, 31, 32, 33}
    smooth = marked or i in {7, 9, 10, 13, 23, 30}
    speed = (
        0.743
        if emphasis
        else 0.80
        if marked
        else 0.739
        if i in {17, 34}
        else 0.93
        if i == 27
        else 0.775
    )
    if smooth:
        text = (
            text.replace("《", "")
            .replace("》", "")
            .replace("，", " ")
            .replace("。", " ")
            .replace("、", " ")
            .strip()
        )
        if marked:
            text = "呐" + text.replace(" ", "喔")
            if emphasis:
                for a, b in [
                    ("突破", "湘江"),
                    ("老班长", "倒下"),
                    ("走访时", "答应"),
                    ("身边的战友", "却"),
                ]:
                    text = text.replace(a + b, a + "喔" + b)
        else:
            text = "，" + text
        text += "。"
    wav = engine(marked).generate(text, sid=0, speed=speed)
    sr = wav.sample_rate
    x = np.asarray(wav.samples, np.float32)
    active = np.where(abs(x) > (0.006 if smooth else 0.009))[0]
    x = x[
        max(active[0] - int(sr * (0.13 if smooth else 0.07)), 0) : active[-1]
        + int(sr * (0.14 if smooth else 0.13))
    ]
    wavfile.write(out / f"{i:02d}.wav", sr, x)
    print(
        i,
        round(len(x) / sr, 2),
        "s",
        "check length" if len(x) / sr + 0.16 > float(end) - float(start) else "ok",
    )
