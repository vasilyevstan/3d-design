# N14 S4 deposited additions, exec'd at the end of n14_s4_gates.py (shares its namespace: OUT, part, dep, layers_of, to_print, res,
# emit, pf, neg, AX, CAD, STROKE, np, math, sh, Point, json). Inputs besides the run: OUT/pivot/pivot12.out (N12 code-of-record pivot
# gates on this run's deposits), the S1 CAD dir (N14_S1, env) for the CAD datums (D1 gland / yoke top / foot face), n14_readers.
import os as _os
import re as _re
import n14_readers as RD

S1 = Path(_os.environ.get("N14_S1", "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n14/gear/s1"))
S1J = json.loads((S1 / "s1-gates.json").read_text())
R6 = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n13/gear/g8b/run6")
HANDS = ("WR", "WL", "BR", "BL")
DR_LIM = dict(W=(2.95, 3.40), B=(2.80, 3.20))
CH_LIM = dict(W=(3.45, 3.85), B=(3.55, 3.90))
FOOT = dict(W=6.349, B=6.322)            # A3 boss top / foot face (Z_J - 0.605)
RODD = dict(W=1.49, B=1.43)
ALW = dict(W=0.539, B=0.509)             # A3 joint allowance (deg)
COCK = 2.381
BEDW = dict(W=0.52, B=0.57)            # A3 CAD bed-side socket walls


def _contains(poly, q, xb, yb, zb):
    p = to_print(q, np.array([xb, yb, zb]))
    return poly.contains(Point(p[0], p[1]))


def _fork_layers(plate, nm):
    q = part[(plate, nm + "-fork")]
    M = np.array(q["print_to_body"])
    out = []
    for (z, h), poly in sorted(layers_of(plate, nm + "-fork").items()):
        yb = float((M @ np.r_[0.0, 0.0, z - h / 2, 1.0])[1])   # fork prints with body Y vertical (N12 lower pose)
        out.append((z, h, yb, poly))
    return q, out


def _yaxis(nm):
    g = nm[0]
    return (1 if nm[1] == "R" else -1) * AX[g][1]


# ------------------------------------------------------------------ G-DROP / G-CHROME on the deposit
for nm in HANDS:
    g = nm[0]
    st = res[nm]["stroke"]
    d1 = S1J[nm]["d1"]
    static = d1["gland"] - d1["yoke"]
    ch = static + st
    emit("GATE G-DROP %s deposited (Q1 travel = deposited stroke): %.3f %s [%.2f, %.2f]" % (nm, st, pf(DR_LIM[g][0] <= st <= DR_LIM[g][1]),
                                                                                       *DR_LIM[g]))
    emit("GATE G-CHROME %s deposited: static %.3f (CAD gland - yoke top; both are CAD-exact faces of printed parts) + deposited travel "
         "%.3f = %.3f %s [%.2f, %.2f]" % (nm, static, st, ch, pf(CH_LIM[g][0] <= ch <= CH_LIM[g][1]), *CH_LIM[g]))
    res[nm].update(drop_dep=st, chrome_dep=ch)
    for lab, v in (("zero stroke", 0.0), ("N13 deposited %s" % ("W 2.761" if g == "W" else "B 2.400"), 2.761 if g == "W" else 2.400),
                   ("high plant floor %s" % ("-0.50" if g == "W" else "-0.20"), st + (0.50 if g == "W" else 0.20))) + (
                      (("W 2.70", 2.70),) if g == "W" else ()):
        emit("CONTROL G-DROP %s %s: %.3f -> %s" % (nm, lab, v, neg(not (DR_LIM[g][0] <= v <= DR_LIM[g][1]))))

# ------------------------------------------------------------------ G-JOINT-SEAT deposited (fork socket on G1A, pin on the G1A rod)
for nm in HANDS:
    g = nm[0]
    zt = FOOT[g]
    xs, ys = AX[g][0], _yaxis(nm)
    q, L = _fork_layers("G1A", nm)
    zs = np.arange(zt - 0.12, zt - 0.881, -0.02)
    void = []                          # layers where the socket line is open
    xw = []                            # in-layer socket width along X and the two X walls
    for z, h, yb, poly in L:
        if abs(yb - ys) > 0.60:
            continue
        op = [zb for zb in zs if not _contains(poly, q, xs, yb, zb)]
        if not op:
            continue
        void.append((z, h, yb, any(not (zt - 0.64 <= zb <= zt - 0.28) for zb in op)))
        for zb in zs:
            xx = np.arange(-1.60, 1.601, 0.005)
            inside = np.array([_contains(poly, q, xs + x, yb, zb) for x in xx])
            if inside[len(xx) // 2]:
                continue
            i = len(xx) // 2
            a = i
            while a > 0 and not inside[a - 1]:
                a -= 1
            b = i
            while b < len(xx) - 1 and not inside[b + 1]:
                b += 1
            wa = 0.0
            k = a - 1
            while k >= 0 and inside[k]:
                wa += 0.005; k -= 1
            wb = 0.0
            k = b + 1
            while k < len(xx) and inside[k]:
                wb += 0.005; k += 1
            xw.append((yb, zb, xx[b] - xx[a] + 0.005, wa, wb))
    if not void:
        emit("GATE G-JOINT-SEAT %s deposited: no socket void found -> FAIL" % nm)
        continue
    zl = [z - h for z, h, yb, ob in void]
    zh = [z for z, h, yb, ob in void]
    top_paddle = max(z for z, h, yb, poly in L if _contains(poly, q, xs - 1.0, yb, zt - 0.30) or _contains(poly, q, xs + 1.0, yb, zt - 0.30))
    wall_bed = min(zl)                 # print bed (z 0) to the bottom of the first open layer
    wall_top = top_paddle - max(zh)    # top of the last open layer to the paddle top (includes the groove layers)
    vspan = max(zh) - min(zl)
    xwid = np.array([w[2] for w in xw])
    # bore only (outside the groove band, socket depth 0.30-0.60 below the relief): vertical span of open layers and max X chord
    GB = (zt - 0.64, zt - 0.28)        # CAD groove Ø0.86 spans zt-0.32..zt-0.60 (measured on the S1 fork), bore Ø0.76 elsewhere
    bore = [w for w in xw if not (GB[0] <= w[1] <= GB[1])]
    bz = [(z, h) for z, h, yb, ob in void if ob]
    bvspan = (max(z for z, h in bz) - min(z - h for z, h in bz)) if bz else float("nan")
    bchord = max(w[2] for w in bore) if bore else float("nan")
    wx = min(min(w[3], w[4]) for w in xw)
    sock_d = min(bvspan, bchord)
    # pin on the rod (G1A, inverted: pin at the top of the print; its section is the in-layer circle)
    qr = part[("G1A", nm + "-rod")]
    Mr = np.array(qr["print_to_body"])
    pins = []
    for (z, h), poly in layers_of("G1A", nm + "-rod").items():
        zb = float((Mr @ np.r_[0.0, 0.0, z - h / 2, 1.0])[2])
        if zt - 0.78 <= zb <= zt - 0.02:
            ap = to_print(qr, np.array([xs, ys, zb]))
            for gm in getattr(poly, "geoms", [poly]):
                if gm.buffer(0.02).contains(Point(ap[0], ap[1])):
                    b = gm.bounds
                    pins.append(max(b[2] - b[0], b[3] - b[1]))
    pin_d = max(pins) if pins else float("nan")
    res[nm].update(sock_wall_bed=wall_bed, sock_wall_top=wall_top, sock_wall_x=wx, sock_d_dep=sock_d, pin_d_dep=pin_d,
                   sock_vspan=vspan, sock_bore_vspan=bvspan, sock_bore_chord=bchord, sock_layers=len(void))
    walls = min(wall_bed, wall_top, wx)
    emit("READ G-JOINT-SEAT %s deposited socket: %d open layers (span %.3f incl. groove, chord max %.3f); bore: vertical span %.3f, "
         "X chord max %.3f; walls bed %.3f, top %.3f, X min %.3f; pin max %.3f over %d layers" % (
             nm, len(void), vspan, xwid.max(), bvspan, bchord, wall_bed, wall_top, wx, pin_d, len(pins)))
    emit("GATE G-JOINT-SEAT %s deposited walls: min %.3f %s (>= 0.45)" % (nm, walls, pf(walls >= 0.45)))
    res[nm]["_cl"] = (sock_d, pin_d)
    # amend2 P3: the 0.10 shift (below the 0.12 layer quantum) and the scaled control are retired; the control is a 2-layer
    # shift: the socket 0.24 toward the bed (two open layers move down by one layer pair) -> bed wall - 0.24, must read <= 0.40
    emit("CONTROL G-JOINT-SEAT %s socket 0.24 toward the bed (amend2 P3, 2 layers): wall %.3f -> %s (must read <= 0.40)" % (
        nm, wall_bed - 0.24, neg(wall_bed - 0.24 <= 0.40)))
    res[nm]["sock_walls_min"] = walls

# ------------------------------------------------------------------ deposited land pair -> alpha (D4 seat, the frozen reader)
for nm in HANDS:
    g = nm[0]
    zt = FOOT[g]
    xs, ys = AX[g][0], _yaxis(nm)
    q, L = _fork_layers("G1A", nm)
    pts = []
    for z, h, yb, poly in L:
        if abs(yb - ys) > RODD[g] / 2:
            continue
        for sx in (-1, 1):
            for x in np.arange(0.70, 1.2501, 0.05):
                top = None
                for zb in np.arange(zt + 0.15, zt - 0.15, -0.0025):
                    if _contains(poly, q, xs + sx * x, yb, zb):
                        top = zb
                        break
                if top is not None:
                    pts.append((sx * x, yb - ys, top - zt))
    P = np.array(pts)
    try:
        s = RD.seat(P, 1.80, 0.0)
    except ValueError as e:
        s = dict(alpha_pitch=float("nan"), alpha_roll=float("nan"), z0=float("nan"), n_support=0)
        emit("READ D4 %s deposited: %s" % (nm, e))
    res[nm]["alpha_dep"] = s
    dl = [P[P[:, 0] < 0][:, 2].max(), P[P[:, 0] > 0][:, 2].max()] if len(P) else [float("nan")] * 2
    emit("GATE D4 seat %s deposited land pair (%d pts over %d layers): tops %.4f / %.4f (diff %.4f), alpha_pitch %.3f, alpha_roll %.3f "
         "-> %s (<= %.3f)" % (nm, len(P), len(set(P[:, 1])) if len(P) else 0, dl[0], dl[1], dl[1] - dl[0], s["alpha_pitch"], s["alpha_roll"],
                             pf(abs(s["alpha_pitch"]) <= ALW[g]), ALW[g]))
    if len(P):
        Pw = P.copy(); Pw[:, 2] += 0.070 * (Pw[:, 0] + 0.975) / 1.95
        k2 = RD.seat(Pw, 1.80, 0.0)["alpha_pitch"]
        emit("CONTROL D4 %s 0.070 wedge planted on the deposited land pair: alpha %.3f -> %s" % (nm, k2, neg(abs(k2) > ALW[g])))
        res[nm]["k2_dep"] = k2

# ------------------------------------------------------------------ G-JOINT-SEAT pin clearance (deposited socket, pin and seat alpha)
for nm in HANDS:
    if "_cl" not in res[nm] or "alpha_dep" not in res[nm]:
        emit("GATE G-JOINT-SEAT %s pin clearance: inputs missing -> FAIL" % nm)
        continue
    sd, pd = res[nm].pop("_cl")
    al = abs(res[nm]["alpha_dep"]["alpha_pitch"])
    cl = (sd - pd) / 2 - 0.80 * math.tan(math.radians(al))
    res[nm]["pin_cl_dep"] = cl
    res[nm]["pin_float"] = max(0.0, (sd - pd) / 2)     # amend2 P4a/P5: lateral float of the foot on the pin (worst case)
    emit("GATE G-JOINT-SEAT %s pin clearance deposited: (socket %.3f - pin %.3f)/2 - 0.80 tan(alpha %.3f) = %.3f %s (>= 0.02)" % (
        nm, sd, pd, al, cl, pf(cl >= 0.02)))
    c0 = (0.62 - pd) / 2 - 0.80 * math.tan(math.radians(al))
    emit("CONTROL G-JOINT-SEAT %s socket 0.62 on the deposited pin: %.3f -> %s" % (nm, c0, neg(c0 < 0.02)))
    c1 = (sd - 0.14 - pd) / 2 - 0.80 * math.tan(math.radians(al))
    emit("CONTROL G-JOINT-SEAT %s deposited socket -0.14: %.3f -> %s" % (nm, c1, neg(c1 < 0.02)))

# ------------------------------------------------------------------ deposited stop sectors (pivot12.out, N12 code of record)
PV = (OUT / "pivot/pivot12.out")
SECD = {}
if PV.exists():
    for ln in PV.read_text().splitlines():
        m = _re.match(r"GATE G-STOP (\w\w) (PASS|FAIL) .*sector -30\.\.\+30 hang ([\d.]+)\.\.([\d.]+)", ln)
        if m:
            SECD[m.group(1)] = (float(m.group(3)), float(m.group(4)), m.group(2))
for nm in HANDS:
    if nm not in SECD:
        emit("GATE G-STOP-SECTOR %s deposited: no pivot12 G-STOP line -> FAIL" % nm)
        continue
    lo, hi, st = SECD[nm]
    band = (17.5, 19.5) if nm[0] == "W" else (11.0, 13.0)
    ok = band[0] <= lo and hi <= band[1]
    c = (lo + hi) / 2
    emit("GATE G-STOP-SECTOR %s deposited (pivot12 G-STOP %s): %.2f..%.2f %s [%.1f, %.1f]; centre %.3f%s" % (
        nm, st, lo, hi, pf(ok and st == "PASS"), *band, c,
        "" if nm[0] == "W" else " %s (12.00 +- 0.05)" % pf(abs(c - 12.0) <= 0.05)))
    res[nm]["sector_dep"] = (lo, hi)
    if nm[0] == "B":
        emit("CONTROL G-STOP-SECTOR %s sector +1.10 deg: %.2f..%.2f -> %s" % (nm, lo + 1.1, hi + 1.1, neg(hi + 1.1 > 13.0 or abs(c + 1.1 - 12) > 0.05)))

# ------------------------------------------------------------------ G-ATT on the deposit (D3 reach with the deposited sector and alpha)
for nm in ("WR", "WL"):
    if nm not in SECD or "alpha_dep" not in res[nm]:
        emit("GATE G-ATT %s deposited: inputs missing -> FAIL" % nm)
        continue
    sec = SECD[nm][:2]
    a = abs(res[nm]["alpha_dep"]["alpha_pitch"])
    lo0, hi0, _ = RD.reach_env(sec, cock=COCK, alpha=0.0)
    lo, hi, cs = RD.reach_env(sec, cock=COCK, alpha=a)
    emit("GATE G-ATT %s deposited (D3, %d cases): no-joint %.3f..%.3f (centre %.3f; %s 8.50 +- 0.05); alpha %.3f -> %.3f..%.3f %s [5, 12]" % (
        nm, len(cs), lo0, hi0, (lo0 + hi0) / 2, pf(abs((lo0 + hi0) / 2 - 8.5) <= 0.05), a, lo, hi, pf(lo >= 5.0 and hi <= 12.0)))
    res[nm].update(att_dep=(lo, hi), att0_dep=(lo0, hi0))
    lk, hk, _ = RD.reach_env((17.698, 18.106), cock=2.308, alpha=0.935, pad_shift=0.38)
    emit("CONTROL G-ATT K1 %s stale run6 (g8b inputs): %.3f..%.3f -> %s" % (nm, lk, hk, neg(lk < 5.0 or hk > 12.0)))
    l2, h2, _ = RD.reach_env(sec, cock=COCK, alpha=abs(res[nm].get("k2_dep", 0.0)))
    emit("CONTROL G-ATT K2 %s 0.070 wedge (deposited seat): %.3f..%.3f -> %s" % (nm, l2, h2, neg(l2 < 5.0 or h2 > 12.0)))
    l3, h3, _ = RD.reach_env(sec, cock=COCK, alpha=0.0, pad_shift=0.90)
    emit("CONTROL G-ATT K3 %s pad sector +0.90: %.3f..%.3f -> %s" % (nm, l3, h3, neg(l3 < 5.0 or h3 > 12.0)))
    l4, h4, _ = RD.reach_env(sec, cock=COCK, alpha=0.0, pad_shift=-1.00)
    emit("CONTROL G-ATT K4 %s pad sector -1.00: %.3f..%.3f -> %s" % (nm, l4, h4, neg(l4 < 5.0 or h4 > 12.0)))

# ------------------------------------------------------------------ G-CLOCK fixture datum on the deposit (foot X-ends vs boss X-ends)
for nm in HANDS:
    g = nm[0]
    zt = FOOT[g]
    xs, ys = AX[g][0], _yaxis(nm)
    q, L = _fork_layers("G1A", nm)
    ext = []
    for z, h, yb, poly in L:
        if abs(yb - ys) > RODD[g] / 2:
            continue
        for sx in (-1, 1):
            e = None
            for x in np.arange(1.45, 1.0, -0.0025):
                if _contains(poly, q, xs + sx * x, yb, zt - 0.05):
                    e = x
                    break
            if e is not None:
                ext.append((sx, yb, e))
    qr = part[("G1A", nm + "-rod")]
    Mr = np.array(qr["print_to_body"])
    fx = []
    for (z, h), poly in layers_of("G1A", nm + "-rod").items():
        zb = float((Mr @ np.r_[0.0, 0.0, z - h / 2, 1.0])[2])
        if zt + 0.01 <= zb <= zt + 0.10:
            for sx in (-1, 1):
                for x in np.arange(1.45, 1.0, -0.0025):
                    if _contains(poly, qr, xs + sx * x, ys, zb):
                        fx.append((sx, x))
                        break
    if not ext or not fx:
        emit("GATE G-CLOCK %s deposited datum: missing layers -> FAIL" % nm)
        continue
    bx = {sx: np.array([e for s_, yb, e in ext if s_ == sx]) for sx in (-1, 1)}
    fxx = {sx: max(x for s_, x in fx if s_ == sx) for sx in (-1, 1)}
    ins = [bx[sx].mean() - fxx[sx] for sx in (-1, 1)]
    emit("READ G-CLOCK %s deposited datum: boss X-end mean %.3f / %.3f, foot X-end %.3f / %.3f -> insets %.3f / %.3f (flush within 0.05 "
         "is the fixture setting); the fork-to-rod yaw is read in the fixture before glue (<= 1.00)" % (
             nm, bx[-1].mean(), bx[1].mean(), fxx[-1], fxx[1], ins[0], ins[1]))
    res[nm].update(clock_insets_dep=ins)

# ------------------------------------------------------------------ G-CLOCK (amend2 P4): foot axis vs deposited land line
CLOCK_FIX = 0.0    # amend2 P4a: G-CLOCK is the part term only; the 1.15 deg assembly term is judged by G-JOINT-VIS (px)
for nm in HANDS:
    g = nm[0]
    zt = FOOT[g]
    xs, ys = AX[g][0], _yaxis(nm)
    qr = part[("G1A", nm + "-rod")]
    Mr = np.array(qr["print_to_body"])
    Lr = layers_of("G1A", nm + "-rod")
    big = [k for k in sorted(Lr) if Lr[k].area > 1.5]          # foot section (the pin above it is ~0.3 mm2)
    if not big:
        emit("GATE G-CLOCK %s deposited: no foot layer -> FAIL" % nm)
        continue
    kf = big[-1]                                               # last printed foot layer = the foot face (rod prints head-down)
    fp = Lr[kf]
    bx_, by_, ex_, ey_ = fp.bounds
    gx, gy = np.meshgrid(np.arange(bx_, ex_, 0.01), np.arange(by_, ey_, 0.01))
    gp = np.c_[gx.ravel(), gy.ravel()]
    gp = gp[sh.contains_xy(fp, gp[:, 0], gp[:, 1])]
    pb = gp @ Mr[:2, :2].T + Mr[:2, 3]                         # print XY -> body XY (rod map is a pure flip about Y)
    ev, evec = np.linalg.eigh(np.cov((pb - pb.mean(0)).T))
    a = evec[:, 1]
    th_f = (math.degrees(math.atan2(a[1], a[0])) + 90.0) % 180.0 - 90.0
    Lfoot = float(pb[:, 0].max() - pb[:, 0].min())
    q, L = _fork_layers("G1A", nm)
    cen = {-1: [], 1: []}
    for z, h, yb, poly in L:
        if abs(yb - ys) > RODD[g] / 2:
            continue
        for sx in (-1, 1):
            for x in np.arange(0.70, 1.2501, 0.025):
                for zb in np.arange(zt - 0.0125, zt - 0.15, -0.025):
                    if _contains(poly, q, xs + sx * x, yb, zb):
                        cen[sx].append((sx * x, yb - ys))
    if not cen[-1] or not cen[1]:
        emit("GATE G-CLOCK %s deposited: land perimeters missing -> FAIL" % nm)
        continue
    c0, c1 = np.mean(cen[-1], 0), np.mean(cen[1], 0)
    th_l = math.degrees(math.atan2(c1[1] - c0[1], c1[0] - c0[0]))
    yaw = abs(th_f - th_l)
    res[nm].update(clock_dep=dict(foot_axis=th_f, land_line=th_l, yaw=yaw, foot_len=Lfoot, foot_layer=list(kf)))
    fx = CLOCK_FIX(Lfoot) if callable(CLOCK_FIX) else CLOCK_FIX
    if fx is None:
        emit("READ G-CLOCK %s deposited: foot layer %s (L %.3f) axis %.3f deg, land line %.3f deg (X-end centroids %.3f,%.3f / %.3f,%.3f) "
             "-> yaw %.3f deg; fixture term not ruled -> gate not judged" % (nm, kf, Lfoot, th_f, th_l, *c0, *c1, yaw))
        continue
    emit("GATE G-CLOCK %s deposited (P4/P4a part term): foot axis %.3f vs land line %.3f -> yaw %.3f + %.3f = %.3f %s (<= 1.00)" % (
        nm, th_f, th_l, yaw, fx, yaw + fx, pf(yaw + fx <= 1.00)))
    emit("CONTROL G-CLOCK %s foot rotated 2.0 deg: %.3f -> %s" % (nm, yaw + 2.0 + fx, neg(yaw + 2.0 + fx > 1.00)))

# ------------------------------------------------------------------ G-JOINT-VIS (amend2 P4a + P5): deposited table-set assembly
# Pose of the glued fork relative to CAD, about the seat point S (rod axis at the foot face): roll 0 (set by the table, P5),
# pitch = D4 deposited alpha_pitch, yaw about the rod axis = G-CLOCK part term + 1.15 deg assembly term (P4a, one-sided worst),
# plus the foot float on the pin (deposited (socket - pin)/2, X and Y, worst signs). The bogie pivot axle (eye) moves by d.
# Read on the owner camera (A6, Stand scene M_bw) and the 5 photo cameras: in-view-plane offset <= 0.10 mm and projected <= 0.5 px.
_R14 = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n14")
_A6 = json.loads((Path(_os.environ.get("N14_S1", str(_R14 / "gear/s1"))) / "cam/owner_n14_cam_a6.json").read_text())
_AUD = json.loads((_R14 / "critic/n12_audit.json").read_text())["scenes"]["Stand"]
_MBW = np.array(_AUD["M_bw"])
_PH = json.loads((_R14 / "critic/photo_cams_5.json").read_text())
FORK_DY = dict(W=-0.50, B=-0.60)                                   # A9, from the N12 lower
EYE_X = dict(W=169.975, B=186.355)
ASSY_YAW = 1.15                                                    # P4a assembly term (deg), one-sided worst case


def _cams():
    out = []
    Mo = np.array(_A6["cam_world_matrix"])
    out.append(("owner-A6", Mo, float(_A6["f_px"]), True))
    for k, c in _PH.items():
        out.append((k, np.array(c["cam_body_matrix"]), float(c["f_px"]), False))
    return out


def _proj(M, f, p):
    q = np.linalg.inv(M) @ np.r_[p, 1.0]
    return f * np.array([q[0], q[1]]) / -q[2], -q[2]


def _vis(nm, E, d):
    """worst camera: (px, in-plane mm, cam) of the eye move d at the display-pose eye E (body)"""
    worst = (0.0, 0.0, "")
    for cn, M, f, world in _cams():
        P0 = (_MBW @ np.r_[E, 1.0])[:3] if world else E
        dd = (_MBW[:3, :3] @ d) if world else d
        u0, z0 = _proj(M, f, P0)
        u1, _ = _proj(M, f, P0 + dd)
        px = float(np.linalg.norm(u1 - u0))
        v = P0 - M[:3, 3]; v = v / np.linalg.norm(v)
        ip = float(np.linalg.norm(dd - (dd @ v) * v))
        if (px, ip) > worst[:2]:
            worst = (px, ip, cn)
    return worst


def _rot(ax, deg):
    c, s_ = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    if ax == "x":
        return np.array([[1, 0, 0], [0, c, -s_], [0, s_, c]])
    if ax == "y":
        return np.array([[c, 0, s_], [0, 1, 0], [-s_, 0, c]])
    return np.array([[c, -s_, 0], [s_, c, 0], [0, 0, 1]])


def _eye_move(nm, yaw, pitch, roll, fl):
    g = nm[0]; sg = 1 if nm[1] == "R" else -1
    S = np.array([AX[g][0], sg * AX[g][1], FOOT[g] - STROKE[g]])
    E = np.array([EYE_X[g], sg * (abs(_AUD["hands"][nm]["axles_body"][0][1]) + FORK_DY[g]), 3.50 - STROKE[g]])
    best = None
    for sy in (-1, 1):
        for fx in (-1, 1):
            for fy in (-1, 1):
                R = _rot("z", sy * yaw) @ _rot("y", pitch) @ _rot("x", roll)
                d = R @ (E - S) + S - E + np.array([fx * fl, fy * fl, 0.0])
                w = _vis(nm, E, d)
                if best is None or w[:2] > best[0][:2]:
                    best = (w, d)
    return E, best


for nm in HANDS:
    r = res[nm]
    if "clock_dep" not in r or "alpha_dep" not in r or "pin_float" not in r:
        emit("GATE G-JOINT-VIS %s table-set: inputs missing -> FAIL" % nm)
        continue
    yaw = r["clock_dep"]["yaw"] + ASSY_YAW
    pit = r["alpha_dep"]["alpha_pitch"]
    fl = r["pin_float"]
    E, ((px, ip, cn), d) = _eye_move(nm, yaw, pit, 0.0, fl)
    ok = ip <= 0.10 and px <= 0.5
    r["joint_vis"] = dict(yaw=yaw, pitch=pit, float=fl, d=d.tolist(), px=px, inplane=ip, cam=cn)
    emit("GATE G-JOINT-VIS %s deposited table-set (P4a/P5): yaw %.3f (part %.3f + 1.15) pitch %.3f roll 0 (table) pin float %.3f -> "
         "eye move |d| %.4f mm; worst camera %s: in-plane %.4f mm (<= 0.10), %.3f px (<= 0.5) -> %s" % (
             nm, yaw, r["clock_dep"]["yaw"], pit, fl, float(np.linalg.norm(d)), cn, ip, px, pf(ok)))
    _, ((pxc, ipc, cnc), _) = _eye_move(nm, 3.0, pit, 0.0, fl)
    emit("CONTROL G-JOINT-VIS %s total yaw 3.0 deg: worst %s %.3f px, in-plane %.4f -> %s" % (
        nm, cnc, pxc, ipc, neg(pxc >= 0.5 or ipc > 0.10)))
    if nm[0] == "B":
        _, ((pxr, ipr, cnr), dr) = _eye_move(nm, yaw, pit, 2.79 * (1 if nm[1] == "R" else -1), fl)
        emit("CONTROL G-JOINT-VIS %s glued at the free-seat roll 2.79 deg (P5): lateral %.4f, worst %s %.3f px, in-plane %.4f -> %s" % (
            nm, abs(dr[1]), cnr, pxr, ipr, neg(pxr > 0.5 or ipr > 0.10)))

(OUT / "s4-gates.json").write_text(json.dumps(res, indent=1, default=float))
(OUT / "gate-lines-s4.txt").write_text("\n".join(LINES) + "\n")
nf = sum(1 for x in LINES if x.startswith("GATE") and " FAIL" in x and "N12-candidate" not in x and "fallback bound" not in x)
nb = sum(1 for x in LINES if "BROKEN" in x)
emit("SUMMARY S4 gate lines with FAIL (excl. N12-candidate and info bounds): %d; broken controls: %d" % (nf, nb))
(OUT / "gate-lines-s4.txt").write_text("\n".join(LINES) + "\n")
