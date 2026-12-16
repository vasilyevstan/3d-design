"""dispute4 rows and controls for a c7 candidate after T3 (A1-A6, B1-B5, C). Called by c7report.sec_d4 with the report module.
Rows that dispute4 restates are re-bound in place: the row keeps its measured value, its first threshold and verdict go into the
note, and the ruled threshold judges it. New rows and controls are added beside them."""
import json
import numpy as np
import c7packet as K
from c7d6rows import b1_normals, closest_on_tri
from c7geom import GEOM

F, XO = K.F, K.XO
fx = K.fx
from pathlib import Path
REF = Path(__file__).resolve().parents[1] / "ref"
T3J = json.loads((K.S7 / "packet/report.json").read_text())
T3ROW = {(r["gate"], r["id"]): r for r in T3J["rows"]}
PATCH_R = (K.AR + 0.33 + 1.50) * F
CENTRES = [(fx(K.AX7), K.ARC_Z * F), (fx(K.AX6), K.ARC_Z * F)]


def p2tri(P, V, T, k=48, brute=None):
    """point-to-mesh distance, exact: point-triangle distance over the k triangles with the nearest centroids, and a brute-force
    pass for every point whose k-th centroid lies within (its distance + the largest centroid-to-corner radius)."""
    from scipy.spatial import cKDTree
    if not len(P):
        return np.zeros(0)
    Q = V[T]; k = min(k, len(T)); Cc = Q.mean(1)
    rmax = float(np.linalg.norm(Q - Cc[:, None], axis=2).max())
    dk, J = cKDTree(Cc).query(P, k=k)
    J = J.reshape(len(P), -1); dk = dk.reshape(len(P), -1)
    d = np.stack([closest_on_tri(P, Q[J[:, i], 0], Q[J[:, i], 1], Q[J[:, i], 2]) for i in range(J.shape[1])], 1).min(1)
    u = np.nonzero(dk[:, -1] - rmax <= d)[0] if k < len(T) else []
    if len(u):
        d[u] = brute(P[u], V, T)
    return d


def in_patch(P):
    m = np.zeros(len(P), bool)
    for cx, cz in CENTRES:
        m |= np.hypot(P[:, 0] - cx, P[:, 2] - cz) <= PATCH_R
    return m


def run(RP):
    row, ctl, NOTES, DISPUTES, fmt = RP.row, RP.ctl, RP.NOTES, RP.DISPUTES, RP.fmt
    p2tri_ = lambda P, V, T: p2tri(P, V, T, brute=RP._p2tri)
    G4 = GEOM[K.CAND]

    def rebind(gate, pred, thr, okf, why):
        hit = [r for r in RP.ROWS if r["gate"] == gate and pred(r["id"])]
        for r in hit:
            old = f"[first judged {r['thr']} → {'PASS' if r['ok'] else 'FAIL'}; re-bound by {why}]"
            r["thr"], r["ok"] = thr(r) if callable(thr) else thr, bool(okf(r))
            r["note"] = (old + " " + r.get("note", "")).strip()
        return hit

    # ------------------------------------------------------------------ A1: OPEN rows bounded by T3
    t3v = lambda r: T3ROW[(r["gate"], r["id"])]["value"]
    for s in ("door", "fore taper", "fore lower"):
        def thr(r, s=s):
            if s == "door" and r["id"] == "sector door photo→model p95":
                return "≤ 1.60 (dispute4 A1 OPEN, bounded)"
            return f"≤ T3 {fmt(t3v(r))} (dispute4 A1 OPEN, bounded)"
        def okf(r, s=s):
            cap = 1.60 if (s == "door" and r["id"] == "sector door photo→model p95") else t3v(r)
            return r["value"] is not None and r["value"] <= cap + 1e-9
        rebind("G-SIDE", lambda i, s=s: i.startswith(f"sector {s} "), thr, okf, "dispute4 A1")
    g3 = T3ROW[("G-SIDE", "regional body photo→model p95 (matcher)")]
    g4 = [r for r in RP.ROWS if r["gate"] == "G-SIDE" and r["id"] == "regional body photo→model p95 (matcher)"][0]
    gain = float(g4["note"].split()[-1]); gain3 = float(g3["note"].split()[-1])
    row("D4 A1", "G-SIDE regional photo→model gain over c6 (OPEN bounded: no worse than T3)", gain, f"≥ T3 {gain3:.4f}", gain >= gain3 - 1e-9,
        "read as a gain (higher is better); the ruling's '≤ its T3 value' is applied to the distance rows, which this gain is c6 − of")
    NOTES.append("dispute4 A1: the G-SIDE door / fore taper / fore lower sector rows are re-bound from '≤ c6' to the ruled OPEN bounds "
                 "(≤ T3 per row, door p95 ≤ 1.60); T3 values from S7/packet/report.json by row id. D-CUT picks 3/4 are bound by the dispute6 §4 caps.")

    # ------------------------------------------------------------------ A3 D-CUT per-pick gain: picks 1-2 at 0.20, 3-4 under the §4 caps
    rebind("G-CUT D-CUT", lambda i: i.startswith("per-pick gain over c6"), "picks 1–2 each ≥ 0.20; picks 3–4 OPEN under A1 → dispute6 §4 caps",
           lambda r: min(r["value"][:2]) >= 0.20, "dispute4 A1/A3 + dispute6 §4")

    # ------------------------------------------------------------------ G-CUT vertical shut: the z_c station is the sliver end (dispute6 §5)
    for L in "LR":
        ev, _ = RP.kerf_in("cutv_t3", L)
        okv = np.isfinite(ev[:, 2]); w = (ev[:, 2] - ev[:, 1]) / F; a = ev[:, 0]
        w0 = w[okv & (a <= 1e-9)]; wr = w[okv & (a > 1e-9)]
        rebind("G-CUT kerf", lambda i, L=L: i.startswith(f"{L} vertical shut above z_c"),
               "≥ 0.50 above the z_c station (z_c station = sliver end, judged by dispute6 §5 signed kerf 0.400–0.50)",
               lambda r, wr=wr: len(wr) and wr.min() >= 0.50 - 1e-3, "dispute6 §5 A6")
        row("G-CUT kerf", f"{L} vertical shut: station at z_c (sliver end) and the stations above it, min / max (design)",
            [float(w0.min()) if len(w0) else float("nan"), float(wr.min()), float(wr.max())], "z_c 0.400–0.50; above ≥ 0.50 (max at one 0.002 pitch)",
            len(w0) == 1 and 0.400 <= w0[0] <= 0.50 and wr.min() >= 0.50 - 1e-3, f"{len(wr)} stations above z_c")

    # ------------------------------------------------------------------ A4: quarter sector sequence outside the G-TRANS wedge
    a_w = 92.25
    T = {L: RP.ring_runs("t3_b", L) for L in "LR"}
    for L in "LR":
        lst = [(a, RP.judge_angle(a, rr, "quarter")) for a, rr in T[L] if RP.sector_of(a) == "quarter"]
        out = [(a, j) for a, j in lst if a < a_w - 1e-9]; wed = [(a, j) for a, j in lst if a >= a_w - 1e-9]
        bad = [(a, j) for a, j in out if not j[2]]
        rebind("G-RING", lambda i, L=L: i.startswith(f"{L} quarter sector sequence"),
               f"all angles < {a_w}° ({len(out)}); the {a_w}–{G4['a_arch']:.3f}° wedge ({len(wed)} angles) is judged by G-TRANS (dispute6 §3)",
               lambda r, bad=bad: not bad, "dispute6 §3")
        row("G-RING", f"{L} quarter sector sequence outside the G-TRANS wedge (< {a_w}°)", f"{len(out) - len(bad)}/{len(out)}", "all angles", not bad,
            f"wedge: {sum(not j[2] for _, j in wed)}/{len(wed)} with a second dark line (G-TRANS 1–4 judge it)")
    NOTES.append("G-RING quarter lip inner |Δ| 0.0577 is constant over 50.42–98.25° and equals c6's own value (c6_b ring, 0.0577) and T3's: "
                 "the band is 0.82 everywhere and the lip inner sits 0.0577 design off AR + 0.33 − band. Reported FAIL as measured (dispute4 A4).")
    DISPUTES.append(f"dispute4 A4 lip inner: 0.0577 > 0.02 on {K.CAND.upper()} at every quarter angle (band 0.82, constant). c6 measures the same 0.0577 on the "
                    "same probe, so the row cannot pass without changing the c6 lip outside T4's scope. Lead to rule: fix (lip radius −0.058) or "
                    "re-base the row on c6's lip.")

    # ------------------------------------------------------------------ A4/A5 from the legacy lane
    leg = json.loads((K.P / "legacy/report.json").read_text())["rows"]
    sl = leg["1h.normals sharp-legality"]["value"]
    for L in "RL":
        v = sl[f"{L} rear quarter"]
        crown = [p for p in v["at"] if p[0] > 38.6]
        row("D4 A4/A5", f"{L} rear quarter: sharp edges ≤ 30° not in B0 (legacy 1h sharp-legality; crown edge A4)", v["not_in_B0"], "= 0 (T3 15)",
            v["not_in_B0"] == 0, "at " + "; ".join(f"({p[0]}, {p[1]}, {p[2]}) {p[3]}°" for p in v["at"][:4])
            + (f" — crown edge ({crown[0][0]}, {crown[0][1]}, {crown[0][2]}) {crown[0][3]}° still present" if crown else ""))
    for k, cap in (("1d.i R", 2.0), ("1d.i L", 2.0)):
        v = leg[k]["value"]
        row("D4 A5", f"{k} normal jump at the seam (legacy)", v["max_normal_jump_deg"], f"≤ {cap}° (T3 17.03°)", v["max_normal_jump_deg"] <= cap)
    for k, cap in (("1d.a L", 1e-5), ("E7a 1d.a", 2e-4)):
        v = leg[k]["value"]
        row("D4 A5", f"{k} forward max diff (legacy, c6 caps)", v["forward_max_diff"], f"≤ {cap:g}", v["forward_max_diff"] <= cap,
            f"x56 crossings {v['x56_crossings']}")
    D7, D6, D3 = K.dump("dump_t3"), K.dump("dump_c6"), np.load(K.S7 / "packet/work/dump_t3/dump.npz")

    def a5(Dm, n, mut=None):
        V7 = Dm[n + "|V"].copy(); V6 = D6[n + "|V"]
        if mut is not None:
            V7 = mut(V7)
        x0 = fx(52.9)
        a = p2tri_(V7[V7[:, 0] >= x0], V6, D6[n + "|T"]); b = p2tri_(V6[V6[:, 0] >= x0], V7, Dm[n + "|T"])
        ev = float(max(a.max(), b.max()))
        B7, B6 = Dm[n + "|BV"], D6[n + "|BV"]
        from scipy.spatial import cKDTree
        b7, b6 = B7[B7[:, 0] >= x0], B6[B6[:, 0] >= x0]
        bd = float(max(cKDTree(b6).query(b7)[0].max(), cKDTree(b7).query(b6)[0].max())) if len(b7) and len(b6) else float("inf")
        return ev, bd

    def a5_rows(Dm, tag="row", mut=None, lab=""):
        R = []
        for L in "LR":
            for o in ("rear quarter", "rolled rear quarter"):
                n = f"{L} {o}"
                ev, bd = a5(Dm, n, mut if (mut and n == "R rolled rear quarter") else None)
                R.append(row("D4 A5", f"{lab}{n} x ≥ 52.9: evaluated two-way vs c6", ev, "≤ 1e-4", ev <= 1e-4, kind=tag))
                R.append(row("D4 A5", f"{lab}{n} x ≥ 52.9: base vertices two-way nearest vs c6", bd, "≤ 1e-5", bd <= 1e-5, kind=tag))
        return R
    a5_rows(D7)
    ctl("D4 A5", "T3 (the regression)", "FAIL", a5_rows(D3, "c", lab="T3 "))

    def bump05(V):
        V = V.copy(); x0 = fx(60.0); m = np.abs(V[:, 0] - x0) < 0.6
        V[m, 1] += 0.05 * np.sign(V[m, 1]); return V
    ctl("D4 A5", "+0.05 bump on the R rolled quarter (x 60 design, outboard)", "FAIL",
        [r for r in a5_rows(D7, "c", bump05) if "R rolled" in r["id"] and "evaluated" in r["id"]])
    NOTES.append(f"dispute4 A5 R raking render: packet_{K.CAND}/glance/R_raking.png (c6 | {K.CAND.upper()}).")

    # ------------------------------------------------------------------ A6 print corner (fallback ≥ 0.45 integral)
    pc = [r for r in RP.ROWS if r["gate"] == "Print" and "corner fixed green group" in r["id"]]
    for r in pc:
        L = r["id"][0]
        row("D4 A6", f"{L} print corner fixed group (dispute4 A6: ≥ 0.60, fallback ≥ 0.45 integral, OPEN may not worsen; T3 0.2871)",
            r["value"], "≥ 0.60 (or ≥ 0.45 integral)", r["value"] >= 0.45, r["note"])
    if pc and abs(pc[0]["value"] - pc[1]["value"]) > 0.01:
        DISPUTES.append(f"dispute4 A6 print corner: L {pc[0]['value']:.4f} / R {pc[1]['value']:.4f} — not mirrored. R min sits at "
                        f"{pc[1]['note']} (finished), the sliver's new 15° tangent end; L is at the corner group (0.615 as the builder measured). "
                        "R is below both 0.60 and the 0.45 fallback: FAIL as measured, and the L/R asymmetry needs the builder's check.")

    # ------------------------------------------------------------------ B1 protected regions
    def tw2(D, n, box, mut=None, patch=False):
        V7 = D[n + "|V"]; V6 = D6[n + "|V"]
        if mut is not None:
            V7 = mut(V7.copy())
        def sel(V):
            m = np.ones(len(V), bool)
            for k, ax in (("x", 0), ("z", 2)):
                if k in box:
                    m &= (V[:, ax] >= box[k][0]) & (V[:, ax] <= box[k][1])
            if patch:
                m &= ~in_patch(V)
            return V[m]
        a, b = sel(V7), sel(V6)
        if not len(a) or not len(b):
            return float("nan"), 0
        return float(max(p2tri_(a, V6, D6[n + "|T"]).max(), p2tri_(b, V7, D[n + "|T"]).max())), len(a) + len(b)

    Q48 = {"x": [-99, fx(48)]}
    def q48_rows(D, tag="row", mut=None, lab=""):
        R = []
        for L in "LR":
            v, n = tw2(D, f"{L} rear quarter", Q48, mut if L == "R" else None, patch=True)
            R.append(row("G-REGRESS B1", f"{lab}{L} quarter x < 48 outside the excised patch (r ≤ {PATCH_R / F:.2f} design about the c6 and c7 arch "
                         "centres): two-way vertex-to-surface vs c6", v, "≤ 1e-4", v <= 1e-4, f"{n} vertices judged", kind=tag))
        return R
    q48_rows(D7)
    rebind("G-REGRESS", lambda i: i.endswith("quarter x<48 two-way"), "recorded (whole x < 48 incl. the excised patch; judged by the B1 row outside it)",
           lambda r: True, "dispute4 B1")

    def bump(x, z, d, n, side="R", rad=1.5):
        """displace the outward-facing vertices (vertex normal · ±y > 0.7) within rad of (x, z) design along their normals by d."""
        def f(V, T=None):
            Tn = f.T
            P = V[Tn]; fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
            vn = np.zeros_like(V)
            for i in range(3):
                np.add.at(vn, Tn[:, i], fn)
            vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-30)[:, None]
            sg = 1 if side == "R" else -1
            m = (np.hypot(V[:, 0] - fx(x), V[:, 2] - z * F) < rad) & (vn[:, 1] * sg > 0.7)
            V[m] += d * vn[m]; f.count = int(m.sum()); return V
        return f
    def bumpf(D, x, z, d, n, **kw):
        f = bump(x, z, d, n, **kw); f.T = D[n + "|T"]; return f
    bq = bumpf(D7, 44.0, 24.5, 0.05, "R rear quarter")
    ctl("G-REGRESS B1", "0.05 bump at quarter x 44 (z 24.5 design, outside the patch; outward-facing verts along their normals)", "FAIL",
        q48_rows(D7, "c", bq, "ctl "))
    NOTES.append(f"dispute4 B1 excised patch: no roster is frozen in ref/audit_sidecar.json (keys {sorted(json.loads((REF / 'audit_sidecar.json').read_text()))}); "
                 f"the patch is computed from the ruled definition: r ≤ AR + 0.33 + 1.50 = {PATCH_R / F:.2f} design about (AX7, ARC_Z) and (AX6, ARC_Z).")

    # visible protected: crown band, E7a, flap envelope, skin above 24.99 - two-way ≤ 0.005 and normals ≤ 1°
    VIS = []
    for L in "LR":
        VIS += [(f"{L} skin above 24.99", f"{L} rear door skin", {"z": [24.99 * F, 99]}),
                (f"{L} quarter x<48 z>=crown band", f"{L} rear quarter", {"x": [-99, fx(48)], "z": [(K.ARC_Z + 13.6) * F, 99]}),
                (f"{L} quarter E7a x48-57.08 z>=19", f"{L} rear quarter", {"x": [fx(48), 57.08], "z": [19.0, 99]}),
                (f"{L} quarter flap envelope", f"{L} rear quarter", {"x": [52.865 - 2.55, 52.865 + 2.55], "z": [21.675 - 2.55, 21.675 + 2.55]})]
    rebind("G-REGRESS", lambda i: i.endswith("skin above 24.99 two-way") or "crown band two-way" in i or "E7a" in i and i.endswith("two-way")
           or i.endswith("flap envelope two-way"), "≤ 0.005 (dispute4 B1 visible protected) + normals ≤ 1° (B1 rows)",
           lambda r: r["value"] <= 0.005, "dispute4 B1")

    def vis_rows(D, tag="row", mutv=None, mutp=None, only=None, lab=""):
        R = []
        for k, n, box in VIS:
            if only and k not in only:
                continue
            zmin = box.get("z", [-99])[0]
            v, cnt = tw2(D, n, box, mutv)
            R.append(row("G-REGRESS B1", f"{lab}{k}: two-way vertex-to-surface vs c6", v, "≤ 0.005", v <= 0.005, f"{cnt} vertices", kind=tag))
            ang, nm = b1_normals(D, D6, n, zmin, {kk: vv for kk, vv in box.items() if kk == "x"}, mutp)
            R.append(row("G-REGRESS B1", f"{lab}{k}: evaluated face normals vs c6", ang, "≤ 1°", ang is not None and ang <= 1.0, nm, kind=tag))
        return R
    vis_rows(D7)
    ctl("G-REGRESS B1", "positive: c6 against itself (visible protected rows)", "PASS", vis_rows(D6, "c", lab="c6 "))
    ctl("G-REGRESS B1", "0.01 bump on visible skin (c6 fixture, R skin x 33 z 27 design)", "FAIL",
        vis_rows(D6, "c", bumpf(D6, 33.0, 27.0, 0.01, "R rear door skin"), only=["R skin above 24.99"], lab="c6+bump "))

    def tilt(P):
        C = P.mean(1); k = int(np.argmin(np.hypot(C[:, 0] - fx(33.0), C[:, 2] - 27.0 * F) + 1e3 * (C[:, 1] < 0)))
        c = C[k]; n = np.cross(P[k, 1] - P[k, 0], P[k, 2] - P[k, 0]); n /= np.linalg.norm(n)
        ax = np.cross(n, [1.0, 0, 0]); ax /= np.linalg.norm(ax); t = np.radians(2.0)
        Rm = np.cos(t) * np.eye(3) + np.sin(t) * np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]) + (1 - np.cos(t)) * np.outer(ax, ax)
        P[k] = (P[k] - c) @ Rm.T + c; return P
    ctl("G-REGRESS B1", "2° normal tilt of one visible skin face (c6 fixture, R skin x 33 z 27, about its centroid)", "FAIL",
        [r for r in vis_rows(D6, "c", mutp=tilt, only=["R skin above 24.99"], lab="c6+tilt ") if "normals" in r["id"]])
    rebind("G-REGRESS", lambda i: i.endswith("card above 24.99 two-way"), "≤ 0.10 (dispute4 B1 hidden card) + G-FIT",
           lambda r: r["value"] <= 0.10, "dispute4 B1")

    # ------------------------------------------------------------------ B2 strip and chrome ≤ 5e-4
    rebind("G-REGRESS", lambda i: ("rubbing strip forward" in i or "strip chrome forward" in i), "≤ 5e-4 (dispute4 B2)",
           lambda r: r["value"] <= 5e-4, "dispute4 B2")
    for L in "LR":
        for t in ("rubbing strip", "strip chrome"):
            n = f"{L} rear door {t}"
            m7, m6 = D7[n + "|MN"].tolist(), D6[n + "|MN"].tolist()
            same_x = D7[n + "|T"].shape[0] == D6[n + "|T"].shape[0]
            row("G-REGRESS B2", f"{n}: material names = c6; triangle count = c6", [m7 == m6, same_x], "equal", m7 == m6, f"{m7}")

    def kink(V):
        x1 = np.median(V[:, 0]); m = np.abs(V[:, 0] - x1) < 0.3
        V[m, 2] += 0.002; return V
    R = []
    for L in "R":
        n = f"{L} rear door strip chrome"
        V7 = kink(D7[n + "|V"].copy()); V6, T6, T7 = D6[n + "|V"], D6[n + "|T"], D7[n + "|T"]
        x1 = min(V6[:, 0].max(), V7[:, 0].max()) - 0.5
        v = float(max(p2tri_(V7[V7[:, 0] < x1], V6, T6).max(), p2tri_(V6[V6[:, 0] < x1], V7, T7).max()))
        R.append(row("G-REGRESS B2", f"{n} +0.002 kink: two-way vs c6", v, "≤ 5e-4", v <= 5e-4, kind="c"))
    ctl("G-REGRESS B2", "+0.002 kink on the R strip chrome (z, mid-length)", "FAIL", R)

    # ------------------------------------------------------------------ B3 ID-XOR above z 24.99: 0 interior px
    from scipy.ndimage import binary_erosion

    def b3(N6, Z6, N7, Z7, tag="row", cam=""):
        R = []
        for L in "LR":
            for o in ("rear door skin", "rear door card"):
                n = f"{L} {o}"
                h6 = (N6 == n) & (Z6 >= 24.99 * F); h7 = (N7 == n) & (Z7 >= 24.99 * F)
                x = h6 ^ h7
                env = h6 & ~binary_erosion(h6)                  # the c6 boundary (reference), widened by 1 px
                env = env | (np.roll(env, 1, 0) | np.roll(env, -1, 0) | np.roll(env, 1, 1) | np.roll(env, -1, 1))
                ii = int((x & ~env).sum())
                R.append(row("G-REGRESS B3", f"{n} ID-XOR above z 24.99 interior px (outside a 1-px boundary envelope, {cam})", ii, "= 0",
                             ii == 0, f"{int(x.sum())} XOR px in total", kind=tag))
        return R
    for cam in ("aud", "leg"):
        N6, Z6, _ = RP._cid("c6_c", cam); N7, Z7, _ = RP._cid("t3_c", cam)
        b3(N6, Z6, N7, Z7, cam=cam)
    N6, Z6, _ = RP._cid("c6_c", "aud"); N7, Z7, _ = RP._cid("t3_c", "aud")
    hs = {L: (N7 == f"{L} rear door skin") & (Z7 >= 24.99 * F) for L in "LR"}
    Lv = max("LR", key=lambda L: int(hs[L].sum()))
    core = binary_erosion(hs[Lv], iterations=3)
    h = np.argwhere(core)
    N7b = N7.copy()
    if len(h):
        yx = h[len(h) // 2]; N7b[yx[0], yx[1]] = ""; N7b[yx[0], yx[1] + 1] = ""
    ctl("G-REGRESS B3", f"2 px interior run injected in the {Lv} door skin above z 24.99 (aud camera; the side it sees, "
        f"{int(hs[Lv].sum())} px vs {int(hs['LR'.replace(Lv, '')].sum())})", "FAIL", b3(N6, Z6, N7b, Z7, "c", "aud"))
    NOTES.append("Object inventory: treated exactly as in the T3 packet — G-TOPO 'objects exported (c6 count)' 405 = 405 PASS (T3 report line 393); "
                 "the legacy changed-object rows FAIL at c6 caps as in T3.")
    NOTES.append("§4a curl: ruled formula round(66·cols_L/31) / round(64·cols_R/31) on the counted columns, per column ≤ 3, 0 below z 29 finished "
                 "(G-TOPO §6 rows); the literal 66/64 is not used; legacy 1h.others-no-grow stays FAIL at its c6 cap in the legacy lane.")
    NOTES.append(f"Glance images: packet_{K.CAND}/glance/pair-{{photo-side,owner-side,q34,R_raking,noglass}}.png (c6 | {K.CAND.upper()}), script glance/glance.py.")
    NOTES.append("tool fix (this packet): the brute point-to-mesh distance treated zero-area triangles as 'inside' at distance 0, which hid "
                 "the 0.01 skin-bump control (c6's R rear door skin has zero-area triangles). Zero-area triangles are now judged by their edges "
                 "only (fixed in the T4 packet). Re-running every row with the fix changed no row value or verdict on T4 (diffed against the pre-fix report.json); "
                 "only the bump control moved, to FAIL as required.")
    b1ok = all(r["ok"] for r in RP.ROWS if r["gate"] == "G-REGRESS B1")
    NOTES.append(f"dispute4 B3: XOR admission requires B1 to pass; B1 {'passes' if b1ok else 'FAILS'} on this candidate, so no XOR pixel is "
                 "admitted — the interior rows judge 0 and the earlier silhouette rows stay at = 0 px.")

    # ------------------------------------------------------------------ B4 tiny triangles in the curl band + control at z 20
    st = {L: RP.stl_stats(RP.topo_obj(RP.TOPO7, f"{L} rear door skin")) for L in "LR"}
    st6 = {L: RP.stl_stats(RP.topo_obj(RP.TOPO6, f"{L} rear door skin")) for L in "LR"}
    for L in "LR":
        row("G-TOPO B4", f"{L} rear door skin tiny triangles (c6 {st6[L]['tiny']}, all in the curl band)", st[L]["tiny"],
            f"0, or all in z ≥ 29.0 finished and ≤ c6 per column", st[L]["tiny"] == 0)
    s = RP.topo_obj(RP.TOPO7, "L rear door skin"); C = s.mean(1); i20 = int(np.argmin(np.abs(C[:, 2] - 20 * F)))
    tt = np.array([[s[i20][0], s[i20][0] + [1, 0, 0], s[i20][0] + [0.5, 1e-10, 0]]])
    sc = RP.stl_stats(np.concatenate([s, tt]))
    ctl("G-TOPO B4", "one tiny triangle (area 5e-11) injected in the L skin at z 20 design", "FAIL",
        [row("G-TOPO B4", "L rear door skin tiny triangles", sc["tiny"], "0", sc["tiny"] == 0, kind="c")])

    # ------------------------------------------------------------------ B5 roster (not frozen)
    sd = json.loads((REF / "audit_sidecar.json").read_text())
    has = any("roster" in k for k in sd)
    row("D4 B5", "ruled c7 roster (objects + B1 subpatches) frozen in the sidecar; legacy hash / identity / XOR rows outside it at c6 caps",
        "present" if has else "absent", "present (else NOT JUDGED)", has, "no roster key in ref/audit_sidecar.json: B5 rows NOT JUDGED (counted FAIL)")
    row("D4 B5", "rear-left check: 0 changed px outside the B1 projection at pair-photo-rear-left", "NOT JUDGED", "= 0 px", False,
        "needs the B5 roster / B1 projection (not frozen)")
    DISPUTES.append("dispute4 B5: no c7 roster is frozen in ref/audit_sidecar.json (the auditor's file; I may not author it). The roster-bound "
                    "legacy rows, E7c outside the projected B1 patch and the rear-left check are NOT JUDGED and counted FAIL; the legacy lane "
                    "is reported at its exact c6 caps (12 bad rows, as T3).")

    # ------------------------------------------------------------------ C replacement controls (citations + the SF radial control)
    c6p = json.loads((K.S6 / "packet_f/run/report.json").read_text())
    c6c = c6p["controls"]
    lb = json.loads((K.P / "legacy/report.json").read_text())["base_rows"]
    def cite(i):
        c = c6c[i - 1]; return c, ("FAIL" if any(v == "FAIL" for v in c["rows"].values()) else "PASS")
    c, got = cite(72)
    ctl("D4 C", "#72 on a clean c6 fixture (c6 packet_f control #72, cand = T10e)", "PASS",
        [row("D4 C", f"#72 {k}", v, "PASS", v == "PASS", kind="c") for k, v in c["rows"].items()], "cited: S6/packet_f/run/report.json")
    c, got = cite(56)
    ctl("D4 C", "#72 companion: an illegal sharp edge injected separately (c6 packet_f #56)", "FAIL",
        [row("D4 C", f"#56 {k}", v, "PASS", v == "PASS", kind="c") for k, v in c["rows"].items()], "cited")
    e = lb["E7c 1g.xor"]["value"]
    ctl("D4 C", "#96 clean protected E7c fixture: 0 runs (legacy base_vs_base, B0 against itself)", "PASS",
        [row("D4 C", f"E7c {cam} runs", len(v["runs"]), "= 0", len(v["runs"]) == 0, kind="c") for cam, v in e.items()])
    c, got = cite(96)
    ctl("D4 C", "#96: a connected 2 px run inside the XOR domain on the c6 fixture (c6 packet_f #96)", "FAIL",
        [row("D4 C", f"#96 {k}", v, "PASS", v == "PASS", kind="c") for k, v in c["rows"].items()], "cited")
    NOTES.append("dispute4 C: #72 and #96 misbehave in this candidate's legacy lane exactly as in T3 (T3 report lines 749 / 773). The ruled "
                 "replacements are judged on clean fixtures and pass as required: #72 clean (c6 packet_f #72 PASS) with #56 illegal-sharp FAIL; "
                 "#96 clean 0 runs (legacy base_vs_base) with the 2 px run FAIL (c6 packet_f #96).")
    ctl("G-FOLLOW SF", "dispute4 C SF(d): shut flange 0.30 radially toward the arch centre (SF item 4, clear ≥ 0.2178)", "FAIL",
        [r for r in RP.follow_rows(K.pr("fo_r"), "c") if "shut clear" in r["id"]])
