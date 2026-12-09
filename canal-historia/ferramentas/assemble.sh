#!/bin/bash
set -e
B=/tmp/claude-0/s/360893055023/scratchpad/build; BIN=/tmp/claude-0/s/360893055023/scratchpad/bin
for ch in 3 5 6 7 8 10; do
  ls $B/n${ch}_s*.mp4 | sort | sed "s/^/file '/;s/$/'/" > $B/ln$ch.txt
  ffmpeg -loglevel error -y -f concat -safe 0 -i $B/ln$ch.txt -c copy $B/cap${ch}_noaudio.mp4
  python3 $BIN/mix.py $ch $B/cap${ch}_noaudio.mp4 $B/cap${ch}_final.mp4
done
ls $B/hook_s*.mp4 | sort | sed "s/^/file '/;s/$/'/" > $B/lhook.txt
ffmpeg -loglevel error -y -f concat -safe 0 -i $B/lhook.txt -c copy $B/hook_noaudio.mp4
ffmpeg -loglevel error -y -i $B/hook_noaudio.mp4 -i $B/voz_a.mp3 -f lavfi -t 85 -i "anoisesrc=color=brown:amplitude=0.6:seed=3" -filter_complex "[1:a]adelay=300|300,aresample=48000,pan=stereo|c0=c0|c1=c0[v];[2:a]lowpass=f=420,highpass=f=40,volume=-31dB,afade=t=in:d=2,afade=t=out:st=81:d=4,aresample=48000,pan=stereo|c0=c0|c1=c0[w];[v][w]amix=inputs=2:normalize=0:duration=first,apad,atrim=0:85,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]" -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -ar 48000 -shortest $B/gancho_final.mp4
printf "file '%s'\n" $B/gancho_final.mp4 $B/cap1_final.mp4 $B/cap2_final.mp4 $B/cap3_final.mp4 $B/cap4_final.mp4 $B/cap5_final.mp4 $B/cap6_final.mp4 $B/cap7_final.mp4 $B/cap8_final.mp4 $B/cap9_final.mp4 $B/cap10_final.mp4 > $B/lfull.txt
ffmpeg -loglevel error -y -f concat -safe 0 -i $B/lfull.txt -c copy -movflags +faststart /home/user/fvop/canal-historia/01-russia/video-01-russia-completo.mp4
echo ASSEMBLED
