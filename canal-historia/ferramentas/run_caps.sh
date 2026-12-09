#!/bin/bash
# renderiza capítulos em segmentos paralelos: run_caps.sh
B=${HN_WORK:-/tmp/hn}/build
enc(){ python3 -I ${HN_WORK:-/tmp/hn}/bin/caps.py frames $1 $2 $3 | ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 30 -i - -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p $B/cap$1_s$4.mp4 && echo "ok cap$1 s$4"; }
export -f enc; export B
printf "%s\n" "1 0 1076 0" "1 1076 2152 1" "1 2152 3228 2" "1 3228 4302 3" "2 0 1449 0" "2 1449 2898 1" "2 2898 4347 2" "2 4347 5796 3" | xargs -P4 -L1 bash -c 'enc $0 $1 $2 $3'
echo ALLDONE
