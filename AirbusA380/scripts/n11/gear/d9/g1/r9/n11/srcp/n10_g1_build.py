#!/usr/bin/env python3
"""N10 G1 build: every gear part in its print frame + body placements (table / hang), plate layout, plates.json.
usage: n10_g1_build.py OUT [--trimW -1.22] [--trimB -1.06] [--inset 0.10]"""
import argparse
import hashlib
import json
import math
import os
import sys
import time
from pathlib import Path

import manifold3d as md
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import n10_g1_geom as K                     # noqa: E402
import n10_g0_geom as G                     # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("--trimW", type=float, default=-1.22)
ap.add_argument("--trimB", type=float, default=-1.06)
ap.add_argument("--inset", type=float, default=0.10)
ap.add_argument("--insetN", type=float, default=None)
ap.add_argument("--bodystl", type=int, default=1)
ap.add_argument("--dyW", type=float, default=0.0)
a = ap.parse_args()
OUT = Path(a.out); (OUT / "stl").mkdir(parents=True, exist_ok=True)
insetN = a.inset if a.insetN is None else a.insetN
SLOT = dict(white=1, charcoal=2, alloy=3)
HANG = dict(W=4.0, B=4.0)          # r9 B14 s1: stops at body +4.0 on WLG and BLG (r8: 18.5 / 12.0)
t0 = time.time()
skin = K.Skin()


def bbox(vols):
    lo = np.full(3, 1e9); hi = np.full(3, -1e9)
    for m in vols.values():
        b = m.bounding_box()
        lo = np.minimum(lo, b[:3]); hi = np.maximum(hi, b[3:])
    return lo, hi


def mirror_y(m, c=0.0):
    return m.mirror((0, 1, 0)).translate((0, 2 * c, 0)) if c else m.mirror((0, 1, 0))


def mirror_x(m, c=0.0):
    return m.mirror((1, 0, 0)).translate((2 * c, 0, 0)) if c else m.mirror((1, 0, 0))


TR = lambda dx, dy, dz=0.0: np.array([[1, 0, 0, dx], [0, 1, 0, dy], [0, 0, 1, dz], [0, 0, 0, 1]], float)
MIRY = np.diag([1.0, -1.0, 1.0, 1.0])
MIRX = np.diag([-1.0, 1.0, 1.0, 1.0])

parts = []        # dict(name, plate, vols{colour: manifold at origin frame}, maps{pose: 4x4 origin-print -> body}, kind)


def add(name, plate, vols, maps, kind, info=None):
    parts.append(dict(name=name, plate=plate, vols=vols, maps=maps, kind=kind, info=info or {}))


def half_map(p, s, Ysgn, th):
    """origin print frame (cx=cy=0) -> body, pose angle th (deg)"""
    c, sn = math.cos(math.radians(th)), math.sin(math.radians(th))
    Ym = p["Ys"] + p["paddle"] / 2 - p["z_ax"]
    Yc = Ysgn * Ym
    return np.array([[c, -s * sn, 0, p["Xpin"]], [0, 0, -s, Yc + s * p["Zt"]], [sn, s * c, 0, K.ZPIV], [0, 0, 0, 1]], float)


# ---------------------------------------------------------------- production parts
for gear in ("W", "B"):
    trim = a.trimW if gear == "W" else a.trimB
    p = K.params(gear, stop_trim=trim)
    for hand in ("R", "L"):
        sA, sB = G.side_signs(hand)
        Ysgn = 1 if hand == "R" else -1
        for which, s in (("A", sA), ("B", sB)):
            v = K.half(p, which, s, 0.0, 0.0)
            maps = {"table": half_map(p, s, Ysgn, 0.0), "hang": half_map(p, s, Ysgn, HANG[gear])}
            add("%s%s-bogie-%s" % (gear, hand, which), "G1A", v, maps, "bogie_half",
                dict(gear=gear, hand=hand, which=which, s=s, trim=trim, stop_geo=G.stop_geo(p)))
        # lower leg (alloy, F-L), print frame origin = eye
        lo, info = K.lower_leg(p, 0.0, 0.0, skin)
        M, Ym = K.lower_map(p, 0.0, 0.0)
        if hand == "L":
            lo = mirror_x(lo)
            M = MIRY @ M @ MIRX
        add("%s%s-leg-lower" % (gear, hand), "G1A", dict(alloy=lo), {"fixed": M}, "leg_lower", dict(info, Ym=Ym))
        # upper leg (white, F-L) built in the body frame (R), print = body - (Xs, Ys, Zg)
        up, uinfo = K.upper_leg(p, skin, a.inset, dy=(a.dyW if gear == "W" else 0.0))
        up = up.translate((-p["Xs"], -p["Ys"], -p["Zg"]))
        Mu = TR(p["Xs"], p["Ys"], p["Zg"])
        if hand == "L":
            up = mirror_y(up)
            Mu = MIRY @ Mu @ np.diag([1.0, -1.0, 1.0, 1.0])
        add("%s%s-leg-upper" % (gear, hand), "G1W", dict(white=up), {"fixed": Mu}, "leg_upper", uinfo)

nl, ninfo = K.nose_leg(insetN, skin)
nl = {k: K.bed_clip(v.translate((-K.NOSE["X"], 0.0, -K.NOSE_ZOFF))) for k, v in nl.items()}
add("N-leg", "G1W", nl, {"fixed": TR(K.NOSE["X"], 0.0, K.NOSE_ZOFF)}, "nose_leg", ninfo)
# r8: N-leg body STLs written from the pre-layout print volumes (layout-independent bytes; B13a hand-off sha)
parts[-1]["body_vols"] = {k: v.translate((K.NOSE["X"], 0.0, K.NOSE_ZOFF)) for k, v in nl.items()}
for side, nm in ((1, "N-wheel-R"), (-1, "N-wheel-L")):
    v = K.nose_wheel(side)
    zo = 3.7625
    if side > 0:
        Mw = np.array([[1, 0, 0, K.NOSE["X"]], [0, 0, -1, zo], [0, 1, 0, K.NOSE["Z"]], [0, 0, 0, 1]], float)
    else:
        Mw = np.array([[1, 0, 0, K.NOSE["X"]], [0, 0, 1, -zo], [0, -1, 0, K.NOSE["Z"]], [0, 0, 0, 1]], float)
    add(nm, "G1A", v, {"fixed": Mw}, "nose_wheel")

# ---------------------------------------------------------------- controls (single colour, plate C1)
K.HOOKS_ON[0] = False    # N11: the C1 controls stay N10 (byte-identical); item hooks off from here
pW = K.params("W", stop_trim=a.trimW); pB = K.params("B", stop_trim=a.trimB)
for gear, p0, trim in (("W", pW, a.trimW), ("B", pB, a.trimB)):
    sA, _ = G.side_signs("R")
    pc = K.params(gear, stop_trim=trim, pad_extra=0.30)
    v = K.half(pc, "A", sA, 0.0, 0.0)
    add("CTL-stop-%s" % gear, "C1", dict(white=v["alloy"] + v["charcoal"]), {"table": half_map(pc, sA, 1, 0.0)},
        "ctl_stop", dict(gear=gear, pad_extra=0.30))
    pc = K.params(gear, stop_trim=trim, closed=True)
    v = K.half(pc, "A", sA, 0.0, 0.0)
    add("CTL-free-%s" % gear, "C1", dict(white=v["alloy"] + v["charcoal"]), {"table": half_map(pc, sA, 1, 0.0)},
        "ctl_free", dict(gear=gear, closed=True))
for nm, kw in (("CTL-fit-W", dict(eye_d=2.50)), ("CTL-cap-W", dict(eye_cut=1.0)), ("CTL-bta-W", dict(bta_ext=0.40))):
    pc = K.params("W", stop_trim=a.trimW, **kw)
    lo, info = K.lower_leg(pc, 0.0, 0.0, skin)
    M, Ym = K.lower_map(pc, 0.0, 0.0)
    add(nm, "C1", dict(white=lo), {"fixed": M}, "ctl_lower", dict(kw=kw))
up, uinfo = K.upper_leg(pW, skin, a.inset - 0.10)
up = (up ^ md.Manifold.cube((3.8, 3.8, 20)).translate((pW["Xs"] - 1.9, pW["Ys"] - 1.9, pW["Zl"] - 1.6)))
up = up.translate((-pW["Xs"], -pW["Ys"], -(pW["Zl"] - 1.6)))
add("CTL-joint-W", "C1", dict(white=up), {"fixed": TR(pW["Xs"], pW["Ys"], pW["Zl"] - 1.6)}, "ctl_joint",
    dict(uinfo, tenon_plus=0.10))
v = K.nose_wheel(1, flat=0.125)
add("CTL-tyre-N", "C1", dict(white=v["alloy"] + v["charcoal"]),
    {"fixed": np.array([[1, 0, 0, K.NOSE["X"]], [0, 0, -1, 3.7625], [0, 1, 0, K.NOSE["Z"]], [0, 0, 0, 1]], float)},
    "ctl_tyre", dict(flat=0.125))
print("built %d parts in %.0fs" % (len(parts), time.time() - t0), flush=True)

# ---------------------------------------------------------------- layout (row packer, prime tower kept clear)
BED, MARG, GAP = 256.0, 4.5, 5.0
XMAX_T, YMAX_T = 140.0, 165.0     # beyond X 140 keep Y < 165 (default wipe tower at 0.644 x 0.977 of the bed)
layout = {}
# r9/e: G1_LAYOUT_REF=<parts.json> pins every named part to that round's plate translation (r9/d/prod), so the N-leg's sheared
# tenon (+0.626 X at the tip) does not shift the BR/BL uppers that follow it in the G1W row (their print STLs stay byte-identical)
LAYOUT_REF = os.environ.get("G1_LAYOUT_REF")
REF_T = {r["name"]: tuple(r["t"]) for r in json.loads(Path(LAYOUT_REF).read_text())["parts"]} if LAYOUT_REF else {}
for plate in ("G1W", "G1A", "C1"):
    ps = [q for q in parts if q["plate"] == plate]
    ps.sort(key=lambda q: -(bbox(q["vols"])[1][1] - bbox(q["vols"])[0][1]))
    x, y, rowh = MARG, MARG, 0.0
    for q in ps:
        lo, hi = bbox(q["vols"])
        w, h = hi[0] - lo[0], hi[1] - lo[1]
        if x + w > BED - MARG:
            x, y, rowh = MARG, y + rowh + GAP, 0.0
        if y + h > YMAX_T and x + w > XMAX_T:
            x, y, rowh = MARG, y + rowh + GAP, 0.0
        if y + h > BED - MARG:
            raise SystemExit("plate %s overflow at %s" % (plate, q["name"]))
        tx, ty = x - lo[0], y - lo[1]
        if q["name"] in REF_T:
            tx, ty = REF_T[q["name"]]
        q["t"] = (tx, ty)
        q["vols"] = {k: v.translate((tx, ty, 0.0)) for k, v in q["vols"].items()}
        T = TR(-tx, -ty)
        q["maps"] = {k: M @ T for k, M in q["maps"].items()}
        x += w + GAP
        rowh = max(rowh, h)
    layout[plate] = len(ps)
    if REF_T:
        bb = [(q["name"],) + tuple(np.r_[bbox(q["vols"])[0][:2], bbox(q["vols"])[1][:2]]) for q in ps]
        gaps = [max(b2[1] - b1[3], b1[1] - b2[3], b2[2] - b1[4], b1[2] - b2[4]) for i, b1 in enumerate(bb) for b2 in bb[i + 1:]]
        print("layout %s pinned to %s: min XY bbox gap between parts %.3f (must be > 0)" % (plate, LAYOUT_REF, min(gaps)), flush=True)
        assert min(gaps) > 0.5, "pinned layout overlaps on %s" % plate

# ---------------------------------------------------------------- export
plates = {}
recs = []
for i, q in enumerate(parts):
    rec = dict(name=q["name"], plate=q["plate"], kind=q["kind"], t=q["t"], vols={}, maps={k: M.tolist() for k, M in q["maps"].items()},
               info=json.loads(json.dumps(q["info"], default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))))
    lo, hi = bbox(q["vols"])
    rec["bbox"] = [lo.tolist(), hi.tolist()]
    for col, m in q["vols"].items():
        if m.is_empty():
            continue
        fn = OUT / "stl" / ("%s__%s.stl" % (q["name"], col))
        G.mesh_out(m, fn)
        rec["vols"][col] = dict(stl=str(fn), slot=SLOT[col] if q["plate"] != "C1" else 1, vol=m.volume(),
                                genus=m.genus(), sha256=hashlib.sha256(fn.read_bytes()).hexdigest())
        if a.bodystl and q["plate"] != "C1":
            for pose, M in q["maps"].items():
                bfn = OUT / "stl" / "body" / ("%s__%s__%s.stl" % (q["name"], pose, col))
                bfn.parent.mkdir(exist_ok=True)
                bv = q.get("body_vols", {}).get(col) if pose == "fixed" else None
                G.mesh_out(bv if bv is not None else m.transform(M[:3]), bfn)
                rec["vols"][col].setdefault("body", {})[pose] = str(bfn)
    recs.append(rec)
    plates.setdefault(q["plate"], []).append(rec)

pj = {"plates": []}
for plate in ("G1W", "G1A", "C1"):
    objs = []
    for j, rec in enumerate(plates[plate]):
        for col, v in rec["vols"].items():
            objs.append({"path": v["stl"], "count": 1, "filaments": [v["slot"]], "assemble_index": [j + 1]})
    pj["plates"].append({"plate_name": plate, "need_arrange": False, "objects": objs})
(OUT / "plates.json").write_text(json.dumps(pj, indent=1))
(OUT / "parts.json").write_text(json.dumps(dict(args=vars(a), hang=HANG, layout=layout, parts=recs,
    n11_items=getattr(K, "N11_ITEMS", None)), indent=1, default=str))
print("exported in %.0fs; plates %s" % (time.time() - t0, layout))
for r in recs:
    print("  %-18s %-4s bbox x %.1f-%.1f y %.1f-%.1f z %.2f-%.2f  %s" % (
        r["name"], r["plate"], r["bbox"][0][0], r["bbox"][1][0], r["bbox"][0][1], r["bbox"][1][1], r["bbox"][0][2],
        r["bbox"][1][2], " ".join("%s:%.2f/g%d" % (c, v["vol"], v["genus"]) for c, v in r["vols"].items())))
