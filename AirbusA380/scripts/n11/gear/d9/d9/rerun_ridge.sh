#!/bin/bash
# d9: re-run g_ridge_r9e.py (G-FROZEN m2 control made co-cover aware + g1v2 control) and the chain gather, same env as chain_n11.sh
R=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10
PY=/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python
R11=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/gear
CODE=$R11/g1/r9/n11; C=$R11/d9; D9=$R/gear/g1/r9; DC=$D9/c
export N11_ITEMS=g2,m2,g1v2
export G1_AIR_NPZ=$R/air/a2/b12b/n10v6.npz G1_SOCK_DIR=$R/gear/g1/r6/pin MG_BRACE_END_X=188.60 MG_BRACE_REACH=188.40 MG_PAD_DW=14.28 MG_PAD_DB=8.14 G1_NFLAT_M=0.45
export G1_CONFIG=$C/config.json
T=$($PY $R11/tools/cfg.py prod)
cd $C && $PY -B $CODE/g_ridge_r9e.py $T $D9/d/prod-pre-rodtop $DC/prod $D9/d/alt-rodtop g_ridge_r9e.json > $C/g_ridge_r9e.raw 2>&1; echo "ridge EXIT $?" >> $C/g_ridge_r9e.raw
grep -v -i warning $C/g_ridge_r9e.raw | grep -v "to_planar" > $C/g_ridge_r9e.log; echo "ridge done"
cd $R11/g1 && G1_RUN_DIR=$C $PY -B $CODE/gather_lines_r9e.py > $C/gather.out 2>&1; echo "gather EXIT $?"
