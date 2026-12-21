"""N4 N-G2 (print) on the deposited paths of a sliced n4 nose leg (slice-n2):
- grid: every layer present (parse_gcode raises on a dropped layer);
- link branch: deposited section >= 0.45 transverse (y) on every authored layer, continuity (deposit on every layer where
  the CAD link has a section), in-plane arm width >= 0.45 from the deposited x-z stack at y=0 (eroded profile keeps
  both arms joined root-to-apex), both roots joined to the strut in the deposited profile, no isolated starts (every
  connected deposit component overlaps the layer below by >= 0.03 mm2), open window >= 0.40 between piston and link in
  the deposited paths of L65-73 (y=0 line);
- support contact on the link footprint <= 0.003 mm2.
usage: ng2.py <leg dir> [tag]   (link CAD from N.N4_NOSE, or link030 -> r .15)"""
import io, json, sys, zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np, shapely as sh
import c3_gear_nose as N
from coupon_paths import parse_gcode

d = Path(sys.argv[1]); tag = sys.argv[2] if len(sys.argv) > 2 else d.name
cfg = dict(N.N4_NOSE)
if "link030" in tag: cfg["link_r"] = .15
dst = d/"slice-n2"; lay = json.loads((dst/"layout.json").read_text())
res = dict(tag=tag)
try:
    with zipfile.ZipFile(dst/"sliced.3mf") as z, z.open("Metadata/plate_1.gcode") as s:
        layers, _ = parse_gcode(io.TextIOWrapper(s))
    res["grid"] = "PASS"
except ValueError as e:
    print("N-G2", tag, "FAIL grid:", e, flush=True)
    res["grid"] = f"FAIL {e}"; (d/"ng2.json").write_text(json.dumps(res, indent=1)); sys.exit(0)
leg = lay["leg"]; off = np.array(leg["offset"])
assert tuple(leg["rotation"]) == (180, 0, 0)
P = lambda x, y, z: (x+off[0], off[1]-y, off[2]-z)   # leg frame -> plate
link = N.n4_feature(cfg, "link").translate((0, 0, -N.PIN_FIT)).rotate((180, 0, 0)).translate(tuple(off))
lb = np.array(link.bounding_box()).reshape(2, 3)
F = lambda bs: sh.union_all(sh.buffer([q.path for q in bs], [q.radius for q in bs], quad_segs=8)) if bs else sh.Polygon()
obj_of = lambda L: F([q for q in L.beads if not q.auxiliary and "support" not in q.feature.lower()
                      and "brim" not in q.feature.lower() and "skirt" not in q.feature.lower()])
legx = (off[0]+11.0, off[0]+16.5)
clip = sh.box(legx[0], off[1]-2.2, legx[1], off[1]+2.2)
objs = [obj_of(L).intersection(clip) for L in layers]
sec_y, cont, starts, sup = [], [], [], 0.
prof = []   # (x0, x1, z0, z1) deposited intervals on y=off[1] line
yl = sh.LineString([(legx[0], off[1]), (legx[1], off[1])])
for i, L in enumerate(layers):
    o = objs[i]
    zc = L.z-L.h/2
    for g in sh.get_parts(o.intersection(yl)):
        if g.length > 0: prof.append((g.bounds[0], g.bounds[2], L.z-L.h, L.z))
    if not (lb[0, 2]-.01 <= zc <= lb[1, 2]+.01):
        continue
    s = link.slice(float(zc))
    cad = sh.union_all([sh.Polygon(np.asarray(q)) for q in s.to_polygons() if len(q) > 2]) if s.area() > 0 else sh.Polygon()
    if cad.area < 1e-3:
        continue
    # link-only region: CAD link minus the piston/strut column (x < apex side of piston: CAD of the leg minus link is unknown
    # here, so take the link section beyond the piston aft face x >= axle + rx + 0.05 in leg frame)
    xa = off[0]+N.N2_AXLE[0]+cfg["pist"]["rx"]+.05
    own = cad.intersection(sh.box(xa, off[1]-2, legx[1], off[1]+2))
    dep = o.intersection(own.buffer(.05))
    ok = dep.area >= .5*own.area if own.area > 1e-3 else True
    cont.append((i+1, round(L.z, 3), round(own.area, 4), round(dep.area, 4), ok))
    for p in sh.get_parts(dep):
        if p.area < 1e-3: continue
        sec_y.append((i+1, round(p.bounds[3]-p.bounds[1], 3)))
    # isolated starts: each deposit component touching the link must overlap the layer below by >= 0.03
    if i:
        for p in sh.get_parts(o):
            if p.intersects(own) and p.intersection(objs[i-1]).area < .03:
                starts.append((i+1, round(L.z, 3), round(p.intersection(objs[i-1]).area, 4)))
    # support beads in the 3 layers below touching this layer's link deposit
    for j in range(max(0, i-3), i):
        su = F([q for q in layers[j].beads if "support" in q.feature.lower()])
        sup += dep.intersection(su).area
# in-plane deposited profile at y=0 (x-z): union of interval boxes, eroded by 0.225 (0.45 width)
pp = sh.union_all([sh.box(a, z0, b, z1) for a, b, z0, z1 in prof]).buffer(0)
apex = P(cfg["link"][1][0], 0, cfg["link"][1][1]-N.PIN_FIT)
roots = [P(x, 0, z-N.PIN_FIT) for x, z in (cfg["link"][0], cfg["link"][2])]
strut_pt = P(N.N2_AXLE[0], 0, 3.0-N.PIN_FIT)
er = pp.buffer(-.225)
comp = [g for g in sh.get_parts(er)]
def comp_of(pt):
    for k, g in enumerate(comp):
        if g.distance(sh.Point(pt[0], pt[2])) < .30: return k
    return None
ca, cs = comp_of(apex), comp_of(strut_pt)
arms_ok = ca is not None and ca == cs
roots_ok = all(comp_of(r) == cs for r in roots) and cs is not None
# window: on y=0, between piston aft face and link inner edge, in L65-73
win = []
for i in range(64, 73):
    L = layers[i]; o = objs[i]
    g = sh.LineString([(off[0]+N.N2_AXLE[0], off[1]), (off[0]+15.6, off[1])]).difference(o)
    gaps = [round(q.length, 3) for q in sh.get_parts(g) if q.length > 0 and q.bounds[0] > off[0]+N.N2_AXLE[0]+.05 and q.bounds[2] < off[0]+15.55]
    win.append((i+1, round(L.z, 3), max(gaps) if gaps else 0.))
res.update(link_layers=len(cont), continuity_fail=[c for c in cont if not c[4]], min_y_section=min(s[1] for s in sec_y) if sec_y else 0,
           y_sections_below_045=[s for s in sec_y if s[1] < .45][:10], isolated_starts=starts, support_mm2=round(sup, 4),
           arms_joined_eroded045=arms_ok, roots_joined=roots_ok, window_L65_73=win, window_max=max(w[2] for w in win))
okc = not res["continuity_fail"] and res["min_y_section"] >= .45 and not starts and sup <= .003 and arms_ok and roots_ok and res["window_max"] >= .40
res["verdict"] = "PASS" if okc else "FAIL"
(d/"ng2.json").write_text(json.dumps(res, indent=1))
print("N-G2", tag, res["verdict"], "grid PASS | link layers", len(cont), "continuity fails", len(res["continuity_fail"]),
      "| min y section %.3f" % res["min_y_section"], "| isolated starts", len(starts), starts[:3], "| support %.4f mm2" % sup,
      "| arms>=0.45 joined", arms_ok, "roots", roots_ok, "| window L65-73 max %.3f" % res["window_max"], flush=True)
