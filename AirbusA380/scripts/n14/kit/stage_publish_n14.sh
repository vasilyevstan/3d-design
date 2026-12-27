#!/bin/bash
# Stage the N14 publish (repo N12 layout) into R14/publish/AirbusA380 from a packed kit. One command; re-runnable.
#   ./stage_publish_n14.sh                         -> stage kit-n14 (as built)
#   G1W_SRC=<final-a5 sliced.3mf> [G1W_PLATE=1] [GEAR_HASHES=<hashes.txt>] [TAG=n14a5] ./stage_publish_n14.sh
#       -> pack_n14.sh packs kit-TAG with the G1W swap (all kit gates + controls), then the stage re-extracts stl/, editable-3mf/, data, views.
# Renders (stand/table views) are made once from R14/blend/AirbusA380.blend into R14/publish/renders (the G1W swap is a slicer-only change).
set -euo pipefail
K=$(cd "$(dirname "$0")" && pwd); R=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012; R14=$R/n14
PY=$R/n13/gear/venv/bin/python; BL=/Applications/Blender.app/Contents/MacOS/Blender
OUT=${PUB:-$R14/publish/AirbusA380}; RND=$R14/publish/renders
if [ -n "${G1W_SRC:-}" ]; then
  TAG=${TAG:-n14a5}
  if [ ! -e "$R14/kit/kit-$TAG.gcode.3mf" ]; then
    (cd "$K" && TAG=$TAG G1W_SRC="$G1W_SRC" G1W_PLATE=${G1W_PLATE:-1} ./pack_n14.sh) || { echo "PACK FAILED"; exit 1; }
  else
    echo "kit-$TAG exists: reusing its pack and gate logs ($(cut -c1-16 $R14/kit/kit-$TAG.sha256))"
  fi
else
  TAG=${TAG:-n14}
fi
mkdir -p "$RND"
if [ ! -s "$RND/stand-ams.png" ] || [ ! -s "$RND/table-side-ams.png" ]; then
  "$BL" -b --factory-startup "$R14/blend/AirbusA380.blend" --python-exit-code 1 -P "$K/render_views_n14.py" -- "$RND" stand stand-side table-side > "$RND/render.log" 2>&1
fi
[ -s "$RND/owner-gear-crop-N12-N14.png" ] || python3 "$K/mk_gear_crop_n14.py" "$RND/owner-gear-crop-N12-N14.png"
"$PY" "$K/stage_publish_n14.py" "$TAG" "$OUT" "$RND" | tee "$R14/publish/stage-$TAG.log"
rc=${PIPESTATUS[0]}
echo "$(date '+%H:%M') staged $TAG -> $OUT rc $rc" >> $R14/publish/progress.txt
exit $rc
