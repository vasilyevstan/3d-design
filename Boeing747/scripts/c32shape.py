"""AM27–31 post-export shape checks in final mm. No render-space proxies."""
import json,sys
from pathlib import Path
import numpy as np
import trimesh
import c32wing as W
from c32b import edges,outline


def mesh(d,i):
    return trimesh.load(next((d/"stl").glob(f"Fuselage_Fore_{i}_*.stl")))


def collar(d,s):
    # Clip each STL line segment at BOTH sides of the strip. Sampling only
    # existing vertices would miss almost every specified X plane.
    result=[]
    ms=[mesh(d,i) for i in (22,19,5)]
    for x in range(128,226,2):
        segments=[trimesh.intersections.mesh_plane(m,[1,0,0],[x,0,0]) for m in ms]
        def top(arr,lo,hi):
            a,b=arr[:,0],arr[:,1]
            y=s*a[:,1]
            dy=s*(b[:,1]-a[:,1])
            good=(np.minimum(y,y+dy)<=hi)&(np.maximum(y,y+dy)>=lo)
            if not good.any(): return np.nan
            t=np.divide(np.array([[lo],[hi]])-y,dy,where=dy!=0,out=np.zeros((2,len(y))))
            t[1,dy==0]=1.
            z=a[:,2]+np.clip(t,0.,1.)*(b[:,2]-a[:,2])
            return z[:,good].max()
        result.append([x,top(np.concatenate(segments[:2]),20.35,21.02),top(segments[2],21.02,21.4)])
    e=np.concatenate([m.vertices[m.edges_unique] for m in ms])
    y=np.r_[20.31+np.arange(15)*.05,21.02+np.arange(20)*.05,22.]
    p=[]
    for j in s*y:
        a,b=e[(e[:,:,1].min(1)<=j)&(e[:,:,1].max(1)>=j)&(np.ptp(e[:,:,1],axis=1)>0)].transpose(1,0,2)
        v=a+(b-a)*((j-a[:,1])/(b[:,1]-a[:,1]))[:,None]
        p.append([v[:,2].max(),v[v[:,0].argmin(),2]])
    ang=np.degrees(np.arctan(np.diff(p,axis=0)/np.diff(y)[:,None]))
    return np.array(result),ang,y,np.asarray(p)


def colour(d,s,shift=0.):
    """Compare the cap perimeters, not internal face diagonals. Use the
    actual colour plane 21.01893044 which is 21.02 to two places."""
    from c32fair import loft
    def perimeter(m):
        cap=(abs(s*m.triangles[:,:,1]-21.02)<.002).all(1)
        e=trimesh.geometry.faces_to_edges(m.faces[cap])
        hits=trimesh.grouping.group_rows(np.sort(e,axis=1),require_count=1)
        return m.vertices[e[hits.ravel()]]
    v=np.unique(perimeter(mesh(d,5)).reshape(-1,3),axis=0)
    x,y,z=(v/W.S).T
    _,h,w=loft(x,abs(y))
    q=v[(abs(y)>w)|(z>h)]
    q[q[:,2]>24.,2]+=shift
    e=np.vstack([perimeter(mesh(d,i)) for i in (19,22)])
    a,b=e[:,0],e[:,1]
    r=b-a
    t=np.clip(((q[:,None]-a)*r).sum(2)/(r*r).sum(1),0.,1.)
    dist=np.linalg.norm(q[:,None]-a-t[:,:,None]*r,axis=2).min(1)
    return len(q),float(dist.max())


def root(old,new,neg,s,check,prior=None):
    if prior is None: prior=new.parent/"b18"
    p,ap,y,pz=collar(old,s)
    a,aa,_,az=collar(new,s)
    n,an,_,nz=collar(neg,s)
    u,_,_,uz=collar(prior,s)
    inside=y<=21.02
    def drift(z):
        return np.max(abs((z-pz)[inside]),axis=0)
    ramp=uz-.10*np.clip((y[:,None]-20.31)/.71,0,1)
    check(f"S01-R(a) {s}",max(drift(az))<=.02,max(drift(nz))<=.02 or max(drift(ramp))<=.02,
          f"upper/LE Δ {drift(az)}; installed1 {drift(nz)}, b18 ramp −.10 {drift(ramp)}")
    valid=np.isfinite(p).all(1)
    def excess(row):
        return abs((row[valid,1]-row[valid,2])-(p[valid,1]-p[valid,2]))
    def step_pass(row):
        return (np.array_equal(np.isfinite(p),np.isfinite(row)) and valid.sum()==48 and
                max(excess(row))<=.20)
    shifted=u.copy()
    shifted[:,2]-=.25
    hole=a.copy()
    hole[-1,2]=np.nan
    check(f"S01-R(b) {s}",step_pass(a),step_pass(n) or max(excess(n))<2.2 or
          excess(u)[-1]<=.20 or step_pass(shifted) or step_pass(hole),
          f"48/48 pairs; X128 blank both; worst {max(excess(a)):.6f} X{a[valid,0][excess(a).argmax()]:.0f}; "
          f"X224 step {a[-1,1]-a[-1,2]:.6f} vs {p[-1,1]-p[-1,2]:.6f}; installed1 {max(excess(n)):.6f}, "
          f"b18 X224 excess {excess(u)[-1]:.6f}, b18 F5 −.25 X130 excess {excess(shifted)[0]:.6f}, blank X224")
    ref,color,fault=colour(old,s),colour(new,s),colour(prior,s,-.25)
    check(f"S01-R(c) {s}",color[0]>=ref[0] and color[1]<=.02,fault[1]<=.02,
          f"visible vertices / worst distance {color}; 6118e3d {ref}, b18 F5 upper −.25 {fault}")
    beyond=y[:-1]>=21.02
    tilt=uz.copy()
    tilt[~inside,1]=uz[inside,1][-1]+(y[~inside]-21.02)*np.tan(np.radians(15.))
    def peak(z):
        return abs(np.degrees(np.arctan(np.diff(z,axis=0)/np.diff(y)[:,None]))[beyond]).max(0)
    check(f"S01-R(d) {s}",max(peak(az))<=12,max(peak(tilt))<=12,
          f"upper/LE peak {peak(az)}°, b18 LE tilt {peak(tilt)}°")
    (new/f"collar{s}.json").write_text(json.dumps(dict(x=a[valid].tolist(),old=p[valid].tolist(),
          control=n[valid].tolist(),span=y.tolist(),angles=aa.tolist(),old_angles=ap.tolist(),
          heights=az.tolist(),old_heights=pz.tolist(),excess=excess(a).tolist())))


def slopes(y,z):
    a=np.degrees(np.arctan(np.diff(z)/np.diff(y)))
    mid=(y[1:]+y[:-1])/2
    return np.array([a.min(),a.max(),max(np.ptp(a[(mid>=p)&(mid<=p+2.00001)]) for p in mid)])


P28=np.array([(25,18.36),(28.4,19.35),(30,19.72),(32,19.98),(34.375,20.38),(37,21.30),(38,21.37),
              (40,21.50),(44,23.23),(50,24.33),(56.25,25.54),(60,25.85),(66,26.90)])


def shape(old,new,neg,check):
    ep,ea,en=map(edges,(old,new,neg))
    for s in (-1,1):
        root(old,new,neg,s,check)
        j=np.r_[21.02,np.arange(21.5,66.1,.5)]
        def upper(e):
            z=outline(e,j*s)[:,1]
            angles=slopes(j,z)
            err=max(abs(z-W.target(j)))
            return angles[0]>=0 and angles[1]<=7.5 and angles[2]<=6 and err<=.15,angles,err
        l=np.unique(np.r_[P28[:,0],np.arange(25.,66.1,.5)])
        err=outline(ea,l*s)[:,0]-np.interp(l,*P28.T)
        gear=outline(ea,[s*34.375])[0,0]
        good,ctl,fix1=map(upper,(ea,en,ep))
        check(f"S02 {s}",good[0] and max(abs(err))<=.70 and abs(gear-20.38)<=.15,ctl[0] or fix1[2]<=.15,
              f"slope min/max/worst 2 mm range {good[1]}, target max Δ {good[2]:.6f}, lower {gear:.6f}, "
              f"p28 max {max(abs(err)):.6f}; installed1 {ctl[1]}, Fix1 Δ {fix1[2]:.6f}")
        r=np.arange(740,881)/20.
        def rim(e):
            z=outline(e,s*r)[:,0]
            bare=outline(e[(W.rim(e)>.50).all(1)],s*r)[:,0]
            lip=abs(bare-z).max()
            angle=slopes(r[:121],z[:121])[1]
            err=max(abs(z-np.interp(r,*P28.T)))
            return lip<=.10 and angle<=20 and err<=.70,lip,angle,err
        ok,bad=map(rim,(ea,en))
        check(f"S03 {s}",ok[0],bad[0],f"lip/peak/p28 {ok[1:]} installed1 {bad[1:]}")


def shoulder(ref,old,new,neg,check):
    for name,side in (("body_1","L"),("body_3","R")):
        def read(folder):
            return trimesh.load(next((folder/"stl").glob("Gear_"+side+"_Body_1*")))
        def local(folder):
            t=trimesh.load(folder/(name+"_upright.stl"))
            p=json.loads((folder/"trial.json").read_text())["objects"][name]
            anchor=json.loads((neg/"geometry.json").read_text())["c32_gear"]["Gear_"+side+"_Body"]["pivot"]
            t.vertices=(t.vertices-[*p["offset"][:2],p["leg_shift"]])*[-1,-1,1]+[*anchor[:2],W.TABLE]
            return t
        ms=[read(old),local(new),read(neg),local(ref)]
        z=np.concatenate([m.vertices[:,2]-W.TABLE for m in ms])
        z=np.unique(np.r_[np.arange(960,1351)/100,z-.00001,z+.00001])
        z=z[(z>=9.60)&(z<=13.50)]
        def bounds(m):
            e=m.vertices[m.edges_unique]
            out=[]
            for h in z+W.TABLE:
                a,b=e[(e[:,:,2].min(1)<=h)&(e[:,:,2].max(1)>=h)&(np.ptp(e[:,:,2],axis=1)>0)].transpose(1,0,2)
                v=a+(b-a)*((h-a[:,2])/(b[:,2]-a[:,2]))[:,None]
                out.append(np.r_[-v[:,:2].min(0),v[:,:2].max(0)])
            return np.array(out)
        base,actual,control,run4=map(bounds,ms)
        diff=(actual-base).max(0)
        bad=(control-base).max(0)
        web=abs((actual-run4)[z<=9.70]).max()
        check(f"S04 {side}",diff.max()<=.30 and web<=.02,bad.max()<=.30,
              f"9.60..13.50 step .01 + vertex limits n {len(z)} outward −X/−Y/+X/+Y {diff}; "
              f"FB1 web max outline Δ {web:.6f}; installed1 {bad}")


if __name__=="__main__":
    import c32b as B
    f,*paths=sys.argv[1:]
    globals()[f](*map(Path,paths),B.check)
    (Path(paths[-2])/(f+".txt")).write_text("\n".join(B.lines)+"\n")
    assert all("PASS / NEGATIVE CONTROL OK" in row for row in B.lines)
