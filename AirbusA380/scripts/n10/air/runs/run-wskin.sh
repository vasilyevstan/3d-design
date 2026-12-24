#!/bin/bash
# challenger N10-final2 item 1: W-SKIN v6 final2 (per-edge, exterior edges never masked) on frozen b15G (f139c) and b15F (f136j)
cd /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10/air
P=/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python
M="$P ../gear/src/memguard.py --max-gb 5 -- $P -u"; O=a2/b15/gatesF2
VM=a2/b15/f139c/socket-N-void.stl,a2/b15/f136j/socket-N-void.stl
$M work/wskin6.py a2/b15/f139c a2/b15/f136j f2-b15G-f139c --void-mask $VM > $O/wskin6-b15G.log 2>&1 &
$M work/wskin6.py a2/b15/f139c a2/b15/f139c ctl-f2-ext-w085 --void-mask $VM --inject-w 27.5 5.2 13.5 --inj-off -0.085 --inj-len 0.70 --inj-z 5.24,5.36,5.48 > $O/wskin6-ctl-ext.log 2>&1 &
$M work/wskin6.py a2/b15/f139c a2/b15/f139c f2-Kold-ext-w085 --void-mask $VM --inject-w 27.5 5.2 13.5 --inj-off -0.085 --inj-len 0.70 --inj-z 5.24,5.36,5.48 --mask-exterior-too > $O/wskin6-Kold-ext.log 2>&1 &
wait
$M work/wskin6.py a2/b15/f136j a2/b15/f128 f2-b15F-f136j --void-mask a2/b15/f136j/socket-N-void.stl > $O/wskin6-b15F.log 2>&1 &
$M work/wskin6.py a2/b15/f139c a2/b15/f136j ctl-f2-Kmask-refonly --void-mask a2/b15/f136j/socket-N-void.stl > $O/wskin6-ctl-refonly.log 2>&1 &
wait
echo WSKIN-DONE > $O/wskin.done
