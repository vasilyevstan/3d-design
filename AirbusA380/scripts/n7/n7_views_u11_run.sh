#!/bin/bash
# N7 u11 views pipeline: the views-u10 pipeline on the as-seated u11 stand units (A12: BR/BL-stand only), plus u10-vs-u11
# BLG diff boards, a WLG/NLG zero-diff check (BLG hidden in memory; mutant control) and the A12 s3 u9 | u10 | u11 BLG-top strip.
# Headless Blender only (-b); reads the published repo blend, never writes the repo.
# usage: bash n7_views_u11_run.sh SEATS_JSON "SOURCE_KIND" [UNITS_DIR]   (UNITS_DIR default R/u11/units; V11=DIR overrides R/views-u11)
set -u
R=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1
B=/Applications/Blender.app/Contents/MacOS/Blender
REPO=/Users/stanvasilyev/projects/pet/3d_design/AirbusA380/AirbusA380.blend
RV=/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/A380-c3/review-N7
P1=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/t1/handoff/N6-P1-TF5
V=${V11:-$R/views-u11}
S=$R/src/scripts
SEATS=$1
KIND=$2
UNITS=${3:-$R/u11/units}
V10=$R/views-u10
U10S=$V10/u10-seated
U10D=$R/u10/units
U9D=$R/u9/units
D5=$R/stand/d5.json
ISO=stand-wlg,stand-wlg-side,stand-nlg,stand-nlg-side
MUTDZ=0.05
step() { echo "STEP $1 rc $2"; }

mkdir -p "$V"
rm -rf "$V/u11-seated" "$V/raw" "$V/diff-u10" "$V/diff-u10-at-u11-seats" "$V/iso-u11" "$V/iso-mut"
python3 "$S/n7_views_u9_seats.py" seats "$SEATS" "$KIND" "$UNITS" u11 "$V/seats-used.json" > "$V/seats.log" 2>&1; step seats $?
python3 "$S/n7_a6_seated.py" "$UNITS" "$V/u11-seated" "$SEATS" > "$V/seated.log" 2>&1; step seated $?
"$B" -b --factory-startup "$REPO" --python-exit-code 1 -P "$S/n7_blend_pose.py" -- "$V/AirbusA380-N7.blend" --units "$V/u11-seated" \
  --stand "$D5" --cams "$RV/cams.json" --p1 "$P1" --p1-label "N6 P1" > "$V/pose.log" 2>&1; step pose $?
"$B" -b --factory-startup "$V/AirbusA380-N7.blend" --python-exit-code 1 -P "$S/n7_views_u7_angles.py" -- "$V/u11-seated" "$D5" \
  "$V/angles.json" > "$V/angles.log" 2>&1; step angles $?
"$B" -b --factory-startup "$REPO" --python-exit-code 1 -P "$S/n7_views_u7_render.py" -- "$V/raw" before "$RV/cams.json" \
  "$V/angles.json" > "$V/render-before.log" 2>&1; step render-before $?
"$B" -b --factory-startup "$V/AirbusA380-N7.blend" --python-exit-code 1 -P "$S/n7_views_u7_render.py" -- "$V/raw" after "$RV/cams.json" \
  "$V/angles.json" > "$V/render-after.log" 2>&1; step render-after $?
python3 "$S/n7_views_u11_compose.py" "$V" "$RV" "u11 as-seated" "N6 P1" > "$V/compose.log" 2>&1; step compose $?
"$B" -b --factory-startup "$V/AirbusA380-N7.blend" --python-exit-code 1 -P "$S/n7_views_u9_verify.py" -- "$V/u11-seated" "$UNITS" "$D5" \
  "$V/seats-used.json" "$P1" "N6 P1" > "$V/verify-blend.log" 2>&1; step verify $?
# WLG/NLG zero-diff renders (in memory, nothing saved): BR/BL-stand hidden; the mutant control also moves WL/N white +MUTDZ mm
N7_ONLY=$ISO N7_HIDE=BR,BL "$B" -b --factory-startup "$V/AirbusA380-N7.blend" --python-exit-code 1 -P "$S/n7_views_u11_render.py" -- \
  "$V/iso-u11/raw" after "$RV/cams.json" > "$V/iso-u11.log" 2>&1; step iso-u11 $?
N7_ONLY=$ISO N7_HIDE=BR,BL N7_MUTATE=WL:white:$MUTDZ,N:white:$MUTDZ "$B" -b --factory-startup "$V/AirbusA380-N7.blend" --python-exit-code 1 \
  -P "$S/n7_views_u11_render.py" -- "$V/iso-mut/raw" after "$RV/cams.json" > "$V/iso-mut.log" 2>&1; step iso-mut $?
# Controls for the critic's diff boards, same pipeline (scratch blends deleted after the render):
#   diff-u10               u10 as-seated (views-u10/u10-seated, u10 G-JOINT seats): the boards' left side; must equal views-u10/raw;
#                          also its BLG-hidden WLG/NLG renders (the zero-diff left side)
#   diff-u10-at-u11-seats  u10 design units at the u11 seats: splits the u10 -> u11 change into seat and geometry
ctl() {  # ctl NAME SEATED_UNITS [iso]
  local L=$V/$1
  "$B" -b --factory-startup "$REPO" --python-exit-code 1 -P "$S/n7_blend_pose.py" -- "$L/scratch.blend" --units "$2" \
    --stand "$D5" --cams "$RV/cams.json" --p1 "$P1" --p1-label "N6 P1" > "$L/pose.log" 2>&1; step "pose-$1" $?
  "$B" -b --factory-startup "$L/scratch.blend" --python-exit-code 1 -P "$S/n7_views_u7_render.py" -- "$L/raw" after "$RV/cams.json" \
    > "$L/render-after.log" 2>&1; step "render-$1" $?
  if [ "${3:-}" = iso ]; then
    N7_ONLY=$ISO N7_HIDE=BR,BL "$B" -b --factory-startup "$L/scratch.blend" --python-exit-code 1 -P "$S/n7_views_u11_render.py" -- \
      "$L/iso/raw" after "$RV/cams.json" > "$L/iso.log" 2>&1; step "iso-$1" $?
  fi
  rm -f "$L/scratch.blend" "$L/scratch.blend1"
}
L=$V/diff-u10
mkdir -p "$L"
python3 "$S/n7_views_u9_seats.py" units "$U10S" "u10 as-seated (views-u10/u10-seated, u10 G-JOINT absolute_offset)" "$U10D" u10 \
  "$L/seats-used.json" > "$L/seats.log" 2>&1; step seats-u10 $?
ctl diff-u10 "$U10S" iso
L=$V/diff-u10-at-u11-seats
mkdir -p "$L"
python3 "$S/n7_a6_seated.py" "$U10D" "$L/u10-at-u11-seats" "$SEATS" > "$L/seated.log" 2>&1; step seated-u10-at-u11 $?
python3 "$S/n7_views_u9_seats.py" units "$L/u10-at-u11-seats" "u10 design units at the u11 seats (seat / geometry split)" "$U10D" u10 \
  "$L/seats-used.json" > "$L/seats.log" 2>&1; step seats-u10-at-u11 $?
ctl diff-u10-at-u11-seats "$L/u10-at-u11-seats"
python3 "$S/n7_views_u11_diff.py" "$V" "$V10" "$V/u11-seated" "$U10S" "$UNITS" "$U10D" "$U9D" "$MUTDZ" > "$V/diff.log" 2>&1; step diff $?
shasum -a 256 "$V/AirbusA380-N7.blend"
echo DONE
