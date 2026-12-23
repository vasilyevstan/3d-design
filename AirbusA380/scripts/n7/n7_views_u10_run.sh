#!/bin/bash
# N7 u10 views pipeline: the views-u9 pipeline on the as-seated u10 stand units, plus u9-vs-u10 diff boards (BLG, WLG, NLG).
# Headless Blender only (-b); reads the published repo blend, never writes the repo.
# usage: bash n7_views_u10_run.sh SEATS_JSON "SOURCE_KIND" [UNITS_DIR]   (UNITS_DIR default R/u10/units; V10=DIR overrides R/views-u10)
set -u
R=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1
B=/Applications/Blender.app/Contents/MacOS/Blender
REPO=/Users/stanvasilyev/projects/pet/3d_design/AirbusA380/AirbusA380.blend
RV=/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/A380-c3/review-N7
P1=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/t1/handoff/N6-P1-TF5
V=${V10:-$R/views-u10}
S=$R/src/scripts
SEATS=$1
KIND=$2
UNITS=${3:-$R/u10/units}
V9=$R/views-u9
U9S=$V9/u9-seated
U9D=$R/u9/units
D5=$R/stand/d5.json
step() { echo "STEP $1 rc $2"; }

mkdir -p "$V"
rm -rf "$V/u10-seated" "$V/raw" "$V/diff-u9" "$V/diff-u9-at-u10-seats"
python3 "$S/n7_views_u9_seats.py" seats "$SEATS" "$KIND" "$UNITS" u10 "$V/seats-used.json" > "$V/seats.log" 2>&1; step seats $?
python3 "$S/n7_a6_seated.py" "$UNITS" "$V/u10-seated" "$SEATS" > "$V/seated.log" 2>&1; step seated $?
"$B" -b --factory-startup "$REPO" --python-exit-code 1 -P "$S/n7_blend_pose.py" -- "$V/AirbusA380-N7.blend" --units "$V/u10-seated" \
  --stand "$D5" --cams "$RV/cams.json" --p1 "$P1" --p1-label "N6 P1" > "$V/pose.log" 2>&1; step pose $?
"$B" -b --factory-startup "$V/AirbusA380-N7.blend" --python-exit-code 1 -P "$S/n7_views_u7_angles.py" -- "$V/u10-seated" "$D5" \
  "$V/angles.json" > "$V/angles.log" 2>&1; step angles $?
"$B" -b --factory-startup "$REPO" --python-exit-code 1 -P "$S/n7_views_u7_render.py" -- "$V/raw" before "$RV/cams.json" \
  "$V/angles.json" > "$V/render-before.log" 2>&1; step render-before $?
"$B" -b --factory-startup "$V/AirbusA380-N7.blend" --python-exit-code 1 -P "$S/n7_views_u7_render.py" -- "$V/raw" after "$RV/cams.json" \
  "$V/angles.json" > "$V/render-after.log" 2>&1; step render-after $?
python3 "$S/n7_views_u10_compose.py" "$V" "$RV" "u10 as-seated" "N6 P1" > "$V/compose.log" 2>&1; step compose $?
"$B" -b --factory-startup "$V/AirbusA380-N7.blend" --python-exit-code 1 -P "$S/n7_views_u9_verify.py" -- "$V/u10-seated" "$UNITS" "$D5" \
  "$V/seats-used.json" "$P1" "N6 P1" > "$V/verify-blend.log" 2>&1; step verify $?
# Controls for the critic's diff boards, same pipeline (scratch blends deleted after the render):
#   diff-u9              u9 as-seated (views-u9/u9-seated, u9 G-JOINT seats): the boards' left side; must equal views-u9/raw
#   diff-u9-at-u10-seats u9 design units at the u10 seats: splits the u9 -> u10 change into seat and geometry
ctl() {  # ctl NAME SEATED_UNITS
  local L=$V/$1
  "$B" -b --factory-startup "$REPO" --python-exit-code 1 -P "$S/n7_blend_pose.py" -- "$L/scratch.blend" --units "$2" \
    --stand "$D5" --cams "$RV/cams.json" --p1 "$P1" --p1-label "N6 P1" > "$L/pose.log" 2>&1; step "pose-$1" $?
  "$B" -b --factory-startup "$L/scratch.blend" --python-exit-code 1 -P "$S/n7_views_u7_render.py" -- "$L/raw" after "$RV/cams.json" \
    > "$L/render-after.log" 2>&1; step "render-$1" $?
  rm -f "$L/scratch.blend" "$L/scratch.blend1"
}
L=$V/diff-u9
mkdir -p "$L"
python3 "$S/n7_views_u9_seats.py" units "$U9S" "u9 as-seated (views-u9/u9-seated, u9 G-JOINT absolute_offset)" "$U9D" u9 \
  "$L/seats-used.json" > "$L/seats.log" 2>&1; step seats-u9 $?
ctl diff-u9 "$U9S"
L=$V/diff-u9-at-u10-seats
mkdir -p "$L"
python3 "$S/n7_a6_seated.py" "$U9D" "$L/u9-at-u10-seats" "$SEATS" > "$L/seated.log" 2>&1; step seated-u9-at-u10 $?
python3 "$S/n7_views_u9_seats.py" units "$L/u9-at-u10-seats" "u9 design units at the u10 seats (seat / geometry split)" "$U9D" u9 \
  "$L/seats-used.json" > "$L/seats.log" 2>&1; step seats-u9-at-u10 $?
ctl diff-u9-at-u10-seats "$L/u9-at-u10-seats"
python3 "$S/n7_views_u10_diff.py" "$V" "$V9" "$V/u10-seated" "$U9S" "$UNITS" "$U9D" > "$V/diff.log" 2>&1; step diff $?
shasum -a 256 "$V/AirbusA380-N7.blend"
echo DONE
