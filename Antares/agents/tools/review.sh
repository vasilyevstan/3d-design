#!/bin/bash
# Review packet for one candidate build: two-sided outline at the four locked photo cameras, zebra and glossy surface
# renders, glance pairs (photo | print-palette model at the same crop) plus the owner's viewport look, the owner-view
# cameras (ref/cameras/owner-*.json, framed to his screenshots), a no-glass diagnostic (panes hidden) and G-topology.
# Usage: Antares/agents/tools/review.sh <new-out-dir> [blend]   (default blend Antares/Exterior-study.blend)
# The reference photographs are not in the repository: put them in Antares/agents/ref/photos/ or set ANTARES_PHOTOS.
# Fails closed (exit 1): the output folder must be new or empty; zebra, glance, no-glass and topology must exit 0;
# views must exit 0, or 1 with every failing row listed in ref/inherited_fails.json; every expected image and report
# must exist; the blend must not change during the run. packet.json binds the packet to the blend's sha256.
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
ANT=$(cd "$HERE/../.." && pwd)
OUT=${1:?usage: review.sh <new-out-dir> [blend]}; BLEND=$(cd "$(dirname "${2:-$ANT/Exterior-study.blend}")" && pwd)/$(basename "${2:-$ANT/Exterior-study.blend}")
if [ -d "$OUT" ] && [ -n "$(ls -A "$OUT")" ]; then echo "review: $OUT is not empty; use a new folder"; exit 2; fi
mkdir -p "$OUT"; OUT=$(cd "$OUT" && pwd)
SHA0=$(shasum -a 256 "$BLEND" | cut -d' ' -f1)
REF=$ANT/agents/ref; C=$REF/cameras; L=$REF/lines
V="photo-front photo-side photo-rear-left photo-rear-right"
CAMS=(); LINES=()
for v in $V; do CAMS+=("$C/$v.json"); LINES+=("$L/$v.json"); done
PY="python3 $HERE/compare.py"
: > "$OUT/rc.txt"
stage() { local name=$1; shift; "$@" > "$OUT/$name.log" 2>&1; local rc=$?; echo "$name rc=$rc"; echo "$name $rc" >> "$OUT/rc.txt"; }
stage views $PY views --blend "$BLEND" --cameras "${CAMS[@]}" side_L front rear top front34 rear34 --lines "${LINES[@]}" \
  --line-map "$REF/line_map.json" --out "$OUT/views"
stage zebra $PY zebra --blend "$BLEND" --cameras "${CAMS[@]}" --out "$OUT/zebra"
stage glance $PY glance --blend "$BLEND" --cameras "${CAMS[@]}" "$C"/owner-*.json front34 rear34 side_L --lines "${LINES[@]}" \
  --out "$OUT/glance"
# No-glass diagnostic: the same pairs with the window panes hidden (render only), so likeness is not pane-assisted.
stage noglass $PY glance --blend "$BLEND" --cameras "$C/photo-front.json" "$C/photo-side.json" --lines "$L/photo-front.json" \
  "$L/photo-side.json" --exclude '(?i)shadow floor|not for print|glass$' --out "$OUT/noglass"
# G-topology on fresh STL exports of every object (controls: topology.py --controls, rerun when the gate code changes).
stage topology python3 "$HERE/topology.py" "$BLEND" "$OUT/topology"
grep -h 'RESULT' "$OUT"/*/report.md 2>/dev/null
python3 "$HERE/packet_check.py" "$OUT" "$BLEND" "$SHA0"
