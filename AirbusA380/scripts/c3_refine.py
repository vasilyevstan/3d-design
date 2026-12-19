"""Focused revision from the measured source3 pitch and sag witnesses.
The source is still a continuous B-spline. There are exactly 192 common
meridians: denser near the canoe shoulder, not simply more triangles."""
from pathlib import Path
import sys,shutil
import numpy as np
from scipy.interpolate import make_lsq_spline,BSpline
from c3_oml import Surface as Parent,q,load,dump

def gauge(x,lo,hi,r=1.):
    return q((x-lo)/r)*q((hi-x)/r)
def sag(p,a,b):
    e=b-a;t=((p-a)*e).sum(-1)/np.maximum((e*e).sum(-1),1e-20)
    return np.linalg.norm(p-a-np.clip(t,0,1)[...,None]*e,axis=-1)
def generate(o,src,name):
    P=o/src;G=o/name;G.mkdir(exist_ok=False);s=Parent(P/"spline.json");d=np.load(o/"c3/traces.npz")
    x=np.arange(0.,s.end,.025);parent=s.params(x);r=[np.interp(x,d["x"],v) for v in (d["t"],d["b"],d["plan"].mean(1),d["b"])]
    w=[gauge(x,.47,145.5,1.05),gauge(x,.47,54.1)+gauge(x,137,180.,2),
       gauge(x,.47,39.75)+gauge(x,137.05,160.55,.65),gauge(x,51.25,62.15,1)+gauge(x,103,138,1.5)]
    p=s.p;extra={}
    for label,v,h,weight in zip(("t","b","w","fair"),[*parent,s.sample(x,np.pi)[:,2]],r,w):
        hi=(weight>.0001);res=(h-v)*weight
        # Do not import the non-homologous wing silhouette into the
        # pressure barrel, or the engine stroke into the hidden keel.
        if label=="fair":res[x>61.8]=np.where(x[x>61.8]<103,0,res[x>61.8])
        knots=np.r_[np.zeros(6),np.arange(.10,x[-1]-.08,.12),np.full(6,x[-1])]
        curve=make_lsq_spline(x,res,knots,k=5)
        extra[label]=[curve.t,curve.c,curve.k]
    p["correction"]=extra;p["revision"]="source3 pitch residual, physical axial and transverse chord-sag refinement";dump(G/"spline.json",p)

class Surface(Parent):
    def __init__(self,p):
        super().__init__(p);self.extra={k:BSpline(*v) for k,v in self.p["correction"].items()}
    def params(self,x):
        x=np.clip(np.asarray(x),0,self.end);old=super().params(x)
        return [v+self.extra[k](x) for k,v in zip("tbw",old)]
    def sample(self,x,a,fair=True):
        p=super().sample(x,a,fair)
        if fair:p[...,2]+=self.extra["fair"](np.clip(x,0,self.end))*q((-np.cos(a)-.45)/.55)
        return p
    def rings(self):
        # Equidistribute worst chord error over common azimuth, keeping
        # all four cardinal meridians exact and left/right symmetric.
        xs=np.linspace(45,139,371)[:,None];u=np.linspace(0,np.pi,385);c=(u[1:]+u[:-1])/2
        A=self.sample(xs,u);mid=self.sample(xs,c);err=sag(mid,A[:,:-1],A[:,1:]).max(0)
        rho=np.sqrt(np.maximum(err,.000013));cs=np.r_[0,np.cumsum(rho)]
        side=np.interp(np.linspace(0,cs[-1],97),cs,u)
        n=int(np.argmin(abs(side-np.pi/2)));side[:n+1]=np.interp(np.linspace(0,cs[192],n+1),cs,u);side[n:]=np.interp(np.linspace(cs[192],cs[-1],97-n),cs,u)
        a=np.r_[side,2*np.pi-side[-2:0:-1]]
        x,_,_=super().rings()
        for it in range(8):
            r=self.sample(x[:,None],a);mid=(x[:-1]+x[1:])/2
            err=sag(self.sample(mid[:,None],a),r[:-1],r[1:]).max(1)
            add=mid[err>.006];x=np.sort(np.r_[x,add])
            if not len(add):break
        return x,a,self.sample(x[:,None],a)
if __name__=="__main__":generate(Path(sys.argv[1]).resolve(),*sys.argv[2:])
