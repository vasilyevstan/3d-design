#!/bin/bash
# f139c: f139 (X+ +0.040) with the tongue trim in the landfill manifold pass (no host re-mesh)
cd /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10/air
export NTONGUE_TRIM=../gear/g1/r9/e/prod/stl/body/N-leg__fixed__white.stl,../gear/g1/r9/e/prod/stl/body/N-leg__fixed__alloy.stl,0.10 NSOCK_SHEAR=0,19.935 NSOCK_XPLUS=0.040,20.000 NTONGUE_ONEPASS=1 NBAY_BLKBOX=24.5,29.4,4.5,19.875,24.71 NBAY_BLK_ONLYBOX=1 NBAY_BLKBOX2=17.0,25.3,3.5,12.0,20.6 LANDFILL_ABOVE_ORIG=1 LANDFILL_XF_LOW=24.55,19.28,taper LANDFILL_WALL_LOCAL=28.6,29.7,1.3,2.7,0.03
LEGW=../gear/g1/r9/b-nleg/m045/stl/body/N-leg__fixed__white.stl LEGA=../gear/g1/r9/b-nleg/m045/stl/body/N-leg__fixed__alloy.stl LANDFILL=24.85,45,0.34,0.60,1 bash a2/b15/build22n.sh a2/b15/f139c --ncg-mod > a2/b15/f139c.build.log 2>&1 && bash work/bslice.sh a2/b15/f139c fore
echo CHAIN-DONE
