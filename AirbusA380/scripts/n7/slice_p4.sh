#!/bin/bash
# u9f: slice P4 (stand set) from UNITS into OUT with n7_plates.py; record every Bambu slicer PID this run starts
# (Bambu temp hygiene: only own, exited PIDs are cleaned).  usage: slice_p4.sh UNITS OUT LOG
UNITS=$1; OUT=$2; LOG=$3
R=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1
PY=/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python
cd $R/src/scripts || exit 2
echo "start $(date +%H:%M:%S) n7_plates.py $UNITS stand $OUT" > $LOG
$PY -u memguard.py -- $PY -u n7_plates.py $UNITS stand $OUT >> $LOG 2>&1 &
SP=$!
desc() { local p; for p in $(pgrep -P $1); do echo $p; desc $p; done; }
while kill -0 $SP 2>/dev/null; do
  for p in $(desc $SP); do
    ps -p $p -o command= 2>/dev/null | grep -q -i bambu && echo $p >> $LOG.slicerpids.raw
  done
  sleep 0.3
done
wait $SP; echo "rc $? end $(date +%H:%M:%S)" >> $LOG
