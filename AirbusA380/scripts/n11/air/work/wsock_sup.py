"""B13 C08 G-WSOCK-SUP (WR, WL) on the packed kit P2 (plate 3), reusing the challenger's n10_val_socket.py readers.
Documented cleanup (README): 1 cut the external base flush at the mouth; 2 slide the internal tree (support inside the CAD socket prism)
out along the socket axis; 3 inspect mouth + key.  Gate, per W socket:
  (1) extraction: the internal subset translated out of the mouth in 0.12 steps over its full depth + 0.12 overlaps the deposited host
      <= 0.010 mm2 at every step (every step reported, not only > 0.01);
  (2) after removal (support minus internal subset minus external base below the land) nothing overlaps the installed male (0 mm2).
Control (must FAIL): the forgotten tree - all support left in place - read at the installed male (challenger: WR 2.13 / WL 1.79 mm2).
usage: wsock_sup.py KIT LABEL [--ctl]"""
import sys, json, numpy as np, shapely as sh
from pathlib import Path
S = "/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/A380-c3/review-N10"; sys.path.insert(0, S)
import n10_val_socket as VS
from n10_val_deposit import gear_plate
from n10_val_cg import objects, register
from n10_val_bearing import solid
from shapely import affinity as af
kit = Path(sys.argv[1]); lab = sys.argv[2]; CTL = "--ctl" in sys.argv
R0 = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10")
gear = R0/"gear/g1/r7/d"; base = R0/"air/a2/b6x/wings-body.npz"; wings = R0/"air/a2/b6x/P2/P2.3mf"; sockets = R0/"air/a2/b8/sockets_v3/sockets.json"
p = {r["name"]: r for r in json.loads((gear/"parts.json").read_text())["parts"] if r["plate"] == "G1W"}
E = gear_plate(kit, 5, p, gear/"sliced.3mf", 1)[1]
deps = json.loads(sockets.read_text())["sockets"]; src = np.load(base); wing = objects(wings)
Rw = {}
for k in ("WR", "WL"):
    t = deps[k]; cx = (np.array(t["profile_bounds"])[:2]+np.array(t["profile_bounds"])[2:])/2; land = p[k+"-leg-upper"]["info"]["land"]
    e, R, U = register(wing["Wing-"+k[1]], src["Wing-"+k[1]]); Rw[k] = (R.T, U, np.r_[cx, (land+t["roof_z"])/2], 4.)
C1, S1 = VS.extract(kit, 3, Rw)
out = {}; lines = []; allok = True
for k, (R, T, c, _) in Rw.items():
    d = deps[k]; nm = k+"-leg-upper"; M = np.asarray(p[nm]["maps"]["fixed"]); land = p[nm]["info"]["land"]; top = d["roof_z"]
    C = C1[k]; Sx = S1.get(k, {}); cad = sh.Polygon(d["profile_xy"]); ad = int(np.argmax(abs(R[2]))); xyz = c.copy()
    zspan = np.arange(land-0.60, top+.13, .03)
    P = []
    for (z, h), g in solid(E[nm]).items():
        gz = M[2, 3]+z-h/2
        if gz < land-.30: continue
        q = VS.clean(af.affine_transform(g, (M[0, 0], M[0, 1], M[1, 0], M[1, 1], M[0, 3], M[1, 3])), xyz[:2])
        if not q.is_empty: P.append((gz, q))
    sup = {round(z, 3): VS.resection(Sx, z, ad, xyz) for z in zspan}
    internal = {z: g.intersection(cad) for z, g in sup.items() if z >= land and not g.is_empty}
    internal = {z: g for z, g in internal.items() if g.area > 1e-6}
    external = {z: g for z, g in sup.items() if z < land and not g.is_empty}
    remain = {z: (g.difference(cad) if z >= land else sh.Polygon()) for z, g in sup.items() if not g.is_empty}
    def male_overlap(SS):
        best = (0.0, None)
        for z, g in P:
            for zz in (z-.05, z, z+.05):
                zk = min(SS, key=lambda q: abs(q-zz)) if SS else None
                if zk is None or abs(zk-zz) > .016: continue
                a = SS[zk].intersection(g).area
                if a > best[0]: best = (a, [round(zk, 3)])
        return best
    left = male_overlap({z: g for z, g in sup.items()})                 # control: all support in place
    after = male_overlap(remain)
    H = {}; steps = []
    depth = max(5.16, (max(internal)-land+0.12)) if internal else 0.0   # challenger travel 5.16 (clear of the skin below the mouth)
    for d0 in np.arange(.12, depth+0.121, .12):
        worst = 0.0; at = None
        for zz, g in internal.items():
            z1 = round(zz-d0, 3)
            if z1 not in H: H[z1] = VS.resection(C, z1, ad, xyz)
            a = H[z1].intersection(g).area
            if a > worst: worst, at = a, z1
        steps.append((round(float(d0), 2), round(float(worst), 5), at))
    wmax = max(steps, key=lambda s: s[1]) if steps else (0, 0, None)
    ok = (wmax[1] <= 0.010) and after[0] <= 1e-6
    allok &= ok
    out[k] = dict(internal_layers=len(internal), internal_mm2_max=max([g.area for g in internal.values()] or [0]), external_layers=len(external),
                  depth=depth, steps=steps, extraction_max=wmax, after_removal_male_overlap=after, left_in_place_male_overlap=left)
    lines.append("%s: internal tree %d rows (z %.2f..%.2f), slid out %.2f in %d steps of 0.12: max host overlap %.4f mm2 at step %.2f (<= 0.010); after removal: male overlap %.4f mm2 (== 0); support left in place: %.4f mm2" % (
        k, len(internal), min(internal) if internal else 0, max(internal) if internal else 0, depth, len(steps), wmax[1], wmax[0], after[0], left[0]))
if CTL:
    fails = [out[k]["left_in_place_male_overlap"][0] > 1e-6 for k in out]
    print("CONTROL G-WSOCK-SUP %s forgotten tree (support left in place): WR %.4f WL %.4f mm2 overlap the installed male -> %s" % (lab, out["WR"]["left_in_place_male_overlap"][0], out["WL"]["left_in_place_male_overlap"][0], "FAIL (as required)" if all(fails) else "PASS (BROKEN)"))
    if all(fails): print("NEGATIVE CONTROL OK G-WSOCK-SUP-forgotten-tree")
print("GATE G-WSOCK-SUP %s (kit %s P2 plate 3): %s -> %s" % (lab, kit.name, "; ".join(lines), "PASS" if allok else "FAIL"))
Path("a2/b15/gates").mkdir(parents=True, exist_ok=True); json.dump(out, open(f"a2/b15/gates/wsock-{lab}.json", "w"), indent=1, default=float)
