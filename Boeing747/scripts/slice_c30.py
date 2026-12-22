"""C30 Z4: slice the kit into ONE Boeing747.gcode.3mf with FIVE plates (P2S, AMS slots unchanged from C29).

usage: slice_c30.py RUN [--cg-mod=x0:x1:density] [--g14-control] [--tag=NAME]
  RUN  c30kit output (geometry.json, stl/, stl/mod/); writes RUN/slice/, RUN/Boeing747.gcode.3mf, RUN/slice_c30.json
P1 Fuselage_Fore keel-down yaw 0 (0.20; J1 male at 100 % via male_mod, enforcer, blockers; CG modifier per X7)
P2 Fuselage_Aft  keel-down yaw 0, the only object (0.20 to seam crown + 0.20, then 0.28; sleeve_mod)
P3 wings (nested) + 4 engines (0.20)          P4 stand (0.20)          P5 gear (0.12; legs classic walls FB4)
Body/support settings are the PJ-S proof settings (same raft, contact gaps and 100 % zig-zag modifiers as the gated proof).
"""
import json
import math
import os
import sys
import zipfile
from pathlib import Path

import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).parent))
import c30geo as G  # noqa: E402
import c30slice_lib as L  # noqa: E402
from proof_c30 import LEG_EXTRA, LEG_T, PJS_FULL  # noqa: E402

run = Path(sys.argv[1]).resolve()
opt = dict(a[2:].split("=", 1) if "=" in a else (a[2:], "1") for a in sys.argv[2:] if a.startswith("--"))
work = run / ("slice" + ("_" + opt["tag"] if "tag" in opt else ""))
work.mkdir(parents=True, exist_ok=False)
geo = json.loads((run / "geometry.json").read_text())
S = G.S
LOG = dict(argv=sys.argv[1:])
J2_SET = {"wall_loops": "4", "sparse_infill_density": "40%", "sparse_infill_pattern": "zig-zag", "enable_support": "0"}
if os.environ.get("C30_J2_SET"):                 # e.g. "wall_loops=5,sparse_infill_density=40%"
    J2_SET.update(dict(kv.split("=", 1) for kv in os.environ["C30_J2_SET"].split(",")))
BODY_SET = {"wall_loops": "3", "enable_support": "1", "support_type": "tree(auto)", "support_on_build_plate_only": "1",
            "support_threshold_angle": "30", "support_filament": "1", "support_interface_filament": "1",
            "support_top_z_distance": "0.2", "support_bottom_z_distance": "0.2", "support_interface_top_layers": "2",
            "support_object_xy_distance": "0.35", "raft_layers": "2", "raft_contact_distance": "0.2",
            "brim_type": "no_brim", "elefant_foot_compensation": "0", "flush_into_objects": "0", "flush_into_infill": "0",
            "flush_into_support": "1"}
GEAR_SET = {"sparse_infill_density": "100%", "wall_loops": "3", "detect_overhang_wall": "0", "outer_wall_line_width": "0.46",
            "min_bead_width": "50%", "min_feature_size": "10%", "enable_support": "0", "brim_type": "no_brim",
            "elefant_foot_compensation": "0", "layer_height": "0.12"}


def tri(path):
    m = trimesh.load(path, process=False)
    return np.asarray(m.vertices, float), np.asarray(m.faces)


def group(grp):
    """{slot: (V, F)} aircraft frame."""
    out = {}
    for p in geo["parts"][grp]:
        v, f = tri(run / "stl" / p["stl"])
        if p["slot"] in out:
            v0, f0 = out[p["slot"]]
            out[p["slot"]] = (np.vstack([v0, v]), np.vstack([f0, f + len(v0)]))
        else:
            out[p["slot"]] = (v, f)
    return out


def mf_arrays(m):
    v, f = G.mesh_arrays(m)
    return np.asarray(v, float), np.asarray(f)


plates, spec, layout, ranges, profiles = [], {}, {}, {}, {}
oid = [0]


def add_object(plate, name, bodies, R, xy=None, offset=None, settings=None, mods=(), parts_spec=None, zfloor=True):
    """bodies {slot:(V,F)} in source frame; R 3x3 applied, then translated so the bbox centre sits at xy and min z = 0
    (or by `offset`). mods: [(name, V, F, subtype)] same frame. Returns the applied offset."""
    oid[0] += 1
    i = oid[0]
    allv = np.vstack([v for v, _ in bodies.values()]) @ R.T
    lo, hi = allv.min(0), allv.max(0)
    if offset is None:
        offset = np.array([xy[0] - (lo[0] + hi[0]) / 2, xy[1] - (lo[1] + hi[1]) / 2, -lo[2]])
    lo, hi = lo + offset, hi + offset
    b = [float(lo[0]), float(lo[1]), float(hi[0]), float(hi[1])]
    assert min(b) >= 4 and max(b) <= 252 and hi[2] <= 252, (name, b, hi[2])
    assert not (hi[1] > 235 and hi[0] > 153 and lo[0] < 216), (name, "wrap zone", b)
    for k, o in layout.items():
        a_, b_, c_, d_ = o["bounds"]
        if o["plate"] == plate and lo[0] < c_ + 4 and hi[0] > a_ - 4 and lo[1] < d_ + 4 and hi[1] > b_ - 4 and not o.get("nested"):
            if not (settings or {}).get("_nest"):
                raise ValueError(f"{name} overlaps {k}")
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
    st = {k: v for k, v in (settings or {}).items() if not k.startswith("_")}
    vol = {s: trimesh.Trimesh(v, f).volume for s, (v, f) in bodies.items()}
    sp = dict(name=name, extruder=max(vol, key=vol.get), settings=st)
    if parts_spec:
        sp["parts"] = parts_spec
    spec[str(i)] = sp
    layout[name] = dict(plate=plate, obj=i, bounds=b, top=float(hi[2]), rot=R.tolist(), offset=offset.tolist(),
                        nested=bool((settings or {}).get("_nest")))
    return offset, i


def mf_mod(m):
    v, f = mf_arrays(m)
    return v, f


# ------------------------------------------------------------------ P1 fore body
plates.append(dict(plate_name="C30 747 - P1 fore fuselage (J1 male)", need_arrange=False, objects=[]))
fore = group("Fuselage_Fore")
if "e3" in opt:                               # G4b E3 control: untrimmed fore keel (trim 0.03641 undone) -> band phase off the aft grid
    _k = min(v[:, 2].min() for v, _ in fore.values())
    for _s, (_v, _f) in fore.items():
        _v = _v.copy(); _v[_v[:, 2] < _k + 1e-4, 2] -= float(opt["e3"]); fore[_s] = (_v, _f)
    LOG["e3"] = float(opt["e3"])
fv = np.vstack([v for v, _ in fore.values()])
keel_f = fv[:, 2].min()
mod = {p.stem: trimesh.load(p, process=True) for p in (run / "stl" / "mod").glob("*.stl")}
zb = 8.0 * S                                  # C29 B1 tree limit (aircraft z 8.0) x S
x0, x1 = fv[:, 0].min() - 1, fv[:, 0].max() + 1
ym = np.abs(fv[:, 1]).max() + 1
J2 = "Joiner" in geo["parts"]                 # Part Z fallback J2: pockets in both halves, separate joiner on P4, no key support
blk = [G.box(x0, x1, -ym, ym, zb, fv[:, 2].max() + 1)]
if not J2:                                    # J1: support allowed only under the male's bottom flat
    blk[0] = blk[0] - G.box(G.X_CUT + 0.2, G.X_CUT + 19, -0.7, 0.7, zb - 1, G.KEY_Z - G.KEY_H / 2 + 0.35)
# gear sockets (absolute recut voids) + 0.30 apron, 0.65 below the lowest void point
for g in G.UNITS:
    void, _, _ = G.socket_cut(g)
    b = void.bounding_box()
    blk.append(G.box(b[0] - .3, b[3] + .3, b[1] - .3, b[4] + .3, b[2] - .65, b[5] + .05))
# stand socket: stand30 (Z7) frame if present, else C29 probes x S
if "stand30" in geo:
    s30 = geo["stand30"]
    a = math.radians(-s30["pitch_deg"]); Rq = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    hx, hy = s30["socket_half"]
    sock = G.box(-(hx + s30["lead"] + .3), hx + s30["lead"] + .3, -(hy + s30["lead"] + .3), hy + s30["lead"] + .3,
                 s30["socket_q"][0], s30["socket_q"][2] + .3).transform(
        tuple(tuple(float(x) for x in Rq[i]) + (float(s30["pivot"][i]),) for i in range(3)))
else:
    st = next(j for j in geo["joints"] if j["part"] == "Stand")
    pr = np.array(st["probes"]).reshape(3, 8, 3) * S
    ax = (pr[:, 0] + pr[:, 1]) / 2
    ez = (ax[2] - ax[0]) / np.linalg.norm(ax[2] - ax[0])
    ex = (pr[0, 0] - pr[0, 1]); ex /= np.linalg.norm(ex)
    ey = np.cross(ez, ex)
    q0 = ax[0] - ez * 1.5 * S
    Rq = np.column_stack([ex, ey, ez])
    sock = G.box(-(1.6 * S + .3), 1.6 * S + .3, -(1.2 * S + .3), 1.2 * S + .3, -.65, 7.30 * S).transform(
        tuple(tuple(float(x) for x in Rq[i]) + (float(q0[i]),) for i in range(3)))
blk.append(sock)
blk.append(G.box(-1.0 * S, 10.0 * S, -15 * S, 15 * S, 0.0, 40.0 * S))      # radome
blk_m = G.union(blk)
mods = [("male_mod",) + mf_mod(G.from_arrays(mod["male_mod"].vertices, mod["male_mod"].faces)) + ("modifier_part",)] + \
       ([] if J2 else [("enforcer",) + mf_mod(G.from_arrays(mod["enforcer"].vertices, mod["enforcer"].faces)) + ("support_enforcer",)]) + \
       [("blocker",) + mf_mod(blk_m) + ("support_blocker",)]
p1_parts = {"Fuselage_Fore-male_mod.stl": PJS_FULL}
if "cg-mod" in opt:                           # X7 CG modifier: dense infill over a nose x-window inside the fore body
    cx0, cx1, dens = opt["cg-mod"].split(":")
    fu = G.union([G.from_arrays(m.vertices, m.faces) for m in
                  (trimesh.load(run / "stl" / p["stl"], process=True) for p in geo["parts"]["Fuselage_Fore"])])
    cgm = fu ^ G.box(float(cx0), float(cx1), -40, 40, keel_f + 0.8, 80)
    mods.append(("cg_mod",) + mf_mod(cgm) + ("modifier_part",))
    p1_parts["Fuselage_Fore-cg_mod.stl"] = {"sparse_infill_density": dens, "sparse_infill_pattern": "zig-zag"}
    LOG["cg_mod"] = dict(x=[float(cx0), float(cx1)], density=dens, cad_vol=round(cgm.volume(), 2))
off1, o1 = add_object(1, "Fuselage_Fore", fore, np.eye(3), xy=(128, 150), settings=dict(BODY_SET), mods=mods,
                      parts_spec=p1_parts)
if "g14-control" in opt:                      # G14 control: a 0.12 object on P1 (X9: CLI rejects / gate must fail)
    t, ti = G.truck30("body", bore=1.78)
    v, f = mf_arrays(t.translate((0, 0, -ti["table_w"])))
    add_object(1, "G14_ctl_012", {1: (v, f)}, np.eye(3), xy=(40, 40), settings=dict(GEAR_SET))

# ------------------------------------------------------------------ P2 aft body
plates.append(dict(plate_name="C30 747 - P2 aft fuselage, fin and tailplanes (receiver)", need_arrange=False, objects=[]))
aft = group("Fuselage_Aft")
av = np.vstack([v for v, _ in aft.values()])
keel_a = av[:, 2].min()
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
amods = [("sleeve_mod",) + mf_mod(G.from_arrays(mod["sleeve_mod"].vertices, mod["sleeve_mod"].faces)) + ("modifier_part",),
         ("blocker",) + mf_mod(G.union(ablk)) + ("support_blocker",)]
off2, o2 = add_object(2, "Fuselage_Aft", aft, np.eye(3), xy=(150, 150), settings=dict(BODY_SET), mods=amods,
                      parts_spec={"Fuselage_Aft-sleeve_mod.stl": PJS_FULL})
# X9 profile: 0.20 up to (aft crown within 2.0 of the seam + 0.20), then 0.28 -- on the common grid from the aft bed z
sel = av[:, 0] <= G.X_CUT + 2.0
crown = float(av[sel, 2].max())
lo_z = float(keel_a)
zsw = math.ceil(round((crown + 0.20 - lo_z) / 0.20, 6)) * 0.20
top2 = float(av[:, 2].max() - lo_z)
profiles[o2] = [(0, 0.20), (zsw - .02, 0.20), (zsw - .01, 0.28), (top2, 0.28)]
LOG["p2_profile"] = dict(crown_aircraft_z=round(crown, 4), switch_object_z=round(zsw, 4),
                         switch_aircraft_z=round(zsw + lo_z, 4), pts=profiles[o2])

# ------------------------------------------------------------------ P3 wings (nested) + engines
plates.append(dict(plate_name="C30 747 - P3 wings and powerplants", need_arrange=False, objects=[]))
RW = {g: np.array(geo["rotations"][g])[:3, :3] for g in geo["rotations"]}
wl, wr = group("Wing_L"), group("Wing_R")
def bb2(bodies, R):
    a = np.vstack([v for v, _ in bodies.values()]) @ R.T
    return a.min(0), a.max(0)
lL, hL = bb2(wl, RW["Wing_L"]); lR, hR = bb2(wr, RW["Wing_R"])
# nesting found by footprint search (gap >= 4.5): R bbox min = L bbox min + (-116, 18); union min at (5, 5)
Lmin = np.array([5 + 116.0, 5.0]); Rmin = Lmin + np.array([-116.0, 18.0])
offL = np.array([Lmin[0] - lL[0], Lmin[1] - lL[1], -lL[2]])
offR = np.array([Rmin[0] - lR[0], Rmin[1] - lR[1], -lR[2]])
WING_SET = {"wall_loops": "3"}
if opt.get("wing-set"):                        # e.g. --wing-set=ensure_vertical_shell_thickness=partial (G9e island fix trial)
    WING_SET.update(dict(kv.split("=", 1) for kv in opt["wing-set"].split(",")))
    LOG["wing_set"] = dict(WING_SET)
# FINAL-G FG1 f fallback 3: P3 at 0.16 layers (wings + engines, one plate grid); caps P3 changes 140, P5 50 (kit 860 unchanged)
P3_LAYER = opt.get("p3-layer")
if P3_LAYER:
    WING_SET["layer_height"] = P3_LAYER
    LOG["p3_layer"] = P3_LAYER
add_object(3, "Wing_L", wl, RW["Wing_L"], offset=offL, settings=dict(WING_SET))
add_object(3, "Wing_R", wr, RW["Wing_R"], offset=offR, settings=dict(WING_SET, _nest=True))
for k, e in enumerate(("Engine_L_In", "Engine_L_Out", "Engine_R_In", "Engine_R_Out")):
    add_object(3, e, group(e), RW[e], xy=(20 + 26 * k, 185), settings=dict({"wall_loops": "3", "brim_type": "outer_only",
                                                                       "brim_width": "2"}, **({"layer_height": P3_LAYER} if P3_LAYER else {})))

# ------------------------------------------------------------------ P4 stand
plates.append(dict(plate_name="C30 747 - P4 takeoff stand", need_arrange=False, objects=[]))
add_object(4, "Stand", group("Stand"), RW["Stand"], xy=(128, 128), settings={"wall_loops": "3"})
if J2:
    # J2 joiner printed on a side flat (support-free): body y -> bed z (wall y = -6.9 on the bed), body z -> bed -y, axis along bed x.
    RJ = np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]])
    lay_st = layout["Stand"]["bounds"]
    add_object(4, "Joiner", group("Joiner"), RJ, xy=(128, lay_st[1] - 4 - 8 if lay_st[1] > 30 else lay_st[3] + 4 + 8),
               settings=dict(J2_SET))

# ------------------------------------------------------------------ P5 gear (print frames = proof frames)
plates.append(dict(plate_name="C30 747 - P5 landing gear (0.12; legs side-down, trucks upright)", need_arrange=False, objects=[]))
gx, gy, row = 30.0, 40.0, 0.0
GEAR_LOG = {}
FF5_AID = os.environ.get("C30_FF5_AID", "1") == "1"     # FINAL-F FF5 c (0 = control: no aid)
LOG["fg2_gear"] = dict(G.FG2_GEAR_SET)
LOG["ff5_aid"] = dict(on=FF5_AID, overlap=G.AID_OVERLAP, block_gap=G.AID_BLOCK_GAP, settings=G.AID_SET)


def gear_obj(name, body, tyres, settings, aid=()):
    """aid: [(name, manifold, subtype)] support enforcer/blocker in the same (bed) frame (FINAL-F FF5 c)."""
    global gx, gy, row
    bodies = {1: mf_arrays(body)}
    if tyres is not None:
        bodies[4] = mf_arrays(tyres)
    bb = (body if tyres is None else body + tyres).bounding_box()
    sx, sy = bb[3] - bb[0], bb[4] - bb[1]
    if gx + sx > 225:
        gx, gy, row = 30.0, gy + row + 8, 0.0
    mods = [(mn, *mf_arrays(m), sub) for mn, m, sub in aid]
    off, i = add_object(5, name, bodies, np.eye(3), xy=(gx + sx / 2, gy + sy / 2), settings=settings, mods=mods)
    gx += sx + 8; row = max(row, sy)
    GEAR_LOG[name] = dict(obj=i, bed_offset=off.tolist())


for g in ("Gear_L_Body", "Gear_R_Body", "Gear_L_Wing", "Gear_R_Wing"):
    fam = "wing" if "Wing" in g else "body"
    t, tyre, ti = G.truck30(fam, bore=1.78, keep_parts=True)
    tt = (0, 0, -ti["table_w"])
    aid = [(mn, m.translate(tt), sub) for mn, m, sub in G.gear_aid("truck", ti, t)] if FF5_AID else ()
    gear_obj(f"truck_{g}", (t - tyre).translate(tt), tyre.translate(tt), dict(GEAR_SET, **(G.AID_SET if FF5_AID else {}), **G.FG2_GEAR_SET), aid)
    leg, li = G.leg30(g, eye="e400", oleo="thick", truck=t, leaf="FB1-0.50")
    gear_obj(f"leg_{g}", leg.transform(LEG_T), None, dict(GEAR_SET, **LEG_EXTRA))
    GEAR_LOG[f"leg_{g}"].update(fam=fam, eye="e400", oleo="thick", leaf=li.get("leaf"))
n, ntyre, ni = G.nose30(oleo="slim")
naid = [(mn, m.translate((0, 0, G.AXLE_H)), sub) for mn, m, sub in G.gear_aid("nose", ni, n)] if FF5_AID else ()
gear_obj("nose_Gear_Nose", (n - ntyre).translate((0, 0, G.AXLE_H)), ntyre.translate((0, 0, G.AXLE_H)),
         dict(GEAR_SET, **(G.AID_SET if FF5_AID else {}), **G.FG2_GEAR_SET), naid)

# ------------------------------------------------------------------ project
proc = {"layer_height": "0.2", "initial_layer_print_height": "0.2", "enable_prime_tower": "1", "prime_tower_width": "32",
        "wipe_tower_x": ["20", "20", "205", "200", "205"], "wipe_tower_y": ["20", "20", "170", "200", "20"]}
L.PROCESS_NAME = "0.20mm Standard @BBL P2S"
project = run / ("Boeing747" + ("_" + opt["tag"] if "tag" in opt else "") + ".gcode.3mf")
LOG.update(layout=layout, gear=GEAR_LOG, process=proc, keel_fore=float(keel_f), keel_aft=float(keel_a))
(work / "layout.json").write_text(json.dumps(layout, indent=1))
try:
    paths = L.build_project(work, plates, spec, proc, project, layer_profiles=profiles)
except Exception as e:                        # the G14 control may be refused by the CLI (X9 observed control)
    LOG["error"] = str(e)[-2000:]
    (run / f"slice_c30{'_' + opt['tag'] if 'tag' in opt else ''}.json").write_text(json.dumps(LOG, indent=1, default=float))
    raise
costs = L.plate_costs(project)
LOG["costs"] = costs
(run / f"slice_c30{'_' + opt['tag'] if 'tag' in opt else ''}.json").write_text(json.dumps(LOG, indent=1, default=float))
CAPS = {1: (9.5 * 3600, 178, 170), 2: (18 * 3600, 300, 510), 3: (6.25 * 3600, 90, 130), 4: (3 * 3600, 52, 0),
        5: (2.25 * 3600, 32, 60)}                 # Z13 as amended by FINAL-C (FC1 changes, FC2 grams)
if P3_LAYER:                                      # FINAL-G FG1 f.3 conditional re-allocation: P3 140, P5 50 changes
    CAPS[3] = (CAPS[3][0], CAPS[3][1], 140); CAPS[5] = (CAPS[5][0], CAPS[5][1], 50)
bad = []
for k, c in costs.items():
    cs, cg, cn = CAPS[k]
    over = [w for w, ok in (("time", c["seconds"] <= cs), ("grams", c["grams"] <= cg), ("changes", c["changes"] <= cn)) if not ok]
    print(f"PLATE {k}: {c['hms']} {c['grams']:.2f} g changes {c['changes']} caps {'OK' if not over else 'EXCEEDED ' + ','.join(over)}")
    bad += [(k, w) for w in over]
T = sum(c["seconds"] for c in costs.values()); M_ = sum(c["grams"] for c in costs.values()); N = sum(c["changes"] for c in costs.values())
b12 = [costs[1], costs[2]]
print(f"BODY P1+P2 {L.hms(sum(c['seconds'] for c in b12))} {sum(c['grams'] for c in b12):.2f} g {sum(c['changes'] for c in b12)} (caps 26:45:00 / 465 / 680, FINAL-C)")
print(f"KIT {L.hms(T)} {M_:.2f} g changes {N} (caps 38:30:00 / 640 / 860)")
if T > 38.5 * 3600 or M_ > 640 or N > 860:
    bad.append(("kit", "cap"))
if sum(c['seconds'] for c in b12) > 26.75 * 3600 or sum(c['grams'] for c in b12) > 465 or sum(c['changes'] for c in b12) > 680:
    bad.append(("body", "cap"))
print("CAPS", "OK" if not bad else f"EXCEEDED {bad}")
