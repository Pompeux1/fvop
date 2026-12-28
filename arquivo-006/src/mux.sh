#!/bin/bash
# Final encode: rendered frames (_video_KIND.mp4) + mix (_audio_KIND.wav) -> 2-pass H.264 + AAC, under 100 MB.
set -e
KIND=$1; NAME=$2
cd "$(dirname "$0")/../out"
P=/tmp/_x264_${KIND}
ffmpeg -y -v error -i _video_${KIND}.mp4 -an -c:v libx264 -preset slow -b:v 4000k -maxrate 6000k -bufsize 8000k \
  -pix_fmt yuv420p -pass 1 -passlogfile $P -f mp4 /dev/null
ffmpeg -y -v error -i _video_${KIND}.mp4 -i _audio_${KIND}.wav -map 0:v -map 1:a -c:v libx264 -preset slow -b:v 4000k \
  -maxrate 6000k -bufsize 8000k -pix_fmt yuv420p -pass 2 -passlogfile $P -c:a aac -b:a 192k -ar 48000 \
  -movflags +faststart -shortest ${NAME}.mp4
rm -f ${P}*
python3 -c "import sys; sys.path.insert(0, '../src'); import tl; tl.Timeline('${KIND}').write_srt('${NAME}.srt')"
ls -la ${NAME}.mp4 ${NAME}.srt
