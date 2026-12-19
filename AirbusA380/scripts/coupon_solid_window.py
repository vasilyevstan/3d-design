"""True triangle-solid gap to an anisotropically eroded station-loft cavity.

No whole-truck convex hull or 2D tangent-distance substitution. A second
calculation bounds angular, cylindrical-tool and loft faceting error.
Only the registered truck, strut and J1 cheeks are in these packages.
"""
import sys,math,json,time
from pathlib import Path
import numpy as np
import manifold3d as md
from coupon_je_v2 import sec,AX
from coupon_next_assembly import packed
from coupon_je_leg import REG16

def cavity(dz,n=96,dx=.50):
    xs=np.arange(1.,20.001,dx);theta=np.arange(n)*2*np.pi/n
    c,b,a=sec(xs,dz);xyz=np.stack(np.broadcast_arrays(xs[:,None],a[:,None]*np.sin(theta),c[:,None]+b[:,None]*np.cos(theta)),axis=-1).reshape(-1,3)
    faces=[]
    for j in range(len(xs)-1):
        for i in range(n):
            l=j*n+i;r=j*n+(i+1)%n
            faces.extend([[l,l+n,r+n],[l,r+n,r]])
    for i in range(1,n-1):faces.extend([[0,i,i+1],[(len(xs)-1)*n,(len(xs)-1)*n+i+1,(len(xs)-1)*n+i]])
    mesh=md.Mesh64(xyz,np.asarray(faces,dtype=np.uint64))
    cav=md.Manifold(mesh)
    if cav.volume()<0:cav=md.Manifold(md.Mesh64(xyz,np.asarray(faces,dtype=np.uint64)[:,::-1].copy()))
    assert cav.status()==md.Error.NoError and cav.volume()>0
    # Cylinder in world coordinates: support .10 in every XY direction, .06 Z.
    # Use a circumscribed regular cylinder to avoid optimistic width.
    tool=md.Manifold.cylinder(.12,.10/math.cos(math.pi/32),.10/math.cos(math.pi/32),32).translate((0,0,-.06))
    eroded=cav.minkowski_difference(tool)
    obstacle=md.Manifold.cube((80,80,80),True)-eroded
    assert obstacle.status()==md.Error.NoError and eroded.volume()>0
    # Per patch Hausdorff: arc sag + triangular mixed-term interpolation.
    # A and B linear between stations; their derivatives bound P_xθ.
    dr=max(abs(np.diff(a)/dx).max(),abs(np.diff(b)/dx).max())
    err=max(a.max(),b.max())*(1-math.cos(math.pi/n))+dx*2*math.pi/n*dr/4
    return obstacle,float(err)

def parts(path):
    _,meta,t=packed(path,1);m=meta["mortise"];z=m["z"]
    t["fork"]=t["fork"].translate((-11,0,z-m["thick"]))
    t["keeper"]=t["keeper"].translate((-18,0,-m["top"])).rotate((180,0,0))
    t["crosspin"]=t["crosspin"].translate((-25,0,-.4)).rotate((0,0,90)).translate((0,0,z))
    return t

def run(root,variant,n=96,dx=.50,source=None,step=.10):
    t=parts(Path(source) if source else root/variant);allrows=[];phis=np.arange(111.,123.001,step)
    # True solids can be unioned before posing; min-distance to their union
    # is exactly the minimum distance to any member, including interior bays.
    truck=md.Manifold.batch_boolean(list(t.values()),md.OpType.Add)
    for dz in [0,.30]:
        obstacle,eps=cavity(dz,n,dx)
        print("constructed 3D eroded cavity",dz,eps,flush=True)
        for i,(e,h) in enumerate(REG16):
            _,meta,extra=packed(root/"legs"/f"reg{i}",1)
            for k,v in extra.items():extra[k]=v.translate(-np.asarray(meta["print_shift"][k])).rotate((-90,0,0))
            boss=extra["J1boss"].translate((AX,0,0));unit=truck+extra["strut"]
            vert=np.asarray(unit.to_mesh64().vert_properties);radius=np.hypot(vert[:,0]+e,vert[:,2]-h).max()
            gb=boss.min_gap(obstacle,1.3)-.40
            rows=[]
            for theta in phis:
                w=unit.translate((e,0,-h)).rotate((0,theta,0)).translate((AX-e,0,h))
                skin=min(gb,w.min_gap(obstacle,1.3)-.40)
                roof=15.34-max(w.bounding_box()[5],boss.bounding_box()[5])-.16
                er=radius*math.radians(step)/2
                # Lower and upper bounds on running margin (a negative raw skin
                # gap is a non-fit, not a penetration-depth measurement).
                lo=min(skin-eps,roof)-er
                hi=min(skin+eps+.10*(1/math.cos(math.pi/32)-1),roof)+er
                rows.append([theta,skin,roof,lo,hi])
            allrows.append(dict(e=e,h=h,dz=dz,eps=eps,rows=rows))
            print(variant,i,dz,"max lower margin",round(max(v[3] for v in rows),5),flush=True)
    a=np.array([r["rows"] for r in allrows]);lo=a[:,:,3].min(axis=0);hi=a[:,:,4].min(axis=0)
    intervals=lambda a: [round(float(phis[idx]),3) for idx in np.where(a>=.10)[0]]
    ans=dict(records=allrows,step=step,proven=intervals(lo),possible=intervals(hi),best_lower=float(lo.max()),best_upper=float(hi.max()))
    out=root/variant/f"solid_window_{n}.json";out.parent.mkdir(exist_ok=True,parents=True);out.write_text(json.dumps(ans,indent=1)+"\n")
    print(variant,"proved",ans["proven"],"possible",ans["possible"],"peaks",ans["best_lower"],ans["best_upper"],flush=True)
if __name__=="__main__":run(Path(sys.argv[1]),sys.argv[2],int(sys.argv[3]) if len(sys.argv)>3 else 96,float(sys.argv[4]) if len(sys.argv)>4 else .50,sys.argv[5] if len(sys.argv)>5 else None)
