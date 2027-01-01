"""N15 assembly gates in the body frame (N15-lead-final.md F2 G-DROP/G-NACELLE/G-STAND, F3 G-STANCE CAD + reactions,
F6 G-TRACK/stations). assembly_a380.py RUN [--g-dep-w 0.34 --g-dep-b 0.36] [--controls]
Body frame: X aft, Y starboard, Z up, N12 table at Z 0; N15 table at Z -DROP. Stand: N12 kitrows stand-body.stl (body frame),
base plane = the stand's support face, calibrated on the N12 hang meshes (42.97)."""
import sys, json, math, argparse, subprocess
from pathlib import Path
import numpy as np
import trimesh
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common_a380 import *  # noqa

ZP, DROP = 3.50, 1.80
PITCH = 9.86
HERE = Path(__file__).resolve().parent
PY = str(RR / "n13/gear/venv/bin/python")


def tl(p): return trimesh.load(p, process=False)


def stand_plane():
    """base support plane of the STAND in the body frame: largest coplanar face cluster facing world-down"""
    st = tl(KIT12 / "stand-body.stl")
    up = np.array([-math.sin(math.radians(PITCH)), 0, math.cos(math.radians(PITCH))])
    fn = st.face_normals; ar = st.area_faces
    sel = (fn @ (-up)) > math.cos(math.radians(8))
    # cluster by plane offset
    off = np.einsum("ij,ij->i", st.triangles_center[sel], fn[sel] * -1)
    o = np.round(off, 2)
    vals, inv = np.unique(o, return_inverse=True)
    areas = np.bincount(inv, weights=ar[sel])
    # the base = the lowest (most negative along up) of the large clusters
    big = [i for i in range(len(vals)) if areas[i] > 0.2 * areas.max()]
    cand = []
    for i in big:
        m = inv == i
        n = -(fn[sel][m] * ar[sel][m, None]).sum(0); n /= np.linalg.norm(n)
        d = float(np.mean(st.triangles_center[sel][m] @ n))
        cand.append((d, n, areas[i]))
    d, n, a = min(cand, key=lambda c: c[0])
    pitch = math.degrees(math.atan2(-n[0], n[2]))
    return n, d, pitch, a


def height(v, n, d): return v @ n - d


def n12_stand_cal(n, d):
    hs = []
    for h in ("WR", "WL", "BR", "BL"):
        for b in ("A", "B"):
            p = KIT12 / ("%s-bogie-%s__hang__charcoal.stl" % (h, b))
            if p.exists(): hs.append(height(tl(p).vertices, n, d).min())
    return min(hs)


def rot_y_about(v, c, deg):
    """rotate points v about the axis through c parallel to Y by deg, positive = front-down truck (CCW in (X, Z) plot,
    X aft right, Z up)"""
    t = math.radians(deg); ct, st = math.cos(t), math.sin(t)
    x = v[:, 0] - c[0]; z = v[:, 2] - c[2]
    out = v.copy()
    out[:, 0] = c[0] + x * ct - z * st
    out[:, 2] = c[2] + x * st + z * ct
    return out


def stance_of(tyre_pts):
    """tyre contact points (lowest point of each footprint cluster) and footprint centres per hand"""
    from scipy.spatial import cKDTree
    contacts = []; tyre_cen = {}
    for h in ("WR", "WL", "BR", "BL", "N"):
        v = tyre_pts[h]; zl = v[:, 2].min()
        low = v[v[:, 2] < zl + 0.30]
        lab = -np.ones(len(low), int); k = 0
        tr_ = cKDTree(low[:, :2])
        for s0 in range(len(low)):
            if lab[s0] >= 0: continue
            st_ = [s0]; lab[s0] = k
            while st_:
                q = st_.pop()
                for r in tr_.query_ball_point(low[q, :2], 1.6):
                    if lab[r] < 0: lab[r] = k; st_.append(r)
            k += 1
        for c in range(k):
            pc = low[lab == c]; contacts.append(pc[np.argmin(pc[:, 2])])
        tyre_cen[h] = np.array([[0.5 * (low[lab == c][:, 0].min() + low[lab == c][:, 0].max()), 0.5 * (low[lab == c][:, 1].min() + low[lab == c][:, 1].max())] for c in range(k)])
    contacts = np.array(contacts)
    A_ = np.c_[contacts[:, 0], contacts[:, 1], np.ones(len(contacts))]
    coef, *_ = np.linalg.lstsq(A_, contacts[:, 2], rcond=None)
    res = contacts[:, 2] - A_ @ coef
    return len(contacts), float(np.ptp(res)), math.degrees(math.atan(coef[0])), math.degrees(math.atan(coef[1])), tyre_cen


def track_of(tyre_cen, U):
    tr = {}
    for h in ("WR", "WL", "BR", "BL"):
        c = tyre_cen[h]
        tr[h] = dict(y=0.5 * (c[:, 1].min() + c[:, 1].max()), x=float(np.mean(c[:, 0])), pivot=U[h]["Xpin"], n=len(c))
    return tr["WR"]["y"] - tr["WL"]["y"], tr["BR"]["y"] - tr["BL"]["y"], tr


def track_ok(tw, tb): return abs(tw - 62.28) <= 0.10 and abs(tb - 26.32) <= 0.10
def foreaft_ok(tr): return all(abs(tr[h]["x"] - (167.875 if h[0] == "W" else 184.255)) <= 0.05 and abs(tr[h]["pivot"] - tr[h]["x"] - 2.10) <= 0.05 for h in tr)
def stance_ok(n, spread, pitch, roll, gW): return n == 22 and spread <= 0.020 and abs(pitch) <= 0.05 and abs(roll) <= 0.01 and gW >= 0.050
def drop_ok(drops): return all(abs(x - 1.80) <= 0.03 for x in drops.values())


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--g-dep-w", type=float, default=0.34)
    ap.add_argument("--g-dep-b", type=float, default=0.36); ap.add_argument("--label", default="")
    a = ap.parse_args()
    run = Path(a.run); LOGF[0] = str(run / ("assembly%s.log" % a.label)); open(LOGF[0], "w").close()
    build = json.loads((run / "build.json").read_text())
    cad = json.loads((run / "gates_cad.json").read_text())["res"] if (run / "gates_cad.json").exists() else {}
    B = run / "stl/body"
    U = build["units"]
    out = {}
    # ---------------- G-DROP: per gear, N12 table tyre bottom minus N15 tyre bottom
    n12_bot = {}
    for h in ("WR", "WL", "BR", "BL"):
        n12_bot[h] = min(tl(KIT12 / ("%s-bogie-%s__table__charcoal.stl" % (h, b))).vertices[:, 2].min() for b in ("A", "B"))
    n12_bot["N"] = min(tl(KIT12 / ("N-wheel-%s__fixed__charcoal.stl" % s)).vertices[:, 2].min() for s in ("L", "R"))
    tyre_pts = {}
    for h in ("WR", "WL", "BR", "BL"):
        tyre_pts[h] = tl(B / ("%s-truck__charcoal.stl" % h)).vertices
    tyre_pts["N"] = tl(B / "N__charcoal.stl").vertices
    drops = {h: n12_bot[h] - tyre_pts[h][:, 2].min() for h in tyre_pts}
    ok = drop_ok(drops)
    gate("G-DROP", ok, "table tyre bottom N12 - N15 per gear: " + ", ".join("%s %.3f" % (k, v) for k, v in drops.items()) + " (1.80 +- 0.03, CAD; deposited g_top in paths_a380)")
    # ---------------- G-STANCE (CAD): 22 tyre contact points on one plane
    ncon, spread, pitch, roll, tyre_cen = stance_of(tyre_pts)
    gW = [(U[h]["bore"] - 1.48) / 2 for h in ("WR", "WL")]
    ok = stance_ok(ncon, spread, pitch, roll, min(gW))
    gate("G-STANCE-CAD", ok, "%d tyres, plane spread %.4f (<=0.020), pitch %.4f deg (<=0.05), roll %.4f deg (<=0.01), W pin gaps top/bottom %.3f (>=0.050; centred, CAD); B e = %.3f/%.3f (R/L)" % (
        ncon, spread, pitch, roll, min(gW), U["BR"]["e"], U["BL"]["e"]))
    out["stance"] = dict(n=ncon, spread=spread, pitch=pitch, roll=roll)
    # ---------------- reactions (3-point: N + BL + BR; W floats)
    xn = U["N"]["axle"][0]; xb = U["BR"]["Xpin"]
    shares = {}
    for xcg in (161.797, 166.775):
        n_sh = (xb - xcg) / (xb - xn); shares[xcg] = n_sh
    lever = {xcg: (184.255 - xcg) / (184.255 - 24.85) for xcg in (161.797, 166.775)}
    ok = shares[161.797] >= 0.02 and shares[166.775] > 0 and shares[161.797] < 1
    gate("G-REACT", ok, "airframe on N + BL + BR (W floats: airframe reaction 0, ground = own truck weight); N share %.2f %% at X 161.797 (>=2 %%), %.2f %% at 166.775 (>0), B each %.2f %%; plain lever screen %.2f / %.2f %%" % (
        100 * shares[161.797], 100 * shares[166.775], 50 * (1 - shares[161.797]), 100 * lever[161.797], 100 * lever[166.775]))
    # ---------------- G-TRACK and stations
    tw, tb, tr = track_of(tyre_cen, U)
    ok = track_ok(tw, tb)
    gate("G-TRACK", ok, "W %.3f (62.28 +- 0.10), B %.3f (26.32 +- 0.10); truck centrelines " % (tw, tb) + ", ".join("%s Y %.3f" % (h, tr[h]["y"]) for h in tr))
    ok = foreaft_ok(tr)
    gate("G-FOREAFT", ok, ", ".join("%s bogie centre X %.3f pivot %.3f" % (h, tr[h]["x"], tr[h]["pivot"]) for h in tr) + " (167.875 W / 184.255 B +- 0.05, pivot +2.10)")
    out["track"] = dict(W=tw, B=tb, trucks=tr)
    # ---------------- G-NACELLE
    nac = min(tl(KIT12 / ("GP7270-In%s-%d.stl" % (s, i))).vertices[:, 2].min() for s in ("L", "R") for i in (1, 2, 3))
    table = min(tyre_pts[h][:, 2].min() for h in tyre_pts)
    hn = nac - table
    tyre_top = max(tyre_pts[h][:, 2].max() for h in ("WR", "WL", "BR", "BL")) - table
    gate("G-NACELLE", hn < tyre_top and hn < 7.00, "inboard nacelle lowest point %.3f above the table (< tyre top %.3f, < 7.00)" % (hn, tyre_top))
    out["nacelle"] = hn
    # ---------------- G-STAND
    n, d, spitch, area = stand_plane()
    cal = n12_stand_cal(n, d)
    info("STAND base plane in body frame: normal %s, pitch %.3f deg, area %.1f mm2; N12 lowest hang tyre %.3f (reference 42.97)" % (np.round(n, 5), spitch, area, cal))
    worst = {}
    for h in ("WR", "WL", "BR", "BL"):
        uh = U[h]; kind = uh["kind"]; tag = h
        v = tl(B / ("%s-truck__charcoal.stl" % h)).vertices
        dt = np.array(uh["d_table"])
        res_h = []
        for lab, key in (("dep", "d_hang"), ("cad", "d_hang_cad")):
            dt = np.array(uh["d_table" if lab == "dep" else "d_table_cad"]); sh = np.array(uh[key]) - dt
            g = float(np.hypot(*uh[key]))
            vv = v + np.array([sh[0], 0, sh[1]])
            pin = np.array([uh["Xpin"] + sh[0], 0, ZP - DROP + sh[1]])
            st = cad.get(h, {}).get("stops", {})
            ang = (st.get("hang_" + lab) or [uh["hang"]])[0] or uh["hang"]
            sweep_min = 1e9
            for aa in np.linspace(0, ang, 9):
                hh = height(rot_y_about(vv, pin, aa), n, d).min(); sweep_min = min(sweep_min, hh)
            at_hang = height(rot_y_about(vv, pin, ang), n, d).min()
            res_h.append((lab, g, ang, at_hang, sweep_min))
        worst[h] = res_h
    lo = min(r[3] for h in worst for r in worst[h])
    los = min(r[4] for h in worst for r in worst[h])
    info("G-STAND (assembly screen, superseded by the deposited world gate G-STAND-PROP(ab) in stand/world-*; this reader's base plane is calibrated to the stand bottom): lowest tyre at the solved hang %.3f (>= 40.50; N12 cal %.3f vs 42.97); swept 0..hang min %.3f; " % (lo, cal, los) +
         "; ".join("%s %s" % (h, ", ".join("%s g%.2f hang %.2f -> %.3f (swept %.3f)" % r for r in worst[h])) for h in worst) + " -> %s vs 40.50" % ("above" if lo >= 40.50 else "below"))
    out["stand"] = dict(lowest=lo, swept=los, cal=cal, pitch=spitch, per=worst)
    # screen formula
    for gt, gb in ((0.20, 0.20), (0.263, 0.263), (0.36, 0.36), (0.40, 0.40)):
        info("G-STAND screen 42.97 - (1.80 + %.3f)*0.9852 - %.3f = %.3f" % (gt, gb, 42.97 - (1.80 + gt) * 0.9852 - gb))
    # ---------------- controls (same readers, mutated inputs; each must FAIL its gate)
    def shifted(dz=None, dy=None):
        t = {h: v.copy() for h, v in tyre_pts.items()}
        for h, d in (dz or {}).items(): t[h][:, 2] += d
        for h, d in (dy or {}).items(): t[h][:, 1] += d
        return t
    n12_pts = {h: np.vstack([tl(KIT12 / ("%s-bogie-%s__table__charcoal.stl" % (h, b))).vertices for b in ("A", "B")]) for h in ("WR", "WL", "BR", "BL")}
    n12_pts["N"] = np.vstack([tl(KIT12 / ("N-wheel-%s__fixed__charcoal.stl" % s_)).vertices for s_ in ("L", "R")])
    d12 = {h: n12_bot[h] - n12_pts[h][:, 2].min() for h in n12_pts}
    ctl("G-DROP N12 lengths", drop_ok(d12), "N12 table meshes as the N15 gear: drops " + ", ".join("%s %.3f" % kv for kv in d12.items()))
    c = stance_of(shifted(dz={"WR": 1.80, "WL": 1.80}))
    ctl("G-STANCE-CAD W-only +1.80 (W left at N12 length)", stance_ok(c[0], c[1], c[2], c[3], min(gW)), "%d tyres, spread %.4f, pitch %.4f, roll %.4f" % c[:4])
    c = stance_of(shifted(dz={"BR": 0.05}))
    ctl("G-STANCE-CAD BR +0.05", stance_ok(c[0], c[1], c[2], c[3], min(gW)), "%d tyres, spread %.4f, pitch %.4f, roll %.4f" % c[:4])
    # F3 controls as ruled: a 0.020 B-hand mismatch; g_top omitted (both B tyres up by their deposited e); one W bore gap closed
    c = stance_of(shifted(dz={"BR": 0.020}))
    ctl("G-STANCE-CAD F3 0.020 B-hand mismatch (BR +0.020)", stance_ok(c[0], c[1], c[2], c[3], min(gW)), "%d tyres, spread %.4f, pitch %.4f, roll %.4f (ruling: roll 0.0435 fails)" % c[:4])
    c = stance_of(shifted(dz={"BR": U["BR"]["e"], "BL": U["BL"]["e"]}))
    ctl("G-STANCE-CAD F3 g_top omitted (B +e %.3f/%.3f)" % (U["BR"]["e"], U["BL"]["e"]), stance_ok(c[0], c[1], c[2], c[3], min(gW)), "%d tyres, spread %.4f, pitch %.4f, roll %.4f (ruling: pitch 0.0719 fails)" % c[:4])
    gW0 = [0.0 if h == "WR" else (U[h]["bore"] - 1.48) / 2 for h in ("WR", "WL")]
    ctl("G-STANCE-CAD F3 WR bore gap closed (bore = pin 1.48)", stance_ok(ncon, spread, pitch, roll, min(gW0)), "%d tyres, spread %.4f, pitch %.4f, roll %.4f, W pin gaps %s (>= 0.050: the W truck no longer floats)" % (ncon, spread, pitch, roll, gW0))
    for dd in (2.00, 3.10):
        tp2 = shifted(dz={h: -(dd - 1.80) for h in tyre_pts}); table2 = min(tp2[h][:, 2].min() for h in tp2)
        ctl("G-NACELLE drop %.2f" % dd, (nac - table2) < tyre_top and (nac - table2) < 7.00, "inboard nacelle %.3f above the table (< 7.00)" % (nac - table2))
    ten = stance_of(shifted(dy={"BR": 0.30}))[4]
    tw2, tb2, _ = track_of(ten, U)
    ctl("G-TRACK B +0.30", track_ok(tw2, tb2), "W %.3f B %.3f" % (tw2, tb2))
    U2 = json.loads(json.dumps(U)); U2["BR"]["Xpin"] = 184.875; U2["BL"]["Xpin"] = 184.875
    _, _, tr2 = track_of(tyre_cen, U2)
    ctl("G-FOREAFT pivot at the B strut X 184.875", foreaft_ok(tr2), ", ".join("%s pivot %.3f - centre %.3f = %.3f" % (h, tr2[h]["pivot"], tr2[h]["x"], tr2[h]["pivot"] - tr2[h]["x"]) for h in ("BR", "BL")))
    sh2 = (xb - 185.0) / (xb - xn)
    ctl("G-REACT CG at X 185.0 (aft of the B pivot)", sh2 >= 0.02 and sh2 < 1, "N share %.2f %%" % (100 * sh2))
    (run / ("assembly%s.json" % a.label)).write_text(json.dumps(out, indent=1, default=str))
    return out


if __name__ == "__main__":
    main()
