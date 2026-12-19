"""Change only the outside base rings of the actual four-pad Stand A.

python -B stand_a_lip.py BEARING_RUN2 FRESH
Produces the CAD handoff at FRESH/installation/{stand.json,stl/Stand.stl}.
No reslice; the CAD layer test is not a substitute for deposited support.
"""
import hashlib
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon

from stand_base import CX,RINGS
from stand_lift import load
from n27_bay_review import checked,digest,put,read


SOURCE_MESH="0ed0d9c3c672c04aed6e55c999a0378068910f4a4aba06a184d5710532424e37"
SOURCE_META="ee428f06629328b74d7bcb426e07c436acd2afc498c4951e96eeafbc7e007a37"
OLD=((0.,45.8,40.5),(.64,46.6,41.3),(1.36,46.4,41.1),(2.,44.7,39.4))
TRI=np.dtype([("n","<f4",(3,)),("v","<f4",(3,3)),("attr","<u2")])


def decode(data):
    n=int.from_bytes(data[80:84],"little")
    if len(data)!=84+50*n or not n:raise ValueError("not a binary STL")
    return np.frombuffer(data[84:],dtype=TRI)


def rings(verts):
    r={}
    for z,a,b in OLD:
        p=verts[(abs(verts[:,2]-z)<2e-6)&(np.hypot(verts[:,0]-CX,verts[:,1])>32)]
        p=np.unique(p,axis=0)
        if len(p)!=96:raise ValueError(("not the original external stand rings",z,len(p)))
        r[z]=p
    return r


def reprofile(data,target):
    src=decode(data);new=src.copy();v=new["v"]
    for (z,a,b),(h,A,B) in zip(OLD,target):
        if h!=z:raise ValueError("only base radii may change")
        hit=(abs(v[:,:,2]-z)<2e-6)&(np.hypot(v[:,:,0]-CX,v[:,:,1])>32.)
        p=v[hit].astype(float)
        if len(np.unique(p,axis=0))!=96:raise ValueError(("missing external rim",z))
        if (a,b)==(A,B):continue
        p[:,0]=CX+(p[:,0]-CX)*A/a;p[:,1]*=B/b;v[hit]=p
    changed=np.any(v!=src["v"],axis=(1,2))
    t=v[changed].astype(float);norm=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    new["n"][changed]=norm/np.linalg.norm(norm,axis=1)[:,None]
    return data[:84]+new.tobytes()


def profile_gates(mesh):
    v=mesh["v"].astype(float);rs=rings(v.reshape(-1,3))
    rad=np.array([[p[:,0].max()-CX,p[:,1].max()] for p in rs.values()])
    lower_growth=(rad[1]-rad[0])*.32/.64;top=np.abs(rad[-1]-rad[-2])/.64
    nz=v[:,:,2];base=(nz.max(1)<=2.00001)&(np.hypot(v[:,:,0]-CX,v[:,:,1]).min(1)>32)
    n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);area=np.linalg.norm(n,axis=1)/2
    active=(area>0)&(nz.max(1)>0)
    angle=np.rad2deg(np.arctan2(-n[:,2],np.linalg.norm(n[:,:2],axis=1)))
    limit=lambda use:float(max(0.,angle[active&use].max(initial=0)))
    return dict(lower_growth_mm=lower_growth.tolist(),upper_retreat_rate_mm_mm=top.tolist(),
                downward_base_deg=limit(base),downward_elsewhere_deg=limit(~base),
                positive_area_over45_mm2=float(area[active&(angle>45.)].sum()),
                lip_ok=bool(max(abs(lower_growth))<=2e-5),top_ok=bool(top.max()<=1.+2e-5),
                facets_ok=bool(limit(active)<=45.))


def layer_islands(m):
    def poly(z):
        q=Polygon()
        for r in m.slice(float(z)).to_polygons():
            if len(r)>2:q=q.symmetric_difference(Polygon(r))
        if not q.is_valid or q.is_empty:raise ValueError(("invalid stand section",z))
        return q
    def components(q):return [q] if q.geom_type=="Polygon" else list(q.geoms)
    def support(q,prev):
        return min(p.intersection(prev).area for p in components(q))
    # Inspect the full height on both sides of every actual change in
    # section as well as print levels. This is overlap of CAD solids only.
    h=m.to_mesh64().vert_properties[:,2];top=h.max()
    levels=np.unique(np.clip(np.r_[.00001,np.arange(.20,top,.12),h-.0001,h+.0001],.00001,top-.0001))
    tol=1.e-7
    def link(fn,l,r,left,right,depth=0):
        x=support(right,left)
        if x>tol or depth==2:return x,1
        # A receding pad tip can move 0.00074 mm between two arbitrary
        # CAD sections. Trace BOTH child intervals. Nothing is discarded;
        # the same strict area applies to the actual right-hand island.
        mid=(l+r)/2;centre=fn(mid)
        a,i=link(fn,l,mid,left,centre,depth+1)
        b,j=link(fn,mid,r,centre,right,depth+1)
        return min(a,b),i+j
    pre=poly(levels[0]);margin=(pre.area,float(levels[0]));parts=1;refined=[]
    for l,z in zip(levels,levels[1:]):
        p=poly(z);parts=max(parts,len(components(p)));raw=support(p,pre)
        x,n=link(poly,l,z,pre,p)
        if n>1:refined.append(dict(z0=float(l),z1=float(z),links=n,original_mm2=raw,minimum_mm2=x))
        if x<margin[0]:margin=x,float(z)
        pre=p
    # No interpolation of the direct print-height comparator. Actual bead
    # support of every path remains an independent, post-slicing gate.
    planes=np.unique(np.clip(np.r_[.00001,np.arange(.20,top,.12),top-.0001],.00001,top-.0001))
    a=poly(planes[0]);print_areas=[]
    for z in planes[1:]:
        b=poly(z);print_areas.append(support(b,a));a=b
    # An isolated mock shell must fail even when there is another
    # perfectly well supported component in the same section.
    from shapely.affinity import translate
    floating=pre.union(translate(pre,xoff=80))
    nc,n=link(lambda z:pre if z<.5 else floating,0.,1.,pre,floating)
    if nc!=0 or n<2:raise ValueError("floating test piece was credited")
    return dict(levels=len(levels),minimum_positive_overlap_mm2=margin[0],at_z=margin[1],
                refined=refined,print_planes=len(planes),direct_print_height_min_mm2=min(print_areas),
                max_components=parts,floating_control_mm2=nc,ok=min(margin[0],min(print_areas))>tol)


def run(donor,out):
    dest=out/"installation";out.mkdir(parents=True,exist_ok=False);(dest/"stl").mkdir(parents=True)
    base=donor/"installation";src=checked([base/"stl/Stand.stl",SOURCE_MESH])
    meta=read(checked([base/"stand.json",SOURCE_META]));blob=src.read_bytes()
    if meta["stl_sha256"]!=SOURCE_MESH or len(meta["bearing_lands"])!=4:raise ValueError("not the four-pad stand")
    p=dest/"stl/Stand.stl";p.write_bytes(reprofile(blob,RINGS))
    orig,new=decode(blob),decode(p.read_bytes());a,b=load(src),load(p)
    upper=orig["v"][:,:,2].max(1)>2.00001
    high=lambda t:hashlib.sha256(t[upper].tobytes()).hexdigest()
    if high(orig)!=high(new) or not np.array_equal(rings(orig["v"].reshape(-1,3))[0.],rings(new["v"].reshape(-1,3))[0.]):
        raise ValueError("changed footing or upper stand")
    old,now=map(profile_gates,(orig,new));layer=layer_islands(b)
    ledge=profile_gates(decode(reprofile(blob,(RINGS[0],(.64,47.8,42.5),*RINGS[2:]))))
    if old["lip_ok"] or old["top_ok"] or old["facets_ok"] or ledge["downward_base_deg"]<=60:
        raise ValueError("original flare or 2-mm ledge falsely passed")
    if len([m for m in b.decompose() if m.volume()>1e-8])!=1:raise ValueError("stand not one solid")
    print(f"Stand A lower growth to .32: {now['lower_growth_mm']}; upper retreat "
          f"{max(now['upper_retreat_rate_mm_mm']):.6f} mm/mm; downward max base {now['downward_base_deg']:.4f}°, "
          f"unchanged remainder {now['downward_elsewhere_deg']:.4f}°",flush=True)
    print(f"NEGATIVE CONTROL OK old base: {max(old['lower_growth_mm']):.6f} mm first .32; top "
          f"{max(old['upper_retreat_rate_mm_mm']):.6f} mm/mm; 2-mm ledge {ledge['downward_base_deg']:.3f}°; "
          f"floating shell {layer['floating_control_mm2']:.6f} mm² CAD support",flush=True)
    print(f"Stand A immutable neck, peg and four pads: {upper.sum()} untouched facet records; SHA {high(new)}",flush=True)
    ok=now["lip_ok"] and now["top_ok"] and now["facets_ok"] and layer["ok"]
    meta.update(stl_sha256=digest(p),source_stand_sha256=SOURCE_MESH,
                status="CAD base revision only; no G9 deposition, repeat, tip, or installed credit")
    put(dest/"stand.json",meta)
    put(out/"base-proof.json",dict(source=[str(src),SOURCE_MESH],mesh=["installation/stl/Stand.stl",digest(p)],
        meta_sha256=digest(dest/"stand.json"),footing_same=True,neck_peg_and_pads_facets_sha256=high(new),
        old=old,new=now,negative_2mm_ledge=ledge,layer_islands=layer,old_new_volume_mm3=[a.volume(),b.volume()],
        cad_screen_ok=bool(ok),scope="Unchanged source/target binary facets above the base and bed polygon. "
          "CAD section support does not show where the slicer deposits an inner wall. No slice or production credit."))
    return ok


if __name__=="__main__":sys.exit(0 if run(*(Path(x).resolve() for x in sys.argv[1:])) else 1)
