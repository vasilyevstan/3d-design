"""N6 lead final section 2/3: snap-lug ("SL") bogie sets on the frozen N5 key bar (P5 bytes 5095ee85). P4 only.
Bogie frame: bar centre origin, x aft, y outboard, z up. The lug profile is drawn in the LEG frame (notch vertical) and
rotated by -tilt into the bogie frame (T sets), as in n6opt2.
  notch body z FLOOR..LIP0: width NOTCH (clearance); lips: three 0.12 layers LIP0..LIPTOP, outer layers MOUTH + K/2,
  middle layer MOUTH; above the lip top open. Arms: lug outer box +-(NOTCH/2 + 0.50) up to LIPTOP, 0.12 chamfer.
  Lug y: uniform LUG_T. T sets: beam, axles, tyres (and the deepened beam box) 0.20 lower in the bogie frame.
usage: python n6sl_geo.py OUT [NOTCH_L NOTCH_T MOUTH_L MOUTH_T]   (builds parts, slices P4 into OUT/bogies)"""
import json
import os
import sys
from pathlib import Path

import numpy as np
import shapely as sh
import shapely.affinity as sa

import n5_gear as G
import n6opt2 as O
from c2_geometry import save_mesh, write
from c3_detail import box, union

FLOOR, LIP0, LIP1, LIP2, LIPTOP = -.72, .71, .80, .92, 1.05
ARM, CHAMF, LUG_T, DROP = .50, .12, 1.48, float(os.environ.get("N6_DROP", ".20"))
KD = .065                                  # design K (band centre of [0.04, 0.09])
FB2 = os.environ.get("N6_FB2") == "1"       # ruled fallback 2: N5 glue notch 1.50 / lug 1.40 (both sets, glued once)
if FB2:
    LUG_T = G.LUG_T


def lug2d(notch, mouth):
    a = notch/2+ARM
    outer = sh.Polygon([(-a, -3), (a, -3), (a, LIPTOP-CHAMF), (a-CHAMF, LIPTOP), (-a+CHAMF, LIPTOP), (-a, LIPTOP-CHAMF)])
    mo = mouth+KD/2
    cut = sh.union_all([sh.box(-notch/2, FLOOR, notch/2, LIP0), sh.box(-mo/2, LIP0-1e-4, mo/2, LIP1),
                        sh.box(-mouth/2, LIP1-1e-4, mouth/2, LIP2), sh.box(-mo/2, LIP2-1e-4, mo/2, LIPTOP+.01),
                        sh.box(-mo/2, LIPTOP, mo/2, 3)])
    return outer.difference(cut)


def bogie(h, notch, mouth, tilt=0.):
    Sp = G.SPEC[h]
    xp = O.GK["info"][h]["xp"]
    xs = np.array(Sp["axles"])-xp
    dz = DROP if tilt else 0.
    parts = []
    for xa, off in zip(xs, Sp["off"]):
        for s in (1, -1):
            parts.append(G.tyre(xa, s*off, G.AXZ-dz, s))
        parts.append(G.cyl_y(xa, G.AXZ-dz, Sp["axle_d"]/2, -max(Sp["off"]), max(Sp["off"])))
    aft = max(Sp["L"]+.65, xs.max()+.55) if tilt == 0 else xs.max()+.55
    parts.append(box((xs.min()-.55, -.50, G.BEAM_Z[0]-dz), (aft, .50, G.BEAM_Z[1]-dz)))
    prof = G.lug_profile_fixed(dict(G.FIXED, notch=notch)) if FB2 else lug2d(notch, mouth)
    lug = sa.rotate(prof, -tilt, origin=(0, 0)).intersection(sh.box(-5, G.BEAM_Z[1]-dz-.4, 5, 5))
    if FB2 and tilt:
        # k15/n6opt2 cuff relief: above leg-frame z 1.15 the lug narrows to 1.10 (BR cuff underside corner y 0.78, z 1.30)
        zr = 1.15
        if h == "BR" and os.environ.get("N6_A4") == "1":
            zr = .70                       # A4: BR/BL-T lug 1.10 from the bar top (+0.70) up, tilted with the set
        mid = sa.rotate(sh.box(-5, -5, 5, zr), -tilt, origin=(0, 0))
        parts.append(G.prism_xz(lug, -.55, .55))
        parts.append(G.prism_xz(lug.intersection(mid), -LUG_T/2, LUG_T/2))
    else:
        parts.append(G.prism_xz(lug, -LUG_T/2, LUG_T/2))
    m = union(parts)
    if tilt:
        L = Sp["L"]
        m = m+box((L-1.2, -.50, -2.60-dz), (min(aft, L+1.6), .50, G.BEAM_Z[0]-dz+.01))
        ko = O.leg_keepout(h, .20).transform(np.c_[G.rot_y(-tilt), np.zeros(3)])
        m = m-ko
    return m


def arm_L(notch, tilt):
    """CAD free length of each arm: lip top - beam top at the arm's outer face (leg frame), and lip top - notch floor."""
    t = np.deg2rad(tilt); dz = DROP if tilt else 0.
    bt = G.BEAM_Z[1]-dz
    res = {}
    for side, xl in (("fwd", -(notch/2+ARM)), ("aft", notch/2+ARM)):
        # beam top line in the bogie frame z = bt; in the leg frame (rotate +t): x = xb c - bt s, z = xb s + bt c
        xb = (xl+bt*np.sin(t))/np.cos(t)
        res[side] = LIPTOP-(xb*np.sin(t)+bt*np.cos(t))
    res["floor"] = LIPTOP-FLOOR
    return res


def build(out, nl, nt, ml, mt):
    P, info = {}, {}
    (out/"parts").mkdir(parents=True)
    for name, (h, tl, left, c) in O.PLATE.items():
        tilt = O.STOP[h] if tl else 0.
        n, mo = (nt, mt) if tl else (nl, ml)
        m = bogie(h, n, mo, tilt)
        assert len(m.decompose()) == 1, (name, len(m.decompose()))
        pw = O.world(m, h, 0., left)
        P[name] = pw
        save_mesh(out/"parts"/(name+".npz"), pw)
        save_mesh(out/"parts"/(name+"-posed.npz"), O.world(m, h, tilt, left))
        info[name] = dict(hand=h, tilted=tl, left=left, centre=c, stop=tilt, notch=n, mouth=mo, lug_t=LUG_T, drop=DROP if tl else 0.,
                          arm_L=arm_L(n, tilt), vol=float(G.mass_props(m)[0]))
    P["N-wheels"] = O.load(O.G9/"parts/N-wheels.npz")
    info["N-wheels"] = dict(centre=(200, 115))
    return P, info


def main():
    a = sys.argv[1:]
    out = Path(a[0]).resolve()
    nl, nt, ml, mt = (float(x) for x in a[1:5])
    out.mkdir(parents=True)
    O.OUT = out
    P, info = build(out, nl, nt, ml, mt)
    for n, i in info.items():
        if "arm_L" in i:
            print("SL CAD %s: notch %.4f mouth %.4f (outer layers %.4f) lug %.2f drop %.2f arm L fwd %.3f aft %.3f (lip top - floor %.3f)" % (
                n, i["notch"], i["mouth"], i["mouth"]+KD/2, LUG_T, i["drop"], i["arm_L"]["fwd"], i["arm_L"]["aft"], i["arm_L"]["floor"]), flush=True)
    dst, cost = O.slice_p4(out, P, info)
    write(out/"info.json", dict(info, _cost=cost))
    ok = cost["seconds"] <= 3600 and cost["grams"] <= 5 and cost["transitions"] == 0
    print("GATE G13 P4 (SL, 8 bogies + nose wheels): %s %.2f g %d colour changes (caps 1 h / 5 g / 0) -> %s" % (
        cost["time"], cost["grams"], cost["transitions"], "PASS" if ok else "FAIL"), flush=True)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
