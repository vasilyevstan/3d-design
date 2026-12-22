"""N6 B0: plates P1,P2,P3,P5,P6 of the k15 package byte-equal (SHA-256) to the published 193ca60 package; P4 must differ.
usage: n6_b0.py PUBLISHED.gcode.3mf K15.gcode.3mf
Negative control: one byte flipped in each kept plate in turn must FAIL."""
import sys, zipfile, hashlib

pub, new = (zipfile.ZipFile(a) for a in sys.argv[1:3])
KEEP = (1, 2, 3, 5, 6)
h = lambda b: hashlib.sha256(b).hexdigest()


def check(get):
    bad = [p for p in KEEP if h(get(p)) != h(pub.read(f"Metadata/plate_{p}.gcode"))]
    if h(get(4)) == h(pub.read("Metadata/plate_4.gcode")):
        bad.append(4)
    return bad


real = lambda p: new.read(f"Metadata/plate_{p}.gcode")
bad = check(real)
for p in range(1, 7):
    print(f"  P{p} published {h(pub.read(f'Metadata/plate_{p}.gcode'))[:8]} k15 {h(real(p))[:8]}")
print(f"GATE B0 P1/P2/P3/P5/P6 byte-equal to 193ca60, P4 new: {'PASS' if not bad else 'FAIL ' + str(bad)}", flush=True)
res = []
for q in KEEP:
    def flip(p, q=q):
        b = bytearray(real(p))
        if p == q:
            b[len(b)//2] ^= 1
        return bytes(b)
    res.append(check(flip) == [q])
print(("NEGATIVE CONTROL OK" if all(res) else "NEGATIVE CONTROL FAILED") + f" one byte flipped in each kept plate -> FAIL each: {res}")
sys.exit(0 if not bad and all(res) else 1)
