import hashlib, sys, time
from pathlib import Path
B = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1/u11b")
status = sys.argv[1] if len(sys.argv) > 1 else "gates running"
h = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
L = ["u11b units (A13 = u11 + B brace gap 0.23, tenon-slot fill, flat clip plane Z 8.97, cylinder extension trimmed at |Y| >= 10.000); STATUS: %s; written %s" % (status, time.strftime("%H:%M:%S")),
     "units_dir %s" % (B/"units"),
     "seats_json %s" % (B/"gates/gjoint/seats.json"),
     "p4 %s sha256 %s" % (B/"p4/sliced.3mf", h(B/"p4/sliced.3mf"))]
for p in sorted((B/"units/parts").glob("*.npz")):
    L.append("sha256 %s %s" % (h(p), p.name))
L.append("sha256 %s units.json" % h(B/"units/units.json"))
L.append("sha256 %s seats.json" % h(B/"gates/gjoint/seats.json"))
(B/"units-final.ok").write_text("\n".join(L) + "\n")
print("\n".join(L[:4]))
