"""N12 R7 BYTE-ID: the packed kit's P1F, P1A, P2, C1 plate G-code sha256 == kit-b18 (same slot). Control: one flipped byte in an
in-memory copy of the candidate's P1F G-code must FAIL. usage: byte_id.py KIT.gcode.3mf [REF=kit-b18] [--slots P1F,P1A,P2,C1]"""
import sys, json, zipfile, hashlib
from pathlib import Path
R = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
REF = R / "n12/conductor-pack/kit-n12.gcode.3mf"; REFSPEC = R / "n12/conductor-pack/kit-inputs-n12.json"  # N13: ref = kit-n12 e62fb58e
_s = [i + 1 for i, x in enumerate(sys.argv) if x in ("--slots", "--spec", "--refspec")]; a = [x for i, x in enumerate(sys.argv) if i > 0 and i not in _s and not x.startswith("--")]; kit = Path(a[0]); ref = Path(a[1]) if len(a) > 1 else REF
slots = sys.argv[sys.argv.index("--slots") + 1].split(",") if "--slots" in sys.argv else ["P1F", "P1A", "P2", "C1"]
REFSPEC = Path(sys.argv[sys.argv.index("--refspec") + 1]) if "--refspec" in sys.argv else REFSPEC
order = [p["slot"] for p in json.load(open(REFSPEC))["plates"]]
spec = Path(sys.argv[sys.argv.index("--spec") + 1]) if "--spec" in sys.argv else None
corder = [p["slot"] for p in json.load(open(spec))["plates"]] if spec else order
def g(z, slot, o): return zipfile.ZipFile(z).read("Metadata/plate_%d.gcode" % (o.index(slot) + 1))
rows, ok = [], True
for s in slots:
    c, r = g(kit, s, corder), g(ref, s, order); hc, hr = hashlib.sha256(c).hexdigest(), hashlib.sha256(r).hexdigest()
    rows.append("  %-4s plate %d cand %s ref %s %s" % (s, corder.index(s) + 1, hc[:12], hr[:12], "==" if hc == hr else "DIFF")); ok &= hc == hr
print("INPUT cand %s sha %s; ref %s sha %s" % (kit, hashlib.sha256(kit.read_bytes()).hexdigest()[:16], ref, hashlib.sha256(ref.read_bytes()).hexdigest()[:16]))
print("\n".join(rows))
print("GATE BYTE-ID %s: plate G-code sha256 == %s for %s -> %s" % (kit.name, ref.name, slots, "PASS" if ok else "FAIL"))
c = bytearray(g(kit, slots[0], corder)); i = len(c) // 2; c[i] ^= 0x01
hc, hr = hashlib.sha256(bytes(c)).hexdigest(), hashlib.sha256(g(ref, slots[0], order)).hexdigest()
print("CONTROL BYTE-ID-flip: %s byte %d xor 0x01 (in memory): %s vs %s -> %s" % (slots[0], i, hc[:12], hr[:12], "FAIL (as required) NEGATIVE CONTROL OK" if hc != hr else "PASS -> NEGATIVE CONTROL BROKEN"))
sys.exit(0 if ok else 1)
