#!/bin/bash
# B14b: as build22.sh with the N-leg from LEGW/LEGA (new leg: the r9/b m045 flat)
cd /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10/air
P=/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python
LW=${LEGW:?}; LA=${LEGA:?}
NBAY_FILL=$LW,$LA NLG_CLOSE=1 NLG_LEGCUT=$LW,$LA,a2/b12b/N-leg__fixed__white.stl,a2/b12b/N-leg__fixed__alloy.stl,a2/b12b/flange-prism.stl NLG_LEGCUT_C=0.45 NLG_LEGCUT_Z0=14.0 NSOCK_SOLID=3.2,19.875,22.0 $P work/a0_build.py $1 --ribs --stand-tilt 10 --ncg-dens 70 --ncg-mesh a2/inset260.stl --chamfer 1.20 --nlg-dx 2.059 --bay-wall 29.20 $2
