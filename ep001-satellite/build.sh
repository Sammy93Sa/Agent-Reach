#!/bin/sh
set -eu
# One command: sh build.sh   (needs the Lemo-Opuscar library at $LIB, Node, ffmpeg, Python venv of the library)
LIB="$(cd "${LIB:-/root/lemo-opuscar}" && pwd)" || { echo "LIB not found" >&2; exit 1; }
P="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$P/out"
cd "$LIB" || exit 1
LEMO_ANGLE=${LEMO_ANGLE:-swiftshader} node core/render/events.mjs "$P" --size 1080x1920 || exit 1
LEMO_ANGLE=${LEMO_ANGLE:-swiftshader} node core/render/video.mjs "$P" --size 1080x1920 --fps 24 --workers 3 --out "$P/out/video.mp4" || exit 1
LIB="$LIB" "$LIB/.venv/bin/python" "$P/mix.py" || exit 1
cd "$P"
# master: gain to about -14 LUFS, true-peak limiter (ffmpeg 6 under-reports through loudnorm, so plain gain + limiter)
ffmpeg -y -v error -i out/video.mp4 -i out/mix_raw.wav -map 0:v -map 1:a \
  -af "volume=3.6dB,alimiter=limit=0.84:level=disabled:attack=3:release=60" \
  -c:v libx264 -preset medium -crf 26 -maxrate 6M -bufsize 12M -pix_fmt yuv420p -movflags +faststart -c:a aac -b:a 192k -shortest out/ep001-satellite.mp4
"$LIB/.venv/bin/python" "$LIB/core/render/srt.py" subtitles.json subtitles_ar.srt
