#!/usr/bin/env python3
"""N13 step 4 gates on run OUT: CAD assembly fits + deposited (G-code) reads of the new gear parts, each with the N12
candidate and negative controls. usage: n13_g4_gates.py OUT  (needs OUT/sliced.3mf, OUT/parts.json, OUT/stl/body)"""
import json
import math
import pickle
import re
import sys
import zipfile
from pathlib import Path

import manifold3d as md
import numpy as np
import shapely as sh
import trimesh
from shapely.geometry import Point

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import n10_g1_slice as SL                 # noqa: E402

OUT = Path(sys.argv[1]).resolve()
BODY = OUT / "stl/body"
N12P0 = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n12/gear")
LINES = []
AX = dict(W=(167.875, 31.14), B=(184.875, 13.060))
STROKE = dict(W=2.70, B=2.40)
CAD = dict(W=dict(floor=16.755, land=20.055, head=0.60, top=21.475, tube_top=None),
           B=dict(floor=14.282, land=17.282, head=0.60, top=18.082, tube_top=17.882))
TI_ALLOW = dict(W=0.60, B=1.000)
FLAT = dict(W=dict(half=1.50, y=1.48), B=dict(half=2.90, y=1.47))


def emit(s):
    LINES.append(s)
    print(s, flush=True)


pf = lambda ok: "PASS" if ok else "FAIL"
neg = lambda failed: "NEGATIVE CONTROL OK" if failed else "NEGATIVE CONTROL BROKEN"


def mf(p):
    t = trimesh.load(p)
    return md.Manifold(md.Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))


def body(name, kind):
    return mf(BODY / ("%s-%s__body.stl" % (name, kind)))


# ------------------------------------------------------------------ CAD assembly fits
emit("# N13 step 4 gates (g4), run %s" % OUT.name)
for nm in ("WR", "WL", "BR", "BL"):
    g = nm[0]
    tube, cap, rod, frk = body(nm, "tube"), body(nm, "cap"), body(nm, "rod"), body(nm, "fork")
    s = STROKE[g]
    v = {}
    v["rod/tube compressed"] = (rod ^ tube).volume()
    v["rod/tube extended"] = (rod.translate((0, 0, -s)) ^ tube).volume()
    v["rod/cap"] = (rod ^ cap).volume()
    v["cap/tube"] = (cap ^ tube).volume()
    v["fork/tube compressed"] = (frk ^ tube).volume()
    v["fork/rod (pin)"] = (frk ^ rod).volume()
    over = (rod.translate((0, 0, -(s + 0.05))) ^ tube).volume()
    stop_ok = over > 1e-4
    def depth(a, b):
        m = (a ^ b)
        if m.volume() < 1e-9:
            return 0.0
        bb = np.array(m.bounding_box()).reshape(2, 3)
        return float(min(bb[1] - bb[0]))
    dd = {"rod/tube compressed": depth(rod, tube), "rod/tube extended": depth(rod.translate((0, 0, -s)), tube),
          "rod/cap": depth(rod, cap), "cap/tube": depth(cap, tube), "fork/tube": depth(frk, tube), "fork/rod": depth(frk, rod)}
    emit("GATE G-ASM %s CAD fits: overlap vol (mm3) %s; overlap depth (mm) %s; pass = depth <= 0.002 (coincident seat face) -> %s" % (
        nm, ", ".join("%s %.5f" % kv for kv in v.items()), ", ".join("%s %.4f" % kv for kv in dd.items()),
        pf(max(dd.values()) <= 0.002)))
    od = depth(rod.translate((0, 0, -(s + 0.05))), tube)
    emit("CONTROL G-ASM %s rod driven %.2f (stroke + 0.05): head/floor overlap %.4f mm3, depth %.4f -> %s" % (
        nm, s + 0.05, over, od, neg(od > 0.002)))
    pk = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n13/gear/s1/pocket_%s_b20.stl" % nm)
    if g == "B":
        ptk = mf(pk)
        out_v = (tube - ptk).volume() + (cap - ptk).volume()
        out_above = ((tube + cap) ^ md.Manifold.cube((40, 40, 20)).translate((AX[g][0] - 20, -20 if nm[1] == "L" else 0, 11.3)) - ptk).volume()
        emit("GATE G-INSERT-CAD %s tube+cap above Z 11.3 outside the b20 pocket solid: %.5f mm3 -> %s (pocket = 0.10/side over "
             "the tube section; the skin-cut lower face is read on P1F)" % (nm, out_above, pf(out_above < 1e-3)))
        sh_ = (tube.translate((0, 0.15 if nm[1] == "R" else -0.15, 0)) ^ md.Manifold.cube((40, 40, 20)).translate(
            (AX[g][0] - 20, -20 if nm[1] == "L" else 0, 11.3)) - ptk).volume()
        emit("CONTROL G-INSERT-CAD %s tube 0.15 outboard: %.4f mm3 outside -> %s" % (nm, sh_, neg(sh_ >= 1e-3)))

# ------------------------------------------------------------------ deposits
P = json.loads((OUT / "parts.json").read_text())["parts"]
dep = SL.read_round(OUT)
pickle.dump(dep, open(OUT / "deposits.pkl", "wb"))
part = {(q["plate"], q["name"]): q for q in P}
tot = [0.0, 0.0, 0]


def hms(s):
    t = 0
    for v, u in re.findall(r"(\d+)\s*([dhms])", s):
        t += int(v) * dict(d=86400, h=3600, m=60, s=1)[u]
    return t


for pl in [k for k in ("G1W", "G1A", "P0", "P0W", "P0A", "C1") if k in dep]:
    stt = dep[pl]["stats"]
    g = sum(float(x) for x in (stt["grams"] or "0").split(","))
    emit("PLATE %s time %s grams %.2f changes %s (M620 %d) gcode sha256 %s" % (pl, stt["time"], g, stt["changes"],
                                                                             stt["tool_changes_counted"], dep[pl]["sha"]))
    if pl != "C1":
        tot[0] += hms(stt["time"]); tot[1] += g; tot[2] += int(stt["changes"] or stt["tool_changes_counted"])
cap_ok = tot[0] <= 4 * 3600 + 15 * 60 and tot[1] <= 48.0 and tot[2] <= 95
emit("GATE G-CAP-GEAR %s %d:%02d:%02d / %.2f g / %d changes (<= 4:15:00 / 48 g / 95) -> %s" % ("+".join(k for k in dep if k != "C1"),
    tot[0] // 3600, tot[0] % 3600 // 60, tot[0] % 60, tot[1], tot[2], pf(cap_ok)))


def layers_of(plate, name):
    return dep[plate]["layers"].get(name, {})


def to_print(q, xyz):
    M = np.linalg.inv(np.array(q["print_to_body"]))
    p = M @ np.r_[xyz, 1.0]
    return p[:3]


def probe_run(plate, name, local, z_body):
    """deposited layers (z top, h) that contain the body point (axis + local, z_body)"""
    q = part[(plate, name)]
    g = name[0]
    hand = 1 if name[1] == "R" else -1
    pts = to_print(q, np.array([AX[g][0] + local[0], hand * AX[g][1] + hand * local[1], z_body]))
    hit = sorted(k for k, poly in layers_of(plate, name).items() if poly.contains(Point(pts[0], pts[1])))
    return hit, pts


def run_top(hit, zp):
    """top of the contiguous solid run of layers containing print height zp"""
    hs = sorted(hit)
    i = [k for k, (z, h) in enumerate(hs) if z - h - 1e-6 <= zp <= z + 1e-6]
    if not i:
        return float("nan")
    k = i[0]
    while k + 1 < len(hs) and abs((hs[k + 1][0] - hs[k + 1][1]) - hs[k][0]) < 0.02:
        k += 1
    return hs[k][0]


def contiguous_top(hit):
    """top Z of the contiguous run of layers starting at the bed"""
    top = 0.0
    for z, h in hit:
        if abs((z - h) - top) < 0.02:
            top = z
        else:
            break
    return top


res = {}
for nm in ("WR", "WL", "BR", "BL"):
    g = nm[0]
    c = CAD[g]
    pr = (1.5, 0.0) if g == "W" else (2.5, 0.0)
    # tube floor: W upright (floor = top of the bed-contiguous run at the probe); B inverted (floor = first layer bottom)
    hit, _ = probe_run("G1W", nm + "-tube", pr, c["floor"] - 0.3)
    if g == "W":
        floor = 7.674 + run_top(hit, c["floor"] - 0.3 - 7.674)
    else:
        floor = c["tube_top"] - (min(z - h for z, h in hit) if hit else float("nan"))
    hit, _ = probe_run("G1W", nm + "-cap", pr, c["land"] + 0.1)
    land = c["top"] - contiguous_top(hit)
    hit, _ = probe_run("G1A", nm + "-rod", pr, c["land"] - 0.1)
    hh = contiguous_top(hit)
    st = land - hh - floor
    res[nm] = dict(floor=floor, land=land, head=hh, stroke=st)
    emit("GATE G-STROKE %s deposited: floor %.3f, cap land %.3f, head %.3f -> stroke %.3f (%.2f +- 0.15) -> %s" % (
        nm, floor, land, hh, st, STROKE[g], pf(abs(st - STROKE[g]) <= 0.15)))
    if g == "B":
        emit("CONTROL G-STROKE %s cap land read 0.20 low (spacer): %.3f -> %s" % (nm, st - 0.20, neg(abs(st - 0.20 - STROKE[g]) > 0.15)))
    else:   # amend5 C3.1: 'land 0.20 low' retired for W (compliant variant); same defect, opposite sign
        emit("RETIRED CONTROL G-STROKE %s cap land 0.20 low (amend5 C3.1, compliant variant): %.3f" % (nm, st - 0.20))
        emit("CONTROL G-STROKE %s cap land 0.20 high: %.3f -> %s" % (nm, st + 0.20, neg(abs(st + 0.20 - STROKE[g]) > 0.15)))
_r2 = OUT.parent.parent / "g4/run2/gate-lines-g4.txt"
if _r2.exists():
    _l = [x for x in _r2.read_text().splitlines() if x.startswith("GATE CAP")]
    emit("CONTROL G-CAP-GEAR run2 single P0 (%s) -> %s" % (_l[0][9:] if _l else "n/a", neg(bool(_l) and _l[0].endswith("FAIL"))))
emit("GATE G-STROKE N12-candidate: N12 legs static (one-piece upper/lower glued), stroke 0.000 -> FAIL")


def ring_sections(plate, name, zlo, zhi):
    """per deposited layer of a tube in body Z [zlo, zhi]: (outer polygon, hole containing the axis)"""
    q = part[(plate, name)]
    g = name[0]
    hand = 1 if name[1] == "R" else -1
    axp = to_print(q, np.array([AX[g][0], hand * AX[g][1], 10.0]))[:2]
    M = np.array(q["print_to_body"])
    out = []
    for (z, h), poly in layers_of(plate, name).items():
        zb = (M @ np.r_[axp, z - h / 2, 1.0])[2]
        if not (zlo <= zb <= zhi):
            continue
        for gm in getattr(poly, "geoms", [poly]):
            for ir in gm.interiors:
                hp = sh.Polygon(ir)
                if hp.contains(Point(axp)):
                    out.append((zb, gm, hp, axp))
    return out


def min_wall(gm, hp):
    ext = gm.exterior
    pts = [hp.exterior.interpolate(d) for d in np.arange(0, hp.exterior.length, 0.05)]
    return min(ext.distance(p) for p in pts)


def head_section(name):
    q = part[("G1A", name + "-rod")]
    best = None
    for (z, h), poly in layers_of("G1A", name + "-rod").items():
        if z <= 0.60 + 1e-6 and z - h >= 0.15:
            if best is None or poly.area > best.area:
                best = poly
    return best


for nm in ("WR", "WL", "BR", "BL"):
    g = nm[0]
    c = CAD[g]
    ch = ring_sections("G1W", nm + "-tube", c["floor"] + 0.30, c["land"] - 0.10)
    bo = ring_sections("G1W", nm + "-tube", c["floor"] - 1.20, c["floor"] - 0.15)
    bw = ring_sections("G1W", nm + "-tube", 8.2, c["floor"] - 0.15)
    hd = head_section(nm)
    hb = hd.minimum_rotated_rectangle
    ex = np.array(hb.exterior.coords)[:4]
    e = sorted(np.linalg.norm(ex[1:] - ex[:-1], axis=1))
    hL, hW = e[-1], e[0]
    gaps_y, gaps_x, walls, bores = [], [], [], []
    for zb, gm, hp, axp in ch:
        r = hp.minimum_rotated_rectangle
        ee = sorted(np.linalg.norm(np.array(r.exterior.coords)[1:5] - np.array(r.exterior.coords)[0:4], axis=1))
        gaps_y.append((ee[0] - hW) / 2); gaps_x.append((ee[-1] - hL) / 2)
        walls.append(min_wall(gm, hp))
    for zb, gm, hp, axp in bo:
        b = hp.bounds
        bores.append(min(b[2] - b[0], b[3] - b[1]))
    for zb, gm, hp, axp in bw:
        walls.append(min_wall(gm, hp))
    rq = [poly for (z, h), poly in layers_of("G1A", nm + "-rod").items() if z > 1.5 and z < 6.0]
    rd = max(max(p.bounds[2] - p.bounds[0], p.bounds[3] - p.bounds[1]) for p in rq)
    tg = (min(bores) - rd) / 2 if bores else float("nan")
    emit("GATE G-WALL-S %s rod/throat running gap deposited: throat min %.3f, rod max %.3f -> %.3f (>= 0.12) -> %s" % (
        nm, min(bores), rd, tg, pf(tg >= 0.12)))
    emit("CONTROL G-WALL-S %s rod/throat with the CAD throat 0.20 smaller: %.3f -> %s" % (nm, tg - 0.10, neg(tg - 0.10 < 0.12)))
    res[nm].update(rod_dep=rd, throat_min=min(bores), throat_gap=tg)
    gy, gx = min(gaps_y), min(gaps_x)
    wmin = min(walls)
    throat = max(bores) if bores else float("nan")
    capture = (hL - throat) / 2 - max(gaps_x)
    res[nm].update(head=[hL, hW], gap_y=gy, gap_x=gx, gap_y_max=max(gaps_y), wall=wmin, throat=throat, capture=capture,
                   n_chamber_layers=len(ch), n_bore_layers=len(bo))
    emit("GATE G-WALL-S %s deposited: chamber layers %d, bore layers %d; running gap min %.3f (Y) / %.3f (X) (>= 0.12) %s; "
         "wall min %.3f (>= 0.45) %s -> %s" % (nm, len(ch), len(bo), gy, gx, pf(min(gy, gx) >= 0.12), wmin,
                                              pf(wmin >= 0.45), pf(min(gy, gx) >= 0.12 and wmin >= 0.45)))
    emit("CONTROL G-WALL-S %s wall thinned 0.15 on the deposit: %.3f -> %s" % (nm, wmin - 0.15, neg(wmin - 0.15 < 0.45)))
    emit("CONTROL G-WALL-S %s head grown 0.10/side (gap - 0.10): %.3f -> %s" % (nm, min(gy, gx) - 0.10,
                                                                               neg(min(gy, gx) - 0.10 < 0.12)))
    emit("GATE G-RETAIN %s deposited: head %.3f x %.3f, throat %.3f, gap X max %.3f -> capture %.3f (>= 0.20) -> %s" % (
        nm, hL, hW, throat, max(gaps_x), capture, pf(capture >= 0.20)))
    c1 = (hW - throat) / 2 - max(gaps_x)
    emit("CONTROL G-RETAIN %s capture across the head width (round-head equivalent): %.3f -> %s" % (nm, c1, neg(c1 < 0.20)))
emit("GATE G-WALL-S / G-RETAIN N12-candidate: no tube, no captive head -> FAIL")

# ------------------------------------------------------------------ theta_install tube half (per-layer datum-flat read)
for nm in ("WR", "WL", "BR", "BL"):
    g = nm[0]
    q = part[("G1W", nm + "-tube")]
    hand = 1 if nm[1] == "R" else -1
    M = np.array(q["print_to_body"])
    zlo = 11.40 if g == "B" else 15.80 + 1.07
    zhi = (17.80 if g == "B" else 20.90)
    angs = []
    for (z, h), poly in layers_of("G1W", nm + "-tube").items():
        for gm in getattr(poly, "geoms", [poly]):
            P3 = np.c_[np.asarray(gm.exterior.coords), np.full(len(gm.exterior.coords), z - h / 2), np.ones(len(gm.exterior.coords))]
            Bp = (M @ P3.T).T[:, :3]
            zb = Bp[0, 2]
            if not (zlo <= zb <= zhi):
                continue
            # resample the exterior 0.05 and keep the inboard long flat (local y ~ -FLAT y), straight |x| <= half
            ls = gm.exterior
            pts = np.array([ls.interpolate(d).coords[0] for d in np.arange(0, ls.length, 0.05)])
            Q = (M @ np.c_[pts, np.full(len(pts), z - h / 2), np.ones(len(pts))].T).T
            lx, ly = Q[:, 0] - AX[g][0], hand * (Q[:, 1] - hand * AX[g][1])
            sel = (np.abs(lx) <= FLAT[g]["half"]) & (np.abs(ly + FLAT[g]["y"]) < 0.20)
            if sel.sum() < 10:
                continue
            k = np.polyfit(lx[sel], ly[sel], 1)[0]
            angs.append(math.degrees(math.atan(k)))
    th = max(abs(a) for a in angs) if angs else float("nan")
    sp = (max(angs) - min(angs)) if angs else float("nan")
    res[nm].update(theta_tube=th, theta_tube_spread=sp, theta_layers=len(angs), theta_tube_angles=angs)
    emit("READ theta_install %s tube half (G1W, %d layers, inboard flat |x| <= %.2f): max |angle| %.3f deg, spread %.3f; "
         "allowance %.3f -> tube half %s; pocket half (P1F G-code) PENDING -> G-YAW final PENDING" % (
             nm, len(angs), FLAT[g]["half"], th, sp, TI_ALLOW[g], pf(th <= TI_ALLOW[g])))
    sk = math.degrees(math.atan(0.11 / 5.82)) if g == "B" else math.degrees(math.atan(0.11 / 3.0))
    emit("CONTROL theta_install %s synthetic 0.11 end-to-end skew of the flat: %.3f -> %s" % (nm, th + sk, neg(th + sk > TI_ALLOW[g])))
emit("GATE G-YAW N12-candidate: static leg, no slider -> FAIL")
(OUT / "g4-gates.json").write_text(json.dumps(res, indent=1, default=float))
(OUT / "gate-lines-g4.txt").write_text("\n".join(LINES) + "\n")
