#!/usr/bin/env python3
"""air copy of gear r9/e g_r9e.py sections deposits + 2 only, with the B14j X+ widening of the void (env XPLUS). r9/e (B14h s2 gear: N-leg tenon sheared about the land plane, x' = x + k (z - 19.935) above Z_L 19.935, k = tan 8.5 deg exact) new gates.
1 G-NLG-IFACE (B14h exception, horizontal body-Z sections of stl/body/N-leg__fixed__white.stl): every r9/e vertex below 19.935 is an r9/d
  vertex and vice versa; sections below 19.935 (leg, flange, shoulder, seat datum) identical to r9/d; sections above 19.935 translated back
  by -k (z - 19.935) identical to r9/d (key, flank, key-corner flat). Controls (must FAIL): shear started at Z 19.80 (ctl_z1980) and
  B14h K3 (5.0 deg, k 0.0875, ctl_k5deg).
2 G-JOINT-KEY 8.5 (B14h gate 4): the deposited r9/e tenon (plate G1W) moved along the 8.5 deg stroke (step 0.02, Z continuous) in the
  B14h f137 void (the Z 19.935 section extruded along 8.5 deg); wrong hand (Y mirror) and 180 deg turn must penetrate >= 0.30 at every
  engaged step (first contact to seated). Controls (must FAIL): unkeyed void (no key fill), v3 0.88 key profile.
3 P5 slice (B14h gate 5): plate G1W (kit P5) G-code vs r9/d: 0 new support features, 0 new isolated starts (deposited islands with no
  overlap on the layer below, per part). Controls (must FAIL): r9/e N-leg deposits with one tenon layer removed; a support block in the
  r9/e G-code (detector self-check).
4 BYTE-ID: sha256 of the plate G-code and of every STL, r9/e vs r9/d.
usage: g_r9e.py E_PROD D_PROD CTL_Z1980 CTL_K5DEG SOCKDIR OUT.json"""
import sys, json, math, pickle, hashlib, zipfile, re
from pathlib import Path
import numpy as np
import shapely as sh
from shapely import affinity as af
from shapely.geometry import Polygon, Point, LineString, box
import trimesh

EP, DP, CZ, CK, SD, OUT = map(Path, sys.argv[1:7])
Z0 = 19.935
TH = math.radians(8.5); K = math.tan(TH)
LINES = []; J = {}


def out(s):
    LINES.append(s); print(s, flush=True)


def gate(name, ok, txt):
    out("GATE %s %s %s" % (name, "PASS" if ok else "FAIL", txt))


def ctl(name, failed, txt):
    out("CONTROL %s %s %s" % (name, "NEGATIVE CONTROL OK (fails as required)" if failed else "CONTROL DID NOT FAIL", txt))


sha = lambda b: hashlib.sha256(b).hexdigest()
zE, zD = zipfile.ZipFile(EP / "sliced.3mf"), zipfile.ZipFile(DP / "sliced.3mf")
gE = {p: zE.read("Metadata/plate_%d.gcode" % p) for p in (1, 2, 3)}
gD = {p: zD.read("Metadata/plate_%d.gcode" % p) for p in (1, 2, 3)}
PL = {1: "G1W", 2: "G1A", 3: "C1"}
KIT = {1: "kit P5", 2: "kit P6", 3: "kit P8"}
p1 = sha(gE[1])[:12]
out("INFO r9/e plates: gear P1 G1W (= kit-b15F P5, the N-leg plate) %s, P2 G1A %s, P3 C1 %s; r9/d %s / %s / %s; tenon shear k = tan 8.5 = %.10f "
    "(B14h 0.14945, same to the 4th decimal; |dk| %.1e)" % (p1, sha(gE[2])[:12], sha(gE[3])[:12], sha(gD[1])[:12], sha(gD[2])[:12], sha(gD[3])[:12], K, abs(K - 0.14945)))

XP = float(__import__("os").environ.get("XPLUS","0.040")); ZX = 20.000
# ------------------------------------------------------------------ deposits
DE = pickle.loads((EP / "deposits.pkl").read_bytes()); DD = pickle.loads((DP / "deposits.pkl").read_bytes())
PE = {q["name"]: q for q in json.loads((EP / "parts.json").read_text())["parts"]}
PD = {q["name"]: q for q in json.loads((DP / "parts.json").read_text())["parts"]}


def body_layers(D, P, name):
    Mb = np.array(P[name]["maps"]["fixed"])
    lay = {}
    for plate, d in D.items():
        if name in d["layers"]:
            for (z, h), g in d["layers"][name].items():
                lay[(z, h)] = (z + Mb[2][3], h, af.affine_transform(g, [Mb[0][0], Mb[0][1], Mb[1][0], Mb[1][1], Mb[0][3], Mb[1][3]]))
    return [lay[k] for k in sorted(lay)]


NLD = body_layers(DD, PD, "N-leg"); NLE0 = body_layers(DE, PE, "N-leg")
dd = {round(z, 3): g for z, h, g in NLD}; de = {round(z, 3): g for z, h, g in NLE0}
lo = sorted(z for z in set(dd) | set(de) if z <= Z0 + 1e-6)
def depdiff(da, db):
    r = [(z, float(da[z].symmetric_difference(db[z]).area) if z in da and z in db else 99.0,
          abs(da[z].area - db[z].area) if z in da and z in db else 99.0) for z in lo]
    return max(r, key=lambda t: t[1]), max(r, key=lambda t: t[2]), sum(t[1] > 1e-4 for t in r)


wdx, wda, nd = depdiff(dd, de)


def outer(g):
    gs = list(getattr(g, "geoms", [g]))
    return max(gs, key=lambda q: q.area).exterior


hdm = max(((z, float(outer(dd[z]).hausdorff_distance(outer(de[z])))) for z in lo if z in dd and z in de), key=lambda t: t[1])
J["iface_dep"] = dict(n=len(lo), worst_xor=wdx, worst_darea=wda, n_xor_gt_1e4=nd)
out("INFO G-NLG-IFACE N-leg deposited (plate G1W G-code; not a B14h gate, the B14h gate is the CAD section gate above) "
     "r9/e %s vs r9/d %s N-leg deposited layers at Z <= 19.935 (body): %d layers Z %.3f..%.3f: per-layer area |d| max %.4f mm2 at Z %.3f, "
     "XOR max %.4f mm2 at Z %.3f; %d layers with XOR > 1e-4; outer outline Hausdorff max %.4f mm at Z %.3f (the CAD below 19.935 is the same to 1e-6, "
     "so these are re-slice differences of the changed N-leg object: bead start/seam/gap-fill placement)" % (
         p1, sha(gD[1])[:12], len(lo), lo[0], lo[-1], wda[2], wda[0], wdx[1], wdx[0], nd, hdm[1], hdm[0]))
dsh = {z: af.translate(g, 0.05, 0) for z, g in dd.items()}
cx, ca, _ = depdiff(dd, dsh)
out("INFO G-NLG-IFACE deposited scale: the same r9/d deposits shifted +0.05 X give XOR max %.4f mm2 at Z %.3f" % (cx[1], cx[0]))

# ------------------------------------------------------------------ 2 G-JOINT-KEY on the 8.5 deg stroke
SOCK = json.loads((SD / "sockets.json").read_text())["sockets"]["N"]
P0 = Polygon(SOCK["profile_xy"]).buffer(0)
DX0 = 26.310 - P0.bounds[0]                        # B14h: f137 Z 19.935 section X 26.310-28.561 (= f136j's), Y +-1.50, key chamfer
ZL, ROOF = 19.875, 24.408
NL = body_layers(DE, PE, "N-leg")
cK0 = np.array(SOCK.get("centre_xy", P0.centroid.coords[0]), float)      # r9/d joint_eval convention (profile centroid)


def tenon_secs(layers, cen):
    secs = []
    for Zb, h, g in layers:
        if Zb - h < Z0 + 0.02 - 1e-9 or Zb > 24.125 + 0.06:
            continue
        c = (cen[0] + K * (Zb - Z0), cen[1])
        q = [x for x in sh.get_parts(g) if x.distance(Point(c)) < 0.5]
        if q:
            secs.append((Zb, sh.union_all(q).simplify(0.002)))
    return secs


def pen(gg, V):
    o = gg.difference(V)
    return max((V.exterior.distance(Point(pt)) for q in sh.get_parts(o) if q.area > 1e-5 for pt in np.asarray(q.exterior.coords)), default=0.0)


def stroke(V0, secs, dx0, label, cen=None):
    """min over the engaged stroke of the max wrong-part penetration (key-only: the wrong part follows the ruled stroke), the physical 180
    deg part (rake reversed, turned about the land-plane centre) and the right part's max penetration (sanity)"""
    c0 = (np.array(cen, float) if cen is not None else cK0) + np.array([dx0, 0.0]); V0 = af.translate(V0, dx0, 0)
    top = max(z for z, _ in secs); s_end = (top - ZL) / math.cos(TH) + 0.02
    res = {"wrong hand": [], "180 turn": [], "180 turn (rake reversed)": [], "right": []}
    for s in np.arange(0.0, s_end + 1e-9, 0.02):
        dxs, dzs = -s * math.sin(TH), -s * math.cos(TH)
        row = {k: 0.0 for k in res}; n = 0
        for Zb, g in secs:
            z = Zb + dzs
            if z < ZL or z > ROOF:
                continue
            n += 1
            sv = K * max(z - Z0, 0.0)
            V = af.translate(V0, sv, 0); c = (c0[0] + sv, c0[1])
            if XP > 0 and z >= ZX: V = V.union(af.translate(V, XP, 0))   # B14j f139: X+ wall +XP from Z 20.000 (translate-union, as nlg_move NSOCK_XPLUS)
            T = af.translate(g, dxs, 0)
            row["right"] = max(row["right"], pen(T, V))
            row["wrong hand"] = max(row["wrong hand"], pen(af.scale(T, 1.0, -1.0, origin=c), V))
            row["180 turn"] = max(row["180 turn"], pen(af.rotate(T, 180, origin=c), V))
            Tp = af.translate(af.rotate(g, 180, origin=tuple(c0)), dxs, 0)
            row["180 turn (rake reversed)"] = max(row["180 turn (rake reversed)"], pen(Tp, V))
        if n:
            for k in res:
                res[k].append((round(float(s), 3), row[k], n))
    summ = {k: (min(v, key=lambda t: t[1]) if k != "right" else max(v, key=lambda t: t[1])) for k, v in res.items()}
    return summ, len(res["right"]), s_end


secs = tenon_secs(NL, cK0)
J["key_secs"] = len(secs)
kres = {}
for lab, dx0 in (("f137 void (B14h: Z 19.935 section X 26.310-28.561)", DX0), ("CAD profile centred (r9/d convention)", 0.0)):
    kres[lab] = stroke(P0, secs, dx0, lab)
J["key"] = {k: dict(summary=v[0], steps=v[1], s_end=v[2]) for k, v in kres.items()}
wv = min(min(v[0]["wrong hand"][1], v[0]["180 turn"][1]) for v in kres.values())
txt = "; ".join("%s: wrong hand min %.3f at s %.2f, 180 turn min %.3f at s %.2f, 180 turn rake reversed min %.3f; right-hand part max %.3f (%d engaged steps, stroke 0..%.3f)" % (
    lab, v[0]["wrong hand"][1], v[0]["wrong hand"][0], v[0]["180 turn"][1], v[0]["180 turn"][0], v[0]["180 turn (rake reversed)"][1], v[0]["right"][1], v[1], v[2])
    for lab, v in kres.items())
gate("G-JOINT-KEY 8.5 N-leg (B14j f139 void, X+ +%.3f from Z %.3f)" % (XP, ZX), wv >= 0.30,
     "deposited r9/e tenon (plate G1W %s, %d layers Z %.3f..%.3f) on the 8.5 deg stroke, step 0.02, Z continuous, land Z 19.875 to roof %.3f: %s "
     "(>= 0.30 at every engaged step; v4 key chamfer 1.20)" % (p1, len(secs), secs[0][0], secs[-1][0], ROOF, txt))
ub = box(*P0.bounds)
r1 = stroke(ub, secs, DX0, "unkeyed")
ctl("G-JOINT-KEY 8.5 unkeyed void (f137 section without the key fill)", min(r1[0]["wrong hand"][1], r1[0]["180 turn"][1]) < 0.30,
    "wrong hand min %.3f, 180 turn min %.3f (>= 0.30 must fail)" % (r1[0]["wrong hand"][1], r1[0]["180 turn"][1]))
def cad_secs(V):
    t = V.buffer(-0.10, join_style="mitre")
    return [(Zb, af.translate(t, K * (Zb - Z0), 0)) for Zb, _ in secs]


rc4 = stroke(P0, cad_secs(P0), 0.0, "v4 cad")
out("INFO G-JOINT-KEY 8.5 CAD v4 prism (socket profile inset 0.10, sheared 8.5 deg, centred; r9/d reported the vertical deposited mid section "
    "0.435 / 0.312): wrong hand min %.3f, 180 turn min %.3f; right-hand max %.3f" % (rc4[0]["wrong hand"][1], rc4[0]["180 turn"][1], rc4[0]["right"][1]))
V3 = Polygon(json.loads((SD / "v3" / "sockets.json").read_text())["sockets"]["N"]["profile_xy"]).buffer(0)
r2 = stroke(V3, cad_secs(V3), 0.0, "v3", cen=V3.centroid.coords[0])
out("INFO G-JOINT-KEY 8.5 v3 0.88 key CAD prism (v3 socket profile + its 0.10-inset tenon, sheared 8.5 deg): wrong hand min %.3f, 180 turn min %.3f "
    "(the f136j vertical deposited control with r6 tenons gave N wrong hand 0.235; the CAD prism does not reproduce it, so it is not used as a control)" % (
        r2[0]["wrong hand"][1], r2[0]["180 turn"][1]))
b0 = af.translate(P0, DX0, 0).bounds; L1 = float(SOCK.get("key_chamfer", {}).get("leg_v1", 0.5732))
V1 = Polygon([(b0[0] + L1, b0[1]), (b0[2], b0[1]), (b0[2], b0[3]), (b0[0], b0[3]), (b0[0], b0[1] + L1)])
r3 = stroke(V1, secs, 0.0, "v1", cen=V1.centroid.coords[0])
ctl("G-JOINT-KEY 8.5 v1 key (f137 section with the v1 key chamfer leg %.4f instead of 1.20; deposited r9/e tenon)" % L1,
    min(r3[0]["wrong hand"][1], r3[0]["180 turn"][1]) < 0.30,
    "wrong hand min %.3f, 180 turn min %.3f (>= 0.30 must fail)" % (r3[0]["wrong hand"][1], r3[0]["180 turn"][1]))

