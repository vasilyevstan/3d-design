#!/bin/bash
# usage: run_inst.sh NAME <g_install args...>   (absolute paths; memguard 6 GB; log a3/inst/NAME.log)
AIR=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10/air
P=/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python
N=$1; shift; cd $AIR/b10
$P ../../gear/src/memguard.py --max-gb 6 -- $P -u $AIR/work/g_install.py "$@" --tag $N --json $AIR/a3/inst/$N.json > $AIR/a3/inst/$N.log 2>&1
