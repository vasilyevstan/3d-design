"""Second measured C3 fit. S is still the frozen section/keel/plan spline.
Distribute the fixed 192 meridians by *local* curvature: the entire nose
and tail must not inherit the canoe shoulder's angular sampling. No masks
or mechanical targets enter this parameterisation."""
from pathlib import Path
import sys
import numpy as np
from scipy.interpolate import BSpline, make_lsq_spline, PchipInterpolator
from c3_refine import Surface as Before, sag
from c3_oml import q,load,dump

def build(o,src,dest):
    S=o/src;G=o/dest;G.mkdir(exist_ok=False);s=Before(S/"spline.json");d=np.load(o/"c3/traces.npz")
    x=np.arange(0.,s.end,.025);z=np.interp(x,d["x"],d["b"]);p=s.p
    # Keep the actual fin takeoff and traced terminal. They are competing
    # homologues, not a licence to introduce a dorsal bump or change X185.
    # Reduce the lower run-in error at the TWO visible-to-hidden joins.
    f=(z-s.sample(x,np.pi)[:,2])*q((x-59.8)/1.)*q((66.-x)/3.)
    b=(z-s.params(x)[1])*q((x-176)/1.4)*q((185.-x)/1.5)
    knots=np.r_[np.zeros(6),np.arange(.10,x[-1]-.08,.13),np.full(6,x[-1])]
    p["span"]={}
    for k,data in (("lower",b),("fair",f)):
        c=make_lsq_spline(x,data,knots,k=5);p["span"][k]=[c.t,c.c,c.k]
    # Symmetric curvature-based meridians in the fairing. Use physical
    # arc length at the ends to avoid pole/tail slivers where feasible.
    _,a,_=s.rings();p["span"]["shoulder_azimuth"]=a[:97]
    p["span"]["method"]="independent fore/aft arc spacing; local canoe meridians; retained traced terminal"
    dump(G/"spline.json",p)

class Surface(Before):
    def __init__(self,p):
        super().__init__(p)
        p=self.p["span"];self.add={k:BSpline(*p[k]) for k in ("lower","fair")}
        self.meridian=PchipInterpolator(np.linspace(0,np.pi,97),p["shoulder_azimuth"])
    def params(self,x):
        t,b,w=super().params(x);return t,b+self.add["lower"](np.clip(x,0,self.end)),w
    def sample(self,x,a,fair=True):
        x,a=np.broadcast_arrays(np.asarray(x,float),a);am=np.mod(a,2*np.pi);v=np.minimum(am,2*np.pi-am)
        # Isotropic barrel/forebody. Introduce the canoe's finer shoulder
        # meridians only where the second radial lobe exists.
        blend=q((x-43)/14)*q((141-x)/12)
        b=v+blend*(self.meridian(v)-v);a=np.where(am>np.pi,-b,b)
        p=super().sample(x,a,fair)
        if fair:p[...,2]+=self.add["fair"](np.clip(x,0,self.end))*q((-np.cos(a)-.45)/.55)
        return p
    def rings(self):
        from c3_oml import Surface as Basic
        x,_,_=Basic.rings(self);a=np.arange(192)*2*np.pi/192
        # Limit the sole high-slope nose fan in arc length rather than
        # stacking extremely small coincident rings at the pole. Verify
        # sag after any change instead of assuming this cap is adequate.
        x=x[(x>=.025)|(x==0)]
        for it in range(10):
            A=self.sample(x[:,None],a);mid=(x[:-1]+x[1:])/2
            err=sag(self.sample(mid[:,None],a),A[:-1],A[1:]).max(1)
            add=mid[err>.006];x=np.sort(np.r_[x,add])
            if not len(add):break
        return x,a,self.sample(x[:,None],a)
if __name__=="__main__":build(Path(sys.argv[1]).resolve(),*sys.argv[2:])
