"""N5 gate G12 print (ruling I), on one sliced plate (coupon_paths deposit model, actual bead radii):
 1 isolated starts: a model footprint island (area >= 0.02 mm2) on layer n > 1 that overlaps neither layer n-1 model
   nor any of the last 3 support layers (c3_audit.deposited_hull logic)                              -> must be 0;
 2 feature width (C04 local thickness): footprint minus its opening by r 0.2249 (= every part of the footprint that
   no 0.45 disc fits in), pieces with area >= 0.02 and length >= 0.45, overlapping such a piece on layer n-1 -> must be 0;
 3 bridge backing (C04 n-1 only): every Bridge strand >= 1.0 long lands >= 0.03 of centreline on the backing within 1.0
   of each end; backing = layer n-1 model + layer n-1 support only                                   -> must be 0 unanchored;
 4 AMS slot and settings after reopen: every part Fuselage-k has extruder k, every object keeps objects.json settings;
 5 fresh paths: the sliced 3MF meshes are this body (triangle sums, n5_g1.tris_in) AND the plate G-code bytes are the
   recorded ones (SHA-256 == --expect, the payload SHA written when the plate was sliced or packed).
Controls (each must be detected): floating 0.5 mm square island; a 0.40 wide single-bead feature; the anchor disc
(r 0.5) under one bridge end deleted; Fuselage-2 moved to slot 1; one object setting changed; stale kit-11 P1 (p0).
usage: n5_g12.py SLICED_DIR BODY_DIR STALE_DIR"""
import sys, io, re, json, zipfile
from pathlib import Path
from collections import deque
import numpy as np, shapely as sh, shapely.ops
sys.path.insert(0, str(Path(__file__).parent))
sys.path.append(str(Path(__file__).resolve().parents[1]))  # repo AirbusA380/scripts helpers
from coupon_paths import parse_gcode
from n5_g1 import tris_in
WMIN, AMIN, ANCH = .45, .02, .03
INJ_ISL = sh.box(1, 1, 1.5, 1.5)
INJ_THIN = sh.LineString([(3, 1), (6, 1)]).buffer(.20)


def fp(bs):
    return sh.union_all(sh.buffer([b.path for b in bs], [b.radius for b in bs])) if bs else sh.Polygon()


def solid(bs):
    """printed cross-section: bead footprint with the voids between sparse-infill lines filled (sparse infill is
    interior fill, not a feature; a void whose boundary touches no sparse-infill bead is a real hole and stays)"""
    m = fp(bs); sp = [b for b in bs if b.feature == "Sparse infill"]
    if not sp or m.is_empty:
        return m
    spf = fp(sp).buffer(.01)
    out = []
    for p in sh.get_parts(m):
        keep = [r for r in p.interiors if not sh.Polygon(r).boundary.intersects(spf)]
        out.append(sh.Polygon(p.exterior, keep))
    return sh.union_all(out)


def thin(model):
    """local thickness: the parts of the footprint not covered by its opening with a 0.45 disc"""
    r = WMIN/2-1e-4
    op = model.buffer(-r, quad_segs=8).buffer(r+1e-3, quad_segs=8)
    out = []
    core = op.buffer(.15, quad_segs=4)
    for p in sh.get_parts(model.difference(op)):
        if p.area < AMIN:
            continue
        # a feature reaches > 0.15 beyond the 0.45-wide body; bead-scallop fringe along a curved wall does not
        if p.difference(core).area < .01:
            continue
        rr = p.minimum_rotated_rectangle
        c = np.asarray(rr.exterior.coords) if rr.geom_type == "Polygon" else np.zeros((2, 2))
        if max(np.hypot(*(c[1]-c[0])), np.hypot(*(c[2]-c[1])) if len(c) > 2 else 0) >= WMIN:
            out.append(p)
    return out


def anchored(path, back):
    """strand landing: within the first / last min(1.0, L/2) of the strand, the centreline length lying on the backing
    footprint must be >= ANCH (zig-zag turn points themselves may hang just outside the backing)."""
    L = path.length; e = min(1., L/2)
    a, b = sh.ops.substring(path, 0, e), sh.ops.substring(path, L-e, L)
    return a.intersection(back).length >= ANCH, b.intersection(back).length >= ANCH


def chunk(args):
    path, a, b, mid = args
    import pickle
    layers = pickle.load(open(path, "rb"))
    return run(layers, a, b, mid)


def merge_strands(brs, tol=1e-3, ang=10.):
    """consecutive collinear Bridge moves (end == next start, direction within ang deg) -> one strand"""
    out, cur = [], None
    for b in brs:
        c = list(b.path.coords)
        if cur is not None and np.hypot(*np.subtract(cur[-1], c[0])) < tol:
            d0 = np.subtract(cur[-1], cur[-2]); d1 = np.subtract(c[-1], c[0])
            cosv = np.dot(d0, d1)/(np.linalg.norm(d0)*np.linalg.norm(d1)+1e-12)
            if cosv > np.cos(np.radians(ang)):
                cur += c[1:]; continue
        if cur is not None:
            out.append(sh.LineString(cur))
        cur = c
    if cur is not None:
        out.append(sh.LineString(cur))
    return out


def run(layers, a=0, b=None, mid=None):
    b = len(layers) if b is None else b
    mid = len(layers)//2 if mid is None else mid
    previous = sh.Polygon(); supports = deque(maxlen=3)
    if a > 0:
        for L in layers[max(0, a-3):a]:
            supports.append(fp([x for x in L.beads if "support" in x.feature.lower()]))
        previous = fp([x for x in layers[a-1].beads if not x.auxiliary])
    iso, narrow, unanch, caps = [], [], [], []
    prev_thin = thin(solid([x for x in layers[a-1].beads if not x.auxiliary])) if a > 0 else []
    ctl = dict(island=False, thin=False, anchor=None)
    nbridge = 0
    for n, layer in enumerate(layers[a:b], a+1):
        obj = [b for b in layer.beads if not b.auxiliary]
        brs = [b for b in obj if b.feature.lower().startswith("bridge") and b.path.geom_type != "Point"]
        strands = [x for x in merge_strands(brs) if x.length >= 1.]
        model = fp(obj); support = fp([b for b in layer.beads if "support" in b.feature.lower()])
        if n > 1:
            for isl in sh.get_parts(model):
                if isl.area < AMIN or isl.intersection(previous).area > 0:
                    continue
                if not any(isl.intersection(s).area > 0 for s in supports):
                    iso.append([n, round(layer.z, 3), [round(v, 2) for v in isl.bounds], round(isl.area, 3)])
            if n == mid:     # control: a floating island and a thin single-bead feature on an empty bed corner
                ctl["island"] = not INJ_ISL.intersects(previous) and not any(INJ_ISL.intersects(s) for s in supports)
        sol = solid(obj)
        th = thin(sol.union(INJ_THIN) if n in (mid+2, mid+3) else sol)
        for p in th:
            # persistent = thin here AND thin (overlapping) on the previous layer: a designed feature narrower than 0.45;
            # a thin component whose previous layer is wide is the last slice (cap) of a rounded end -> counted as "cap"
            pers = any(p.intersects(q) for q in prev_thin)
            rec = [n, round(layer.z, 3), [round(v, 2) for v in p.bounds], round(p.area, 3)]
            if p.equals(INJ_THIN) or (n in (mid+2, mid+3) and p.intersects(INJ_THIN)):
                if pers: ctl["thin"] = True
                continue
            (narrow if pers else caps).append(rec)
        prev_thin = th
        if brs and n > 1:
            back = sh.union_all([previous, supports[-1] if supports else sh.Polygon()])     # C04: layer n-1 only
            for st in strands:
                nbridge += 1
                s0, s1 = anchored(st, back)
                if not (s0 and s1):
                    unanch.append([n, round(layer.z, 3), [round(v, 3) for v in st.coords[0]],
                                   [round(v, 3) for v in st.coords[-1]], round(st.length, 2), s0, s1])
                elif ctl["anchor"] is None and st.length > 3.:     # control: delete the backing under the last 1.0
                    L = st.length
                    hole = sh.ops.substring(st, L-1., L).buffer(.6)
                    ctl["anchor"] = [n, not all(anchored(st, back.difference(hole)))]
        previous = model; supports.append(support)
        if n % 100 == 0:
            print("layer", n, "iso", len(iso), "narrow", len(narrow), "bridges", nbridge, "unanchored", len(unanch), flush=True)
    return iso, narrow, unanch, nbridge, ctl, caps


def slot_check(cfg, objs):
    wrong = []
    for o in re.findall(rb'<object id="\d+">.*?</object>', cfg, re.S):
        name = re.search(rb'<metadata key="name" value="([^"]+)"', o).group(1).decode()
        meta = dict((k.decode(), v.decode()) for k, v in re.findall(rb'<metadata key="([^"]+)" value="([^"]*)"', o.split(b"<part")[0]))
        ref = next((v for v in objs.values() if v["name"] == name), None)
        if ref is None:
            wrong.append(["object not in objects.json", name]); continue
        for k, v in ref["settings"].items():
            if meta.get(k) != v:
                wrong.append(["setting", name, k, meta.get(k), v])
        for p in re.findall(rb'<part id="\d+" subtype="normal_part"[^>]*>.*?</part>', o, re.S):
            pn = re.search(rb'key="name" value="([^"]+)"', p).group(1).decode()
            m = re.match(r"Fuselage-(\d)", pn)
            ex = re.search(rb'key="extruder" value="(\d+)"', p)
            if ex is None:
                if m:
                    wrong.append(["slot missing", pn])
                continue
            ex = int(ex.group(1))
            if m and int(m.group(1)) != ex:
                wrong.append(["slot", pn, ex, int(m.group(1))])
    return wrong


class _B:
    def __init__(s, path, w, feat="Outer wall"):
        s.path, s.radius, s.feature, s.auxiliary = path, w/2, feat, False
        s.bbox = path.bounds


class _L:
    def __init__(s, z, beads):
        s.z, s.h, s.beads = z, .12, beads


def specimens():
    """C04 challenger specimens through run(): (a) a 0.40 strand attached end-on to a 0.50-wide wall, two layers;
    (b) a 2.0 bridge whose far end only has a same-Z neighbour (no layer n-1 backing there). Both must be detected."""
    L = sh.LineString
    base = _B(L([(0, 0), (6, 0)]), .50)
    strand = _B(L([(6, 0), (9, 0)]), .40)
    wide = _B(L([(0, 2), (3, 2)]), 1.2)
    a = run([_L(.2, [base, wide]), _L(.32, [base, strand, wide]), _L(.44, [base, strand, wide])], mid=10**6)
    near = _B(L([(0, 4), (0, 6)]), 1.0); far_same = _B(L([(2.6, 4), (2.6, 6)]), 1.0)
    br = _B(L([(0, 5), (2.6, 5)]), .42, "Bridge")
    b = run([_L(.2, [near, wide]), _L(.32, [near, far_same, br, wide])], mid=10**6)
    # (c) sparse-infill block (wall square + 0.45 infill lines 2.0 apart): voids are interior -> 0 thin;
    #     the same block with a 0.40 fin on its outside wall -> detected (solid() must not hide a real feature)
    wall = _B(L([(20, 0), (30, 0), (30, 10), (20, 10), (20, 0)]), .45)
    inf = [_B(L([(20, y), (30, y)]), .45, "Sparse infill") for y in (2, 4, 6, 8)] + \
          [_B(L([(x, 0), (x, 10)]), .45, "Sparse infill") for x in (22, 24, 26, 28)]
    fin = _B(L([(30, 5), (33, 5)]), .40)
    c0 = run([_L(.2, [wall]+inf), _L(.32, [wall]+inf), _L(.44, [wall]+inf)], mid=10**6)
    c1 = run([_L(.2, [wall]+inf), _L(.32, [wall, fin]+inf), _L(.44, [wall, fin]+inf)], mid=10**6)
    print("  specimen sparse block: thin %d (must be 0); with 0.40 outside fin: thin %d (must be > 0)" % (len(c0[1]), len(c1[1])), flush=True)
    return len(a[1]) > 0, len(b[2]) > 0, len(c0[1]) == 0 and len(c1[1]) > 0


def main():
    import hashlib
    expect = sys.argv[sys.argv.index("--expect")+1] if "--expect" in sys.argv else None
    D, BODY, STALE = map(Path, [a for a in sys.argv[1:] if not a.startswith("--") and a != expect][:3])
    with zipfile.ZipFile(D/"sliced.3mf") as z:
        raw = z.read("Metadata/plate_1.gcode")
        layers, _ = parse_gcode(io.TextIOWrapper(io.BytesIO(raw)))
        cfg = z.read("Metadata/model_settings.config")
    sha = hashlib.sha256(raw).hexdigest()
    with zipfile.ZipFile(STALE/"sliced.3mf") as z:
        stale_sha = hashlib.sha256(z.read("Metadata/plate_1.gcode")).hexdigest()
    print("gated payload plate_1.gcode SHA-256", sha, "expect", expect, flush=True)
    objs = json.loads((D/"objects.json").read_text())
    print("layers", len(layers), flush=True)
    import pickle, multiprocessing as mp
    pk = D.parent/(D.name+"-layers.pkl"); pickle.dump(layers, open(pk, "wb"))
    nL = len(layers); cuts = np.linspace(0, nL, 9).astype(int)
    with mp.get_context("spawn").Pool(4) as pool:
        parts = pool.map(chunk, [(str(pk), int(cuts[i]), int(cuts[i+1]), nL//2) for i in range(8)])
    pk.unlink()
    iso = sum((p[0] for p in parts), []); narrow = sum((p[1] for p in parts), []); unanch = sum((p[2] for p in parts), [])
    nbridge = sum(p[3] for p in parts); caps = sum((p[5] for p in parts), [])
    ctl = dict(island=any(p[4]["island"] for p in parts), thin=any(p[4]["thin"] for p in parts),
               anchor=next((p[4]["anchor"] for p in parts if p[4]["anchor"]), None))
    wrong = slot_check(cfg, objs)
    nparts = len(re.findall(rb'subtype="normal_part"', cfg))
    want = sum(len(np.frombuffer(p.read_bytes()[80:84], "<u4")) and int(np.frombuffer(p.read_bytes()[80:84], "<u4")[0])
               for p in sorted(D.glob("Fuselage-?.stl")))
    have = sum(tris_in(D)); stale = sum(tris_in(STALE))
    print("isolated starts", len(iso), iso[:8])
    print("features < %.2f persisting >= 2 layers" % WMIN, len(narrow), narrow[:8])
    print("  (reported, not gated) single-layer caps < %.2f (last slice of a rounded end over a wide layer)" % WMIN, len(caps), caps[:6])
    print("bridges", nbridge, "unanchored (< %.2f backing at an end)" % ANCH, len(unanch), unanch[:8])
    print("AMS/settings after reopen: parts", nparts, "wrong", wrong)
    print("fresh: STL tris", want, "sliced tris", have, "payload SHA", sha[:12], "== expect", expect and expect[:12])
    body = bool(list(D.glob("Fuselage-?.stl")))      # P1 body plate; otherwise (P6) print checks + settings + payload SHA
    ok = {"isolated": not iso, "width": not narrow, "bridge": not unanch, "slots": (nparts == 4 or not body) and not wrong,
          "fresh": (want == have or not body) and sha == expect}
    sa, sb, sc = specimens()
    # controls
    cfg2 = re.sub(rb'(<metadata key="name" value="Fuselage-2_1"/>.*?<metadata key="extruder" value=")2', rb"\g<1>1", cfg, 1, re.S)
    cfg3 = cfg.replace(b'key="wall_loops" value="3"', b'key="wall_loops" value="2"', 1)
    C = [("floating 0.5 mm island", ctl["island"]), ("0.40 single-bead feature, 2 layers", ctl["thin"]),
         ("bridge anchor deleted (layer %s)" % (ctl["anchor"] or ["none"])[0], bool(ctl["anchor"] and ctl["anchor"][1])),
         ("Fuselage-2 on slot 1", any(w[0] == "slot" for w in slot_check(cfg2, objs)) or not body),
         ("wall_loops 3 -> 2", any(w[0] == "setting" for w in slot_check(cfg3, objs))),
         ("stale kit-11 P1 paths", stale != want or not body),
         ("C04 stale payload, current metadata", not ((want == have or not body) and stale_sha == expect)),
         ("C04 0.40 strand end-on to a 0.50 wall", sa),
         ("C04 2.0 bridge, far end same-Z only", sb),
         ("C04 0.40 fin outside a sparse-infill block (voids not thin)", sc)]
    for n, f in C:
        print("  control %-34s -> %s" % (n, "FAIL (detected)" if f else "PASS (MISSED)"))
    good = all(f for _, f in C)
    for k, v in ok.items():
        print("  G12 %-9s %s" % (k, "PASS" if v else "FAIL"))
    print("NEGATIVE CONTROL", "OK" if good else "FAILED")
    print("GATE G12", "PASS" if all(ok.values()) else "FAIL")
    (D/"g12.json").write_text(json.dumps(dict(isolated=iso, narrow=narrow[:500], n_narrow=len(narrow), caps=caps[:500], n_caps=len(caps), bridges=nbridge,
                                              unanchored=unanch[:500], n_unanchored=len(unanch), slots_wrong=wrong,
                                              fresh=[want, have, stale], ok=ok, controls=C), indent=1, default=str))
    sys.exit(0 if all(ok.values()) and good else 1)


if __name__ == "__main__":
    main()
