"""A13.2 control plants on the parsed P1F road table (finish reader arrays: x0 y0 x1 y1 z run_z h width e shop_width tool
obj role line speed). Every plant returns (r, note) and carries the cradle identity of every row in r["cradle_flag"]
(planted cradle rows stay cradle rows; a planted permanent road stays permanent). Nothing else in the reader changes.
"""
import json, os
from pathlib import Path
import numpy as np
import shapely
from shapely.ops import substring

B = Path(__file__).resolve().parents[2]
CAL = B / "finish/cal-c994"
PL_NONPART = ("Support", "Support interface", "Support transition", "Raft", "Brim", "Skirt", "Prime tower", "Custom", "Wipe")   # gcode_reader.NONPART
KEYS = ("x0", "y0", "x1", "y1", "z", "run_z", "h", "width", "e", "shop_width", "tool", "obj", "role", "line", "speed")


def _M():
    import sys; sys.path.insert(0, str(B / "scripts/n15/mouth")); import mouth_lib as M; return M


def classify(r, C):
    v = np.c_[r["x0"], r["y0"], r["x1"], r["y1"]]; z = np.round(r["run_z"], 5)
    isc = np.zeros(len(v), bool); top = np.zeros(len(v), bool)
    for zz in np.unique(z[z <= C.tops.max() + .001]):
        k = np.flatnonzero(z == zz); c, t = C.classify(v[k], float(zz)); isc[k[c]] = True; top[k[c & t]] = True
    return isc, top


def take(r, keep): return {k: v[keep] for k, v in r.items()}
def concat(r, add): return {k: np.concatenate([r[k], np.asarray(add[k], dtype=r[k].dtype)]) for k in r}


def body_mid(r, idx):
    M = _M(); a = M.to_body(np.c_[r["x0"][idx], r["y0"][idx]]); b = M.to_body(np.c_[r["x1"][idx], r["y1"][idx]])
    return 0.5 * (a + b)


def witness_poly():
    """c994 keel Z 0.56 whole-bead witness (cal-c994 exact row) -> its deposited chain polyline (bed XY) from c994 roads."""
    e = json.loads((CAL / "P1F-exact.json").read_text())["MERIDIAN380-fore"]["Centre keel belly | Z>=0.56"]
    lab, w = max(((k, w) for k, w in e.items() if w["n_open_down"] >= 6), key=lambda t: t[1]["whole_bead_air"])
    assert abs(w["z"] - .56) < 1e-6, w["z"]
    with np.load(CAL / "P1F-roads.npz") as h:
        ln = h["line"]; l0, l1 = w["chain_lines"]
        k = np.flatnonzero((ln >= l0) & (ln <= l1) & (np.round(h["run_z"], 5) == .56) & (h["e"] > 0))
        k = k[np.argsort(ln[k], kind="stable")]
        seg = np.c_[h["x0"][k], h["y0"][k], h["x1"][k], h["y1"][k]]
    line = shapely.LineString(np.r_[seg[:1, :2], seg[:, 2:]])
    return line, dict(label=lab, whole_bead_air=w["whole_bead_air"], chain_lines=w["chain_lines"], chain_length=line.length,
                      whole_bed_xy=w["whole_bed_xy"])


def clip_rows(r, idx, keep_fn):
    """split rows idx at 0.05 samples; keep pieces whose sample mid keep_fn(P)->True."""
    add = {k: [] for k in r}
    for i in idx:
        p0 = np.array([r["x0"][i], r["y0"][i]], float); p1 = np.array([r["x1"][i], r["y1"][i]], float); L = np.linalg.norm(p1 - p0)
        n = max(1, int(np.ceil(L / .05))); t = np.linspace(0, 1, n + 1); P = p0 + t[:, None] * (p1 - p0)
        keep = keep_fn(0.5 * (P[1:] + P[:-1])); j = 0
        while j < n:
            q = j
            while q < n and keep[q] == keep[j]: q += 1
            if keep[j]:
                for k in r: add[k].append(r[k][i])
                add["x0"][-1], add["y0"][-1], add["x1"][-1], add["y1"][-1] = P[j][0], P[j][1], P[q][0], P[q][1]
                add["e"][-1] = r["e"][i] * (q - j) / n
            j = q
    mask = np.ones(len(r["x0"]), bool); mask[idx] = False
    return concat(take(r, mask), add)


def apply(name, r, info, C):
    r = {k: np.asarray(v).copy() for k, v in r.items()}
    for k in ("x0", "y0", "x1", "y1", "z", "run_z", "e"): r[k] = r[k].astype(float)
    isc, top = classify(r, C); r["cradle_flag"] = isc.copy()
    M = _M(); note = dict(plant=name, n_rows=int(len(isc)), cradle_rows=int(isc.sum()), top_rows=int((isc & top).sum()))
    rid = np.flatnonzero(isc)
    if name == "NONE":
        pass
    elif name == "C-FIN-SHIFT":
        bm = body_mid(r, rid); sel = rid[(bm[:, 0] >= 115.0) & (bm[:, 0] < 205.0) & (bm[:, 1] > 0)]
        d = (M.to_plate(np.array([[0., .60]])) - M.to_plate(np.array([[0., 0.]])))[0]
        for k, c in (("x0", 0), ("x1", 0), ("y0", 1), ("y1", 1)): r[k][sel] += d[c]
        note.update(site_rows=int(len(sel)), delta_bed=d.tolist(), rule="keel cradle rows (body X 115-205), +Y half, translated +0.60 body Y")
    elif name == "C-FIN-HOLE":
        line, wn = witness_poly(); zone = line.buffer(1.0, quad_segs=16); shapely.prepare(zone)
        v = np.c_[r["x0"][rid], r["y0"][rid], r["x1"][rid], r["y1"][rid]]
        hit = rid[shapely.intersects(zone, shapely.linestrings(v.reshape(-1, 2, 2)))]
        r = clip_rows(r, hit, lambda P: ~shapely.contains_xy(zone, P[:, 0], P[:, 1]))
        note.update(witness=wn, site_rows=int(len(hit)), rule="cradle roads clipped within 1.0 (plan) of the c994 keel Z0.56 witness chain")
    elif name == "C-FIN-GAP36":
        keep = ~(isc & top); note.update(site_rows=int((~keep).sum())); r = take(r, keep)
    elif name == "C-FIN-GAP12":
        sel = np.flatnonzero(isc & top); add = {k: r[k][sel].copy() for k in r}
        add["z"] += .12; add["run_z"] += .12; add["cradle_flag"][:] = True
        r = concat(r, add); note.update(site_rows=int(len(sel)))
    elif name == "C-FIN-SPARSE":
        z = np.round(r["run_z"], 5); sel = np.flatnonzero(isc & top); add = {k: [] for k in r}; nl = 0
        for zz in np.unique(z[sel]):
            k = sel[z[sel] == zz]
            a0 = M.to_body(np.c_[r["x0"][k], r["y0"][k]]); a1 = M.to_body(np.c_[r["x1"][k], r["y1"][k]])
            cover = shapely.union_all(shapely.buffer(shapely.linestrings(np.stack([a0, a1], 1)), r["width"][k] / 2, quad_segs=8))
            x0, y0, x1, y1 = cover.bounds; ys = np.arange(np.floor(y0 / .894) * .894, y1 + .894, .894)
            cut = shapely.MultiLineString([[(x0 - 1, y), (x1 + 1, y)] for y in ys]).intersection(cover)
            segs = [np.asarray(g.coords) for g in getattr(cut, "geoms", [cut]) if g.geom_type == "LineString" and g.length > .05]
            epm = float(r["e"][k].sum() / max(1e-9, (np.linalg.norm(a1 - a0, axis=1) * r["width"][k]).sum()))   # E per mm per mm width
            i0 = int(k[0])
            for sg in segs:
                p = M.to_plate(sg)
                for j in range(len(p) - 1):
                    for kk in r: add[kk].append(r[kk][i0])
                    add["x0"][-1], add["y0"][-1], add["x1"][-1], add["y1"][-1] = p[j][0], p[j][1], p[j + 1][0], p[j + 1][1]
                    add["width"][-1] = .42; add["shop_width"][-1] = .42; add["cradle_flag"][-1] = True
                    add["e"][-1] = epm * .42 * float(np.linalg.norm(p[j + 1] - p[j])); nl += 1
        keep = ~(isc & top); note.update(site_rows=int((~keep).sum()), sparse_rows=nl,
                                         rule="each column top course -> 0.42 lines at 0.894 pitch parallel to body X, same tops")
        r = concat(take(r, keep), add)
    elif name == "C-FIN-CLIP":
        line, wn = witness_poly(); z = np.round(r["run_z"], 5)
        cand = np.flatnonzero((z == .56) & ~isc & (r["e"] > 0))
        v = np.c_[r["x0"][cand], r["y0"][cand], r["x1"][cand], r["y1"][cand]]
        ok = (shapely.distance(line, shapely.points(v[:, :2])) <= .02) & (shapely.distance(line, shapely.points(v[:, 2:])) <= .02)
        on = cand[ok]; L = line.length; s0, s1 = L / 2 - 13.0, L / 2 + 13.0
        zone = substring(line, s0, s1).buffer(.03, cap_style="flat"); shapely.prepare(zone)
        r = clip_rows(r, on, lambda P: ~shapely.contains_xy(zone, P[:, 0], P[:, 1]))
        note.update(witness=wn, site_rows=int(len(on)), ring_length=L, removed_arc=[s0, s1], rule="middle 26.0 mm of the keel Z0.56 ring deleted")
    elif name == "C-WELL-OUT":
        # A15.2: every cradle road at body X < 45.0 deleted (rows crossing X 45.0 clipped at the 0.05 samples)
        b0 = M.to_body(np.c_[r["x0"][rid], r["y0"][rid]]); b1 = M.to_body(np.c_[r["x1"][rid], r["y1"][rid]])
        hit = rid[np.minimum(b0[:, 0], b1[:, 0]) < 45.0]
        full = int((np.maximum(b0[:, 0], b1[:, 0]) < 45.0).sum())
        r = clip_rows(r, hit, lambda P: M.to_body(P)[:, 0] >= 45.0)
        note.update(site_rows=int(len(hit)), rows_wholly_below=full, rule="every cradle road at body X < 45.0 deleted (A15.2 C-WELL-OUT)")
    elif name == "C-FIN-PIX":
        # A15.3: in the fore Z 23.48 first-deposition cell, delete the last 0.10 mm of one first-deposition road. The road is
        # the Z 23.48 model road (body X 53-115, |Y| < 19) whose last 0.10 mm capsule has the largest plan area outside
        # every lower model road and every other Z 23.48 model road (the area the reader's first raster loses).
        names = list(info["roles"]); bad = [i for i, n in enumerate(names) if ("Support" in n) or n in PL_NONPART]
        z = np.round(r["run_z"], 5); ZP = 23.48
        model = (r["e"] > 0) & ~isc & ~np.isin(r["role"], bad)
        bm = body_mid(r, np.arange(len(z)))
        inreg = (bm[:, 0] >= 53.0) & (bm[:, 0] < 115.0) & (np.abs(bm[:, 1]) < 19.0)
        L = np.hypot(r["x1"] - r["x0"], r["y1"] - r["y0"])
        cand = np.flatnonzero(model & inreg & (z == ZP) & (L >= 0.10))
        lay = np.flatnonzero(model & (z == ZP))
        near = (bm[:, 0] >= 52.0) & (bm[:, 0] < 116.0) & (np.abs(bm[:, 1]) < 20.0)
        low = np.flatnonzero(model & near & (z < ZP - 1e-6))
        cap = lambda i: shapely.buffer(shapely.linestrings(np.stack([np.c_[r["x0"][i], r["y0"][i]], np.c_[r["x1"][i], r["y1"][i]]], 1)), r["width"][i] / 2, quad_segs=8)
        t = np.clip((L[cand] - 0.10) / L[cand], 0, 1)
        ex = r["x0"][cand] + t * (r["x1"][cand] - r["x0"][cand]); ey = r["y0"][cand] + t * (r["y1"][cand] - r["y0"][cand])
        piece = shapely.buffer(shapely.linestrings(np.stack([np.c_[ex, ey], np.c_[r["x1"][cand], r["y1"][cand]]], 1)), r["width"][cand] / 2, quad_segs=8)
        rest = shapely.buffer(shapely.linestrings(np.stack([np.c_[r["x0"][cand], r["y0"][cand]], np.c_[ex, ey]], 1)), r["width"][cand] / 2, quad_segs=8)
        lowl = shapely.linestrings(np.stack([np.c_[r["x0"][low], r["y0"][low]], np.c_[r["x1"][low], r["y1"][low]]], 1))
        layl = shapely.linestrings(np.stack([np.c_[r["x0"][lay], r["y0"][lay]], np.c_[r["x1"][lay], r["y1"][lay]]], 1))
        tl, ty = shapely.STRtree(lowl), shapely.STRtree(layl); best = (-1.0, None)
        for j, i in enumerate(cand):
            env = piece[j].buffer(0.30)
            ql = tl.query(env); qy = ty.query(env); qy = qy[lay[qy] != i]
            cov = [rest[j]] + list(shapely.buffer(lowl[ql], r["width"][low[ql]] / 2, quad_segs=8)) + list(shapely.buffer(layl[qy], r["width"][lay[qy]] / 2, quad_segs=8))
            a_new = float(shapely.difference(piece[j], shapely.union_all(cov)).area)
            if a_new > best[0]: best = (a_new, j)
        j = best[1]; i = int(cand[j])
        keep_to = (float(ex[j]), float(ey[j]))
        r["x1"][i], r["y1"][i] = keep_to; r["e"][i] = r["e"][i] * (L[i] - 0.10) / L[i]
        note.update(site_rows=1, line=int(r["line"][i]), role=names[int(r["role"][i])], z=ZP, body_mid=bm[i].round(3).tolist(),
                    road_length=round(float(L[i]), 4), width=round(float(r["width"][i]), 4), candidates=int(len(cand)),
                    removed_new_area_mm2=round(best[0], 5), removed_capsule_mm2=round(float(r["width"][i]) * 0.10, 5),
                    rule="last 0.10 mm of the fore Z 23.48 model road with the largest first-deposition area in its last 0.10 mm deleted (A15.3 C-FIN-PIX)")
    elif name == "C-FIN-PIX-A17":
        # A17.4 restated: delete whole first-deposition roads of the fore Z 23.48 cell in descending first-deposition area
        # until |dF| >= 0.0256 (selected with the reader's own stamp/zones by finish/a17/pix_rank.py; selection.json).
        sel = json.loads(Path(os.environ.get("CFINPIX_SEL", str(B / "finish/a17/cfinpix/selection.json"))).read_text())
        z = np.round(r["run_z"], 5)
        hit = np.isin(r["line"], sel["lines"]) & (np.abs(z - sel["z"]) < 1e-6) & ~isc
        assert hit.any(), "C-FIN-PIX-A17 plant alters 0 roads"
        note.update(site_rows=int(hit.sum()), lines=sel["lines"], z=sel["z"], region=sel["region"], e_deleted=float(r["e"][hit].sum()),
                    selection_F0=sel["F0"], selection_F=sel["F"], selection_dF=sel["dF"],
                    rule="whole first-deposition roads of the fore Z 23.48 cell deleted in descending first-deposition area until |dF| >= 0.0256 (A17.4)")
        r = take(r, ~hit)
    else:
        raise SystemExit(f"unknown plant {name}")
    note["n_rows_after"] = int(len(r["x0"]))
    return r, note
