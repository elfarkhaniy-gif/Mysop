#!/bin/bash
# Render a batch of Shorts from a list file and a folder of background images.
#   ./batch.sh LIST IMAGES_DIR OUT_DIR RECITER HANDLE
# LIST: one "SURAH FROM TO" per line; line N uses image IMAGES_DIR/NN.jpg (01.jpg, 02.jpg, ...).
# Each video is rendered in 4K and also exported as a 1080x1920 Shorts copy.
set -e
cd "$(dirname "$0")"
LIST=$1 IMG=$2 OUT=$3 REC=${4:-maher} H=${5:-}
mkdir -p "$OUT/4k" "$OUT/1080"
n=0
while read -r s a b; do
  [ -z "$s" ] && continue
  n=$((n+1)); nn=$(printf %02d $n)
  [ -f "$IMG/$nn.jpg" ] || { echo "skip $nn (no $IMG/$nn.jpg)"; continue; }
  base="$nn-$(printf %03d $s)_$a-${b:-$a}_$REC"
  [ -f "$OUT/1080/$base.mp4" ] && continue
  python3 make_short.py $s $a ${b:-$a} --reciter "$REC" --handle "$H" --bg "$IMG/$nn.jpg" --4k --out "$OUT/4k/$base.mp4"
  ffmpeg -v error -y -i "$OUT/4k/$base.mp4" -vf scale=1080:1920:flags=lanczos -c:v libx264 -preset slow -crf 18 \
    -pix_fmt yuv420p -r 30 -c:a copy -movflags +faststart "$OUT/1080/$base.mp4"
  echo "done $base"
done < "$LIST"
