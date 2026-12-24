#!/bin/bash
cd /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10/air
P=/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python
M="$P ../gear/src/memguard.py --max-gb 6 -- $P -u"; O=../publish/air/stl; NM=../publish/air/stl-map.json
G=../gear/g1/r9/e/prod/sliced.3mf
while read SRC PL PRE; do echo "== $PRE $SRC plate $PL"; $M work/pub_extract.py $SRC $PL $O "$PRE" $NM; done <<EOF
a2/b15/f139c/fore.gcode.3mf 1 P1F-
a2/ncg/aft.gcode.3mf 1 P1A-
a2/b10/P2/P2.gcode.3mf 1 P2-
a1/P3/P3.gcode.3mf 1 P3-
$G 1 G1W-
$G 2 G1A-
b10/s2c/sliced.3mf 1 STAND-
$G 3 C1-
g3/p0r9d/sliced.3mf 1 P0-
EOF
echo EXTRACT-DONE
