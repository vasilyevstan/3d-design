#!/bin/bash
# u11b ins.sh TAG UNIT UNITSDIR P4DIR MUTANT ZC [extra env...] : one G-INSERT-D fixed-datum run (n7_u11_insert.py, unchanged) -> R/u11b/gates/insert/TAG-UNIT.*
# gjoint log + seats = the u11b G-JOINT on the u11b gate P4 (seats.json == u10 8ca81365)
R=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1
PY=/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python
T=$1; U=$2; UD=$3; PD=$4; MU=$5; Z=$6; shift 6
O=$R/u11b/gates/insert; mkdir -p $O
GJ=${GJLOG:-$R/u11b/gates/gjoint.log}
cd $R/src/scripts
TAGL="GATE"; [ -n "$MU" ] && TAGL="CONTROL($T)"
env N7_U11_ZC=$Z "$@" $PY -u memguard.py -- $PY -u n7_u11_insert.py insert --units $UD --p4 $PD --gjlog $GJ --seats $R/u11b/gates/gjoint/seats.json --only $U --mutant "$MU" --tag "$TAGL" --out $O/$T-$U.json --log $O/$T-$U.log > $O/$T-$U.out 2>&1
echo "$T $U exit $? $(date +%H:%M:%S)" >> $O/times.txt
