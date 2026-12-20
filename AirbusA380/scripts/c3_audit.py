"""C3 metrology from the real sealed print owners. No input is altered
and no failing row is removed before computing the totals."""
from pathlib import Path
import sys,math
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial.transform import Rotation
from c2r_crown import Mesh,bed2fs,read,ref,write
from c2_interfaces import Caps
from r1012_issued import stl
from c3_tracks import physical

def weld(v,f):
    p=cKDTree(v).query_pairs(1e-5,output_type="ndarray")
    _,ids=connected_components(coo_matrix((np.ones(len(p)),p.T),shape=(len(v),len(v))),directed=False)
    _,first=np.unique(ids,return_index=True);return v[first],ids[f]
def topo(v,f):
    import igl,igl.copyleft.cgal as cg
    v=np.ascontiguousarray(v,float);f=np.ascontiguousarray(f,"i8")
    t=v[f];ok=np.any(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])!=0,axis=1)
    E=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1);e,m=np.unique(E,axis=0,return_counts=True)
    ids=np.flatnonzero(ok);p=ids[cg.remesh_self_intersections(v,f[ids],detect_only=True,cutoff=1000)[2]]
    _,nc=np.unique(np.sort(f,axis=1),axis=0,return_counts=True)
    return dict(triangles=len(f),open=int((m==1).sum()),three=int((m==3).sum()),four=int((m==4).sum()),higher=int((m>4).sum()),
        duplicates=int((nc-1).sum()),zero=int((~ok).sum()),bowties=int((~igl.is_vertex_manifold(f[ids])).sum()),crossings=len(p),
        first_pair=t[p[0]] if len(p) else None,first_edge=None if np.all(m==2) else v[e[np.where(m!=2)[0][0]]])
def audit(o,sn,gn):
    G=o/gn;L=read(o/"inputs.json");f=read(L["frozen"][0]);g=read(G/"geometry.json");db=G/"slice";lay=read(f["layout"][0])["groups"]
    out=G/"topology";out.mkdir(exist_ok=False);pk=np.load(db/"placed-bed.npz");rows={}
    v=np.array([[0.,0,0],[1,0,0],[0,1,0],[0,0,1]]);t=np.array([[0,2,1],[0,1,3],[0,3,2],[1,2,3]])
    neg=topo(np.vstack([v,v+.23]),np.vstack([t,t+4]));dup=topo(v,np.vstack([t,t[:1]]))
    if not neg["crossings"] or neg["open"] or not dup["duplicates"]:raise ValueError("inert exact control")
    # Fixed pair from the rejected 767 family, scored as native triangles.
    D=Path(L["files"])/"A380-c2-build";old=read(Path(L["blend"][0]).parent/"locate/located.json")
    z=old["Fuselage-L-1"]["parent_triangles"];ts=np.array([z[str(k)] for k in (767,785,786,1136)])
    vv,ff=np.unique(ts.reshape(-1,3),axis=0,return_inverse=True)
    historical=topo(vv,ff.reshape(-1,3))
    if historical["crossings"]<1:raise ValueError("missed signed 767 family")
    for name,d in g["owners"].items():
        n,h,sl=Path(name).stem.split("-");group=n+"-"+h;k=group+" | AMS "+sl;sg=1 if h=="R" else -1
        z=np.load(ref(*d["native64"])[0]);tri=stl(Path(ref(*d["stl"])[0]));sv,sf=np.unique(tri.reshape(-1,3),axis=0,return_inverse=True)
        for label,v0,f0 in [("float64",z["v"],z["f"]),("STL",sv,sf.reshape(-1,3)),("placed-f32",pk[k+"|v"].astype(float),pk[k+"|f"])]:
            for w in (False,True):
                v1,f1=weld(v0,f0) if w else (v0,f0);a=topo(v1,f1)
                rows[name+f"/{label}/{int(w)}"]=a;print("E4",name,label,w,"open/3/4/bow/dup/zero/cross",*[a[i] for i in ("open","three","four","bowties","duplicates","zero","crossings")],flush=True)
        write(out/(Path(name).stem+".json"),{k:v for k,v in rows.items() if k.startswith(name+"/")})
    write(out/"audit.json",dict(source=ref(G/"roundtrip/reopened.json"),packed=ref(db/"slices.json"),rows=rows,
        controls=dict(intersecting_closed_tetrahedra=neg,duplicate_face=dup,original_767=historical),old_registered_pair_receipt=ref(Path(L["blend"][0]).parent/"locate/located.json")))
    print("NEGATIVE CONTROL OK closed two-valence shells",neg["crossings"],"duplicate",dup["duplicates"],flush=True)

def marking(o,sn,gn):
    G=o/gn;L=read(o/"inputs.json");f=read(L["frozen"][0]);D=Path(L["files"])/"A380-c2-build";lay=read(f["layout"][0])["groups"]
    out=G/"markings";out.mkdir(exist_ok=False);rr=np.load(D/"C1/recast-loops.npz");reg=read(D/"C1/registration.json")
    g=read(G/"geometry.json");z=np.load(ref(*g["source_G"])[0]);T=Mesh(z["v"][z["f"]],"current dressed physical host")
    result={};controls={};old=read(Path(L["blend"][0]).parent/"native-D8/facets-D8.json")["D8"]
    for label,file in (("saved",G/"roundtrip/changed-native-bed.npz"),("packed",G/"slice/placed-bed.npz")):
        p=np.load(file);caps={};rows=[]
        for h,sg in (("L",-1),("R",1)):
            n="Fuselage-"+h
            for sl in (1,2):
                k=n+f" | AMS {sl}";v=bed2fs(p[k+"|v"].astype(float),np.asarray(lay[n]["offset"]),sg);t=v[p[k+"|f"]]
                use=(t[:,:,0].min(1)<=43.751)&(t[:,:,0].max(1)>=8.999)&(t[:,:,2].max(1)>=16);caps[sg,sl]=Caps(t[use])
        for j,(sg,n,_,_) in enumerate(reg["boundary_loops"]):
            x=rr["xyz_normal"][rr["offsets"][j]:rr["offsets"][j+1],:3].copy();x=x[(x[:,0]>9)&(x[:,0]<43.75)&(x[:,2]>16)]
            if not len(x):continue
            x[:,1]=sg*30.;end=x.copy();end[:,1]*=-1;t,ids=T.rays(x,end)
            if ids.min()<0:raise ValueError(("unregistered visual border",n))
            sl=2 if n in ("U","M") or n.startswith("MERIDIAN") else 1;C=caps[sg,sl]
            for i,(pt,nor) in enumerate(zip(x+(end-x)*t[:,None],T.n[ids])):
                d,a,k=C.probe(pt,nor);rows.append([sg,n,i,d,a,pt,int(k)])
                if label not in controls and d<.0005 and a<.1:
                    tri=C.t[k:k+1];axis=np.cross(nor,np.eye(3)[np.argmin(abs(nor))]);axis/=np.linalg.norm(axis)
                    M=Rotation.from_rotvec(np.deg2rad(6.)*axis).as_matrix();fault=Caps((tri-pt)@M.T+pt).probe(pt,nor);shift=Caps(tri+.020*nor).probe(pt,nor)
                    if fault[1]<=2 or shift[0]<=.005:raise ValueError("D8 control inert")
                    controls[label]=dict(shift=shift,rotation=fault)
        if len(rows)!=514:raise ValueError(("missing D8 boundaries",len(rows)))
        result[label]=dict(total=len(rows),pass_count=sum(d<=.005 and a<=2 for _,_,_,d,a,_,_ in rows),
            worst_mm=max(v[3] for v in rows),worst_deg=max(v[4] for v in rows),rows=rows)
        print("D8",label,result[label]["pass_count"],"/514",result[label]["worst_deg"],"NEGATIVE CONTROL OK +.020 / +6",controls[label],flush=True)
    write(out/"M1.json",dict(source=ref(G/"geometry.json"),old_count=old["joint_pass"],rows=result,limits=[.005,2.],controls=controls))

def packed_hull(archive, body, offset):
    from xml.etree import ElementTree as ET
    from c3_slice import groups
    _, _, owners = groups(archive)
    if set(owners) != {"Fuselage"}:
        raise ValueError("not a single fuselage")
    volumes = {}
    cache = {}
    for name, part in owners["Fuselage"][-1].items():
        path = part["path"]
        if path not in cache:
            cache[path] = ET.fromstring(archive.read(path))
        mesh = cache[path].find(f".//{{*}}object[@id='{part['id']}']/{{*}}mesh")
        v = np.array([[a.get(k) for k in "xyz"] for a in mesh.find("{*}vertices")], "f4")
        f = np.array([[a.get(k) for k in ("v1", "v2", "v3")] for a in mesh.find("{*}triangles")], "i4")
        slot = part["slot"]
        if name != f"Fuselage-{slot}.stl":
            raise ValueError(("wrong filament", name, slot))
        # Test the actual *local* float32 mesh. Only transform to bed coordinates
        # in double precision to compare the registration to the design.
        tf = part["tf"]
        xyz = v @ tf[:3, :3].T + tf[:3, 3] - offset
        with np.load(ref(*body["slots"][slot]["mesh"])[0]) as source:
            # STL emits vertices in first-use order, not in source index order.
            original = source["f"]
            remap = np.full(len(v), -1, dtype=int)
            if f.shape != original.shape or len(v) != len(source["v"]):
                raise ValueError(("changed mesh size", name))
            remap[f] = original
            if not np.array_equal(remap[f], original) or not np.array_equal(np.sort(remap), np.arange(len(v))):
                raise ValueError(("changed connectivity", name))
            error = np.abs(xyz - source["v"][remap]).max()
            if error > .000025:
                raise ValueError(("displaced volume", name, error))
        volumes[name] = dict(indexed=topo(v, f), merged=topo(*weld(v, f)), worst_axis_mm=error)
    if len(volumes) != 4:
        raise ValueError("expected four packed colours")
    return volumes


def deposited_hull(layers, frozen, offset):
    import shapely as sh
    from collections import deque
    dx, dy, dz = offset
    marks = []
    for hand, deck, loop in read(ref(*frozen["windows_doors"])[0])["windows"]:
        marks.append((hand, deck, 1, sh.Polygon(loop)))
    window_count = len(marks)
    for glyph in read(ref(*frozen["glyphs"])[0]).values():
        for ch, loops in zip(glyph["word"], glyph["loops"], strict=True):
            marks.append((glyph["side"], ch, 0 if glyph["word"] == "380" else 1,
                          sh.Polygon(loops[0], loops[1:])))
    # Project deposited beads outwards on both sides at each printed layer.
    # Sample across the *whole* outline including the holes, not just a centre ray.
    rows = []
    for hand, label, tool, shape in marks:
        x, z, X, Z = shape.bounds
        rows.append(dict(side=hand, label=label, x=(x+X)/2, intended=0, visible=0,
                         counter_samples=0, counter_open=0, centre_layers=0))
    previous = sh.Polygon()
    supports = deque(maxlen=3)
    isolated = []
    support_volume = 0.
    for number, layer in enumerate(layers, 1):
        obj = [b for b in layer.beads if not b.auxiliary]
        aux = [b for b in layer.beads if "support" in b.feature.lower()]
        support_volume += sum(b.volume for b in aux)
        def footprints(beads):
            return sh.buffer([b.path for b in beads], [b.radius for b in beads])
        beads = footprints(obj)
        model = sh.union_all(beads)
        support = sh.union_all(footprints(aux)) if aux else sh.Polygon()
        if number == 1:
            first = [model.area, support.area]
        else:
            for island in sh.get_parts(model):
                if island.area < .02 or island.intersection(previous).area > 0:
                    continue
                if not any(island.intersection(s).area > 0 for s in supports):
                    isolated.append([number, np.subtract(island.bounds, [dx, dy, dx, dy]), island.area])
        previous = model
        supports.append(support)
        z = layer.z - layer.h/2 - dz
        index = sh.STRtree(beads)
        tools = np.array([b.tool for b in obj], int)
        for (hand, _, tool, shape), row in zip(marks, rows):
            x, low, X, high = shape.bounds
            if not low <= z <= high:
                continue
            xs = np.r_[row["x"], np.arange(x+.02, X, .04)]
            target = sh.contains_xy(shape, xs, z)
            holes = sh.contains_xy(sh.Polygon(shape.exterior), xs, z) & ~target
            rays = sh.linestrings(np.stack([np.c_[xs+dx, np.full(len(xs), dy)],
                                            np.c_[xs+dx, np.full(len(xs), dy+hand*15)]], axis=1))
            i, j = index.query(rays, predicate="intersects")
            reach = hand * sh.bounds(sh.intersection(rays[i], beads[j]))[:, 3 if hand > 0 else 1]
            outer, colour = np.full((2, len(xs)), -np.inf)
            np.maximum.at(outer, i, reach)
            selected = tools[j] == tool
            np.maximum.at(colour, i[selected], reach[selected])
            seen = np.isfinite(colour) & (colour >= outer-1e-6)
            row["centre_layers"] += int(seen[0] and target[0])
            row["intended"] += int(target[1:].sum())
            row["visible"] += int((seen & target)[1:].sum())
            row["counter_samples"] += int(holes[1:].sum())
            row["counter_open"] += int((holes & np.isfinite(outer) & ~seen)[1:].sum())
    return dict(first_object_and_support_mm2=first, unsupported=isolated, layers=len(layers),
                support_mm3=support_volume, window_count=window_count, marks=rows)


def withdrawal(layers, offset):
    import shapely as sh
    from shapely.affinity import translate

    x, y, _ = offset
    socket = sh.box(x+89, y-2.7, x+102, y+2.7)
    nose = sh.box(x-1, y-10, x+28, y+10)
    chin = sh.box(x-1, y-5.5, x+7, y+5.5)
    areas = {"nose": nose, "vertical_chin_control": nose,
             "wells": sh.box(x+86, y-11, x+117, y+11)-socket,
             "socket": socket, "vertical_socket_control": socket}
    limits = {k: area.envelope.buffer(4) for k, area in areas.items()}
    below = {k: limit.boundary for k, limit in limits.items()}
    rows = {k: [] for k in areas}

    def outside(beads):
        if not beads:
            return sh.Polygon()
        return sh.union_all(sh.buffer([b.path for b in beads],
                    [(b.radius+b.error)/np.cos(np.pi/64) for b in beads], quad_segs=16))

    supports = {}
    for i, layer in enumerate(layers, 1):
        support = outside([b for b in layer.beads if "support" in b.feature.lower()])
        if not support.is_empty:
            supports[i] = support
    for name, area in areas.items():
        active = {i: p.intersection(area) for i, p in supports.items() if p.intersects(area)}
        if not active:
            raise ValueError(("missing support", name))
        for i, layer in enumerate(layers[:max(active)], 1):
            part = active.get(i, sh.Polygon())
            slope = np.tan(np.deg2rad(15)) if name == "socket" else 0.
            dx = (layer.z-layer.h/2)*slope
            bounds = translate(limits[name], xoff=-dx)
            stock = outside([b for b in layer.beads if not b.auxiliary and
                             bounds.distance(b.path) <= (b.radius+b.error)/np.cos(np.pi/64)+layer.h*slope])
            if name == "nose" and i > 55 and part.intersects(chin):
                # Separate the upper tree after the lower footing and side
                # branches. Branches standing on the chin skin slide aft into the
                # open bay before lowering; branches beside or ahead of the nose,
                # clear of all stock below, drop straight down (row below).
                tip = part.intersection(chin)
                comps = [c for c in getattr(tip, "geoms", [tip]) if not c.is_empty]
                tip = sh.union_all([c for c in comps if c.distance(below[name]) <= .025])
                if not stock.is_empty and not tip.is_empty:
                    clearance = min(translate(tip, xoff=d).distance(stock)
                                    for d in np.linspace(0., 1.75, 36))-.025
                    rows[name].append((clearance, i, 0.))
                part = (part-tip).union(translate(tip, xoff=1.75))
            if name == "socket":
                # Shear along the inclined key axis. Include both extremes
                # of the layer slab, not only the extrusion centre plane.
                def project(shape):
                    return translate(shape, xoff=dx).buffer(
                        slope*layer.h/2/np.cos(np.pi/64), quad_segs=16)
                stock, part = project(stock), project(part)
            if not part.is_empty and not limits[name].contains(part):
                raise ValueError(("projection outside support region", name, i))
            below[name] = below[name].union(stock.intersection(limits[name]))
            if not part.is_empty:
                rows[name].append((part.distance(below[name]), i, part.intersection(below[name]).area))
    if not all(rows.values()):
        raise ValueError("missing support region")
    return {name: dict(worst=min(values), layers=len({v[1] for v in values}), max_overlap_mm2=max(t[2] for t in values))
            for name, values in rows.items()}


def check_withdrawal(root, name, plate):
    import io, zipfile
    from coupon_paths import parse_gcode
    dst = root/name/plate
    rec = read(dst/"slices.json")
    project = ref(*rec["passes"][-1]["project"])
    if rec["body"] != ref(root/name/"one-piece.json"):
        raise ValueError("unmatched body")
    with zipfile.ZipFile(project[0]) as archive:
        with archive.open("Metadata/plate_1.gcode") as stream:
            layers, _ = parse_gcode(io.TextIOWrapper(stream))
    regions = withdrawal(layers, rec["offset"])
    write(dst/"staged-withdrawal.json", dict(project=project, regions=regions,
          scope="Separate rear footing. Cut upper chin tree at layer 55 and X7; slide 1.75 mm aft then down. Regional projections only."))
    print("Support removal", regions, flush=True)
    if (any(regions[k]["worst"][0] <= 0 for k in ("nose", "wells", "socket"))
            or regions["vertical_socket_control"]["max_overlap_mm2"] <= 0):
        raise ValueError("blocked withdrawal or vertical socket control did not fail")


def one_piece(root, name, plate):
    import io, zipfile
    from coupon_paths import parse_gcode
    dst = root / name / plate
    rec = read(dst / "slices.json")
    body = read(ref(*rec["body"])[0])
    frozen = read(ref(*read(root / "inputs.json")["frozen"])[0])
    if ref(root / name / "one-piece.json") != rec["body"]:
        raise ValueError("plate does not match requested body")
    project = ref(*rec["passes"][-1]["project"])
    with zipfile.ZipFile(project[0]) as archive:
        volumes = packed_hull(archive, body, rec["offset"])
        write(dst/"reopened-topology.json", dict(project=project, volumes=volumes))
        # N2 micro-fold (conductor 03:45): c3_detail accepted a bounded fold in the white slot; the packed white
        # volume may carry at most the crossings/bowties it recorded, nothing else.
        fold = (body.get("conditioning") or {}).get("n2_micro_fold") or {}
        for name, record in volumes.items():
            for mode in ("indexed", "merged"):
                result = record[mode]
                allowed = set()
                if fold.get("ok") and name.startswith("Fuselage-1") and result["crossings"] <= fold["crossing_pairs"] \
                        and result["bowties"] <= fold["bowties"]:
                    allowed = {"bowties", "crossings"}
                if any(result[k] for k in ("open","three","four","higher","duplicates","zero","bowties","crossings") if k not in allowed):
                    raise ValueError(("packed topology", name, mode, result))
        print("Packed hull", sum(r["indexed"]["triangles"] for r in volumes.values()),
              "triangles; max axis error", max(r["worst_axis_mm"] for r in volumes.values()), flush=True)
        with archive.open("Metadata/plate_1.gcode") as stream:
            layers, stats = parse_gcode(io.TextIOWrapper(stream))
    result = deposited_hull(layers, frozen, rec["offset"])
    write(dst/"deposited.json", dict(project=project, stats=stats, **result))
    if result["window_count"] != body["checks"]["window_count"] or any(not r["intended"] for r in result["marks"]):
        raise ValueError("incomplete printed marking registration")
    print("Unanchored regions", len(result["unsupported"]), result["unsupported"][:3])
    windows = result["marks"][:result["window_count"]]
    print("Window centres", sum(r["centre_layers"] > 0 for r in windows), "/", len(windows),
          "least outline coverage", min(r["visible"]/r["intended"] for r in windows))
    glyphs = result["marks"][len(windows):]
    for r in glyphs:
        print("Mark", r["side"], r["label"], r["visible"], "/", r["intended"],
              "open counter", r["counter_open"], "/", r["counter_samples"])
    if result["unsupported"]:
        raise ValueError(("unsupported body paths", result["unsupported"]))
    if any(not r["centre_layers"] for r in windows) or any(
            not r["visible"] or r["counter_open"] != r["counter_samples"] for r in glyphs):
        raise ValueError("missing window, glyph or closed counter in deposited paths")


def skin_gaps(G, sel):
    """Nearest-vertex distance from uncut OML samples to the cut body (all four colours)."""
    U = np.load(G/"uncut-detailed-support.npz")["v"]
    B = np.vstack([np.load(G/"parts"/f"Fuselage-{k}.npz")["v"] for k in (1, 2, 3, 4)])
    P = U[sel(U)]
    return P, cKDTree(B).query(P)[0]


def outside_changes(A, B, box):
    out = lambda V: V[~((V[:, 0] <= box[0]) & (np.abs(V[:, 1]) <= box[1]) & (V[:, 2] <= box[2]))]
    a, b = out(A), out(B)
    return int((cKDTree(b).query(a)[0] > 1e-4).sum() + (cKDTree(a).query(b)[0] > 1e-4).sum())


def nose_skin(root, name, base):
    """N2 G1a/G1d: cheeks keep the uncut skin outside the belly bay; nothing changes outside the retired
    cradle aperture. Controls: the fair-07b base must fail G1a; a 0.01 mm shift at x 100 must fail G1d."""
    # Cheeks above the belly bay up to the glazing (z 14.02), and the radome ahead of the bay. The bay front
    # sits on the chin (AC door front x 3.44), so there the belly band rises to z 10.6 (N2 ruling 00:58).
    chin = lambda V: (V[:, 0] < 5.) & (np.abs(V[:, 1]) <= 3.2) & (V[:, 2] < 10.6)
    cheeks = lambda V: ((((V[:, 0] <= 16) & (V[:, 2] >= 9.8) & (V[:, 2] < 14)) | (V[:, 0] < 2.85)) & ~chin(V)) | (V[:, 0] < 2.5)
    box = (26.7, 7., 17.)  # retired nose sources: nose-cradle-05 aperture (x<=26.7, |y|<=5.89) and doors6 cutter (|y|<=7.0)
    rec = {}
    for tag, G in (("candidate", root/name), ("control", root/base)):
        P, d = skin_gaps(G, cheeks)
        rec[tag] = dict(samples=len(P), max_mm=float(d.max()), p99_mm=float(np.percentile(d, 99)),
                        over_010=int((d > .10).sum()), worst=P[np.argmax(d)].round(3).tolist())
    g1a = rec["candidate"]["over_010"] == 0 and rec["control"]["over_010"] > 0
    changes, control = {}, None
    for k in (1, 2, 3, 4):
        A = np.load(root/name/"parts"/f"Fuselage-{k}.npz")["v"]; B = np.load(root/base/"parts"/f"Fuselage-{k}.npz")["v"]
        changes[k] = outside_changes(A, B, box)
        if k == 1:
            S = B.copy(); S[(S[:, 0] > 100) & (S[:, 0] < 101), 2] += .01
            control = outside_changes(S, B, box)
    g1d = not any(changes.values()) and control > 0
    write(root/name/"nose-skin.json", dict(G1a=rec, G1d=dict(box=box, changed_vertices=changes, control_changed=control),
                                          passed=dict(G1a=g1a, G1d=g1d)))
    print("G1a cheeks", "PASS" if g1a else "FAIL", rec["candidate"], "| control", rec["control"]["over_010"], ">0.10", flush=True)
    print("G1d outside", box, "PASS" if g1d else "FAIL", changes, "| control", control, flush=True)
    if not (g1a and g1d):
        raise ValueError("N2 nose skin gate failed")


if __name__=="__main__":
    mode,o,s,g=sys.argv[1:];{"topology":audit,"marking":marking,"one-piece":one_piece,
                              "withdrawal":check_withdrawal,"nose-skin":nose_skin}[mode](Path(o).resolve(),s,g)
