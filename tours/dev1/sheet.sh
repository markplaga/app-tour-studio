#!/bin/bash
# usage: sheet.sh clip.webm out.png [fps]  -> contact sheet
f=${3:-0.5}
ffmpeg -v error -y -i "$1" -vf "fps=$f,scale=480:-2,tile=5x6:padding=4:color=white" -frames:v 1 "$2"
