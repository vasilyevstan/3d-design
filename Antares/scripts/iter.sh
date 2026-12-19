#!/bin/bash
# Round 19 iteration: build -> checks (fail-closed) -> contact sheet -> metrics.
# usage: Antares/scripts/iter.sh NN [--best /path/iter/MM] [--commit-views]
set -euo pipefail
cd "$(dirname "$0")/../.."
export ANTARES_DRIVE=${ANTARES_DRIVE:-/Volumes/BigMac_Ext/copilot_tmp/antares_r19}
export TMPDIR=$ANTARES_DRIVE/tmp
B=/Applications/Blender.app/Contents/MacOS/Blender
S5=$ANTARES_DRIVE/s5
D=$ANTARES_DRIVE/iter/$1
NN=$1; shift
$B -b --factory-startup --python-exit-code 1 -P Antares/scripts/shell.py -- "$NN" 2>&1 | { grep -E "fit 5|cage|saved|Error" || true; }
$B -b "$D/antares-$NN.blend" --python-exit-code 1 -P Antares/scripts/checks.py 2>&1 | grep -E "^(PASS|FAIL|CHECKS)|Error" | tee "$D/checks.txt"
grep -q "CHECKS ALL PASS" "$D/checks.txt" || { echo "checks failed: no sheet"; exit 1; }
python3 Antares/scripts/sheet.py "$D/antares-$NN.blend" "$@"
$B -b "$D/antares-$NN.blend" -P $S5/raymap.py -- "$D/ray" > /dev/null 2>&1
python3 $S5/metrics.py "$D/ray" | tail -3
