#!/usr/bin/env python3
"""N11 G-JOINT-GEOM: the joint gates' geometry module must be the r9/e one (B14h tenon shear above Z_L 19.935).
Imports n10_g1_geom from the joint gate script's own directory (config joint_gates; the same sys.path order as the gate:
HERE first), builds the N-leg (nose_leg with the round's inset and skin, body frame) and compares horizontal sections of its
white tenon at Z >= 19.935 with the round's stl/body/N-leg__fixed__white.stl: boundary Hausdorff and XOR area <= tol (0.001).
Control (must FAIL): the old r9/src/n10_g1_geom.py (no tenon shear), config joint_geom_control.
usage: g_joint_geom.py ROUND_DIR [--json OUT]"""
import importlib.util, json, sys, os
from pathlib import Path
import numpy as np
import shapely as sh
from shapely import affinity as af
from shapely.geometry import Polygon
import trimesh

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "tools"))
import cfg                                                     # noqa: E402

RD = Path(sys.argv[1]).resolve()
JOUT = Path(sys.argv[sys.argv.index("--json") + 1]) if "--json" in sys.argv else None
Z0, TOL = 19.935, float(cfg.get("joint_tenon_tol", 0.001))
GATES = Path(cfg.get("joint_gates")); OLD = Path(cfg.get("joint_geom_control"))
os.environ.setdefault("G1_SOCK_DIR", cfg.get("sockdir"))
LINES = []


def out(s):
    LINES.append(s); print(s, flush=True)


def load_geom(path, name):
    """import a geometry module from its file with the gate script's sys.path order (its dir first, then RR/src)"""
    d = path.parent
    for p in (str(d.parents[2] / "src") if d.name == "src" else str(d.parents[3] / "src"), str(d)):
        if p in sys.path:
            sys.path.remove(p)
        sys.path.insert(0, p)
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


def tm(m):
    q = m.to_mesh()
    return trimesh.Trimesh(np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts), process=False)


def section(m, z):
    p3 = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    if p3 is None:
        return Polygon()
    p2, T = p3.to_planar(to_2D=np.eye(4), check=False)
    g = sh.union_all(list(p2.polygons_full)) if len(p2.polygons_full) else Polygon()
    return af.translate(g, T[0][3], T[1][3]) if np.any(np.abs(T[:2, 3]) > 0) else g


def compare(K, stl, args):
    ins = args["inset"] if args.get("insetN") is None else args["insetN"]
    nl, info = K.nose_leg(ins, K.Skin())
    a, b = tm(nl["white"]), trimesh.load(stl, force="mesh", process=False)
    ztop = float(b.vertices[:, 2].max())
    zs = sorted(set(np.round(np.r_[np.arange(Z0 + 0.005, ztop - 0.004, 0.05), [20.5, 24.0, ztop - 0.005]], 4)))
    rows = []
    for z in zs:
        ga, gb = section(a, z), section(b, z)
        hd = ga.boundary.hausdorff_distance(gb.boundary) if not (ga.is_empty or gb.is_empty) else 99.0
        rows.append((float(z), float(hd), float(ga.symmetric_difference(gb).area), float(ga.bounds[2] - gb.bounds[2]) if not (ga.is_empty or gb.is_empty) else 99.0))
    wh = max(rows, key=lambda r: r[1]); wx = max(rows, key=lambda r: r[2])
    ok = wh[1] <= TOL and wx[2] <= TOL
    sh_info = (info.get("tenon") or {}).get("shear")
    return ok, dict(module=str(Path(K.__file__).resolve()), shear=sh_info, n=len(rows), z=(zs[0], zs[-1]), worst_hd=wh, worst_xor=wx, rows=rows)


args = json.loads((RD / "parts.json").read_text())["args"]
STL = RD / "stl" / "body" / "N-leg__fixed__white.stl"
K = load_geom(GATES.parent / "n10_g1_geom.py", "n10_g1_geom")
ok, r = compare(K, STL, args)
txt = lambda r: ("geometry %s (tenon shear %s): %d sections Z %.3f..%.3f of nose_leg white vs %s: boundary Hausdorff max %.2e at Z %.3f, "
                 "XOR max %.2e mm2 at Z %.3f, X+ edge shift at that Z %.4f (<= %.3f)" % (
                     r["module"], "k %.7f z0 %.3f" % (r["shear"]["k"], r["shear"]["z0"]) if isinstance(r["shear"], dict) else "none",
                     r["n"], r["z"][0], r["z"][1], STL, r["worst_hd"][1], r["worst_hd"][0], r["worst_xor"][2], r["worst_xor"][0], r["worst_hd"][3], TOL))
out("GATE G-JOINT-GEOM N-leg tenon at Z >= 19.935 (joint gates %s) %s %s" % (GATES, "PASS" if ok else "FAIL", txt(r)))
Kc = load_geom(OLD, "n10_g1_geom_old_ctl")
okc, rc = compare(Kc, STL, args)
out("CONTROL G-JOINT-GEOM old unsheared geometry (%s) %s %s" % (OLD, "NEGATIVE CONTROL OK (fails as required)" if not okc else "CONTROL DID NOT FAIL", txt(rc)))
if JOUT:
    JOUT.write_text(json.dumps(dict(gate=r, control=rc, lines=LINES), indent=1, default=str))
nf = (not ok) + okc
out("g_joint_geom: %d GATE FAIL, %d CONTROL not failing" % (not ok, okc))
sys.exit(1 if nf else 0)
