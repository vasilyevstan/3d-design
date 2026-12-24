cd /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air/t1
P=/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python
M="$P ../work/memguard.py --max-gb 5 -- $P -u"
G=run10/aft.gcode.3mf; L=run10/tail-lines-p1a.json; N10G=../a2/ncg/aft.gcode.3mf
$M f1/g_port_clean.py run10 run10 > f1/port-clean-run10.log 2>&1 &
$M f1/g_port_clean.py run9 ctl-run9 --expect-fail > f1/port-clean-ctl-run9.log 2>&1 &
APU_RB=1.05 $M g_apu.py $G run10 > f1/g_apu-run10.log 2>&1 &
APU_RB=1.05 $M g_apu.py $G run10-K-LIPEND-thin --k-lipend thin --expect-fail > f1/ctl-klipend.log 2>&1 &
wait
APU_RB=1.05 $M g_apu.py $G run10-ctl-relabel-T4 --relabel-shroud 4 --expect-fail > f1/ctl-relabel.log 2>&1 &
$M g_apu_open.py $G $L run10 > f1/apu-open-run10.log 2>&1 &
$M g_apu_open.py $N10G $L N10 --expect-fail > f1/apu-open-ctl-N10.log 2>&1 &
$M g_apu_open.py $G $L run10-K-ROOF --k-roof --expect-fail > f1/apu-open-ctl-kroof.log 2>&1 &
wait
$M g_core.py P1A $G $L run10 > f1/g_core-run10.log 2>&1 &
$M g_core.py P1A $G $L run10-K-DEEP --k-deep --expect-fail > f1/g_core-ctl.log 2>&1 &
$P -u g_sup.py $N10G N10 $G run10 > f1/g_sup-run10.log 2>&1 &
$P -u g_sup.py $N10G N10 run3/aft.gcode.3mf run3-noblocker --expect-fail > f1/g_sup-ctl.log 2>&1 &
wait
echo ALLDONE > f1/done
