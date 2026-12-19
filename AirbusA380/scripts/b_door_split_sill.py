"""Repartition the closed B skin between a fixed sill and an operating leaf.
Try a journal-coaxial seam without growing the licensed opening. CAD only.
"""
import sys,math
from pathlib import Path
import numpy as np
from b_door_cam import Bench,ROOT,HOST,read,sha,put,source_mesh,tf,bounds,vol,common,d,archive,block,move,prism,outline,ray,base,cylinder
from wb7_motion_gate import rot


def build(b,name,dest,external=0.):
    h=b.h;p=read(HOST)["hand"][h]
    H=source_mesh(*p["modified_host"]);fork=source_mesh(*p["source_fork"])
    refs=read(Path(b.j["closure"][0]).parent/"gauges.json")["two"][h]
    skin=source_mesh(*refs[name+"-sheet"])
    lo,hi=bounds(skin);L,R=lo[0],hi[0];xc=(L+R)/2+external*(R-L)
    Hlocal=H.trim_by_plane([1,0,0],L-2).trim_by_plane([-1,0,0],-R-2)
    closed=base(h)[0]["closed"]
    stages=[d.union([fork.translate(move(h,c,"two")),
        *[b.real(c,b.centre(c),0,n) for n in ("truck","rotor0","rotor1","rotor2")]]) for c in np.linspace(0,1,13)]
    rows=[];best=None
    for y in ((9.9,10.2,10.5,10.8,11.1) if external else (8.85,9.25,9.65)):
        for lift in (.65,.88,1.05):
            z=ray(closed,xc,y).position[2]+lift
            for rad in (1.14,1.42):
                inner=cylinder(L-1,R+1,y,z,rad);outside=cylinder(L-1,R+1,y,z,rad+.16)
                parts=sorted(d.bits(skin-outside),key=vol,reverse=True)
                if not parts:continue
                leaf=parts[0]
                cap=(skin^inner)+d.union(parts[1:]) if len(parts)>1 else skin^inner
                if vol(cap)<.01:continue
                # Centre clevis and two interleaved bearings. Free the
                # central neck's angular path in the stationary sill only;
                # do not notch the exterior host to hide a clash.
                pin=cylinder(xc-1.42,xc+1.42,y,z,.42)
                inside=leaf.ray_cast([xc,y-rad-.35,-2],[xc,y-rad-.35,20])
                if not inside:continue
                q=inside[0].position
                neck=d.md.Manifold.batch_hull([block([xc,y,z],[.68,.64,.65]),
                    block([xc,q[1],q[2]+.32],[.68,.74,.34])])
                moving=leaf+neck+pin
                if len(d.bits(moving))!=1:continue
                rings=[];feet=[]
                for off in (-.99,.99):
                    xx=xc+off
                    bore=cylinder(xx-.43,xx+.43,y,z,.585)
                    ring=cylinder(xx-.355,xx+.355,y,z,1.09)-bore
                    foot=d.md.Manifold.batch_hull([block([xx,y+.64,z+.48],[.66,.61,.57]),
                            block([xx,y+1.75,z+.65],[.66,.65,.59])])-bore
                    rings.append(ring);feet.append(foot)
                angles=np.linspace(0,95,21);axis=[xc,y,z]
                Ts=[rot(axis,[1,0,0],a) for a in angles]
                neck_env=d.union([d.md.Manifold.batch_hull([tf(neck,a),tf(neck,c)]) for a,c in zip(Ts,Ts[1:])])
                # Keep actual laminate at both annular bush stations. The
                # bore spans the continuous pin, never fills its middle.
                mask=neck_env.minkowski_sum(block([0,0,0],[.32]*3))+cylinder(xc-1.60,xc+1.60,y,z,.59)
                sill=(cap-mask)+d.union(rings+feet)
                # Seat the fixed strip on native stock: if the ring or skin
                # is an island it is reported rather than silently deleted.
                ground=Hlocal+sill
                rebuilt=(leaf+(cap-mask))^skin
                missing=vol(skin-rebuilt)
                fmove=[tf(moving,t) for t in Ts]
                parked=fmove[-1]
                vals=dict(own=max(common(m,sill) for m in fmove),
                    host=max(common(m,Hlocal) for m in fmove),gear=max(common(m,stages[-1]) for m in fmove),
                    parked=max(common(parked,m) for m in stages),fixed_gear=max(common(sill,m) for m in stages),
                    table=min(bounds(m)[0,2] for m in fmove),patch_lost_mm3=missing,cap_mm3=vol(cap),
                    foot_purchase_mm3=[common(f,Hlocal) for f in feet],
                    fixed_components=len(d.bits(ground)),moving_components=len(d.bits(moving)))
                rank=max(vals[k] for k in ("own","host","gear","parked","fixed_gear"))+max(0.,.40-vals["table"])
                rows.append(dict(y=y,z=z,r=rad,rank=rank,**vals))
                if best is None or rank<best[0]:best=(rank,moving,sill,leaf,cap,vals,axis)
    if best is None:
        put(dest/(h+name+".json"),dict(rejected="no connected moving leaf at these stations"))
        print("B SPLIT SILL",h,name,"no connected leaf",flush=True);return
    rank,m,s,leaf,cap,v,axis=best
    files={n:archive(dest/(h+name+"-"+n+".npz"),o) for n,o in (("leaf",m),("sill",s),("patch",cap))}
    old=read(b.j["WB6"][0])["doors"]["door"+h+":"+name+"-leaf"]["motion"]
    target=(d.air(h)-d.air(h).translate([0,0,.60]))^H
    target=target.trim_by_plane([-1,0,0],-98.088822) if name=="fore" else target.trim_by_plane([1,0,0],112.305789)
    restore=common(tf(skin,rot(old["axis"],old["direction"],old["opening_deg"]*(1 if name=="fore" else 27/32))),target)
    assert restore>.20
    put(dest/(h+name+".json"),dict(inputs=[p["modified_host"],refs[name+"-sheet"]],assets=files,rows=rows,
        selected=v,axis=axis,negative_old_axis=restore,scope="one leaf; fixed caps remain real parked obstacles. No common host or cut credit."))
    print("B SPLIT SILL",h,name,v,"NEGATIVE CONTROL OK old axis",restore,flush=True)


if __name__=="__main__":
    dest=Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=False)
    for h in "RL":
        b=Bench(ROOT/"run7/two",h)
        for name in ("fore","aft"):
            if len(sys.argv)>2:
                for off in (-.18,.18):
                    folder=dest/str(off);folder.mkdir(exist_ok=True)
                    build(b,name,folder,off)
            else:build(b,name,dest)
