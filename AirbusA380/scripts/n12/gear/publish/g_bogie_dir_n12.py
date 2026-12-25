"""N12 G-BOGIE-DIR, blend part (stand-env python), on blend_read_n12.py JSONs: g_bogie_dir_n12.py N12.json N11.json
All four hands inside BOTH bands (ruling R7): body hang (front-down +) W 17.5..19.5, B 11.0..13.0 deg; world (front-low +) W +7.0..+10.0,
B +0.5..+3.0 deg, read from the saved blend's Stand scene (per hand Kabsch Table->Stand on the alloy bogie meshes). Controls that must
FAIL: the N11 blend's Stand scene (rear-low, world about -11) and 'level' (the bogies posed level in the same Stand scene and read back
through the same Kabsch path); check: +10 mm Z shift of the Stand scene leaves every world angle unchanged (<= 1e-3 deg)."""
import json, sys

BODY = dict(W=(17.5, 19.5), B=(11.0, 13.0))
WORLD = dict(W=(7.0, 10.0), B=(0.5, 3.0))
HANDS = ("WR", "WL", "BR", "BL")
J = json.load(open(sys.argv[1])); J0 = json.load(open(sys.argv[2]))


def margin(v, band):
    return min(v - band[0], band[1] - v)


def judge(hang, world):
    worst = min(min(margin(hang[g], BODY[g[0]]), margin(world[g], WORLD[g[0]])) for g in HANDS)
    return worst >= 0.0, worst, "; ".join("%s body %+.3f world %+.3f" % (g, hang[g], world[g]) for g in HANDS)


st = J["stand"]
h = {g: st["hands"][g]["body_hang"] for g in HANDS}; w = {g: st["hands"][g]["world"] for g in HANDS}
ok, worst, txt = judge(h, w)
print("GATE G-BOGIE-DIR blend %s: Stand scene pitch %.3f: %s; bands body W 17.5..19.5 B 11.0..13.0, world W +7.0..+10.0 B +0.5..+3.0; "
      "worst margin %+.3f -> %s" % (J["blend"], st["pitch"], txt, worst, "PASS" if ok else "FAIL"))
s0 = J0["stand"]
ok0, w0, t0 = judge({g: s0["hands"][g]["body_hang"] for g in HANDS}, {g: s0["hands"][g]["world"] for g in HANDS})
print("CONTROL G-BOGIE-DIR N11 blend Stand scene (pitch %.2f) %s: %s (outside a band by %.2f deg)"
      % (s0["pitch"], "PASSED (BAD)" if ok0 else "-> FAIL (as required) NEGATIVE CONTROL OK", t0, -w0))
okl, wl, tl = judge({g: st["pitch"] for g in HANDS}, J["level_world"])
print("CONTROL G-BOGIE-DIR level (bogies posed level in this Stand scene, read back through Kabsch) %s: %s (outside a band by %.2f deg)"
      % ("PASSED (BAD)" if okl else "-> FAIL (as required) NEGATIVE CONTROL OK", tl, -wl))
inv = max(abs(v) for v in J["ctl_c"]["world_change"].values())
okc = inv <= 1e-3
print("CHECK G-BOGIE-DIR +10 mm Z shift of %d Stand objects: max world change %.2e deg (<= 1e-3) -> %s" % (J["ctl_c"]["moved"], inv, "PASS" if okc else "FAIL"))
n = int(not ok0) + int(not okl)
allok = ok and n == 2 and okc
print("G-BOGIE-DIR world %s; body %s; controls %d/2 NEGATIVE CONTROL OK, invariance %s -> %s" % (
    " ".join("%s %+.2f" % (g, w[g]) for g in HANDS), " ".join("%s %.2f" % (g, h[g]) for g in HANDS), n, "PASS" if okc else "FAIL",
    "PASS" if allok else "FAIL"))
sys.exit(0 if allok else 1)
