"""C27 gear mesh gates on the Boolean union of each unit (python with trimesh + manifold3d).
usage: python gear27_mesh.py OUT
G-R1: each of the 5 gear units is one shell, watertight (Boolean-union export, A2.5).
G-R2: CONNECTED net section (A2.3) at 0.10 steps normal to each registered load-path member:
      strut + piston (z-planes) >= 1.75 mm2, beam (x-planes) >= 1.10, axle root (y-planes) >= 1.20, nose block >= 1.75.
Controls (SR-1 synthetic, same mechanism and threshold): member thinned to the C25 piston (r .37 -> 0.430 mm2) and C25 beam
(0.80 square -> 0.640 mm2) sections, and a severed branch (0.20 gap -> 0, and 2 shells for G-R1).
C27 D-3 (2b) G-PU: each kit unit union equals the published proof unit (835e148 = run4 part STLs, unioned the same way):
      max nearest-vertex distance both ways and |symmetric-difference volume| <= 1e-4 (prints 0.000). Control: the run8
      (D-1(b) Ø2.20 collar) unions must fail. --proof=DIR (default OUT/../run4), --proof-ctl=DIR (default OUT/../run8).
Writes OUT/union/<unit>.stl and OUT/gear27_mesh.json (CAD union volumes for the G-R6 mass ratio)."""
import sys, json, hashlib, os
from pathlib import Path
from scipy.spatial import cKDTree
import numpy as np
import trimesh
import manifold3d as m3
from shapely.geometry import Point

out = Path(sys.argv[1])
geo = json.loads((out / "geometry.json").read_text())
GEAR = ["Gear_Nose", "Gear_L_Wing", "Gear_L_Body", "Gear_R_Wing", "Gear_R_Body"]
FLOOR = {"vertical": 1.75, "horizontal": 1.10, "transverse": 1.20}


def to_man(t):
    return m3.Manifold(m3.Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))


def to_tri(m):
    k = m.to_mesh()
    return trimesh.Trimesh(np.asarray(k.vert_properties)[:, :3], np.asarray(k.tri_verts), process=True)


def union(g, d=None, geo_=None):
    d, geo_ = d or out, geo_ or geo
    ms = [to_man(trimesh.load(d / "stl" / p["stl"], force="mesh")) for p in geo_["parts"][g]]
    return m3.Manifold.batch_boolean(ms, m3.OpType.Add)


RESIDUE_VOL, RESIDUE_OBB = 1e-6, .01   # C27 D-2 DEV-1: export deletes loose boolean residue (|vol| < 1e-6 mm3 and
                                       # oriented-bbox thinnest extent < 0.01) from the unit union, logged per unit.


def export_clean(m):
    ps = m.decompose()
    keep, gone = [], []
    for p in ps:
        v = np.asarray(p.to_mesh().vert_properties)[:, :3]
        obb = min(trimesh.points.PointCloud(v).bounding_box_oriented.primitive.extents) if len(v) >= 4 else 0.
        (gone if abs(p.volume()) < RESIDUE_VOL and obb < RESIDUE_OBB else keep).append(p)
    gone_log = [dict(volume=float(p.volume()), obb_min=float(min(trimesh.points.PointCloud(
        np.asarray(p.to_mesh().vert_properties)[:, :3]).bounding_box_oriented.primitive.extents))) for p in gone]
    return (m3.Manifold.batch_boolean(keep, m3.OpType.Add) if keep else m), gone_log


def g_r1(m):
    # C27 D-2 DEV-1: strict. Every manifold shell of the unit union counts (no volume filter).
    ps = m.decompose()
    t = to_tri(m)
    return dict(shells=len(ps), watertight=bool(t.is_watertight), volume=float(m.volume()),
                shell_volumes=[float(p.volume()) for p in ps])


PERM = {"z": [0, 1, 2], "x": [1, 2, 0], "y": [2, 0, 1]}         # even permutations: plane normal -> +z


def section(t, axis, h, p2):
    """Connected net section of mesh t on plane axis=h: area of the polygon containing (or nearest within .05) p2."""
    v = t.vertices[:, PERM[axis]]
    tt = trimesh.Trimesh(v, t.faces, process=False)
    s = tt.section(plane_origin=[0, 0, h], plane_normal=[0, 0, 1])
    if s is None:
        return 0.
    T = np.eye(4); T[2, 3] = -h
    pl, _ = s.to_2D(to_2D=T, check=False)
    best = 0.
    for poly in pl.polygons_full:
        if poly.contains(Point(p2)) or poly.distance(Point(p2)) <= .05:
            best = max(best, poly.area)
    return best


def members(g):
    """(feature, axis, [(h, point2d)]) per registered load-path member, 0.10 steps."""
    rows = []
    for f in geo["gear_features"]:
        if f["group"] != g or f.get("member") not in FLOOR:
            continue
        y0 = f["y0"]
        if f["member"] == "vertical":
            a = f["axis"][0]
            x = a[1]; z0, z1 = a[2], a[4]
            hs = np.arange(z0 + .05, z1 - .05 + 1e-9, .10)
            rows.append((f["feature"], "vertical", "z", [(h, (x, y0)) for h in hs]))
        elif f["member"] == "horizontal":
            a = f["axis"][0]
            zb = a[2]
            ax = sorted(r["c"][0] for r in geo["gear_features"] if r["group"] == g and r.get("member") == "transverse")
            lo, hi = min(ax) + .75, max(ax) - .75                       # between the axle bores
            hs = np.arange(lo, hi + 1e-9, .10)
            rows.append((f["feature"], "horizontal", "x", [(h, (y0, zb)) for h in hs]))   # x-plane coords (y, z)
        else:
            cx, cz = f["c"]
            ys = sorted(r[0] for r in f["rows"])
            hs = np.arange(ys[0], ys[-1] + 1e-9, .10) if ys[-1] - ys[0] >= .10 else np.array([ys[0], ys[-1]])
            rows.append((f["feature"], "transverse", "y", [(h, (cz, cx)) for h in hs]))   # y-plane coords (z, x)
    return rows


def g_r2(t, g):
    res = {}
    for feat, mem, axis, pts in members(g):
        vals = [(round(section(t, axis, h, p), 4), round(float(h), 3)) for h, p in pts]
        res[feat] = dict(member=mem, floor=FLOOR[mem], min=min(vals), n=len(vals))
    return res


def box(x0, x1, y0, y1, z0, z1):
    return m3.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def thin_vertical(m, f, r):
    """Thin the member to a round core of radius r over a 0.6 band at mid-height (everything else in the band removed)."""
    a = f["axis"][0]; x, y0 = a[1], f["y0"]; zm = (a[2] + a[4]) / 2
    band = box(x - 6, x + 6, y0 - 6, y0 + 6, zm - .3, zm + .3)
    core = m3.Manifold.cylinder(.6, r, r, 48).translate([x, y0, zm - .3])
    return m - (band - core), zm


def thin_beam(m, f, s):
    a = f["axis"][0]; x0, x1, zb, y0 = a[1], a[3], a[2], f["y0"]   # axis row [y, x0, z0, x1, z1]
    xm = (x0 + x1) / 2 - .45                                   # in the bore-to-bore span, beside the pivot
    band = box(xm - .15, xm + .15, y0 - 6, y0 + 6, -1, 20)
    core = box(xm - .15, xm + .15, y0 - s / 2, y0 + s / 2, zb - s / 2, zb + s / 2)
    return m - (band - core), xm


def sever_vertical(m, f):
    a = f["axis"][0]; x, y0 = a[1], f["y0"]; zm = (a[2] + a[4]) / 2
    return m - box(x - 8, x + 8, y0 - 8, y0 + 8, zm - .1, zm + .1), zm


rep, ctl = {}, {}
def inverted(t):
    # C28 D-1 G-R1v: internal inverted shells (enclosed cavities: face-connected components with negative volume)
    return [float(c.volume) for c in t.split(only_watertight=False) if c.volume < 0]


def reunion(m):
    # C28 D-1 G-R1v fix: manifold3d re-union of the positive (outer) shells only; enclosed cavities are filled solid.
    t = to_tri(m)
    pos = [c for c in t.split(only_watertight=False) if c.volume > 0]
    return m3.Manifold.batch_boolean([to_man(c) for c in pos], m3.OpType.Add) if len(pos) else m


R1V = os.environ.get("C28_R1V_FIX", "1") == "1"
r1v = {}
# C28 D-1 G-R1v on the SLICED part STLs (stl/<unit>_k_<colour>.stl, the files proof.py / slice.py feed Bambu): Blender's
# boolean leaves enclosed inverted cavity shells inside the white parts (run18 L/R_Wing -0.059, Nose -0.024, bodies -0.0075
# mm3). Bambu slices them as holes (run18: the 0.25 x 0.35 triangle void at the beam/piston junction, beam section 1.178).
# Fix (re-union precedent): delete the inverted shells, filling the cavity solid; the outer surface is byte-for-byte the same
# triangles. Gate: every gear part STL <= 0.001 mm3 inverted after the fix. Control: a 0.2 mm cube void in the L_Wing white
# part FAILS.
r1p = {}
if R1V:
    for g in GEAR:
        for p in geo["parts"][g]:
            fp = out / "stl" / p["stl"]
            t = trimesh.load(fp, force="mesh")
            cs = t.split(only_watertight=False)
            neg = [float(c.volume) for c in cs if c.volume < 0]
            if neg:
                trimesh.util.concatenate([c for c in cs if c.volume >= 0]).export(fp)
            after = inverted(trimesh.load(fp, force="mesh"))
            r1p[p["stl"]] = dict(before=[round(v, 4) for v in neg], after=[round(v, 6) for v in after])
            if -sum(after) > .001:
                raise ValueError(f"G-R1v part {p['stl']}: inverted shells {after}")
    _pw = out / "stl" / geo["parts"]["Gear_L_Wing"][0]["stl"]
    _cv = to_man(trimesh.load(_pw, force="mesh"))
    _fs = next(f for f in geo["gear_features"] if f["group"] == "Gear_L_Wing" and f["feature"] == "Strut")
    _a = _fs["axis"][0]
    inv_p = inverted(to_tri(_cv - m3.Manifold.cube([.2, .2, .2], True).translate([(_a[1] + _a[3]) / 2, _fs["y0"], (_a[2] + _a[4]) / 2])))
    print("G-R1v sliced part STLs (<=0.001 mm3 inverted): " + "; ".join(f"{k} {sum(v['before']):.4f} -> {-sum(v['after']):.6f}"
                                                                         for k, v in r1p.items() if v["before"]) +
          f"; all {len(r1p)} parts clean; control 0.2 mm cube void in {_pw.name} -> {-sum(inv_p):.4f} -> "
          f"{'fails' if -sum(inv_p) > .001 else 'PASSES'}")
    if not -sum(inv_p) > .001:
        raise ValueError("G-R1v part control passes")
    print("NEGATIVE CONTROL OK: G-R1v part cube void fails")
(out / "union").mkdir(exist_ok=True)
for g in GEAR:
    m, gone = export_clean(union(g))
    inv0 = inverted(to_tri(m))
    if R1V:
        m = reunion(m)
    to_tri(m).export(out / "union" / f"{g}.stl")
    inv1 = inverted(trimesh.load(out / "union" / f"{g}.stl", force="mesh"))
    r1v[g] = dict(before=[round(v, 4) for v in inv0], after=[round(v, 6) for v in inv1])
    if -sum(inv1) > .001:
        raise ValueError(f"G-R1v {g}: internal inverted shells {inv1} (> 0.001 mm3)")
    m = to_man(trimesh.load(out / "union" / f"{g}.stl", force="mesh"))   # G-R1 strict on the exported union STL
    r1 = g_r1(m)
    r1["export_removed"] = gone
    t = to_tri(m)
    r2 = g_r2(t, g)
    rep[g] = dict(G_R1=r1, G_R2=r2)
    bad = {k: v["min"] for k, v in r2.items() if v["min"][0] < v["floor"]}
    print(f"G-R1 {g}: shells {r1['shells']}, watertight {r1['watertight']}, union volume {r1['volume']:.4f} mm3; export removed {len(gone)} residue shells"
          + (f" {[(round(q['volume'], 10), round(q['obb_min'], 7)) for q in gone]}" if gone else "")
          + (f" (shell volumes {[round(v, 9) for v in r1['shell_volumes']]})" if r1["shells"] != 1 else ""))
    print(f"G-R2 {g}: " + ", ".join(f"{k} min {v['min'][0]:.3f} at {v['min'][1]} (>={v['floor']}, {v['n']} cuts)" for k, v in r2.items()))
    if r1["shells"] != 1 or not r1["watertight"]:
        raise ValueError(f"G-R1 {g}: {r1}")
    if bad:
        raise ValueError(f"G-R2 {g}: below floor {bad}")
# G-R1v control: a 0.2 mm cube void injected inside the L_Wing strut (exported union, no re-union) must FAIL.
fsw = next(f for f in geo["gear_features"] if f["group"] == "Gear_L_Wing" and f["feature"] == "Strut")
_ax = fsw["axis"][0]
_c = [(_ax[1] + _ax[3]) / 2, fsw["y0"], (_ax[2] + _ax[4]) / 2]
mv = to_man(trimesh.load(out / "union" / "Gear_L_Wing.stl", force="mesh")) - m3.Manifold.cube([.2, .2, .2], True).translate(_c)
inv_c = inverted(to_tri(mv))
print(f"G-R1v internal inverted shells after re-union (<=0.001 mm3 per unit): " +
      "; ".join(f"{g[5:]} {-sum(v['after']):.6f} (export before re-union {-sum(v['before']):.4f})" for g, v in r1v.items()) +
      f"; control 0.2 mm cube void in the L_Wing strut -> {-sum(inv_c):.4f} -> {'fails' if -sum(inv_c) > .001 else 'PASSES'}")
if not -sum(inv_c) > .001:
    raise ValueError(f"G-R1v control passes: {inv_c}")
print("NEGATIVE CONTROL OK: G-R1v (0.2 mm cube void) fails")
rep["G-R1v"] = dict(units=r1v, control=inv_c, parts=r1p)
# Controls on Gear_L_Wing (mains) and Gear_Nose.
fw = {f["feature"]: f for f in geo["gear_features"] if f["group"] == "Gear_L_Wing"}
fn = {f["feature"]: f for f in geo["gear_features"] if f["group"] == "Gear_Nose"}
mw, mn = union("Gear_L_Wing"), union("Gear_Nose")
c_p, zp = thin_vertical(mw, fw["Strut"], .37)
v_p = section(to_tri(c_p), "z", zp, (fw["Strut"]["axis"][0][1], fw["Strut"]["y0"]))
c_n, zn = thin_vertical(mn, fn["Strut"], .37)
v_n = section(to_tri(c_n), "z", zn, (fn["Strut"]["axis"][0][1], 0.))
c_b, xb = thin_beam(mw, fw["Beam"], .80)
v_b = section(to_tri(c_b), "x", xb, (fw["Beam"]["y0"], fw["Beam"]["axis"][0][2]))
c_s, zs = sever_vertical(mw, fw["Strut"])
v_s = section(to_tri(c_s), "z", zs, (fw["Strut"]["axis"][0][1], fw["Strut"]["y0"]))
r1_s = g_r1(c_s)
# Null-shell control: a detached 0.2 mm cube (0.008 mm3, below one bead) beside the L_Wing unit must count.
bb = mw.bounding_box()
r1_t = g_r1(export_clean(m3.Manifold.batch_boolean([mw, m3.Manifold.cube([.2, .2, .2]).translate([bb[3] + 1., bb[1], 0.])], m3.OpType.Add))[0])
# Residue-threshold control: a detached 0.02 mm cube (8e-6 mm3, 8x the residue volume) survives the export clean.
r1_u = g_r1(export_clean(m3.Manifold.batch_boolean([mw, m3.Manifold.cube([.02, .02, .02]).translate([bb[3] + 1., bb[1], 0.])], m3.OpType.Add))[0])
ctl = dict(c25_piston_main=v_p, c25_piston_nose=v_n, c25_beam=v_b, severed=v_s, severed_shells=r1_s["shells"], tiny_body_shells=r1_t["shells"], residue_ctl_shells=r1_u["shells"])
print(f"G-R2 controls (SR-1 synthetic): C25 piston r.37 -> Wing {v_p:.3f} / Nose {v_n:.3f} (<1.75); C25 beam 0.80 sq -> "
      f"{v_b:.3f} (<1.10); severed strut 0.20 gap -> {v_s:.3f}; G-R1 control severed unit -> {r1_s['shells']} shells (C25 2 objects); "
      f"detached 0.2 mm cube -> {r1_t['shells']} shells; detached 0.02 mm cube after export clean -> {r1_u['shells']} shells")
if not (v_p < 1.75 and v_n < 1.75 and v_b < 1.10 and v_s == 0 and r1_s["shells"] >= 2 and r1_t["shells"] >= 2 and r1_u["shells"] >= 2):
    raise ValueError(f"G-R1/G-R2 control passes: {ctl}")
print("NEGATIVE CONTROL OK: G-R1 (severed unit 2 shells, detached 0.2 / 0.02 mm cubes 2 shells after export clean) and G-R2 (C25 piston, C25 beam, severed branch) controls fail")

# ---- C27 D-3 (2b) G-PU: kit union == published proof union ----
arg = lambda k, dflt: Path(next((a.split("=", 1)[1] for a in sys.argv[2:] if a.startswith(k + "=")), dflt))
PROOF, PCTL = arg("--proof", out.parent / "run4"), arg("--proof-ctl", out.parent / "run8")
# C27 D-5: proof v2 is sliced from THIS build (proof.py OUT), so the kit gear and the proof gear are one union; the
# superseded v1 (run4, 835e148) is the control and must differ.
V2 = "--proof-v2" in sys.argv[2:]
if V2:
    PROOF, PCTL = out, arg("--proof-ctl", out.parent / "run4")
PROOF_SHA = {   # published proof union STL SHA-256 prefixes (835e148, build log run4)
            "Gear_Nose": "e18b1614", "Gear_L_Wing": "ca82e3c9", "Gear_L_Body": "0d402e6f", "Gear_R_Wing": "39e03911",
             "Gear_R_Body": "bcb6f7bc"}       # first STL of each proof unit as published (build log run4/run6)


def pu(a, b):
    """Surface identity: max point-to-surface distance both ways (every vertex + 20k area samples) and the
    symmetric-difference volume. Tessellation may differ (the 2c tyre split adds vertices on the same surface)."""
    ta, tb = to_tri(a), to_tri(b)

    def d(p, q):
        pts = np.vstack([p.vertices, trimesh.sample.sample_surface(p, 20000)[0]])
        return float(np.abs(trimesh.proximity.signed_distance(q, pts)).max())
    sd = (a - b).volume() + (b - a).volume()
    return dict(vertex_diff=max(d(ta, tb), d(tb, ta)), symdiff_volume=float(sd), volume_kit=float(a.volume()),
                volume_proof=float(b.volume()))


gp = json.loads((PROOF / "geometry.json").read_text())
gc = json.loads((PCTL / "geometry.json").read_text())
gpu, gpu_ctl, psha = {}, {}, {}
for g in GEAR:
    psha[g] = hashlib.sha256((PROOF / "union" / f"{g}.stl").read_bytes()).hexdigest()
    ref = to_man(trimesh.load(PROOF / "union" / f"{g}.stl", force="mesh"))      # the published proof union STL
    gpu[g] = pu(to_man(trimesh.load(out / "union" / f"{g}.stl", force="mesh")), ref)
    gpu_ctl[g] = pu(to_man(trimesh.load(PCTL / "union" / f"{g}.stl", force="mesh")), ref)
ok = lambda r: r["vertex_diff"] <= 1e-4 and abs(r["symdiff_volume"]) <= 1e-4
print(f"G-PU kit union vs published proof union ({PROOF.name}; union SHA " +
      ", ".join(f"{g[5:]} {psha[g][:8]} {'(proof v2 = this build)' if V2 else ('=' if psha[g].startswith(PROOF_SHA[g]) else '!=') + ' published'}" for g in GEAR) + "): " +
      "; ".join(f"{g[5:]} vertex diff {r['vertex_diff']:.3f} symdiff vol {r['symdiff_volume']:.3f}" for g, r in gpu.items()) +
      f" (<=0.000); control {PCTL.name} collar unions -> " +
      "; ".join(f"{g[5:]} {r['vertex_diff']:.3f} / {r['symdiff_volume']:.3f}" for g, r in gpu_ctl.items()))
if not all(ok(r) for r in gpu.values()) or not (V2 or all(psha[g].startswith(PROOF_SHA[g]) for g in GEAR)):
    raise ValueError(f"G-PU kit gear differs from the published proof: {gpu}")
if any(ok(r) for g, r in gpu_ctl.items() if V2 or g != "Gear_Nose"):
    raise ValueError(f"G-PU control passes: {gpu_ctl}")
print(f"NEGATIVE CONTROL OK: G-PU {PCTL.name} {'superseded proof v1' if V2 else 'collar'} unions differ from the proof (fail)")
ctl["G-PU"] = gpu_ctl
(out / "gear27_mesh.json").write_text(json.dumps(dict(units=rep, controls=ctl, G_PU=gpu), indent=1) + "\n")
