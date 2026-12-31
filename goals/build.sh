#!/bin/bash
# WORK dir needs: dl/src.mp4, an/src.wav, img/, fonts/, overlay.html (link). Output: $WORK/final.mp4
set -e; cd "$(dirname "$0")"; export WORK=${WORK:-/tmp/claude-0/s/614036145784/scratchpad/}; J=4
par(){ local p=(); for i in $(seq 0 $((J-1))); do "$@" $i $J & p+=($!); done; for x in "${p[@]}"; do wait $x; done; }
python3 timeline.py; python3 audio.py & A=$!
rm -f $WORK/b/ov/*.png; par node render.js; wait $A; echo "overlays $(ls $WORK/b/ov | wc -l) ${SECONDS}s"
par python3 compose.py; echo "composited ${SECONDS}s"
for i in $(seq 0 $((J-1))); do echo "file 'ch/$i.mp4'"; done > $WORK/b/l.txt
ffmpeg -v error -y -f concat -safe 0 -i $WORK/b/l.txt -i $WORK/b/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -ar 48000 -shortest -movflags +faststart $WORK/final.mp4; echo "done ${SECONDS}s"
