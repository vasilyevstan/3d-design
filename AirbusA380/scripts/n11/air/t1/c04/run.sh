cd /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air/t1
APU_RB=1.05 /Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python -u g_apu.py run9/aft.gcode.3mf run9 > c04/g_apu-run9.log 2>&1
APU_RB=1.05 /Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python -u g_apu.py run9/aft.gcode.3mf run9-ctl-relabel-T4 --relabel-shroud 4 --expect-fail > c04/ctl-relabel.log 2>&1
APU_RB=1.05 /Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python -u g_apu.py run9/aft.gcode.3mf run9-ctl-relabel-T0 --relabel-shroud 0 --expect-fail > c04/ctl-relabel-T0.log 2>&1
APU_RB=1.05 /Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python -u g_apu.py run9/aft.gcode.3mf run9-K-LIPEND-thin --k-lipend thin --expect-fail > c04/ctl-klipend.log 2>&1
/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python -u g_apu.py run9/aft.gcode.3mf run9-noRB > c04/norb.log 2>&1; echo "no-APU_RB rc $?" >> c04/norb.log
