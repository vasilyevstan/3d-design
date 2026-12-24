cd /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air
ENGR_DIR=t1/run10 /Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python work/engr_meas.py P1A t1/engr/p1a10-n11.json > t1/engr/p1a10-n11.log 2>&1
ENGR_DIR=t1/run10 ENGR_GCODE=$PWD/a2/ncg/aft.gcode.3mf /Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python work/engr_meas.py P1A t1/engr/p1a10-K1.json > t1/engr/p1a10-K1.log 2>&1
ENGR_DIR=t1/run10 /Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python work/engr_meas.py P1A t1/engr/p1a10-kfill.json --ctl-fill > t1/engr/p1a10-kfill.log 2>&1
cd t1
/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python g_engr.py n11 P1A engr/p1a10-n11.json run10/tail-lines-p1a.json > engr/g_engr-p1a10-n11.log 2>&1
/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python g_engr.py K1 P1A engr/p1a10-K1.json run10/tail-lines-p1a.json --expect-fail > engr/g_engr-p1a10-K1.log 2>&1
/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python g_engr.py kfill P1A engr/p1a10-kfill.json run10/tail-lines-p1a.json --expect-fail > engr/g_engr-p1a10-kfill.log 2>&1
echo done > f1/done2
