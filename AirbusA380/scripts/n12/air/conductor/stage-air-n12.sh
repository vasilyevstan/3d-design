#!/bin/bash
# Stage the N12 airframe/stand/P3/kit scripts and records for the repo (conductor; the airframe builder staged no publish set).
set -euo pipefail
B=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012
R=$B/n12
O=$R/publish/conductor
S=/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/A380-c3/N12
rm -rf $O/scripts $O/data
SA=$O/scripts/n12/air
mkdir -p $SA/stand $SA/p3 $SA/kit $SA/conductor
for f in g2_build_b10.py g2_common.py g2_gates_b10_sock.py g2_gates_b10_world.py g2_gate_swan.py g2_belly_dep2.py \
         g2_ribread_b9.py slice_b10.py slice_b10_inf100.py g_lift.py g_lift_v3.py g_lift_v4.py g_lift_v4b.py g_lift_v4c.py g_lift_v4d.py; do
  cp -p $R/air/s4/src/$f $SA/stand/
done
cp -p $R/air/s4/*.py $SA/stand/
cp -p $B/n11/air/b10/c08/sprint_scan.py $SA/stand/
cp -p $R/air/p3/mk_p3.py $R/air/p3/g_start.py $R/air/p3/g_start_render.py $SA/p3/
cp -p $R/air/kit/byte_id.py $R/conductor-pack/mkspec.py $SA/kit/
cp -p $B/n11/air/work/a3_kit.py $B/n11/air/work/kit_chain.py $SA/kit/
cp -p $O/mk_slotmap_n12.py $O/mk_assembly_n12.py $O/stage-air-n12.sh $SA/conductor/
[ -f $O/copy-n12.sh ] && cp -p $O/copy-n12.sh $SA/conductor/
cp -p $O/README-air-scripts.md $SA/README.md

DA=$O/data/n12/air
mkdir -p $DA/stand $DA/p3 $O/data/n12/kit $O/data/n12/rulings
cp -p $R/air/s4/*.log $DA/stand/
for d in gear-dep gear-pred; do [ -d $R/air/s4/$d ] && find $R/air/s4/$d -maxdepth 1 -name '*.json' -exec cp -p {} $DA/stand/ \; ; done
ls $R/air/s4/ | grep -E '^kneck|^k-neck|^KNECK' >/dev/null 2>&1 && cp -p $R/air/s4/*kneck* $DA/stand/ 2>/dev/null || true
cp -p $R/air/p3/*.log $R/air/p3/c/slice.log $R/air/p3/c/P3.3mf.starter.json $DA/p3/
cp -p $R/air/p3/pix/*.json $DA/p3/
cp -p $R/air/progress.log $DA/progress-air.log
cp -p $R/conductor-pack/*.json $R/conductor-pack/*.log $R/conductor-pack/README.txt $O/data/n12/kit/
for f in N12-lead-review N12-chal N12-critic N12-def N12-lead-ruling N12-lead-amend1 N12-lead-amend2 N12-chal-val N12-critic-val N12-def-val; do
  cp -p $S/$f.md $O/data/n12/rulings/
done
[ -f $S/N12-lead-final.md ] && cp -p $S/N12-lead-final.md $O/data/n12/rulings/
[ -f $S/N12-addendum.md ] && cp -p $S/N12-addendum.md $O/data/n12/rulings/
cp -p $O/SLOT-PLATE-MAP.md $O/ASSEMBLY-gear.md $O/data/n12/
grep -rn -E '/Volumes|/Users' $SA --include='*.py' --include='*.sh' -l | sed "s#$SA/##" | sort > $SA/ABSOLUTE-PATHS.txt
find $O/scripts $O/data -type f | wc -l
du -sh $O/scripts $O/data
