#!/bin/bash
W=$(cd "$(dirname "$0")" && pwd)
one(){ n=$1; CFFIXED_USER_HOME=$W/bshome /usr/bin/time -p /Applications/BambuStudio.app/Contents/MacOS/BambuStudio --slice 0 --export-3mf "$W/$n/$n.reslice.gcode.3mf" "$W/$n/$n.3mf" > "$W/$n/slice.log" 2>&1; echo "exit $?" >> "$W/$n/slice.log"; }
one P1A-aft-body-tail & one P2-wings-stabs-spars & wait
one G1-gear-G1W-G1A-C1 & one STAND-b10s3c & one P0-fit-proof & wait
echo ALLDONE
