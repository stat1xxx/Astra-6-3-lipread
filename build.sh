#!/usr/bin/env bash
# ASTRA 6.3 — full pipeline: source clip -> finished 1920x1080 video with original audio
# usage: ./build.sh source.mp4 START_SEC [OUT.mp4]
set -euo pipefail

SRC="$1"            # source clip (any resolution)
START="${2:-0}"     # second in the source where the scene starts
OUT="${3:-astra_lipread.mp4}"

# 1. Crop the two speakers out of the broadcast frame (cuts channel logos / lower thirds)
#    and fit the left panel (1150x1080). Adjust crop=W:H:X:Y for your clip.
CROP="${CROP:-603:566:150:36}"
ffmpeg -loglevel error -y -ss "$START" -i "$SRC" \
  -vf "crop=$CROP,scale=1150:1080:flags=lanczos,unsharp=5:5:0.6" \
  -an -c:v libx264 -preset veryfast -crf 16 -r 30 _crop.mp4

# 2. Track both faces and save the track (left face = A, right face = B; add --swap to flip)
python3 render.py _crop.mp4 0 _unused.mp4 --dry || true
cp /tmp/track.json _track.json

# 3. Render the HUD frame by frame at 30 fps
python3 render.py _crop.mp4 0 _silent.mp4 --trackfile _track.json

# 4. Put the original audio back under the video
ffmpeg -loglevel error -y -i _silent.mp4 -ss "$START" -i "$SRC" -map 0:v -map 1:a -c:v copy \
  -af "afade=t=in:d=0.3,afade=t=out:st=14.2:d=1.2,apad" -c:a aac -b:a 192k -t 17.5 "$OUT"

echo "done -> $OUT"
