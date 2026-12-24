"""G-APU deposited (N11 s4, with the T7 fallback (2): alloy floor at X 348.74-349.10, bore 4.0 deep, no charcoal).
PASS: lip wall >= 0.40 both sides on every bore layer (X 351.0-353.0); alloy on every shroud layer; alloy floor beads inside the bore circle
on >= 3 layers at X 348.74-349.10; nothing deposited inside the bore (X 349.25-352.95, r <= R_bore-0.15).
usage: g_apu.py GCODE3MF LABEL [--expect-fail] [--k-lipend shift|thin]
Lead ruling N11-lead-gapu.md: wall stations X_SH0+0.50 .. X_LIP-(0.42/2+0.04) = 351.00..352.85, wall >= 0.40 both sides;
END-CAP gate: deposited width at X_LIP-0.10 >= 0.34 on both sides on every bore layer.
K-LIPEND (control): alloy lip-bead points at X >= X_LIP-0.25 moved 0.05 toward the bore (shift = literal point move;
thin = the outer edge moved 0.05 toward the bore, i.e. bead width -0.05, centre -0.025).
C04 (N11-lead-chal-air): the alloy tool is FROZEN to the released filament map (AMS slot 3 = G-code T2, colour #A9ADB2,
asserted from the 3MF project settings); wall and end-cap widths are read on ALLOY-ONLY capsules on both bore-wall sides;
APU_RB must be given explicitly in the command (release: APU_RB=1.05); --relabel-shroud T relabels tool-2 beads inside the
shroud box to tool T (control, must FAIL)."""
import sys, zipfile, math, numpy as np, shapely as sh, collections
sys.path.insert(0, "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air/work")
from dep_read import moves, is_aux
c = math.sqrt(.5); OFF = np.array([-86.51286869302052, -86.51284171903748, -16.090604782104492])
ZC, RB, RSH, X_SH0, X_LIP, FL = 41.153, float(__import__("os").environ["APU_RB"]), 1.55, 350.5, 353.1, (348.74, 349.10)
def body(P): m = P - OFF[:2]; return np.c_[c*(m[:, 0]+m[:, 1]), c*(m[:, 1]-m[:, 0])]
import json, hashlib
Z = zipfile.ZipFile(sys.argv[1]); raw = Z.read("Metadata/plate_1.gcode"); lab = sys.argv[2]
ALLOY_SLOT = 3; ALLOY = ALLOY_SLOT-1; ALLOY_COL = "#A9ADB2"
cols = json.loads(Z.read("Metadata/project_settings.config"))["filament_colour"]
assert cols[ALLOY].upper() == ALLOY_COL, ("released alloy slot colour mismatch", cols)
print("INPUT %s plate_1.gcode sha256 %s; APU_RB %.3f; alloy frozen: AMS slot %d = T%d %s" % (sys.argv[1], hashlib.sha256(raw).hexdigest(), RB, ALLOY_SLOT, ALLOY, cols[ALLOY]))
RL = int(sys.argv[sys.argv.index("--relabel-shroud")+1]) if "--relabel-shroud" in sys.argv else None; RL_N = [0]
KL = sys.argv[sys.argv.index("--k-lipend")+1] if "--k-lipend" in sys.argv else None; KL_TOOL = 2; KL_N = [0]; X_WEND = X_LIP-(0.42/2+0.04); ECAP = 0.34   # ruled: 0.40 - 2*(0.21 - sqrt(0.21^2 - 0.11^2)) = 0.338, rounded up to 0.34 by the lead
L = collections.defaultdict(list)
for i, obj, z, h, role, tool, w, e, path in moves(raw):
    if is_aux(role): continue
    B = body(path)
    if B[:, 0].max() < 347 or np.abs(B[:, 1]).min() > 4: continue
    zb = z - h/2 - OFF[2]
    if zb < 38.5 or zb > 44.0: continue
    if KL and tool == KL_TOOL and abs(zb-ZC) < 1.6 and B[:, 0].max() >= X_LIP-0.25:
        B = B.copy(); sel = (B[:, 0] >= X_LIP-0.25) & (np.abs(B[:, 1]) > 0.5) & (np.abs(B[:, 1]) < RSH)
        if sel.any():
            KL_N[0] += int(sel.sum())
            if KL == "shift": B[sel, 1] -= np.sign(B[sel, 1])*0.05
            else:   # thin: outer edge in by 0.05 -> split the segment at X_LIP-0.25, narrow the lip part
                B[sel, 1] -= np.sign(B[sel, 1])*0.025
                L[round(zb, 4)].append((B, w-0.05, tool)); continue
    if RL is not None and tool == ALLOY and abs(zb-ZC) < RSH and B[:, 0].max() >= X_SH0:
        RL_N[0] += 1; tool = RL
    L[round(zb, 4)].append((B, w, tool))
tools = collections.Counter()
for zb, segs in L.items():
    for B, w, t in segs:
        if B[:, 0].min() > 351.5 and abs(zb-ZC) > 1.2: tools[t] += 1
print("INFO shroud-ring tool histogram", dict(tools), "(not used to pick the alloy; frozen T%d)" % ALLOY)
if RL is not None: print("RELABEL control: %d tool-%d bead paths in the shroud box relabelled to T%d" % (RL_N[0], ALLOY, RL))
walls = []; alloy_missing = []; floor_layers = 0; bore_hits = 0; nbore = 0; nsh = 0
for zb in sorted(L):
    segs = L[zb]; U = sh.union_all([sh.buffer(sh.LineString(B), w/2, quad_segs=8) for B, w, t in segs])
    UA = sh.union_all([sh.buffer(sh.LineString(B), w/2, quad_segs=8) for B, w, t in segs if t == ALLOY] or [sh.Point(0, 0).buffer(0)])
    dz = zb - ZC
    if abs(dz) < RSH - 0.1:   # shroud layer
        nsh += 1
        if UA.intersection(sh.box(X_SH0+0.1, -RSH, X_LIP-0.05, RSH)).area < 0.05: alloy_missing.append(round(zb, 3))
    if abs(dz) < RB - 0.12:   # bore layer
        nbore += 1; hb = math.sqrt(RB**2 - dz**2)
        for X in np.arange(X_SH0+0.5, X_WEND+1e-9, 0.05):   # station: the lip wall, excluding the bead end-cap rounding at the lip face (X_LIP - w/2 - 0.04)
            I = UA.intersection(sh.LineString([(X, -3), (X, 3)]))
            iv = sorted([(min(g.coords[0][1], g.coords[-1][1]), max(g.coords[0][1], g.coords[-1][1])) for g in getattr(I, "geoms", [I]) if not g.is_empty and g.length > 0])
            neg = [b-a for a, b in iv if b <= 0.05]; pos = [b-a for a, b in iv if a >= -0.05]
            walls.append((round(zb, 3), round(X, 2), round(neg[-1], 3) if neg else 0.0, round(pos[0], 3) if pos else 0.0))
        core = sh.box(349.25, -(hb-0.15), 352.95, hb-0.15)
        bore_hits += U.intersection(core).area > 0.01
        if UA.intersection(sh.box(FL[0], -(hb-0.1), FL[1], hb-0.1)).area > 0.02: floor_layers += 1
# END-CAP gate (ruled): per-side deposited width at X_LIP-0.10, nearest the bore, every bore layer
endcap = []
for zb in sorted(L):
    if abs(zb-ZC) < RB-0.12:
        U = sh.union_all([sh.buffer(sh.LineString(B), w/2, quad_segs=8) for B, w, t in L[zb] if t == ALLOY] or [sh.Point(0, 0).buffer(0)]); I = U.intersection(sh.LineString([(X_LIP-0.1, -3), (X_LIP-0.1, 3)]))
        iv = sorted([(min(g.coords[0][1], g.coords[-1][1]), max(g.coords[0][1], g.coords[-1][1])) for g in getattr(I, "geoms", [I]) if not g.is_empty and g.length > 0])
        neg = [b-a for a, b in iv if b <= 0.05]; pos = [b-a for a, b in iv if a >= -0.05]
        endcap.append((round(zb, 3), round(neg[-1], 3) if neg else 0.0, round(pos[0], 3) if pos else 0.0, round(neg and [b for a, b in iv if b <= 0.05][-1] or 0, 3)))
ecmin = min(min(e[1], e[2]) for e in endcap) if endcap else 0.0; ecw = min(endcap, key=lambda e: min(e[1], e[2])) if endcap else None
if KL: print("K-LIPEND mode %s: %d lip-bead points moved (tool %d, X >= %.2f)" % (KL, KL_N[0], KL_TOOL, X_LIP-0.25))
wmin = min(min(w[2], w[3]) for w in walls) if walls else 0.0; wit = min(walls, key=lambda w: min(w[2], w[3])) if walls else None
json.dump(walls, open("/tmp/apuwalls.json","w"))
ok_wall = wmin >= 0.40; ok_ec = ecmin >= ECAP - 1e-9
ok = ok_wall and ok_ec and not alloy_missing and floor_layers >= 3 and bore_hits == 0 and nbore > 0
tag = "CONTROL" if "--expect-fail" in sys.argv else "GATE"
print("%s G-APU-ENDCAP %s: alloy-only (T%d) width at X %.2f min %.3f (floor >= %.3f; witness z %s port %s stbd %s, port inner edge %s) -> %s" % ("CONTROL" if "--expect-fail" in sys.argv else "GATE", lab, ALLOY, X_LIP-0.1, ecmin, ECAP, *(ecw or ("-",)*4), "PASS" if ok_ec else "FAIL"))
print("%s G-APU %s: APU_RB %.2f, alloy-only (T%d) walls, stations X %.2f..%.2f, bore layers %d, lip wall min %.3f (cap >= 0.40, witness z %s X %s port %s stbd %s); shroud layers %d, alloy missing %s; alloy floor layers %d (>= 3); bore-core layers with deposits %d (0) -> %s" % (
    tag, lab, RB, ALLOY, X_SH0+0.5, X_WEND, nbore, wmin, *(wit or ("-",)*4), nsh, alloy_missing, floor_layers, bore_hits, "PASS" if ok else "FAIL"))
if tag == "CONTROL": print("NEGATIVE CONTROL OK" if not ok else "NEGATIVE CONTROL BROKEN")
