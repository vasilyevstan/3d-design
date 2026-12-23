#!/bin/bash
# A6 u8 pipeline: build units NAME with the u8 env (+ extra env), slice P4 PLATE, G-WIDTH (unless NOGW=1), G-JOINT (corrected f).
# usage: a6_u8_pipe.sh NAME PLATE "EXTRA ENV (k=v ...)"
NAME=$1; PLATE=$2; EXTRA=$3
R=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1
PY=/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python
cd $R/src/scripts || exit 2
BASE="N7_SNAP_SEAT=1 N7_FLANGE_CHAMFER=45 N7_FLANGE_CHAMFER_B=45 N7_W_DW_STAND=0.12 N7_W_DW_TABLE=0.0718 N7_FLANGE_CHAMFER_UNITS=N-table,BR-stand,N-stand"
echo "ENV $BASE $EXTRA" > $R/units/$NAME.log
env $BASE $EXTRA $PY -u memguard.py -- $PY -u n7_units_a5.py $R/units/$NAME >> $R/units/$NAME.log 2>&1
echo "rc $?" >> $R/units/$NAME.log
$PY -u memguard.py -- $PY -u n7_plates.py $R/units/$NAME stand $R/plates/$PLATE > $R/plates/$PLATE.log 2>&1 &
SP=$!
# record the slicer PIDs this pipeline starts (Bambu temp hygiene: only own exited PIDs are cleaned)
desc() { local p; for p in $(pgrep -P $1); do echo $p; desc $p; done; }
while kill -0 $SP 2>/dev/null; do
  for p in $(desc $SP); do
    ps -p $p -o command= 2>/dev/null | grep -q -i bambu && echo $p >> $R/plates/$PLATE.slicerpids.raw
  done
  sleep 0.3
done
wait $SP; echo "rc $?" >> $R/plates/$PLATE.log
if [ "$NOGW" != "1" ]; then
  N7_UNITS=$NAME $PY -u memguard.py -- $PY -u n7_gwidth.py $R/gwidth/$PLATE $R/plates/$PLATE > $R/gwidth/$PLATE.log 2>&1
  echo "rc $?" >> $R/gwidth/$PLATE.log
fi
mkdir -p $R/gjoint-$NAME
N7_UNITS=$NAME N7_GJ_FCORR=1 $PY -u memguard.py -- $PY -u n7_gjoint.py $R/gjoint-$NAME $R/plates/$PLATE > $R/gjoint-$NAME.log 2>&1
echo "rc $?" >> $R/gjoint-$NAME.log
echo "PIPE $NAME $PLATE done"
