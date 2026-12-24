#!/bin/bash
cd /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10/air
P=/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python
M="$P ../gear/src/memguard.py --max-gb 5 -- $P -u"
O=a2/b15/gates139c
$M work/land_seat_v2.py a2/b15/f139c f139c ../gear/g1/r9/e/prod/stl/body/N-leg__fixed__white.stl --cad-fill a2/b15/f139c/landfill.stl > $O/ls-f139.log 2>&1 &
$M work/ring_v2.py a2/b15/f139c f139c --ctl > $O/ring2-f139.log 2>&1 &
$M work/nbay_gates_v2.py a2/b15/f139c f139c ../gear/g1/r9/e/prod/stl/body/N-leg__fixed__white.stl ../gear/g1/r9/e/prod/stl/body/N-leg__fixed__alloy.stl ../gear/g1/r9/e/prod --ctl > $O/nbay2-f139.log 2>&1 &
wait
NSTOCK_DR=0.149451 $M work/nstock2.py a2/b15/f139c f139c > $O/nstock-f139.log 2>&1 &
$M work/wskin6.py a2/b15/f139c a2/b15/f136j f139c --void-mask a2/b15/f139c/socket-N-void.stl,a2/b15/f136j/socket-N-void.stl > $O/wskin6-f139.log 2>&1 &
$M work/a0_gates.py a2/b15/f139c a2/ncg f139c > $O/J-f139.log 2>&1 &
wait
VM=a2/b15/f139c/socket-N-void.stl,a2/b15/f136j/socket-N-void.stl
NSTOCK_DR=0.149451 $M work/nstock2.py a2/b15/f139c f139c-Khole --hole 30.0 -1.5 0.6 > $O/nstock-Khole.log 2>&1 &
$M work/wskin6.py a2/b15/f139c a2/b15/f136j f139c-Kmask-wall030 --void-mask $VM --inject-w 29.06 0.0 23.0 --inj-off 0.30 --inj-n 3 --inj-len 2.0 > $O/wskin6-Kmask-wall030.log 2>&1 &
$M work/wskin6.py a2/b15/f139c a2/b15/f136j f139c-Kmask-refonly --void-mask a2/b15/f136j/socket-N-void.stl > $O/wskin6-Kmask-refonly.log 2>&1 &
wait
$M work/wskin6.py a2/b15/f139c a2/b15/f136j f139c-Imask-wall010 --void-mask $VM --inject-w 29.06 0.0 23.0 --inj-off 0.10 --inj-n 3 --inj-len 2.0 > $O/wskin6-Imask-wall010.log 2>&1 &
$P -u work/land_diff.py a2/b15/f139c/fore.gcode.3mf a2/b15/f138/fore.gcode.3mf a2/b15/f139c/a0-spec.json --zmin 19.875 --zmax 19.995 > $O/land-id.log 2>&1 &
$P -u work/land_diff.py a2/b15/f139c/fore.gcode.3mf a2/b15/f137/fore.gcode.3mf a2/b15/f139c/a0-spec.json --zmin 19.875 --zmax 19.995 > $O/land-id-f137.log 2>&1 &
wait
echo ALLDONE > $O/done
