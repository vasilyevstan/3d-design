"""C30 B10 / Z10 proof jobs (mono white, no AMS, no prime tower), separate from the kit:
  PJ-S  seam coupon at 0.20: fore stub (X_CUT-6 .. X_CUT, scaled C29 fuselage section) + integral J1 male; aft ring
        (X_CUT .. X_CUT+23) with the receiver, reliefs and vent; 100 % modifiers male+root / sleeve; enforcer only under
        the male's 0.8 bottom flat; C29 P1 body recipe otherwise (tree auto below aircraft z 14.13, 2-layer raft).
  PJ-G  gear at 0.12: body + wing truck (upright, CAD bore 1.78), body + wing legs slim/thick with Ø4.00/2.05 eye, slim
        Ø4.15/2.15 legs, slim + thick fixed nose legs (upright), cheek-bore comb {1.75, 1.78, 1.81}.
  PJ-G-ctl (NOT for printing; control slice): Ø3.90/2.15 eye, one-road eye, cheek comb CAD 1.85, filled-slot truck,
        2.0 lug truck (stack 4.20).
usage: proof_c30.py RUN_C29_BASE OUT     (RUN_C29_BASE = build/run0 with stl/Fuselage_*.stl)
"""
import json
import os, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import c30geo as G  # noqa: E402
import c30slice_lib as L  # noqa: E402

BASE, OUT = Path(sys.argv[1]), Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
WHITE = ["F3F1E9"]
LEG_T = ((1., 0., 0., 0.), (0., 0., -1., 0.), (0., 1., 0., G.LUG_HALF))      # (u,v,w) -> (u, -w, v+0.6): inboard flat down


def fuselage():
    import trimesh
    parts = []
    for p in sorted((BASE / "stl").glob("Fuselage_*.stl")):
        t = trimesh.load(p, process=True)
        parts.append(G.from_arrays(np.asarray(t.vertices) * G.S, t.faces))
    return G.union(parts)


def save(m, path, xy=None):
    v, f = G.mesh_arrays(m)
    if xy is not None:
        lo, hi = v.min(0), v.max(0)
        v = v + np.array([xy[0] - (lo[0] + hi[0]) / 2, xy[1] - (lo[1] + hi[1]) / 2, -lo[2]])
    L.write_stl(path, v, f)
    return v


def place(m, xy):
    lo = np.array(m.bounding_box()[:3]); hi = np.array(m.bounding_box()[3:])
    return np.array([xy[0] - (lo[0] + hi[0]) / 2, xy[1] - (lo[1] + hi[1]) / 2, -lo[2]])


def shift(m, d):
    return m.translate(tuple(float(a) for a in d))


def pj_s():
    w = OUT / "PJ-S"; w.mkdir(exist_ok=True)
    fus = fuselage()
    bb = fus.bounding_box()
    fore = (fus ^ G.box(G.X_CUT - 6, G.X_CUT, -40, 40, -5, 80)) + G.key_male()
    aft_sec = fus ^ G.box(G.X_CUT, G.X_CUT + 23, -40, 40, -5, 80)
    keel_f = fore.bounding_box()[2]
    keel_a = aft_sec.bounding_box()[2]
    aft = aft_sec - G.receiver_void(vent_to_z=keel_a)
    mmod = G.male_mod(keel_z=keel_f + 0.8) ^ fore
    smod = G.sleeve_mod(keel_z=keel_a + 0.8) ^ aft
    enf = G.key_enforcer(bed_z=keel_f - 1.0)
    zb = 8.0 * G.S                                    # C29 B1 tree limit (aircraft z 8.0) -> 14.13
    blk_f = G.box(G.X_CUT - 7, G.X_CUT + 20, -30, 30, zb, 60) - G.box(G.X_CUT + 0.2, G.X_CUT + 19, -0.7, 0.7, zb - 1,
                                                                        G.KEY_Z - G.KEY_H / 2 + 0.35)
    blk_a = G.box(G.X_CUT - 1, G.X_CUT + 24, -30, 30, zb, 60)
    d_f = place(fore, (128 - 22, 128)); d_a = place(aft, (128 + 26, 128))
    objs = []
    for nm, body, d, mods in (("PJS_fore", fore, d_f, [("male_mod", mmod, "modifier_part"), ("enforcer", enf, "support_enforcer"),
                                                       ("blocker", blk_f, "support_blocker")]),
                              ("PJS_aft", aft, d_a, [("sleeve_mod", smod, "modifier_part"), ("blocker", blk_a, "support_blocker")])):
        idx = 1 + sum(1 for o in objs if 'subtype' not in o)
        p = w / f"{nm}.stl"; save(shift(body, d), p)
        objs.append(dict(path=str(p), count=1, filaments=[1], assemble_index=[idx]))
        for mn, mm, sub in mods:
            if sub == "support_enforcer":
                mm = mm.translate((0, 0, 0))
            pp = w / f"{nm}-{mn}.stl"
            vv, ff = G.mesh_arrays(shift(mm, d))
            vv[:, 2] = np.maximum(vv[:, 2], 0.0)
            L.write_stl(pp, vv, ff)
            objs.append(dict(path=str(pp), count=1, filaments=[1], assemble_index=[idx], subtype=sub))
    full = PJS_FULL
    body_set = {"wall_loops": "3", "enable_support": "1", "support_type": "tree(auto)", "support_on_build_plate_only": "1",
                "support_threshold_angle": "30", "support_filament": "1", "support_interface_filament": "1",
                "support_top_z_distance": "0.2", "support_bottom_z_distance": "0.2", "support_interface_top_layers": "2",
                "support_object_xy_distance": "0.35", "raft_layers": "2", "raft_contact_distance": "0.2",
                "brim_type": "no_brim", "elefant_foot_compensation": "0"}
    spec = {"1": dict(name="PJS_fore", extruder=1, settings=body_set, parts={"PJS_fore-male_mod.stl": full}),
            "2": dict(name="PJS_aft", extruder=1, settings=body_set, parts={"PJS_aft-sleeve_mod.stl": full})}
    plates = [dict(plate_name="C30 PJ-S seam proof (mono white, 0.20)", need_arrange=False, objects=objs)]
    proc = {"layer_height": "0.2", "initial_layer_print_height": "0.2", "enable_prime_tower": "0"}
    proc_name = "0.20mm Standard @BBL P2S"
    L.PROCESS_NAME = proc_name
    project = w / "C30_PJ-S_seam.gcode.3mf"
    L.build_project(w, plates, spec, proc, project, colors=WHITE)
    info = dict(fore_bed_offset=d_f.tolist(), aft_bed_offset=d_a.tolist(), keel_fore=keel_f, keel_aft=keel_a,
                fuselage_bbox=list(bb), hex=G.hex_section_props(), male_volume=G.key_male().volume(),
                fore_volume=fore.volume(), aft_volume=aft.volume())
    (w / "pjs_info.json").write_text(json.dumps(info, indent=1))
    return project


def gear_objects(ctl=False):
    """[(name, manifold in bed frame (unplaced), info)]."""
    objs = []
    if not ctl:
        for fam in ("body", "wing"):
            t, ti = G.truck30(fam, bore=1.78)
            tt = (0, 0, -ti["table_w"])
            objs.append((f"truck_{fam}", t.translate(tt), dict(kind="truck", fam=fam, **ti,
                                                               _aid=[(mn, m.translate(tt), sub) for mn, m, sub in G.gear_aid("truck", ti, t)])))
            g = "Gear_L_Body" if fam == "body" else "Gear_L_Wing"
            for eye, ol in (("e400", "slim"), ("e400", "thick"), ("e415", "slim")):
                leg, li = G.leg30(g, eye=eye, oleo=ol, truck=t)
                objs.append((f"leg_{fam}_{eye}_{ol}", leg.transform(LEG_T), dict(kind="leg", fam=fam, eye=eye, **li)))
        for ol in ("slim", "thick"):
            n, _, ni = G.nose30(ol)
            objs.append((f"nose_{ol}", n.translate((0, 0, G.AXLE_H)), dict(kind="nose", **ni,
                         _aid=[(mn, m.translate((0, 0, G.AXLE_H)), sub) for mn, m, sub in G.gear_aid("nose", ni, n)])))
        for b in (1.75, 1.78, 1.81):
            t, ti = G.truck30("body", bore=b)
            comb = t ^ G.box(-2.4, 2.4, -1.72, 1.72, -10, 10)
            objs.append((f"comb_{b:.2f}", comb.translate((0, 0, -ti["table_w"])), dict(ti, kind="comb")))
    else:
        t, ti = G.truck30("body", bore=1.78)
        leg, li = G.leg30("Gear_L_Body", eye_override=(3.90, 2.15), truck=t)
        objs.append(("ctl_eye390", leg.transform(LEG_T), dict(kind="leg", ctl="eye 3.90/2.15", **li)))
        leg, li = G.leg30("Gear_L_Body", one_road=True, truck=t)
        objs.append(("ctl_oneroad", leg.transform(LEG_T), dict(kind="leg", ctl="one-road eye", **li)))
        t2, ti2 = G.truck30("body", bore=1.85)
        objs.append(("ctl_comb_1.85", (t2 ^ G.box(-2.4, 2.4, -1.72, 1.72, -10, 10)).translate((0, 0, -ti2["table_w"])),
                     dict(ti2, kind="comb", ctl="cheek 1.85")))
        t3, ti3 = G.truck30("body", filled_slot=True)
        objs.append(("ctl_filled", t3.translate((0, 0, -ti3["table_w"])), dict(kind="truck", ctl="filled slot", **ti3)))
        v0, v1, lh = G.CHEEK_V0, G.CHEEK_V1, G.LUG_HALF
        try:
            G.CHEEK_V0, G.CHEEK_V1, G.LUG_HALF = 1.20, 2.10, 1.00
            t4, ti4 = G.truck30("body")
        finally:
            G.CHEEK_V0, G.CHEEK_V1, G.LUG_HALF = v0, v1, lh
        objs.append(("ctl_lug2", t4.translate((0, 0, -ti4["table_w"])), dict(kind="truck", ctl="2.0 lug, stack 4.20", **ti4)))
    return objs


LEG_EXTRA = {"wall_generator": "classic"}   # FB4; infill-angle tuning REJECTED (FB3)
PJG_AID = os.environ.get("C30_FF5_AID", "1") == "1"          # FINAL-F FF5 c (0 = control slice without the aid)
PJG_AID_OVR = dict(kv.split("=", 1) for kv in os.environ["C30_FF5_AID_OVR"].split(",")) if os.environ.get("C30_FF5_AID_OVR") else {}


def wing_leg_objects(leaf):
    t, _ = G.truck30("wing", bore=1.78)
    leg, li = G.leg30("Gear_L_Wing", eye="e400", oleo="thick", truck=t, leaf=leaf)
    return [(f"leg_wing_e400_thick", leg.transform(LEG_T), dict(kind="leg", fam="wing", eye="e400", **li))]


def pj_g(ctl=False, g2=None):
    w = OUT / ("PJ-G-ctl" if ctl else ("PJ-G2" if g2 else "PJ-G")); w.mkdir(exist_ok=True)
    objs = wing_leg_objects(g2) if g2 else gear_objects(ctl)
    plate_objs, spec, info = [], {}, {}
    x, y, rowh = 30.0, 40.0, 0.0
    for i, (nm, m, inf) in enumerate(objs, 1):
        aid = inf.pop("_aid", None) if PJG_AID else (inf.pop("_aid", None) and None)
        bb = m.bounding_box()
        sx, sy = bb[3] - bb[0], bb[4] - bb[1]
        if x + sx > 225:
            x, y, rowh = 30.0, y + rowh + 8, 0.0
        d = place(m, (x + sx / 2, y + sy / 2))
        x += sx + 8; rowh = max(rowh, sy)
        p = w / f"{nm}.stl"; save(shift(m, d), p)
        plate_objs.append(dict(path=str(p), count=1, filaments=[1], assemble_index=[i]))
        for mn, mm, sub in (aid or ()):
            # FINAL-F FF5 c: support enforcer exactly under the floor + blocker elsewhere, same bed offset (z floored at 0)
            vv, ff = G.mesh_arrays(shift(mm, d))
            vv = np.asarray(vv, float); vv[:, 2] = np.maximum(vv[:, 2], 0.0)
            pm = w / f"{nm}-{mn}.stl"; L.write_stl(pm, vv, ff)
            plate_objs.append(dict(path=str(pm), count=1, filaments=[1], assemble_index=[i], subtype=sub))
        spec[str(i)] = dict(name=nm, extruder=1, settings={
            "sparse_infill_density": "100%", "wall_loops": "3", "detect_overhang_wall": "0", "outer_wall_line_width": "0.46",
            "min_bead_width": "50%", "min_feature_size": "10%", "enable_support": "0", "brim_type": "no_brim",
            "elefant_foot_compensation": "0", **(LEG_EXTRA if nm.startswith(("leg", "ctl_eye390", "ctl_oneroad")) else {}),
            **(dict(G.AID_SET, **PJG_AID_OVR) if aid else {}),
            **(G.FG2_GEAR_SET if nm.startswith(("truck", "nose")) else {})})   # FINAL-G FG2 d fallback (P5 recipe mirror)
        if aid:
            inf["aid"] = dict(settings=dict(G.AID_SET, **PJG_AID_OVR), overlap=G.AID_OVERLAP, block_gap=G.AID_BLOCK_GAP)
        info[nm] = dict(inf, bed_offset=d.tolist(), volume=m.volume(), obj_index=i)
    plates = [dict(plate_name="C30 PJ-G gear proof (mono white, 0.12)" if not ctl else "C30 PJ-G CONTROLS - do not print",
                   need_arrange=False, objects=plate_objs)]
    L.PROCESS_NAME = "0.12mm High Quality @BBL P2S"
    if g2:
        plates[0]["plate_name"] = f"C30 PJ-G2 wing leg {g2} (mono white, 0.12)"
    project = w / ("C30_PJ-G_controls.gcode.3mf" if ctl else ("C30_PJ-G2_wingleg.gcode.3mf" if g2 else "C30_PJ-G_gear.gcode.3mf"))
    L.build_project(w, plates, spec, {"enable_prime_tower": "0"}, project, colors=WHITE)
    (w / "pjg_info.json").write_text(json.dumps(info, indent=1, default=lambda o: list(o) if isinstance(o, tuple) else str(o)))
    return project


def b3_male(x0=G.X_CUT, zc=G.KEY_Z):
    """Control: the ruled B3 14 x 16 key (2.0 vertical flats, 0.8 tips, 46.7 deg flanks)."""
    p = G.ccw([(-7, -1), (-0.4, -8), (0.4, -8), (7, -1), (7, 1), (0.4, 8), (-0.4, 8), (-7, 1)])
    body = G.prism_x(p, x0 - 0.05, x0 + G.KEY_LEN)
    lead = G.prism_x(p, x0 + G.KEY_LEN - 1e-4, x0 + G.KEY_LEN + G.KEY_LEAD, scale_top=(14 - 1.6) / 14)
    return G.union([body, lead]).translate((0, 0, zc))


PJS_FULL = {"sparse_infill_density": "100%", "sparse_infill_pattern": "zig-zag", "wall_loops": "3"}   # 100 % grid leaves square voids
#   (deposited 0.79 of CAD on proof4); 100 % rectilinear is solid = Z3 "100 % infill"


def pj_s_ctl():
    """Control slice (NOT for printing): B3 14x16 male, neck-at-X+15 male (Sx~190 CAD neck), 0.00/side receiver, 19.0 pocket."""
    w = OUT / "PJ-S-ctl"; w.mkdir(exist_ok=True)
    fus = fuselage()
    sec_f = fus ^ G.box(G.X_CUT - 6, G.X_CUT, -40, 40, -5, 80)
    sec_a = fus ^ G.box(G.X_CUT, G.X_CUT + 23, -40, 40, -5, 80)
    ka = sec_a.bounding_box()[2]; kf = sec_f.bounding_box()[2]
    k = (190.0 / G.hex_section_props()["Sx"]) ** (1 / 3)
    variants = [("ctl_fore_b3", sec_f + b3_male(), kf),
                ("ctl_fore_neck", sec_f + G.key_male(neck=(15.0, (G.KEY_W * k, G.KEY_H * k))), kf),
                ("ctl_aft_gap0", sec_a - G.receiver_void(gap=0.0, vent_to_z=ka), ka),
                ("ctl_aft_d19", sec_a - G.receiver_void(depth=19.0, vent_to_z=ka), ka),
                ("ctl_fore_wide", sec_f + G.key_male(), kf)]           # support contact control: blocker hole +-3.0 (flanks)
    objs, spec, info = [], {}, {}
    body_set = {"wall_loops": "3", "enable_support": "1", "support_type": "tree(auto)", "support_on_build_plate_only": "1",
                "support_threshold_angle": "30", "support_top_z_distance": "0.2", "support_bottom_z_distance": "0.2",
                "support_interface_top_layers": "2", "support_object_xy_distance": "0.35", "raft_layers": "2",
                "raft_contact_distance": "0.2", "brim_type": "no_brim", "elefant_foot_compensation": "0"}
    zb = 8.0 * G.S
    for i, (nm, m, keel) in enumerate(variants, 1):
        xy = (55 + 50 * ((i - 1) % 3), 75 + 75 * ((i - 1) // 3))
        d = place(m, xy)
        p = w / f"{nm}.stl"; save(shift(m, d), p)
        objs.append(dict(path=str(p), count=1, filaments=[1], assemble_index=[i]))
        if "fore" in nm:
            hw = 3.0 if nm == "ctl_fore_wide" else 0.7
            blk = G.box(G.X_CUT - 7, G.X_CUT + 20, -30, 30, zb, 60) - G.box(G.X_CUT + 0.2, G.X_CUT + 19, -hw, hw, zb - 1,
                                                                            (G.KEY_Z - G.KEY_H / 2 + 3.0) if nm == "ctl_fore_wide"
                                                                            else G.KEY_Z - 8.0 + 0.35)
            enf = G.key_enforcer(bed_z=keel - 1.0)
            mmod = G.male_mod(keel_z=keel + 0.8) ^ m               # same 100 % modifier as the shipped male (controls fail on shape only)
            for mn, mm, sub in (("male_mod", mmod, "modifier_part"), ("enforcer", enf, "support_enforcer"),
                                ("blocker", blk, "support_blocker")):
                vv, ff = G.mesh_arrays(shift(mm, d)); vv[:, 2] = np.maximum(vv[:, 2], 0.0)
                pp = w / f"{nm}-{mn}.stl"; L.write_stl(pp, vv, ff)
                objs.append(dict(path=str(pp), count=1, filaments=[1], assemble_index=[i], subtype=sub))
        else:
            blk = G.box(G.X_CUT - 1, G.X_CUT + 24, -30, 30, zb, 60)
            vv, ff = G.mesh_arrays(shift(blk, d)); pp = w / f"{nm}-blocker.stl"; L.write_stl(pp, vv, ff)
            objs.append(dict(path=str(pp), count=1, filaments=[1], assemble_index=[i], subtype="support_blocker"))
        spec[str(i)] = dict(name=nm, extruder=1, settings=body_set,
                            **({"parts": {f"{nm}-male_mod.stl": PJS_FULL}} if "fore" in nm else {}))
        info[nm] = dict(bed_offset=d.tolist(), keel=keel)
    plates = [dict(plate_name="C30 PJ-S CONTROLS - do not print", need_arrange=False, objects=objs)]
    L.PROCESS_NAME = "0.20mm Standard @BBL P2S"
    project = w / "C30_PJ-S_controls.gcode.3mf"
    L.build_project(w, plates, spec, {"layer_height": "0.2", "initial_layer_print_height": "0.2", "enable_prime_tower": "0"},
                    project, colors=WHITE)
    (w / "pjs_ctl_info.json").write_text(json.dumps(info, indent=1))
    return project


if __name__ == "__main__":
    which = sys.argv[3:] or ["S", "G", "C"]
    for k in which:
        p = {"S": pj_s, "SC": pj_s_ctl, "G": pj_g, "C": lambda: pj_g(ctl=True),
             "G2": lambda: pj_g(g2=os.environ.get("C30_LEAF", "FB1-0.50"))}[k]()
        c = L.plate_costs(p)[1]
        print(k, p, c["hms"], c["grams"], "changes", c["changes"], flush=True)
