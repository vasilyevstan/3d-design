#!/bin/bash
# u11b kit-21 pipeline (A13; kit-20 tooling renamed kit21_*) (kit-19 tooling renamed kit21_*; P4 = reopened re-slice of u10/p4; A10 s5 caps). Run from anywhere.
R=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1
PY=/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python
K=$R/u11b/kit21
cd $K || exit 9
run() { local log=$1; shift; echo "$log start $(date +%H:%M:%S)" >> times.txt; { echo "CMD $*"; "$@"; echo "exit $?"; } > $log 2>&1; echo "$log end $(date +%H:%M:%S) $(tail -1 $log)" >> times.txt; }
echo "reslice start $(date +%H:%M:%S)" >> times.txt
$PY -u scripts/kit21_slice.py p4-reopened $R/u11b/p4/sliced.3mf reslice/p4-reopened.3mf p4-fixpoint reslice/p4-reopened.3mf reslice/p4-fixpoint.3mf > reslice.log 2>&1; echo "reslice end $(date +%H:%M:%S) rc $?" >> times.txt
# 1. reopened re-slice checks (fixpoint = kit gate; u9/p4 vs reopened = finding) + layer diff
run reslice-p4-fixpoint.log $PY -u scripts/kit21_reslice_check.py reslice/p4-reopened.3mf reslice/p4-fixpoint.3mf p4-reopened-vs-fixpoint
run reslice-p4-vs-u11b.log $PY -u scripts/kit21_reslice_check.py $R/u11b/p4/sliced.3mf reslice/p4-reopened.3mf p4-u11b-vs-reopened
run p4diff.log $PY -u scripts/kit21_p4diff.py $R/u11b/p4/sliced.3mf reslice/p4-reopened.3mf
# 2. deposit gates on the staged reopened plate (u9/p4 files, sliced.3mf = reopened)
S=$K/p4gates/p4-u11b-reopened; rm -rf $S; mkdir -p $S
for f in $R/u11b/p4/*; do [ "$(basename $f)" = sliced.3mf ] || cp -p "$f" $S/; done; cp -p reslice/p4-reopened.3mf $S/sliced.3mf
cd $R/src/scripts
( run_g() { local n=$1; shift; echo "p4gates/$n start $(date +%H:%M:%S)" >> $K/times.txt; "$@" > $K/p4gates/$n.log 2>&1; echo "exit $?" >> $K/p4gates/$n.log; echo "p4gates/$n end $(date +%H:%M:%S) $(tail -1 $K/p4gates/$n.log)" >> $K/times.txt; }
  ( run_g gwidth env N7_UNITS=$R/u11b/units $PY -u memguard.py -- $PY -u n7_gwidth.py $K/p4gates/gwidth $S
    run_g gcolour env N7_UNITS=$R/u11b/units $PY -u memguard.py -- $PY -u n7_gcolour.py $K/p4gates/gcolour $K/p4gates/gwidth $S ) &
  run_g gjoint env N7_UNITS=$R/u11b/units N7_GJ_FCORR=1 $PY -u memguard.py -- $PY -u n7_gjoint_u10.py $K/p4gates/gjoint $S
  wait ) &
cd $K
# 3. print file, kit check, editable projects, K-PROJ
run sliced.log $PY -u scripts/kit21_sliced.py out/AirbusA380.gcode.3mf
run check.log $PY -u scripts/kit21_check.py out/AirbusA380.gcode.3mf
mkdir -p out/editable-3mf
run gear.log $PY -u scripts/kit21_gear.py out/editable-3mf/AirbusA380-gear-P2S.3mf
run airframe.log $PY -u scripts/kit21_airframe.py out/editable-3mf/AirbusA380-P2S.3mf
run projcheck.log $PY -u scripts/kit21_projcheck.py out/AirbusA380.gcode.3mf out/editable-3mf/AirbusA380-P2S.3mf out/editable-3mf/AirbusA380-gear-P2S.3mf
# 4. gear project re-slice (K-RESLICE, N6 rule); airframe project compared to kit-18's (byte identity)
run reslice-gear-slice.log $PY -u scripts/kit21_slice.py gear-reslice out/editable-3mf/AirbusA380-gear-P2S.3mf reslice/gear-resliced.3mf
run reslice-gear.log $PY -u scripts/kit21_reslice_check.py out/editable-3mf/AirbusA380-gear-P2S.3mf reslice/gear-resliced.3mf gear
wait
echo "all done $(date +%H:%M:%S)" >> times.txt
