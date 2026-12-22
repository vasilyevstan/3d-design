"""N5 conductor check of the 6 disclosed topology-crossing faces of body fb13 in the sliced P1 G-code.
For every layer within +-0.3 mm (print Z) of each site and the XY window r = WIN around it:
  - every model wall run (Outer wall / Inner wall extrusion run, i.e. consecutive E>0 moves without travel) that
    enters the window is closed (|start-end| <= CLOSE) - no open walls, no gaps;
  - no orphan loops: closed runs shorter than ORPHAN mm entirely inside the window;
  - wall run count and wall length inside the window within +-10 % of the mean of the reference layers just
    outside (0.3-0.6 mm below and above).
Negative control: a 0.3 mm gap cut into the outer wall crossing the site on its middle layer must FAIL.
usage: n5_sitecheck.py SLICED_DIR BODY_DIR"""
import sys, re, json, zipfile
from pathlib import Path
import numpy as np
WALLS = ("Outer wall", "Inner wall", "Overhang wall", "Floating vertical shell")
# CLOSE 0.10: Bambu ends every closed loop 0.06 mm short of its start (seam gap, seen on all reference layers)
K = 1.45460; WIN = 1.5; CLOSE = 0.10; ORPHAN = 1.0; TOL = .10
SITES = {"white X87.55 Y9.6 Z7.45 old (slot 1)": (87.54, 9.65, 7.49), "alloy X56.14 Y-8.47 Z10.69 old (slot 3)": (56.14, -8.466, 10.69)}
D, BODY = Path(sys.argv[1]), Path(sys.argv[2])
Rz = np.array([[np.cos(np.pi/4), -np.sin(np.pi/4), 0], [np.sin(np.pi/4), np.cos(np.pi/4), 0], [0, 0, 1.]])


def parse(raw):
    """runs: list of (z, feature, Nx2 points) of consecutive extrusion moves (lines only, arcs sampled)."""
    runs, z, x, y, feat, cur = [], None, None, None, "", None
    for line in raw.decode(errors="replace").splitlines():
        if line.startswith("; FEATURE:"):
            new = line.split(":", 1)[1].strip(); new = "wall" if new in WALLS else new
            if new != feat or new != "wall": cur = None     # a loop continues across Outer/Overhang/Floating wall changes
            feat = new; continue
        code = line.split(";", 1)[0].strip()
        if not code or code[:3] not in ("G0 ", "G1 ", "G2 ", "G3 "):
            continue
        d = dict((t[0], float(t[1:])) for t in code.split()[1:] if t[0] in "XYZEIJ" and re.fullmatch(r"-?[\d.]+", t[1:]))
        if "Z" in d and d["Z"] != z:
            z = d["Z"]; cur = None
        nx, ny = d.get("X", x), d.get("Y", y)
        if d.get("E", 0.) > 0 and x is not None and (nx, ny) != (x, y):
            if code[:2] in ("G2", "G3") and "I" in d:
                cx, cy = x+d["I"], y+d["J"]; r = np.hypot(d["I"], d["J"])
                a0, a1 = np.arctan2(y-cy, x-cx), np.arctan2(ny-cy, nx-cx)
                sw = (a1-a0) % (2*np.pi) if code[:2] == "G3" else -((a0-a1) % (2*np.pi))
                pts = [(cx+r*np.cos(a0+sw*t), cy+r*np.sin(a0+sw*t)) for t in np.linspace(0, 1, 9)[1:]]
            else:
                pts = [(nx, ny)]
            if cur is None:
                cur = [z, feat, [(x, y)]]; runs.append(cur)
            cur[2] += pts
        elif d.get("E", 0.) <= 0 and (nx, ny) != (x, y):
            cur = None
        x, y = nx, ny
    return [(z, f, np.array(p)) for z, f, p in runs]


def mapping(raw_runs, stls):
    lo = np.full(2, np.inf); hi = -lo
    for p in stls:
        b = np.frombuffer(Path(p).read_bytes()[84:], np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))["v"].reshape(-1, 3)
        lo = np.minimum(lo, b[:, :2].min(0)); hi = np.maximum(hi, b[:, :2].max(0)); zlo = b[:, 2].min() if p.name == "Fuselage-1.stl" else None
    zmin = min(np.frombuffer(Path(p).read_bytes()[84:], np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))["v"][..., 2].min() for p in stls)
    pts = np.vstack([p for z, f, p in raw_runs if f == "wall"])
    glo, ghi = pts.min(0), pts.max(0)
    return ((glo+ghi)/2-(lo+hi)/2), float(zmin), dict(stl_xy=[lo.tolist(), hi.tolist()], gcode_outer_xy=[glo.tolist(), ghi.tolist()])


def seglen_in(p, c, r):
    a, b = p[:-1], p[1:]; t = np.linspace(0, 1, 6)[:, None, None]
    s = a[None]+(b-a)[None]*t; inside = (np.linalg.norm(s-c, axis=2) <= r).mean(0)
    return float((np.linalg.norm(b-a, axis=1)*inside).sum())


def check(runs, site_xy, site_z):
    walls = [(z, f, p) for z, f, p in runs if f == "wall"]
    zs = sorted({z for z, f, p in walls})
    def layer(z):
        rs = [(f, p) for zz, f, p in walls if zz == z and np.linalg.norm(p-site_xy, axis=1).min() <= WIN]
        n = len(rs); L = sum(seglen_in(p, site_xy, WIN) for f, p in rs)
        openr = [round(float(np.linalg.norm(p[0]-p[-1])), 3) for f, p in rs if np.linalg.norm(p[0]-p[-1]) > CLOSE]
        orph = [f for f, p in rs if np.linalg.norm(p-site_xy, axis=1).max() <= WIN and np.linalg.norm(np.diff(p, axis=0), axis=1).sum() < ORPHAN]
        return dict(z=z, runs=n, len_mm=round(L, 3), open=openr, orphans=len(orph))
    site = [layer(z) for z in zs if abs(z-site_z) <= .3+1e-6]
    ref = [layer(z) for z in zs if .3+1e-6 < abs(z-site_z) <= .6+1e-6]
    rn = np.mean([r["runs"] for r in ref]); rl = np.mean([r["len_mm"] for r in ref])
    fails = []
    for r in site:
        if r["open"]: fails.append(("open wall run", r["z"], r["open"]))
        if r["orphans"]: fails.append(("orphan loop", r["z"], r["orphans"]))
        if abs(r["runs"]-rn) > TOL*rn: fails.append(("run count", r["z"], r["runs"], rn))
        if abs(r["len_mm"]-rl) > TOL*rl: fails.append(("wall length", r["z"], r["len_mm"], rl))
    if not site or not ref: fails.append(("no layers", len(site), len(ref)))
    return dict(site_layers=site, ref_layers=ref, ref_runs=rn, ref_len=rl, fails=fails)


def main():
    with zipfile.ZipFile(D/"sliced.3mf") as z:
        raw = z.read("Metadata/plate_1.gcode")
    runs = parse(raw)
    move, zmin, info = mapping(runs, sorted(D.glob("Fuselage-?.stl")))
    out = dict(mapping=info, move_xy=move.tolist(), zmin=zmin, sites={}); ok = True
    for nm, p in SITES.items():
        q = Rz@(np.array(p)*K); xy = q[:2]+move; zc = q[2]-zmin
        r = check(runs, xy, zc); r["bed_xyz"] = [*xy.tolist(), zc]; out["sites"][nm] = r
        print("SITE", nm, "bed", np.round([*xy, zc], 3).tolist(), "layers", len(r["site_layers"]), "ref runs %.1f len %.2f" % (r["ref_runs"], r["ref_len"]))
        for L in r["site_layers"]: print("   z %.2f runs %d len %.2f open %s orphans %d" % (L["z"], L["runs"], L["len_mm"], L["open"], L["orphans"]))
        print("  ", "PASS" if not r["fails"] else "FAIL %s" % r["fails"]); ok &= not r["fails"]
    # negative control: cut a 0.3 mm gap in the outer wall run through the white site on its middle layer
    nm, p = next(iter(SITES.items())); q = Rz@(np.array(p)*K); xy = q[:2]+move; zc = q[2]-zmin
    zs = sorted({z for z, f, pp in runs if f == "wall" and abs(z-zc) <= .3})
    zmid = zs[len(zs)//2]; neg = []; cut = False
    for z, f, pp in runs:
        if not cut and z == zmid and f == "wall" and np.linalg.norm(pp-xy, axis=1).min() <= WIN:
            dense = np.vstack([np.linspace(a, b, max(2, int(np.ceil(np.linalg.norm(b-a)/.01)))) for a, b in zip(pp[:-1], pp[1:])])
            k = int(np.argmin(np.linalg.norm(dense-xy, axis=1))); s = np.cumsum(np.r_[0, np.linalg.norm(np.diff(dense, axis=0), axis=1)])
            gap = (s > s[k]) & (s < s[k]+.3)
            neg += [(z, f, dense[:k+1]), (z, f, dense[~gap & (s >= s[k])][1:])] if k+1 < len(dense) else [(z, f, pp)]
            neg = neg[:-2]+[(z, f, np.vstack([dense[(s > s[k]+.3)], dense[:k+1]]))]  # loop re-joined except the 0.3 gap
            cut = True; continue
        neg.append((z, f, pp))
    rn = check(neg, xy, zc); out["negative_control"] = dict(layer=zmid, fails=rn["fails"], cut=cut)
    good = cut and any(f[0] == "open wall run" and f[2][0] >= .25 for f in rn["fails"] if f[0] == "open wall run")
    print("NEGATIVE CONTROL", "OK" if good else "FAILED", "(0.3 mm gap at z %.2f ->" % zmid, [f[:3] for f in rn["fails"]][:3], ")")
    (D/"sitecheck.json").write_text(json.dumps(out, indent=1, default=float))
    print("SITE CHECK", "PASS" if ok and good else "FAIL")
    sys.exit(0 if ok and good else 1)


if __name__ == "__main__":
    main()
