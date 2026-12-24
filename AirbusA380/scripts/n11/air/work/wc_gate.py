"""N10 B2 J-SEAM-WC on deposits.  usage: wc_gate.py FORE_DIR AFT_DIR LABEL [--norib-control]
Per rib: interference i = depth of the receiver rib deposits inside the male deposited section (layer staircase of
bead rectangles, outermost male edges per layer), at the centred (CAD-registered) pose, per X bin.
Pairs: port/stbd side ribs at the same Z; floor (mean of 2) vs roof (mean of 2, vertical component).
e = |i_a - i_b|/2 ; worst-case pose = e applied in 8 YZ directions to the centred skin step (signed, per side/crown/keel);
axis_wc = centred axis + atan(|e_front - e_rear| / 6.0) (front/rear X halves of the engagement).
Insertion: max i over all X bins (incl. ramp) <= 0.08; tip gap (male tip deposit edge - pocket end-wall deposit edge) >= 0.20.
Control (--norib-control): no ribs; e = full deposited play (max side clearance in Y, floor clearance in Z)."""
import sys, json, numpy as np, shapely
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from a0_parse import parse, sample
FD, AD, LAB = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
CTL = "--norib-control" in sys.argv
XC = 263.584
L_, Z_, H_, T_, AX_, X_, Y_, W_, UX_, UY_ = range(10)
fa, fh, _, fs = parse(FD, "fore", (XC-14, XC+1)); aa, ah, _, as_ = parse(AD, "aft", (XC-14, XC+2))
P = sample(fa); Q = sample(aa); P = P[P[:, AX_] == 0]; Q = Q[Q[:, AX_] == 0]
base = json.load(open(FD.parent/"gates-cand.json")) if (FD.parent/"gates-cand.json").exists() else None
res = dict(label=LAB, fore_sha256=fh, aft_sha256=ah)
out = []
def line(s): print(s); out.append(s)

def male_section(x0, x1):
    s = Q[(Q[:, X_] > x0) & (Q[:, X_] < x1) & (Q[:, Z_] > 24) & (Q[:, Z_] < 44) & (np.abs(Q[:, Y_]) < 10)]
    rs = []
    for L in np.unique(s[:, L_]):
        q = s[s[:, L_] == L]; z = q[0, Z_]; h = q[0, H_]
        rs.append(shapely.box((q[:, Y_]-q[:, W_]/2).min(), z-h, (q[:, Y_]+q[:, W_]/2).max(), z))
    return shapely.union_all(rs)

def rec_rects(x0, x1, win):
    s = P[(P[:, X_] > x0) & (P[:, X_] < x1)]
    s = s[shapely.contains_xy(win.buffer(.5), s[:, Y_], s[:, Z_]-s[:, H_]/2)]
    return shapely.union_all([shapely.box(r[Y_]-r[W_]/2, r[Z_]-r[H_], r[Y_]+r[W_]/2, r[Z_]) for r in s]) if len(s) else shapely.Polygon()

def interference(rib, x0, x1):
    b = np.array(rib["base"]); n = np.array(rib["normal"]); t = np.array([-n[1], n[0]])
    c = [b+t*.6+n*.02, b-t*.6+n*.02, b-t*.6+n*.7, b+t*.6+n*.7]       # window: inward of the CAD pocket wall
    win = shapely.Polygon(c)
    Mz = male_section(x0, x1); R = rec_rects(x0, x1, win).intersection(win)
    if R.is_empty: return None
    I = R.intersection(Mz)
    if I.area > 1e-6:
        v = shapely.get_coordinates(I)
        return float(shapely.distance(Mz.boundary, shapely.points(v)).max())
    return -float(R.distance(Mz))

ribs = fs.get("ribs") or []
if CTL:
    # control: the centred no-rib key, offset to full deposited play in the worst direction
    g = json.load(open(FD.parent/"gates-cand.json")) if (FD.parent/"gates-cand.json").exists() else json.load(open(FD/"../gates-cand.json"))
    kc = g["key_clearance"]; ey, ez = kc["max"], kc["floor"]; eax = 0.0; ints = []
else:
    bins = [(XC-11.5, XC-6.0), (XC-6.0, XC-1.6)]
    ints = []
    for k, r in enumerate(ribs):
        iv = [interference(r, *bb) for bb in bins]
        sweep = [interference(r, x, min(x+1.0, XC-0.1)) for x in np.arange(XC-11.5, XC-0.4, 1.0)]
        ints.append(dict(k=k, kind=r["kind"], base=r["base"], front=iv[0], rear=iv[1], sweep=sweep))
    def val(d, key): return d[key] if d[key] is not None else -9
    # pairs: side ribs by Z; floor vs roof (vertical component of the roof ribs)
    pairs = []
    for half in ("front", "rear"):
        sd = [d for d in ints if d["kind"] == "side"]
        for z in sorted(set(round(d["base"][1], 3) for d in sd)):
            a = [d for d in sd if round(d["base"][1], 3) == z]
            p_ = [d for d in a if d["base"][0] < 0][0]; s_ = [d for d in a if d["base"][0] > 0][0]
            pairs.append(("Y z%.1f %s" % (z, half), val(p_, half), val(s_, half)))
        fl = np.mean([val(d, half) for d in ints if d["kind"] == "floor"]); rf = np.mean([val(d, half) for d in ints if d["kind"] == "roof"])
        pairs.append(("Z floor/roof %s" % half, fl, rf))
    E = [(nm, abs(a-b)/2) for nm, a, b in pairs]
    ey = max(e for nm, e in E if nm.startswith("Y")); ez = max(e for nm, e in E if nm.startswith("Z"))
    ef = {nm: e for nm, e in E}
    eax = max(abs(ef[a]-ef[a.replace("front", "rear")]) for a in ef if "front" in a)
    res["pairs"] = [dict(name=nm, a=a, b=b, e=abs(a-b)/2) for nm, a, b in pairs]
res["ints"] = ints
# centred step pieces from the A0 measurement on the same male + this fore's deposits: recompute via a0_gates json of this label
G = json.load(open(FD/("../gates-%s-centred.json" % LAB))) if (FD/("../gates-%s-centred.json" % LAB)).exists() else None
if G is None:
    import subprocess
    subprocess.run([sys.executable, str(Path(__file__).parent/"a0_gates.py"), str(FD), str(AD), LAB+"-centred"], check=True, capture_output=True)
    G = json.load(open(FD.parent/("gates-%s-centred.json" % LAB)))
st = np.array(G["skin_steps_signed"]); crown, keel = G["skin_step"]["crown"], G["skin_step"]["keel"]
worst = (0, None)
for th in np.radians(np.arange(0, 360, 45)):
    dy, dz = ey*np.cos(th), ez*np.sin(th)
    s1 = np.max(np.abs(st[:, 2]-dy)*st[:, 4]) if len(st) else 0
    sv = max(s1, abs(crown-dz), abs(keel-dz))
    if sv > worst[0]: worst = (sv, (round(float(np.degrees(th))), dy, dz))
gap = G["seam_gap"]["max"]; axis = G["axis_deg"]+np.degrees(np.arctan(eax/6.0))
res.update(e_y=ey, e_z=ez, e_axis=eax, step_wc=worst[0], wc_dir=worst[1], gap=gap, axis_wc=axis)
if CTL:
    ok = worst[0] <= .08 and gap <= .10 and axis <= .10
    line("J-SEAM-WC %s (no ribs, full deposited play e_y %.3f e_z %.3f): step %.3f at %s (<= 0.08), gap %.3f (<= 0.10), axis %.4f deg (<= 0.10) -> %s"
         % (LAB, ey, ez, worst[0], worst[1][0], gap, axis, "PASS" if ok else "FAIL"))
    if not ok: line("NEGATIVE CONTROL OK J-SEAM-WC %s" % LAB)
else:
    allI = [v for d in ints for v in (d["front"], d["rear"]) if v is not None]
    miss = sum(1 for d in ints for v in (d["front"], d["rear"]) if v is None)
    ilo, ihi = min(allI), max(allI)
    swp = max(v for d in ints for v in d["sweep"] if v is not None)
    # tip gap: male tip deposit edge vs pocket end-wall deposit edge
    pk = shapely.Polygon(fs["pocket_poly_yz"]).buffer(-.4)
    wall = P[(P[:, X_] < XC-11.6) & (P[:, X_] > XC-13.5) & shapely.contains_xy(pk, P[:, Y_], P[:, Z_]-P[:, H_]/2)]
    tipm = Q[(Q[:, X_] < XC-10) & shapely.contains_xy(pk, Q[:, Y_], Q[:, Z_]-Q[:, H_]/2)]
    wx = (wall[:, X_]+wall[:, W_]/2*np.abs(wall[:, UY_])).max(); tx = (tipm[:, X_]-tipm[:, W_]/2*np.abs(tipm[:, UY_])).min()
    tip = float(tx-wx)
    ok_i = miss == 0 and ilo >= .03 and ihi <= .08
    ok = ok_i and ey <= .020 and ez <= .020 and worst[0] <= .08 and gap <= .10 and axis <= .10 and swp <= .08 and tip >= .20
    res.update(i_min=ilo, i_max=ihi, missing=miss, sweep_max=swp, tip_gap=tip, pass_=bool(ok))
    line("J-SEAM-WC %s: rib interference %.3f..%.3f (0.03-0.08, n %d, missing %d), centring e_Y %.3f e_Z %.3f (<= 0.020), worst-case step %.3f at %s (<= 0.08), gap %.3f (<= 0.10), axis %.4f deg (<= 0.10), insertion sweep max %.3f (<= 0.08), tip gap %.3f (>= 0.20) -> %s"
         % (LAB, ilo, ihi, len(allI), miss, ey, ez, worst[0], worst[1][0], gap, axis, swp, tip, "PASS" if ok else "FAIL"))
res["lines"] = out
json.dump(res, open(FD.parent/("wc-%s.json" % LAB), "w"), indent=1, default=float)

# ---------------- B3 (binding 14:02): lattice-aware Z rule. Z datum = floor-rib seat preloaded by the roof ribs.
if "--b3" in sys.argv:
    def get(kind, key="front"):
        v = [d[key] for d in ints if d["kind"] == kind]
        return [x for x in v if x is not None]
    side = [v for d in ints if d["kind"] == "side" for v in (d["front"], d["rear"]) if v is not None]
    fl = [v for d in ints if d["kind"] == "floor" for v in (d["front"], d["rear"]) if v is not None]
    rf = [v for d in ints if d["kind"] == "roof" for v in (d["front"], d["rear"]) if v is not None]
    # floor clearance at the centred pose: -i of the floor-rib deposits; no floor-rib deposit -> the deposited plain floor gap
    cf = -min(fl) if fl else G["key_clearance"]["floor"]
    cf_max = -min(fl) if fl else cf
    cf_all = [-v for v in fl] if fl else [cf]
    zoff = max(max(cf_all), 0.0)
    eY = max([p["e"] for p in res.get("pairs", []) if p["name"].startswith("Y")] or [9])
    sup = G["receiver_support_points"]
    worst = (0, None)
    for dy in (eY, -eY, 0.0):
        dz = -zoff
        s1 = np.max(np.abs(st[:, 2]-dy)*st[:, 4]) if len(st) else 0
        sv = max(s1, abs(crown-dz), abs(keel-dz))
        if sv > worst[0]: worst = (sv, (dy, dz))
    swp = max([v for d in ints for v in d["sweep"] if v is not None] or [0])
    pk = shapely.Polygon(fs["pocket_poly_yz"]).buffer(-.4)
    wall = P[(P[:, X_] < XC-11.6) & (P[:, X_] > XC-13.5) & shapely.contains_xy(pk, P[:, Y_], P[:, Z_]-P[:, H_]/2)]
    tipm = Q[(Q[:, X_] < XC-10) & shapely.contains_xy(pk, Q[:, Y_], Q[:, Z_]-Q[:, H_]/2)]
    tip = float((tipm[:, X_]-tipm[:, W_]/2*np.abs(tipm[:, UY_])).min()-(wall[:, X_]+wall[:, W_]/2*np.abs(wall[:, UY_])).max())
    ok_side = bool(side) and min(side) >= .03 and max(side) <= .08 and eY <= .020
    ok_floor = all(-.02 <= c <= .03 for c in cf_all)
    ok_roof = bool(rf) and min(rf) >= .02 and max(rf) <= .08
    ok = ok_side and ok_floor and ok_roof and zoff <= .03 and worst[0] <= .08 and gap <= .10 and axis <= .10 and swp <= .08 and tip >= .20 and sup == 0
    s_ = "J-SEAM-WC(B3) %s: side ribs %s (0.03-0.08) e_Y %.3f (<= 0.020), floor clearance %s (-0.02..0.03), roof preload %s (0.02-0.08), Z offset %.3f (<= 0.03), floor-seated worst-case step %.3f at dy %+.3f dz %+.3f (<= 0.08), gap %.3f (<= 0.10), axis %.4f deg (<= 0.10), insertion %.3f (<= 0.08), tip gap %.3f (>= 0.20), receiver support %d (= 0) -> %s" % (
        LAB, ("%.3f..%.3f" % (min(side), max(side))) if side else "none", eY, "%.3f..%.3f" % (min(cf_all), max(cf_all)),
        ("%.3f..%.3f" % (min(rf), max(rf))) if rf else "none", zoff, worst[0], worst[1][0], worst[1][1], gap, axis, swp, tip, sup, "PASS" if ok else "FAIL")
    line(s_)
    if LAB.startswith("ctl") and not ok: line("NEGATIVE CONTROL OK J-SEAM-WC(B3) %s" % LAB)
    res.update(b3=dict(pass_=bool(ok), cf=cf_all, roof=rf, side=side, zoff=zoff, step=worst[0], tip=tip, sweep=swp, support=sup))
    res["lines"] = out
    json.dump(res, open(FD.parent/("wc-%s.json" % LAB), "w"), indent=1, default=float)
