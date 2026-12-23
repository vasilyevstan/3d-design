"""N7 ruling R2-R5: whole gear units (leg + piston + links + braces + BTA + door + beam + wheels), one printed body each,
stand set (extended, R2 attitude) and table set (static, N6 fb4 axle centres), body frame (+X aft, +Y stbd, +Z up, z 0 =
table ground). Three colour meshes per unit (slot 1 white, 2 charcoal, 3 alloy), disjoint, union = one body.
The tenon, keys, chamfers, A2 yaw, WLG tip -0.15 and the seat are the shipped N6 (= N5 g9s) leg above the cut plane.
    n7_units.py OUT            writes OUT/parts/<unit>-{white,charcoal,alloy,all}.npz (body frame, posed),
                               OUT/print/<unit>-*.npz (print frame: beam level, treads on z 0), OUT/units.json
"""
import json, math, sys
from pathlib import Path
import numpy as np, manifold3d as md, shapely as sh

sys.path.insert(0, str(Path(__file__).parent))
import n5_gear as G
from c3_detail import box, union

R = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
G9 = R/"n5/gear/g9s"
SEG = 64

# ---------------- ruled numbers ----------------
STAND = dict(WR=dict(trim=19.0, rake=0.8, pz=1.15), BR=dict(trim=10.0, rake=2.7, pz=0.60), N=dict(trim=0., rake=-8.5, pz=0.69))
import os as _os
STAND['BR']['trim'] = float(_os.environ.get('N7_BLG_TRIM', STAND['BR']['trim']))  # A1 fallback hook
EXPOSED = dict(WR=2.87, BR=3.60, N=2.60)          # stand, gland bottom to the top of the lower torque-link lug, along the axis
MEM = dict(N=dict(cyl=1.50, pis=1.05, gland=1.70), WR=dict(cyl=1.70, pis=.95, gland=1.90), BR=dict(cyl=2.05, pis=1.20, gland=2.25))
TENON = dict(WR=(134.40, 24.912, 14.30), BR=(148.00, 10.528, 8.256), N=(20.2999+.10, 0., 15.90))  # tenon-shoulder centre
STRUT = dict(WR=(134.30, 24.912), BR=(147.90, 10.528))
CUT = dict(WR=13.90, BR=7.756, N=15.35)            # seat flange bottom: <= 0.60 below the skin (R3 rule 1)
# table set = N6 fb4 level sets: axle centres (x list, z) and the N6 strut axis
N6AX = dict(WR=([130.90, 137.70], 2.80), BR=([140.604, 147.404, 154.204], 2.80))
N6_NOSE_AXLE = (19.88-.0043975, 2.54-.13993092)   # n5_legfix F-B: nose axle in the shipped assembly frame
OFF = dict(WR=[2.70, 2.70], BR=[3.06, 3.10, 3.06])
TYRE = dict(main=dict(d=5.60, w=2.12, rs=.40, hub=2.70), nose=dict(d=5.08, w=1.82, rs=.35, hub=2.50))
RECESS, BACK = .20, .60
BEAM_W, BEAM_D = 1.00, 1.00
BEAM_Z0 = -.25                                     # u4: beam bottom 0.30 above the axle bottom (u3 -0.45/1.20, u1/u2 -0.60/1.20)
TREAD_FLAT = float(__import__('os').environ.get('N7_TREAD_FLAT', '0.10'))   # u4: tread-down flat (challenger: N5 nose flat 0.08)
SL = dict(WR=1.35, BR=1.35, N=1.20)                # lower torque-link lug top above the pivot, along the axis
NOSE_TY = 2.100
NOSE_BRACE_END = (16.00, 0., 11.90)               # N6 drag brace upper end (inside the bay)
WING_PT = dict(WR=(130.40, 24.912))                # WLG forward drag brace upper end (wing underside - 0.20)
BELLY_PT = dict(BR=(144.40, 10.528))               # BLG upper drag brace end (belly - 0.20)


def load(p):
    d = np.load(p)
    return md.Manifold(md.Mesh64(np.ascontiguousarray(d["v"], float), np.ascontiguousarray(d["f"], "u8")))


def save(p, m):
    a = m.to_mesh64()
    np.savez_compressed(p, v=a.vert_properties[:, :3], f=a.tri_verts)


AIR = None
WAIR = None
LINK = (.75, .75)
BTA_R = .375
N_TIP, N_SEAT_DZ = .12, float(_os.environ.get("N7_N_SEAT_DZ", ".05"))
W_TENON_Y = 2.23
STAY_CLR = .10


def wing_air():
    global WAIR
    if WAIR is None:
        WAIR = union([load(f) for f in sorted((G9/"air").glob("*.npz")) if f.stem.startswith("Wing")])
    return WAIR


def skin_low(x, y):
    global AIR
    if AIR is None:
        AIR = union([load(f) for f in sorted((G9/"air").glob("*.npz")) if not f.stem.startswith(("Stabilizer", "Tail"))])
    s = AIR ^ md.Manifold.cylinder(40, .01, .01, 6).translate((x, y, 0))
    return float(np.asarray(s.bounding_box())[2])


class Axis:
    """leg axis from pivot P (s = 0) to top T; u up the leg, a aft (in the xz plane), y."""
    def __init__(self, P, T):
        self.P, self.T = np.asarray(P, float), np.asarray(T, float)
        d = self.T-self.P
        self.L = float(np.linalg.norm(d))
        self.u = d/self.L
        self.a = np.array([self.u[2], 0., -self.u[0]])
        self.y = np.array([0., 1., 0.])

    def pt(self, s, a=0., y=0.):
        return self.P+s*self.u+a*self.a+y*self.y

    def M(self, origin):
        return np.c_[self.a, self.y, self.u, origin]

    def cyl(self, r, s0, s1, seg=SEG):
        return md.Manifold.cylinder(s1-s0, r, r, seg).transform(self.M(self.pt(s0)))

    def block(self, lo, hi):       # lo/hi in (a, y, s) about the axis
        b = box(np.asarray(lo, float), np.asarray(hi, float))
        return b.transform(self.M(self.P))

    def rake(self):                # + = pivot aft of the top
        return math.degrees(math.atan2(self.P[0]-self.T[0], self.T[2]-self.P[2]))


def strap(A, a0, b0, w, t):
    """flat strap in the leg plane between (s,a) points a0 -> b0: in-plane width w, y thickness t, round ends."""
    p0, p1 = A.pt(a0[0], a0[1]), A.pt(b0[0], b0[1])
    c = md.Manifold.cylinder(t, w/2, w/2, 24).transform(np.array([[1., 0, 0, 0], [0, 0, 1, -t/2], [0, -1, 0, 0]]))
    return md.Manifold.batch_hull([c.translate(tuple(p0)), c.translate(tuple(p1))])


def y_cyl(c, r, y0, y1, seg=SEG):
    return G.cyl_y(c[0], c[2], r, y0, y1, seg)


def wheel(xa, z, yc, outer, kind, axle_y=None):
    """returns (charcoal tyre, alloy hub core). Profile: r from hub/2 to d/2, width w, rounded shoulders rs.
    Hub core r = hub/2 across the width minus the 0.20 recess on both faces (alloy backing >= 0.60)."""
    T = TYRE[kind]
    R0, R1, w, rs = T["hub"]/2, T["d"]/2, T["w"]/2, T["rs"]
    # u2 hub-lip fix: tyre starts at R0 on both faces (no charcoal over the hub face); R0-0.10 only inside the hub core
    prof = sh.box(R0, -w, R1-rs, w).union(sh.box(R0, -w+rs, R1, w-rs)).union(sh.box(R0-.10, -w+RECESS+.10, R0+.01, w-RECESS-.10))
    prof = prof.union(sh.Point(R1-rs, w-rs).buffer(rs, quad_segs=12)).union(sh.Point(R1-rs, -w+rs).buffer(rs, quad_segs=12))
    t = md.Manifold.revolve(G.cs(prof), 96).transform(np.array([[1., 0, 0, xa], [0, 0, 1, yc], [0, -1, 0, z]]))
    hub = G.cyl_y(xa, z, R0, yc-w+RECESS, yc+w-RECESS, 96)
    return t, hub


def bogie_parts(h, axles_local, beam_pivot=0.):
    """bogie frame: origin = pivot at the axle line, x along the beam (aft +), z normal. Returns (charcoal, alloy)."""
    C, A = [], []
    offs = OFF[h]
    for xa, off in zip(axles_local, offs):
        for s in (1, -1):
            t, hb = wheel(xa, 0., s*off, s, "main")
            C.append(t); A.append(hb)
        A.append(G.cyl_y(xa, 0., 1.10/2, -off, off, 48))
    x0, x1 = min(axles_local)-.55, max(axles_local)+.55
    A.append(box((x0, -BEAM_W/2, BEAM_Z0), (x1, BEAM_W/2, BEAM_Z0+BEAM_D)))   # u3: beam bottom above the axle bottom (starts on the axle bridges)
    for s in (1, -1):                                   # brake-rod rib 0.50 W x 0.20 raised on each beam side
        y0, y1 = (BEAM_W/2-.01, BEAM_W/2+.20) if s > 0 else (-BEAM_W/2-.20, -BEAM_W/2+.01)
        A.append(box((x0+.35, y0, BEAM_Z0+.40), (x1-.35, y1, BEAM_Z0+.90)))
    A.append(G.cyl_y(beam_pivot, BEAM_Z0+.45, .45, -.65, .65, 48))   # pivot trunnion boss (u3: r 0.45, bottom = beam bottom)
    return C, A, (x0, x1)


def unit(h, state):
    """right-hand unit, body frame. Returns dict(white, alloy, charcoal, info)."""
    W, A, C = [], [], []
    m = MEM[h]
    rc, rp, rg = m["cyl"]/2, m["pis"]/2, m["gland"]/2
    T = np.array(TENON[h], float)
    info = dict(unit=h, state=state)
    if h == "N":
        if state == "stand":
            st = STAND["N"]
            P = np.array([T[0]+(T[2]-st["pz"])*math.tan(math.radians(st["rake"])), 0., st["pz"]])
            top = T
        else:
            P = np.array([N6_NOSE_AXLE[0], 0., N6_NOSE_AXLE[1]])
            top = np.array([20.2999, 0., 15.90])          # N6 strut axis at the roof (rake +1.8 through the axle)
        Ax = Axis(P, top)
        # wheels + axle + fork boss
        for s in (1, -1):
            t, hb = wheel(P[0], P[2], s*NOSE_TY, s, "nose")
            C.append(t); A.append(hb)
        A.append(G.cyl_y(P[0], P[2], .40, -NOSE_TY, NOSE_TY, 48))
        A.append(G.cyl_y(P[0], P[2], .65, -1.04, 1.04, 48))
        axles = [P.tolist()]
    else:
        Y = TENON[h][1]
        if state == "stand":
            st = STAND[h]
            P = np.array([T[0]+(T[2]-st["pz"])*math.tan(math.radians(st["rake"])), Y, st["pz"]])
            top, trim = T, st["trim"]
            n = len(N6AX[h][0])
            sp = 6.80 if h == "BR" else 6.80
            loc = [-sp/2, sp/2] if n == 2 else [-sp, 0., sp]
            bp = 0.
        else:
            xs, za = N6AX[h]
            X = STRUT[h][0]
            P = np.array([X, Y, za])                        # N6 strut axis, vertical, meets the beam axis
            top, trim = np.array([X, Y, T[2]]), 0.
            loc = [x-X for x in xs]
            bp = 0.
        Ax = Axis(P, top)
        Cb, Ab, (bx0, bx1) = bogie_parts(h, loc, bp)
        Mb = np.c_[G.rot_y(trim), P]
        C += [c.transform(Mb) for c in Cb]
        A += [a.transform(Mb) for a in Ab]
        axles = [(G.rot_y(trim)@np.array([x, 0, 0])+P).tolist() for x in loc]
        info.update(trim=trim, beam=(bx0, bx1), loc=loc)
    sl = SL[h]
    # exposed piston: stand ruled; table = stand - extension along the axis (same cylinder length)
    if state == "stand":
        e = EXPOSED[h]
    else:
        Ts = np.array(TENON[h], float)
        st = STAND[h]
        Ps = np.array([Ts[0]+(Ts[2]-st["pz"])*math.tan(math.radians(st["rake"])), 0, st["pz"]])
        Ls = float(np.hypot(Ts[0]-Ps[0], Ts[2]-Ps[2]))
        e = EXPOSED[h]-(Ls-Ax.L)
    sg = sl+e
    zc = CUT[h]
    zc_cyl = zc+.05+(N_SEAT_DZ if h == "N" else 0.)
    s_top = (zc_cyl-Ax.P[2])/Ax.u[2]+1.2              # beyond the cut; clipped below
    clip = box((Ax.P[0]-30, -60, -5), (Ax.P[0]+30, 60, zc_cyl))
    # piston (alloy) from the pivot up into the cylinder; gland + cylinder (white)
    A.append(Ax.cyl(rp, 0., sg+.60))
    W.append(Ax.cyl(rg, sg, sg+.30))
    W.append(Ax.cyl(rc, sg+.30, s_top) ^ clip)
    # lower lug fitting (alloy) and torque links (alloy), apex aft
    lw, lt = LINK                                      # u2: R9 F2 thicken to 0.75 (u1 0.60/0.70 dropped by the slicer)
    a0 = rp+.20
    lo_s, up_s = sl-.20, sg+.15
    A.append(Ax.block((-rp*.6, -lt/2, sl-.55), (a0+lw/2, lt/2, sl)))
    A.append(Ax.block((rp, -lt/2, sg+.02), (a0+lw/2, lt/2, sg+.28)))
    Lst = (sl+EXPOSED[h])+.15-(sl-.20)             # stand lug separation (same links both sets)
    d_st = .85
    larm = math.hypot(Lst/2, d_st)
    sep = up_s-lo_s
    d = math.sqrt(max(larm**2-(sep/2)**2, 0.))
    apex = ((lo_s+up_s)/2, a0+d)
    A.append(strap(Ax, (lo_s, a0), apex, lw, lt))
    A.append(strap(Ax, apex, (up_s, a0), lw, lt))
    info.update(link_arm=larm, link_apex_offset=d, web_open=a0+d-lw/2-rp)
    # braces / stays / BTA / door / top
    shipped = load(G9/"parts"/("%s-leg.npz" % h))
    if h == "N":
        topm = shipped ^ box((10, -5, zc), (30, 5, 30))
        # u2 G-JOINT: flange aft corners clear the frozen P1 nose-bay walls; tenon tip -0.12 (roof); unit +N_SEAT_DZ
        topm = topm - box((20.66, .86, zc-1), (30, 5, 30)) - box((20.66, -5, zc-1), (30, -.86, 30))
        ztop = float(np.asarray(topm.bounding_box())[5])
        topm = (topm - box((10, -5, ztop-N_TIP), (30, 5, 30))).translate((0, 0, N_SEAT_DZ))   # shoulder 0.05 up = deposited land 15.95; axle stays
        W.append(topm)
        sb = (6.70-Ax.P[2])/Ax.u[2]
        W.append(G.rod(tuple(Ax.pt(sb)), NOSE_BRACE_END, .40))
        info["brace_root_s"] = sb
    elif h == "WR":
        X, Y = STRUT[h]
        topm = (shipped ^ box((120, 10, zc), (150, 40, 30))) - box((120, 25.852, zc-1), (150, 40, 30))
        # u2 G-JOINT: tenon (above the 14.30 shoulder) widened in y about its centre to W_TENON_Y (socket ~2.41)
        ten = topm ^ box((120, 10, TENON[h][2]+.001), (150, 40, 30))
        tb = np.asarray(ten.bounding_box()); yc0 = (tb[1]+tb[4])/2; f = W_TENON_Y/(tb[4]-tb[1])
        ten2 = ten.transform(np.array([[1., 0, 0, 0], [0, f, 0, yc0*(1-f)], [0, 0, 1, 0]]))
        topm = union([topm - box((120, 10, TENON[h][2]+.001), (150, 40, 30)), ten2])
        info["w_tenon_y"] = (float(tb[4]-tb[1]), W_TENON_Y)
        W.append(topm)
        # u3: self-supporting bottom edge in the print pose (trim 19 levelled): V from the cylinder contact C (x 134.9, z 6.7),
        # fore edge 28 deg and aft edge 66 deg in the body frame = >= 47 deg from the bed after levelling (no support between twins)
        cx = 134.9
        door = sh.Polygon([(132.5, 6.7+(cx-132.5)*math.tan(math.radians(28))), (cx, 6.7),
                           (136.5, 6.7+(136.5-cx)*math.tan(math.radians(66))), (136.5, 14.20), (132.5, 14.20)])
        W.append(G.prism_xz(door, 25.452, 26.252))
        info["door"] = [list(map(float, c)) for c in door.exterior.coords]
        # side stay (N6, inboard, Ø0.85) + its trimmed wing pad (shipped)
        # u3: stay ends 0.10 below the wing underside at its inboard end (no pad inside the wing; pad = rounded end)
        wz_s = skin_low(X, 19.5)-STAY_CLR-.425
        e0, e1 = np.array([X, 24.9, 7.5]), np.array([X, 19.5, 13.0])
        tt = (wz_s-e0[2])/(e1[2]-e0[2]); e2 = e0+(e1-e0)*min(tt, 1.)
        W.append(G.rod(tuple(e0), tuple(e2), .425) - wing_air().translate((0, 0, -STAY_CLR)))
        info["stay_end"] = e2.tolist()
        # forward drag brace Ø0.75: cylinder (z 9.2) -> wing underside - 0.20
        wx, wy = WING_PT[h]
        wz = skin_low(wx, wy)-.20
        sb = (9.2-Ax.P[2])/Ax.u[2]
        W.append(G.rod(tuple(Ax.pt(sb)), (wx, wy, wz), .375))
        info.update(brace_end=(wx, wy, wz))
    else:  # BR
        topm = shipped ^ box((120, 0, zc), (160, 20, 30))
        W.append(topm)
        bx, by = BELLY_PT[h]
        bz = skin_low(bx, by)-.20
        sb = (6.30-Ax.P[2])/Ax.u[2]
        r0 = Ax.pt(sb)
        B = np.array([bx, by, bz])
        mid = (r0+B)/2
        dvec = (B-r0)/np.linalg.norm(B-r0)
        nrm = np.array([dvec[2], 0, -dvec[0]])         # in-plane normal (aft-down side when the brace runs fwd-up)
        if nrm[2] > 0:
            nrm = -nrm
        K = mid+.25*nrm
        W.append(G.rod(tuple(r0), tuple(K), .375))
        W.append(G.rod(tuple(K), tuple(B), .375))
        W.append(G.cyl_y(K[0], K[2], .45, K[1]-.375, K[1]+.375, 32))
        info.update(brace_end=B.tolist(), knee=K.tolist())
    if h != "N":
        # BTA Ø0.65: forward face of the cylinder (s = sg + 0.90) -> beam front end top
        x0 = info["beam"][0]
        Mb = np.c_[G.rot_y(info["trim"]), Ax.P]
        be = Mb[:, :3]@np.array([x0+.25, 0, BEAM_D/2-.15])+Mb[:, 3]
        bt = Ax.pt(sg+.90, -(rc-.15))
        A.append(G.rod(tuple(be), tuple(bt), BTA_R))   # u2: R9 F2 0.75 (u1 0.65 dropped by the slicer)
        info["bta"] = (be.tolist(), bt.tolist())
    Wm, Am, Cm = union(W), union(A), union(C)
    full = union([Wm, Am, Cm])
    Am = Am-Wm
    Cm = Cm-Wm-Am
    info.update(P=Ax.P.tolist(), top=Ax.T.tolist(), L=Ax.L, rake_axis=Ax.rake(), s_gland=sg, exposed=e, s_lug=sl,
                axles=axles, cyl_len=float((zc-Ax.pt(sg+.30)[2])/Ax.u[2]), u=Ax.u.tolist())
    return dict(white=Wm, alloy=Am, charcoal=Cm, full=full, info=info)


def mirror(u):
    out = {k: (v.mirror((0, 1, 0)) if k != "info" else dict(v)) for k, v in u.items()}
    i = out["info"]
    for k in ("P", "top"):
        i[k] = [i[k][0], -i[k][1], i[k][2]]
    i["axles"] = [[a[0], -a[1], a[2]] for a in i["axles"]]
    return out


def print_frame(u):
    """beam level (rotate -trim about y through the pivot), treads on z 0, centred on x/y 0."""
    i = u["info"]
    trim = i.get("trim", 0.)
    P = np.array(i["P"])
    Rm = G.rot_y(-trim)
    M = np.c_[Rm, P-Rm@P]
    out = {k: u[k].transform(M) for k in ("white", "alloy", "charcoal")}
    allm = union(list(out.values()))
    bb = np.asarray(allm.bounding_box())
    off = (-(bb[0]+bb[3])/2, -(bb[1]+bb[4])/2, -bb[2])
    out = {k: v.translate(off) for k, v in out.items()}
    M2 = np.r_[np.c_[Rm, P-Rm@P], [[0, 0, 0, 1]]]
    T2 = np.eye(4); T2[:3, 3] = off
    return out, (T2@M2).tolist()


NAMES = {("WR", "R"): "WR", ("WR", "L"): "WL", ("BR", "R"): "BR", ("BR", "L"): "BL", ("N", "R"): "N"}


def main(out):
    out = Path(out)
    (out/"parts").mkdir(parents=True, exist_ok=False)
    (out/"print").mkdir()
    res = {}
    for state in ("stand", "table"):
        for h in ("N", "WR", "BR"):
            u = unit(h, state)
            for side in (("R",) if h == "N" else ("R", "L")):
                v = u if side == "R" else mirror(u)
                nm = "%s-%s" % (NAMES[(h, side)], state)
                allm = v["full"]
                nb = sum(p.volume() > 1e-3 for p in allm.decompose())
                if nb > 1:
                    print("  pieces", [round(p.volume(), 3) for p in allm.decompose()], [np.round(p.bounding_box(), 2).tolist() for p in allm.decompose() if p.volume() < 50])
                for k in ("white", "alloy", "charcoal"):
                    save(out/"parts"/("%s-%s.npz" % (nm, k)), v[k])
                save(out/"parts"/("%s.npz" % nm), allm)
                pf, M = print_frame(v)
                if TREAD_FLAT > 0:      # u4: cut the treads flat in the print frame (bed/table side), body-frame parts cut identically
                    Mi = np.linalg.inv(np.asarray(M))
                    keep = md.Manifold.cube((400, 400, 400)).translate((-200, -200, TREAD_FLAT))
                    pf["charcoal"] = pf["charcoal"] ^ keep
                    v = dict(v); v["charcoal"] = v["charcoal"] ^ keep.transform(Mi[:3])
                    pf = {k: mm.translate((0, 0, -TREAD_FLAT)) for k, mm in pf.items()}
                    M = np.asarray(M); M[2, 3] -= TREAD_FLAT; M = M.tolist()
                    for k in ("white", "alloy", "charcoal"):
                        save(out/"parts"/("%s-%s.npz" % (nm, k)), v[k])
                    allm = union([v["white"], v["alloy"], v["charcoal"]]); save(out/"parts"/("%s.npz" % nm), allm)
                    nb = sum(p.volume() > 1e-3 for p in allm.decompose())
                for k, mm in pf.items():
                    save(out/"print"/("%s-%s.npz" % (nm, k)), mm)
                inf = dict(v["info"]); inf.update(bodies=nb, vol={k: v[k].volume() for k in ("white", "alloy", "charcoal")},
                                                  print_M=M, bbox=np.asarray(allm.bounding_box()).tolist(),
                                                  print_bbox=np.asarray(union(list(pf.values())).bounding_box()).tolist())
                res[nm] = inf
                print(nm, "bodies", nb, "P", np.round(inf["P"], 3), "rake %.2f" % inf["rake_axis"], "exposed %.3f" % inf["exposed"],
                      "cyl %.3f" % inf["cyl_len"], "web %.2f" % inf["web_open"], "vol", {k: round(x, 2) for k, x in inf["vol"].items()},
                      "print bbox", np.round(inf["print_bbox"], 2).tolist(), flush=True)
    (out/"units.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main(sys.argv[1])
