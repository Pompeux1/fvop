#!/bin/bash
B=/tmp/claude-0/s/360893055023/scratchpad/build
enc(){ # kind ch a b out
  if [ "$1" = hook ]; then python3 -I /tmp/claude-0/s/360893055023/scratchpad/bin/render3.py frames $3 $4; else python3 -I /tmp/claude-0/s/360893055023/scratchpad/bin/caps2.py frames $2 $3 $4; fi \
  | ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 30 -i - -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p $B/$5.mp4 && echo "ok $5 $(date +%T)"; }
export -f enc; export B
python3 - > $B/jobs.txt <<'PY'
N = {'3': 5190, '5': 5166, '6': 4188, '7': 2928, '8': 3912, '10': 1878}
jobs = []
for ch, n in N.items():
    k = 0
    for a in range(0, n, 700):
        jobs.append(('cap', ch, a, min(a + 700, n), f'n{ch}_s{k:02d}')); k += 1
for k, a in enumerate(range(0, 2550, 640)):
    jobs.append(('hook', '0', a, min(a + 640, 2550), f'hook_s{k:02d}'))
for j in jobs: print(*j)
PY
cat $B/jobs.txt | xargs -P4 -L1 bash -c 'enc $0 $1 $2 $3 $4'
echo ALLDONE $(date +%T)
