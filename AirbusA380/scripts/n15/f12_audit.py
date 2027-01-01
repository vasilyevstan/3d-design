#!/usr/bin/env python3
"""N15 F12 audit (A12): the measured F12 items on the exact G1 files, in the print orientation, plus the F12 checklist
read from the gate logs. Gate lines (CAD = the published G1 STLs, which G-SOURCE proves equal to the G1 3MF parts):
  F12-THIN    no functional feature < 0.45 wide: per unit (white+charcoal+alloy union, stock excluded - it is removed),
              per 0.12 course (section at course mid-height), residue = S - opening(S, r 0.225); residue not covered by
              the opening of the course below or above (a surface course over a wider course is not a feature);
              a component counts when area >= 0.02 mm2 and it reaches >= 0.20 from the opened section. Need 0.
  F12-PLATE   no horizontal plate thinner than 0.45 (4 courses): region whose column starts at course k (nothing under it
              in course k-1, k > 0) and is air at course k+3, opened by r 0.225; components >= 0.05 mm2. Need 0.
  F12-ENGRAVE no engraving with either in-plane dimension < 0.30: per connected section component C,
              closing(C, r 0.15) - C (grooves and holes < 0.30 wide inside one body; the gap between two bodies is a
              joint clearance, gated by G-SWING/G-EYE, not an engraving); components >= 0.01 mm2 whose long side
              >= 0.20. Need 0. The rim dish, the only designed engraving, is gated deposited by G-RIM (dish >= 0.30).
  F12-CHEEK   no cheek thicker than 0.78: mains, courses inside BEAM_Z, u inside the slot (|u| <= SLOT_U - 0.10), the
              material run along v that starts at the slot face (|v| 1.04): max <= 0.785.
  F12-SLOTS   4 slots, no fifth colour: G1 tools {0,1,2} and the kit slots {1,2,3,4} (budget log F13-KIT line).
  F12-LIST    the F12 forbid list, read from the named gate lines (each must be PASS).
Controls (must FAIL): C-F12-FIN0.40 (a 0.40 x 1.00 x 1.20 fin on the WR leg), C-F12-PLATE0.36 (a 1.2 x 1.2 x 0.36
plate cantilevered off the WR leg), C-F12-GROOVE0.20 (a 0.20 x 1.0 x 0.6 slot cut into the WR leg),
C-F12-CHEEK0.80 (the WR cheek outer face moved out 0.02), C-F12-LIST (one forbid-list gate line flipped to FAIL).
usage: f12_audit.py LAYOUT KIT_BUDGET_LOG --log F"""
import sys, re, json, argparse
from pathlib import Path
import numpy as np
import trimesh
import shapely
from shapely.geometry import box, Polygon, MultiPolygon
from shapely.ops import unary_union
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common_a380 import gate, ctl, info, LOGF  # noqa: E402

B = Path(__file__).resolve().parents[2]
SLOT_U, CHEEK, BEAM_Z = 2.40, (1.04, 1.82), (1.66, 4.30)
DZ = 0.12


def polys(g):
    if g is None or g.is_empty: return []
    if isinstance(g, Polygon): return [g]
    return [q for q in getattr(g, "geoms", []) if isinstance(q, Polygon) and not q.is_empty]


def load_unit(lay, unit):
    T = None
    for u in json.loads((lay / "layout.json").read_text())["units"]:
        if u["unit"] == unit: T = np.asarray(u["vols"][0]["translate"], float)
    ms = []
    for c in ("white", "charcoal", "alloy"):
        p = lay / "stl" / ("%s__%s.stl" % (unit, c))
        if p.exists():
            m = trimesh.load(p, force="mesh"); m.apply_translation(-T); ms.append(m)
    return ms, T


def sections(ms, zs):
    out = [[] for _ in zs]
    for m in ms:
        secs = m.section_multiplane(plane_origin=[0, 0, 0], plane_normal=[0, 0, 1], heights=list(zs))
        for i, s in enumerate(secs):
            if s is None: continue
            out[i] += [Polygon(p.exterior.coords, [h.coords for h in p.interiors]) for p in s.polygons_full]
    return [unary_union([p.buffer(0) for p in o]).buffer(0) if o else Polygon() for o in out]


def opening(S, r): return S.buffer(-r, quad_segs=8).buffer(r, quad_segs=8)


def audit(S, zs, edits=None):
    """S: list of course sections. Returns (thin, plate, engrave) finding lists."""
    thin, plate, eng = [], [], []
    O = [opening(s, 0.225) for s in S]
    n = len(S)
    for k in range(n):
        s = S[k]
        if s.is_empty: continue
        R = s.difference(O[k])
        cov = unary_union([O[j] for j in (k - 1, k + 1) if 0 <= j < n]).buffer(0.01)
        R = R.difference(cov)
        for q in polys(R):
            if q.area < 0.02: continue
            reach = max(O[k].distance(shapely.Point(xy)) for xy in q.exterior.coords) if not O[k].is_empty else 9.0
            if reach >= 0.20:
                thin.append(dict(z=round(zs[k], 3), area=round(q.area, 4), reach=round(reach, 3), bounds=[round(b, 3) for b in q.bounds]))
        if k > 0 and k + 3 < n:
            P = s.difference(S[k - 1].buffer(0.05)).difference(S[k + 3].buffer(0.05))
            for q in polys(opening(P, 0.225)):
                if q.area >= 0.05: plate.append(dict(z=round(zs[k], 3), area=round(q.area, 4), bounds=[round(b, 3) for b in q.bounds]))
        for C in polys(s):
            N = C.buffer(0.15, quad_segs=8).buffer(-0.15, quad_segs=8).difference(C)
            for q in polys(N):
                if q.area < 0.01: continue
                mr = q.minimum_rotated_rectangle; xy = np.asarray(mr.exterior.coords)[:4]
                L = max(np.hypot(*(xy[1] - xy[0])), np.hypot(*(xy[2] - xy[1])))
                if L >= 0.20: eng.append(dict(z=round(zs[k], 3), area=round(q.area, 4), long=round(float(L), 3), bounds=[round(b, 3) for b in q.bounds]))
    return thin, plate, eng


def cheek(S, zs):
    worst = (0.0, None)
    for k, z in enumerate(zs):
        if not (BEAM_Z[0] + 0.06 <= z <= BEAM_Z[1] - 0.06): continue
        for u in np.arange(-SLOT_U + 0.10, SLOT_U - 0.10 + 1e-9, 0.05):
            for sg in (1, -1):
                ln = shapely.LineString([(u, sg * (CHEEK[0] - 0.02)), (u, sg * 2.6)])
                g = S[k].intersection(ln)
                for seg in [q for q in getattr(g, "geoms", [g]) if q.geom_type == "LineString" and q.length > 1e-6]:
                    vv = sorted(abs(c[1]) for c in seg.coords)
                    if vv[0] <= CHEEK[0] + 0.02:
                        t = vv[-1] - max(vv[0], CHEEK[0])
                        if t > worst[0]: worst = (t, (round(float(u), 2), sg, round(z, 3), round(vv[0], 3), round(vv[-1], 3)))
    return worst


FORBID = [  # (F12 item, log file relative to n15/build, regex that must match a PASS line)
    ("no sliding oleos/springs/telescopic chambers; one leg body + one truck body per main", "gear/run5/lay_a3/paths-gear.log", r"^GATE G-COMP\[G1\] WR PASS"),
    ("(same) WL", "gear/run5/lay_a3/paths-gear.log", r"^GATE G-COMP\[G1\] WL PASS"),
    ("(same) BR", "gear/run5/lay_a3/paths-gear.log", r"^GATE G-COMP\[G1\] BR PASS"),
    ("(same) BL", "gear/run5/lay_a3/paths-gear.log", r"^GATE G-COMP\[G1\] BL PASS"),
    ("no wire pins / separate caps: pin integral, closed cheek to cheek (CAD)", "gear/run5/run_a3/gates_cad.log", r"^GATE G-COMP WR PASS.*pin closed cheek-to-cheek True"),
    ("no rolling wheels / no through-axle (designed pivot only in the slot)", "gear/run5/lay_a3/paths-gear.log", r"^GATE G-SWING\[G1\] WR PASS"),
    ("no colour islands on hidden faces / no slot-4 roads (G1 WR)", "gear/run5/lay_a3/paths-gear.log", r"^GATE G-COLOUR\[G1\] WR PASS.*slot-4 roads 0"),
    ("(same) BR", "gear/run5/lay_a3/paths-gear.log", r"^GATE G-COLOUR\[G1\] BR PASS.*slot-4 roads 0"),
    ("(same) N", "gear/run5/lay_a3/paths-gear.log", r"^GATE G-COLOUR\[G1\] N PASS"),
    ("rim dish engraving >= 0.30 deposited (22/22)", "gear/run5/lay_a3/paths-gear.log", r"^GATE G-RIM\[G1\] WR PASS"),
    ("no change to STAND, P1A, P2, P3 (byte identity to kit-n12)", "kit/byteid-n15.log", r"^GATE BYTE-ID .*\['P1A', 'P2', 'P3', 'STAND'\] -> PASS"),
    ("no N13/N14 body pockets; nose edits inside the nose box only", "p1f/nose1-a3/nose-gates.log", r"^GATE G-LOCAL-N PASS"),
    ("no owner-facing control parts: kit inventory is the 6 named plates", "kit/kit-gates-n15.log", r"^GATE K-ROLES .* -> PASS"),
    ("no fifth colour (kit)", "kit/budget-n15.log", r"^GATE F13-KIT PASS: .*slots \[1, 2, 3, 4\]"),
    ("no 747 hang angles (W hang window +5..+12 world, CAD)", "gear/run5/run_a3/gates_cad.log", r"^GATE G-HANG WR PASS"),
    ("(same) B", "gear/run5/run_a3/gates_cad.log", r"^GATE G-HANG BR PASS"),
]


def forbid_list(flip=None):
    bad = []
    for i, (what, f, rx) in enumerate(FORBID):
        p = B / f
        lines = p.read_text().splitlines() if p.exists() else []
        hit = [l for l in lines if re.search(rx, l)]
        if flip == i: hit = []
        info("  F12-LIST %-78s %s: %s" % (what[:78], f, (hit[0][:110] if hit else "NO PASS LINE")))
        if not hit: bad.append(what)
    return bad


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("layout"); ap.add_argument("--log"); ap.add_argument("--no-controls", action="store_true")
    a = ap.parse_args(); lay = Path(a.layout).resolve()
    if a.log: LOGF[0] = a.log; open(a.log, "w").close()
    keep = {}
    tot = dict(thin=[], plate=[], eng=[])
    for unit in ("WR", "WL", "BR", "BL", "N"):
        ms, T = load_unit(lay, unit)
        zmax = max(m.bounds[1][2] for m in ms)
        zs = np.round(np.arange(0.14, zmax, DZ), 3)
        S = sections(ms, zs)
        th, pl, en = audit(S, zs)
        info("%s: %d courses; thin %d %s; plate %d %s; engrave %d %s" % (unit, len(zs), len(th), th[:3], len(pl), pl[:3], len(en), en[:3]))
        tot["thin"] += [(unit, x) for x in th]; tot["plate"] += [(unit, x) for x in pl]; tot["eng"] += [(unit, x) for x in en]
        if unit in ("WR", "WL", "BR", "BL"):
            c = cheek(S, zs); keep.setdefault("cheek", []).append((unit, c))
        if unit == "WR": keep["WR"] = (ms, zs, S)
    gate("F12-THIN", not tot["thin"], "functional features < 0.45 (opening r 0.225, uncovered, area >= 0.02, reach >= 0.20), 5 units: %d %s" % (len(tot["thin"]), tot["thin"][:4]))
    gate("F12-PLATE", not tot["plate"], "horizontal plates < 4 courses (0.48) opened r 0.225, area >= 0.05: %d %s" % (len(tot["plate"]), tot["plate"][:4]))
    gate("F12-ENGRAVE", not tot["eng"], "in-body grooves/holes < 0.30 (closing r 0.15, area >= 0.01, long side >= 0.20): %d %s" % (len(tot["eng"]), tot["eng"][:4]))
    cw = max(c[1][0] for c in keep["cheek"])
    gate("F12-CHEEK", cw <= 0.785, "max cheek run from the slot face %s (<= 0.78 + 0.005)" % ", ".join("%s %.3f at %s" % (u, c[0], c[1]) for u, c in keep["cheek"]))
    tools = set()
    for l in (B / "kit/budget-n15.log").read_text().splitlines():
        m = re.search(r"^GATE F13-G1 PASS: .*tools (\[[0-9, ]+\])", l)
        if m: tools = set(json.loads(m.group(1)))
    kl = [l for l in (B / "kit/budget-n15.log").read_text().splitlines() if l.startswith("GATE F13-KIT PASS") and "slots [1, 2, 3, 4]" in l]
    gate("F12-SLOTS", tools == {0, 1, 2} and bool(kl), "G1 tools %s (white/charcoal/alloy, stock rides on charcoal), kit %s" % (sorted(tools), kl[0][14:120] if kl else "no F13-KIT PASS line"))
    bad = forbid_list()
    gate("F12-LIST", not bad, "%d forbid-list items each tied to a PASS gate line; missing %s" % (len(FORBID), bad))
    if a.no_controls: sys.exit(0)
    # ------------------------------------------------------------------ controls
    ms, zs, S = keep["WR"]
    leg = max(polys(S[int(len(zs) * 0.8)]), key=lambda g: g.area)   # a leg section high up
    cx, cy = leg.centroid.x, leg.centroid.y; x1 = leg.bounds[2]
    kk = [k for k, z in enumerate(zs) if zs[int(len(zs) * 0.8)] - 0.6 <= z <= zs[int(len(zs) * 0.8)] + 0.6]
    S1 = list(S)
    for k in kk: S1[k] = S[k].union(box(x1 - 0.05, cy - 0.20, x1 + 1.00, cy + 0.20))
    th, _, _ = audit(S1, zs)
    ctl("C-F12-FIN0.40", not th, "a 0.40 x 1.00 x %.2f fin off the WR leg at u %.2f: thin %d %s" % (len(kk) * DZ, x1, len(th), th[:2]))
    k0 = int(len(zs) * 0.8); S2 = list(S)
    for k in (k0, k0 + 1, k0 + 2): S2[k] = S[k].union(box(x1 - 0.05, cy - 0.60, x1 + 1.20, cy + 0.60))
    _, pl, _ = audit(S2, zs)
    ctl("C-F12-PLATE0.36", not pl, "a 1.2 x 1.2 x 0.36 plate cantilevered off the WR leg at z %.2f: plates %d %s" % (zs[k0], len(pl), pl[:2]))
    S3 = list(S)
    for k in kk: S3[k] = S[k].difference(box(cx - 0.10, cy - 0.50, x1 + 0.01, cy + 0.50).intersection(box(cx - 0.10, cy - 0.10, x1 + 0.01, cy + 0.10)))
    _, _, en = audit(S3, zs)
    ctl("C-F12-GROOVE0.20", not en, "a 0.20 wide slot cut into the WR leg to its face: engrave %d %s" % (len(en), en[:2]))
    S4 = list(S)
    for k, z in enumerate(zs):
        if BEAM_Z[0] <= z <= BEAM_Z[1]: S4[k] = S[k].union(box(-SLOT_U + 0.2, CHEEK[1] - 0.10, SLOT_U - 0.2, CHEEK[1] + 0.02))
    c4 = cheek(S4, zs)
    ctl("C-F12-CHEEK0.80", c4[0] <= 0.785, "WR +v cheek outer face moved out 0.02 (to |v| 1.84) over the slot: max cheek %.3f at %s" % c4)
    bad = forbid_list(flip=10)
    ctl("C-F12-LIST", not bad, "BYTE-ID line removed: missing %s" % bad)
