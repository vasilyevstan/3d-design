#!/bin/bash
# N12 gear display publish run (one command; the blend and views show exactly what prints). Swappable stand and P3 rows:
#   bash final_run_n12.sh [--stand DIR] [--p3 kit-b18|SLICED.3mf[:PLATE]] [--pitch DEG --pitch-src TEXT]
#                         [--kit KIT.gcode.3mf STL-DIR HANDOFF.txt] [--out DIR] [--no-render]
# Defaults: stand n12/air/s4/s4a, P3 kit-b18, pitch = the stand's settled S-AXIS (<stand>-gates-world.log 'GATE S-AXIS' first
# 'shipping-wc ... seat 10.00 -> P'), out n12/publish/gear. Without --kit the N12 pre-kit print set is built first (mk_printset_n12.py ->
# n12/gear/printset/n12-<stand>-p3<p3>: kit-b18 bytes for P1F/P1A/P2/C1/G1W (+P3), e1 G1A, p0n12 P0, Stand-1 from <stand>/sliced.3mf)
# and used as the kit. With --kit (the final kit: 3mf, its print STL dir, its handoff) everything else is the same.
# OUT is first moved to <OUT>-superseded-YYYYMMDD-HHMM; the master scripts (this dir) are copied to OUT/scripts/n12/gear/publish (W) and
# run there:
#   mk_inputs -> mk_swap (HANDOFF) -> prep_pose (HANG CHECK, THETA CHECK) -> check_stand, check_table -> mk_display_inputs --refs
#   -> kit_rows (KIT-ROWS) -> verify_inputs (INPUT SHA CHECK) -> mk_display_inputs -> build_display (AirbusA380.blend: Stand at the
#   settled pitch on the stand, bogies at the deposited hang; Table 22 tyres down) -> verify_display + post (G-BLEND-CLEAN) + run_controls
#   -> verify_objects (VERIFY-OBJECTS) -> kit_match (KIT-MATCH) -> stand heights -> blend_read_n12 + g_bogie_dir_n12 (G-BOGIE-DIR) +
#   g_tailstrike_n12 (G-TAILSTRIKE, A2.3 final-blend reader: a FAIL or a gap > 0.20 to the deposit replay stops the run) -> [renders: views (grey + AMS) +
#   rear-ams-shadow (SHADOW-NOSHADOW identity), N11 re-render + N11 stand heights, PnP cameras / owner camera / photo-pair, runway and
#   owner renders (PNP-*), G-VIS d9 items, proportions (both blends), G-STARTER (A2.4.3, + lit engine-ams crop N11 vs N12), boards
#   (make_boards_n12: CHECKs)] -> stage_publish_n12 -> verify_publish_n12 (PUBLISH-SET + controls) -> shasum -c.
#   With --kit: the print-set log <STL-DIR>.log must PASS for this kit, and a conductor-pack kit gets KIT-PLATES (kit_plates_n12) first.
#   --no-render skips the render block. Every Blender step runs with --python-exit-code 1. Stops at the first failure.
set -euo pipefail
RR=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012
G=$RR/n12/gear
M=$(cd "$(dirname "$0")" && pwd)
PY=/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/stand-env/bin/python
BL=/Applications/Blender.app/Contents/MacOS/Blender
N11B=$G/step0/AirbusA380-N11.blend
usage() { echo "usage: bash final_run_n12.sh [--stand DIR] [--p3 kit-b18|3MF[:PLATE]] [--pitch DEG --pitch-src TEXT] [--kit KIT STLDIR HANDOFF] [--out DIR] [--no-render]" >&2; exit 2; }
STAND=$RR/n12/air/s4/s4a
P3=kit-b18
PITCH=""
PSRC=""
KIT=""
OUT=$RR/n12/publish/gear
REN=1
while [ $# -gt 0 ]; do
  case "$1" in
    --stand) STAND=$2; shift 2 ;;
    --p3) P3=$2; shift 2 ;;
    --pitch) PITCH=$2; shift 2 ;;
    --pitch-src) PSRC=$2; shift 2 ;;
    --kit) [ $# -ge 4 ] || usage; KIT=$2; SD=$3; HO=$4; shift 4 ;;
    --out) OUT=$2; shift 2 ;;
    --no-render) REN=0; shift ;;
    *) usage ;;
  esac
done
STAND=$(cd "$STAND" && pwd)
case "$OUT" in /*) ;; *) OUT=$PWD/$OUT ;; esac
OUT=${OUT%/}
case "$OUT" in "$RR"/n10*|"$RR"/n11*|"$RR"/n12/air*|/tmp*|/private/tmp*|/var/*) echo "refusing OUT $OUT" >&2; exit 2 ;; esac
[ -f "$STAND/stand-body.stl" ] && [ -f "$STAND/sliced.3mf" ] || { echo "stand dir needs stand-body.stl, stand-world.stl, sliced.3mf" >&2; exit 2; }
SN=$(basename "$STAND")
GW=$(dirname "$STAND")/$SN-gates-world.log
SAX=""
[ -f "$GW" ] && SAX=$(grep -h "^GATE S-AXIS" "$GW" | head -1 | grep -oE "(shipping-wc|stress) [0-9.]+ seat [0-9.]+ -> [0-9.]+" | sed 's/ -> /=/' | paste -sd';' - || true)
if [ -z "$PITCH" ]; then
  LN=$(grep -n "^GATE S-AXIS" "$GW" | head -1 | cut -d: -f1)
  [ -n "$LN" ] || { echo "no GATE S-AXIS line in $GW: pass --pitch and --pitch-src" >&2; exit 2; }
  PITCH=$(sed -n "${LN}p" "$GW" | grep -oE "shipping-wc [0-9.]+ seat 10\.00 -> [0-9.]+" | head -1 | awk '{print $NF}')
  [ -n "$PITCH" ] || { echo "no 'shipping-wc ... seat 10.00 -> P' in $GW line $LN: pass --pitch" >&2; exit 2; }
  PSRC="${GW#$RR/} line $LN (GATE S-AXIS, settled world pitch at the deposited aft seat 10.00, shipping-wc CG): $(sed -n "${LN}p" "$GW" | grep -oE 'shipping-wc .*band [0-9.]+\.\.[0-9.]+' | head -1)"
fi
[ -n "$PSRC" ] || PSRC="--pitch $PITCH (command line)"
T0=$(date +%s)
if [ -z "$KIT" ]; then
  P3T=$( [ "$P3" = kit-b18 ] && echo b18 || basename "${P3%%:*}" .3mf )
  PS=$G/printset/n12-$SN-p3$P3T
  mkdir -p "$G/printset"
  $PY "$M/mk_printset_n12.py" --stand "$STAND" --p3 "$P3" --out "$PS" > "$G/printset/n12-$SN-p3$P3T.log" 2>&1 || { tail -20 "$G/printset/n12-$SN-p3$P3T.log" >&2; exit 1; }
  KIT=$PS/SHA256SUMS; SD=$PS; HO=$PS/handoff-printset.txt
fi
KIT=$(cd "$(dirname "$KIT")" && pwd)/$(basename "$KIT")
SD=$(cd "$SD" && pwd)
HO=$(cd "$(dirname "$HO")" && pwd)/$(basename "$HO")
[ -f "$KIT" ] && [ -f "$SD/SHA256SUMS" ] && [ -f "$HO" ] || { echo "missing kit, stl-dir/SHA256SUMS or handoff" >&2; exit 2; }
case "$KIT" in *.gcode.3mf) TAG=$(basename "$KIT" .gcode.3mf) ;; *) TAG=printset-$(basename "$SD") ;; esac
WK=$G/finalwork/$TAG$([ $REN = 0 ] && echo -dry || true)
mkdir -p "$WK"
gate() { echo "$*" | tee -a "$WK/gates.txt"; }
: > "$WK/gates.txt"
gate "FINAL-RUN-N12 $TAG start $(date '+%Y-%m-%d %H:%M:%S') kit $KIT stl $SD handoff $HO stand $STAND p3 $P3 pitch $PITCH out $OUT render $REN"
PSLOG=""
if [ -n "${P3T:-}" ]; then PSLOG=$G/printset/n12-$SN-p3$P3T.log; elif [ -f "$SD.log" ]; then PSLOG=$SD.log; fi
[ -n "$PSLOG" ] && [ -f "$PSLOG" ] && grep -h "^EXTRACT-CHECK\|^CONTROL\|^KIT-SLOT\|^SOURCE-CHECK\|^STARTER\|^AMS-SLOT\|^PRINTSET" "$PSLOG" | cut -c1-240 | tee -a "$WK/gates.txt" || true

HSHA=$(grep -oE "(kit|printset) [^ ]+ sha256 [0-9a-f]{64}" "$HO" | head -1 | awk '{print $4}')
KSHA=$(shasum -a 256 "$KIT" | awk '{print $1}')
[ -n "$HSHA" ] && [ "$HSHA" = "$KSHA" ] || { gate "KIT-SHA FAIL $KSHA != handoff $HSHA"; exit 1; }
gate "KIT-SHA PASS $TAG $KSHA = handoff"
# --kit: the print set log next to STL-DIR (mk_printset_n12.py --kit) must PASS for this kit
if [ -z "${P3T:-}" ] && [ -n "$PSLOG" ]; then
  grep -q "^PRINTSET .*kit ${KSHA:0:8}.* -> PASS$" "$PSLOG" || { gate "PRINTSET not PASS for kit ${KSHA:0:8} ($PSLOG)"; exit 1; }
fi

SUPTXT="none (fresh OUT)"
if [ -e "$OUT" ] && [ ! -f "$OUT/SHA256SUMS" ]; then
  PK=$WK/unfinished-$(date +%Y%m%d-%H%M%S)
  mv "$OUT" "$PK"
  gate "UNFINISHED previous run (no SHA256SUMS) $OUT -> $PK"
fi
if [ -e "$OUT" ]; then
  SUP=$OUT-superseded-$(date +%Y%m%d-%H%M)
  [ -e "$SUP" ] && SUP=$SUP-$(date +%S)
  mv "$OUT" "$SUP"
  MOVED="moved by final_run_n12.sh"
else
  SUP=$(ls -d "$OUT"-superseded-[0-9]* 2>/dev/null | sort | tail -1 || true)
  MOVED="moved by an earlier final_run_n12.sh"
fi
if [ -n "${SUP:-}" ] && [ -d "$SUP" ]; then
  BS=$( [ -f "$SUP/AirbusA380.blend" ] && shasum -a 256 "$SUP/AirbusA380.blend" | cut -c1-8 || echo none)
  SS=$( [ -f "$SUP/SHA256SUMS" ] && shasum -a 256 "$SUP/SHA256SUMS" | cut -c1-8 || echo none)
  SUPTXT="${SUP#$RR/} ($MOVED: blend $BS, SHA256SUMS $SS)"
  gate "SUPERSEDES $SUP ($MOVED: blend $BS, SHA256SUMS $SS)"
fi
W=$OUT/scripts/n12/gear/publish
mkdir -p "$W" "$OUT/views"
cp "$M"/*.py "$M"/*.sh "$M"/*.json "$M"/owner-N12.png "$W"/
cp "$M/DISCLOSURE-kitmatch.md" "$OUT/DISCLOSURE-kitmatch.md"
cp "$M/README-rebuild.md" "$OUT/README-rebuild.md"
cd "$W"
step() { local log=$1; shift; if ! "$@" > "$log" 2>&1; then gate "STEP FAIL ($log): $*"; tail -25 "$log" >&2; exit 1; fi; }

# --kit with a conductor pack (kit-inputs-<n>.json + <tag>-packrec.json beside the kit): KIT-PLATES, every kit plate G-code == its source
# 3MF plate (sha256 + md5), P1F/P1A/P2 == kit-b18; any mismatch is a stop
KD=$(dirname "$KIT")
if [ -z "${P3T:-}" ] && [ -f "$KD/kit-inputs-${TAG#kit-}.json" ] && [ -f "$KD/$TAG-packrec.json" ]; then
  step kit_plates.log $PY kit_plates_n12.py "$KIT" "$KD/kit-inputs-${TAG#kit-}.json" "$RR/n11/air/a3/kit-b18.gcode.3mf" "$KD/$TAG-packrec.json" "$W/kit-plates.json"
  grep -h "^PLATE\|^BYTE-ID\|^CONTROL\|^KIT-PLATES" kit_plates.log | cut -c1-260 | tee -a "$WK/gates.txt"
  grep -q "^KIT-PLATES .*-> PASS$" kit_plates.log || { gate "KIT-PLATES not PASS"; exit 1; }
fi

step mk_inputs.log $PY mk_inputs.py "$KIT" "$SD" "$HO" "$OUT" "$SUPTXT" "$STAND" "$PITCH" "$PSRC"
gate "$(tail -1 mk_inputs.log)"
step mk_swap.log $PY mk_swap.py
gate "$(grep -h '^HANDOFF' mk_swap.log)"
step prep_pose.log $PY prep_pose.py
grep -h "^HANG CHECK\|^CONTROL HANG\|^THETA CHECK" prep_pose.log | cut -c1-240 | tee -a "$WK/gates.txt"
step check_stand.log $PY check_stand.py
step check_table.log $PY check_table.py
step mk_display_refs.log $PY mk_display_inputs.py --refs
gate "$(grep -h '^REFS' mk_display_refs.log)"
step kit_rows.log $PY kit_rows.py --jobs 6
grep -h "^HANDOFF COUNTERPARTS\|^SAME GEOMETRY\|^DIFFERS\|^NOTE\|^CONTROL" kit-rows.txt | cut -c1-400 | tee -a "$WK/gates.txt"
gate "$(tail -1 kit-rows.txt)"
step verify_inputs.log $PY verify_inputs.py
gate "$(tail -1 verify_inputs.log)"
step mk_display_inputs.log $PY mk_display_inputs.py
step build_display.log $BL -b --factory-startup --python-exit-code 1 -P build_display.py -- display-inputs.json
step verify_display.log $BL -b --factory-startup --python-exit-code 1 "$OUT/AirbusA380.blend" -P verify_display.py -- display-inputs.json verify-blend.json display-geo.npz
step verify_display_post.log $PY verify_display_post.py
grep -h "^G-BLEND-CLEAN\|^TABLE tyres\|^BLEND " verify_display_post.log | tee -a "$WK/gates.txt"
grep -q "^G-BLEND-CLEAN.*-> PASS$" verify_display_post.log || { gate "G-BLEND-CLEAN not PASS"; exit 1; }
step run_controls.log bash run_controls.sh "$OUT/AirbusA380.blend"
gate "G-BLEND-CLEAN controls: $(tail -1 run_controls.log)"
grep -q "8/8" run_controls.log || { gate "G-BLEND-CLEAN controls not 8/8"; exit 1; }
step verify_objects.log $BL -b --factory-startup --python-exit-code 1 "$OUT/AirbusA380.blend" -P verify_objects.py -- objects-manifest.json objects-verify.json
grep -h "^VERIFY-OBJECTS\|^CONTROLS\|^CONTROL" verify_objects.log | cut -c1-240 | tee -a "$WK/gates.txt"
grep -q "^VERIFY-OBJECTS PASS" verify_objects.log || { gate "VERIFY-OBJECTS not PASS"; exit 1; }
step kit_match.log $PY kit_match.py objects-verify.json "$RR" "$OUT/kit-match.txt"
grep -h "^CONTROL" "$OUT/kit-match.txt" | tee -a "$WK/gates.txt"
gate "$(grep -h '^KIT-MATCH' "$OUT/kit-match.txt")"

step stand_heights_n12.log $BL -b --factory-startup --python-exit-code 1 "$OUT/AirbusA380.blend" -P stand_heights.py -- "$W/stand-heights-n12.json"
gate "N12 $(grep -h '^HEIGHTS' stand_heights_n12.log | cut -c1-150)"
# G-BOGIE-DIR and G-TAILSTRIKE on the saved blend (read-only; the N11 blend copy is the control)
SAXA=()
[ -n "$SAX" ] && SAXA=(--saxis "$SAX")
gate "S-AXIS sweep points for G-TAILSTRIKE: ${SAX:-blend_read_n12.py defaults (s4a)}"
step blend_read_n12.log $BL -b --factory-startup --python-exit-code 1 "$OUT/AirbusA380.blend" -P blend_read_n12.py -- "$W/blend-read-n12.json" --npz "$RR/n12/gear/handoff/hung-bogies-body.npz" ${SAXA[@]+"${SAXA[@]}"}
step blend_read_n11.log $BL -b --factory-startup --python-exit-code 1 "$N11B" -P blend_read_n12.py -- "$W/blend-read-n11.json"
step g_bogie_dir.log $PY g_bogie_dir_n12.py "$W/blend-read-n12.json" "$W/blend-read-n11.json"
grep -h "^GATE\|^CONTROL\|^CHECK\|^G-BOGIE-DIR" g_bogie_dir.log | cut -c1-300 | tee -a "$WK/gates.txt"
grep -q "^G-BOGIE-DIR .*-> PASS$" g_bogie_dir.log || { gate "G-BOGIE-DIR not PASS"; exit 1; }
TSRC=0
$PY g_tailstrike_n12.py "$W/blend-read-n12.json" "$W/blend-read-n11.json" > g_tailstrike.log 2>&1 || TSRC=$?
grep -h "^GATE\|^CONTROL\|^CHECK\|^REPOSE\|^GAP\|^SWEEP\|^INFO\|^STOP\|^G-TAILSTRIKE" g_tailstrike.log | cut -c1-300 | tee -a "$WK/gates.txt" || true
[ $TSRC = 0 ] && grep -q "^G-TAILSTRIKE N12 posed .*-> PASS$" g_tailstrike.log || { gate "G-TAILSTRIKE not PASS (rc $TSRC): A2.3 stop and report"; tail -5 g_tailstrike.log >&2; exit 1; }
if [ $REN = 1 ]; then
  SH=$WK/shadow
  S12=$OUT/views/n12/_src
  mkdir -p "$SH" "$S12/n11" "$OUT/data"
  step render_views_n12.log $BL -b --factory-startup --python-exit-code 1 "$OUT/AirbusA380.blend" -P render_views.py -- "$OUT/views"
  gate "RENDER N12 $(grep -c '^RENDER' render_views_n12.log) lines"
  step render_shadow_n12.log $BL -b --factory-startup --python-exit-code 1 "$OUT/AirbusA380.blend" -P render_shadow.py -- "$OUT/views/render-cams.json" "$OUT/views/rear-ams-shadow.png" "$W/rear-ams-shadow-depth-n12.json" "$SH/n12-noshadow.png"
  step shadow_check.log $PY -c "import sys, numpy as np; from PIL import Image; a, b = (np.asarray(Image.open(p).convert('RGB'), dtype=np.int16) for p in sys.argv[1:3]); d = int(np.abs(a - b).max()) if a.shape == b.shape else 999; print('SHADOW-NOSHADOW rear camera with render_shadow.py shadows off vs views/rear-ams.png: max pixel diff %d -> %s' % (d, 'PASS' if d == 0 else 'FAIL')); sys.exit(d != 0)" "$SH/n12-noshadow.png" "$OUT/views/rear-ams.png"
  gate "$(tail -1 shadow_check.log)"
  step render_n11_src.log $BL -b --factory-startup --python-exit-code 1 "$N11B" -P render_views.py -- "$S12/n11" side rear plan tail tail-stbd stand liftoff stand-side table-side gear-nose gear-body gear-wing gearside gear626
  gate "RENDER N11 re-render $(grep -c '^RENDER' render_n11_src.log) lines"
  step stand_heights_n11.log $BL -b --factory-startup --python-exit-code 1 "$N11B" -P stand_heights.py -- "$W/stand-heights-n11.json"
  gate "N11 $(grep -h '^HEIGHTS' stand_heights_n11.log | cut -c1-150)"
  # R2.6: the critic's PnP cameras re-fitted on the model, the owner camera re-solved on the N11 blend, then the N12 and N11 renders
  step pnp_cams.log $PY pnp_cams_n12.py display-inputs.json "$RR/n12/critic/pnp_results_v3.json" "$W/pnp-cams.json"
  step pnp_landmarks.log $BL -b --factory-startup --python-exit-code 1 "$N11B" -P render_pnp.py -- landmarks "$W/n11-lm.json"
  step owner_cam.log $PY owner_cam_n12.py "$W/n11-lm.json" owner-picks.json "$W/owner-cam.json"
  step render_pnp_n12.log $BL -b --factory-startup --python-exit-code 1 "$OUT/AirbusA380.blend" -P render_pnp.py -- render n12 "$S12" "$W/pnp-cams.json" "$W/owner-cam.json" "$W/n11-lm.json" "$N11B"
  step render_pnp_n11.log $BL -b --factory-startup --python-exit-code 1 "$N11B" -P render_pnp.py -- render n11 "$S12" "$W/pnp-cams.json" "$W/owner-cam.json" "$W/n11-lm.json"
  grep -h "^PNP\|^OWNER" pnp_cams.log owner_cam.log render_pnp_n12.log render_pnp_n11.log | grep -v "^PNP-LANDMARKS" | cut -c1-260 | tee -a "$WK/gates.txt"
  [ "$(grep -h '^PNP-CAMCHECK' render_pnp_n12.log | grep -c -- '-> PASS$' || true)" = 2 ] || { gate "PNP-CAMCHECK not 2/2 PASS"; exit 1; }
  # G-VIS for the d9 items on this blend (N11 swap method; controls inside)
  step gvis.log bash run_gvis_n12.sh "$OUT/AirbusA380.blend" "$WK/gvis" "$OUT/data/gvis-n12.txt" "$OUT/views/n12/gvis-N12-d9-items.png"
  grep -h "^GATE G-VIS\|^CONTROL G-VIS\|^G-VIS N12 d9 items" "$OUT/data/gvis-n12.txt" | cut -c1-260 | tee -a "$WK/gates.txt"
  grep -q "^G-VIS N12 d9 items: .*-> PASS$" "$OUT/data/gvis-n12.txt" || { gate "G-VIS not PASS"; exit 1; }
  # R2.6-4 proportions (Table scene) on both blends
  step proportions_n12.log $BL -b --factory-startup --python-exit-code 1 "$OUT/AirbusA380.blend" -P proportions_n12.py -- "$W/proportions-n12.json"
  step proportions_n11.log $BL -b --factory-startup --python-exit-code 1 "$N11B" -P proportions_n12.py -- "$W/proportions-n11.json"
  grep -h "^PROPORTIONS" proportions_n12.log proportions_n11.log | sed -e "1s/^/N12 /" -e "2s/^/N11 /" | cut -c1-260 | tee -a "$WK/gates.txt"
  # A2.4.3 G-STARTER: the four P3 starters charcoal at engine-ams + its starboard mirror (ID renders; the N11 blend is the control) and
  # the A1.1 lit matched crop engine-ams N11 vs N12 (N11 engine re-rendered with this render_views.py) -> views/n12 (a board)
  ST=$WK/starter
  mkdir -p "$ST"
  step g_starter_n12.log $BL -b --factory-startup --python-exit-code 1 "$OUT/AirbusA380.blend" -P g_starter_n12.py -- "$OUT/views/render-cams.json" "$ST/n12" n12 "$W/g-starter-n12.json"
  step g_starter_n11.log $BL -b --factory-startup --python-exit-code 1 "$N11B" -P g_starter_n12.py -- "$OUT/views/render-cams.json" "$ST/n11" n11 "$W/g-starter-n11.json"
  step render_n11_engine.log $BL -b --factory-startup --python-exit-code 1 "$N11B" -P render_views.py -- "$ST/n11views" engine
  PSA=()
  [ -n "$PSLOG" ] && PSA=(--printset-log "$PSLOG")
  $PY g_starter_gate_n12.py "$W/g-starter-n12.json" "$W/g-starter-n11.json" "$OUT/views/engine-ams.png" "$ST/n11views/engine-ams.png" "$OUT/views/render-cams.json" "$ST/n11views/render-cams.json" "$OUT/data/g-starter-n12.txt" "$OUT/views/n12/engine-ams-N11-vs-N12.png" ${PSA[@]+"${PSA[@]}"} --blend-sha "$(shasum -a 256 "$OUT/AirbusA380.blend" | awk '{print $1}')" > g_starter.log 2>&1 || true
  grep -h "^CHECK\|^GATE G-STARTER\|^CONTROL\|^BOARD\|^G-STARTER" g_starter.log | cut -c1-300 | tee -a "$WK/gates.txt" || true
  grep -q "^G-STARTER N12 .*-> PASS$" g_starter.log || { gate "G-STARTER not PASS"; tail -8 g_starter.log >&2; exit 1; }
  step make_boards_n12.log $PY make_boards_n12.py "$OUT/views"
  grep -h "^BOARD \|^OVERLAY\|^CHECK" make_boards_n12.log | cut -c1-240 | tee -a "$WK/gates.txt"
  gate "$(grep -h '^BOARDS' make_boards_n12.log); views $(ls "$OUT"/views/*.png | wc -l | tr -d ' ')"
  step "$WK/stage_publish_n12.log" $PY stage_publish_n12.py "$OUT"
else
  step "$WK/stage_publish_n12.log" $PY stage_publish_n12.py "$OUT" --no-render
fi
gate "$(grep -h '^STAGE' "$WK/stage_publish_n12.log" | cut -c1-240)"
step "$WK/verify_publish_n12.log" $PY verify_publish_n12.py "$OUT"
grep -h "^PUBLISH-SET\|^CONTROL" "$WK/verify_publish_n12.log" | cut -c1-200 | tee -a "$WK/gates.txt"
(cd "$OUT" && shasum -a 256 -c SHA256SUMS > "$WK/shasum-c.out" 2>&1) || { gate "SHASUM-C FAIL"; grep -v ': OK$' "$WK/shasum-c.out" | head >&2; exit 1; }
gate "SHASUM-C $(grep -c ': OK$' "$WK/shasum-c.out") OK, $(grep -vc ': OK$' "$WK/shasum-c.out" || true) not OK"
gate "FINAL-RUN-N12 $TAG DONE $(date '+%H:%M:%S') ($(( $(date +%s) - T0 )) s): blend $(shasum -a 256 "$OUT/AirbusA380.blend" | awk '{print $1}') SHA256SUMS $(shasum -a 256 "$OUT/SHA256SUMS" | awk '{print $1}')"
