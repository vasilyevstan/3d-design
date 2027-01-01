#!/bin/bash
# N15 kit pack + gates (Amendment 20: G1 = lay_v02b (A20.6(2) build); Amendment 19: V01; Amendment 18: 6 kit members P1F(1Rb) P1A P2 P3 G1 STAND + 1 proof member PB-N15 as plate 7; PJ-A15 archived, not packed).
# Usage (from anywhere): scripts/n15/kit/pack_a16.sh [OUTDIR]   default OUTDIR = n15/build/kit/a20
# Never overwrites an existing kit. Writes kit-n15.gcode.3mf, its .sha256 and the gate logs into OUTDIR.
set -u
K=$(cd "$(dirname "$0")" && pwd); N=$(cd "$K/.." && pwd); B=$(cd "$N/../.." && pwd)
R=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012
VP=$R/n13/gear/venv/bin/python
D=${1:-$B/kit/a20}; mkdir -p "$D"; OUT=$D/kit-n15.gcode.3mf; SPEC=$K/kit-inputs-a20.json
[ -e "$OUT" ] && { echo "REFUSE: $OUT exists"; exit 2; }
python3 "$K/a3_kit.py" "$SPEC" "$OUT" > "$D/pack-n15.log" 2>&1; [ -s "$OUT" ] || { echo "PACK FAILED"; cat "$D/pack-n15.log"; exit 1; }
python3 "$K/kit_gates_a16.py" "$SPEC" "$OUT" "$K/gated-a20.json" > "$D/kit-gates-n15.log" 2>&1; echo "kit_gates exit $?"
python3 "$K/byte_id.py" "$OUT" $R/n12/conductor-pack/kit-n12.gcode.3mf --spec "$SPEC" --slots P1A,P2,P3,STAND > "$D/byteid-n15.log" 2>&1; echo "byte_id exit $?"
python3 "$K/byte_id.py" "$OUT" "$B/kit/a19/kit-n15.gcode.3mf" --spec "$SPEC" --refspec "$K/kit-inputs-a19.json" --slots P1A,P2,P3,P1F,STAND,PB-N15 > "$D/byteid-a19.log" 2>&1; echo "byte_id a19 exit $?"
$VP "$N/budget_a380.py" "$OUT" --controls --log "$D/budget-n15.log" > "$D/budget-n15.out" 2>&1; echo "budget exit $?"
$VP "$N/a20_f13.py" "$B/gear/run8/lay_v02b/G1/G1.gcode.3mf" --ref-g1 "$B/gear/run7/lay_v01/G1/G1.gcode.3mf" --kit "$OUT" --log "$D/f13-a20.log" > "$D/f13-a20.out" 2>&1; echo "f13 a20 exit $?"
(cd "$D" && shasum -a 256 kit-n15.gcode.3mf > kit-n15.sha256)
cat "$D/kit-n15.sha256"
grep -hE "^(GATE|CONTROL)|NEGATIVE|IDENTICAL|DIFF" "$D/kit-gates-n15.log" "$D/byteid-n15.log" "$D/byteid-a19.log" "$D/budget-n15.log" "$D/f13-a20.log"
