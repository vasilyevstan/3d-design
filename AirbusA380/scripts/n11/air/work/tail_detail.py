"""N11 tail detail (lead ruling N11-lead-ruling.md section 2, BINDING): one function per item, manifold3d booleans, body frame
(X aft, Y starboard +, Z up).  Item-modular: ITEMS_P1A / ITEMS_P2 hold the active items; an addendum item = one more function.

Groove profile: rectangular, W = 0.43 wide, depth d = min(d_nom, (t_local - 0.60)/2) (t_local = CAD skin-to-skin through the groove
floor along the depth axis); the groove runs from its start while d >= d_min and ends at the first station where d < d_min.
Each groove cutter is subtracted from ALL colour objects (faces keep their colour object).

P1A hook: a0_build.py after the fore/aft split, on aft[1..4] (triangle soups, body frame) -> apply_p1a(aft) -> new aft, info.
P2 hook:  a1_plates.py on the Stabilizer-L/R part triangles in the P2 bed pose -> apply_stab(name, tri_bed, R, t) (bed = body @ R + t).
Line list: LINES (one dict per groove side, body-frame polyline + the depth axis) is written by the hooks for engr_meas / the gates.
"""
import numpy as np, trimesh, manifold3d as M

W = 0.43
CORE = 0.60
LINES = []          # exported line list (body frame)
# C05-WSKIN-3 (b) variants, prepared before the binding ruling.  None = s2/run10 geometry (default, byte-identical cutters).
#   T3: "lead"   end 0.45 before the local TE, 45 deg end face (d = min(d, x_end - x)), explicit end station
#       "critic" depth 0.35 -> 0 linear over the last FIX["t3_taper"] mm of the natural groove
#   T2: "lead"   notch inner face filleted: through-cut ramps back to the groove floor over FIX["t2_fillet"] mm forward of the notch
#       "critic" depth x (345.5 - x)/3.0 over X 342.5..345.5 (fin < 1.5 mm), 0 aft of 345.5; notch kept (FIX["t2_notch"])
#   T5: "lead"   outboard end ramp, d = min(d, d_nom * (s_end - s)/FIX["t5_ramp"]) along the span; end station unchanged
FIX = dict(T3=None, T2=None, T5=None, t3_gap=0.45, t3_taper=2.0, t2_fillet=0.50, t2_x=(342.5, 345.5), t2_notch=True, t5_ramp=2.0)
# C05-WSKIN-4 (binding, 2026-12-24 16:55): thin-fin groove law, selected by env TD_LAW ("A" / "B"; unset = run10/run8 geometry).
#   A: d = min(d_nom, clamp((t - 0.90)/2, 0, 0.35)); t sampled every <= 0.10 along the line wherever the law is active (t < 1.70 at either
#      end of an original station interval; full-depth intervals keep the original stations = unchanged cutter); the groove ends (and
#      starts) at the first station with d = 0, that station kept with d = 0 so the floor ramps (ruled) to the skin.  Items: TD_LAW_ITEMS.
#   B: the groove runs only where t >= 1.60 (contiguous from its start), d = d_nom, ending at the t = 1.60 station (0.10 resolution) with a
#      45 deg end face (d = min(d_nom, s_end - s), s = arc length); nothing cut aft.  T2 notch kept unless TD_T2_NOTCH=0.
import os as _os
LAW = _os.environ.get("TD_LAW") or None
T5_Y0 = float(_os.environ["TD_T5_Y0"]) if _os.environ.get("TD_T5_Y0") else None
LAW_ITEMS = (_os.environ.get("TD_LAW_ITEMS") or "T2,T3,T5,T6").split(",")
LAW_CORE, LAW_DMAX, LAW_T_ACT = 0.90, 0.35, 1.70
T2_NOTCH = _os.environ.get("TD_T2_NOTCH", "1") != "0"
LAW_B_ITEMS = [k for k in (_os.environ.get("TD_LAW_B_ITEMS") or "").split(",") if k]   # per-item Fix B (others in LAW_ITEMS use LAW)
def _law_on(name): return LAW is not None and any(name.startswith(k) for k in LAW_ITEMS + LAW_B_ITEMS)
def _law_mode(name): return "B" if any(name.startswith(k) for k in LAW_B_ITEMS) else LAW
INFO = {}


# ------------------------------------------------------------------ mesh helpers
def to_man(tri):
    # exact float32 dedupe (no tolerance merge): untouched faces keep their STL coordinates bit-for-bit (G-BYTE)
    v, inv = np.unique(np.asarray(tri, np.float32).reshape(-1, 3), axis=0, return_inverse=True)
    m = M.Manifold(M.Mesh(vert_properties=v, tri_verts=inv.reshape(-1, 3).astype(np.uint32)))
    assert m.status() == M.Error.NoError, m.status()
    return m


def tri_of(man):
    mm = man.to_mesh(); v = np.asarray(mm.vert_properties)[:, :3].astype(np.float64); return v[np.asarray(mm.tri_verts)]


def soup_mesh(tris):
    t = np.concatenate([np.asarray(x).reshape(-1, 3, 3) for x in tris if len(x)])
    return trimesh.Trimesh(t.reshape(-1, 3), np.arange(len(t) * 3).reshape(-1, 3), process=False)


def crop(mesh, lo, hi):
    c = mesh.triangles_center; k = np.all((c >= lo) & (c <= hi), axis=1)
    return trimesh.Trimesh(mesh.triangles[k].reshape(-1, 3), np.arange(k.sum() * 3).reshape(-1, 3), process=False)


def skin(mesh, p, ax):
    """material extent along axis ax (0/1/2) on the line through p: (lo, hi) of the outermost hits, or None"""
    o = np.array(p, float); o[ax] = -1e3; d = np.zeros(3); d[ax] = 1.0
    loc, _, _ = mesh.ray.intersects_location([o], [d], multiple_hits=True)
    if len(loc) < 2: return None
    v = loc[:, ax]; return float(v.min()), float(v.max())


def chord_x(mesh, p, ax_fixed, val):
    """LE/TE (min/max X) of the section through the plane coordinate ax_fixed = val, nearest the mid-surface of point p"""
    n = np.zeros(3); n[ax_fixed] = 1.0
    sec = mesh.section(plane_origin=np.where(np.arange(3) == ax_fixed, val, p), plane_normal=n)
    if sec is None: return None
    v = np.asarray(sec.vertices); return float(v[:, 0].min()), float(v[:, 0].max())


# ------------------------------------------------------------------ generic groove cutter
def groove(name, mesh, pts, ax, wdir, d_nom, d_min, out=0.8, lead=None, dshape=None):
    """pts: stations (n,3) on the surface line (only the 2 in-surface coordinates matter); ax: depth axis; wdir(i) -> unit width
    direction (in-surface, perpendicular to the path).  Both sides.  Returns (cutter manifold, per-side station table)."""
    hulls = []; table = {}
    if _law_on(name):
        return _groove_law(name, mesh, pts, ax, wdir, d_nom, out, lead)
    for s in (1, -1):
        st = []
        for i, p in enumerate(pts):
            e = skin(mesh, p, ax)
            if e is None: break
            t = e[1] - e[0]; d = min(d_nom, (t - CORE) / 2)
            if d < d_min:
                if st: break
                continue                                              # leading thin stations (LE / TE ends): not started yet
            surf = e[1] if s > 0 else e[0]
            if dshape is not None: d = max(0.0, dshape(i, p, d))
            st.append((p, surf, d, t, wdir(i)))
        if lead is not None and st:                                   # lead-in station (inside the N10 hinge groove): first station's skin/d
            q = np.array(st[0][0], float); q[0] = lead; st.insert(0, (q,) + tuple(st[0][1:]))
        table[s] = st
        for a, b in zip(st[:-1], st[1:]):
            P = []
            for p, surf, d, t, wd in (a, b):
                for sw in (-W / 2, W / 2):
                    q = np.array(p, float) + sw * wd
                    for dep in (surf - s * d, surf + s * out):
                        r = q.copy(); r[ax] = dep; P.append(r)
            hulls.append(M.Manifold.hull_points(np.array(P)))
        if st:
            LINES.append(dict(item=name, side="+" if s > 0 else "-", depth_axis=int(ax), pts=[np.asarray(x[0]).round(3).tolist() for x in st],
                              d=[round(x[2], 3) for x in st], t=[round(x[3], 3) for x in st]))
    cut = M.Manifold.batch_boolean(hulls, M.OpType.Add) if hulls else M.Manifold()
    INFO[name] = {("+" if s > 0 else "-"): dict(n=len(v), start=np.asarray(v[0][0]).round(3).tolist() if v else None,
                                                    end=np.asarray(v[-1][0]).round(3).tolist() if v else None,
                                                    d_min=round(min(x[2] for x in v), 3) if v else None, t_min=round(min(x[3] for x in v), 3) if v else None,
                                                    core_min=round(min(x[3] - 2 * x[2] for x in v), 3) if v else None) for s, v in table.items()}
    return cut


def _groove_law(name, mesh, pts, ax, wdir, d_nom, out, lead):
    """C05-WSKIN-4 law A / B (see LAW).  Same cutter construction as groove(); stations refined to <= 0.10 where the law is active."""
    MODE = _law_mode(name); pts = np.asarray(pts, float); E = [skin(mesh, p, ax) for p in pts]
    T = [None if e is None else e[1] - e[0] for e in E]
    rp, ri = [pts[0]], [0]                                           # refined stations + parent index (for wdir)
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]; L = float(np.linalg.norm(b - a))
        act = any(t is None or t < LAW_T_ACT for t in (T[i], T[i + 1]))
        n = max(1, int(np.ceil(L / 0.10 - 1e-9))) if act else 1
        for k in range(1, n + 1): rp.append(a + (b - a) * k / n); ri.append(i if k < n else i + 1)
    rp = np.array(rp); sarc = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(rp, axis=0), axis=1))]
    hulls = []; table = {}
    for s in (1, -1):
        rows = []
        for j, p in enumerate(rp):
            e = skin(mesh, p, ax)
            if e is None: rows.append(None); continue
            t = e[1] - e[0]; surf = e[1] if s > 0 else e[0]
            rows.append([p, surf, t, wdir(ri[j]), sarc[j]])
        st = []
        if MODE == "A":
            for j, r in enumerate(rows):
                if r is None:
                    if st: break
                    continue
                d = min(d_nom, max(0.0, min(LAW_DMAX, (r[2] - LAW_CORE) / 2)))
                if name == "T1" and T1_Z0 is not None: d *= min(1.0, max(0.0, (r[0][2] - T1_Z0) / 0.4))   # WSKIN-5 step 2 run-in
                if d <= 0 and name == "T1" and T1_Z0 is not None and not st:
                    st.append((r[0], r[1], 0.0, r[2], r[3])); continue      # run-in start station at d = 0 (Z = T1_Z0)
                if d <= 0:
                    if st: st.append((r[0], r[1], 0.0, r[2], r[3])); break    # end station at d = 0 (floor ramps to skin)
                    continue
                if not st and j > 0 and rows[j - 1] is not None:             # start station at d = 0 (previous thin station)
                    q = rows[j - 1]
                    if (q[2] - LAW_CORE) / 2 <= 0: st.append((q[0], q[1], 0.0, q[2], q[3]))
                st.append((r[0], r[1], d, r[2], r[3]))
        else:   # "B"
            run = []
            Y0 = T5_Y0 if name.startswith("T5") else None   # WSKIN-6 P2 fallback: T5 starts at bed z >= 3.6 (|Y| >= T5_Y0) with a 2.0 depth ramp
            for j, r in enumerate(rows):
                if Y0 is not None and not run and abs(r[0][1]) < Y0 if r is not None else False: continue
                if r is None or r[2] < 1.60:
                    if run: break
                    continue
                run.append(r)
            if run:
                s0, s1 = run[0][4], run[-1][4]; lead_full = lead is not None   # hinge-line start (lead-in) keeps full depth at its start
                for r in run:
                    if Y0 is not None: d = min(d_nom, s1 - r[4], d_nom * (r[4] - s0) / 2.0)
                    else: d = min(d_nom, s1 - r[4]) if lead_full else min(d_nom, s1 - r[4], r[4] - s0)
                    st.append((r[0], r[1], max(0.0, d), r[2], r[3]))
        if lead is not None and st:
            q = np.array(st[0][0], float); q[0] = lead; st.insert(0, (q,) + tuple(st[0][1:]))
        table[s] = st
        for a, b in zip(st[:-1], st[1:]):
            P = []
            for p, surf, d, t, wd in (a, b):
                for sw in (-W / 2, W / 2):
                    q = np.array(p, float) + sw * wd
                    for dep in (surf - s * d, surf + s * out):
                        r = q.copy(); r[ax] = dep; P.append(r)
            hulls.append(M.Manifold.hull_points(np.array(P)))
        if st:
            LINES.append(dict(item=name, side="+" if s > 0 else "-", depth_axis=int(ax), law=MODE, pts=[np.asarray(x[0]).round(3).tolist() for x in st],
                              d=[round(x[2], 3) for x in st], t=[round(x[3], 3) for x in st]))
    cut = M.Manifold.batch_boolean(hulls, M.OpType.Add) if hulls else M.Manifold()
    INFO[name] = {("+" if s > 0 else "-"): dict(law=MODE, n=len(v), start=np.asarray(v[0][0]).round(3).tolist() if v else None,
                                                    end=np.asarray(v[-1][0]).round(3).tolist() if v else None,
                                                    d_min=round(min(x[2] for x in v), 3) if v else None, t_min=round(min(x[3] for x in v), 3) if v else None,
                                                    core_min=round(min(x[3] - 2 * x[2] for x in v), 3) if v else None) for s, v in table.items()}
    return cut


# ------------------------------------------------------------------ fin / rudder (P1A, depth axis Y)
XH = lambda z: 314.48 + 0.6142 * (z - 50.13)
U = np.array([0.6142, 0.0, 1.0]); U /= np.linalg.norm(U)          # hinge line direction (X, Z)
NH = np.array([U[2], 0.0, -U[0]])                                     # in-plane normal (width direction)
EX = np.array([0.0, 0.0, 1.0])                                        # chordwise grooves: width along Z


import os as _os5
T1_Z0 = float(_os5.environ["TD_T1_Z0"]) if _os5.environ.get("TD_T1_Z0") else None   # C05-WSKIN-5 step 2: body Z where T1's CAD change starts
def T1(fin):
    z0, z1 = 91.29, 117.5                                             # continues the N10 groove (ends at Z 91.29)
    if T1_Z0 is not None:
        zs = np.r_[np.arange(T1_Z0, T1_Z0 + 0.4, 0.05), np.arange(T1_Z0 + 0.4, z1 + 1e-9, 0.25)]
        pts = np.c_[XH(zs), np.zeros_like(zs), zs]
        cut = groove("T1", fin, pts, 1, lambda i: NH, 0.376, 0.15)
        return cut ^ M.Manifold.cube([200.0, 50.0, 100.0]).translate([250.0, -25.0, T1_Z0])   # nothing below T1_Z0 (byte-identical below)
    zs = np.arange(z0, z1 + 1e-9, 0.25)
    pts = np.c_[XH(zs), np.zeros_like(zs), zs]
    return groove("T1", fin, pts, 1, lambda i: NH, 0.376, 0.15)


# T2/T3 start ON the hinge line X_h; t_local is sampled from X_h + 0.43 (inside the N10 hinge groove the skin is already cut), the
# first span X_h .. X_h+0.43 reuses that station's skin and d (lead-in)
def chordwise(name, fin, z, x0, d_nom, d_min, step=0.25, to_le=False, xmax=None, dshape=None):
    le, te = chord_x(fin, (0, 0, z), 2, z)
    xa = le + 0.05 if to_le else x0
    xs = np.arange(xa + (0 if to_le else W), (te if xmax is None else xmax) + 1e-9, step)
    if xmax is not None and xs[-1] < xmax - 1e-6: xs = np.r_[xs, xmax]                       # explicit end station
    pts = np.c_[xs, np.zeros_like(xs), np.full_like(xs, z)]
    INFO.setdefault("chord", {})[name] = dict(z=z, le=round(le, 3), te=round(te, 3))
    return groove(name, fin, pts, 1, lambda i: EX, d_nom, d_min, lead=None if to_le else x0, dshape=dshape), te
def natural_end(name):
    return max(L_["pts"][-1][0] for L_ in LINES if L_["item"] == name)


def T2(fin):
    ds = None
    if FIX["T2"] == "critic":
        xa, xb = FIX["t2_x"]; ds = lambda i, p, d: d * float(np.clip((xb - p[0]) / (xb - xa), 0.0, 1.0))
    cut, te = chordwise("T2", fin, 87.0, XH(87.0), 0.35, 0.15, dshape=ds)
    ND = float(_os.environ.get("TD_T2_NOTCH_D", "0.60"))                                 # C05-WSKIN-6 D1: 0.95
    notch = M.Manifold.cube([ND + 1.0, 10.0, W]).translate([te - ND, -5.0, 87.0 - W / 2])   # through, open toward +X
    INFO["T2-notch"] = dict(x=[round(te - ND, 3), round(te, 3)], z=[87.0 - W / 2, 87.0 + W / 2])
    if FIX["T2"] == "lead" and FIX["t2_fillet"] > 0:   # fillet: through-cut at X te-0.60 ramps to the groove floor at te-0.60-r (both sides)
        r = FIX["t2_fillet"]; xi = te - 0.60; xf = xi - r; e = skin(fin, (xf, 0, 87.0), 1)
        L_ = [L for L in LINES if L["item"] == "T2"][-1]; k = int(np.argmin([abs(q[0] - xf) for q in L_["pts"]])); dg = L_["d"][k]
        yf = 0.5 * (e[1] - e[0]) - dg if e else 0.0; ym = 0.5 * (e[1] + e[0]) if e else 0.0
        P = [[x, y, zz] for x, y in ((xi, -5.0), (xi, 5.0), (xf, ym - yf), (xf, ym + yf)) for zz in (87.0 - W / 2, 87.0 + W / 2)]
        fil = M.Manifold.hull_points(np.array(P, float)); notch = notch + fil
        INFO["T2-fillet"] = dict(x=[round(xf, 3), round(xi, 3)], groove_floor_halfgap=round(yf, 3), r=r)
    if FIX["T2"] == "critic" and not FIX["t2_notch"]: return cut
    if LAW is not None and not T2_NOTCH: INFO["T2-notch"]["dropped"] = True; return cut
    return cut + notch


def T3(fin):
    if FIX["T3"] is None: return chordwise("T3", fin, 55.5, XH(55.5), 0.35, 0.15)[0]
    n0 = len(LINES); chordwise("T3", fin, 55.5, XH(55.5), 0.35, 0.15); xe_nat = natural_end("T3"); te = INFO["chord"]["T3"]["te"]; del LINES[n0:]
    if FIX["T3"] == "lead":
        xe = min(xe_nat, te - FIX["t3_gap"]); ds = lambda i, p, d: min(d, xe - p[0])
    else:
        xe = xe_nat; L = FIX["t3_taper"]; ds = lambda i, p, d: min(d, 0.35 * (xe - p[0]) / L)
    INFO["T3-fix"] = dict(mode=FIX["T3"], natural_end=round(xe_nat, 3), te=te, end=round(xe, 3))
    return chordwise("T3", fin, 55.5, XH(55.5), 0.35, 0.15, xmax=xe, dshape=ds)[0]


def T4(fin):
    return chordwise("T4", fin, 117.5, None, 0.30, 0.15, to_le=True)[0]


# ------------------------------------------------------------------ T7 APU nozzle (P1A)
X_SH0, X_LIP, X_FL0, X_FL1 = 350.50, 353.10, 349.74, 350.10
R_SH0, R_LIP, R_BORE = 3.10 / 2, 2.95 / 2, 2.10 / 2


def apu_axis(body):
    s = body.section(plane_origin=[X_SH0, 0, 0], plane_normal=[1, 0, 0])
    v = np.asarray(s.vertices); return 0.0, float((v[:, 2].min() + v[:, 2].max()) / 2)


def T7(objs, body, bore=R_BORE, mode="charcoal"):
    """mode 'charcoal' = ruled; 'alloyfloor' = ruling section 6 T7 fallback (2): alloy floor, 4.0-deep bore, no charcoal"""
    global X_FL0, X_FL1
    if mode == "alloyfloor": X_FL0, X_FL1 = X_LIP - 4.0 - 0.36, X_LIP - 4.0
    yc, zc = apu_axis(body)
    cyl = lambda x0, x1, r0, r1: M.Manifold.cylinder(x1 - x0, r0, r1, 96).rotate([0, 90, 0]).translate([x0, yc, zc])
    tail = M.Manifold.cube([20.0, 8.0, 11.0]).translate([X_SH0, yc - 4.0, 35.5])            # the old cone tip + N10 nozzle aft of 350.50 (Y +-4, Z 35.5-46.5)
    shroud = cyl(X_SH0, X_LIP, R_SH0, R_LIP)
    bore_c = cyl(X_FL1, X_LIP + 0.5, bore, bore)
    floor = cyl(X_FL0, X_FL1, bore, bore)
    new = {}
    for k, m in objs.items():
        m = m - tail - floor - bore_c
        if k == 3: m = m + (shroud - bore_c)
        if k == (3 if mode == "alloyfloor" else 2): m = m + floor
        new[k] = m
    INFO["T7"] = dict(axis_yz=[yc, round(zc, 3)], shroud=[X_SH0, X_LIP, 2 * R_SH0, 2 * R_LIP], bore_d=2 * bore, bore_depth=round(X_LIP - X_FL1, 3),
                      floor=[X_FL0, X_FL1], floor_colour="alloy" if mode == "alloyfloor" else "charcoal", mode=mode, lip_wall=round(R_LIP - bore, 3))
    return new


# ------------------------------------------------------------------ M5 APU openings (addendum A1 section 2-M5; P1A white skin)
M5_X, M5_Z, M5_DEP = 342.5, 43.0, 0.50
M5_PORT = 1   # F1 switch (a0_build --m5-port)
M5_SPEC = {-1: ("port cooling-air inlet", 2.40, 1.40), 1: ("starboard APU intake", 3.00, 1.60)}


def pocket(p, n, a, b, dep, ramp="aft", roof=None):
    """pocket solid on the skin point p with outward normal n: a along the skin X tangent u (aft +), b along v = n x u.
    forward wall normal to the skin; ramp 'aft' = the aft wall at 45 deg (floor shorter by dep); 'vert' = all walls normal (control).
    roof = minimum print angle (deg from horizontal) of the upper wall (the print ceiling on P1A, body Z = print Z): the floor's upper
    edge is moved down the skin by s so the floor-edge -> opening-edge line rises >= roof deg (None = wall normal to the skin)."""
    u = np.array([1.0, 0, 0]) - n[0] * n; u /= np.linalg.norm(u); v = np.cross(n, u)
    up = 1.0 if v[2] >= 0 else -1.0                                   # the v side that is up in print
    s = 0.0
    if roof is not None:
        for s in np.arange(0.0, b, 0.005):
            d = dep * n + s * up * v; ang = np.degrees(np.arctan2(d[2], np.hypot(d[0], d[1])))
            if ang >= roof: break
    P = []
    for h in (-dep, 0.0, 0.8):
        ua = a / 2 + (min(h, 0.0) if ramp == "aft" else 0.0) + (h if (ramp == "aft" and h > 0) else 0.0)
        sh = s * (-h / dep) if h < 0 else -s * h / dep                # roof line continued outward (same slope)
        for uu in (-a / 2, ua):
            for vv in (-b / 2, b / 2):
                vv2 = vv - sh * up if vv * up > 0 else vv
                P.append(p + uu * u + vv2 * v + h * n)
    return M.Manifold.hull_points(np.array(P)), u, v, float(s)


def M5(allm, ramp="aft", x=M5_X, z=M5_Z, roof=None):
    cuts = []
    for sg, (nm, a, b) in M5_SPEC.items():
        if sg < 0 and not M5_PORT: continue   # N11 lead fixes F1: port opening withdrawn (--m5-port 0); default 1 = run9
        loc, _, tri = allm.ray.intersects_location([[x, sg * 30.0, z]], [[0, -sg, 0]])
        k = np.argmax(sg * loc[:, 1]); p = loc[k]; n = allm.face_normals[tri[k]]
        if np.dot(n, [0, sg, 0]) < 0: n = -n
        c, u, v, s_roof = pocket(p, n, a, b, M5_DEP, ramp, roof)
        # skin core behind the floor (ray inward from the floor centre to the next surface)
        q = p - M5_DEP * n; l2, _, _ = allm.ray.intersects_location([q - 1e-3 * n], [-n], multiple_hits=True)
        core = float(np.min(np.linalg.norm(l2 - q, axis=1))) if len(l2) else None
        cuts.append(c)
        side = "port" if sg < 0 else "stbd"
        INFO["M5-" + side] = dict(name=nm, centre=p.round(3).tolist(), normal=n.round(4).tolist(), u=u.round(4).tolist(), v=v.round(4).tolist(),
                                  a=a, b=b, dep=M5_DEP, ramp=ramp, roof_deg=roof, roof_floor_shift=round(s_roof, 3), core_behind_floor=core,
                                  x_span=[round(float(x - a / 2), 3), round(float(x + a / 2), 3)],
                                  clr_stub=round(float(x - a / 2 - 339.4), 3), clr_shroud=round(float(350.5 - x - a / 2), 3))
        LINES.append(dict(item="M5", side=side, centre=p.round(3).tolist(), normal=n.round(4).tolist(), u=u.round(4).tolist(), v=v.round(4).tolist(),
                          a=a, b=b, dep=M5_DEP, ramp=ramp))
    return M.Manifold.batch_boolean(cuts, M.OpType.Add)


ITEMS_P1A = ["T1", "T2", "T3", "T4", "T7", "M5"]


def apply_p1a(aft, items=ITEMS_P1A, opts=None):
    """aft: {k: triangle soup (n,3,3)} body frame.  Returns {k: soup}."""
    opts = opts or {}
    allm = soup_mesh([aft[k] for k in (1, 2, 3, 4)])
    fin = crop(allm, np.array([300.0, -8.0, 50.0]), np.array([370.0, 8.0, 125.0]))
    cuts = [globals()[it](fin) for it in items if it in ("T1", "T2", "T3", "T4")]
    if "M5" in items:
        cuts.append(M5(crop(allm, np.array([335.0, -8, 36]), np.array([350.0, 8, 50])), opts.get("m5_ramp", "aft"), opts.get("m5_x", M5_X), roof=opts.get("m5_roof")))
    objs = {k: to_man(aft[k]) for k in (1, 2, 3, 4) if len(aft[k])}
    vol0 = {k: m.volume() for k, m in objs.items()}
    if cuts:
        C = M.Manifold.batch_boolean(cuts, M.OpType.Add)
        objs = {k: m - C for k, m in objs.items()}
        INFO["cutter_vol"] = C.volume(); globals()["LAST_CUT_P1A"] = C
    if "T7" in items:
        objs = T7(objs, crop(allm, np.array([345.0, -6, 30]), np.array([356.0, 6, 50])), bore=opts.get("bore", R_BORE), mode=opts.get("t7_mode", "charcoal"))
    INFO["vol_delta"] = {k: round(objs[k].volume() - vol0[k], 4) for k in objs}
    INFO["genus"] = {k: objs[k].genus() for k in objs}
    return {k: (tri_of(objs[k]) if k in objs else aft[k]) for k in (1, 2, 3, 4)}


# ------------------------------------------------------------------ stabilisers (P2, depth axis Z in the body frame)
T6_NOTCH_W = None
def stab_lines(body, sgn):
    """T5 hinge (71 % local chord, |Y| 11.5..71.5) and T6 chordwise grooves, both surfaces; body = the stabiliser mesh (body frame)"""
    def lete(y):
        return chord_x(body, (0, y, 0), 1, y)
    cuts = []
    ys = np.arange(11.5, 71.5 + 1e-9, 0.25) * sgn
    hp = []
    for y in ys:
        le, te = lete(y); x = le + 0.71 * (te - le)
        e = skin(body, (x, y, 0), 2); hp.append((x, y, 0.5 * (e[0] + e[1]) if e else 40.0))
    hp = np.array(hp)
    tang = np.gradient(hp[:, :2], axis=0); tang /= np.linalg.norm(tang, axis=1)[:, None]
    nrm = np.c_[-tang[:, 1], tang[:, 0], np.zeros(len(tang))]
    nm = "T5" + ("R" if sgn > 0 else "L")
    ds5 = None
    if FIX["T5"] == "lead":   # outboard end ramp over FIX["t5_ramp"] mm of span; the end station is the natural one (pre-pass)
        n0 = len(LINES); groove(nm, body, hp, 2, lambda i: nrm[i], 0.30, 0.18); ye = max(abs(L_["pts"][-1][1]) for L_ in LINES[n0:]); del LINES[n0:]
        ds5 = lambda i, p, d: min(d, 0.30 * (ye - abs(p[1])) / FIX["t5_ramp"]); INFO["T5-fix-" + nm] = dict(end_y=round(ye, 3), ramp=FIX["t5_ramp"])
    cuts.append(groove(nm, body, hp, 2, lambda i: nrm[i], 0.30, 0.18, dshape=ds5))
    import os as _os
    _drop = [float(v) for v in _os.environ.get("TD_DROP_T6", "").split(",") if v]   # WSKIN-4 (c): item removed after A and B fail (disclosed)
    for yy, full in ((12.2, False), (43.5, False), (71.5, True)):
        if yy in _drop: continue
        y = yy * sgn; le, te = lete(y); x0 = le + 0.05 if full else le + 0.71 * (te - le)
        xs = np.arange(x0, te + 1e-9, 0.25); pts = np.c_[xs, np.full_like(xs, y), np.zeros_like(xs)]
        cuts.append(groove("T6%s-%g" % ("R" if sgn > 0 else "L", yy), body, pts, 2, lambda i: np.array([0.0, 1.0, 0.0]), 0.30, 0.18))
        NW = W if T6_NOTCH_W is None else T6_NOTCH_W   # ruling s6 T6 notch fallbacks: (1) 0.50 wide; (2) 0 = groove only
        if yy == 43.5 and NW > 0:
            cuts.append(M.Manifold.cube([0.50 + 1.0, NW, 20.0]).translate([te - 0.50, y - NW / 2, 30.0]))
            INFO["T6%s-notch" % ("R" if sgn > 0 else "L")] = dict(x=[round(te - 0.5, 3), round(te, 3)], y=[y - NW / 2, y + NW / 2])
    return M.Manifold.batch_boolean(cuts, M.OpType.Add)


def apply_stab(name, tri_bed, R, t):
    """tri_bed: the stabiliser part soup in the P2 bed pose; bed = body @ R + t.  Returns the new soup (bed pose)."""
    body = (np.asarray(tri_bed).reshape(-1, 3) - t) @ R.T
    bm = trimesh.Trimesh(body, np.arange(len(body)).reshape(-1, 3)); bm.merge_vertices(digits_vertex=5)
    sgn = 1 if bm.bounds[1, 1] > 0 else -1
    C = stab_lines(bm, sgn)
    Cb = C.transform(np.c_[R.T, t])                                   # cutter -> bed pose; the part itself is cut in its own bed coordinates (G-BYTE)
    m = to_man(tri_bed); v0 = m.volume(); m = m - Cb
    INFO["vol_delta_" + name] = round(m.volume() - v0, 4); INFO["genus_" + name] = m.genus()
    globals().setdefault("LAST_CUT_P2", {})[name] = Cb
    return tri_of(m)


def fit_body_to_bed(body_tri, bed_tri):
    """rigid ICP (principal-axes init, all proper sign flips) of the n9x125 body-frame mesh onto the bed part: bed = body @ R + t"""
    from scipy.spatial import cKDTree
    Bu = np.unique(np.asarray(body_tri).reshape(-1, 3).round(5), axis=0); Pu = np.unique(np.asarray(bed_tri).reshape(-1, 3).round(5), axis=0)
    def kab(A, B):
        ma, mb_ = A.mean(0), B.mean(0); U_, _, Vt = np.linalg.svd((A - ma).T @ (B - mb_)); return U_ @ np.diag([1, 1, np.linalg.det(U_ @ Vt)]) @ Vt, ma, mb_
    def pax(A): return np.linalg.eigh(np.cov((A - A.mean(0)).T))[1]
    Va, Vb = pax(Bu), pax(Pu); tp = cKDTree(Pu); best = None
    for sx in (1, -1):
        for sy in (1, -1):
            for sz in (1, -1):
                Rk = Va @ np.diag([sx, sy, sz]) @ Vb.T
                if np.linalg.det(Rk) < 0: continue
                mb, mp = Bu.mean(0), Pu.mean(0)
                for it in range(60):
                    d, j = tp.query((Bu - mb) @ Rk + mp); Rk, mb, mp = kab(Bu, Pu[j])
                d, j = tp.query((Bu - mb) @ Rk + mp)
                if best is None or d.max() < best[0]: best = (d.max(), Rk, mb, mp)
    res, Rk, mb, mp = best
    return Rk, mp - mb @ Rk, float(res)
