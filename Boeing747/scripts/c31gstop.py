"""C31 FINAL-D (cont.) E4 stop gates on the 3-D meshes (c31geo truck31(stopset) + leg31(stopset)).

Usage: PY c31gstop.py OUT FAM [stage ...]      FAM wing|body; stages in the E6 order: leaf hida asm c4 t3l t1 print
       (default: all). Env C31_K=1.25, C31_BASE_GEO=<run4base>/geometry.json. Optional --ss '<json stopset overrides>'.

Unit frame (c31geo): pivot origin, u forward, v outboard, w up; leg pose in the truck frame = rot_leg(leg + (du, dv, dw), theta).
The unit-frame geometry is the same for both hands (each hand is the mirror placement of the same unit), so every gate covers both.
Contact = leg^truck volume > EPS_V (1e-6 mm3); a zero-volume face touch (the designed lug/cheek axial bearing at dv +-0.16) is not a
rotation contact. Every gate prints its numbers; every negative control must FAIL and prints NEGATIVE CONTROL OK.

G-LEAF   leaf_floor(stop truck) = leaf_floor(no-stop truck) = 3.58 +- 0.005 and the leaf box identical. Control: full-width XBAR
         (lead finald/polys.json 'xbar', |v| <= 1.55) -> 5.37.
G-HID-a  every added stop solid inside the un-cut envelope (outside <= 0.001 mm3), max w' <= beam top. Control: crossbar raised
         0.30 above the axle top, unclipped.
G-ASM    D4 path search (theta_a {0, 25, climb}; drop along the leg axis from 2.0 above the beam top at u offset s in [-0.45, 0.45]
         step 0.05, then slide -s; step 0.05; clearance >= 0.05 by min_gap); pin bore >= 0.05 from the O1.0 pin. Controls D4 (1)-(3)
         + E4 (4)-(5).
G-C4-3D  H set c {0.095, 0.125, 0.155} x du {-0.07, 0, 0.07} x dv {-0.16, 0, 0.16}; bisection to 0.01 deg; band wing [51.5, 54.5]
         (E1d), body [6.0, 8.0]; nominal 53.00 / 7.00 +- 0.10; face-ID (first-contact volume inside the 0.03 face slab); no other
         contact by +0.50 deg (slab 0.10). The runner refuses an incomplete dv set. Controls E4 (1)-(4).
G-T3L    (T) stop-pair min distance at 0 deg >= 0.20 CAD in every T state (x dv); (H) theta_H in [-14.0, -3.0], first contact on
         the stop face, nothing else by -0.50 deg; H-nominal flat area >= 0.6 mm2 at 0.02 mm penetration; beta <= 25 deg (D3).
         Controls D5 (a)-(f).
G-T1m    CAD lever with the stop set: L >= 1.41 (and >= 1.30); report dL vs the no-stop truck. Control: full-corridor PFR block.
print    CAD: added downward-facing area (n_w < -0.707) in the crossbar zone vs the no-stop truck <= 0.01 mm2; rail anchor of the
         crossbar underside >= 0.80 in u'. Control: flat-bottom crossbar. (The PJ-T31 road check is c31gates.py.)
"""
import json
import math
import os
import sys
import time

os.environ.setdefault("C31_K", "1.25")
import numpy as np  # noqa: E402

import c30geo as G  # noqa: E402
import c31geo as C  # noqa: E402
import c31stops as S  # noqa: E402
from c30geo import box, prism_y, union  # noqa: E402

EPS_V = 1e-6
LEG_CLIP = 10.0                       # leg-frame w; above it no leg point can reach the truck at theta <= 55 (w' >= 4.8 > 4.5)
G_UNIT = {"wing": "Gear_L_Wing", "body": "Gear_L_Body"}
FINALD = "/Volumes/BigMac_Ext/copilot_tmp/boeing747_c31/review/lead/finald"
DV = (-0.16, 0.0, 0.16)
BAND = {"wing": (51.5, 54.5), "body": (6.0, 8.0)}
NOM_TOL = 0.10
T3L_T_MIN = 0.20
T3L_H = (-14.0, -3.0)
AREA_MIN = 0.6
BETA_MAX = 25.0
DW_FINAL = {"wing": 0.05, "body": 0.125}           # pin centred in the slot / bore
ASM_CLEAR = 0.05
L_MIN, L_F1 = 1.41, 1.30
TUBE = {"wing": ((0.0, 53.0), (15.0, 68.0)), "body": ((0.0, 22.0),)}

RES = {}
FAILS, CTRL_BAD = [], []


def r4(x):
    return None if x is None else round(float(x), 4)


def polys():
    return json.load(open(os.path.join(FINALD, "polys.json")))


def lead_prism(key, v0, v1):
    return prism_y(C._poly([tuple(p) for p in polys()[key]]), v0, v1)


def vol(m):
    return 0.0 if m.is_empty() else m.volume()


def hit(a, b):
    return vol(a ^ b) > EPS_V


def centroid(m):
    v, f = G.mesh_arrays(m)
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    v6 = np.einsum("ij,ij->i", a, np.cross(b, c))
    V = v6.sum()
    if abs(V) < 1e-15:
        return v.mean(0)
    return ((a + b + c) * v6[:, None]).sum(0) / (4.0 * V)


def face_area(m, n, cmin=0.95):
    v, f = G.mesh_arrays(m)
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    cr = np.cross(b - a, c - a)
    ar = 0.5 * np.linalg.norm(cr, axis=1)
    nn = cr / np.maximum(2 * ar[:, None], 1e-15)
    return float(ar[nn @ np.asarray(n) > cmin].sum())


# ------------------------------------------------------------------ states
def h_states(fam, dvs=DV, cs=(0.095, 0.125, 0.155)):
    base = 0.225 if fam == "wing" else 0.125
    out = []
    for c in cs:
        for du in (-0.07, 0.0, 0.07):
            r = math.sqrt(c * c - du * du)
            for dv in dvs:
                out.append((f"H c{c:.3f} du{du:+.2f} dv{dv:+.2f}", (du, dv, base + r), (c, du)))
    return out


def h_nominal(fam):
    return (0.0, 0.0, (0.225 if fam == "wing" else 0.125) + 0.125)


def t_states(fam, dvs=DV):
    out = []
    for lab, du, dw in S.states(fam, "T"):
        for dv in dvs:
            out.append((f"{lab} dv{dv:+.2f}", (du, dv, dw), lab))
    return out


def states_complete(sts):
    """E4: refuse when any (c, du) group lacks one of the dv states -0.16 / 0 / +0.16."""
    grp = {}
    for _, st, key in sts:
        grp.setdefault(key, set()).add(round(st[1], 3))
    need = {round(x, 3) for x in DV}
    return bool(grp) and all(need <= s for s in grp.values())


# ------------------------------------------------------------------ the pair
class Pair:
    def __init__(self, fam, stopset="default", truck_kw=None, leg_kw=None, truck=None, sp=None, leg=None, leg_truck=None,
                 label="design"):
        self.fam, self.label = fam, label
        self.ss = C.default_stopset(fam) if stopset == "default" else stopset
        if truck is None:
            truck, ti = C.truck31(fam, stopset=self.ss, **(truck_kw or {}))
            sp = ti.get("stop_parts", {})
        self.truck, self.sp = truck, (sp or {})
        if leg is None:
            lt = leg_truck if leg_truck is not None else truck
            leg, li = C.leg31(G_UNIT[fam], truck=lt, stopset=self.ss, **(leg_kw or {}))
            self.li = li
        self.leg_full = leg
        self.leg = leg ^ box(-20, 20, -20, 20, -20, LEG_CLIP)

    def pose(self, th, st=(0.0, 0.0, 0.0), leg=None):
        m = self.leg if leg is None else leg
        return C.rot_leg(m.translate(tuple(st)), th)

    def hits(self, th, st, against=None):
        return hit(self.pose(th, st), self.truck if against is None else against)


def first_contact(P, st, sign, coarse_to, end, coarse=2.0, fine=0.25, tol=0.01, start=0.0):
    """First contact moving from 'start' in direction sign; coarse steps to coarse_to, fine steps to end, bisection to tol.
    Returns (theta_clear, theta_hit) or (None, start) if touching at the start, or (end, None) if no contact."""
    angs = [start]
    a = start
    while sign * (coarse_to - a) > 1e-9:
        a = a + sign * coarse
        if sign * (a - coarse_to) > 0:
            a = coarse_to
        angs.append(a)
    while sign * (end - a) > 1e-9:
        a = a + sign * fine
        if sign * (a - end) > 0:
            a = end
        angs.append(a)
    if P.hits(angs[0], st):
        return None, angs[0]
    prev = angs[0]
    for x in angs[1:]:
        if P.hits(x, st):
            lo, hi = prev, x
            while abs(hi - lo) > tol:
                m = 0.5 * (lo + hi)
                if P.hits(m, st):
                    hi = m
                else:
                    lo = m
            return lo, hi
        prev = x
    return end, None


# ------------------------------------------------------------------ face regions (designated stop faces)
def xbar_args(P):
    a = dict(C.XBAR)
    a.update(P.ss.get("xbar") or {})
    return a


def xbar_face(P, depth):
    a = xbar_args(P)
    th, dw = C.CLIMB[P.fam], C.DW_HANG[P.fam]
    uf = a["u_f"] + a.get("face_off", 0.0)
    reg = box(uf - 0.002, uf + depth, a["v0"] - 0.002, a["v1"] + 0.002, a["w0"] - 0.05, a["w1"] + 0.05)
    return C.rot_leg(reg.translate((0, 0, dw)), th)


def pbw_face(P, depth):
    kw = dict(P.ss.get("pbw") or {})
    d = dict(C.PBW[P.fam])
    d.update({k: v for k, v in kw.items() if k in d})
    top = kw.get("top", 0.0)
    t = math.radians(d["tau"])
    n, dd = np.array([math.cos(t), math.sin(t)]), np.array([-math.sin(t), math.cos(t)])
    wa, wb = C.beam_top(P.fam) - d["land"], C.beam_top(P.fam) + top
    p0 = np.array([d["u_b"], wa])

    def on_line(c, w):                       # point of the face line offset c along n, at height w
        q = p0 + c * n
        return np.array([q[0] - (w - q[1]) * math.tan(t), w])
    # a true parallel band [face - depth, face + 0.002] along n, 0.05 below the land; its top is HORIZONTAL at the wall top
    # + 0.01, so the wall's own top edge (the H-nominal contact edge) belongs to the face zone
    wt_ = wb + 0.01
    pa = p0 - 0.05 * dd
    poly = [pa + 0.002 * n, on_line(0.002, wt_), on_line(-depth, wt_), pa - depth * n]
    return prism_y(C._poly(np.asarray(poly)), -C.CHEEK_V0 - 0.01, C.CHEEK_V0 + 0.01)


def pbw_normal(P):
    kw = dict(P.ss.get("pbw") or {})
    tau = math.radians(kw.get("tau", C.PBW[P.fam]["tau"]))
    return np.array([math.cos(tau), 0.0, math.sin(tau)])


def xbar_normal(P):
    t = math.radians(C.CLIMB[P.fam])
    return np.array([-math.cos(t), 0.0, math.sin(t)])          # -u_leg in the truck frame (up-aft)


def arm_face(P, which, depth_deg=None):
    a = dict(C.ARM)
    a.update(P.ss.get("arm") or {})
    if a["psi_l" if which == "level" else "psi_c"] is None:          # control: wall deleted -> an empty face zone
        return box(50.0, 50.1, 0.0, 0.1, 50.0, 50.1)
    if which == "level":
        psi = a["psi_l"]
        dd = depth_deg or math.degrees(0.03 / a["r_a"])
        sec = C._sector(a["r_a"] - 0.05, a["r_b"] + 0.05, psi - dd, psi + 0.01)
    else:
        psi = a["psi_c"]
        dd = depth_deg or math.degrees(0.03 / a["r_a"])
        sec = C._sector(a["r_a"] - 0.05, a["r_b"] + 0.05, psi - 0.01, psi + dd)
    return prism_y(sec, -C.CHEEK_V0 - 0.01, C.CHEEK_V0 + 0.01)


def arm_normal(P, which):
    a = dict(C.ARM)
    a.update(P.ss.get("arm") or {})
    psi = math.radians((a["psi_l"] if which == "level" else a["psi_c"]) or 0.0)
    # radial line at psi (from +w toward +u): direction (sin, cos); the face normal is the tangent, pointing toward the void
    t = np.array([math.cos(psi), 0.0, -math.sin(psi)])        # +psi direction
    return t if which == "level" else -t


def face_of(P, which, depth):
    if P.fam == "wing":
        return pbw_face(P, depth) if which == "level" else xbar_face(P, depth)
    if P.ss.get("arm") is not None:
        return arm_face(P, which, None if depth <= 0.03 else math.degrees(depth / C.ARM["r_a"]))
    if which == "level":
        return aland_face(P, depth) if P.ss.get("aland") is not None else pbw_face(P, depth)
    return tongue_face(P, depth)


def normal_of(P, which):
    if P.fam == "wing":
        return pbw_normal(P) if which == "level" else xbar_normal(P)
    if P.ss.get("arm") is not None:
        return arm_normal(P, which)
    if which == "level":
        return aland_normal(P) if P.ss.get("aland") is not None else pbw_normal(P)
    return tongue_normal(P)


# E3 body fallbacks: the climb face is the restored corridor floor under the forward tongue (truck frame: the plane
# w_leg = w_b - off + dw of the leg frame at th, r >= r_a, |v| <= floor_v); the FB2 level face is the aft land's radial face psi_t.
def tongue_args(P):
    t = dict(C.TONGUE)
    t.update(P.ss.get("tongue") or {})
    return t


def tongue_face(P, depth):
    t = tongue_args(P)
    top = t["w_b"] - t["off"] + t["dw"]
    reg = box(t["r_a"] - 0.05, t["r_a"] + 12.0, -t["floor_v"] - 0.01, t["floor_v"] + 0.01, top - depth, top + 0.002)
    return C.rot_leg(reg, t["th"])


def tongue_normal(P):
    th = math.radians(tongue_args(P)["th"])
    return np.array([math.sin(th), 0.0, math.cos(th)])        # the leg-frame +w at th (floor faces up toward the tongue)


def aland_args(P):
    a = dict(C.ALAND)
    a.update(P.ss.get("aland") or {})
    return a


def aland_face(P, depth):
    a = aland_args(P)
    if not a.get("wall", True):
        return box(50.0, 50.1, 0.0, 0.1, 50.0, 50.1)
    dd = math.degrees(max(depth, 0.03) / a["r_a"])
    sec = C._sector(a["r_a"] - 0.05, a["r_b"] + 0.05, a["psi_t"] - dd, a["psi_t"] + 0.01)
    return prism_y(sec, -C.CHEEK_V0 - 0.01, C.CHEEK_V0 + 0.01)


def aland_normal(P):
    psi = math.radians(aland_args(P)["psi_t"])
    return np.array([math.cos(psi), 0.0, -math.sin(psi)])


# ------------------------------------------------------------------ contact evaluation
def contact_eval(P, st, which, sign, lo_hi):
    lo, hi = lo_hi
    if hi is None:
        return dict(theta=None, face_id=False, next_clear=None, note="no contact")
    x = P.pose(hi, st) ^ P.truck
    slab = face_of(P, which, 0.03)
    other = vol(x - slab)
    on = vol(x ^ slab)
    face_id = on > EPS_V and other <= max(EPS_V, 0.02 * on)
    deep = face_of(P, which, 0.10)
    x2 = P.pose(hi + sign * 0.5, st) ^ (P.truck - deep)
    nxt = vol(x2)
    return dict(theta=r4(0.5 * (lo + hi)), face_id=bool(face_id), v_on=on, v_other=other, next_other=nxt,
                next_clear=nxt <= EPS_V)


def patch(P, st, which, sign, th_c):
    """Flat area at 0.02 mm penetration and beta, H-nominal."""
    x0 = P.pose(th_c, st) ^ P.truck
    cen = centroid(x0)
    R = math.hypot(cen[0], cen[2])
    dth = sign * math.degrees(0.02 / R)
    x = P.pose(th_c + dth, st) ^ P.truck
    n = normal_of(P, which)
    area = face_area(x, n)
    t = np.array([-cen[2], 0.0, cen[0]]) / R
    beta = math.degrees(math.acos(min(1.0, abs(float(n @ t)))))
    return dict(area=r4(area), beta=r4(beta), R=r4(R), centroid=[r4(c) for c in cen], dtheta=r4(dth))


def run_band(P, which, sts, quiet=False):
    """G-C4-3D (which='climb') / G-T3L-H (which='level') over a state list."""
    fam = P.fam
    if which == "climb":
        sign, cto, end = 1, C.CLIMB[fam] - 3.0, C.CLIMB[fam] + 2.5
        if fam == "body":
            cto = 2.0
    else:
        sign, cto, end = -1, -2.0, C.SWEEP_LO
    rows = []
    for lab, st, _ in sts:
        lo_hi = first_contact(P, st, sign, cto, end, coarse=(2.0 if which == "climb" else 1.0))
        if lo_hi[0] is None:
            e = dict(theta=0.0, face_id=False, next_clear=False, note="contact at 0")
        else:
            e = contact_eval(P, st, which, sign, lo_hi)
        e["state"] = lab
        rows.append(e)
        if not quiet:
            print(f"  {which} {P.label} {lab}: theta {e['theta']} face_id {e['face_id']} next+0.5 clear {e.get('next_clear')}"
                  f" (on {e.get('v_on', 0):.2e} other {e.get('v_other', 0):.2e} next {e.get('next_other', 0):.2e})")
    return rows


# ------------------------------------------------------------------ gates
def report(name, ok, line, control=False, store=None):
    if control:
        print(f"CONTROL {name}: {line} -> {'FAIL -> NEGATIVE CONTROL OK' if not ok else 'PASS -> NEGATIVE CONTROL BROKEN'}")
        if ok:
            CTRL_BAD.append(name)
    else:
        print(f"{name} {'PASS' if ok else 'FAIL'}: {line}")
        if not ok:
            FAILS.append(name)
    if store is not None:
        RES[name] = dict(store, passed=bool(ok))
    return ok


def g_leaf(fam, P, P0):
    if fam != "wing":
        print("G-LEAF body: no door leaf (wing only) -> n/a")
        return
    lf0 = C.leaf_floor(P0.truck, fam)
    lf1 = C.leaf_floor(P.truck, fam)
    same_box = (P.li["door_w0"] == P0.li["door_w0"]) and (P.li["z_sh"] == P0.li["z_sh"])
    ok = abs(lf1 - 3.58) <= 0.005 and abs(lf0 - 3.58) <= 0.005 and same_box
    report("G-LEAF wing", ok, f"leaf_floor stops {r4(lf1)} no-stop {r4(lf0)} (3.58 +- 0.005); leaf box 0..{r4(C.LEAF_U)} x "
           f"{P.li['door_w0']}..{r4(P.li['z_sh'] - 0.4 * C.K)} identical {same_box}", store=dict(lf=lf1, lf0=lf0))
    blk = lead_prism("xbar", -1.55, 1.55)
    lfc = C.leaf_floor(union([P0.truck, blk]), fam)
    report("G-LEAF ctl full-width XBAR (lead polys 'xbar')", abs(lfc - 3.58) <= 0.005,
           f"leaf_floor {r4(lfc)} (lead 5.3701)", control=True, store=dict(lf=lfc))


def outside_env(fam, m):
    return vol(m - C.envelope(fam))


def g_hida(fam, P):
    bt = C.beam_top(fam)
    rows, ok = {}, True
    for k in ("level", "climb", "stub", "floor"):
        m = P.sp.get(k)
        if m is None or m.is_empty():
            continue
        out = outside_env(fam, m)
        top = m.bounding_box()[5]
        rows[k] = dict(vol=r4(m.volume()), outside=out, top=r4(top))
        ok &= out <= 0.001 and top <= bt + 1e-4
    report(f"G-HID-a {fam}", ok, f"beam top {r4(bt)}; " + "; ".join(
        f"{k} vol {v['vol']} outside {v['outside']:.2e} top {v['top']}" for k, v in rows.items()), store=rows)
    if fam == "wing":
        a = xbar_args(P)
        raw = C.xbar_solid(fam, clip=False, **{k: a[k] for k in ("u_f",)})
        lift = (C.AH + C.AR - C.h_p(fam)) + 0.30 - raw.bounding_box()[5]
        m = raw.translate((0, 0, lift))
        out, top = outside_env(fam, m), m.bounding_box()[5]
        report("G-HID-a ctl crossbar +0.30 above the axle top (unclipped)", out <= 0.001 and top <= bt + 1e-4,
               f"outside {r4(out)} mm3 top {r4(top)} (beam top {r4(bt)})", control=True)
    else:
        # FINAL-G G3: G-HID-a floor value 3.0626 +- 0.005 mm3 (floor_v 1.56), 0 outside, top -0.1712
        fv = rows.get("floor", {}).get("vol")
        okf = fv is not None and abs(fv - 3.0626) <= 0.005
        report("G-HID-a body floor volume (FINAL-G G3)", okf, f"floor {fv} mm3 (3.0626 +- 0.005)")
        ss = dict(P.ss)
        ss["tongue"] = dict(ss.get("tongue") or {}, floor_v=1.50)
        sp = C.truck31(fam, stopset=ss)[1]["stop_parts"]
        f2 = sp.get("floor")
        v2 = None if f2 is None else r4(f2.volume())
        report("G-HID-a ctl body floor_v 1.50", v2 is not None and abs(v2 - 3.0626) <= 0.005, f"floor {v2} mm3 (3.0626 +- 0.005)",
               control=True)
        print("  (body hidden-ness of removals is G-HID-b)")


def asm_search(P, thetas, s_list, leg=None, final_dw=None, clear=ASM_CLEAR, step=0.05, stop_first=True, verbose=True):
    fam = P.fam
    L = P.leg if leg is None else leg
    dwf = DW_FINAL[fam] if final_dw is None else final_dw
    bb = L.bounding_box()
    h0 = C.beam_top(fam) + 2.0 - (bb[2] + dwf)
    tr = P.truck

    def ok(th, du, h):
        p = C.rot_leg(L.translate((du, 0.0, dwf + h)), th)
        return p.min_gap(tr, clear + 0.01) >= clear - 1e-9

    paths = []
    for th in thetas:
        if not ok(th, 0.0, 0.0):
            g = C.rot_leg(L.translate((0, 0, dwf)), th).min_gap(tr, 1.0)
            if verbose:
                print(f"  G-ASM {P.label} theta_a {th}: final pose clearance {r4(g)} < {clear} -> no path")
            continue
        found = None
        for s in sorted(s_list, key=lambda x: (abs(x), -x)):
            n_sl = int(round(abs(s) / step))
            slide = [s * (1 - i / n_sl) for i in range(n_sl)] if n_sl else []
            if not all(ok(th, du, 0.0) for du in slide):
                continue
            n_dr = int(math.ceil(h0 / step))
            bad = None
            for i in range(1, n_dr + 1):
                if not ok(th, s, min(h0, i * step)):
                    bad = i * step
                    break
            if bad is None:
                found = s
                break
        if verbose:
            print(f"  G-ASM {P.label} theta_a {th}: " + (f"PATH s {found:+.2f} (drop {h0:.2f} along the leg axis, slide "
                  f"{-found:+.2f})" if found is not None else "no path"))
        if found is not None:
            paths.append((th, found))
            if stop_first:
                break
    return paths


def pin_check(P):
    st = (0.0, 0.0, DW_FINAL[P.fam])
    pin = G._cyl_y(C.PIN_D / 2, 0, 0, -3.0, 3.0, 64)
    leg = P.pose(0.0, st)
    g = leg.min_gap(pin, 0.5)
    hole = C.CHEEK_HOLE_D / 2 - C.PIN_D / 2
    return g, hole


def g_asm(fam, P, name=None):
    th_list = [0.0, 25.0, C.CLIMB[fam]]
    s_list = [round(-0.45 + 0.05 * i, 2) for i in range(19)]
    paths = asm_search(P, th_list, s_list, stop_first=False)
    pg, hole = pin_check(P)
    # FINAL-F F3(c): the body needs a path at theta_a 0 with |s| <= 0.45 (the s list spans -0.45..+0.45)
    th0 = [p for p in paths if p[0] == 0.0] if fam == "body" else paths
    ok = bool(th0) and pg >= 0.05 - 1e-9
    report(name or f"G-ASM {fam}", ok, f"paths {paths}" + ("; theta_a 0 path required" if fam == "body" else "") +
           f"; bore-to-pin {r4(pg)} (>= 0.05); cheek hole radial {r4(hole)} (designed retention fit, deviation)",
           store=dict(paths=paths, bore_pin=pg))
    return paths


def ctl_asm(name, P, fam):
    th_list = [0.0, 25.0, C.CLIMB[fam]]
    s_list = [round(-0.45 + 0.05 * i, 2) for i in range(19)]
    paths = asm_search(P, th_list, s_list, verbose=False)
    report(f"G-ASM ctl {name}", bool(paths), f"paths {paths}", control=True)


def run_c4(P, sts, label):
    if not states_complete(sts):
        print(f"  G-C4-3D {label}: REFUSED - states incomplete (dv -0.16/0/+0.16 required per (c, du))")
        return None
    rows = run_band(P, "climb", sts, quiet=True)
    th = [r["theta"] for r in rows if r["theta"] is not None]
    lo, hi = BAND[P.fam]
    nom = run_band(P, "climb", [("nominal", h_nominal(P.fam), None)], quiet=True)[0]
    allin = len(th) == len(rows) and all(lo <= t <= hi for t in th)
    fid = all(r["face_id"] for r in rows) and nom["face_id"]
    nxt = all(r.get("next_clear") for r in rows) and nom.get("next_clear")
    nom_ok = nom["theta"] is not None and abs(nom["theta"] - C.CLIMB[P.fam]) <= NOM_TOL
    bad = [f"{r['state']} {r['theta']} fid {r['face_id']} next {r.get('next_clear')}" for r in rows
           if not (r["theta"] is not None and lo <= r["theta"] <= hi and r["face_id"] and r.get("next_clear"))]
    out = dict(band=(min(th) if th else None, max(th) if th else None), nominal=nom["theta"], face_id=fid, next_clear=nxt,
               rows=rows, n=len(rows), worst=bad[:6], ok=bool(allin and fid and nxt and nom_ok))
    return out


def g_c4(fam, P):
    sts = h_states(fam)
    r = run_c4(P, sts, "design")
    lo, hi = BAND[fam]
    report(f"G-C4-3D {fam}", r["ok"], f"{r['n']} H x dv states band ({r4(r['band'][0])}, {r4(r['band'][1])}) in [{lo}, {hi}]; "
           f"nominal {r['nominal']} (target {C.CLIMB[fam]:.2f} +- {NOM_TOL}); face-ID all {r['face_id']}; +0.5 clear all "
           f"{r['next_clear']}; off-states {r['worst'] or 'none'}", store=r)
    return r


def ctl_c4(name, P, sts=None):
    sts = h_states(P.fam) if sts is None else sts
    r = run_c4(P, sts, name)
    if r is None:
        print(f"CONTROL G-C4-3D ctl {name}: runner refused (states incomplete) -> FAIL -> NEGATIVE CONTROL OK")
        return
    lo, hi = BAND[P.fam]
    report(f"G-C4-3D ctl {name}", r["ok"], f"band ({r4(r['band'][0])}, {r4(r['band'][1])}) [{lo}, {hi}] nominal {r['nominal']} "
           f"face-ID {r['face_id']} +0.5 clear {r['next_clear']}; off {r['worst'][:3]}", control=True)


def run_t3l(P, quiet=True):
    fam = P.fam
    lvl = P.sp.get("level")
    rows_t = []
    if lvl is None or lvl.is_empty():
        tmin = None
    else:
        for lab, st, _ in t_states(fam):
            d = P.pose(0.0, st).min_gap(lvl, 1.0)
            if hit(P.pose(0.0, st), P.truck):
                d = -1.0
            rows_t.append((lab, d))
        tmin = min(d for _, d in rows_t)
    worst_t = min(rows_t, key=lambda x: x[1]) if rows_t else None
    rows_h = run_band(P, "level", h_states(fam), quiet=quiet)
    th = [r["theta"] for r in rows_h if r["theta"] is not None]
    hlo, hhi = T3L_H
    h_ok = len(th) == len(rows_h) and all(hlo <= t <= hhi for t in th) and all(r["face_id"] and r.get("next_clear")
                                                                            for r in rows_h)
    nom = run_band(P, "level", [("H-nominal", h_nominal(fam), None)], quiet=True)[0]
    pt = patch(P, h_nominal(fam), "level", -1, nom["theta"] - 0.005) if (nom["theta"] is not None and nom["face_id"]) else \
        dict(area=0.0, beta=None)
    t_ok = tmin is not None and tmin >= T3L_T_MIN
    a_ok = pt["area"] is not None and pt["area"] >= AREA_MIN
    b_ok = pt["beta"] is not None and pt["beta"] <= BETA_MAX
    prot = (lvl.bounding_box()[5] - C.beam_top(fam)) if (lvl is not None and not lvl.is_empty()) else 0.0
    hid_ok = prot <= 1e-4 and (lvl is None or lvl.is_empty() or outside_env(fam, lvl) <= 0.001)
    bad = [f"{r['state']} {r['theta']} fid {r['face_id']} next {r.get('next_clear')}" for r in rows_h
           if not (r["theta"] is not None and hlo <= r["theta"] <= hhi and r["face_id"] and r.get("next_clear"))]
    return dict(t_min=tmin, t_worst=worst_t, theta_H=(min(th) if th else None, max(th) if th else None), nominal=nom["theta"],
                patch=pt, protrusion=prot, ok=bool(t_ok and h_ok and a_ok and b_ok and hid_ok),
                parts=dict(T=t_ok, H=h_ok, area=a_ok, beta=b_ok, hidden=hid_ok), off=bad[:6], n_t=len(rows_t), n_h=len(rows_h))


def line_t3l(r):
    return (f"T min {r4(r['t_min'])} (>= {T3L_T_MIN}; worst {r['t_worst'][0] if r['t_worst'] else None}) over {r['n_t']} T x dv; "
            f"theta_H ({r4(r['theta_H'][0])}, {r4(r['theta_H'][1])}) in {list(T3L_H)} over {r['n_h']} H x dv; nominal "
            f"{r['nominal']}; area {r['patch']['area']} mm2 (>= {AREA_MIN}) beta {r['patch']['beta']} (<= {BETA_MAX}); "
            f"protrusion {r4(r['protrusion'])}; parts {r['parts']}; off {r['off'] or 'none'}")


def g_t3l(fam, P):
    r = run_t3l(P, quiet=False)
    report(f"G-T3L {fam}", r["ok"], line_t3l(r), store=r)
    return r


def ctl_t3l(name, P):
    r = run_t3l(P)
    report(f"G-T3L ctl {name}", r["ok"], line_t3l(r), control=True)


def lever_of(m, fam):
    m_g, cg = C.mass_props(m)
    lv = C.lever(m_g, cg, ranges=TUBE[fam])
    return min(lv["L"].values()), lv


def g_t1(fam, P, P0):
    L1, lv1 = lever_of(P.truck, fam)
    L0, lv0 = lever_of(P0.truck, fam)
    ok = L1 >= L_MIN and L1 >= L_F1
    report(f"G-T1m {fam} (CAD)", ok, f"L {lv1['L']} min {r4(L1)} (>= {L_MIN}); no-stop {lv0['L']} min {r4(L0)}; dL {r4(L1 - L0)}",
           store=dict(L=L1, L0=L0, dL=L1 - L0, lever=lv1))
    if fam == "wing":
        blk = lead_prism("pfr_2.60", -1.55, 1.55) - P0.truck
        Lc, lvc = lever_of(union([P0.truck, blk]), fam)
        report("G-T1m ctl full-corridor PFR block", Lc >= L_MIN, f"added {r4(blk.volume())} mm3 L {lvc['L']} min {r4(Lc)} "
               f"(lead 1.3857)", control=True)


def overhang_zone(m, zone, nmin=-0.707):
    x = m ^ zone
    if x.is_empty():
        return 0.0
    v, f = G.mesh_arrays(x)
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    cr = np.cross(b - a, c - a)
    ar = 0.5 * np.linalg.norm(cr, axis=1)
    nz = cr[:, 2] / np.maximum(2 * ar, 1e-15)
    cz = (a[:, 2] + b[:, 2] + c[:, 2]) / 3
    zb = zone.bounding_box()
    inner = (cz > zb[2] + 1e-3)                    # exclude the zone's own cut floor
    return float(ar[(nz < nmin) & inner].sum())


def body_print_zones(P):
    zs = []
    for k in ("level", "floor"):
        m = P.sp.get(k)
        if m is not None and not m.is_empty():
            b = m.bounding_box()
            zs.append((k, box(b[0] - 0.30, b[3] + 0.30, b[1] - 0.30, b[4] + 0.30, b[2] - 0.30, b[5] + 0.30)))
    return zs


def print_body(P, P0, quiet=False, dz=0.05):
    """FINAL-F F3(g) CAD part ('floor and PBW: no unanchored first-layer road'), in the upright print orientation (w up):
    (i) the truck is ONE connected body (README rule: every printed object one connected body);
    (ii) layer anchoring: slices every dz through each stop's zone; in each layer, the material ADDED against the base twin that has
    no material under it (the previous layer) must lie in a layer island that also holds supported material (a bridge or overhang
    anchored in its own layer). An island with unsupported added area and 0 supported area is an unanchored first-layer road.
    Added downward area (n_w < -0.707) vs the base twin is reported as INFO. The deposited road check is in the P5 slice gates."""
    comps = P.truck.decompose()
    n_c = len(comps)
    small = sorted(((round(c.volume(), 4), [round(x, 3) for x in c.bounding_box()]) for c in comps), key=lambda x: x[0])[:-1]
    bad, rows = [], []
    for k, z in body_print_zones(P):
        zb = z.bounding_box()
        w = zb[2] + dz
        while w < zb[5]:
            A = (P.truck ^ z).slice(w)
            add = A - (P0.truck ^ z).slice(w)
            if add.area() > 1e-6:
                Ab = P.truck.slice(w - dz)
                uns = add - Ab
                for isl in A.decompose():
                    ua = (isl ^ uns).area()
                    if ua > 1e-4:
                        sa = (isl ^ Ab).area()
                        rows.append((k, round(w, 3), round(ua, 4), round(sa, 4)))
                        if sa <= 1e-4:
                            bad.append((k, round(w, 3), round(ua, 4), [round(x, 2) for x in isl.bounds()]))
            w += dz
    zs = body_print_zones(P)
    a1 = sum(overhang_zone(P.truck, z) for _, z in zs)
    a0 = sum(overhang_zone(P0.truck, z) for _, z in zs)
    # FINAL-G G3/G4: connectivity (== 1 body) is the hard CAD clause; a first-layer island in the FLOOR zone is the front-axle /
    # floor layer, judged on the deposited P5 roads (Z10-AX), so it is reported here as INFO ('deferred'); PBW-zone islands gate.
    deferred = [b for b in bad if b[0] == "floor"]
    bad = [b for b in bad if b[0] != "floor"]
    ok = n_c == 1 and not bad
    if not quiet:
        print(f"  INFO floor-zone first-layer islands deferred to Z10-AX (FINAL-G G4): {deferred[:4]}")
        print(f"  components {n_c} (other bodies {small}); layers with unsupported added area (stop, w, unsupported mm2, "
              f"supported in island mm2): {rows[:12]}{' ...' if len(rows) > 12 else ''}; unanchored islands {bad[:6]}; INFO added "
              f"downward area {r4(a1 - a0)} mm2")
    return ok, dict(components=n_c, others=small, unanchored=bad, deferred_z10ax=deferred, rows=rows, added_down=a1 - a0)


def g_print(fam, P, P0):
    if fam != "wing":
        ok, r = print_body(P, P0)
        report(f"print CAD {fam} PBW + floor", ok, f"components {r['components']} (== 1); unanchored first-layer islands "
               f"{len(r['unanchored'])} (== 0) {r['unanchored'][:3]}; deposited first-layer road check: P5 slice", store=r)
        ok0, r0 = print_body(P0, P0, quiet=True)
        print(f"  INFO base twin: components {r0['components']}")
        return
    zone = box(2.2, 6.0, 0.10, 1.60, -0.10, 2.6)
    zs = box(2.2, 6.0, -1.60, -0.80, -0.10, 2.6)
    a1 = overhang_zone(P.truck, zone) + overhang_zone(P.truck, zs)
    a0 = overhang_zone(P0.truck, zone) + overhang_zone(P0.truck, zs)
    cb = P.sp.get("climb")
    rail = cb ^ box(-20, 20, 1.50, 1.551, -20, 20) if cb is not None else None
    anchor = 0.0
    if rail is not None and not rail.is_empty():
        bb = rail.bounding_box()
        anchor = bb[3] - bb[0]
    ok = (a1 - a0) <= 0.01 and anchor >= 0.80
    report(f"print CAD {fam} crossbar", ok, f"added overhang (n_w < -0.707) {r4(a1 - a0)} mm2 (<= 0.01; stops {r4(a1)} vs no-stop "
           f"{r4(a0)}); rail anchor u' {r4(anchor)} (>= 0.80)", store=dict(added=a1 - a0, anchor=anchor))
    tc, ti = C.truck31(fam, stopset={"pbw": {}, "xbar": {"slope": 0.0}, "stub": {"slope": 0.0}})
    ac = overhang_zone(tc, zone) + overhang_zone(tc, zs)
    report("print ctl flat-bottom crossbar", (ac - a0) <= 0.01, f"added overhang {r4(ac - a0)} mm2", control=True)


# ------------------------------------------------------------------ controls per family
def ctl_r5(fam, P0):
    """G-T3L control (a): the FINAL-C R5 vertical-acting heel at r 3.4 aft, contact -3.0 deg at the centred pin."""
    global face_of
    # (a) R5: vertical-acting heel at r 3.4 aft, contact -3.0 deg at the centred pin
    dwc = DW_FINAL[fam]
    wh = -0.55
    heel = box(-3.70, -3.10, -C.LUG_W / 2, C.LUG_W / 2, wh, wh + 0.60)
    t = math.radians(-3.0)
    w_t = -math.sin(t) * (-3.70) + math.cos(t) * (wh + dwc)
    land = box(-3.95, -2.85, -C.CHEEK_V0, C.CHEEK_V0, w_t - 1.0, w_t)
    from shapely.geometry import Polygon as _P
    pk = box(-3.70 - C.VOID_G, -3.10 + C.VOID_G, -C.CHEEK_V0, C.CHEEK_V0, wh - C.VOID_G, wh + 0.60 + C.VOID_G)
    pocket = union([C.sweep(pk, -3.0, C.CLIMB[fam] + C.VIRTUAL, dw=dd) for dd in C.DW[fam]])
    ta = union([P0.truck - pocket, land])
    la = union([P0.leg_full, heel])
    ssa = {"r5": {}}
    Pa = Pair(fam, ssa, truck=ta, sp={"level": land}, leg=la, label="ctlTa")
    Pa.ss = {"pbw": None}
    _fo = face_of

    def fo_r5(PP, which, depth):
        if PP.label == "ctlTa":
            return box(-4.0, -2.8, -C.CHEEK_V0 - .01, C.CHEEK_V0 + .01, w_t - depth, w_t + 0.002)
        return _fo(PP, which, depth)
    face_of = fo_r5
    try:
        ctl_t3l("(a) R5 vertical heel r 3.4, -3.0 at the centred pin", Pa)
    finally:
        face_of = _fo


def wing_controls(stage, P, P0):
    fam = "wing"
    if stage == "asm":
        # (1) scan2 wing in-beam heel (psi -96, r 4.0-4.6): leg heel + its swept pocket, no-stop truck
        poly, _ = S.heel_bar(fam, -96.0, 4.6)
        pg = np.asarray(poly.exterior.coords)[:-1]
        heel = prism_y(C._poly(pg), -C.LUG_W / 2, C.LUG_W / 2) - G._cyl_y(4.0, 0, 0, -2, 2, 96)
        from shapely.geometry import Polygon as _P
        pk = prism_y(C._poly(np.asarray(_P(pg).buffer(C.VOID_G, 8).exterior.coords)[:-1]), -C.CHEEK_V0, C.CHEEK_V0)
        pocket = union([C.sweep(pk, C.SWEEP_LO, C.CLIMB[fam] + C.VIRTUAL, dw=d) for d in C.DW[fam]])
        t1 = P0.truck - pocket
        leg1 = union([P0.leg_full, heel])
        # the full-range pocket (level contact .. climb + virtual) breaks through the brake top (02:28 scan2 finding: the heel
        # leaves the envelope at the 53 deg air pose), so the ruled control is "no HIDDEN assemblable in-beam heel":
        # PASS would need a path AND an intact roof (pocket top <= beam top - 0.001). Variant (1a) = full pocket (open roof),
        # variant (1b) = the in-beam pocket closed 0.40 under the beam top.
        bt = C.beam_top(fam)
        s_all = [round(-0.45 + 0.05 * i, 2) for i in range(19)]
        pk_top = (pocket ^ C.envelope(fam)).bounding_box()[5]
        roof_cut = vol(pocket ^ C.envelope(fam) ^ C.box(-20, 20, -5, 5, bt - 0.30, bt + 1.0))
        pa = asm_search(Pair(fam, {}, truck=t1, leg=leg1, label="ctl1a"), [0.0, 25.0, C.CLIMB[fam]], s_all, verbose=False)
        ok = bool(pa) and pk_top <= bt - 0.001
        report("G-ASM ctl (1a) scan2 wing in-beam heel psi -96 r 4.0-4.6, full-range pocket", ok,
               f"paths {pa}; pocket top {r4(pk_top)} vs beam top {r4(bt)}, roof cut (top 0.30) {r4(roof_cut)} mm3 -> roof "
               f"{'intact' if pk_top <= bt - 0.001 else 'OPEN (visible notch)'}", control=True)
        pocket_b = pocket ^ C.box(-20, 20, -5, 5, -20, bt - 0.40)
        t1b = P0.truck - pocket_b
        pb = asm_search(Pair(fam, {}, truck=t1b, leg=leg1, label="ctl1b"), [0.0, 25.0, C.CLIMB[fam]], s_all, verbose=False)
        report("G-ASM ctl (1b) scan2 wing in-beam heel psi -96 r 4.0-4.6, pocket closed 0.40 under the beam top", bool(pb),
               f"paths {pb}", control=True)
        # (2) PBW with s 0 and theta_a 0 only
        paths = asm_search(P, [0.0], [0.0], verbose=False)
        report("G-ASM ctl (2) PBW s 0, theta_a 0 only", bool(paths), f"paths {paths}", control=True)
        # (3) the void's eye band narrowed 0.40 forward, "forward" = the drop-frame +u of each theta_a (theta_a 0: truck +u).
        #     The truck-frame narrowing is printed as INFO (at theta_a 25 the tilt turns the eye's forward clearance).
        tc, ti = C.truck31(fam, stopset=P.ss, eye_fwd_trim=0.40)
        pi = asm_search(Pair(fam, P.ss, truck=tc, sp=ti["stop_parts"], leg=P.leg_full, label="ctl3i"),
                        [0.0, 25.0, C.CLIMB[fam]], s_all, verbose=False, stop_first=False)
        print(f"  INFO G-ASM (3) truck-frame narrowing 0.40: paths {pi}")
        v = C.slot_void(fam, C.SWEEP_LO, C.CLIMB[fam] + C.VIRTUAL)
        env = C.envelope(fam)
        p3 = []
        for th in (0.0, 25.0, C.CLIMB[fam]):
            a = math.radians(th)
            o = np.array(C.rot_pt(0.0, 0.0, th)); e = np.array(C.rot_pt(1.0, 0.0, th))
            du = e - o
            fill = (v - v.translate((-0.40 * du[0], 0.0, -0.40 * du[1]))) ^ env
            t3 = union([P.truck, fill])
            p3 += asm_search(Pair(fam, P.ss, truck=t3, sp=P.sp, leg=P.leg_full, label=f"ctl3_{th:g}"), [th], s_all,
                             verbose=False)
            print(f"  ctl (3) theta_a {th:g}: drop-frame u ({du[0]:.4f}, {du[1]:.4f}); paths so far {p3}")
        report("G-ASM ctl (3) eye band narrowed 0.40 forward (drop frame)", bool(p3), f"paths {p3}", control=True)
        # (5) crossbar extended to v >= -0.50 (design leg, leaf 3.58)
        ss5 = dict(P.ss, xbar={"v0": -0.50})
        t5, ti5 = C.truck31(fam, stopset=ss5)
        lf5 = C.leaf_floor(t5, fam)
        P5 = Pair(fam, ss5, truck=t5, sp=ti5["stop_parts"], leg=P.leg_full, label="ctl5")
        paths = asm_search(P5, [0.0, 25.0, C.CLIMB[fam]], [round(-0.45 + 0.05 * i, 2) for i in range(19)], verbose=False)
        ok = bool(paths) and abs(lf5 - 3.58) <= 0.005
        report("G-ASM ctl (5) crossbar to v >= -0.50", ok, f"paths with the 3.58 leaf {paths}; leaf_floor {r4(lf5)}",
               control=True)
    if stage == "c4":
        # (1) conformal-cut wing face (H-nominal sweep to 53.0), same slit band
        a = xbar_args(P)
        blk = C.xbar_solid(fam, u_f=a["u_f"], face_off=-0.40)
        lo_r = C.OLEO_MAIN[0] / 2
        ole = G.cyl_z(lo_r, 0, 0, C.Z_OS, C.Z_TRANS, 96)
        cut = C.sweep(ole, 30.0, C.CLIMB[fam], step=0.5, dw=C.DW_HANG[fam])
        conf = blk - cut
        tc = union([P0.truck, conf, P.sp["level"]])
        sp = dict(P.sp, climb=conf)
        ctl_c4("(1) conformal-cut face (02:53)", Pair(fam, P.ss, truck=tc, sp=sp, leg=P.leg_full, label="ctlC1"))
        # (2) face 0.10 toward the oleo (lead: low side ~52.0 - 1.2) and 0.10 away
        for off, nm in ((-0.10, "(2) face 0.10 toward the oleo"), (0.10, "(2b) face 0.10 away from the oleo")):
            ss = dict(P.ss, xbar=dict(P.ss.get("xbar") or {}, face_off=off))
            t2, ti2 = C.truck31(fam, stopset=ss)
            ctl_c4(nm, Pair(fam, ss, truck=t2, sp=ti2["stop_parts"], leg=P.leg_full, label="ctlC2"))
        # (4) slit edge 0.0 with the dv states removed -> refuse
        ss = dict(P.ss, xbar=dict(P.ss.get("xbar") or {}, v0=0.0))
        t4, ti4 = C.truck31(fam, stopset=ss)
        ctl_c4("(4) slit 0.0, dv states removed", Pair(fam, ss, truck=t4, sp=ti4["stop_parts"], leg=P.leg_full, label="ctlC4"),
               sts=h_states(fam, dvs=(0.0,)))
    if stage == "t3l":
        d = C.PBW[fam]
        ctl_r5(fam, P0)
        for nm, kw in (("(b) wall solved with T du 0 (u_b +0.155)", dict(u_b=d["u_b"] + 0.155)),
                       ("(c) wall 0.06 forward", dict(u_b=d["u_b"] + 0.06)),
                       ("(e) tau 0", dict(tau=0.0)),
                       ("(f) wall top +0.10", dict(top=0.10))):
            ss = dict(P.ss, pbw=dict(P.ss.get("pbw") or {}, **kw))
            tc, tic = C.truck31(fam, stopset=ss)
            ctl_t3l(nm, Pair(fam, ss, truck=tc, sp=tic["stop_parts"], leg=P.leg_full, label="ctlT"))
        ss = dict(P.ss, pbw=None)
        tc, tic = C.truck31(fam, stopset=ss)
        ctl_t3l("(d) wall deleted", Pair(fam, ss, truck=tc, sp=tic["stop_parts"], leg=P.leg_full, label="ctlTd"))


# ------------------------------------------------------------------ main
class _Tee:
    def __init__(self, *fs):
        self.fs = fs

    def write(self, x):
        for f in self.fs:
            f.write(x)
            f.flush()

    def flush(self):
        for f in self.fs:
            f.flush()


def _js(o):
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, (tuple, set)):
        return list(o)
    return str(o)


def main():
    out, fam = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    stages = [a for a in sys.argv[3:] if a in ("leaf", "hida", "asm", "c4", "t3l", "t1", "print")] or \
        ["leaf", "hida", "asm", "c4", "t3l", "t1", "print"]
    ss = C.default_stopset(fam)
    if "--ss" in sys.argv:
        ov = json.loads(sys.argv[sys.argv.index("--ss") + 1])
        for k, v in ov.items():
            ss[k] = v
    tag = f"c31gstop_{fam}_" + "_".join(stages)
    sys.stdout = _Tee(sys.__stdout__, open(os.path.join(out, tag + ".log"), "w"))
    t0 = time.time()
    print(f"== c31gstop {fam} stages {stages} stopset {json.dumps(ss)} (C31_K {C.K})")
    P = Pair(fam, ss)
    P0 = Pair(fam, {}, label="no-stop")
    print(f"  truck vol stops {r4(P.truck.volume())} no-stop {r4(P0.truck.volume())}; leg leaf {P.li.get('leaf_floor')}")
    for st in stages:
        t1 = time.time()
        print(f"-- stage {st}")
        if st == "leaf":
            g_leaf(fam, P, P0)
        elif st == "hida":
            g_hida(fam, P)
        elif st == "asm":
            if fam == "body":                                   # FINAL-F F3(c): prove the BASE twin first, then FB1
                g_asm(fam, P0, name="G-ASM body base twin (no-stop + base_channel)")
            g_asm(fam, P, name=None if fam == "wing" else "G-ASM body FB1")
        elif st == "c4":
            g_c4(fam, P)
        elif st == "t3l":
            g_t3l(fam, P)
        elif st == "t1":
            g_t1(fam, P, P0)
        elif st == "print":
            g_print(fam, P, P0)
        if fam == "wing":
            wing_controls(st, P, P0)
        else:
            body_controls(st, P, P0)
        print(f"   ({time.time() - t1:.0f} s)")
    RES["fails"], RES["controls_broken"] = FAILS, CTRL_BAD
    with open(os.path.join(out, tag + ".json"), "w") as fh:
        json.dump(RES, fh, indent=1, default=_js)
    print(f"SUMMARY c31gstop {fam} {stages}: gate fails {FAILS or 'none'}; broken controls {CTRL_BAD or 'none'} "
          f"({time.time() - t0:.0f} s)")
    return 1 if (FAILS or CTRL_BAD) else 0


def body_fb_controls(stage, P, P0):
    """E3 body fallbacks (1: PBW + tongue; 2: aft land + tongue; both with the fork drop channel). Mappings of the E4 controls
    (logged interpretations): G-ASM (4) 'arm with no insertion slot' -> no fork channel; G-C4-3D (3) 'climb wall cut away by the
    slot' -> the restored floor deleted; (2) face moved 0.10 -> floor raised / lowered 0.10; G-T3L: R5, and per level stop the
    D5 set ((b) zero-play solve, (c) 0.06 toward, (d) deleted, (e) tau 0 / edge, (f) top +0.10 / run-out)."""
    fam = "body"
    s_all = [round(-0.45 + 0.05 * i, 2) for i in range(19)]
    th_all = [0.0, 25.0, C.CLIMB[fam]]

    def fpair(label, _tk=None, **over):
        ss = dict(P.ss)
        for k, v in over.items():
            ss[k] = v
        t, ti = C.truck31(fam, stopset=ss, **(_tk or {}))
        return Pair(fam, ss, truck=t, sp=ti["stop_parts"], leg=P.leg_full, label=label)
    if stage == "asm":
        p = asm_search(fpair("ctlA4", _tk=dict(base_ch=False)), th_all, s_all, verbose=False)
        report("G-ASM ctl (4-fb) FB1 with no channel (base_ch False)", bool(p), f"paths {p}", control=True)
        Pb = Pair(fam, {}, truck_kw=dict(base_ch=False), label="ctlA5")
        p = asm_search(Pb, th_all, s_all, verbose=False)
        report("G-ASM ctl (5-base) the un-channelled no-stop truck", bool(p), f"paths {p}", control=True)
    if stage == "c4":
        tg = dict(P.ss.get("tongue") or {})
        ctl_c4("(3-fb) restored floor deleted (tongue only)", fpair("ctlC3", tongue=dict(tg, floor=False)))
        ctl_c4("(2-fb) floor raised 0.10", fpair("ctlC2", tongue=dict(tg, off=tg.get("off", 0.0) - 0.10)))
        ctl_c4("(2b-fb) floor lowered 0.10", fpair("ctlC2b", tongue=dict(tg, off=tg.get("off", 0.0) + 0.10)))
        ctl_c4("(4) dv states removed", P, sts=h_states(fam, dvs=(0.0,)))
    if stage == "t3l":
        ctl_r5(fam, P0)
        d = C.PBW[fam]                                          # FB2 / aft land retired (FINAL-F F2(4))
        for nm, kw in (("(b) wall solved with T du 0 (u_b +0.155)", dict(u_b=d["u_b"] + 0.155)),
                       ("(c) wall 0.06 forward", dict(u_b=d["u_b"] + 0.06)),
                       ("(e) tau 0", dict(tau=0.0)),
                       ("(f) wall top +0.10", dict(top=0.10))):
            ctl_t3l(nm, fpair("ctlT", pbw=dict(P.ss.get("pbw") or {}, **kw)))
        # FINAL-F F2(4): (c') displacement max(0.06, T_design - 0.17) = 0.08 -> must FAIL with T <= 0.185
        Pc = fpair("ctlTc2", pbw=dict(P.ss.get("pbw") or {}, u_b=d["u_b"] + 0.08))
        r = run_t3l(Pc)
        sized = r["t_min"] is not None and r["t_min"] <= 0.185
        report("G-T3L ctl (c') wall 0.08 forward (sized: T <= 0.185)", r["ok"] or not sized,
               line_t3l(r) + f"; T {r4(r['t_min'])} {'<=' if sized else '>'} 0.185", control=True)
        ctl_t3l("(d) wall deleted", fpair("ctlTd", pbw=None))
    if stage == "print":
        # FINAL-G G3 control: floor_v 1.50 (0.05 gap to the front-axle stubs) -> 2 bodies -> FAIL (replaces 'floor floated 0.20',
        # which no longer discriminates at 1.56)
        tg = dict(P.ss.get("tongue") or {})
        Pf = fpair("ctlP", tongue=dict(tg, floor_v=1.50))
        ok, r = print_body(Pf, P0, quiet=True)
        report("print ctl body floor_v 1.50 (0.05 gap to the stubs)", ok, f"components {r['components']} (== 1) others "
               f"{r['others'][:2]}; unanchored PBW islands {len(r['unanchored'])}", control=True)
        # FINAL-G G3: re-run 'PBW dropped 0.20' on the 1.56 mesh; it must fail on its own, else 'PBW u_b -0.20 off its wall' (gap)
        Pl = fpair("ctlP2")
        lv = Pl.sp.get("level")
        if lv is not None:
            Pl.truck = union([Pl.truck - lv, lv.translate((0.0, 0.0, -0.20))])
            Pl.sp = dict(Pl.sp, level=lv.translate((0.0, 0.0, -0.20)))
        ok, r = print_body(Pl, P0, quiet=True)
        if ok:
            print(f"  INFO 'PBW dropped 0.20' reads components {r['components']}, PBW islands {len(r['unanchored'])} -> PASS on the "
                  f"1.56 mesh: replaced per FINAL-G G3 by 'PBW u_b -0.20 off its wall'")
            # The PBW is bonded on THREE faces (aft fork-end wall u -2.20, both cheeks |v| 0.80, beam top below), so a rigid u shift
            # (literal 'u_b -0.20') stays one body (INFO below). The gap the ruling asks for = the PBW inset 0.20 off every bonded
            # face (aft, +-v, bottom); nothing lies above its top (beam top). Logged interpretation D-C31-G-1.
            Pl = fpair("ctlP3")
            lv = Pl.sp.get("level")
            Pl.truck = union([Pl.truck - lv, lv.translate((-0.20, 0.0, 0.0))])
            ok, r = print_body(Pl, P0, quiet=True)
            print(f"  INFO literal rigid shift u -0.20: components {r['components']} (bonded on the cheeks and beam top)")
            Pl = fpair("ctlP3")
            lv = Pl.sp.get("level")
            b = lv.bounding_box()
            li = lv ^ box(b[0] + 0.20, b[3] + 1.0, b[1] + 0.20, b[4] - 0.20, b[2] + 0.20, b[5] + 1.0)
            Pl.truck = union([Pl.truck - lv, li])
            Pl.sp = dict(Pl.sp, level=li)
            ok, r = print_body(Pl, P0, quiet=True)
            report("print ctl body PBW 0.20 gap off its walls (aft, cheeks, beam top)", ok, f"components {r['components']} (== 1) "
                   f"others {r['others'][:2]}; unanchored PBW islands {len(r['unanchored'])}", control=True)
        else:
            report("print ctl body PBW dropped 0.20 (detached from the beam top)", ok, f"components {r['components']}; unanchored "
                   f"PBW islands {len(r['unanchored'])} {r['unanchored'][:2]}", control=True)


def body_controls(stage, P, P0):
    """Body (aft wedge arm, E2c) controls. The D4/D5 controls written for the wing PBW are mapped to the arm as logged
    interpretations; the body-specific E4 controls are G-ASM (4) and G-C4-3D (3)."""
    if P.ss.get("arm") is None:
        return body_fb_controls(stage, P, P0)
    fam = "body"
    a = dict(C.ARM)
    a.update(P.ss.get("arm") or {})
    s_all = [round(-0.45 + 0.05 * i, 2) for i in range(19)]
    th_all = [0.0, 25.0, C.CLIMB[fam]]

    def arm_pair(label, **kw):
        ss = {"arm": dict(P.ss.get("arm") or {}, **kw)}
        t, ti = C.truck31(fam, stopset=ss)
        return Pair(fam, ss, truck=t, sp=ti["stop_parts"], leg=P.leg_full, label=label)
    if stage == "asm":
        Pn = arm_pair("ctlA4", slot=False)
        p = asm_search(Pn, th_all, s_all, verbose=False)
        report("G-ASM ctl (4) body arm, no insertion slot", bool(p), f"paths {p}", control=True)
        p = asm_search(P, [0.0], [0.0], verbose=False)
        report("G-ASM ctl (2-body) arm with s fixed 0, theta_a 0 only", bool(p), f"paths {p}", control=True)
    if stage == "c4":
        # (3) the climb wall cut away by the insertion slot: drop channel straight over the final arm (s 0)
        ctl_c4("(3) body climb wall cut away by the slot (s 0)", arm_pair("ctlC3", s=0.0))
        # (2-body) the climb wall moved 0.10 toward the arm (at the land's mean radius) and 0.10 away
        rm = 0.5 * (a["r_a"] + a["r_b"])
        for sg, nm in ((-1, "(2-body) climb wall 0.10 toward the arm"), (1, "(2b-body) climb wall 0.10 away from the arm")):
            ctl_c4(nm, arm_pair("ctlC2", psi_c=a["psi_c"] + sg * math.degrees(0.10 / rm)))
        ctl_c4("(4) dv states removed", P, sts=h_states(fam, dvs=(0.0,)))
    if stage == "t3l":
        ctl_r5(fam, P0)
        rm = 0.5 * (a["r_a"] + a["r_b"])
        # (b) the level wall solved on the zero-play table state only (gap 0.25 at du 0 / dw 0)
        lvl0 = None
        lo, hi = -116.0, -100.0
        for _ in range(16):
            m = 0.5 * (lo + hi)
            Pm = arm_pair("solve", psi_l=m)
            g = Pm.pose(0.0, (0.0, 0.0, DW_FINAL[fam])).min_gap(Pm.sp["level"], 1.0)
            if g < 0.25:
                hi = m
            else:
                lo = m
            lvl0 = m
        print(f"  ctl (b) zero-play solve: psi_l {lvl0:.3f} (design {a['psi_l']:.3f})")
        ctl_t3l("(b) level wall solved on the zero-play T state", arm_pair("ctlTb", psi_l=lvl0))
        ctl_t3l("(c) level wall 0.06 toward the arm", arm_pair("ctlTc", psi_l=a["psi_l"] + math.degrees(0.06 / rm)))
        ctl_t3l("(d) level wall deleted", arm_pair("ctlTd", psi_l=None))
        # (e) edge contact: the wall face turned 30 deg down about its inner end (r_a) -> the arm meets only the r_a edge
        Pe = arm_pair("ctlTe")
        dl = np.array([math.sin(math.radians(a["psi_l"])), math.cos(math.radians(a["psi_l"]))])
        dd = np.array([math.sin(math.radians(a["psi_l"] - 30.0)), math.cos(math.radians(a["psi_l"] - 30.0))])
        p0 = dl * a["r_a"]
        wedge = prism_y(C._poly(np.array([p0, p0 + 3.0 * dd, p0 + 3.0 * dl])), -C.CHEEK_V0 - 0.01, C.CHEEK_V0 + 0.01)
        cut_e = Pe.sp["level"] ^ wedge
        Pe.truck = Pe.truck - cut_e
        Pe.sp = dict(Pe.sp, level=Pe.sp["level"] - cut_e)
        ctl_t3l("(e) level wall face turned 30 deg down about r_a (edge contact)", Pe)
        # (f) hidden: the level wall extended radially to r 6.0 (outside the envelope)
        Pf = arm_pair("ctlTf")
        ext = prism_y(C._sector(a["r_b"] - 0.01, 6.0, a["psi_l"] - a["wall_depth_l"], a["psi_l"]), -C.CHEEK_V0,
                      C.CHEEK_V0)
        Pf.truck = union([Pf.truck, ext])
        Pf.sp = dict(Pf.sp, level=union([Pf.sp["level"], ext]))
        ctl_t3l("(f) level wall run out to r 6.0 (hidden check)", Pf)


if __name__ == "__main__":
    sys.exit(main())
