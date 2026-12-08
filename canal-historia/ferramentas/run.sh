#!/bin/bash
S=/tmp/claude-0/s/360893055023/scratchpad
TOT=2550; N=4; CH=$(( (TOT+N-1)/N ))
for i in $(seq 0 $((N-1))); do
  a=$((i*CH)); b=$(( (i+1)*CH )); [ $b -gt $TOT ] && b=$TOT
  ( python3 -I $S/bin/render.py frames $a $b | ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 30 -i - -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p $S/build/seg$i.mp4 ) &
done
wait
printf "file '%s'\n" $S/build/seg0.mp4 $S/build/seg1.mp4 $S/build/seg2.mp4 $S/build/seg3.mp4 > $S/build/segs.txt
ffmpeg -loglevel error -y -f concat -safe 0 -i $S/build/segs.txt -c copy $S/build/video_noaudio.mp4
echo RENDER_DONE
