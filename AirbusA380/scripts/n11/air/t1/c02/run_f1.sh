cd /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air/t1/c02
P=/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python
M="$P ../../work/memguard.py --max-gb 6 -- $P -u"
GB_P1A=run10 $M g_byte_v3.py N11-run10 > gbyte-run10.log 2>&1 &
GB_P1A=run10 $M g_byte_v3.py N11-ctl-K4 --ctl K4 > gbyte-run10-ctl-K4.log 2>&1 &
wait
GB_P1A=run9 $M g_byte_v3.py N11-ctl-run9port > gbyte-run9-newov.log 2>&1 &
wait
