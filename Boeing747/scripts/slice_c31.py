"""C31 F8-LIFT / Z10 / Z14: the kit input as ONE seven-plate project (P2S, AMS slots unchanged) and per-plate CLI slices.

usage: slice_c31.py KIT OUT [--slice=1,2,4,7] [--p2=r14|wrongid|b032|shift|flat] [--p3=PROJ] [--p5=DIR] [--pjt=DIR]
  KIT  C31 kit run (geometry.json, stl/, stl/mod/); OUT fresh folder: OUT/work (inputs), OUT/pN.gcode.3mf (one CLI per plate,
       run in parallel), OUT/slice_c31.json (layout bed = R a + offset, P2 profile, inputs).  The packed Boeing747.gcode.3mf is
       made by c31pack.py from these per-plate slices and the archives (D-C31-F8-2: P3 / P5 / PJ-T31 G-code transplanted).
Plates (surrogate run9-160 poses, FINAL-I / R19 recipe = "0.20mm Standard @BBL P2S" at 0.24, first layer 0.20, prime tower 32):
  P1 Fuselage_Fore yaw -45, bbox min (10, 10) (J1 male_mod 100 %, key enforcer, blockers with the C31 sockets, cg_mod 37.5:137.5 28 %)
  P2 Fuselage_Aft  yaw 0,   bbox min (45, 70) (sleeve_mod, TAIL / APU blockers; R14 profile 0.24 -> 0.28 at the crown band top)
  P3 the archive objects of --p3 plate 3 (wings + engines, 8 mm brim), P4 Stand yaw -45 at (7, 7),
  P5 the archive P5 objects (--p5), P6 the archive PJ-T31 objects (--pjt), P7 PJ-S31 (fore stub -45 as P1, aft stub 0 as P2, mono white)
--p2 controls (R14 / Z10, must FAIL the P2 gate): wrongid = profile bound to object 1; b032 = 0.32 band; shift = a valid 0.28 band
  started 10.0 below the crown band (on the body); flat = no profile (fallback: all 0.24).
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
import trimesh

sys.path.insert(0, str(Path(__file__).parent))
import c30geo as G  # noqa: E402
import c30slice_lib as L  # noqa: E402
import c31geo as C  # noqa: E402
import c31m3f as X  # noqa: E402
PJS_FULL = {"sparse_infill_density": "100%", "sparse_infill_pattern": "zig-zag", "wall_loops": "3"}   # = proof_c30.PJS_FULL (import would mkdir argv[2])

KIT = Path(sys.argv[1]).resolve()
OUT = Path(sys.argv[2]).resolve()
opt = dict(a[2:].split("=", 1) if "=" in a else (a[2:], "1") for a in sys.argv[3:] if a.startswith("--"))
BUILD = CP.c31("build")
P3PRJ = Path(opt.get("p3", BUILD / "run78p3b/input_brim.3mf"))
P5DIR = Path(opt.get("p5", BUILD / "run65p5/design"))
PJTDIR = Path(opt.get("pjt", BUILD / "run61j/pjt3/pjt"))
SURR = CP.c31("review/challenger/run9-160")
# C31b (deleted scratch): the P3 yaw table may come from a regenerated placement.json (c31b_inputs.py placement; derived from the
# repo data/slice_c31.json layout) - --p3place=FILE; default the C31 challenger surrogate's placement.json.
P3PLACE = Path(opt.get("p3place", SURR / "placement.json"))
SLICE = [int(k) for k in opt.get("slice", "1,2,4,7").split(",") if k]
P2MODE = opt.get("p2", "r14")
OUT.mkdir(parents=True, exist_ok=False)
work = OUT / "work"
work.mkdir()
geo = json.loads((KIT / "geometry.json").read_text())
S = G.S
LOG = dict(argv=sys.argv[1:], kit=str(KIT), p3=str(P3PRJ), p5=str(P5DIR), pjt=str(PJTDIR), p2_mode=P2MODE)
BODY_SET = {"wall_loops": "3", "enable_support": "1", "support_type": "tree(auto)", "support_on_build_plate_only": "1",
            "support_threshold_angle": "30", "support_filament": "1", "support_interface_filament": "1",
            "support_top_z_distance": "0.2", "support_bottom_z_distance": "0.2", "support_interface_top_layers": "2",
            "support_object_xy_distance": "0.35", "raft_layers": "2", "raft_contact_distance": "0.2",
            "brim_type": "no_brim", "elefant_foot_compensation": "0", "flush_into_objects": "0", "flush_into_infill": "0",
            "flush_into_support": "1"}
CG_MOD = opt.get("cg-mod", "37.5:137.5:28%")              # surrogate cg_mod part: aircraft x 37.5 .. 137.5, density 28
AFT_DY = float(opt.get("aft-dy", "0.0"))                    # C31b seam-backing trial: aft receiver objects (P2, PJS_aft) bed y shift
P = dict(Fuselage_Fore=(-45, (10.0, 10.0)), Fuselage_Aft=(0, (45.0, 70.0 + AFT_DY)), Stand=(-45, (7.0, 7.0)))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def group(grp):
    sl, _ = X.kit_slots(KIT, grp)
    return sl


def mf(v, f):
    return G.from_arrays(np.asarray(v, float), np.asarray(f))


def arr(m):
    v, f = G.mesh_arrays(m)
    return np.asarray(v, float), np.asarray(f)


plates, spec, layout, profiles = [], {}, {}, {}
oid = [0]


def add_object(plate, name, bodies, R, bbmin=None, xy=None, settings=None, mods=(), parts_spec=None, zfloor=True):
    """bodies {slot: (V, F)} aircraft (source) frame; bed = R a + offset with the union bbox min at bbmin (x, y, 0) or the
    bbox centre at xy.  mods: [(name, V, F, subtype)] same source frame (clamped to z >= 0)."""
    oid[0] += 1
    i = oid[0]
    allv = np.vstack([v for v, _ in bodies.values()]) @ R.T
    lo, hi = allv.min(0), allv.max(0)
    if bbmin is not None:
        offset = np.array([bbmin[0] - lo[0], bbmin[1] - lo[1], -lo[2]])
    else:
        offset = np.array([xy[0] - (lo[0] + hi[0]) / 2, xy[1] - (lo[1] + hi[1]) / 2, -lo[2]])
    lo, hi = lo + offset, hi + offset
    b = [float(lo[0]), float(lo[1]), float(hi[0]), float(hi[1])]
    assert min(b) >= 4 and max(b) <= 252 and hi[2] <= 252, (name, b, hi[2])
    objs = plates[plate - 1]["objects"]
    for slot, (v, f) in sorted(bodies.items()):
        p = work / f"{name}-{slot}.stl"
        L.write_stl(p, v @ R.T + offset, f)
        objs.append(dict(path=str(p), count=1, filaments=[slot], assemble_index=[i]))
    for mn, v, f, sub in mods:
        p = work / f"{name}-{mn}.stl"
        vv = v @ R.T + offset
        if zfloor:
            vv[:, 2] = np.maximum(vv[:, 2], 0.0)
        L.write_stl(p, vv, f)
        objs.append(dict(path=str(p), count=1, filaments=[1], assemble_index=[i], subtype=sub))
    vol = {s: trimesh.Trimesh(v, f).volume for s, (v, f) in bodies.items()}
    sp = dict(name=name, extruder=max(vol, key=vol.get), settings=dict(settings or {}))
    if parts_spec:
        sp["parts"] = parts_spec
    spec[str(i)] = sp
    layout[name] = dict(plate=plate, obj=i, bounds=b, top=float(hi[2]), rot=R.tolist(), offset=offset.tolist())
    return offset, i


def stand_socket_blocker():
    key = next((k for k in ("stand31", "stand30") if k in geo), None)
    if key:
        s31 = geo[key]
        a = math.radians(-s31["pitch_deg"])
        Rq = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
        hx, hy = s31["socket_half"]
        ld = s31["lead"]
        sock = G.box(-(hx + ld + .3), hx + ld + .3, -(hy + ld + .3), hy + ld + .3, s31["socket_q"][0],
                     s31["socket_q"][2] + .3).transform(tuple(tuple(float(x) for x in Rq[i]) + (float(s31["pivot"][i]),)
                                                          for i in range(3)))
        return sock, key
    st = next(j for j in geo["joints"] if j["part"] == "Stand")
    pr = np.array(st["probes"]).reshape(3, 8, 3) * S
    ax = (pr[:, 0] + pr[:, 1]) / 2
    ez = (ax[2] - ax[0]) / np.linalg.norm(ax[2] - ax[0])
    ex = (pr[0, 0] - pr[0, 1]); ex /= np.linalg.norm(ex)
    ey = np.cross(ez, ex)
    q0 = ax[0] - ez * 1.5 * S
    Rq = np.column_stack([ex, ey, ez])
    return G.box(-(1.6 * S + .3), 1.6 * S + .3, -(1.2 * S + .3), 1.2 * S + .3, -.65, 7.30 * S).transform(
        tuple(tuple(float(x) for x in Rq[i]) + (float(q0[i]),) for i in range(3))), "C29 probes x S"


mod = {p.stem: trimesh.load(p, process=True) for p in (KIT / "stl" / "mod").glob("*.stl")}
zb = 8.0 * S                                  # C29 B1 tree limit (aircraft z 8.0) x S
# ------------------------------------------------------------------ P1 fore body
plates.append(dict(plate_name="C31 747 1:160 - P1 fore fuselage (J1 male)", need_arrange=False, objects=[]))
fore = group("Fuselage_Fore")
if "e3" in opt:                               # G4b E3 control: untrimmed fore keel (the C30 trim 0.03641 undone) -> phase off the aft grid
    _k = min(v[:, 2].min() for v, _ in fore.values())
    for _s, (_v, _f) in list(fore.items()):
        _v = _v.copy(); _v[_v[:, 2] < _k + 1e-4, 2] -= float(opt["e3"]); fore[_s] = (_v, _f)
    LOG["e3"] = float(opt["e3"])
fv = np.vstack([v for v, _ in fore.values()])
keel_f = float(fv[:, 2].min())
x0, x1 = fv[:, 0].min() - 1, fv[:, 0].max() + 1
ym = np.abs(fv[:, 1]).max() + 1
key_extension=float(opt.get("am22-cut","0"))
assert key_extension in (0.,1.)
if key_extension:
    assert float(opt.get("am22","0"))==0.
    LOG["am22_cut"]=key_extension
blk = [G.box(x0, x1, -ym, ym, zb, fv[:, 2].max() + 1)
       - G.box(G.X_CUT + 0.2, G.X_CUT + 19 + key_extension, G.KEY_Y - 0.7, G.KEY_Y + 0.7, zb - 1, G.KEY_Z - G.KEY_H / 2 + 0.35)]   # J1: support only under the male flat (C31b: at KEY_Y)
sock_log = {}
for g in G.UNITS:                              # C31 gear sockets (c31geo.socket_cut voids) + 0.30 apron, 0.65 below
    void, _, _ = C.socket_cut(g)
    b = void.bounding_box()
    blk.append(G.box(b[0] - .3, b[3] + .3, b[1] - .3, b[4] + .3, b[2] - .65, b[5] + .05))
    sock_log[g] = [round(float(t), 4) for t in b]
sock, sock_src = stand_socket_blocker()
blk.append(sock)
blk.append(G.box(-1.0 * S, 10.0 * S, -15 * S, 15 * S, 0.0, 40.0 * S))      # radome
LOG["p1_blockers"] = dict(gear_socket_bbox=sock_log, stand_socket=sock_src, zb=zb)
mods = [("male_mod",) + arr(mf(mod["male_mod"].vertices, mod["male_mod"].faces)) + ("modifier_part",),
        ("enforcer",) + arr(mf(mod["enforcer"].vertices, mod["enforcer"].faces)) + ("support_enforcer",),
        ("blocker",) + arr(G.union(blk)) + ("support_blocker",)]
p1_parts = {"Fuselage_Fore-male_mod.stl": PJS_FULL}
if CG_MOD != "0":
    cx0, cx1, dens = CG_MOD.split(":")
    fu = G.union([mf(v, f) for v, f in fore.values()])
    cgm = fu ^ G.box(float(cx0), float(cx1), -ym - 5, ym + 5, keel_f + 0.8, fv[:, 2].max() + 5)
    mods.append(("cg_mod",) + arr(cgm) + ("modifier_part",))
    p1_parts["Fuselage_Fore-cg_mod.stl"] = {"sparse_infill_density": dens, "sparse_infill_pattern": "zig-zag"}
    LOG["cg_mod"] = dict(x=[float(cx0), float(cx1)], density=dens, z0=keel_f + 0.8, cad_vol=round(cgm.volume(), 2))
yaw, bm = P["Fuselage_Fore"]
if "am22" in opt:
    # Move the entire fore object including blockers, enforcer and modifiers.
    # The prime tower is a fixed process setting (SURR-SET).
    axis=float(opt["am22"])
    assert axis in (.4,-.4,.8,-.8,0.)
    bm=np.array(bm)+axis*X.rz(yaw)[:2,0]
    LOG["am22"]=axis
add_object(1, "Fuselage_Fore", fore, X.rz(yaw), bbmin=bm, settings=dict(BODY_SET), mods=mods, parts_spec=p1_parts)

# ------------------------------------------------------------------ P2 aft body
plates.append(dict(plate_name="C31 747 1:160 - P2 aft fuselage, fin and tailplanes (receiver)", need_arrange=False, objects=[]))
aft = group("Fuselage_Aft")
av = np.vstack([v for v, _ in aft.values()])
keel_a = float(av[:, 2].min())
TAIL = [(0, 160.0, 192.0), (5.5, 169.4, 193.2), (16.0, 178.9, 196.2), (25.0, 187.1, 198.9), (29.9, 190.5, 199.9),
        (31.3745, 192.1, 200.0)]
TAIL = [(a * S, b * S, c * S) for a, b, c in TAIL]
x_tail0 = 158.0 * S
ztop = av[:, 2].max() + 1
xlo, xhi = G.X_CUT - 1, av[:, 0].max() + 1
ymax = np.abs(av[:, 1]).max() + 1
ablk = [G.box(xlo, x_tail0, -ymax, ymax, zb, ztop)]
ys = np.linspace(0, TAIL[-1][0], 400)
le = np.interp(ys, [r[0] for r in TAIL], [r[1] for r in TAIL])
te = np.interp(ys, [r[0] for r in TAIL], [r[2] for r in TAIL])
for xa in np.arange(x_tail0, xhi, 1.0):
    xb = min(xa + 1.0, xhi)
    cover = ys[(le <= xa) & (te >= xb)]
    sel = (av[:, 0] >= xa - .5) & (av[:, 0] <= xb + .5) & (av[:, 2] < 20.5 * S)
    yb = float(np.abs(av[sel, 1]).max()) + .30 if sel.any() else 0.0
    if len(cover):
        ya, yo = max(yb, float(cover.min())), float(cover.max())
        if ya < yo:
            ablk.append(G.box(xa, xb, -ya, ya, zb, ztop))
            for s_ in (-1, 1):
                ablk.append(G.box(xa, xb, *sorted((s_ * yo, s_ * ymax)), zb, ztop))
            continue
    ablk.append(G.box(xa, xb, -ymax, ymax, zb, ztop))
apu = geo["apu_z"] * S
ablk.append(G.box(192.95 * S, 195.80 * S, -.725 * S, .725 * S, apu - .725 * S, apu + .725 * S))
amods = [("sleeve_mod",) + arr(mf(mod["sleeve_mod"].vertices, mod["sleeve_mod"].faces)) + ("modifier_part",),
         ("blocker",) + arr(G.union(ablk)) + ("support_blocker",)]
yaw, bm = P["Fuselage_Aft"]
off2, o2 = add_object(2, "Fuselage_Aft", aft, X.rz(yaw), bbmin=bm, settings=dict(BODY_SET), mods=amods,
                      parts_spec={"Fuselage_Aft-sleeve_mod.stl": PJS_FULL})
# R14: 0.24 below z_switch = installed crown (aft within X_CUT + 2.0) + 1.0, snapped UP to the 0.24 object grid; 0.28 above.
sel = av[:, 0] <= G.X_CUT + 2.0
crown = float(av[sel, 2].max())
target = crown + 1.0 - keel_a
zsw = math.ceil(round(target / 0.24, 6)) * 0.24
top2 = float(av[:, 2].max() - keel_a)
prof = [(0.0, 0.24), (zsw - .0125, 0.24), (zsw, 0.28), (top2, 0.28)]
pid = o2
if P2MODE == "wrongid":
    pid = 1
elif P2MODE == "b032":
    prof = [(0.0, 0.24), (zsw - .0125, 0.24), (zsw, 0.32), (top2, 0.32)]
elif P2MODE == "shift":
    zs_ = zsw - 10.08                         # 42 x 0.24 below the ruled switch: a valid 0.28 band on the body
    prof = [(0.0, 0.24), (zs_ - .0125, 0.24), (zs_, 0.28), (top2, 0.28)]
if P2MODE != "flat":
    profiles[pid] = prof
LOG["p2_profile"] = dict(mode=P2MODE, object_id=pid, aft_obj=o2, crown_aircraft_z=round(crown, 5), keel_aft=keel_a,
                         target_object_z=round(target, 5), switch_object_z=round(zsw, 4), switch_aircraft_z=round(zsw + keel_a, 5),
                         pts=prof if P2MODE != "flat" else None, key_z=G.KEY_Z)

# ------------------------------------------------------------------ P3 archive objects (FINAL-I primary recipe, C31 meshes)
am7=opt.get("am7")
if am7 in ("b","a"):
    import c31p3brim as B
    import shapely as sh
    B.MESHES=KIT
    B.SRC=P3PLACE.parent/"p3base.3mf"
    mort=B.mortise_footprints()
    roots=B.pylon_root_footprints()
    for w in B.WINGS:
        R,t=B.bed_xform(w)
        vs=np.vstack([v for v,f in group(w).values()])
        key=vs[np.abs(vs[:,1])<39.749]
        tongue=sh.convex_hull(sh.multipoints((key@R.T+t)[:,:2]))
        keep=sh.union_all([tongue,roots[w],*[p for n,p in mort[w]]]).buffer(.35)
        (work/(w+".wkb")).write_bytes(keep.wkb)
plates.append(dict(plate_name="747 1:160 - P3 wings and powerplants"+(" (tongue stock)" if "am17" in opt else " (snug support)" if am7 and am7!="seam" else " (8 mm LE brim)"), need_arrange=False, objects=[]))
SKIP_P = {"name", "matrix", "source_file", "source_object_id", "source_volume_id", "source_offset_x", "source_offset_y",
          "source_offset_z", "extruder"}


def archive_objects(prj, plate):
    out = []
    with zipfile.ZipFile(prj) as z:
        cfg = ET.fromstring(z.read("Metadata/model_settings.config"))
        cobj = {o.get("id"): o for o in cfg.findall("object")}
        for o in X.plate_objects(prj, plate):
            co = cobj[o["oid"]]
            st = {m.get("key"): m.get("value") for m in co.findall("metadata") if m.get("key") and m.get("key") not in ("name", "extruder")}
            ext = int(X.meta(co, "extruder") or 1)
            pmeta = {p.get("id"): p for p in co.findall("part")}
            parts = []
            for c in o["comps"]:
                pe = pmeta[c["cid"]]
                pst = {m.get("key"): m.get("value") for m in pe.findall("metadata") if m.get("key") and m.get("key") not in SKIP_P}
                V, F = X.read_part(z, c["path"], c["cid"])
                parts.append(dict(part=c["part"], subtype=c["subtype"], extruder=int(X.meta(pe, "extruder") or ext), settings=pst,
                                  V=X.to_bed(V, c["T"], o["T"], o["org"]), F=F))
            out.append(dict(name=o["name"], settings=st, extruder=ext, parts=parts))
    return out


p3_log = {}
for o in archive_objects(P3PRJ, 3):
    if "am17" in opt and o["name"] in ("Wing_L","Wing_R"):
        assert am7=="seam" and len(o["parts"])==1
        from c32stock import stock
        pt=o["parts"][0]
        enforce=opt["am17"]=="enforcer"
        if "am21" in opt:
            assert enforce and float(opt["am21"]) in (.20,1.)
            o["settings"]["filter_out_gap_fill"]=opt["am21"]
        V,F,record=stock(o["name"],pt["V"],pt["F"],1. if enforce else float(opt["am17"]))
        if enforce:
            record.update(enforcer=True,top=.44)
            o["settings"].update(enable_support="1",support_type="normal(manual)",support_style="snug",
                support_on_build_plate_only="1",support_top_z_distance="0.24",support_object_xy_distance="0.35",
                support_interface_top_layers="2",support_interface_spacing="0",support_filament="3",support_interface_filament="3")
        LOG.setdefault("bar",{})[o["name"]]=record
        o["parts"].append(dict(part=o["name"]+"_stock",subtype="support_enforcer" if enforce else "normal_part",
                               extruder=pt["extruder"],settings={},V=V,F=F))
    if am7 and am7!="seam" and o["name"] in ("Wing_L","Wing_R"):
        o["settings"].update(enable_support="1",support_type="normal(auto)",support_style="snug",
            support_on_build_plate_only="1",support_threshold_angle="45",
            support_top_z_distance="0.20",support_bottom_z_distance="0.20",support_object_xy_distance="0.35",
            support_interface_top_layers="2",support_interface_spacing="0.50",raft_layers="0" if am7=="bare" else "2",
            raft_contact_distance="0.20",brim_type="no_brim",brim_width="0",elefant_foot_compensation="0")
        if am7 in ("a","b"):
            o["settings"].update(raft_layers="2" if am7=="a" else "0",
                support_interface_spacing="0",support_filament="0",support_interface_filament="0",
                raft_first_layer_density="100%")
            V,F=B._prism(sh.from_wkb((work/(o["name"]+".wkb")).read_bytes()),0.,11.)
            o["parts"].append(dict(part=o["name"]+"_keep",subtype="support_blocker",
                                  extruder=o["extruder"],settings={},V=V,F=F))
    elif am7 in ("all","a"):
        o["settings"].update(raft_layers="2",raft_contact_distance="0.20",brim_type="no_brim",brim_width="0")
    oid[0] += 1
    i = oid[0]
    pspec = {}
    for pt in o["parts"]:
        fn = f"P3_{pt['part']}.stl"
        L.write_stl(work / fn, pt["V"], pt["F"])
        e = dict(path=str(work / fn), count=1, filaments=[pt["extruder"]], assemble_index=[i])
        if pt["subtype"] != "normal_part":
            e["subtype"] = pt["subtype"]
        plates[2]["objects"].append(e)
        if pt["settings"]:
            pspec[fn] = pt["settings"]
    spec[str(i)] = dict(name=o["name"], extruder=o["extruder"], settings=o["settings"], **({"parts": pspec} if pspec else {}))
    # layout: bed = R a + t with R = rz(yaw) x kit print rotation (c31p3brim.prep_brim_c31), t from the bbox minima
    yaw = json.loads(P3PLACE.read_text())[o["name"]]["yaw"]
    R = X.rz(yaw) @ np.array(geo["rotations"][o["name"]])[:3, :3]
    sl = group(o["name"])
    a = np.vstack([v for v, _ in sl.values()]) @ R.T
    bv = np.vstack([pt["V"] for pt in o["parts"] if pt["subtype"] == "normal_part"])
    t = bv.min(0) - a.min(0)
    err = float(np.abs((a + t).max(0) - bv.max(0)).max())
    assert err < 2e-3, (o["name"], err)
    layout[o["name"]] = dict(plate=3, obj=i, bounds=[float(bv[:, 0].min()), float(bv[:, 1].min()), float(bv[:, 0].max()),
                                                    float(bv[:, 1].max())], top=float(bv[:, 2].max()), rot=R.tolist(),
                             offset=t.tolist(), archive=True)
    p3_log[o["name"]] = dict(yaw=yaw, bbmax_err=round(err, 6), settings=o["settings"])
LOG["p3_objects"] = p3_log

# ------------------------------------------------------------------ P4 stand
plates.append(dict(plate_name="C31 747 1:160 - P4 takeoff stand", need_arrange=False, objects=[]))
yaw, bm = P["Stand"]
add_object(4, "Stand", group("Stand"), X.rz(yaw) @ np.array(geo["rotations"]["Stand"])[:3, :3], bbmin=bm, settings={"wall_loops": "3"})


# ------------------------------------------------------------------ P5 / P6 archive projects (plates.json + objects.json + STLs)
def archive_dir(plate, d, tag, title):
    pj = json.loads((d / "plates.json").read_text())
    ob = json.loads((d / "objects.json").read_text())
    assert len(pj["plates"]) == 1
    plates.append(dict(plate_name=title, need_arrange=False, objects=[]))
    remap = {}
    for e in pj["plates"][0]["objects"]:
        k = e["assemble_index"][0]
        if k not in remap:
            oid[0] += 1
            remap[k] = oid[0]
        src = Path(e["path"])
        dst = work / f"{tag}_{src.name}"
        shutil.copyfile(src, dst)
        e2 = dict(e, path=str(dst), assemble_index=[remap[k]])
        plates[plate - 1]["objects"].append(e2)
    for k, i in remap.items():
        sp = dict(ob[str(k)])
        if sp.get("parts"):
            sp["parts"] = {f"{tag}_{n}": v for n, v in sp["parts"].items()}
        spec[str(i)] = sp
        layout[sp["name"]] = dict(plate=plate, obj=i, archive=True, rot=np.eye(3).tolist(), offset=[0.0, 0.0, 0.0])
    return {sp: str(d) for sp in remap.values()}


archive_dir(5, P5DIR, "P5", "747 1:160 - P5 captive upright landing gear" if geo.get("c32_wing") else "C31 747 1:160 - P5 landing gear (0.16; trucks upright, legs side-down)")
archive_dir(6, PJTDIR, "PJT", "747 1:160 - PJ-T32 captive proof (mono white; print FIRST)" if geo.get("c32_wing") else "C31 747 1:160 - PJ-T31 truck proof (mono white; print FIRST)")

# ------------------------------------------------------------------ P7 PJ-S31 seam proof (fore stub -45 as P1, aft stub 0 as P2)
plates.append(dict(plate_name="C31 747 1:160 - PJ-S31 seam proof (mono white; print SECOND)", need_arrange=False, objects=[]))
fu_f = G.union([mf(v, f) for v, f in fore.values()])
fu_a = G.union([mf(v, f) for v, f in aft.values()])
BIG = 120.0
fstub = fu_f ^ G.box(G.X_CUT - 6, G.X_CUT + G.KEY_LEN + G.KEY_LEAD + 1, -BIG, BIG, -5, 150)
astub = fu_a ^ G.box(G.X_CUT, G.X_CUT + 23, -BIG, BIG, -5, 150)
mm_f = mf(mod["male_mod"].vertices, mod["male_mod"].faces) ^ fstub
sm_a = mf(mod["sleeve_mod"].vertices, mod["sleeve_mod"].faces) ^ astub
enf = mf(mod["enforcer"].vertices, mod["enforcer"].faces)
blk_f = G.box(G.X_CUT - 7, G.X_CUT + 20, -60, 60, zb, 100) - G.box(G.X_CUT + 0.2, G.X_CUT + 19, G.KEY_Y - 0.7, G.KEY_Y + 0.7, zb - 1,
                                                                    G.KEY_Z - G.KEY_H / 2 + 0.35)
blk_a = G.box(G.X_CUT - 1, G.X_CUT + 24, -60, 60, zb, 100)
offf, _ = add_object(7, "PJS_fore", {1: arr(fstub)}, X.rz(-45), xy=(80.0, 128.0), settings=dict(BODY_SET),
                     mods=[("male_mod",) + arr(mm_f) + ("modifier_part",), ("enforcer",) + arr(enf) + ("support_enforcer",),
                           ("blocker",) + arr(blk_f) + ("support_blocker",)], parts_spec={"PJS_fore-male_mod.stl": PJS_FULL})
offa, _ = add_object(7, "PJS_aft", {1: arr(astub)}, X.rz(0), xy=(180.0, 128.0 + AFT_DY), settings=dict(BODY_SET),
                     mods=[("sleeve_mod",) + arr(sm_a) + ("modifier_part",), ("blocker",) + arr(blk_a) + ("support_blocker",)],
                     parts_spec={"PJS_aft-sleeve_mod.stl": PJS_FULL})
fb, ab = fstub.bounding_box(), astub.bounding_box()
LOG["pjs"] = dict(fore_bbox=list(fb), aft_bbox=list(ab), keel_fore_stub=fb[2], keel_aft_stub=ab[2],
                  phase_fore_stub_vs_P1=round(((fb[2] - keel_f) / 0.24 - round((fb[2] - keel_f) / 0.24)) * 0.24, 5),
                  fore_vol=round(fstub.volume(), 2), aft_vol=round(astub.volume(), 2), male_mod_vol=round(mm_f.volume(), 2),
                  sleeve_mod_vol=round(sm_a.volume(), 2))

# ------------------------------------------------------------------ project
proc = {"layer_height": "0.24", "initial_layer_print_height": "0.2", "enable_prime_tower": "1", "prime_tower_width": "32",
        "wipe_tower_x": ["11.5", "11.5", "200.5", "200", "205", "205", "11.5"],
        "wipe_tower_y": ["11.5", "11.5", "183.5", "200", "20", "20", "11.5"]}
L.PROCESS_NAME = "0.20mm Standard @BBL P2S"
L.TIMEOUT = 5400
fl = L.write_presets(work, proc, L.COLORS)
(work / "plates.json").write_text(json.dumps(dict(plates=plates), indent=1))
(work / "objects.json").write_text(json.dumps(spec, indent=1))
L.run(work, "assemble", [L.BS, "--load-settings", "machine.json;process.json", "--load-filaments", fl,
                         "--load-assemble-list", "plates.json", "--arrange", "0", "--orient", "0",
                         "--export-3mf", str(work / "assembled.3mf")])
L.run(work, "name", [sys.executable, str(L.TOOLS / "patch3mf.py"), "assembled.3mf", "named.3mf", "objects.json"])
named = work / "named.3mf"
tmpm = work / "named_mod0.3mf"
with zipfile.ZipFile(named) as zi, zipfile.ZipFile(tmpm, "w", zipfile.ZIP_DEFLATED) as zo:
    for it in zi.infolist():
        data = zi.read(it.filename)
        if it.filename == "Metadata/model_settings.config":
            txt, nmod = re.subn(r'(<part id="\d+" subtype="modifier_part">(?:\n\s*<metadata key="(?!extruder")[^"]+" value="[^"]*"/>)*'
                                r'\n\s*<metadata key="extruder" value=")\d+("/>)', r"\g<1>0\g<2>", data.decode())
            data = txt.encode()
            LOG["modifier_extruder0"] = nmod
        zo.writestr(it, data)
    if profiles:
        zo.writestr("Metadata/layer_heights_profile.txt", "".join(
            f"object_id={k}|" + ";".join("%f" % v for zh in pr for v in zh) + "\n" for k, pr in profiles.items()))
tmpm.replace(named)
# verify the P2 profile binds to the object named Fuselage_Aft in the assembled project (R14: profile ID = the P2 object)
with zipfile.ZipFile(named) as z:
    cfg = ET.fromstring(z.read("Metadata/model_settings.config"))
    rid = {int(o.get("id")): X.meta(o, "name") for o in cfg.findall("object")}
    order = [int(k) for k in re.findall(r'<object id="(\d+)"', z.read("3D/3dmodel.model").decode())]
    ids = {rid[k]: n + 1 for n, k in enumerate(order)}     # layer_heights_profile object_id = model object order + 1
    sset = z.read("Metadata/project_settings.config")
LOG["object_ids"] = ids
LOG["p2_profile"]["bound_to"] = next((n for n, k in ids.items() if k == pid), None)
if P2MODE == "r14":
    assert ids["Fuselage_Aft"] == pid, (ids, pid)
# settings diff (INFO here; the binding gate is c31settingsdiff.py SURR-SET on the packed file).  C31b D-C31b-SURR: the reference is the
# shipped pack (env C31B_REF_PACK, main 8caf095 Boeing747.gcode.3mf), not the deleted challenger surrogate run9-160/input.3mf.
s1 = json.loads(sset)
REF_PACK = os.environ.get("C31B_REF_PACK")
if REF_PACK and Path(REF_PACK).exists():
    with zipfile.ZipFile(REF_PACK) as z:
        s0 = json.loads(z.read("Metadata/project_settings.config"))
    LOG["settings_diff_vs_ref_pack"] = dict(ref=REF_PACK, ref_sha256=sha(Path(REF_PACK)),
                                            diff={k: [s0.get(k), s1.get(k)] for k in sorted(set(s0) | set(s1))
                                                  if s0.get(k) != s1.get(k) and k not in ("filament_settings_id",)})
else:
    LOG["settings_diff_vs_ref_pack"] = "INFO unavailable: set C31B_REF_PACK (the shipped Boeing747.gcode.3mf); gate = c31settingsdiff.py"
LOG.update(layout=layout, keel_fore=keel_f, keel_aft=keel_a, process=proc, inputs={p.name: sha(p) for p in sorted(work.glob("*.stl"))})
(work / "layout.json").write_text(json.dumps(layout, indent=1))
(OUT / "slice_c31.json").write_text(json.dumps(LOG, indent=1, default=float))
print(f"input built: {len(plates)} plates, {oid[0]} objects; P2 switch object z {zsw:.4f} (aircraft {zsw + keel_a:.4f}, crown {crown:.4f})"
      f" mode {P2MODE} bound to {LOG['p2_profile']['bound_to']}", flush=True)

# ------------------------------------------------------------------ per-plate CLI slices in parallel
env = os.environ.copy()
env.update(TMPDIR=str(L.TMP) + "/", TMP=str(L.TMP), TEMP=str(L.TMP))
procs = {}
t0 = time.time()
for k in SLICE:
    lg = (OUT / f"p{k}.log").open("w")
    procs[k] = (subprocess.Popen([L.BS, "--slice", str(k), "--export-3mf", str(OUT / f"p{k}.gcode.3mf"), str(named)], cwd=work,
                                 stdout=lg, stderr=subprocess.STDOUT, env=env), lg)
res = {}
for k, (p, lg) in procs.items():
    try:
        code = p.wait(timeout=L.TIMEOUT)
    except subprocess.TimeoutExpired:
        p.kill(); p.wait(); code = "timeout"
    lg.close()
    L.clean_tmp(p.pid)
    res[k] = dict(code=code, wall_s=round(time.time() - t0, 1))
    if code == 0:
        with zipfile.ZipFile(OUT / f"p{k}.gcode.3mf") as z:
            g = z.read(f"Metadata/plate_{k}.gcode").decode()
        h = L.header(g)
        res[k].update({a: h[a] for a in ("hms", "seconds", "grams", "changes", "layers", "max_z", "sha256")})
    print(f"PLATE {k}: {res[k]}", flush=True)
LOG["slices"] = res
(OUT / "slice_c31.json").write_text(json.dumps(LOG, indent=1, default=float))
sys.exit(0 if all(r["code"] == 0 for r in res.values()) else 1)
