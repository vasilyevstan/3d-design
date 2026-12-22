"""N6 option 2 G7-T: table stance with the LEVEL bogie set on the new P4, shipped legs (P5 bytes), P1/P2 unchanged.
    n6_g7t.py OUT P4_SLICED_3MF
Shoulder seats (dL: P1/P2/P5 deposits, unchanged bytes) come from the k14 measurement (n5/fin/c03k14); the four bar/notch
joints and the nose axle joint (dS) are re-measured on the new P4 bytes with the n5_c03 ray method. Then the n5_g7l gate
(seat rule 0.015 mm2, both CGs) and its controls, plus the A3 control: one bogie (WR) carrying the STAND set (18.0 deg)
on the table must FAIL."""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import n5_c03 as C
import n5_g7l as L
import n5_gear as G

R = Path(__import__("os").environ.get("A380_WORK", Path(__file__).resolve().parents[2]/"work"))
N5 = R/"n5"
P5 = N5/"gear/plates6/legs/sliced.3mf"
GK = json.loads((N5/"gear/g9s/gearkit.json").read_text())


def joints(P4, inject=None):
    leg_lay = json.loads((P5.parent/"layout.json").read_text())
    bog_lay = json.loads((P4.parent/"layout.json").read_text())
    LE, BO = C.layers(P5), C.layers(P4)
    res = {}
    for h in ("WR", "WL", "BR", "BL"):
        sg = -1 if h[1] == "L" else 1
        info = GK["info"][h[0]+"R"]
        cx, cy, cz = info["xp"], sg*info["Y"], 4.2
        LR = np.array([[1, 0, 0], [0, 0, sg], [0, -sg, 0.]]); lt = np.array(leg_lay[h+"-leg"]["offset"]); bt = np.array(bog_lay[h+"-bogie"]["offset"])
        zr = np.arange(cz-.9, cz-.4, .002)
        g = np.array(np.meshgrid(cx+np.array([-.3, 0, .3]), cy+np.array([-.55, 0, .55]), zr, indexing="ij"))
        fl, bar = C.stock(BO, np.eye(3), bt, g), C.stock(LE, LR, lt, g)
        if inject == "WR floor +0.03" and h == "WR":
            # obstruction 0.03 on the WR notch floor, injected into the P4 stock before extraction
            for i in range(3):
                for j in range(3):
                    if fl[i, j].any():
                        fl[i, j] |= zr <= zr[fl[i, j]].max()+.03
        ds = [zr[bar[i, j]].min()-zr[fl[i, j]].max() for i in range(3) for j in range(3) if fl[i, j].any() and bar[i, j].any()]
        res[h] = dict(dS=float(max(ds)), rays=len(ds))
        print("G7-T joint %s (new P4 level set) bar bottom - notch floor top over %d rays: max %.4f -> tread offset dS %.4f" % (h, len(ds), max(ds), max(ds)), flush=True)
    cx, cy, cz = 19.88, 0., 2.54
    zz = np.arange(cz-1, cz+1, .002)
    g = np.array(np.meshgrid([cx], [cy], zz, indexing="ij"))
    jb = C.stock(LE, np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0.]]), np.array(leg_lay["N-leg"]["offset"]), g).reshape(-1)
    # stance frame = gear/g7 (G7 treads): the g9s N-wheels npz is the same mesh lowered 0.14 for the scene (F-B leg), so
    # register the printed wheels by their bbox to the g7 world mesh (as the k14 P4 layout did: offset z -0.04)
    w7 = np.load(N5/"gear/g7/parts/N-wheels.npz")["v"].astype(float).min(0)
    bn = np.array(bog_lay["N-wheels"]["bbox"][0])-w7
    print("G7-T N-wheels print->g7 offset", bn.round(4).tolist(), "(layout offset %s)" % np.round(bog_lay["N-wheels"]["offset"], 4).tolist(), flush=True)
    ax = C.stock(BO, np.eye(3), bn, g).reshape(-1)
    res["N"] = dict(dS=float(zz[jb & (zz >= cz)].min()-zz[ax].max()))
    print("G7-T joint N journal roof - axle flat top -> tread offset dS %.4f" % res["N"]["dS"], flush=True)
    return res


def main(out, P4):
    out.mkdir(parents=True, exist_ok=True)
    m = json.loads((N5/"fin/c03k14/c03-measure.json").read_text())
    m13 = json.loads((N5/"c03b/c03-measure.json").read_text())
    k14j = {h: round(v["dS"], 4) for h, v in m["joints"].items()}
    m["joints"] = joints(P4)
    print("G7-T dS new P4 %s vs k14 %s" % ({h: round(v["dS"], 4) for h, v in m["joints"].items()}, k14j), flush=True)
    (out/"g7t-measure.json").write_text(json.dumps(m, indent=1))
    g7 = json.loads((N5/"gear/g7/gearkit.json").read_text())["G7"]
    off = L.offsets(m)
    print("G7-T seat rule >= %.4f mm3 per 0.02 (0.015 mm2); offsets (dL+dS):" % L.RULE, {k: round(v, 4) for k, v in off.items()})
    rs, ok = L.run(g7, off, "gate")
    for r in rs:
        print("GATE G7-T", L.fmt(r), "->", "PASS" if r["ok"] else "FAIL", flush=True)
    c_ok = True
    oe = L.offsets(m, (.0256, .101)); ce, okc = L.run(g7, oe, "early"); ch = abs(oe["BR"]-off["BR"]) > 1e-6
    print("CONTROL G7-T early stop 0.0256 mm2 at BR 0.101 early: BR offset %.4f -> %.4f, %s -> %s" % (off["BR"], oe["BR"], "; ".join(L.fmt(r) for r in ce), "NEGATIVE CONTROL OK" if ch and not okc else "CONTROL PASSED (BAD)"))
    c_ok &= ch and not okc
    oi = L.offsets(m, (.0121, .101)); ci, oki = L.run(g7, oi, "early011")
    chi = abs(oi["BR"]-off["BR"]) > 1e-6
    print("CONTROL G7-T injected 0.11 x 0.11 early stop at BR 0.101 early: BR offset %.4f -> %.4f, %s -> %s" % (off["BR"], oi["BR"], "; ".join(L.fmt(r) for r in ci), "NEGATIVE CONTROL OK" if chi and not oki else "CONTROL MISSED (disclosed)"))
    og = L.offsets(m, (.010, .101)); reg = og["BR"] < off["BR"]-.04
    print("CONTROL G7-T grazing 0.010 mm2 at BR 0.101 early: BR offset %.4f -> %.4f -> %s" % (off["BR"], og["BR"], "NEGATIVE CONTROL OK (not registered)" if not reg else "CONTROL REGISTERED (BAD)"))
    c_ok &= not reg
    cs, okc = L.run(g7, L.offsets(m, nose=.15), "short")
    print("CONTROL G7-T nose leg 0.15 short:", "; ".join(L.fmt(r) for r in cs), "->", "NEGATIVE CONTROL OK" if not okc else "CONTROL PASSED (BAD)")
    c_ok &= not okc
    o13 = L.offsets(m13); ck, okc = L.run(g7, o13, "k13")
    print("CONTROL G7-T k13 legs:", "; ".join(L.fmt(r) for r in ck), "->", "NEGATIVE CONTROL OK" if not okc else "CONTROL PASSED (BAD)")
    c_ok &= not okc
    # A3 control: the stand set (18.0) fitted to WR on the table (bogie at its stop): treads rotated about the bar centre
    gs = json.loads(json.dumps(g7)); xp = GK["info"]["WR"]["xp"]; phi = np.deg2rad(18.0)
    for k in [k for k in gs["tread"] if k.startswith("WR")]:
        dx = G.SPEC["WR"]["axles"][int(k[2])-1]-xp
        gs["tread"][k] += dx*np.sin(phi)+G.AXZ*np.cos(phi)-G.AXZ
    cl, okc = L.run(gs, off, "locked")
    print("CONTROL G7-T WR stand set (18.0, at its stop) on the table:", "; ".join(L.fmt(r) for r in cl), "->", "NEGATIVE CONTROL OK" if not okc else "CONTROL PASSED (BAD)")
    c_ok &= not okc
    # k16: 22 deposited treads (first-layer tyre footprints on the bed), nose share >= 5 % at both CGs, short-seat stock control
    import n5_screen as S
    lay = json.loads((P4.parent/"layout.json").read_text())
    L0 = S.footprints(S.layers_of(P4.parent)[:1], lay, False)[0]["per"]
    want = {"WR-bogie": 4, "WL-bogie": 4, "BR-bogie": 6, "BL-bogie": 6, "N-wheels": 2}
    got = {k: len([g for g in __import__("shapely").get_parts(L0.get(k)) if g.area > .3]) if L0.get(k) is not None else 0 for k in want}
    nt = sum(min(got[k], want[k]) for k in want)
    print("G7-T deposited treads on the bed (first layer, tread z = bed for each): %s -> %d / 22" % (got, nt), flush=True)
    ok22 = got == want
    shares = [r["nose_share"] for r in rs]
    ok5 = all(x >= .05 for x in shares)
    print("G7-T nose share %s (>= 0.05 at both CGs) -> %s" % ([round(x, 4) for x in shares], "PASS" if ok5 else "FAIL"), flush=True)
    ok = ok and ok22 and ok5
    m2 = json.loads(json.dumps(m)); m2["joints"] = joints(P4, "WR floor +0.03")
    os_ = L.offsets(m2); cs2, _ = L.run(g7, os_, "short-seat")
    bad = not all(r["ok"] and r["nose_share"] >= .05 for r in cs2)
    print("CONTROL G7-T short seat: 0.03 obstruction on the WR notch floor in the P4 stock: WR offset %.4f -> %.4f, %s -> %s" % (
        off["WR"], os_["WR"], "; ".join(L.fmt(r) for r in cs2), "NEGATIVE CONTROL OK" if bad else "CONTROL PASSED (BAD)"), flush=True)
    c_ok &= bad
    print("GATE G7-T", "PASS" if ok else "FAIL", "|", "NEGATIVE CONTROL OK" if c_ok else "NEGATIVE CONTROL FAILED", flush=True)
    (out/"g7t.json").write_text(json.dumps(dict(offsets=off, gate=rs, ok=ok, controls_ok=c_ok), indent=1, default=float))
    sys.exit(0 if ok and c_ok else 1)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
