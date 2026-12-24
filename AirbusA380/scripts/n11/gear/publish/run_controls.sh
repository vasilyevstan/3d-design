#!/bin/bash
# N11 PUBLISH AirbusA380.blend negative controls (G-BLEND-CLEAN): each planted defect must make verify_display.py report a problem (FAIL)
# and the targeted problem line must be among them. Scratch blends are deleted afterwards (logs kept in blendcheck/controls).
# Usage: run_controls.sh <AirbusA380.blend>
cd "$(dirname "$0")"
BL=/Applications/Blender.app/Contents/MacOS/Blender
B=${1:?usage: run_controls.sh AirbusA380.blend}
C=blendcheck/controls
mkdir -p $C
$BL -b --factory-startup "$B" -P controls_display.py -- "$PWD/$C" > $C/controls_build.log 2>&1
ok=0; n=0
while IFS='|' read -r name want; do
  n=$((n+1))
  $BL -b --factory-startup $C/$name.blend -P verify_display.py -- display-inputs.json $C/$name-verify.json $C/$name-geo.npz > $C/$name-verify.log 2>&1
  np=$(grep -c '^PROBLEM' $C/$name-verify.log)
  hit=$(grep '^PROBLEM' $C/$name-verify.log | grep -cF "$want")
  if [ "$np" -gt 0 ] && [ "$hit" -gt 0 ]; then v="FAIL as required (NEGATIVE CONTROL OK)"; ok=$((ok+1)); else v="NOT CAUGHT (control broken)"; fi
  echo "CONTROL $name: problems $np, targeted [$want] $hit -> $v"
  grep -h '^PROBLEM' $C/$name-verify.log | cut -c1-200 | sed 's/^/    /'
  rm -f $C/$name.blend $C/$name-geo.npz
done <<'EOF'
ghost|objects outside the kit list: ['ghost cube']
orphan|orphan data-blocks
hidden|hidden object WR-bogie-A-charcoal [Stand]
bogie-moved|matrix WR-bogie-A-charcoal [Stand]
helper-floor|objects outside the kit list: ['Display floor']
wrong-scene|active scene Table
sixth-material|material set 5
wrong-sha|source sha/path WR-bogie-A-charcoal [Stand]
EOF
echo "CONTROLS $ok/$n caught"
[ "$ok" -eq "$n" ]
