"""§25.14a support gates on a two-object weld P4 slice.
usage: c25_sup25.py P4DIR [--xctl DIR ...]
(1) CROSSING: support samples (.02 spacing) of one object inside the other object's CAD section shrunk .10 (L-support in E,
    E-support in L), every support course. PASS = 0. Control: each --xctl DIR (pilot-11 supports) must FAIL (> 0).
(2) DOOR FACE: support contact on the door's visible outer face = for every down-facing door triangle above the first layer
    (n_z < -.5 in the bed frame, bed contact included), the area of its xy projection covered by support deposited on a course whose top
    lies in [z_face - .25, z_face + .02]. Kit (both streams) <= C21 x 1.10 (C21 Gear_L_<fam> measured identically through the same
    run262 door mesh). Control: the kit with a support pad injected under the whole door face must FAIL.
"""
import sys, json, numpy as np
from pathlib import Path
A = sys.argv[1:]; MAIN = A[0]; XCTL = A[A.index("--xctl") + 1:] if "--xctl" in A else []
P = str(Path(__file__).resolve().with_name("c25_weldgate25.py"))
SRC = open(P).read().split("ok, res = gate(MAIN)")[0]
import shapely as shp

def crossing(dd):
    sys.argv = ["x", dd]; ns = {"__name__": "x", "__file__": P}; exec(SRC, ns)
    D = Path(dd); lay, geo, legs, roads, zall = ns["load"](D); W = ns["W"]; out = {}
    for k in legs:
        (leg, E, L), wd = ns["cad"](D, geo, lay, k)
        for own, oth, nm in ((k, E, "L-sup in E"), (k + "~E", L, "E-sup in L")):
            s = [r for r in roads.get(own, []) if r[0].startswith("Support")]; hits = 0; zs = set()
            for z in sorted(set(r[1] for r in s)):
                sec = W.section(oth, (z - .06 - 2.155) if z > .2 else .1 - 2.155).buffer(-.10)
                sm = ns["samples"]([r for r in s if r[1] == z], .02)
                h = int(shp.contains_xy(sec, sm[:, 0], sm[:, 1]).sum()); hits += h
                if h: zs.add(round(z, 3))
            out[f"{k} {nm}"] = dict(roads=len(s), hits=hits, courses=sorted(zs))
    return out

res = dict(crossing=crossing(MAIN)); xn = sum(v["hits"] for v in res["crossing"].values())
print(f"25.14a CROSSING {'PASS' if xn == 0 else 'FAIL'} samples {xn} (== 0)", json.dumps(res["crossing"]))
ok = xn == 0
for c in XCTL:
    cx = crossing(c); n = sum(v["hits"] for v in cx.values()); res.setdefault("xctl", {})[c] = cx
    assert n > 0, ("crossing control passed", c)
    print(f"  NEGATIVE CONTROL OK crossing on {Path(c).name} (pilot-11 supports): {n} samples (> 0) -> FAIL")

# ---- door outer face (leg25 machinery for roads and the C21 mapping)
sys.argv = ["x", MAIN]; L25 = str(Path(P).with_name("c25_leg25.py"))
g = {"__name__": "x", "__file__": L25}; exec(open(L25).read().split('if __name__ == "__main__":')[0], g)
D = Path(MAIN); lay = {k: v for k, v in json.loads((D / "slice/layout.json").read_text()).items() if "~" not in k}
raw, roads = g["load_roads"](D); C21LAY = json.loads((g["C21"] / "data/layout.json").read_text()); _, r21 = g["load_roads"](g["C21DIR"])
tm = g["tm"]; sh = g["sh"]; Polygon = g["Polygon"]

def door_faces(fam, M3, t3):
    nm = "Door12" if fam == "Wing" else "Door13"
    m = tm.load(Path("c25-run262") / f"L_{fam}" / f"leg-{nm}.stl", process=False)
    v = np.einsum("ij,nj->ni", M3, m.vertices) + t3; T = v[m.faces]
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); a = np.linalg.norm(n, axis=1); n = n / np.maximum(a, 1e-12)[:, None]
    sel = n[:, 2] < -.5   # all down-facing door faces (the outer face lies on the bed in the door-face-down orientation)
    bins = {}
    for t in T[sel]:
        p = Polygon(t[:, :2])
        if p.area > 1e-9: bins.setdefault(round(float(t[:, 2].mean()), 2), []).append(p.buffer(0))
    return {z: sh.union_all(ps) for z, ps in bins.items()}

def contact(faces, sup):
    tot = 0.
    for zf, P in faces.items():
        fp = [f for z, f in sup.items() if zf - .25 <= z <= zf + .02]
        if fp: tot += sh.union_all(fp).intersection(P).area
    return tot

dres = {}
for k in lay:
    fam = k.split("_")[2]; hand = k.split("_")[1]
    mir = np.diag([1, -1 if hand == "R" else 1, 1])
    Mk = np.array(lay[k]["rot"]) @ mir; tk = np.array(lay[k]["offset"])
    gk = f"Gear_{hand}_{fam}"; R21 = np.array(C21LAY[gk]["rot"]); off = np.array(C21LAY[gk]["offset"])
    T = np.array(g["TT"][fam]) * [1, 1 if hand == "L" else -1, 1]; Mc = R21 @ mir; tc = R21 @ T + off
    fk = door_faces(fam, Mk, tk); fc = door_faces(fam, Mc, tc)
    sk = {z: g["footprint"](r) for (j, z, s), r in roads.items() if s and j is not None and j.split("~")[0] == k}
    sc = {z: g["footprint"](r) for (j, z, s), r in r21.items() if s and j == gk}
    ak, ac = contact(fk, sk), contact(fc, sc)
    lim = ac * 1.10 + 1e-6; face_area = sum(P.area for P in fk.values())
    dres[k] = dict(kit=round(ak, 4), c21=round(ac, 4), limit=round(lim, 4), face_area=round(face_area, 4), ok=ak <= lim)
    ok &= ak <= lim
    print(f"25.14a DOOR-FACE {k} {'PASS' if ak <= lim else 'FAIL'} support contact {ak:.4f} mm^2 (<= C21 {ac:.4f} x1.10 = {lim:.4f}); "
          f"down-facing door face {face_area:.4f} mm^2 (of which on the bed {sum(P.area for z, P in fk.items() if z <= .01):.4f})")
    pad = dict(sk); pad.update({z: sh.union_all([sk.get(z, Polygon()), P]) for z, P in fk.items()})   # support coplanar with every face
    an = contact(fk, pad); assert an > lim, ("door control passed", k, an, lim)
    print(f"  NEGATIVE CONTROL OK door face with a support pad under it: {an:.4f} (> {lim:.4f}) -> FAIL")
res["door"] = dres
(D / "sup25.json").write_text(json.dumps(res, indent=1, default=str))
print("SUPPORT GATES", "PASS" if ok else "FAIL")
