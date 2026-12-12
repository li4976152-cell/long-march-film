#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1
mkdir -p takes
if [[ "${1:-}" != "--reuse-video" ]]; then
  python render.py $(python -c 'from render import cuts; print(*cuts[:-1])')
fi
python assemble.py
python buildmusic.py
python remix.py
ffmpeg -nostdin -loglevel error -y -f concat -safe 0 -i clips.txt -i mix.wav -i chapters.ffmeta \
  -map 0:v:0 -map 1:a:0 -map_metadata 2 -map_chapters 2 -metadata:s:a:0 language=zho \
  -metadata:s:v:0 language=zho -c:v copy -c:a aac -b:a 192k -movflags +faststart -t 230 long-march.mp4
ffprobe -v error -show_entries stream=codec_name,width,height,nb_frames,duration long-march.mp4
