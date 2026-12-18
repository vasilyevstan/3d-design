# §25.17d full-kit slice N: P1-P3 (C21 slice.py on C21 objects minus the 4 main Gear_*), P4 (4 legs = 8 objects), P5 (Run333 trucks)
cd /Users/stanvasilyev/.copilot/session-state/4f1c09cc-558f-47e7-9537-aceb94ff9c82/files
K=/Volumes/BigMac_Ext/copilot_tmp/antares_tmp/c25-kit; PY=$PWD/c25-env/bin/python; S=c25-pilot/Boeing747/scripts; C21=/Users/stanvasilyev/projects/pet/3d_design/Boeing747
R=$K/kit-run$1; mkdir -p $R/p123 || exit 1
ln -s $C21/stl $R/p123/stl
$PY -c "
import json,re;g=json.load(open('$C21/data/geometry.json'))
for k in [k for k in g['parts'] if re.fullmatch(r'Gear_[LR]_(Wing|Body)',k)]: g['parts'].pop(k); g['rotations'].pop(k)
json.dump(g,open('$R/p123/geometry.json','w'))"
BASE="obj.wall_generator=classic obj.min_bead_width=85% obj.filter_out_gap_fill=0 obj.resolution=0.002 eyecyl=0.95,-0.355,0.29 core.wall_loops=4 core.sparse_infill_density=100% core.internal_solid_infill_line_width=0.38 core.internal_solid_infill_pattern=zig-zag core.filter_out_gap_fill=0 zones=e ot=0.40 e.support_style=snug e.support_closing_radius=0 l.support_style=snug l.support_closing_radius=0 e.raft_first_layer_expansion=0 l.raft_first_layer_expansion=0 l.wall_transition_angle=30 l.wall_transition_filter_deviation=50% l.wall_transition_length=150%"
( $PY $C21/scripts/slice.py $R/p123 > $R/p123.log 2>&1; echo "EXIT p123 $?" ) &
( $PY $S/c25_p4slice25.py $K/geomK $R/p4 --legs Leg_L_Wing,Leg_L_Body,Leg_R_Body,Leg_R_Wing --lever $BASE weld=0.95,0.06 > $R/p4.log 2>&1; echo "EXIT p4 $?"
  A=$R/audit; mkdir -p $A
  $PY $S/c25_mirror25.py $R/p4/slice $R/p4/slice > $A/mirror.log 2>&1; echo "mirror $?"
  C25_ROWS=$A/rows C25_LINKROUND=.30 $PY $S/c25_leg25.py $R/p4 > $A/leg25.log 2>&1
  $PY $S/c25_weldgate25.py $R/p4 > $A/weld.log 2>&1; echo "weld $?"
  $PY $S/c25_gen25.py $R/p4 --ref7 $K/p4-pilot7 > $A/gen25.log 2>&1; echo "gen $?"
  C25_LINKROUND=.30 $PY $S/c25_sup25.py $R/p4 > $A/sup25.log 2>&1; echo "sup $?" ) &
( $PY $S/c25_p5slice25.py c25-run333/coupon/C25-MOD-NOT-R7.3mf $R/p5 > $R/p5.log 2>&1; echo "EXIT p5 $?"
  mkdir -p $R/audit; $PY $S/c25_p5audit25.py $R/p5 > $R/audit/p5g8.log 2>&1; echo "g8 $?" ) &
wait; echo KITDONE $1
