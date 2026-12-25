"""N12 G-TAILSTRIKE (stand-env python) on blend_read_n12.py JSONs: g_tailstrike_n12.py N12.json N11.json
Ruling R7 / chal C05, amend 2 A2.3 (C06): delta = lowest external airframe aft of the rear outer-tread cut minus the lowest main tread,
PASS iff >= +2.00 mm.
Final-blend reader of record (A2.3): the actual Stand-scene objects of the final blend (posed bogies as placed, every exterior object of
P1F / P1A / P2 / P3), reposed over 111 pitches 9.700..10.250 plus the S-AXIS values and the posed pitch x hang -0.5 / 0 / +0.5, the rear
outer-tread cut recomputed per state (blend_read_n12.py 'repose'). Pass: its minimum >= +2.00 AND |blend - deposit replay| <= 0.20 mm at
the worst state (the replay's state 10.25 / -0.5 and the blend's own worst; a larger gap = one reader is wrong: STOP, exit 2).
Gate result = min(deposit replay, final blend) >= +2.00, with the witness. Deposit replay of record: the challenger's packed replay on
kit e62fb58e, +2.37659 mm at 10.25 deg / -0.5 deg (N12-chal-val C06, N12-lead-amend2 A2.3; no replay json exists, the number is used).
Controls that must FAIL: the actual N11 scene as saved (-5.47 +- 0.05) and the final blend reposed at 11.25 deg (every dh).
Checks: the repose path reproduces the posed state at the posed pitch, dh 0 (<= 0.01 mm); +10 mm Z shift of the Stand scene leaves the
posed delta and every repose state unchanged (<= 0.001 mm) on both blends. The Table-scene synthetic sweep and the handoff npz sweep are
printed as information. Exit 0 unless the gap STOP (the driver stops on any line other than '-> PASS')."""
import json, sys

MIN = 2.00
GAPMAX = 0.20
INV = 0.001
REPLAY = dict(delta=2.37659, pitch=10.25, dh=-0.5,
              witness="P1F deposit bead at bed Z 4.52 (G-code index 513259), body X 245.29870 / Z 12.67521 (Y 0.00069); cut X 196.14149; "
                      "lowest tread A0-BL on P6 layer 0.80",
              src="challenger packed deposit replay on kit e62fb58e (N12-chal-val C06; N12-lead-amend2 A2.3)")
J = json.load(open(sys.argv[1])); J0 = json.load(open(sys.argv[2]))
st, tl = J["stand"], J["stand"]["tail"]
okp = tl["delta"] >= MIN
print("GATE G-TAILSTRIKE posed %s: Stand scene pitch %.3f: delta %+.3f mm (>= +2.00) [%s at body X %.1f], cut X %.3f -> %s"
      % (J["blend"], st["pitch"], tl["delta"], tl["witness_obj"], tl["witness_body"][0], tl["xcut"], "PASS" if okp else "FAIL"))
rp = J["repose"]
S = rp["states"]
lo = rp["min"]
p0 = rp["posed_dh0"]
dx = p0["delta"] - tl["delta"]
okX = abs(dx) <= 0.01
print("CHECK G-TAILSTRIKE repose path at the posed pitch %.4f dh 0: %+.5f vs posed %+.5f (diff %+.2e, <= 0.01) -> %s"
      % (st["pitch"], p0["delta"], tl["delta"], dx, "PASS" if okX else "FAIL"))
for dh in sorted(set(r["dh"] for r in S)):
    rr = [r for r in S if r["dh"] == dh]
    m = min(rr, key=lambda r: r["delta"])
    print("REPOSE dh %+.1f: %d states, min %+.5f at pitch %.3f [%s at body (%.5f, %.5f, %.5f)] cut X %.5f; band ends 9.700 %+.5f, 10.250 %+.5f"
          % (dh, len(rr), m["delta"], m["pitch"], m["witness"], *m["witness_body"], m["xcut"],
             [r for r in rr if abs(r["pitch"] - 9.70) < 1e-9][0]["delta"], [r for r in rr if abs(r["pitch"] - 10.25) < 1e-9][0]["delta"]))
okR = lo["delta"] >= MIN
grid = sorted(set(r["pitch"] for r in S if r["label"] == "grid"))
print("GATE G-TAILSTRIKE final blend (A2.3 reader) %s: actual Stand scene, %d exterior airframe objects (P1F/P1A/P2/P3), %d pitches "
      "(%d grid %.3f..%.3f, S-AXIS, posed) x dh -0.5/0/+0.5 = %d states, rear outer-tread cut per state X %.5f..%.5f: min %+.5f at pitch %.3f "
      "dh %+.1f [%s at body (%.5f, %.5f, %.5f)], cut X %.5f (>= +2.00) -> %s"
      % (J["blend"], rp["n_air"], rp["n_pitches"], len(grid), grid[0], grid[-1], rp["n"], rp["cut_range"][0], rp["cut_range"][1], lo["delta"],
         lo["pitch"], lo["dh"], lo["witness"], *lo["witness_body"], lo["xcut"], "PASS" if okR else "FAIL"))
same = [r for r in S if abs(r["pitch"] - REPLAY["pitch"]) < 1e-9 and r["dh"] == REPLAY["dh"]]
assert len(same) == 1, "the replay's worst state is not in the repose grid"
bs = same[0]["delta"]
gs, gw = abs(bs - REPLAY["delta"]), abs(lo["delta"] - REPLAY["delta"])
okG = max(gs, gw) <= GAPMAX
print("GAP G-TAILSTRIKE |final blend - deposit replay| at the worst state: at 10.25 / -0.5 |%+.5f - %+.5f| = %.5f; blend worst vs replay worst "
      "|%+.5f - %+.5f| = %.5f (each <= %.2f) -> %s"
      % (bs, REPLAY["delta"], gs, lo["delta"], REPLAY["delta"], gw, GAPMAX, "PASS" if okG else "FAIL"))
d0 = J0["stand"]["tail"]["delta"]
okA = abs(d0 - (-5.47)) <= 0.05 and d0 < MIN
print("CONTROL G-TAILSTRIKE (a) actual N11 scene as saved %s (pitch %.2f): delta %+.3f (expect -5.47 +- 0.05) %s"
      % (J0["blend"], J0["stand"]["pitch"], d0, "-> FAIL (as required) NEGATIVE CONTROL OK" if okA else "BAD"))
cc = rp["ctl_1125"]
okB = max(c["delta"] for c in cc) < MIN
print("CONTROL G-TAILSTRIKE (b) final blend reposed at 11.25 (same reader): %s; max %+.5f %s"
      % (", ".join("dh %+.1f %+.5f [%s]" % (c["dh"], c["delta"], c["witness"]) for c in cc), max(c["delta"] for c in cc),
         "-> FAIL (as required) NEGATIVE CONTROL OK" if okB else "PASSED (BAD)"))
inv = dict(n12_posed=J["ctl_c"]["change"], n11_posed=J0["ctl_c"]["change"], n12_repose=J["ctl_c"]["repose_max_change"],
           n11_repose=J0["ctl_c"]["repose_max_change"])
okC = max(abs(v) for v in inv.values()) <= INV
print("CHECK G-TAILSTRIKE (c) +10 mm Z shift invariance: N12 posed change %+.2e, N12 repose max state change %.2e (%d states), N11 posed change "
      "%+.2e, N11 repose max state change %.2e (<= %.3f) -> %s"
      % (inv["n12_posed"], inv["n12_repose"], rp["n"], inv["n11_posed"], inv["n11_repose"], INV, "PASS" if okC else "FAIL"))
sw = J["sweep"]
for src in sorted(set(r["src"] for r in sw)):
    rr = [r for r in sw if r["src"] == src]
    m = min(rr, key=lambda r: r["delta"])
    print("SWEEP (information, Table-scene synthetic path) %s: %d states, min %+.3f at pitch %.3f (%s) dh %+.1f [%s]"
          % (src, len(rr), m["delta"], m["pitch"], m["label"], m["dh"], m["witness"]))
print("SWEEP (information) Table-scene synthetic control, measured hangs at 11.25: %+.3f" % J["ctl_1125"]["delta"])
print("INFO A2.3: the air reader air/ts/g_tailstrike.py (conductor-pack ts-n12.log: DEPOSIT +2.2689 / BLEND +2.3290 at 10.25 / -0.5, fixed cut "
      "196.255) is withdrawn as the gate reader; recorded as superseded, not as the gate result")
if not okG:
    print("STOP G-TAILSTRIKE gap %.5f > %.2f between the final-blend reader and the deposit replay: one reader is wrong (A2.3); stop and report"
          % (max(gs, gw), GAPMAX))
    sys.exit(2)
gm = min(REPLAY["delta"], lo["delta"])
wit = ("deposit replay at 10.25 / -0.5, " + REPLAY["witness"]) if REPLAY["delta"] <= lo["delta"] else \
      ("final blend at pitch %.3f dh %+.1f, %s at body (%.5f, %.5f, %.5f)" % (lo["pitch"], lo["dh"], lo["witness"], *lo["witness_body"]))
okM = gm >= MIN
print("GATE G-TAILSTRIKE result min(deposit replay %+.5f, final blend %+.5f) = %+.5f (>= +2.00), witness: %s -> %s"
      % (REPLAY["delta"], lo["delta"], gm, wit, "PASS" if okM else "FAIL"))
ctl = okA and okB
chk = okX and okC
print("G-TAILSTRIKE N12 posed %+.3f at %.3f; final-blend reader min %+.5f (pitch %.3f, dh %+.1f, %s at body X %.5f Z %.5f, cut X %.5f); "
      "deposit replay %+.5f; gap %.5f (<= 0.20); gate min %+.5f (%s); controls %d/2 NEGATIVE CONTROL OK, checks %s -> %s"
      % (tl["delta"], st["pitch"], lo["delta"], lo["pitch"], lo["dh"], lo["witness"], lo["witness_body"][0], lo["witness_body"][2], lo["xcut"],
         REPLAY["delta"], max(gs, gw), gm, "deposit replay" if REPLAY["delta"] <= lo["delta"] else "final blend", int(okA) + int(okB),
         "PASS" if chk else "FAIL", "PASS" if okp and okR and okG and okM and ctl and chk else ("FAIL" if ctl and chk else "INVALID (controls/checks)")))
