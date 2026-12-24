#!/bin/bash
cd /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air
P=/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python
M="$P work/memguard.py --max-gb 5 -- $P -u"
O=t1/c05
$M work/a0_gates.py $O/rj/fore $O/rj/aft run9 > $O/J-run9.log 2>&1
cp $O/rj/gates-run9.json $O/rj/gates-cand.json
$M work/wc_gate.py $O/rj/fore $O/rj/aft run9 --b3 > $O/wc-run9.log 2>&1
$M work/wc_gate.py $O/rj/fore $O/rj/aft ctl-norib-run9 --b3 --norib-control > $O/wc-ctl.log 2>&1
echo ALLDONE > $O/joint.done
