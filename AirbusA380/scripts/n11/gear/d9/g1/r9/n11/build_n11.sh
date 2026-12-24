#!/bin/bash
# N11 gear build (code round g1/r9/n11 = r9/e srcp + N11 item hooks; items in R11/items, selected by N11_ITEMS).
# usage: build_n11.sh OUTDIR [ENV=VAL ...]     e.g. build_n11.sh $R11/d1/prod N11_ITEMS=g1   (NOSLICE=1 for CAD only)
# r9/e production arguments and env (build_e.sh prod 14.28 8.14 G1_NFLAT_M=0.45); layout pinned to the r9/e layout so every
# untouched part keeps its r9/e bytes (G1_LAYOUT_PIN=1 default here; the build asserts every pinned XY gap > 0.5).
R=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10
PY=/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python
R11=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/gear
G=$R11/g1/r9/n11; S=$G/srcp; W=$R11/g1/r9/work
O=$1; shift
export G1_AIR_NPZ=$R/air/a2/b12b/n10v6.npz G1_SOCK_DIR=$R/gear/g1/r6/pin MG_BRACE_END_X=188.60 MG_BRACE_REACH=188.40
export MG_PAD_DW=14.28 MG_PAD_DB=8.14 G1_LINK_CAP_DZ=0.20 G1_ROD_RIDGE_DZ=0.20 G1_NFLAT_M=0.45
export G1_LAYOUT_PIN=1
for kv in "$@"; do export "$kv"; done
CFG=$R11/tools/cfg.py; PIN=$($PY $CFG layout.pin)
if [ "$PIN" = 1 ]; then export G1_LAYOUT_REF=$($PY $CFG layout.ref); else unset G1_LAYOUT_REF; fi
cd $R11/g1
B="--trimW -1.62 --trimB -0.10 --inset 0.10 --dyW 0.059"
[ -e $O ] && { echo "refusing to overwrite $O"; exit 3; }
mkdir -p $(dirname $O)
L=$(dirname $O)/build_$(basename $O).log
$PY -B $S/n10_g1_build.py $O $B > $L 2>&1; e=$?; echo "$O BUILD EXIT $e (items '${N11_ITEMS:-}')"
[ $e -ne 0 ] && exit $e
shasum -a 256 $W/mg_b13.py > $O/mg_b13.sha256
echo "trimW -1.62 trimB -0.10 inset 0.10 dyW 0.059 MG_BRACE_END_X 188.60 MG_BRACE_REACH 188.40 MG_PAD_DW 14.28 MG_PAD_DB 8.14 G1_LINK_CAP_DZ=0.20 G1_ROD_RIDGE_DZ=0.20 (B rod ridge above print z 1.16) N tenon shear z0=${G1_NTEN_Z0:-19.935} k=${G1_NTEN_K:-tan8.5} shear=${G1_NTEN_SHEAR:-1} N11_ITEMS=${N11_ITEMS:-} $*" > $O/build_args.txt
A=$($PY $CFG ref.prod)
echo "layout pin $PIN ${G1_LAYOUT_REF:-(packed from the current parts)}" >> $O/build_args.txt
if [ "$PIN" = 1 ]; then nd=0; for f in $A/stl/body/*.stl $A/stl/*.stl; do b=${f#$A/}; cmp -s $f $O/$b || { echo "STL DIFF vs ref $b"; nd=$((nd+1)); }; done; echo "$O pinned: $nd STL differ vs ref $A"; fi
[ -n "$NOSLICE" ] && { echo "$O NOSLICE"; exit 0; }
$PY -B $S/n10_g1_slice.py $O > $(dirname $O)/slice_$(basename $O).log 2>&1; echo "$O SLICE EXIT $?"
