#!/bin/bash
# N11 FINAL publish run: the display blend and views show exactly what prints (conductor decision). One command:
#   bash n11/gear/tools/final_run.sh <kit.gcode.3mf> <stl-dir> <handoff.txt> [--out DIR] [--no-render]
# OUT (default n11/publish/gear) is first moved to <OUT>-superseded-YYYYMMDD-HHMM; the master scripts (n11/gear/tools/final/publish) are
# copied to OUT/scripts/n11/gear/publish (W) and run there, logs next to them (this driver -> OUT/scripts/n11/gear/tools, README-rebuild.md
# and DISCLOSURE-kitmatch.md from n11/gear/tools/final -> OUT):
#   mk_inputs (inputs.json for this kit) -> mk_swap (handoff rows re-hashed, kit sha = handoff) -> prep_pose, check_stand, check_table
#   -> mk_display_inputs --refs -> kit_rows (EVERY blend object = its kit print STL registered rigidly into the body frame; deviation per
#   part vs its body-frame reference; KIT-ROWS + controls) -> verify_inputs (INPUT SHA CHECK) -> mk_display_inputs (kit rows as sources)
#   -> build_display (AirbusA380.blend: Stand 14.88 on s3c with the bogies rear-low at the d9 stops, Table with 22 tyres down; opens in
#   Stand) -> verify_display + post (G-BLEND-CLEAN) + run_controls -> verify_objects (VERIFY-OBJECTS + controls) -> kit_match (KIT-MATCH
#   must PASS, with its controls) -> [renders: stand heights, 48 views + gear sources, N10 re-render (identity 0), rear-ams-shadow N10/N11
#   + shadow_lum, the 6 boards, the critic tail pair] -> stage_publish_n11 (manifest, publish-files, SHA256SUMS) -> verify_publish_n11
#   (PUBLISH-SET + controls) -> shasum -c. --no-render skips the render block (dry run). Stops at the first failure.
set -euo pipefail
RR=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012
G=$RR/n11/gear
M=$G/tools/final/publish
PY=/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python
BL=/Applications/Blender.app/Contents/MacOS/Blender
N10B=$RR/n10/publish/gear/AirbusA380.blend
N10V=$RR/n10/publish/gear/views
usage() { echo "usage: bash final_run.sh <kit.gcode.3mf> <stl-dir> <handoff.txt> [--out DIR] [--no-render]" >&2; exit 2; }
[ $# -ge 3 ] || usage
KIT=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")
SD=$(cd "$2" && pwd)
HO=$(cd "$(dirname "$3")" && pwd)/$(basename "$3")
shift 3
OUT=$RR/n11/publish/gear
REN=1
while [ $# -gt 0 ]; do
  case "$1" in
    --out) OUT=$2; shift 2 ;;
    --no-render) REN=0; shift ;;
    *) usage ;;
  esac
done
case "$OUT" in /*) ;; *) OUT=$PWD/$OUT ;; esac
OUT=${OUT%/}
case "$OUT" in "$RR"/n10*|/tmp*|/private/tmp*|/var/*) echo "refusing OUT $OUT" >&2; exit 2 ;; esac
[ -f "$KIT" ] && [ -f "$SD/SHA256SUMS" ] && [ -f "$HO" ] || { echo "missing kit, stl-dir/SHA256SUMS or handoff" >&2; exit 2; }
TAG=$(basename "$KIT" .gcode.3mf)
T0=$(date +%s)
WK=$G/finalwork/$TAG$([ $REN = 0 ] && echo -dry || true)
mkdir -p "$WK"
gate() { echo "$*" | tee -a "$WK/gates.txt"; }
: > "$WK/gates.txt"
gate "FINAL-RUN $TAG start $(date '+%Y-%m-%d %H:%M:%S') kit $KIT stl $SD handoff $HO out $OUT render $REN"

# kit sha = the handoff's full sha256 (before anything moves)
HSHA=$(grep -oE "kit [^ ]+\.gcode\.3mf sha256 [0-9a-f]{64}" "$HO" | head -1 | awk '{print $4}')
KSHA=$(shasum -a 256 "$KIT" | awk '{print $1}')
[ -n "$HSHA" ] && [ "$HSHA" = "$KSHA" ] || { gate "KIT-SHA FAIL $KSHA != handoff $HSHA"; exit 1; }
gate "KIT-SHA PASS $TAG $KSHA = handoff"

# move the current OUT aside (dated), fresh OUT with the master scripts. An unfinished run (no SHA256SUMS) is not a publish set: it is
# parked in the work dir and the newest dated superseded publish set is cited instead.
SUPTXT="none (fresh OUT)"
if [ -e "$OUT" ] && [ ! -f "$OUT/SHA256SUMS" ]; then
  PK=$WK/unfinished-$(date +%Y%m%d-%H%M%S)
  mv "$OUT" "$PK"
  gate "UNFINISHED previous run (no SHA256SUMS) $OUT -> $PK"
fi
if [ -e "$OUT" ]; then
  SUP=$OUT-superseded-$(date +%Y%m%d-%H%M)
  [ -e "$SUP" ] && SUP=$SUP-$(date +%S)
  mv "$OUT" "$SUP"
  MOVED="moved by final_run.sh"
else
  SUP=$(ls -d "$OUT"-superseded-[0-9]* 2>/dev/null | sort | tail -1 || true)
  MOVED="moved by an earlier final_run.sh"
fi
if [ -n "${SUP:-}" ] && [ -d "$SUP" ]; then
  BS=$( [ -f "$SUP/AirbusA380.blend" ] && shasum -a 256 "$SUP/AirbusA380.blend" | cut -c1-8 || echo none)
  SS=$( [ -f "$SUP/SHA256SUMS" ] && shasum -a 256 "$SUP/SHA256SUMS" | cut -c1-8 || echo none)
  SUPTXT="${SUP#$RR/} ($MOVED: blend $BS, SHA256SUMS $SS); earlier n11/publish/gear-run10-superseded, gear-run9-superseded"
  gate "SUPERSEDES $SUP ($MOVED: blend $BS, SHA256SUMS $SS)"
fi
W=$OUT/scripts/n11/gear/publish
mkdir -p "$W" "$OUT/views"
cp "$M"/*.py "$M"/*.sh "$M"/cams.json "$M"/inputs.template.json "$W"/
cp "$G/tools/final/DISCLOSURE-kitmatch.md" "$OUT/DISCLOSURE-kitmatch.md"
cp "$G/tools/final/README-rebuild.md" "$OUT/README-rebuild.md"
mkdir -p "$OUT/scripts/n11/gear/tools"
cp "$G/tools/final_run.sh" "$OUT/scripts/n11/gear/tools/final_run.sh"
cd "$W"
step() { local log=$1; shift; if ! "$@" > "$log" 2>&1; then gate "STEP FAIL ($log): $*"; tail -25 "$log" >&2; exit 1; fi; }

step mk_inputs.log $PY mk_inputs.py "$KIT" "$SD" "$HO" "$OUT" "$SUPTXT"
gate "$(tail -1 mk_inputs.log)"
step mk_swap.log $PY mk_swap.py
gate "$(grep -h '^HANDOFF' mk_swap.log)"
step prep_pose.log $PY prep_pose.py
gate "$(grep -h '^THETA CHECK' prep_pose.log | cut -c1-200)"
step check_stand.log $PY check_stand.py
step check_table.log $PY check_table.py
step mk_display_refs.log $PY mk_display_inputs.py --refs
gate "$(grep -h '^REFS' mk_display_refs.log)"
step kit_rows.log $PY kit_rows.py --jobs 6
grep -h "^HANDOFF COUNTERPARTS\|^SAME GEOMETRY\|^DIFFERS\|^NOTE\|^CONTROL" kit-rows.txt | tee -a "$WK/gates.txt"
gate "$(tail -1 kit-rows.txt)"
step verify_inputs.log $PY verify_inputs.py
gate "$(tail -1 verify_inputs.log)"
step mk_display_inputs.log $PY mk_display_inputs.py
step build_display.log $BL -b --factory-startup -P build_display.py -- display-inputs.json
step verify_display.log $BL -b --factory-startup "$OUT/AirbusA380.blend" -P verify_display.py -- display-inputs.json verify-blend.json display-geo.npz
step verify_display_post.log $PY verify_display_post.py
grep -h "^G-BLEND-CLEAN\|^TABLE tyres\|^BLEND " verify_display_post.log | tee -a "$WK/gates.txt"
grep -q "^G-BLEND-CLEAN.*-> PASS$" verify_display_post.log || { gate "G-BLEND-CLEAN not PASS"; exit 1; }
step run_controls.log bash run_controls.sh "$OUT/AirbusA380.blend"
gate "G-BLEND-CLEAN controls: $(tail -1 run_controls.log)"
grep -q "8/8" run_controls.log || { gate "G-BLEND-CLEAN controls not 8/8"; exit 1; }
step verify_objects.log $BL -b --factory-startup "$OUT/AirbusA380.blend" -P verify_objects.py -- objects-manifest.json objects-verify.json
grep -h "^VERIFY-OBJECTS\|^CONTROLS" verify_objects.log | cut -c1-240 | tee -a "$WK/gates.txt"
grep -q "^VERIFY-OBJECTS PASS" verify_objects.log || { gate "VERIFY-OBJECTS not PASS"; exit 1; }
step kit_match.log $PY kit_match.py objects-verify.json "$RR" "$OUT/kit-match.txt"
grep -h "^CONTROL" "$OUT/kit-match.txt" | tee -a "$WK/gates.txt"
gate "$(grep -h '^KIT-MATCH' "$OUT/kit-match.txt")"

step stand_heights_n11.log $BL -b --factory-startup "$OUT/AirbusA380.blend" -P stand_heights.py -- "$W/stand-heights-n11.json"
step stand_heights_n10.log $BL -b --factory-startup "$N10B" -P stand_heights.py -- "$W/stand-heights-n10.json"
gate "N11 $(grep -h '^HEIGHTS' stand_heights_n11.log | cut -c1-150)"
gate "N10 $(grep -h '^HEIGHTS' stand_heights_n10.log | cut -c1-150)"
if [ $REN = 1 ]; then
  SH=$WK/shadow
  mkdir -p "$SH" "$OUT/views/n11/_src/n10"
  step render_views_n11.log $BL -b --factory-startup "$OUT/AirbusA380.blend" -P render_views.py -- "$OUT/views"
  gate "RENDER N11 $(grep -c '^RENDER' render_views_n11.log) lines"
  step render_n10_src.log $BL -b --factory-startup "$N10B" -P render_views.py -- "$OUT/views/n11/_src/n10" side rear plan tail tail-stbd gear-nose gear-body gear-wing stand-side table-side gearside gear626
  gate "RENDER N10 re-render $(grep -c '^RENDER' render_n10_src.log) lines"
  step render_shadow-n11.log $BL -b --factory-startup "$OUT/AirbusA380.blend" -P render_shadow.py -- "$OUT/views/render-cams.json" "$OUT/views/rear-ams-shadow.png" "$W/rear-ams-shadow-depth-n11.json" "$SH/final-n11-noshadow.png"
  step render_shadow-n10.log $BL -b --factory-startup "$N10B" -P render_shadow.py -- "$OUT/views/n11/_src/n10/render-cams.json" "$OUT/views/n11/_src/n10/rear-ams-shadow.png" "$W/rear-ams-shadow-depth-n10.json" "$SH/final-n10-noshadow.png"
  step shadow_lum.log $PY shadow_lum.py "$W" "$OUT" "$N10V" "$SH/final-n11-noshadow.png" "$SH/final-n10-noshadow.png"
  grep -h "^T7 BORE\|^SHADOWS-OFF\|^CONTROL" shadow_lum.log | cut -c1-200 | tee -a "$WK/gates.txt"
  step make_boards_n11.log $PY make_boards_n11.py "$OUT/views"
  step make_critic_pair.log $PY make_critic_pair.py "$OUT/views"
  gate "BOARDS $(ls "$OUT"/views/n11/*.png | wc -l | tr -d ' ') png in views/n11; views $(ls "$OUT"/views/*.png | wc -l | tr -d ' ')"
  step "$WK/stage_publish_n11.log" $PY stage_publish_n11.py "$OUT"
else
  step "$WK/stage_publish_n11.log" $PY stage_publish_n11.py "$OUT" --no-render
fi
gate "$(grep -h '^STAGE' "$WK/stage_publish_n11.log" | cut -c1-240)"
grep -h "^N10 re-render identity" "$WK/stage_publish_n11.log" | cut -c1-300 | tee -a "$WK/gates.txt"
step "$WK/verify_publish_n11.log" $PY verify_publish_n11.py "$OUT"
grep -h "^PUBLISH-SET\|^CONTROL" "$WK/verify_publish_n11.log" | cut -c1-200 | tee -a "$WK/gates.txt"
(cd "$OUT" && shasum -a 256 -c SHA256SUMS > "$WK/shasum-c.out" 2>&1) || { gate "SHASUM-C FAIL"; grep -v ': OK$' "$WK/shasum-c.out" | head >&2; exit 1; }
gate "SHASUM-C $(grep -c ': OK$' "$WK/shasum-c.out") OK, $(grep -vc ': OK$' "$WK/shasum-c.out" || true) not OK"
gate "FINAL-RUN $TAG DONE $(date '+%H:%M:%S') ($(( $(date +%s) - T0 )) s): blend $(shasum -a 256 "$OUT/AirbusA380.blend" | awk '{print $1}') SHA256SUMS $(shasum -a 256 "$OUT/SHA256SUMS" | awk '{print $1}')"
