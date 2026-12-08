#!/bin/bash
enc(){ python3 -I ${HN_WORK:-/tmp/hn}/bin/render3.py frames $1 $2 | ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 30 -i - -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p ${HN_WORK:-/tmp/hn}/build/v3seg$3.mp4; }
enc 0 640 0 & enc 640 1280 1 & enc 1280 1920 2 & enc 1920 2550 3 & wait
printf "file '%s'\n" ${HN_WORK:-/tmp/hn}/build/v3seg0.mp4 ${HN_WORK:-/tmp/hn}/build/v3seg1.mp4 ${HN_WORK:-/tmp/hn}/build/v3seg2.mp4 ${HN_WORK:-/tmp/hn}/build/v3seg3.mp4 > ${HN_WORK:-/tmp/hn}/build/v3segs.txt
ffmpeg -loglevel error -y -f concat -safe 0 -i ${HN_WORK:-/tmp/hn}/build/v3segs.txt -c copy ${HN_WORK:-/tmp/hn}/build/video3_noaudio.mp4
ffmpeg -loglevel error -y -i ${HN_WORK:-/tmp/hn}/build/video3_noaudio.mp4 -i ${HN_WORK:-/tmp/hn}/build/voz_a.mp3 -f lavfi -t 85 -i "anoisesrc=color=brown:amplitude=0.6:seed=3" -filter_complex "[1:a]adelay=300|300,aresample=48000,pan=stereo|c0=c0|c1=c0[v];[2:a]lowpass=f=420,highpass=f=40,volume=-31dB,afade=t=in:d=2,afade=t=out:st=81:d=4,aresample=48000,pan=stereo|c0=c0|c1=c0[w];[v][w]amix=inputs=2:normalize=0:duration=first,apad,atrim=0:85,loudnorm=I=-14:TP=-1.5:LRA=11[a]" -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -shortest /home/user/fvop/canal-historia/01-russia/previa-v3-gancho.mp4
echo DONE
