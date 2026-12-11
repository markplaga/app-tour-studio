#!/bin/bash
export HYPERFRAMES_TELEMETRY=0
D=/home/claude/app-tour-studio/tours/dev1
cd $D/tour && npx hyperframes render -o $D/out/raw-tour.mp4 --workers 2 > /tmp/render.log 2>&1
cd $D/short && npx hyperframes render -o $D/out/raw-short.mp4 --workers 2 > /tmp/render_short.log 2>&1
cd $D/out
for pair in "raw-tour.mp4|Animation Studio Tour - draft.mp4" "raw-short.mp4|Animation Studio Short A - draft.mp4"; do
  src="${pair%%|*}"; dst="${pair##*|}"
  m=$(ffmpeg -hide_banner -i "$src" -af loudnorm=I=-14:TP=-1.5:print_format=json -f null - 2>&1 | python3 -c "
import sys,json; t=sys.stdin.read(); d=json.loads(t[t.rindex('{'):]); print(d['input_i'],d['input_tp'],d['input_lra'],d['input_thresh'],d['target_offset'])")
  read I TP LRA TH OFF <<< "$m"
  ffmpeg -v error -y -i "$src" -c:v copy -af "loudnorm=I=-14:TP=-1.5:LRA=11:measured_I=$I:measured_TP=$TP:measured_LRA=$LRA:measured_thresh=$TH:offset=$OFF:linear=true,aresample=48000" -c:a aac -b:a 192k -movflags +faststart "$dst"
done
echo ALLDONE > /tmp/render_all.done
