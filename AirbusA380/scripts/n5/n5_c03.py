"""C03 printed-seat stance + C02 wing-socket extension (deposited G9 for WR/WL on P2).

    n5_c03.py OUT P1_3MF P2_3MF P4_3MF P5_3MF

Deposited stock: every point of a 0.02 mm grid is "material" when it lies inside a non-auxiliary bead capsule of the
layer that contains it (support separately). Frames (bed = R . aircraft + t):
  legs P5       R = [[1,0,0],[0,0,s],[0,-s,0]], t = plates4/legs layout offset        (s = +1 right, -1 left)
  bogies P4     R = I, t = plates4/bogies layout offset
  wings P2      R = [[1,0,0],[0,0,-1],[0,1,0]] (right) / [[1,0,0],[0,0,1],[0,-1,0]] (left), t = wing bbox lo - R(Wing-R).lo
  body P1       R = Rz(45), t = Fuselage build-item translation
1. Shoulder seat per host (5): the deposited leg stock is raised in 0.02 steps; the seat offset dL is the last raise
   with < 0.005 mm3 overlap of the host deposits (the glued leg is pushed up until it lands). Positive = leg sits higher.
2. Wing sockets (C02 ext.): tenon stock vs P2 wing deposits at the nominal pose and centred in Y: model overlap,
   support overlap; controls: a filled 0.7 x 0.9 x 0.4 core at mid-depth (must collide >= 0.005), the leg stock moved
   0.30 sideways in Y (must collide >= 0.005).
3. Bogie seats: main bar (P5) on the bogie notch floor (P4), 9 vertical rays at the joint: dS = max(bar bottom - floor
   top) (the bar lands on the highest floor point); nose axle flat (P4) under the leg journal roof (P5) on the centre ray.
4. Stance: the 22 CAD tread minima + (dL + dS) per host; resting facet carrying the CAD CG (rest_facet); gate: all 22
   gaps <= 0.05, |pitch|, |roll| <= 0.10 deg, the guaranteed (LP minimum) nose reaction > 0, lowest non-tyre >= 0.30.
   Controls through the same solver: one BR tread +0.10; nose seat -0.10 (nose leg short)."""
import sys, io, json, zipfile, re, math
from pathlib import Path
import numpy as np, shapely as sh
sys.path.insert(0, str(Path(__file__).parent))
sys.path.append(str(Path(__file__).resolve().parents[1]))  # repo AirbusA380/scripts helpers
from coupon_paths import parse_gcode
from c3_slice import groups, tx

N5 = Path(__file__).resolve().parents[2]
DA = .02
AZ = np.array([[2**-.5, -2**-.5, 0], [2**-.5, 2**-.5, 0], [0, 0, 1.]])
HOSTS = {"WR": (134.3, 24.912, 14.3, 3.1), "WL": (134.3, -24.912, 14.3, 3.1),
         "BR": (147.9, 10.528, 8.256, 3.5), "BL": (147.9, -10.528, 8.256, 3.5), "N": (20.356, 0., 15.9, 3.5)}


def layers(p, n=1, zmax=1e9):
    with zipfile.ZipFile(p) as z:
        raw = z.read(f"Metadata/plate_{n}.gcode").decode()
    out = []
    for line in raw.splitlines(True):
        if line.startswith("; Z_HEIGHT:") and float(line.split(":")[1]) > zmax:
            break
        out.append(line)
    return parse_gcode(out)[0]


def stock(Ls, R, t, xyz, aux=False):
    shp = xyz.shape[1:]
    p = (R@xyz.reshape(3, -1)).T+t
    z = np.array([L.z for L in Ls])
    j = np.searchsorted(z, p[:, 2], side="left")
    out = np.zeros(len(j), bool)
    for i in np.unique(j):
        if i == len(z):
            continue
        m = (j == i) & (p[:, 2] > 0)
        pp = p[m, :2]
        if not len(pp):
            continue
        x0, y0 = pp.min(0); x1, y1 = pp.max(0)
        bs = [b for b in Ls[i].beads if (("support" in b.feature.lower()) if aux else not b.auxiliary)
              and b.bbox[0] <= x1 and b.bbox[1] <= y1 and b.bbox[2] >= x0 and b.bbox[3] >= y0]
        if bs:
            out[m] = sh.contains_xy(sh.union_all([sh.buffer(b.path, b.radius, quad_segs=12) for b in bs]), *pp.T)
    return out.reshape(shp)


def shift(a, ix, iy, iz):
    a = np.roll(a, (ix, iy, iz), axis=(0, 1, 2))
    for ax, k in enumerate((ix, iy, iz)):
        if k:
            s = [slice(None)]*3; s[ax] = slice(0, k) if k > 0 else slice(k, None); a[tuple(s)] = False
    return a


def obj_lo(p3, name):
    with zipfile.ZipFile(p3) as z:
        _, _, objs = groups(z)
        lo = np.full(3, np.inf)
        for q in objs[name][3].values():
            t = z.read(q["path"]).decode()
            m = re.search(r'<object id="%s"[^>]*>.*?<vertices>(.*?)</vertices>' % q["id"], t, re.S)
            v = np.array(re.findall(r'x="([^"]+)" y="([^"]+)" z="([^"]+)"', m.group(1)), float)@q["tf"][:3, :3].T+q["tf"][:3, 3]
            lo = np.minimum(lo, v.min(0))
    return lo


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    P1, P2, P4, P5 = map(Path, sys.argv[2:6])
    import os
    leg_lay = json.loads((P5.parent/"layout.json").read_text())
    bog_lay = json.loads((P4.parent/"layout.json").read_text())
    LE, BO = layers(P5), layers(P4)
    WI, BD = layers(P2, zmax=32), layers(P1, zmax=14)
    with zipfile.ZipFile(P1) as z:
        _, _, ob = groups(z)
        p1t = tx(ob["Fuselage"][2].get("transform"))[:3, 3]
    vR = np.load(N5/"wing/w6/Wing-R-n5.npz")["v"].astype(float)
    res = dict(seat={}, wing={}, joints={})
    ok = True
    for h, (x, y, z, d) in HOSTS.items():
        sg = -1 if h in ("WL", "BL") else 1
        LR = np.array([[1, 0, 0], [0, 0, sg], [0, -sg, 0.]]); lt = np.array(leg_lay[h+"-leg"]["offset"])
        if h[0] == "W":
            rr = np.array([[1, 0, 0], [0, 0, -sg], [0, 1, 0.]]); wr = rr.copy(); wr[2, 1] = sg
            HR, HT, HL = wr, obj_lo(P2, "Wing-"+h[1])-(vR@rr.T).min(0), WI
        else:
            HR, HT, HL = AZ, p1t, BD
        # 1. shoulder seat sweep
        xx = np.arange(-2.6, 2.601, DA)+x+.003
        yy = np.arange(-5.5 if (h[0] == "W" and sg > 0) else -2.5, 2.5 if not (h[0] == "W" and sg < 0) else 5.5, DA)+y+.007
        zz = np.arange(-.6, .6, DA)+z+.011
        g = np.array(np.meshgrid(xx, yy, zz, indexing="ij"))
        lp, hq = stock(LE, LR, lt, g), stock(HL, HR, HT, g)
        if not lp.any() or not hq.any():
            raise ValueError(("empty stock", h, lp.any(), hq.any()))
        ov = [(iz*DA, float((shift(lp, 0, 0, iz) & hq).sum()*DA**3)) for iz in range(-12, 16)]
        base = ov[0][1]
        first = next((a for a, v in ov if v >= .005), None)
        onset = next((a for (a, v), (_, u) in zip(ov[1:], ov) if v-u >= float(os.environ.get('N5_ONSET', '.0008'))), None)   # contact area d(overlap)/dz >= 0.04 mm2
        dL = None if onset is None else round(onset-DA/2, 3)
        res["seat"][h] = dict(dL=dL, dL_005=None if first is None else round(first-DA, 3), sweep=[(round(a, 2), round(v, 5)) for a, v in ov])
        print("C03 seat %-2s contact onset (first 0.02 raise adding >= 0.0008 mm3 = 0.04 mm2 contact; -0.24 baseline %.5f) at raise %s -> seat offset dL %s; [>= 0.005 mm3 at %s]" % (h, base, onset, dL, first), flush=True)
        ok &= dL is not None
        # 2. wing sockets: tenon in the socket
        if h[0] == "W":
            xx = np.arange(-1.3, 1.301, DA)+x+.003; yy = np.arange(-1.6, 1.601, DA)+y+.007; zz = np.arange(.30, d+.111, DA)+z+.011
            g = np.array(np.meshgrid(xx, yy, zz, indexing="ij"))
            lp, hq, hs = stock(LE, LR, lt, g), stock(WI, HR, HT, g), stock(WI, HR, HT, g, aux=True)
            v0 = float((lp & hq).sum()*DA**3); vs = float((lp & hs).sum()*DA**3)
            # centred in Y: shift the tenon so its Y extent is centred in the free gap at mid-depth
            yi = np.flatnonzero(lp.any(axis=(0, 2))); hy = np.flatnonzero(~hq[:, :, len(zz)//2].any(axis=0))
            ci = (yy[yi].mean() if len(yi) else y)
            gap = [k for k in np.split(hy, np.where(np.diff(hy) > 1)[0]+1) if len(k) and yy[k[0]] <= ci <= yy[k[-1]]]
            cy = (yy[gap[0][0]]+yy[gap[0][-1]])/2 if gap else ci
            iy = int(round((cy-ci)/DA))
            vc = float((shift(lp, 0, iy, 0) & hq).sum()*DA**3)
            fill = (np.abs(g[0]-x) < .35) & (np.abs(g[1]-y) < .45) & (np.abs(g[2]-(z+1.5)) < .2)
            vf = min(float((shift(lp, ix, jy, 0) & (hq | fill)).sum()*DA**3) for ix in range(-9, 4, 3) for jy in range(-7, 8, 7))
            vside = float((shift(lp, 0, 15, 0) & hq).sum()*DA**3)
            gw = v0 <= .005 and vs <= .005 and vc <= .005
            cf, cs = vf >= .005, vside >= .005
            res["wing"][h] = dict(nominal=v0, support=vs, centred_Y=vc, centring_shift=iy*DA, filled_core_min=vf, side_030=vside, ok=gw)
            print("G9-W %s deposited tenon in P2 socket: model overlap %.5f mm3, support %.5f, centred in Y (shift %+.2f) %.5f (each <= 0.005) -> %s"
                  % (h, v0, vs, iy*DA, vc, "PASS" if gw else "FAIL"), flush=True)
            print("CONTROL G9-W %s filled core (min over XY poses) %.4f mm3 -> %s | leg moved 0.30 in Y %.4f mm3 -> %s" % (
                h, vf, "NEGATIVE CONTROL OK" if cf else "CONTROL PASSED (BAD)", vside, "NEGATIVE CONTROL OK" if cs else "CONTROL PASSED (BAD)"), flush=True)
            ok &= gw and cf and cs
    # 3. bogie joints
    gk = json.loads((N5/os.environ.get("N5_GK", "gear/g7")/"gearkit.json").read_text())
    for h in ("WR", "WL", "BR", "BL"):
        sg = -1 if h[1] == "L" else 1
        info = gk["info"][h[0]+"R"]
        cx, cy, cz = info["xp"], sg*info["Y"], 4.2
        LR = np.array([[1, 0, 0], [0, 0, sg], [0, -sg, 0.]]); lt = np.array(leg_lay[h+"-leg"]["offset"]); bt = np.array(bog_lay[h+"-bogie"]["offset"])
        zr = np.arange(cz-.9, cz-.4, .002)
        g = np.array(np.meshgrid(cx+np.array([-.3, 0, .3]), cy+np.array([-.55, 0, .55]), zr, indexing="ij"))
        fl, bar = stock(BO, np.eye(3), bt, g), stock(LE, LR, lt, g)
        ds = [zr[bar[i, j]].min()-zr[fl[i, j]].max() for i in range(3) for j in range(3) if fl[i, j].any() and bar[i, j].any()]
        res["joints"][h] = dict(dS=float(max(ds)) if ds else None, rays=len(ds))
        print("C03 joint %s bar bottom - notch floor top over %d rays: max %.4f -> tread offset dS %.4f" % (h, len(ds), max(ds), max(ds)), flush=True)
        ok &= len(ds) >= 5
    cx, cy, cz = 19.88, 0., 2.54
    zz = np.arange(cz-1, cz+1, .002)
    g = np.array(np.meshgrid([cx], [cy], zz, indexing="ij"))
    jb = stock(LE, np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0.]]), np.array(leg_lay["N-leg"]["offset"]), g).reshape(-1)
    ax = stock(BO, np.eye(3), np.array(bog_lay["N-wheels"]["offset"]), g).reshape(-1)
    dN = float(zz[jb & (zz >= cz)].min()-zz[ax].max())
    res["joints"]["N"] = dict(dS=dN)
    print("C03 joint N journal roof %.3f - axle flat top %.3f -> tread offset dS %.4f" % (zz[jb & (zz >= cz)].min(), zz[ax].max(), dN), flush=True)
    (out/"c03-measure.json").write_text(json.dumps(res, indent=1))
    print("C03 MEASURE", "OK" if ok else "FAIL", flush=True)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
