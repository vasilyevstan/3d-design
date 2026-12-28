"""C33 post-cut evidence, all distances in installed mm above the table.

c33proof.py NATIVE INSTALLED BUILD_WITH_CONTROLS
"""
import csv
import json
from pathlib import Path
import sys
import numpy as np
import trimesh
import shapely as sh

from c33root import S,TABLE,from_json
from c32b import check,lines,edges,outline,targets
from c32shape import mesh,root,P28,slopes
from c32wing import rim,BASE

X=np.arange(130.,230.01,2.5)
Y=np.r_[21.02+np.arange(34)*.25,29.5]
OLD=BASE


def heights(m,x,ys):
    seg=trimesh.intersections.mesh_plane(m,[1,0,0],[x,0,0])
    if not len(seg): return np.full_like(ys,np.inf)
    a,b=seg.transpose(1,0,2)
    v=b-a
    delta=ys[:,None]-a[:,1]
    t=np.divide(delta,v[:,1],out=np.zeros_like(delta),where=v[:,1]!=0.)
    z=np.where(v[:,1]==0.,np.minimum(a[:,2],b[:,2]),a[:,2]+t*v[:,2])
    ok=np.where(v[:,1]==0.,abs(delta)<1e-7,(t>=-1e-7)&(t<=1+1e-7))
    return np.min(np.where(ok,z-TABLE,np.inf),axis=1)


def underside(folder,sign,doors,store):
    # F5 determines the underside at the opening. Include the actual lens
    # and adjacent colour skins, not the centre of a void below a window.
    m=trimesh.util.concatenate([mesh(folder,i) for i in [1,2,3,4,5,19,22]])
    grooves=sh.union_all([sh.LineString(np.asarray(d["points"])[:,:2]*S) for d in doors])
    records=[]
    bad=[]
    for x in X:
        z=heights(m,x,Y*sign)
        aperture=np.zeros_like(Y,bool)
        for yc in (12,14):
            lens=mesh(folder,1+(yc-12)+(sign==1))
            a,b=lens.bounds[:,0]
            aperture|=(x>=a)&(x<=b)&(abs(Y-yc*S)<=1.30)
        relief=sh.distance(grooves,sh.points(np.full_like(Y,x),Y*sign))<=.30
        ok=np.isfinite(z)&~aperture&~relief
        limit=.05 if 150<=x<=226 else .50 if x<150 else np.inf
        drops=[(0.,0,0)]
        plunges=[(0.,0,0)]
        for i in np.where(ok)[0]:
            if i+2<len(Y) and ok[i:i+3].all() and abs(Y[i+2]-Y[i]-.50)<1e-8:
                drop=z[i]-z[i+2]
                drops.append((drop,i,i+2))
                if drop>.233 or np.degrees(np.arctan(2*drop))>25:
                    bad.append([sign,x,"slope",Y[i],Y[i+2],drop])
            if not np.any(ok[:i]&(z[:i]<z[i]-1e-6)): continue
            later=np.where(ok&(Y>Y[i]))[0]
            if not len(later): continue
            j=later[z[later].argmin()]
            plunges.append((z[i]-z[j],i,j))
            if z[i]-z[j]>limit: bad.append([sign,x,"plunge",Y[i],Y[j],z[i]-z[j]])
        d,i,j=max(drops)
        p,k,l=max(plunges)
        records.append(dict(hand=sign,X=x,exposed=int(ok.sum()),aperture=int(aperture.sum()),
                            groove=int(relief.sum()),slope=np.degrees(np.arctan(2*d)),
                            drop=d,drop_Y0=Y[i],drop_Y1=Y[j],plunge=p,peak_Y=Y[k],
                            trough_Y=Y[l],slope_fail=d>.233 or np.degrees(np.arctan(2*d))>25,
                            plunge_fail=p>limit))
    if store is not None:
        store.extend(bad)
    return records,m


def floor(new,old,rows,sign,skin,bad):
    # Full belly, including the centreline. AM1 A8: at Y16 a different
    # porcelain skin masks the fault; the control belongs at Y21.02.
    ys=np.unique(np.r_[np.arange(0,25.01,.10),Y[Y<=25.]])
    worst=(0.,0.,0.)
    for x in np.arange(95.,262.01,.5):
        h=heights(new,x,sign*ys)
        base=heights(old,x,sign*ys)
        deficit=np.minimum(base,18.60)-h
        j=deficit.argmax()
        worst=max(worst,(deficit[j],x,ys[j]))
        if x in X:
            row=rows[int((x-X[0])/2.5)]
            row.update(floor_deficit=max(0.,deficit[j]),floor_Y=ys[j])
        if deficit[j]>.02:
            bad.append([sign,x,"floor",ys[j],ys[j],deficit[j]])
    ctrl=np.array([21.02])
    raw=np.array([skin.root_skin(152/S,y/S,None,"lower",True)*S-TABLE for y in ctrl])
    orig=heights(old,152.,ctrl*sign)
    off=np.minimum(orig,raw-3.65)
    for i,tag in enumerate(("named",)):
        check(f"G-FLOOR {sign} {tag}",worst[0]<=.02,off[i]>=min(orig[i],18.60)-.02,
              f"worst deficit/X/Y {np.round(worst,6)}; 152/{ctrl[i]} floor off raw {raw[i]-3.65:.6f}, "
              f"union {off[i]:.6f} vs original {orig[i]:.6f}")


def under(new,build,skin):
    rows,bad=[],[]
    doors=json.loads((new/"geometry.json").read_text())["gear_doors"]
    for s in (-1,1):
        data,m=underside(new,s,doors,bad)
        controls=("b28","b38","b44","c33-f1/installed","c33-f1c/installed")
        fault=[underside(build/name,s,doors,None)[0] for name in controls]
        def down(r): return max(r,key=lambda q:q["drop"])
        def trench(r): return max((q for q in r if 150<=q["X"]<=226),key=lambda q:q["plunge"])
        def failure(r): return any(q["slope_fail"] or q["plunge_fail"] for q in r)
        def fmt(r):
            a,b=down(r),trench(r)
            return (f'drop {a["drop"]:.6f}/.50 {a["slope"]:.3f}° X{a["X"]} Y{a["drop_Y0"]:.2f}; '
                    f'plunge {b["plunge"]:.6f} X{b["X"]} Y{b["peak_Y"]:.2f}–{b["trough_Y"]:.2f}')
        check(f"G-S05 {s}",not failure(data) and all(q["exposed"]>=4 for q in data if 150<=q["X"]<=226),
              any(not failure(r) for r in fault),fmt(data)+"; "+"; ".join(
                  name+" "+fmt(r) for name,r in zip(controls,fault)))
        old=trimesh.util.concatenate([mesh(OLD,i) for i in [1,2,3,4,5,19,22]])
        floor(m,old,data,s,skin,bad)
        rows.extend(data)
    with (new/"blocker.csv").open("w") as f:
        w=csv.DictWriter(f,rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    with (new/"failing-points.csv").open("w") as f:
        w=csv.writer(f)
        w.writerow(["hand","X","gate","Y0","Y1","mm"])
        w.writerows(bad)


def lamp(folder,k,skin):
    body=mesh(folder,5)
    t=mesh(folder,k)
    a,b=t.bounds
    centre=(a+b)*.5
    y=12 if k<=2 else 14
    z=skin.root_skin(skin.row(y)[1],y,0.)*S
    axis=np.linalg.norm([centre[2]-z,abs(centre[1])-y*S])
    # The rearmost cap and cylinder sides coincide with the adjoining
    # recess. Recover the exposed patch by testing actual contact triangles.
    q=body.triangles
    selected=np.all((q>a-.001)&(q<b+.001),axis=(1,2))
    ds=trimesh.proximity.closest_point(body,t.triangles_center)[1]
    area=t.area_faces[ds>.00005].sum()
    # A bounding box alone includes several exposed host triangles
    # alongside the circular rim. They are not a lens-to-socket gap.
    if folder.name=="b44":
        # Historical warped lens, not a cylinder. Its matching wall was
        # generated using the same tessellation as the mating lens.
        candidates=np.flatnonzero(selected)
        selected[candidates]=trimesh.proximity.closest_point(t,body.triangles_center[candidates])[1]<.00005
    else:
        selected&=np.all(np.linalg.norm(q[:,:,1:]-centre[1:],axis=2)<=.45*S+.0001,axis=1)
    assert selected.sum()>=78
    recess=body.submesh([np.flatnonzero(selected)],append=True)
    pts=np.vstack((recess.vertices,recess.triangles_center))
    gap=trimesh.proximity.closest_point(t,pts)[1].max()
    return np.array([axis,t.volume,area,gap])


def section(m,y,xs,upper=False):
    seg=trimesh.intersections.mesh_plane(m,[0,1,0],[0,y,0])
    if not len(seg): return np.full_like(xs,-np.inf if upper else np.inf)
    a,b=seg.transpose(1,0,2)
    d=b-a
    t=np.divide(xs[:,None]-a[:,0],d[:,0],where=d[:,0]!=0.,
                out=np.full((len(xs),len(a)),np.inf))
    ok=(t>=-1e-7)&(t<=1.0000001)
    z=a[:,2]+np.clip(t,0,1)*d[:,2]-TABLE
    if upper: return np.max(np.where(ok,z,-np.inf),axis=1)
    return np.min(np.where(ok,z,np.inf),axis=1)


def retired_am3_follow(new,build,skin):
    """AM3: probe the actual pre-union operand, never min(wing, fair)
    as a substitute for the fairing. That union cannot expose penetration.
    """
    from c32fair import rings
    from c33root import entry,ease
    ref=rings()
    r=np.asarray(json.loads((new.parent/"native/fairing.json").read_text()))*S
    X0,Y0,Z0=ref.transpose(2,0,1)
    eligible=(X0>=140.)&(X0<=170.)&(Z0-TABLE<=18.73)
    assert r.shape==ref.shape==(73,48,3) and eligible.sum()>0
    want=ref.copy()
    for i,j in zip(*np.where(eligible)):
        want[i,j,2]=min(Z0[i,j],S*skin.root_skin(X0[i,j]/S,max(abs(Y0[i,j]),21.02)/S,None,"lower"))
    protected=np.max(abs(r[~eligible]-ref[~eligible]))
    def maximum(t):
        return (Z0-t[:,:,2]).max()
    def crease(t):
        # Absolute change in longitudinal profile angle on each lower
        # ring index, including both run-in/run-out neighbours.
        z=t[:,24:,2]
        slope=np.degrees(np.arctan(np.diff(z,axis=0)/np.diff(X0[:,24:],axis=0)))
        b=np.abs(np.diff(slope,axis=0))
        return b[(X0[1:-1,24:]>=140.)&(X0[1:-1,24:]<=170.)].max()
    lowered=r.copy()
    lowered[np.argmin(abs(X0[:,0]-150.)),36,2]-=.50
    moved=r.copy()
    moved[np.argmin(abs(X0[:,0]-154.)),47,2]-=.01
    check("G-FAIR-FOLLOW (ii)",protected<=.005 and maximum(r)<=.40 and abs(want-r).max()<1.e-9,
          maximum(lowered)<=.40 or abs(moved[~eligible]-ref[~eligible]).max()<=.005,
          f"{eligible.sum()} eligible, changed {(abs(Z0-r[:,:,2])>1e-9).sum()}, max down {maximum(r):.7f}, "
          f"protected Δ {protected:.3g}, law Δ {abs(want-r).max():.3g}; −.50 {maximum(lowered):.6f}, side −.01")
    check("G-FAIR-FOLLOW (iii)",crease(r)<=3.5,crease(lowered)<=3.5,
          f"lower Z(X) row bend {crease(r):.6f}°, −.50 {crease(lowered):.6f}°")
    # Lead's AM3 law.py F1b-H control deliberately keeps F1c's chord law.
    # Also test the actual F1b skin (different chord law).
    prior=from_json(build/"c33-f1b/native/skin.json")
    def lead_b(x,y):
        _,le,te,base,_,lo=skin.row(y/S)
        f=(x/S-le)/(te-le)
        g=ease((x-140.)/18.)
        H=g+(1.-g)*ease((y-21.02)/10.)
        lp=skin.pinned(y)[1]
        dl=lp+(skin.drop(y)*H-lp)*entry((f-.018)/.4,.05)
        return (base+skin.lerp(skin.lower,f)*lo)*S+dl+(skin.te_lo(y)-skin.base_mm(y)-dl)*ease((f-.75)/.25)
    def ring(t,x):
        i=np.searchsorted(t[:,0,0],x)-1
        u=(x-t[i,0,0])/(t[i+1,0,0]-t[i,0,0])
        return (1.-u)*t[i]+u*t[i+1]
    for sign in (-1,1):
        # At each X the lower arc is a polyline in |Y|. Include source
        # vertices, Y21.02 and interior samples, not just ring maxima.
        arc=np.arange(36,49)%48 if sign==1 else np.arange(36,23,-1)
        xs=np.unique(np.r_[np.arange(1400,1701)/10.,X0[eligible],142.8,148.1])
        rows=[]
        lead=(0.,0.,0.)
        for x in xs:
            a=ring(r,x)[arc]
            b=ring(ref,x)[arc]
            w=sign*a[-1,1]
            ys=np.unique(np.r_[np.arange(0.,w,.05),21.02,sign*a[:,1],18.91])
            ys=ys[(ys>=0.)&(ys<w)]
            z=np.interp(ys,a[:,1]*sign,a[:,2])
            z0=np.interp(ys,b[:,1]*sign,b[:,2])
            for y,h,old in zip(ys,z,z0):
                live=skin.root_skin(x/S,y/S,None,"lower")*S
                replicated=skin.root_skin(x/S,max(21.02,y)/S,None,"lower")*S
                f1b=prior.root_skin(x/S,y/S,None,"lower")*S
                rows.append((x,y,h-TABLE,live-TABLE,h-live,h-replicated,old-f1b))
            if x<=152.:
                yb=np.r_[np.arange(15.01,20.95,.1),np.arange(20.95,21.02001,.01)]
                yb=yb[yb<w]
                old=np.interp(yb,b[:,1]*sign,b[:,2])
                for y,h in zip(yb,old):
                    lead=max(lead,(h-lead_b(x,y),x,y))
        d=np.array(rows)
        np.savetxt(new/f"follow{sign}.csv",d,delimiter=",",header="X,absY,Zfair,Zwing,below,below_root_extended,below_F1b")
        worst=lambda k:d[d[:,k].argmax(),[k,0,1]]
        a,b,c=map(worst,(4,5,6))
        check(f"G-FAIR-FOLLOW (i) {sign}",max(a[0],b[0])<=.005,min(lead[0],c[0])<=.005,
              f"(mm,X,Y) inside {a.round(6)}, root-extended {b.round(6)}, frozen F1b {c.round(6)}, "
              f"lead F1b-H grid {np.round(lead,6)}")


def chin(new,build,skin):
    from c32fair import station
    from copy import copy
    flushed=copy(skin)
    flushed.variant="F2"
    old=mesh(OLD,22)
    reference=trimesh.util.concatenate([old]+[mesh(OLD,k) for k in (1,2,3,4,5,19)])
    rings=np.array(json.loads((new.parent/"native/fairing.json").read_text()))*S
    for sign in (-1,1):
        def evaluate(folder,scope=False):
            porcelain=mesh(folder,22)
            full=trimesh.util.concatenate([porcelain]+[mesh(folder,k) for k in (1,2,3,4,5,19)])
            slope=(0.,0.,0.)
            for y in np.arange(21.,30.001,.1):
                _,le,end,*_=skin.row(y/S)
                xs=np.arange(138.,160.001,.1)
                xs=xs[xs>=S*(le+.05*(end-le))]
                zz=section(full,sign*y,xs)
                rr=section(reference,sign*y,xs)
                if scope and 21.5-1.e-6<=y<=22.5+1.e-6:
                    hit=(xs>=150.-1e-6)&(xs<=160.+1e-6)
                    zz[hit]-=.10
                assert np.isfinite(zz).all() and np.isfinite(rr).all()
                a=-np.degrees(np.arctan(np.diff(zz)/np.diff(xs)))
                # AM3: the *drop* must have increased by more than .005.
                a[np.diff(rr)-np.diff(zz)<=.005]=-np.inf
                i=a.argmax()
                slope=max(slope,(a[i],xs[i],y))
            if scope: return slope
            cheek=(0.,0.,0.)
            inside=cheek
            ring_inside=cheek
            fault=cheek
            # S-C33-01: 138..152 is the forward cheek; check the complete
            # Porcelain width, including approach to the paint boundary.
            for y in np.r_[np.arange(.01,20.95,.1),np.arange(20.95,21.02001,.001)]:
                xs=np.arange(138.,152.0001,.1)
                if y>=20.95: xs=np.unique(np.r_[xs,np.arange(148.,148.601,.002)])
                widths=station(xs/S,1)*S
                actual=np.interp(xs,rings[:,0,0],rings[:,0,1])
                ref=section(old,sign*y,xs)
                live=section(porcelain,sign*y,xs)
                ok=np.isfinite(ref)&np.isfinite(live)
                drop=np.subtract(ref,live,out=np.zeros_like(ref),where=ok)
                i=drop.argmax()
                cheek=max(cheek,(drop[i],xs[i],y))
                i=np.where(actual>y,drop,0.).argmax()
                if actual[i]>y: ring_inside=max(ring_inside,(drop[i],xs[i],y))
                drop[widths<=y]=0.
                i=drop.argmax()
                inside=max(inside,(drop[i],xs[i],y))
                _,le,end,*_=skin.row(y/S)
                for i in np.where(ok&(xs>=le*S)&(xs<=end*S))[0]:
                    z=flushed.root_skin(xs[i]/S,y/S,None,"lower")*S-TABLE
                    fault=max(fault,(ref[i]-z,xs[i],y))
            return np.array([slope,cheek,inside,fault,ring_inside])
        a,b,c=map(evaluate,(new,build/"c33-f1/installed",build/"c33-f1b/installed"))
        scope=evaluate(new,True)
        check(f"G-CHIN slope {sign}",a[0,0]<=20,b[0,0]<=20 or scope[0]<45 or abs(scope[1]-149.9)>1e-5,
              f"(°,X,Y) increased drop {a[0].round(6)}, F1 {b[0].round(6)}, LIP-CHIN −.10 {np.round(scope,6)}")


def convex(new,build,skin):
    from copy import copy
    def hollow(x,z):
        idx=[]
        for i in range(len(x)):
            while len(idx)>1:
                a,b=idx[-2:]
                if (x[b]-x[a])*(z[i]-z[a])>(z[b]-z[a])*(x[i]-x[a]): break
                idx.pop()
            idx.append(i)
        gap=z-np.interp(x,x[idx],z[idx])
        j=gap.argmax()
        return gap[j],x[j]
    def law(sk):
        hull=(0.,0.,0.)
        crease=hull
        ys=np.unique(np.r_[[r[0]*S for r in sk.rows if r[0]*S>=21.02],np.arange(21.1,66.,.1),21.02,26.5,55.,66.])
        for y in ys:
            _,le,te,base,_,th=sk.row(y/S)
            x=le*S+.02*np.arange(1+int((te-le)*S/.02))
            f=(x-le*S)/((te-le)*S)
            # Same piecewise law as Skin.dz. Batch samples, cross-check
            # against the production scalar implementation on every row.
            z=(base+th*np.interp(f,*np.asarray(sk.lower).T))*S-TABLE
            def w(t,tau):
                t=np.clip(t,0.,1.)
                if tau==0.: return 1.-(1.-t)**2
                return np.where(t<=tau,t*t/tau,1.-(1.-t)**2/(1.-tau))
            def e(t):
                t=np.clip(t,0.,1.)
                return t*t*(3.-2.*t)
            if sk.variant=="F1b":
                g=e((x-140.)/18.)
                wy=e((y-21.02)/10.)
                wf=e(f/.28)
            elif sk.variant=="F1d":
                g=e((x-140.)/10.)
                wy=e((y-21.02)/5.4)
                wf=w((f-.018)/.4,sk.tau[0])
            else:
                g=w((x-148.5)/18.,sk.tau[1])
                wy=e((y-21.02)/5.)
                wf=w((f-.018)/.4,sk.tau[0])
            lead=sk.pinned(y)[1]
            dl=lead+(sk.drop(y)*(g+(1.-g)*wy)-lead)*wf
            z+=dl+(sk.te_lo(y)-sk.base_mm(y)-dl)*e((f-.75)/.25)
            assert all(abs(z[j]-sk.root_skin(x[j]/S,y/S,f[j],"lower")*S+TABLE)<1e-8
                       for j in range(0,len(z),199))
            a=np.degrees(np.arctan(np.diff(z)/.02))
            bend=a[:-20]-a[20:]
            i=bend.argmax()
            crease=max(crease,(bend[i],x[i],y))
            if 26.5-1.e-8<=y<=55.+1.e-8:
                hull=max(hull,(*hollow(x[100:1901],z[100:1901]),y))
        return hull,crease
    prior=from_json(build/"c33-f1b/native/skin.json")
    sharp=copy(skin)
    sharp.tau=(0.,0.)
    base,bend=law(skin)
    bad=law(prior)[0]
    control=law(sharp)[1]
    check("G-CREASE",bend[0]<=3.5,control[0]<=3.5,
          f"° X Y {np.round(bend,7)}, .40 window step .02, τ=0 {np.round(control,7)}")
    for s in (-1,1):
        def installed(d):
            m=trimesh.util.concatenate([mesh(d,k) for k in (1,2,3,4,5,19,22)])
            worst=(0.,0.,0.)
            for y in np.arange(26.5,55.01,.5):
                le=skin.row(y/S)[1]*S
                dx=np.arange(100,1901)*.02
                # Include every cut-edge vertex in addition to the regular
                # sample grid; grooves are on the top, reliefs aft of X204.
                seg=trimesh.intersections.mesh_plane(m,[0,1,0],[0,s*y,0])
                cross=seg[:,:,0].ravel()-le
                dx=np.unique(np.r_[dx,cross[(cross>=2.)&(cross<=38.)]])
                x=le+dx
                mask=(dx<=2.5)&(min(abs(y-26.50),abs(y-30.92))<=1.2)
                mask|=(x>=192)&(x<=204)&(30.5<=y<=38.5)
                x=x[~mask]
                zz=section(m,s*y,x)
                assert np.isfinite(zz).all() and x.size>1600
                worst=max(worst,(*hollow(x,zz),y))
            return worst
        live=installed(new)
        fault=installed(build/"c33-f1b/installed")
        check(f"G-CHIN-CONVEX {s}",max(base[0],live[0])<=.05,min(bad[0],fault[0])<=.05,
              f"mm X Y installed {np.round(live,7)}, analytic {np.round(base,7)}; "
              f"F1b {np.round(fault,7)} / {np.round(bad,7)}")


def lamps(new,build,skin):
    f1=build/"c33-f1/installed"
    for k in range(1,5):
        ref,live,fault,prev=[lamp(path,k,skin) for path in (OLD,new,build/"b44",f1)]
        def compare(v):
            a,b,c,d=v
            return a<=.02 and abs(b/ref[1]-1)<=.03 and abs(c/ref[2]-1)<=.05 and d<=.05
        check(f"L-LAMP {k}",compare(live),compare(fault) or (k>2 and compare(prev)),
              f"axis/vol/exposed/recess {live.round(6).tolist()}; 5a2a2c6 {ref.round(6).tolist()}; "
              f"b44 {fault.round(6).tolist()}; Δ vol/area % {((live[1:3]/ref[1:3]-1)*100).round(4).tolist()}; "
              f"F1 {((prev[1:3]/ref[1:3]-1)*100).round(4).tolist()}")
        y=12 if k<=2 else 14
        sign=1 if k%2==0 else -1
        _,le,end,*_=skin.row(y)
        def angle(d):
            m=trimesh.util.concatenate([mesh(d,5),mesh(d,k)])
            cut=trimesh.intersections.mesh_plane(m,[0,1,0],[0,sign*y*S,0]).reshape(-1,3)
            p=cut[cut[:,0].argmin()]
            x=(le+.018*(end-le))*S
            top=section(m,sign*y*S,np.array([x]),True)[0]+TABLE
            return np.degrees(np.arctan2(top-p[2],x-p[0]))
        before,after,wrong=map(angle,(OLD,new,f1))
        check(f"L-LAMP nose {k}",abs(after-before)<=3,abs(wrong-before)<=3,
              f"X {le*S:.4f} Y {sign*y*S:.4f} f 0→.018, ° old {before:.5f} now {after:.5f}, F1 {wrong:.5f}")
    wall=mesh(build/"b44",5)
    for s in (-1,1):
        z=heights(wall,135.,s*np.array([27.02,27.52]))
        assert z[0]-z[1]>.05
        lines.append(f"WITNESS b44 {s} unfilled aperture only X135 Y27.02–27.52 drop "
                     f"{z[0]-z[1]:.6f}; not a filled-lens clearance")


def te(new,build,skin):
    # Clip each intersected edge to the registered chord. A canoe's
    # extension is not the airfoil TE. Include the crossing at TE−1.
    bare=[trimesh.util.concatenate([mesh(d,5)]+[trimesh.load(d/"stl"/f"Wing_{h}_1_Alloy.stl")
                                                for h in ("L","R")]) for d in (OLD,new,build/"b28",build/"c33-f1/installed",build/"c33-f1b/installed",build/"c33-f1c/installed")]
    sample=np.arange(25.,66.001,.25)
    prev=from_json(build/"c33-f1/native/skin.json")
    def ruled(sk):
        rise=[]
        endpoints=[]
        for y in sample:
            _,le,end,*_=sk.row(y/S)
            fs=np.linspace(.75,1.,251)
            xs=le+fs*(end-le)
            lower=np.array([sk.root_skin(x,y/S,f,"lower") for x,f in zip(xs,fs)])
            rise.append(np.degrees(np.arctan(max(np.diff(lower)/np.diff(xs)))))
            endpoints.append((lower[-1],sk.root_skin(end,y/S,1.)))
        return np.array(endpoints)*S-TABLE,np.array(rise)
    zz,rise=ruled(skin)
    z0,r0=ruled(prev)
    for s in (-1,1):
        out=[]
        for m in bare:
            thickness=[]
            for y in sample:
                a,b=trimesh.intersections.mesh_plane(m,[0,1,0],[0,s*y,0]).transpose(1,0,2)
                end=skin.row(y/S)[2]*S
                j=(np.maximum(a[:,0],b[:,0])>=end-1.00002)&(np.minimum(a[:,0],b[:,0])<=end+.00002)
                a,b=a[j],b[j]
                dx=b[:,0]-a[:,0]
                t=np.divide(np.array([[end-1.],[end]])-a[:,0],dx,where=dx!=0.,
                            out=np.zeros((2,len(dx))))
                t[1,dx==0]=1.
                inside=a[:,2]+(b[:,2]-a[:,2])*np.clip(t,0.,1.)
                assert inside.size>0,(y,end)
                thickness.append(np.ptp(inside))
            out.append(np.array(thickness))
        old,actual,bad,prior,heel,strip=out
        limits=lambda q:np.max(abs(q-old))<=.10
        peak=np.argmax(abs(actual-old))
        check(f"G-TE {s}",limits(actual) and max(rise)<=9,any(map(limits,(bad,prior,heel,strip))) or max(r0)<=9,
              f"last 1 mm Δ {actual[peak]-old[peak]:.6f} Y{sample[peak]} X{skin.row(sample[peak]/S)[2]*S:.4f}; "
              f"max rise {max(rise):.5f}° Y{sample[np.argmax(rise)]}, b28 at Y25 {bad[0]:.6f} vs {old[0]:.6f}; "
              f"F1 at 40 {(prior-old)[sample==40][0]:.5f} rise {max(r0):.4f}, F1b {max(abs(heel-old)):.6f}, "
              f"F1c {max(abs(strip-old)):.6f}")
        # Endpoint law is checked on both skins and at the actual generator
        # rows. Canoe ends are separate structures, not the wing's Z_TE.
        def loft(sk):
            return np.array([np.interp(sample,[r[0]*S for r in sk.rows],
                                [(sk.root_skin(r[2],r[0],1.,face)+sk.phi(s*r[0],1.,face))*S-TABLE for r in sk.rows])
                             for face in ("lower","upper")]).T
        meas=loft(skin)
        steps=np.diff(np.c_[zz,meas],axis=0)
        neg=np.diff(np.c_[z0,loft(prev)],axis=0)
        check(f"G-TE-MONO {s}",steps.min()>=-.005,neg.min()>=-.005,
              f"min step lo/hi analytic and loft {steps.min(0).round(7)} Y{sample[steps.min(1).argmin()]}; F1 {neg.min():.6f}")
        np.savetxt(new/f"te{s}.csv",np.c_[sample,old,actual,bad,prior,rise,zz,meas],delimiter=",",
                   header="Y,old,actual,b28,F1,analytic_deg,lo,hi,lo_row,hi_row")


def profile(new,build,skin):
    neg=build/"installed1"
    ea,ep,en=map(edges,(new,OLD,neg))
    for s in (-1,1):
        def b1(e):
            a=outline(e,s*targets[:,0])[:,0]
            err=a-targets[:,1]
            grid=np.unique(np.r_[np.arange(25,66.01,.25),P28[:,0]])
            d=outline(e,s*grid)[:,0]-np.interp(grid,*P28.T)
            rms=np.sqrt(np.mean(d*d))
            h=a[2]-7.
            good=np.all(err>=-targets[:,2]) and np.all(err<=np.where(targets[:,0]==60,.70,targets[:,2]))
            return good and abs(h-13.38)<=.30 and abs(h/6.28-2.14)<=.10 and rms<=.40,a,h,h/6.28,rms
        ok,arr,h,ratio,rms=b1(ea)
        ctl=b1(ep)
        frozen=b1(edges(build/"c33-f1/installed"))
        heel=b1(edges(build/"c33-f1b/installed"))
        strip=b1(edges(build/"c33-f1c/installed"))
        def guard(q):
            return np.max(abs(q[1]-frozen[1]))<=.02 and q[4]<=.34 and abs(q[2]-13.384)<=.02
        check(f"G-B1 {s}",ok and guard((ok,arr,h,ratio,rms)),ctl[0] or any(map(guard,(ctl,heel,strip))),
              f"lower {arr.round(5)}; strut {h:.5f}, ratio {ratio:.5f}, RMS {rms:.6f}; old {ctl[2]:.5f}, "
              f"max station Δ to F1 {max(abs(arr-frozen[1])):.7f}, F1b {max(abs(heel[1]-frozen[1])):.7f}, "
              f"F1c {max(abs(strip[1]-frozen[1])):.7f}")
        root(OLD,new,neg,s,check,prior=build/"b18")
        j=np.r_[21.02,np.arange(21.5,66.01,.5)]
        def upper(e):
            z=outline(e,j*s)[:,1]
            deg=slopes(j,z)
            target=np.array([skin.crown(y)+skin.pinned(y)[0] for y in j])
            target[[0,-1]]=[30.72,34.85]
            err=max(abs(z-target))
            return deg[0]>=0 and deg[1]<=7.5 and deg[2]<=4 and err<=.15,deg,err
        a,b=map(upper,(ea,en))
        check(f"S02 {s}",a[0],b[0],f"slope min/max/bend {a[1]}, Δ {a[2]:.5f}; installed1 {b[1]}, Δ {b[2]:.5f}")
        def lip(e):
            y=np.arange(740,861)/20.
            z=outline(e,s*y)[:,0]
            base=outline(e[(rim(e)>.50).all(1)],s*y)[:,0]
            h=max(abs(z-base))
            deg=max(abs(slopes(y,z)[:2]))
            return h<=.10 and deg<=20,h,deg
        a,b=map(lip,(ea,en))
        check(f"S03 {s}",a[0],b[0],f"lip/angle {a[1]:.6f}/{a[2]:.4f}; installed1 {b[1]:.6f}/{b[2]:.4f}")


if __name__=="__main__":
    native,new,build=map(Path,sys.argv[1:4])
    skin=from_json(native/"skin.json")
    tests=sys.argv[4:] or ["under","lamps","te","profile","chin","convex"]
    for name in tests:
        lines.clear()
        globals()[name](new,build,skin)
        (new/f"{name}.txt").write_text("\n".join(lines)+"\n")
    assert all("PASS / NEGATIVE CONTROL OK" in row for name in tests for row in (new/f"{name}.txt").read_text().splitlines() if row.startswith("GATE "))
