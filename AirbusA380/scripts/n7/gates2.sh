#!/bin/bash
# u11b gates2.sh: off06 twin (build/slice/G-JOINT) -> gjctrl -> SEAT-D/SEAT-MAP; seated + A1/A2; G-STAND; A10-S2 end gaps -> CAD gates; G-V4-D
R=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1
PY=/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python
B=$R/u11b; O=$B/gates
. $R/u11/scratch/u11env.sh
U11B="N7_U11B_BGAP=0.23 N7_U11B_FILL=1 N7_U11B_CLIP=plane N7_U11_ZCLIP=8.97 N7_U11B_TRIM=10.000"
cd $R/src/scripts
run() { local name=$1; shift; echo "$name start $(date +%H:%M:%S)" >> $O/times2.txt; "$@" > $O/$name.log 2>&1; local rc=$?; echo "exit $rc" >> $O/$name.log; echo "$name end $(date +%H:%M:%S) rc $rc" >> $O/times2.txt; }
( run build-off06 bash $R/u11b-prep/scratch/build.sh $B/off06 $U11B N7_SNAP_SEAT_OFFSET=0.06 N7_SNAP_SEAT_OFFSET_ONLY=N-stand,BR-stand
  run slice-off06 bash $R/u11/scratch/slice_p4.sh $B/off06 $B/p4-off06 $O/slice-off06.inner.log
  run gjoint-off06 env N7_UNITS=$B/off06 N7_GJ_FCORR=1 $PY -u memguard.py -- $PY -u n7_gjoint_u10.py $O/gjoint-off06 $B/p4-off06
  run gjctrl $PY -u n7_a6_gjctrl.py $O/gjoint.log $O/gjoint-off06.log
  run seatctl $PY -u n7_u11b_seatctl.py ) &
( run seated $PY -u memguard.py -- $PY -u n7_a6_seated.py $B/units $B/units-seated $O/gjoint/seats.json
  run a1a2-seated $PY -u memguard.py -- $PY -u n7_a1a2.py $B/units-seated/parts --out $B/a1a2-seated ) &
( run gear-stand $PY -u memguard.py -- $PY -u n7_stand_gear.py $B/units/parts --stand $R/stand/d5.json --units-json $B/units/units.json --out $B/gear-stand-u11b.json ) &
( run endgap $PY -u n7_u10_endgap.py $B/units $R/u10/ctl-ext10 $R/u10/ctl-stay10 $R/u10/ctl-bb10
  run cad-u11b $PY -u memguard.py -- $PY -u n7_u10_gates.py --units $B/units --seats $O/gjoint/seats.json --u8 $R/units/u8-fb2 --u8-seats $R/u9/methods/final/gjoint-u8-fb2/seats.json --u7 $R/units/u7 --u7-seats $R/gjoint-u7/seats.json --beta0 $R/u9/ctl-beta0 --bx $R/u9/ctl-bx1498 --lower $R/u9/ctl-lower --nruled $R/u9/ctl-nbrace-ruled --a10s2 $O/endgap.log ) &
( run gv4d $PY -u memguard.py -- $PY -u n7_u10_gv4d.py --units $B/units --p4 $B/p4 --labels "u11b(gate slice P4)" --out $O/gv4d.json ) &
wait
echo "all done $(date +%H:%M:%S)" >> $O/times2.txt
