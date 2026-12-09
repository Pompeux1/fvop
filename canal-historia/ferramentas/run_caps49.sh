#!/bin/bash
B=${HN_WORK:-/tmp/hn}/build
enc(){ python3 -I ${HN_WORK:-/tmp/hn}/bin/caps.py frames $1 $2 $3 | ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 30 -i - -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p $B/cap$1_s$4.mp4 && echo "ok cap$1 s$4"; }
export -f enc; export B
printf "%s\n" "4 0 852 0" "4 852 1704 1" "9 0 1215 0" "9 1215 2430 1" | xargs -P4 -L1 bash -c 'enc $0 $1 $2 $3'
echo ALLDONE
