#!/bin/bash
# One-command N14 kit pack + gates (kit-n14 = as-built ready-to-ship option; N12 stays published).
# Swap G1W (or G1A) by env, e.g.  G1W_SRC=/path/sliced.3mf G1W_PLATE=1 TAG=n14b ./pack_n14.sh
#   GEAR_HASHES (default R14/gear/final/hashes.txt) supplies the gear KIT-ID hashes; update it with the swap.
# Defaults: gear = R14/gear/final/sliced.3mf (G1W p1, G1A p2, P0W p3, P0A p4). Outputs in R14/kit/; never overwrites a kit.
set -u
K=$(cd "$(dirname "$0")" && pwd); R=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012; O=$R/n14/kit; mkdir -p "$O"
TAG=${TAG:-n14}; GF=$R/n14/gear/final/sliced.3mf
export G1W_SRC=${G1W_SRC:-$GF} G1W_PLATE=${G1W_PLATE:-1} G1A_SRC=${G1A_SRC:-$GF} G1A_PLATE=${G1A_PLATE:-2}
export GEAR_HASHES=${GEAR_HASHES:-$R/n14/gear/final/hashes.txt}
OUT=$O/kit-$TAG.gcode.3mf; [ -e "$OUT" ] && { echo "REFUSE: $OUT exists (use a new TAG)"; exit 2; }
SPEC=$O/kit-inputs-$TAG.json; GATED=$O/kit-$TAG-gated.json; REC=$O/kit-$TAG-packrec.json; KID=$O/kit-$TAG-kitid.json
python3 - "$K/kit-inputs-n14.json" "$SPEC" "$GATED" "$KID" "$TAG" <<'P' || exit 1
import json, os, sys, zipfile, hashlib, re
s = json.load(open(sys.argv[1]))
for p in s["plates"]:
    for k in ("G1W", "G1A"):
        if p["slot"] == k: p["src"], p["plate"] = os.environ[k + "_SRC"], int(os.environ[k + "_PLATE"])
if sys.argv[5] != "n14": s["note"] += " | %s: G1W %s p%s, G1A %s p%s" % (sys.argv[5], os.environ["G1W_SRC"], os.environ["G1W_PLATE"], os.environ["G1A_SRC"], os.environ["G1A_PLATE"])
json.dump(s, open(sys.argv[2], "w"), indent=1)
g = {p["slot"]: hashlib.sha256(zipfile.ZipFile(p["src"]).read("Metadata/plate_%d.gcode" % p["plate"])).hexdigest()[:12] for p in s["plates"]}
json.dump(g, open(sys.argv[3], "w"))
# KIT-ID: release hashes recorded at slice time (airframe/stand: the builders' slice logs; gear: hashes.txt), not from the sources
kid = {"P1F": "62684f5e72d686dd813a537f01cf947d68c9eb854b551852ea38021c0260ffaa",   # n14 nose p1f s1 (fore.gcode.3mf a9c76846)
       "P1A": "39acff1c96c272f1df48160be4372fcb0623c9f1cfac013de1447c1ac4ab5398",   # kit-n12
       "P2": "7a887ef7d58c3387adef0603e5e23cc4b6da1700778dfe4f6c833bde7caf8514",    # N13 air2 s1 (P2.gcode.3mf 090c19f0)
       "P3": "6f5341ca1eeae355b6e1daaf980ea0cefd229dac338e34380091ffd51d7675f1",    # kit-n12 charcoal
       "STAND": "4bd61c39bb778bdc904d83eab7f651f8ca3f7d03c94740491d597de5467f1e26"} # n14 stand s1 (sliced.3mf 251b56c5)
for ln in open(os.environ["GEAR_HASHES"]):
    m = re.match(r"([0-9a-f]{64})\s+(G1W|G1A|P0W|P0A)\.gcode", ln)
    if m: kid[m.group(2)] = m.group(1)
json.dump(kid, open(sys.argv[4], "w"), indent=1); print("SPEC %s GATED %s\nKIT-ID %s" % (sys.argv[2], g, {k: v[:12] for k, v in kid.items()}))
P
cd "$K"
python3 a3_kit.py "$SPEC" "$OUT" > $O/pack-$TAG.log 2>&1; [ -s "$OUT" ] || { cat $O/pack-$TAG.log; echo "PACK FAILED"; exit 1; }
export KC_STALE_STAND=$R/n12/air/s4/s4a/sliced.3mf
python3 kit_chain.py "$SPEC" "$OUT" "$GATED" "$REC" --freeze > $O/kit-$TAG-chain-freeze.log 2>&1; echo "chain-freeze exit $?"
python3 kit_chain.py "$SPEC" "$OUT" "$GATED" "$REC" > $O/kit-$TAG-chain.log 2>&1; echo "chain exit $?"
python3 kit_id.py "$SPEC" "$OUT" "$KID" > $O/kitid-$TAG.log 2>&1; echo "kitid exit $?"
python3 byte_id.py "$OUT" $R/n12/conductor-pack/kit-n12.gcode.3mf --spec "$SPEC" --slots P1A,P3 > $O/byteid-$TAG.log 2>&1; echo "byteid n12 exit $?"
python3 byte_id.py "$OUT" $R/n13/kit/kit-n13.gcode.3mf --spec "$SPEC" --refspec $R/n13/kit/kit-inputs-n13.json --slots P2 > $O/byteid13-$TAG.log 2>&1; echo "byteid n13 exit $?"
python3 kit_gates_n14.py "$SPEC" "$OUT" > $O/gates-$TAG.log 2>&1; echo "gates exit $?"
$R/n13/gear/venv/bin/python kit_match_src.py "$SPEC" > $O/kitmatch-$TAG.log 2>&1; echo "kitmatch exit $?"
RS=$O/reslice-$TAG; rm -rf "$RS"; mkdir -p "$RS"; cp "$G1A_SRC" "$RS/G1A.3mf"
CFFIXED_USER_HOME=$R/n10/air/work/bshome /Applications/BambuStudio.app/Contents/MacOS/BambuStudio --slice $G1A_PLATE --export-3mf "$RS/G1A.gcode.3mf" "$RS/G1A.3mf" > "$RS/G1A.slice.log" 2>&1
N=$(python3 -c "import json;print([p['slot'] for p in json.load(open('$SPEC'))['plates']].index('G1A')+1)")
python3 obj_tools.py "$OUT" $N "$RS/G1A.gcode.3mf" $G1A_PLATE > $O/reslice-$TAG.log 2>&1; echo "reslice exit $?"
shasum -a 256 "$OUT" | tee $O/kit-$TAG.sha256
grep -hE "^(GATE|CONTROL)|NEGATIVE|bad=|controls|CAP " $O/kit-$TAG-chain.log $O/kitid-$TAG.log $O/byteid-$TAG.log $O/byteid13-$TAG.log $O/gates-$TAG.log $O/kitmatch-$TAG.log $O/reslice-$TAG.log
echo "$(date '+%H:%M') kit packed $TAG $(cut -c1-16 $O/kit-$TAG.sha256)" >> $O/progress.txt
