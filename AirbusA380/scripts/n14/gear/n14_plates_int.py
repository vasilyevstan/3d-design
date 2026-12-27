#!/usr/bin/env python3
"""N14 integration plates (amend3 + try-2 verdict §3.1): n14_plates.py with the N14 nose (R14/nose/nlg1 print STLs) in the N-leg slot:
N-tube + N-cap (white) on G1W where the N12 N-leg stood, N-rod + N-yoke (alloy) on G1A in free ground; no main-gear object moves.
N14 S3 plates (from n13_plates.py): body parts (n14_parts.py, N14_BODY) -> print poses -> G1W / G1A / P0 / C1 plates.json + parts.json for the N12
slicing chain (n10_g1_slice.py slice_round / read_round). usage: n13_plates.py OUT"""
import hashlib
import json, os
import sys
from pathlib import Path

import numpy as np
import trimesh

OUT = Path(sys.argv[1]).resolve()
(OUT / "stl").mkdir(parents=True, exist_ok=True)
E1 = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n12/gear/e1/prod")
P = {q["name"]: q for q in json.loads((E1 / "parts.json").read_text())["parts"]}
BODY = Path(os.environ["N14_BODY"]).resolve()            # n14_parts.py output stl/body
DY = dict(W=float(os.environ.get("N14_FORK_DY_W", "-0.50")), B=float(os.environ.get("N14_FORK_DY_B", "-0.60")))  # R hand; L mirrored
WHITE, CHAR, ALLOY = 1, 2, 3
GAP = 4.0


def to_print(name, kind):
    """4x4 body -> print (before placement): W tube upright on its gland face; every other new part inverted about X with its body
    top (from the body STL bounds) on the bed (same poses as N13)"""
    g = name[0]
    b = trimesh.load(BODY / ("%s-%s__body.stl" % (name, kind))).bounds
    if kind == "tube" and g == "W":
        return np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, -b[0][2]], [0, 0, 0, 1]], float)
    z0 = b[1][2]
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
    """N14 fork body already carries the fork dy (R2.1/A9); print = inv(S_dy M_n12) . body, so the fork prints in the N12 lower pose"""
    M = np.array(P["%s-leg-lower" % name]["maps"]["fixed"], float)      # N12 print -> body (unshifted)
    dy = DY[name[0]] * (1.0 if name[1] == "R" else -1.0)
    S = np.eye(4); S[1, 3] = dy
    t = trimesh.load(BODY / ("%s-fork__body.stl" % name))
    t.apply_transform(np.linalg.inv(S @ M))
    f = OUT / "stl" / ("%s%s-fork__alloy.stl" % (prefix, name))
    if not f.exists():
        t.export(f)
    add(plate, name + "-fork", f, ALLOY, S @ M, "fork", tag=prefix + name + "-fork")


G8B_SRC = json.loads(os.environ.get("G8B_BOGIE_SRC", "{}"))   # N14: per-hand pad bogies {part name: dir} re-angled-pad bogie STLs (same names)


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
NOSE = Path(os.environ.get("N14_NOSE", "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n14/nose/nlg1"))


def nose_part(kind, plate, fil, x0, y0):
    """nose print STL (bed z 0) placed with its bbox min at (x0, y0); print_to_body from the nose body STL (flip about X if print_flip)"""
    t = trimesh.load(NOSE / "stl" / "print" / ("N-%s.stl" % kind))
    tb = trimesh.load(NOSE / "stl" / "body" / ("N-%s.stl" % kind)).bounds
    flip = json.loads((NOSE / "parts.json").read_text())["parts"][kind]["print_flip"]
    lo = t.bounds[0]
    T = np.eye(4); T[:3, 3] = [x0 - lo[0], y0 - lo[1], -lo[2]]
    t.apply_transform(T)
    f = OUT / "stl" / ("N-%s__%s.stl" % (kind, "white" if fil == WHITE else "alloy"))
    t.export(f)
    pb = t.bounds
    F = np.diag([1.0, -1.0, -1.0, 1.0]) if flip else np.eye(4)
    c_print = (pb[0] + pb[1]) / 2
    c_body = (tb[0] + tb[1]) / 2
    M = F.copy(); M[:3, 3] = c_body - F[:3, :3] @ c_print
    chk = M[:3, :3] @ pb.T + M[:3, 3:4]
    if np.abs(np.sort(chk, axis=1) - tb.T).max() > 1e-3:
        raise SystemExit("nose map mismatch %s" % kind)
    add(plate, "N-" + kind, f, fil, M, "nose-" + kind, tag="N-" + kind)


nose_part("tube", "G1W", WHITE, 32.0, 5.0)        # the N12 N-leg slot (bbox x 30.9-41.4, y 4.5-10.7)
nose_part("cap", "G1W", WHITE, 37.0, 5.0)
# G1A: N12 bogies + nose wheels, forks in the N12 lower poses, rods (alloy)
for nm in ("WR", "WL", "BR", "BL"):
    for b in ("A", "B"):
        n12_obj("G1A", "%s-bogie-%s" % (nm, b))
    fork_part(nm, "G1A")
n12_obj("G1A", "N-wheel-R")
n12_obj("G1A", "N-wheel-L")
nose_part("rod", "G1A", ALLOY, 56.0, 19.3)        # free ground right of the N12 nose wheels (x 33.5-51.2, y 19.3-25.7)
nose_part("yoke", "G1A", ALLOY, 61.0, 19.3)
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
