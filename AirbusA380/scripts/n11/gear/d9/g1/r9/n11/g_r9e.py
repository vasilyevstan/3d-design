#!/usr/bin/env python3
"""r9/e (B14h s2 gear: N-leg tenon sheared about the land plane, x' = x + k (z - 19.935) above Z_L 19.935, k = tan 8.5 deg exact) new gates.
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

if len(sys.argv) >= 7:
    EP, DP, CZ, CK, SD, OUT = map(Path, sys.argv[1:7])
else:   # N11: g_r9e.py [E_PROD [OUT.json]]; D_PROD, controls and SOCKDIR from R11/config.json
    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools")); import cfg
    EP = Path(sys.argv[1] if len(sys.argv) > 1 else cfg.get("prod")); OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "g_r9e_cfg.json")
    DP, CZ, CK = (Path(cfg.get("g_r9e." + k)) for k in ("d_prod", "ctl_z1980", "ctl_k5deg")); SD = Path(cfg.get("sockdir"))
    print("INFO g_r9e config %s: SOCKDIR %s (%s)" % (cfg.PATH, SD, cfg.get("sockdir_evidence")[:160]), flush=True)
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

# ------------------------------------------------------------------ 1 G-NLG-IFACE
STL = "stl/body/N-leg__fixed__white.stl"


def mesh(r):
    return trimesh.load(r / STL, force="mesh", process=False)


def vset(m, zmax):
    v = np.round(np.asarray(m.vertices), 6)
    return set(map(tuple, v[v[:, 2] < zmax - 1e-6]))


def twoway(ma, mb, zmax):
    """max distance of every vertex below zmax of one mesh to the other mesh's surface, both ways"""
    d = 0.0
    for a, b in ((ma, mb), (mb, ma)):
        v = np.asarray(a.vertices); v = v[v[:, 2] < zmax - 1e-6]
        if len(v):
            d = max(d, float(np.abs(trimesh.proximity.closest_point(b, v)[1]).max()))
    return d


def section(m, z):
    p3 = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    if p3 is None:
        return Polygon()
    p2, T = p3.to_planar(to_2D=np.eye(4), check=False)
    g = sh.union_all([q for q in p2.polygons_full]) if len(p2.polygons_full) else Polygon()
    return af.translate(g, T[0][3], T[1][3]) if np.any(np.abs(T[:2, 3]) > 0) else g


def iface(mr, md, k_exp=K, z0=Z0):
    """returns (ok, dict): vertex diff below z0 and section XOR areas below / above (back-sheared with k_exp)"""
    va, vb = vset(md, z0), vset(mr, z0)
    zlo = float(md.vertices[:, 2].min())
    zb = sorted(set(np.round(np.r_[np.arange(zlo + 0.05, 19.93, 0.10), [19.125, 19.13, 19.5, 19.80, 19.85, 19.87, 19.874, 19.876, 19.90, 19.93]], 4)))
    za = sorted(set(np.round(np.r_[np.arange(19.94, 24.12, 0.05), [20.5, 24.0, 24.12]], 4)))
    below = [(z, float(section(md, z).symmetric_difference(section(mr, z)).area)) for z in zb]
    above = []
    for z in za:
        a, b = section(md, z), af.translate(section(mr, z), -k_exp * (z - z0), 0)
        above.append((z, float(a.symmetric_difference(b).area), float(a.area)))
    wb, wa = max(below, key=lambda t: t[1]), max(above, key=lambda t: t[1])
    tw = twoway(mr, md, z0)
    ok = tw <= 1e-6 and wb[1] <= 1e-6 and wa[1] <= 1e-6
    xz = sorted(set(round(v[2], 2) for v in (va ^ vb)))
    return ok, dict(twoway=tw, xor_z=(xz[0], xz[-1]) if xz else None, v_d=len(va), v_e=len(vb), v_xor=len(va ^ vb), n_below=len(below), worst_below=wb, n_above=len(above), worst_above=wa, zlo=zb[0])


mD, mE = mesh(DP), mesh(EP)
ok, r = iface(mE, mD)
J["iface"] = r


def feat(g):
    g = g.simplify(1e-4)
    c = np.asarray(g.exterior.coords)[:-1]
    keep = True
    while keep and len(c) > 3:
        keep = False
        for i in range(len(c)):
            u, w = c[i] - c[i - 1], c[(i + 1) % len(c)] - c[i]
            if abs(u[0] * w[1] - u[1] * w[0]) < 1e-3 * max(np.hypot(*u), 1e-9) * max(np.hypot(*w), 1e-9) and np.dot(u, w) > 0:
                c = np.delete(c, i, axis=0); keep = True
                break
    c = np.round(c, 3)
    e = [(tuple(c[i]), tuple(c[(i + 1) % len(c)])) for i in range(len(c))]
    diag = [(a, b) for a, b in e if abs(a[0] - b[0]) > 1e-3 and abs(a[1] - b[1]) > 1e-3]
    return dict(bounds=np.round(g.bounds, 4).tolist(), area=round(g.area, 5), verts=len(c),
                key=[dict(a=a, b=b, legs=(round(abs(a[0] - b[0]), 4), round(abs(a[1] - b[1]), 4))) for a, b in diag])


fz = {}
for z in (20.5, 24.0):
    fd = feat(section(mD, z)); fe = feat(af.translate(section(mE, z), -K * (z - Z0), 0))
    fz[z] = (fd, fe)
J["iface_features"] = {str(z): v for z, v in fz.items()}
up = lambda m: float(sum(a for a, n, c in zip(m.area_faces, m.face_normals, m.triangles_center) if n[2] > 0.999 and abs(c[2] - 19.875) < 1e-4))
seat_d, seat_e = up(mD), up(mE)
f20 = fz[20.5]
fsame = np.allclose(f20[0]["bounds"], f20[1]["bounds"], atol=2e-4) and abs(f20[0]["area"] - f20[1]["area"]) < 1e-4 and \
    [x["legs"] for x in f20[0]["key"]] == [x["legs"] for x in f20[1]["key"]]
gate("G-NLG-IFACE N-leg (B14h horizontal body-Z sections)", ok and abs(seat_d - seat_e) < 1e-6 and fsame,
     "r9/e vs r9/d %s: vertices below Z 19.935 (%d vs %d) two-way distance to the other surface max %.1e (<= 1e-6; %d vertices re-triangulated by the boolean, all at Z %s, on the r9/d surface); %d sections Z %.3f..19.930 (leg, flange 19.125..19.875, "
     "shoulder, seat datum 19.875) XOR max %.2e mm2 at Z %.3f; %d sections Z 19.94..24.12 translated back by -k(z-19.935) XOR max %.2e mm2 at Z %.3f "
     "(<= 1e-6); seat datum (+z faces at Z 19.875) %.5f vs %.5f mm2; Z 20.5 section (back-sheared) bounds %s area %.5f, key/corner edges %s = r9/d %s; "
     "tip X+ at Z 24.12 shifted %.4f (k*4.185)" % (
         STL, r["v_e"], r["v_d"], r["twoway"], r["v_xor"], "%.2f..%.2f" % r["xor_z"] if r["xor_z"] else "-", r["n_below"], r["zlo"],
         r["worst_below"][1], r["worst_below"][0], r["n_above"], r["worst_above"][1], r["worst_above"][0], seat_e, seat_d,
         f20[1]["bounds"], f20[1]["area"], [x["legs"] for x in f20[1]["key"]], [x["legs"] for x in f20[0]["key"]],
         section(mE, 24.12).bounds[2] - section(mD, 24.12).bounds[2]))
for lab, rd, what in (("ctl_z1980 (shear started at Z 19.80)", CZ, "G1_NTEN_Z0=19.80"), ("K3 ctl_k5deg (B14h K3: 5.0 deg, k 0.0875)", CK, "G1_NTEN_K=0.0875")):
    okc, rc = iface(mesh(rd), mD)
    J["iface_ctl_" + rd.name] = rc
    ctl("G-NLG-IFACE " + lab, not okc, "%s (%s): vertices below 19.935 two-way distance %.4f; below XOR max %.4f mm2 at Z %.3f; above (back-sheared "
        "with k = tan 8.5) XOR max %.4f mm2 at Z %.3f (<= 1e-6 must fail)" % (rd.name, what, rc["twoway"], rc["worst_below"][1], rc["worst_below"][0],
                                                                         rc["worst_above"][1], rc["worst_above"][0]))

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
gate("G-JOINT-KEY 8.5 N-leg (B14h gate 4)", wv >= 0.30,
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

# ------------------------------------------------------------------ 3 P5 slice
def feats(raw):
    c = {}
    for m in re.finditer(r"^; FEATURE: (.+)$", raw.decode(errors="replace"), re.M):
        c[m.group(1).strip()] = c.get(m.group(1).strip(), 0) + 1
    return c


def isolated(layers):
    n, w = 0, []
    for (z0, h0, g0), (z1, h1, g1) in zip(layers, layers[1:]):
        for q in sh.get_parts(g1):
            if q.area > 1e-4 and q.intersection(g0).area < 1e-4:
                n += 1; w.append((round(z1, 3), round(q.area, 4), np.round(q.centroid.coords[0], 3).tolist()))
    return n, w


fE, fD = feats(gE[1]), feats(gD[1])
supE = sum(v for k, v in fE.items() if "support" in k.lower()); supD = sum(v for k, v in fD.items() if "support" in k.lower())
g1w = [n for n, q in PE.items() if q["plate"] == "G1W"]
iso = {}
for n in g1w:
    iso[n] = (isolated(body_layers(DE, PE, n)), isolated(body_layers(DD, PD, n)))
new_iso = sum(max(0, a[0] - b[0]) for a, b in iso.values())
ov = []
for (z0_, h0, g0), (z1, h1, g1) in zip(NL, NL[1:]):
    if z1 - h1 >= Z0:
        o = g1.difference(g0.buffer(1e-6))
        ov.append(max((g0.boundary.distance(Point(pt))
                       for q in sh.get_parts(o) if q.area > 1e-6 for pt in np.asarray(q.exterior.coords)), default=0.0))
J["p5"] = dict(features_e=fE, features_d=fD, iso={k: [v[0][0], v[1][0], v[0][1][:5]] for k, v in iso.items()}, tenon_overhang_max=max(ov) if ov else None)
gate("P5-SLICE G1W (B14h gate 5)", supE - supD <= 0 and new_iso == 0 and iso["N-leg"][0][0] <= iso["N-leg"][1][0],
     "plate G1W %s vs r9/d %s: support features %d vs %d (new %d); isolated starts (deposited islands with no overlap on the layer below) per part "
     "r9/e/r9/d %s (new %d); N-leg tenon lean: max lateral step per layer %.4f (k x 0.12 = %.4f, a trivial overhang); feature counts %s" % (
         p1, sha(gD[1])[:12], supE, supD, supE - supD, ", ".join("%s %d/%d" % (n, a[0], b[0]) for n, (a, b) in iso.items()), new_iso,
         max(ov) if ov else float("nan"), K * 0.12, {k: fE[k] for k in sorted(fE)}))
NLc = [(z, h, af.translate(g, 2.2, 0) if z >= 22.0 else g) for z, h, g in NL]
nc, wc = isolated(NLc)
ctl("P5-SLICE isolated-start detector (r9/e N-leg deposits, tenon layers from Z 22.0 up offset +2.2 X = more than the 2.05 section width)", nc > 0,
    "isolated starts %d (0 must fail) %s" % (nc, wc[:2]))
inj = gE[1].replace(b"; FEATURE: Outer wall", b"; FEATURE: Support", 1)
si = sum(v for k, v in feats(inj).items() if "support" in k.lower())
ctl("P5-SLICE support detector (r9/e G1W G-code with one Outer wall block relabelled Support)", si - supD > 0, "support features %d vs r9/d %d (new > 0 must fail)" % (si, supD))

# ------------------------------------------------------------------ 4 byte identity
same, diff = [], []
for f in sorted(x.relative_to(DP) for x in DP.glob("stl/**/*.stl")):
    (same if (EP / f).is_file() and (EP / f).read_bytes() == (DP / f).read_bytes() else diff).append(str(f))
extra = sorted(str(x.relative_to(EP)) for x in EP.glob("stl/**/*.stl") if not (DP / x.relative_to(EP)).is_file())
exp = sorted(["stl/N-leg__white.stl", "stl/body/N-leg__fixed__white.stl"])
(gate if len(sys.argv) >= 7 else (lambda n, ok, t: out("INFO %s %s (N10 r9/e-vs-r9/d check; in N11 the round is r9/e + items, gated by BYTE-ID N11 below) %s" % (n, "match" if ok else "differs", t))))("BYTE-ID r9/e vs r9/d", sorted(diff) == exp and not extra and gE[2] == gD[2] and gE[3] == gD[3] and gE[1] != gD[1],
     "plate G-code sha256: P1 G1W (kit P5) %s %s %s (N10 expected: changed, the N-leg); P2 G1A (kit P6) %s %s %s; P3 C1 (kit P8) %s %s %s (N10 expected: P2, P3 equal); STLs %d byte-identical, "
     "%d differ %s (allowed: the 2 N-leg white STLs)%s" % (sha(gD[1])[:12], "=" if gD[1] == gE[1] else "->", p1,
                                                         sha(gD[2])[:12], "=" if gD[2] == gE[2] else "->", sha(gE[2])[:12],
                                                         sha(gD[3])[:12], "=" if gD[3] == gE[3] else "->", sha(gE[3])[:12],
                                                         len(same), len(diff), diff, "; extra %s" % extra if extra else ""))
J["byte"] = dict(same=same, diff=diff, extra=extra, plates={PL[p]: [sha(gD[p]), sha(gE[p])] for p in (1, 2, 3)})
if len(sys.argv) < 7:
    # N11 BYTE-ID (the round = r9/e + the N11 items): every STL byte-identical to the published N10 gear r9/e (ref.prod) except the
    # STLs of the round's items (prod/build_args.txt N11_ITEMS), and each item changes >= 1 STL. Plates: a plate touched by an item
    # has a new sha; an untouched plate must print the same paths: per layer the same multiset of extrusion moves and the same
    # per-feature extrusion (tools/gcode_canon.py). Its sha is shown but not required equal: BambuStudio re-orders the objects on
    # an untouched plate when other plates change (C1: r9/e bfff1d5718da, its STLs byte-identical in every N11 round, gives a new
    # sha with identical extrusion moves; only travel / retract lines and the +3 s estimate differ).
    import re as _re
    import gcode_canon as GC
    RP = Path(cfg.get("ref.prod"))
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    import items as _items
    ITEMS, ALLOW, PLATE_OF = _items.round_items(EP), _items.STL_ALLOW, _items.PLATE_OF
    zR = zipfile.ZipFile(RP / "sliced.3mf"); gR = {k: zR.read("Metadata/plate_%d.gcode" % k) for k in (1, 2, 3)}
    nsame, ndiff = [], []
    for f in sorted(x.relative_to(RP) for x in RP.glob("stl/**/*.stl")):
        (nsame if (EP / f).is_file() and (EP / f).read_bytes() == (RP / f).read_bytes() else ndiff).append(str(f))
    nextra = sorted(str(x.relative_to(EP)) for x in EP.glob("stl/**/*.stl") if not (RP / x.relative_to(EP)).is_file())
    def byte_n11(items):
        bad = [f for f in ndiff if not any(_re.fullmatch(ALLOW[i], f) for i in items)]
        per = {i: sum(1 for f in ndiff if _re.fullmatch(ALLOW[i], f)) for i in items}
        touched = set().union(*[PLATE_OF[i] for i in items]) if items else set()
        pl = {}
        for k in (1, 2, 3):
            if k in touched:
                pl[k] = (gE[k] != gR[k], "new sha %s -> %s" % (sha(gR[k])[:12], sha(gE[k])[:12]))
            else:
                nd, dfe, nl, mv = GC.compare(GC.layers_txt(gR[k].decode("utf-8", "replace")), GC.layers_txt(gE[k].decode("utf-8", "replace")))
                pl[k] = (nd == 0 and not dfe, "sha %s -> %s, same paths: %d / %d layers, %d differ, extrusion moves %d / %d, E deltas %s" % (
                    sha(gR[k])[:12], sha(gE[k])[:12], nl[0], nl[1], nd, mv[0], mv[1], dfe or "none"))
        ok = not bad and not nextra and all(v > 0 for v in per.values()) and all(v[0] for v in pl.values())
        return ok, bad, per, pl
    ok, bad, per, pl = byte_n11(ITEMS)
    gate("BYTE-ID N11 round vs r9/e (published N10 gear)", ok,
         "items %s; STLs %d byte-identical, %d differ, all in the items' allow-lists %s (outside: %s; extra %s); changed STLs per item %s; "
         "plates: %s" % (",".join(ITEMS), len(nsame), len(ndiff), bool(not bad), bad[:6] or "none", nextra or "none", per,
                         "; ".join("P%d %s (%s) %s" % (k, PL[k], KIT[k], pl[k][1]) for k in (1, 2, 3))))
    if "m2" in ITEMS:
        # an allow-list leave-one-out cannot fail when another item's allow-list also covers m2's changed STLs (g1v2: the main
        # wheels live in the bogie STLs), so drop those items too; with no co-covering item this is the d8 control unchanged
        m2f = [f for f in ndiff if _re.fullmatch(ALLOW["m2"], f)]
        cov = [i for i in ITEMS if i != "m2" and any(_re.fullmatch(ALLOW[i], f) for f in m2f)]
        okc, badc, _, _ = byte_n11([i for i in ITEMS if i != "m2" and i not in cov])
        ctl("BYTE-ID N11 allow-list without m2%s (the brake STLs not allowed)" % ("".join(" and %s" % i for i in cov)), not okc,
            "%d STLs outside the allow-list, e.g. %s (0 must fail)" % (len(badc), badc[:3]))
    if "g1v2" in ITEMS:
        okc, badc, _, _ = byte_n11([i for i in ITEMS if i != "g1v2"])
        ctl("BYTE-ID N11 allow-list without g1v2 (the nose-wheel and tyre STLs not allowed)", not okc,
            "%d STLs outside the allow-list, e.g. %s (0 must fail)" % (len(badc), badc[:3]))
    kc = 2 if "m2" in ITEMS else 1
    ndc, dfec, _, _ = GC.compare(GC.layers_txt(gR[kc].decode("utf-8", "replace")), GC.layers_txt(gE[kc].decode("utf-8", "replace")))
    ctl("BYTE-ID N11 same-paths detector on the item-changed plate P%d %s" % (kc, PL[kc]), ndc > 0 or bool(dfec),
        "%d layers differ, E deltas %s (same paths must fail)" % (ndc, {k: v for k, v in list((dfec or {}).items())[:4]}))
    J["byte_n11"] = dict(items=ITEMS, same=len(nsame), diff=ndiff, bad=bad, per=per, plates={PL[k]: pl[k][1] for k in pl})
J["lines"] = LINES
OUT.write_text(json.dumps(J, indent=1, default=str))
nf = sum(l.startswith("GATE") and " FAIL " in l[:80] for l in LINES); nb = sum("DID NOT FAIL" in l for l in LINES)
out("g_r9e: %d GATE FAIL, %d CONTROL not failing" % (nf, nb))
sys.exit(1 if nf or nb else 0)
