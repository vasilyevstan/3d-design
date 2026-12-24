"""r9/d G-INSERT-REG (challenger r2 item 5): registered insertion of the seated CAD tenons (r9/d/prod body STLs, plate G1W)
through the deposited fore sockets (air/work/sock_dep.py CHAMF_EXCL walls, per layer, relative to the CAD socket centre).
Per socket layer z_s, the tenon envelope is the union of its seated sections at z >= z_s (everything that passes z_s on the
straight insertion stroke); clearance per side = deposited wall - envelope.
  GATE G-INSERT-REG  : min clearance over every walled layer and side >= 0 (no insertion collision).
  INFO G-FIT-FULL    : full-height fit, layers with any side outside 0.10 +-0.03 (diagnostic, not an insertion collision).
  CONTROL            : the tenon thickened +0.10 per side must FAIL G-INSERT-REG.
usage: g_insert_reg.py ROUND DEPOSITED_FORE.json FORE_TAG"""
import json, sys
from pathlib import Path
import numpy as np, trimesh, shapely
from shapely.ops import unary_union

RD, DJ, TAG = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text()), sys.argv[3]
SJ = Path(sys.argv[2]).parent / "sockets.json"
ROOF = {k: v["roof_z"] for k, v in json.loads(SJ.read_text())["sockets"].items() if "roof_z" in v} if SJ.is_file() else {}
PART = {"N": "N-leg__fixed__white.stl", "BR": "BR-leg-upper__fixed__white.stl", "BL": "BL-leg-upper__fixed__white.stl"}
THK = 0.10
bad = 0
for k, fn in PART.items():
    s = DJ.get(k)
    f = RD / "stl" / "body" / fn
    if not s or not f.is_file():
        print("INFO G-INSERT-REG %s: no socket reading or tenon STL (%s)" % (k, f.name)); continue
    cx, cy = s["centre"]; hx, hy = s["cad"][0] / 2, s["cad"][1] / 2
    rows = [r for r in s["layers"] if None not in (r["xp"], r["xn"], r["yp"], r["yn"]) and r["n_inside"] <= 12
            and r["xp"] + r["xn"] < 2 * hx + 0.6 and r["z"] <= ROOF.get(k, 1e9)]
    if not rows:
        print("INFO G-INSERT-REG %s: 0 walled socket layers in %s (reader filter n_inside <= 12, opening < CAD + 0.6, z <= roof)" % (k, TAG)); bad += 1; continue
    m = trimesh.load(f, process=True)
    top = float(m.bounds[1][2])
    win = shapely.box(cx - hx - 0.6, cy - hy - 0.6, cx + hx + 0.6, cy + hy + 0.6)
    sec = {}
    for z in np.arange(min(r["z"] for r in rows) - 0.06, top, 0.02):
        p = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        if p is None:
            continue
        T = np.eye(4); T[2, 3] = -z
        pl, _ = p.to_planar(to_2D=T)
        g = unary_union(list(pl.polygons_full)) if len(pl.polygons_full) else unary_union([shapely.Polygon(x).buffer(0) for x in pl.discrete])
        g = g.intersection(win)
        if not g.is_empty:
            sec[round(float(z), 3)] = g
    zs = sorted(sec)
    res = []
    for r in rows:
        above = [sec[z] for z in zs if z >= r["z"] - 0.06]
        if not above:
            continue
        env = unary_union(above); x0, y0, x1, y1 = env.bounds
        ext = dict(xp=x1 - cx, xn=cx - x0, yp=y1 - cy, yn=cy - y0)
        here = sec[min(zs, key=lambda z: abs(z - r["z"]))].bounds
        seat = dict(xp=here[2] - cx, xn=cx - here[0], yp=here[3] - cy, yn=cy - here[1])
        res.append((r["z"], {d: r[d] - ext[d] for d in ext}, {d: r[d] - seat[d] for d in seat}))
    if not res:
        print("INFO G-INSERT-REG %s: no walled layer reached by the tenon" % k); continue
    mins = [(min(c.values()), z, min(c, key=c.get)) for z, c, _ in res]
    mn = min(mins)
    out_band = [z for z, _, c in res if any(not (0.07 <= v <= 0.13) for v in c.values())]
    allv = [v for _, _, c in res for v in c.values()]
    ok = mn[0] >= 0
    bad += not ok
    print("GATE G-INSERT-REG %s %s: straight registered insertion of the seated %s tenon (r9/d/prod, plate G1W) through the deposited %s socket "
          "(%d walled layers Z %.3f..%.3f, CHAMF_EXCL walls): min clearance %.3f at Z %.3f side %s (>= 0, no collision)" % (
              k, "PASS" if ok else "FAIL", fn.split("__")[0], TAG, len(res), res[0][0], res[-1][0], mn[0], mn[1], mn[2]))
    print("INFO G-FIT-FULL %s %s: seated per-layer clearance min/median/max %.3f/%.3f/%.3f; %d/%d layers with a side outside 0.10 +-0.03 "
          "(full-height fit diagnostic, not an insertion collision)" % (k, TAG, min(allv), float(np.median(allv)), max(allv), len(out_band), len(res)))
    mt = mn[0] - THK
    print("CONTROL G-INSERT-REG %s tenon thickened +%.2f per side: min clearance %.3f -> %s" % (
        k, THK, mt, "NEGATIVE CONTROL OK (gate fails)" if mt < 0 else "CONTROL BROKEN (gate passes)"))
sys.exit(1 if bad else 0)
