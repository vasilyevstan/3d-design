#!/bin/bash
# Show FILE in the owner's single Blender window (owner rule: never open a second Blender app).
# Closes every open Blender GUI window (headless `-b` runs are left alone), opens exactly one with FILE, then checks
# that one window is running and that Blender's recent-files list shows FILE.
# Usage: tools/show-blend.sh FILE.blend
# macOS: from a non-GUI shell, `open -a` without -n cannot hand a file to a running Blender (it fails with -600 or
# starts a second copy), so the old window is closed and one new window is opened with -n.
F="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
gui() { ps -axo pid=,command= | grep "/Applications/Blender.app/Contents/MacOS/Blender" | grep -v grep | grep -v -- " -b " | awk '{print $1}'; }
P=($(gui))
if [ ${#P[@]} -gt 0 ]; then
  echo "closing previous Blender window(s): ${P[*]}"
  kill -TERM "${P[@]}"
  for i in $(seq 1 10); do sleep 1; [ -z "$(gui)" ] && break; done
  P=($(gui)); [ ${#P[@]} -gt 0 ] && kill -KILL "${P[@]}" && sleep 1
fi
open -n -a /Applications/Blender.app "$F"
for i in $(seq 1 30); do sleep 1; [ -n "$(gui)" ] && break; done
sleep 8
P=($(gui))
RF=$(ls -t ~/Library/Application\ Support/Blender/*/config/recent-files.txt 2>/dev/null | head -1)
TOP=$(head -1 "$RF" 2>/dev/null)
echo "SHOW blender windows ${#P[@]} (pid ${P[*]}); recent top: $TOP"
[ ${#P[@]} -eq 1 ] && [ "$TOP" = "$F" ] || { echo "SHOW FAIL: expected one Blender window showing $F"; exit 1; }
echo "SHOW OK"
