"""C31 Z7 / FINAL-J J-3 gate G-Q3 TABLE STANCE (F4 conventions; LP from the lead's review/lead/final/stance2.py).

usage: c31stance.py KIT OUT [--cg X]
  KIT  installed kit run (KIT/stl/Gear_*_<n>_<colour>.stl in installed mm, x = x160)
  OUT  output folder (writes c31stance.json)

Everything is READ from the installed kit meshes (no typed seat numbers):
  - support positions: nose axle x = nose tyre bbox centre, nose track = distance of the two nose tyre centres; main pivot
    (x, z) = the truck cheek-hole centre (section of the white truck beside the lug), main y = tyre-set bbox centre;
  - the kit poses every main truck with its pin at the slot / bore CENTRE; the truck is moved by d_t = -(tyre min - table)
    to the CAD loaded datum (tyre flats on the table), then kappa = slot (bore) top - (pin centre + PIN_D / 2);
  - T_W,CAD = slot height - PIN_D; T_W,min = T_W,CAD - 0.06 (F4: 0.54-0.66 deposited).
F4 conventions (defender M2): kappa > 0 = the wing pin can rise; eps_i > 0 = support i longer (raises the airframe);
g_W = airframe gap at the wing support (remaining upward pin travel).  Rigid airframe plane z = a + b (x - x_cg) + c y,
minimise the CG height with z_i >= L_i (L_nose = eps_N, L_body = -kappa_B + eps_B, L_wing = -kappa_W + eps_W), 6 supports
(nose L/R rigid, BL, BR, WL, WR), 32 vertices eps in {-0.05, +0.05}^5.
Gate (all 32 vertices): 0.03 <= g_W <= T_W,min - 0.03; nose gap <= 0.05; body gap <= 0.05; pitch 0.00 +- 0.05 deg;
  nose share >= 2.0 % (CG: the sanctioned surrogate 211.30 until the deposited kit CG exists);
  mesh predicates at the loaded datum: N and B tyre flats on the table +-0.02, each wing truck's own flats coplanar +-0.02;
  tyre-only: every non-tyre component of the gear STLs (white, CA, keel, support) >= 0.20 above the table (c31gt2 Z3 number).
J-3 (b) INFO per vertex: rock_deg = g_W / (y_W - y_B) (y from the mesh), tip_mm = (y_tip - y_B) x rock (y_tip = kit wing max |y|).
  Agreement gate: the nominal rock reproduces 0.640 +- 0.02 deg.  Control: the y_W-alone lever (0.417 deg) must FAIL it.
INFO rows: eps +-0.06 (J-3 a: 8/32 below the 0.03 buffer, min 0.01296), +-0.10, +-0.15 (nose lift when eps_W - eps_B > 0.25).
F4 controls (each must FAIL): (a) one wing kappa -0.60; (b) both wings kappa -0.10; (c) one wing kappa 0.70 > T_W,min;
  (d) the original kappa 0.10 / T 0.19; (e) a white foot 0.30 (L body truck); (f) one tread clipped 0.30 (L body);
  (g) the L wing truck held at 53 deg (rotated about its pin).
"""
import itertools
import json
import math
import os
import sys
from pathlib import Path

os.environ.setdefault("C31_K", "1.25")
import numpy as np  # noqa: E402
import trimesh  # noqa: E402
from scipy.optimize import linprog  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import c31geo as C  # noqa: E402

EPS = 0.05
BUF = 0.03
GAP_N = GAP_B = 0.05
PITCH = 0.05
SHARE_MIN = 2.0
TW_DEP = 0.06
CG_SURR = 211.30
ROCK_NOM, ROCK_TOL = 0.640, 0.02
FLAT_TOL = 0.02
NONTYRE_MIN = 0.20
MAINS = ("Gear_L_Body", "Gear_R_Body", "Gear_L_Wing", "Gear_R_Wing")
TABLE = C.TABLE_Z
RES = {"gate": "G-Q3 table stance (Z7 / F4 / FINAL-J J-3)", "manifest_sha256": os.environ.get("C31_CASE_SHA"), "gates": {},
       "controls": {}, "info": {}}
FAILS, CTRL_BAD = [], []
XZ = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1]], float)   # section y-plane -> (x, z)


def r4(v):
    return round(float(v), 4)


def gate(name, ok, detail):
    print(f"GATE {name}: {'PASS' if ok else 'FAIL'} {detail}")
    RES["gates"][name] = dict(ok=bool(ok), detail=detail)
    if not ok:
        FAILS.append(name)


def control(name, gate_ok, detail):
    print(f"CONTROL {name}: {'PASS' if gate_ok else 'FAIL'} {detail}" + ("" if gate_ok else "  NEGATIVE CONTROL OK"))
    RES["controls"][name] = dict(gate_ok=bool(gate_ok), detail=detail)
    if gate_ok:
        CTRL_BAD.append(name)
        print("  CONTROL DID NOT FAIL")


def info(name, detail):
    print(f"INFO {name}: {detail}")
    RES["info"][name] = detail


# ------------------------------------------------------------------ mesh reading
def load_unit(kit, u):
    tyre, other = [], []
    for p in sorted((kit / "stl").glob(f"{u}_*.stl")):
        m = trimesh.load(p, process=True)
        if p.stem.endswith("Blue black"):
            tyre.append(m)
        else:
            other.append((p.stem, m))
    return tyre, other


def split_black(meshes):
    """Black components -> (tyres, non-tyre black).  Tyre signature (rotation-invariant about the pin axis y, unchanged by a
    tread clip): y extent = TYRE_W +-0.05 and x extent = 2 TYRE_R +-0.10.  The brake packs / keel do not match."""
    comps = [c for m in meshes for c in m.split(only_watertight=False)]
    ext = [c.bounds[1] - c.bounds[0] for c in comps]
    sig = [abs(e[1] - C.TW) <= 0.05 and abs(e[0] - 2 * C.TR) <= 0.10 for e in ext]
    return [c for c, s in zip(comps, sig) if s], [c for c, s in zip(comps, sig) if not s]


def holes_near(m, y, X, Z, r=1.2):
    s = m.section(plane_origin=[0, y, 0], plane_normal=[0, 1, 0])
    if s is None:
        return []
    s2, _ = s.to_planar(to_2D=XZ, check=False)
    out = []
    for poly in s2.polygons_full:
        for h in poly.interiors:
            b = h.bounds
            if b[0] - r < X < b[2] + r and b[1] - r < Z < b[3] + r:
                out.append(b)
    return out


def read_kit(kit, mods=None):
    """Read supports, kappa, T_W, flats and tyre-only clearances.  mods: {unit: fn(tyres, nontyre_list, info) -> (tyres, nontyre)}"""
    mods = mods or {}
    U = {}
    for u in ("Gear_Nose",) + MAINS:
        ui = C.unit_info(u)
        tyre_m, other = load_unit(kit, u)
        tyres, black_nt = split_black(tyre_m)
        leg = truck = None
        if u != "Gear_Nose":
            others = sorted(other, key=lambda t: t[1].bounds[1][2])     # truck white (low top) first, leg (high top) last
            truck, leg = others[0][1], others[-1][1]
        d = dict(fam=ui["fam"], X_code=r4(ui["X"]), Y_code=r4(ui["Y"]), Z0_code=r4(ui["Z0"]))
        lo = min(t.bounds[0][2] for t in tyres)
        d_t = 0.0                                 # rigid nose: as installed
        if u != "Gear_Nose":
            X, Y = ui["X"], ui["Y"]
            Zc = ui["Z0"]
            lh = holes_near(leg, Y, X, Zc)
            th = []
            for dy in (0.80, 0.90, 1.00, 1.10):
                th = holes_near(truck, Y - dy, X, Zc) or holes_near(truck, Y + dy, X, Zc)
                if th:
                    break
            if len(lh) != 1 or not th:
                raise SystemExit(f"{u}: slot/bore or cheek hole not found (leg {len(lh)}, cheek {len(th)})")
            sb, cb = lh[0], th[0]
            hc = 0.5 * (cb[1] + cb[3])
            # loaded datum: body = the pin top ON the bore top (the flats are then CHECKED against the table);
            # wing = the truck resting free on its own tyres (flats on the table; kappa is then read)
            d_t = (sb[3] - C.PIN_D / 2) - hc if ui["fam"] == "body" else -(lo - TABLE)
            pin_x, pin_z = 0.5 * (cb[0] + cb[2]), hc + d_t
            d.update(slot_top=r4(sb[3]), slot_bot=r4(sb[1]), slot_w=r4(sb[2] - sb[0]), slot_h=r4(sb[3] - sb[1]),
                     pin_x=r4(pin_x), pin_z_loaded=r4(pin_z), kappa=r4(sb[3] - (pin_z + C.PIN_D / 2)),
                     T_cad=r4((sb[3] - sb[1]) - C.PIN_D))
            # J-3 T-Q (c): the leg face that sets g_W = the upward-facing seat shoulder (largest +z face area above the slot,
            # below the key top) - it bears on the wing socket mouth
            fn, fa = leg.face_normals, leg.area_faces
            zc = leg.triangles_center[:, 2]
            sel = (fn[:, 2] > 0.99) & (zc > sb[3] + 5.0) & (zc < leg.bounds[1][2] - 0.5)
            if sel.any():
                zs = np.round(zc[sel], 3)
                best = max(set(zs.tolist()), key=lambda z: fa[sel][zs == z].sum())
                d.update(seat_face_z=r4(best), seat_face_area=r4(fa[sel][zs == best].sum()), seat_code=r4(ui["SEAT"]))
        d["d_t"] = r4(d_t)
        tys = [t.copy() for t in tyres]
        for t in tys:
            t.apply_translation([0, 0, d_t])
        nt_moved = []
        for m in [m for _, m in other] + black_nt:
            m = m.copy()
            if leg is not None and m.bounds[1][2] < leg.bounds[1][2] - 1e-6:   # truck white / keel / drum move with the truck
                m.apply_translation([0, 0, d_t])
            nt_moved.append(m)
        if u in mods:
            tys, nt_moved = mods[u](tys, nt_moved, d)
        cy = 0.5 * (min(t.bounds[0][1] for t in tys) + max(t.bounds[1][1] for t in tys))
        cx = 0.5 * (min(t.bounds[0][0] for t in tys) + max(t.bounds[1][0] for t in tys))
        flats = sorted(r4(t.bounds[0][2] - TABLE) for t in tys)
        d.update(y=r4(cy), x_tyres=r4(cx), n_tyres=len(tys), flats=flats,
                 nontyre_min=r4(min(m.bounds[0][2] for m in nt_moved) - TABLE))
        if u == "Gear_Nose":
            yc = sorted(0.5 * (t.bounds[0][1] + t.bounds[1][1]) for t in tys)
            d.update(track=r4(yc[-1] - yc[0]), x=r4(cx))
        else:
            d["x"] = d["pin_x"]
        U[u] = d
    return U


def wing_tip_y(kit):
    ys = []
    for p in (kit / "stl").glob("Wing_*.stl"):
        ys.append(float(np.abs(trimesh.load(p, process=False).vertices[:, 1]).max()))
    return max(ys)


# ------------------------------------------------------------------ stance LP (stance2.py, measured supports)
def supports(U):
    tn = U["Gear_Nose"]["track"] / 2
    xn = U["Gear_Nose"]["x"]
    return {"NL": (xn, -tn), "NR": (xn, tn), "BL": (U["Gear_L_Body"]["x"], U["Gear_L_Body"]["y"]),
            "BR": (U["Gear_R_Body"]["x"], U["Gear_R_Body"]["y"]), "WL": (U["Gear_L_Wing"]["x"], U["Gear_L_Wing"]["y"]),
            "WR": (U["Gear_R_Wing"]["x"], U["Gear_R_Wing"]["y"])}


def solve(pts, kap, eps, xcg):
    """kap: {BL, BR, WL, WR: kappa}; eps: (eN, eBL, eBR, eWL, eWR)"""
    eN, eBL, eBR, eWL, eWR = eps
    L = {"NL": eN, "NR": eN, "BL": -kap["BL"] + eBL, "BR": -kap["BR"] + eBR, "WL": -kap["WL"] + eWL, "WR": -kap["WR"] + eWR}
    A, bb = [], []
    for k, (x, y) in pts.items():
        A.append([-1, -(x - xcg), -y])
        bb.append(-L[k])
    r = linprog([1, 0, 0], A_ub=A, b_ub=bb, bounds=[(None, None)] * 3, method="highs")
    a, b, c = r.x
    z = {k: a + b * (x - xcg) + c * y for k, (x, y) in pts.items()}
    gap = {k: z[k] - L[k] for k in pts}
    return dict(gap=gap, pitch_deg=math.degrees(math.atan(b)), roll_deg=math.degrees(math.atan(c)))


def table(pts, kap, TWmin, eps, xcg, yB, yW, ytip, lever=None):
    rows = []
    for s in itertools.product((-1, 1), repeat=5):
        e = tuple(eps * k for k in s)
        r = solve(pts, kap, e, xcg)
        g = r["gap"]
        gW = (g["WL"], g["WR"])
        ng, bg = max(g["NL"], g["NR"]), max(g["BL"], g["BR"])
        why = []
        if min(gW) < BUF - 1e-9:
            why.append(f"g_W {r4(min(gW))} < {BUF}")
        if max(gW) > TWmin - BUF + 1e-9:
            why.append(f"g_W {r4(max(gW))} > T_W,min - {BUF} = {r4(TWmin - BUF)}")
        if ng > GAP_N + 1e-9:
            why.append(f"nose gap {r4(ng)}")
        if bg > GAP_B + 1e-9:
            why.append(f"body gap {r4(bg)}")
        if abs(r["pitch_deg"]) > PITCH + 1e-9:
            why.append(f"pitch {r4(r['pitch_deg'])}")
        lv = lever if lever is not None else (yW - yB)
        rock = [math.degrees(gw / lv) for gw in gW]
        rows.append(dict(eps=[r4(x) for x in e], g_W=[r4(x) for x in gW], nose_gap=r4(ng), body_gap=r4(bg),
                         pitch_deg=r4(r["pitch_deg"]), rock_deg=[r4(x) for x in rock],
                         tip_mm=[r4((ytip - yB) * gw / lv) for gw in gW], fails=why))
    return rows


def summary(rows):
    gw = [x for r in rows for x in r["g_W"]]
    return dict(fails=sum(1 for r in rows if r["fails"]), n=len(rows), g_W=[r4(min(gw)), r4(max(gw))],
                below_buffer=sum(1 for r in rows if min(r["g_W"]) < BUF - 1e-9),
                nose_gap_max=r4(max(r["nose_gap"] for r in rows)), body_gap_max=r4(max(r["body_gap"] for r in rows)),
                pitch_max=r4(max(abs(r["pitch_deg"]) for r in rows)), rock_max=r4(max(max(r["rock_deg"]) for r in rows)),
                tip_max=r4(max(max(r["tip_mm"]) for r in rows)))


def mesh_checks(U):
    why = []
    for u, d in U.items():
        f = d["flats"]
        if d["fam"] in ("nose", "body"):
            if max(abs(x) for x in f) > FLAT_TOL + 1e-6:
                why.append(f"{u} flats {f} not on the table +-{FLAT_TOL}")
        else:
            m = float(np.mean(f))
            if max(abs(x - m) for x in f) > FLAT_TOL + 1e-6:
                why.append(f"{u} flats {f} not coplanar +-{FLAT_TOL}")
        if d["nontyre_min"] < NONTYRE_MIN - 1e-6:
            why.append(f"{u} non-tyre {d['nontyre_min']} < {NONTYRE_MIN}")
        if d["n_tyres"] != (2 if u == "Gear_Nose" else 4):
            why.append(f"{u} {d['n_tyres']} tyres")
    return why


def main():
    kit, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    xcg = float(sys.argv[sys.argv.index("--cg") + 1]) if "--cg" in sys.argv else CG_SURR
    RES.update(kit=str(kit), cg_x=xcg, cg_source="sanctioned surrogate 211.30 (FINAL Z7: until the deposited kit CG exists)"
               if xcg == CG_SURR else "--cg", table_z=r4(TABLE))
    print(f"== G-Q3 kit {kit} table z {r4(TABLE)} CG x {xcg} ({RES['cg_source']})")
    U = read_kit(kit)
    RES["units"] = U
    for u, d in U.items():
        info(f"read {u}", {k: v for k, v in d.items() if k not in ("fam",)})
    pts = supports(U)
    kap = {"BL": U["Gear_L_Body"]["kappa"], "BR": U["Gear_R_Body"]["kappa"], "WL": U["Gear_L_Wing"]["kappa"],
           "WR": U["Gear_R_Wing"]["kappa"]}
    TWc = min(U["Gear_L_Wing"]["T_cad"], U["Gear_R_Wing"]["T_cad"])
    TWmin = TWc - TW_DEP
    yB = 0.5 * (abs(U["Gear_L_Body"]["y"]) + abs(U["Gear_R_Body"]["y"]))
    yW = 0.5 * (abs(U["Gear_L_Wing"]["y"]) + abs(U["Gear_R_Wing"]["y"]))
    ytip = wing_tip_y(kit)
    RES["model"] = dict(supports={k: [r4(a), r4(b)] for k, (a, b) in pts.items()}, kappa=kap, T_W_cad=r4(TWc), T_W_min=r4(TWmin),
                        y_B=r4(yB), y_W=r4(yW), y_tip=r4(ytip))
    print(f"   supports {RES['model']['supports']}; kappa {kap}; T_W CAD {r4(TWc)} -> T_W,min {r4(TWmin)}; y_B {r4(yB)} "
          f"y_W {r4(yW)} y_tip {r4(ytip)}")
    info("read-back vs code (unit_info X/Y/Z0, KAPPA_W, SLOT_WH)",
         dict(kappa_W_code=C.KAPPA_W, T_W_code=r4(C.SLOT_WH[1] - C.PIN_D),
              d_xy=[r4(max(abs(U[u]["x"] - U[u]["X_code"]), abs(U[u]["y"] - U[u]["Y_code"]))) for u in MAINS]))
    # ---- gate rows
    rows = table(pts, kap, TWmin, EPS, xcg, yB, yW, ytip)
    sm = summary(rows)
    RES["rows_eps005"] = rows
    gate("G-Q3 stance, 32 vertices at eps +-0.05 (0.03 <= g_W <= T_W,min - 0.03; nose / body gap <= 0.05; pitch <= 0.05 deg)",
         sm["fails"] == 0, f"{sm['fails']}/32 fail; g_W {sm['g_W']} (T_W,min {r4(TWmin)}); nose gap max {sm['nose_gap_max']} "
         f"body gap max {sm['body_gap_max']} pitch max {sm['pitch_max']} deg")
    xN, xB = pts["NL"][0], 0.5 * (pts["BL"][0] + pts["BR"][0])
    share = 100 * (xB - xcg) / (xB - xN)
    gate("G-Q3 nose share >= 2.0 %", share >= SHARE_MIN, f"(x_B {r4(xB)} - x_cg {xcg}) / (x_B - x_N {r4(xN)}) = {share:.2f} %")
    mw = mesh_checks(U)
    gate("G-Q3 mesh predicates (N/B flats on the table +-0.02; wing flats coplanar +-0.02; tyre-only: non-tyre >= 0.20)",
         not mw, f"{mw or 'all units'}; flats { {u: U[u]['flats'] for u in U} }; non-tyre min { {u: U[u]['nontyre_min'] for u in U} }")
    nom = solve(pts, kap, (0, 0, 0, 0, 0), xcg)
    gWn = 0.5 * (nom["gap"]["WL"] + nom["gap"]["WR"])
    rock_n = math.degrees(gWn / (yW - yB))
    gate("G-Q3 J-3 rock agreement: nominal rock = g_W / (y_W - y_B) reproduces 0.640 +- 0.02 deg",
         abs(rock_n - ROCK_NOM) <= ROCK_TOL, f"g_W {r4(gWn)} / ({r4(yW)} - {r4(yB)}) = {rock_n:.4f} deg; tip "
         f"{r4((ytip - yB) * gWn / (yW - yB))} mm at y {r4(ytip)}")
    worst = max(rows, key=lambda r: max(r["g_W"]))
    info("G-Q3 J-3 rock (per vertex rock_deg / tip_mm in rows_eps005)", f"nominal {rock_n:.3f} deg; worst +-0.05 vertex g_W "
         f"{max(worst['g_W'])} -> {max(worst['rock_deg'])} deg / {max(worst['tip_mm'])} mm (ruling: 0.45024 -> 1.153 deg / 3.51)")
    wl = U["Gear_L_Wing"]
    info("T-Q (c) remedy face (README)", f"wing leg seat shoulder (upward face that seats in the wing socket): installed z "
         f"{wl.get('seat_face_z')} (code SEAT {wl.get('seat_code')}), area {wl.get('seat_face_area')} mm2, at x {wl['pin_x'] + C.U_P:.2f} "
         f"y +-{abs(wl['y']):.3f}; removing one 0.16 course there seats the leg 0.16 deeper, raises the slot top and opens g_W by 0.16")
    rock_c = math.degrees(gWn / yW)
    control("G-Q3 rock agreement, lever y_W alone (34.375 -> 0.417 deg)", abs(rock_c - ROCK_NOM) <= ROCK_TOL,
            f"g_W {r4(gWn)} / {r4(yW)} = {rock_c:.4f} deg")
    # ---- INFO rows
    for e in (0.06, 0.10, 0.15):
        rr = table(pts, kap, TWmin, e, xcg, yB, yW, ytip)
        s = summary(rr)
        lift = [r["nose_gap"] for r in rr if max(r["eps"][3], r["eps"][4]) - min(r["eps"][1], r["eps"][2]) > 0.25 + 1e-9]
        RES[f"rows_eps{int(round(e * 100)):03d}"] = rr
        info(f"G-Q3 eps +-{e:.2f} row", f"{s['fails']}/32 fail, {s['below_buffer']}/32 below the 0.03 buffer; g_W {s['g_W']}; nose gap "
             f"max {s['nose_gap_max']}" + (f"; nose lift where eps_W - eps_B > 0.25: max {r4(max(lift))}" if lift else ""))
    # ---- F4 controls (model)
    def kctl(name, kk, twmin):
        rr = table(pts, kk, twmin, EPS, xcg, yB, yW, ytip)
        s = summary(rr)
        control(f"G-Q3 F4 {name}", s["fails"] == 0, f"{s['fails']}/32 fail; g_W {s['g_W']} nose gap max {s['nose_gap_max']} "
                f"body gap max {s['body_gap_max']}")
    kctl("(a) one wing kappa -0.60 (L)", dict(kap, WL=-0.60), TWmin)
    kctl("(b) both wings kappa -0.10", dict(kap, WL=-0.10, WR=-0.10), TWmin)
    kctl(f"(c) one wing kappa 0.70 > T_W,min {r4(TWmin)} (L)", dict(kap, WL=0.70), TWmin)
    kctl("(d) original kappa 0.10 / T 0.19", dict(kap, WL=0.10, WR=0.10), 0.19)

    # ---- F4 controls (mesh)
    def foot(tys, nt, d):
        x0, y0 = d["pin_x"] + C.U_P, d["Y_code"]
        return tys, nt + [trimesh.creation.box(bounds=[[x0 - 0.5, y0 - 0.5, TABLE], [x0 + 0.5, y0 + 0.5, TABLE + 0.30]])]

    def clip(tys, nt, d):
        t0 = tys[0].slice_plane([0, 0, TABLE + 0.30], [0, 0, 1], cap=False)
        return [t0] + tys[1:], nt

    def held53(tys, nt, d):
        R = trimesh.transformations.rotation_matrix(math.radians(53.0), [0, 1, 0], [d["pin_x"], d["Y_code"], d["pin_z_loaded"]])
        tt = [t.copy() for t in tys]
        for t in tt:
            t.apply_transform(R)
        nn = []
        for m in nt:
            m = m.copy()
            if m.bounds[1][2] - TABLE < 6.0:              # truck white / keel (low parts) rotate with the truck; the leg does not
                m.apply_transform(R)
            nn.append(m)
        return tt, nn
    for name, u, fn in (("(e) white foot 0.30 under the L body truck", "Gear_L_Body", foot),
                        ("(f) one L body tread clipped 0.30", "Gear_L_Body", clip),
                        ("(g) L wing truck held at 53 deg", "Gear_L_Wing", held53)):
        Uc = read_kit(kit, {u: fn})
        w = mesh_checks(Uc)
        control(f"G-Q3 F4 {name}", not w, f"{w or 'no predicate failed'}")
    ok = not FAILS and not CTRL_BAD
    RES.update(fails=FAILS, controls_not_failing=CTRL_BAD, ok=ok)
    (out / "c31stance.json").write_text(json.dumps(RES, indent=1, default=float))
    print(f"G-Q3 {'PASS' if not FAILS else 'FAIL'}; gate fails {FAILS or 'none'}; controls not failing {CTRL_BAD or 'none'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
