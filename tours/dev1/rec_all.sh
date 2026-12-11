#!/bin/bash
cd /home/claude/app-tour-studio/tours/dev1
for c in c01-show c02-why c03-cast c04-stage c05-timeline c07-speed c08-trick c10-record c11-note; do
  python3 ../../tools/cue_runner.py cues/$c.json --out footage 2>&1 | grep -v -E "proxy|ERR_TUNNEL|fonts|Allowed|If you need|Use the Read|Failed to load|page errors" 
done
echo RECDONE
