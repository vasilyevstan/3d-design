#!/bin/bash
# Round 19 iteration: build -> checks + gates (fail-closed) -> contact sheet -> ray maps -> metrics -> hashes.
# usage: Antares/scripts/iter.sh NN [--best /path/iter/MM] [--commit-views]
#   GATES_SCOPE=A (packet list) makes that packet's gates hard and the other inherited rows OPEN (see gates.py).
#   The iteration folder must not exist yet (fresh output, no stale file can pass for a new one).
set -euo pipefail
cd "$(dirname "$0")/../.."
export ANTARES_DRIVE=${ANTARES_DRIVE:-/Volumes/BigMac_Ext/copilot_tmp/antares_r19}
export TMPDIR=$ANTARES_DRIVE/tmp
B=/Applications/Blender.app/Contents/MacOS/Blender
D=$ANTARES_DRIVE/iter/$1
NN=$1; shift
[ -e "$D" ] && { echo "iter.sh: $D exists; remove it or use a new number"; exit 1; }
$B -b --factory-startup --python-exit-code 1 -P Antares/scripts/shell.py -- "$NN" 2>&1 | { grep -E "fit 5|cage|saved|Error" || true; }
[ -s "$D/antares-$NN.blend" ] || { echo "iter.sh: no blend written"; exit 1; }
$B -b "$D/antares-$NN.blend" --python-exit-code 1 -P Antares/scripts/checks.py > "$D/checks.log" 2>&1 || true
grep -E "^(PASS|FAIL|OPEN|CHECKS)|Error|Traceback" "$D/checks.log" | tee "$D/checks.txt"
grep -q "CHECKS ALL PASS" "$D/checks.txt" || { echo "checks failed: no sheet"; exit 1; }
python3 Antares/scripts/sheet.py "$D/antares-$NN.blend" "$@"
[ -s "$D/sheet.png" ] || { echo "iter.sh: no sheet"; exit 1; }
$B -b "$D/antares-$NN.blend" --python-exit-code 1 -P Antares/scripts/raymap.py -- "$D/ray" > "$D/ray.log" 2>&1
for c in side front rear-left rear-right; do [ -s "$D/ray/ray-photo-$c.npz" ] || { echo "iter.sh: ray map $c missing"; exit 1; }; done
python3 Antares/scripts/metrics.py "$D/ray" > "$D/metrics.txt"; tail -3 "$D/metrics.txt"
R=Antares/agents/ref
shasum -a 256 "$D/antares-$NN.blend" "$D"/ray/*.npz Antares/scripts/*.py $R/stations.json $R/manifest.json \
  $R/gates-37.json $R/cameras/*.json $R/photos/*.png 2>/dev/null | sed "s#$ANTARES_DRIVE/##" > "$D/hashes.txt"
echo "iter $NN done: $D/sheet.png"
