"""Register the L7 supports to the old positive-E witnesses, not bounding boxes.
The column definition is in installed XY and nozzle Z; Studio object Z is
nozzle Z less the .74 mm raft and clearance. Nothing is added to the kit STL.
"""
import json
import numpy as np
import shapely as sh
from shapely.affinity import translate
from shapely.ops import substring
import zipfile
import manifold3d as mf
from c35pack import old, read, FORE
from c36tail import AFT, gate, mesh, load

STRIPS = {"S1": ("P2", "Aft belly", .85, 8.94, 27.400, 9.38),
          "S2": ("P2", "Tailcone belly", .85, 22.58, 18.858, 23.06),
          "K": ("P1", "Belly fine", .65, .74, 66.56, 1.04)}


def register(out,key,fallback=False):
    plate,region,width,top,area,zz = STRIPS[key]
    if fallback:
        assert key=="K"
        width=.85
    folder = out/"a1"
    r = dict(np.load(folder/(plate+"-roads.npz")))
    info = read(folder/(plate+"-stream.json"))
    role = np.array(info["roles"])[r["role"]]
    model = ~np.isin(role,("Support","Support interface","Support transition",
                           "Raft","Brim","Skirt","Prime tower","Custom","Wipe"))
    z = np.round(r["run_z"],5)
    w = next(iter(read(folder/(plate+"-exact.json")).values()))[region]["longest_run"]
    assert w["z"]==zz
    start,end = w["labels"]
    R,T = old.frame(FORE if key=="K" else AFT)
    points = np.stack([np.c_[r["x"+k],r["y"+k]] for k in "01"],axis=1)
    points = (points-T[:2])@R[:2,:2]
    j = model & (r["line"]>=start) & (r["line"]<=end)
    assert np.all(z[j]==zz) and np.max(abs(points[j][1:,0]-points[j][:-1,1])) < .002
    path = sh.LineString(np.vstack([points[j][0,0],points[j][:,1]]))
    bead = r["width"]*.5
    footprint = path.buffer(width/2,quad_segs=32)
    lo,hi = np.array(footprint.bounds).reshape(2,2)
    near = (points.max(axis=1)>lo-2).all(axis=1)&(points.min(axis=1)<hi+2).all(axis=1)
    def cover(q):
        ids = np.flatnonzero(near&q)
        return sh.union_all(sh.buffer(sh.linestrings(points[ids]),bead[ids],quad_segs=32))
    # M4 .03 XY keep-out from the preceding model, on the OLD grid.
    solid = cover(model&(z<zz))
    poly = footprint.difference(solid.buffer(.03))
    assert poly.geom_type=="Polygon" and poly.is_valid
    raw = float(poly.area)
    margin = width/2-bead[j].max()
    def registered(shape):
        return (path.difference(shape).length<=1.e-5 and shape.intersection(solid).area<1.e-8
                and (fallback or abs(shape.area-area)<(.01 if key=="K" else .00051))
                and (key!="K" or margin>=.10))
    foundation = {}
    for h in (.20,.50,.74):
        under = cover((z==h)&np.isin(role,["Support","Support interface","Support transition","Raft"]))
        foundation[str(h)] = poly.difference(under).area
    assert gate("G3 register "+key, registered(poly),[registered(translate(poly,yoff=1.))],
                f"old lines {start}–{end}, {raw:.6f} mm², axis {path.length:.4f}, "
                f"overlap {poly.intersection(solid).area:.6f}, shift +1 uncovered "
                f"{path.difference(translate(poly,yoff=1.)).length:.3f}")
    return poly,dict(key=key,source=info["sha"],top=top,area=raw,bounds=path.bounds,
                     width=width,missing=foundation,margin=margin,
                     path=list(path.coords),polygon=sh.to_wkt(poly,rounding_precision=9))


def prism(poly,lo,hi):
    poly = sh.orient_polygons(poly)
    rings = [np.array(r.coords)[:-1] for r in [poly.exterior,*poly.interiors]]
    sec = mf.CrossSection(rings)
    m = sec.extrude(hi-lo).translate((0,0,lo))
    assert abs(m.volume()-(hi-lo)*poly.area)<1.e-4
    return m


def basin(out,shell,off):
    """L8 S1. Determine the first C35 road at *each* XY, including
    roads entering the margin from outside the clipping rectangle.
    The 1 mm expansion is applied to the union, not to each terrace.
    """
    _,info = register(out,"S1")
    assert info["source"]=="93d91c7e30738ab366e86f3901283f5543662c10abdc3d22fc81a8b3aa6f3930"
    with np.load(out/"a1/P2-roads.npz") as a:
        role = np.array(read(out/"a1/P2-stream.json")["roles"])[a["role"]]
        z = a["run_z"]
        pts = np.stack([np.c_[a["x"+k],a["y"+k]] for k in "01"],axis=1)
    r,t = old.frame(AFT)
    pts = (pts-t[:2])@r[:2,:2]
    eligible = (~np.isin(role,("Support","Support interface","Support transition",
                 "Raft","Brim","Skirt","Prime tower","Custom","Wipe")) & (z<=9.38)
                 & (pts.max(1)>[301.,-13.]).all(1) & (pts.min(1)<[319.,13.]).all(1))
    seen = sh.Polygon()
    layers = {}
    for top in np.unique(z[eligible]):
        vv = pts[eligible & (z==top)]
        seen = seen.union(sh.union_all(sh.buffer(sh.linestrings(vv),.21,quad_segs=32)))
        layers[float(top)] = seen
    inner = seen.intersection(sh.box(303.,-11.,317.,11.))
    base = inner.buffer(1.,quad_segs=32)
    axis = sh.LineString(info["path"])
    assert base.geom_type=="Polygon" and base.is_valid
    def correct(poly):
        return poly.symmetric_difference(base).area<1.e-5 and poly.covers(axis)
    assert gate("G3 S1 margin",correct(base),[correct(inner),correct(translate(base,xoff=1.))],
                f"r .21, {inner.area:.6f} +1 → {base.area:.6f} mm²; no expansion, shifted")

    # Stack nested levels; stop under a road at its bottom minus one
    # .24 layer. Only the final registered witness has a design top
    # of 8.94. Report its actual deposited top independently.
    lo = 0.
    stock = prism(base.buffer(.60),0.,.50)
    steps = []
    prev = sh.Polygon()
    removed = 0.
    for top,cumulative in layers.items():
        if not cumulative.intersects(base):
            prev = cumulative
            continue
        # At 7.70/7.94/8.18 the road union encloses inter-bead voids
        # 0.029–0.067 mm wide. They are not exterior first skin. Do not
        # extrude pins through them into the installed shell.
        parts = list(sh.get_parts(base.difference(prev)))
        footprint = max(parts,key=lambda p:p.area)
        for p in parts:
            if p is not footprint:
                assert p.area<.005 and p.disjoint(base.boundary)
                removed += p.area
        target = 8.94 if top==9.38 else round(top-.48,5)
        for polygon in sh.get_parts(footprint):
            if polygon.area>0:
                stock += prism(polygon,lo,target-.74)
        steps.append(dict(road=top,top=target,area=footprint.area,
                          polygon=sh.to_wkt(footprint,rounding_precision=9)))
        lo = target-.74
        prev = cumulative
    assert footprint.covers(axis)
    clash = abs((stock.translate([0.,0.,-off[2]]) ^ shell).volume())
    def registered(part):
        return all(abs(part.slice(d["top"]-.74-.01).area()-d["area"])<1.e-4
                   and part.slice(d["top"]-.74+.01).area()<d["area"]-1.e-4 for d in steps)
    assert gate("G3 S1 terraces",registered(stock) and clash<1.e-7,
                [registered(stock.translate((0.,0.,.24))),registered(prism(base,0.,lo))],
                f"{len(steps)} steps, design {steps[0]['top']}–{steps[-1]['top']}, "
                f"clash {clash:.9f} mm³, omitted interior pin sections {removed:.7f} mm²; +.24, flat")
    rows = []
    for m,kind in ((stock,"normal_part"),(prism(base,0.,9.38-.74+.01),"support_enforcer")):
        part = mesh(m)
        assert part.is_volume and len(m.decompose())==1
        rows.append(("S1",kind,part.vertices+[off[0],off[1],0.],part.faces))
    info = {k:info[k] for k in ("key","source","top","path","bounds")}
    info.update(radius=.21,expansion=1.,area=base.area,polygon=sh.to_wkt(base,rounding_precision=9),
                terraces=steps,clearance_volume=clash,foot=stock.slice(.1).area(),volume=stock.volume())
    return rows,[info]


def body_stock(out,keys,shell,off):
    """Sacrificial white strip and a native enforcer on the identical plan.

    The enforcer alone is a hint, not a guarantee of a path on the strip.
    Impose the M4 cap Z with removable stock, as on the C33 tongue.
    A .5 high flared shoe on the raft is part of the strip.
    """
    rows,log = [],[]
    for index,key in enumerate(keys):
        poly,j = register(out,key)
        h = j["top"]-.74
        stock = prism(poly,0.,h) + prism(poly.buffer(.60),0.,.50)
        enforcer = prism(poly,0.,STRIPS[key][-1]-.74+.01)
        clash = abs((stock.translate([0.,0.,-off[2]]) ^ shell).volume())
        assert clash < 1.e-7, (key,clash)
        for m,kind in ((stock,"normal_part"),(enforcer,"support_enforcer")):
            part = mesh(m)
            assert part.is_volume and len(m.decompose())==1
            rows.append((key,kind,part.vertices+[off[0],off[1],0.],part.faces))
        j.update(clearance_volume=clash,foot=stock.slice(.1).area(),volume=stock.volume())
        log.append(j)
    return rows,log


def start_pad(out):
    """The L7c failed axis is the A1 exposed portion, not the whole
    machine chain (which extends .288 into neighbouring material)."""
    import sys
    sys.path.insert(0,str(out.parents[1]/"review"))
    import measure as a
    w = out/"P2/primary"
    with zipfile.ZipFile(w/"sliced.3mf") as z:
        b = z.read("Metadata/plate_1.gcode")
    pin = "b04585c0b49e53e8a42e6f185ebf2fa7d8aa056f55800d7b03a375b925390ceb"
    assert old.sha(b)==pin
    r,names,_,_ = a.A.parse(b.decode())
    m,_ = a.A.masks(r,names)
    v = np.stack([np.c_[r["x"+k],r["y"+k]] for k in "01"],axis=1)
    off = old.frame(AFT)[1][:2]
    v -= off
    axis = read(w/"P2-0.075.json")["Aft"]["regions"]["Aft belly"]["longest_external_apron"]
    assert axis["line"]==[19678,19687] and axis["z"]==.94
    j = m&(r["line"]>=19678)&(r["line"]<=19687)
    curve = sh.LineString(np.vstack([v[j][:1,0],v[j][:,1]]))
    path = substring(curve,*[curve.project(sh.Point(x-off)) for x in axis["bed_xy"]])
    assert abs(path.length-17.4088943156677)<.0001
    first = m&(r["run_z"]==.84)
    prev = sh.union_all(sh.buffer(sh.linestrings(v[first]),r["width"][first]*.5,quad_segs=32))
    box = sh.box(264.,-3.,271.8,3.)
    pad = path.buffer(.325,quad_segs=32).intersection(box).difference(prev)
    margin = .325-r["width"][j].max()/2
    def correct(p):
        return (p.geom_type=="Polygon" and box.covers(p) and p.bounds[0]-old.G.X_CUT>=.10
                and p.covers(path) and p.intersection(prev).area<1.e-8 and margin>=.10)
    assert gate("G3 L7c register",correct(pad),
                [correct(translate(pad,xoff=-.30)),correct(translate(pad,yoff=.50))],
                f"{path.length:.6f} mm, area {pad.area:.6f}, prior d {pad.distance(prev):.5f}, "
                f"lateral allowance {margin:.6f}, seam {pad.bounds[0]-old.G.X_CUT:.6f}; X−.30 Y+.50")
    return pad,dict(key="L7c",source=pin,top=.74,width=.65,margin=margin,
                    area=pad.area,path=list(path.coords),polygon=sh.to_wkt(pad,rounding_precision=9))


def first_course(out,plate,rot,off,fallback):
    if plate=="P2":
        poly,log = start_pad(out)
    else:
        poly,log = register(out,"K",fallback)
        if plate=="PB-C36":
            from c35wing import union
            poly = poly.intersection(sh.box(176,-40,218,40))
            log["polygon"] = sh.to_wkt(poly,rounding_precision=9)
            log["area"] = poly.area
    # The new .24 stock slab occupies the original gap only at the pad.
    # No separate, overlapping second raft and no edited machine moves.
    from c35wing import union
    mat = mesh(union([prism(p,0.,.24) for p in sh.get_parts(poly)]))
    assert mat.is_volume
    return (log["key"],"normal_part",mat.vertices@rot.T+[off[0],off[1],0.],mat.faces),log
