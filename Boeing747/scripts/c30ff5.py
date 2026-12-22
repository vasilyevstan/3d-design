"""C30 FINAL-F FF5 d: tyre-only gear stance print-aid gates on the DEPOSITED G-code (kit P5 or PJ-G).

usage: c30ff5.py PROJECT PLATE WORK OUT_JSON [--fp-from DIR] [--inject-tyre] [--white-tool N] [--expect-fail]
  WORK      the slice work folder holding <obj>-aid_enf.stl (bed frame) and the object STLs (<obj>.stl or <obj>-1.stl / -4.stl)
  --fp-from take the floor footprints from another work folder (no-aid control slice: same placement, no aid STLs written)
Gates (per gear object truck_* / nose_*; legs and combs excluded):
  FF5-1  no model island at the first course: first-course model road area inside the floor column footprint = 0 mm2, and on a
         multi-colour plate 0 mm2 of WHITE (tool N) first-course model roads anywhere in the object (the tyres are black).
  FF5-2  every floor has slicer support: the top support course under the floor covers >= 30 % of the footprint (nominal top interface
         coverage 0.42 / (0.42 + 0.50 spacing) = 0.46).
  FF5-3  the first white course over each floor is backed (c30paths width-true predicate, bite >= 0.03; support within h + 0.21 below
         backs): no floating run, worst run <= 4.0 (the ruled G5-gear criterion); the backed arclength share is INFO.
  FF5-4  support only under the five floors: every connected support island of every course overlaps the footprint of a floor
         (projected through the support column), and no support island lies under any other object (legs, combs).
  FF5-5  support contact 0 mm2 on tyres, cheeks, slot, eye, pins and legs: support capsules at course z intersected with the protected
         section at z + 0.06 and z + 0.18 (the next 0.12 course). Protected = the tyres rebuilt from c30geo at the bed offset, plus the
         object section minus the floor zone (mains: the footprint widened 0.25 in u for the 45 deg keel flanks; nose: the footprint plus
         the axle-bottom strip |u| <= 0.60 up to the tyre inner faces, the axle bottom being flush with the floor); tol 0.01 mm2.
  FF5-6  not bonded: (first model course bottom over the floor) - (top support course) >= one 0.12 course (- 0.005).
Exit 1 on a failed gate unless --expect-fail (then exit 1 when NO gate fails: the control did not fail).
"""
import json
import sys
from pathlib import Path

import numpy as np
import shapely as sh
import trimesh
from shapely.geometry import LineString, MultiPoint

sys.path.insert(0, str(Path(__file__).parent))
import c30paths as P  # noqa: E402
import c30geo as G  # noqa: E402
from shapely.geometry import box as sbox

args = [a for a in sys.argv[1:] if not a.startswith("--")]
flags = sys.argv[1:]
PROJ, PLATE, WORK, OUTJ = Path(args[0]), int(args[1]), Path(args[2]), Path(args[3])
FP = Path(flags[flags.index("--fp-from") + 1]) if "--fp-from" in flags else WORK
INJECT = "--inject-tyre" in flags
EXPECT_FAIL = "--expect-fail" in flags
WHITE = int(flags[flags.index("--white-tool") + 1]) if "--white-tool" in flags else None
args = [a for a in args if a != str(FP)]

R = P.load(PROJ, PLATE)
names = {k: v for k, v in R["names"].items() if v and (v.startswith("truck_") or v.startswith("nose_"))}
sup = P.feat_mask(R, P.SUPPORT_FEATS)
extr = np.hypot(R["x1"] - R["x0"], R["y1"] - R["y0"]) > 1e-5
model = ~P.feat_mask(R, P.SKIP_TEST) & extr
z = np.round(R["ztop"], 4)
courses = np.unique(z[z > 0])
first = courses[0]
lines, ok_all, OUT = [], True, dict(project=str(PROJ), plate=PLATE, objects={})


def gate(name, ok, detail):
    global ok_all
    ok_all &= bool(ok)
    s = f"{'PASS' if ok else 'FAIL'} {name}: {detail}"
    print(s); lines.append(s)
    return ok


def obj_mesh(nm):
    fs = [WORK / f"{nm}.stl"] if (WORK / f"{nm}.stl").exists() else sorted(WORK.glob(f"{nm}-[0-9].stl"))
    fs = fs or ([FP / f"{nm}.stl"] if (FP / f"{nm}.stl").exists() else sorted(FP.glob(f"{nm}-[0-9].stl")))
    return trimesh.util.concatenate([trimesh.load(f) for f in fs])


def section(m, zz):
    segs = trimesh.intersections.mesh_plane(m, [0, 0, 1], [0, 0, zz])
    if not len(segs):
        return sh.Polygon()
    ls = [LineString(s[:, :2]) for s in segs]
    polys = sh.get_parts(sh.polygonize(ls))
    if not len(polys):
        return sh.Polygon()
    out = sh.Polygon()
    for p in sorted(polys, key=lambda p: -p.area):            # even-odd: nested rings are holes
        out = out.symmetric_difference(p)
    return out.buffer(0)


if INJECT:
    # C-FF5c: one 0.42 support road injected across a tyre of the first truck, on the course just below the floor's first course
    nm0 = sorted(v for v in names.values() if v.startswith("truck_"))[0]
    enf = trimesh.load(FP / f"{nm0}-aid_enf.stl")
    m0 = obj_mesh(nm0)
    zc = float(courses[np.searchsorted(courses, 0.70)])
    secz = section(m0, zc - 0.06)
    fp0 = MultiPoint(enf.vertices[:, :2]).convex_hull
    tyre = max(sh.get_parts(secz.difference(fp0.buffer(0.3))), key=lambda p: p.area)
    c = tyre.centroid
    k = int(np.flatnonzero(sup)[0]) if sup.any() else 0
    for key in ("obj", "feat", "tool", "ztop", "h", "x0", "y0", "x1", "y1", "E", "w", "wtag", "line"):
        val = dict(x0=c.x - 0.4, y0=c.y, x1=c.x + 0.4, y1=c.y, ztop=zc, w=0.42, h=0.12, E=0.02).get(key, R[key][k])
        if key == "feat" and not sup.any():
            R["feats"].append("Support"); val = len(R["feats"]) - 1
        if key == "obj":
            val = 0
        R[key] = np.r_[R[key], val]
    sup = P.feat_mask(R, P.SUPPORT_FEATS)
    extr = np.r_[extr, True]; model = np.r_[model, False]; z = np.round(R["ztop"], 4)
    OUT["injected"] = dict(obj=nm0, xy=[c.x, c.y], z=zc)
    print(f"INFO C-FF5c injected support road across the {nm0} tyre at ({c.x:.3f}, {c.y:.3f}) z {zc}")

if (WORK / "pjg_info.json").exists() or (FP / "pjg_info.json").exists():
    INFO = json.loads(((WORK if (WORK / "pjg_info.json").exists() else FP) / "pjg_info.json").read_text())
else:
    INFO = json.loads(Path(flags[flags.index("--info") + 1]).read_text())["gear"]


def tyres_bed(nm):
    off = np.array(INFO[nm]["bed_offset"], float)
    if nm.startswith("truck_"):
        _, ty, ti = G.truck30("wing" if "wing" in nm.lower() else "body", bore=1.78, keep_parts=True)
        ty = ty.translate((0, 0, -ti["table_w"]))
    else:
        _, ty, _ = G.nose30("thick" if "thick" in nm else "slim")
        ty = ty.translate((0, 0, G.AXLE_H))
    v, f = G.mesh_arrays(ty)
    return trimesh.Trimesh(np.asarray(v, float) + off, np.asarray(f))


fps = {}
for oid, nm in sorted(names.items()):
    ef = FP / f"{nm}-aid_enf.stl"
    if not ef.exists():
        fps[nm] = None
        continue
    e = trimesh.load(ef)
    fps[nm] = (MultiPoint(e.vertices[:, :2]).convex_hull, float(e.bounds[1][2]))
allfp = sh.union_all([f[0] for f in fps.values() if f]) if any(fps.values()) else sh.Polygon()
OUT["footprints"] = {k: None if v is None else dict(area=round(v[0].area, 4), enf_top=v[1]) for k, v in fps.items()}

for oid, nm in sorted(names.items()):
    om = (R["obj"] == oid)
    res = {}
    # FF5-1 first course
    m1 = om & model & (z == first)
    a_white = float(P.capsule_union(R, m1 & (R["tool"] == WHITE)).area) if (WHITE is not None and (m1 & (R["tool"] == WHITE)).any()) else 0.0
    a_col = 0.0
    if fps.get(nm):
        a_col = float(P.capsule_union(R, m1).intersection(fps[nm][0].buffer(0.05)).area) if m1.any() else 0.0
    res["first_course"] = dict(white_mm2=round(a_white, 4), in_column_mm2=round(a_col, 4))
    gate(f"FF5-1 {nm} no model island at the first course (column 0 mm2" + (", white 0 mm2)" if WHITE is not None else ")"),
         a_col <= 0.01 and a_white <= 0.01, f"in-column {a_col:.4f} mm2" + (f", white {a_white:.4f} mm2" if WHITE is not None else ""))
    if not fps.get(nm):
        gate(f"FF5-2 {nm} floor footprint known", False, "no aid footprint (control run without the aid STLs)")
        OUT["objects"][nm] = res
        continue
    fp, etop = fps[nm]
    fps_in = fp.buffer(-0.10)
    # model courses over the floor (exclude the tyres: outside the footprint)
    mo = om & model & (z > first + 1e-4)
    zz = [zc for zc in courses if (mo & (z == zc)).any() and
          P.capsule_union(R, mo & (z == zc)).intersection(fps_in).area > 0.05]
    zf = float(min(zz)) if zz else None
    hf = float(np.median(R["h"][mo & (z == zf)])) if zf else 0.12
    so = sup & extr
    sz = [zc for zc in courses if (so & (z == zc)).any() and zf and zc < zf - 1e-4 and
          P.capsule_union(R, so & (z == zc)).intersection(fp).area > 0.01]
    zs = float(max(sz)) if sz else None
    cov = float(P.capsule_union(R, so & (z == zs)).intersection(fp).area / fp.area) if zs else 0.0
    res.update(floor_first_course=zf, floor_h=hf, top_support_course=zs, coverage=round(cov, 4))
    gate(f"FF5-2 {nm} support under the floor (top support course covers >= 30 % of the footprint)", cov >= 0.30,
         f"floor first course z {zf} (h {hf}), top support course z {zs}, coverage {cov:.3f}")
    # FF5-3 first white course over the floor backed
    if zf:
        runs = [r for r in P.unbacked_runs(R, mo & (z == zf)) if abs(r["z"] - zf) < 1e-4]
        runs_in = [r for r in runs if any(fp.buffer(0.3).contains(sh.Point(*p)) for p in (r.get("pts") or [r["xy"]]))]
        v = P.run_verdict(runs_in)
        ln = mo & (z == zf)
        L_in = float(sum(LineString([(a, b), (c, d)]).intersection(fps_in).length
                         for a, b, c, d in zip(R["x0"][ln], R["y0"][ln], R["x1"][ln], R["y1"][ln])))
        ub = float(sum(r["run"] for r in runs_in))
        frac = 1.0 - (ub / L_in if L_in > 0 else 1.0)
        res["floor_backing"] = dict(verdict={k: v[k] for k in ("worst_run", "n_floating", "n_long", "n_end_tip")}, arclen_in=round(L_in, 3),
                                    unbacked=round(ub, 3), backed_frac=round(frac, 4))
        gate(f"FF5-3 {nm} first white course over the floor backed (no floating, worst <= 4.0)",
             v["ok"], f"z {zf}: worst {v['worst_run']} floating {v['n_floating']} long {v['n_long']}; INFO backed {frac:.3f} of {L_in:.2f} mm")
    # FF5-6 bonded
    gap = (zf - hf - zs) if (zf and zs) else None
    res["z_gap"] = None if gap is None else round(gap, 4)
    gate(f"FF5-6 {nm} support not bonded (gap >= one 0.12 course)", gap is not None and gap >= 0.12 - 0.005,
         f"model bottom {None if not zf else round(zf - hf, 4)} - support top {zs} = {gap if gap is None else round(gap, 4)}")
    # FF5-5 contact outside the floor footprint
    msh = obj_mesh(nm)
    tyr = tyres_bed(nm)
    x0, y0, x1, y1 = fp.bounds
    if nm.startswith("truck_"):
        excl = sbox(x0 - 0.25, y0, x1 + 0.25, y1)
    else:
        cx, cy = fp.centroid.x, fp.centroid.y
        yi = float(np.min(np.abs(tyr.vertices[:, 1] - cy)))
        excl = fp.union(sbox(cx - 0.60, cy - yi, cx + 0.60, cy + yi))
    res["floor_zone"] = [round(c, 3) for c in excl.bounds]
    cont = 0.0
    for zc in sorted(set(float(x) for x in z[so & (R["obj"] >= 0)])):
        sm = so & (z == zc)
        S = P.capsule_union(R, sm)
        if S.is_empty or not S.intersects(fp.buffer(6.0)):
            continue
        S = S.intersection(fp.buffer(6.0))
        for dz in (0.06, 0.18):
            prot = section(msh, zc + dz).difference(excl).union(section(tyr, zc + dz))
            if not prot.is_empty:
                cont += float(S.intersection(prot).area)
    res["contact_mm2"] = round(cont, 4)
    gate(f"FF5-5 {nm} support contact on tyres/cheeks/slot/eye/pins/legs = 0 mm2", cont <= 0.01, f"{cont:.4f} mm2")
    OUT["objects"][nm] = res

# FF5-4 support only under the floors: every support island overlaps a floor footprint; none under another object
so = sup & extr
stray, n_isl, other = 0.0, 0, 0.0
others = {k: v for k, v in R["names"].items() if v and k not in names}
oth_fp = sh.union_all([P.capsule_union(R, (R["obj"] == k) & model).convex_hull for k in others]) if others else sh.Polygon()
for zc in np.unique(z[so]):
    S = P.capsule_union(R, so & (z == zc))
    for isl in sh.get_parts(S):
        n_isl += 1
        if not isl.intersects(allfp):
            stray += float(isl.area)
    other += float(S.intersection(oth_fp).area) if not oth_fp.is_empty else 0.0
OUT["support_stray_mm2"] = round(stray, 4); OUT["support_under_other_objects_mm2"] = round(other, 4)
nfp = sum(1 for v in fps.values() if v)
gate(f"FF5-4 support only under the {nfp} floors (stray islands 0 mm2, under other objects 0 mm2)",
     stray <= 0.01 and other <= 0.01 and nfp == len(names),
     f"{n_isl} support islands, stray {stray:.4f} mm2, under other objects {other:.4f} mm2; {int(so.sum())} support roads; floors {nfp}/{len(names)}")
OUT["lines"] = lines
OUT["ok"] = bool(ok_all)
OUTJ.write_text(json.dumps(OUT, indent=1, default=float))
if EXPECT_FAIL:
    print("NEGATIVE CONTROL OK (FF5 gate FAILS)" if not ok_all else "CONTROL DID NOT FAIL")
    sys.exit(0 if not ok_all else 1)
print("FF5 ALL PASS" if ok_all else "FF5 FAIL")
sys.exit(0 if ok_all else 1)
