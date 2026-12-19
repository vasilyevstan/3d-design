"""Hash-frozen C3 spline and BSpline-to-physical section generator (mm)."""
import json,sys
from pathlib import Path
import numpy as np
from scipy.interpolate import BSpline,PchipInterpolator
from scipy.optimize import minimize_scalar
from c3_fairing import blend

def load(p):return json.loads(Path(p).read_bytes())
def dump(p,v):
    with Path(p).open("x") as f:json.dump(v,f,allow_nan=False,indent=2,default=lambda a:a.tolist())
def q(t):
    t=np.clip(t,0.,1.);return t**3*(10+t*(-15+6*t))
def width(h,n=2.09):
    h=np.clip(h,-1,1);e=2+(n-2)*q(h/.15)
    return np.maximum(0,1-abs(h)**e)**(1/e)

def fit(x,y,kx):
    # Least squares with a third-derivative penalty in the regular
    # pole parameter u=sqrt(X). Fix both endpoints exactly.
    u=np.sqrt(x);t=np.r_[[u[0]]*6,np.sqrt(kx[(kx>x[0]+1e-6)&(kx<x[-1]-1e-6)]),[u[-1]]*6]
    A=BSpline.design_matrix(u,t,5).toarray();n=A.shape[1];rhs=y-A[:,0]*y[0]-A[:,-1]*y[-1]
    D=BSpline(t,np.eye(n),5).derivative(3)(np.linspace(u[0],u[-1],len(x)//4))
    scale=np.sqrt(np.mean(np.diff(u)**2))*1e-6
    M=np.vstack([A[:,1:-1],scale*D[:,1:-1]]);b=np.r_[rhs,-scale*(D[:,0]*y[0]+D[:,-1]*y[-1])]
    c=np.r_[y[0],np.linalg.lstsq(M,b,rcond=1e-12)[0],y[-1]]
    return [t,c,5]

def generate(o,name="source1"):
    O=o/name;O.mkdir(exist_ok=False);L=load(o/"inputs.json");d=np.load(o/"c3/traces.npz");x=d["x"];T=d["t"];B=d["b"];W=d["plan"].mean(1)
    traces=load(Path(__file__).with_name("r10_sections.json"));tail=np.array(traces["tail"]);end=tail[-1,0];rd=4.74*200/72.73
    X=np.unique(np.r_[0,np.linspace(.001,.1,65),np.arange(.1,end,.025),tail[:,0]])
    kx=np.unique(np.r_[.02,.08,.2,.4,.7,np.arange(1,12,.28),np.arange(12,40,.8),np.arange(40,137,3.),np.arange(137,160,.8),
                            np.arange(160,184,3.),tail[:,0]])
    t=np.interp(X,x,T);b=np.interp(X,x,B);w=np.interp(X,x,W)
    def guide(a,p,data):a[X>p[0,0]]=PchipInterpolator(p[:,0],p[:,1])(X[X>p[0,0]])
    guide(t,np.vstack([[145.15,np.interp(145.15,x,T)],[151,29.03],[159,28.30],[172,27.0],tail[:,[0,1]]]),T)
    guide(w,np.vstack([[160,np.interp(160,x,W)],[166,5.71],[175,4.40],tail[:,[0,3]]]),W)
    ix=(X>=41)&(X<=137);w[ix]=9.817
    # The AC fill includes engines and the fairing, not a pressure keel
    # behind them. BF1 is independent; don't trace these as body stations.
    bx=[47.,54.,93.,110.,120.,127.,132.,137.];bz=[np.interp(47,x,B),5.88,5.88,5.88,5.94,6.16,np.interp(132,x,B),np.interp(137,x,B)]
    ix=(X>47)&(X<137);b[ix]=PchipInterpolator(bx,bz)(X[ix])
    # The traced terminal is retained in its documented frame. Switch
    # smoothly between the visible registered keel and the terminal rows.
    ix=X>=175;g=PchipInterpolator(tail[:,0],tail[:,2],extrapolate=True);z0=b[ix].copy()
    b[ix]=z0+(g(X[ix])-z0)*q((X[ix]-175)/10)
    t[0]=b[0]=rd;w[0]=0
    front=np.load(L["reviews"]["lead-evidence/p34_front_half.npy"][0]);wf,zf=front.T
    # This file's ordinates are normalised CL=>1 in width, bottom=>top in height.
    sel=(2*zf-1>.02)&(2*zf-1<.99)
    def score(hc,n):
        h=(zf-hc)/np.where(zf>=hc,1-hc,hc);err=9.817*(width(h,n)-wf)
        return [float(np.sqrt(np.mean(err[sel]**2))),float(abs(err[sel]).max())]
    hc=minimize_scalar(lambda h:score(h,2.09)[0],bounds=(.47,.5),method="bounded").x
    sc=score(hc,2.09);n=2.09 if sc[0]<=.06 and sc[1]<=.14 else 2.
    if name!="source1":
        # source1 overestimated the observed composite lower silhouette
        # by .31 near X106. Fit the fairing there, not the hidden barrel.
        ix=(X>120)&(X<137);ww=q((X[ix]-120)/6)
        b[ix]=(1-ww)*b[ix]+ww*np.interp(X[ix],x,B)
    params=dict(frame="AC34 RD1 relative, axis pitch 0",curves={k:fit(X,v,kx) for k,v in (("t",t),("b",b),("w",w))},
         hc=hc,nu=n,end=end,terminal=tail,fit="quintic B-spline, sqrt(X) parameter; third derivative regularizer; hidden spans named in masks",
         B3=dict(upper_support=len(wf[sel]),h_limits=[.02,.99],RMS_mm=sc[0],max_mm=sc[1],limits=[.06,.14],
                  controls_n2=score(.5,2.),controls_n26=score(hc,2.6),stroke_mm=.27),
         fairing="c3_fairing.py: C2 radial positive part; protected roots cut on the body only")
    if name!="source1":
        lx=np.array([45,50,53,54,55.25,57,60,62,75,93,97,102,105,106,108,115,118,121,124,127,130,133,139])
        lz=np.interp(lx,x,B);lz[:4]=[9.2,7.3,6.17,5.975];lz[7:12]=[5.20,4.62,4.565,4.566,4.567];lz[-4:]=[6.28,7.3,8.23,10.56]
        params["fairing_lower_rows"]=np.c_[lx,lz]
    dump(O/"spline.json",params)
    print("C3 B3 BEFORE DETAIL",params["B3"],"hc",hc,"adopted n",n,flush=True)

class Surface:
    def __init__(self,path):
        p=load(path);self.p=p;self.hc=p["hc"];self.nu=p["nu"];self.end=p["end"]
        self.curves={k:BSpline(*v) for k,v in p["curves"].items()}
        from c3_fairing import smooth_rows
        self.low=smooth_rows(p["fairing_lower_rows"]) if "fairing_lower_rows" in p else None
    def params(self,x):
        u=np.sqrt(np.clip(x,0,self.end));return [self.curves[k](u) for k in ("t","b","w")]
    def sample(self,x,a,fair=True):
        x,a=np.broadcast_arrays(np.asarray(x,float),np.asarray(a,float));t,b,w=self.params(x)
        c=np.cos(a);s=np.sin(a);h=self.hc;z=b+(t-b)*(h+c*np.where(c>=0,1-h,h))
        y=w*width(c,self.nu)*np.sign(s);y=np.where(abs(s)<1e-12,0.,y)
        if fair:y,z=blend(x,y,z,(t,b,w,h) if self.low else None,(lambda v:self.low(v)[:,0]) if self.low else None)
        return np.stack((x,y,z),axis=-1)
    def rings(self):
        u=np.linspace(0,1,17);x=list(u*u)
        while x[-1]<self.end:
            p=x[-1];delta=.012;xx=np.array([p-delta,p,p+delta]);z=np.array(self.params(xx))
            sl=(z[:,2]-z[:,0])/(2*delta);ku=np.max(abs((z[:,2]-2*z[:,1]+z[:,0])/delta**2)/(1+sl*sl)**1.5)
            dx=min(.5 if 44<=p<130 else .15,.0135/max(ku,1e-5));dx=max(.004,dx)
            x.append(min(self.end,p+dx))
        # Merge a very short last interval, distribute if the merge would
        # exceed spacing; the pole is a single vertex, not a zero-size ring.
        if x[-1]-x[-2]<.04:x[-2]=(x[-1]+x[-3])/2
        x=np.array(x);a=np.arange(192)*2*np.pi/192
        return x,a,self.sample(x[:,None],a[None,:])

def indexed(R):
    k,n=R.shape[:2];v=np.vstack([R[0,0],R[1:].reshape(-1,3),[R[-1,:,0].mean(),0.,R[-1,:,2].mean()]])
    i,j=np.meshgrid(np.arange(k-2),np.arange(n),indexing="ij");a=(1+i*n+j).ravel();b=(1+i*n+(j+1)%n).ravel()
    j=np.arange(n);k0=1+(k-2)*n
    f=np.vstack([np.c_[a,b+n,b],np.c_[a,a+n,b+n],np.c_[np.zeros(n,int),1+j,1+(j+1)%n],
                 np.c_[np.full(n,len(v)-1),k0+(j+1)%n,k0+j]])
    if np.einsum("ij,ij->",v[f[:,0]],np.cross(v[f[:,1]],v[f[:,2]]))<0:f=f[:,::-1]
    return v,np.ascontiguousarray(f,"i4")

def exterior_body(ext,path):
    """Blender interface used by Exterior.body when c3 source is selected."""
    from r10_exterior import mesh
    p=load(path.with_name("body-interface.json"));ext.yz=p["yz"];ext.plane=p["plane"];ext.stations=p["stations"]
    a=np.load(path.with_name("featureless.npz"));return mesh("Pressure body | AC34 side and AC35 plan",a["v"].tolist(),a["f"].tolist(),ext.coll,ext.mat[0])

if __name__=="__main__":generate(Path(sys.argv[1]).resolve(),*sys.argv[2:])
