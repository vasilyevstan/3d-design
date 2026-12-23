#!/bin/bash
# u11b fb.sh [VAR=val...] (final: units R/u11b/units, P4 R/u11b/p4, gates R/u11b/gates) : u11 env + A13 u11b knobs (+extras) -> build (n7_units_u11b.py), slice P4, G-JOINT || G-WIDTH -> G-COLOUR
R=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1
PY=/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python
B=$R/u11b; V=$B/gates; mkdir -p $V
. $R/u11/scratch/u11env.sh
U11B="N7_U11B_BGAP=0.23 N7_U11B_FILL=1 N7_U11B_CLIP=plane N7_U11_ZCLIP=8.97 N7_U11B_TRIM=10.000"
echo "env $U11ENV $U11B $*" > $V/env.txt
bash $R/u11b-prep/scratch/build.sh $B/units $U11B "$@" > $V/build.log 2>&1; echo "build exit $? $(date +%H:%M:%S)" >> $V/times.txt
[ -n "$NOSLICE" ] && exit 0
bash $R/u11/scratch/slice_p4.sh $B/units $B/p4 $V/slice.log; echo "slice exit $? $(date +%H:%M:%S)" >> $V/times.txt
cd $R/src/scripts
( env N7_UNITS=$B/units N7_GJ_FCORR=1 $PY -u memguard.py -- $PY -u n7_gjoint_u10.py $V/gjoint $B/p4 > $V/gjoint.log 2>&1; echo "gjoint exit $? $(date +%H:%M:%S)" >> $V/times.txt ) &
( env N7_UNITS=$B/units $PY -u memguard.py -- $PY -u n7_gwidth.py $V/gwidth $B/p4 > $V/gwidth.log 2>&1; echo "gwidth exit $? $(date +%H:%M:%S)" >> $V/times.txt
  env N7_UNITS=$B/units $PY -u memguard.py -- $PY -u n7_gcolour.py $V/gcolour $V/gwidth $B/p4 > $V/gcolour.log 2>&1; echo "gcolour exit $? $(date +%H:%M:%S)" >> $V/times.txt ) &
wait; echo "done $(date +%H:%M:%S)" >> $V/times.txt
