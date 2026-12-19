"""§18.13j B closure, independent CAD subsystem. Local FS,+|WS|,WL in mm.

Coupon Python, -B. `issue stageN` requires a NEW stage in run7/closure.
No W overlay, global pose, gear change, wheel-shaped cutter or slicer.
The installed carriage/index audit consumes the four COMPLETE owners. The
roof, skin, component and seat masks are metrology, not additional owners.
"""
import sys
sys.dont_write_bytecode = True
from functools import lru_cache
from pathlib import Path
import re
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString
from wb6_relief import d, isolated, panel as prior_panel, FP
from option_a_pair import source_mesh

BASE = d.ROOT / "run6"
ISS = BASE / "integrated1/issued.json"
AC = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-WB-integrated-12735012/run13/doors/input/outline.json")
REF = AC.parents[2] / "source/wb_source_spec.json"
EVID = Path.home()/".copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files"
OUT = d.ROOT / "run7/closure"
LOCK = {ISS:"56a98f65e54f4b404dc2dbceadcd0548d064e6d2baaf3561c0b09424592b97a6",
        AC:"fcc0bc97fad968de72bad2be941bacdef54e037250b0474ae8552a13d563943c"}
KINDS = ("one", "two")
EDGES = ("fore", "aft")
OWNERS = ("host", "fore-leaf", "aft-leaf", "shared-support")
F, K, A, O = 98.088822, 3.244878, 112.305789, 10.037
ROI = shapely.box(97.02, 2.17, 113.38, 11.10)
RIM = .52                    # width of the integral OUTSIDE-backed machined edge
RIM_Z = .87                  # not a rabbet projecting under the opening
LANDS_SKIM = .46             # NC: same face cut, keep WB6 backing above this depth
THROAT_Z = 4.35              # blind depth above the native face, not absolute WL
REVEAL = .15
SPLIT = .1505
EPS = 1.e-7


@lru_cache(None)
def source():
    for p, h in LOCK.items():
        if d.sha(p) != h:
            raise ValueError(f"unrecognised input: {p}")
    j = d.read(ISS)
    if d.read(AC)["limits"]["x"] != [F,A] or d.read(AC)["limits"]["inboard"] != K:
        raise ValueError("wrong AC register")
    return j


def srcrow(r):
    return source_mesh(r["path"],r["sha256"])


@lru_cache(None)
def base(h):
    j = source()
    # WB6 stores the complete host in signed aircraft coordinates. Door files
    # instead already use the positive ordinate on each OWN native surface.
    host = {s:d.tf(srcrow(j["host"][h][s]),d.MIR[h]) for s in ("opened","closed")}
    doors = {n:j["doors"]["door"+h+":"+n] for n in OWNERS[1:]}
    for n,r in doors.items():
        assert [r["path"],r["sha256"]] == j["assets"]["B-"+r["id"]]
        assert np.array_equal(d.MIR[h]@r["transforms"]["flight"],d.I)
    parts = {n:srcrow(r) for n,r in doors.items()}
    assert len([m for m in host["opened"].decompose() if m.volume()>EPS])==3
    assert min(d.bounds(host["opened"])[:,1])>=-1e-10
    return host,parts,doors


def decode(s):
    return shapely.from_wkb(bytes.fromhex(s))


@lru_cache(None)
def outline(h,k):
    p = decode(d.read(AC)["hands"][h]["cut"]["wkb_hex"])
    if k=="original":
        return p
    assert k in KINDS
    # Upper ends of these Boolean strips are inside the existing polygon:
    # a strip spanning y=3.24..6, for instance, fills an UNLICENSED aft notch.
    q = p | shapely.box(98.6,K,A,4.0)
    if k=="two":
        q |= shapely.box(106.,9.0,111.75,9.626)
    # run13 cleaned to 1e-5; also retire the 0.00012 mm outboard rounding
    # relative to the stricter j hard cap. Do not round the ruling instead.
    return shapely.orient_polygons(q & shapely.box(F,K,A,O))


def split(p):
    p=p.buffer(-REVEAL,quad_segs=12)
    line=LineString([(109.32,-10.),(109.32,5.96),(107.96,6.45),
                     (107.96,8.05),(109.32,8.53),(109.32,30.)])
    slit=line.buffer(SPLIT/2,quad_segs=12)
    fore=Polygon([(80.,-10.),*line.coords,(80.,30.)])
    return {"fore":(p & fore)-slit,"aft":(p-fore)-slit}


def prism(p,lo=-2.,hi=30.):
    loops=[]
    for q in shapely.get_parts(shapely.orient_polygons(p)):
        if q.geom_type!="Polygon" or q.area<=1e-13:
            continue
        loops.extend(np.array(r.coords)[:-1] for r in (q.exterior,*q.interiors))
    return d.md.CrossSection(loops,d.md.FillRule.NonZero).extrude(hi-lo).translate((0,0,lo))


def ray(m,x,y):
    return m.ray_cast((x,y,-3.),(x,y,33.))[0]


@lru_cache(None)
def graph(h):
    """Make a single native OML graph directly from first-visible facets of the
    issue's CLOSED host, not a fit to a grid nor a translated R panel on L.
    Solid below the graph; cutting to G+depth cannot remove the crown.
    """
    ref=base(h)[0]["closed"]
    # Keep the new backing this side of the folded fairing. The exact native
    # topology is seeded by its *own hand* (including every crease). Replace
    # EVERY upper vertex by its first ray on the WB6 issue. No resampling grid.
    region=outline(h,"two").buffer(.60,quad_segs=12)
    m=prism(region,-4.,9.25)-d.air(h)
    v=d.vv(m).copy()
    for row in v:
        if row[2]<-3.99:
            continue
        z=ray(ref,*row[:2]).position[2]
        assert abs(z-row[2])<2e-6,(h,row,z)
        row[2]=z
    g=d.mesh_with(m,v)
    assert len(d.bits(g))==1 and d.vol(g)>800
    return g


def band(h,p,t):
    g=graph(h)
    return (g.translate((0,0,t))-g)^prism(p)


@lru_cache(None)
def protected(h):
    p=outline(h,"two")
    # The underside graph reaches <8.33 here; the native solid is continuous
    # up to 9.24. Everything above that in the native complement is a real
    # upper/re-entrant exterior, NOT expendable hidden stock. A cube contains
    # the whole .62 sphere; the offset therefore errs towards keeping stock.
    ext=prism(p.buffer(.85,quad_segs=12),9.24,21.)-d.air(h)
    return ext,ext.minkowski_sum(d.md.Manifold.cube([1.24]*3,True))


@lru_cache(None)
def tooling(h,k):
    p=outline(h,k);g=graph(h);D=prism(p)
    # Independently ream the two paired journal pockets, on their ACTUAL
    # unchanged shafts. The as-issued fore jaws were in the roof at FLIGHT.
    # These are hidden circular mill features, not a subtraction of a door
    # swept volume. The existing purchased feet are remote and tested again.
    from stock import post
    holes=[]
    for w in fixtures(h)[0].values():
        c,axis,_,_=d.fr(w["card"])
        half=w["card"]["a"]+.26+.17
        holes.append(post(c-half*axis,c+half*axis,1.67))
    journals=(d.union(holes)^D)-protected(h)[1]
    aft=p & shapely.box(107.,7.75,A,O)
    throat=((D^g.translate((0,0,THROAT_Z)))+(prism(aft)^g.translate((0,0,5.75))))-protected(h)[1]
    return throat+journals,(D^g.translate((0,0,LANDS_SKIM)))+journals


def back(h,k):
    p=outline(h,k);source_host=base(h)[0]["opened"]
    pieces=sorted(source_host.decompose(),key=lambda m:m.volume(),reverse=True)
    H=pieces[0]
    # Only the existing underside stock inside the licensed column is milled.
    # Leave an integral .52-wide positive backing *outside* the new opening,
    # including at the former steps. It is not a floating separate door.
    collar=p.buffer(RIM,quad_segs=12)-p
    assert ROI.covers(collar)
    rim=band(h,collar,RIM_Z)
    def machine(tool):
        main=(H-tool)+rim
        return d.md.Manifold.compose([main,*pieces[1:]])
    pos,neg=tooling(h,k)
    return machine(pos),machine(neg),rim


def sheet(h,e,p):
    # Cut the new native surface over its FULL plan; do not extend a bounding
    # rectangle off an old leaf. Same two fore/aft stations and fore formed sill.
    t=d.sheet(h)[2]
    m=band(h,p,t)
    if e=="aft":
        return m
    v=d.vv(m).copy()
    for row in v:
        hit=ray(base(h)[0]["closed"],*row[:2])
        dz=row[2]-hit.position[2]
        assert -2e-5<dz<t+2e-5,(row,dz)
        t1=np.interp(row[1],[3.,4.5,6.,6.8,7.5,8.15,8.75,9.18,9.65,10.],
                     [.624,.628,.644,.652,.665,.690,.726,.752,t,t])
        row[2] += np.clip(dz/t,0.,1.)*(t1-t)
    return d.mesh_with(m,v)


@lru_cache(None)
def fixtures(h):
    source()                    # masks are allowed only after parent verification
    parts=base(h)[1]
    s,z=isolated(h)
    for e in EDGES:
        n=e+"-leaf"
        assert abs(d.vol(s[n])-d.vol(parts[n]))<1e-6 and d.vol(parts[n]-s[n])<1e-6
        assert d.vol(prior_panel(h,e)-parts[n])<1e-7
    F0=s["shared-support"]
    assert d.vol(F0-parts["shared-support"])<1e-7
    return z,F0


def metric_ref(p):
    return [str(p),d.sha(p)]


def archive_host(path,h,m):
    """Keep ALL non-principal faces, even zero-volume WB6 coplanar slivers,
    verbatim apart from the one mandatory reflection/winding change on L.
    A mesh-library decompose/compose can silently retriangulate such slivers.
    """
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    r=source()["host"][h]["opened"]
    assert d.sha(r["path"])==r["sha256"]
    with np.load(r["path"],allow_pickle=False) as src:
        v=src["v"];f=src["f"].astype(int)
    graph=coo_matrix((np.ones(f.size,bool),(f.ravel(),np.roll(f,1,axis=1).ravel())),
                     shape=(len(v),len(v)))
    _,ids=connected_components(graph,directed=False)
    main=ids[np.argmax(v[:,0])];extra=f[ids[f[:,0]]!=main]
    ii,inv=np.unique(extra,return_inverse=True)
    side=v[ii].copy();ix=inv.reshape(-1,3)
    if h=="L":side[:,1]*=-1;ix=ix[:,::-1]
    principal=max(m.decompose(),key=lambda z:z.volume());sm=principal.to_mesh64()
    pv=np.asarray(sm.vert_properties)[:,:3]
    pts=np.r_[pv,side];fc=np.vstack([sm.tri_verts,ix+len(pv)]).astype(np.uint64)
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("xb") as out:np.savez_compressed(out,v=pts,f=fc)
    ref=metric_ref(path);q=source_mesh(*ref)
    assert abs(d.vol(m)-d.vol(q))<1e-6
    with np.load(path,allow_pickle=False) as a:
        assert np.array_equal(a["v"][-len(side):],side) and np.array_equal(a["f"][-len(ix):]-len(pv),ix)
    return ref


def store(out,h,k,selection):
    path=out/k/h
    z,F0=fixtures(h); _,src,doors=base(h)
    H,kept,rim=back(h,k)
    plan=split(outline(h,k))
    pans={e:sheet(h,e,plan[e]) for e in EDGES}
    if selection:
        from wb7_closure_seats import build
        bodies,z,F0=build(h,pans,selection[h]["selected"],selection[h].get("collars"),
                          selection[h].get("reinforced_fore_tangs",False))
    else:
        bodies={"shared-support":src["shared-support"]}
        for e,w in z.items():
            hw=d.union(m for n,m in w["moving"].items() if n!="sheet")
            bodies[e+"-leaf"]=hw+pans[e]
    bodies["host"]=H
    gauges={"fixed-rim":rim,"closure-support-without-WB6-index":F0}
    for e in EDGES:
        n=e+"-leaf";w=z[e];q=bodies[n];p=pans[e];gauges[e+"-sheet"]=p
        assert len(d.bits(q))==1 and d.vol(q)>d.vol(p)
    gen={n:(archive_host(path/"host.npz",h,H) if n=="host" else
            d.archive(path/(n+".npz"),bodies[n])) for n in OWNERS}
    ctrl=archive_host(path/"host-lands-kept.npz",h,kept)
    gauge={n:d.archive(path/"gauges"/(n+".npz"),m) for n,m in gauges.items()}
    assert all(len([m for m in source_mesh(*a).decompose() if m.volume()>EPS])==3
               for a in (gen["host"],ctrl))
    motions={e:doors[e+"-leaf"]["motion"] for e in EDGES}
    print("CLOSURE",k,h,"cut",outline(h,k).area,"host removed",d.vol(base(h)[0]["opened"]-H),
          "land NC selects",d.vol(kept-H),"mm3",flush=True)
    return gen,{"host":ctrl},gauge,motions


def stage(name):
    if not re.fullmatch(r"stage[1-9][0-9]*",name):
        raise ValueError("use a numbered fresh stage inside the owned closure folder")
    return OUT/name


def issue(name,search=None,collars=None,tangs=None):
    root=stage(name)
    root.mkdir(exist_ok=False,parents=True)
    maps={k:{} for k in KINDS}; neg={k:{} for k in KINDS}
    masks={k:{} for k in KINDS}; motion={}
    sel=None
    if search is not None:
        assert re.fullmatch("search[1-9][0-9]*",search)
        sel={h:d.read(OUT/search/h/"selected.json") for h in "RL"}
        issued={h:dict(selected=sel[h]["selected"],receipt=metric_ref(OUT/search/h/"selected.json")) for h in "RL"}
        if collars:
            assert re.fullmatch("collars[1-9][0-9]*",collars)
            for h in "RL":
                r=OUT/collars/h/"selected.json";sel[h]["collars"]=d.read(r)["selected"]
                issued[h].update(collars=sel[h]["collars"],collar_receipt=metric_ref(r))
                if tangs:
                    assert tangs=="reinforced"
                    sel[h]["reinforced_fore_tangs"]=issued[h]["reinforced_fore_tangs"]=True
        d.put(root/"selected-seats.json",issued)
    for k in KINDS:
        for h in "RL":
            maps[k][h],neg[k][h],masks[k][h],motion[h]=store(root,h,k,sel)
    d.put(root/"owners.json",maps); d.put(root/"lands-kept.json",neg)
    d.put(root/"gauges.json",masks);d.put(root/"frames.json",dict(
        units="mm, FS +|WS| WL, R and L per-hand native; all four owners already placed. No door transform in FLIGHT.",
        canonical_flight_matrix=d.I,canonical_to_aircraft=d.MIR,handed_local_pivots=motion,
        opening="Canonical: R_axis(point,direction,fraction*opening_deg). FLIGHT=(0,0); DOWN=(1,0); both parked=(1,1).",
        host="COMPLETE WB6 issued host, only B throat/rim modified. Both inherited non-principal components included.",
        support="Integrated WB6 support includes its existing WB6 index. Gauge closure-support-without-WB6-index is the bare closure for replacing the old index, NOT another owner.",
        original={str(p):h for p,h in LOCK.items()}))


if __name__=="__main__":
    if len(sys.argv) not in (3,4,5,6) or sys.argv[1]!="issue":
        raise SystemExit(__doc__)
    issue(*sys.argv[2:])
