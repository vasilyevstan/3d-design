#!/usr/bin/env python3
"""N13 step 4 plates: body parts (n13_parts.py) -> print poses -> G1W / G1A / P0 / C1 plates.json + parts.json for the N12
slicing chain (n10_g1_slice.py slice_round / read_round). usage: n13_plates.py OUT"""
import hashlib
import json, os
import sys
from pathlib import Path

import numpy as np
import trimesh

OUT = Path(sys.argv[1]).resolve()
E1 = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n12/gear/e1/prod")
P = {q["name"]: q for q in json.loads((E1 / "parts.json").read_text())["parts"]}
BODY = OUT / "stl/body"
TOP = dict(W=dict(tube=None, cap=21.475, rod=20.055), B=dict(tube=17.882, cap=18.082, rod=17.282))
ZG = dict(W=7.674, B=7.527)
WHITE, CHAR, ALLOY = 1, 2, 3
GAP = 4.0


def to_print(name, kind):
    """4x4 body -> print (before placement)"""
    g = name[0]
    if kind == "tube" and g == "W":
        return np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, -ZG["W"]], [0, 0, 0, 1]], float)
    z0 = TOP[g][kind]
    return np.array([[1, 0, 0, 0], [0, -1, 0, 0], [0, 0, -1, z0], [0, 0, 0, 1]], float)   # inverted about X


class Shelf:
    def __init__(self, x0, y0, xmax=250.0):
        self.x, self.y, self.x0, self.xmax, self.h = x0, y0, x0, xmax, 0.0

    def put(self, w, d):
        if self.x + w > self.xmax:
            self.x, self.y, self.h = self.x0, self.y + self.h + GAP, 0.0
        p = (self.x, self.y)
        self.x += w + GAP
        self.h = max(self.h, d)
        return p


def place(t, shelf):
    lo, hi = t.bounds
    px, py = shelf.put(hi[0] - lo[0], hi[1] - lo[1])
    T = np.eye(4)
    T[:3, 3] = [px - lo[0], py - lo[1], -lo[2]]
    return T


plates = {k: [] for k in ("G1W", "G1A", "P0W", "P0A", "C1")}   # amend5 C1: P0 split by colour
parts = []
OBJIX = {}


def add(plate, name, stl, fil, M_body, kind, tag=None):
    t = trimesh.load(stl)
    bb = t.bounds
    key = tag or name                      # colour parts of one printed object share one assemble index (one object)
    ix = OBJIX.setdefault(plate, {})
    if key not in ix:
        ix[key] = len(ix) + 1
    plates[plate].append(dict(path=str(stl), count=1, filaments=[fil], assemble_index=[ix[key]]))
    parts.append(dict(name=tag or name, plate=plate, kind=kind, bbox=np.round(bb, 4).tolist(), stl=str(stl),
                      sha256=hashlib.sha256(Path(stl).read_bytes()).hexdigest(),
                      print_to_body=None if M_body is None else np.round(M_body, 6).tolist(), vol=round(float(t.volume), 4)))


def new_part(name, kind, shelf, plate, fil, prefix=""):
    t = trimesh.load(BODY / ("%s-%s__body.stl" % (name, kind)))
    A = to_print(name, kind)
    t.apply_transform(A)
    T = place(t, shelf)
    t.apply_transform(T)
    if np.linalg.det(A[:3, :3]) < 0:
        t.invert()
    f = OUT / "stl" / ("%s%s-%s__%s.stl" % (prefix, name, kind, "white" if fil == WHITE else "alloy"))
    t.export(f)
    M = np.linalg.inv(T @ A)
    add(plate, "%s-%s" % (name, kind), f, fil, M, kind, tag=prefix + "%s-%s" % (name, kind))
    return M


def fork_part(name, plate, prefix=""):
    M = np.array(P["%s-leg-lower" % name]["maps"]["fixed"], float)      # N12 print -> body (unshifted)
    t = trimesh.load(BODY / ("%s-fork@n12__body.stl" % name))
    t.apply_transform(np.linalg.inv(M))
    f = OUT / "stl" / ("%s%s-fork__alloy.stl" % (prefix, name))
    if not f.exists():
        t.export(f)
    dy = 0.0 if name[0] == "W" else (-0.10 if name[1] == "R" else 0.10)
    S = np.eye(4); S[1, 3] = dy
    add(plate, name + "-fork", f, ALLOY, S @ M, "fork", tag=prefix + name + "-fork")


G8B_SRC = json.loads(os.environ.get("G8B_BOGIE_SRC", "{}"))   # N13 g8b: {part name: dir} re-angled-pad bogie STLs (same names)


def n12_obj(plate, name, prefix=""):
    q = P[name]
    for col, v in q["vols"].items():
        fil = v["slot"]
        if name in G8B_SRC:
            v = dict(v, stl=str(Path(G8B_SRC[name]) / Path(v["stl"]).name))
        add(plate, name, v["stl"], fil, None, q["kind"], tag=prefix + name)


# G1W: tubes + caps (white) + N12 nose leg
sh = Shelf(5.0, 30.0)
for nm in ("WR", "WL", "BR", "BL"):
    new_part(nm, "tube", sh, "G1W", WHITE)
for nm in ("WR", "WL", "BR", "BL"):
    new_part(nm, "cap", sh, "G1W", WHITE)
n12_obj("G1W", "N-leg")
# G1A: N12 bogies + nose wheels, forks in the N12 lower poses, rods (alloy)
for nm in ("WR", "WL", "BR", "BL"):
    for b in ("A", "B"):
        n12_obj("G1A", "%s-bogie-%s" % (nm, b))
    fork_part(nm, "G1A")
n12_obj("G1A", "N-wheel-R")
n12_obj("G1A", "N-wheel-L")
sh = Shelf(60.0, 30.0)
for nm in ("WR", "WL", "BR", "BL"):
    new_part(nm, "rod", sh, "G1A", ALLOY)
# P0: WR + BR complete (bogies, forks, rods at the G1A poses; tubes + caps on free ground)
for nm in ("WR", "BR"):
    for b in ("A", "B"):
        n12_obj("P0A", "%s-bogie-%s" % (nm, b), prefix="P0-")
    fork_part(nm, "P0A", prefix="")
for q in [q for q in parts if q["plate"] == "G1A" and q["kind"] == "rod" and q["name"][:2] in ("WR", "BR")]:
    ix = OBJIX.setdefault("P0A", {})
    ix["P0-" + q["name"]] = len(ix) + 1
    plates["P0A"].append(dict(path=q["stl"], count=1, filaments=[ALLOY], assemble_index=[ix["P0-" + q["name"]]]))
    parts.append(dict(q, name="P0-" + q["name"], plate="P0A"))
sh = Shelf(5.0, 60.0)                   # same poses as run2 P0 (tubes + caps on the same shelf)
for nm in ("WR", "BR"):
    new_part(nm, "tube", sh, "P0W", WHITE, prefix="P0-")
    new_part(nm, "cap", sh, "P0W", WHITE, prefix="P0-")
# C1: N12 coupons (bytes unchanged)
for q in P.values():
    if q["plate"] == "C1":
        n12_obj("C1", q["name"])

# overlap check per plate (XY bboxes, 1.0 margin; multi-volume objects share a box)
for pl in plates:
    bbs = {}
    for q in parts:
        if q["plate"] == pl:
            b = np.array(q["bbox"])
            o = bbs.get(q["name"])
            bbs[q["name"]] = b if o is None else np.array([np.minimum(o[0], b[0]), np.maximum(o[1], b[1])])
    ks = list(bbs)
    for i in range(len(ks)):
        for j in range(i + 1, len(ks)):
            a, b = bbs[ks[i]], bbs[ks[j]]
            if np.all(a[0][:2] < b[1][:2] + 1.0) and np.all(b[0][:2] < a[1][:2] + 1.0):
                raise SystemExit("OVERLAP %s %s %s" % (pl, ks[i], ks[j]))
        for k in ks:
            if bbs[k][1][0] > 250 or bbs[k][1][1] > 250 or bbs[k][0][0] < 2 or bbs[k][0][1] < 2:
                raise SystemExit("OFF-PLATE %s %s" % (pl, k))
order = ("G1W", "G1A", "P0W", "P0A", "C1")
(OUT / "plates.json").write_text(json.dumps(dict(plates=[dict(plate_name=k, need_arrange=False, objects=plates[k])
                                                          for k in order]), indent=1))
merged = {}
for q in parts:
    k = (q["plate"], q["name"])
    if k in merged:
        b0, b1 = np.array(merged[k]["bbox"]), np.array(q["bbox"])
        merged[k]["bbox"] = np.round([np.minimum(b0[0], b1[0]), np.maximum(b0[1], b1[1])], 4).tolist()
        merged[k]["vols"].append(dict(stl=q["stl"], sha256=q["sha256"], vol=q["vol"]))
    else:
        merged[k] = dict(q, vols=[dict(stl=q["stl"], sha256=q["sha256"], vol=q["vol"])])
(OUT / "parts.json").write_text(json.dumps(dict(parts=list(merged.values())), indent=1))
for k in order:
    print(k, len(plates[k]), "objects")
print("PLATES OK")
