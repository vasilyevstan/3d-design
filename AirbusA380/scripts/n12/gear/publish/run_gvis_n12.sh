#!/bin/bash
# N12 G-VIS driver: renders the 14 before/after sets from the N12 display blend (swap_render_n12.py, 3 Blender processes at a time,
# headless, factory startup) into GVIS_DIR, then measures them (gvis_n12.py). usage: run_gvis_n12.sh BLEND GVIS_DIR OUT_TXT BOARD_PNG
set -euo pipefail
BLEND="$1"; GD="$2"; TXT="$3"; BOARD="$4"
HERE="$(cd "$(dirname "$0")" && pwd)"
RR=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012
BL=/Applications/Blender.app/Contents/MacOS/Blender
PY=/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python
R9E=$RR/n10/gear/g1/r9/e/prod; E1=$RR/n12/gear/e1/prod; D3=$RR/n11/gear/d3/prod; D9=$RR/n11/gear/d9/prod; G1V=$RR/n11/gear/d9x/g1v2only/prod
CAMS="gear-nose gear-wing gear-body gearside gear626 table-side"
ALL=$(ls "$E1/stl/body" | sed -n 's/\.stl$//p' | paste -sd, -)
DOORS=WL-leg-upper__fixed__white,WR-leg-upper__fixed__white
bog() { echo "$1-bogie-A__hang__alloy,$1-bogie-A__hang__charcoal,$1-bogie-A__table__alloy,$1-bogie-A__table__charcoal,$1-bogie-B__hang__alloy,$1-bogie-B__hang__charcoal,$1-bogie-B__table__alloy,$1-bogie-B__table__charcoal"; }
rm -rf "$GD"; mkdir -p "$GD"
JOBS="$GD/jobs.txt"
{
  echo "g2-pre $R9E $DOORS"
  echo "g2-post $E1 $DOORS"
  echo "g2-ctl $D3 $DOORS"
  for h in WR WL BR BL; do
    echo "m2-$h-pre $G1V $(bog $h)"
    echo "m2-$h-post $D9 $(bog $h)"
  done
  echo "g1v2-pre $R9E $ALL"
  echo "g1v2-post $G1V $ALL"
  echo "g1v2-post2 $G1V $ALL"
} > "$JOBS"
export BL BLEND GD HERE CAMS
t0=$(date +%s)
xargs -P 3 -L 1 sh -c '"$BL" -b "$BLEND" --factory-startup --python-exit-code 1 -P "$HERE/swap_render_n12.py" -- "$GD/$0" "$1" "$2" $CAMS > "$GD/$0.log" 2>&1 || { echo "G-VIS render set $0 FAILED (see $GD/$0.log)"; exit 255; }' < "$JOBS"
echo "G-VIS renders: $(wc -l < "$JOBS" | tr -d ' ') sets in $(( $(date +%s) - t0 )) s"
"$PY" "$HERE/gvis_n12.py" "$GD" "$TXT" "$BOARD"
