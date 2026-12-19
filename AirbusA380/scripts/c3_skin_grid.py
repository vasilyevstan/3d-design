"""Use constant meridians, not a twisting lattice on the level barrel.
Arclength budget is distributed against the requested 0.008 mm sagitta;
the axial interpolation budget also bounds its contribution to the
0.25 mm track turn. All tessellation is independent of feature masks."""
import sys
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator
from c3_span import Surface as Before
from c3_refine import Surface as Refined,sag
from c3_oml import Surface as Basic,load,dump,q

def new(o,prev,dest):
    p=load(o/prev/"spline.json");s=Before(o/prev/"spline.json");G=o/dest;G.mkdir(exist_ok=False)
    # Evaluate actual material geometry in true polar angle rather than
    # the previous mesh's circumferential parameter.
    angles=np.linspace(0,np.pi,385);xs=np.r_[np.arange(.1,44,.5),np.arange(44,139.01,.25),np.arange(140,193.61,.5)][:,None]
    P=Refined.sample(s,xs,angles);mid=Refined.sample(s,xs,(angles[1:]+angles[:-1])/2)
    er=sag(mid,P[:,:-1],P[:,1:]).max(0);required=np.sqrt(er/.0055);lo,hi=0.,1.
    for _ in range(50):
        floor=(lo+hi)/2
        if np.maximum(required,floor).sum()<96:lo=floor
        else:hi=floor
    density=np.maximum(required,hi);C=np.r_[0,np.cumsum(density)]
    n=int(round(C[192]/C[-1]*96))
    a=np.r_[np.interp(np.linspace(0,C[192],n+1),C,angles),np.interp(np.linspace(C[192],C[-1],97-n),C,angles)[1:]]
    p["fixed_grid"]=dict(azimuth=a,axial_error_budget_mm=.00034,fixed_charge=len(a)*2-2,
        method="max(dTheta from sagitta, constant minimum sampling density), constant meridians away from the pole")
    dump(G/"spline.json",p)

class Surface(Before):
    def __init__(self,p):
        super().__init__(p)
        self.grid=self.p["fixed_grid"];self.bear=PchipInterpolator(np.linspace(0,np.pi,97),self.grid["azimuth"])
    def sample(self,x,a,fair=True):
        u=np.mod(a,2*np.pi);b=self.bear(np.minimum(u,2*np.pi-u));theta=np.where(u>np.pi,-b,b)
        p=Refined.sample(self,x,theta,fair)
        if fair:p[...,2]+=self.add["fair"](np.clip(x,0,self.end))*q((-np.cos(theta)-.45)/.55)
        return p
    def rings(self):
        x,_,_=Basic.rings(self);a=np.arange(192)*2*np.pi/192;x=x[(x>=.025)|(x==0)]
        for it in range(12):
            A=self.sample(x[:,None],a);mid=(x[:-1]+x[1:])/2
            err=sag(self.sample(mid[:,None],a),A[:-1],A[1:]).max(1)
            # At the pole only curvature and chord sagitta were ruled.
            threshold=np.where(mid<1,.0055,self.grid["axial_error_budget_mm"])
            add=mid[err>threshold];x=np.sort(np.r_[x,add])
            if not len(add):break
        return x,a,self.sample(x[:,None],a)
if __name__=="__main__":new(Path(sys.argv[1]).resolve(),*sys.argv[2:])
