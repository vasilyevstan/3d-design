#!/bin/bash
# Review packet for one candidate build: two-sided outline at the four locked photo cameras, zebra and glossy surface
# renders, glance pairs (photo | print-palette model at the same crop) plus the owner's viewport look, the owner-view
# cameras (ref/cameras/owner-*.json, framed to his screenshots), a no-glass diagnostic (panes hidden), G-edge / G-lamp
# (face.py, on lamp.py's re-read of the lamp tops), G-face / G-crown (nose.py), G-wiper (wiper.py --controls) and G-topology.
# Usage: Antares/agents/tools/review.sh <new-out-dir> [blend] [base-packet]   (default blend Antares/Exterior-study.blend;
# base-packet: the previous candidate's review packet, or ANTARES_BASE_PACKET; without one viewscmp, and so the packet, fails)
# The reference photographs are not in the repository: put them in Antares/agents/ref/photos/ or set ANTARES_PHOTOS.
# Fails closed (exit 1): the output folder must be new or empty; zebra, glance, no-glass, lamp, nose and topology must
# exit 0 (against final targets: not provisional, nothing pending); views must exit 0, or 1 with every failing row listed
# in ref/inherited_fails.json "views" and viewscmp showing none of them larger than in the base packet; face must exit 0,
# or 1 with every failing row a lead deferral (inherited_fails.json "deferrals") no worse than its recorded max; every
# expected image and report must exist, be non-empty and decode; the blend must not change during the run. packet.json
# binds the packet to the blend's sha256 (see packet_check.py).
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
  --line-map "$REF/line_map.json" --edge-z lip --out "$OUT/views"
stage zebra $PY zebra --blend "$BLEND" --cameras "${CAMS[@]}" --out "$OUT/zebra"
stage glance $PY glance --blend "$BLEND" --cameras "${CAMS[@]}" "$C"/owner-*.json front34 rear34 side_L --lines "${LINES[@]}" \
  --out "$OUT/glance"
# No-glass diagnostic: the same pairs with the window panes hidden (render only), so likeness is not pane-assisted.
stage noglass $PY glance --blend "$BLEND" --cameras "$C/photo-front.json" "$C/photo-side.json" --lines "$L/photo-front.json" \
  "$L/photo-side.json" --exclude '(?i)shadow floor|not for print|glass$' --out "$OUT/noglass"
# G-edge / G-lamp at the photo-front camera against the measured face targets (ref/face_targets.json, c2 L2.1).
# The lamp re-read (lead L2.1.4): the lamp top line T, the corner (y_c, z_c, y_e) and YCS_model, read from this blend.
stage lamp python3 "$HERE/lamp.py" --blend "$BLEND" --targets "$REF/face_targets.json" --out "$OUT/lamp"
# With ref/guard.json frozen (c3 Item 5) the face stage also reports the guard rows against the base candidate.
GUARD=(); [ -f "$REF/guard.json" ] && GUARD=(--guard "$REF/guard.json")
stage face python3 "$HERE/face.py" --blend "$BLEND" --targets "$REF/face_targets.json" --lamp-read "$OUT/lamp/lamp_read.json" \
  --out "$OUT/face" ${GUARD[@]+"${GUARD[@]}"}
# G-face / G-crown at the photo-side camera and against CRV (c2 lead L2.1 ruling R3/R4).
stage nose python3 "$HERE/nose.py" --blend "$BLEND" --targets "$REF/face_targets.json" --out "$OUT/nose"
# G-wiper with its controls (c4 Item 0); packet_check requires it under guard.json wiper_scope "active". Retired under
# "excluded" (c6 Item 0: the owner excludes headlamp wipers; owner_rule.py proves the removal).
if python3 -c "import json,sys; sys.exit(json.load(open('$REF/guard.json')).get('wiper_scope') != 'active')" 2>/dev/null; then
  stage wiper python3 "$HERE/wiper.py" --blend "$BLEND" --out "$OUT/wiper" --controls
fi
# Views rows against the previous candidate's packet (c2 validation, lead C02).
BASE=${3:-${ANTARES_BASE_PACKET:-}}
if [ -n "$BASE" ] && [ -f "$BASE/views/report.json" ]; then
  stage viewscmp python3 "$HERE/viewscmp.py" "$BASE/views/report.json" "$OUT/views/report.json" "$OUT/viewscmp.json"
else
  echo "viewscmp: no base packet with views/report.json (${BASE:-unset})" > "$OUT/viewscmp.log"; echo "viewscmp rc=2"; echo "viewscmp 2" >> "$OUT/rc.txt"
fi
# G-topology on fresh STL exports of every object (controls: topology.py --controls, rerun when the gate code changes).
stage topology python3 "$HERE/topology.py" "$BLEND" "$OUT/topology" --baseline "$REF/topology_baseline_c6.json"   # c6 Item 0: c5 minus the headlamp wipers and the oval badge
grep -h 'RESULT' "$OUT"/*/report.md 2>/dev/null
python3 "$HERE/packet_check.py" "$OUT" "$BLEND" "$SHA0"
