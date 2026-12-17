"""§25.14b per-element source map: for each G7 element of a kit plate, at the kit's worst-D course, the voids (holes() method), their
leg-local position, whether C21's deposit covers the same leg-local spot, and run262-leg vs C21-stock CAD section areas there.
usage: c25_src25.py P4DIR [--excl=0.95]"""
import sys, json
from pathlib import Path
sys.argv = [sys.argv[0], sys.argv[1]] + sys.argv[2:]
__file__ = str(Path(__file__).resolve().with_name("c25_leg25.py"))
exec(open(__file__).read().split('if __name__ == "__main__":')[0])
_excl = next((float(a_.split("=")[1]) for a_ in sys.argv if a_.startswith("--excl=")), None)
_lay = json.loads((D / "slice/layout.json").read_text())
if any("weld" in v_ for v_ in _lay.values()) or _excl:
    WELD = dict(Rc=_excl or float(next(v_ for v_ in _lay.values() if "weld" in v_)["weld"]["Rc"]))
lay = {k_: v_ for k_, v_ in _lay.items() if "~" not in k_}
raw, roads = load_roads(D)
C21LAY = json.loads((C21 / "data/layout.json").read_text()); raw21, r21 = load_roads(C21DIR)
rep = json.loads((D / "leg25.json").read_text()); c21p = c21_parity(r21, C21LAY)
def model_fp(rd, j, z):
    rs = [q for (jj, zz, s), r in rd.items() if jj is not None and jj.split("~")[0] == j and abs(zz - z) < 1e-6 and not s for q in r]
    return footprint(rs) if rs else Polygon()
out = {}
for k in lay:
    fam = k.split("_")[2]; hand = k.split("_")[1]
    mir = np.diag([1, -1 if hand == "R" else 1, 1]); Mk = np.array(lay[k]["rot"]) @ mir; tk = np.array(lay[k]["offset"])
    g = f"Gear_{hand}_{fam}"; R21 = np.array(C21LAY[g]["rot"]); off = np.array(C21LAY[g]["offset"])
    T = np.array(TT[fam]) * [1, 1 if hand == "L" else -1, 1]; Mc = R21 @ mir; tc = R21 @ T + off
    A = Mc @ np.linalg.inv(Mk)   # kit bed -> C21 bed (xy part; z offsets equal on the shared layer grid, checked below)
    def to21(geom):
        return sh.affinity.affine_transform(geom, [A[0, 0], A[0, 1], A[1, 0], A[1, 1], *(tc[:2] - (A @ tk)[:2])])
    legk = bed_mesh(D, k, lay); st = stock_mesh(fam); leg21 = tm.Trimesh(np.einsum("ij,nj->ni", Mc, st.vertices) + tc, st.faces, process=False)
    import os
    VOL = {n: tm.Trimesh(np.einsum("ij,nj->ni", R21, (mm := tm.load(C21 / "stl" / n, process=False)).vertices) + off, mm.faces, process=False)
           for n in sorted(os.listdir(C21 / "stl")) if n.startswith(g + "_")}
    km = rep[k]["G7"]["kit_measure"]["parts"]; par = c21p[g]["parts"]
    for nm, v in km.items():
        z = v["D_at"]; h = .12; mid = z - h / 2
        f = Path("c25-run262") / f"L_{fam}" / f"leg-{nm}.stl"
        m = tm.load(f, process=False); m = tm.Trimesh(np.einsum("ij,nj->ni", Mk, m.vertices) + tk, m.faces, process=False)
        sec = section(m, mid)
        if WELD: sec = sec.difference(Point(tk[0], tk[1]).buffer(WELD["Rc"] + .10, 256))
        dep = model_fp(roads, k, z); dep21 = model_fp(r21, g, z + (tc[2] - tk[2]))
        lk = section(legk, mid); l21 = section(leg21, mid + (tc[2] - tk[2]))
        vs = []
        for piece in sh.get_parts(dep):
            for ring in piece.interiors:
                p = Polygon(ring).difference(dep)
                for vv in sh.get_parts(p.intersection(sec.intersection(lk))):
                    if vv.area > .0019 and not vv.buffer(-.025).is_empty:
                        v21 = to21(vv); loc = np.linalg.inv(Mk) @ (np.array([vv.centroid.x, vv.centroid.y, mid]) - tk)
                        z21 = mid + tc[2] - tk[2]; cv = {}
                        for n_, vm in VOL.items():
                            s_ = section(vm, z21)
                            if not s_.is_empty and s_.intersects(v21.buffer(1.5)):
                                cv[n_.split("_", 3)[3][:-4]] = dict(area=round(s_.intersection(v21.buffer(1.5)).area, 3), overlap=round(v21.intersection(s_).area / vv.area, 3), bdist=round(s_.boundary.distance(v21.centroid), 3))
                        vs.append(dict(c21_volumes=cv, D=round(disk(vv), 4), area=round(vv.area, 4), local=np.round(loc, 3).tolist(),
                                       c21_filled=round(v21.intersection(dep21).area / vv.area, 3),
                                       in_c21_stock=round(v21.intersection(l21).area / vv.area, 3)))
        vs.sort(key=lambda d_: -d_["D"])
        lk21 = to21(lk); dif = lk21.symmetric_difference(l21)
        isl = dict(run262=round(lk.area, 4), c21=round(l21.area, 4), symdiff=round(dif.area, 4),
                   symdiff_parts=[(round(q_.area, 4), np.round((np.linalg.inv(Mc) @ (np.array([q_.centroid.x, q_.centroid.y, mid + tc[2] - tk[2]]) - tc)), 3).tolist())
                                  for q_ in sorted(sh.get_parts(dif), key=lambda q_: -q_.area)[:3] if q_.area > .001])
        s21 = to21(sec)
        out[f"{k}/{nm}"] = dict(z=z, kit_D=v["D"], c21_D=par[nm]["D"], kit_cover=v["cover"], c21_cover=par[nm]["cover"],
                                cad_part=round(sec.area, 4), run262_leg_in_part=round(lk.intersection(sec).area, 4),
                                c21_stock_in_part=round(l21.intersection(s21).area, 4),
                                dep_kit_in_part=round(dep.intersection(sec).area, 4), dep_c21_in_part=round(dep21.intersection(s21).area, 4), voids=vs[:3], island=isl,
                                uncov=[(round(q_.area, 4), round(disk(q_), 3), np.round(np.linalg.inv(Mk) @ (np.array([q_.centroid.x, q_.centroid.y, mid]) - tk), 3).tolist(), round(to21(q_).intersection(dep21).area / q_.area, 2), round(to21(q_).intersection(sh.union_all([section(vm, mid + tc[2] - tk[2]) for vm in VOL.values()])).area / q_.area, 2), round(q_.distance(lk.exterior if lk.geom_type == 'Polygon' else lk.boundary), 3)) for q_ in sorted(sh.get_parts(sec.difference(dep)), key=lambda q_: -q_.area)[:4] if q_.area > .002],
                                sec_w=round(disk(max(sh.get_parts(sec), key=lambda q_: q_.area)), 3))
        print(f"{k}/{nm}", json.dumps(out[f'{k}/{nm}']), flush=True)
(D / "src25.json").write_text(json.dumps(out, indent=1))
