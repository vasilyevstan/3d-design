"""C31 Z10 P5 gear plate (R16 recipe) and its control plates, sliced with the Bambu Studio CLI.

usage: c31p5.py OUT [design] [controls] [--aid-gap=0.16]
  design   -> OUT/design/C31_P5_gear.gcode.3mf + OUT/design/p5_info.json (the P5 recipe = the PJ-T31 / kit recipe)
  controls -> OUT/controls/C31_P5_controls.gcode.3mf (one plate per control, each a full P5 plate with ONE change):
              floor150 (FINAL-G floor_v 1.50, Z10-AX control), cup66 (cup O6.6), railA (rail ending at the axle, rail_end 0),
              rail1 (single-road rail neck: rail 0.40 wide over u' 2.0-3.0), mono (tyre colour deleted: tyres in slot 1)
Recipe (Z10 / R16 + slice_c30 P5): trucks upright (identity) on the tyre flats, legs side-down (LEG_T), nose upright; process
"0.16mm High Quality @BBL P2S" with layer 0.16 / first layer 0.20; per object 100 % infill, 3 walls, overhang-wall detector off,
outer 0.46, min bead 50 %, min feature 10 %, no brim, EF 0; legs Classic walls; trucks + nose: the C30 FF5 local support aid
(enforcer under the keel / brake / nose-oleo floor, blocker elsewhere, raft expansion 0) and the C30 FG2 0.42 inner wall.
Deviation D-C31-P5-1: aid support top/bottom Z gap and enforcer overlap = one 0.16 course (C30: 0.12 = one 0.12 course).
"""
import hashlib
import json
import os
import sys
from pathlib import Path

AID_GAP = "0.16"
for a in sys.argv[1:]:
    if a.startswith("--aid-gap="):
        AID_GAP = a.split("=", 1)[1]
os.environ.setdefault("C30_AID_OVERLAP", AID_GAP)          # c30geo.AID_OVERLAP is read at import

import numpy as np  # noqa: E402
import trimesh  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import c30geo as G  # noqa: E402
import c30slice_lib as L  # noqa: E402
import c31geo as C  # noqa: E402

OUT = Path([a for a in sys.argv[1:] if not a.startswith("--")][0]).resolve()
STAGES = [a for a in sys.argv[2:] if not a.startswith("--")] or ["design"]
WHITE_SLOT, TYRE_SLOT = 1, 4
GEAR_SET = {"sparse_infill_density": "100%", "wall_loops": "3", "detect_overhang_wall": "0", "outer_wall_line_width": "0.46",
            "min_bead_width": "50%", "min_feature_size": "10%", "enable_support": "0", "brim_type": "no_brim",
            "elefant_foot_compensation": "0", "layer_height": "0.16"}
LEG_EXTRA = {"wall_generator": "classic"}
AID_SET = dict(G.AID_SET, support_top_z_distance=AID_GAP, support_bottom_z_distance=AID_GAP)
PROC = {"layer_height": "0.16", "initial_layer_print_height": "0.2", "enable_prime_tower": "1", "prime_tower_width": "32",
        "wipe_tower_x": ["205"], "wipe_tower_y": ["20"]}
PROCESS = "0.16mm High Quality @BBL P2S"
LEG_T = np.array(C.LEG_T, float)
HANDS = ("Gear_L_Body", "Gear_R_Body", "Gear_L_Wing", "Gear_R_Wing")
RAIL1 = dict(u0=2.0, u1=3.0, t=0.40)        # single-road neck, unit-frame u' (pivot origin), both rails
# FINAL-H1 H1-9.3 control plates (railA retired H1-4, nogus retired H1-1; run9 = the C30 run9 project, waist -0.70 = deposited-
# section synthetic in c31p5g): each carries the design per-object recipe plus ONE change
CTLS = ("floor130", "cup66", "rail1", "mono", "nokeel", "nxy35", "intgapn1", "nxy20", "nlo140")
CTL_BASE = "design"
TRIALS = []
for a in sys.argv[1:]:
    if a.startswith("--ctl="):
        CTLS = tuple(a.split("=", 1)[1].split(","))
    if a.startswith("--ctlbase="):
        CTL_BASE = a.split("=", 1)[1]
    if a.startswith("--trials="):
        TRIALS = a.split("=", 1)[1].split(",")


def arr(m):
    v, f = G.mesh_arrays(m)
    return np.asarray(v, float), np.asarray(f)


def rail_neck(T, fam, cor_hw=C.COR_HW):
    """Control: both rails cut to a 0.40-wide (single-road) neck over u' 2.0-3.0 (unit frame, |w - axle| <= 1.01)."""
    hp = C.AH - C.V_FAM[fam]
    w0, w1 = C.AH - C.RAIL_HH - 0.01 - hp, C.AH + C.RAIL_HH + 0.01 - hp
    a = C.box(RAIL1["u0"], RAIL1["u1"], cor_hw + RAIL1["t"], C.YIN + 0.06, w0, w1)
    return T - a - a.mirror((0, 1, 0))


class Plate:
    def __init__(self, work, name, plate_no):
        self.work, self.name, self.no = work, name, plate_no
        self.objects, self.spec_local, self.info = [], [], {}
        self.gx, self.gy, self.row = 24.0, 60.0, 0.0

    def add(self, name, bodies, settings, mods=(), kind="", extra=None):
        """bodies {slot: manifold} already in the print frame; placed on a row grid, min z = 0."""
        allv = np.vstack([arr(m)[0] for m in bodies.values()])
        lo, hi = allv.min(0), allv.max(0)
        sx, sy = hi[0] - lo[0], hi[1] - lo[1]
        if self.gx + sx > 180:
            self.gx, self.gy, self.row = 24.0, self.gy + self.row + 8, 0.0
        off = np.array([self.gx - lo[0], self.gy - lo[1], -lo[2]])
        self.gx += sx + 8; self.row = max(self.row, sy)
        assert off[1] + hi[1] <= 230 and off[0] + hi[0] <= 200, (name, off, hi)
        return self._put(name, bodies, settings, mods, off, kind, extra)

    def _put(self, name, bodies, settings, mods, off, kind, extra):
        idx = len(self.spec_local) + 1
        vols = {}
        for slot, m in sorted(bodies.items()):
            v, f = arr(m)
            p = self.work / f"p{self.no}_{name}-{slot}.stl"
            L.write_stl(p, v + off, f)
            self.objects.append(dict(path=str(p), count=1, filaments=[slot], assemble_index=[idx]))
            vols[slot] = float(trimesh.Trimesh(v, f, process=False).volume)
        for mn, mm, sub in mods:
            v, f = arr(mm)
            v = v + off
            v[:, 2] = np.maximum(v[:, 2], 0.0)
            p = self.work / f"p{self.no}_{name}-{mn}.stl"
            L.write_stl(p, v, f)
            self.objects.append(dict(path=str(p), count=1, filaments=[1], assemble_index=[idx], subtype=sub))
        self.spec_local.append(dict(name=name, extruder=max(vols, key=vols.get), settings=dict(settings)))
        self.info[name] = dict(kind=kind, bed_offset=off.tolist(), volumes=vols, obj_index=idx, **(extra or {}))
        return off


CUP_FILL_W = -0.90                         # FINAL-G G4 Z10-AX fallback (1)
GI_OFF = {"filter_out_gap_fill": "100"}    # Z10 / R16 fallback 1: local gap-infill off (trucks + nose; legs keep the kit set)
AID_DENSE = {"support_interface_spacing": "0"}   # Z10 fallback "removable aid": solid aid interface under the floors
NOSE_ENF_GROW = 0.30                       # aid fallback: nose oleo-floor enforcer r + 0.30 (outer wall over the aid)
NOSE_ENF_GROW_H = 0.50                     # FINAL-H H5 T3: nose enforcer r + 0.50
LEG_H7 = {"bottom_surface_pattern": "concentric", "infill_wall_overlap": "25%"}   # FINAL-H H7: LEGS ONLY
TRUCK_IWO = {"infill_wall_overlap": "25%"}  # FINAL-H H5 T2 fallback: measured no-op, REMOVED from the recipe (FINAL-H1 H1-5)
TRUCK_NARROW = {"detect_narrow_internal_solid_infill": "0"}   # FINAL-H1 H1-5: the 4 truck objects only (global stays 1)
NOSE_XY = "0.30"                            # FINAL-H1 H1-6: nose support_object_xy_distance 0.35 (default) -> 0.30
# FINAL-H H8 design = optAX (cup fill, now the truck31 ship default) + H3 (optAID solid interface, Z gap 0.16, no GI, no stub
# enforcer) + H4 gussets + H5 T1 keels (truck31 defaults) + H5 T3 nose r + 0.50 + H7 leg recipe
DESIGN_FLAGS = dict(cupfill=True, aid_dense=True, nose_grow=NOSE_ENF_GROW_H, leg_h7=True, truck_narrow0=True, nose_xy=NOSE_XY)
# FINAL-H1 H1-9: design = run40 CAD minus the wing gussets (c31geo GUSSET_SHIP False) + H8 recipe + H1-5 trucks narrow 0 + H1-6
# nose XY 0.30; truck_iwo and the oleo chamfer removed.
CTL_CHANGE = {"nxy35": dict(nose_xy="0.35"),       # H1-3 NOSE-XY35 (TIPS control)
              "nxy20": dict(nose_xy="0.20"),       # H1-6 T3-GAP-c
              "intgapn1": dict(truck_narrow0=False),   # H1-5 INTGAP-N1 (narrow on = the run40p5 truck recipe)
              "nlo140": dict(nose_lo=1.40)}            # FINAL-J J-12a: nose LOWER oleo O1.40 (J12-OLEO section control)
# trial options (measured fix options for the Z10 DISPUTE): flags per name
AXLE_ENF = dict(du=0.55, v0=1.60, v1=2.20)  # AX fallback (2): wing stubs only (|v| 1.60..2.20 = corridor edge cor_hw 1.55 + 0.05
#                                            to the tyre inner face YIN 2.2225), u = axle +-0.55, under both axles
AX2_TREE = {"support_type": "tree(manual)", "support_top_z_distance": "0.20"}   # literal G4 (2): tree, top Z gap 0.20
OPTS = {"optAX": dict(cupfill=True), "optGI": dict(cupfill=True, gi_off=True),
        "optAID": dict(cupfill=True, gi_off=True, aid_dense=True),
        "optAX2": dict(cupfill=True, gi_off=True, aid_dense=True, axle_enf=True, ax2_tree=True),
        "optAX2n": dict(cupfill=True, gi_off=True, aid_dense=True, axle_enf=True),
        "optAX2w": dict(cupfill=True, gi_off=True, aid_dense=True, axle_enf=True, axle_enf_v0=1.90),
        "design": DESIGN_FLAGS, "optIWO": dict(DESIGN_FLAGS, truck_iwo=True),
        # FINAL-H H4 fallback (1): wing stub bottom flat at w -0.806 + 0.16, gusset off; H5 T3 fallback (1): nose oleo-floor
        # chamfer 0.30 x 0.30 (CAD). Each is a single-change trial on the design.
        "optFLAT": dict(DESIGN_FLAGS, no_gusset=True, stub_flat=0.16), "optCHAM": dict(DESIGN_FLAGS, nose_chamfer=0.30),
        "optG50": dict(DESIGN_FLAGS, gusset_deg=50.0)}   # FINAL-H H4 fallback (2): 50 deg gusset (vertical leg 0.60)


def var_flags(var):
    """var -> dict(base flags + control change). 'floorNNN' (body FB1 floor_v NNN/100) rides on the --ctlbase option."""
    if var in OPTS:
        return dict(OPTS[var])
    f = dict(OPTS.get(CTL_BASE, {}))        # every control rides on the ctl base recipe (FINAL-H: the design)
    f.update(CTL_CHANGE.get(var, {}))
    if var.startswith("floor"):
        f["floor_v"] = int(var[5:]) / 100.0
    return f


def truck_set(fam, var):
    ss = C.final_stopset(fam)
    kw = {}
    fl = var_flags(var)
    kw["cup_fill_w"] = CUP_FILL_W if fl.get("cupfill") else None
    if var == "nogus" or fl.get("no_gusset"):
        kw["stub_gusset"] = False           # FINAL-H H4 control: gusset removed (= optAX trucks); optFLAT: replaced by the flat
    if fl.get("gusset_deg"):
        kw["gusset_deg"] = fl["gusset_deg"]
    if fl.get("stub_flat") and fam == "wing":
        kw["stub_flat"] = fl["stub_flat"]   # FINAL-H H4 fallback (1): wing stubs only
    if var == "nokeel":
        kw["hub_keel"] = False              # FINAL-H H5 T1 control: keel removed
    if "floor_v" in fl and fam == "body":
        ss = {"pbw": {}, "tongue": dict(ss["tongue"], floor_v=fl["floor_v"])}
    if var == "cup66":
        kw["cup_r_out"] = 3.30
    if var == "railA":
        kw["rail_end"] = 0.0
    body, tyre, ti = C.truck31(fam, keep_parts=True, stopset=ss, **kw)
    if var == "rail1":
        body = rail_neck(body, fam)
    return body, tyre, ti, ss


_LEG = {}


def design_leg(g):
    """The shipped leg (committed stops; the wing door-leaf floor from the shipped truck), identical on every plate."""
    if g not in _LEG:
        fam = "wing" if "Wing" in g else "body"
        _LEG[g] = C.leg31(g, truck=C.truck31(fam, stopset=C.final_stopset(fam))[0], stopset=C.final_stopset(fam))
    return _LEG[g]


def fill_plate(pl, var="design"):
    tyre_slot = WHITE_SLOT if var == "mono" else TYRE_SLOT
    for g in HANDS:
        fam = "wing" if "Wing" in g else "body"
        body, tyre, ti, ss = truck_set(fam, var)
        tt = (0.0, 0.0, -ti["table_w"])
        fl0 = var_flags(var)
        aid = [(mn, m.translate(tt), sub) for mn, m, sub in
               C.gear_aid("truck", ti, body, axle_enf=dict(AXLE_ENF, v0=fl0.get("axle_enf_v0", AXLE_ENF["v0"]))
                           if fl0.get("axle_enf") and fam == "wing" else None)]
        white = (body - tyre).translate(tt)
        nb = len(white.decompose()) if hasattr(white, "decompose") else None
        info = {k: v for k, v in ti.items() if k not in ("stop_parts",)}
        fl = var_flags(var)
        tset = {**GEAR_SET, **AID_SET, **G.FG2_GEAR_SET, **(GI_OFF if fl.get("gi_off") else {}),
                **(AID_DENSE if fl.get("aid_dense") else {}), **(AX2_TREE if fl.get("ax2_tree") and fam == "wing" else {}),
                **(TRUCK_IWO if fl.get("truck_iwo") else {}), **(TRUCK_NARROW if fl.get("truck_narrow0") else {})}
        pl.add(f"truck_{g}", {WHITE_SLOT: white, tyre_slot: tyre.translate(tt)} if tyre_slot != WHITE_SLOT else
               {WHITE_SLOT: union2(white, tyre.translate(tt))},
               tset, aid, kind="truck",
               extra=dict(fam=fam, unit_to_print=list(tt), ti=info, stopset=ss, white_bodies=nb, var=var))
        leg, li = design_leg(g)
        pl.add(f"leg_{g}", {WHITE_SLOT: leg.transform(C.LEG_T)}, dict(GEAR_SET, **LEG_EXTRA, **(LEG_H7 if fl.get("leg_h7") else {})),
               kind="leg",
               extra=dict(fam=fam, li=li, leg_t=C.LEG_T))
    fl = var_flags(var)
    n, ntyre, ni = C.nose31(oleo=(fl.get("nose_lo", C.OLEO_NOSE[0]), C.OLEO_NOSE[1]), oleo_chamfer=fl.get("nose_chamfer", 0.0))
    tt = (0.0, 0.0, -ni["table_w"])
    grow = fl.get("nose_grow", NOSE_ENF_GROW)
    ni_aid = dict(ni, oleo=[ni["oleo"][0] + 2 * grow] + list(ni["oleo"][1:])) if fl.get("aid_dense") else ni
    naid = [(mn, m.translate(tt), sub) for mn, m, sub in C.gear_aid("nose", ni_aid, n)]
    nw = (n - ntyre).translate(tt)
    nset = dict(GEAR_SET, **AID_SET, **G.FG2_GEAR_SET, **(GI_OFF if fl.get("gi_off") else {}),
                **(AID_DENSE if fl.get("aid_dense") else {}),
                **({"support_object_xy_distance": fl["nose_xy"]} if fl.get("nose_xy") else {}))
    pl.add("nose_Gear_Nose", {WHITE_SLOT: nw, tyre_slot: ntyre.translate(tt)} if tyre_slot != WHITE_SLOT else
           {WHITE_SLOT: union2(nw, ntyre.translate(tt))}, nset, naid, kind="nose",
           extra=dict(ni=ni, unit_to_print=list(tt), var=var))


def union2(a, b):
    return C.union([a, b])


def slice_plates(work, plates, project):
    spec, pls, k = {}, [], 0
    for pl in plates:
        objs = [dict(o, assemble_index=[o["assemble_index"][0] + k]) for o in pl.objects]
        for i, s in enumerate(pl.spec_local, 1):
            spec[str(i + k)] = s
            pl.info[s["name"]]["obj_index_global"] = i + k
        pls.append(dict(plate_name=pl.name, need_arrange=False, objects=objs))
        k += len(pl.spec_local)
    L.PROCESS_NAME = PROCESS
    L.build_project(work, pls, spec, PROC, project)
    return L.plate_costs(project)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    res = {}
    if "design" in STAGES:
        w = OUT / "design"; w.mkdir(exist_ok=False)
        pl = Plate(w, "C31 747 1:160 - P5 landing gear (0.16; trucks upright, legs side-down)", 1)
        fill_plate(pl, "design")
        project = w / "C31_P5_gear.gcode.3mf"
        costs = slice_plates(w, [pl], project)
        info = dict(recipe=dict(process=PROCESS, proc=PROC, gear_set=GEAR_SET, leg_extra=LEG_EXTRA, aid_set=AID_SET,
                                fg2=G.FG2_GEAR_SET, aid_overlap=G.AID_OVERLAP, aid_block_gap=G.AID_BLOCK_GAP,
                                final_h=dict(flags=DESIGN_FLAGS, aid_dense=AID_DENSE, leg_h7=LEG_H7, nose_enf_grow=NOSE_ENF_GROW_H,
                                             cup_fill_w=C.CUP_FILL_W_SHIP, keel="all cup bosses",
                                             gusset=(f"wing stub {C.GUSSET_DEG_SHIP} deg (H1-1 fallback 1)" if C.GUSSET_SHIP
                                                     else "none (FINAL-H1 H1-1 dropped)")),
                                final_h1=dict(truck_narrow=TRUCK_NARROW, nose_xy=NOSE_XY, truck_iwo=None, oleo_chamfer=None)),
                    objects=pl.info, costs=costs, project=str(project), sha256=hashlib.sha256(project.read_bytes()).hexdigest())
        (w / "p5_info.json").write_text(json.dumps(info, indent=1, default=str))
        c = costs[1]
        print(f"P5 design {c['hms']} {c['grams']} g changes {c['changes']} layers {c['layers']} (caps 2:10:00 / 33 / 50) "
              f"-> {'CAPS OK' if c['seconds'] <= 130 * 60 and c['grams'] <= 33 and c['changes'] <= 50 else 'CAP EXCEEDED'}", flush=True)
        res["design"] = costs
    for var in (TRIALS if "trial" in STAGES else []):
        w = OUT / var; w.mkdir(exist_ok=False)
        pl = Plate(w, f"C31 P5 TRIAL {var} - fix option, do not print", 1)
        fill_plate(pl, var)
        project = w / "C31_P5_gear.gcode.3mf"
        costs = slice_plates(w, [pl], project)
        fl = var_flags(var)
        info = dict(recipe=dict(process=PROCESS, proc=PROC, gear_set=GEAR_SET, leg_extra=LEG_EXTRA, aid_set=AID_SET,
                                fg2=G.FG2_GEAR_SET, aid_overlap=G.AID_OVERLAP, aid_block_gap=G.AID_BLOCK_GAP, trial=var, flags=fl,
                                cup_fill_w=CUP_FILL_W if fl.get("cupfill") else None,
                                gi_off=GI_OFF if fl.get("gi_off") else None, aid_dense=AID_DENSE if fl.get("aid_dense") else None,
                                nose_enf_grow=fl.get("nose_grow", NOSE_ENF_GROW) if fl.get("aid_dense") else None,
                                axle_enf=AXLE_ENF if fl.get("axle_enf") else None, ax2_tree=AX2_TREE if fl.get("ax2_tree") else None),
                    objects=pl.info, costs=costs, project=str(project), sha256=hashlib.sha256(project.read_bytes()).hexdigest())
        (w / "p5_info.json").write_text(json.dumps(info, indent=1, default=str))
        c = costs[1]
        print(f"P5 trial {var} {c['hms']} {c['grams']} g changes {c['changes']} layers {c['layers']} (caps 2:10:00 / 33 / 50) "
              f"-> {'CAPS OK' if c['seconds'] <= 130 * 60 and c['grams'] <= 33 and c['changes'] <= 50 else 'CAP EXCEEDED'}", flush=True)
        res[var] = costs
    if "controls" in STAGES:
        w = OUT / "controls"; w.mkdir(exist_ok=False)
        plates = []
        for i, var in enumerate(CTLS, 1):
            pl = Plate(w, f"C31 P5 CONTROL {var} - do not print", i)
            fill_plate(pl, var)
            plates.append(pl)
        project = w / "C31_P5_controls.gcode.3mf"
        costs = slice_plates(w, plates, project)
        info = dict(plates={i + 1: dict(var=v, objects=p.info) for i, (v, p) in
                            enumerate(zip(CTLS, plates))},
                    costs=costs, project=str(project), rail1=RAIL1, ctl_base=CTL_BASE)
        (w / "p5_controls_info.json").write_text(json.dumps(info, indent=1, default=str))
        for i, c in costs.items():
            print(f"P5 control plate {i} {info['plates'][i]['var']}: {c['hms']} {c['grams']} g changes {c['changes']}", flush=True)
        res["controls"] = costs
    return 0


if __name__ == "__main__":
    sys.exit(main())
