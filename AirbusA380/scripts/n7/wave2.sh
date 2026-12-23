#!/bin/bash
# u11b G-INSERT-D wave 2: W forward-brace calibrated cap controls (gate P4) + production on the shipped kit-21 reopened P4.
R=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1
S=$R/u11b/scratch; U=$R/u11b/units; P=$R/u11b/p4; K=$R/u11b/kit21/p4gates/p4-u11b-reopened
KG=$R/u11b/kit21/p4gates/gjoint.log
bash $S/ins.sh ctl-wcap0.302 WR-stand $U $P wcap0.302 0.004 &
bash $S/ins.sh ctl-wcap0.302 WL-stand $U $P wcap0.302 0.004 &
bash $S/ins.sh ctl-wcap0.31 WR-stand $U $P wcap0.31 0.004 &
bash $S/ins.sh ctl-wcap0.31 WL-stand $U $P wcap0.31 0.004 &
GJLOG=$KG bash $S/ins.sh kit21-zc004 BR-stand $U $K "" 0.004 &
GJLOG=$KG bash $S/ins.sh kit21-zc004 BL-stand $U $K "" 0.004 &
wait
GJLOG=$KG bash $S/ins.sh kit21-zc004 N-stand $U $K "" 0.004 &
GJLOG=$KG bash $S/ins.sh kit21-zc004 WR-stand $U $K "" 0.004 &
GJLOG=$KG bash $S/ins.sh kit21-zc004 WL-stand $U $K "" 0.004 &
wait
echo "wave2 done $(date +%H:%M:%S)" >> $R/u11b/gates/insert/times.txt
