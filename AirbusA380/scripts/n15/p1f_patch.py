#!/usr/bin/env python3
"""N15 P1F patch (N15-lead-final.md F5 receiver, F8 mouths) on the **N12** P1F slicer input (n10/air/a2/b15/f139c/fore.3mf,
the kit-n12 P1F). Body frame: X aft, Y stbd, Z up (mm 1:200); bed = body @ RB + OFF (f139c a0-spec); 3MF local = bed - C.

nose_receiver() (F5 option 2; option 1 is probed first and recorded, see probe_option1()):
  (1) fill the N12 raked socket solid: box X 25.90-29.45, |Y| <= 1.70, Z 19.88-24.60 (white; the old cavity is the only void there);
  (2) receiver: the N15 tenon section (2.050 x 2.800 with its 0.60 key chamfer at -X -Y) grown 0.100 per side with mitred corners
      = 2.250 x 3.000 opening, axis vertical (0 deg) at X 24.85 Y 0, from Z 19.80 to the flat roof Z 24.36 (tenon top 24.10, roof gap
      0.26 >= 0.25); no crush ribs;
  (3) shoulder pocket below the bay roof: shoulder footprint (X 23.425-26.275, |Y| <= 1.80) + 0.20 per side, Z 16.00-19.88 (the N12
      inverted-V bay roof is cut only there; the swept leg, yoke and doors hit the N12 white only inside X 23.825-26.275, |Y| 1.8,
      Z >= 16.86);
  (4) settings parts: Blocker-N and NSOCK-solid-collar retargeted to the new receiver; Blocker-NBAY unchanged.
Locality: every N12 triangle outside the nose box X 21.5-30.5, |Y| <= 4.6, Z 12.0-28.6 (and the F8 masks) is kept verbatim (splice v3).
usage: p1f_patch.py OUTDIR [--no-fill] [--no-write3mf] [--mouths OPTION]
"""
import sys, re, json, zipfile, hashlib, numpy as np, trimesh, manifold3d as M, shapely
from shapely.geometry import Polygon, box
from shapely.geometry.polygon import orient
from shapely import wkt
from pathlib import Path
from collections import Counter

RR = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
SRC = RR / "n10/air/a2/b15/f139c"
A = sys.argv
OUT = Path(A[1]); OUT.mkdir(parents=True, exist_ok=True)
NOFILL = "--no-fill" in A
RUNG = Path(A[A.index("--gear") + 1]) if "--gear" in A else RR / "n15/build/run2"
spec = json.load(open(SRC / "a0-spec.json"))["place"]["fore"]
RB = np.array(spec["bed_rot_body_to_bed"]); OFF = np.array(spec["bed_offset"])
C = np.array(json.load(open(RR / "n13/air/p1f/run1/pocket-info.json"))["C"])   # same placement for f139c (kit fore-body-1 maps 1:1)
NU = json.load(open(RUNG / "build.json"))["units"]["N"]
AXX, AXY = float(NU["axle"][0]), 0.0
TEN = wkt.loads(NU["tenon_poly"]); TEN_TOP = float(NU["ten_top"]); LAND = float(NU["land"]); SHO = NU["shoulder"]
AIR = 0.100; ROOF_GAP = 0.26
REC = dict(air=AIR, roof=round(TEN_TOP + ROOF_GAP, 4), z0=19.80)
ROOFZ = 19.88
POCKET = dict(x=(SHO[0] - 0.20, SHO[2] + 0.20), y=(SHO[1] - 0.20, SHO[3] + 0.20), z=(16.00, ROOFZ))
FILL = dict(x=(25.90, 29.45), y=(-1.70, 1.70), z=(ROOFZ, 24.60))
NOSEBOX = dict(x=(21.5, 30.5), y=(-4.6, 4.6), z=(12.0, 28.6))
LINES = []
def emit(s): LINES.append(s); print(s, flush=True)
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def body_to_local(p): return np.asarray(p) @ RB + OFF - C
def local_to_body(q): return (np.asarray(q) + C - OFF) @ RB.T
MT = np.c_[RB.T, OFF - C]          # body -> local (manifold transform)
MTI = np.c_[RB, (C - OFF) @ RB.T]  # local -> body


def in_box(P):
    P = np.atleast_2d(P); b = NOSEBOX
    return (P[:, 0] >= b["x"][0]) & (P[:, 0] <= b["x"][1]) & (P[:, 1] >= b["y"][0]) & (P[:, 1] <= b["y"][1]) & (P[:, 2] >= b["z"][0]) & (P[:, 2] <= b["z"][1])


def prism(poly, z0, z1):
    poly = orient(poly.buffer(0), 1.0)
    return M.Manifold.extrude(M.CrossSection([list(map(tuple, np.asarray(poly.exterior.coords)[:-1]))]), z1 - z0).translate([0, 0, z0])


def bx(x, y, z): return M.Manifold.cube([x[1] - x[0], y[1] - y[0], z[1] - z[0]]).translate([x[0], y[0], z[0]])


def rec_section(air=AIR, key180=False):
    t = TEN
    if key180:
        from shapely import affinity
        t = affinity.rotate(TEN, 180, origin=(AXX, AXY))
    return t.buffer(air, join_style=2, mitre_limit=10)


def nose_receiver(no_fill=False):
    """returns (cut solid, fill solid) in the body frame"""
    rs = rec_section()
    v = prism(rs, REC["z0"], REC["roof"])
    pk = bx(POCKET["x"], POCKET["y"], POCKET["z"])
    fill = None if no_fill else bx(FILL["x"], FILL["y"], FILL["z"])
    return v + pk, fill, v, pk


def cs_shapely(cs):
    g = Polygon()
    for comp in cs.decompose():
        q = Polygon()
        for r_ in comp.to_polygons(): q = q.symmetric_difference(Polygon(r_).buffer(0))
        g = g.union(q)
    return g


def splice(v, f, rt, nb, name, vt):
    """verbatim splice v3 (N14 n14_p1f_nose.py): N12 triangles stay verbatim except whole connected change patches touching the box"""
    txt = vt
    otri = txt[f]
    o2t = {tuple(q): t for q, t in zip(np.asarray(v, np.float64).tolist(), txt)}
    rtx = np.array([o2t.get(tuple(q)) or "%r %r %r" % tuple(q) for q in rt.reshape(-1, 3).tolist()]).reshape(-1, 3)
    def key(t): return ["|".join(sorted(r)) for r in t]
    ok_, rk_ = key(otri), key(rtx); so, sr = set(ok_), set(rk_)
    rem = np.array([k not in sr for k in ok_]); add = np.array([k not in so for k in rk_])
    ri, ai = np.nonzero(rem)[0], np.nonzero(add)[0]
    T = np.concatenate([otri[ri], rtx[ai]]); par = {}
    def fd(x):
        while par.setdefault(x, x) != x: par[x] = par[par[x]]; x = par[x]
        return x
    for a_, b_, d_ in T: ra = fd(a_); par[fd(b_)] = ra; par[fd(d_)] = ra
    root = np.array([fd(t[0]) for t in T]) if len(T) else np.array([])
    uv = np.unique(T.reshape(-1)) if len(T) else np.array([])
    P = local_to_body(np.array([[float(x) for x in c.split()] for c in uv])) if len(uv) else np.zeros((0, 3))
    near = in_box(P)
    acc = {fd(t) for t, n_ in zip(uv, near) if n_}
    keep = np.array([r_ in acc for r_ in root], bool)
    rem_in = np.zeros(len(otri), bool); add_in = np.zeros(len(rtx), bool)
    rem_in[ri] = keep[:len(ri)]; add_in[ai] = keep[len(ri):]
    nout = int(sum(1 for t, n_ in zip(uv, near) if fd(t) in acc and not n_))
    emit("part %s splice: N12 %d tris; boolean changed %d removed / %d added; in-box patches %d removed / %d added; far changes reverted %d / %d; accepted vertices outside the box %d"
         % (name, len(otri), rem.sum(), add.sum(), rem_in.sum(), add_in.sum(), rem.sum() - rem_in.sum(), add.sum() - add_in.sum(), nout))
    fin = np.concatenate([otri[~rem_in], rtx[add_in]])
    def odd(t):
        c = Counter()
        for a, b, d in t:
            for e in ((a, b), (b, d), (d, a)): c[e] += 1; c[(e[1], e[0])] -= 1
        return sum(1 for k, n in c.items() if n != 0)
    o0, o1 = odd(otri), odd(fin)
    uv, inv = np.unique(fin.reshape(-1), return_inverse=True)
    P = np.array([[float(x) for x in c.split()] for c in uv])
    ms = M.Manifold(M.Mesh64(vert_properties=P, tri_verts=inv.reshape(-1, 3).astype(np.uint64)))
    st = ms.status(); dv = abs(ms.volume() - nb.volume()) if st == M.Error.NoError else float("nan")
    uv0, inv0 = np.unique(otri.reshape(-1), return_inverse=True)
    m0 = M.Manifold(M.Mesh64(vert_properties=np.array([[float(x) for x in c.split()] for c in uv0]), tri_verts=inv0.reshape(-1, 3).astype(np.uint64)))
    nvol0 = sum(1 for c in m0.decompose() if abs(c.volume()) > 1e-6); nvol1 = sum(1 for c in ms.decompose() if abs(c.volume()) > 1e-6) if st == M.Error.NoError else -1
    emit("part %s splice proof: unpaired directed edges N12 %d -> %d; manifold %s; |vol - boolean| %.2e; bodies |vol|>1e-6 N12 %d -> %d" % (name, o0, o1, st, dv, nvol0, nvol1))
    assert o1 == o0 and st == M.Error.NoError and dv < 1e-6 and nvol1 == nvol0 and nout == 0, "splice not closed / not local"
    return fin


def mesh_xml(tri, local=False):
    if tri.dtype.kind == "U":
        uv, inv = np.unique(tri.reshape(-1), return_inverse=True); f = inv.reshape(-1, 3)
        vs = "".join('     <vertex x="%s" y="%s" z="%s"/>\n' % tuple(q.split()) for q in uv)
        fs = "".join('     <triangle v1="%d" v2="%d" v3="%d"/>\n' % tuple(q) for q in f)
        return "    <vertices>\n%s    </vertices>\n    <triangles>\n%s    </triangles>\n" % (vs, fs), len(f)
    loc = tri.reshape(-1, 3) if local else body_to_local(tri.reshape(-1, 3))
    v, inv = np.unique(loc.round(6), axis=0, return_inverse=True)
    f = inv.reshape(-1, 3); f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    vs = "".join('     <vertex x="%.6f" y="%.6f" z="%.6f"/>\n' % tuple(q) for q in v)
    fs = "".join('     <triangle v1="%d" v2="%d" v3="%d"/>\n' % tuple(q) for q in f)
    return "    <vertices>\n%s    </vertices>\n    <triangles>\n%s    </triangles>\n" % (vs, fs), len(f)


def tri_of(m):
    mm = m.to_mesh64(); return np.asarray(mm.vert_properties)[:, :3][np.asarray(mm.tri_verts)]


def man_of(v, f): return M.Manifold(M.Mesh64(vert_properties=np.asarray(v, np.float64), tri_verts=np.asarray(f, np.uint64)))


def save_stl(m, p):
    t = tri_of(m); trimesh.Trimesh(t.reshape(-1, 3), np.arange(len(t) * 3).reshape(-1, 3)).export(p)


zin = zipfile.ZipFile(SRC / "fore.3mf")
OBJ = zin.read("3D/Objects/object_1.model").decode()
blocks = {int(m.group(1)): (m.start(), m.end()) for m in re.finditer(r'  <object id="(\d+)"[^>]*>.*?</object>\n', OBJ, re.S)}
VRE = re.compile(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"/>')
TRE = re.compile(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"/>')
CFG = zin.read("Metadata/model_settings.config").decode()
PNAME = {int(a): b for a, b in re.findall(r'<part id="(\d+)" subtype="\w+">\s*<metadata key="name" value="([^"]*)"', CFG)}
PID = {v: k for k, v in PNAME.items()}


def mesh_of(oid):
    s, e = blocks[oid]; b = OBJ[s:e]
    vs = VRE.findall(b)
    return np.array(vs, np.float64), np.array(TRE.findall(b), np.int64), np.array([" ".join(q) for q in vs])


def probe_option1(W0b):
    """F5 option 1: keep the P1F nose untouched and use the N12 raked socket with a hidden raked key. Reads the actual N12 socket
    void (sections of the white inside the old socket footprint) and the jog to the straight exposed leg at the bay roof."""
    cen = []
    for z in np.arange(19.95, 24.35, 0.25):
        S = cs_shapely(W0b.slice(float(z))).intersection(box(25.0, -2.5, 30.0, 2.5))
        H = box(25.0, -2.5, 30.0, 2.5).difference(S)
        hs = [h for h in getattr(H, "geoms", [H]) if h.area > 1.0 and h.bounds[1] > -2.4 and h.bounds[3] < 2.4]
        if not hs: continue
        h = max(hs, key=lambda g: g.area); b = h.bounds
        cen.append((float(z), (b[0] + b[2]) / 2, (b[1] + b[3]) / 2, b[2] - b[0], b[3] - b[1]))
    cen = np.array(cen)
    k = np.polyfit(cen[:, 0], cen[:, 1], 1); rake = np.degrees(np.arctan(k[0]))
    xm = np.polyval(k, ROOFZ); w, d = np.median(cen[:, 3]), np.median(cen[:, 4])
    tw, td = TEN.bounds[2] - TEN.bounds[0], TEN.bounds[3] - TEN.bounds[1]
    side = min((w * np.cos(np.radians(rake)) - tw) / 2, (d - td) / 2)
    jog = xm - AXX
    ok = side >= 0.100 and abs(jog) <= 0.05
    emit("PROBE F5 option 1 (P1F nose untouched, hidden raked key): N12 socket void sections Z %.2f-%.2f: axis rake %.2f deg, mouth centre X %.3f at the bay roof Z %.2f, section %.3f x %.3f (horizontal; normal %.3f x %.3f); key 2.050 x 2.800 -> %.3f per side at the mouth (>= 0.100); straight exposed leg axis X %.3f -> jog %.3f at the roof (visible step; <= 0.05 required) -> %s"
         % (cen[0, 0], cen[-1, 0], rake, xm, ROOFZ, w, d, w * np.cos(np.radians(rake)), d, side, AXX, jog, "PASS (option 1)" if ok else "FAIL -> option 2"))
    return dict(rake=rake, mouth_x=xm, w=w, d=d, side=side, jog=jog, ok=bool(ok))


emit("INPUT %s sha256 %s; parts %s; N unit from %s (tenon %s, top %.3f, land %.3f)" % (SRC / "fore.3mf", sha(SRC / "fore.3mf"), PNAME, RUNG, np.round(TEN.bounds, 3).tolist(), TEN_TOP, LAND))
v1_, f1_, vt1_ = mesh_of(1)
W0 = man_of(v1_, f1_); W0b = W0.transform(MTI) ^ bx((15, 35), (-10, 10), (5, 35))
P1 = probe_option1(W0b)
INFO = dict(src=str(SRC / "fore.3mf"), src_sha256=sha(SRC / "fore.3mf"), C=C.tolist(), rec=REC, pocket=POCKET, fill=FILL, nosebox=NOSEBOX, no_fill=NOFILL,
            tenon_poly=NU["tenon_poly"], ten_top=TEN_TOP, land=LAND, shoulder=SHO, air=AIR, roofz=ROOFZ, probe1=P1, gear=str(RUNG))
CUT, FILLM, VOID, PK = nose_receiver(NOFILL)
rs = rec_section(); rb = rs.bounds
emit("RECEIVER (option 2) opening %.3f x %.3f (tenon %.3f x %.3f + %.3f per side, key chamfer kept), axis 0 deg at X %.3f, Z %.2f-%.3f (roof gap %.3f); pocket %s; fill %s (%s)"
     % (rb[2] - rb[0], rb[3] - rb[1], TEN.bounds[2] - TEN.bounds[0], TEN.bounds[3] - TEN.bounds[1], AIR, AXX, REC["z0"], REC["roof"], REC["roof"] - TEN_TOP, POCKET, FILL, "OFF (control)" if NOFILL else "on"))
cb = np.array(CUT.bounding_box()); fb = np.array(FILLM.bounding_box()) if FILLM is not None else cb
assert in_box(cb.reshape(2, 3)).all() and in_box(fb.reshape(2, 3)).all(), "STOP: change outside the nose box"
new_parts = {}
for oid, name in ((1, "white"), (2, "charcoal"), (3, "alloy")):
    v, f, vt = mesh_of(oid)
    mb = man_of(v, f)
    hit = (mb ^ CUT.transform(MT)).volume()
    if oid != 1:
        fo = 0.0 if FILLM is None else (mb ^ FILLM.transform(MT)).volume()
        emit("part %s: cut overlap %.6f, fill overlap %.6f (unchanged)" % (name, hit, fo)); assert fo < 1e-9 and hit < 1e-9
        continue
    nb = (mb + FILLM.transform(MT) if FILLM is not None else mb) - CUT.transform(MT)
    new_parts[oid] = splice(v, f, tri_of(nb), nb, name, vt)
    add = 0.0 if FILLM is None else (FILLM.transform(MT) - mb).volume()
    INFO.setdefault("parts", {})[name] = dict(vol_before=mb.volume(), vol_after=nb.volume(), fill_added=add, genus_before=mb.genus(), genus_after=nb.genus())
    emit("part %s: vol %.4f -> %.4f (fill +%.4f, cut %.4f), genus %d -> %d" % (name, mb.volume(), nb.volume(), add, ((mb + FILLM.transform(MT) if FILLM is not None else mb) - nb).volume(), mb.genus(), nb.genus()))

# ---------- settings parts (body frame, written in 3MF local) ----------
SET = {}
vb_ = np.array(VOID.bounding_box())
SET[PID["Blocker-N"]] = bx((vb_[0] - 0.2, vb_[3] + 0.2), (vb_[1] - 0.2, vb_[4] + 0.2), (ROOFZ - 0.2, vb_[5] + 0.2))
SET[PID["NSOCK-solid-collar"]] = prism(rs.buffer(1.0, join_style=2, mitre_limit=10), 19.77, REC["roof"] + 1.0)
for k, m in SET.items():
    emit("SETTINGS part %d %s -> bbox %s vol %.3f" % (k, PNAME[k], np.round(m.bounding_box(), 3).tolist(), m.volume()))
    assert in_box(np.array(m.bounding_box()).reshape(2, 3)).all()
INFO["settings"] = {PNAME[k]: np.round(m.bounding_box(), 4).tolist() for k, m in SET.items()}

rep = dict(new_parts); rep.update({k: tri_of(m.transform(MT)) for k, m in SET.items()})
out_obj, last, nfaces = [], 0, {}
for oid in sorted(blocks):
    s, e = blocks[oid]
    if oid not in rep: continue
    b = OBJ[s:e]; ms = b.index("    <vertices>\n"); me = b.index("    </triangles>\n") + len("    </triangles>\n")
    xml, nf = mesh_xml(rep[oid], local=True); nfaces[oid] = nf
    out_obj += [OBJ[last:s], b[:ms], xml, b[me:]]; last = e
out_obj.append(OBJ[last:]); NEWOBJ = "".join(out_obj)
cfg = CFG
for oid, nf in nfaces.items():
    cfg = re.sub(r'(<part id="%d" subtype="[^"]+">.*?<mesh_stat face_count=")\d+' % oid, lambda m: m.group(1) + str(nf), cfg, count=1, flags=re.S)
INFO["nfaces"] = nfaces
save_stl(VOID, OUT / "void-receiver.stl"); save_stl(PK, OUT / "void-pocket.stl")
if FILLM is not None: save_stl(FILLM, OUT / "fill.stl")
if "--no-write3mf" not in A:
    with zipfile.ZipFile(OUT / "fore.3mf", "w", zipfile.ZIP_DEFLATED) as zo:
        for it in zin.infolist():
            data = NEWOBJ.encode() if it.filename == "3D/Objects/object_1.model" else (cfg.encode() if it.filename == "Metadata/model_settings.config" else zin.read(it.filename))
            zo.writestr(it.filename, data)
    INFO["fore3mf_sha256"] = sha(OUT / "fore.3mf")
json.dump(INFO, open(OUT / "nose-info.json", "w"), indent=1, default=float)
(OUT / "build.log").write_text("\n".join(LINES) + "\n")
print("WROTE", OUT)
