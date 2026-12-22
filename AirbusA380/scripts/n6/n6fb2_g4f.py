"""N6 k16 fallback 2 (lead final section 6.2): N5 glue notch 1.50 / lug 1.40 on both sets, glued once. G4F on the deposited
P4 (leg frame, all 8 bogies, stations y every 0.05 over the lug, z every 0.02 over the seated bar):
  clearance = min deposited notch width - deposited bar (P5) in 0.00..0.25; floor tilt (bar resting on the two highest
  floor points, one each side of the centre) <= 0.5 deg; seat dS = bar bottom rest height vs CAD floor.
Controls (must FAIL): bar +0.15, notch filled, notch +0.40 (as N5 G4F), and a 0.03 x 0.30 bump on the WR-T floor (tilt).
    n6fb2_g4f.py FB2_OUT [OUT_JSON]   exit 1 on a failed gate or a passing control"""
import json
import sys
from pathlib import Path

import numpy as np
import shapely as sh

import n5_screen as S
import n6opt2 as O
import n6sl_gx as X


def g4f(SX, lg, inject=None):
    bw = lg["bw_max"]+(.15 if inject == "bar +0.15" else 0.)
    ws, fl = [], []
    for ys, s in SX.items():
        if inject == "notch filled":
            s = s.union(sh.box(-.8, -.8, .8, 3.))
        f = s.intersection(sh.box(-bw/2, -1.6, bw/2, -.40))
        pts = []
        for g in sh.get_parts(f):
            c = sh.get_coordinates(g)
            pts += [tuple(p) for p in c if p[1] > -1.2]
        if not pts:
            continue
        P = np.array(pts)
        L, Rr = P[P[:, 0] < 0], P[P[:, 0] >= 0]
        if not len(L) or not len(Rr):
            continue
        a, b = L[L[:, 1].argmax()], Rr[Rr[:, 1].argmax()]
        fl.append((ys, a, b))
        top = max(a[1], b[1])
        for z in np.arange(top+.01, top+lg["bw_max"]-.005, .02):
            l, r = (0., 0.) if s.contains(sh.Point(0, z)) else X.width(s, 0., z)
            ws.append(r-l+(.40 if inject == "notch +0.40" else 0.))
    if not ws:
        return dict(clear=-9., tilt=99., ok=False)
    wmin = min(ws)
    # bar rests on the highest support each side over all stations (rigid bar)
    A = max((f[1] for f in fl), key=lambda p: p[1]); B = max((f[2] for f in fl), key=lambda p: p[1])
    tilt = float(np.degrees(np.arctan2(B[1]-A[1], B[0]-A[0])))
    rest = (A[1]+B[1])/2
    clear = wmin-bw
    ok = 0. <= clear <= .25 and abs(tilt) <= .5
    return dict(notch_min=wmin, notch_max=max(ws), bar=bw, clear=clear, tilt=tilt, floor_rest=rest, ok=bool(ok))


def main():
    a = sys.argv[1:]
    fb = Path(a[0]).resolve()
    info = json.loads((fb/"info.json").read_text()); info.pop("_cost", None)
    lg = X.legs()
    lay = json.loads((fb/"bogies/layout.json").read_text())
    LB = S.layers_of(fb/"bogies")
    FX = S.footprints(LB, lay, True)
    iso = S.isolated(S.footprints(LB, lay, False), lay)
    print("P4 isolated starts (non-support, min-material): %d %s" % (len(iso), [(e["obj"], e["z"]) for e in iso[:6]]), flush=True)
    res, ok_all = {}, len(iso) == 0
    for n, (h, tl, left, _) in O.PLATE.items():
        leg = ("W" if h[0] == "W" else "B")+("L" if left else "R")+"-leg"
        SX = X.sections(FX, n, info, info[n]["stop"])
        r = g4f(SX, lg[leg])
        sup = O.S if False else None
        res[n] = r
        ok_all &= r["ok"]
        print("G4F %s (%s, %.1f deg, glued once): deposited notch %.4f..%.4f vs bar %.4f -> clearance %.4f (0.00..0.25), floor tilt %.3f deg (<= 0.5), "
              "bar rest (floor top) %.4f vs CAD -0.70 -> %s" % (n, "stand set" if tl else "table set", info[n]["stop"], r["notch_min"], r["notch_max"], r["bar"],
                                                              r["clear"], r["tilt"], r["floor_rest"], "PASS" if r["ok"] else "FAIL"), flush=True)
    c_ok = True
    SW = X.sections(FX, "WR-bogie", info, 0.)
    for inj in ("bar +0.15", "notch filled", "notch +0.40"):
        r = g4f(SW, lg["WR-leg"], inj)
        print("CONTROL G4F %s (WR level): clearance %.3f tilt %.2f -> %s" % (inj, r["clear"], r["tilt"], "NEGATIVE CONTROL OK" if not r["ok"] else "CONTROL PASSED (BAD)"), flush=True)
        c_ok &= not r["ok"]
    ST = {k: v.union(sh.box(.25, -.80, .55, res["WR-bogie-T"]["floor_rest"]+.03)) for k, v in X.sections(FX, "WR-bogie-T", info, 18.).items()}
    r = g4f(ST, lg["WR-leg"])
    print("CONTROL G4F 0.03 x 0.30 bump on the WR-T notch floor (stock): tilt %.3f deg, clearance %.4f -> %s" % (r["tilt"], r["clear"], "NEGATIVE CONTROL OK" if not r["ok"] else "CONTROL PASSED (BAD)"), flush=True)
    c_ok &= not r["ok"]
    print("GATE G4F fallback-2 (8 bogies)", "PASS" if ok_all else "FAIL", "|", "NEGATIVE CONTROL OK" if c_ok else "NEGATIVE CONTROL FAILED", flush=True)
    if len(a) > 1:
        Path(a[1]).write_text(json.dumps(dict(res=res, iso=len(iso), ok=ok_all, controls_ok=c_ok), indent=1, default=float))
    sys.exit(0 if ok_all and c_ok else 1)


if __name__ == "__main__":
    main()
