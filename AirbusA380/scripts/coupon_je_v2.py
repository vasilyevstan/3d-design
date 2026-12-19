"""Section 15.6: packed leg and frozen truck. Separate endpoint/door witnesses.
Per-vertex endpoint screen is necessary only; no silent clearance from that screen.
"""
import json,sys,math
from pathlib import Path
import numpy as np
import manifold3d as md
from coupon_next_assembly import packed,T18
from coupon_joints import _box
from coupon_je_leg import REG

ref=json.loads((Path(__file__).resolve().parents[1]/"data/reference.json").read_text())
st=np.array([[0,0,0,0]]+ref["forward_stations_model_mm"]["rows"])
RD=4.74*200/72.73;AX=13.67
def sec(x,dz):
    p,q,a=(np.interp(x,st[:,0],st[:,j]) for j in (1,2,3))
    return RD+(p+q+dz)/2,(p-q-dz)/2,a
def bottom(x,y,dz):
    z,b,a=sec(x,dz)
    return z-b*np.sqrt(np.maximum(0,1-(y/a)**2))
def tr(v,e,h,deg):
    c,s=np.cos(np.deg2rad(deg)),np.sin(np.deg2rad(deg))
    dx=v[:,0]+e; zz=v[:,2]-h
    return np.column_stack((AX-e+c*dx+s*zz,v[:,1],h-s*dx+c*zz))
def meshes(tpath,p,i):
    sha,mt,t=packed(tpath,1);assert sha==T18
    m=mt["mortise"];z=m["z"]
    t["fork"]=t["fork"].translate((-11,0,z-m["thick"]))
    t["keeper"]=t["keeper"].translate((-18,0,-m["top"])).rotate((180,0,0))
    t["crosspin"]=t["crosspin"].translate((-25,0,-.4)).rotate((0,0,90)).translate((0,0,z))
    _,meta,extra=packed(p,i)
    for k,v in extra.items():t[k]=v.translate(-np.array(meta["print_shift"][k])).rotate((-90,0,0))
    return t
def shellpanel(x0,x1,y0,y1,dz,thick):
    # Closed, ruled solid of a door/skin patch using the actual LOWER ellipse.
    # Thickness measured vertically: horizontal growth correction is separate.
    xs=np.unique(np.r_[np.linspace(x0,x1,1+math.ceil((x1-x0)/.18)),[x for x in st[:,0] if x0<x<x1]])
    ys=np.linspace(y0,y1,1+math.ceil((y1-y0)/.16))
    xx,yy=np.meshgrid(xs,ys,indexing="ij");z=bottom(xx,yy,dz)
    vs=np.array([xx.ravel(),yy.ravel(),z.ravel()]).T;n=len(vs);I=np.arange(n).reshape(xx.shape)
    vs=np.vstack((vs,vs+[0,0,thick]));f=[]
    for a,b,c,d in zip(I[:-1,:-1].flat,I[1:,:-1].flat,I[1:,1:].flat,I[:-1,1:].flat):
        f.extend([[a,c,b],[a,d,c],[n+a,n+b,n+c],[n+a,n+c,n+d]])
    edge=np.r_[I[:,0],I[-1,1:],I[-2::-1,-1],I[0,-2:0:-1]]
    for a,b in zip(edge,np.roll(edge,-1)):f.extend([[a,b,b+n],[a,b+n,a+n]])
    obj=md.Manifold(md.Mesh64(vs,np.asarray(f,dtype=np.uint64)))
    assert obj.status()==md.Error.NoError and obj.volume()>0
    return obj
def opened(leaf,x0,x1,hinge,dz,ang):
    p=np.array([x0,hinge,bottom(x0,hinge,dz)+.30]);q=np.array([x1,hinge,bottom(x1,hinge,dz)+.30])
    # Actual rigid hinge: line joining the two ends of the hinge edge, NOT a bend.
    from scipy.spatial.transform import Rotation
    r=Rotation.from_rotvec(np.deg2rad(ang)*(q-p)/np.linalg.norm(q-p)).as_matrix()
    return leaf.transform(np.column_stack((r,p-r@p)))
def run(tpath,root):
    rows=[];controls={};witnesses=[]
    for i,(e,h) in enumerate(REG):
        p=root/f"reg{i}";t=meshes(tpath,p,1);t2=meshes(tpath,p,2)
        for k in t:assert np.array_equal(t[k].to_mesh64().vert_properties,t2[k].to_mesh64().vert_properties)
        v={k:np.asarray(u.to_mesh64().vert_properties)[:,:3] for k,u in t.items()}
        nm=list(v);ids=np.r_[0,np.cumsum([len(v[k]) for k in nm])[:-1]]
        rr=max(np.hypot(w[:,0]+e,w[:,2]-h).max() for w in v.values())
        step=.25;err=rr*math.radians(step)/2;poses=np.arange(0,125.001,step)
        assert abs(tr(np.array([[0.,0.,1.686]]),e,h,0)[0,2]-1.686)<.001
        path=np.array([np.concatenate([tr(v[k],e,h,0 if k=="J1boss" else a) for k in nm]) for a in poses])
        x,y,z=path.transpose(2,0,1); per={}
        for dz in [0,.30]:
            # Growth in both X and Y: test extreme X stations and radial Y.
            ds=[]
            for dx in [-.10,0,.10]:
                zc,b,a=sec(x+dx,dz);yw=np.abs(y)+.10;zw=np.abs(z-zc)+.06
                r=np.hypot(yw/a,zw/b);g=np.hypot(yw/a**2,zw/b**2)/np.maximum(r,1e-8)
                ds.append((1-r)/np.maximum(g,1e-8)-.40)
            skin=np.minimum.reduceat(np.minimum.reduce(ds),ids,axis=1)
            top=np.maximum.reduceat(z,ids,axis=1)
            for roof in [13.,14.5,15.,15.34,16.]:
                m=np.minimum(skin,roof-.16-top);sc=m.min(axis=1)-err;j=int(sc.argmax())
                per[f"{dz}:{roof}"]=dict(angle=poses[j],upper_screen=sc[j],parts=dict(zip(nm,m[j]-err)),
                    admitted_angles=poses[sc>=.10].tolist())
                if i==0 and dz==.30 and roof==13.:controls["JE-C1"]=sc[j]
                if i==0 and dz==.30 and roof==15.34:controls["JE-C2"]=float((np.minimum(skin-.50,roof-.16-top).min(axis=1)-err).max())
        angle=per["0.3:15.34"]["angle"];j=int(round(angle/step))
        # Record minimum swept projection and true crossing segment independently.
        gearCols=sum(len(v[k]) for k in nm[:nm.index("strut")])
        seam=float(x[:j+1,:gearCols].min()-.20)
        for dz in [0,.30]:
            for split in [False,True]:
                lo,hi=seam,11.07
                leaves=([(0.,2.75,2.75,62.),(-2.75,0.,-2.75,-62.)] if split else [(-2.75,2.75,2.75,62.)])
                closed=[shellpanel(lo,hi,a,b,dz,.60) for a,b,_,_ in leaves]
                doors=md.Manifold.batch_boolean([opened(d,lo,hi,hy,dz,deg) for d,(_,_,hy,deg) in zip(closed,leaves)],md.OpType.Add)
                # Test actual solids over entire sweep. A collision negates any
                # larger clearance envelope. Cache AABBs to skip disjoint parts.
                closed=md.Manifold.batch_boolean(closed,md.OpType.Add)
                sweep=[];first=None;worst=(0,None)
                for deg in poses[:j+1]:
                    obstacle=closed if deg in (0,angle) else doors
                    for k,u in t.items():
                        w=u.translate((e,0,-h)).rotate((0,0 if k=="J1boss" else deg,0)).translate((AX-e,0,h))
                        b1=w.bounding_box();b2=obstacle.bounding_box()
                        if any(b1[l+3]<b2[l] or b1[l]>b2[l+3] for l in range(3)):continue
                        vol=(w^obstacle).volume()
                        if vol>1e-7:
                            if first is None:first=[k,deg,vol]
                            if vol>worst[0]:worst=(vol,[k,deg])
                            sweep.append([k,deg,vol])
                witnesses.append(dict(reg=i,dz=dz,split=split,first=first,worst=worst,hits=len(sweep)))
                print("door",i,dz,split,first,worst,flush=True)
        rows.append(dict(reg=i,e=e,h=h,step=step,err=err,seam=seam,sensitivity=per))
        print("reg",i,"seam",seam,"bound",per["0.3:15.0"]["upper_screen"],flush=True)
        (root/"je_v2.json").write_text(json.dumps(dict(rows=rows,witnesses=witnesses,controls=controls),indent=1)+"\n")
if __name__=="__main__":run(*(Path(s) for s in sys.argv[1:]))
