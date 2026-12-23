#!/bin/bash
# usage: build.sh OUTDIR [extra VAR=val ...]   (u11/scratch/build.sh with n7_units_u11b.py; u11 env + extras)
R=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1
PY=/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python
OUT=$1; shift
. $R/u11/scratch/u11env.sh
cd "$R/src/scripts" || exit 9
env N7_SNAP_SEAT=1 N7_FLANGE_CHAMFER=45 N7_FLANGE_CHAMFER_B=45 N7_W_DW_STAND=0.12 N7_W_DW_TABLE=0.0718 \
    N7_FLANGE_CHAMFER_UNITS=N-table,BR-stand,N-stand N7_SEAT_DELTA_MAP=N-stand=0.025,BR-stand=0.0514 $U11ENV "$@" \
    "$PY" -u memguard.py -- "$PY" -u n7_units_u11b.py "$OUT"
