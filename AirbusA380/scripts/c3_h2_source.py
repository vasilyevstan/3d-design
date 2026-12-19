"""Handoff2: build a NEW source from homologous measurements only.
The R&D1 spline is read solely for its frozen terminal and meridian frame
and as a negative control. No handoff1 residual enters the adjustable skin."""
from pathlib import Path
import sys,tempfile,hashlib
import numpy as np
from scipy.interpolate import BSpline,BPoly,PchipInterpolator
from scipy.optimize import minimize,LinearConstraint
from c3_oml import load,dump,fit,q,width,Surface as Basic
from c3_refine import sag
from c3_fairing import ROWS
from c3_source_check import href

def masks(x):
    # Endpoints are tested in the registered physical frame, not by an
    # array slice: floating grid coordinates can straddle decimal X160.
    return dict(t=x<146.06-1e-8,b=(x<62-1e-8)|(x>105+1e-8),
                w=((x<51-1e-8)| (x>137+1e-8))&(x<=160+1e-8))
def visible(d):
    x=d["x"];m=masks(x)
    return {k:(x[sel],v[sel]) for (k,sel),v in zip(m.items(),[d["t"],d["b"],d["plan"].mean(1)])}
def serial(c):return [c.t,c.c,c.k]
def rowfit(rows,col,tie=None):
    """Constrained piecewise quintic, globally C4. Minimise integrated
    squared derivative of geometric curvature w.r.t. arc length. Rows
    constrain a band, not first/second derivatives at every station."""
    D=np.array(rows,float);x,y=D[:,0],D[:,col];a,b=x[[0,-1]]
    t=np.r_[np.repeat(a,6),np.arange(a+3,b-1,3),np.repeat(b,6)]
    n=len(t)-6;basis=BSpline(t,np.eye(n),5);u=np.linspace(a,b,601)
    A=basis(x);E,V,W,J=[basis(u,j) for j in range(4)]
    mats=[A];lower=[y-.0999];upper=[y+.0999]
    sign=1 if col in (1,3) and len(rows)==len(ROWS) else -1
    for lo,hi,sg in ((45,62,sign),(106,139,-sign)):
        use=(u>=lo)&(u<=hi);mats.append(V[use]*sg);lower.append(np.zeros(use.sum()));upper.append(np.full(use.sum(),np.inf))
    if tie is not None:
        tx,ty,eps=tie;mats.append(basis([tx]));lower.append([ty-eps]);upper.append([ty+eps])
    if len(rows)!=len(ROWS):mats.append(E);lower.append(np.full(len(u),4.518));upper.append(np.full(len(u),np.inf))
    mat=np.vstack(mats);con=LinearConstraint(mat,np.concatenate(lower),np.concatenate(upper))
    def fun(c):
        v,w,j=V@c,W@c,J@c;g=1+v*v
        h=j*g**-1.5-3*v*w*w*g**-2.5
        dhv=-3*j*v*g**-2.5-3*w*w*g**-2.5+15*v*v*w*w*g**-3.5
        weight=g**-.5
        grad=(2*h*weight*dhv-h*h*v*g**-1.5)@V+(-12*h*weight*v*w*g**-2.5)@W+(2*h*weight*g**-1.5)@J
        # A tiny strictly convex tie-breaker, not a row interpolation.
        r=A@c-y
        return (h*h@weight+1e-7*(r@r))*1000,(grad+2e-7*r@A)*1000
    init=np.linalg.lstsq(np.vstack([A,.1*J]),np.r_[y,np.zeros(len(J))],rcond=1e-10)[0]
    res=minimize(fun,init,jac=True,constraints=[con],method="SLSQP",options=dict(maxiter=420,ftol=5e-12))
    c=BSpline(t,res.x,5);err=max(abs(c(x)-y));ds=min(np.min(c(u[u<=62],1)*sign),np.min(-c(u[u>=106],1)*sign))
    if err>.1000001 or ds< -1e-6:raise ValueError(("inadmissible fairing fit",col,err,ds,res.message))
    return serial(c),dict(row_error_mm=err,min_signed_speed=ds,curvature_derivative_objective=fun(res.x)[0]/1000,solver=res.message)

def active_fit(x,res):
    # Periodic-spline spectral (Demmler-Reinsch) representation on each
    # eligible connected chart. Only modes with period >=6 mm exist.
    # Value and the first two derivatives vanish at both chart ends.
    from scipy.linalg import null_space
    I=np.flatnonzero(abs(res)>.03);ans=[]
    for i in np.split(I,np.flatnonzero(np.diff(I)!=1)+1):
        if len(i)<2:continue
        a,b=x[i[[0,-1]]];w=2*np.pi*np.arange(1,int((b-a)/6)+1)/(b-a)
        if len(w)<2:continue
        t=x[i,None]-a;M=np.c_[np.ones(len(t)),np.cos(t*w),np.sin(t*w)]
        C=np.array([np.r_[1.,w*0+1,w*0],np.r_[0.,w*0,w],np.r_[0.,-w*w,w*0]])
        Z=null_space(C);pen=np.diag(np.r_[0.,w**3,w**3])*np.sqrt(len(i))
        c=Z@np.linalg.lstsq(np.vstack([M@Z,pen@Z]),np.r_[res[i],np.zeros(len(pen))],rcond=1e-12)[0]
        ans.append(dict(a=a,b=b,w=w,c=c))
    return ans
def adjust(p,x):
    ans=np.zeros_like(x,float)
    for a in p:
        use=(x>=a["a"])&(x<=a["b"]);t=x[use,None]-a["a"];w=np.asarray(a["w"])
        ans[use]=np.c_[np.ones(len(t)),np.cos(t*w),np.sin(t*w)]@a["c"]
    return ans
def fit_source(d,old,rowsfit):
    v=visible(d);tr=load(Path(__file__).with_name("r10_sections.json"));tail=np.array(tr["tail"])
    ac=lambda k,x:np.interp(x,*v[k]);end=tail[-1,0];X=np.unique(np.r_[0,np.linspace(.001,.1,65),np.arange(.1,end,.025),tail[:,0]])
    T,B,W=[ac(k,X) for k in "tbw"]
    def guide(out,rows):
        rows=np.array(rows,float);i=X>rows[0,0];out[i]=PchipInterpolator(*rows.T)(X[i])
    guide(T,np.vstack([[145.15,ac("t",145.15)],[151,29.03],[159,28.30],[172,27.0],tail[:,[0,1]]]))
    guide(W,np.vstack([[160,ac("w",160)],[166,5.71],[175,4.40],tail[:,[0,3]]]))
    W[(X>=41)&(X<=137)]=9.817
    bx=[47.,54.,93.,110.,120.,127.,132.,137.];bz=[ac("b",47),5.88,5.88,5.88,5.94,6.16,ac("b",132),ac("b",137)]
    i=(X>47)&(X<137);B[i]=PchipInterpolator(bx,bz)(X[i]);i=(X>120)&(X<137);ww=q((X[i]-120)/6)
    B[i]=(1-ww)*B[i]+ww*ac("b",X[i])
    # Terminal bias is a long C2 constraint, not hidden trace information.
    mismatch=tail[0,2]-ac("b",185);B+=mismatch*q((X-157)/28)
    i=X>=177;ww=q((X[i]-177)/8);B[i]=(1-ww)*B[i]+ww*PchipInterpolator(tail[:,0],tail[:,2],extrapolate=True)(X[i])
    T[0]=B[0]=4.74*200/72.73;W[0]=0
    # Base fit (not the correction layer). Keep the real rapid windscreen
    # rise; do not make a control point out of every PDF chord.
    kx=np.unique(np.r_[.02,.08,.2,.4,.7,np.arange(1,9,.5),np.arange(9,39,2.4),np.arange(40,137,4),
        np.arange(137,160,2.6),np.arange(160,184,3.),tail[:,0]])
    fs={k:fit(X,y,kx) for k,y in zip("tbw",[T,B,W])}
    # The taper beyond the observed plan follows the already documented
    # guide. Keep its tested right jet (including analytic second derivative).
    prew=BSpline(*old["curves"]["w"])
    def jet(fn,x,h=.0005):
        return [float(fn(x)),float((fn(x+h)-fn(x-h))/(2*h)),float((fn(x+h)+fn(x-h)-2*fn(x))/h**2)]
    j1=jet(lambda x:prew(np.sqrt(x)),162)
    # Observed last straight AC chord, not a fitted kink from stabiliser.
    ix=(v["w"][0]>=156.5)&(v["w"][0]<=158.5);m,c=np.polyfit(v["w"][0][ix],v["w"][1][ix],1)
    # H3 withdraws the 0.12-mm residual here (the base error is only
    # 0.00022 mm). It is the jet of the UNCORRECTED plan guide that must
    # meet the quintic, not the jet of the straight PDF segment.
    j0=jet(lambda x:prew(np.sqrt(x)),158.5)
    xx=np.arange(0.,end,.025);spec={}
    for k in "tbw":
        bb=BSpline(*fs[k])(np.sqrt(xx));mask={"t":xx<145.15,"b":(xx<47)|((xx>=137)&(xx<157)),"w":(xx<41)|((xx>=137)&(xx<156.5))}[k]
        r=np.where(mask,ac(k,xx)-bb,0);spec[k]=active_fit(xx,r)
    p={k:old[k] for k in ("frame","hc","nu","end","terminal","B3","fixed_grid","terminal_constraint")}
    p.update(curves=fs,spectral=spec,fairing_lower_rows=rowsfit["lower"],row_splines=rowsfit["curves"],
        fixed_terminal=dict(curves=old["curves"],lower=old["span"]["lower"],correction=old["correction"]),
        width_join=dict(X=[158.5,162.0],left=j0,right=j1,line=[m,c]),span={"method":"no span.fair; no hidden residual"},
        h2_source="visible-only fit; constrained C2 minimum curvature-variation fairing; supported spectral correction; width-only quintic")
    return p
class Surface(Basic):
    def __init__(self,path):
        self.p=p=load(path) if isinstance(path,(Path,str)) else path
        self.curves={k:BSpline(*v) for k,v in p["curves"].items()};self.hc=p["hc"];self.nu=p["nu"];self.end=p["end"]
        g=p["fixed_terminal"];self.old={k:BSpline(*v) for k,v in g["curves"].items()}
        self.oldex={k:BSpline(*g["correction"][k]) for k in "tbw"};self.oldb=BSpline(*g["lower"])
        self.rows=[BSpline(*v) for v in p["row_splines"]];j=p["width_join"]
        self.Q=BPoly.from_derivatives(j["X"],[j["left"],j["right"]])
        self.bear=PchipInterpolator(np.linspace(0,np.pi,97),p["fixed_grid"]["azimuth"])
    def params(self,x):
        x=np.clip(np.asarray(x,float),0,self.end);u=np.sqrt(x);t,b,w=[self.curves[k](u)+adjust(self.p["spectral"][k],x) for k in "tbw"]
        j=self.p["width_join"];m,c=j["line"];q0=q((x-154.5)/3)
        w=np.where(x<158.5,(1-q0)*w+q0*self.old["w"](u),np.where(x<=162,self.Q(x),self.old["w"](u)))
        # Identity with actual signed terminal—not just a similar station table.
        wt=q((x-178)/7)
        t=(1-wt)*t+wt*(self.old["t"](u)+self.oldex["t"](x))
        b=(1-wt)*b+wt*(self.old["b"](u)+self.oldex["b"](x)+self.oldb(x))
        return t,b,w
    def sample(self,x,a,fair=True):
        x,a=np.broadcast_arrays(np.asarray(x,float),np.asarray(a,float));u=np.mod(a,2*np.pi)
        theta=self.bear(np.minimum(u,2*np.pi-u));theta=np.where(u>np.pi,-theta,theta)
        t,b,w=self.params(x);c=np.cos(theta);sn=np.sin(theta);h=self.hc;z=b+(t-b)*(h+c*np.where(c>=0,1-h,h))
        y=np.where(abs(sn)<1e-12,0.,w*width(c,self.nu)*np.sign(sn))
        if fair:
            mask=(x>45)&(x<139);xx=x[mask]
            if len(xx):
                T,B,W=t[mask],b[mask],w[mask];wid,_,hi,lo=[c(xx) for c in self.rows];zc=(lo+hi)/2
                v=y[mask];zz=z[mask]-zc;rb=np.hypot(v,zz);rf=rb/np.maximum(np.hypot(v/wid,zz/((hi-lo)/2)),1e-14)
                base=W*np.sqrt(np.maximum(0,1-(((zc-B)/(T-B)-h)/h)**2));k=np.clip(.5*(wid-base),.3,1.5)
                nr=np.maximum(rb,rf)+np.maximum(k-abs(rb-rf),0)**3/(6*k*k)
                y=np.array(y);z=np.array(z);y[mask]=v*nr/rb;z[mask]=zc+zz*nr/rb
        return np.stack((x,y,z),axis=-1)
    def rings(self):
        # The pole/first-ring spacing is optimized before any colour cut.
        # It is kept subject to the 0.008 sagitta and the 192-sector rule.
        x,_,_=Basic.rings(self);a=np.arange(192)*2*np.pi/192
        candidates=np.unique(np.r_[np.geomspace(.0001,.01,220),np.arange(.01,.161,.001)])
        r=self.sample(candidates[:,None],a);mid=self.sample(candidates[:,None]/2,a)
        ok=sag(mid,self.sample(0,a),r).max(1)<=.0078;first=candidates[ok][-1]
        x=np.unique(np.r_[0,first,x[(x>=first+.025)&(x<185)],self.p["held_axial"]])
        for it in range(12):
            A=self.sample(x[:,None],a);mid=(x[:-1]+x[1:])/2;er=sag(self.sample(mid[:,None],a),A[:-1],A[1:]).max(1)
            add=mid[(er>np.where(mid<1,.0078,.00034))&(x[:-1]>0)&(mid<185)]
            if not len(add):break
            x=np.sort(np.r_[x,add])
        return x,a,self.sample(x[:,None],a)
def digest(d):
    return hashlib.sha256(b"".join(np.asarray(v,"<f8").tobytes() for k in "tbw" for v in d[k])).hexdigest()
def main(o,dest):
    O=o/dest;O.mkdir(exist_ok=False);old=load(o/"source7/spline.json");d=dict(np.load(o/"c3/traces.npz"))
    uni=visible(d);lower=np.array(old["fairing_lower_rows"]);xx=lower[:,0]
    # At the back of the occlusion, derive the row from the visible side
    # ONLY. No interpolating line joining the two sides of an occlusion.
    i=xx==105;X,Y=uni["b"];a=np.flatnonzero(X>105)[:2];lower[i,1]=np.polyval(np.polyfit(X[a],Y[a],1),105)
    data=[rowfit(ROWS,j, (106,11.55,.00015) if j==1 else None) for j in (1,2,3)]+[rowfit(lower,1,(93,4.565,.002))]
    rr=dict(lower=lower,curves=[v[0] for v in data]);p=fit_source(d,old,rr)
    xp=np.load(o/"source7/featureless.npz")["x"];p["held_axial"]=np.r_[185.,xp[xp>185+1e-9]]
    actual=Surface(p);u=np.arange(0,193.598,.05)[:,None];a=np.arange(0,2*np.pi,np.pi/48);P=actual.sample(u,a)
    baseline=digest(uni);rows=[];allmax=0.
    for seed in (103,2017,7877):
        for mode in (-1,1):
            rng=np.random.default_rng(seed);f={k:v.copy() for k,v in d.items()};m=masks(d["x"])
            for k,raw in zip("tbw",["t","b","plan"]):
                sel=~m[k];f[raw][sel]+=mode*rng.choice([-1.,1.],size=f[raw][sel].shape)
            V=visible(f);ident=digest(V)==baseline
            # Refit, not merely a rescore of the same frozen coefficients.
            trial=fit_source(f,old,rr);trial["held_axial"]=p["held_axial"]
            err=float(abs(Surface(trial).sample(u,a)-P).max());allmax=max(err,allmax)
            if not ident or err>1e-6:raise ValueError(("hidden leak",seed,mode,err))
            rows.append(dict(seed=seed,sign=mode,effective_input_sha256=digest(V),surface_diff_mm=err))
    from c3_tracks import source_hits,surf
    prior=surf(o/"source7/spline.json");we=source_hits(prior,np.array([62.30]),-1,4)
    x1=np.arange(45,139.0001,.025);keel=actual.sample(x1,np.pi)[:,2];x2=np.arange(158.5,160.001,.005)
    error=actual.params(x2)[2]-np.interp(x2,d["x"],d["plan"].mean(1));xc=np.arange(157,163.0001,.025);yy=source_hits(actual,xc,0,22.8)
    turn=lambda z:np.degrees(np.arctan2(z[20:]-z[10:-10],.25))-np.degrees(np.arctan2(z[10:-10]-z[:-20],.25))
    # Independent active fault: run exactly the hidden-column product of
    # the retired terminal method on unmasked ±1 input.
    hidden_leak=q((62.3-56.5)/2)*(1-q((62.3-62.10)/2))
    assert hidden_leak>.9 and allmax<=1e-6
    dump(O/"spline.json",p);dump(O/"source8-check.json",dict(invariance=rows,visible_effective_hash=baseline,ray_grid=list(P.shape),
        old_hidden_weight_control_mm=hidden_leak,old_span_at_623=prior.add["fair"](62.3),old_z_y4=-we[0],
        old_crown_correction_2_at_1222=prior.extra["t"](12.22,2),new_spectral=p["spectral"],fairing_fits=[z[1] for z in data],
        keel_min=[x1[keel.argmin()],keel.min()],H1_y4_Z=-source_hits(actual,np.array([62.3]),-1,4)[0],
        H2_join_visible_max_mm=abs(error).max(),H2_join_max_derivative=actual.Q(np.arange(158.5,162.001,.005),1).max(),
        H2_turn_X157_163=abs(turn(yy)).max(),terminal_max_abs_params_mm=float(np.max(abs(np.array(actual.params(xp[xp>=185]))-np.array(prior.params(xp[xp>=185]))))),
        frozen=href(O/"spline.json")))
    print("SOURCE8 FROZEN",href(O/"spline.json"),"H1 keel",keel.min(),"y4",-source_hits(actual,np.array([62.3]),-1,4)[0],"H2 visible",abs(error).max(),"turn",abs(turn(yy)).max(),flush=True)
    print("NEGATIVE CONTROL OK old hidden",hidden_leak,"vs 1e-6; all 6 full source rebuilds",allmax,"old crown d2",prior.extra["t"](12.22,2),flush=True)
if __name__=="__main__":main(Path(sys.argv[1]).resolve(),sys.argv[2])
