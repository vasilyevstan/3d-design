"""§18.13i R5 only: handed diagnostic solids in door-local +|WS|, mm.

  /tmp/a380-lead-env/bin/python -B AirbusA380/scripts/wb6_relief.py scout R
  ... issue /absolute/fresh/dir
  ... structure|travel|skin /absolute/issued/dir R|L
  ... attained /absolute/issued/dir R|L    # after skin, on the same owner map
  ... trials /absolute/issued/dir         # separate maps; never a candidate swap

The wheel enclosures are gauges, NEVER cutters. Rebuild fittings from their own
stations; no geometry, schedule, pitch limit or door park is inferred from a
clearance test. All B poses are from the immutable integrated3 B6 issue.
"""
import sys
sys.dont_write_bytecode = True
import argparse
import itertools
from pathlib import Path
from functools import lru_cache

import numpy as np
import shapely
from shapely.geometry import Point, Polygon
import wb5_door as d
from wb5_door_gauge import spinning, faces, nearest, triangles
from wb5_door_check import registered
from option_a_pair import FP, frame, source_mesh
from stock import post
from door_build import host as closed_reference
from bench import classify
from surface import mic

R5 = d.ROOT / "run5"
D2 = R5 / "doors2"
B6 = R5 / "integrated3"
LOCK = {
    D2 / "scene.json": "7f8b12a468ab07be9a2369e0d95a05d604497c4d315ba299b6e840af00e3c849",
    B6 / "issued.json": "cb555059ac2905f281551344de710b22bbdd6d4336c822d925c685221bb9ab8b",
    B6 / "states.json": "f2da3749059a1d6109c8e75b148775600c0a46f4e3655238c3e9f07b325a74d0",
    B6 / "motion.json": "3e0f690f4a2d21c5cb1b56964fd46dd64a2f4a324a03bd8ff781061641fd49cf",
}
EPS = 1e-7
ROTOR = ("rotor0", "rotor1", "rotor2")
BANDS = {"neutral": (-1., 1.), "zero": (0., 0.), "low": (-3.44, -2.44),
         "wide": (-2., 2.), "free": (-3.44, 18.5)}
NAMES = ("aft-leaf", "shared-support", "host", "fore-leaf")
FIRST = "split-feet-paired-109.72"
SELECTED = "split-feet-isolated-purchase"


@lru_cache(None)
def source():
    for path, digest in LOCK.items():
        assert d.sha(path) == digest, path
    j, s = d.read(B6 / "issued.json"), d.read(D2 / "scene.json")
    assert Path(j["door_geometry_dir"]) == D2 and Path(j["B_geometry_dir"]) == R5/"B/build6"
    for p, sha in (s["immutable_dependencies"] | j["dependencies"]).items():
        assert d.sha(p) == sha, p
    return j, {a["hand"] + ":" + a["name"]: a for a in s["assets"]}


def diff(m, n):
    return d.vol(m-n) + d.vol(n-m)


@lru_cache(None)
def original(h):
    j, a = source()
    m = {n: d.tf(d.loadrow(a[h+":"+n]), d.MIR[h] @ a[h+":"+n]["transforms"]["flight"])
         for n in d.NAMES}
    for n in d.NAMES:
        assert [a[h+":"+n]["path"], a[h+":"+n]["sha256"]] == j["assets"]["B-"+a[h+":"+n]["id"]]
        assert np.allclose(d.MIR[h] @ a[h+":"+n]["transforms"]["flight"], d.I)
    m["host"] = d.principal(h)
    opened = d.kit().hosts[h]["opened"]
    reopened = d.tf(max(d.loadrow(opened).decompose(), key=d.vol), d.MIR[h])
    # Exact mesh equality, unlike subtracting the native left host from itself
    # (self-Boolean cancellation there leaves 2.74e-5 mm3 of numerical dust).
    assert np.array_equal(d.vv(m["host"]), d.vv(reopened))
    assert np.array_equal(m["host"].to_mesh64().tri_verts, reopened.to_mesh64().tri_verts)
    s, z, tie, plan = d.assemble(h, dict(seats=[[101.06,9.12],[104.50,9.20],[105.45,8.17]]))
    for n in d.NAMES:
        assert diff(s[n], m[n]) < EPS, (h, n)
    for e in ("fore", "aft"):
        assert diff(z[e]["moving"]["sheet"], panel(h, e)) < EPS
    return m, z, tie, plan


@lru_cache(None)
def panel(h, e):
    return d.loadrow(d.read(D2 / h / "geometry.json")["leaves"][e]["sheet"])


def route(h):
    return source()[0]["routes"]["B"+h]


@lru_cache(None)
def part(h, n, released=False):
    j = source()[0]
    r = j["rows"]["B"+h+":"+n]
    if released and n == "mount":
        r = r["released"]
    return d.tf(source_mesh(*j["assets"][r["n"]]), d.MIR[h] @ r["T"])


def translation(h, c):
    M = frame(route(h), c, "rotor0")
    assert np.array_equal(M[:3,:3], np.eye(3))
    return M[:3,3]


def real(h, n, c, ph=0., sp=0., released=False):
    M = frame(route(h), c, n)
    j, axes = d.KAX["B"]
    if n in (*ROTOR, "truck", "keypin", "retainer"):
        M = M @ d.rot(j, -d.Y, ph)
        if n in ROTOR:
            M = M @ d.rot(axes[n], d.Y, sp)
    return d.tf(part(h, n, released), M)


@lru_cache(None)
def cover(h, n, band):
    # Validate the unposed issue against the stock used by the independent
    # slab generator. Translate the bound with B6's *own* BR84 / BL87 course.
    assert diff(part(h, n), d.parts("B", h)[n]) < EPS
    return spinning(h, n, 0., *BANDS.get(band, band))[0]


def link(points, radii):
    return d.union(d.bar(a, b, r) for a,b,r in zip(points,points[1:],radii)
                   if np.linalg.norm(np.subtract(a,b)) > 1e-7)


def host_bays():
    # Two positive rectangular internal liner/rib pocket specifications, not
    # an enlarged aperture or a swept wheel used for Boolean difference.
    return d.union([d.box([103.72, 2.94, 6.93], [104.61, 5.29, 8.75]),
                    d.box([107.70, 2.99, 7.07], [109.92, 4.85, 9.24])])


@lru_cache(None)
def pockets(h):
    pr = original(h)[0]["host"]
    return pr - host_bays()


def design(h, x, height, catch_y=7.93, lane=5.28, rail=13.22, catch_x=109.13):
    """Matched bearing pair, original shaft sizes and jaw arms. Raise stationary
    bridge above the tyres; put the centre datum web under the tyre into the
    inter-tyre lane before climbing. Neither root or panel is a trim allowance.
    """
    old, zs, tie, _ = original(h)
    af, fore = zs["aft"], zs["fore"]
    card = dict(af["card"], c=[x, af["card"]["c"][1], height], catch=[catch_x, catch_y])
    a = d.one_zone(h, d.BASE, "aft", panel(h,"aft"), card)
    c, e, side, T = d.fr(card)
    fs = a["fixed"]
    y0,y1 = c[1]-card["a"]-.66, c[1]+card["a"]+.66
    ends = [[x,y,rail] for y in (y0,y1)]
    fs["zone-beam"] = link(ends,[.345])
    for i,(y,end) in enumerate(zip((y0,y1),ends)):
        fs["pintle-back"+str(i)] = link([[x,y,height],end],[.30])
    fs["beam-node"] = link([a["node"], [x,a["node"][1],rail]], [.345])
    for i,q in enumerate(a["seats"]):
        foot=q["point"]+(.59 if i<2 else .47)*card["seat_sides"][i]*e+.40*q["normal"]
        # All three bearing faces and their pilot bores remain intact.
        if i==1:
            lane_y=lane
        elif i==0:
            lane_y=3.85
        else:
            lane_y=8.85
        x0 = foot[0] - (.48 if i==1 else .27)
        pts=[foot, [x0,foot[1],foot[2]], [x0,lane_y,foot[2]],
             [x0,lane_y,rail], [x,np.clip(lane_y,y0,y1),rail]]
        fs["seat-web"+str(i)] = link(pts,[.25,.25,.25,.29])
    tip=a["catch"]
    toe=np.array([catch_x,catch_y+.88,tip["bottom"]+tip["L"]-.27])
    fs["keeper-web"]=link([toe, toe+.37*d.X, [toe[0]+.37,toe[1],rail],
                            [x,np.clip(toe[1],y0,y1),rail]],[.25,.25,.29])
    return ({"aft-leaf":d.union(a["moving"].values()),
             "shared-support":d.union([*fore["fixed"].values(),*fs.values(),tie]),
             "host":pockets(h),"fore-leaf":old["fore-leaf"]},
            {"aft":a, "fore":fore})


def tracks(h, lift=0., x=110.74, lane=8.03, seat1=(109.42,6.43), catch=(109.13,7.94), plain=(110.58,8.89)):
    """Keep both captured journals, orient a positive dogleg bridge over the
    inboard tyre, carry the sprung tooth and its keeper together. Integral
    three-datum web first runs under the tyre, then rises in the intertyre slot.
    """
    old,z,tie,_=original(h)
    orig=z["aft"]
    card=dict(orig["card"], c=[x,6.39,10.43+lift], catch=list(catch),
              seats=[orig["card"]["seats"][0],list(seat1),list(plain)])
    a=d.one_zone(h,d.BASE,"aft",panel(h,"aft"),card)
    fs=a["fixed"]
    c,e,v,T=d.fr(card); y0,y1=c[1]-card["a"]-.66,c[1]+card["a"]+.66
    if lift:
        # Terminate *below* the free jaw arms and pass between them; no
        # triangular brace is allowed to weld the independent spring spans.
        top=c[2]-.76; ledge=max(13.13,top-1.02)
        spine=d.tf(d.box([-.235,-1.075,-1.015],[.235,1.075,-.47]),T)
        x0=x+.24
        foot=[x0,lane,d.underside(h,x0,lane)+d.sheet(h)[2]-.18]
        a["moving"]["jaw-root"]=spine+link([[x0,c[1],top],[x0,c[1],ledge],
                                         [x0,lane,ledge],foot],[.32,.32,.32])
    # Original pintles and backs retain their full anchorage. The middle of
    # the rail arches upwards rather than straight through the outboard tyre.
    zold=c[2]+1.53; high=max(zold,13.18)
    pts=[[x,y0,zold],[x,5.12,zold],[x,5.48,high],[x,7.93,high],
         [x,8.29,zold],[x,y1,zold]]
    fs["zone-beam"]=link(pts,[.345]*5)
    fs["beam-node"]=link([a["node"],[x,5.08,zold]],[.345])
    # Preserve the second port and its actual backing root. Carry it first
    # to the forward edge of the bay (inside existing AC), not up the wheel.
    q=a["seats"][1]; toe=q["point"]-.59*e+.40*q["normal"]
    toe2=toe-.46*d.X; xw=107.46
    pts=[toe,toe2,[xw,toe2[1],toe2[2]],[xw,5.12,toe2[2]],
         [xw,5.12,zold],[x,5.12,zold]]
    fs["seat-web1"]=link(pts,[.245,.245,.245,.245,.29])
    # Both sides of the snap return move outboard. Do not retain a stationary
    # lip in its old lane or let an orphan web masquerade as a working catch.
    tz=a["catch"]["bottom"]+a["catch"]["L"]-.27
    tx,ty=card["catch"]; yb=ty+.88
    pts=[[tx,yb,tz],[tx+.35,yb,tz],[tx+.35,yb,max(tz+.36,11.38)],
         [tx+.35,8.10,max(tz+.36,11.38)],[tx+.35,8.10,high],
         [x,8.11,high]]
    fs["keeper-web"]=link(pts,[.245,.245,.245,.245,.29])
    if lift:
        # Avoid routing the inner port's positive backing up through the axle.
        q=a["seats"][0]; toe=q["point"]-.59*e+.40*q["normal"]
        pts=[toe,toe-.48*d.X,[107.47,toe[1],toe[2]],
             [107.47,toe[1],zold],[x,y0,zold]]
        fs["seat-web0"]=link(pts,[.245,.245,.245,.29])
        # Outside the reentrant upper shoulder, turn the third stay inboard
        # before it climbs; the third datum and both panels remain tangible.
        q=a["seats"][2];toe=q["point"]-.47*e+.40*q["normal"]
        pts=[toe,toe-.48*d.X,[toe[0]-.48,8.06,toe[2]],
             [toe[0]-.48,8.06,zold],[x,8.10,zold]]
        fs["seat-web2"]=link(pts,[.245,.245,.245,.29])
    return ({"aft-leaf":d.union(a["moving"].values()),
             "shared-support":d.union([*z["fore"]["fixed"].values(),*fs.values(),tie]),
             "host":pockets(h),"fore-leaf":old["fore-leaf"]},
            {"aft":a, "fore":z["fore"]})


def split_feet(h, ui=5.20, uo=7.97, spread=.74, catch=(108.48,7.60), center=(109.42,6.43),
               plain=(110.58,8.89)):
    """Same hinge axis and two full original split journals, no centre spine
    in the wheel. The four spring legs end individually on the *moving* panel.
    No half-ring or latch lip is shaved to produce a favourable tyre gap.
    """
    s,z=tracks(h,seat1=center,catch=catch,plain=plain)
    a=z["aft"]; moving=a["moving"]; del moving["jaw-root"]
    roots=[]
    for i,yr in enumerate((ui,uo)):
        C=np.asarray(a["motion"]["pintle_centres"][i]); jar=a["rings"][i][0];feet=[]
        for side in (-1,1):
            x=C[0]+side*spread
            start=[x,C[1],C[2]-.65]
            toe=[x,yr,d.underside(h,x,yr)+d.sheet(h)[2]-.19]
            # .50 x .50 sections, continuous overlapping swept square knees;
            # take the opposite direction to the nearby fixed pilot seat.
            def stamp(p):
                return d.md.Manifold.cube([.49,.50,.49],True).translate(p)
            knee=[x,yr,C[2]-.97];lower=[x,yr,min(knee[2]-.24,toe[2]+.35)]
            link0=d.union(d.md.Manifold.batch_hull([stamp(p),stamp(q)])
                          for p,q in zip([start,knee,lower],[knee,lower,toe]))
            feet.append(link0);roots.append([start,knee,lower,toe])
        moving["jaw"+str(i)]=d.union([jar,*feet])
    s["aft-leaf"]=d.union(moving.values())
    a["spring_roots"]=roots
    return s,z


def isolated(h):
    s,z=split_feet(h,5.32,7.65,.87,plain=(109.72,8.91))
    a=z["aft"];x,y,height=a["card"]["c"];zold=height+1.53;hi=13.18
    a["fixed"]["zone-beam"]=link([[x,3.87,zold],[x,5.34,zold],[x-.38,5.75,hi],
            [x,6.18,hi],[x,7.93,hi],[x,8.29,zold],[x,8.91,zold]],[.345]*6)
    s["shared-support"]=d.union([*z["fore"]["fixed"].values(),*a["fixed"].values(),original(h)[2]])
    return s,z


def trial_metrics(h, g):
    s,z = g
    f,a = s["shared-support"],z["aft"]
    leaf=s["aft-leaf"]
    w=cover(h,"rotor2","neutral").translate(translation(h,1.))
    wlow=cover(h,"rotor2","low").translate(translation(h,1.))
    field=lambda m: (d.distance(m,w,1.),d.common(m,w))
    rest=d.union(v for k,v in a["moving"].items() if k!="catch")
    rel=rest+d.bend(a,.135)
    fractions=np.linspace(0,1,33)
    hits=[d.common(d.tf(rel,d.localmat(a,t)),f) for t in fractions]
    return dict(bodies=[len(d.bits(s[k])) for k in ("aft-leaf","shared-support","host")],
                closed=d.common(f,leaf),release=max(hits),at=fractions[np.argmax(hits)],
                neutral=[field(m) for m in (leaf,f)], low=[d.distance(m,wlow,1.) for m in (leaf,f)],
                native_gap=d.distance(f,d.box([76,-1,-1],[124,26,34])-d.air(h),1.),
                outside_plan=[(d.projection(v)-d.outline(h)).area for v in (leaf,f)],
                left_out=[k for k,m in a["moving"].items() if d.distance(m,w,.5)<.15],
                fixed_left=[k for k,m in a["fixed"].items() if d.distance(m,w,.5)<.15])


def scout(h):
    for x,z in [(110.74,10.43),(111.02,9.03),(111.07,8.87),(111.12,8.80),
                (111.15,8.70),(111.12,9.15),(110.90,8.85),(110.74,8.83)]:
        g=design(h,x,z)
        print(h,x,z,trial_metrics(h,g),flush=True)


def meshcheck(m):
    p=m.to_mesh64(); F=np.asarray(p.tri_verts)
    _,ct=np.unique(np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),axis=1),
                   axis=0,return_counts=True)
    return dict(volume=d.vol(m),positive_components=list(map(d.vol,d.bits(m))),
                components=len(m.decompose()),edges_not_two=int(np.count_nonzero(ct!=2)),
                triangles=len(F))


def variants():
    v={"as-built":("original",()), "arch-paired":("tracks",(0.,110.74,8.03,(109.42,6.43),(108.48,7.60))),
       SELECTED:("isolated",())}
    for x,z in [(110.74,10.43),(111.02,9.03),(111.07,8.87),(111.12,8.80),
                (111.15,8.70),(111.12,9.15),(110.90,8.85),(110.74,8.83)]:
        v[f"low-shaft-{x:.2f}-{z:.2f}"]=("design",(x,z))
    for lift in (0.,3.12,3.8,4.35,4.70):
        v[f"roof-track-{lift:.2f}"]=("tracks",(lift,))
    for x,y in ((109.57,5.20),(109.75,5.34),(110.01,5.31)):
        v[f"roof-slot-{x:.2f}-{y:.2f}"]=("tracks",(3.8,110.74,8.03,(x,y)))
    for x,y in ((108.83,7.56),(108.50,7.64),(108.54,7.74),(108.54,7.84),
                (108.56,7.91),(108.63,7.76),(108.73,7.71)):
        v[f"catch-{x:.2f}-{y:.2f}"]=("tracks",(0.,110.74,8.03,(109.42,6.43),(x,y)))
    for yi,yo,sp in ((5.2,7.97,.74),(5.4,7.85,.74),(5.2,8.07,.74),(5.,7.85,.74),
                     (5.4,8.03,.74),(5.50,7.72,.74),(5.60,7.66,.74),(5.50,7.63,.66),
                     (5.60,7.76,.86),(5.67,7.65,.90),(5.32,7.65,.87),
                     (5.68,7.56,.74),(5.55,7.58,.81)):
        v[f"feet-{yi:.2f}-{yo:.2f}-{sp:.2f}"]=("feet",(yi,yo,sp))
    for x,y in ((110.58,8.95),(110.58,9.),(110.22,8.94),(110.90,8.94),
                (111.15,8.94),(109.91,8.91),(109.72,8.91)):
        v[f"split-feet-paired-{x:.2f}"+(f"-{y:.2f}" if x==110.58 else "")]=(
            "feet",(5.32,7.65,.87,(108.48,7.60),(109.42,6.43),(x,y)))
    return v


def make(h, key):
    if key=="as-built": return original(h)[:2]
    fun,args=variants()[key]
    return {"tracks":tracks,"design":design,"feet":split_feet,"isolated":isolated}[fun](h,*args)


def store_article(root,key,host_refs,selected=False):
    base=root if selected else root/"variants"/key
    owners={};mot={};short={};exchange={}
    for h in "RL":
        s,z=make(h,key); owners[h]={};exchange[h]={};reopened={}
        for n in NAMES:
            if n=="host":
                ref=host_refs[h][int(key!="as-built")]
            elif n=="fore-leaf" or key=="as-built":
                q=source()[1][h+":"+n];ref=[q["path"],q["sha256"]]
            elif selected:
                ref=d.archive(base/h/(n+".npz"),s[n])
            else:
                # The normal 1e-6 volume re-open gate rejects some unselected
                # coincident-face CADs. Archive (never approve) their actual
                # triangles AND explicitly measure the failure on re-opening.
                # A partially written rejected trial is resumable read-only.
                path=base/h/(n+".npz")
                if not path.exists():
                    path.parent.mkdir(exist_ok=True,parents=True)
                    mesh=s[n].to_mesh64()
                    with path.open("xb") as f:np.savez_compressed(f,v=np.asarray(mesh.vert_properties)[:,:3],f=mesh.tri_verts)
                ref=[str(path),d.sha(path)]
            owners[h][n]=ref
            reopened[n]=source_mesh(*ref)
            err=abs(d.vol(s[n])-d.vol(reopened[n]))
            exchange[h][n]=dict(generated=d.vol(s[n]),reopened=d.vol(reopened[n]),error=err,
                                passes_mandatory_1e_6=bool(err<1e-6))
            if selected:assert err<1e-6
        mot[h]={e:z[e]["motion"] for e in ("fore","aft")}
        short[h]=trial_metrics(h,(reopened,z))
        if selected:
            for n in NAMES:
                check=meshcheck(source_mesh(*owners[h][n]))
                assert len(check["positive_components"])==1 and not check["edges_not_two"],(h,n,check)
            assert short[h]["closed"]<EPS and short[h]["release"]<EPS, (h,short[h])
            assert max(short[h]["outside_plan"])<EPS and short[h]["native_gap"]-FP>=.60
            for e in ("fore","aft"):
                assert np.array_equal(d.localmat(z[e],.534),d.localmat(original(h)[1][e],.534))
    d.put(base/"poses.json",dict(local_to_FS=d.MIR,handed_local_pivots=mot,
                                 rules="fore DOWN fraction=1; aft DOWN=0; FLIGHT=0 both. Independent hinges per doors2."))
    d.put(base/"stations.json",dict(variant=key,parameters=variants()[key],trial=short,selected=selected,
                                    NPZ_reload_gate=exchange))
    # This intentionally has ONLY R and L; downstream tools may iterate keys.
    d.put(base/"owners.json",owners)
    if key.startswith("roof-slot-"):
        for h in "RL":
            bodies={n:source_mesh(*f) for n,f in owners[h].items()}
            tests={b:{n:{o:gauge(cover(h,n,b).translate(translation(h,1.)),m,1.)
                         for o,m in bodies.items()} for n in ROTOR} for b in ("neutral","low","wide","zero")}
            d.put(base/f"flight-{h}.json",tests)
    return [str(base/"owners.json"),d.sha(base/"owners.json")]


def issue(root):
    if root==R5 or R5 in root.parents:raise ValueError("the baseline is immutable")
    root.mkdir(exist_ok=False)
    ref={}
    for h in "RL":
        ref[h]=[d.archive(root/h/"host-opened-principal.npz",original(h)[0]["host"]),
                d.archive(root/h/"host-relieved.npz",pockets(h))]
    d.put(root/"host-assets.json",ref)
    row=store_article(root,SELECTED,ref,True)
    print("R5 interface",row,"selected",SELECTED,"both unchanged hinge transformations",flush=True)


def trials(root):
    ref=d.read(root/"host-assets.json"); files={}
    for key in variants():
        if key==SELECTED:
            row=[str(root/"owners.json"),d.sha(root/"owners.json")]
        elif (root/"variants"/key/"owners.json").exists():
            path=root/"variants"/key/"owners.json"
            for h,tab in d.read(path).items():
                for n,(p,ha) in tab.items():assert d.sha(p)==ha,(key,h,n)
            row=[str(path),d.sha(path)]
        else:
            row=store_article(root,key,ref)
        files[key]=row
    d.put(root/"variants.json",dict(selected=SELECTED,maps=files,
          scope="Only the top-level owner map is the selected R5 diagnostic. Rejected numerical trials have their actual stock and their own poses."))
    print("physical variant owner maps",len(files),flush=True)


def gauge(a,b,cap=1.5):
    raw=d.distance(a,b,cap)
    v=d.common(a,b) if raw<1e-7 else 0.
    # Mesh min_gap operates on boundary surfaces, so don't credit a contained
    # object as free. Assembly covers are not rod/tyre contact witnesses.
    if v>EPS: raw=0.
    return [max(0.,raw-FP),v]


def ray_segments(mesh, P, N, reach=6.):
    return [float((np.asarray(z.position)-P)@N)
            for z in mesh.ray_cast(P-reach*N,P+reach*N)]


def native_witness(h, owners, c, ph, sp=0.):
    """Finite positive common inside the first 0.60 of an *uncut* native
    exterior facet, not the box of a cover. Normals point INTO the aeroplane.
    """
    wh=real(h,"rotor0",c,ph,sp); H=owners["host"]; inter=wh^H
    assert d.vol(inter)>EPS
    # The host may contain zero-volume coincident facets on Boolean output.
    # Work on positive original intersections only and verify every test solid.
    comp=d.bits(inter); ac=d.outline(h); scored=[]
    for pc in comp:
        tv=triangles(pc); vs=d.vv(pc)
        lo,hi=d.bounds(pc)
        grid=np.array([[x,y,0.] for x in np.linspace(lo[0],hi[0],21)
                       for y in np.linspace(lo[1],hi[1],21)])
        loc=np.vstack([vs.mean(0),.55*vs+.45*vs.mean(0),
                       .65*tv.mean(1)+.35*vs.mean(0),grid])
        for x,y,_ in np.unique(np.round(loc,6),axis=0):
            off=Point(x,y).distance(ac)
            if off<.004:continue
            lower=closed_reference(h).ray_cast([x,y,-2.],[x,y,30.])[0]
            P=np.asarray(lower.position);N=-np.asarray(lower.normal);N=N/np.linalg.norm(N)
            hr=ray_segments(H,P,N); wr=ray_segments(wh,P,N)
            # At this point the actual opened principal still has the actual
            # reference first face, not the face of an internal liner.
            if len(wr)!=2 or wr[0]>=.60 or wr[1]<=0:continue
            hi=next((b for a,b in zip(hr,hr[1:]) if abs(a)<.00001 and b>0),None)
            if hi is None:continue
            top=min(.60,hi,wr[1]);bot=max(0.,wr[0]);deep=top-bot
            if deep<=.007:continue
            cent=P+(bot+deep*.5)*N
            scored.append((min(deep*.46,off*.8),off,P,N,wr,hr,cent,deep))
    for est,off,P,N,wr,hr,cent,deep in sorted(scored,key=lambda x:(-x[0],-x[1]))[:100]:
        cent_off=Point(*cent[:2]).distance(ac)
        r=min(.13,est,.95*cent_off)
        for _ in range(10):
            ball=d.md.Manifold.sphere(r,32).translate(cent)
            missing=[d.vol(ball-s) for s in (wh,H)]
            if max(missing)<1e-12 and r>.003:
                # Check that *the whole* ball is in the first .60 of this
                # actual native facet's plane and inside/outside the footprint.
                length=(cent-P)@N
                if length+r>.60 or length-r<=0:break
                moved=ball.translate(-.76*N); bad=d.common(moved,H)
                # Compute the radius of a real inscribed Euclidean ball, not
                # the circumradius of its polyhedral gauge.
                T=triangles(ball)-cent;norm=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0])
                rr=np.min(abs(np.einsum("ij,ij->i",T[:,0],norm))/np.linalg.norm(norm,axis=1))
                if bad>1e-10:break
                return dict(hand=h,rotor="rotor0",crank=c,J2=ph,independent_spin=sp,
                    actual_common_mm3=d.vol(inter),positive_component_bounds_local=[d.bounds(m) for m in comp],
                    true_native_point_FS=d.xyz(P,d.MIR[h]),inward_normal_FS=d.MIR[h][:3,:3]@N,
                    opening_plan_to_native_point_mm=off,coupon_centre_outside_aperture_mm=cent_off,
                    guaranteed_coupon_outside_aperture_margin_mm=cent_off-r,actual_wheel_signed_normal_interval_mm=wr,
                    actual_host_normal_ray_mm=hr,coupon_center_FS=d.xyz(cent,d.MIR[h]),
                    coupon_circumradius_mm=r,guaranteed_inscribed_radius_mm=rr,common_coupon_mm3=d.vol(ball),
                    coupon_inward_normal_depth_range_mm=[length-r,length+r],coupon_escaped_volumes_mm3=missing,
                    moved_outside_skin_control_mm3=bad,guaranteed_translation_deficit_for_015_mm=2*rr+.15,
                    local_inward_wheel_shift_for_060_skin_plus_015_mm=.75-wr[0],
                    local_outward_wheel_shift_for_015_mm=wr[1]+.15,
                    meaning="Same pitch and spin: two coincident inscribed balls force at least 2r+.15 relative translation for the required gap. Normal shift numbers clear this particular ray only; not a new whole-route prescription.")
            r*=.70
    raise ValueError(f"No finite native obstruction witness: {h} {c} {ph}")


def read_owners(root,h):
    return {k:source_mesh(*v) for k,v in d.read(root/"owners.json")[h].items()}


def skin(root,h,tag=""):
    O=read_owners(root,h); result={}
    for c,pp in ((.25,(0.,-3.44)),(.375,(0.,-1.,1.,-3.44,-2.44,2.))):
        for p in pp:
            w=native_witness(h,O,c,p)
            result[f"{c}/{p}"]=w
            print("NATIVE",h,c,p,"X",round(w["actual_common_mm3"],6),"rim",round(w["opening_plan_to_native_point_mm"],5),
                  "missing translation >=",round(w["guaranteed_translation_deficit_for_015_mm"],5),flush=True)
    d.put(root/f"skin-{h}{tag}.json",result)
    print("NEGATIVE CONTROL OK displaced finite coupon outside native host",h,flush=True)


def travel(root,h):
    key=d.read(root/"stations.json")["variant"]
    S,z=make(h,key); A=read_owners(root,h); O=original(h)[0]
    states=d.read(B6/"states.json")["poses"]; assert len(states)==147
    own={"selected":A, "as-built":O}
    for k in own:
        own[k]=dict(own[k])
        # All three bands' tyres lie wholly *inside* the crop with >1.5 mm
        # margin at every reported sample. Thus no manufactured crop boundary
        # can become a near face or change a contact within the search cap.
        own[k]["host"]=own[k]["host"] ^ d.box([87,-4,-7],[123,16,24])
    @lru_cache(maxsize=180)
    def pose(k,n,f):
        body=own[k][n]
        if n.endswith("-leaf") and f:body=d.tf(body,d.localmat(z[n.split("-")[0]],f))
        return body
    @lru_cache(maxsize=50)
    def envelope(n,c,b):
        s=cover(h,n,b).translate(translation(h,c)); lo,hi=d.bounds(s)
        assert np.all(lo>[88.5,-2.5,-5.5]) and np.all(hi<[121.5,14.5,22.5])
        return s
    @lru_cache(None)
    def pair(k,n,c,b,o,f):
        return gauge(envelope(n,c,b),pose(k,o,f),1.)
    def rows(k,c,b,fore,aft):
        return {n:{o:pair(k,n,c,b,o,fore if o=="fore-leaf" else aft if o=="aft-leaf" else 0.)
                   for o in NAMES} for n in ROTOR}
    def minimum(tab):
        g,n,o,v=min((q[0],n,o,-q[1]) for n,owners in tab.items() for o,q in owners.items())
        return [g,n,o,-v]
    fractions=list(np.linspace(0,1,33)); curves={}; audit=[]; index={}; placed={}
    for k in own:
        curves[k]={}
        for b in (BANDS if k=="selected" else ("free","neutral","low","zero")):
            curves[k][b]=[dict(c=c,
                # This is the E5 fixed-aft comparison, not the 147 actuals.
                fixed_aft=rows(k,c,b,float(c<1.),0.),
                open_in_transit=minimum(rows(k,c,b,float(c<1.),float(0.<c<1.)))) for c in fractions]
    for i,sc in enumerate(states):
        w,c,f,root_state=sc["command"]; rel=root_state=="released"
        ff=1. if c==0 else f; af=f
        objects=sc["objects"]
        err=0.
        for ob in (o for o in objects if o["hand"]==h and (o["col"]=="B" or o["col"]=="door")):
            M=d.MIR[h]@np.asarray(ob["M"])
            if ob["col"]=="door":
                nm=ob["owner"].split(h+"-")[-1]
                expected=d.localmat(z[nm.split("-")[0]],ff if nm=="fore-leaf" else af) if nm.endswith("-leaf") else d.I
            else:
                n=ob["owner"].split(":")[-1];r=source()[0]["rows"][ob["owner"]]
                if n=="mount" and ob["n"]!=r["n"]:r=r["released"]
                assert r["n"]==ob["n"]
                expected=frame(route(h),c,n)@d.MIR[h]@r["T"]
            err=max(err,float(np.max(abs(expected-M))))
        assert err<1e-10,(h,i,err)
        case=f"{c:g}/{ff:g}/{af:g}/{root_state}"
        if case not in index:
            index[case]={b:rows("selected",c,b,ff,af) for b in BANDS}
            placed[case]={}
            for n in ("drive","slave","yoke","mount","truck","retainer","keypin"):
                pitches=(0.,-3.44,1.,18.5) if n in ("truck","retainer","keypin") else (0.,)
                for ph in pitches:
                    ob=real(h,n,c,ph,0.,rel)
                    placed[case][f"{n}/{ph:g}"]={o:gauge(ob,
                        (A[o] if o=="host" else pose("selected",o,ff if o=="fore-leaf" else af if o=="aft-leaf" else 0.)),.75)
                        for o in NAMES}
        audit.append([i,sc["command"],case,err])
    def first(k,open_aft=False):
        # Measure the earliest bracket, not an interpolation through a
        # colliding point. Certify the preceding prefix with the actual B6
        # displacement speed; do not assume that distance is monotone.
        R=route(h); arm=np.asarray(R["B1"])-R["A1"];a=np.asarray(R["axis"])
        speed=np.linalg.norm(np.cross(arm,a/np.linalg.norm(a)))*np.deg2rad(abs(R["angle"]))+.000001
        @lru_cache(None)
        def q(c):return minimum(rows(k,c,"free",1.,float(open_aft and c>0.)))
        # Open-aft is a different operating pose, not a jump from closed when
        # certifying speed. Measure c=0 at the *same* parked pose.
        def val(c):
            return minimum(rows(k,0.,"free",1.,1.)) if open_aft and c==0. else q(c)
        near=next((c for c in fractions if val(c)[0]<.15),None)
        if near is None:return dict(first_grid=None)
        if near==0.:return dict(first_grid=0.,bracket=[0.,0.],at=val(0.),speed=speed)
        tol=1/65536; unresolved=[]
        def branch(l,r):
            gl,gr=val(l)[0],val(r)[0]
            if (gl+gr-speed*(r-l))/2 >=.15:return
            if r-l<=tol:
                unresolved.append((l,r,gr<.15))
                return
            md=(l+r)/2
            branch(l,md)
            if not unresolved or not unresolved[-1][2]:branch(md,r)
        for l,r in zip(fractions,fractions[1:]):
            branch(l,r)
            if unresolved and unresolved[-1][2]:break
        return dict(first_grid=near,grid_witness=val(near),bracket=[unresolved[0][0],unresolved[-1][1]],
                    first_under=val(unresolved[-1][1]),crank_speed_upper_mm=speed,
                    definition="Conservative FREE all-spin cover tyre / held aft or parked aft, parked fore, frame, principal only. Other installed seizures reported independently.")
    threshold={k:{p:first(k,p=="open") for p in ("closed","open")} for k in own}
    for k,q in threshold.items():print("c_fail",h,k,{p:x.get("bracket") for p,x in q.items()},flush=True)
    # Actual single states, not contact inferred from the enclosures.
    actual={}
    for c,ff,af,n,pp in [
        (1.,0.,0.,n,(-3.44,-2.44,-2.,-1.,0.,1.,2.,5.,10.,18.5,45.,95.)) for n in ROTOR
    ]+[(0.,1.,0.,"rotor2",(18.5,35.,45.,95.)),(.625,1.,1.,"rotor1",(-3.44,0.,1.)),
       (.75,1.,1.,"rotor2",(-3.44,0.,1.)),(.25,1.,1.,"rotor0",(-3.44,0.,1.))]:
        for ph,sp in itertools.product(pp,(0.,87.,177.,271.)):
            w=real(h,n,c,ph,sp)
            key=f"{n}/{c:g}/{ph:g}/{sp:g}"
            actual[key]={k:{o:gauge(w,pose(k,o,ff if o=="fore-leaf" else af if o=="aft-leaf" else 0.),1.)
                            for o in NAMES} for k in own}
    sensors=[]
    for n,b in itertools.product(ROTOR,BANDS):
        lo,hi=BANDS[b]
        for c,ph,sp in ((0.,lo,11.),(.371,lo+.447*(hi-lo),87.),(1.,hi,271.)):
            realwheel=real(h,n,c,ph,sp); guard=envelope(n,c,b)
            lost=d.vol(realwheel-guard); wrong=d.vol(realwheel-guard.translate([0.,.66,0.]))
            assert lost<EPS and wrong>1.
            sensors.append([n,b,c,ph,sp,lost,wrong])
    endpoint={}
    for delta in (-4.,0.,4.,8.,12.):
        c=1.+delta/route(h)["angle"]
        endpoint[f"{delta:g}"]={b:rows("selected",c,b,0.,0.) for b in ("neutral","low","wide","zero")}
    # R4 diagnostic, no band-based admission gate: retain full original input
    # and samples. No stop/index stock in *this* subtask implies no exclusions.
    domain={}
    for c in fractions:
        domain[f"{c:g}"]={n:{o:pair("selected",n,c,(-3.44,95.),o,float(c<1.) if o=="fore-leaf" else 0.)
                                for o in NAMES} for n in ROTOR}
    d.put(root/f"travel-{h}.json",dict(source_issue=str(B6/"issued.json"),owners=d.sha(root/"owners.json"),
          pairs_fields=["all-spin lower raw after numerical reserve mm (cap 1 if not specified)","conservative cover common mm3; only actual states prove interference"],
          single_state_fields=["actual raw minus FP mm","actual common mm3"],bands=BANDS,c_fail=threshold,
          crank_curves=curves,actual_147_commands=audit,commanded_band_pairs=index,
          actual_B6_upper_and_nonspinning_lower_single_states=placed,single_states=actual,
          R1_unadopted_endpoint_deltas_deg=endpoint,spin_coverage_controls=sensors,
          input_domain_diagnostic=domain,domain_deg=[-3.44,95.],no_physical_exclusion_credit=True,
          limits="R5 wheel-owner and specific actual B6 states, not a passed R4 installation, index, stop, LP, stand or deposit gate. Same-arc overtravel retains all compulsory interior witnesses; undertravel within 4 degrees also crosses them."))
    print("TRAVEL",h,"147 commands",len(index),"distinct B/door states; NEGATIVE CONTROL OK shifted all-spin gauges",flush=True)


def structure(root,h):
    key=d.read(root/"stations.json")["variant"]
    S,z=make(h,key); A=read_owners(root,h); old=original(h)[0]
    H,F=A["host"],A["shared-support"]; air=d.air(h)
    void=d.box([76,-1,-1],[124,26,34])-air
    j6=d.read(R5/"B/build6"/h/"geometry.json")
    marks=[];labels=[];fixtures={};surface={};plans={};changed={}
    cutstock=old["host"]^host_bays()
    b6=[]
    for i in range(2):
        land=d.tf(source_mesh(*j6["features"]["terminal-"+str(i)]),d.MIR[h])
        a,b=d.common(H,land),d.common(old["host"],land)
        assert abs(a-b)<EPS and abs(a-j6["landings"][i]["principal_embed_mm3"])<EPS
        b6.append(dict(source=j6["features"]["terminal-"+str(i)],selected_purchase_mm3=a,
                       original_purchase_mm3=b,pocket_to_land_lower_mm=d.distance(land,cutstock,10.)-FP))
    for n in NAMES:
        chk=meshcheck(A[n]); assert chk["edges_not_two"]==0 and len(chk["positive_components"])==1
        if n=="host":
            add=[];removed=d.bits(cutstock)
        else:
            add=[q for q in d.bits(A[n]-old[n]) if d.vol(q)>1e-8]
            removed=[q for q in d.bits(old[n]-A[n]) if d.vol(q)>1e-8]
        changed[n]=dict(mesh=chk,added_mm3=sum(map(d.vol,add)),removed_mm3=sum(map(d.vol,removed)),
                        added_native_exterior_lower_mm=min((d.distance(q,void,2.)-FP for q in add), default=None),
                        removed_native_exterior_lower_mm=min((d.distance(q,void,2.)-FP for q in removed), default=None))
        # A detached equally real block must not pass a connected-owner gate.
        bad=A[n]+d.box([180,45,38],[181,46,39])
        assert len(d.bits(bad))==2
    for e in ("fore","aft"):
        a=z[e];L=A[e+"-leaf"];p=panel(h,e); sk=meshcheck(p)
        assert d.vol(p-L)<EPS and diff(d.union(a["moving"].values()),L)<EPS
        actual_outline=registered(h,L); plans[e]=actual_outline
        desired=shapely.from_wkb(bytes.fromhex(d.read(D2/h/"geometry.json")["leaves"][e]["shut_face_wkb"]))
        delta=actual_outline.symmetric_difference(desired).area
        normal=nearest(faces(p,False),faces(p,True))["raw_mm"]-FP
        ref=closed_reference(h); flush=[];wr=[]
        for x,y in itertools.product(np.arange(98.122,112.3,.19),np.arange(3.256,10.05,.19)):
            if not shapely.contains_xy(actual_outline,x,y):continue
            start=[x,y,-2.];end=[x,y,30.]
            aa=L.ray_cast(start,end)[0];bb=ref.ray_cast(start,end)[0]
            dz=aa.position[2]-bb.position[2];nz=abs(bb.normal[2])
            flush.append(dz*nz);wr.append((dz+.12)*nz)
        # Physical thinned source, same outer triangles but sub-floor stock.
        pn=d.native(h,e);v=d.vv(pn).copy();t=d.sheet(h)[2]
        lower=np.array([d.underside(h,x,y) for x,y,_ in v])
        v[:,2]-=np.clip((v[:,2]-lower)/t,0.,1.)*(t-.40)
        thin=d.mesh_with(pn,v)
        nc=nearest(faces(thin,False),faces(thin,True))["raw_mm"]
        assert normal>=.60 and nc<.40 and delta<.00003
        assert max(map(abs,flush))<.00002 and min(wr)>.05
        surface[e]=dict(sheet=d.read(D2/h/"geometry.json")["leaves"][e]["sheet"],native_pan_mm3=sk["volume"],
             native_pan_missing_from_actual_mm3=d.vol(p-L),panel_min_normal_lower_mm=normal,wrong_thin_mm=nc,
             max_abs_normal_flush_mm=max(map(abs,flush)),wrong_displaced_min_flush_mm=min(wr),
             first_visible_rays=len(flush),actual_native_area_mm2=plans[e].area,registered_delta_mm2=delta)
        seats=[];hinges=[]
        for i,q in enumerate(a["seats"]):
            pad=q["pad"]^L;stop=q["stop"]^F;web=a["fixed"]["seat-web"+str(i)]^F
            pressed=pad.translate(.004*q["normal"])
            ar=d.common(pressed,stop)/.004; negative=d.common(pressed,F-stop)
            contact=dict(area_mm2=ar,closed_mm3=d.common(pad,stop),removed_seat_mm3=negative,
                         moving_root_in_panel_mm3=d.common(p,pad),backing_mm3=d.common(stop,web))
            if q["pilot"] is not None:
                fill=post(q["point"],q["point"]+.62*q["normal"],.735)^q["hole"]
                contact["filled_port_seizure_mm3"]=d.common(pad,fill+stop)
                assert contact["filled_port_seizure_mm3"]>.1
            assert ar>.5 and contact["closed_mm3"]<EPS and negative<EPS and contact["backing_mm3"]>.01 and contact["moving_root_in_panel_mm3"]>.02
            seats.append(contact)
        for i,(jar,head,pin,back) in enumerate(a["rings"]):
            jar=L^jar;head=F^head;pin=F^pin;back=F^back
            axis=a["card"]["e"];along=np.asarray(axis)*(1 if i==0 else -1)
            rad=d.distance(jar,pin,.5)
            pulls=[d.common(jar.translate(.55*along),head),d.common(jar.translate(-.55*along),back),
                   max(d.common(jar.translate(-f*d.Z),pin) for f in np.linspace(.3,1.10,9))]
            erased=d.common(jar.translate(.55*along),(head+pin)-head)
            assert min(pulls)>.015 and erased<EPS and rad>.15
            hinges.append(dict(real_radial_clearance_mm=rad,head_base_radial_pull_mm3=pulls,
                               head_removed_mm3=erased,retained_ring_mm3=d.vol(jar)))
            marks.append(head);labels.append(e+" pintle "+str(i))
        orig=a["moving"]["catch"]^L;lip=a["catch"]["lip"]^F
        rest=d.union(v for k,v in a["moving"].items() if k!="catch")
        ff=np.linspace(0,1,129)
        rot=[d.localmat(a,t) for t in ff]
        rigid=[d.common(d.tf(orig,M),lip) for M in rot]
        im=int(np.argmax(rigid));wrong=d.common(d.tf(orig,rot[im]),F-lip)
        assert rigid[im]>.003 and wrong<EPS
        springs={}
        for dx in (.11,.12,.135,.15,.17,.19,.20,.22):
            b=d.bend(a,dx);leaf=rest+b
            x=[d.common(d.tf(leaf,M),F) for M in rot]
            # Closing the very same rigid transform path in reverse visits
            # exactly these solids. Independently re-apply the keeper after
            # returning to f=0 and replacing the deflection by zero.
            seat=rest+a["moving"]["catch"]
            rec=dict(open_or_reverse_reseat_peak_mm3=max(x),at=ff[np.argmax(x)],
                     bent_bond_mm3=d.common(b,rest),bent_bodies=len(d.bits(leaf)),
                     seated_bent_mm3=x[0],returned_rigid_common_mm3=d.common(seat,F))
            assert rec["bent_bodies"]==1 and rec["bent_bond_mm3"]>.02 and max(x)<EPS
            assert rec["returned_rigid_common_mm3"]<EPS and diff(seat,L)<EPS
            springs[str(dx)]=rec
        pad=a["pad"]^F;land=pad^H
        source_land=d.common(original(h)[1][e]["pad"]^old["shared-support"],old["host"])
        assert abs(d.vol(land)-source_land)<EPS and d.vol(land)>1.4
        marks.extend([lip,land]);labels.extend([e+" lip",e+" real embedded pad"])
        fixtures[e]=dict(pintles=hinges,seats=seats,purchase_mm3=d.vol(land),run5_purchase_mm3=source_land,
                         positive_rigid_bite_mm3=max(rigid),bite_at=ff[im],keeper_removed_mm3=wrong,
                         release_129_each_direction=springs,root_stations=a.get("spring_roots"),
                         plain_datum_measured_point=a["seats"][2]["point"])
    ac=d.outline(h);space=shapely.set_precision(ac,1e-6)-shapely.union_all(list(plans.values()))
    cells=d.read(d.D4/f"surface-{h}.json")["flight"]["local_bounds"];seam=[]
    for cell in cells:
        x,y=cell["tile"];di,_=mic(space&shapely.box(x-.20,y-.20,x+1.20,y+1.20))
        seam.append((di+.000375)/cell["local_nz"])
    omitted=mic(ac-plans["aft"])[0]
    assert max(seam)<.25 and omitted>6.
    S0=z["fore"]["saw"];S1=z["aft"]["saw"]; cut=d.box([104.97,3.55,11.3],[105.03,4.84,14.4])
    supports={}
    for name,saw in (("fore neck",S0),("aft neck",S1),("both necks",S0+S1),
                     ("interzone tie",cut),("displaced saw",cut.translate([0.,-12.,0.]))):
        q=classify(F-saw,marks);ids=q["which"];fs,aa=ids[:4],ids[4:]
        if name=="interzone tie":ok=len(set(fs))==len(set(aa))==1 and fs[0]!=aa[0]
        elif name=="displaced saw":ok=len(set(ids))==1 and d.common(saw,F)<EPS
        else:
            ok=len(set(np.r_[fs[:3],aa[:3]]))==1 and (fs[3]!=fs[0])==(name in ("fore neck","both necks")) and (aa[3]!=aa[0])==(name in ("aft neck","both necks"))
            if name=="both necks":ok=ok and fs[3]!=aa[3]
        assert ok and q["min_recovered"]>.996,(h,name,q)
        supports[name]=dict(mesh_components=q["pieces_mm3"],owner_of_each_marker=ids,
                            fraction_recovered=q["min_recovered"],removed_material_mm3=d.common(F,saw))
    grid=np.linspace(0,1,33)
    door_arc={e:[d.tf(A[e+"-leaf"],d.localmat(z[e],t)) for t in grid] for e in ("fore","aft")}
    adjacency={}
    for e,mesh in door_arc.items():
        ar=[gauge(x,H,1.) for x in mesh]
        adjacency[e+"_vs_principal"]=dict(samples=ar,maximum_attained_mm3=max(q[1] for q in ar))
    inter=[(gauge(l,r,.7),i,j) for i,l in enumerate(door_arc["fore"]) for j,r in enumerate(door_arc["aft"])]
    worst=min(inter,key=lambda v:(v[0][0],-v[0][1]));adjacency["independent_leaves"]=dict(clearance=worst[0],at=[grid[worst[1]],grid[worst[2]]])
    assert worst[0][0]>=.15 and max(row[0][1] for row in inter)<EPS
    # Quantify first-visible skin in transit; closed seams alone don't prove
    # moving stock passes through the *licensed* native aperture.
    from passage import footprint
    passage={}
    for e,mesh in door_arc.items():
        r=[]
        for f,m in zip(grid,mesh):
            sk=d.tf(panel(h,e),d.localmat(z[e],f));orig=d.tf(old[e+"-leaf"],d.localmat(z[e],f))
            realoff=footprint(air,m)-ac; prioroff=footprint(air,orig)-ac; skoff=footprint(air,sk)-ac
            r.append([f,realoff.area,prioroff.area,skoff.area,(realoff-prioroff).area])
        passage[e]=dict(fields=["fraction","selected off AC mm2","original off AC mm2","sheet off AC mm2","new off AC vs original at same pose mm2"],
                        samples=r,peak=max(r,key=lambda row:row[1]),peak_extra=max(r,key=lambda row:row[4]))
    d.put(root/f"structure-{h}.json",dict(owners_sha=d.sha(root/"owners.json"),geometry=changed,
        candidate=key,faces=surface,true_surface_seam_upper_mm=max(seam),missing_leaf_control_mm=omitted,
        frame_to_actual_native_exterior_mm=d.distance(F,void,2.),host_pocket_true_mm3=d.vol(cutstock),
        pocket_to_actual_native_exterior_mm=d.distance(cutstock,void,2.),positive_B6_principal_lands=b6,
        retained_local_function=fixtures,physical_saws=supports,marker_order=labels,owner_adjacency=adjacency,
        actual_native_passage=passage,underside_likeness="Closed exterior unchanged on both faceplates. Changed hardware with <0.75 reserve is hidden from the first visible surface. Positive operating off-AC areas remain installation defects; not a new hole.",
        scope="Geometric door engagement/release/purchase, not installed lock operation, new F7 UP reaction LP, deposited .45 walls or strength. New foot square sections .49 x .50 CAD; new web diameter >=.49 CAD. No slicing."))
    print("STRUCTURE",h,"one body x4; seam",max(seam),"skin",*[v["panel_min_normal_lower_mm"] for v in surface.values()],
          "lands",*[v["selected_purchase_mm3"] for v in b6],"NEGATIVE CONTROL OK missing heads/keeper, filled ports, cut necks, thin/displaced panel",flush=True)


def attained(root,h):
    a=d.read(root/f"skin-{h}.json"); S=read_owners(root,h)
    key=d.read(root/"stations.json")["variant"]; _,z=make(h,key); H=S["host"]
    native=source()[0]; old=original(h)[0]
    samples=d.read(B6/"states.json")["poses"]; cmds=[x["command"] for x in samples]
    motion=d.read(B6/"motion.json")["full_pairs"];peak={}
    for n in ROTOR:
        rec=motion[f"B{h}:{n} / door{h}:shared-support"]; by_c={}
        for c in sorted({v[1] for v in cmds}):
            w=real(h,n,c);by_c[c]=[d.common(w,old["shared-support"]),d.common(w,S["shared-support"])]
        p0=max(by_c,key=lambda k:by_c[k][0]);p1=max(by_c,key=lambda k:by_c[k][1])
        assert abs(by_c[p0][0]-rec["peak_mm3"])<EPS
        feat={}
        w=real(h,n,p1)
        for e in ("fore","aft"):
            for k,v in z[e]["fixed"].items():
                x=d.common(w,S["shared-support"]^v)
                if x>EPS:feat[e+":"+k]=x
        peak[n]=dict(measured_baseline_peak_mm3=by_c[p0][0],matches_integrated3=rec,
                     selected_peak_mm3=by_c[p1][1],selected_crank=p1,baseline_at_same_crank_mm3=by_c[p1][0],
                     selected_feature_bites_nondisjoint=feat,selected_per_command=[by_c[c][1] for _,c,_,_ in cmds])
    # Previously reported physical bites are rerun both ways so improvement
    # cannot come from an empty/stale/parked article. The pin-deletion number
    # is diagnostic only: a bearingless article is not an allowed repair.
    W=real(h,"rotor2",1.)
    pins=d.union(z["aft"]["fixed"][f"pintle{i}"] for i in range(2))^S["shared-support"]
    residual=d.common(W,S["shared-support"]-pins)
    assert residual<EPS and d.common(pins,W)>.29
    cases={}
    for n,o,c,p,sp in (("rotor2","host",0.,45.,0.),("rotor0","fore-leaf",1.,45.,0.),
                         ("rotor2","host",1.,10.,0.),("rotor2","shared-support",0.,45.,87.),
                         ("rotor2","aft-leaf",1.,0.,0.),("rotor2","shared-support",1.,0.,0.)):
        wheel=real(h,n,c,p,sp)
        cases[f"{n}/{o}/{c:g}/{p:g}/{sp:g}"]=dict(selected=gauge(wheel,S[o],2.),as_built=gauge(wheel,old[o],2.))
    for k,target in (("rotor2/host/0/45/0",.4558367),("rotor0/fore-leaf/1/45/0",.4187010),
                     ("rotor2/host/1/10/0",.1672554)):
        assert abs(cases[k]["selected"][1]-target)<.00001
    samples_early={}
    for c in (0.,.09375,.109375,.11328125,.125,.15625,.1875,.21875,.25):
        bands={}
        for n,o in (("rotor2","aft-leaf"),("rotor0","host")):
            p=panel(h,"aft") if o=="aft-leaf" else H
            meas=[]
            for ph,sp in itertools.product((-3.44,0.,9.25,17.5,18.5),(0.,87.,177.)):
                w=real(h,n,c,ph,sp);gap,common=gauge(w,S[o],1.)
                pg,pv=gauge(w,p,1.) if o=="aft-leaf" else (gap,common)
                meas.append([ph,sp,gap,common,pg,pv])
            bands[n+"/"+o]=min(meas,key=lambda v:(v[2],-v[3]))
        samples_early[str(c)]=bands
    # Consequence for ANY individual J2 in the indexed domains. A real wheel
    # rotates a ball it already contains. Its centre's distance to the known
    # host ball centre is EXACTLY 2 rho sin(delta/2) for a pitch delta. Thus a
    # fixed host cannot get .15 away across these intervals even if the cam
    # could choose a different pitch or choose an arbitrarily narrow band.
    pitch=[];pivot=d.KAX["B"][0]+translation(h,.375)
    for w in a.values():
        if w["crank"]!=.375:continue
        assert w["guaranteed_coupon_outside_aperture_margin_mm"]>0
        P=d.xyz(w["coupon_center_FS"],d.MIR[h]);rho=np.linalg.norm((P-pivot)[[0,2]])
        r=w["guaranteed_inscribed_radius_mm"]-FP; p=w["J2"]
        width=lambda tol:np.rad2deg(2*np.arcsin((2*r+tol)/(2*rho)))
        pitch.append(dict(actual_J2=p,rho_mm=rho,r_inscribed_mm=r,
            positive_common_deg=[p-width(0.),p+width(0.)],gap_less_than_015_deg=[p-width(.15-FP),p+width(.15-FP)]))
    def merged(field):
        iv=[]
        for l,r in sorted(p[field] for p in pitch):
            if not iv or l>iv[-1][1]:iv.append([l,r])
            else:iv[-1][1]=max(iv[-1][1],r)
        return iv
    yes=merged("gap_less_than_015_deg");pos=merged("positive_common_deg")
    assert any(l< -3.44 and r>2. for l,r in yes),yes
    r1={}
    for delta in (-4.,0.,4.,8.,12.):
        c=1+delta/route(h)["angle"]
        out={}
        for b in ("neutral","low","wide"):
            pp=sorted(set([*BANDS[b],sum(BANDS[b])*.5]))
            rec=[]
            for n,p,sp in itertools.product(ROTOR,pp,(0.,87.,177.)):
                w=real(h,n,c,p,sp)
                for o in NAMES:
                    g,v=gauge(w,S[o],.7);rec.append([v,g,n,o,p,sp])
            out[b]=max(rec,key=lambda k:(k[0],-k[1]))
        r1[str(delta)]=out
    # The conservative FULL audit is also re-applied at every *actual* door
    # pose rather than only to an aft-closed table. No range filtering, fake
    # physical stop or credit for states blocked by the skin.
    alldomain={}; audit=[]; cap=d.box([87,-4,-7],[123,16,24]); P=H^cap
    @lru_cache(maxsize=256)
    def full(n,c,o,f):
        guard=cover(h,n,(-3.44,95.)).translate(translation(h,c))
        lo,hi=d.bounds(guard);assert np.all(lo>[88.5,-2.5,-5.5]) and np.all(hi<[121.5,14.5,22.5])
        ob=P if o=="host" else d.tf(S[o],d.localmat(z[o.split("-")[0]],f)) if o.endswith("-leaf") else S[o]
        return gauge(guard,ob,1.)
    for i,(_,c,f,_) in enumerate(cmds):
        ff=1. if c==0 else f; ck=f"{c:g}/{ff:g}/{f:g}";audit.append([i,ck])
        if ck in alldomain:continue
        alldomain[ck]={n:{o:full(n,c,o,ff if o=="fore-leaf" else f if o=="aft-leaf" else 0.)
                           for o in NAMES} for n in ROTOR}
    d.put(root/f"attained-{h}.json",dict(owners_sha=d.sha(root/"owners.json"),native_witness_source=d.sha(root/f"skin-{h}.json"),
        actual_integrated3_transit_peaks=peak,retained_named_original_stations=cases,
        rear_flight_0_remaining_in_true_two_pintles_mm3=d.common(W,pins),
        aft_pintles_physically_removed_test_residual_frame_mm3=residual,
        free_early_actual_fields=["J2","spin","whole running raw minus FP","whole common","sheet/host raw minus FP","sheet/host common"],
        free_early_single_states=samples_early,crank_0375_rotor0_spin0_skin=pitch,
        guaranteed_positive_common_pitch_deg=pos,guaranteed_gap_below_015_pitch_deg=yes,
        R1_actual_endpoint_delta_deg=r1,R1_fields=["attained common mm3","gap minus FP","rotor","owner","J2","spin"],
        full_input_domain_deg=[-3.44,95.],all_spin_deg=[0.,360.],actual_147_commands=audit,
        full_input_at_each_issued_door_pose=alldomain,no_stop_or_index_credit=True,
        scope="R1 diagnostic only. Both shortened/extended terminal arcs tested retain the original c=.375 physical configuration. Changing its crank label does not remove it."))
    print("ATTAINED",h,"actual frame peaks",[round(r["selected_peak_mm3"],6) for r in peak.values()],
          "guaranteed native <.15 at c=.375",yes,"NEGATIVE CONTROL OK",flush=True)


def extra_trials(root):
    """Keep the original complete variant receipts immutable; extend by index."""
    assets=d.read(root/"host-assets.json")
    old=d.read(root/"variants.json")["maps"]
    extra={}
    for key in variants():
        if key in old or key==SELECTED:continue
        ref=store_article(root,key,assets);extra[key]=ref
    d.put(root/"additional-variants.json",extra)


def activate(root):
    """Commit only the versioned *data interface*, never repository or run5.
    Preserve the old owner map bytes (and its diagnostics) before updating any
    alias. Check all new companion receipts first. The owner pointer goes last.
    """
    second=root/"isolated"; archive=root/"first"
    prior=d.read(root/"stations.json")["variant"]; newer=d.read(second/"stations.json")["variant"]
    assert (prior,newer)==(FIRST,SELECTED)
    oldsha=d.sha(root/"owners.json");newsha=d.sha(second/"owners.json")
    assert d.read(root/"first-purchase-failure.json")["original_owner_map_sha"]==oldsha
    checked={}
    for h in "RL":
        fol=d.read(second/f"structure-{h}.json");tr=d.read(second/f"travel-{h}.json")
        hit=d.read(second/f"attained-{h}.json")
        assert fol["owners_sha"]==tr["owners"]==hit["owners_sha"]==newsha and tr["actual_147_commands"][-1][0]==146
        checked[h]={n:d.sha(p)==ha for n,(p,ha) in d.read(second/"owners.json")[h].items()}
        assert all(checked[h].values())
    def copy_exclusive(p,q):
        q.parent.mkdir(exist_ok=True,parents=True)
        with q.open("xb") as f:f.write(p.read_bytes())
        assert d.sha(p)==d.sha(q)
    def replace(src,dest):
        temp=dest.parent/(".new-"+dest.name)
        copy_exclusive(src,temp);temp.replace(dest)
    old=d.read(root/"variants.json")["maps"];old[FIRST]=[str(archive/"owners.json"),oldsha]
    latest=old|d.read(root/"additional-variants.json")|{SELECTED:[str(second/"owners.json"),newsha]}
    assert set(latest)==set(variants())
    keys=["owners.json","stations.json","poses.json","variants.json",
          *[f"{t}-{h}.json" for h in "RL" for t in ("skin","travel","structure","attained")]]
    for n in keys:
        if (root/n).exists():copy_exclusive(root/n,archive/n)
    d.put(second/"variant-index.json",dict(selected=SELECTED,maps=latest,
            scope="Each map is purely R/L -> owner -> [absolute canonical NPZ path, SHA256]. Other variants are diagnostics, including a rejected real saw bypass."))
    for n in keys[1:]:
        replace(second/("variant-index.json" if n=="variants.json" else n),root/n)
    replace(second/"owners.json",root/"owners.json")
    d.put(root/"active.json",dict(selected=SELECTED,directory=str(second),owners=d.sha(root/"owners.json"),
          first_variant=FIRST,first_owners=[str(archive/"owners.json"),oldsha],verified=checked,
          variant_count=len(latest),units="millimetres, positive |WS| in each hand; apply MIR[h] exactly once; baseline hinge and B6 route unchanged"))
    print("R5 AUTHORITATIVE",root/"owners.json",newsha,len(latest),"physical variant maps",flush=True)


def inner_ball(A,B):
    """Finite translation bound for hidden FLIGHT hardware on an attained
    pair. Place on a measured line inside a positive component; get the radius
    to its actual polygonal boundary and check the whole ball against BOTH
    source solids, not just against a bounding box or a Boolean centroid.
    """
    import trimesh
    candidates=[]
    for pc in d.bits(A^B):
        lo,hi=d.bounds(pc);tri=triangles(pc)
        for x,y in itertools.product(np.linspace(lo[0],hi[0],9)[1:-1],np.linspace(lo[1],hi[1],9)[1:-1]):
            hits=pc.ray_cast([x,y,lo[2]-.1],[x,y,hi[2]+.1])
            for l,r in zip(hits[::2],hits[1::2]):
                P=(np.asarray(l.position)+np.asarray(r.position))*.5
                Q=trimesh.triangles.closest_point(tri,np.repeat(P[None,:],len(tri),axis=0))
                rad=float(np.linalg.norm(Q-P,axis=1).min())-FP
                if rad>.003:candidates.append((rad,P))
    for rad,P in sorted(candidates,key=lambda row:-row[0])[:16]:
        ball=d.md.Manifold.sphere(rad,32).translate(P)
        lost=[d.vol(ball-s) for s in (A,B)]
        if max(lost)>1e-12:continue
        T=triangles(ball)-P;N=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0])
        rin=float(np.min(abs(np.einsum("ij,ij->i",T[:,0],N))/np.linalg.norm(N,axis=1)))
        return dict(B6_local_point=P,actual_intersection_mm3=d.common(A,B),
                    measured_ball_circumradius_mm=rad,inscribed_radius_mm=rin,
                    coupon_escaped_volumes=lost,guaranteed_translation_deficit_for_015_mm=2*rin+.15)
    raise ValueError("No positive hidden-stock ball")


def boundary(root,h):
    A=read_owners(root,h);H=A["host"];old=original(h)[0]
    c=.375;fixed={};w=real(h,"rotor2",1.)
    for o in ("aft-leaf","shared-support"):fixed[o]=inner_ball(w,A[o])
    later={}
    for p in (3.,4.,5.):
        wh=real(h,"rotor0",c,p); rec=dict(crank=c,J2=p,spin=0.,whole_opened_principal_mm3=d.common(wh,H))
        try:rec["strict_off_AC_native_coupon"]=native_witness(h,A,c,p)
        except ValueError:rec["strict_off_AC_native_coupon"]=None
        later[str(p)]=rec
    low=d.read(root/f"skin-{h}.json"); witnesses=[v for v in low.values() if v["crank"]==c]
    witnesses += [r["strict_off_AC_native_coupon"] for r in later.values() if r["strict_off_AC_native_coupon"]]
    R=d.KAX["B"][0]+translation(h,c);iv=[]
    for v in witnesses:
        P=d.xyz(v["coupon_center_FS"],d.MIR[h]);rho=np.linalg.norm((P-R)[[0,2]])
        r=v["guaranteed_inscribed_radius_mm"]-FP; width=np.rad2deg(2*np.arcsin((2*r+.15-FP)/(2*rho)))
        iv.append([v["J2"]-width,v["J2"]+width])
    merged=[]
    for l,r in sorted(iv):
        if not merged or l>merged[-1][1]:merged.append([l,r])
        else:merged[-1][1]=max(merged[-1][1],r)
    assert any(l< -3.44 and r>3. for l,r in merged)
    yoke=real(h,"yoke",0.)
    installed={o:dict(selected_mm3=d.common(yoke,A[o]),old_mm3=d.common(yoke,old[o]))
               for o in ("shared-support","host")}
    assert installed["shared-support"]["selected_mm3"]>1.
    d.put(root/f"boundary-{h}.json",dict(owners_sha=d.sha(root/"owners.json"),flight_J2_zero_spin_zero=fixed,
        high_J2_single_states=later,guaranteed_crank_0375_rotor0_spin_zero_native_gap_less_than_015_deg=merged,
        all_2deg_holds_within_minus344_plus5_ruled_out=True,
        reason="Every 2-degree interval inside [-3.44,+5] starts at or below +3. Even the narrow one-sided [-3.44,-2.44] is fully covered. A missing high-angle coupon is NOT proof that such stock can be relieved.",
        nonpitching_DOWN_yoke=installed,whole_installed_first_obstruction_crank=0.,
        scope="Wheel-domain c_fail is separate: yoke pose does not depend on J2. No installed system sign-off. FLIGHT translation deficits are lower bounds if the existing retained fittings and gear stay rigid, not fitted redesign dimensions."))
    print("BOUNDARY",h,merged,"flight deficits",[x["guaranteed_translation_deficit_for_015_mm"] for x in fixed.values()],"installed first obstruction 0",flush=True)


def verify(root):
    index=d.read(root/"variants.json");sel=d.read(root/"owners.json"); count=0;bad=[]
    assert set(sel)=={"R","L"} and set(index["maps"])==set(variants())
    digest=d.sha(root/"owners.json");receipts={}
    for k,(p,sh) in index["maps"].items():
        assert d.sha(p)==sh
        for h,tab in d.read(p).items():
            assert set(tab)==set(NAMES)
            for n,(file,sha) in tab.items():
                assert Path(file).is_absolute() and Path(file).suffix==".npz" and d.sha(file)==sha
                count+=1
        if k==index["selected"]:assert sh==digest
        rec=d.read(Path(p).parent/"stations.json")
        for h,tab in rec.get("NPZ_reload_gate",{}).items():
            for n,r in tab.items():
                if not r["passes_mandatory_1e_6"]:bad.append([k,h,n,r["error"]]);assert k!=index["selected"]
    for h in "RL":
        for k in ("travel","attained","structure","boundary","skin"):
            p=root/f"{k}-{h}.json";r=d.read(p);receipts[p.name]=d.sha(p)
            if k!="skin":assert r.get("owners_sha",r.get("owners"))==digest
        assert all(len(d.bits(x))==1 for x in read_owners(root,h).values())
    for p,sha in LOCK.items():assert d.sha(p)==sha
    print("VERIFIED",len(index["maps"]),"maps",count,"owner refs; 8 selected connected; rejected exchange errors",bad,flush=True)
    return dict(owners_sha=digest,variants_checked=len(index["maps"]),asset_refs_checked=count,
                baseline_unchanged={str(k):v for k,v in LOCK.items()},receipts=receipts,
                rejected_exchange_failures=bad,generator=[str(Path(__file__).resolve()),d.sha(__file__)])


if __name__ == "__main__":
    ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    modes=ap.add_subparsers(dest="action",required=True)
    for action in ("scout","tracks","feet","issue","trials","extra-trials","skin","travel","structure","attained","boundary","activate","verify"):
        sub=modes.add_parser(action)
        if action not in ("scout","tracks","feet"):sub.add_argument("directory",type=Path)
        if action in ("scout","tracks","feet","skin","travel","structure","attained","boundary"): sub.add_argument("h",choices=["R","L"])
    args=ap.parse_args();action=args.action
    root=getattr(args,"directory",Path(".")).resolve()
    if root==R5 or R5 in root.parents:raise ValueError("the baseline is immutable")
    if action=="scout":
        scout(args.h)
    elif action=="tracks":
        h=args.h
        for lift in (0.,3.12,3.8,4.35,4.70):
            g=tracks(h,lift)
            print(h,lift,trial_metrics(h,g),flush=True)
    elif action=="feet":
        h=args.h
        for yi,yo in ((5.2,7.97),(5.4,7.85),(5.2,8.07),(5.0,7.85),(5.4,8.03)):
            g=split_feet(h,yi,yo)
            print(h,yi,yo,trial_metrics(h,g),flush=True)
    elif action in ("issue","trials","extra-trials","activate"):
        {"issue":issue,"trials":trials,"extra-trials":extra_trials,"activate":activate}[action](root)
    elif action=="verify":
        verify(root)
    else:
        {"skin":skin,"travel":travel,"structure":structure,"attained":attained,"boundary":boundary}[action](root,args.h)
