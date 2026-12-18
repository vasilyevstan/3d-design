#!/bin/sh
# Round 19 S2 iteration: build -> checks -> contact sheet.  usage: Antares/scripts/iter.sh NN [--commit-views]
set -e
cd "$(dirname "$0")/../.."
export TMPDIR=/Volumes/BigMac_Ext/copilot_tmp/antares_r19/tmp
B=/Applications/Blender.app/Contents/MacOS/Blender
D=/Volumes/BigMac_Ext/copilot_tmp/antares_r19/iter/$1
$B -b --factory-startup -P Antares/scripts/shell.py -- "$1" 2>&1 | grep -E "fit 5|cage|saved|Error"
$B -b "$D/antares-$1.blend" -P Antares/scripts/checks.py 2>&1 | grep -E "^(PASS|FAIL|CHECKS)|Error" | tee "$D/checks.txt"
python3 Antares/scripts/sheet.py "$D/antares-$1.blend" $2
