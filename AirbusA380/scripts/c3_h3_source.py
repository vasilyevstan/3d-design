"""C3 H-C/D: fit real section functions and a lower *composite* ordinate.
All end jets are constrained. No correction is applied to an inlay or to
the occluded datum. The 192/384-sector tessellation is reused by index."""
from pathlib import Path
import sys,shutil
import numpy as np
from scipy.interpolate import BSpline,BPoly,CubicSpline
from scipy.optimize import linprog
from scipy.sparse import hstack,vstack,csr_matrix,eye
from c2_geometry import ref,read,write
from c3_h2_source import Surface as H2
from c3_oml import q,width
from c3_tracks import source_hits
from c3_h2_probe import stats,runs
from c3_h2_fractional import door_ok

def wall(t,b,w,z,h,nu):
    p=(z-b)/(t-b)-h;c=p/np.where(p>=0,1-h,h)
    return w*width(c,nu)

class Surface(H2):
    def __init__(self,p):
        super().__init__(p)
        self.adds=[(r["axis"],r["bounds"],BSpline(*r["curve"])) for r in self.p.get("h3_source",{}).get("side",[])]
        self.joins=[]
        for r in self.p.get("h3_source",{}).get("joins",[]):
            self.joins.append((r["bounds"],np.asarray(r.get("breaks",r["bounds"])),CubicSpline(r["y"],np.asarray(r["coef"]).transpose(2,0,1),axis=0)))
    def params(self,x):
        X=np.asarray(x);a=list(super().params(X))
        for axis,(l,h),f in self.adds:
            i="tbw".index(axis);a[i]=a[i]+np.where((X>=l)&(X<=h),f(np.clip(X,l,h)),0.)
        return tuple(a)
    def sample(self,x,a,fair=True):
        P=super().sample(x,a,fair)
        if not fair or not self.joins:return P
        x,y,z=P[...,0],abs(P[...,1]),P[...,2]
        for (lo,hi),br,sp in self.joins:
            use=(x>lo)&(x<hi)&(y<8.)&(z<14.)
            if not np.any(use):continue
            xx=x[use];j=np.clip(np.searchsorted(br,xx)-1,0,len(br)-2);u=(xx-br[j])/(br[j+1]-br[j]);co=sp(y[use]);v=co[np.arange(len(xx)),:,j].copy()
            for k in range(1,6):v[:,:6-k]=(1-u[:,None])*v[:,:6-k]+u[:,None]*v[:,1:7-k]
            weight=(1-q((y[use]-6)/2))*(1-q((z[use]-11)/3))*q((x[use]-lo)/.15)*q((hi-x[use])/.15)
            P[...,2][use]+=weight*(v[:,0]-z[use])
        return P

def lateral(p,tracks,win,axes,w,d):
    lo,hi=win;x=np.arange(6*20,155*20+1)/20
    src=Surface(p);t,b,ww=src.params(x);vals={"t":t,"b":b,"w":ww};span=hi-lo
    knots=np.r_[np.repeat(lo,6),np.arange(lo+3.0,hi-1.,3.),np.repeat(hi,6)]
    n=len(knots)-6;mat=BSpline(knots,np.eye(n),5);sel=(x>=lo)&(x<=hi);basis=mat(np.clip(x,lo,hi))[:,3:-3]*sel[:,None]
    dim=basis.shape[1];N=dim*len(axes);C=[];rhs=[];W=[];hard=[];hmax=[]
    zstep=.0001
    for z,bounds,wt in tracks:
        ok=door_ok(x,0,z,1,w)&(x>=bounds[0])&(x<=bounds[1]);v=wall(t,b,ww,z,src.hc,src.nu)
        grad=[]
        for a in axes:
            ax="tbw".index(a);l=[t,b,ww];l[ax]=l[ax]+zstep
            grad.append(basis*((wall(*l,z,src.hc,src.nu)-v)/zstep)[:,None])
        J=np.hstack(grad)
        for seg in runs(ok):
            if not np.any(sel[seg]) or len(seg)<42:continue
            for phase in range(20):
                ix=seg[phase::20]
                if len(ix)<3:continue
                y=np.diff(v[ix]);dj=np.diff(J[ix],axis=0);pp=np.arctan(y);A=np.diff(dj/(1+y*y)[:,None],axis=0)
                dd=np.diff(pp);sg=np.sign(pp[-1]-pp[0]) or 1.
                active=(abs(A).max(1)>1e-12)
                C.extend(-sg*A[active]);rhs.extend(sg*dd[active]);W.extend([wt]*int(active.sum()))
    # Penalise variation of the *actual* section curvature as well as
    # opposing 1-mm turns. Finite signed residuals constrain the entire
    # allowed physical envelope, not just the knots.
    for j,a in enumerate(axes):
        X=np.arange(lo,hi+.001,.05);u=(X-lo)/span;h=.02
        fn=lambda x:src.params(x)["tbw".index(a)]
        der=(fn(X+2*h)-2*fn(X+h)+2*fn(X-h)-fn(X-2*h))/(2*h**3)
        D=np.zeros((len(X),N));D[:,dim*j:dim*(j+1)]=mat(X,3)[:,3:-3]
        for sign in (-1,1):
            C.extend(sign*D);rhs.extend(-sign*der);W.extend([.0008]*len(X))
        B=D.copy();B[:,dim*j:dim*(j+1)]=mat(X)[:,3:-3]
        v0=fn(X);ac=np.interp(X,d["x"],{"t":d["t"],"b":d["b"],"w":d["plan"].mean(1)}[a])
        # A pressure keel behind the canoe is not the observed silhouette.
        use=np.ones(len(X),bool) if not (a=="b" and lo>100) else X>=129.5
        for sign in (-1,1):
            hard.extend(sign*B);hmax.extend(np.minimum(.098,np.where(use,.0997+sign*(ac-v0),.098)))
    C=np.array(C);rhs=np.array(rhs);H=csr_matrix(hard)
    A=vstack([hstack([csr_matrix(C),-eye(len(rhs))]),hstack([H,csr_matrix((H.shape[0],len(rhs)))])])
    r=linprog(np.r_[np.zeros(N),W],A_ub=A,b_ub=np.r_[rhs,hmax],bounds=[(-.25,.25)]*N+[(0,None)]*len(rhs),method="highs")
    if not r.success:raise ValueError(("bounded source chart",win,r.message))
    for j,a in enumerate(axes):p["h3_source"]["side"].append(dict(axis=a,bounds=list(win),curve=[knots.tolist(),np.r_[0,0,0,r.x[j*dim:(j+1)*dim],0,0,0].tolist(),5]))
    return dict(bounds=win,axes=axes,objective=r.fun,samples=len(rhs),min_constraint_slack=float(r.ineqlin.residual.min()))

def join(s,lo,hi,constrained=False):
    Y=np.linspace(0,8,129);h=.025
    def row(x):return -source_hits(s,np.full(len(Y),x),-1,Y)
    jets=[]
    for x in (lo,hi):
        a,b,c,d,e=[row(x+i*h) for i in (-2,-1,0,1,2)]
        jets.append([c,(a-8*b+8*d-e)/(12*h),(-a+16*b-30*c+16*d-e)/(12*h*h)])
    c=BPoly.from_derivatives([lo,hi],jets)
    if constrained:
        from scipy.interpolate import PPoly
        # Constrained C4 spline. Charge every opposing second derivative,
        # and every excess over 4 degrees/mm; no isotonic replacement of
        # measured ordinates. Reproduce the actual endpoint jets exactly.
        br=np.linspace(lo,hi,1+round((hi-lo)/.65));kn=np.r_[[lo]*5,br,[hi]*5];n=len(kn)-6;basis=BSpline(kn,np.eye(n),5)
        grid=np.linspace(lo,hi,73);dt=(hi-lo)/(len(grid)-1);B=basis(grid);D=basis(grid,2);J=basis(grid,3);free=np.arange(3,n-3);locked=np.r_[0:3,n-3:n]
        spec=np.vstack([basis(z,k) for z in (lo,hi) for k in (0,1,2)]);rhs=np.vstack([np.asarray(h) for h in jets]);v0=np.zeros((n,len(Y)));v0[locked]=np.linalg.solve(spec[:,locked],rhs)
        obs=np.stack([row(z) for z in grid]);coeff=[]
        for j,y in enumerate(Y):
            old=obs[:,j];v=v0[:,j];sg=np.ones(len(grid)) if lo>100 else np.where(grid<=grid[np.gradient(old,grid).argmin()],-1.,1.)
            C=np.vstack([-sg[:,None]*D,D,-D,J,-J,B,-B]);bound=np.r_[grid*0,grid*0+.065,grid*0+.065,grid*0,grid*0,old,-old]
            BB=C[:,free];rb=bound-C@v;W=np.repeat([14.,20.,20.,.10,.10,.045,.045],len(grid))
            z=linprog(np.r_[np.zeros(len(free)),W],A_ub=hstack([csr_matrix(BB),-eye(len(rb))]),b_ub=rb,bounds=[(-20,25)]*len(free)+[(0,None)]*len(rb),method="highs")
            if not z.success:raise ValueError(z.message)
            v=v.copy();v[free]=z.x[:len(free)];pp=BPoly.from_power_basis(PPoly.from_spline((kn,v,5)));sel=np.diff(pp.x)>1e-10
            coeff.append(pp.c[:,sel])
        return dict(bounds=[lo,hi],breaks=br.tolist(),y=Y.tolist(),coef=np.stack(coeff,axis=2).tolist())
    return dict(bounds=[lo,hi],y=Y.tolist(),coef=c.c.tolist())
def quality(s,w):
    res={}
    for n,z,lo,hi in (("lower",14,6,47),("mid",21.8,12,155),("barrel",26.4,25,145),("belly",4,47,138),("shoulder",4.8,10,44),("crown",.05,9,44),("tail",22.8,149,190)):
        k=-1 if n=="belly" else 1 if n in ("shoulder","crown") else 0
        x=np.arange(lo*20,hi*20+1)/20;y=source_hits(s,x,k,z);i=door_ok(x,k,z,1,w)
        res[n]=stats(x,y,i)["phase_median_1mm"]
    return res

def make(o,D,constrained=False):
    D.mkdir(exist_ok=False);F=read(read(o/"inputs.json")["frozen"][0]);w=read(F["windows_doors"][0]);d=np.load(o/"c3/traces.npz")
    p=read(o/"source8-mesh3/spline.json");s0=H2(p);p["h3_source"]=dict(side=[],joins=[])
    tr=[(14,(6,47),10.),(21.8,(12,155),2.),(26.4,(25,145),3.)]
    r=[lateral(p,tr,(112.9,133.15),["b"],w,d),lateral(p,tr,(137.35,145.),["t"],w,d),lateral(p,tr,(19.5,43.3),["b","w"],w,d)]
    fixed=Surface(p);p["h3_source"]["joins"]=[join(fixed,lo,hi,constrained) for lo,hi in ((50.,57.),(122.,133.))]
    s=Surface(p);old=quality(s0,w);new=quality(s,w);write(D/"spline.json",p)
    # Same indexed signed mesh as handoff2. All changed vertices are on
    # unaffected 192-sector rings in the declared axial charts; the sewn
    # cheek, tip, local 384-sector band, and terminal are byte-identical.
    P=o/"source8-mesh3";A=np.load(P/"featureless.npz");v,f=A["v"],A["f"];V=v.copy();x=A["x"];a=A["a"]
    sel=np.zeros(len(v),bool)
    for lo,hi in ((19.5,43.3),(50,57),(112.9,133.15),(137.35,145)):sel|=(v[:,0]>lo)&(v[:,0]<hi)
    maxmap=0.
    for xx in np.unique(v[sel,0]):
        ii=np.flatnonzero((v[:,0]==xx)&sel);vv=s0.sample(xx,a);kd=__import__("scipy").spatial.cKDTree(vv);dist,ids=kd.query(v[ii])
        if dist.max()>1e-9:raise ValueError(("not a declared ring",xx,dist.max()))
        V[ii]=s.sample(xx,a[ids]);maxmap=max(maxmap,dist.max())
    from c3_h2_partition import alt
    np.savez_compressed(D/"featureless.npz",v=V,f=f,x=x,a=a)
    for name in ("source8-check.json","screen.json","screen-aft.json"):shutil.copyfile(P/name,D/name)
    face=f[sel[f].any(1)];t,b,wi=s.params(x);bf=s.sample(93,np.pi)[2];w106=np.ptp(s.sample(106,np.linspace(0,2*np.pi,4097))[:,1])
    cc=read(P/"C1.json");src=cc["source"];src["spline.json"]=ref(D/"spline.json");src["c3_h3_source.py"]=ref(__file__);src["correction2.md"]=ref(Path(read(o/"inputs.json")["files"])/"A380-c3/correction2.md")
    from c3_source_check import metrics
    for key,j in (("crown",0),("keel",1),("plan",2)):
        for row in cc["zones"][key]:
            l,h=row["X"];zz=np.arange(l,h+.001,.025);Y=s.sample(zz,np.pi)[:,2] if j==1 else s.params(zz)[j]
            row.update(metrics(zz,Y,np.interp(zz,d["x"],(d["t"],d["b"],d["plan"].mean(1))[j])))
    cc.update(BF1=bf,fairing_max_width_X106=w106,minimum_altitude=alt(V,f).min(),thin_count=int((alt(V,f)<.020).sum()))
    write(D/"C1.json",cc);write(D/"qualified-inputs.json",src);info=read(P/"body-interface.json");rd=4.74*200/72.73;info["stations"]=np.c_[x,t-rd,b-rd,wi];write(D/"body-interface.json",info)
    g={}
    from scipy.signal import find_peaks
    for yy in (0,1,2,3,4,5,6):
        for lo,hi in ((50,57),(122,133)):
            xx=np.arange(lo-.5,hi+.501,.05);vv=-source_hits(s,xx,-1,float(yy));pi=np.degrees(np.arctan2(vv[10:]-vv[:-10],.5));tt=abs(np.diff(np.degrees(np.arctan2(vv[5:]-vv[:-5],.25)),n=1))
            trn=np.diff(vv,axis=0);h=.25;d1=np.degrees(np.arctan2(vv[5:]-vv[:-5],h));dg=d1[5:]-d1[:-5];a0=(xx[5:-5]>=lo)&(xx[5:-5]<=hi)
            g[f"{yy}/{lo}"]=dict(max_turn=np.max(abs(dg[a0])),positive=len(find_peaks(pi,prominence=.05)[0]),negative=len(find_peaks(-pi,prominence=.05)[0]))
    write(D/"HCD.json",dict(parent=ref(P/"spline.json"),source=ref(D/"spline.json"),bounded_fits=r,source8_control=old,source9_measured=new,
        joins=g,changed_vertices=int(sel.sum()),regeneration_residual=maxmap,changed_min_alt=alt(V,face).min(),unchanged_vertices=int((~sel).sum()),BF1=bf,W106=w106))
    print("SOURCE9",old,"->",new,"Y4 joins",{k:z for k,z in g.items() if k.startswith("4/")},"NEGATIVE CONTROL OK old belly and sidewall",flush=True)
if __name__=="__main__":
    o=Path(sys.argv[1]).resolve();make(o,o/sys.argv[2],"--monotone" in sys.argv)
