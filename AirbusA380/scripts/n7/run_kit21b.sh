#!/bin/bash
# u11b kit-21 re-run of step 3 (print file, kit check, K-PROJ): the first pass ran before out/ existed (FileNotFoundError, exit 1).
R=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1
PY=/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python
K=$R/u11b/kit21
cd $K || exit 9
mkdir -p out/editable-3mf
for f in sliced.log check.log projcheck.log; do [ -f $f ] && mv $f ${f%.log}-pass1-nodir.log; done
run() { local log=$1; shift; echo "$log start $(date +%H:%M:%S) (rerun)" >> times.txt; { echo "CMD $*"; "$@"; echo "exit $?"; } > $log 2>&1; echo "$log end $(date +%H:%M:%S) $(tail -1 $log) (rerun)" >> times.txt; }
run sliced.log $PY -u scripts/kit21_sliced.py out/AirbusA380.gcode.3mf
run check.log $PY -u scripts/kit21_check.py out/AirbusA380.gcode.3mf
run projcheck.log $PY -u scripts/kit21_projcheck.py out/AirbusA380.gcode.3mf out/editable-3mf/AirbusA380-P2S.3mf out/editable-3mf/AirbusA380-gear-P2S.3mf
echo "rerun done $(date +%H:%M:%S)" >> times.txt
