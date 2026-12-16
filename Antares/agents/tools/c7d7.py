"""dispute7 (c7 T4b acceptance probe): §2 P-A mesh classification, §2 P-B slice, §3 shade check, §4 roster.
  C7_CAND=t4b python3 c7d7.py pa|pb|shade|roster|all
Outputs in S7/packet_t4b/d7 (work/ for workers). Units finished mm."""
import json, math, os, subprocess, sys
from pathlib import Path
import numpy as np

os.environ.setdefault("C7_CAND", "t4b")
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import c7packet as K

F, XO, S7 = K.F, K.XO, K.S7
fx = lambda x: x * F + XO
T4B = K.T3
C6 = K.C6
D7 = K.P / "d7"; WK = D7 / "work"; WK.mkdir(parents=True, exist_ok=True)
BEVEL = 0.0142577
GROUP = ["{L} quarter sliver", "{L} rear quarter", "{L} rear arch flange", "{L} rear rolled arch lip"]
HEEL = ["{L} rear door skin", "{L} rear door card"]
RPT = [38.353, 26.573, 23.500]
# control (a): 0.30 (x) fin, free 0.5 (y, inboard) x 0.5 (z), embedded 0.05 in the L sliver's inner face (y -26.72 at x 37.3)
FIN = {"min": [37.15, -26.72 - 0.05, 21.10], "max": [37.45, -26.72 + 0.50, 21.60]}


def blend_run(script, blend, job, d, out_name):
    d = Path(d); d.mkdir(parents=True, exist_ok=True)
    key = K.jh([str(blend), K.sha(blend, 16), job, K.sha(script, 16)])
    if (d / out_name).exists() and (d / "key").exists() and (d / "key").read_text() == key:
        return "cached"
    (d / "job.json").write_text(json.dumps(job, indent=1))
    with open(d / "blender.log", "w") as lg:
        r = subprocess.run([K.BL, "-b", "--factory-startup", str(blend), "--python-exit-code", "1", "-P", str(script), "--",
                            str(d / "job.json"), str(d / out_name)], stdout=lg, stderr=subprocess.STDOUT, env=K.ENV)
    if r.returncode or not (d / out_name).exists():
        raise SystemExit(f"{script.name} on {blend} failed rc {r.returncode}; see {d / 'blender.log'}")
    (d / "key").write_text(key)
    return "ran"


def d6():
    return json.loads((K.W / "d6_g_t4" / "d6.json").read_text())["thick"]


def pa_job():
    t = d6(); groups = []
    for L in "LR":
        e = t[f"{L} A6 corner group union (closed section)"]["edge_lt045"]
        groups.append({"key": f"{L} sliver exits", "names": [n.replace("{L}", L) for n in GROUP], "sites": [c + [m] for _, c, m in e]})
        h = t[f"{L} heel skin+card (cut start, rows 0–6)"]
        groups.append({"key": f"{L} heel faces", "names": [n.replace("{L}", L) for n in HEEL],
                       "sites": [c + [m] for dd, c, m in h["low"] if dd < 0.45]})
        groups.append({"key": f"{L} heel oblique exits", "names": [n.replace("{L}", L) for n in HEEL],
                       "sites": [c + [m] for _, c, m in h["edge_lt045"]]})
    groups.append({"key": "control (a) L sliver + synthetic 0.30 fin", "names": [n.replace("{L}", "L") for n in GROUP], "sites": [],
                   "fin": FIN})
    return {"groups": groups, "bevel": BEVEL, "pitch": 0.025, "half": 4, "win": 4, "thin": 0.45}


def pa():
    st = blend_run(TOOLS / "c7d7probe.py", T4B, pa_job(), WK / "pa", "pa.json")
    print("P-A worker", st)
    return json.loads((WK / "pa" / "pa.json").read_text())


# ================================================================================================ §2 P-B slice
import wheel_slice_probe as WSP
RES = WSP.RES
OUTER = WSP.FEATS.index("Outer wall")
Z24 = 0.24     # coupon bottoms on multiples of 0.24 (0.12 and 0.08 layer grids share it)


def slicer_identity():
    sys.path.insert(0, str(WSP.SCRIPTS))
    import slice as SL, plistlib
    info = plistlib.loads((SL.APP / "Info.plist").read_bytes())
    pres = {"machine": SL.preset("machine", SL.MACHINE), "process": SL.preset("process", SL.PROCESS),
            "filament": SL.preset("filament", SL.FILAMENT)}
    return {"slicer": "Bambu Studio", "version": info.get("CFBundleShortVersionString"), "binary_sha256": K.sha(SL.APP / "MacOS/BambuStudio"),
            "machine": SL.MACHINE, "process": SL.PROCESS, "filament": SL.FILAMENT,
            "preset_sha256": {k: K.jh(v) for k, v in pres.items()}, "slice_py_sha256": K.sha(WSP.SCRIPTS / "slice.py"),
            "nozzle": pres["machine"].get("nozzle_diameter"), "layer_height": pres["process"].get("layer_height"),
            "initial_layer": pres["process"].get("initial_layer_print_height"), "wall_generator": pres["process"].get("wall_generator")}


def coupon_boxes():
    t = d6(); C = {}
    for L, sg in (("L", -1), ("R", 1)):
        h = [c for dd, c, m in t[f"{L} heel skin+card (cut start, rows 0–6)"]["low"] if dd < 0.45]
        xs, zs = [c[0] for c in h], [c[2] for c in h]
        z0 = Z24 * np.floor((min(zs) - 1.5) / Z24)
        yb = sorted([sg * 24.5, sg * 29.5])
        C[f"{L} heel"] = {"box": [min(xs) - 1.5, max(xs) + 1.5, yb[0], yb[1], float(z0), max(zs) + 1.5], "sites": h}
    fc = [(FIN["min"][i] + FIN["max"][i]) / 2 for i in range(3)]; fc[1] = FIN["max"][1] - 0.25
    z0 = Z24 * np.floor((FIN["min"][2] - 1.2) / Z24)
    C["L corner + fin (control a)"] = {"box": [fc[0] - 1.5, fc[0] + 1.5, -29.5, -24.5, float(z0), FIN["max"][2] + 1.2], "sites": [fc],
                                       "fin": dict(FIN, like="L quarter sliver")}
    s = C["L heel"]["sites"][0]
    C["L heel cut free (control b)"] = dict(C["L heel"], sites=[s], free={"site": s, "inner": 0.3, "outer": 0.5})
    return C


def pb_coupon(name, spec, h):
    d = WK / "pb" / f"{name.replace(' ', '_').replace('(', '').replace(')', '')}_{h:.2f}"
    job = {"out": str(d), "box": spec["box"], "fin": spec.get("fin"), "free": spec.get("free")}
    key = K.jh([K.sha(T4B, 16), job, K.sha(TOOLS / "c7d7slice.py", 16), h, slicer_identity()])
    if (d / "key").exists() and (d / "key").read_text() == key and (d / "coupon.3mf").exists():
        return d, json.loads((d / "export.json").read_text()), json.loads((d / "shift.json").read_text())
    d.mkdir(parents=True, exist_ok=True); (d / "job.json").write_text(json.dumps(job, indent=1))
    with open(d / "export_blender.log", "w") as lg:
        r = subprocess.run([K.BL, "-b", "--factory-startup", str(T4B), "--python-exit-code", "1", "-P", str(TOOLS / "c7d7slice.py"), "--",
                            str(d / "job.json")], stdout=lg, stderr=subprocess.STDOUT, env=K.ENV)
    if r.returncode:
        raise SystemExit(f"export {name} failed; see {d}")
    exp = json.loads((d / "export.json").read_text())
    bands = () if abs(h - 0.12) < 1e-6 else ((spec["box"][4], spec["box"][5] + 0.5, h),)
    dest, shift, _ = WSP.slice_coupon(d, exp, auto=False, bands=bands)
    (d / "shift.json").write_text(json.dumps(shift)); (d / "key").write_text(key)
    return d, exp, shift


def _tris(d, exp):
    sys.path.insert(0, str(WSP.SCRIPTS))
    import slice as SL
    T = []
    for ob in exp["objects"]:
        for f in SL.facets(d / ob["file"]):
            T.append(np.array(f[3:12], float).reshape(3, 3))
    return np.array(T)


def _chains(segs):
    """G-code order outer-wall polylines: consecutive segments sharing an endpoint (<= 1e-3) chain."""
    ch, cur = [], []
    for s in segs:
        if cur and math.hypot(s[0] - cur[-1][2], s[1] - cur[-1][3]) <= 1e-3:
            cur.append(s)
        else:
            if cur:
                ch.append(np.array(cur))
            cur = [s]
    if cur:
        ch.append(np.array(cur))
    return ch


def _runs_from(chain, p):
    """(closed, length back, length forward) of a polyline about its closest point to p, and that distance."""
    A, B = chain[:, :2], chain[:, 2:4]; e = B - A; ee = (e * e).sum(1); ee[ee == 0] = 1e-30
    u = np.clip(((p - A) * e).sum(1) / ee, 0, 1); dist = np.linalg.norm(A + u[:, None] * e - p, axis=1); k = int(np.argmin(dist))
    L = np.sqrt(ee); cum = np.concatenate([[0], np.cumsum(L)]); at = cum[k] + u[k] * L[k]
    closed = bool(np.linalg.norm(A[0] - B[-1]) <= 0.05)
    return closed, float(at), float(cum[-1] - at), float(dist[k])


def pb_rows(d, exp, shift, sites, h):
    from scipy import ndimage as nd
    seg, sup, feat = WSP.read_gcode(d / "coupon.3mf", shift, want_features=True)
    tops = np.unique(np.round(seg[:, 0], 4)); hs = np.diff(np.concatenate([[0.0], tops]))
    TR = _tris(d, exp); out = []
    for si, s in enumerate(sites):
        sx, sy, sz = s
        lay = [(t, hh) for t, hh in zip(tops, hs) if abs((t - hh / 2) - sz) <= 0.15]
        R = {"site": [round(v, 4) for v in s], "layers": []}
        hw = 2.0; nx = ny = int(2 * hw / RES); x0, y0 = sx - hw, sy - hw
        gx = x0 + RES * (np.arange(nx) + .5); gy = y0 + RES * (np.arange(ny) + .5)
        GX, GY = np.meshgrid(gx, gy, indexing="ij"); rr = np.hypot(GX - sx, GY - sy)
        for li, (t, hh) in enumerate(lay):
            zm = t - hh / 2
            M = WSP._section(TR, zm, x0, y0, nx, ny)
            Ls = seg[np.round(seg[:, 0], 4) == t]; Lf = feat[np.round(seg[:, 0], 4) == t]
            win = (np.maximum(Ls[:, 1], Ls[:, 3]) >= x0 - 1) & (np.minimum(Ls[:, 1], Ls[:, 3]) <= x0 + 2 * hw + 1) & \
                  (np.maximum(Ls[:, 2], Ls[:, 4]) >= y0 - 1) & (np.minimum(Ls[:, 2], Ls[:, 4]) <= y0 + 2 * hw + 1)
            D = WSP._raster(Ls[win][:, 1:6], x0, y0, nx, ny)
            bd = M & ~nd.binary_erosion(M)
            if not bd.any():
                R["layers"].append({"z_top": float(t), "h": float(hh), "note": "no model section in the window"}); continue
            bi = np.argwhere(bd); bp = np.column_stack([gx[bi[:, 0]], gy[bi[:, 1]]]); k = int(np.argmin(np.linalg.norm(bp - [sx, sy], axis=1)))
            p = bp[k]; dsite = float(np.linalg.norm(p - [sx, sy]))
            if dsite > 0.30:
                R["layers"].append({"z_top": float(t), "h": float(hh), "note": f"section boundary {dsite:.3f} from the site"}); continue
            rp = np.hypot(GX - p[0], GY - p[1])
            # gap inside the part: uncovered model components not touching the outline band
            U = M & ~D; lab, n = nd.label(U); outside = nd.binary_dilation(~M, iterations=2)
            gap_int, gap_edge = 0.0, 0.0
            if n:
                edt = nd.distance_transform_edt(U) * RES
                for q in range(1, n + 1):
                    cm = lab == q
                    if not (cm & (rp <= 0.5)).any():
                        continue
                    w_ = 2 * float(edt[cm].max())
                    if (cm & outside).any():
                        gap_edge = max(gap_edge, w_)
                    else:
                        gap_int = max(gap_int, w_)
            # perimeter through the site
            ow = Ls[Lf == OUTER]; best = None
            for c in _chains(ow[:, 1:6]):
                cl, back, fwd, dd = _runs_from(c, p)
                if best is None or dd < best[3]:
                    best = (cl, back, fwd, dd, float(c[0, 4]))
            covered = best is not None and best[3] <= best[4] / 2 + 0.05
            cont = covered and (best[0] or (best[1] >= 0.5 and best[2] >= 0.5))
            # attached: the deposit component at the site reaches beyond r 1.5
            dl, _n = nd.label(D); near = dl[(rp <= 0.25) & D]
            comp = np.isin(dl, np.unique(near[near > 0])) if len(near) else np.zeros_like(D)
            attached = bool(len(near) and (comp & (rr > 1.5)).any())
            # strands: deposit and model residue of a 0.45 opening standing >= 0.45 clear within r 0.6 of the site
            st_d = [sd for cells, sd in WSP._thin(D)[1] if (rp[cells] <= 0.6).any()]
            st_m = [sd for cells, sd in WSP._thin(M)[1] if (rp[cells] <= 0.6).any()]
            ok = covered and cont and attached and gap_int <= 0.10 and not st_d and not st_m
            R["layers"].append({"z_top": float(t), "h": float(hh), "site_to_outline": dsite, "covered": bool(covered),
                                "wall_dist": None if best is None else best[3], "wall_closed": None if best is None else best[0],
                                "wall_back": None if best is None else best[1], "wall_fwd": None if best is None else best[2],
                                "continuous": bool(cont), "attached": attached, "gap_inside_max": gap_int, "edge_loss_max": gap_edge,
                                "strand_deposit": st_d, "strand_model": st_m, "ok": bool(ok)})
        J = [l for l in R["layers"] if "ok" in l]
        R["judged_layers"] = len(J); R["ok"] = bool(J) and all(l["ok"] for l in J)
        out.append(R)
    return out


def pb():
    C = coupon_boxes(); R = {"slicer": slicer_identity(), "coupons": {}}
    for name, spec in C.items():
        for h in (0.12, 0.08):
            d, exp, shift = pb_coupon(name, spec, h)
            R["coupons"][f"{name} @ {h:.2f}"] = {"box": spec["box"], "objects": [o["name"] for o in exp["objects"]],
                                                 "3mf_sha256": K.sha(d / "coupon.3mf"), "sites": pb_rows(d, exp, shift, spec["sites"], h)}
            print(name, h, [s["ok"] for s in R["coupons"][f"{name} @ {h:.2f}"]["sites"]], flush=True)
    (WK / "pb.json").write_text(json.dumps(R, indent=1))
    return R


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what in ("pa", "all"):
        R = pa()
        for k, v in R.items():
            from collections import Counter
            print(k, len(v), Counter(r["class"] for r in v))
    if what in ("pb", "all"):
        pb()
