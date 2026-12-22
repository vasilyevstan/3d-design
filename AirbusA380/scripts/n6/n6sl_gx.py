"""N6 lead final section 4 GX-SL: snap-lug fit, deposited P4 bogies (packed/sliced stock) vs the shipped P5 legs (5095ee85).
    n6sl_gx.py SL_OUT [OUT_JSON]
One registration per bogie: bar centred on the mean deposited notch mid-line, lug centred in the fork gap.
Stations: y every 0.05 over the lug (|y| <= 0.70), z every 0.02. Bounds: low/high from the shrunk/grown bead footprints.
Items: (1) c_x = notch - bar in [0, 0.06] at every body station (z over the seated bar); (2) v = lip underside - bar top
in [0, 0.14] per station, K = bar - mouth in [0.04, 0.09] per station, per-side lip overlap >= 0.015; (3) CAD arm L;
(4) c_y = fork gap - lug in [0.02, 0.16], per side >= 0; insertion sweep 0.01 (only lip overlap, <= K/2 per side, none
elsewhere); (5) arm strain <= 1.5 %, pull-off 0.05..1.6 N. Controls (must FAIL through the same extraction): k15 P4
(d7e68299), N5 published P4 (e95045d7, k14 gear project plate 1), one WR lip deleted in the stock, the challenger's
51 %-positive patch specimen. Exit 1 on a failed gate or a passing control."""
import json
import sys
from pathlib import Path

import numpy as np
import shapely as sh
import shapely.affinity as sa

import n5_gear as G
import n5_screen as S
import n6opt2 as O

R = O.R
HB = O.HB
YS = np.round(np.arange(-.65, .651, .05), 3)   # over the deposited lug: shrunk half-thickness >= 0.687 (|y| = 0.70 lies outside it)
E, MU, T_ARM = 3500., .30, .50
CUFF = 1.30


def legs():
    lay5 = json.loads((O.P5_DIR/"layout.json").read_text())
    LL = S.layers_of(O.P5_DIR)
    FX, FN = S.footprints(LL, lay5, True), S.footprints(LL, lay5, False)
    res = {}
    for nm, h, left in (("WR-leg", "WR", False), ("WL-leg", "WR", True), ("BR-leg", "BR", False), ("BL-leg", "BR", True)):
        mx, mn = O.leg_measure(FX, lay5, nm, h, left), O.leg_measure(FN, lay5, nm, h, left)
        bh = [r for r in mx["rows"]]
        res[nm] = dict(bw_max=mx["w_max"], bw_min=mn["w_min"], gap=mx["gap"], gap_n=mn["gap"],
                       bot_min=min(r["bot"] for r in mx["rows"]), bot_max=max(r["bot"] for r in mn["rows"]))
    return res


def bar_h():
    # deposited bar height (challenger: bar bottom -0.6964 on the shipped legs; top symmetric about the CAD centre is
    # not assumed: measured from the leg sections' upper bound below the cheeks would need the yoke; use 1.392 +- 0.001
    # measured from the P5 bar x width rows (square bar, same perimeter beads)
    return 1.392, 1.393


def width(sec, cx, z):
    cut = sec.intersection(sh.LineString([(cx-3, z), (cx+3, z)]))
    xs = [p for g in sh.get_parts(cut) for p in sh.get_coordinates(g)[:, 0]]
    l = max([x for x in xs if x < cx] or [cx-3]); r = min([x for x in xs if x > cx] or [cx+3])
    return l, r


def sections(FP, name, info, tilt, inject=None):
    out = {}
    for ys in YS:
        s = O.bogie_sec(FP, name, info, float(ys))
        if s.is_empty:
            continue
        s = sa.rotate(s, tilt, origin=(0, 0))
        if inject:
            s = inject(s)
        out[float(ys)] = s
    return out


def measure(SX, SN, lg, name, info, tilt):
    """SX/SN: grown/shrunk leg-frame sections per y station."""
    bwx, bwn = lg["bw_max"], lg["bw_min"]
    bhn, bhx = bar_h()
    # registration centre: mean mid-line of the notch body rows (grown), z -0.5..+0.4 (below any lip)
    mids = []
    for ys, s in SX.items():
        for z in np.arange(-.50, .401, .02):
            if not s.contains(sh.Point(0, z)):
                l, r = width(s, 0., z)
                mids.append((l+r)/2)
    cx = float(np.median(mids)) if mids else 0.
    # seat: bar bottom on the highest floor point under the bar span (grown -> highest floor, shrunk -> lowest)
    def floor(s, bw):
        f = s.intersection(sh.box(cx-bw/2, -1.6, cx+bw/2, -.30))
        return max((g.bounds[3] for g in sh.get_parts(f) if g.bounds[1] < -.6), default=None) if not f.is_empty else None
    flx = max(v for v in (floor(s, bwx) for s in SX.values()) if v is not None)
    fln = max(v for v in (floor(s, bwn) for s in SN.values()) if v is not None)
    st = []
    for ys in SX:
        sx, sn = SX[ys], SN.get(ys, SX[ys])
        rows = []
        for z in np.arange(fln+.01, fln+bhn-.005, .02):          # body rows over the seated bar
            lx, rx = width(sx, cx, z); ln, rn = width(sn, cx, z)
            rows.append((z, (rx-lx)-bwx, (rn-ln)-bwn))
        cxl = min(r[1] for r in rows); cxh = max(r[2] for r in rows)
        # lips: material above the seated bar within the bar span
        def lip_under(s, bw, top):
            f = s.intersection(sh.box(cx-bw/2, top-.30, cx+bw/2, 1.6))
            zs = [g.bounds[1] for g in sh.get_parts(f) if g.bounds[1] > top-.30]
            return min(zs) if zs else None
        lux = lip_under(sx, bwx, flx+bhx); lun = lip_under(sn, bwn, fln+bhn)
        if lux is None or lun is None:
            st.append(dict(y=ys, cx=(cxl, cxh), v=None, K=None, ov=(0., 0.), mouth=None)); continue
        v_lo = lux-(flx+bhx); v_hi = lun-(fln+bhn)
        lr = []
        for z in np.arange(lun+.01, lun+.36, .02):
            lx, rx = width(sx, cx, z); ln, rn = width(sn, cx, z)
            lr.append((z, lx, rx, ln, rn))
        lr = [r for r in lr if r[2]-r[1] < 1.6 and r[4]-r[3] < 1.6]
        if not lr:
            st.append(dict(y=ys, cx=(cxl, cxh), v=(v_lo, v_hi), K=None, ov=(0., 0.), mouth=None)); continue
        mouth_x = min(r[2]-r[1] for r in lr); mouth_n = min(r[4]-r[3] for r in lr)
        K = (bwn-mouth_n, bwx-mouth_x)
        ovl = max(r[3] for r in lr)-(cx-bwn/2); ovr = (cx+bwn/2)-min(r[4] for r in lr)
        st.append(dict(y=ys, cx=(cxl, cxh), v=(v_lo, v_hi), K=K, ov=(ovl, ovr), mouth=(mouth_n, mouth_x), lux=lux))
    # lug y (bogie frame windows; between the cheeks, above the beam)
    yx = O.lug_y(FPX[0], name, info, (-O.RC, O.RC), (-.55, 1.0))
    yn = O.lug_y(FPN[0], name, info, (-O.RC, O.RC), (-.55, 1.0))
    gap = lg["gap"][1]-lg["gap"][0]; gapn = lg["gap_n"][1]-lg["gap_n"][0]
    cy = (gap-max(yx["ts"]), gapn-min(yn["ts"]))
    # sweep: bar from 0.40 above the lip top down to the seat, 0.01 steps
    bad, depth = [], [0., 0.]
    for ys, s in SX.items():
        for zb in np.arange(fln+2.0, fln-1e-9, -.01):
            b = sh.box(cx-bwx/2, zb, cx+bwx/2, zb+bhx)
            ov = b.intersection(s)
            for g in sh.get_parts(ov):
                if g.area < 1e-7:
                    continue
                x0, z0, x1, z1 = g.bounds
                st_ = next((q for q in st if q["y"] == ys), None)
                lipz = st_ and st_.get("lux") is not None and z0 >= st_["lux"]-.011
                if not lipz:
                    bad.append((ys, round(zb, 3), [round(c, 3) for c in g.bounds]))
                side = 0 if (x0+x1)/2 < cx else 1
                depth[side] = max(depth[side], x1-x0)
    top = max(s.bounds[3] for s in SX.values())
    return dict(cx_reg=cx, floor=(fln, flx), stations=st, cy=cy, gap=gap, lug=(min(yn["ts"]), max(yx["ts"])),
                sweep_bad=bad[:6], n_bad=len(bad), depth=depth, top=top)


FPX, FPN = [None], [None]


def judge(m, info_n, tag, log=print, L=None):
    st = m["stations"]
    fails = []
    cxs = [q["cx"] for q in st]
    lo, hi = min(c[0] for c in cxs), max(c[1] for c in cxs)
    if lo < 0 or hi > .06:
        fails.append("c_x %.4f..%.4f" % (lo, hi))
    vs = [q["v"] for q in st if q["v"]]
    Ks = [q["K"] for q in st if q["K"]]
    ovs = [q["ov"] for q in st]
    if len(vs) < len(st) or len(Ks) < len(st):
        fails.append("lip missing at %d stations" % (len(st)-min(len(vs), len(Ks))))
    if vs and (min(v[0] for v in vs) < 0 or max(v[1] for v in vs) > .14):
        fails.append("v")
    if Ks and (min(k[0] for k in Ks) < .04 or max(k[1] for k in Ks) > .09):
        fails.append("K")
    if min(min(o) for o in ovs) < .015:
        fails.append("side overlap")
    if not (.02 <= m["cy"][0] and m["cy"][1] <= .16) or m["cy"][0] < 0:
        fails.append("c_y")
    Kmax = max((k[1] for k in Ks), default=0.)
    if m["n_bad"] or max(m["depth"]) > Kmax/2+1e-9 and Kmax > 0:
        fails.append("sweep (%d non-lip overlaps, depth %.4f/%.4f vs K/2 %.4f)" % (m["n_bad"], *m["depth"], Kmax/2))
    log("GX-SL %s %s: reg cx %.4f, seat floor %.4f..%.4f | c_x %.4f..%.4f [0,0.06] | v %s [0,0.14] | K %s [0.04,0.09] | side overlap min %.4f (>=0.015) | "
        "lug %.4f..%.4f gap %.4f c_y %.4f..%.4f [0.02,0.16] | sweep non-lip overlaps %d, lip depth %.4f/%.4f | arm top %.3f (cuff %.2f) -> %s"
        % (tag, "", m["cx_reg"], *m["floor"], lo, hi, ("%.4f..%.4f" % (min(v[0] for v in vs), max(v[1] for v in vs))) if vs else "none",
           ("%.4f..%.4f" % (min(k[0] for k in Ks), max(k[1] for k in Ks))) if Ks else "none", min(min(o) for o in ovs),
           *m["lug"], m["gap"], *m["cy"], m["n_bad"], *m["depth"], m["top"], CUFF, "PASS" if not fails else "FAIL " + "; ".join(fails)))
    return not fails, Kmax


def mech(Kmax, Ls, lug_t, log):
    d = Kmax/2
    I = lug_t*T_ARM**3/12
    eps = max(3*T_ARM*d/(2*L**2) for L in Ls)
    ta = d/.12
    F = sum(3*E*I/L**3 for L in Ls)*d*(ta+MU)/(1-MU*ta)
    ok = eps <= .015 and .05 <= F <= 1.6
    return ok, eps, F


def run_set(p4dir, info, lg, names, inject=None, tag=""):
    lay = json.loads((p4dir/"layout.json").read_text())
    LB = S.layers_of(p4dir)
    FPX[0], FPN[0] = S.footprints(LB, lay, True), S.footprints(LB, lay, False)
    out = {}
    for name in names:
        i = info[name]
        tilt = i.get("stop", 0.)
        leg = ("W" if i["hand"][0] == "W" else "B")+("L" if i.get("left") else "R")+"-leg"
        inj = inject(name) if inject else None
        SX = sections(FPX[0], name, info, tilt, inj); SN = sections(FPN[0], name, info, tilt, inj)
        out[name] = measure(SX, SN, lg[leg], name, info, tilt)
    return out


def main():
    a = sys.argv[1:]
    sl = Path(a[0]).resolve()
    info = json.loads((sl/"info.json").read_text()); info.pop("_cost", None)
    lg = legs()
    for k, v in lg.items():
        print("P5 %s (shipped): bar x %.4f..%.4f, bar bottom %.4f..%.4f, fork gap %s = %.4f" % (k, v["bw_min"], v["bw_max"], v["bot_min"], v["bot_max"],
              np.round(v["gap"], 4).tolist(), v["gap"][1]-v["gap"][0]), flush=True)
    names = list(O.PLATE)
    M = run_set(sl/"bogies", info, lg, names)
    allok, res = True, {}
    for n in names:
        ok, Kmax = judge(M[n], info[n], n)
        Ls = [info[n]["arm_L"]["fwd"], info[n]["arm_L"]["aft"]]
        Lmin = min(Ls); need = 1.94 if info[n]["tilted"] else 1.74
        okm, eps, F = mech(Kmax, Ls, info[n]["lug_t"], print)
        okL = Lmin >= need
        print("GX-SL %s item 3 arm free length (lip top - beam top at the outer face, leg frame) fwd %.3f aft %.3f (>= %.2f) -> %s; "
              "item 5 at deposited K_max %.4f: strain %.3f %% (<= 1.5), pull-off %.3f N (0.05..1.6) -> %s" % (
                  n, *Ls, need, "PASS" if okL else "FAIL", Kmax, 100*eps, F, "PASS" if okm else "FAIL"), flush=True)
        res[n] = dict(M[n], ok_fit=ok, Kmax=Kmax, L=Ls, okL=okL, eps=eps, F=F, okm=okm)
        allok &= ok and okm
        res[n]["okL"] = okL
    Lall = all(res[n]["okL"] for n in names)
    print("GATE GX-SL fit items 1,2,4,5 (8 bogies, deposited):", "PASS" if allok else "FAIL", "| item 3 arm L:", "PASS" if Lall else "FAIL", flush=True)
    # ---------------- controls ----------------
    c_ok = True
    # (a) k15 P4 d7e68299 (o2/r2k)
    ik = json.loads((R/"n6/o2/r2k/info.json").read_text()); ik.pop("_cost", None)
    Mk = run_set(R/"n6/o2/r2k/bogies", ik, lg, ["WR-bogie", "WR-bogie-T", "BR-bogie-T"])
    bad = True
    for n, m in Mk.items():
        ok, _ = judge(m, ik[n], "CONTROL k15 "+n)
        bad &= not ok
    print("CONTROL GX-SL k15 P4 d7e68299:", "NEGATIVE CONTROL OK" if bad else "CONTROL PASSED (BAD)", flush=True)
    c_ok &= bad
    # (b) N5 published P4 e95045d7 (k14 gear project plate 1 bytes, plates4 layout)
    cdir = R/"n6/k16/ctl-n5"
    if not cdir.exists():
        cdir.mkdir(parents=True)
        (cdir/"sliced.3mf").symlink_to(R/"n5/kit/k14/MERIDIAN380-N5-gear-P2S/reopened.3mf")
        (cdir/"layout.json").write_text((R/"n5/gear/plates4/bogies/layout.json").read_text())
    l4 = json.loads((cdir/"layout.json").read_text())
    i5 = {k: dict(offset=v["offset"], hand=("WR" if k[0] == "W" else "BR"), left=k[1] == "L", stop=0.) for k, v in l4.items() if k != "N-wheels"}
    M5 = run_set(cdir, i5, lg, ["WR-bogie", "BR-bogie"])
    bad = True
    for n, m in M5.items():
        ok, _ = judge(m, i5[n], "CONTROL N5-193ca60 "+n)
        bad &= not ok
    print("CONTROL GX-SL N5 published P4 e95045d7:", "NEGATIVE CONTROL OK" if bad else "CONTROL PASSED (BAD)", flush=True)
    c_ok &= bad
    # (c) one WR lip deleted in the stock (the aft-side lip: leg-frame x > reg centre, above the bar)
    cx = M["WR-bogie"]["cx_reg"]
    kill = lambda name: (lambda s: s.difference(sh.box(cx, .45, cx+.75, 1.3)))
    Ml = run_set(sl/"bogies", info, lg, ["WR-bogie"], inject=kill)
    ok, _ = judge(Ml["WR-bogie"], info["WR-bogie"], "CONTROL WR lip deleted")
    print("CONTROL GX-SL one WR lip deleted (stock):", "NEGATIVE CONTROL OK" if not ok else "CONTROL PASSED (BAD)", flush=True)
    c_ok &= not ok
    # (d) challenger's 51 %-positive patch specimen fed to the station gate
    spec = dict(M["WR-bogie"]); stn = []
    vals = [-.01]*49+[.001]*50+[.03]
    base = M["WR-bogie"]["stations"]
    for i, v in enumerate(vals):
        q = dict(base[i % len(base)]); q["cx"] = (v, v); stn.append(q)
    spec["stations"] = stn
    ok, _ = judge(spec, info["WR-bogie"], "CONTROL 51%-positive patch specimen")
    print("CONTROL GX-SL challenger 51 %%-positive patch (49 at -0.01, 50 at +0.001, 1 at 0.03): %d/%d stations >= 0 ->" % (
        sum(v >= 0 for v in vals), len(vals)), "NEGATIVE CONTROL OK" if not ok else "CONTROL PASSED (BAD)", flush=True)
    c_ok &= not ok
    print("GATE GX-SL", "PASS" if allok and Lall else "FAIL", "|", "NEGATIVE CONTROL OK" if c_ok else "NEGATIVE CONTROL FAILED", flush=True)
    if len(a) > 1:
        Path(a[1]).write_text(json.dumps(dict(res=res, ok=allok, okL=Lall, controls_ok=c_ok, legs=lg), indent=1, default=float))
    sys.exit(0 if allok and Lall and c_ok else 1)


if __name__ == "__main__":
    main()
