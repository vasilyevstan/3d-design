"""N14 KIT-ID: every packed plate's G-code sha256 == the release hash recorded at slice time for that slot (KIT-ID file; gear slots from
the gear builder's hashes.txt, never re-derived from the packed sources). Stale-member controls (each must FAIL): the packed plate of a
slot replaced (in memory) by the stale N13 member's G-code: P1F <- N13 air2 s1 (ee27a449), STAND <- s4a (kit-n13 stand, c9802683),
G1W <- N13 gear g6/run5 plate 1.
usage: kit_id.py SPEC.json KIT.gcode.3mf KITID.json"""
import sys, json, zipfile, hashlib
R = "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/"
SPEC, KIT, KID = json.load(open(sys.argv[1])), sys.argv[2], json.load(open(sys.argv[3]))
slots = [p["slot"] for p in SPEC["plates"]]; z = zipfile.ZipFile(KIT)
sha = lambda b: hashlib.sha256(b).hexdigest()
G = {s: z.read("Metadata/plate_%d.gcode" % (i + 1)) for i, s in enumerate(slots)}
def check(G):
    bad = [s for s in slots if KID.get(s) is None or sha(G[s]) != KID[s]]
    return bad
print("INPUT kit %s sha256 %s; KIT-ID %s" % (KIT, sha(open(KIT, "rb").read()), sys.argv[3]))
for s in slots: print("  %-5s packed %s KIT-ID %s %s" % (s, sha(G[s])[:12], (KID.get(s) or "-")[:12], "==" if KID.get(s) == sha(G[s]) else "DIFF"))
b = check(G); print("GATE KIT-ID: %d packed plate G-codes == release hashes from the final slices -> %s %s" % (len(slots), "PASS" if not b else "FAIL", b))
STALE = {"P1F": (R + "n13/air/p1f/s1/fore.gcode.3mf", 1), "STAND": (R + "n12/air/s4/s4a/sliced.3mf", 1), "G1W": (R + "n13/gear/g6/run5/sliced.3mf", 1)}
ok = 0
for s, (f, n) in STALE.items():
    C = dict(G); C[s] = zipfile.ZipFile(f).read("Metadata/plate_%d.gcode" % n); bb = check(C)
    r = s in bb; ok += r
    print("CONTROL KIT-ID-stale-%s: packed %s <- stale N13 member %s p%d (%s) -> %s" % (s, s, f.split("12735012/")[-1], n, sha(C[s])[:12], "FAIL (as required) NEGATIVE CONTROL OK" if r else "PASS -> NEGATIVE CONTROL BROKEN"))
print("KIT-ID-DONE bad=%s controls_ok=%d/3" % (b, ok))
sys.exit(0 if not b and ok == 3 else 1)
