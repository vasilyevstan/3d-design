"""C31 W1-5 (F6 / R15 P3 anchor, FINAL-I): P3 wing brim prototype on the 1:160 surrogate.  NOT archived (F8 / OD1 HOLD).

usage: c31p3brim.py OUT [--stages=prep,overlay,slice,gate]

Source: the challenger's 1:160 surrogate project review/challenger/run9-160/input.3mf; its plate 3 is the archive
  surrogate.gcode.3mf (SHA 0171a29a..., plate 3 5h20m47s / 112.52 g / 114).  Wing_L (yaw 45) + Wing_R (yaw -45) + 4 engines.
Ruled fix (F6 primary, width amended by FINAL-I I-2): the P3 wing objects get brim_type outer_only, brim_width 8.0, brim_object_gap
  0 (per-object metadata in Metadata/model_settings.config; every other byte of the project unchanged and checked).  fb1 / fb2 are
  RETIRED (FINAL-I I-2); --variant other than brim is refused.
Pre-slice (P3B-OVL, FINAL-I I-1): the archive z 0.44 lines 8919 (L) / 11633 (R) sampled every 0.05 lie on the CAD band printed by the
  0.44 course (slice planes 0.10 -> 0.32: z_under in (0.10, 0.32]) for >= 95 % of samples, and within the brim reach of the
  first-layer region (z_under <= 0.10): d_first <= W - 0.18 (W = brim width; 7.82 at 8.0).  P3B-OVL-RULED (0.20, 0.44] is RETIRED.
  Controls (must FAIL): both lines moved 3.0 inboard (onto z_under <= 0.10); both lines moved outward onto z_under (0.32, 0.56]
  (the perpendicular offset that puts the most samples in that band).  Overlay figure p3b_overlay.png.
Gate (width-true paths, c30paths.unbacked_runs: chains by file order with <= 0.01 endpoint gap, samples every 0.005 (<= 0.05), bead
  bite >= 0.03 at the actual width, both ends anchored, <= 4.0 contiguous unbacked):
  - P3B-ANCHOR (FINAL-I I-3: course 0.44 ONLY): test set = every wing model road (SKIP_TEST labels excluded) of the course resting
    on the z 0.20 course (z 0.44) - the F6 site; courses 0.68 / 0.92 are not under the <= 4.0 rule (D-C31-P3-2 amended);
  - backing = only E > 0 extrusion rows of the two wing objects in the wing tool; Prime tower / Custom / Wipe / Skirt rows and any
    G0/travel are not in the set; Brim rows count only at z <= 0.20 (wrong-Z brim removed);
  - P3B-SITE: the archive line coordinates themselves (0.42 bead, every 0.05) are backed by the deposited z <= 0.20 roads;
  - P3B-BRIM: the brim is deposited at z 0.20 for BOTH wings, in the wing tool, and nothing labelled Brim above 0.20;
  - P3B-MARK (shape): cleanup mark <= 0.15 = max of (a) the vertical witness: CAD lower skin above the brim-part interface plane
    z 0.20 over the brim / z 0.44-course contact (z_under - 0.20) and (b) the lateral fused seam: overlap depth of the brim beads
    into the wing's own z 0.20 footprint;
  - P3B-CURL (FINAL-I I-3, regression gate on the LE-curl courses 0.68 and 0.92, both wings, lead flt.py method): runs =
    c30paths.unbacked_runs on the wing model roads of course zc, verdict run_verdict; hang = max distance of the sample points of the
    long (> 4.0) or not-both-anchored runs to the capsule union of the same wing at the preceding course.  Bounds = the archive plate
    3 measured with the same code (re-measured here and checked equal to the ruled numbers): n_long <= 14 / 16, worst <= 140.85 /
    136.77 + 0.5, n_floating <= 1 / 1, worst floating <= 9.89 / 3.45 + 0.5, tips <= 0 / 0, max hang <= 1.617 / 1.711 + 0.05;
  - P3B-EVID: a fresh slicer log for this hash (written by this run after the slice start, rc 0, output SHA recorded = file SHA) AND
    the path verdict bound to that SHA (exit-only evidence is not accepted); binds only once OVL, FIX, SITE, ANCHOR 0.44, CURL and
    MARK all pass (FINAL-I I-4).
Controls (must FAIL; 14): the archive plate 3; Wing_L brim rows deleted; Wing_R brim rows deleted; anchors kept but the interior brim
  under the middle 12.459 of the longest z 0.44 LE road deleted (and the archive Z3.32 12.459 road, end bite 0.202 / midpoint
  -0.100, alone); the archive lines subdivided into 0.5 commands (subdivision spoof: verdict and run unchanged); prescribed backing
  points every 7.9 along both archive lines (a point checker passes, the sampled chain must not); exit-only evidence (archive log,
  rc 0, the two NON_CRITICAL cantilever warnings, no path verdict); MARK lateral (brim beads grown into the wing edge); MARK vertical
  (brim fused to the z 0.68 course); OVL inboard 3.0; OVL outward onto (0.32, 0.56]; CURL fb2 slice build/run53p3f2 (deposited
  regression); CURL synthetic (the archive's worst 0.68 Outer wall run offset 0.30 away from the 0.44 footprint).  The fb1 / fb2 MARK
  controls are N/A (variants retired, FINAL-I I-4).
INFO: P3 cost vs the archive plate 3 (FINAL-I expected 5:26:45 / 114.36 g / 114); slicer warnings; the course <= 1.16 census
  (course >= 1.16 stays INFO).
"""
import c31paths as CP  # noqa: E402  (C31b: configurable scratch roots)
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
import shapely as sh
from shapely.geometry import LineString

import c31p5g as Q            # noqa: I001  gate / control / info / cad_parts (OUT = first non-dash arg)
import c30paths as P
import c30g11 as G11

OUT = Q.OUT
OUT.mkdir(parents=True, exist_ok=True)
ROOT = CP.C31_ROOT
SRC = ROOT / "review/challenger/run9-160/input.3mf"
ARCH = ROOT / "review/challenger/run9-160/surrogate.gcode.3mf"
ARCH_LOG = ROOT / "review/challenger/run9-160/cli.log"
ARCH_SHA = "0171a29ac58794f0"
BS = "/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"
TMP = ROOT / "tmp"
PLATE = 3
WINGS = ("Wing_L", "Wing_R")
BRIM = {"brim_type": "outer_only", "brim_width": "8", "brim_object_gap": "0"}     # FINAL-I I-2: width 3.0 -> 8.0
BRIM_W = float(BRIM["brim_width"])
FB2_GC = ROOT / "build/run53p3f2/p3fb2.gcode.3mf"         # FINAL-I I-3 CURL control (a): the retired fb2 lip slice
# FINAL-I I-3 P3B-CURL ruled archive numbers (archive plate 3, flt.py method): course -> (n_long, worst, n_floating, worst floating,
# tips, max hang); bounds = n_long, worst + 0.5, n_floating, worst floating + 0.5, tips, hang + 0.05
CURL_ARCH = {0.68: (14, 140.85, 1, 9.89, 0, 1.617), 0.92: (16, 136.77, 1, 3.45, 0, 1.711)}
LINES_ = {"Wing_L": 8919, "Wing_R": 11633}
RULED = {"Wing_L": ((136.846, 13.970), (66.249, 21.080)), "Wing_R": ((66.252, 149.026), (136.818, 156.137))}
RES = 0.05
BW = 0.42
STAGES = next((a.split("=", 1)[1].split(",") for a in sys.argv[1:] if a.startswith("--stages=")),
              ["prep", "overlay", "slice", "gate"])
# F6 ruled order: brim (primary) -> fb1 build-plate-only enforcers at the measured line coordinates (one 0.20 support course, zero
# top gap) -> fb2 a sacrificial 0.20 LE lip solid -> fallback 3 separate wing plates (DISPUTE).  Each fallback replaces the brim.
VARIANT = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--variant=")), "brim")
assert VARIANT == "brim", "fb1 / fb2 are RETIRED by FINAL-I I-2 (brim 8.0 is the ruled fix)"
# F8-LIFT D-C31-F8-1: --meshes=KIT swaps the six plate-3 objects (2 wings + 4 engines) for the C31 kit meshes at the surrogate
# poses (yaw x kit print rotation, bbox min equal); the recipe (every setting, placement, plate) is the FINAL-I primary recipe.
MESHES = next((Path(a.split("=", 1)[1]) for a in sys.argv[1:] if a.startswith("--meshes=")), None)
P3OBJ = ("Wing_L", "Wing_R", "Engine_L_In", "Engine_L_Out", "Engine_R_In", "Engine_R_Out")
PRJ = OUT / f"input_{VARIANT}.3mf"
GC = OUT / f"p3{VARIANT}.gcode.3mf"
# FINAL-K K-5 fb1: the FINAL-I primary recipe on the C31 meshes PLUS one support_enforcer per wing at the INBOARD station only
# (inboard core zone at dilation 1.0 minus the mortise footprints + 0.30, z 0 -> 1.0); normal(manual) support, top Z 0.24; the
# recipe otherwise unchanged.  The brim project is written first (input_brim.3mf, the primary prep gate) and the enforcer added to it.
KFB1 = "--kfb1" in sys.argv[1:]
PRJ_BRIM = OUT / "input_brim.3mf"
if KFB1:
    assert MESHES is not None and VARIANT == "brim", "K-5 fb1 runs on the C31 meshes, FINAL-I recipe"
    PRJ, GC = OUT / "input_kfb1.3mf", OUT / "p3kfb1.gcode.3mf"
# C31 FV C29 (D-C31-F8-5): --dy=D translates the WHOLE plate-3 arrangement (the six objects and the plate-3 prime tower) +D in
# bed y so the 8 mm brim clears the binding 4 mm bed rim (R1 / Z9 / G1); every other byte of the FINAL-I primary project is
# unchanged.  The sliced project is input_brim_dy.3mf; input_brim.3mf (unshifted) stays the REGISTRATION project: every ruled
# line, archive row, CAD map and K/M zone is in that frame, so the trial road y is de-translated by D after loading (P3B-REG).
DY = next((float(a.split("=", 1)[1]) for a in sys.argv[1:] if a.startswith("--dy=")), 0.0)
if DY:
    assert MESHES is not None and not KFB1 and VARIANT == "brim", "--dy runs on the FINAL-I primary recipe with the C31 meshes"
    PRJ = OUT / "input_brim_dy.3mf"
REG_TOL = 0.25                # P3B-REG: P99 distance of the wing z 0.20 model-road samples from the CAD first-layer region
KFB1_SET = {"enable_support": "1", "support_type": "normal(manual)", "support_top_z_distance": "0.24"}
KFB1_DIL, KFB1_MORT, KFB1_Z1, KFB1_CONTACT = 1.0, 0.30, 1.0, 10.0
ENF_HALF = 1.0                # fb1 enforcer strip: the ruled line +/- 1.0 (the 0.42 bead +/- 0.79), z 0 .. 0.60
FB1_SET = {"enable_support": "1", "support_type": "normal(manual)", "support_on_build_plate_only": "1",
           "support_top_z_distance": "0", "support_bottom_z_distance": "0"}
LIP_T, LIP_ZU = 0.20, 0.32    # fb2 lip: z 0 .. 0.20 under the CAD skin region first deposited by the z 0.44 course (z_under <= 0.32)
FIXNAME = {"brim": "brim", "fb1": "support (enforcer)", "fb2": "LE lip"}[VARIANT]
gate, control, info, r4 = Q.gate, Q.control, Q.info, Q.r4
RES_J = {}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# ---------------------------------------------------------------------------------------------------------------- prep
def prep():
    if KFB1:
        return prep_brim() & prep_kfb1()
    if DY:
        return prep_brim() & prep_dy()
    return prep_brim() if VARIANT == "brim" else prep_inject()


def _prism(poly, z0, z1):
    """shapely polygon -> (V, F) closed prism z0..z1 (manifold3d CrossSection extrude)."""
    import manifold3d as mf
    polys = [poly] if poly.geom_type == "Polygon" else list(poly.geoms)
    loops = []
    from shapely.geometry.polygon import orient
    for g in polys:
        g = orient(g, sign=1.0)                # CCW outer, CW holes (manifold Positive fill rule)
        loops.append(np.asarray(g.exterior.coords)[:-1])
        loops += [np.asarray(r.coords)[:-1] for r in g.interiors]
    cs = mf.CrossSection([np.ascontiguousarray(l) for l in loops])
    m = cs.extrude(z1 - z0).translate((0, 0, z0)).to_mesh()
    return np.asarray(m.vert_properties)[:, :3].astype(float), np.asarray(m.tri_verts).astype(int)


def fix_geometry(M=None):
    """bed-frame (V, F) per wing for the variant's fix part."""
    out_ = {}
    if VARIANT == "fb1":
        for w in WINGS:
            out_[w] = _prism(LineString(RULED[w]).buffer(ENF_HALF, quad_segs=8), 0.0, 0.60)
    elif VARIANT == "fb2":
        import contourpy
        M = M or maps()
        for w in WINGS:
            Z, lo = M[w]["Z"], M[w]["lo"]
            band = np.isfinite(Z) & (Z > 0.10) & (Z <= LIP_ZU)
            first = M[w]["first"]
            # the band plus a 0.30 overlap into the first-layer region so the lip is fused to the wing (one connected body)
            keep = band | (first & (M[w]["dfirst"] == 0) & (_dist_to(band) <= 0.30))
            gen = contourpy.contour_generator(z=keep.T.astype(float), fill_type="OuterOffset")
            pts, offs = gen.filled(0.5, 1.5)
            geoms = []
            for P_, O_ in zip(pts, offs):
                rings = [P_[O_[k]:O_[k + 1]] * RES + lo for k in range(len(O_) - 1)]
                g = sh.Polygon(rings[0], rings[1:]).buffer(0)
                if g.area > 0.05:
                    geoms.append(g)
            poly = sh.union_all(geoms).simplify(0.02).buffer(0)
            out_[w] = _prism(poly, 0.0, LIP_T)
            RES_J.setdefault("lip", {})[w] = dict(area=round(poly.area, 2), parts=len(getattr(poly, "geoms", [poly])))
    return out_


def _dist_to(mask):
    from scipy.ndimage import distance_transform_edt
    return distance_transform_edt(~mask) * RES


def prep_inject():
    """fb1 / fb2: add one part per wing object (support_enforcer / normal_part) in the bed frame; every other byte checked."""
    assert sha(ARCH).startswith(ARCH_SHA), "archive SHA"
    import uuid
    geo = fix_geometry()
    sub = "support_enforcer" if VARIANT == "fb1" else "normal_part"
    NS3, NSP = Q._NS3, Q._NSP
    with zipfile.ZipFile(SRC) as z:
        names = {e: z.read(e) for e in z.namelist()}
    cfg = ET.fromstring(names["Metadata/model_settings.config"])
    ET.register_namespace("", NS3[1:-1]); ET.register_namespace("p", NSP[1:-1])
    ET.register_namespace("BambuStudio", "http://schemas.bambulab.com/package/2021")
    root = ET.fromstring(names["3D/3dmodel.model"])
    meta = lambda e, k: next((m.get("value") for m in e.findall("metadata") if m.get("key") == k), None)  # noqa: E731
    oid = {meta(o, "name"): o for o in cfg.findall("object")}
    n = len(cfg.findall("plate")); cols = max(1, math.ceil(math.sqrt(n))); k = PLATE - 1
    org = np.array([(k % cols) * Q.BED_W * Q.PLATE_GAP, -(k // cols) * Q.BED_W * Q.PLATE_GAP, 0.0])
    items = {it.get("objectid"): Q._tf3(it.get("transform")) for it in root.iter(NS3 + "item")}
    objs = {o.get("id"): o for o in root.iter(NS3 + "object")}
    new_id = 900
    added = {}
    for w in WINGS:
        ob = oid[w]; wid = ob.get("id"); Ti = items[wid]
        V, F = geo[w]
        Vl = (V + org - Ti[3]) @ np.linalg.inv(Ti[:3])
        comp0 = objs[wid].find(NS3 + "components").find(NS3 + "component")
        path = comp0.get(NSP + "path").lstrip("/")
        sub_root = ET.fromstring(names[path])
        res = sub_root.find(NS3 + "resources")
        mo = ET.SubElement(res, NS3 + "object", {"id": str(new_id), NSP + "UUID": str(uuid.uuid4()), "type": "model"})
        mesh = ET.SubElement(mo, NS3 + "mesh")
        vs = ET.SubElement(mesh, NS3 + "vertices")
        for v in Vl:
            ET.SubElement(vs, NS3 + "vertex", x=f"{v[0]:.6f}", y=f"{v[1]:.6f}", z=f"{v[2]:.6f}")
        ts = ET.SubElement(mesh, NS3 + "triangles")
        for f in F:
            ET.SubElement(ts, NS3 + "triangle", v1=str(f[0]), v2=str(f[1]), v3=str(f[2]))
        names[path] = ET.tostring(sub_root, encoding="utf-8", xml_declaration=True)
        ET.SubElement(objs[wid].find(NS3 + "components"), NS3 + "component",
                      {NSP + "path": "/" + path, "objectid": str(new_id), NSP + "UUID": str(uuid.uuid4()),
                       "transform": "1 0 0 0 1 0 0 0 1 0 0 0"})
        pe = ET.SubElement(ob, "part", id=str(new_id), subtype=sub)
        ET.SubElement(pe, "metadata", key="name", value=f"p3_{VARIANT}_{w}")
        ET.SubElement(pe, "metadata", key="matrix", value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1")
        if sub == "normal_part":
            ET.SubElement(pe, "metadata", key="extruder", value=meta(ob, "extruder") or "3")
        ET.SubElement(pe, "mesh_stat", face_count=str(len(F)), edges_fixed="0", degenerate_facets="0", facets_removed="0",
                      facets_reversed="0", backwards_edges="0")
        if VARIANT == "fb1":
            for kk, vv in FB1_SET.items():
                for m in [m for m in ob.findall("metadata") if m.get("key") == kk]:
                    ob.remove(m)
                ob.insert(1, ET.Element("metadata", key=kk, value=vv))
        added[w] = dict(part=new_id, path=path, nV=len(V), nF=len(F), bed_bbox=[np.round(V.min(0), 3).tolist(),
                                                                                  np.round(V.max(0), 3).tolist()])
        new_id += 1
    names["3D/3dmodel.model"] = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    names["Metadata/model_settings.config"] = ET.tostring(cfg, encoding="utf-8", xml_declaration=True)
    with zipfile.ZipFile(PRJ, "w", zipfile.ZIP_DEFLATED, compresslevel=3) as zo:
        for e, b in names.items():
            zo.writestr(e, b)
    # verify: the round trip puts the new part where intended (bed frame), the wing normal parts are unchanged
    with zipfile.ZipFile(SRC) as a, zipfile.ZipFile(PRJ) as b:
        diff = sorted(e for e in a.namelist() if a.read(e) != b.read(e))
    pa, pb = Q.cad_parts(str(SRC), PLATE), Q.cad_parts(str(PRJ), PLATE)
    same = all(len(pa[w]) == len(pb[w]) - (1 if VARIANT == "fb2" else 0) and
               all(np.allclose(x[0], y[0], atol=1e-4) for x, y in zip(pa[w], pb[w])) for w in WINGS)
    reg = 0.0
    if VARIANT == "fb2":
        reg = max(float(np.abs(pb[w][-1][0] - geo[w][0]).max()) for w in WINGS)
    ok = same and reg <= 1e-3 and set(diff) <= {"3D/3dmodel.model", "Metadata/model_settings.config", *[a_["path"] for a_ in
                                                                                                         added.values()]}
    gate(f"P3B-PREP {VARIANT}: one {sub} per wing in the bed frame; wing normal parts unchanged; only the model, the wing object "
         f"files and model_settings change", ok, f"changed {diff}; wing parts same {same}; round-trip reg {reg:.2e}; "
         f"added {json.dumps(added)}; project {sha(PRJ)[:12]}")
    RES_J["prep"] = dict(project=str(PRJ), sha256=sha(PRJ), added=added, changed=diff)
    return ok


def prep_brim():
    assert sha(ARCH).startswith(ARCH_SHA), "archive SHA"
    if MESHES:
        return prep_brim_c31()
    with zipfile.ZipFile(SRC) as z:
        cfg = ET.fromstring(z.read("Metadata/model_settings.config"))
        n = 0
        for ob in cfg.findall("object"):
            nm = next((m.get("value") for m in ob.findall("metadata") if m.get("key") == "name"), None)
            if nm in WINGS:
                for k, v in BRIM.items():
                    old = [m for m in ob.findall("metadata") if m.get("key") == k]
                    for m in old:
                        ob.remove(m)
                    e = ET.Element("metadata", key=k, value=v)
                    ob.insert(1, e)
                n += 1
        assert n == 2
        body = ET.tostring(cfg, encoding="utf-8", xml_declaration=True)
        with zipfile.ZipFile(PRJ, "w", zipfile.ZIP_DEFLATED, compresslevel=3) as zo:
            for e in z.namelist():
                zo.writestr(e, body if e == "Metadata/model_settings.config" else z.read(e))
    # verify: only model_settings changed, and only the wing brim keys
    with zipfile.ZipFile(SRC) as a, zipfile.ZipFile(PRJ) as b:
        diff = [e for e in a.namelist() if e != "Metadata/model_settings.config" and a.read(e) != b.read(e)]
        ca = ET.fromstring(a.read("Metadata/model_settings.config")); cb = ET.fromstring(b.read("Metadata/model_settings.config"))
    md = lambda c: {next((m.get("value") for m in o.findall("metadata") if m.get("key") == "name"), None):  # noqa: E731
                    {m.get("key"): m.get("value") for m in o.findall("metadata") if m.get("key")} for o in c.findall("object")}
    A, B = md(ca), md(cb)
    extra = {k: {kk: B[k].get(kk) for kk in set(A[k]) | set(B[k]) if A[k].get(kk) != B[k].get(kk)} for k in A}
    extra = {k: v for k, v in extra.items() if v}
    ok = not diff and set(extra) == set(WINGS) and all(v == BRIM for v in extra.values())
    gate(f"P3B-PREP only the wing brim keys change ({BRIM['brim_type']} / {BRIM['brim_width']} / gap {BRIM['brim_object_gap']}); "
         f"every other project byte equal", ok,
         f"changed entries {diff}; object deltas {extra}; project {sha(PRJ)[:12]}")
    RES_J["prep"] = dict(project=str(PRJ), sha256=sha(PRJ), deltas=extra)
    return ok


def _brim_patch(cfg):
    n = 0
    for ob in cfg.findall("object"):
        nm = next((m.get("value") for m in ob.findall("metadata") if m.get("key") == "name"), None)
        if nm in WINGS:
            for k, v in BRIM.items():
                for m in [m for m in ob.findall("metadata") if m.get("key") == k]:
                    ob.remove(m)
                ob.insert(1, ET.Element("metadata", key=k, value=v))
            n += 1
    assert n == 2


def prep_brim_c31():
    """D-C31-F8-1: FINAL-I primary recipe (brim keys on the two wings) + the C31 kit meshes of the six plate-3 objects."""
    import c31m3f as X
    geo = json.loads((MESHES / "geometry.json").read_text())
    sur = X.bed_parts(SRC, PLATE)
    yaw = json.loads((SRC.parent / "placement.json").read_text())
    new, poses = {}, {}
    for nm in P3OBJ:
        R = X.rz(yaw[nm]["yaw"]) @ np.array(geo["rotations"][nm])[:3, :3]
        sv = np.vstack([v for v, _ in sur[nm].values()])
        sl, t = X.c31_bed_parts(MESHES, nm, R, sv.min(0))
        new[nm] = {p: sl[int(p.rsplit("-", 1)[1].split("_")[0])] for p in sur[nm]}
        nv = np.vstack([v for v, _ in sl.values()])
        poses[nm] = dict(yaw=yaw[nm]["yaw"], bbmax_delta=r4(float(np.abs(nv.max(0) - sv.max(0)).max())))
    changed = X.swap_meshes(SRC, PRJ_BRIM, PLATE, new, cfg_patch=_brim_patch)
    objfiles = {c["path"] for o in X.plate_objects(SRC, PLATE) if o["name"] in P3OBJ for c in o["comps"]
                if c["subtype"] == "normal_part"}
    with zipfile.ZipFile(SRC) as a, zipfile.ZipFile(PRJ_BRIM) as b:
        diff = sorted(e for e in a.namelist() if a.read(e) != b.read(e))
        ca = ET.fromstring(a.read("Metadata/model_settings.config")); cb = ET.fromstring(b.read("Metadata/model_settings.config"))
    md = lambda c: {next((m.get("value") for m in o.findall("metadata") if m.get("key") == "name"), None):  # noqa: E731
                    {m.get("key"): m.get("value") for m in o.findall("metadata") if m.get("key")} for o in c.findall("object")}
    A, B = md(ca), md(cb)
    extra = {k: {kk: B[k].get(kk) for kk in set(A[k]) | set(B[k]) if A[k].get(kk) != B[k].get(kk)} for k in A}
    extra = {k: v for k, v in extra.items() if v}
    back = X.bed_parts(PRJ_BRIM, PLATE)
    err = max(float(np.abs(back[nm][p][0] - new[nm][p][0]).max()) for nm in P3OBJ for p in new[nm])
    other = {nm: all(np.array_equal(back[nm][p][0], v) for p, (v, _) in d.items()) for nm, d in X.bed_parts(SRC, PLATE).items()
             if nm not in P3OBJ}
    ok = (set(diff) == objfiles | {"Metadata/model_settings.config"} and set(extra) == set(WINGS)
          and all(v == BRIM for v in extra.values()) and err <= 1e-4 and all(other.values())
          and max(p["bbmax_delta"] for p in poses.values()) <= 1e-3)
    gate(f"P3B-PREP (D-C31-F8-1) FINAL-I recipe on the C31 meshes: only the wing brim keys ({BRIM['brim_type']} / {BRIM['brim_width']} / "
         f"gap {BRIM['brim_object_gap']}) and the six plate-3 object meshes change; poses = surrogate (bbox max delta <= 0.001)", ok,
         f"changed entries {diff}; object deltas {extra}; mesh write-back err {err:.2e}; poses {poses}; untouched objects {other}; "
         f"kit {MESHES}; project {sha(PRJ_BRIM)[:12]}")
    RES_J["prep"] = dict(project=str(PRJ_BRIM), sha256=sha(PRJ_BRIM), deltas=extra, kit=str(MESHES), poses=poses, changed=diff)
    return ok


def _fmt(v):
    return "%.12g" % v


def _write_dy(dst, dy_items, dy_tower, skip=()):
    """write PRJ_BRIM to dst with the plate-3 build items (names not in skip) ty + dy_items and plate-3 wipe_tower_y + dy_tower."""
    import c31m3f as X
    objs = X.plate_objects(PRJ_BRIM, PLATE)
    assert {o["name"] for o in objs} == set(P3OBJ), "plate 3 holds exactly the six P3 objects"
    oids = {o["oid"] for o in objs if o["name"] not in skip}
    with zipfile.ZipFile(PRJ_BRIM) as z:
        infos = z.infolist()
        data = {i.filename: z.read(i.filename) for i in infos}
    n_it = [0]

    def _item(m):
        if m.group(1) not in oids:
            return m.group(0)
        t = m.group(3).split()
        assert len(t) == 12
        t[10] = _fmt(float(t[10]) + dy_items)
        n_it[0] += 1
        g, o = m.group(0), m.start(0)
        return g[:m.start(3) - o] + " ".join(t) + g[m.end(3) - o:]
    mdl = re.sub(r'<item objectid="(\d+)"([^>]*?)transform="([^"]+)"', _item, data["3D/3dmodel.model"].decode())
    ps = data["Metadata/project_settings.config"].decode()
    mm = re.search(r'"wipe_tower_y": \[([^\]]*)\]', ps)
    ys = re.findall(r'"([^"]*)"', mm.group(1))
    if dy_tower:
        ys[PLATE - 1] = _fmt(float(ys[PLATE - 1]) + dy_tower)
    ps = ps[:mm.start(1)] + ", ".join(f'"{v}"' for v in ys) + ps[mm.end(1):]
    data["3D/3dmodel.model"], data["Metadata/project_settings.config"] = mdl.encode(), ps.encode()
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED, compresslevel=3) as zo:
        for i in infos:
            zo.writestr(i.filename, data[i.filename], compress_type=zipfile.ZIP_DEFLATED, compresslevel=3)
    return n_it[0]


def _dy_check(dst):
    """P3B-PREP-DY predicate: dst = PRJ_BRIM with ONLY the six plate-3 item ty and the plate-3 wipe_tower_y moved by DY."""
    import c31m3f as X
    with zipfile.ZipFile(PRJ_BRIM) as a, zipfile.ZipFile(dst) as b:
        diff = sorted(e for e in a.namelist() if a.read(e) != b.read(e))
        same_list = a.namelist() == b.namelist()
        pa, pb = json.loads(a.read("Metadata/project_settings.config")), json.loads(b.read("Metadata/project_settings.config"))
        strip = lambda s: re.sub(r'(<item objectid="\d+"[^>]*?transform=")[^"]+"', r'\1"', s.decode())  # noqa: E731
        mdl_rest = strip(a.read("3D/3dmodel.model")) == strip(b.read("3D/3dmodel.model"))
        nplates = len(ET.fromstring(a.read("Metadata/model_settings.config")).findall("plate"))
    kdiff = sorted(k for k in set(pa) | set(pb) if pa.get(k) != pb.get(k))
    wdiff = [(i, u, v) for i, (u, v) in enumerate(zip(pa["wipe_tower_y"], pb["wipe_tower_y"])) if u != v]
    dtower = [round(float(v) - float(u), 6) for _, u, v in wdiff]
    a3, b3 = X.bed_parts(PRJ_BRIM, PLATE, normal_only=False), X.bed_parts(dst, PLATE, normal_only=False)
    err = max(float(np.abs(b3[nm][p][0] - (a3[nm][p][0] + [0.0, DY, 0.0])).max()) for nm in a3 for p in a3[nm])
    fsame = all(np.array_equal(b3[nm][p][1], a3[nm][p][1]) for nm in a3 for p in a3[nm])
    other = {}
    for k in range(1, nplates + 1):
        if k != PLATE:
            oa, ob = X.bed_parts(PRJ_BRIM, k, normal_only=False), X.bed_parts(dst, k, normal_only=False)
            other[k] = set(oa) == set(ob) and all(np.array_equal(oa[nm][p][0], ob[nm][p][0]) for nm in oa for p in oa[nm])
    ya = np.vstack([v for d in a3.values() for v, _ in d.values()])[:, 1]
    yb = np.vstack([v for d in b3.values() for v, _ in d.values()])[:, 1]
    ok = (same_list and diff == ["3D/3dmodel.model", "Metadata/project_settings.config"] and mdl_rest
          and kdiff == ["wipe_tower_y"] and [i for i, _, _ in wdiff] == [PLATE - 1] and dtower == [round(DY, 6)]
          and err <= 1e-4 and fsame and all(other.values()))
    txt = (f"changed entries {diff}; model text otherwise equal {mdl_rest}; project keys changed {kdiff} {wdiff}; vertex err "
           f"{err:.2e}; faces equal {fsame}; other plates equal {other}; CAD y {ya.min():.3f}..{ya.max():.3f} -> "
           f"{yb.min():.3f}..{yb.max():.3f}")
    return ok, txt, dict(changed=diff, wipe_tower_y=wdiff, vertex_err=err, cad_y=[round(float(ya.min()), 4), round(float(ya.max()), 4),
                                                                                  round(float(yb.min()), 4), round(float(yb.max()), 4)])


def prep_dy():
    """C31 FV C29 (D-C31-F8-5): PRJ = PRJ_BRIM with the whole plate-3 arrangement translated +DY in bed y (the six build-item
    transforms ty + DY and the plate-3 prime tower wipe_tower_y + DY); every other byte equal."""
    n = _write_dy(PRJ, DY, DY)
    ok, txt, d = _dy_check(PRJ)
    ok = ok and n == len(P3OBJ)
    gate(f"P3B-PREP-DY (D-C31-F8-5, C29) whole plate-3 arrangement +{DY:.2f} y: only the six item ty and plate-3 wipe_tower_y change "
         f"(by {DY:.2f}); every CAD vertex = registration + (0, {DY:.2f}, 0) within 1e-4; plates 1/2/4/5 identical; every other byte "
         f"equal", ok, f"items shifted {n}; {txt}; registration {sha(PRJ_BRIM)[:12]} -> sliced project {sha(PRJ)[:12]}")
    RES_J["prep_dy"] = dict(dy=DY, project=str(PRJ), sha256=sha(PRJ), registration_project=str(PRJ_BRIM),
                            registration_sha256=sha(PRJ_BRIM), **d)
    ctl = {}
    for tag, args in (("tower NOT moved (objects only)", (DY, 0.0, ())), ("Engine_R_Out item NOT moved", (DY, DY, ("Engine_R_Out",))),
                      (f"shift {DY + 0.01:.2f} instead of {DY:.2f}", (DY + 0.01, DY + 0.01, ()))):
        f = OUT / "ctl_prep_dy.3mf"
        _write_dy(f, *args)
        o, t, _ = _dy_check(f)
        control(f"P3B-PREP-DY fixture: {tag}", o, t)
        ctl[tag] = o
        f.unlink()
    RES_J["prep_dy"]["controls"] = ctl
    return ok


# ------------------------------------------------------------------------------------------------------------- overlay
def height_map(V, F, zmax=1.6, pad=4.0):
    T = V[F]
    nrm = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    T = T[(nrm[:, 2] < 0) & (T[:, :, 2].min(1) < zmax)]
    lo = V[:, :2].min(0) - pad
    hi = V[:, :2].max(0) + pad
    nx, ny = (np.ceil((hi - lo) / RES)).astype(int) + 1
    Z = np.full((nx, ny), np.inf, np.float64)
    for a, b, c in T:
        mn = np.minimum(np.minimum(a, b), c); mx = np.maximum(np.maximum(a, b), c)
        i0, i1 = int(np.ceil((mn[0] - lo[0]) / RES)), int(np.floor((mx[0] - lo[0]) / RES))
        j0, j1 = int(np.ceil((mn[1] - lo[1]) / RES)), int(np.floor((mx[1] - lo[1]) / RES))
        if i1 < i0 or j1 < j0:
            continue
        v0, v1 = b - a, c - a
        den = v0[0] * v1[1] - v1[0] * v0[1]
        if abs(den) < 1e-12:
            continue
        X, Y = np.meshgrid(lo[0] + np.arange(i0, i1 + 1) * RES - a[0], lo[1] + np.arange(j0, j1 + 1) * RES - a[1], indexing="ij")
        u = (X * v1[1] - v1[0] * Y) / den
        v = (v0[0] * Y - X * v0[1]) / den
        m = (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9)
        z = np.where(m, a[2] + u * v0[2] + v * v1[2], np.inf)
        sub = Z[i0:i1 + 1, j0:j1 + 1]
        np.minimum(sub, z, out=sub)
    return Z, lo


def zat(Z, lo, p):
    i = np.clip(np.rint((p[:, 0] - lo[0]) / RES).astype(int), 0, Z.shape[0] - 1)
    j = np.clip(np.rint((p[:, 1] - lo[1]) / RES).astype(int), 0, Z.shape[1] - 1)
    return Z[i, j]


def maps():
    from scipy.ndimage import distance_transform_edt
    parts = Q.cad_parts(str(PRJ_BRIM if (MESHES and DY) else PRJ if MESHES else SRC), PLATE)  # F8-LIFT: the CAD of the sliced
    #                                                           product (C29 --dy: its unshifted registration project)
    M = {}
    for w in WINGS:
        V = np.vstack([p[0] for p in parts[w]]); F = []
        off = 0
        for v_, f_ in parts[w]:
            F.append(f_ + off); off += len(v_)
        F = np.vstack(F)
        Z, lo = height_map(V, F)
        first = Z <= 0.10
        dfirst = distance_transform_edt(~first) * RES
        M[w] = dict(Z=Z, lo=lo, first=first, dfirst=dfirst)
    return M


def sample(a, b, step=RES):
    a, b = np.asarray(a, float), np.asarray(b, float)
    n = max(2, int(math.ceil(np.hypot(*(b - a)) / step)) + 1)
    s = np.linspace(0, 1, n)[:, None]
    return a + s * (b - a)


def _shift_dir(M, w, a, b, probe=0.5):
    """unit normal of the line a-b pointing OUTWARD (toward the LE edge: z_under rises); inboard = -outward (toward z_under <= 0.10)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    t = (b - a) / np.hypot(*(b - a))
    n = np.array([-t[1], t[0]])
    pts = sample(a, b)
    zp = zat(M[w]["Z"], M[w]["lo"], pts + probe * n)
    zm = zat(M[w]["Z"], M[w]["lo"], pts - probe * n)
    zp, zm = np.where(np.isfinite(zp), zp, 9.0), np.where(np.isfinite(zm), zm, 9.0)
    return n if np.median(zp) > np.median(zm) else -n


def ovl_test(M, w, pts):
    """FINAL-I I-1 P3B-OVL predicate on sampled line points: >= 95 % on z_under (0.10, 0.32] and d_first <= W - 0.18."""
    z = zat(M[w]["Z"], M[w]["lo"], pts)
    d = zat(M[w]["dfirst"], M[w]["lo"], pts)
    band = (z > 0.10) & (z <= 0.32)
    reach = BRIM_W - (BW / 2 - P.BITE)
    ok = bool(band.mean() >= 0.95 and d.max() <= reach + 1e-9)
    zf = np.where(np.isfinite(z), z, 9.0)
    return ok, dict(band=round(float(band.mean()), 4), first=round(float((zf <= 0.10).mean()), 4),
                    up=round(float(((zf > 0.32) & (zf <= 0.56)).mean()), 4),
                    zu=[round(float(np.min(zf)), 3), round(float(np.median(zf)), 3), round(float(np.max(zf)), 3)],
                    dfirst=[round(float(d.min()), 3), round(float(np.median(d)), 3), round(float(d.max()), 3)], reach=round(reach, 3))


def overlay():
    RA = P.load(str(ARCH), PLATE)
    M = maps()
    res, ok = {}, True
    ends = {}
    for w in WINGS:
        i = np.where(RA["line"] == LINES_[w])[0]
        assert len(i) == 1
        i = int(i[0])
        a, b = (RA["x0"][i], RA["y0"][i]), (RA["x1"][i], RA["y1"][i])
        ends[w] = (a, b)
        reg = max(np.hypot(*(np.subtract(a, RULED[w][0]))), np.hypot(*(np.subtract(b, RULED[w][1]))))
        pts = sample(a, b)
        z = zat(M[w]["Z"], M[w]["lo"], pts)
        lead = (z > 0.20) & (z <= 0.44)
        old = (z > 0.10) & (z <= 0.44)
        L = float(np.hypot(b[0] - a[0], b[1] - a[1]))
        okp, m = ovl_test(M, w, pts)
        res[w] = dict(line=LINES_[w], L=round(L, 3), z=round(float(RA["ztop"][i]), 3), feat=RA["feats"][RA["feat"][i]],
                      reg=round(reg, 4), n=len(pts), band=m["band"], info_old_band_010_044=round(float(old.mean()), 4),
                      info_retired_band_020_044=round(float(lead.mean()), 4), zu=m["zu"], dfirst=m["dfirst"])
        okw = reg <= 0.001 and abs(RA["ztop"][i] - 0.44) < 1e-4 and okp
        ok &= okw
        gate(f"P3B-OVL {w} line {LINES_[w]} on the 0.44-course band (z_under in (0.10,0.32] >= 95% of 0.05 samples; brim reach "
             f"d_first <= W - 0.18 = {m['reach']:.2f})", okw,
             f"L {L:.3f} z {RA['ztop'][i]:.2f} {res[w]['feat']} reg {reg:.4f}; band {m['band']:.3f}; z_under min/med/max "
             f"{m['zu']}; d_first min/med/max {m['dfirst']}")
    info("P3B-OVL-RULED (0.20, 0.44] RETIRED (FINAL-I I-1: it measured the wrong label); fraction kept as INFO",
         json.dumps({w: res[w]["info_retired_band_020_044"] for w in WINGS}))
    # controls (FINAL-I I-1): both lines moved 3.0 inboard / outward onto (0.32, 0.56]; the gate predicate itself, both lines
    cin, cout = {}, {}
    for w in WINGS:
        a, b = map(np.asarray, ends[w])
        n = _shift_dir(M, w, a, b)
        okc, m = ovl_test(M, w, sample(a - 3.0 * n, b - 3.0 * n))
        cin[w] = (okc, m)
        best = None
        for off in np.arange(0.05, 3.0001, 0.05):
            okc, m = ovl_test(M, w, sample(a + off * n, b + off * n))
            if best is None or m["up"] > best[2]["up"]:
                best = (round(float(off), 2), okc, m)
        cout[w] = best
    control("P3B-c OVL both lines moved 3.0 inboard (onto z_under <= 0.10)", all(v[0] for v in cin.values()),
            json.dumps({w: dict(band=m["band"], on_first=m["first"], zu=m["zu"], dfirst=m["dfirst"]) for w, (_, m) in cin.items()}))
    control("P3B-c OVL both lines moved outward onto z_under (0.32, 0.56] (offset with the most samples in that band)",
            all(v[1] for v in cout.values()),
            json.dumps({w: dict(offset=o, band=m["band"], on_032_056=m["up"], zu=m["zu"]) for w, (o, _, m) in cout.items()}))
    band_area = {w: round(float(((M[w]["Z"] > 0.10) & (M[w]["Z"] <= 0.32)).sum() * RES * RES), 1) for w in WINGS}
    old_area = {w: round(float(((M[w]["Z"] > 0.10) & (M[w]["Z"] <= 0.44)).sum() * RES * RES), 1) for w in WINGS}
    flat = {w: round(float(M[w]["first"].sum() * RES * RES), 1) for w in WINGS}
    thr = {f"{t:.2f}": {w: round(float((M[w]["Z"] <= t).sum() * RES * RES), 1) for w in WINGS} for t in (0.0, 0.02, 0.04, 0.06, 0.08, 0.10)}
    info("P3B-OVL datum check: CAD area with z_under <= t", json.dumps(thr))
    info("P3B-OVL areas", f"first-layer (z_under <= 0.10) {flat}; 0.44-course band (0.10,0.32] {band_area}; (0.10,0.44] {old_area} "
         f"(FINAL-I: supersedes the F6 5283 / 170.7 figures)")
    res_ctl = dict(inboard={w: m for w, (_, m) in cin.items()}, outward={w: dict(offset=o, **m) for w, (o, _, m) in cout.items()})
    # which course prints which underside height (deposit evidence, archive roads sampled every 0.2)
    dep = {}
    for w in WINGS:
        o = {v: k for k, v in RA["names"].items()}[w]
        for zc in (0.20, 0.44, 0.68, 0.92):
            m = (RA["obj"] == o) & (np.abs(RA["ztop"] - zc) < 1e-4) & ~P.feat_mask(RA, P.SKIP_TEST)
            pts = np.vstack([sample((RA["x0"][k], RA["y0"][k]), (RA["x1"][k], RA["y1"][k]), 0.2) for k in np.where(m)[0]])
            zu = zat(M[w]["Z"], M[w]["lo"], pts)
            zu = zu[np.isfinite(zu)]
            dep.setdefault(w, {})[f"{zc:.2f}"] = [round(float(np.percentile(zu, 99)), 3), round(float(zu.max()), 3)]
    info("P3B-OVL which course prints which underside height: z_under P99 / max under each course's model roads", json.dumps(dep))
    RES_J["overlay"] = dict(lines=res, band_area_010_032=band_area, area_010_044=old_area, first_area=flat, course_zunder=dep,
                            controls=res_ctl)
    fig_overlay(M, RA)
    return ok, M


def fig_overlay(M, RA, R=None, name="p3b_overlay.png"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(2, 1, figsize=(16, 9))
    for ax, w in zip(axs, WINGS):
        Z, lo = M[w]["Z"], M[w]["lo"]
        i = int(np.where(RA["line"] == LINES_[w])[0][0])
        xa, xb = sorted((RA["x0"][i], RA["x1"][i])); ya, yb = sorted((RA["y0"][i], RA["y1"][i]))
        x0, x1, y0, y1 = xa - 70, xb + 75, ya - 8, yb + 8
        i0, i1 = int((x0 - lo[0]) / RES), int((x1 - lo[0]) / RES); j0, j1 = int((y0 - lo[1]) / RES), int((y1 - lo[1]) / RES)
        i0, j0 = max(i0, 0), max(j0, 0)
        sub = Z[i0:i1, j0:j1]
        cls = np.full(sub.shape, np.nan)
        cls[np.isfinite(sub)] = 4
        cls[sub <= 0.80] = 3
        cls[sub <= 0.56] = 2
        cls[sub <= 0.32] = 1
        cls[sub <= 0.10] = 0
        ext = (lo[0] + i0 * RES, lo[0] + i1 * RES, lo[1] + j0 * RES, lo[1] + j1 * RES)
        from matplotlib.colors import ListedColormap
        ax.imshow(cls.T, origin="lower", extent=ext,
                  cmap=ListedColormap(["#cfd8dc", "#ff9800", "#e040fb", "#ffe082", "#eeeeee"]),
                  vmin=0, vmax=4, interpolation="nearest", aspect="equal")
        gx_ = lo[0] + np.arange(i0, i0 + sub.shape[0]) * RES; gy_ = lo[1] + np.arange(j0, j0 + sub.shape[1]) * RES
        ax.contour(gx_, gy_, np.where(np.isfinite(sub), sub, 9).T, levels=[0.10, 0.32], colors="k", linewidths=0.6,
                   linestyles="--")
        if R is not None:
            br = fix_mask(R, w, M)
            for k in np.where(br)[0]:
                ax.plot([R["x0"][k], R["x1"][k]], [R["y0"][k], R["y1"][k]], color="#1565c0", lw=0.4)
        ax.plot([RA["x0"][i], RA["x1"][i]], [RA["y0"][i], RA["y1"][i]], color="#d50000", lw=1.2,
                label=f"archive line {LINES_[w]} (z 0.44, {np.hypot(RA['x1'][i]-RA['x0'][i], RA['y1'][i]-RA['y0'][i]):.3f})")
        ax.set_xlim(x0, x1); ax.set_ylim(y0, y1)
        ax.set_title(f"{w} bed-frame CAD underside, coloured by the course that deposits it: grey <=0.10 (z0.20), orange "
                     f"(0.10,0.32] (z0.44), magenta (0.32,0.56] (z0.68), yellow (0.56,0.80] (z0.92); dashed = ruled CAD band "
                     f"edges of the 0.44-course site z_under 0.10 / 0.32 (FINAL-I I-1)" + (f"; blue = deposited {FIXNAME}" if R is not None else ""), fontsize=8)
        ax.legend(loc="upper right", fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=110)
    plt.close(fig)


# --------------------------------------------------------------------------------------------------------------- slice
def slice_():
    t0 = time.time()
    data = OUT / "bambu"
    if data.exists():
        shutil.rmtree(data)
    data.mkdir()
    env = os.environ.copy()
    env.update(TMPDIR=str(TMP) + "/", TMP=str(TMP), TEMP=str(TMP))
    log = OUT / "cli.log"
    with log.open("w") as fh:
        rc = subprocess.run([BS, "--datadir", str(data), "--debug", "2", "--arrange", "0", "--orient", "0", "--slice", str(PLATE),
                             "--export-3mf", str(GC), str(PRJ)], cwd=OUT, env=env, stdout=fh, stderr=subprocess.STDOUT,
                            timeout=3600).returncode
    for d in (TMP / "bamboo_model").glob("*"):
        if d.is_dir():
            try:
                d.rmdir()
            except OSError:
                pass
    shutil.rmtree(data, ignore_errors=True)
    inf = dict(rc=rc, t_start=t0, t_end=time.time(), project=str(PRJ), project_sha256=sha(PRJ), out=str(GC),
               sha256=sha(GC) if GC.exists() else None, log=str(log), log_sha256=sha(log))
    (OUT / "slice_info.json").write_text(json.dumps(inf, indent=2) + "\n")
    print("SLICE", json.dumps(inf), flush=True)
    return rc == 0


# ---------------------------------------------------------------------------------------------------------------- gate
def subset(R, keep):
    n = len(R["x0"])
    S = {k: (v[keep] if isinstance(v, np.ndarray) and v.shape[:1] == (n,) else v) for k, v in R.items()}
    return S


def wing_set(R):
    """rows that may back or be tested: E > 0 extrusions of the two wing objects in the wing tool; tower / custom / wipe / skirt
    rows out; Brim only at z <= 0.20."""
    wid = {v: k for k, v in R["names"].items() if v in WINGS}
    L = np.hypot(R["x1"] - R["x0"], R["y1"] - R["y0"])
    obj = np.isin(R["obj"], list(wid.values()))
    model = obj & ~P.feat_mask(R, P.SKIP_TEST)
    tool = int(np.bincount(R["tool"][model]).argmax())
    keep = obj & (R["E"] > 0) & (L > 1e-5) & (R["feat"] >= 0) & (R["tool"] == tool) \
        & ~P.feat_mask(R, ("Custom", "Prime tower", "Wipe", "Skirt")) \
        & ~(P.feat_mask(R, ("Brim",)) & (R["ztop"] > 0.2001))
    S = subset(R, keep)
    S["_wid"], S["_tool"] = wid, tool
    return S


def fix_mask(S, w, M):
    """rows of the variant's sacrificial fix for wing w: brim (z <= 0.20), support rows, or the lip roads (z 0.20 model roads whose
    midpoint lies off the CAD first-layer region)."""
    o = S["_wid"][w]
    if VARIANT == "brim":
        return (S["obj"] == o) & P.feat_mask(S, ("Brim",)) & (S["ztop"] <= 0.2001)
    if VARIANT == "fb1":
        return (S["obj"] == o) & P.feat_mask(S, P.SUPPORT_FEATS)
    mid = np.column_stack([(S["x0"] + S["x1"]) / 2, (S["y0"] + S["y1"]) / 2])
    zu = zat(M[w]["Z"], M[w]["lo"], mid)
    return (S["obj"] == o) & (np.abs(S["ztop"] - 0.20) < 1e-4) & ~P.feat_mask(S, P.SKIP_TEST) & ~(zu <= 0.10)


def site_mask(S, zc=0.44):
    return np.isin(S["obj"], list(S["_wid"].values())) & ~P.feat_mask(S, P.SKIP_TEST) & (np.abs(S["ztop"] - zc) < 1e-4)


def verdict(S, zc=0.44):
    runs = P.unbacked_runs(S, site_mask(S, zc))
    v = P.run_verdict(runs)
    return v, runs


# ---------------------------------------------------------------------------------------------- P3B-CURL (FINAL-I I-3)
def _hang(prev, runs):
    """max distance of the sample points of the long / not-both-anchored runs to the preceding-course footprint (lead flt.py)."""
    rr = [r for r in runs if r["run"] > 4.0 or not r["anchored_both"]]
    if not rr or prev.is_empty:
        return 0.0
    q = np.vstack([np.array(r["pts"], float) for r in rr])
    return float(sh.distance(prev, sh.points(q)).max())


def curl_measure(S, zlist=tuple(CURL_ARCH)):
    """per course zc: unbacked_runs on the wing model roads of zc (both wings), run_verdict, and the hang per wing against the same
    wing's capsule union at the preceding course zp (courses = unique z > 0 of the wing set)."""
    z = np.round(S["ztop"], 4)
    courses = [float(c) for c in np.unique(z[z > 0])]
    wid = S["_wid"]
    out = {}
    for zc in zlist:
        zp = courses[courses.index(round(zc, 4)) - 1]
        tm = np.isin(S["obj"], list(wid.values())) & ~P.feat_mask(S, P.SKIP_TEST) & (z == round(zc, 4))
        runs = P.unbacked_runs(S, tm)
        v = P.run_verdict(runs)
        prev = {w: P.capsule_union(S, (S["obj"] == o) & (z == zp)) for w, o in wid.items()}
        hw = {w: round(_hang(prev[w], [r for r in runs if r["obj"] == o]), 4) for w, o in wid.items()}
        out[zc] = dict(zp=zp, n_runs=v["n_runs"], n_long=v["n_long"], worst_run=v["worst_run"], n_floating=v["n_floating"],
                       worst_floating=v["worst_floating"], n_end_tip=v["n_end_tip"], hang=max(hw.values()), hang_by_wing=hw,
                       floating=[(r["feat"], r["run"], r["xy"]) for r in v["floating_examples"]],
                       runs=runs, _prev=prev)
    return out


def curl_tuple(m):
    """measured numbers at the ruled precision: (n_long, worst, n_floating, worst floating, tips, hang)."""
    return (m["n_long"], round(m["worst_run"], 2), m["n_floating"], round(m["worst_floating"], 2), m["n_end_tip"], round(m["hang"], 3))


def curl_verdict(m, zc, arch=None):
    nl, wr, nf, wf, nt, hg = (arch or CURL_ARCH)[zc]
    chk = dict(n_long=(m["n_long"], nl, m["n_long"] <= nl), worst=(m["worst_run"], wr + 0.5, m["worst_run"] <= wr + 0.5 + 1e-9),
               n_floating=(m["n_floating"], nf, m["n_floating"] <= nf),
               worst_floating=(m["worst_floating"], wf + 0.5, m["worst_floating"] <= wf + 0.5 + 1e-9),
               tips=(m["n_end_tip"], nt, m["n_end_tip"] <= nt), hang=(round(m["hang"], 4), round(hg + 0.05, 3), m["hang"] <= hg + 0.05 + 1e-9))
    ok = all(c[2] for c in chk.values())
    txt = f"course {zc:.2f} (prev {m['zp']:.2f}): " + "; ".join(f"{k} {a} <= {b} {'ok' if c else 'OVER'}" for k, (a, b, c) in chk.items())
    txt += f"; hang by wing {m['hang_by_wing']}"
    if m["n_floating"]:
        txt += f"; floating {m['floating'][:3]}"
    return ok, txt


def curl_offset_worst(S, meas, zc, feat, off):
    """CURL control (b), synthetic: the worst feat run of course zc (long or not-both-anchored; worst = the largest hang, the clause
    the control exercises) is offset `off` outward - a parallel offset (shapely offset_curve) to the side away from the
    preceding-course footprint; hang re-measured, every other number of the archive kept (lead: hang ~1.92)."""
    m = dict(meas[zc])
    wid_r = {o: w for w, o in S["_wid"].items()}
    cand = [r for r in m["runs"] if r["feat"] == feat and (r["run"] > 4.0 or not r["anchored_both"])]
    own = [float(sh.distance(m["_prev"][wid_r[r["obj"]]], sh.points(np.array(r["pts"], float))).max()) for r in cand]
    k0 = int(np.argmax(own))
    r0 = cand[k0]
    w = wid_r[r0["obj"]]
    prev = m["_prev"][w]
    ln = LineString(np.array(r0["pts"], float))
    sides = [sh.get_coordinates(ln.offset_curve(s * off)) for s in (1.0, -1.0)]
    qq = max(sides, key=lambda c: float(sh.distance(prev, sh.points(c)).mean()))
    r1 = dict(r0, pts=qq.tolist())
    runs = [r1 if r is r0 else r for r in m["runs"]]
    hw = dict(m["hang_by_wing"])
    hw[w] = round(_hang(prev, [r for r in runs if r["obj"] == r0["obj"]]), 4)
    m.update(runs=runs, hang=max(hw.values()), hang_by_wing=hw,
             offset_run=f"{w} {feat} run {r0['run']} at {r0['xy']}, own hang {own[k0]:.3f}")
    return m


# ---------------------------------------------------------------------------------- FINAL-K: P3B-CURL v2 + CURL-LEN + P3B-ZONE (C31 meshes)
ARCH_C31D = ROOT / "build/run55p3i"           # FINAL-I primary on the surrogate meshes (plate 3 SHA 5025afa0): the CURL v2 datum slice
ARCH_C31_GC = ARCH_C31D / "p3brim.gcode.3mf"
# FINAL-K K-2 datum: the archive 5025afa0 clipped with the same 2.0 zone (kclip_d2.0.log): (n_long, worst, n_float, worst float, tips, hang)
CURL_ARCH_C31 = {0.68: (14, 139.92, 1, 9.89, 0, 1.617), 0.92: (12, 126.40, 0, 0.00, 0, 1.613)}
ZONE_DIL = 2.0                                # K-2 dilation (measured reach of the lost inboard anchor); NEVER > 2.0
ZONE_AREA_MAX, ZONE_COMP_MAX, ZONE_MORT_NEAR = 260.0, 85.0, 3.0
CURL_LEN = {0.92: (125.0, 12.0), 0.68: (138.5, 1.5)}       # LE outer wall per wing: out-of-zone length >= , in-zone share <=
ZONE_COURSES = (0.68, 0.92, 1.16)
ZA = dict(n_float=4, worst=8.05, hang=2.23, n_dab=2, le_hang=2.44, tips=0)  # K-3 Z-a
ZB = dict(n_float=0, hang=0.60)                                              # K-3 Z-b (course 1.16)
ZD_LE_HANG = 1.761                                                           # K-3 Z-d: LE in-zone samples above the FINAL-I bound
ZE_MAX = 9.0     # K-3 Z-e (FINAL-N N-3): every anchored le-False zone row: in-zone polyline length (run_in) <= 9.0; ZE_LE retired
PYROOT_NEAR = 0.30                                                           # K-3 Z-d pylon-root footprint: faces within 0.30 of the wing
# FINAL-M M-2 Z-dR (replaces the strict Z-d, named residual R-P3-ZD): outside samples within 0.70 of the fine footprint, outside polyline
# per wing <= 4.00, outside hang floater / dab <= 1.667 (FINAL-I 1.617 + 0.05) and LE <= 2.44 (the Z-a bound), on course 0.92 only.
ZDR = dict(dist=0.70, length=4.00, hang_float=1.667, hang_le=2.44, course=0.92)


def _wing_mesh(prj, nm):
    import trimesh
    import c31m3f as X
    d = X.bed_parts(prj, PLATE)[nm]
    return trimesh.util.concatenate([trimesh.Trimesh(v, f) for v, f in d.values()])


def _first_hit(m, xs, ys):
    o = np.c_[xs, ys, np.full(len(xs), -1.0)]
    d = np.tile([0, 0, 1.0], (len(xs), 1))
    loc, ir, _ = m.ray.intersects_location(o, d, multiple_hits=True)
    z = np.full(len(xs), np.nan)
    for p, i in zip(loc, ir):
        if np.isnan(z[i]) or p[2] < z[i]:
            z[i] = p[2]
    return z


_CORE = {}


def cad_diff_zone(trial_prj, arch_prj, dil=ZONE_DIL):
    """FINAL-K K-2 zone per wing on the P3 bed: core = c31f8curl l.53-55 recipe (first hit from below differs by > 0.10, or material in
    one mesh only, with z < 1.2 on either; 0.25 sampling; each sample a 0.1775 disc), dilated `dil`."""
    from shapely import geometry as sg
    from shapely.ops import unary_union
    key = (str(trial_prj), str(arch_prj))
    if key not in _CORE:
        cores = {}
        for w in WINGS:
            mt, ma = _wing_mesh(trial_prj, w), _wing_mesh(arch_prj, w)
            lo, hi = mt.bounds[0], mt.bounds[1]
            gx, gy = np.meshgrid(np.arange(lo[0], hi[0], 0.25), np.arange(lo[1], hi[1], 0.25))
            xs, ys = gx.ravel(), gy.ravel()
            zt, za = _first_hit(mt, xs, ys), _first_hit(ma, xs, ys)
            diff = (np.isnan(zt) != np.isnan(za)) | (np.abs(np.nan_to_num(zt, nan=99) - np.nan_to_num(za, nan=99)) > 0.10)
            diff &= (np.nan_to_num(zt, nan=0) < 1.2) | (np.nan_to_num(za, nan=0) < 1.2)
            cores[w] = unary_union([sg.Point(x, y).buffer(0.125 * 1.42, 4) for x, y in zip(xs[diff], ys[diff])])
        _CORE[key] = cores
    return {w: c.buffer(dil) for w, c in _CORE[key].items()}


def _comps(g):
    return [c for c in (g.geoms if hasattr(g, "geoms") else [g]) if not c.is_empty]


def clip_runs(runs, zone_of):
    """FINAL-K per-sample clipping: samples inside the zone are removed; the run keeps its out-of-zone length (run), its out-of-zone
    samples and its FULL-RUN anchoring flags (no floating ends are created); a run wholly inside the zone leaves CURL (-> ZONE)."""
    out = []
    for r in runs:
        p = np.array(r["pts"], float)
        z = zone_of(r)
        if len(p) < 2:
            if not sh.contains_xy(z, p[:, 0], p[:, 1]).all():
                out.append(dict(r, run_full=r["run"], run_in=0.0))
            continue
        mid = (p[1:] + p[:-1]) / 2
        L = np.hypot(*np.diff(p, axis=0).T)
        ins = sh.contains_xy(z, mid[:, 0], mid[:, 1])
        rin, rout = float(L[ins].sum()), float(L[~ins].sum())
        tot = rin + rout
        k = r["run"] / tot if tot > 0 else 1.0                  # pts are a subsample (ends kept): scale to the run length
        rin, rout = rin * k, rout * k
        keep = p[~sh.contains_xy(z, p[:, 0], p[:, 1])]
        if rout <= 1e-6 or not len(keep):
            continue
        out.append(dict(r, run=round(rout, 4), run_full=r["run"], run_in=round(rin, 4), pts=keep.tolist()))
    return out


def drop_runs(runs, zone_of):
    """the REJECTED option-A rule (old c31f8curl l.82): a whole run is dropped if any sample lies in the zone (control c2 only)."""
    return [r for r in runs if not sh.contains_xy(zone_of(r), *np.array(r["pts"], float)[:, :2].T).any()]


def le_wall(runs, o):
    """the LE outer wall of wing object o on a course: its longest Outer wall run (full measure)."""
    c = [r for r in runs if r["obj"] == o and r["feat"] == "Outer wall"]
    return max(c, key=lambda r: r.get("run_full", r["run"])) if c else None


def curl_v2(m_full, S, zones, rule="clip"):
    """CURL v2 on the full measure m_full (curl_measure): per course the clipped runs, run_verdict, hang on the out-of-zone samples
    against the same wing's previous course, and the CURL-LEN numbers of the LE outer wall per wing."""
    inv = {o: w for w, o in S["_wid"].items()}
    zone_of = lambda r: zones[inv[r["obj"]]]  # noqa: E731
    out = {}
    for zc, mm in m_full.items():
        cr = clip_runs(mm["runs"], zone_of) if rule == "clip" else drop_runs(mm["runs"], zone_of)
        v = P.run_verdict(cr)
        hw = {w: round(_hang(mm["_prev"][w], [r for r in cr if r["obj"] == o]), 4) for w, o in S["_wid"].items()}
        le = {}
        for w, o in S["_wid"].items():
            full = le_wall(mm["runs"], o)
            kept = [r for r in cr if full is not None and r["obj"] == o and r["feat"] == "Outer wall"
                    and abs(r.get("run_full", r["run"]) - full["run"]) < 1e-9 and r["xy"] == full["xy"]]
            le[w] = dict(full=round(full["run"], 3) if full else 0.0, out=round(kept[0]["run"], 3) if kept else 0.0,
                         inzone=round(kept[0].get("run_in", 0.0), 3) if kept else round(full["run"], 3) if full else 0.0)
        out[zc] = dict(zp=mm["zp"], n_runs=v["n_runs"], n_long=v["n_long"], worst_run=v["worst_run"], n_floating=v["n_floating"],
                       worst_floating=v["worst_floating"], n_end_tip=v["n_end_tip"], hang=max(hw.values()), hang_by_wing=hw,
                       floating=[(r["feat"], r["run"], r["xy"]) for r in v["floating_examples"]], runs=cr, _prev=mm["_prev"], le=le)
    return out


def curl_len_verdict(m2):
    chk, ok = {}, True
    for zc, (lmin, smax) in CURL_LEN.items():
        for w, d in m2[zc]["le"].items():
            o = d["out"] >= lmin - 1e-9 and d["inzone"] <= smax + 1e-9
            ok &= o
            chk[f"{zc:.2f} {w}"] = f"out {d['out']} >= {lmin}, in-zone {d['inzone']} <= {smax} {'ok' if o else 'OVER'}"
    return ok, "; ".join(f"{k}: {v}" for k, v in chk.items())


def bed_xform(nm):
    """(R, t) of kit object nm on the P3 bed (FINAL-I surrogate pose: yaw x kit print rotation, bbox min = the surrogate's)."""
    import c31m3f as X
    geo = json.loads((MESHES / "geometry.json").read_text())
    yaw = json.loads((SRC.parent / "placement.json").read_text())
    R = X.rz(yaw[nm]["yaw"]) @ np.array(geo["rotations"][nm])[:3, :3]
    sv = np.vstack([v for v, _ in X.bed_parts(SRC, PLATE)[nm].values()])
    _, t = X.c31_bed_parts(MESHES, nm, R, sv.min(0))
    return R, t


def mortise_footprints():
    """K-2 / Z-c: the build.py l.1597 'pylon mortise' box per engine on its host wing (keyx +/- 2.02 x y +/- 1.09, z bottom - 0.4 ..
    mtop, C29 units; geometry.json joint: centre = (keyx, y, bottom + depth/2), opening 4.04 x 2.18), scaled by the kit factor S and
    mapped to the P3 bed with the wing's pose; footprint = convex hull of the 8 projected corners.  {wing: [(engine, polygon)]}"""
    import c30geo as Gk
    geo = json.loads((MESHES / "geometry.json").read_text())
    out = {w: [] for w in WINGS}
    xf = {w: bed_xform(w) for w in WINGS}
    for j in geo["joints"]:
        if not j["part"].startswith("Engine_"):
            continue
        w = j["host"]
        cx, cy, cz = j["center"]
        hx, hy = j["opening"][0] / 2, j["opening"][1] / 2
        z0, z1 = cz - j["depth"] / 2 - 0.4, cz + j["depth"] / 2
        C = np.array([(x, y, z) for x in (cx - hx, cx + hx) for y in (cy - hy, cy + hy) for z in (z0, z1)]) * Gk.S
        R, t = xf[w]
        B = C @ R.T + t
        out[w].append((j["part"], sh.convex_hull(sh.multipoints(B[:, :2]))))
    return out


def pylon_root_footprints():
    """K-3 Z-d: the assembled pylon surface within 0.30 of the host wing, mapped to the P3 bed with the wing's pose and projected
    (no dilation).  Tessellation-independent: engine faces with a vertex within 1.0 of the wing are subdivided to edges <= 0.10 and
    each sub-face is kept when its centroid lies within 0.30 of the wing (c31zdprobe 'fine': L/R equal 52.44 mm2; the raw-face
    centroid test was mesh-dependent - L 53.09 / R 51.31 - and the any-vertex test pulls in whole large faces, 115.8).  {wing: polygon}"""
    import trimesh
    import c31m3f as X
    out = {}
    for w in WINGS:
        R, t = bed_xform(w)
        wsl, _ = X.kit_slots(MESHES, w)
        wm = trimesh.util.concatenate([trimesh.Trimesh(v, f) for v, f in wsl.values()])
        lo, hi = wm.bounds
        tris = []
        for e in ("In", "Out"):
            esl, _ = X.kit_slots(MESHES, f"Engine_{w[-1]}_{e}")
            em = trimesh.util.concatenate([trimesh.Trimesh(v, f) for v, f in esl.values()])
            V = em.vertices
            vi = np.flatnonzero(np.all((V >= lo - 1.5) & (V <= hi + 1.5), axis=1))
            _, d, _ = trimesh.proximity.closest_point(wm, V[vi])
            ok = np.zeros(len(V), bool)
            ok[vi[d <= 1.0]] = True
            f0 = np.flatnonzero(ok[em.faces].any(axis=1))
            v2, f2 = trimesh.remesh.subdivide_to_size(V, em.faces[f0], max_edge=0.10)
            m2 = trimesh.Trimesh(v2, f2, process=False)
            _, d2, _ = trimesh.proximity.closest_point(wm, m2.triangles_center)
            T = m2.triangles[d2 <= PYROOT_NEAR] @ R.T + t
            tris += [sh.Polygon(tr[:, :2]) for tr in T if sh.Polygon(tr[:, :2]).area > 1e-12]
        out[w] = sh.union_all(tris).buffer(0) if tris else sh.Polygon()
    return out


def zone_rows(m_full, S, zones, courses=ZONE_COURSES):
    """K-3: FULL-course runs (anchoring from the full measure) with any sample in the zone; per run the in-zone hang (max distance of
    the in-zone samples to the same wing's previous course), all samples, and whether it is the wing's LE outer wall."""
    inv = {o: w for w, o in S["_wid"].items()}
    rows = []
    for zc in courses:
        mm = m_full[zc]
        les = {o: le_wall(mm["runs"], o) for o in S["_wid"].values()}
        for r in mm["runs"]:
            w = inv[r["obj"]]
            p = np.array(r["pts"], float)
            ins = sh.contains_xy(zones[w], p[:, 0], p[:, 1])
            if not ins.any():
                continue
            d = sh.distance(mm["_prev"][w], sh.points(p[ins]))
            dz = sh.distance(mm["_prev"][w], sh.points(p))
            rows.append(dict(z=zc, wing=w, feat=r["feat"], run=float(r["run"]), run_in=_seglen(p, ins), anchored=bool(r["anchored_both"]),
                             tip=bool(r.get("end_tip")), hang=float(d.max()), pts=p, ins=ins, hang_pts=dz,
                             le=les[r["obj"]] is r, xy=[round(float(v), 2) for v in p[ins][int(np.argmax(d))]]))
    return rows


def synth_in(r, L, zones):
    """FINAL-N N-3 control fixture: an anchored non-LE row whose polyline runs forth and back along r's in-zone samples until its
    length is L (every sample re-tested against the zone; run_in recomputed by _seglen)."""
    base = r["pts"][r["ins"]]
    seg = np.hypot(*(np.diff(base, axis=0).T))
    pts, tot, fwd = [base[0]], 0.0, True
    while tot < L - 1e-9:
        seq = base if fwd else base[::-1]
        sq = seg if fwd else seg[::-1]
        for k in range(1, len(seq)):
            d = sq[k - 1]
            if tot + d >= L:
                a = seq[k - 1] + (seq[k] - seq[k - 1]) * ((L - tot) / d)
                pts.append(a); tot = L
                break
            pts.append(seq[k]); tot += d
        fwd = not fwd
    P_ = np.array(pts, float)
    ins = sh.contains_xy(zones[r["wing"]], P_[:, 0], P_[:, 1])
    return dict(r, pts=P_, ins=ins, hang_pts=np.zeros(len(P_)), run=float(tot), run_in=_seglen(P_, ins), anchored=True, le=False)


def shift_in(r, target, zones, step=4, grid=0.4):
    """FINAL-N N-3 ZE-c3t fixture (translation only, D-C31-N3-1 evidence): every `step`-th row sample is placed on every `grid` node
    inside each zone component; returns the placement with the largest in-zone length (CURL v2 clip) found, or the first one that
    reaches `target`.  On the 05186e19 / e5171378 frame the 58.322 Wing_L wall tops out at 9.650 (zone components 6.83 x 12.66 and
    6.48 x 6.12 mm, minimum rotated rectangles), so a pure translation cannot put 10.0 of it in the zone."""
    import shapely
    Z = zones[r["wing"]]
    shapely.prepare(Z)
    P0 = np.asarray(r["pts"], float)
    best = (-1.0, None, None)
    for Cp in sorted(getattr(Z, "geoms", [Z]), key=lambda g: -g.area):
        x0, y0, x1, y1 = Cp.bounds
        gx, gy = np.meshgrid(np.arange(x0, x1, grid), np.arange(y0, y1, grid))
        G = np.c_[gx.ravel(), gy.ravel()]
        G = G[sh.contains_xy(Cp, G[:, 0], G[:, 1])]
        for k in range(0, len(P0), step):
            for g in G:
                P_ = P0 + (g - P0[k])
                ins = sh.contains_xy(Z, P_[:, 0], P_[:, 1])
                L = _seglen(P_, ins)
                if L > best[0]:
                    best = (L, P_, ins)
                    if L >= target:
                        break
            if best[0] >= target:
                break
    L, P_, ins = best
    t = P_[0] - P0[0]
    return dict(r, pts=P_, ins=ins, run_in=L, _shift=[round(float(v), 3) for v in t], _rot=0.0)


def place_in(r, target, zones, dth=np.r_[0.0, np.repeat(np.arange(1.0, 15.5, 1.0), 2) * np.tile([1, -1], 15)], step=4,
             offs=np.arange(-3.0, 3.001, 0.125)):
    """FINAL-N N-3 ZE-c3 fixture, rigid (D-C31-N3-1): the whole row is rotated about its own sample centroid so that its principal
    direction lies along the long axis of the largest zone component (then +-1 deg steps), and translated so that every `step`-th
    sample sits on the component centroid offset along the axis normal by `offs`; the first placement reaching `target` is then
    bisected along the normal toward the component edge so the in-zone length ends within 0.05 above `target`.  The row keeps its
    shape and length (a rigid motion); only its pose changes."""
    import shapely
    Z = zones[r["wing"]]
    shapely.prepare(Z)
    Cp = max(getattr(Z, "geoms", [Z]), key=lambda g: g.area)
    P0 = np.asarray(r["pts"], float)
    m0 = P0.mean(axis=0)
    w_, V_ = np.linalg.eigh(np.cov((P0 - m0).T))
    d_row = V_[:, int(np.argmax(w_))]
    q = np.array(Cp.minimum_rotated_rectangle.exterior.coords)[:3]
    e1, e2 = q[1] - q[0], q[2] - q[1]
    ax = e1 if np.hypot(*e1) >= np.hypot(*e2) else e2
    ax = ax / np.linalg.norm(ax)
    th0 = np.degrees(np.arctan2(ax[1], ax[0]) - np.arctan2(d_row[1], d_row[0]))
    c = np.array(Cp.centroid.coords[0])
    nn = np.array([-ax[1], ax[0]])

    def L_of(P_):
        ins = sh.contains_xy(Z, P_[:, 0], P_[:, 1])
        return _seglen(P_, ins), ins
    for d in dth:
        th = np.radians(th0 + d)
        Rm = np.array([[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]])
        Pr = (P0 - m0) @ Rm.T + m0
        for k in range(0, len(Pr), step):
            for o in offs:
                base = c - Pr[k]
                if L_of(Pr + base + nn * o)[0] < target:
                    continue
                lo, hi = o, o + (np.sign(o) if o else 1.0) * 6.0
                for _ in range(60):
                    if abs(hi - lo) < 1e-5:
                        break
                    mid = (lo + hi) / 2
                    if L_of(Pr + base + nn * mid)[0] >= target:
                        lo = mid
                    else:
                        hi = mid
                P_ = Pr + base + nn * lo
                L, ins = L_of(P_)
                if target <= L <= target + 0.05:
                    t = P_.mean(axis=0) - m0
                    return dict(r, pts=P_, ins=ins, run_in=L, _shift=[round(float(v), 3) for v in t],
                                _rot=round(float((th0 + d + 180.0) % 360.0 - 180.0), 2))
    raise AssertionError(("ZE-c3: no rigid placement reaches", target))


def _seglen(P_, m):
    """polyline length of the samples flagged m (consecutive pairs both flagged; FINAL-M mzd.py seglen)"""
    L = np.hypot(*(np.diff(P_, axis=0).T))
    return float(L[m[:-1] & m[1:]].sum()) if len(P_) > 1 else 0.0


def zone_dr(fl, dab, le, pyroot, zdr=None):
    """FINAL-M M-2 Z-dR on the Z-d sample set (every floater / dab sample; every LE in-zone sample with hang > ZD_LE_HANG): each sample
    lies inside the fine pylon-root footprint or meets Z-dR1 distance <= 0.70, Z-dR2 outside polyline per wing <= 4.00, Z-dR3 outside
    hang floater / dab <= 1.667, LE <= 2.44, Z-dR4 course 0.92 only.  Returns (ok, detail with the strict Z-d count as INFO)."""
    Z = dict(ZDR, **(zdr or {}))
    sets = [(r, np.ones(len(r["pts"]), bool), "floater/dab") for r in fl + dab]
    sets += [(r, r["ins"] & (r["hang_pts"] > ZD_LE_HANG), "LE") for r in le]
    recs, wl, strict = [], {}, 0
    ok1 = ok3 = ok4 = True
    for r, sel, kind in sets:
        if not sel.any():
            continue
        P_, w = r["pts"], r["wing"]
        outm = sel & ~sh.contains_xy(pyroot[w], P_[:, 0], P_[:, 1])
        if not outm.any():
            continue
        strict += 1
        dist = sh.distance(pyroot[w], sh.points(P_[outm]))
        L = _seglen(P_, outm)
        wl[w] = wl.get(w, 0.0) + L
        hb = Z["hang_le"] if kind == "LE" else Z["hang_float"]
        hng = float(np.asarray(r["hang_pts"])[outm].max())
        o1, o3, o4 = float(dist.max()) <= Z["dist"] + 1e-9, hng <= hb + 1e-9, abs(r["z"] - Z["course"]) < 1e-6
        ok1, ok3, ok4 = ok1 and o1, ok3 and o3, ok4 and o4
        recs.append(dict(wing=w, z=r["z"], kind=kind, feat=r["feat"], run=round(r["run"], 3), n_out=int(outm.sum()),
                         n_sel=int(sel.sum()), out_len=round(L, 3), max_dist=round(float(dist.max()), 3),
                         p50_dist=round(float(np.median(dist)), 3), hang_out=round(hng, 3), hang_bound=hb,
                         ok=dict(dR1=o1, dR3=o3, dR4=o4)))
    ok2 = all(v <= Z["length"] + 1e-9 for v in wl.values())
    det = dict(dR1=f"max distance {max([x['max_dist'] for x in recs], default=0.0)} <= {Z['dist']} {'ok' if ok1 else 'OVER'}",
               dR2=f"outside length per wing {({w: round(v, 3) for w, v in wl.items()})} <= {Z['length']} {'ok' if ok2 else 'OVER'}",
               dR3=f"outside hang floater/dab <= {Z['hang_float']}, LE <= {Z['hang_le']} {'ok' if ok3 else 'OVER'}",
               dR4=f"outside samples on course {Z['course']} only (courses {sorted({x['z'] for x in recs})}) {'ok' if ok4 else 'OVER'}",
               strict_zd_info=f"{strict} runs with samples outside the footprint (strict Z-d all-inside {'met' if not strict else 'not met'})",
               rows=recs)
    return ok1 and ok2 and ok3 and ok4, det


def zone_verdict(rows, mort, pyroot, zb_course=1.16, zdr=None):
    """K-3 Z-a .. Z-e on the zone rows; mort {wing: [(eng, poly)]}, pyroot {wing: poly}.  FINAL-M: "d" is Z-dR (zone_dr)."""
    fl = [r for r in rows if not r["anchored"] and not r["tip"] and r["run"] >= BW]
    dab = [r for r in rows if not r["anchored"] and not r["tip"] and r["run"] < BW]
    le = [r for r in rows if r["le"]]
    za = dict(n_float=len(fl), worst=round(max([r["run"] for r in fl], default=0.0), 3),
              hang=round(max([r["hang"] for r in fl], default=0.0), 3), n_dab=len(dab),
              le_hang=round(max([r["hang"] for r in le], default=0.0), 3), tips=sum(r["tip"] for r in rows))
    oka = (za["n_float"] <= ZA["n_float"] and za["worst"] <= ZA["worst"] + 1e-9 and za["hang"] <= ZA["hang"] + 1e-9
           and za["n_dab"] <= ZA["n_dab"] and za["le_hang"] <= ZA["le_hang"] + 1e-9 and za["tips"] <= ZA["tips"])
    rb = [r for r in rows if abs(r["z"] - zb_course) < 1e-6]
    zb = dict(course=zb_course, n_float=sum(not r["anchored"] for r in rb),
              hang=round(max([r["hang"] for r in rb if r["run"] >= BW], default=0.0), 3))
    okb = zb["n_float"] <= ZB["n_float"] and zb["hang"] <= ZB["hang"] + 1e-9
    bad_c = []
    for r in fl + dab:
        P_ = r["pts"]
        for e, poly in mort[r["wing"]]:
            n = int(sh.contains_xy(poly, P_[:, 0], P_[:, 1]).sum())
            if n:
                bad_c.append((r["wing"], r["z"], r["feat"], round(r["run"], 3), e, n))
    okd, dd = zone_dr(fl, dab, le, pyroot, zdr)
    # FINAL-N N-3: Z-e by LE identity (le_wall), not by length: every anchored non-LE zone row, in-zone length <= ZE_MAX; exactly one
    # LE row per wing per course
    ne = [r for r in rows if r["anchored"] and not r["le"]]
    top = max(ne, key=lambda r: r["run_in"]) if ne else None
    nle = {f"{w} {zc:.2f}": sum(1 for r in rows if r["le"] and r["wing"] == w and abs(r["z"] - zc) < 1e-6)
           for zc in sorted({r["z"] for r in rows}) for w in WINGS}
    ze = dict(worst=round(top["run_in"], 3) if top else 0.0, at=top["xy"] if top else None,
              worst_row=dict(z=top["z"], wing=top["wing"], feat=top["feat"], run=round(top["run"], 3)) if top else None,
              n_nonle=len(ne), le_rows=nle)
    oke = ze["worst"] <= ZE_MAX + 1e-9 and all(v == 1 for v in nle.values())
    return dict(a=(oka, za), b=(okb, zb), c=(not bad_c, bad_c[:6]), d=(okd, dd), e=(oke, ze))


def zone_legit(zones, mort):
    tot = sum(z.area for z in zones.values())
    comps, ok = [], tot <= ZONE_AREA_MAX
    for w, z in zones.items():
        for c in _comps(z):
            dm = min(float(c.distance(p)) for _, p in mort[w])
            o = c.area <= ZONE_COMP_MAX and dm <= ZONE_MORT_NEAR
            ok &= o
            comps.append(dict(wing=w, bounds=[round(v, 2) for v in c.bounds], area=round(c.area, 2), d_mortise=round(dm, 3), ok=o))
    return ok, dict(total=round(tot, 2), comps=comps)


def mirror_residual():
    """K-0 INFO: C31 L/R pylon-mortise mirror residual.  Kit frame: Wing_R mirrored y -> -y against Wing_L; first hit from below
    (aircraft +z rays) on a 0.25 grid in a 16 x 10 window around each mortise centre; area with |dz| > 0.10 (or material in one)."""
    import trimesh
    import c31m3f as X
    import c30geo as Gk
    geo = json.loads((MESHES / "geometry.json").read_text())
    ml = trimesh.util.concatenate([trimesh.Trimesh(v, f) for v, f in X.kit_slots(MESHES, "Wing_L")[0].values()])
    mr = trimesh.util.concatenate([trimesh.Trimesh(v * [1, -1, 1], f[:, ::-1]) for v, f in X.kit_slots(MESHES, "Wing_R")[0].values()])
    out = {}
    for j in geo["joints"]:
        if not j["part"].startswith("Engine_L"):
            continue
        cx, cy = j["center"][0] * Gk.S, j["center"][1] * Gk.S
        gx, gy = np.meshgrid(np.arange(cx - 8, cx + 8, 0.25), np.arange(cy - 5, cy + 5, 0.25))
        xs, ys = gx.ravel(), gy.ravel()
        zmin = min(ml.bounds[0][2], mr.bounds[0][2]) - 2
        za = _first_hit(trimesh.Trimesh(ml.vertices - [0, 0, zmin], ml.faces), xs, ys)
        zb = _first_hit(trimesh.Trimesh(mr.vertices - [0, 0, zmin], mr.faces), xs, ys)
        diff = (np.isnan(za) != np.isnan(zb)) | (np.abs(np.nan_to_num(za, nan=99) - np.nan_to_num(zb, nan=99)) > 0.10)
        both = ~np.isnan(za) & ~np.isnan(zb)
        out[j["part"][7:]] = dict(area_mm2=round(float(diff.sum()) * 0.0625, 3),
                                  max_dz=round(float(np.nanmax(np.abs(za[both] - zb[both]))), 3) if both.any() else None)
    return out


# ------------------------------------------------------------------------------- FINAL-K K-5 fb1 (inboard support enforcer)
def kfb1_enforcer_polys(z1, mort):
    """K-5 fb1 enforcer footprint per wing: the INBOARD components of the core zone at dilation 1.0 (nearer the inboard than the
    outboard mortise and within ZONE_MORT_NEAR of it) minus every mortise footprint + 0.30."""
    out = {}
    for w in WINGS:
        md = dict(mort[w])
        mi, mo = md[f"Engine_{w[-1]}_In"], md[f"Engine_{w[-1]}_Out"]
        comps = [c for c in _comps(z1[w]) if c.distance(mi) <= ZONE_MORT_NEAR and c.distance(mi) < c.distance(mo)]
        cut = sh.union_all([p.buffer(KFB1_MORT, quad_segs=16) for _, p in mort[w]])
        out[w] = sh.union_all(comps).difference(cut).buffer(0) if comps else sh.Polygon()
    return out


def prep_kfb1():
    """add one support_enforcer part per wing (bed-frame prism, z 0 .. KFB1_Z1) to the brim project and set KFB1_SET on the two
    wing objects; every other byte of input_brim.3mf is kept (checked)."""
    import uuid
    import c31m3f as X
    z1 = cad_diff_zone(PRJ_BRIM, ARCH_C31D / "input_brim.3mf", KFB1_DIL)
    mort = mortise_footprints()
    enf = kfb1_enforcer_polys(z1, mort)
    geo = {w: _prism(enf[w], 0.0, KFB1_Z1) for w in WINGS}
    objs = {o["name"]: o for o in X.plate_objects(PRJ_BRIM, PLATE)}
    with zipfile.ZipFile(PRJ_BRIM) as z:
        names = {e: z.read(e) for e in z.namelist()}
    cfg = ET.fromstring(names["Metadata/model_settings.config"])
    root = ET.fromstring(names["3D/3dmodel.model"])
    cobj = {o.get("id"): o for o in cfg.findall("object")}
    robj = {o.get("id"): o for o in root.iter(X.NS3 + "object")}
    added = {}
    for w in WINGS:
        o = objs[w]
        V, F = geo[w]
        path = o["comps"][0]["path"]
        sub_root = ET.fromstring(names[path])
        used = {int(e.get("id")) for e in sub_root.iter(X.NS3 + "object")} | {int(k) for k in robj} | \
               {int(p.get("id")) for ob in cfg.findall("object") for p in ob.findall("part")}
        new_id = max(used) + 1
        Vl = X.from_bed(V, X.tf3(""), o["T"], o["org"])
        res = sub_root.find(X.NS3 + "resources")
        mo = ET.SubElement(res, X.NS3 + "object", {"id": str(new_id), X.NSP + "UUID": str(uuid.uuid4()), "type": "model"})
        ET.SubElement(mo, X.NS3 + "mesh")
        X._mesh_xml(mo, Vl, F)
        names[path] = ET.tostring(sub_root, encoding="utf-8", xml_declaration=True)
        ET.SubElement(robj[o["oid"]].find(X.NS3 + "components"), X.NS3 + "component",
                      {X.NSP + "path": "/" + path, "objectid": str(new_id), X.NSP + "UUID": str(uuid.uuid4()),
                       "transform": "1 0 0 0 1 0 0 0 1 0 0 0"})
        ob = cobj[o["oid"]]
        pe = ET.SubElement(ob, "part", id=str(new_id), subtype="support_enforcer")
        ET.SubElement(pe, "metadata", key="name", value=f"p3_kfb1_{w}")
        ET.SubElement(pe, "metadata", key="matrix", value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1")
        ET.SubElement(pe, "mesh_stat", face_count=str(len(F)), edges_fixed="0", degenerate_facets="0", facets_removed="0",
                      facets_reversed="0", backwards_edges="0")
        for kk, vv in KFB1_SET.items():
            for m in [m for m in ob.findall("metadata") if m.get("key") == kk]:
                ob.remove(m)
            ob.insert(1, ET.Element("metadata", key=kk, value=vv))
        added[w] = dict(part=new_id, path=path, area_mm2=round(enf[w].area, 3), nF=len(F),
                        bed_bbox=[np.round(V.min(0), 3).tolist(), np.round(V.max(0), 3).tolist()])
    names["3D/3dmodel.model"] = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    names["Metadata/model_settings.config"] = ET.tostring(cfg, encoding="utf-8", xml_declaration=True)
    with zipfile.ZipFile(PRJ, "w", zipfile.ZIP_DEFLATED, compresslevel=3) as zo:
        for e, b in names.items():
            zo.writestr(e, b)
    # verify: wing / engine normal parts byte-equal in the bed frame; the enforcer round-trips; only the wing objects' support keys change
    with zipfile.ZipFile(PRJ_BRIM) as a, zipfile.ZipFile(PRJ) as b:
        diff = sorted(e for e in a.namelist() if a.read(e) != b.read(e))
        ca = ET.fromstring(a.read("Metadata/model_settings.config")); cb = ET.fromstring(b.read("Metadata/model_settings.config"))
    pa, pb = X.bed_parts(PRJ_BRIM, PLATE), X.bed_parts(PRJ, PLATE)
    same = set(pa) == set(pb) and all(set(pa[n]) == set(pb[n]) and all(np.array_equal(pa[n][p][0], pb[n][p][0]) for p in pa[n]) for n in pa)
    pe_ = X.bed_parts(PRJ, PLATE, normal_only=False)
    reg = max(float(np.abs(pe_[w][f"p3_kfb1_{w}"][0] - geo[w][0]).max()) for w in WINGS)
    md = lambda c: {next((m.get("value") for m in o.findall("metadata") if m.get("key") == "name"), None):  # noqa: E731
                    {m.get("key"): m.get("value") for m in o.findall("metadata") if m.get("key")} for o in c.findall("object")}
    A, Bm = md(ca), md(cb)
    extra = {k: {kk: Bm[k].get(kk) for kk in set(A[k]) | set(Bm[k]) if A[k].get(kk) != Bm[k].get(kk)} for k in A}
    extra = {k: v for k, v in extra.items() if v}
    ok = (same and reg <= 1e-4 and set(extra) == set(WINGS) and all(v == KFB1_SET for v in extra.values())
          and set(diff) <= {"3D/3dmodel.model", "Metadata/model_settings.config", *[a_["path"] for a_ in added.values()]}
          and all(a_["area_mm2"] > 0 for a_ in added.values()))
    gate(f"P3B-PREP K-5 fb1: one support_enforcer per wing (inboard core zone {KFB1_DIL} minus mortise + {KFB1_MORT}, z 0-{KFB1_Z1}) "
         f"added to the FINAL-I brim project; normal parts unchanged; only {KFB1_SET} change on the two wings", ok,
         f"changed {diff}; normal parts equal {same}; enforcer round-trip {reg:.2e}; object deltas {extra}; added {json.dumps(added)}; "
         f"brim project {sha(PRJ_BRIM)[:12]} -> project {sha(PRJ)[:12]}")
    RES_J["prep_kfb1"] = dict(project=str(PRJ), sha256=sha(PRJ), brim_project_sha256=sha(PRJ_BRIM), added=added, changed=diff,
                              deltas=extra)
    return ok


def _sup_rows(R, o):
    L = np.hypot(R["x1"] - R["x0"], R["y1"] - R["y0"])
    return (R["obj"] == o) & P.feat_mask(R, P.SUPPORT_FEATS) & (R["E"] > 0) & (L > 1e-5) & (R["feat"] >= 0)


def kfb1_contact(R, o, sup=None):
    """K-5 fb1 support contact of wing object o: per support course zs, support capsules intersected with the capsules of the wing's
    model roads whose bottom (ztop - h) lies 0 .. sup_back(h) above zs (the backed scar); projected union."""
    sup = _sup_rows(R, o) if sup is None else sup
    model = (R["obj"] == o) & ~P.feat_mask(R, P.SKIP_TEST) & (R["E"] > 0) & (R["feat"] >= 0) & \
        (np.hypot(R["x1"] - R["x0"], R["y1"] - R["y0"]) > 1e-5)
    zb = R["ztop"] - R["h"]
    hb = np.array([P.sup_back(h) for h in np.where(np.isfinite(R["h"]), R["h"], 0.2)])
    parts = []
    for zs in np.unique(np.round(R["ztop"][sup], 4)):
        s = sup & (np.abs(R["ztop"] - zs) < 1e-4)
        m = model & (zb >= zs - 1e-4) & (zb <= zs + hb + 1e-4)
        if not m.any():
            continue
        c = P.capsule_union(R, s).intersection(P.capsule_union(R, m))
        if not c.is_empty:
            parts.append(c)
    return sh.union_all(parts).buffer(0) if parts else sh.Polygon()


def kfb1_verdict(R, wid, mort, pyroot, tool, sup_override=None, contact_override=None):
    out, ok = {}, True
    for w in WINGS:
        o = wid[w]
        sup = _sup_rows(R, o) if sup_override is None else sup_override[w]
        cut = sh.union_all([p.buffer(KFB1_MORT, quad_segs=16) for _, p in mort[w]])
        cap = P.capsule_union(R, sup) if sup.any() else sh.Polygon()
        in_m = float(cap.intersection(cut).area)
        con = kfb1_contact(R, o, sup) if contact_override is None else contact_override[w]
        outside = float(con.difference(pyroot[w].buffer(0.01)).area)
        tools = sorted(set(R["tool"][sup].tolist()))
        zs = sorted(set(np.round(R["ztop"][sup], 3).tolist()))
        o_ = bool(sup.any()) and in_m <= 1e-6 and con.area <= KFB1_CONTACT + 1e-9 and outside <= 1e-6 and tools == [tool]
        ok &= o_
        out[w] = dict(ok=o_, support_rows=int(sup.sum()), support_len=round(float(np.hypot(R["x1"] - R["x0"], R["y1"] - R["y0"])[sup].sum()), 2),
                      z=zs[:3] + (["..", zs[-1]] if len(zs) > 3 else []), tools=tools, in_mortise_0_30_mm2=round(in_m, 4),
                      contact_mm2=round(float(con.area), 3), contact_outside_pyroot_mm2=round(outside, 4),
                      contact_bounds=[round(v, 2) for v in con.bounds] if not con.is_empty else None)
    return ok, out


def kfb1_gates(RT, ST, pre=None):
    """K-5 fb1 added checks (G3 kept elsewhere): no support road inside mortise + 0.30; support contact <= 10 mm2 per wing and inside
    the pylon-root footprint; support in the wing tool (0 colour changes).  Controls (each must FAIL): KC1 the wing's support
    translated onto the inboard mortise; KC2 the contact translated 3.0 aft (c9 direction); KC3 the support window widened to the
    whole enforcer column (every support course under any wing road z <= 1.2) - contact area / footprint."""
    mort = mortise_footprints()
    pyroot = pylon_root_footprints()
    wid = ST["_wid"]
    okv, v = kfb1_verdict(RT, wid, mort, pyroot, ST["_tool"])
    ok = gate(f"P3B-KFB1 support (enforcer) per wing: present, wing tool T{ST['_tool']}, 0 mm2 inside mortise + {KFB1_MORT}, contact <= "
              f"{KFB1_CONTACT} mm2 and inside the pylon-root footprint", okv, json.dumps(v))
    RES_J["kfb1"] = v
    # KC1
    so, R1 = {}, {k: (a.copy() if isinstance(a, np.ndarray) else a) for k, a in RT.items()}
    for w in WINGS:
        s = _sup_rows(RT, wid[w])
        so[w] = s
        if not s.any():
            continue
        mi = dict(mort[w])[f"Engine_{w[-1]}_In"].centroid
        c = np.array([np.r_[RT["x0"][s], RT["x1"][s]].mean(), np.r_[RT["y0"][s], RT["y1"][s]].mean()])
        dv = np.array([mi.x, mi.y]) - c
        for a in ("x0", "x1"):
            R1[a] = np.where(s, R1[a] + dv[0], R1[a])
        for a in ("y0", "y1"):
            R1[a] = np.where(s, R1[a] + dv[1], R1[a])
    o1, v1 = kfb1_verdict(R1, wid, mort, pyroot, ST["_tool"], sup_override=so,
                          contact_override={w: kfb1_contact(RT, wid[w]) for w in WINGS})
    control("P3B-c KFB1 KC1 support translated onto the inboard mortise centroid", o1,
            json.dumps({w: x["in_mortise_0_30_mm2"] for w, x in v1.items()}))
    # KC2
    co = {}
    for w in WINGS:
        Rw, _ = bed_xform(w)
        a = (Rw @ np.array([1.0, 0, 0]))[:2]
        a = a / np.linalg.norm(a)
        co[w] = sh.affinity.translate(kfb1_contact(RT, wid[w]), *(3.0 * a))
    o2, v2 = kfb1_verdict(RT, wid, mort, pyroot, ST["_tool"], contact_override=co)
    control("P3B-c KFB1 KC2 contact translated 3.0 aft (aircraft +x on the bed)", o2,
            json.dumps({w: x["contact_outside_pyroot_mm2"] for w, x in v2.items()}))
    # KC3: every support capsule of the wing counted as contact (the whole enforcer column, not only the backed scar)
    c3 = {w: (P.capsule_union(RT, _sup_rows(RT, wid[w])) if _sup_rows(RT, wid[w]).any() else sh.Polygon()) for w in WINGS}
    o3, v3 = kfb1_verdict(RT, wid, mort, pyroot, ST["_tool"], contact_override=c3)
    control("P3B-c KFB1 KC3 contact = every support capsule of the wing (whole column, not the backed scar)", o3,
            json.dumps({w: (x["contact_mm2"], x["contact_outside_pyroot_mm2"]) for w, x in v3.items()}))
    return ok


def finalk_gates(ST, SA0):
    """FINAL-K K-2 / K-3 gates (FINAL-M: Z-d -> Z-dR) and controls c1-c10 (K-4) + c11-c14 (FINAL-M M-3) on the trial ST (C31 meshes,
    this OUT) against the archive 5025afa0."""
    ok = True
    zones = cad_diff_zone(PRJ_BRIM, ARCH_C31D / "input_brim.3mf", ZONE_DIL)
    mort = mortise_footprints()
    pyroot = pylon_root_footprints()
    okl, lg = zone_legit(zones, mort)
    ok &= gate(f"P3B-ZONE-LEGIT K-2 zone (dilation {ZONE_DIL}): total <= {ZONE_AREA_MAX} mm2, each component <= {ZONE_COMP_MAX} and within "
               f"{ZONE_MORT_NEAR} of a C31 pylon-mortise footprint", okl, json.dumps(lg))
    SAc = wing_set(P.load(str(ARCH_C31_GC), PLATE))
    mAf = curl_measure(SAc, zlist=ZONE_COURSES)
    mA2 = curl_v2({zc: mAf[zc] for zc in CURL_ARCH_C31}, SAc, zones)
    okb = all(curl_tuple(mA2[zc]) == CURL_ARCH_C31[zc] for zc in CURL_ARCH_C31)
    ok &= gate(f"P3B-CURL v2 datum: archive {sha(ARCH_C31_GC)[:8]} clipped with the same zone equals the ruled CURL_ARCH_C31",
               okb, json.dumps({f"{zc:.2f}": dict(measured=curl_tuple(mA2[zc]), ruled=CURL_ARCH_C31[zc]) for zc in CURL_ARCH_C31}))
    mTf = curl_measure(ST, zlist=ZONE_COURSES)
    mT2 = curl_v2({zc: mTf[zc] for zc in CURL_ARCH_C31}, ST, zones)
    for zc in CURL_ARCH_C31:
        o, txt = curl_verdict(mT2[zc], zc, CURL_ARCH_C31)
        ok &= gate(f"P3B-CURL v2 course {zc:.2f} (both wings, per-sample clipped, zone {ZONE_DIL}) no worse than archive 5025afa0 clipped", o,
                   txt + f"; LE wall {mT2[zc]['le']}")
    ol, tl = curl_len_verdict(mT2)
    ok &= gate("P3B-CURL-LEN LE outer wall per wing: out-of-zone length >= 125.0 / 138.5, in-zone share <= 12.0 / 1.5 (0.92 / 0.68)",
               ol, tl)
    rows = zone_rows(mTf, ST, zones)
    zv = zone_verdict(rows, mort, pyroot)
    txt = {"a": "Z-a floaters >= 0.42 n <= 4, worst <= 8.05, hang <= 2.23; dabs < 0.42 n <= 2; LE in-zone hang <= 2.44; tips 0",
           "b": "Z-b course 1.16 in the zone: floaters 0, hang <= 0.60 (re-anchor)",
           "c": "Z-c no floater / dab sample inside a C31 pylon-mortise footprint (key path, G3 0.22/side)",
           "d": (f"Z-dR (FINAL-M, residual R-P3-ZD) every floater / dab sample and every LE in-zone sample with hang > {ZD_LE_HANG} "
                 f"inside the fine pylon-root footprint, or: distance <= {ZDR['dist']}, outside length per wing <= {ZDR['length']}, "
                 f"outside hang floater/dab <= {ZDR['hang_float']} / LE <= {ZDR['hang_le']}, course {ZDR['course']} only"),
           "e": f"Z-e (FINAL-N N-3) every anchored non-LE zone row (LE = le_wall identity): in-zone length <= {ZE_MAX}; exactly one LE "
                f"row per wing per course"}
    for k in "abcde":
        ok &= gate(f"P3B-ZONE {txt[k]}", zv[k][0], json.dumps(zv[k][1], default=str))
    info("P3B-ZONE strict Z-d (FINAL-K, all inside the fine footprint; FINAL-M: INFO)", zv["d"][1]["strict_zd_info"])
    RES_J["finalk"] = dict(
        zone=lg, datum={f"{zc:.2f}": curl_tuple(mA2[zc]) for zc in CURL_ARCH_C31},
        trial={f"{zc:.2f}": dict(numbers=curl_tuple(mT2[zc]), le=mT2[zc]["le"], hang_by_wing=mT2[zc]["hang_by_wing"]) for zc in CURL_ARCH_C31},
        zone_gate={k: v[1] for k, v in zv.items()},
        zone_rows=[{k: (v if k not in ("pts", "ins", "hang_pts") else None) for k, v in r.items() if k not in ("pts", "ins", "hang_pts")}
                   for r in rows if not r["anchored"] or r["le"] or r["run"] > 4.0],
        mortise={w: [(e, [round(v, 3) for v in p.bounds], round(p.area, 3)) for e, p in L] for w, L in mort.items()},
        pyroot={w: dict(bounds=[round(v, 3) for v in p.bounds], area=round(p.area, 3)) for w, p in pyroot.items()})
    # zone JSON (manifest datum): polygons, parameters, sources
    zj = dict(rule="FINAL-K K-2 core = c31f8curl l.53-55 (|dz first-hit| > 0.10 or one-mesh material, z < 1.2, 0.25 grid, 0.1775 discs)",
              dilation=ZONE_DIL, trial_project=str(PRJ), trial_project_sha256=sha(PRJ),
              archive_project=str(ARCH_C31D / "input_brim.3mf"), archive_project_sha256=sha(ARCH_C31D / "input_brim.3mf"),
              archive_gcode=str(ARCH_C31_GC), archive_gcode_sha256=sha(ARCH_C31_GC),
              zones={w: sh.to_wkt(z, rounding_precision=4) for w, z in zones.items()}, legit=lg,
              mortise={w: [(e, sh.to_wkt(p, rounding_precision=4)) for e, p in L] for w, L in mort.items()},
              pylon_root={w: sh.to_wkt(p, rounding_precision=4) for w, p in pyroot.items()})
    (OUT / "p3k_zone.json").write_text(json.dumps(zj, indent=1) + "\n")
    RES_J["finalk"]["zone_json_sha256"] = sha(OUT / "p3k_zone.json")
    info("P3B-ZONE datum files (manifest)", f"zone json {sha(OUT / 'p3k_zone.json')[:12]}; archive gcode {sha(ARCH_C31_GC)[:12]}; "
         f"trial project {sha(PRJ)[:12]}; archive project {sha(ARCH_C31D / 'input_brim.3mf')[:12]}")
    # ------------------------------------------------------------- K-4 controls c1 .. c10 (each must FAIL)
    cr = [curl_verdict(mTf[zc], zc) for zc in CURL_ARCH]
    control("P3B-c K c1 unscoped trial on FINAL-I CURL_ARCH (sanity)", all(x[0] for x in cr), " | ".join(x[1] for x in cr))
    md = curl_v2({zc: mTf[zc] for zc in CURL_ARCH_C31}, ST, zones, rule="drop")
    o2, t2 = curl_len_verdict(md)
    o2b = all(curl_verdict(md[zc], zc, CURL_ARCH_C31)[0] for zc in CURL_ARCH_C31)
    control("P3B-c K c2 whole-run drop (old c31f8curl l.82) on CURL v2 + CURL-LEN", o2 and o2b, t2)
    z4 = cad_diff_zone(PRJ_BRIM, ARCH_C31D / "input_brim.3mf", 4.0)
    o3l, l3 = zone_legit(z4, mort)
    m3 = curl_v2({zc: mTf[zc] for zc in CURL_ARCH_C31}, ST, z4)
    o3, t3 = curl_len_verdict(m3)
    control("P3B-c K c3 zone dilation 4.0 (legitimacy + CURL-LEN)", o3l and o3, f"total {l3['total']} largest "
            f"{max(c['area'] for c in l3['comps'])}; {t3}")
    z1 = cad_diff_zone(PRJ_BRIM, ARCH_C31D / "input_brim.3mf", 1.0)
    m4 = curl_v2({zc: mTf[zc] for zc in CURL_ARCH_C31}, ST, z1)
    r4_ = [curl_verdict(m4[zc], zc, CURL_ARCH_C31) for zc in CURL_ARCH_C31]
    control("P3B-c K c4 zone dilation 1.0 on CURL v2 (boundary)", all(x[0] for x in r4_), " | ".join(x[1] for x in r4_))
    m5 = curl_offset_worst(ST, mT2, 0.68, "Outer wall", 0.30)
    o5, t5 = curl_verdict(m5, 0.68, CURL_ARCH_C31)
    control(f"P3B-c K c5 FINAL-I control (b) on the clipped gate: worst 0.68 Outer wall ({m5['offset_run']}) offset 0.30 outward", o5, t5)
    fl = sorted([r for r in rows if not r["anchored"] and r["run"] >= BW], key=lambda r: -r["run"])
    r6 = [dict(r, run=8.10) if r is fl[0] else r for r in rows]
    z6 = zone_verdict(r6, mort, pyroot)
    control(f"P3B-c K c6 Z-a: the {fl[0]['wing']} {fl[0]['run']:.3f} floater stretched to 8.10", z6["a"][0], json.dumps(z6["a"][1]))
    z7 = zone_verdict(rows, mort, pyroot, zb_course=0.92)
    control("P3B-c K c7 Z-b applied to course 0.92 (the course with the defect)", z7["b"][0], json.dumps(z7["b"][1]))
    fL = max([r for r in fl if r["wing"] == "Wing_L"], key=lambda r: r["run"])
    ctr = min((p for _, p in mort["Wing_L"]), key=lambda p: p.distance(sh.points(fL["pts"]).centroid) if False else
              p.centroid.distance(sh.multipoints(fL["pts"]).centroid)).centroid
    c0 = fL["pts"].mean(axis=0)
    u = np.array([ctr.x, ctr.y]) - c0
    u = u / np.linalg.norm(u)
    r8 = [dict(r, pts=r["pts"] + u * 1.0) if r is fL else r for r in rows]
    z8 = zone_verdict(r8, mort, pyroot)
    control(f"P3B-c K c8 Z-c: the Wing_L {fL['run']:.3f} floater translated 1.0 toward the mortise centroid", z8["c"][0],
            json.dumps(z8["c"][1], default=str))
    py9 = {}
    for w in WINGS:
        R, _ = bed_xform(w)
        a = (R @ np.array([1.0, 0, 0]))[:2]
        a = a / np.linalg.norm(a)
        py9[w] = sh.affinity.translate(pyroot[w], *(3.0 * a))
    z9 = zone_verdict(rows, mort, py9)
    control("P3B-c K c9 Z-dR: pylon-root footprint translated 3.0 aft (aircraft +x on the bed)", z9["d"][0],
            json.dumps({k: v for k, v in z9["d"][1].items() if k != "rows"}, default=str))
    ne = [r for r in rows if r["anchored"] and not r["le"]]
    top = max(ne, key=lambda r: r["run_in"])
    z10 = zone_verdict([synth_in(top, 9.10, zones) if r is top else r for r in rows], mort, pyroot)
    control(f"P3B-c K c10 Z-e: the {top['wing']} {top['run_in']:.3f} zone perimeter at {top['xy']} stretched to 9.10 in-zone", z10["e"][0],
            json.dumps(z10["e"][1], default=str))
    # ------------------------------------------------------------- FINAL-N N-3 Z-e controls ZE-c1 .. c4 (each must FAIL)
    bL = max([r for r in ne if r["wing"] == "Wing_L" and abs(r["z"] - 0.92) < 1e-6 and r["ins"].all()], key=lambda r: r["run_in"])
    s1 = synth_in(bL, 25.0, zones)
    z_1 = zone_verdict(rows + [s1], mort, pyroot)
    control(f"P3B-c N ZE-c1 Z-e: a synthetic anchored non-LE 25.0 mm wall wholly in the Wing_L 0.92 zone (in-zone {s1['run_in']:.3f}, "
            f"all {int(s1['ins'].sum())}/{len(s1['ins'])} samples in)", z_1["e"][0], json.dumps(z_1["e"][1], default=str))
    for L2 in (20.01, 30.00):
        z_2 = zone_verdict([synth_in(top, L2, zones) if r is top else r for r in rows], mort, pyroot)
        control(f"P3B-c N ZE-c2 Z-e: the challenger's {L2:.2f} run (the {top['wing']} {top['run_in']:.3f} zone perimeter stretched to "
                f"{L2:.2f} in-zone; the retired ZE_LE 20 rule passed it)", z_2["e"][0], json.dumps(z_2["e"][1], default=str))
    lw = max([r for r in ne if abs(r["z"] - 0.92) < 1e-6], key=lambda r: r["run"])
    s3t = shift_in(lw, 10.0, zones)
    s3 = place_in(lw, 10.0, zones)
    z_3 = zone_verdict([s3 if r is lw else r for r in rows], mort, pyroot)
    control(f"P3B-c N ZE-c3 Z-e: the {lw['wing']} {lw['run']:.3f} wall (in-zone {lw['run_in']:.3f}) moved rigidly (rotated "
            f"{s3['_rot']} deg about its centroid, shifted {s3['_shift']}; D-C31-N3-1: translation alone tops out at "
            f"{s3t['run_in']:.3f}) so {s3['run_in']:.3f} of it lies in the zone", z_3["e"][0], json.dumps(z_3["e"][1], default=str))
    z_3t = zone_verdict([s3t if r is lw else r for r in rows], mort, pyroot)
    control(f"P3B-c N ZE-c3t Z-e: the same wall translated only ({s3t['_shift']}), its best in-zone {s3t['run_in']:.3f} > 9.0",
            z_3t["e"][0], json.dumps(z_3t["e"][1], default=str))
    mS = {zc: dict(mm, runs=list(mm["runs"])) for zc, mm in mTf.items()}
    oL = ST["_wid"]["Wing_L"]
    tle = le_wall(mS[0.92]["runs"], oL)
    spoof = dict(tle, run=150.0, run_full=150.0, pts=[(x, y - 400.0) for x, y in tle["pts"]])
    mS[0.92]["runs"].append(spoof)
    rows4 = zone_rows(mS, ST, zones)
    z_4 = zone_verdict(rows4, mort, pyroot)
    tl4 = [r for r in rows4 if r["wing"] == "Wing_L" and abs(r["z"] - 0.92) < 1e-6 and abs(r["run"] - tle["run"]) < 1e-9]
    control(f"P3B-c N ZE-c4 Z-e LE spoof: a 150 mm Outer-wall copy outside the zone (y -400) on Wing_L 0.92, so the true LE "
            f"({tle['run']:.3f}) is counted non-LE (in-zone {tl4[0]['run_in'] if tl4 else None:.3f})", z_4["e"][0],
            json.dumps(z_4["e"][1], default=str))
    # ------------------------------------------------------------- FINAL-M M-3 controls c11 .. c14 (each must FAIL)
    zd_ = lambda z: json.dumps({k: v for k, v in z["d"][1].items() if k != "rows"}, default=str)  # noqa: E731
    f92 = {w: max([r for r in fl if r["wing"] == w and abs(r["z"] - 0.92) < 1e-6], key=lambda r: r["run"]) for w in WINGS}
    a = f92["Wing_L"]
    om = ~sh.contains_xy(pyroot["Wing_L"], a["pts"][:, 0], a["pts"][:, 1])
    from shapely.ops import nearest_points
    co = sh.Point(*a["pts"][om].mean(axis=0))
    nb = nearest_points(pyroot["Wing_L"].boundary, co)[0]
    u11 = np.array([co.x - nb.x, co.y - nb.y])
    u11 = u11 / np.linalg.norm(u11)
    z11 = zone_verdict([dict(r, pts=r["pts"] + u11 * 0.50) if r is a else r for r in rows], mort, pyroot)
    control(f"P3B-c M c11 Z-dR1: the Wing_L {a['run']:.3f} floater translated 0.50 from the nearest footprint boundary point toward "
            f"the centroid of its outside samples (u {np.round(u11, 3).tolist()})", z11["d"][0], zd_(z11))
    b = f92["Wing_R"]
    Pb = b["pts"]
    ob = ~sh.contains_xy(pyroot["Wing_R"], Pb[:, 0], Pb[:, 1])
    hp, ins = np.asarray(b["hang_pts"]), np.asarray(b["ins"])

    def splice(i, ext):
        return dict(b, pts=np.vstack([Pb[:i + 1], ext, Pb[i + 1:]]), run=b["run"] + 1.0,
                    hang_pts=np.r_[hp[:i + 1], np.full(len(ext), hp[i]), hp[i + 1:]],
                    ins=np.r_[ins[:i + 1], np.full(len(ext), bool(ins[i])), ins[i + 1:]])
    # c12 (ruling text): 1.00 (20 x 0.05) along the end segment at the floater's outside end.  The 7.510 floater is the closed perimeter
    # of the pylon-nose seat and both polyline ends lie inside the footprint, so the outside end is the polyline end whose extension
    # leaves the footprint (the most extension samples outside); the extension partly re-enters the footprint.
    cand = []
    for e0, e1, tag in ((0, 1, "first"), (len(Pb) - 1, len(Pb) - 2, "last")):
        u_ = (Pb[e0] - Pb[e1]) / np.hypot(*(Pb[e0] - Pb[e1]))
        x_ = Pb[e0] + np.outer(np.arange(1, 21) * 0.05, u_)
        cand.append((int((~sh.contains_xy(pyroot["Wing_R"], x_[:, 0], x_[:, 1])).sum()), tag, u_, x_))
    n_out, tag, ud, ext = max(cand, key=lambda c: c[0])
    if tag == "first":
        b12 = dict(b, pts=np.vstack([ext[::-1], Pb]), run=b["run"] + 1.0, hang_pts=np.r_[np.full(20, hp[0]), hp],
                   ins=np.r_[np.full(20, bool(ins[0])), ins])
    else:
        b12 = splice(len(Pb) - 1, ext)
    z12 = zone_verdict([b12 if r is b else r for r in rows], mort, pyroot)
    control(f"P3B-c M c12 Z-dR2: the Wing_R {b['run']:.3f} floater extended 1.00 at its outside end along its end segment "
            f"({tag} polyline sample, u {np.round(ud, 3).tolist()}, {n_out}/20 extension samples outside the footprint)",
            z12["d"][0], zd_(z12))
    # c12b (builder, clear-margin companion of c12; D-C31-M-1): the same floater's outside section continued 1.00 beyond its last outside
    # sample along the footprint offset ring at 0.35 (the measured p50 distance), so all of the added strand is outside and within
    # Z-dR1, isolating Z-dR2 (expect 3.665 + >= 1.00 >= 4.6).
    io = np.flatnonzero(ob)
    i = int(io[-1])
    rg = pyroot["Wing_R"].buffer(0.35)
    rg = min(_comps(rg), key=lambda g: g.distance(sh.Point(*Pb[i]))).exterior
    s0 = rg.project(sh.Point(*Pb[i]))
    cen = Pb[io].mean(axis=0)
    sg_ = max((1.0, -1.0), key=lambda s: np.hypot(*(np.array(rg.interpolate((s0 + s * 0.5) % rg.length).coords[0]) - cen)))
    ext_b = np.array([rg.interpolate((s0 + sg_ * k * 0.05) % rg.length).coords[0] for k in range(21)])
    z12b = zone_verdict([splice(i, ext_b) if r is b else r for r in rows], mort, pyroot)
    nb_out = int((~sh.contains_xy(pyroot["Wing_R"], ext_b[:, 0], ext_b[:, 1])).sum())
    control(f"P3B-c M c12b Z-dR2 (clear margin): the Wing_R {b['run']:.3f} floater's outside section continued 1.00 beyond sample {i} "
            f"along the footprint offset ring at 0.35 ({nb_out}/21 samples outside)", z12b["d"][0], zd_(z12b))
    z13 = zone_verdict(rows, mort, pyroot, zdr=dict(hang_le=ZD_LE_HANG))
    control(f"P3B-c M c13 Z-dR3 non-vacuity: the LE bound set to the FINAL-I {ZD_LE_HANG}", z13["d"][0], zd_(z13))
    z14 = zone_verdict(rows + [dict(a, z=1.16)], mort, pyroot)
    control(f"P3B-c M c14 Z-dR4: the Wing_L {a['run']:.3f} floater copied to course 1.16", z14["d"][0], zd_(z14))
    mr = mirror_residual()
    big = {k: v for k, v in mr.items() if v["area_mm2"] > 1.0 and (v["max_dz"] or 0) > 0.10}
    info("P3B-ZONE K-0 C31 L/R pylon-mortise mirror residual (Wing_R mirrored vs Wing_L, |dz| > 0.10)",
         f"{mr}; {'SEPARATE CAD ITEM (> 0.10 over > 1 mm2): ' + str(sorted(big)) if big else 'within 0.10 / 1 mm2'}")
    RES_J["finalk"]["mirror_residual"] = mr
    return ok


def line_backing(S, w, a, b):
    """the archive line coordinates as a 0.42 bead sampled every 0.05 against the deposited z <= 0.20 wing roads (+ brim, + the
    fb1 support course: same object, wing tool, z <= 0.20)."""
    m = (S["obj"] == S["_wid"][w]) & (S["ztop"] <= 0.2001)
    fp = P.capsule_union(S, m)
    pts = sample(a, b)
    if fp.is_empty:
        return 0.0, len(pts), -9.0
    d = sh.distance(fp, sh.points(pts))
    bite = BW / 2 - d
    return float((bite >= P.BITE).mean()), len(pts), float(bite.min())


def mark(S, M, widen=0.0, zc=0.44):
    """cleanup mark (shape): (a) vertical witness under the fix / course-zc contact, (b) lateral fused seam of the fix.
    The contact is evaluated 0.05 (one raster cell) inside its outline: the capsule end caps of the z 0.44 roads overhang the
    vertical pylon-slot walls by <= 0.038 (run51p3b: all 648 / 29 samples > 0.32 lie <= 0.038 from the contact outline).
    Controls: widen > 0 grows the fix beads (overlap into the wing edge); zc 0.68 = the fix fused to the next course."""
    out_ = {}
    for w in WINGS:
        o = S["_wid"][w]
        br = fix_mask(S, w, M)
        c1 = (S["obj"] == o) & (np.abs(S["ztop"] - 0.20) < 1e-4) & ~br & ~P.feat_mask(S, P.SKIP_TEST)
        c2 = (S["obj"] == o) & (np.abs(S["ztop"] - zc) < 1e-4) & ~P.feat_mask(S, P.SKIP_TEST)
        if widen:
            # control: grow the fix beads until they overlap the wing's own z 0.20 footprint by 0.30 (gap closed first)
            gap = float(P.capsule_union(S, br).distance(P.capsule_union(S, c1)))
            S = dict(S); S["w"] = np.where(br, S["w"] + widen + 2 * gap, S["w"])
        B, F1, C2 = P.capsule_union(S, br), P.capsule_union(S, c1), P.capsule_union(S, c2)
        contact = B.intersection(C2).buffer(-RES)
        Z, lo = M[w]["Z"], M[w]["lo"]
        vert, area, deficit = 0.0, 0.0, 0.0
        if not contact.is_empty:
            area = contact.area
            x0, y0, x1, y1 = contact.bounds
            gx = np.arange(x0, x1 + RES, RES); gy = np.arange(y0, y1 + RES, RES)
            X, Y = np.meshgrid(gx, gy, indexing="ij")
            pts = np.column_stack([X.ravel(), Y.ravel()])
            sh.prepare(contact)
            inside = sh.contains_xy(contact, pts[:, 0], pts[:, 1])
            zu = zat(Z, lo, pts[inside])
            zu = zu[np.isfinite(zu)]
            vert = max(0.0, float(np.max(zu - 0.20))) if len(zu) else 0.0
            deficit = max(0.0, float(np.max(0.20 - zu))) if len(zu) else 0.0
        seam = B.intersection(F1)
        lat = 0.0
        if not seam.is_empty:
            # overlap depth: the largest inscribed half-width of the fused band (erode until empty)
            d = 0.0
            while d < 0.5 and not seam.buffer(-(d + 0.005)).is_empty:
                d += 0.005
            lat = 2 * d
        out_[w] = dict(vertical=round(vert, 4), lateral=round(lat, 4), contact_mm2=round(area, 2),
                       seam_mm2=round(seam.area if not seam.is_empty else 0.0, 3), info_skin_above_interface=round(deficit, 4))
    return out_


def evidence(inf, gc_path, verdict_sha):
    """P3B-EVID: fresh slicer log for this hash + the path verdict bound to the same SHA."""
    log = Path(inf["log"]) if inf.get("log") else None
    fresh = bool(log and log.exists() and inf.get("t_start") and log.stat().st_mtime >= inf["t_start"])
    rc0 = inf.get("rc") == 0
    shaok = bool(inf.get("sha256")) and Path(gc_path).exists() and sha(gc_path) == inf["sha256"]
    bound = verdict_sha is not None and verdict_sha == inf.get("sha256")
    warn = len(re.findall(r"NON_CRITICAL.*cantilever", log.read_text(errors="replace"))) if log and log.exists() else None
    return fresh and rc0 and shaok and bound, dict(fresh=fresh, rc0=rc0, sha=shaok, path_verdict_bound=bound, cantilever_warn=warn)


def _shift_y(R, d):
    R2 = dict(R)
    R2["y0"], R2["y1"] = R["y0"] - d, R["y1"] - d
    return R2


def reg_metric(R, M):
    """P3B-REG: distance (registration frame) of every wing z 0.20 model-road sample (brim / tower excluded, every 0.2) from the
    CAD first-layer region z_under <= 0.10; a registered slice reads 0 (run78p3k 05186e19: max 0.000 both wings)."""
    out = {}
    for w in WINGS:
        o = {v: k for k, v in R["names"].items()}[w]
        m = (R["obj"] == o) & (np.abs(R["ztop"] - 0.20) < 1e-4) & (R["E"] > 0) & ~P.feat_mask(R, P.SKIP_TEST)
        pts = np.vstack([sample((R["x0"][k], R["y0"][k]), (R["x1"][k], R["y1"][k]), 0.2) for k in np.where(m)[0]])
        d = zat(M[w]["dfirst"], M[w]["lo"], pts)
        out[w] = dict(n=len(pts), p99=round(float(np.percentile(d, 99)), 3), max=round(float(d.max()), 3))
    return out, all(v["max"] <= REG_TOL for v in out.values())


def reg_dy(R, M, lo=-1.0, hi=1.0, step=0.005):
    """P3B-REG-DY (FINAL-N N-1): least-squares y offset of the z 0.20 Wing_L/R Outer-wall road samples (R in the sliced frame, every
    0.2) against the registration CAD first-layer outline: argmin_dy sum (sd(p - dy) + w/2)^2, sd = signed distance to the outline
    (negative inside), w/2 = the road's own half-width (a wall centre sits w/2 inside the outline).  Grid search around DY, parabolic
    refinement.  -> {wing: dy}"""
    from scipy.ndimage import distance_transform_edt
    out = {}
    for w in WINGS:
        if "sdf" not in M[w]:
            M[w]["sdf"] = M[w]["dfirst"] - distance_transform_edt(M[w]["first"]) * RES
        o = {v: k for k, v in R["names"].items()}[w]
        m = (R["obj"] == o) & (np.abs(R["ztop"] - 0.20) < 1e-4) & (R["E"] > 0) & P.feat_mask(R, ["Outer wall"])
        ks = np.where(m)[0]
        pts, hw = [], []
        for k in ks:
            q = sample((R["x0"][k], R["y0"][k]), (R["x1"][k], R["y1"][k]), 0.2)
            pts.append(q)
            wk = R["w"][k] if np.isfinite(R["w"][k]) else 0.42
            hw.append(np.full(len(q), wk / 2))
        pts, hw = np.vstack(pts), np.concatenate(hw)
        dys = np.arange(DY + lo, DY + hi + 1e-9, step)
        cost = []
        for d in dys:
            q = pts - np.array([0.0, d])
            cost.append(float(np.mean((zat(M[w]["sdf"], M[w]["lo"], q) + hw) ** 2)))
        cost = np.array(cost)
        i = int(np.argmin(cost))
        best = dys[i]
        if 0 < i < len(dys) - 1:
            a, b, c = cost[i - 1], cost[i], cost[i + 1]
            den = a - 2 * b + c
            if den > 0:
                best = dys[i] + 0.5 * step * (a - c) / den
        out[w] = dict(dy=round(float(best), 4), n=len(pts), rms=round(math.sqrt(cost[i]), 4))
    return out


def run_gate(M, pre_ok=True):
    inf = json.loads((OUT / "slice_info.json").read_text())
    RT = P.load(str(GC), PLATE)
    if DY:
        # C29 (D-C31-F8-5): gate in the registration frame of the unshifted project (de-translate the trial roads by DY)
        rm0, _ = reg_metric(RT, M)
        RT = _shift_y(RT, DY)
        rm, okr = reg_metric(RT, M)
        gate(f"P3B-REG trial roads de-translated by {DY:.2f} register on the registration CAD: every wing z 0.20 model-road sample "
             f"within {REG_TOL} of the first-layer region", okr, json.dumps(rm))
        control(f"P3B-REG registration omitted (trial roads NOT de-translated, the frame offset {DY:.2f} left in)",
                all(v["max"] <= REG_TOL for v in rm0.values()), json.dumps(rm0))
        rm2, ok2 = reg_metric(_shift_y(RT, DY), M)
        control(f"P3B-REG de-translated twice ({2 * DY:.2f}, wrong frame)", ok2, json.dumps(rm2))
        rm5, ok5 = reg_metric(_shift_y(RT, -0.50), M)
        control(f"P3B-REG de-translated by DY - 0.50 ({DY - 0.50:.2f}; FINAL-N N-1, registration off by 0.50)", ok5, json.dumps(rm5))
        # FINAL-N N-1 P3B-REG-DY (added although the DY - 0.50 control fails at REG_TOL: its Wing_L margin is below one 0.05 cell)
        rdy = reg_dy(P.load(str(GC), PLATE), M)
        def _dy_ok(claim):
            return all(abs(v["dy"] - claim) <= 0.05 for v in rdy.values())
        gate(f"P3B-REG-DY least-squares y offset of the z 0.20 Wing_L/R Outer-wall samples vs the registration CAD outline equals the "
             f"declared DY {DY:.2f} +-0.05", _dy_ok(DY), json.dumps(rdy))
        for claim in (2.00, 3.00):
            control(f"P3B-REG-DY declared DY {claim:.2f} (measured offset must disagree)", _dy_ok(claim), json.dumps(rdy))
        RES_J["registration"] = dict(dy=DY, trial=rm, omitted=rm0, twice=rm2, off_050=rm5, reg_dy=rdy)
        # INFO: the de-translated trial against the unshifted primary 05186e19 (the slicer is not translation-exact)
        PG = ROOT / "build/run78p3b/p3brim.gcode.3mf"
        RP = P.load(str(PG), PLATE)
        cmp_ = {}
        for tag, R_ in (("trial_detranslated", RT), ("primary_" + sha(PG)[:8], RP)):
            e = R_["E"] > 0
            L_ = np.hypot(R_["x1"] - R_["x0"], R_["y1"] - R_["y0"])
            cmp_[tag] = dict(rows=int(e.sum()), length=round(float(L_[e].sum()), 1),
                             y=[round(float(min(R_["y0"][e].min(), R_["y1"][e].min())), 3),
                                round(float(max(R_["y0"][e].max(), R_["y1"][e].max())), 3)],
                             by_feat={f: round(float(L_[e & P.feat_mask(R_, (f,))].sum()), 1) for f in ("Brim", "Prime tower", "Outer wall")})
        if len(RT["x0"]) == len(RP["x0"]):
            cmp_["max_xy_diff_same_rows"] = round(float(max(np.abs(RT[k] - RP[k]).max() for k in ("x0", "y0", "x1", "y1"))), 4)
        info("P3B-REG INFO de-translated trial vs the unshifted primary (rows / length / y range / per-feature length)", json.dumps(cmp_))
        RES_J["registration"]["vs_primary"] = cmp_
    RA = P.load(str(ARCH), PLATE)
    ST, SA = wing_set(RT), wing_set(RA)
    ok = True
    if DY:
        ok &= okr
    # P3B-FIX (brim / support / lip deposited at z 0.20 only, in the wing tool)
    for w in WINGS:
        o = ST["_wid"][w]
        if VARIANT == "brim":
            br_all = (RT["obj"] == o) & P.feat_mask(RT, ("Brim",))
        elif VARIANT == "fb1":
            br_all = (RT["obj"] == o) & P.feat_mask(RT, P.SUPPORT_FEATS)
        else:
            RT2 = dict(RT); RT2["_wid"] = ST["_wid"]
            br_all = fix_mask(RT2, w, M)
        br_all = br_all & (RT["E"] > 0)
        zs = sorted(set(np.round(RT["ztop"][br_all], 3).tolist()))
        tools = sorted(set(RT["tool"][br_all].tolist()))
        Lb = float(np.hypot(RT["x1"] - RT["x0"], RT["y1"] - RT["y0"])[br_all].sum())
        okb = br_all.any() and zs == [0.2] and tools == [ST["_tool"]]
        extra = ""
        if VARIANT == "fb1" and br_all.any():
            mid = np.column_stack([(RT["x0"] + RT["x1"]) / 2, (RT["y0"] + RT["y1"]) / 2])[br_all]
            dmax = float(sh.distance(LineString(RULED[w]), sh.points(mid)).max())
            okb &= dmax <= 5.0
            extra = (f"; support local to the ruled line: max distance {dmax:.3f} <= 5.0 (enforcer half-width {ENF_HALF}; Bambu "
                     f"grows the interface region)")
        ok &= gate(f"P3B-FIX {w} {FIXNAME} deposited at z 0.20 only, wing tool T{ST['_tool']}", okb,
                   f"rows {int(br_all.sum())} length {Lb:.1f} mm z {zs} tools {tools}{extra}")
    if KFB1:
        ok &= kfb1_gates(RT, ST)
    # P3B-SITE
    for w in WINGS:
        a, b = RULED[w]
        f, n, bmin = line_backing(ST, w, a, b)
        ok &= gate(f"P3B-SITE {w} archive line {LINES_[w]} coordinates backed by deposited z <= 0.20 roads (0.42 bead, every 0.05)",
                   f == 1.0, f"backed {f:.4f} of {n} samples, min bite {bmin:.3f} (>= {P.BITE})")
        RES_J.setdefault("site", {})[w] = dict(frac=f, n=n, min_bite=round(bmin, 4))
    # P3B-ANCHOR (FINAL-I I-3): course 0.44 only - the course resting on the z 0.20 brim, every wing model road; strict <= 4.0
    okA = True
    for zc in (0.44,):
        v, runs_z = verdict(ST, zc)
        runs = runs_z
        okA &= v["ok"]
        ok &= gate(f"P3B-ANCHOR course {zc:.2f} (both wings, every model road): width-true bite >= 0.03 both ends, <= 4.0 unbacked",
                   v["ok"], f"worst {v['worst_run']} n_runs {v['n_runs']} long {v['n_long']} floating {v['n_floating']} "
                            f"(worst floating {v['worst_floating']}) tips {v['n_end_tip']}")
        if not v["ok"]:
            for r in v["long_examples"][:4] + v["floating_examples"][:3]:
                d = {w: round(float(np.min(sh.distance(LineString(RULED[w]), sh.points(np.array(r["pts"]))))), 2) for w in WINGS}
                info(f"P3B-ANCHOR {zc:.2f} example", f"obj {RT['names'].get(r['obj'])} {r['feat']} run {r['run']} anchored "
                     f"{r['anchored_both']} xy {r['xy']} w {r['w']} dist to ruled line {d}")
        RES_J.setdefault("anchor", {})[f"{zc:.2f}"] = {k: v[k] for k in ("worst_run", "n_runs", "n_long", "n_floating", "ok",
                                                                          "worst_floating", "n_end_tip")}
    # P3B-CURL (FINAL-I I-3): courses 0.68 / 0.92 against the archive measured with the same code.  FINAL-K K-2: on the C31 kit
    # meshes (--meshes) CURL v2 (zone-clipped, datum = archive 5025afa0 clipped) + CURL-LEN + P3B-ZONE replace it; the FINAL-I
    # gate on the unscoped trial becomes control c1.
    mA = curl_measure(SA)
    okb = all(curl_tuple(mA[zc]) == CURL_ARCH[zc] for zc in CURL_ARCH)
    ok &= gate("P3B-CURL baseline: the archive 0171a29a measured here equals the ruled archive numbers (n_long, worst, floating, "
               "worst floating, tips, hang)", okb, json.dumps({f"{zc:.2f}": dict(measured=curl_tuple(mA[zc]), ruled=CURL_ARCH[zc])
                                                               for zc in CURL_ARCH}))
    mT = curl_measure(ST)
    if MESHES is not None:
        ok &= finalk_gates(ST, SA)
    else:
        for zc in CURL_ARCH:
            okz, txt = curl_verdict(mT[zc], zc)
            ok &= gate(f"P3B-CURL course {zc:.2f} (both wings) no worse than the archive plate 3", okz, txt)
    RES_J["curl"] = dict(trial={f"{zc:.2f}": {k: v for k, v in mT[zc].items() if k not in ("runs", "_prev")} for zc in CURL_ARCH},
                         archive={f"{zc:.2f}": {k: v for k, v in mA[zc].items() if k not in ("runs", "_prev")} for zc in CURL_ARCH})
    # P3B-MARK
    mk = mark(ST, M)
    okm = all(max(x["vertical"], x["lateral"]) <= 0.15 for x in mk.values())
    ok &= gate(f"P3B-MARK cleanup mark on the lower skin <= 0.15 (vertical witness under the {FIXNAME} contact; lateral fused "
               f"seam)", okm, json.dumps(mk) + " (the vertical term over the z 0.44 course is bounded by its 0.32 slice plane: "
                                               "<= 0.12 by construction; the peel itself is owner proof)")
    RES_J["mark"] = mk
    mkw = mark(ST, M, widen=0.60)
    control(f"P3B-c MARK lateral: {FIXNAME} beads grown to overlap the wing edge by 0.30",
            all(max(x["vertical"], x["lateral"]) <= 0.15 for x in mkw.values()),
            json.dumps({w: x["lateral"] for w, x in mkw.items()}))
    mkz = mark(ST, M, zc=0.68)
    control(f"P3B-c MARK vertical: {FIXNAME} fused to the z 0.68 course (CAD skin up to 0.56 over the 0.20 interface)",
            all(max(x["vertical"], x["lateral"]) <= 0.15 for x in mkz.values()),
            json.dumps({w: (x["vertical"], x["contact_mm2"]) for w, x in mkz.items()}))
    info("P3B-MARK fb1 lateral / fb2 vertical controls", "N/A - fb1 and fb2 are retired (FINAL-I I-4)")
    # P3B-EVID (path verdict bound to the hash just evaluated; FINAL-I I-4: binds once OVL, ANCHOR 0.44, CURL and every other gate pass)
    vsha = sha(GC)
    oke, ev = evidence(inf, GC, vsha if (ok and pre_ok) else None)
    ok &= gate("P3B-EVID fresh slicer log for this hash + path verdict bound to the SHA", oke,
               f"{ev} project {inf['project_sha256'][:12]} gcode.3mf {inf['sha256'][:12] if inf.get('sha256') else None}")
    RES_J["evidence"] = ev
    # ---------------------------------------------------------------- controls
    vA, runsA = verdict(SA)
    lineruns = {}
    for w in WINGS:
        ln = LineString(RULED[w])
        rr = [r for r in runsA if r["obj"] == SA["_wid"][w] and abs(r["z"] - 0.44) < 1e-4
              and np.min(sh.distance(ln, sh.points(np.array(r["pts"])))) < 0.05]
        lineruns[w] = max([r["run"] for r in rr], default=0.0)
        fA, nA, bA = line_backing(SA, w, *RULED[w])
        lineruns[w] = (lineruns[w], round(fA, 4), round(bA, 3))
    control("P3B-c archive 0171a29a plate 3 (same gate)", vA["ok"],
            f"worst {vA['worst_run']} long {vA['n_long']} floating {vA['n_floating']}; runs through the ruled lines "
            f"(run, site backed frac, min bite) {lineruns}")
    for w in WINGS:
        keep = ~fix_mask(ST, w, M)
        Sd = subset(ST, keep); Sd["_wid"], Sd["_tool"] = ST["_wid"], ST["_tool"]
        vd, _ = verdict(Sd)
        fd, _, bd = line_backing(Sd, w, *RULED[w])
        control(f"P3B-c {w} {FIXNAME} deleted (site and course 0.44)", vd["ok"] and fd == 1.0,
                f"worst {vd['worst_run']} long {vd['n_long']} floating {vd['n_floating']}; site backed {fd:.4f} min bite {bd:.3f}")
    ctl_interior(ST, runs, M)
    ctl_z332(RA, SA)
    ctl_subdiv(RA, vA, lineruns)
    ctl_points(SA)
    oke2, ev2 = evidence(dict(rc=0, log=str(ARCH_LOG), t_start=None, sha256=sha(ARCH), project_sha256=sha(SRC)), ARCH, None)
    control("P3B-c exit-only evidence (archive cli.log rc 0, NON_CRITICAL cantilever warnings, no path verdict)", oke2, f"{ev2}")
    # CURL controls (FINAL-I I-3): (a) the retired fb2 lip slice (a real deposited regression); (b) synthetic: the archive's worst
    # 0.68 Outer wall run offset 0.30 away from the 0.44 footprint
    S2 = wing_set(P.load(str(FB2_GC), PLATE))
    m2 = curl_measure(S2)
    r2 = [curl_verdict(m2[zc], zc) for zc in CURL_ARCH]
    control(f"P3B-c CURL fb2 lip slice {FB2_GC.parent.name}/{FB2_GC.name} {sha(FB2_GC)[:12]} (same gate, both courses)",
            all(x[0] for x in r2), " | ".join(x[1] for x in r2))
    ms = curl_offset_worst(SA, mA, 0.68, "Outer wall", 0.30)
    okS, txS = curl_verdict(ms, 0.68)
    control(f"P3B-c CURL synthetic: archive worst 0.68 Outer wall run ({ms['offset_run']}) offset 0.30 outward", okS, txS)
    RES_J["curl"]["controls"] = dict(fb2={f"{zc:.2f}": {k: v for k, v in m2[zc].items() if k not in ("runs", "_prev")} for zc in CURL_ARCH},
                                     synthetic={k: v for k, v in ms.items() if k not in ("runs", "_prev")})
    # ---------------------------------------------------------------- INFO
    cost(RT, RA, inf)
    census(ST, SA)
    fig_overlay(M, RA, ST, "p3b_brim.png")
    return ok


def subdivide(R, rows, piece=0.5):
    """split the given rows into <= piece commands in place of the originals (file order kept)."""
    n = len(R["x0"])
    rows = set(int(i) for i in rows)
    idx, s0, s1 = [], [], []
    for i in range(n):
        if i in rows:
            L = math.hypot(R["x1"][i] - R["x0"][i], R["y1"][i] - R["y0"][i])
            k = max(1, int(math.ceil(L / piece)))
            for j in range(k):
                idx.append(i); s0.append(j / k); s1.append((j + 1) / k)
        else:
            idx.append(i); s0.append(0.0); s1.append(1.0)
    idx = np.array(idx); s0 = np.array(s0); s1 = np.array(s1)
    S = {k: (v[idx] if isinstance(v, np.ndarray) and v.shape[:1] == (n,) else v) for k, v in R.items()}
    for c in ("x", "y"):
        a, b = R[c + "0"][idx], R[c + "1"][idx]
        S[c + "0"], S[c + "1"] = a + s0 * (b - a), a + s1 * (b - a)
    S["E"] = R["E"][idx] * (s1 - s0)
    return S


def ctl_interior(ST, runs_t, M):
    """anchors kept, interior fix deleted under the middle 12.459 of the longest z 0.44 road along the LE band (L wing).  Judged
    on that road itself (its own run <= 4.0 with both ends anchored), so the control discriminates even when another road fails."""
    o = ST["_wid"]["Wing_L"]
    ln = LineString(RULED["Wing_L"])
    m = site_mask(ST) & (ST["obj"] == o)
    L = np.hypot(ST["x1"] - ST["x0"], ST["y1"] - ST["y0"])
    mid = np.column_stack([(ST["x0"] + ST["x1"]) / 2, (ST["y0"] + ST["y1"]) / 2])
    near = m & (L >= 20.0)
    dd = np.full(len(L), np.inf)
    dd[near] = sh.distance(ln, sh.points(mid[near]))
    k = int(np.argmin(dd))
    a = np.array([ST["x0"][k], ST["y0"][k]]); b = np.array([ST["x1"][k], ST["y1"][k]])
    u = (b - a) / np.linalg.norm(b - a); Lk = float(L[k]); c = a + u * Lk / 2
    brim = np.where(fix_mask(ST, "Wing_L", M))[0]
    S2 = subdivide(ST, brim, 0.25)
    S2["_wid"], S2["_tool"] = ST["_wid"], ST["_tool"]
    bm = fix_mask(S2, "Wing_L", M)
    pm = np.column_stack([(S2["x0"] + S2["x1"]) / 2, (S2["y0"] + S2["y1"]) / 2]) - c
    t = pm @ u; nrm = np.abs(pm @ np.array([-u[1], u[0]]))
    drop = bm & (np.abs(t) <= 12.459 / 2) & (nrm <= 1.5)
    S3 = subset(S2, ~drop); S3["_wid"], S3["_tool"] = ST["_wid"], ST["_tool"]
    v3, r3 = verdict(S3)
    # the chosen road's own run
    rr = [r for r in r3 if r["obj"] == o and np.min(sh.distance(LineString([a, b]), sh.points(np.array(r["pts"])))) < 0.02]
    pts = sample(a, b)
    fp = P.capsule_union(S3, (S3["obj"] == o) & (S3["ztop"] <= 0.2001))
    bite = BW / 2 - sh.distance(fp, sh.points(pts)) if not fp.is_empty else np.full(len(pts), -9.0)
    road_ok = bool(rr) and all(r["run"] <= 4.0 and r["anchored_both"] for r in rr)
    # the same road judged on the unmodified trial (must pass there for the control to discriminate)
    r0 = [r for r in runs_t if r["obj"] == o and np.min(sh.distance(LineString([a, b]), sh.points(np.array(r["pts"])))) < 0.02]
    info("P3B-c interior control baseline: the chosen road on the trial", f"runs {[(r['run'], r['anchored_both']) for r in r0][:3]}")
    control(f"P3B-c anchors kept, interior {FIXNAME} under the middle 12.459 of the z 0.44 LE road (row L {Lk:.3f}) deleted",
            road_ok, f"course verdict {v3['ok']} worst {v3['worst_run']} long {v3['n_long']} floating {v3['n_floating']}; that road: runs "
                      f"{[(r['run'], r['anchored_both']) for r in rr][:3]}, end bites {bite[0]:.3f}/{bite[-1]:.3f} midpoint "
                      f"{bite[len(bite) // 2]:.3f}; {FIXNAME} pieces deleted {int(drop.sum())}")


def ctl_z332(RA, SA):
    """the archive Z3.32 12.459 road (ends bite 0.202, midpoint -0.100) on its own."""
    L = np.hypot(SA["x1"] - SA["x0"], SA["y1"] - SA["y0"])
    k = np.where((np.abs(SA["ztop"] - 3.32) < 1e-4) & (SA["obj"] == SA["_wid"]["Wing_L"]) & (np.abs(L - 12.459) < 0.002))[0]
    if len(k) != 1:
        control("P3B-c Z3.32 12.459 road (not found)", True, f"found {len(k)}")
        return
    k = int(k[0])
    test = np.zeros(len(L), bool); test[k] = True
    runs = P.unbacked_runs(SA, test)
    v = P.run_verdict(runs)
    zs = np.unique(np.round(SA["ztop"], 4)); zp = zs[np.searchsorted(zs, 3.32) - 1]
    back = (np.abs(SA["ztop"] - zp) < 1e-4)
    fp = P.capsule_union(SA, back)
    a = np.array([SA["x0"][k], SA["y0"][k]]); b = np.array([SA["x1"][k], SA["y1"][k]])
    pts = sample(a, b)
    bite = float(SA["w"][k]) / 2 - sh.distance(fp, sh.points(pts))
    control("P3B-c archive Z3.32 12.459 road alone (anchors kept, interior unbacked)", v["ok"],
            f"run {v['worst_run']} anchored both {all(r['anchored_both'] for r in runs)}; end bites {bite[0]:.3f}/{bite[-1]:.3f} "
            f"midpoint {bite[len(bite) // 2]:.3f} (challenger 0.202 / -0.100)")


def ctl_subdiv(RA, vA, lineruns):
    rows = [int(np.where(RA["line"] == LINES_[w])[0][0]) for w in WINGS]
    R2 = subdivide(RA, rows, 0.5)
    S2 = wing_set(R2)
    v2, runs2 = verdict(S2)
    lr = {}
    for w in WINGS:
        ln = LineString(RULED[w])
        rr = [r for r in runs2 if r["obj"] == S2["_wid"][w] and abs(r["z"] - 0.44) < 1e-4
              and np.min(sh.distance(ln, sh.points(np.array(r["pts"])))) < 0.05]
        lr[w] = max([r["run"] for r in rr], default=0.0)
    inv = all(abs(lr[w] - lineruns[w][0]) <= 0.01 for w in WINGS) and v2["ok"] == vA["ok"]
    control("P3B-c subdivision spoof: archive lines 8919 / 11633 split into 0.5 commands (run must be unchanged)",
            v2["ok"] or not inv, f"worst {v2['worst_run']} floating {v2['n_floating']}; line runs {lr} vs unsplit "
            f"{ {w: lineruns[w][0] for w in WINGS} } (invariant {inv})")


def ctl_points(SA):
    """prescribed backing points (0.02 dabs at z 0.20) every 7.9 along both lines incl. the ends: a point checker passes."""
    add = []
    for w in WINGS:
        a, b = map(np.array, RULED[w])
        L = np.linalg.norm(b - a); u = (b - a) / L
        for s in np.r_[np.arange(0, L, 7.9), L]:
            p = a + u * s
            add.append((w, p - u * 0.01, p + u * 0.01))
    n = len(SA["x0"])
    S = {k: (np.concatenate([v, np.repeat(v[:1], len(add))]) if isinstance(v, np.ndarray) and v.shape[:1] == (n,) else v)
         for k, v in SA.items()}
    first0 = int(np.where(np.abs(SA["ztop"] - 0.20) < 1e-4)[0][0])
    for j, (w, p0, p1) in enumerate(add):
        i = n + j
        for kk in S:
            if isinstance(S[kk], np.ndarray) and S[kk].shape[:1] == (n + len(add),):
                S[kk][i] = SA[kk][first0]
        S["obj"][i] = SA["_wid"][w]; S["ztop"][i] = 0.20; S["h"][i] = 0.20
        S["x0"][i], S["y0"][i], S["x1"][i], S["y1"][i] = p0[0], p0[1], p1[0], p1[1]
        S["w"][i] = 0.42; S["E"][i] = 0.001
    S["_wid"], S["_tool"] = SA["_wid"], SA["_tool"]
    # a prescribed-point checker: bite at the dab points only
    pc = []
    for w in WINGS:
        fp = P.capsule_union(S, (S["obj"] == S["_wid"][w]) & (np.abs(S["ztop"] - 0.20) < 1e-4))
        pts = np.array([(p0 + p1) / 2 for ww, p0, p1 in add if ww == w])
        pc.append(bool(np.all(BW / 2 - sh.distance(fp, sh.points(pts)) >= P.BITE)))
    v, runs = verdict(S)
    control("P3B-c prescribed-point spoof: 0.02 dabs every 7.9 on both lines (point checker "
            f"{'PASS' if all(pc) else 'FAIL'})", v["ok"], f"sampled chain: worst {v['worst_run']} long {v['n_long']} "
                                                          f"floating {v['n_floating']}")


def cost(RT, RA, inf):
    with zipfile.ZipFile(GC) as z:
        gt = z.read(f"Metadata/plate_{PLATE}.gcode").decode()
    with zipfile.ZipFile(ARCH) as z:
        ga = z.read(f"Metadata/plate_{PLATE}.gcode").decode()
    a, t = G11.plate_stats(ga), G11.plate_stats(gt)
    d = dict(trial=dict(t=G11.hms(t["seconds"]), g=round(t["grams"], 2), changes=t["changes"], m620=t["m620_blocks"]),
             archive=dict(t=G11.hms(a["seconds"]), g=round(a["grams"], 2), changes=a["changes"], m620=a["m620_blocks"]),
             dt=G11.hms(t["seconds"] - a["seconds"]) if t["seconds"] >= a["seconds"] else "-" + G11.hms(a["seconds"] - t["seconds"]),
             dg=round(t["grams"] - a["grams"], 2), dchg=t["changes"] - a["changes"])
    info("P3B-COST plate 3 trial vs archive (FINAL-I I-2 expected 5:26:45 / 114.36 g / 114; caps HELD under OD1)", json.dumps(d))
    RES_J["cost"] = d
    if KFB1:
        pg = ROOT / "build/run78p3b/p3brim.gcode.3mf"         # the FINAL-K primary trial 05186e19
        with zipfile.ZipFile(pg) as z:
            p = G11.plate_stats(z.read(f"Metadata/plate_{PLATE}.gcode").decode())
        dk = dict(primary=dict(sha=sha(pg)[:8], t=G11.hms(p["seconds"]), g=round(p["grams"], 2), changes=p["changes"]),
                  dt_s=round(t["seconds"] - p["seconds"], 1), dg=round(t["grams"] - p["grams"], 2), dchg=t["changes"] - p["changes"])
        info("P3B-COST K-5 fb1 vs the primary trial (expected +0:01-0:03 / +0.1-0.3 g / 0 changes)", json.dumps(dk))
        gate("P3B-CAP R19 P3 <= 6:15:00 / 128 g / 125 changes", t["seconds"] <= 6 * 3600 + 15 * 60 and t["grams"] <= 128.0 and
             t["changes"] <= 125, f"{G11.hms(t['seconds'])} / {t['grams']:.2f} g / {t['changes']}")
        RES_J["cost"]["kfb1_vs_primary"] = dk


def census(ST, SA):
    out_ = {}
    for tag, S in (("trial", ST), ("archive", SA)):
        m = np.isin(S["obj"], list(S["_wid"].values())) & ~P.feat_mask(S, P.SKIP_TEST) & (S["ztop"] <= 1.1601)
        runs = P.unbacked_runs(S, m)
        z = {}
        for r in runs:
            if r["run"] > 4.0 or not r["anchored_both"]:
                k = f"{r['z']:.2f}"
                z.setdefault(k, [0, 0.0]); z[k][0] += 1; z[k][1] = max(z[k][1], r["run"])
        out_[tag] = {k: (v[0], round(v[1], 2)) for k, v in sorted(z.items())}
    info("P3B-CENSUS wing runs > 4.0 or floating by course z <= 1.16 (count, worst) - 0.44 is ANCHOR, 0.68 / 0.92 are CURL "
         "(FINAL-I I-3); course >= 1.16 stays INFO", json.dumps(out_))
    RES_J["census"] = out_


def main():
    ok = True
    if "prep" in STAGES:
        ok &= prep()
    M = None
    if "overlay" in STAGES:
        o, M = overlay()
        ok &= o
    if "slice" in STAGES:
        ok &= gate("P3B-SLICE BambuStudio CLI rc 0 (plate 3 only)", slice_(), json.loads((OUT / "slice_info.json").read_text())
                   ["sha256"] or "")
    if "gate" in STAGES:
        if M is None:
            M = maps()
        ok &= run_gate(M, ok)
    info("P3B SUMMARY", f"gates {'all PASS' if ok else 'FAIL'}; fails {[s for s in Q.LINES if s.startswith('GATE') and ': FAIL' in s]}"
         f"; broken controls {[s for s in Q.LINES if 'NEGATIVE CONTROL BAD' in s]}")
    (OUT / "c31p3brim.json").write_text(json.dumps(RES_J, indent=1, default=str) + "\n")
    (OUT / "c31p3brim.txt").write_text("\n".join(Q.LINES) + "\n")
    return ok


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
