"""Reopen the fork/stop-only WB8 hosts. Form two physical slots for each panel
from a drop / outward draw / side turn. No change to the aperture or stations.
Usage: coupon Python -B b_door_cam.py FRESH_OUTPUT
"""
import sys,math
from pathlib import Path
import numpy as np
from wb7_motion_gate import Bench,ROOT,read,put,tf,rot,tr,bounds,vol,common,source_mesh,sha
from wb7_carriage import block,move,archive
from wb7_closure import base,ray,d,prism,outline,protected
from b_door_sidehinge import cylinder

HOST=Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-WB7-B-internal.jIoGY6/run8/stop-only2/receipt.json")
EX=.15


def T(axis,drop,draw,opening,u):
    p=min(1.,u*4);q=np.clip((u-.25)*4,0.,1.);s=np.clip((u-.5)*2,0.,1.)
    return tr([0,draw*q,-drop*p])@rot(axis,[1,0,0],opening*s)


def evaluate(b,n,dest):
    receipt=read(HOST)["hand"][b.h];host=source_mesh(*receipt["modified_host"])
    fork=source_mesh(*receipt["source_fork"])
    g=read(Path(b.j["closure"][0]).parent/"gauges.json")["two"][b.h]
    original=source_mesh(*g[n+"-sheet"])
    sheet=original^prism(outline(b.h,"two").buffer(-.188,quad_segs=12))
    lo,hi=bounds(sheet);L=float(lo[0]);R=float(hi[0]);side=-1 if n=="fore" else 1
    xs=(L+1.50 if side==-1 else R-1.50)
    H=host.trim_by_plane([1,0,0],L-2).trim_by_plane([-1,0,0],-R-2)
    ref=base(b.h)[0]["closed"];native=d.air(b.h)
    def gear(c,q):
        return d.union([fork.translate(move(b.h,c,"two")),b.real(c,q,0,"truck"),
                        *[b.real(c,q,0,r) for r in ("rotor0","rotor1","rotor2")]])
    flight=gear(1.,0.);down=gear(0.,0.)
    def score(a):
        axis=[xs,a[0],a[1]];dp,dr,ang=a[2:]
        # Rank the fully parked and installed states FIRST. Admission is not
        # inferred from these angle samples or the design centreline.
        parked=tf(sheet,T(axis,dp,dr,ang,1)); z=bounds(parked)[0,2]
        dpn=common(parked,down);dhn=common(parked,H)
        occupied=common(sheet,flight)
        if dpn+dhn>1e-6 or z<.4:
            return (1,dpn+dhn+max(0.,.4-z),0.,0.,occupied)
        sweep=[tf(sheet,T(axis,dp,dr,ang,float(u))) for u in np.linspace(0,1,17)]
        v=max(common(m,H)+common(m,flight) for m in sweep)
        clearance=min(min(m.min_gap(H,.24),m.min_gap(flight,.24)) for m in sweep)
        table=min(bounds(m)[0,2] for m in sweep)
        return (0,v+max(0.,.4-table),-clearance,-parked.min_gap(down,.4),occupied)
    cand=[]
    for y in (8.35,8.85,9.35):
        for lift in (.65,1.05):
            z=ray(ref,xs,y).position[2]+lift
            for dp in (.65,1.05,1.45):
                for dr in (.5,1.35,2.2):
                    for ang in (90.,110.,135.):
                        a=[y,z,dp,dr,ang];cand.append([list(score(a)),a])
    best,a=min(cand);y,z,dp,dr,ang=a;ax=[xs,y,z]
    # Virtual pivot: both physical pins on the INSIDE surface and offset
    # from that pivot. The complete follower paths, not software pitch
    # limits, are machined into a stationary plate.
    sc=xs+.91*side
    pts=[(y-.50,z+1.35),(y-1.65,z+1.92)]
    bits=[sheet]
    for yy,zz in pts:
        p0,p1=sorted([xs-.42*side,sc+.77*side])
        pin=cylinder(p0,p1,yy,zz,.42)
        cap=cylinder(sc+.54*side-.20,sc+.54*side+.20,yy,zz,.81)
        pts0=sorted((abs(px-xs)+abs(py-yy),px,py) for px in np.linspace(L+.2,R-.2,15)
                    for py in np.linspace(lo[1]+.2,hi[1]-.2,14) if sheet.ray_cast([px,py,-2],[px,py,15]))
        _,px,py=pts0[0];pz=sheet.ray_cast([px,py,-2],[px,py,15])[0].position[2]+.32
        brace=d.md.Manifold.batch_hull([block([xs,yy,zz],[.62]*3),block([px,py,pz],[.68,.64,.34])])
        bits.extend([pin,cap,brace])
    m=d.union(bits)
    us=np.linspace(0,1,65); mats=[T(ax,dp,dr,ang,float(u)) for u in us]
    die=[];bands=[]
    for yy,zz in pts:
        path=[(t@np.array([sc,yy,zz,1.]))[1:3] for t in mats]
        def sweep(r):
            disks=[cylinder(sc-.31,sc+.31,*p,r) for p in path]
            return d.union([d.md.Manifold.batch_hull([v,w]) for v,w in zip(disks,disks[1:])])
        bands.append(sweep(1.24));die.append(sweep(.62))
    bg=d.md.Manifold.batch_hull(bands)-d.union(die)
    # Do not keep a permanent guide outside the native airframe. This
    # clipping can open a slot: explicitly test retained bearing walls below.
    ground=bg^native
    protected_roof=protected(b.h)[1]
    # Machine only ordinary host stock wholly over the licensed aperture;
    # keep all upper and folded external surfaces with their protective band.
    mask=prism(outline(b.h,"two").buffer(-.0001),-2,18)-protected_roof
    # Each primitive is convex before transforms. Build the offset once per
    # primitive, not a Minkowski sum of a many-thousand-face nonconvex union.
    # Split exactly at both changes of motion; bound the rotational chord
    # sag from the design radius and the actual angular increment.
    radius=max(np.linalg.norm(d.vv(v)[:,1:3]-np.array(ax)[1:3],axis=1).max() for v in bits[1:])
    pad=.151+radius*(1-math.cos(math.radians(ang/32)))
    padded=[v.hull().minkowski_sum(block([0,0,0],[2*pad]*3)) for v in bits[1:]]
    local=d.union([d.md.Manifold.batch_hull([tf(v,l),tf(v,r)])
                   for v in padded for l,r in zip(mats[::2],mats[2::2])])
    H2=host-(local^mask)
    tests=[];runway=[]
    for u,t in zip(us,mats):
        leaf=tf(m,t);S=tf(sheet,t)
        tests.append([float(u),common(S,H2),S.min_gap(H2,.25),common(leaf,H2),common(leaf,ground),
                      common(leaf,flight),common(leaf,down),bounds(leaf)[0,2]])
        for yy,zz in pts:
            p=(t@np.array([sc,yy,zz,1.]))[1:3]
            # Does the pin still have *any* radial wall at this station?
            runway.append(common(cylinder(sc-.30,sc+.30,*p,1.23),ground))
    parked=tf(m,mats[-1]);transit=[]
    for c in np.linspace(0,1,33):
        q=b.centre(c)
        transit.append([float(c),q,common(parked,gear(c,q)),common(ground,gear(c,q))])
    before=[common(tf(m,t),host) for t in mats]
    old=read(b.j["WB6"][0])["doors"]["door"+b.h+":"+n+"-leaf"]["motion"]
    target=(native-native.translate([0.,0.,.60]))^host
    target=target.trim_by_plane([-1,0,0],-98.088822) if n=="fore" else target.trim_by_plane([1,0,0],112.305789)
    nc=common(tf(original,rot(old["axis"],old["direction"],old["opening_deg"]*(1 if n=="fore" else 27/32))),target)
    assert nc>.20 and len(d.bits(m))==1
    assets={k:archive(dest/(b.h+"-"+n+"-"+k+".npz"),v) for k,v in [("leaf",m),("fixed",ground),("host",H2)]}
    out=dict(source=b.stamp(),parent_host=[str(HOST),sha(HOST)],pinned_inputs=receipt["modified_host"],assets=assets,
             trials=cand,choice=[best,a],skin_positive_control_mm3=nc,axis=ax,drop=dp,draw=dr,angle=ang,
             components=[len(d.bits(m)),len(d.bits(ground))],removed_host_mm3=vol(host-H2),ground_purchase_mm3=common(ground,H2),
             outside_authorized_mask_mm3=vol((host-H2)-mask),original_host_max_mm3=max(before),min_pin_wall_stock_mm3=min(runway),
             rows_fields="u sheet/host X gap leaf/host X leaf/guide X leaf/flight-gear X leaf/down-gear X min_z",
             rows=tests,parked_transit_fields="crank design_pitch leaf/gear X guide/gear X; no admission credit",parked_transit=transit,
             scope="One local host per leaf; DO NOT substitute these separate machined hosts for one another; no full assembly release.")
    put(dest/(b.h+"-"+n+".json"),out)
    print("CAM",b.h,n,"zero-angle source NC",nc,"sheet-host min",min(r[2] for r in tests),"leaf-host X",max(r[3] for r in tests),
          "guide X",max(r[4] for r in tests),"flight X",max(r[5] for r in tests),"parked gear X",max(r[2] for r in transit),flush=True)


if __name__=="__main__":
    dest=Path(sys.argv[1]).resolve();dest.mkdir(parents=True,exist_ok=False)
    for h in "RL":
        b=Bench(ROOT/"run7/two",h)
        for n in ("fore","aft"):evaluate(b,n,dest)
