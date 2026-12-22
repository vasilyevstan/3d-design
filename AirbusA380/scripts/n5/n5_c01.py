"""C01: P6 nose-door connector. Keep the door STL and the stand; replate P6 with local tree support under the doors
only (object setting on N-doors), then gate the ACTUAL door strip in the deposited G-code.

    n5_c01.py slice DEST            re-slice P6 from stand/s7 inputs with doors support on, then gate
    n5_c01.py gate SLICED.3mf [N]   gate plate N of an archive (default 1)

Door gate (every layer of the door box, model beads):
  * first layer: exactly 2 door feet;
  * no isolated start: every model component of layer n overlaps its backing by >= 0.03 mm2,
    backing = model footprint of layer n-1 + planned support whose top is within the support top gap + one layer;
  * a spanning start (component > 50 % unbacked, half-perimeter > 2 mm) needs >= 0.03 mm2 backing at BOTH ends of its
    long axis (0.35 mm end windows);
  * one connected result (layer-to-layer overlap graph of model components = 1).
Controls (each must FAIL): the frozen s7 P6 (unsupported start), and the challenger's landing control on the actual
connector course (two synthetic landings at L-1, delete one)."""
import sys, io, json, shutil, zipfile
from pathlib import Path
import numpy as np, shapely as sh
sys.path[:0] = [str(Path(__file__).resolve().parent)]
sys.path.append(str(Path(__file__).resolve().parents[1]))  # repo AirbusA380/scripts helpers
from coupon_paths import parse_gcode

N5 = Path(__file__).resolve().parents[2]
S7 = N5/"stand/s7"
DOOR_SUPPORT = {"enable_support": "1", "support_type": "tree(auto)", "support_on_build_plate_only": "1",
                "support_remove_small_overhang": "0"}
MIN_BACK, END, ZMAX = 0.03, 0.35, 5.3


def layers(raw, zmax=ZMAX):
    def lim():
        for line in io.StringIO(raw.decode()):
            if line.startswith("; Z_HEIGHT:") and float(line.split(":")[1]) > zmax:
                break
            yield line
    return parse_gcode(lim())[0]


def cap(b):
    return sh.buffer(b.path, b.radius, quad_segs=12)


def fp(L, box, model=True):
    bs = [b for b in L.beads if (not b.auxiliary if model else "support" in b.feature.lower())
          and sh.box(*b.bbox).intersects(box)]
    return sh.union_all([cap(b) for b in bs]).intersection(box) if bs else sh.Polygon()


def ends(c):
    """Two END-deep windows at the ends of a component's long axis (minimum rotated rectangle)."""
    r = np.asarray(c.minimum_rotated_rectangle.exterior.coords)[:4]
    e = [np.linalg.norm(r[(i+1) % 4]-r[i]) for i in range(4)]
    i = int(np.argmax(e[:2]))
    a, b = r[i], r[(i+1) % 4]                          # long edge a->b; the opposite long edge is r[i+2]->r[i+3]
    u = (b-a)/max(np.linalg.norm(b-a), 1e-9)
    w = r[(i+3) % 4]-a                                  # across
    d = min(END, np.linalg.norm(b-a)/2)
    s = lambda p0: sh.Polygon([p0, p0+u*d, p0+u*d+w, p0+w]).buffer(.03)
    return s(a), s(b-u*d)


def gate(raw, box, gap=0.12, inject=None):
    Ls = [L for L in layers(raw) if not fp(L, box).is_empty or not fp(L, box, False).is_empty]
    rows, nodes, edges, fails = [], [], [], []
    first = next(k for k, L in enumerate(Ls) if not fp(L, box).is_empty)
    feet = sh.get_parts(fp(Ls[first], box))
    if len(feet) != 2:
        fails.append(("feet", len(feet)))
    prev_comps = [(first, j) for j in range(len(feet))]
    nodes += prev_comps
    comps_prev = list(feet)
    worst = (9., None)
    for k in range(first+1, len(Ls)):
        L, P = Ls[k], Ls[k-1]
        m = fp(L, box)
        if m.is_empty:
            continue
        sup = sh.union_all([fp(Q, box, False) for Q in Ls[:k] if L.z-gap-L.h-1e-6 <= Q.z < L.z] or [sh.Polygon()])
        back = fp(P, box).union(sup)
        if inject is not None:
            back = inject(k, L, back)
        cs = sh.get_parts(m)
        for j, c in enumerate(cs):
            e1, e2 = ends(c)
            b1, b2 = c.intersection(e1).intersection(back).area, c.intersection(e2).intersection(back).area
            tot = c.intersection(back).area
            bridge = (c.area-tot) > .5*c.area and c.length/2 > 2.   # mostly unbacked and long: a spanning start
            ok = tot >= MIN_BACK and (not bridge or min(b1, b2) >= MIN_BACK)
            if bridge and min(b1, b2) < worst[0]:
                worst = (min(b1, b2), (round(L.z, 3), round(c.area, 4), [round(v, 3) for v in c.bounds], round(b1, 4), round(b2, 4)))
            if not ok:
                fails.append(("start", round(L.z, 3), [round(v, 3) for v in c.bounds], round(c.area, 4), round(b1, 4), round(b2, 4), round(tot, 4)))
            nodes.append((k, j))
            edges += [((k, j), (k-1, i)) for i, q in enumerate(comps_prev) if c.intersects(q)]
        comps_prev = cs
    # connected result over the model-only layer graph
    par = {n: n for n in nodes}
    def root(a):
        while par[a] != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    for a, b in edges:
        if b in par:
            par[root(a)] = root(b)
    bodies = len({root(n) for n in nodes})
    if bodies != 1:
        fails.append(("bodies", bodies))
    return dict(pass_=not fails, feet=len(feet), bodies=bodies, layers=len(Ls), worst_end_backing=worst, fails=fails[:12], nfails=len(fails))


def door_box(path, n=1):
    from xml.etree import ElementTree as ET
    with zipfile.ZipFile(path) as z:
        cfg = ET.fromstring(z.read("Metadata/model_settings.config"))
        for o in cfg.findall("object"):
            if any(m.get("key") == "name" and "N-doors" in m.get("value") for m in o.findall("metadata")):
                pass
    # door bed box from the STL actually sliced (stand/sN N-doors-1.stl is written in bed coordinates)
    import trimesh
    v = trimesh.load(Path(path).parent/"N-doors-1.stl").vertices
    lo, hi = v.min(0), v.max(0)
    return sh.box(lo[0]-.4, lo[1]-.4, hi[0]+.4, hi[1]+.4)


def gcode(path, n=1):
    with zipfile.ZipFile(path) as z:
        return z.read(f"Metadata/plate_{n}.gcode")


def run_gate(path, n=1, box=None):
    box = box or door_box(path, n)
    raw = gcode(path, n)
    g = gate(raw, box)
    print("C01 DOOR GATE", "PASS" if g["pass_"] else "FAIL", path, "plate", n, {k: v for k, v in g.items() if k != "pass_"}, flush=True)
    # control 1: the frozen s7 P6 (unsupported connector start) must fail
    c1 = gate(gcode(S7/"sliced.3mf"), door_box(S7/"sliced.3mf"))
    # control 2 (challenger landing control) on the actual connector course of THIS slice: find the first layer whose
    # model component spans the door gap; replace its backing by two synthetic end landings (must pass), then delete one.
    Ls = layers(raw)
    gapbox = sh.box(box.bounds[0], (box.bounds[1]+box.bounds[3])/2-1.5, box.bounds[2], (box.bounds[1]+box.bounds[3])/2+1.5)
    k0 = next(k for k, L in enumerate(Ls) if any(c.intersects(gapbox) and c.bounds[3]-c.bounds[1] > 3.5 for c in sh.get_parts(fp(L, box))))
    zc = Ls[k0].z
    strip = max(sh.get_parts(fp(Ls[k0], box)), key=lambda c: c.intersection(gapbox).area)
    e1, e2 = ends(strip)
    def two(k, L, back):
        return e1.union(e2) if abs(L.z-zc) < 1e-6 else back          # backing = the two synthetic landings only
    def one(k, L, back):
        return e1 if abs(L.z-zc) < 1e-6 else back                     # one landing deleted
    t2, t1 = gate(raw, box, inject=two), gate(raw, box, inject=one)
    land = lambda inj: [round(strip.intersection(e).intersection(inj(k0, Ls[k0], fp(Ls[k0-1], box))).area, 4) for e in (e1, e2)]
    ok = (not c1["pass_"]) and (not t1["pass_"]) and t2["pass_"] == g["pass_"]
    print(f"C01 controls: frozen s7 P6 -> {'FAIL' if not c1['pass_'] else 'PASS'} ({c1['nfails']} fails, first {c1['fails'][:1]}); "
          f"connector course Z {zc:.2f}: two synthetic landings {land(two)} -> {'PASS' if t2['pass_'] else 'FAIL'}, "
          f"one deleted {land(one)} -> {'FAIL' if not t1['pass_'] else 'PASS'} | " + ("NEGATIVE CONTROL OK" if ok else "NEGATIVE CONTROL FAILED"), flush=True)
    return g["pass_"] and ok, dict(gate=g, frozen_s7=c1, two=t2, one=t1, connector_z=zc)


def slice_(dst, doors=None):
    from airframe_plates import assemble_plates, run
    from c2_issue import plate_costs
    from coupon_slice import BS
    dst.mkdir(parents=True, exist_ok=False)
    for f in ("Stand-1.stl", "N-doors-1.stl"):
        shutil.copy2(S7/f, dst/f)
    if doors:   # shape-critic fix 1: tucked door, placed by the s7 door offset (same X/Z; Y stays centred on 128)
        import trimesh
        old = np.load(N5/"gear/g7/parts/N-doors.npz")["v"]
        off = trimesh.load(S7/"N-doors-1.stl").vertices.min(0)-old.min(0)
        d = np.load(doors)
        trimesh.Trimesh(d["v"]+off, d["f"], process=False).export(dst/"N-doors-1.stl")
        print("C01 doors", doors, "offset", off.round(5).tolist(), flush=True)
    objs = json.loads((S7/"objects.json").read_text())
    objs["2"]["settings"] = dict(DOOR_SUPPORT)
    (dst/"objects.json").write_text(json.dumps(objs, indent=1))
    pl = json.loads((S7/"plates.json").read_text())
    for o in pl["plates"][0]["objects"]:
        o["path"] = str(dst/Path(o["path"]).name)
    (dst/"plates.json").write_text(json.dumps(pl, indent=2))
    assemble_plates(dst)
    run(dst, "sliced", [BS, "--slice", "1", "--export-3mf", dst/"sliced.3mf", dst/"trial.3mf"])
    (cost,), _ = plate_costs(dst/"sliced.3mf")
    print("C01 P6 slice", cost["time"], cost["grams"], cost["transitions"], flush=True)
    ok, rec = run_gate(dst/"sliced.3mf")
    (dst/"c01.json").write_text(json.dumps(dict(cost=cost, **rec), indent=1, default=str))
    return ok


if __name__ == "__main__":
    if sys.argv[1] == "slice":
        sys.exit(0 if slice_(Path(sys.argv[2]).resolve(), sys.argv[3] if len(sys.argv) > 3 else None) else 1)
    p = Path(sys.argv[2]).resolve()
    sys.exit(0 if run_gate(p, int(sys.argv[3]) if len(sys.argv) > 3 else 1, door_box(S7/"sliced.3mf"))[0] else 1)
