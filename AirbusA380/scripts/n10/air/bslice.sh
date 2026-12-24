#!/bin/bash
# usage: bslice.sh DIR NAME  -> slices DIR/NAME.3mf to DIR/NAME.gcode.3mf (absolute paths; scratch CF home avoids the macOS window-restore modal)
D=$(cd "$1" && pwd); N=$2
CFFIXED_USER_HOME=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10/air/work/bshome /usr/bin/time -p /Applications/BambuStudio.app/Contents/MacOS/BambuStudio --slice 0 --export-3mf "$D/$N.gcode.3mf" "$D/$N.3mf" > "$D/$N.slice.log" 2>&1
echo "exit $?" >> "$D/$N.slice.log"
