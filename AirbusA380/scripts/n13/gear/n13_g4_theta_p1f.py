#!/usr/bin/env python3
"""theta_install pocket half on the P1F G-code (handoff-B v6-final reader_spec) + combination with the G1W tube half.
Per P1F layer with body Z in [11.594, 18.082]: deposited material = union of extrusion capsules near the pocket; the pocket void is
the hole containing the B axis; its INBOARD long flat (local -y, |x| <= 2.900) is line-fitted (boundary resampled 0.05).
theta_install = max over (tube layer, pocket layer) of |tube angle - pocket angle|  <= 1.000 deg.
Controls: synthetic 0.11 end-to-end skew of the pocket flat over 5.82 (must FAIL); N12 P1F as candidate (no keyed pocket: no
flat found -> FAIL). usage: n13_g4_theta_p1f.py G4OUT P1F.gcode.3mf [N12.gcode.3mf]"""
import collections
import json
import math
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
import shapely as sh
from shapely.geometry import Point, box as sbox

OUT = Path(sys.argv[1]); P1F = sys.argv[2]; N12 = sys.argv[3] if len(sys.argv) > 3 else None
RR = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
pl = json.load(open(RR / "n10/air/a2/b15/f139c/a0-spec.json"))["place"]["fore"]
RB = np.array(pl["bed_rot_body_to_bed"]); OFF = np.array(pl["bed_offset"])
AXB = {"BR": (184.875, 13.060), "BL": (184.875, -13.060)}
HALF, YF, ZLO, ZHI, ALLOW = 2.900, 1.57, 11.594, 18.082, 1.000
NUM = re.compile(r"([XYEIJ])(-?\d*\.?\d+)")
to_bed = lambda b: np.asarray(b) @ RB + OFF
to_body_xy = lambda xy, zb: (np.c_[xy, np.full(len(xy), zb + OFF[2])] - OFF) @ RB.T
LINES = []


def emit(s):
    LINES.append(s); print(s, flush=True)


def read(p3):
    ctr = {h: to_bed([AXB[h][0], AXB[h][1], 15.0])[:2] for h in AXB}
    L = collections.defaultdict(lambda: collections.defaultdict(list))
    g = zipfile.ZipFile(p3).read("Metadata/plate_1.gcode").decode(errors="ignore")
    z = h = w = 0.0; x = y = 0.0; feat = ""
    for l in g.splitlines():
        if l.startswith("; Z_HEIGHT:"): z = float(l.split(":")[1]); continue
        if l.startswith("; LAYER_HEIGHT:"): h = float(l.split(":")[1]); continue
        if l.startswith("; LINE_WIDTH:"): w = float(l.split(":")[1]); continue
        if l.startswith("; FEATURE:"): feat = l.split(":", 1)[1].strip().lower(); continue
        if not l.startswith(("G1 ", "G0 ", "G2 ", "G3 ")): continue
        c = l.split(";")[0]; v = dict((k, float(q)) for k, q in NUM.findall(c))
        nx, ny = v.get("X", x), v.get("Y", y)
        zb = z - h / 2 - OFF[2]
        if v.get("E", 0) > 0 and (nx != x or ny != y) and ZLO - 0.2 <= zb <= ZHI + 0.2 and "support" not in feat:
            for hh, cc in ctr.items():
                if max(abs(x - cc[0]), abs(y - cc[1])) < 9 or max(abs(nx - cc[0]), abs(ny - cc[1])) < 9:
                    if c[:2] in ("G2", "G3"):
                        cx, cy = x + v.get("I", 0), y + v.get("J", 0); r = math.hypot(x - cx, y - cy)
                        a0, a1 = math.atan2(y - cy, x - cx), math.atan2(ny - cy, nx - cx); sg = -1 if c[:2] == "G2" else 1
                        sw = ((a1 - a0) * sg) % (2 * math.pi) or 2 * math.pi; n = max(2, int(math.ceil(sw * r / 0.05)) + 1)
                        th = a0 + sg * np.linspace(0, sw, n); pts = np.c_[cx + r * np.cos(th), cy + r * np.sin(th)]
                    else:
                        pts = np.array([[x, y], [nx, ny]])
                    L[hh][(round(zb, 4), w)].append(pts)
        x, y = nx, ny
    return L


def n_layers(L, hand):
    return len({zb for (zb, w) in L[hand] if ZLO <= zb <= ZHI})


def pocket_angles(L, hand, skew=0.0):
    sgn = 1 if hand[1] == "R" else -1
    ax = np.array(AXB[hand]); out = []
    layers = collections.defaultdict(list)
    for (zb, w), paths in L[hand].items():
        layers[zb] += [sh.buffer(sh.LineString(p), w / 2, quad_segs=8) for p in paths if len(p) > 1]
    for zb in sorted(layers):
        if not (ZLO <= zb <= ZHI):
            continue
        U = sh.union_all(layers[zb])
        axb = to_bed([ax[0], ax[1], zb])[:2]
        hole = None
        for gm in getattr(U, "geoms", [U]):
            for ir in gm.interiors:
                hp = sh.Polygon(ir)
                if hp.contains(Point(axb)):
                    hole = hp
        if hole is None:
            continue
        ls = hole.exterior
        pts = np.array([ls.interpolate(d).coords[0] for d in np.arange(0, ls.length, 0.05)])
        B = to_body_xy(pts, zb)
        lx, ly = B[:, 0] - ax[0], sgn * (B[:, 1] - ax[1])
        sel = (np.abs(lx) <= HALF) & (np.abs(ly + YF) < 0.20)
        if sel.sum() < 10:
            continue
        ly2 = ly + skew * (lx + HALF) / (2 * HALF)
        out.append((zb, math.degrees(math.atan(np.polyfit(lx[sel], ly2[sel], 1)[0]))))
    return out


g4 = json.loads((OUT / "g4-gates.json").read_text())
emit("# theta_install pocket half on P1F %s" % P1F)
L = read(P1F)
res = {}
for h in ("BR", "BL"):
    pk = pocket_angles(L, h)
    ta = g4[h]["theta_tube_angles"]
    pa = [a for _, a in pk]
    if not pa:
        emit("GATE G-YAW theta_install %s: no pocket flat found on P1F -> FAIL (fallback d9 1.166 -> FAIL)" % h); continue
    th = max(max(ta) - min(pa), max(pa) - min(ta))
    nl = n_layers(L, h)
    emit("GATE G-YAW reader coverage %s (reader_spec: every layer Z 11.594-18.082): flat read on %d of %d layers -> %s" % (
        h, len(pa), nl, "PASS" if len(pa) == nl else "FAIL"))
    res[h] = dict(pocket_layers=len(pa), pocket_min=min(pa), pocket_max=max(pa), tube_min=min(ta), tube_max=max(ta), theta_install=th)
    emit("GATE G-YAW theta_install %s: tube %d layers [%.3f, %.3f], pocket %d layers (Z %.2f-%.2f) [%.3f, %.3f] deg -> "
         "theta_install %.3f (<= %.3f) -> theta_free 3.640 + %.3f = %.3f (<= 4.640) -> %s" % (
             h, len(ta), min(ta), max(ta), len(pa), pk[0][0], pk[-1][0], min(pa), max(pa), th, ALLOW, th, 3.640 + th,
             "PASS" if th <= ALLOW else "FAIL"))
    pk2 = [a for _, a in pocket_angles(L, h, skew=0.11)]
    th2 = max(max(ta) - min(pk2), max(pk2) - min(ta))
    emit("CONTROL G-YAW %s pocket flat skewed 0.11 end-to-end over 5.80: theta_install %.3f -> %s" % (
        h, th2, "NEGATIVE CONTROL OK" if th2 > ALLOW else "NEGATIVE CONTROL BROKEN"))
if N12:
    Ln = read(N12)
    for h in ("BR", "BL"):
        pn = pocket_angles(Ln, h)
        a = [q for _, q in pn]
        nl = n_layers(Ln, h)
        emit("CONTROL G-YAW N12-as-candidate %s reader coverage: flat read on %d of %d layers -> %s" % (
            h, len(pn), nl, "FAIL -> NEGATIVE CONTROL OK" if len(pn) < nl else "PASS -> NEGATIVE CONTROL BROKEN"))
        emit("CONTROL G-YAW N12-as-candidate %s (pocket reader on the N12 P1F): inboard-flat layers found %d%s -> %s" % (
            h, len(pn), (" Z %.2f-%.2f angles [%.3f, %.3f]" % (pn[0][0], pn[-1][0], min(a), max(a))) if pn else "",
            "no keyed pocket -> FAIL -> NEGATIVE CONTROL OK" if not pn else "flat found in the N12 socket -> NEGATIVE CONTROL BROKEN"))
(OUT / "theta-p1f.json").write_text(json.dumps(res, indent=1))
(OUT / "gate-lines-theta-p1f.txt").write_text("\n".join(LINES) + "\n")
