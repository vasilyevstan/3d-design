#!/bin/bash
# challenger N10-final2 item 2: land-seat v2 release evidence on frozen P1F f139c with the real (d) scope; mutated controls named separately
cd /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10/air
P=/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python
M="$P ../gear/src/memguard.py --max-gb 5 -- $P -u"; O=a2/b15/gatesF2; LEG=../gear/g1/r9/e/prod/stl/body/N-leg__fixed__white.stl
$M work/land_seat_v2.py a2/b15/f139c f139c-release $LEG --cad-fill a2/b15/f139c/landfill.stl > $O/ls-release.log 2>&1
$M work/land_seat_v2.py a2/b15/f139c ctl-f139c-del-below $LEG --cad-fill a2/b15/f139c/landfill.stl --ctl --ctl-del-below > $O/ls-ctl-del-below.log 2>&1 &
$M work/land_seat_v2.py a2/b15/f139c ctl-f139c-no-cadfill $LEG --ctl > $O/ls-ctl-no-cadfill.log 2>&1 &
wait; echo LS-DONE > $O/ls.done
