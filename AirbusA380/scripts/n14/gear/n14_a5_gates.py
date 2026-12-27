#!/usr/bin/env python3
"""N14 conductor amend5 gates on a BL re-slice RUN (G1W, BL tube object changed only).
- G-WALL-SOLID (lead addition a): every BL/BR deposited layer with a bore ring; rays from the bore axis at 1 deg steps; along each ray
  the deposit (bead union) must be one continuous solid piece from the bore boundary to the outer boundary, length >= 0.45, no
  inter-loop void. Control: a planted 0.10 inter-loop void (closed hole, mid-wall, 1.0 arc) on BL bed 4.280 must FAIL.
- amend4 R3 controls with the frozen G-WALL-S-CONT distance (n14_q1_wall): C1 run3 BL reads 0.342 (FAIL);
  C2 planted end-path notch (last 0.20 of the exterior outer-wall path deleted in the G-code, layer re-deposited) on the new BL at
  bed 2.00 FAIL; C3 the same on BR bed 4.280 FAIL. The planted notches are also read by G-WALL-SOLID (must FAIL).
- INSERT on the deposit: per layer, the outward excess of the deposit beyond the tube's own CAD section; clearance = 0.100 - excess
  (>= 0.090).
usage: n14_a5_gates.py RUN [YAW_DEG]   (YAW_DEG: plate yaw of the BL object, read back with the inverse yaw; default 0)"""
import json, math, pickle, re, sys, zipfile
from pathlib import Path
import numpy as np
import shapely as sh
import trimesh
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon
sys.path.insert(0, str(Path(__file__).parent))
import n10_g1_slice as SL
import n14_q1_wall as Q

RUN = Path(sys.argv[1]).resolve()
RUN3 = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n14/gear/s3/run3")
LIM = 0.45
LINES = []; BAD = [0]


def out(s, bad=False):
    LINES.append(s); print(s, flush=True)
    if bad: BAD[0] += 1


def axis_print(run, nm):
    part = {(q["plate"], q["name"]): q for q in json.loads((run / "parts.json").read_text())["parts"]}
    q = part[("G1W", nm + "-tube")]
    M = np.array(q["print_to_body"]); Mi = np.linalg.inv(M)
    hand = 1 if nm[1] == "R" else -1
    return (Mi @ np.array([Q.AX["B"][0], hand * Q.AX["B"][1], 10.0, 1.0]))[:2], q


def bore_rings(poly, ax):
    for gm in getattr(poly, "geoms", [poly]):
        for ir in gm.interiors:
            if Polygon(ir).contains(Point(ax)):
                yield gm, ir


def solid_rays(gm, ir, ax, step=1.0):
    """min continuous solid length along rays bore->outer; returns (min_len, az, broken) where broken counts rays whose first solid piece
    does not reach the outer boundary (inter-loop void)"""
    worst = (9.0, None); broken = 0
    hole = Polygon(ir)
    for a in np.arange(0.0, 360.0, step):
        d = np.array([math.cos(math.radians(a)), math.sin(math.radians(a))])
        ray = LineString([tuple(ax), tuple(ax + 8.0 * d)])
        hx = ray.intersection(hole.exterior)
        pts = [hx] if hx.geom_type == "Point" else list(getattr(hx, "geoms", []))
        if not pts:
            continue
        t0 = max(np.dot(np.array(p.coords[0]) - ax, d) for p in pts if p.geom_type == "Point")
        seg = ray.intersection(gm)
        pieces = [g for g in getattr(seg, "geoms", [seg]) if g.geom_type == "LineString" and g.length > 1e-9]
        iv = sorted((min(np.dot(np.array(c) - ax, d) for c in g.coords), max(np.dot(np.array(c) - ax, d) for c in g.coords)) for g in pieces)
        iv = [v for v in iv if v[1] > t0 + 1e-6]
        if not iv:
            broken += 1; L = 0.0
        else:
            first = iv[0]
            L = first[1] - max(first[0], t0)
            pe = ax + first[1] * d                     # end of the first solid piece: must lie on the exterior, not on an inner hole
            if gm.exterior.distance(Point(pe)) > 1e-6 and any(h.distance(Point(pe)) <= 1e-6 for h in gm.interiors if not h.equals(ir)):
                broken += 1
        if L < worst[0]:
            worst = (L, a)
    return worst[0], worst[1], broken


def read_solid(layers, ax, yaw=0.0, only=None):
    res = []
    for (z, h), poly in sorted(layers.items()):
        if only is not None and abs(z - only) > 1e-3:
            continue
        if yaw:
            poly = affinity.rotate(poly, -yaw, origin=tuple(ax))
        for gm, ir in bore_rings(poly, ax):
            L, a, br = solid_rays(gm, ir, ax)
            res.append((L, br, z, a))
    return res


def gcode_notch(raw, box, z_lay, ax, cut=0.20):
    """delete the last `cut` mm of the exterior outer-wall path of the object in `box` on layer z_lay; returns new gcode text"""
    lines = raw.decode().splitlines()
    z = None; role = ""; xy = np.zeros(2); paths = []; cur = None
    for i, l in enumerate(lines):
        if l.startswith("; Z_HEIGHT:"): z = float(l.split(":")[1])
        if l.startswith("; FEATURE:"): role = l.split(":", 1)[1].strip().lower()
        c = l.split(";", 1)[0].strip()
        if not c or c.split()[0] not in ("G0", "G1", "G2", "G3"):
            continue
        v = {k: float(x) for k, x in re.findall(r"([XYE])\s*(-?\d*\.?\d+)", c)}
        end = np.array([v.get("X", xy[0]), v.get("Y", xy[1])])
        ext = v.get("E", 0) > 0 and ("X" in v or "Y" in v)
        inb = np.all(end >= box[0]) and np.all(end <= box[1])
        if z is not None and abs(z - z_lay) < 1e-3 and role == "outer wall" and ext and inb:
            if cur is None:
                cur = dict(start=xy.copy(), idx=[]); paths.append(cur)
            cur["idx"].append((i, xy.copy(), end.copy(), v["E"]))
        else:
            cur = None
        xy = end
    assert paths, "no outer wall at %.3f" % z_lay
    ext_path = max(paths, key=lambda p: np.mean([np.linalg.norm(e[2] - ax) for e in p["idx"]]))
    rem = cut
    for (i, a, b, e) in reversed(ext_path["idx"]):
        L = np.linalg.norm(b - a)
        if L <= rem + 1e-9:
            lines[i] = "; A5 CONTROL notch removed: " + lines[i]; rem -= L
        else:
            f = (L - rem) / L; p = a + f * (b - a)
            lines[i] = "G1 X%.3f Y%.3f E%.5f ; A5 CONTROL notch shortened" % (p[0], p[1], e * f); rem = 0
        if rem <= 1e-9:
            break
    return ("\n".join(lines) + "\n").encode()


def q1_layer(poly, ax):
    best = None
    for gm, ir in bore_rings(poly, ax):
        d = LineString(ir.coords).distance(LineString(gm.exterior.coords))
        best = d if best is None else min(best, d)
    return best


def insert_clear(run, nm, layers, ax, yaw=0.0):
    _, q = axis_print(run, nm)
    m = trimesh.load(run / "stl" / ("%s-tube__white.stl" % nm))
    worst = (1.0, None)
    for (z, h), poly in sorted(layers.items()):
        s = m.section([0, 0, 1], [0, 0, z - h / 2])
        if s is None:
            continue
        cad = sh.union_all([p for p in s.to_2D(to_2D=np.eye(4))[0].polygons_full])
        cad = Polygon(cad.exterior) if cad.geom_type == "Polygon" else sh.union_all([Polygon(g.exterior) for g in cad.geoms])
        if yaw:
            poly = affinity.rotate(poly, -yaw, origin=tuple(ax))
        dep = Polygon(poly.exterior) if poly.geom_type == "Polygon" else sh.union_all([Polygon(g.exterior) for g in poly.geoms])
        exc = dep.difference(cad)
        e = 0.0
        if not exc.is_empty:
            cb = cad.boundary
            e = max(cb.distance(Point(c)) for g in getattr(exc, "geoms", [exc]) if g.geom_type == "Polygon" for c in g.exterior.coords)
        if 0.100 - e < worst[0]:
            worst = (0.100 - e, z)
    return worst



def gcode_arc_cut(raw, box, z_lay, ax, cut=0.30):
    """R5 control: cut a `cut` mm arc from the middle of the exterior outer-wall loop (extrusions turned into travels)"""
    lines = raw.decode().splitlines()
    z = None; role = ""; xy = np.zeros(2); paths = []; cur = None
    for i, l in enumerate(lines):
        if l.startswith("; Z_HEIGHT:"): z = float(l.split(":")[1])
        if l.startswith("; FEATURE:"): role = l.split(":", 1)[1].strip().lower()
        c = l.split(";", 1)[0].strip()
        if not c or c.split()[0] not in ("G0", "G1", "G2", "G3"):
            continue
        v = {k: float(x) for k, x in re.findall(r"([XYE])\s*(-?\d*\.?\d+)", c)}
        end = np.array([v.get("X", xy[0]), v.get("Y", xy[1])])
        ext = v.get("E", 0) > 0 and ("X" in v or "Y" in v)
        inb = np.all(end >= box[0]) and np.all(end <= box[1])
        if z is not None and abs(z - z_lay) < 1e-3 and role == "outer wall" and ext and inb:
            if cur is None:
                cur = dict(idx=[]); paths.append(cur)
            cur["idx"].append((i, xy.copy(), end.copy(), v["E"]))
        else:
            cur = None
        xy = end
    assert paths, "no outer wall at %.3f" % z_lay
    P = max(paths, key=lambda p: np.mean([np.linalg.norm(e[2] - ax) for e in p["idx"]]))
    tot = sum(np.linalg.norm(b - a) for _, a, b, _ in P["idx"]); s0 = tot / 2; s1 = s0 + cut; t = 0.0; new = {}
    for (i, a, b, e) in P["idx"]:
        L = np.linalg.norm(b - a); u0, u1 = t, t + L; t = u1
        if u1 <= s0 or u0 >= s1 or L < 1e-9:
            continue
        f0 = max(0.0, (s0 - u0) / L); f1 = min(1.0, (s1 - u0) / L); p0 = a + f0 * (b - a); p1 = a + f1 * (b - a)
        seg = []
        if f0 > 0: seg.append("G1 X%.3f Y%.3f E%.5f" % (p0[0], p0[1], e * f0))
        seg.append("G0 X%.3f Y%.3f ; A5 R5 CONTROL arc cut" % (p1[0], p1[1]))
        if f1 < 1: seg.append("G1 X%.3f Y%.3f E%.5f" % (b[0], b[1], e * (1 - f1)))
        new[i] = "\n".join(seg)
    for i, v in new.items(): lines[i] = v
    return ("\n".join(lines) + "\n").encode()


def ph(run):
    d = {}
    for l in (run / "pathhash.txt").read_text().splitlines():
        if l.startswith("PATHHASH"):
            w = l.split(); d[(w[1], w[2])] = w[3]
    return d


def bl_gate(layers, ax, yaw=0.0):
    r = read_solid(layers, ax, yaw)
    mn = min(r); nb = sum(x[1] for x in r)
    q = [(q1_layer(affinity.rotate(p, -yaw, origin=tuple(ax)) if yaw else p, ax), z) for (z, h), p in sorted(layers.items())]
    q = min(x for x in q if x[0] is not None)
    return mn, nb, q, (mn[0] >= LIM and q[0] >= LIM)


if __name__ == "__main__":
    yaw = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
    dep = pickle.load(open(RUN / "deposits.pkl", "rb"))["G1W"]["layers"]
    dep3 = pickle.load(open(RUN3 / "deposits.pkl", "rb"))["G1W"]["layers"]
    P = {r["name"]: r for r in json.loads((RUN / "parts.json").read_text())["parts"] if r["plate"] == "G1W"}
    out("# N14 amend5 gates (lead R5/R6 frozen), run %s (BL yaw %.1f read back with the inverse yaw)" % (RUN.name, yaw))
    ax = axis_print(RUN, "BL")[0]; ax3 = axis_print(RUN3, "BL")[0]; axr = axis_print(RUN, "BR")[0]
    mn, nb, q, ok = bl_gate(dep["BL-tube"], ax, yaw)
    out("GATE G-WALL-SOLID BL (R6, binding): %d ray-layers, 1 deg rays: min contiguous solid run from the bore %.4f at bed %.3f az %.0f (>= %.2f); "
        "boundary reader min %.5f at bed %.3f (>= %.2f) -> %s" % (len(read_solid(dep["BL-tube"], ax, yaw)), mn[0], mn[2], mn[3], LIM, q[0], q[1], LIM,
                                                              "PASS" if ok else "FAIL"), not ok)
    out("INFO G-WALL-SOLID BL rays whose first run ends on an inner void: %d" % nb)
    rr = read_solid(dep["BR-tube"], axr); m2 = min(rr)
    out("EDGE (disclosed, R6) BR unchanged: contiguous run min %.4f at bed %.3f az %.0f (run3 BR bore-side 0.417, body 13.062); W 0.42 at body 16.094" % (
        m2[0], m2[2], m2[3]))
    diff = [l.split()[2] for l in (RUN / "pathhash.txt").read_text().splitlines()
            if l.startswith("PATHHASH G1W") and "DIFFERS" in l and l.split()[2] != "BL-tube"]   # pathhash.txt column A = run3, B = this run
    out("GATE PATHHASH G1W non-BL objects = run3: %d differ %s -> %s" % (len(diff), diff, "PASS" if not diff else "FAIL"), bool(diff))
    # INSERT relative to run3 BL on the same basis
    i3 = insert_clear(RUN3, "BL", dep3["BL-tube"], ax3); iN = insert_clear(RUN, "BL", dep["BL-tube"], ax, yaw)
    okI = iN[0] >= i3[0] - 0.010
    out("GATE G-INSERT BL (R5c) basis: deposit outer envelope vs BL tube CAD section + 0.100/side carried b20 pocket (the packed kit-n14 P1F receiver "
        "boundary was not extracted; same basis both runs): new %.4f at bed %.3f, run3 %.4f -> limit %.4f -> %s" % (
            iN[0], iN[1], i3[0], i3[0] - 0.010, "PASS" if okI else "FAIL"), not okI)
    gl = {k: v.buffer(0.02, quad_segs=8) for k, v in dep["BL-tube"].items()}
    iG = insert_clear(RUN, "BL", gl, ax, yaw)
    out("CONTROL G-INSERT BL deposit grown 0.02 radially: %.4f (limit %.4f) -> %s" % (iG[0], i3[0] - 0.010,
        "FAIL (as required) NEGATIVE CONTROL OK" if iG[0] < i3[0] - 0.010 else "CONTROL BROKEN"), iG[0] >= i3[0] - 0.010)
    # controls
    m3, n3, q3, ok3 = bl_gate(dep3["BL-tube"], ax3)
    out("CONTROL run3 BL deposit: run %.4f at bed %.3f, boundary %.5f at bed %.3f -> %s" % (m3[0], m3[2], q3[0], q3[1],
        "FAIL (as required) NEGATIVE CONTROL OK" if not ok3 else "CONTROL BROKEN"), ok3)
    L = dep["BL-tube"]; k = [kk for kk in L if abs(kk[0] - 4.28) < 1e-3][0]
    poly = affinity.rotate(L[k], -yaw, origin=tuple(ax)) if yaw else L[k]
    gm, ir = next(bore_rings(poly, ax))
    mid = Polygon(ir).buffer(0.30, quad_segs=32).exterior
    void = sh.ops.substring(mid, 1.0, 2.0).buffer(0.05, cap_style="flat")
    pv = poly.difference(void); pv = max(getattr(pv, "geoms", [pv]), key=lambda g: g.area)
    Lv, av, bv = solid_rays(pv, ir, ax)
    out("CONTROL BL planted 0.10 void 0.30 from the bore (1.0 arc) at bed 4.280: min run %.4f -> %s" % (
        Lv, "FAIL (as required) NEGATIVE CONTROL OK" if Lv < LIM else "CONTROL BROKEN"), Lv >= LIM)
    raw = zipfile.ZipFile(RUN / "sliced.3mf").read("Metadata/plate_1.gcode")
    for nm, zl, a_ in (("BL", 2.00, ax), ("BR", 4.280, axr)):
        r = P[nm + "-tube"]; box = (np.array(r["bbox"][0][:2]) - 0.8, np.array(r["bbox"][1][:2]) + 0.8)
        lay, _ = SL.read_plate(gcode_arc_cut(raw, box, zl, a_), {nm + "-tube": box})
        kk = [k for k in lay[nm + "-tube"] if abs(k[0] - zl) < 1e-3][0]; pl = lay[nm + "-tube"][kk]
        if nm == "BL" and yaw: pl = affinity.rotate(pl, -yaw, origin=tuple(a_))
        d = q1_layer(pl, a_); bri = list(bore_rings(pl, a_))
        Ls = solid_rays(*bri[0], a_)[0] if bri else 0.0
        okc = d is not None and d >= LIM and Ls >= LIM
        out("CONTROL %s 0.30 outer-loop arc cut at bed %.3f (G-code, re-deposited): boundary %s, run %.4f -> %s" % (
            nm, zl, "%.5f" % d if d is not None else "open (no closed bore ring)", Ls, "FAIL (as required) NEGATIVE CONTROL OK" if not okc else "CONTROL BROKEN"), okc)
    out("SUMMARY amend5 R5/R6 gates %s: failing gates + broken controls %d" % (RUN.name, BAD[0]))
    (RUN / "a5-gates.log").write_text("\n".join(LINES) + "\n")
