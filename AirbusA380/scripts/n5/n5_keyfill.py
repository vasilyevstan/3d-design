"""A2 key chamfer 0.40 -> 0.65: socket-corner fill as a LOCAL exact union on the packed fb14 slots (no re-conditioning),
and the same fill in the w6 wing socket. Fill = corner triangle whose hypotenuse is the new socket chamfer line
(leg CHAMF + SOCK_CL(2 - sqrt2) = 0.7086 new from the socket corner), legs pushed 0.03 new into the wall, Z land .. roof+0.03.
Gate: every slot's topology dict identical to fb14 (the accepted 4 + 2 crossings); the fill touches one slot per socket.
usage: n5_keyfill.py FB14 FB_OUT WING_IN WING_OUT"""
import sys, json, math, shutil, os
from pathlib import Path
import numpy as np, manifold3d as md
import igl.copyleft.cgal as cg
sys.path.insert(0, str(Path(__file__).parent))
sys.path.append(str(Path(__file__).resolve().parents[1]))  # repo AirbusA380/scripts helpers
from c3_audit import topo
K = 1.45460; G = 2.**-16
TEN = (1.60, 2.20, 3.50); CL = .10; TIP = .10; CH_NEW = .65; E = .03; RAKE = 1.8
SOCK = dict(BLGL=(147.90, -10.528, 8.256256039055996, -1), BLGR=(147.90, 10.528, 8.256305311016959, 1))
NLG = dict(xt=20.29985491433917, roof=15.90)
KEYS = ("open", "three", "four", "higher", "duplicates", "zero", "bowties", "crossings")


def tool(sg, depth, z0, xc, yc, raked=0.):
    hx = TEN[0]/2+CL; hy = TEN[1]/2+CL; c = CH_NEW+CL*(2-math.sqrt(2))
    yi = -sg*hy
    pts = [(-hx-E, yi-sg*E), (-hx-E, yi+sg*(c+E)), (-hx+c+E, yi-sg*E)]
    cs = md.CrossSection([pts])
    if cs.area() <= 0:
        cs = md.CrossSection([pts[::-1]])
    m = cs.extrude(depth+TIP+E)
    if raked:
        m = m.rotate((0, raked, 0))
    return m.translate((xc, yc, z0))


def mesh(m):
    a = m.to_mesh64(); return np.asarray(a.vert_properties)[:, :3].astype(float), np.asarray(a.tri_verts).astype("i8")


def man(v, f):
    return md.Manifold(md.Mesh64(np.ascontiguousarray(v, float), np.ascontiguousarray(f, "u8")))


def tdict(v, f):
    t = topo(v, f); return {k: int(t[k]) for k in KEYS}


def main(fb, out, wi, wo):
    fb, out, wi, wo = map(Path, (fb, out, wi, wo))
    rep = dict(chamfer_new=CH_NEW, socket_leg_new=CH_NEW+CL*(2-math.sqrt(2)), tools={})
    tools = {k: tool(sg, TEN[2], z, x, y) for k, (x, y, z, sg) in SOCK.items()}
    tools["NLG"] = tool(1, TEN[2], NLG["roof"], NLG["xt"], 0., raked=RAKE)
    # old frame, on the pack grid
    told = {}
    for k, t in tools.items():
        v, f = mesh(t.scale((1/K, 1/K, 1/K))); v = np.round(v/G)*G; told[k] = (v, f)
        rep["tools"][k] = dict(mm3_new=t.volume())
    one = json.loads((fb/"one-piece.json").read_text())
    slots = {}
    for k in "1234":
        z = np.load(fb/"parts"/f"Fuselage-{k}.npz"); slots[k] = (z["v"].astype(float), z["f"].astype("i8"))
    before = {k: {a: int(one["slots"][k]["topology"][a]) for a in KEYS} for k in slots}   # fb14 recorded (same topo on the same packed arrays)
    rep["topology_before"] = before
    new = dict(slots); rep["owners"] = {}
    for k, (tv, tf) in told.items():
        T = man(tv, tf)
        ov = {s: (T ^ man(*new[s])).volume()*K**3 for s in new}
        own = max(ov, key=ov.get)
        others = {s: o for s, o in ov.items() if s != own}
        fill_space = T.volume()*K**3-sum(ov.values())
        rep["owners"][k] = dict(owner=own, overlap_new=ov, fill_mm3_new=fill_space)
        print(k, "owner slot", own, "overlaps", {s: round(o, 5) for s, o in ov.items()}, "fill %.4f mm3 new" % fill_space, flush=True)
        if max(others.values()) > 1e-6:
            raise ValueError(("fill touches a second slot", k, others))
        v, f, _ = cg.mesh_boolean(new[own][0], new[own][1], tv, tf, "union")
        v = np.round(np.asarray(v, float)/G)*G
        new[own] = (v.astype(np.float32).astype(float), np.asarray(f, "i8"))
    after = {k: (tdict(*new[k]) if new[k] is not slots[k] else before[k]) for k in new}
    rep["topology_after"] = after
    same = after == before
    for k in "1234":
        print("slot", k, "before", before[k], "after", after[k], flush=True)
    print("A2 KEYFILL topology unchanged:", "PASS" if same else "FAIL", flush=True)
    # control: a fill pushed 0.30 new into the tenon space changes nothing in topology but must show in the key check;
    # topology control: the same union WITHOUT grid snap of the tool must not be what we ship (reported only).
    if not same:
        (out.parent/(out.name+"-FAILED.json")).write_text(json.dumps(rep, indent=1))
        print("FALLBACK (announced): keep the 0.40 key, body stays fb14"); sys.exit(1)
    shutil.copytree(fb, out, symlinks=False, ignore=shutil.ignore_patterns("parts"))
    (out/"parts").mkdir()
    for k in "1234":
        v, f = new[k]
        np.savez(out/"parts"/f"Fuselage-{k}.npz", v=v.astype(np.float32), f=f.astype("i4"))
        np.savez(out/"parts"/f"Fuselage-{k}-fs64.npz", v=v, f=f)
    one["n5"]["A2_keyfill"] = rep
    (out/"one-piece.json").write_text(json.dumps(one))
    # wing (single part, new frame): same fill on the WLG socket
    wj = json.loads((wi/"wing-n5.json").read_text()); s = wj["socket"]
    wz = np.load(wi/"Wing-R-n5.npz"); W = man(wz["v"], wz["f"])
    T = tool(1, s["tenon_depth"], s["land_Z"], s["X"], s["Y"])
    ov = (T ^ W).volume(); W2 = W+T
    wo.mkdir(parents=True, exist_ok=False)
    for p in wi.iterdir():
        if p.name != "Wing-R-n5.npz":
            shutil.copy2(p, wo/p.name)
    v, f = mesh(W2)
    np.savez(wo/"Wing-R-n5.npz", v=v, f=f)
    wt = tdict(v.astype(np.float32), f)
    print("wing fill %.4f mm3, components %d, topology %s" % (W2.volume()-W.volume(), len(W2.decompose()), wt), flush=True)
    rep["wing"] = dict(fill_mm3=W2.volume()-W.volume(), overlap=ov, topology=wt)
    (out/"keyfill.json").write_text(json.dumps(rep, indent=1))
    ok = len(W2.decompose()) == 1 and not any(wt.values())
    print("A2 KEYFILL wing:", "PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main(*sys.argv[1:5])
