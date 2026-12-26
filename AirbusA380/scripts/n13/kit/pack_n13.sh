#!/bin/bash
# One-command N13 kit pack + gates. Swap G1A / P0A (C15 re-slice) by env, e.g.
#   G1A_SRC=/path/sliced.3mf G1A_PLATE=2 [P0A_SRC=... P0A_PLATE=4] TAG=n13b ./pack_n13.sh
# Defaults: gear g6/run5 (G1A p2, P0A p4), TAG=n13. Writes kit-$TAG.* + logs in this folder; never overwrites an existing kit.
set -u
K=$(cd "$(dirname "$0")" && pwd); R=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012
TAG=${TAG:-n13}; G6=$R/n13/gear/g6/run5/sliced.3mf
export G1A_SRC=${G1A_SRC:-$G6} G1A_PLATE=${G1A_PLATE:-2} P0A_SRC=${P0A_SRC:-$G6} P0A_PLATE=${P0A_PLATE:-4}
OUT=$K/kit-$TAG.gcode.3mf; [ -e "$OUT" ] && { echo "REFUSE: $OUT exists (use a new TAG)"; exit 2; }
SPEC=$K/kit-inputs-$TAG.json; GATED=$K/kit-$TAG-gated.json; REC=$K/kit-$TAG-packrec.json
python3 - "$K/kit-inputs-n13.json" "$SPEC" "$GATED" "$TAG" <<'E' || exit 1
import json, os, sys, zipfile, hashlib
s = json.load(open(sys.argv[1]))
for p in s["plates"]:
    for k in ("G1A", "P0A"):
        if p["slot"] == k: p["src"], p["plate"] = os.environ[k + "_SRC"], int(os.environ[k + "_PLATE"])
if sys.argv[4] != "n13": s["note"] += " | %s: G1A %s p%s, P0A %s p%s" % (sys.argv[4], os.environ["G1A_SRC"], os.environ["G1A_PLATE"], os.environ["P0A_SRC"], os.environ["P0A_PLATE"])
if sys.argv[1] != sys.argv[2]: json.dump(s, open(sys.argv[2], "w"), indent=1)
g = {p["slot"]: hashlib.sha256(zipfile.ZipFile(p["src"]).read("Metadata/plate_%d.gcode" % p["plate"])).hexdigest()[:12] for p in s["plates"]}
json.dump(g, open(sys.argv[3], "w")); print("SPEC %s GATED %s" % (sys.argv[2], g))
E
cd "$K"
python3 a3_kit.py "$SPEC" "$OUT" 2>&1 | tee pack-$TAG.log; [ -s "$OUT" ] || { echo "PACK FAILED"; exit 1; }
export KC_STALE_STAND=$R/n11/air/b10/s3c/sliced.3mf
python3 kit_chain.py "$SPEC" "$OUT" "$GATED" "$REC" --freeze > kit-$TAG-chain-freeze.log 2>&1; echo "chain-freeze exit $?"
python3 kit_chain.py "$SPEC" "$OUT" "$GATED" "$REC" > kit-$TAG-chain.log 2>&1; echo "chain exit $?"
python3 byte_id.py "$OUT" $R/n12/conductor-pack/kit-n12.gcode.3mf --spec "$SPEC" --slots P1A,P3,STAND > byteid-$TAG.log 2>&1; echo "byteid exit $?"
python3 kit_gates_n13.py "$SPEC" "$OUT" > gates-$TAG.log 2>&1; echo "gates exit $?"
$R/n13/gear/venv/bin/python kit_match_src.py "$SPEC" > kitmatch-$TAG.log 2>&1; echo "kitmatch exit $?"
RS=$K/reslice-$TAG; rm -rf "$RS"; mkdir -p "$RS"; cp "$G1A_SRC" "$RS/G1A.3mf"
CFFIXED_USER_HOME=$R/n10/air/work/bshome /Applications/BambuStudio.app/Contents/MacOS/BambuStudio --slice $G1A_PLATE --export-3mf "$RS/G1A.gcode.3mf" "$RS/G1A.3mf" > "$RS/G1A.slice.log" 2>&1
python3 obj_tools.py "$OUT" 6 "$RS/G1A.gcode.3mf" $G1A_PLATE > reslice-$TAG.log 2>&1; echo "reslice exit $?"
shasum -a 256 "$OUT" | tee kit-$TAG.sha256
grep -hE "^(GATE|CONTROL)|NEGATIVE|bad=|controls" kit-$TAG-chain.log byteid-$TAG.log gates-$TAG.log kitmatch-$TAG.log reslice-$TAG.log
echo "$(date '+%H:%M') kit2 packed $TAG $(cut -c1-16 kit-$TAG.sha256)" >> progress.txt
