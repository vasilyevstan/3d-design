"""Actual post-colour rays vs the fixed AC-qualified surface; no render normals.
Records every sight line and its classification. The upper cavity is not an
allowed aperture and is independently searched for even between grid lines."""
import sys,math
from pathlib import Path
import numpy as np
import shapely as sh
from c2r_crown import Mesh,bed2fs,read,ref,write
from c3_refine import Surface
from c3_oml import Surface as Parent
from c3_source_check import pitches,peak
from scipy.signal import find_peaks
from scipy.spatial import cKDTree
def surf(p):
    d=read(p)
    if "h3_source" in d:
        from c3_h3_source import Surface as H3
        return H3(p)
    if "h2_source" in d:
        from c3_h2_source import Surface as H2
        return H2(p)
    if "fixed_grid" in d:
        from c3_skin_grid import Surface as Updated
        return Updated(p)
    if "span" in d:
        from c3_span import Surface as Updated
        return Updated(p)
    return (Surface if "correction" in d else Parent)(p)
def source_hits(s,x,k,b):
    """Intersect the continuous source by angular bracketing then bisection;
    where the canoe returns twice choose the actual outermost branch."""
    x=np.asarray(x);b=np.broadcast_to(b,x.shape);a=np.linspace(0,np.pi,65);j=2 if k==0 else 1;dim=1 if k==0 else 2
    P=s.sample(x[:,None],a);v=P[:,:,j]-b[:,None];i,h=np.where((v[:,:-1]*v[:,1:]<=0))
    out=np.full(len(x),np.nan)
    if not len(i):return out
    l=a[h];r=a[h+1];fl=v[i,h]
    for _ in range(25):
        m=(l+r)/2;y=s.sample(x[i],m)[:,j]-b[i];neg=fl*y<=0;r=np.where(neg,m,r);l=np.where(neg,l,m);fl=np.where(neg,fl,y)
    z=s.sample(x[i],(l+r)/2)[:,dim];tmp=np.full(len(x),-np.inf)
    np.maximum.at(tmp,i,z if k>=0 else -z);out[np.isfinite(tmp)]=tmp[np.isfinite(tmp)]
    return out
def scope(f):
    w=read(f["windows_doors"][0]);doors=sh.union_all([sh.Polygon(d["outer"],[d["inner"]]).buffer(.15) for d in w["doors"] if d["side"]==1])
    panes=sh.union_all([sh.Polygon(p).buffer(.15) for p in (read(Path(__file__).with_name("r10_sections.json"))["pane2_xz"],read(Path(__file__).with_name("r10_sections.json"))["pane3_xz"])])
    return doors,panes,sh.Polygon(w["pane1_yz"]).buffer(.15)
def classify(p,sg,slot,seen,expected,regs):
    x,y,z=p.T;doors,panes,front=regs;state=np.full(len(p),0,"i1")
    vv=np.isfinite(p).all(1);idx=np.flatnonzero(vv)
    if len(idx):
        v=p[idx];side=sh.points(v[:,[0,2]]);sidepane=(abs(v[:,1])>1.5)&sh.intersects(panes,side)
        edge=sh.intersects(doors,side)|sidepane|((v[:,0]<10)&sh.intersects(front,sh.points(abs(v[:,1]),v[:,2])))
        state[idx[edge]]=1
    state[(slot==3)|(slot==4)]=2
    # Only the actual chin opening/cavity, never the missing upper skin.
    state[(x>=1.88999)&(x<=24)&(abs(y)<=4.65)&(z<13.75)&(abs(y)<1e-5)]=1
    state[~np.isfinite(expected)]=2;state[np.isfinite(expected)&~seen]=3
    return state
def physical(z,lay,sg,packed=False):
    tag="R" if sg>0 else "L";name="Fuselage-"+tag;tt=[];owner=[]
    for sl in (1,2,3,4):
        k=name+f" | AMS {sl}";v=z[k+"|v"].astype(float);f=z[k+"|f"]
        if packed:v=bed2fs(v,np.array(lay[name]["offset"]),sg)
        tt.append(v[f]);owner.extend([sl]*len(f))
    return Mesh(np.vstack(tt),name),np.array(owner)
def actual(m,slots,x,k,b,sg):
    base=np.array([0,40*sg,b]) if k==0 else np.array([0,b*sg,90*k])
    v=np.tile(base.astype(float),(len(x),1));v[:,0]=x;e=v.copy();axis=1 if k==0 else 2;e[:,axis]*=-1
    fr,i=m.rays(v,e);p=v+(e-v)*fr[:,None];p[i<0,1:]=np.nan
    return p[:,axis]*(sg if k==0 else k),p,np.where(i<0,0,slots[i]),i
def turn(y,h,step=.05):
    g=np.degrees(np.arctan2(y[h:]-y[:-h],h*step));return g[h:]-g[:-h]
def main(o,sn,gname):
    G=o/gname;out=G/"tracks";out.mkdir(exist_ok=False);L=read(o/"inputs.json");f=read(L["frozen"][0]);reg=scope(f);l=read(f["layout"][0])["groups"]
    t=read(L["reviews"]["base/probe.json"][0]);s=surf(o/sn/"spline.json")
    # A Blender float32 ±90° object matrix opens a ~0.00004 display seam.
    # Keep it as a discrepancy. On the manufactured halves use their actual
    # reopened bed vertices and the registered inverse ±90° placement.
    z=np.load(G/"roundtrip/changed-native-bed.npz")
    tracks=t["tracks"]+[["cheek13",0,13,.1,6],["side13",0,13,12,24],["fair",0,9.5,45,139],["keel0",-1,0.,100,193],
        ["keel3",-1,3.,100,193],["belt15",0,15,4,175],["belt22.7",0,22.7,4,175],["brow1",1,1.,2,13]]
    prev=np.load(L["reviews"]["base/traces.npz"][0]);rows={};ra={};bp={}
    for sg,h in ((-1,"L"),(1,"R")):
        m,slots=physical(z,l,sg,True)
        for n,k,b,lo,hi in tracks:
            x=np.arange(round(lo*20),round(hi*20)+1)/20;yy=source_hits(s,x,k,b);v,p,sl,ids=actual(m,slots,x,k,b,sg)
            st=classify(p,sg,sl,ids>=0,yy,reg);key=h+"-"+n;ra[key]=np.c_[x,yy,v,sl,st]
            row=rows[key]=dict(rays=len(x),classification=np.bincount(st,minlength=4),gauges={})
            for step in (1,5):
                resid=turn(v,step)-turn(yy,step);ok=(np.convolve((st!=0).astype(int),np.ones(2*step+1),"valid")==0)&np.isfinite(resid)
                xx=x[step:-step];bval=None
                if key in prev:
                    old=prev[key][:,1];oldres=turn(old,step)-turn(yy,step);want=ok&np.isfinite(oldres)
                    if want.any():bval=peak(xx[want],oldres[want])
                row["gauges"][str(step*.05)]=dict(scored=int(ok.sum()),worst=peak(xx[ok],resid[ok]) if ok.any() else None,
                    failed=int(np.sum(ok&(abs(resid)>.3))) if step==5 else None,parent_same_grid=bval)
            if n=="brow":
                d=np.load(o/"c3/traces.npz");ac=np.interp(x,d["x"],d["t"]);pitch=pitches(x,v,.25);pa=pitches(x,ac,.25)
                a=(x>=4)&(x<=8.25);b0=(x>=4.5)&(x<=8.25)
                bp[h]=dict(max_pitch_error=peak(x[a],(pitch-pa)[a]),peak_rise=float(pitch[(x>=6)&(x<=7.25)].max()),at_725=float(np.interp(7.25,x,pitch)),
                    minima=[len(find_peaks(-t[b0],prominence=.5)[0]) for t in (pitch,pa)],at_675=np.interp(6.75,x,[*pitch]),ac_675=np.interp(6.75,x,pa))
    with (out/"all-rays.npz").open("xb") as h:np.savez_compressed(h,**ra)
    write(out/"tracks.json",dict(source=ref(o/sn/"spline.json"),physical=ref(G/"roundtrip/reopened.json"),rows=rows,brow=bp,
        classifications=["clear skin","registered feature or legal aperture","occluded/no pressure-body homologue","unintended miss"],gauge_limit=.30,
        mixed_control=ref(*L["reviews"]["base/ranges.json"])))
    print("C3 fixed tracks",[(n,v["gauges"]["0.25"]["worst"]) for n,v in rows.items() if n.startswith("R-")],"BROW",bp["R"],flush=True)

def grid(m,s,sg,dx=0.,dz=0.,step=.005):
    x=np.arange(1.8+dx,3.000001,step);zz=np.arange(14.6+dz,15.450001,step);X,Z=np.meshgrid(x,zz);X=X.ravel();Z=Z.ravel()
    # Direct analytic right-side ordinate (before the fairing); the inverse
    # for the lobe is exact in this band, including h=0 transition.
    from c3_oml import width
    t,b,w=s.params(X);h=(Z-b)/(t-b)-s.hc;c=h/np.where(h>=0,1-s.hc,s.hc);target=w*width(c,s.nu)
    a=np.c_[X,np.full(len(X),30.*sg),Z];end=a.copy();end[:,1]*=-1;fr,i=m.rays(a,end);yy=sg*(a[:,1]+fr*(end[:,1]-a[:,1]))
    err=yy-target;good=i>=0;peakidx=np.argmax(np.where(good,abs(err),-np.inf));return dict(rays=len(X),no_hit=int((~good).sum()),
        failures=int(np.sum(~good|(abs(err)>.01))),worst_error_mm=err[peakidx],location=[X[peakidx],Z[peakidx]],outer_min=yy[good].min())
def clip3(p,j,v,sg):
    res=[]
    for a,b in zip(p,np.roll(p,-1,axis=0)):
        la,lb=sg*(a[j]-v),sg*(b[j]-v)
        if la>=0:res.append(a)
        if la*lb<0:res.append(a+la/(la-lb)*(b-a))
    return np.array(res)
def ap(o,sn,gname):
    G=o/gname;L=read(o/"inputs.json");f=read(L["frozen"][0]);l=read(f["layout"][0])["groups"];s=surf(o/sn/"spline.json")
    z=np.load(G/"roundtrip/changed-native-bed.npz");P=np.load(G/"active-reservation.npz");inner=Mesh(P["v"][P["f"]],"actual reservation");old=np.load(Path(L["blend"][0]).parent/"reopened/native-fs.npz");rows={}
    for sg,h in ((-1,"L"),(1,"R")):
        m,slots=physical(z,l,sg,True);m0,_=physical(old,l,sg)
        a=[grid(m,s,sg),grid(m,s,sg,.0021,.0013)];w=[]
        for x,zz in ((1.90,14.720),(1.90,14.721),(2.20,15.30256),(2.745,15.337),(2.20,15.350)):
            u=np.array([[x,sg*20.,zz]]);v=u.copy();v[:,1]*=-1
            w.append([x,zz,*[None if ids[0]<0 else (u[0,1]+fr[0]*(v[0,1]-u[0,1])) for T in (m0,m) for fr,ids in [T.rays(u,v)]]])
        tr=m.t[(m.lo[:,0]<=3)&(m.hi[:,0]>=1.8)&(m.lo[:,2]<=15.45)&(m.hi[:,2]>=14.6)&(sg*m.n[:,1]>.05)&(abs(m.t[:,:,1]).max(1)>1.2)]
        tt=[]
        for tri in tr:
            p=tri
            for j,v,sign in ((0,1.8,1),(0,3,-1),(2,14.6,1),(2,15.45,-1)):
                if len(p)<3:break
                p=clip3(p,j,v,sign)
            if len(p)>2:tt.extend([[p[0],p[k],p[k+1]] for k in range(1,len(p)-1)])
        if not tt:raise ValueError("unscored upper wall")
        oc=Mesh(tt,"actual guarded skin");dist=oc.distance(inner,5)
        # Original coverage, not just the narrow rectangular strip: all
        # homologous side rays and vertical crown rays, non-hits classified.
        X,Z=np.meshgrid(np.arange(1.,5.0001,.05),np.arange(14.,17.0001,.05));X=X.ravel();Z=Z.ravel()
        from c3_oml import width
        T,B,W=s.params(X);hh=(Z-B)/(T-B)-s.hc;cc=hh/np.where(hh>=0,1-s.hc,s.hc);target=W*width(cc,s.nu);observed=abs(cc)<1
        a0=np.c_[X,np.full(len(X),sg*20),Z];b0=a0.copy();b0[:,1]*=-1;fr,idx=m.rays(a0,b0);ay=20-40*fr
        use=observed&(idx>=0);e=abs(ay-target);j=np.flatnonzero(use)[np.argmax(e[use])]
        vx,vy=np.meshgrid(np.arange(1.,5.001,.05),np.arange(.01,3.4,.05));vx=vx.ravel();vy=vy.ravel();tz=source_hits(s,vx,1,vy)
        o0=np.c_[vx,sg*vy,vx*0+25];b0=o0.copy();b0[:,2]=-2;fr,ii=m.rays(o0,b0);ev=25-27*fr-tz
        use=np.isfinite(tz)&(tz>=14)&(tz<=17);wz=np.flatnonzero(use)[np.argmax(abs(ev[use]))]
        rows[h]=dict(grid=a,actual_witness=w,guard_surface_triangles=len(tt),thickness_lower=dist,
            broad_side_coverage=dict(rays=int(observed.sum()),misses=int(np.sum(observed&(idx<0))),failed=int(np.sum(observed&((idx<0)|(e>.01)))),
                worst=[X[j],Z[j],float(e[j])]),broad_vertical=dict(rays=int(use.sum()),failed=int(np.sum(use&((ii<0)|(abs(ev)>.01)))),worst=[vx[wz],vy[wz],ev[wz]]))
        if w[0][2] is not None or w[1][2] is not None or w[-1][2] is None:raise ValueError("old through-hole/control registration was lost")
    write(G/"aperture.json",dict(rows=rows,limit_wall=.60,limit_ordinate=.01,old_filled_clash=21.153,
        method="triangle distance between entire clipped actual exterior patch and full active reservation; dense and shifted grids separately"))
    print("G-AP",[(h,[(x["failures"],x["worst_error_mm"]) for x in v["grid"]],v["thickness_lower"]["mm"],v["broad_side_coverage"]["failed"]) for h,v in rows.items()],
       "NEGATIVE CONTROL OK old zero skin X1.90/Z14.720 and off grid 14.721",flush=True)
if __name__=="__main__":
    mode,o,s,g=sys.argv[1:];{"tracks":main,"ap":ap}[mode](Path(o).resolve(),s,g)
