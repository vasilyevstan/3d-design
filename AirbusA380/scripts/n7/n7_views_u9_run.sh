#!/bin/bash
# N7 u9 views pipeline (views-u8 pipeline on the as-seated u9 stand units). Headless Blender only; never writes the repo.
# usage: bash n7_views_u9_run.sh SEATS_JSON "SOURCE_KIND" [UNITS_DIR]   (UNITS_DIR default R/u9/units)
set -u
R=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1
B=/Applications/Blender.app/Contents/MacOS/Blender
REPO=/Users/stanvasilyev/projects/pet/3d_design/AirbusA380/AirbusA380.blend
RV=/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/A380-c3/review-N7
P1=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/t1/handoff/N6-P1-TF5
V=${V9:-$R/views-u9}
S=$R/src/scripts
SEATS=$1
KIND=$2
UNITS=${3:-$R/u9/units}
D5=$R/stand/d5.json
step() { echo "STEP $1 rc $2"; }

mkdir -p "$V"
rm -rf "$V/u9-seated" "$V/raw" "$V/diff-u8fb2"
python3 "$S/n7_views_u9_seats.py" seats "$SEATS" "$KIND" "$UNITS" u9 "$V/seats-used.json" > "$V/seats.log" 2>&1; step seats $?
python3 "$S/n7_a6_seated.py" "$UNITS" "$V/u9-seated" "$SEATS" > "$V/seated.log" 2>&1; step seated $?
"$B" -b --factory-startup "$REPO" --python-exit-code 1 -P "$S/n7_blend_pose.py" -- "$V/AirbusA380-N7.blend" --units "$V/u9-seated" \
  --stand "$D5" --cams "$RV/cams.json" --p1 "$P1" --p1-label "N6 P1" > "$V/pose.log" 2>&1; step pose $?
"$B" -b --factory-startup "$V/AirbusA380-N7.blend" --python-exit-code 1 -P "$S/n7_views_u7_angles.py" -- "$V/u9-seated" "$D5" \
  "$V/angles.json" > "$V/angles.log" 2>&1; step angles $?
"$B" -b --factory-startup "$REPO" --python-exit-code 1 -P "$S/n7_views_u7_render.py" -- "$V/raw" before "$RV/cams.json" \
  "$V/angles.json" > "$V/render-before.log" 2>&1; step render-before $?
"$B" -b --factory-startup "$V/AirbusA380-N7.blend" --python-exit-code 1 -P "$S/n7_views_u7_render.py" -- "$V/raw" after "$RV/cams.json" \
  "$V/angles.json" > "$V/render-after.log" 2>&1; step render-after $?
python3 "$S/n7_views_u9_compose.py" "$V" "$RV" "u9 as-seated" "N6 P1" > "$V/compose.log" 2>&1; step compose $?
"$B" -b --factory-startup "$V/AirbusA380-N7.blend" --python-exit-code 1 -P "$S/n7_views_u9_verify.py" -- "$V/u9-seated" "$UNITS" "$D5" \
  "$V/seats-used.json" "$P1" "N6 P1" > "$V/verify-blend.log" 2>&1; step verify $?
# u8-fb2 as-seated through the same pipeline (scratch blend, deleted after the render) for the critic's diff boards
L=$V/diff-u8fb2
mkdir -p "$L"
python3 "$S/n7_views_u9_seats.py" units "$R/units/u8-fb2-seated" "u8-fb2 G-JOINT residuals (units/u8-fb2-seated)" "$R/units/u8-fb2" u8-fb2 \
  "$L/seats-used.json" > "$L/seats.log" 2>&1; step seats-u8fb2 $?
"$B" -b --factory-startup "$REPO" --python-exit-code 1 -P "$S/n7_blend_pose.py" -- "$L/scratch-u8fb2.blend" --units "$R/units/u8-fb2-seated" \
  --stand "$D5" --cams "$RV/cams.json" --p1 "$P1" --p1-label "N6 P1" > "$L/pose.log" 2>&1; step pose-u8fb2 $?
"$B" -b --factory-startup "$L/scratch-u8fb2.blend" --python-exit-code 1 -P "$S/n7_views_u7_render.py" -- "$L/raw" after "$RV/cams.json" \
  > "$L/render-after.log" 2>&1; step render-u8fb2 $?
rm -f "$L/scratch-u8fb2.blend" "$L/scratch-u8fb2.blend1"
python3 "$S/n7_views_u9_diff.py" "$V" "$R/views-u8" "$V/u9-seated" "$R/units/u8-fb2-seated" "$UNITS" "$R/units/u8-fb2" > "$V/diff.log" 2>&1; step diff $?
shasum -a 256 "$V/AirbusA380-N7.blend"
echo DONE
