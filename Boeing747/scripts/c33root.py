"""C33 analytic root. Public loft coordinates are in the build.py frame.
Only the displacement laws and the FB1 joint constants use installed mm.
AM2 additionally registers loft vertices to the pinned Y66 facet polygons.
"""
from bisect import bisect_right
from functools import lru_cache
import math

S = 2.20821875
TABLE = -1.429040625
SEAM = 66. / S
DH = math.tan(math.radians(7))
REC = [(25., -3.65, .045), (30., -3.40, .055), (34.375, -3.24, .09),
       (40., -2.55, .13), (50., -1.25, .115), (60., -.30, .065), (66., 0., 0.)]
SEAT = 10.2781 - 3.200 / S
D, E = 1.6115, 1.4515


def clip(t):
    return min(1., max(0., t))


def ease(t):
    t = clip(t)
    return t*t*(3-2*t)


def entry(t,tau):
    t=clip(t)
    return t*t/tau if tau and t<=tau else 1-(1-t)**2/(1-tau)


def hermite(y, a, b, h, k, m, n):
    t = clip((y-a)/(b-a))
    return h+(k-h)*ease(t)+(b-a)*t*(1-t)*(m*(1-t)-n*t)


def rec(y):
    for (a,h,m),(b,k,n) in zip(REC, REC[1:]):
        if y <= b:
            return hermite(y,a,b,h,k,m,n)
    return 0.


def wb(y):
    return (10.35+(y/S-18)*DH-.10*clip((13-y/S)/4))*S-TABLE


@lru_cache(None)
def lower(y):
    if y<=22.5:
        return 18.60-wb(y)
    if y<26:
        derivative = DH+.025+(rec(26.00001)-rec(25.99999))/.00002
        return hermite(y,22.5,26,18.60,wb(26)+rec(26),0.,derivative)-wb(y)
    if y<37.555:
        return min(-3.2,rec(y))
    return rec(y)-hermite(y,37.555,43.,rec(37.555)+3.2,0.,0.,0.)


def slope(y):
    return DH+(lower(y+.00001)-lower(y-.00001))/.00002


def tab_contact(skin,te,yc,width,z,a,skirt=0.):
    # The lower face of a tab above the underside is embedded, not detached.
    # Evaluate the full overlap, omitting points aft of the swept TE.
    offsets=[]
    for i in range(-100,101):
        v=i*.45*width/100
        y=yc+v*math.cos(a)
        for j in range(41):
            x=te-j/(40*S)
            if x<=skin.row(y)[2]:
                offsets.append((skin.root_skin(x,y,None,"lower")-(z+v*math.sin(a)))*S-skirt)
    return max(0.,max(offsets)),max(0.,-min(offsets))


def from_json(path):
    import json
    q=json.loads(path.read_text())
    def lerp(rows,x):
        return interpolate(rows,x)[1]
    def upper(t,lo,f):
        return t*lerp(q["upper"],f)+.34*(lo-t)*max(0.,1-f/.13)
    return Skin(q["root"],q["wing"],q["upper"],q["lower"],upper,lerp,q["variant"])


def interpolate(rows,y):
    i = max(0,min(len(rows)-2,bisect_right([r[0] for r in rows],y)-1))
    a,b=rows[i:i+2]
    return (y,)+tuple(lo+(hi-lo)*(y-a[0])/(b[0]-a[0]) for lo,hi in zip(a[1:],b[1:]))


def subdivide(values,step):
    yield values[0]
    for a,b in zip(values,values[1:]):
        n=math.ceil((b-a)/step(a,b))
        for j in range(1,n):
            yield a+(b-a)*j/n
        yield b


class Skin:
    def __init__(self,root,wing,upper,lower_contour,up,lerp,variant):
        assert variant in ("F1","F1b","F1c","F1d","F2")
        self.variant=variant
        self.tau=(.05,.10)
        self.upper,self.lower,self.up,self.lerp=upper,lower_contour,up,lerp
        self.old=[(*p,p[4]) for p in root]+[r for r in wing if r[0]>root[-1][0]]
        # Retain all native contour corners; include both sides of the LE.
        top={f for f,v in upper}|{.10,.55}
        bottom={f for f,v in lower_contour}|{.75,.80}
        self.facets={}
        if variant in ("F1c","F1d"):
            from pathlib import Path
            import json
            raw=json.loads((Path(__file__).resolve().parents[1]/"data/c33-y66-facet.json").read_text())
            assert raw["commit"]=="5a2a2c6" and raw["y"]==66.
            assert max(abs(v*S-w) for v,w in zip(self.row(SEAM)[1:3],raw["x"]))<1.e-8
            self.facets=raw["hands"]
            bottom.update((.018,.038,.08,.18,.23,.35,.418,.42))
            for knots,side in ((top,"upper"),(bottom,"lower")):
                # Repeated notch-wall Xs and numerical duplicates of analytic
                # corners resolve to one float32 Blender vertex at this scale.
                for hand in self.facets.values():
                    for f in hand[side+"_f"]:
                        if min(abs(t-f) for t in knots)>6.e-7: knots.add(f)
        hi=list(subdivide(sorted(top),lambda a,b:.005 if a<.13 else .018))
        lo=list(subdivide(sorted(bottom),
                          lambda a,b:.005 if a<.28 else .009 if a>=.8 else .018))
        self.contour=[(f,"upper") for f in hi]+[(f,"lower") for f in lo[:0:-1]]
        assert max(abs(up(r[4],r[4],f)-lerp(upper,f)*r[4]) for r in root for f in hi)<=1.e-9
        assert max(abs(up(r[4],r[4],f)-lerp(upper,f)*r[4]) for r in root for f in hi)==0.
        marks=sorted({0.,9.,13.,13.6,18.,18.5,SEAM}|
                     {y/S for y in (21.02,22.5,24.5,25.,26.,30.,34.375,36.,37.555,40.,41.,42.62,43.,50.,58.,60.)})
        # A denser sampling near the forward blend keeps interpolation
        # below .02 mm without changing a single section law.
        ys=list(subdivide(marks,lambda a,b:.20 if b<=13.6 else .26))
        self.rows=[self.row(y) for y in ys]
        self.panel=[self.rows[-1]]+[r for r in wing if r[0]>SEAM]
        assert self.panel[0][0]==66./S and self.panel[0][0]*S==66.
        self.te_end=self.flat(42.62)
        self.te_slope=(self.flat(42.6201)-self.flat(42.6199))/.0002
        assert abs(self.te_end-22.43)<=.05 and abs(self.te_end-22.397)<=.05
        self.ends=[self.crown(y) for y in (21.02,66.)]
        self.le=[self.leading(y) for y in (21.02,66.)]
        self.slope=(self.crown(66.)-self.crown(65.99))/.01
        print("C33 analytic crowns",self.ends,"LE",self.le,"rows",len(ys),"points",len(self.contour),flush=True)
        assert all(abs(x-y)<=.02 for x,y in zip(self.ends,(30.72,34.85))),"BLOCKER: crown anchor"

    @lru_cache(None)
    def row(self,y):
        return interpolate(self.old,abs(y))

    def base_mm(self,Y):
        return self.row(Y/S)[3]*S-TABLE

    @lru_cache(None)
    def drop(self,Y):
        if Y<=22.5:
            return 18.60-self.base_mm(Y)
        if Y<26.:
            z=lambda t:self.base_mm(t)+rec(t)
            slope=(z(26.00001)-z(25.99999))/.00002
            return hermite(Y,22.5,26.,18.60,z(26.),0.,slope)-self.base_mm(Y)
        return lower(Y)

    def flat(self,Y):
        return self.base_mm(Y)+self.drop(Y)

    @lru_cache(None)
    def te_lo(self,Y):
        if Y<=24.5: return 20.85
        if Y>=42.62: return self.flat(Y)
        return hermite(Y,24.5,42.62,20.85,self.te_end,.05,self.te_slope)

    def crown(self,Y):
        _,_,_,base,th,lo=self.row(Y/S)
        return (base+max(self.up(th,lo,f) for f,v in self.upper))*S-TABLE

    def leading(self,Y):
        _,_,_,base,th,lo=self.row(Y/S)
        return (base+.34*lo)*S-TABLE

    @lru_cache(None)
    def pinned(self,Y):
        if not 21.02<Y<66.:
            return 0.,0.
        target=30.72+.091819*(Y-21.02) if Y<=58 else hermite(Y,58,66,34.115,34.85,.091819,self.slope)
        le=self.le[0]+(self.le[1]-self.le[0])*(Y-21.02)/(66.-21.02)
        return target-self.crown(Y), le-self.leading(Y)

    def dz(self,x,y,f,contour):
        X,Y=x*S,abs(y)*S
        if Y>=66.:
            return 0.
        hi,le=self.pinned(Y)
        if self.variant in ("F1b","F1c","F1d"):
            dte=self.te_lo(Y)-self.base_mm(Y)
            if contour=="upper":
                du=le+(hi-le)*ease(f/.10)
                return (du+(dte-hi)*ease((f-.55)/.45)*ease((Y-21.02)/3.5))/S
            if self.variant=="F1d":
                H=1.-(1.-ease((Y-21.02)/5.4))*(1.-ease((X-140.)/10.))
                wf=entry((f-.018)/.40,self.tau[0])
            elif self.variant=="F1c":
                tf,tg=self.tau
                g=entry((X-148.5)/18.,tg)
                wy=ease((Y-21.02)/5.)
                H=g+(1-g)*wy
                wf=entry((f-.018)/.40,tf)
            else:
                g=ease((X-140.)/18.)
                wy=ease((Y-21.02)/10.)
                H=g+(1-g)*wy
                wf=ease(f/.28)
            lo=self.drop(Y)*H
            dl=le+(lo-le)*wf
            return (dl+(dte-dl)*ease((f-.75)/.25))/S
        # Never selected by the generator. Preserve the two rejected laws for NEGs.
        if contour=="upper":
            return (le+(hi-le)*clip(f/.018))/S
        g=1. if self.variant=="F2" else ease((X-138.)/12.)
        lo=lower(Y)*(g+(1-g)*ease((Y-21.02)/10.))
        L=le+(lo-le)*clip(f/.13)
        return (L+(hi-L)*ease((f-.80)/.20)*(1-ease((Y-36.)/5.)))/S

    def root_skin(self,x,y,f=None,contour="upper",old=False):
        _,le,te,base,th,lo=self.row(abs(y))
        if f is None:
            f=clip((x-le)/(te-le))
        z=base+(self.up(th,lo,f) if contour=="upper" else self.lerp(self.lower,f)*lo)
        return z if old else z+self.dz(x,y,f,contour)

    @lru_cache(None)
    def facet_delta(self,hand,f,face):
        _,le,te,*_=self.row(SEAM)
        z=self.root_skin(le+f*(te-le),SEAM,f,face)
        return interpolate(self.facets[hand][face],f)[1]/S-z

    def phi(self,y,f,face):
        if not self.facets or abs(y)*S<=58: return 0.
        return ease((abs(y)*S-58.)/8.)*self.facet_delta("L" if y<0 else "R",f,face)

    def loft_dz(self,x,y,f,face):
        return self.dz(x,y,f,face)+self.phi(y,f,face)

    def audit(self,cast,sign):
        """Vertical rays through a pristine loft before the form is unioned."""
        import random
        rng=random.Random(3301)
        worst=[(0.,),(0.,)]
        for i in range(2000):
            y,f=rng.uniform(21.02,66.)/S,rng.random()
            _,le,te,*_=self.row(y)
            x=le+f*(te-le)
            for face in ("upper","lower"):
                z=cast(x,sign*y,face)
                for j in range(2):
                    error=abs(z-self.root_skin(x,y,f,face,j)-(0. if j else self.phi(sign*y,f,face)))*S
                    if error>worst[j][0]:
                        worst[j]=(error,x*S,y*S,f,face)
        return worst


# Native FB1 sockets: tilted FB1 frame from the ruled rigid transform.
# The narrow liner terminates at the start of the short flared mouth.
ROT=((.9999813422410571,.0010607497570112835,.006015810812101996),
     (0.,.9848077530122081,-.1736481776669303),
     (-.006108614390678362,.17364493778109052,.9847893787065473))
TRANS=(15.005899971577476,30.93912777717123,-.430264814386656)
KEY=(73.6*S,82.1*S,13.8*S,40.74794,11.20*S-2.583,13.*S-2.583)
SLOT=(KEY[0]-.22,KEY[1]+.22,13.45*S,39.74794,KEY[4]-.22,KEY[5]+.30)
MOUTH=(73.38*S,82.32*S,39.6575278,40.74794,23.001501,13.3*S-2.583)


def point(x,y,z,sign):
    a,b,c=[(dx+sum(i*j for i,j in zip(row,(x,y,z))))/S for dx,row in zip(TRANS,ROT)]
    return (a,sign*b,c)


def joint(sign):
    axis=[ROT[0][1],sign*ROT[1][1],ROT[2][1]]
    centre=point(171.90982819,18*S,24.13644695,sign)
    return dict(axis=axis,travel=5,key=[8.5,1.8],opening=[8.5+.44/S,1.8+.52/S],
                depth=4.55,engage=4.2,center=[c-2*d for c,d in zip(centre,axis)])
