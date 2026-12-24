#!/bin/bash
# r9/e (B14h s2 gear): r9/d/prod + the N-leg tenon sheared above Z_L 19.935 onto the ruled 8.5 deg stroke
# (x' = x + tan8.5 (z - 19.935); y, z unchanged). srcp = r9/d/srcp + n_tenon_shear() in n10_g1_geom.py nose_leg (nothing else differs).
# usage: build_e.sh NAME DW DB [ENV=VAL ...]   (build_e.sh prod 14.28 8.14 G1_NFLAT_M=0.45); NOSLICE=1 for CAD-only controls
R=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10
PY=/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python
G=$R/gear/g1/r9/e; S=$G/srcp; W=$R/gear/g1/r9/work
N=$1; DW=$2; DB=$3; shift 3
export G1_AIR_NPZ=$R/air/a2/b12b/n10v6.npz G1_SOCK_DIR=$R/gear/g1/r6/pin MG_BRACE_END_X=188.60 MG_BRACE_REACH=188.40
export MG_PAD_DW=$DW MG_PAD_DB=$DB G1_LINK_CAP_DZ=0.20 G1_ROD_RIDGE_DZ=0.20
export G1_LAYOUT_REF=$R/gear/g1/r9/d/prod/parts.json
for kv in "$@"; do export "$kv"; done
cd $R/gear/g1
B="--trimW -1.62 --trimB -0.10 --inset 0.10 --dyW 0.059"
[ -e $G/$N ] && { echo "refusing to overwrite $G/$N"; exit 3; }
$PY -B $S/n10_g1_build.py $G/$N $B > $G/build_$N.log 2>&1; e=$?; echo "$N BUILD EXIT $e"
[ $e -ne 0 ] && exit $e
shasum -a 256 $W/mg_b13.py > $G/$N/mg_b13.sha256
echo "trimW -1.62 trimB -0.10 inset 0.10 dyW 0.059 MG_BRACE_END_X 188.60 MG_BRACE_REACH 188.40 MG_PAD_DW $DW MG_PAD_DB $DB G1_LINK_CAP_DZ=0.20 G1_ROD_RIDGE_DZ=0.20 (B rod ridge above print z 1.16) N tenon shear z0=${G1_NTEN_Z0:-19.935} k=${G1_NTEN_K:-tan8.5} shear=${G1_NTEN_SHEAR:-1} $*" > $G/$N/build_args.txt
O=$G/$N; A=$R/gear/g1/r9/d/prod
for f in $A/stl/body/*.stl $A/stl/*.stl; do b=${f#$A/}; cmp -s $f $O/$b || echo "STL DIFF vs r9d-prod $b"; done
[ -n "$NOSLICE" ] && { echo "$N NOSLICE"; exit 0; }
$PY -B $S/n10_g1_slice.py $O > $G/slice_$N.log 2>&1; echo "$N SLICE EXIT $?"
