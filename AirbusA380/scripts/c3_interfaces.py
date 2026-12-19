"""Re-check the installed geometry; a hash of a cutter is not a test of
the body it cut. Sweep a physical owner continuously along its straight
insertion path, not only at the two ends."""
import sys,math
from pathlib import Path
import numpy as np
import shapely as sh
import manifold3d as md
from c3_detail import arr,mm,union,box,tree
from c2_geometry import solid,ref,read,write,array_mesh
from c2r_crown import Mesh,bed2fs
from r1012_radome import components

def bounds(q):
    p=np.asarray(q.bounding_box());return p[:3],p[3:]
def sweep(m,h,d):
    d=np.asarray(d,float);v,f=arr(m);t=v[f];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    b0,b1=bounds(h);t=t[(n@d>1e-12)&((np.maximum(t,t+d).max(1)+.6)>=b0).all(1)&((np.minimum(t,t+d).min(1)-.6)<=b1).all(1)]
    start=(m^h).volume();end=(m.translate(d)^h).volume();mngap=m.min_gap(h,.6);leaves=[];ct=0
    def consider(ts):
        nonlocal ct,mngap
        if not len(ts):return
        ct+=1;verts=ts.reshape(-1,3)
        p=md.Manifold.hull_points(np.vstack([verts,verts+d]))
        if p.is_empty():return
        w=(p^h).volume()
        if w<=1e-12 or len(ts)==1:
            mngap=min(mngap,p.min_gap(h,.6))
            if w>1e-12:leaves.append(p^h)
            return
        a=ts.mean(1);j=a[:,np.ptp(a,axis=0).argmax()].argsort();k=len(j)//2;consider(ts[j[:k]]);consider(ts[j[k:]])
    consider(t)
    if start>1e-12:leaves.append(m^h)
    v=union(leaves).volume() if leaves else 0.
    return dict(max_seated_mm3=start,end_mm3=end,full_swept_intersection_mm3=v,min_clearance_lower_capped_at_060=mngap,source_faces=len(t),
        convex_hierarchy_nodes=ct,intersection_volume_numerical_upper=v+ct*1e-12)
def sweeps(o,sn,gn):
    G=o/gn;L=read(o/"inputs.json");f=read(L["frozen"][0]);g=read(G/"geometry.json");l=read(f["layout"][0])["groups"];ss={};vol={}
    for n,r in l.items():
        src=[]
        for sl in r["sha256"]:
            nm=n+"-"+sl+".stl"
            if nm in g["owners"]:
                # The nominal audit uses CAD. Precision-conditioned actual
                # packed faults are separate blocking E4 receipts.
                src.append(array_mesh(ref(*g["owners"][nm]["native64"])[0]))
            else:src.append(solid(Path(ref(*f["bed"][nm])[0])).translate(-np.asarray(r["offset"])).rotate(-np.asarray(r["rotation"])))
        ss[n]=union(src);vol[n]=components(ss[n])
    rows=[];synthetic=sweep(box([0,0,0],[.12,.12,.12]),box([.50,0,0],[.62,.12,.12]),[1,0,0])
    if synthetic["end_mm3"] or synthetic["max_seated_mm3"] or synthetic["full_swept_intersection_mm3"]<.0017:raise ValueError("missed between-pose collision")
    for sg,h in ((-1,"L"),(1,"R")):
        jobs=[(f"GP7270-{k}{h}","Wing-"+h,[0,0,-5],[1.5,0,.7]) for k in ("In","Out")]
        for n in ("Forward-spar","Aft-spar","Tail-spar"):
            for label,d in ((("Stabilizer-" if n=="Tail-spar" else "Wing-")+h,12),("Fuselage-"+h,32)):
                jobs.append((n,label,[0,-sg*d,0],[0,0,.8]))
        for n,k,vec,bias in jobs:
            r=sweep(ss[n],ss[k],vec);c=(ss[n].translate(bias)^ss[k]).volume();rows.append(dict(part=n,host=k,start=vec,movement_control_mm3=c,**r))
            if c<=.001:raise ValueError(("inactive misalignment",n,k))
            print("INSERT",n,k,r["full_swept_intersection_mm3"],"min bound",r["min_clearance_lower_capped_at_060"],"control",c,flush=True)
    write(G/"insertion.json",dict(source=ref(G/"geometry.json"),groups=vol,sweeps=rows,control_between_poses=synthetic,
         method="start solid plus sweep of every forward-facing boundary triangle; convex superset clear or split; nominal CAD, not deposited clearance"))
    print("NEGATIVE CONTROL OK two clear endpoints missed",synthetic["full_swept_intersection_mm3"],"mm3 between them; 16 sweeps",flush=True)
def face_regions(z,k,sg,off,lo,hi):
    f=z[k+"|f"];v=bed2fs(z[k+"|v"].astype(float),off,sg);tr=v[f];tt=tr[(abs(tr[:,:,1]).max(1)<1e-10)&(tr[:,:,0].min(1)<=hi[0])&
        (tr[:,:,0].max(1)>=lo[0])&(tr[:,:,2].min(1)<=hi[2])&(tr[:,:,2].max(1)>=lo[2])];p=tt[:,:,[0,2]]
    orient=np.cross(tt[:,1]-tt[:,0],tt[:,2]-tt[:,0])[:,1];clip=sh.box(lo[0],lo[2],hi[0],hi[2]);result=[]
    for sg0 in (-1,1):
        polys=[sh.Polygon(t).intersection(clip) for t in p[sg0*orient>0]];shape=sh.union_all(polys)
        result.append((shape,sum(v.area for v in polys)-shape.area,polys))
    return result
def bay(o,sn,gn):
    G=o/gn;L=read(o/"inputs.json");f=read(L["frozen"][0]);l=read(f["layout"][0])["groups"]
    old=np.load(Path(L["blend"][0]).parent/"reopened/changed-native-bed.npz");new=np.load(G/"roundtrip/changed-native-bed.npz")
    cut=solid(Path(f["registered_parts"]["CUT_FTS_bay"][0]));lo,hi=bounds(cut);cross=cut.rotate((90,0,0)).slice(0)
    from r10_type import geometry
    shape=geometry([p*[1,-1] for p in cross.to_polygons()])
    rows={}
    for h,sg in (("L",-1),("R",1)):
        n="Fuselage-"+h;k=n+" | AMS 1";off=np.array(l[n]["offset"]);a,b=[face_regions(x,k,sg,off,lo-.15,hi+.15) for x in (old,new)]
        faults=[]
        for x,y in zip(a,b):
            pp=y[-1];i=max(range(len(pp)),key=lambda i:pp[i].intersection(shape).area) if pp else None
            if i is not None:faults.append(y[0].symmetric_difference(sh.union_all(pp[:i]+pp[i+1:])).area)
        a0=[u[0].symmetric_difference(v[0]) for u,v in zip(a,b)]
        rows[h]=dict(padded_mm2=sum(v.area for v in a0),inside_signed_bay_mm2=sum(v.intersection(shape).area for v in a0),
           lower_mm2=sum(v.intersection(shape).intersection(sh.box(lo[0]-1,-1,hi[0]+1,13.90)).area for v in a0),
           multiple_coverage_area_mm2=[a1[1] for a1 in a+b],deleted_face_mm2=max(faults))
        if max(faults)<=0:raise ValueError("bay deletion failed to register")
    m=box([5,-1,9.5],[5.2,1,11.5]);mem=(m^cut).volume()
    if mem<=.01:raise ValueError("sealed film did not intersect signed bay")
    write(G/"bay-facing.json",dict(rows=rows,original_cut=ref(*f["registered_parts"]["CUT_FTS_bay"]),membrane_mm3=mem,
        method="planar union by facing in unmodified signed cutter section and padded box; overlaid as disjoint only if multiplicity residual negligible"))
    print("BAY facing footprint",rows,"NEGATIVE CONTROL OK membrane",mem,flush=True)
if __name__=="__main__":
    mode,o,s,g=sys.argv[1:];{"sweeps":sweeps,"bay":bay}[mode](Path(o).resolve(),s,g)
