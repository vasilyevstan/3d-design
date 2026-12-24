set -e
cd /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10/air/b10
/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python ../../gear/src/memguard.py --max-gb 8 -- /Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python src/g2_build_b10.py s2c --swan --hull-fix --fill-slivers --w-cone 42 > s2c-build.log 2>&1
/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python src/slice_b10.py s2c > s2c-slice.log 2>&1
echo BUILD-SLICE-DONE
