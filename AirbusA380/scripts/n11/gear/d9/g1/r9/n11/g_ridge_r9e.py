#!/usr/bin/env python3
"""r9/d rod-top trim (conductor ruling): the B strut rod's sub-bead top ridge (lower print layer 1.16-1.28) cut back 0.20 below
the gland plane (srcp G1_ROD_RIDGE_DZ, same fix class as the link cap).
- G-RIDGE-END (BR, BL): the deposited lower print layer 1.16-1.28 on the B rod (x window around the rod axis) ends >= 0.05 below the
  printed gland plane (= the lowest deposited upper layer bottom over that ridge, body z).  Controls: prod-pre-rodtop (r9/c ridge,
  overshoot ~+0.097) and r9/c/prod (old cap + ridge) must FAIL.
- CONTROL G-GLAND-DEP r9/c ridge: prod-pre-rodtop B legs (cap trimmed, ridge untrimmed) must FAIL the 0.001 mm3 gate (the old-cap
  control and the GATE lines are in g_r9d.py).  W has no ridge (rod top 1.125 inside a full layer): INFO.
- G-FROZEN (geometry diff ROUND vs PRE): every STL except the 4 B leg-lower STLs byte-identical (upper legs/tenons, N-leg, bogies,
  coupons); in the B leg-lower STLs nothing is added (<= 1e-6 mm3), the removed volume lies inside the ridge box (print z >= 1.16,
  body z within 0.20 below the gland plane; volume outside <= 1e-6 mm3, re-triangulation slivers excluded by volume), the spigot above the gland plane is unchanged (volume diff <= 1e-6 mm3) and the shoulder
  (seating datum) plane is unchanged (|dz| <= 1e-4).  Controls: alt-rodtop (full-length rod flat) and the r9/c -> r9/d cap trim
  (PRE vs r9/c/prod) must FAIL.
usage: g_ridge_r9d.py ROUND PRE OLDCAP ALT OUT.json"""
import sys, json, hashlib
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "val"))
import numpy as np, shapely as sh, trimesh, manifold3d as md
from shapely import affinity as af
from n10_val_r2_gear import src
from n10_val_r2_asm import tube_joint
from n10_val_gear3d import slabs
from n10_val_bearing import solid

RD, PRE, OLD, ALT, OUT = map(Path, sys.argv[1:6])
GLAND_MAX, MARGIN, ZR, DZ, RIDGE_Z = 0.001, 0.05, 1.16, 0.20, 1.28
B_STL = ["stl/BR-leg-lower__alloy.stl", "stl/BL-leg-lower__alloy.stl",
         "stl/body/BR-leg-lower__fixed__alloy.stl", "stl/body/BL-leg-lower__fixed__alloy.stl"]
LINES = []; J = {}


def out(s):
    print(s, flush=True); LINES.append(s)


def upper_slabs(p, G, k):
    med = np.array(p[k + "-leg-upper"]["maps"]["fixed"])[:3, 3]
    return med, [(z + med[2], h, af.translate(g, *med[:2])) for (z, h), g in solid(G[k + "-leg-upper"]).items() if not g.is_empty]


def ridge(rd, data, k, xw=None):
    p, G, M, shas = data
    lower = slabs(G, p, k + "-leg-lower"); med, U = upper_slabs(p, G, k)
    L = [s for s in lower if abs(s[3] - RIDGE_Z) < 1e-3]
    parts = [] if not L else [q for q in sh.get_parts(L[0][2]) if not q.is_empty]
    if xw is None:   # rod-axis window from the ridge strip (narrow part reaching the gland region) of this round
        cand = [q for q in parts if q.bounds[3] >= med[2] - 0.5 and q.bounds[2] - q.bounds[0] < 0.6]
        xc = float(np.mean([(q.bounds[0] + q.bounds[2]) / 2 for q in cand])) if cand else None
        xw = None if xc is None else (xc - 0.45, xc + 0.45)
    res = dict(layer=bool(L), med_z=float(med[2]), xw=xw, parts=[np.round(q.bounds, 4).tolist() for q in parts])
    if not L or xw is None:
        res.update(ze=None, zp=None); return res
    lo, hi, b, Z = L[0]
    win = sh.box(xw[0], med[2] - 8.0, xw[1], med[2] + 2.0)
    r = b.intersection(win)
    over = [z - h for z, h, u in U if u.intersects(sh.box(xw[0], lo, xw[1], hi))]
    res.update(ze=None if r.is_empty else float(r.bounds[3]), zp=float(min(over)) if over else None, y=[float(lo), float(hi)])
    return res


def load(fn):
    t = trimesh.load(fn, process=True)
    m = md.Manifold(md.Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))
    assert str(m.status()).endswith("NoError"), (fn, m.status())
    return m, t


def bb(m):
    b = m.bounding_box()
    b = list(b) if not hasattr(b, "min") else list(b.min) + list(b.max)
    return [float(x) for x in b]


def shoulder(t, zg):
    n = t.face_normals; c = t.triangles_center; a = t.area_faces
    s = (n[:, 2] > 0.99) & (np.abs(c[:, 2] - zg) < 0.01)
    return float(a[s].sum()), (float((c[s, 2] * a[s]).sum() / a[s].sum()) if s.any() else None)


def geomdiff(new, pre, zg, label):
    """removed/added volumes of the B leg-lower STLs, split inside/outside the ridge box (body: z within DZ below the gland plane;
    print: z >= ZR); True if nothing is added, nothing is removed outside the box, spigot and shoulder plane unchanged"""
    rows = []; ok = True
    for f in B_STL:
        k = "BR" if "BR-" in f else "BL"; body = "/body/" in f
        A, ta = load(pre / f); B_, tb = load(new / f)
        rem, add = A - B_, B_ - A
        vr, va = float(rem.volume()), float(add.volume())
        if body:
            z0 = zg[k]
            box = md.Manifold.cube((1e3, 1e3, DZ + 0.004)).translate((-500.0, -500.0, z0 - DZ - 0.002))
        else:
            box = md.Manifold.cube((1e3, 1e3, 10.0)).translate((-500.0, -500.0, ZR - 0.002))
        inn = rem ^ box; vin = float(inn.volume()); vout = vr - vin
        row = dict(stl=f, removed=vr, added=va, inside=vin, outside=vout, inside_box=bb(inn) if vin > 1e-9 else None)
        good = va <= 1e-6 and vout <= 1e-6 and vin > 1e-6
        if body:
            big = md.Manifold.cube((1e3, 1e3, 10.0)).translate((-500.0, -500.0, z0 + 0.0005))
            vs_a, vs_b = float((A ^ big).volume()), float((B_ ^ big).volume())
            sa, sb = shoulder(ta, z0), shoulder(tb, z0)
            row.update(spigot_pre=vs_a, spigot_new=vs_b, shoulder_pre=sa, shoulder_new=sb)
            good &= abs(vs_a - vs_b) <= 1e-6 and sa[1] is not None and sb[1] is not None and abs(sa[1] - sb[1]) <= 1e-4
        row["ok"] = bool(good); ok &= good; rows.append(row)
    return ok, rows


D = {r: src(r) for r in (RD, PRE, OLD)}
shas = {r: D[r][3] for r in D}
pl = "P1 %s P2 %s" % (shas[RD][0][:12], shas[RD][1][:12])
zg = {k: float(np.array(D[RD][0][k + "-leg-upper"]["maps"]["fixed"])[2, 3]) for k in ("BR", "BL")}
# ---------------------------------------------------------------- geometry diff (frozen parts)
same, diff = [], []
for f in sorted(x.relative_to(PRE) for x in PRE.glob("stl/**/*.stl")):
    (same if (RD / f).is_file() and (RD / f).read_bytes() == (PRE / f).read_bytes() else diff).append(str(f))
extra = sorted(str(x.relative_to(RD)) for x in RD.glob("stl/**/*.stl") if not (PRE / x.relative_to(RD)).is_file())
N_STL = ["stl/N-leg__white.stl", "stl/body/N-leg__fixed__white.stl"]   # r9/e: the B14h N-tenon shear (G-NLG-IFACE)
# N11 re-base: the round = r9/e + its N11 items (prod/build_args.txt), so each item's STLs (items.STL_ALLOW) may differ as well;
# every such diff must match a round item's allow-list and each item must change >= 1 STL. Control: the allow-list without m2.
import re as _re
sys.path.insert(0, str(HERE.parents[2]))
import items as _items
ITEMS = _items.round_items(RD)
def frozen_ok(its):
    rest = [f for f in diff if f not in B_STL + N_STL]
    bad = [f for f in rest if not any(_re.fullmatch(_items.STL_ALLOW[i], f) for i in its)]
    per = {i: sum(1 for f in rest if _re.fullmatch(_items.STL_ALLOW[i], f)) for i in its}
    return all(f in diff for f in B_STL + N_STL) and not bad and not extra and all(v > 0 for v in per.values()), bad, per
okb, badb, perb = frozen_ok(ITEMS)
ok, rows = geomdiff(RD, PRE, zg, "prod")
J["frozen"] = dict(same=same, diff=diff, extra=extra, rows=rows, zg=zg)
upp = [s for s in same if "leg-upper" in s or "N-leg" in s or "bogie" in s]  # r9/e: N-leg alloy only
out("GATE G-FROZEN %s geometry diff prod vs prod-pre-rodtop: %d STLs byte-identical (incl. %d upper-leg/tenon, N-leg and bogie STLs), %d differ %s (allowed r9/e: the 4 B leg-lower STLs (rod-top trim) + the 2 N-leg white STLs (B14h tenon shear)%s)%s [%s]" % (
    "PASS" if okb and ok else "FAIL", len(same), len(upp), len(diff), diff,
    " + N11 items %s: changed STLs per item %s, outside the allow-lists %s" % (",".join(ITEMS), perb, badb or "none") if ITEMS else "",
    "; extra %s" % extra if extra else "", pl))
if "m2" in ITEMS:
    # as g_r9e BYTE-ID: also drop the items whose allow-list covers m2's changed STLs (g1v2: the bogie STLs); d8 unchanged
    m2f = [f for f in diff if f not in B_STL + N_STL and _re.fullmatch(_items.STL_ALLOW["m2"], f)]
    cov = [i for i in ITEMS if i != "m2" and any(_re.fullmatch(_items.STL_ALLOW[i], f) for f in m2f)]
    okc, badc, _ = frozen_ok([i for i in ITEMS if i != "m2" and i not in cov])
    out("CONTROL G-FROZEN N11 allow-list without m2%s: %d STLs outside the allow-list, e.g. %s -> %s" % (
        "".join(" and %s" % i for i in cov), len(badc), badc[:3],
        "CONTROL BROKEN (gate passes)" if okc else "NEGATIVE CONTROL OK (gate fails: STLs outside the allow-list)"))
if "g1v2" in ITEMS:
    okc, badc, _ = frozen_ok([i for i in ITEMS if i != "g1v2"])
    out("CONTROL G-FROZEN N11 allow-list without g1v2: %d STLs outside the allow-list, e.g. %s -> %s" % (
        len(badc), badc[:3], "CONTROL BROKEN (gate passes)" if okc else "NEGATIVE CONTROL OK (gate fails: STLs outside the allow-list)"))
for r in rows:
    s = "INFO G-FROZEN %s: removed %.5f mm3 (inside the ridge box %.5f, box %s; outside %.2e), added %.2e mm3" % (
        r["stl"], r["removed"], r["inside"], np.round(r["inside_box"], 4).tolist() if r["inside_box"] else "-", r["outside"], r["added"])
    if "spigot_pre" in r:
        s += "; spigot above the gland plane %.6f -> %.6f mm3; shoulder (seating datum) +z faces at body z %.5f -> %.5f, area %.4f -> %.4f mm2 (gland plane %.4f)" % (
            r["spigot_pre"], r["spigot_new"], r["shoulder_pre"][1], r["shoulder_new"][1], r["shoulder_pre"][0], r["shoulder_new"][0], zg["BR" if "BR-" in r["stl"] else "BL"])
    out(s + (" ok" if r["ok"] else " NOT CONFINED"))
cok, crows = geomdiff(ALT, PRE, zg, "alt")
out("CONTROL G-FROZEN alt-rodtop (full-length B rod flat at print z 1.16) vs prod-pre-rodtop: removed %s mm3, outside the ridge box %s mm3 -> %s" % (
    [round(r["removed"], 5) for r in crows], [round(r["outside"], 5) for r in crows],
    "CONTROL BROKEN (gate passes)" if cok else "NEGATIVE CONTROL OK (gate fails: change not confined to the 0.20 ridge box)"))
cok2, crows2 = geomdiff(PRE, OLD, zg, "cap")
out("CONTROL G-FROZEN r9/c/prod -> prod-pre-rodtop (link cap trim) on the same B leg-lower STLs: removed %s mm3, outside the ridge box %s mm3 -> %s" % (
    [round(r["removed"], 5) for r in crows2], [round(r["outside"], 5) for r in crows2],
    "CONTROL BROKEN (gate passes)" if cok2 else "NEGATIVE CONTROL OK (gate fails: change outside the ridge box)"))
XC = {r["stl"].split("/")[-1][:2]: (r["inside_box"][0] + r["inside_box"][3]) / 2 for r in rows if "/body/" in r["stl"] and r["inside_box"]}

# ---------------------------------------------------------------- deposits
out("INFO r9/d rod-top trim deposits %s P1/P2/P3 %s; pre-rodtop %s %s; old cap %s %s" % (
    RD.name, "/".join(x[:12] for x in shas[RD]), PRE.name, "/".join(x[:12] for x in shas[PRE]), OLD, "/".join(x[:12] for x in shas[OLD])))
J["shas"] = {str(r): v for r, v in shas.items()}
J["ridge"] = {}
LAB = {RD: "prod", PRE: "prod-pre-rodtop", OLD: "r9c-prod"}
for k in ("BR", "BL"):
    xw = (XC[k] - 0.45, XC[k] + 0.45)
    rp = ridge(PRE, D[PRE], k, xw)
    for r, role in ((RD, "GATE"), (PRE, "CONTROL pre-rodtop (r9/c ridge, cap trimmed)"), (OLD, "CONTROL r9/c/prod (old cap + ridge)")):
        q = ridge(r, D[r], k, xw)
        J["ridge"]["%s %s" % (k, LAB[r])] = q
        if q["zp"] is None:
            out("INFO G-RIDGE-END %s %s: no upper deposit over the ridge window (%s)" % (k, r, q)); continue
        if q["ze"] is None:
            m, txt = float("inf"), "no deposit in lower print layer 1.16-1.28 inside x %.3f..%.3f" % xw
        else:
            m = q["zp"] - q["ze"]
            txt = "ridge layer 1.16-1.28 deposit ends at body z %.4f, printed gland plane %.4f (CAD %.4f): %.4f below (overshoot %+.4f)" % (
                q["ze"], q["zp"], q["med_z"], m, -m)
        ok = m >= MARGIN
        if role == "GATE":
            out("GATE G-RIDGE-END %s %s %s (>= %.2f below; x %.3f..%.3f, body y %.3f..%.3f) [%s]" % (
                k, "PASS" if ok else "FAIL", txt, MARGIN, xw[0], xw[1], q["y"][0], q["y"][1], pl))
        else:
            out("%s G-RIDGE-END %s: %s -> %s" % (role.split()[0], k + " " + " ".join(role.split()[1:]), txt,
                                                  "NEGATIVE CONTROL OK (gate fails)" if not ok else "CONTROL BROKEN (gate passes)"))
    out("INFO G-RIDGE-END %s lower print layer 1.16-1.28 parts (body x0 z0 x1 z1) pre-rodtop %s; prod %s" % (
        k, rp["parts"], J["ridge"]["%s %s" % (k, LAB[RD])]["parts"]))

# r9/c ridge control on the official gland gate (B), W info
for k in ("WR", "WL", "BR", "BL"):
    p, G, M, _ = D[PRE]
    med, U = upper_slabs(p, G, k)
    v = tube_joint(U, slabs(G, p, k + "-leg-lower"))["V"]
    pn, Gn, _, _ = D[RD]
    medn, Un = upper_slabs(pn, Gn, k)
    vn = tube_joint(Un, slabs(Gn, pn, k + "-leg-lower"))["V"]
    J.setdefault("gland_pre", {})[k] = v; J.setdefault("gland_new", {})[k] = vn
    if k[0] == "B":
        out("CONTROL G-GLAND-DEP %s r9/c ridge (r9/d/prod-pre-rodtop: cap trimmed, rod ridge untrimmed) %.5f mm3 vs <= %.3f -> %s; trimmed prod %.5f [P2 %s]" % (
            k, v, GLAND_MAX, "NEGATIVE CONTROL OK (gate fails)" if v > GLAND_MAX else "CONTROL BROKEN (gate passes)", vn, shas[PRE][1][:12]))
    else:
        out("INFO G-GLAND-DEP %s no rod ridge on W (rod top 1.125 inside a full layer); W leg-lower STLs byte-identical to pre-rodtop: pre %.5f, prod %.5f mm3" % (k, v, vn))

J["controls"] = dict(alt=crows, cap=crows2)
J["lines"] = LINES
OUT.write_text(json.dumps(J, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))
bad = [l for l in LINES if l.startswith("GATE") and " FAIL " in l] + [l for l in LINES if l.startswith("CONTROL") and "BROKEN" in l]
print("G-RIDGE EXIT %d" % (1 if bad else 0))
sys.exit(1 if bad else 0)
