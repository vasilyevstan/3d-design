"""dispute6 rows and controls for the c7 T4 packet (§2-§5, §7, §8; §6 is in c7report.topo). Called by c7report.sec_d6 with the
report module (row / ctl / NOTES / DISPUTES). Reads c7d6.py outputs ($P/work/d6_*), c7corner.py receipts (S7/score_r/<cand>.json)
and the G-TRANS profiles (c7trans.py)."""
import json, math
import numpy as np
import c7packet as K
import c7d6 as D6
import c7trans as TR
from c7geom import GEOM, X_EDGE

F, XO = K.F, K.XO
G = K.G
SC = K.S7 / "score_r"
CAPS = {"pick3": ((2453, 1180), 0.3889), "pick4": ((2438, 1190), 0.3761)}
CAP_RAD, CAP_H = 0.462119, 1.094914


def sc(c):
    return json.loads((SC / f"{c}.json").read_text())


def segs(tag, side, dep, n):
    S = np.array(D6.res(tag)["sect"][f"{side}|{dep}|{{L}} {n}"], float).reshape(-1, 4)
    return np.column_stack([(S[:, 0] - XO) / F, S[:, 1] / F, (S[:, 2] - XO) / F, S[:, 3] / F])   # design xz


def seg_dist(p, S):
    a, b = S[:, :2], S[:, 2:]; d = b - a; L2 = (d * d).sum(1); L2[L2 == 0] = 1e-30
    t = np.clip(((p - a) * d).sum(1) / L2, 0, 1); q = a + t[:, None] * d
    return float(np.sqrt(((q - p) ** 2).sum(1)).min())


def inside(p, S):
    """even-odd point-in-polygon on a segment soup (closed section)."""
    a, b = S[:, :2], S[:, 2:]; c = (a[:, 1] > p[1]) != (b[:, 1] > p[1])
    with np.errstate(divide="ignore", invalid="ignore"):
        xi = a[:, 0] + (p[1] - a[:, 1]) * (b[:, 0] - a[:, 0]) / (b[:, 1] - a[:, 1])
    return bool((c & (xi > p[0])).sum() % 2)


def corner_geom(tag, side, dep, Gx=None, fixed_dx=None):
    """chord sag on the door's corner arc and the signed polygon kerf at chord midpoints, both joins and the vertical end."""
    Gx = Gx or G
    D = segs(tag, side, dep, "rear door skin"); Sl = segs(tag, side, dep, "quarter sliver"); Q = segs(tag, side, dep, "rear quarter")
    FX = np.vstack([Sl, Q])
    if fixed_dx is not None:                     # synthetic control: the whole fixed side (sliver + quarter) moved aft by fixed_dx
        FX = FX + np.array([fixed_dx, 0.0, fixed_dx, 0.0])
    c = np.array([Gx["cx"], Gx["zc"]]); rc = Gx["rc"]
    a0, a1 = math.radians(Gx["a_cnr"]) - 1e-3, 1e-3
    def on_arc(P):
        v = P - c; r = np.hypot(v[:, 0], v[:, 1]); t = np.arctan2(v[:, 1], v[:, 0])
        return (np.abs(r - rc) < 0.02) & (t >= a0) & (t <= a1)
    m = on_arc(D[:, :2]) & on_arc(D[:, 2:])
    A = D[m]
    sag = []
    for s in A:
        mid = (s[:2] + s[2:]) / 2; rv = (np.hypot(*(s[:2] - c)) + np.hypot(*(s[2:] - c))) / 2
        sag.append((rv - float(np.hypot(*(mid - c))), float(max(s[0], s[2])), mid))
    term = [x[0] for x in sag if x[1] >= X_EDGE - 0.03]; rest = [x[0] for x in sag if x[1] < X_EDGE - 0.03]
    kerf = []
    for x in sag:
        d = seg_dist(x[2], FX); kerf.append(-d if inside(x[2], FX) else d)
    P = np.vstack([A[:, :2], A[:, 2:]]) if len(A) else np.zeros((0, 2))
    joins = {}
    if len(P):
        t = np.arctan2(P[:, 1] - c[1], P[:, 0] - c[0])
        for nm, j in (("tangent join", int(np.argmin(t))), ("vertical join", int(np.argmax(t)))):
            d = seg_dist(P[j], FX); joins[nm] = -d if inside(P[j], FX) else d
    # vertical end: door edge points at x 38.6, z_c <= z < z_face -> kerf to the fixed faces
    V = np.vstack([D[:, :2], D[:, 2:]])
    zf = Gx.get("z_face", Gx["zc"] + 0.11)
    mv = (np.abs(V[:, 0] - X_EDGE) < 0.003) & (V[:, 1] >= Gx["zc"] - 1e-4) & (V[:, 1] < zf)
    vert = [seg_dist(p, FX) for p in V[mv]]
    return {"n_chords": int(len(A)), "sag_term": max(term) if term else None, "sag_rest": max(rest) if rest else None,
            "kerf_mid": [min(kerf), max(kerf)] if kerf else None, "joins": joins, "vert": [min(vert), max(vert)] if vert else None,
            "n_vert": int(mv.sum())}


def ray_hits(S, c, u):
    """exact ray/segment intersections from c along unit u: list of t (design)."""
    A = S[:, :2] - c; Dv = S[:, 2:] - S[:, :2]
    den = u[0] * Dv[:, 1] - u[1] * Dv[:, 0]
    with np.errstate(divide="ignore", invalid="ignore"):
        t = (A[:, 0] * Dv[:, 1] - A[:, 1] * Dv[:, 0]) / den
        s = (A[:, 0] * u[1] - A[:, 1] * u[0]) / den
    m = (np.abs(den) > 1e-15) & (s >= 0) & (s <= 1) & (t > 0)
    return t[m]


def kerf_centre(tag, side, dep, angs):
    """kerf centreline radius about the arch centre per angle: (door-skin innermost hit + lip/flange outermost hit) / 2, from
    closest-normal (radial) ray / section-polygon intersections (exact to float precision, << 0.0005 finished)."""
    c = np.array([K.AX7, K.ARC_Z]); D = segs(tag, side, dep, "rear door skin")
    FX = np.vstack([segs(tag, side, dep, "rear rolled arch lip"), segs(tag, side, dep, "rear arch flange")])
    out = []
    for a in angs:
        u = np.array([math.cos(math.radians(a)), math.sin(math.radians(a))])
        td, tf = ray_hits(D, c, u), ray_hits(FX, c, u)
        out.append((td.min() + tf.max()) / 2 if len(td) and len(tf) else np.nan)
    return np.array(out)


def _tri(Dm, n, zmin, box=None, mut=None):
    V, T = Dm[n + "|V"], Dm[n + "|T"]
    P = V[T]
    if mut is not None:
        P = mut(P.copy())
    C = P.mean(1); N = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    ar = np.linalg.norm(N, axis=1); m = (C[:, 2] > zmin) & (ar > 1e-12)
    for k, ax in (("x", 0), ("z", 2)):
        if box and k in box:
            m &= (C[:, ax] >= box[k][0]) & (C[:, ax] <= box[k][1])
    return C[m], N[m] / ar[m, None], P[m]


def closest_on_tri(p, A, B, C):
    """closest points from p (n,3) to triangles (n,3) each (Ericson 5.1.5, vectorised by clamped barycentrics on a 9-region test)."""
    ab, ac, ap = B - A, C - A, p - A
    d1, d2 = (ab * ap).sum(1), (ac * ap).sum(1)
    bp = p - B; d3, d4 = (ab * bp).sum(1), (ac * bp).sum(1)
    cp = p - C; d5, d6 = (ab * cp).sum(1), (ac * cp).sum(1)
    va = d3 * d6 - d5 * d4; vb = d5 * d2 - d1 * d6; vc = d1 * d4 - d3 * d2
    den = np.where(np.abs(va + vb + vc) < 1e-30, 1e-30, va + vb + vc)
    v, w = vb / den, vc / den
    Q = A + ab * v[:, None] + ac * w[:, None]
    def seg(P0, P1):
        d = P1 - P0; L2 = np.maximum((d * d).sum(1), 1e-30); t = np.clip(((p - P0) * d).sum(1) / L2, 0, 1)
        return P0 + d * t[:, None]
    inside = (va >= 0) & (vb >= 0) & (vc >= 0)
    cand = [np.where(inside[:, None], Q, np.inf), seg(A, B), seg(B, C), seg(A, C)]
    D = np.stack([np.linalg.norm(c - p, axis=1) for c in cand], 1)
    return D.min(1)


def b1_normals(D7, D6c, n, zmin=24.99 * F, box=None, mut=None):
    """per candidate triangle (centroid z > zmin, inside box): the c6 triangle nearest its centroid (exact point-triangle distance over
    the 24 nearest c6 centroids; equal-distance ties, within 1e-6, resolved to the c6 face of least angle, as at a shared edge);
    angle between the two face normals. Triangles whose centroid is > 0.002 from the c6 surface are counted, not matched."""
    from scipy.spatial import cKDTree
    c7, n7, _ = _tri(D7, n, zmin, box, mut); c6, n6, P6 = _tri(D6c, n, zmin - 1.0, None)
    if not len(c7) or not len(c6):
        return None, "no triangles"
    _, J = cKDTree(c6).query(c7, k=24)
    Dd = np.stack([closest_on_tri(c7, P6[J[:, k], 0], P6[J[:, k], 1], P6[J[:, k], 2]) for k in range(J.shape[1])], 1)
    A = np.degrees(np.arccos(np.clip(np.einsum("ij,ikj->ik", n7, n6[J]), -1, 1)))
    best = Dd.min(1); m = best <= 0.002
    ang = np.where(Dd <= best[:, None] + 1e-6, A, np.inf).min(1)[m]
    if not m.any():
        return None, f"0/{len(c7)} on the c6 surface"
    k = int(np.argmax(ang)); at = c7[m][k]
    return float(ang.max()), (f"{int(m.sum())}/{len(c7)} on the c6 surface (≤ 0.002), max dist {best.max():.5f}; p99 {np.percentile(ang, 99):.3f}°, "
                              f"{int((ang > 1).sum())} > 1°; worst at ({at[0]:.3f}, {at[1]:.3f}, {at[2]:.3f}) finished")


def base_mat_above(Dm, n):
    BV, BL, BC, BM = (Dm[n + k] for k in ("|BV", "|BL", "|BC", "|BM"))
    o = np.concatenate([[0], np.cumsum(BC)])
    zc = np.array([BV[BL[o[i]:o[i + 1]], 2].mean() for i in range(len(BC))])
    return sorted(np.unique(BM[zc > 24.99 * F]).tolist())


def run(RP):
    row, ctl, NOTES, DISPUTES = RP.row, RP.ctl, RP.NOTES, RP.DISPUTES
    G4 = GEOM[K.CAND]; CN = K.CAND.upper()
    # ------------------------------------------------------------------ §2 RC_R literal
    bp = (K.S7 / K.CAND / "build.py").read_text()
    lit = "RC_R=1.5" in bp and 'assert "ANTARES_RC_R" not in os.environ' in bp
    row("D6 §2", "build.py: RC_R = 1.5 literal and any ANTARES_RC_R aborts", "yes" if lit else "no", "literal + abort", lit)
    lg = D6.CTL["rcenv_log"].read_text(errors="ignore")
    blend_made = (D6.CTL["rcenv_log"].parent / "Exterior-study.blend").exists()
    ab = "AssertionError" in lg and "fixed at 1.5" in lg and not blend_made
    ctl("D6 §2", "ANTARES_RC_R=1.0 build (S7/ctl_rcenv/build.log, evidence by the builder)", "FAIL",
        [row("D6 §2", "override build produces a candidate blend", "aborted (AssertionError, no blend)" if ab else "blend made",
             "no blend = control FAILs", not ab, kind="c")])

    # ------------------------------------------------------------------ §3 G-TRANS
    a_t = G4["a_arch"]
    def trans_rows(pr, kerf_sc, ring, tag="row", label=""):
        R = []
        s = TR.summary(pr, G4)
        for L in "LR":
            k = kerf_sc[L]["corner"] if kerf_sc else None
            if k is not None:
                R.append(row("G-TRANS 1", f"{label}{L} kerf normal width, corner scan (cut_t3c, pitch 0.002 finished) 92.26–{a_t:.3f}°",
                             [round(k["min"], 4), round(k["max"], 4)], "0.400–0.50", 0.400 <= k["min"] and k["max"] <= 0.50, kind=tag))
        for n, v in s.items():
            R.append(row("G-TRANS 1", f"{label}{n}: kerf identified (first dark run after the strip, analytic centre r_c+k/2 inside its ±1 px "
                         f"envelope, door skin after it) at every wedge angle", f"{v['n_wedge'] - len(v['kerf_bad'])}/{v['n_wedge']}",
                         "all, n > 0", v["n_wedge"] > 0 and not v["kerf_bad"], json.dumps(v["kerf_bad_why"][:1], default=float)[:200], kind=tag))
            R.append(row("G-TRANS 2", f"{label}{n}: fixed strip shade vs skin median (strip pixels clear of band and kerf edge)",
                         v["strip_shade"], "≤ 2.5", v["strip_shade"] <= 2.5, kind=tag))
            R.append(row("G-TRANS 2", f"{label}{n}: fixed strip width (max over the wedge)", v["strip_max"], "≤ 0.70 finished",
                         v["strip_max"] <= 0.70, f"strip angles {v['strip_angles']}", kind=tag))
            R.append(row("G-TRANS 2", f"{label}{n}: one connected strip (angles carrying a strip are one run)", v["strip_connected"],
                         "True", v["strip_connected"] and v["strip_angles"] is not None, kind=tag))
            R.append(row("G-TRANS 3", f"{label}{n}: other trough / ridge 90–102° outside the ±1 px kerf envelope (4 px core vs ±6 median)",
                         v["other_max"], "≤ 2.5", v["other_max"] <= 2.5, f"worst at a, r = {v['other_at']}", kind=tag))
            R.append(row("G-TRANS 3", f"{label}{n}: angles with a second dark run within AR+0.33+1.50", len(v["second_runs"]), "= 0",
                         not v["second_runs"], str(v["second_runs"][:4]), kind=tag))
        if ring:
            for L in "LR":
                q, d = ring[f"{L} quarter"], ring[f"{L} door"]
                qa = [b for b in (q["bad"] or [])]
                bs = q["bad_span"]
                ok = bs is None or bs[0] >= 92.25 - 1e-6
                R.append(row("G-TRANS 4", f"{label}{L} A4 quarter sector < 92.25° (ring stations): sequence",
                             f"{q['good']}/{q['good'] + (0 if ok else q['nbad'])} good", "all", ok,
                             f"bad stations {bs} ({q['nbad']}) start at 92.25°, whose ray meets the door edge's vertical kerf "
                             "(x 38.585 design at r 12.77): the transition sector, judged by G-TRANS rows 1–3", kind=tag))
                R.append(row("G-TRANS 4", f"{label}{L} A4 door sector ≥ {a_t:.3f}°: ring sequence", f"{d['good']}/{d['n']}", "all",
                             d["good"] == d["n"], f"band {d['band']}, kerf {d['kerf']}", kind=tag))
        return R

    t4 = sc(K.CAND)
    pr4 = TR.profiles_for(K.W, "shade", None, G4)
    trans_rows(pr4, t4["kerf"], t4["ring"])
    s4 = TR.summary(pr4, G4)
    if any(v["other_max"] > 2.5 for v in s4.values()):
        alt = {e: {n: v["other_max"] for n, v in TR.summary(TR.profiles_for(K.W, "shade", None, G4, e), G4).items()} for e in (2, 3, 4)}
        DISPUTES.append("G-TRANS row 3 on T4 (must pass without contrast reduction) FAILs at the ruled ±1 px envelope: worst "
                        f"{ {n: (v['other_max'], v['other_at']) for n, v in s4.items()} }. The dark pixels are owned by the door skin 1–3 px "
                        "past the kerf's last dark pixel (e.g. pair-side 97.25°: grey 44/49/63 vs door median 68) and by the band edge just "
                        f"after the lip. Widening the envelope does not clear it: other_max at ±2/±3/±4 px = {alt}. Reported FAIL as ruled.")
    if any(v["strip_shade"] > 2.5 for v in s4.values()):
        DISPUTES.append(f"G-TRANS row 2 on T4: strip shade {[(n, v['strip_shade']) for n, v in s4.items()]} (≤ 2.5); the audited photo-side "
                        "strip is 7 px of 0.0996 and its grey sits 6 levels off the skin median. Reported FAIL as measured.")
    if any(v["kerf_bad"] for v in s4.values()):
        NOTES.append("G-TRANS: the kerf's darkness is recorded, not judged (ownership + analytic centre identify it); at photo-side "
                     "95.5–96.0° the kerf pixels are within 2.5 grey of the skin median.")
    # controls
    t3 = sc("t3")
    ctl("G-TRANS", "(a) T3 (r_c 2.5; strip 1.20)", "FAIL",
        trans_rows(TR.profiles_for(K.S7 / "packet/work", "shade", None, GEOM["t3"]), t3["kerf"], None, "c", "T3 "))
    ctl("G-TRANS", "(b) synthetic 0.20 groove (kerf grey) 2 px beside the legal kerf, T4 profiles", "FAIL",
        trans_rows(TR.profiles_for(K.W, "shade", TR.groove(0.20), G4), None, None, "c", "b "))
    ctl("G-TRANS", "(c) synthetic 0.45 ridge (+30 grey) inside the wedge, T4 profiles", "FAIL",
        trans_rows(TR.profiles_for(K.W, "shade", TR.ridge(0.45), G4), None, None, "c", "c "))
    ctl("G-TRANS", "(d) tub visible in the envelope: door skin and sliver deleted (delete_obj, re-rendered)", "FAIL",
        trans_rows(TR.profiles_for(K.W, "shade_del", None, G4), None, None, "c", "d "))
    ctl("G-TRANS", "(e) the true seam masked (kerf pixels set to the skin median, ownership masked)", "FAIL",
        trans_rows(TR.profiles_for(K.W, "shade", TR.mask_seam, G4), None, None, "c", "e "))
    rc0 = sc("ctl_rc0")
    ctl("G-TRANS", "(f) ctl_rc0 (r_c 0)", "FAIL",
        trans_rows(TR.profiles_for(K.S7 / "packet_ctl_rc0/work", "shade", None, GEOM["t4"]), rc0["kerf"], None, "c", "rc0 "))
    if K.CAND != "t4":
        NOTES.append("G-TRANS (f): ctl_rc0 is the r_c 0 fixture built from T4's build.py (the corner the control removes is the same r_c 1.5 corner in "
                     f"{CN}); it is reused as built.")
    ctl("G-TRANS", f"must pass: {CN} kerf rows 1 (geometric + identification), no contrast reduction", "PASS",
        [r for r in trans_rows(pr4, t4["kerf"], None, "c", "T4+ ") if r["gate"] == "G-TRANS 1"])

    # ------------------------------------------------------------------ §4 A3 caps + certification
    def a3_rows(d, tag="row", label=""):
        R = []
        for k, (uv, cap) in CAPS.items():
            v = d["picks34"][str(uv)]
            R.append(row("D6 §4 A3", f"{label}{k} {uv} |dev|", v, f"≤ {cap}", v <= cap, kind=tag))
        v = d["tie"]["(2496, 1160)"]; R.append(row("D6 §4 A3", f"{label}radial at (2496,1160)", v, f"≤ {CAP_RAD}", v <= CAP_RAD, kind=tag))
        v = abs(d["tie"]["(2521, 1150)"]); R.append(row("D6 §4 A3", f"{label}|horizontal| at (2521,1150)", v, f"≤ {CAP_H}", v <= CAP_H, kind=tag))
        return R
    a3_rows(t4)
    ctl("D6 §4 A3", f"{D6.CTL['cut10_name']} (door cut +0.010)", "FAIL", a3_rows(sc(D6.CTL["cut10_name"]), "c", "cut10 "))
    cert = {}
    angs = np.arange(115, 165.01, 0.25)
    for tag in ("g_t4", "g_t3", "g_cut10"):
        for L in "LR":
            for dep in ("0.05", "0.15"):
                cert[tag, L, dep] = kerf_centre(tag, L, dep, angs)
    def cert_row(tag, lab, kind="row"):
        out = []
        for L in "LR":
            sh = np.concatenate([(cert["g_t4", L, d] - cert[tag, L, d]) * F for d in ("0.05", "0.15")])
            sh = sh[np.isfinite(sh)]; med = float(np.median(sh)); fin = float(np.mean(np.abs(sh - 0.002) <= 0.0005))
            out.append(row("D6 §4 A3", f"{lab}{L} kerf centreline shift {CN} − {tag[2:]} (closest-normal ray/polygon intersections, 115–165° every 0.25°, "
                           f"y depths 0.05/0.15; resolution 1e-9)", round(med, 5), "median 0.002 ± 0.0005 finished",
                           abs(med - 0.002) <= 0.0005, f"{fin:.0%} of stations within the band; range [{sh.min():.5f}, {sh.max():.5f}]", kind=kind))
        return out
    cert_row("g_t3", "")
    ctl("D6 §4 A3", f"certification on {D6.CTL['cut10_name']} (the door cut moved by A3 + 0.010)", "FAIL", cert_row("g_cut10", "cut10 ", "c"))

    # ------------------------------------------------------------------ §5
    D7, D6c = K.dump("dump_t3"), K.dump("dump_c6")
    for L in "LR":
        n = f"{L} rear door skin"
        ang, nm = b1_normals(D7, D6c, n)
        row("D6 §5 B1", f"{n} above z 24.99 design: evaluated triangle normals vs c6 (centroid-matched)", ang, "≤ 1°", ang is not None and ang <= 1.0,
            f"{nm} triangles")
        same = list(D7[n + "|MN"]) == list(D6c[n + "|MN"])
        bm7, bm6 = base_mat_above(D7, n), base_mat_above(D6c, n)
        row("D6 §5 B1", f"{n}: object ID, material names and the face material index set above z 24.99 = c6",
            f"id {(n + '|V') in D7.files and (n + '|V') in D6c.files}, names {same}, index {bm7} vs {bm6}", "equal", same and bm7 == bm6, f"{D7[n + '|MN'].tolist()}")
    # B1 feasibility evidence (not counted as rows): the same metric on t4s1.5 (r_c 1.5 corner, pre-§7/§9) and on c6 re-evaluated
    ev = [("t4s1.5 vs c6", K.S7 / "packet_t4s1.5/work/dump_t3/dump.npz"), ("c6 re-evaluated (fresh dump of S6/t10e) vs c6", K.W / "dump_c6re/dump.npz")]
    for lab, pth in ev:
        if not pth.exists():
            NOTES.append(f"B1-EVIDENCE {lab}: dump missing ({pth}) - NOT JUDGED"); continue
        De = np.load(pth, allow_pickle=False)
        for L in "LR":
            n = f"{L} rear door skin"
            ang, nm = b1_normals(De, D6c, n)
            NOTES.append(f"B1-EVIDENCE {lab}: {n} above z 24.99 design, evaluated triangle normals vs c6 (centroid-matched) = "
                         f"{'None' if ang is None else f'{ang:.4f}'}° (≤ 1° would pass); {nm}")
    cl = D6.res("g_t4")["clamp"]
    for L in "LR":
        c = cl[L]
        ok = c["same_topology"] and c["max_vertex_diff"] == 0.0 and c["cross_as_built"] == c["cross_toggled"] == 0
        row("D6 §5 clamp", f"{L} door skin Bevel clamp on/off: topology, max vertex diff, non-adjacent crossings",
            [c["same_topology"], c["max_vertex_diff"], c["cross_as_built"], c["cross_toggled"]], "equal, 0.0, 0/0", ok,
            f"{c['bevels'][0]['name']} {c['bevels'][0]['width']:.7f}")
    cm = D6.res("g_mn01")["clamp"]
    ctl("D6 §5 clamp", f"{D6.CTL['mn01_name']} (folded 0.01 station fixture)", "FAIL",
        [row("D6 §5 clamp", f"mn01 {L} clamp on/off equal", [cm[L]["same_topology"], cm[L]["cross_as_built"], cm[L]["cross_toggled"]],
             "equal, 0/0", cm[L]["same_topology"] and cm[L]["cross_as_built"] == cm[L]["cross_toggled"] == 0, kind="c") for L in "LR"])
    for L in "LR":
        for dep in ("0.05", "0.15", "0.3"):
            g = corner_geom("g_t4", L, dep, G4)
            row("D6 §5 sag", f"{L} y-{dep}: corner chord sag outside the last 0.03 x ({g['n_chords']} chords)", g["sag_rest"], "≤ 0.002 design",
                g["sag_rest"] is not None and g["sag_rest"] <= 0.002)
            row("D6 §5 sag", f"{L} y-{dep}: corner chord sag in the last 0.03 x before x 38.6", g["sag_term"], "≤ 0.008 design",
                g["sag_term"] is None or g["sag_term"] <= 0.008)
            km = g["kerf_mid"]
            row("D6 §5 kerf", f"{L} y-{dep}: signed polygon kerf at chord midpoints", km, "0.400–0.50 design",
                km is not None and 0.400 <= km[0] and km[1] <= 0.50)
            for jn, v in g["joins"].items():
                row("D6 §5 kerf", f"{L} y-{dep}: signed polygon kerf at the {jn}", v, "0.400–0.50 design", 0.400 <= v <= 0.50)
            if g["n_vert"]:
                row("D6 §5 vert", f"{L} y-{dep}: sliver vertical end, signed polygon kerf from the door's x 38.6 edge points at "
                    f"z_c ≤ z < {G4.get('z_face', G4['zc'] + 0.11):.3f} ({g['n_vert']} points)", g["vert"], "≤ 0.50 design", g["vert"][1] <= 0.50)
            else:
                NOTES.append(f"§5 vertical end: {L} y-{dep} section has no door edge point at z_c ≤ z < z_face (the skin's rolled edge "
                             "is below z_c at this depth); judged at the deeper sections and on the cutv scan.")
        kv = t4["kerf"][L]["vertical"]
        ev, _ = RP.kerf_in("cutv_t3", L); w0 = float((ev[0, 2] - ev[0, 1]) / F)
        row("D6 §5 vert", f"{L} cutv scan (pitch 0.002 finished): sliver vertical end station z_c (the only station below z_face)", w0,
            "≤ 0.50 design", w0 <= 0.50, f"stations above z_face are the c6 0.50 vertical shut: {kv['min']:.4f}–{kv['max']:.4f} (n {kv['n']}; "
            "0.5019 = one 0.002 scan pitch)")
    def vert_at(dx):
        return corner_geom("g_t4", "L", "0.15", G4, fixed_dx=dx)["vert"][1]
    lo, hi = 0.0, 0.2
    for _ in range(40):
        mid = (lo + hi) / 2; lo, hi = (mid, hi) if vert_at(mid) < 0.52 else (lo, mid)
    v52 = vert_at(hi)
    ctl("D6 §5 vert", f"synthetic 0.52 at the vertical end (fixed side moved +{hi:.4f} aft, L y-0.15)", "FAIL",
        [row("D6 §5 vert", "synthetic vertical end kerf", round(v52, 4), "≤ 0.50", v52 <= 0.50, kind="c")])
    th4, th3 = D6.res("g_t4")["thick"], D6.res("g_t3")["thick"]
    def a2(th, tag="row", lab=""):
        R = []
        for k, v in th.items():
            if "A2" in k:
                R.append(row("D6 §5 A2", f"{lab}{k}", v["min"], "≥ 0.45", v["min"] >= 0.45, f"at {np.round(v['at'], 3).tolist()} {v['obj']}", kind=tag))
        return R
    a2(th4)
    ctl("D6 §5 A2", "T3 (the old fore-neck)", "FAIL", a2(th3, "c", "T3 "))
    for k, v in th4.items():
        if "A6" in k:
            bound = 0.60
            row("D6 §5 A6", f"{k}: section-normal stock", v["min"], f"≥ {bound} free", v["min"] >= bound, f"at {np.round(v['at'], 3).tolist()} {v['obj']}")
    pt = D6.res("g_t4")["point"]
    NOTES.append("A6 R oblique exit point (38.353, 26.573, 23.500) (nearest face, 1-ray parity and 7-ray vote per object): "
                 + json.dumps({k: {n: {"dist": round(r["dist"], 5), "inside": r["inside"], "vote7": r.get("inside_vote7")} for n, r in v.items()}
                               for k, v in pt.items()}))
    for L in "LR":
        k = f"{L} A6 corner group union (closed section)"
        if k not in th4:
            row("D6 §5 A6", f"{k}: exits", "not run", "closed section run", False); continue
        v = th4[k]; exp = v.get("edge_lt045", [e for e in v["edge"] if e[0] < 0.45])
        row("D6 §5 A6", f"{k}: oblique exits below 0.45 (exposed thin wedges; an exit buried in another member continues)",
            len(exp), "= 0 (all buried or ≥ 0.45 integral)", len(exp) == 0,
            f"oblique exits {v['edge_n']} (all depths); below 0.45 at x {min(e[1][0] for e in exp) if exp else 0:.3f}–{max(e[1][0] for e in exp) if exp else 0:.3f}, "
            f"z {min(e[1][2] for e in exp) if exp else 0:.3f}–{max(e[1][2] for e in exp) if exp else 0:.3f} finished; "
            f"lowest {[(round(e[0], 4), np.round(e[1], 3).tolist(), e[2]) for e in v['edge'][:3]]}")
        if exp:
            DISPUTES.append(f"A6 {L}: closed precedence-aware section leaves {len(exp)} exposed oblique exit(s) below 0.45, lowest "
                            f"{exp[0][0]:.4f} at {np.round(exp[0][1], 3).tolist()} ({exp[0][2]}). FAIL as measured.")

    # ------------------------------------------------------------------ §7 crossings, heel
    cr = D6.res("g_t4")["cross"]
    for k in ("L skin", "R skin", "L card", "R card"):
        row("D6 §7", f"{k}: non-adjacent edge/triangle crossings below z 29.0 finished", cr[k]["n"], "= 0", cr[k]["n"] == 0, f"{cr[k]['tris']} tris")
    ci = D6.res("g_inj")["cross"]["L skin + crossing at z 10"]
    ctl("D6 §7", "one injected crossing at z 10 (L skin, a triangle pierced through the centroid of the nearest one)", "FAIL",
        [row("D6 §7", "injected skin crossings", ci["n"], "= 0", ci["n"] == 0, kind="c")])
    for L in "LR":
        h = th4[f"{L} heel skin+card (cut start, rows 0–6)"]
        hx = (D6.fx(G4["cut_start"]) - 0.05, D6.fx(G4.get("cut_end", G4["cut_start"]) + 0.10))
        row("D6 §7 heel", f"{L} heel at the cut start: skin+card section-normal stock (x {hx[0]:.2f}–{hx[1]:.2f}, z 5–12 finished)", h["min"], "> 0 backed (≥ 0.45 integral)",
            h["min"] is not None and h["min"] >= 0.45, f"at {np.round(h['at'], 4).tolist() if h['at'] else None}; {h['n']} faces, {h['edge_n']} edge exits")
    hfail = [(L, th4[f"{L} heel skin+card (cut start, rows 0–6)"]) for L in "LR"]
    hfail = [(L, h) for L, h in hfail if h["min"] is None or h["min"] < 0.45]
    if K.CAND == "t4":
        NOTES.append("Heel backing (parity probe, scratch S/tmp_int/d6/heel4.py): of 56 heel faces per side (area ≥ 1e-4) 10 have no material "
                 "0.005 or 0.02 behind them, incl. faces of area 0.045 at (25.807, ∓26.018, 9.837), 0.042 at (25.807, ∓26.213, 10.638) and 0.057 at "
                 "(25.807, ∓25.82, 9.152) whose inward normal (−0.92, ±0.38, 0.12) faces the arch flange; positive control (skin x 30–33): 38/38 backed.")
        DISPUTES.append("§7 heel: the tool-radius-free strip at the cut start is a fin, not a backed heel. Union stock 0.0008 L / 0.0005 R at "
                    "(25.827, ∓27.554, 10.576); faces with no material 0.005 behind them (see notes); the flange vertex (25.805, ∓25.392, 8.850) "
                    "is 0.3133 / 0.3138 from the heel face, below the 0.32 shut floor (§8). FAIL with evidence.")
    elif hfail:
        DISPUTES.append("§7 heel on " + CN + ": " + "; ".join(
            f"{L} lowest {[(round(a, 4), np.round(q, 3).tolist()) for a, q, _ in h['low'][:3]]}, faces < 0.45: {sum(a < 0.45 for a, _, _ in h['low'])}, "
            f"unbacked (< 0.005): {sum(a < 0.005 for a, _, _ in h['low'])} of {h['n']}" for L, h in hfail)
            + " (< 0.45 section-normal stock, the T4 packet's heel row). The low faces lie on the outer skin within 0.03 of the cut face, at the "
            "sill end, with normals tilted about 40° toward the cut face (e.g. (−0.64, −0.75, −0.19)); the next face is ≥ 1.257. FAIL as measured; "
            "lead to rule whether a tilted edge face 0.03 from the cut is a heel defect.")
    NOTES.append("tool fix (T4b packet): the probe's parity ray (inside test) re-hit the same face after its 1e-6 step (BVH epsilon) and counted it "
                 "up to 200 times, so its inside/outside answer could be wrong; a re-hit of the same face is no longer counted (step 1e-5). This "
                 "changes the starting parity of the union stock rays (A2, A6, heel) - the T4 packet's values from that probe were taken with the bug.")

    # ------------------------------------------------------------------ §8 certified sweep + wheel
    for L in "LR":
        sw = D6.res(f"sw_{L}")["sweep"]
        for k, v in sw.items():
            if "pivot" in k:
                continue
            row("D6 §8 sweep", f"{k} 0–34° certified (bound {v['bound']})", round(v["sampled_min"], 4),
                f"≥ {v['bound']} and lb ≥ {v['bound']}", v["ok"],
                f"at {v['at_deg']}°, cert lb {v['cert_lb']:.4f} in {v['lb_interval']}, {v['evals']} evals" + (f", fail {v['fail']}" if v["fail"] else ""))
    for t, nm in (("sw_c17", "17° catch box (as fit_c)"), ("sw_g75", "0.20 gap at 7.5° (0.04 box)")):
        v = list(x for k, x in D6.res(t)["sweep"].items() if "pivot" not in k)[0]
        ctl("D6 §8 sweep", nm, "FAIL", [row("D6 §8 sweep", f"{nm} certified", round(v["sampled_min"], 4), f"≥ {v['bound']}", v["ok"],
                                             f"fail {v['fail']}", kind="c")])
    v = list(x for k, x in D6.res("sw_g75")["sweep"].items() if "pivot" not in k)[0]
    NOTES.append(f"§8 g75: the 7-seed sample already reads {v['sampled_min']:.4f} at {v['at_deg']}° (< 0.32), so this fixture does not separate "
                 "a seed-only check from the certified one; the certified sweep fails it as required.")
    wh = D6.res("wh")["wheel"]
    well = {k: v for k, v in wh.items() if k.endswith("wheel well")}
    rest = {k: v for k, v in wh.items() if not k.endswith("wheel well")}
    bad = [k for k, v in rest.items() if not v["ok"]]
    lo = min(rest.items(), key=lambda kv: kv[1]["cert_lb"])
    row("D6 §8 wheel", f"wheel parts × fixed parts, 0–360° (15° seeds, certified), endplay y −0.40/0/+0.40: pairs passing",
        f"{len(rest) - len(bad)}/{len(rest)}", "all ≥ 0.40", not bad, f"lowest cert lb {lo[0]} {lo[1]['cert_lb']:.4f}")
    NOTES.append(f"§8 wheel: {len(well)} pairs with the rear wheel well are internal to the rigid wheel group (the well is built in the "
                 "wheel's lathe group and moves with it, as in the T3 packet's G-FIT note) and are not judged.")
