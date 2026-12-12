# 一张生死清单

![片头，红军队伍沿山脊向前行进](cover.jpg)

如果干粮只剩最后一口，身边的战友却走不动了，你会怎么选？

这部 3 分 50 秒的课堂动画围绕一张清单展开。Python 和 Skia 逐帧绘制山岭、风雪、行军队伍和搪瓷碗，NumPy 与 SciPy 合成配乐和环境声，FFmpeg 输出带中文字幕和章节的 1080p MP4。全片 24 帧每秒，共 5520 帧。

## 从源码生成影片

建议使用 Debian 或 Ubuntu、Python 3.12 和带 libx264 编码器的 FFmpeg。请在项目根目录执行以下命令。

```bash
sudo apt install ffmpeg fonts-noto-cjk fonts-dejavu-core python3-venv
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
bash build.sh
```

成片为 `long-march.mp4`。脚本会重新生成同名输出及中间文件。制片所用的 35 段合成女声保存在 `selected/`，常规构建无需下载语音模型。若系统字体路径不同，请在 `film.py` 开头调整字体路径和 TTC 索引。

## 修改与预览

| 时间 | 内容 |
|---|---|
| 00:00 | 行军清单与第一次选择 |
| 00:24 | 湘江、夹金山与松潘草地 |
| 01:19 | 同行与课文《金色的鱼钩》 |
| 02:11 | 信念与胜利会师 |
| 02:36 | 今天的选择与九秒书写时间 |
| 03:25 | 尾声与延伸阅读 |

- 在 `film.py` 修改绘图和画面文字。在 `render.py` 调整分镜、叠化和编码。
- `lines.txt` 每行依次为起始秒数、结束秒数和不含空格的字幕。第 1 行对应 `selected/00.wav`。修改文字时请同步替换对应的 44.1 kHz 单声道浮点 WAV。
- `buildmusic.py` 生成器乐和环境音，`remix.py` 对齐配音并降低说话期间的伴奏音量，`assemble.py` 检查片段帧数并生成章节。
- 单独预览雪山镜头可执行 `mkdir -p takes && python render.py 43`。已有全部片段时，执行 `bash build.sh --reuse-video` 可复用画面并更新音轨。修改画面或字幕后要重绘受影响的片段和紧随其后的转场。

## 可选配音流程

下载并解压 [MeloTTS 中文模型](https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/vits-melo-tts-zh_en.tar.bz2) 到项目根目录，保留目录名 `vits-melo-tts-zh_en`。运行以下命令试听第 1 段的新版本。

```bash
python -m pip install sherpa-onnx==2.0.4
python narration.py 0
ffplay -nodisp -autoexit new-voice/00.wav
```

省略编号可重生成全部配音。新音频具有随机性，检查发音和时长后再替换 `selected/` 中的文件。仓库未包含模型权重。

## 素材说明

片中清单为课堂设问，历史画面为程序绘制。同行段落改述自课文《金色的鱼钩》。历史延伸阅读为《中国共产党历史》第一卷。

随附的 [Ma Shan Zheng](https://github.com/google/fonts/tree/main/ofl/mashanzheng) 字体保存为 `brush.ttf`，授权见 [OFL.txt](OFL.txt)。该授权仅适用于字体。配音使用 [MeloTTS](https://github.com/myshell-ai/MeloTTS) 与 [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) 在本地合成。
