"""Section trial: re-hinge the actual WB7 sheets; never cut the exterior.

python -B b_door_sidehinge.py FRESH_OUTPUT. Coordinates are in the parent's
positive-ordinate local frame (each hand uses its own native surface).
"""
import sys
from pathlib import Path
import numpy as np
from wb7_motion_gate import Bench, ROOT, bounds, read, put, rot, tf, vol, common, source_mesh, sha
from wb7_closure import base, ray, d
from wb7_carriage import block


def cylinder(x0,x1,y,z,r):
    return d.md.Manifold.cylinder(x1-x0,r,r,64).rotate((0,90,0)).translate((x0,y,z))


def trial(b,n,g,old):
    sheet=source_mesh(*g[n+"-sheet"])
    lo,hi=bounds(sheet)
    H=b.o["host"]
    # Clip only for the local queries, including the complete swept region
    # in y and z. An x-axis hinge does not move any vertex in x.
    host=H.trim_by_plane([1,0,0],lo[0]-2).trim_by_plane([-1,0,0],-hi[0]-2)
    ref=base(b.h)[0]["closed"]
    xx=(lo[0]+hi[0])/2
    results=[]
    for y in (8.65,8.95,9.25,9.55,9.85,3.55,3.85):
        direction=1 if y>6 else -1
        z0=ray(ref,xx,y).position[2]
        for lift in (.65,1.05,1.45):
            z=z0+lift
            pivot=[xx,y,z]
            hot=0.; floor=100.; peak=0
            for u in np.linspace(0,1,13):
                T=rot(pivot,[1,0,0],float(u*95*direction))
                m=tf(sheet,T);v=common(m,host)
                if v>hot:hot,peak=v,u
                floor=min(floor,bounds(m)[0,2])
            results.append([hot,max(0.,.40-floor),float(y),float(z),direction,float(peak),floor])
    # Prefer a table-safe path, not one with a wheel-shaped hole or a
    # surface crossing. A positive worst case means this variant fails.
    choice=min(results,key=lambda a:(a[1]>0,a[0],a[1]))
    _,_,y,z,sign,_,_=choice
    # Real coaxial journals: two grounded rings surrounding an integral
    # full shaft on the leaf. The two outside seats tie back to native stock.
    # Do NOT remove sheet material from the aircraft to make any of this fit.
    a,c=(xx-1.10,xx+1.10) if n=="fore" else (xx-.94,xx+.94)
    pin=cylinder(a-.46,c+.46,y,z,.42)
    arm=block([xx,y,(z+ray(ref,xx,y).position[2])/2],
              [.78,.62,z-ray(ref,xx,y).position[2]+.16])
    moving=sheet+pin+arm
    bearings=[]
    for x in (a,c):
        bore=cylinder(x-.4,x+.4,y,z,.62)
        ring=cylinder(x-.33,x+.33,y,z,1.22)-bore
        outward=1 if sign==1 else -1
        end=y+outward*2.35
        foot=block([x,(end+y)/2,z+.90],[.66,abs(end-y),.60])
        bearings.append((ring+foot)-bore)
    fixed=bearings[0]+bearings[1]
    tests=[]
    for u in np.linspace(0,1,65):
        T=rot([xx,y,z],[1,0,0],float(u*95*sign))
        m=tf(moving,T)
        tests.append([float(u),common(tf(sheet,T),host),common(m,host),common(m,fixed),
                      common(m,b.o["truck"]),common(m,b.o["yoke"]),bounds(m)[0,2]])
    asset={}
    for name,m in [("leaf",moving),("brackets",fixed)]:
        p=out/(b.h+"-"+n+"-"+name+".npz")
        mesh=m.to_mesh64();np.savez_compressed(p,v=mesh.vert_properties[:,:3],f=mesh.tri_verts)
        reopened=source_mesh(str(p),sha(p))
        assert vol(m-reopened)+vol(reopened-m)<1e-6
        asset[name]=[str(p),sha(p)]
    # Positive attribution on archived transverse axes and displaced controls.
    axis=old["doors"]["door"+b.h+":"+n+"-leaf"]["motion"]
    t=1. if n=="fore" else 27/32
    native=d.air(b.h);native=(native-native.translate([0.,0.,.60]))^H
    target=native.trim_by_plane([-1,0,0],-98.088822) if n=="fore" else native.trim_by_plane([1,0,0],112.305789)
    prior=tf(sheet,rot(axis["axis"],axis["direction"],axis["opening_deg"]*t))
    control=common(prior,target)
    assert control>.20 and common(prior.translate([0,0,-40]),target)<1e-8
    print(b.h,n,"transverse control",control,"side sheet max",max(q[1] for q in tests),
          "full leaf/host",max(q[2] for q in tests),"leaf/brackets",max(q[3] for q in tests),
          "minimum table",min(q[-1] for q in tests),flush=True)
    return dict(candidates=results,selected=choice,pivot=[xx,y,z],assets=asset,
                leaf_components=len(d.bits(moving)),bracket_host_purchase=[common(m,H) for m in bearings],
                old_axis_negative_control_mm3=control,fields="stroke sheet/host leaf/host leaf/brackets leaf/down-truck leaf/down-yoke min_z",rows=tests)


if __name__=="__main__":
    out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=False)
    for h in "RL":
        b=Bench(ROOT/"run7/two",h)
        gauges=read(Path(b.j["closure"][0]).parent/"gauges.json")["two"][h]
        for n in ("fore","aft"):
            result=trial(b,n,gauges,read(b.j["WB6"][0]))
            put(out/(h+"-"+n+".json"),dict(source=b.stamp(),**result))
