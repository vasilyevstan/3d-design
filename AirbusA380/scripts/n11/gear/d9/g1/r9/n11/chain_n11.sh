#!/bin/bash
# N11 gear chain = r9/e chain_e.sh on an N11 run dir (RUN/prod built by build_n11.sh). Logs and shadows in RUN; code in g1/r9/n11.
# usage: chain_n11.sh RUN [ENV=VAL ...]   (pass the round's N11_ITEMS / N11_G?_FB so every gate that imports GEOM rebuilds the same items)
R=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10
PY=/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python
R11=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/gear
G9=$R11/g1/r9; CODE=$G9/n11; RC=$G9/c; S=$CODE/srcp; W=$G9/work; F=$R/air/a2/b15/f136j; G=$R11/g1
D9=$R/gear/g1/r9; DC=$D9/c; GD=$R/gear/g1
C=$1; shift
for kv in "$@"; do export "$kv"; done
export G1_AIR_NPZ=$R/air/a2/b12b/n10v6.npz G1_SOCK_DIR=$R/gear/g1/r6/pin MG_BRACE_END_X=188.60 MG_BRACE_REACH=188.40 MG_PAD_DW=14.28 MG_PAD_DB=8.14 G1_NFLAT_M=0.45
# per-run config: the joint group and G-JOINT-GEOM use the n11 srcp (item hooks); everything else as R11/config.json
$PY -c "import json,sys; c=json.load(open(sys.argv[1])); c['round']=sys.argv[2]; c['joint_gates']=sys.argv[3]; json.dump(c,open(sys.argv[2]+'/config.json','w'),indent=1)" $R11/config.json $C $S/n10_g1_gates.py
export G1_CONFIG=$C/config.json
CFG=$R11/tools/cfg.py; T=$($PY $CFG prod); O=$C/$T; SOCK=$($PY $CFG sockdir); SLBL="$($PY $CFG sock_label)"; JG=$($PY $CFG joint_gates)
echo "chain_n11 $C items '${N11_ITEMS:-}' fb g1=${N11_G1_FB:-0} g2=${N11_G2_FB:-0} g3=${N11_G3_FB:-0} g4=${N11_G4_FB:-0} g5=${N11_G5_FB:-0} g6=${N11_G6_FB:-0} JG=$JG"
cd $G
# ---- independent of g1-gates.json
[ -f $C/build_e_prod.out ] || cp $C/build_prod.log $C/build_e_prod.out
mkdir -p $C/jshadow
for f in $O/*; do b=${f##*/}; case $b in g1-gates.json|gates.log|deposits.pkl) ;; *) ln -sfn ../$T/$b $C/jshadow/$b;; esac; done
( G1_AIR_NPZ=$R/air/a2/b15/sock/n10v7.npz G1_SOCK_DIR=$SOCK G1_LOG=$C/joint-progress.log $PY -B $JG $C/jshadow --only joint > $C/joint_f136j.log 2>&1; echo "JOINT EXIT $?" >> $C/joint_f136j.log; echo "joint done" ) &
( cd $C && $PY -B $CODE/g_insert_reg.py $T $SOCK/deposited-fore.json "$SLBL" > $C/insert_reg_f136j.raw 2>&1; echo "INSERT EXIT $?" >> $C/insert_reg_f136j.raw
  grep -v -i warning $C/insert_reg_f136j.raw | grep -v "to_planar" > $C/insert_reg_f136j.log; echo "insert done" ) &
( $PY -B $W/mouth_m.py $F/fore.gcode.3mf $F/a0-spec.json $C/mouth_v2_f136j_prod.json r9c:$O:$O/sliced.3mf:1 ctl_f010:$GD/r6/ctl_f010:$GD/r6/ctl_f010/sliced.3mf:1 r7:$GD/r7/d:$GD/r7/d/sliced.3mf:1 K6_m015:$GD/r9/b-nleg/k6_m015:$GD/r9/b-nleg/k6_m015/sliced.3mf:1 > $C/mouth_v2_f136j_prod.log 2>&1; echo "mouth f136j EXIT $?" >> $C/mouth_v2_f136j_prod.log; echo "mouth f136j done" ) &
( G1_AIR_NPZ=$R/air/a2/b15/sock/n10v7.npz G1_SOCK_DIR=$SOCK $PY -B $CODE/g_joint_geom.py $O --json $C/g_joint_geom.json > $C/g_joint_geom.log 2>&1; echo "joint geom EXIT $?" )
( $PY -B $W/nleg_dep_r8.py $O --label r9/c > $C/nleg_dep_$T.log 2>&1; echo "nleg dep EXIT $?" ) &
( $PY -B $S/n10_g1_nlg_straight.py $O > $C/nlgs_$T.log 2>&1; echo "nlgs EXIT $?" ) &
( $PY -B $W/mouth_m.py $R/air/a3/kit-b14.gcode.3mf $R/air/a2/b12b/f120/a0-spec.json $C/mouth_v2_b14_$T.json r9c:$O:$O/sliced.3mf:1 > $C/mouth_v2_b14_$T.log 2>&1; echo "mouth b14 EXIT $?" ) &
( $PY -B $W/mouth_m.py $R/air/a2/b15/f125/fore.gcode.3mf $R/air/a2/b15/f125/a0-spec.json $C/mouth_v2_f125_$T.json r9c:$O:$O/sliced.3mf:1 > $C/mouth_v2_f125_$T.log 2>&1; echo "mouth f125 EXIT $?" ) &
( $PY $RC/t_stance_r9c.py $D9/t1pad $C/tstance-t1pad > $C/tstance_t1pad_c.log 2>&1; echo "tstance t1pad (control) EXIT $? (must be 1)" ) &
( cd $C && $PY $CODE/n10_g1_asmcheck_r6.py $T $RC/asm-allow.json $RC/asm_probe.json $DC/prod > $C/asmcheck_r6_prod.log 2>&1; echo "EXIT $?" >> $C/asmcheck_r6_prod.log; echo "asmcheck r6 done" ) &
( $PY $RC/n10_g1_asmcheck_r5.py $O $RC/asm-allow.json > $C/asmcheck_r5_$T.log 2>&1; echo "EXIT $?" >> $C/asmcheck_r5_$T.log; echo "asmcheck r5 done" ) &
# ---- full gates (writes prod/deposits.pkl, g1-gates.json)
G1_LOG=$C/gates-progress-prod.log $PY -B $S/n10_g1_gates.py $O > $C/gates_$T.log 2>&1; echo "gates EXIT $?"
cp $C/gates_$T.log $O/gates.log
# N11: g_members and g_r9e read prod/deposits.pkl (written by the full gates), so they run after them
( $PY -B $CODE/g_members.py $O --json $C/g_members.json > $C/g_members.log 2>&1; echo "members EXIT $?" ) &
( cd $C && $PY -B $CODE/g_r9e.py $T > $C/g_r9e.log 2>&1; echo "g_r9e EXIT $?" ) &
( $PY -B $W/g_rearlow_r9.py $O --r8f $R/gear/g1/r8/f --k3 $D9/k3pad --json $O/g-rearlow.json > $C/rearlow_$T.log 2>&1; echo "rearlow EXIT $?" ) &
( $PY -B $S/n10_g1_centred_seat.py $O > $C/centred_$T.log 2>&1; echo "centred EXIT $?"; $PY $RC/t_stance_r9c.py $O $O/tstance > $C/tstance_$T.log 2>&1; echo "tstance EXIT $?" ) &
( $PY -B $W/gate_c01_fit.py $O --json $O/gate_c01.json > $C/mg_c01_$T.log 2>&1; echo "mg C01 EXIT $?" ) &
( $PY -B $W/gate_c02_conceal.py $O --json $O/gate_c02.json > $C/mg_c02_$T.log 2>&1; echo "mg C02 EXIT $?" ) &
( $PY -B $W/gate_c02_v3b.py $O --json $O/gate_c02_v3b.json > $C/c02v3b_$T.log 2>&1; echo "C02 v3-B EXIT $?" ) &
( $PY -B $W/gate_c03_bta.py $O --json $O/gate_c03.json > $C/mg_c03_$T.log 2>&1; echo "mg C03 EXIT $?" ) &
( $PY -B $W/gate_c06_tread.py $O --json $O/gate_c06.json > $C/mg_c06_$T.log 2>&1; echo "mg C06 EXIT $?" ) &
( $PY -B $W/gate_brace_v3.py $O --ctl-g $R/gear/g1/r8/g --ctl-lift $R/gear/g1/r8/c2_lift --ctl-top1 $R/gear/g1/r8/c2_top1 --ctl190 $R/gear/g1/r8/ctl_x190h --out $O/gate_brace_v3.txt --json $O/gate_brace_v3.json > $C/brace_v3_$T.log 2>&1; echo "brace v3 EXIT $?" ) &
( cd $C && $PY -B $CODE/g_ridge_r9e.py $T $D9/d/prod-pre-rodtop $DC/prod $D9/d/alt-rodtop g_ridge_r9e.json > $C/g_ridge_r9e.raw 2>&1; echo "ridge EXIT $?" >> $C/g_ridge_r9e.raw
  grep -v -i warning $C/g_ridge_r9e.raw | grep -v "to_planar" > $C/g_ridge_r9e.log; echo "ridge done" ) &
$PY -B $S/n10_g1_colour.py $O $R/gear/g1/r2 > $C/colour_$T.log 2>&1; echo "colour EXIT $?"
$PY -B $S/n10_g1_ltyre_main.py $O > $C/ltyre_$T.log 2>&1; echo "ltyre EXIT $?"
$PY -B $S/n10_g1_tyres.py $O --json $O/tyres-r9.json --label r9/c --expect-round > $C/tyres-r9c.log 2>&1; echo "tyres EXIT $?"
$PY -B $S/n10_g1_masses.py $O $O/masses.json > $C/masses_$T.log 2>&1; echo "masses EXIT $?"
# ---- seat shadow (g_r9e_seat.py = r9/d g_r9d.py) + re-reads
cd $C
mkdir -p $C/seat
for f in $O/*; do b=${f##*/}; case $b in g1-gates.json|gates.log|centred-seat.json|g-rearlow.json|tstance|gate_c02_v3b.json|gate_c02.json) ;; *) ln -sfn ../$T/$b $C/seat/$b;; esac; done
$PY -B $CODE/g_r9e_seat.py $T $DC/prod $D9/k3pad seat g_r9e_seat.json > g_r9e_seat.log 2>&1; echo "g_r9e_seat EXIT $?" | tee -a g_r9e_seat.log
cd $G
( $PY -B $RC/g_rearlow_b10.py $C/seat --r8f $R/gear/g1/r8/f --k3 $D9/k3pad --pitch 14.88 --json $C/seat/g-rearlow-b10.json > $C/rearlow_seat.log 2>&1; echo "rearlow@14.88 seat EXIT $?" ) &
( $PY $RC/t_stance_r9c.py $C/seat $C/seat/tstance > $C/tstance_seat.log 2>&1; echo "tstance seat EXIT $?" ) &
( $PY -B $W/gate_c02_conceal.py $C/seat --json $C/seat/gate_c02.json > $C/mg_c02_seat.log 2>&1; echo "mg C02 seat EXIT $?" ) &
( $PY -B $W/gate_c02_v3b.py $C/seat --json $C/seat/gate_c02_v3b.json > $C/c02v3b_seat.log 2>&1; echo "C02 v3-B seat EXIT $?" ) &
wait
$PY -B $S/n10_g1_ready.py $O > $C/ready_$T.log 2>&1; echo "ready EXIT $?"
[ -f $C/build_e_prod.out ] || cp $C/build.out $C/build_e_prod.out
G1_RUN_DIR=$C $PY -B $CODE/gather_lines_r9e.py > $C/gather.out 2>&1; echo "gather EXIT $?"; cat $C/gather.out | head -30
echo CHAIN_N11 $C DONE
