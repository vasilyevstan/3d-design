"""FINAL-K Z-d probe (read-only): the pylon-root footprint as built by c31p3brim.pylon_root_footprints (face centroid within
0.30 of the wing) against the floater / dab samples of run78p3k, plus the reading 'any face vertex within 0.30' and the full
projected pylon (upper bound, info).  usage: c31zdprobe.py OUT_P3K --meshes=KIT"""
import json
import sys
from pathlib import Path

import numpy as np
import shapely as sh

import c31p3brim as B
import c31m3f as X
import c30paths as P
import trimesh

OUT = B.OUT
zones = B.cad_diff_zone(B.PRJ, B.ARCH_C31D / "input_brim.3mf", B.ZONE_DIL)
mort = B.mortise_footprints()
ST = B.wing_set(P.load(str(B.GC), B.PLATE))
mf = B.curl_measure(ST, zlist=B.ZONE_COURSES)
rows = B.zone_rows(mf, ST, zones)
fl = [r for r in rows if not r["anchored"] and not r["tip"]]


def foot(mode):
    out = {}
    for w in B.WINGS:
        R, t = B.bed_xform(w)
        wsl, _ = X.kit_slots(B.MESHES, w)
        wm = trimesh.util.concatenate([trimesh.Trimesh(v, f) for v, f in wsl.values()])
        tris = []
        for e in ("In", "Out"):
            esl, _ = X.kit_slots(B.MESHES, f"Engine_{w[-1]}_{e}")
            em = trimesh.util.concatenate([trimesh.Trimesh(v, f) for v, f in esl.values()])
            if mode == "all":
                sel = np.arange(len(em.faces))
            elif mode == "fine":
                # tessellation-independent: faces with a vertex within 1.0 of the wing, subdivided to edges <= 0.10, then the
                # 0.30 test on the sub-face centroids (the pylon surface patch within 0.30 of the skin)
                lo, hi = wm.bounds
                V = em.vertices
                near = np.all((V >= lo - 1.5) & (V <= hi + 1.5), axis=1)
                vi = np.flatnonzero(near)
                _, d, _ = trimesh.proximity.closest_point(wm, V[vi])
                ok = np.zeros(len(V), bool)
                ok[vi[d <= 1.0]] = True
                f0 = np.flatnonzero(ok[em.faces].any(axis=1))
                v2, f2 = trimesh.remesh.subdivide_to_size(V, em.faces[f0], max_edge=0.10)
                m2 = trimesh.Trimesh(v2, f2, process=False)
                c = m2.triangles_center
                _, d2, _ = trimesh.proximity.closest_point(wm, c)
                T = m2.triangles[d2 <= B.PYROOT_NEAR] @ R.T + t
                tris += [sh.Polygon(tr[:, :2]) for tr in T if sh.Polygon(tr[:, :2]).area > 1e-12]
                continue
            else:
                lo, hi = wm.bounds
                if mode == "centroid":
                    pts = em.triangles_center
                    near = np.all((pts >= lo - 1.0) & (pts <= hi + 1.0), axis=1)
                    idx = np.flatnonzero(near)
                    _, d, _ = trimesh.proximity.closest_point(wm, pts[idx])
                    sel = idx[d <= B.PYROOT_NEAR]
                else:
                    V = em.vertices
                    near = np.all((V >= lo - 1.0) & (V <= hi + 1.0), axis=1)
                    vi = np.flatnonzero(near)
                    _, d, _ = trimesh.proximity.closest_point(wm, V[vi])
                    ok = np.zeros(len(V), bool)
                    ok[vi[d <= B.PYROOT_NEAR]] = True
                    sel = np.flatnonzero(ok[em.faces].any(axis=1))
            T = em.triangles[sel] @ R.T + t
            tris += [sh.Polygon(tr[:, :2]) for tr in T if sh.Polygon(tr[:, :2]).area > 1e-9]
        out[w] = sh.union_all(tris).buffer(0) if tris else sh.Polygon()
    return out


rep = {}
for mode in ("fine", "centroid", "vertex"):
    fp = foot(mode)
    d = {}
    for r in fl:
        p = r["pts"]
        inside = sh.contains_xy(fp[r["wing"]], p[:, 0], p[:, 1])
        dist = sh.distance(fp[r["wing"]], sh.points(p[~inside])) if (~inside).any() else np.zeros(0)
        d[f"{r['wing']} {r['z']:.2f} {r['feat']} {r['run']:.3f}"] = dict(n=len(p), outside=int((~inside).sum()),
                                                                     max_dist=round(float(dist.max()), 3) if len(dist) else 0.0,
                                                                     xy0=[round(float(v), 2) for v in p[0]])
    rep[mode] = dict(footprint={w: dict(bounds=[round(v, 2) for v in g.bounds], area=round(g.area, 2)) for w, g in fp.items()},
                     samples=d)
    print(mode, json.dumps(rep[mode]["footprint"]))
    for k, v in d.items():
        print("   ", k, v)
print("mortise", {w: [(e, [round(v, 2) for v in p.bounds]) for e, p in L] for w, L in mort.items()})
(OUT / "zd_probe.json").write_text(json.dumps(rep, indent=1) + "\n")
