"""C30 FC3: G2-height (table plane -> fin top, 96.65 +- 0.30) with the datum check, and the decomposition of the excess against the
ACAP p.28 side view at matched scale (terms within +-0.30 each): (1) fin tip above the crown at the fin-root LE; (2) keel above the table
at the wing-root LE and at the body-gear station; (3) pitch of the fuselage reference line (keel line fit) vs the table.

Model: installed frame, fuselage fore+aft STLs; table plane = mean z of the 18 placed tyre contacts (truck30/nose30 tyres via
place_unit at the static stance, trucks at 0 deg).  Datum check |table - min tyre-contact z| <= 0.02; control: the installed origin
(z = 0, i.e. fin top 95.925) is rejected by the datum check.
Drawing: ref/pages/p028_0.png (ACAP D6-58326 p.22 = PDF p.28), opened 5x5 to strip the grid; x scale from the 225 ft 2 in (68.63 m)
fuselage dimension extension lines (x 484 -> 1985 px), y scale = x scale x (grid pitch y / grid pitch x) (scan anisotropy, measured).
usage: c30g2h.py RUN OUT_JSON
"""
import c31paths as CP  # noqa: E402  (C31b: configurable scratch roots)
import json
import sys
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image
from scipy import ndimage as nd

sys.path.insert(0, str(Path(__file__).parent))
import c30geo as G  # noqa: E402

REF = CP.c30("ref/pages/p028_0.png")
K = 200.0 / 1000.0                     # mm (1:200) -> m full size: 1 mm = 0.2 m
TARGET, TOL, TERM_TOL = 96.65, 0.30, 0.30


# ------------------------------------------------------------------ model
def tyre_contacts():
    z = []
    for g in G.UNITS:
        if g == "Gear_Nose":
            _, tyre, _ = G.nose30(oleo="slim", extend=True)
        else:
            _, tyre, _ = G.truck30("wing" if "Wing" in g else "body", bore=1.78, keep_parts=True)
            # truck30 tyres are in the truck frame (pivot at the origin, tyre bottoms at table_w); the leg frame = unit frame
        m = G.place_unit(tyre, g)
        v, f = G.mesh_arrays(m)
        tm = trimesh.Trimesh(v, f, process=True)
        for part in tm.split(only_watertight=False):
            z.append(float(part.bounds[0][2]))
    return np.array(z)


def fuselage(run):
    geo = json.loads((run / "geometry.json").read_text())
    ms = [trimesh.load(run / "stl" / p["stl"], process=False) for grp in ("Fuselage_Fore", "Fuselage_Aft") for p in geo["parts"][grp]]
    return trimesh.util.concatenate(ms)


def silhouettes(m, xs, half=0.4):
    v, f = m.vertices, m.faces
    tri = v[f]
    lo_x, hi_x = tri[:, :, 0].min(1), tri[:, :, 0].max(1)
    up, dn = [], []
    for x in xs:
        sel = (lo_x <= x + half) & (hi_x >= x - half)
        if not sel.any():
            up.append(np.nan); dn.append(np.nan); continue
        sec = m.section(plane_origin=(x, 0, 0), plane_normal=(1, 0, 0))
        if sec is None:
            up.append(np.nan); dn.append(np.nan); continue
        p = sec.vertices
        up.append(float(p[:, 2].max())); dn.append(float(p[:, 2].min()))
    return np.array(up), np.array(dn)


# ------------------------------------------------------------------ drawing
def drawing():
    a = np.array(Image.open(REF).convert("L")) < 128
    y0, y1, x0, x1 = 1360, 1880, 440, 2120
    o = nd.binary_opening(a[y0:y1, x0:x1], structure=np.ones((5, 5)))
    sx = (1985.0 - 484.0) / 68.63                          # px per m, horizontal (225 ft 2 in)
    sy = sx * 33.8658 / 34.1823                            # grid pitch y / x (measured over 83 / 51 lines)
    ground = 1832.0 - y0                                   # stroke centre of the ground line (rows 1827-1837)
    nose_px = 484.0 - x0

    def strokes(col):
        ix = np.nonzero(col)[0]
        if not len(ix):
            return []
        runs, s = [], [ix[0]]
        for i in ix[1:]:
            if i - s[-1] <= 1:
                s.append(i)
            else:
                runs.append((s[0], s[-1])); s = [i]
        runs.append((s[0], s[-1]))
        return [((r0 + r1) / 2.0, r1 - r0 + 1) for r0, r1 in runs]

    def at(xm):
        c = int(round(nose_px + xm * sx))
        st = [s for s in strokes(o[:, c]) if s[0] < ground - 8]
        return [((ground - yc) / sy, w) for yc, w in st]
    return dict(o=o, sx=sx, sy=sy, ground=ground, nose=nose_px, at=at)


def main():
    run, out = Path(sys.argv[1]), Path(sys.argv[2])
    R = {}
    zc = tyre_contacts()
    table = float(zc.mean())
    m = fuselage(run)
    fin_top = float(m.bounds[1][2])
    nose_x = float(m.bounds[0][0])
    H = fin_top - table
    datum_ok = len(zc) == 18 and abs(table - zc.min()) <= 0.02 and np.ptp(zc) <= 0.02
    R.update(tyres=len(zc), table=round(table, 4), contact_spread=round(float(np.ptp(zc)), 4), fin_top=round(fin_top, 4),
             H=round(H, 4), H_m=round(H * K, 4))
    print(f"DATUM table plane = mean of {len(zc)} tyre contacts z {table:.4f} (spread {np.ptp(zc):.4f}); "
          f"check |table - min| {abs(table - zc.min()):.4f} <= 0.02: {'PASS' if datum_ok else 'FAIL'}")
    bad_datum = 0.0                                        # installed origin as the datum (fin top 95.925)
    c_ok = abs(bad_datum - zc.min()) <= 0.02
    print(f"CONTROL G2-height datum = installed origin (fin top {fin_top:.3f}): "
          f"{'REJECTED by the datum check - NEGATIVE CONTROL OK' if not c_ok else 'ACCEPTED - CONTROL BROKEN'} (|0 - min contact| {abs(zc.min()):.4f})")
    g_ok = datum_ok and abs(H - TARGET) <= TOL
    print(f"GATE G2-height table -> fin top {H:.3f} vs {TARGET} +- {TOL}: {'PASS' if g_ok else 'FAIL'} (excess {H - TARGET:+.3f} mm, "
          f"{(H - TARGET) * K:+.3f} m)")
    # FD1 controls: the untrimmed fuselage (this run's base build, before fin_trim) and a -2.00 over-trim (same map, k from h-2)
    ft = json.loads((run / "geometry.json").read_text()).get("c30", {}).get("fin_trim")
    H_un = None
    if ft:                                                # exact inverse of the fin_trim map z' = z_root + k (z - z_root)
        zr, kk = float(ft["z_root"]), float(ft["k"])
        H_un = zr + (fin_top - zr) / kk - table
    if H_un is not None:
        for lab, h_ in (("untrimmed (inverse fin_trim map)", H_un), ("over-trim -2.00 (z_root map, h-2)", H_un - 2.0)):
            ok_ = abs(h_ - TARGET) <= TOL
            print(f"CONTROL G2-height {lab}: {h_:.3f} -> {'FAIL (as required) - NEGATIVE CONTROL OK' if not ok_ else 'PASSED - CONTROL BROKEN'}")
        R.update(H_untrimmed=round(H_un, 4))
    # ---- drawing
    D = drawing()
    o, sx, sy, gnd, nose = D["o"], D["sx"], D["sy"], D["ground"], D["nose"]
    # fin top: the fin-tip chord = first row (below the plan view, rows >= 25) with a >= 40 px horizontal run right of 80 % length
    c0 = int(nose + 0.80 * 68.63 * sx)
    rows = [r for r in range(25, int(gnd) - 50) if o[r, c0:].sum() >= 40]
    r0 = rows[0]; r1 = r0
    while r1 + 1 in rows:
        r1 += 1
    cc = np.nonzero(o[r0:r1 + 1, c0:].any(0))[0] + c0
    brk = np.nonzero(np.diff(cc) > 3)[0]
    ft = ((r0 + r1) / 2.0, float(cc[brk[0]] if len(brk) else cc.max()))
    fin_m = (gnd - ft[0]) / sy; fin_x_m = (ft[1] - nose) / sx
    R["drawing"] = dict(px_per_m_x=round(sx, 4), px_per_m_y=round(sy, 4), fin_top_m=round(fin_m, 4), fin_top_x_m=round(fin_x_m, 3))
    print(f"ACAP p.28 drawing: table -> fin top {fin_m:.3f} m at x {fin_x_m:.2f} m from the nose (text H 19.33 m; p.30 K 18.34-19.58 m); "
          f"x {sx:.3f} px/m, y {sy:.3f} px/m")
    # ---- profiles: model vs drawing at matched stations (metres from the nose)
    xs_m = np.arange(2.0, 66.0, 0.5)
    up, dn = silhouettes(m, nose_x + xs_m / K)
    up_m, dn_m = (up - table) * K, (dn - table) * K
    # drawing outline = the stroke nearest the model outline (within 0.6 m): rejects plan-view, dimension and engine lines
    d_up, d_dn = [], []
    for xm, mu, md in zip(xs_m, up_m, dn_m):
        hs = [h for h, w in D["at"](xm)]
        nu = min(hs, key=lambda h: abs(h - mu), default=np.nan); nd = min(hs, key=lambda h: abs(h - md), default=np.nan)
        d_up.append(nu if abs(nu - mu) <= 0.6 else np.nan); d_dn.append(nd if abs(nd - md) <= 0.6 else np.nan)
    d_up, d_dn = np.array(d_up), np.array(d_dn)
    # keel: the LOWEST stroke (overlay check: the nearest-stroke pick locks onto fairing/flap lines 0.2-0.4 m above the belly)
    d_low = np.array([min([h for h, w in D["at"](xm)], default=np.nan) for xm in xs_m])
    d_dn = d_low
    R["profiles"] = dict(x_m=xs_m.tolist(), model_up=up_m.round(4).tolist(), model_dn=dn_m.round(4).tolist(),
                         acap_up=[None if not np.isfinite(v) else round(float(v), 4) for v in d_up],
                         acap_dn=[None if not np.isfinite(v) else round(float(v), 4) for v in d_dn])
    def local(diff, xc, hw=3.0):
        s_ = (np.abs(xs_m - xc) <= hw) & np.isfinite(diff); v = diff[s_]
        v = v[np.abs(v - np.median(v)) <= 0.15]
        return float(np.mean(v)), int(len(v))
    st = {"wing_root_LE": 26.0, "body_gear": float(G.UNITS["Gear_L_Body"]["x"] * G.S * K - nose_x * K)}
    kd, cdif = dn_m - d_dn, up_m - d_up
    kw = ((xs_m >= 13.0) & (xs_m <= 22.0)) | ((xs_m >= 45.0) & (xs_m <= 56.0))       # clean keel windows (no nacelle/gear)
    dk = kd[kw]; g_ = np.isfinite(dk) & (np.abs(dk - np.nanmedian(dk)) < 0.5)
    ks, ki = np.linalg.lstsq(np.vstack([xs_m[kw][g_], np.ones(g_.sum())]).T, dk[g_], rcond=None)[0]
    t2 = {k_: round(float((ks * xc + ki) / K), 4) for k_, xc in st.items()}
    R["keel_pts"] = int(g_.sum())
    # (3) pitch: slope of (model - drawing) along the crown line 8-44 m (clean upper outline), times the fin-tip lever
    win = (xs_m >= 8.0) & (xs_m <= 44.0) & np.isfinite(cdif)
    dk = cdif[win]; good = np.abs(dk - np.median(dk)) <= 0.15
    A = np.vstack([xs_m[win][good], np.ones(good.sum())]).T
    slope, icpt = np.linalg.lstsq(A, dk[good], rcond=None)[0]
    lever = fin_x_m - st["body_gear"]
    t3 = round(float(slope * lever / K), 4)
    crown_off = round(float((slope * st["body_gear"] + icpt) / K), 4)     # crown height offset (stance as seen at the crown)
    # (1) fin above crown at the fin-root LE (model LE: upper outline rises > 0.25 m above the 44-52 m crown)
    crown_w = (xs_m >= 44.0) & (xs_m <= 52.0)
    cm = float(np.nanmedian(up_m[crown_w])); cd = float(np.nanmedian(d_up[crown_w]))
    le_m = next(x for x, h in zip(xs_m, up_m) if x > 52 and h > cm + 0.25); le_d = le_m
    fin_above_d = fin_m - cd; fin_above_m = H * K - cm
    t1 = round(float((fin_above_m - fin_above_d) / K), 4)
    R["depth_mm"] = {k_: round(float(t2[k_] - crown_off), 4) for k_ in t2}   # keel term minus crown offset = belly depth difference
    resid = round(float((H * K - fin_m) / K) - t1 - (cm - cd) / K, 4)
    R["terms_mm"] = dict(t1_fin_above_crown=t1, t2_keel_above_table=t2, t3_pitch=t3, residual=resid,
                         model_vs_drawing_total=round(float((H * K - fin_m) / K), 4), drawing_vs_text_mm=round(float((fin_m - 19.33) / K), 4),
                         fin_root_LE_m=dict(acap=float(le_d), model=float(le_m)), crown_m=dict(acap=round(float(cd), 4), model=round(float(cm), 4)),
                         crown_slope_diff_rad=round(float(slope), 6), crown_offset_at_gear_mm=crown_off, crown_44_52_offset_mm=round((cm - cd) / K, 4))
    for nm, v in (("(1) fin tip above crown at the fin-root LE", t1), ("(2) keel above table @ wing-root LE", t2["wing_root_LE"]),
                  ("(2) keel above table @ body gear", t2["body_gear"]), ("(3) pitch (crown-line slope x lever)", t3)):
        print(f"TERM {nm}: {v:+.3f} mm vs ACAP p.28 -> {'IN' if abs(v) <= TERM_TOL else 'OUT OF'} tolerance +-{TERM_TOL}")
    print(f"crown offset at body gear {crown_off:+.3f} mm, at 44-52 m {(cm - cd) / K:+.3f} mm; belly-depth difference (keel term - crown offset) "
          f"{R['depth_mm']}; keel pts {R['keel_pts']}")
    print(f"TOTAL model - drawing {R['terms_mm']['model_vs_drawing_total']:+.3f} mm (residual {resid:+.3f}); drawing - text 19.33 m "
          f"{R['terms_mm']['drawing_vs_text_mm']:+.3f} mm")
    gi = abs(t1) <= TERM_TOL
    print(f"GATE G-fin (i) fin-above-crown vs ACAP p.28 |d| <= {TERM_TOL}: {'PASS' if gi else 'FAIL'} ({t1:+.4f} mm)")
    if H_un is not None:
        tc = t1 + (H_un - H)
        print(f"CONTROL G-fin (i) untrimmed fin: {tc:+.4f} mm -> {'FAIL (as required) - NEGATIVE CONTROL OK' if abs(tc) > TERM_TOL else 'PASSED - CONTROL BROKEN'}")
    R.update(gate=g_ok, datum_ok=datum_ok, control_rejected=not c_ok, gfin_i=gi)
    # overlay sheet: drawing (grid-stripped) + model silhouettes (red) at matched scale
    img = np.stack([np.where(o, 0, 255)] * 3, -1).astype(np.uint8)
    for arr, col in ((up_m, (255, 0, 0)), (dn_m, (255, 0, 0)), (d_up, (0, 160, 0)), (d_dn, (0, 160, 0))):
        for xm, h in zip(xs_m, arr):
            if np.isfinite(h):
                cx, cy = int(round(nose + xm * sx)), int(round(gnd - h * sy))
                img[max(cy - 2, 0):cy + 3, max(cx - 2, 0):cx + 3] = col
    full = m.vertices
    for vx, vz in zip(*[full[::7, 0], full[::7, 2]]):
        cx, cy = int(round(nose + (vx - nose_x) * K * sx)), int(round(gnd - (vz - table) * K * sy))
        if 0 <= cx < img.shape[1] and 0 <= cy < img.shape[0]:
            img[cy, cx] = (255, 120, 120)
    Image.fromarray(img).save(out.with_suffix(".png"))
    out.write_text(json.dumps(R, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))


if __name__ == "__main__":
    main()
