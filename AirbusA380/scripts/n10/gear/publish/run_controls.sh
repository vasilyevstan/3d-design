#!/bin/bash
# PUBLISH AirbusA380.blend negative controls: each planted defect must make verify_display.py report a problem (FAIL).
# Scratch blends are deleted afterwards (results kept in blendcheck/controls). Usage: run_controls.sh <AirbusA380.blend>
cd "$(dirname "$0")"
BL=/Applications/Blender.app/Contents/MacOS/Blender
B=${1:-../../../publish/gear/AirbusA380.blend}
C=blendcheck/controls
mkdir -p $C
$BL -b --factory-startup "$B" -P controls_display.py -- "$PWD/$C" > $C/controls_build.log 2>&1
for n in ghost orphan hidden bogie-moved helper-floor wrong-scene; do
  $BL -b --factory-startup $C/$n.blend -P verify_display.py -- display-inputs.json $C/$n-verify.json $C/$n-geo.npz > $C/$n-verify.log 2>&1
  np=$(grep -c '^PROBLEM' $C/$n-verify.log)
  if [ "$np" -gt 0 ]; then v="FAIL as required (NEGATIVE CONTROL OK)"; else v="NOT CAUGHT (control broken)"; fi
  echo "CONTROL $n: problems $np -> $v"
  grep -h '^PROBLEM' $C/$n-verify.log | cut -c1-200 | sed 's/^/    /'
  rm -f $C/$n.blend $C/$n-geo.npz
done
