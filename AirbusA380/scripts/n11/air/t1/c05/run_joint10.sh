#!/bin/bash
cd /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air
P=/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python
M="$P work/memguard.py --max-gb 5 -- $P -u"
O=t1/c05
$M work/a0_gates.py $O/rj10/fore $O/rj10/aft run10 > $O/J-run10.log 2>&1
cp $O/rj10/gates-run10.json $O/rj10/gates-cand.json
$M work/wc_gate.py $O/rj10/fore $O/rj10/aft run10 --b3 > $O/wc-run10.log 2>&1
$M work/wc_gate.py $O/rj10/fore $O/rj10/aft ctl-norib-run10 --b3 --norib-control > $O/wc-ctl-run10.log 2>&1
echo ALLDONE > $O/joint10.done
