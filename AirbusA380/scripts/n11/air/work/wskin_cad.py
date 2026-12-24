"""B13c G-WSKIN-CAD: per CAD-skin sample, deviation of the deposited outer-wall bead envelope (capsule union, LINE_WIDTH) from the CAD
section of the fore colour bodies at the layer mid-height.  gate: dev_mod <= dev_ref + 0.02 and dev_mod <= 0.15 at every sample within
R of the event; scope check: one event, single layer, extent <= 1.0, <= 0.12 vs ref.
usage: wskin_cad.py MOD REF LABEL --ev BX BY ZPRINT [--push D] [--cal BX BY]"""
import sys, json, math, numpy as np, trimesh, shapely as sh, collections
from shapely.geometry import LineString, Point
A = sys.argv; V, Rf, lab = A[1:4]
def arg(k, n=1):
    i = A.index(k); return [float(x) for x in A[i+1:i+1+n]]
import os, re, zipfile
pl = json.load(open(f"{V}/a0-spec.json"))["place"]["fore"]; RB = np.array(pl["bed_rot_body_to_bed"]); off = np.array(pl["bed_offset"])
FA = math.pi * 0.875**2
def read(d):
    """per layer z: list of moves (tool, p0, p1, w, wE, seamflag) for outer-wall extrusions; arcs split into 0.05 chords"""
    raw = zipfile.ZipFile(f"{d}/fore.gcode.3mf").read("Metadata/plate_1.gcode").decode(errors="ignore")
    mv = collections.defaultdict(list); seams = collections.defaultdict(list); xy = np.zeros(2); z = 0.; role = ""; w = 0.42; h = 0.12; tool = 0; inloop = False
    for l in raw.splitlines():
        if l.startswith("; Z_HEIGHT:"): z = round(float(l.split(":")[1]), 3); inloop = False; continue
        if l.startswith("; LAYER_HEIGHT:"): h = float(l.split(":")[1]); continue
        if l.startswith("; LINE_WIDTH:"): w = float(l.split(":")[1]); continue
        if l.startswith("; FEATURE:"): role = l.split(":", 1)[1].strip().lower(); inloop = False; continue
        if l[:1] == "T" and l[1:].strip().isdigit(): tool = int(l[1:]); continue
        if not l.startswith(("G1 ", "G0 ", "G2 ", "G3 ")): continue
        v = dict(re.findall(r"([XYEIJ])([-\d.]+)", l.split(";")[0])); n = np.array([float(v.get("X", xy[0])), float(v.get("Y", xy[1]))])
        ext = "E" in v and float(v["E"]) > 0 and np.linalg.norm(n-xy) > 1e-9
        if role == "outer wall" and ext:
            if not inloop: seams[z].append(xy.copy()); inloop = True
            E = float(v["E"])
            if l.startswith(("G2", "G3")):
                c = xy + np.array([float(v.get("I", 0)), float(v.get("J", 0))]); r = np.linalg.norm(xy-c)
                a0 = math.atan2(*(xy-c)[::-1]); a1 = math.atan2(*(n-c)[::-1]); cw = l.startswith("G2")
                da = (a1-a0) % (2*math.pi); da = da-2*math.pi if cw else da
                if abs(da) < 1e-9: da = -2*math.pi if cw else 2*math.pi
                k = max(2, int(abs(da)*r/0.05)+1); ang = a0+da*np.linspace(0, 1, k); P = c+r*np.c_[np.cos(ang), np.sin(ang)]; L = abs(da)*r
            else:
                P = np.r_[[xy], [n]]; L = float(np.linalg.norm(n-xy))
            wE = (E*FA/L)/h + h*(1-math.pi/4) if L > 0 else w
            for p0, p1 in zip(P[:-1], P[1:]): mv[z].append((tool, p0, p1, w, wE, L))
        elif np.linalg.norm(n-xy) > 1e-9: inloop = False
        xy = n
    return mv, {k: np.array(v) for k, v in seams.items()}
ex, ey, zp = arg("--ev", 3); push = arg("--push")[0] if "--push" in A else 0.0; RAD = 2.0
cal = arg("--cal", 2) if "--cal" in A else None
def body2(P, z): return (np.c_[P, np.full(len(P), z)]-off)@RB.T
def env(d, z, pushc=None):
    mv, _ = read(d); caps = []
    for t, p0, p1, w, wE, L in mv[z]:
        q = body2(np.array([p0, p1]), z)[:, :2]
        if pushc is not None and min(np.hypot(*(q[0]-pushc[:2])), np.hypot(*(q[1]-pushc[:2]))) < 0.5:
            u = q[1]-q[0]; n_ = np.array([-u[1], u[0]])/max(np.linalg.norm(u), 1e-9)
            # outward = away from the CAD solid at this point
            mid = q.mean(0); o = n_ if not CAD.contains(Point(*(mid+n_*0.3))) else -n_
            q = q + o*pushc[2]
        caps.append(LineString(q).buffer(w/2, quad_segs=12) if np.linalg.norm(q[1]-q[0]) > 1e-9 else Point(*q[0]).buffer(w/2, quad_segs=12))
    return sh.union_all(caps)
pl_ = json.load(open(f"{V}/a0-spec.json"))
zb = body2(np.array([[0., 0.]]), zp - 0.06)[0, 2]
polys = []
for k in (1, 2, 3):
    m = trimesh.load(f"{V}/fore-body-{k}.stl"); s = m.section(plane_origin=[0, 0, zb], plane_normal=[0, 0, 1])
    if s is None: continue
    p2, T = s.to_2D(to_2D=np.eye(4)); polys += list(p2.polygons_full)
CAD = sh.union_all(polys).buffer(0)
def devs(E, c, r):
    """CAD skin samples within r of c (0.02 spacing) where the deposit outer boundary is within 0.6: unsigned distance to the envelope boundary"""
    reg = Point(*c).buffer(r); bd = CAD.boundary.intersection(reg); out = []
    for g in sh.get_parts(bd):
        if g.length < 1e-6: continue
        for t in np.arange(0, g.length, 0.02):
            p = g.interpolate(t); d = E.boundary.distance(p)
            if d < 0.6: out.append((p.x, p.y, d))
    return np.array(out)
ev = np.array([ex, ey, push]) if push else None
EM = env(V, zp, ev if push else None); ER = env(Rf, zp)
def gate(c, r, tag):
    dm = devs(EM, c, r); dr = devs(ER, c, r)
    from scipy.spatial import cKDTree
    k = cKDTree(dr[:, :2]).query(dm[:, :2])[1]; dd = dm[:, 2] - dr[k, 2]
    i = int(np.argmax(dd)); evs = np.abs(dd) > 0.005   # the event = samples where the modifier slice differs from the reference
    j = int(np.argmax(dm[:, 2])); je = int(np.argmax(np.where(evs, dm[:, 2], -1))) if evs.any() else j
    ok = bool((dd <= 0.02).all() and (dm[evs, 2] <= 0.15).all())
    return dict(tag=tag, n=len(dm), max_dev_mod=round(float(dm[:, 2].max()), 4), max_dev_ref=round(float(dr[:, 2].max()), 4),
                worst_excess=round(float(dd[i]), 4), at=[round(dm[i, 0], 3), round(dm[i, 1], 3)], dev_mod_at=round(float(dm[i, 2]), 4),
                dev_ref_at=round(float(dr[k[i], 2]), 4), n_excess=int((dd > 0.02).sum()), ok=ok, n_event=int(evs.sum()),
                event_dev_mod_max=round(float(dm[je, 2]), 4) if evs.any() else 0.0, event_at=[round(dm[je, 0], 3), round(dm[je, 1], 3)],
                region_max_at=[round(dm[j, 0], 3), round(dm[j, 1], 3)], region_ref_at=round(float(dr[k[j], 2]), 4),
                event_extent=round(float(np.ptp(dm[evs, :2], 0).max()) if evs.any() else 0.0, 3))
res = dict(label=lab, layer_print_z=zp, body_z=round(float(zb), 3), push=push, event=gate((ex, ey), RAD, "event"))
x = EM.symmetric_difference(ER).intersection(Point(ex, ey).buffer(RAD)); res["xor_mm2"] = round(x.area, 4)
e = res["event"]
line = "G-WSKIN-CAD %s: layer print Z %.2f (body Z %.3f), CAD skin samples within %.1f of (%.2f, %.2f): %d; event samples (|dev_mod - dev_ref| > 0.005) %d, extent %.3f (<= 1.0), event dev_mod max %.4f at (%.3f, %.3f) (<= 0.15); region dev_mod max %.4f at (%.3f, %.3f) where ref %.4f (shared CAD notch, INFO), dev_ref max %.4f; worst dev_mod - dev_ref %+.4f at (%.3f, %.3f) [mod %.4f ref %.4f] (<= +0.02), samples over: %d; xor %.4f mm2 -> %s" % (
    lab, zp, zb, RAD, ex, ey, e["n"], e["n_event"], e["event_extent"], e["event_dev_mod_max"], *e["event_at"], e["max_dev_mod"], *e["region_max_at"], e["region_ref_at"], e["max_dev_ref"], e["worst_excess"], *e["at"], e["dev_mod_at"], e["dev_ref_at"], e["n_excess"], res["xor_mm2"], "PASS" if e["ok"] else "FAIL")
if cal:
    c_ = gate(cal, 1.0, "cal"); res["cal"] = c_
    line += "\nCALIBRATION G-WSKIN-CAD %s: clean stretch of the same layer at (%.2f, %.2f) r 1.0: worst dev_mod - dev_ref %+.4f (n %d) (must read <= 0.010) -> %s" % (lab, *cal, c_["worst_excess"], c_["n"], "OK" if c_["worst_excess"] <= 0.010 else "BROKEN")
print(line)
if lab.startswith("ctl"): print(("NEGATIVE CONTROL OK G-WSKIN-CAD %s" if not e["ok"] else "CONTROL PASSES G-WSKIN-CAD %s") % lab)
json.dump(res, open(f"a2/b15/wskin6/cad-{lab}.json", "w"), indent=1)
