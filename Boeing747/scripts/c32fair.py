"""C32: source fair_protrusion convention from build.py, x in base units."""
import numpy as np

S=2.20821875
FAIR=np.array([(52,.4,10.6),(59,5.8,8.4),(70,10.15,5.9),(82,11.1,5.3),
               (98,11.35,5.4),(108,10.55,5.8),(119,8.2,7.1),(131,3.6,9.3),(138,.4,10.6)])
UPPER=np.array([(0,.34),(.018,.62),(.055,.81),(.13,.96),(.27,1),(.42,.91),(.60,.72),(.78,.48),(.94,.29),(1,.22)])


def station(x,col):
    xs=FAIR[:,0]
    vals=FAIR[:,col]
    d=np.diff(vals)/np.diff(xs)
    a,b=d[:-1],d[1:]
    slope=np.r_[d[0],np.where(a*b>0,2*a*b/(a+b),0),d[-1]]
    i=np.clip(np.searchsorted(xs,x)-1,0,len(d)-1)
    h=xs[i+1]-xs[i]
    t=(x-xs[i])/h
    return (vals[i]+(vals[i+1]-vals[i])*t*t*(3-2*t)+
            h*t*(1-t)*(slope[i]*(1-t)-slope[i+1]*t))


def loft(x,y,top=12.3):
    w=station(x,1)
    bot=station(x,2)-1.15/S
    rise=(top-bot)*np.sqrt(np.maximum(0.,1-(y/w)**2))
    return (bot+top-rise)/2,(bot+top+rise)/2,w


def skin(x,y):
    # y=9 and the interpolated row at y=13 of root_data.
    t=(y-9)/9
    le=np.where(y<9,58+13.5*t,58+8*t)
    te=np.where(y<9,103-7*t,103-2.2*t)
    f=(x-le)/(te-le)
    th=np.where(y<9,3.9-.4*t,3.9+(5.4-4/9*.8-3.9)*(y-9)/4)
    lower=10.35+(y-18)*np.tan(np.radians(7))-.1*np.where(y<9,y/9,(13-y)/4)
    return lower+th*np.interp(f,*UPPER.T),f


def cap(x,y,z):
    """AM4 FB1: remove only the exposed elliptical crown over the chord.
    The skin and the remaining ellipse move together after this trim."""
    upper,f=skin(x,y)
    _,c,w=loft(x,y)
    return np.where((f>=0)&(f<=1)&(y<w)&(c>=upper),np.minimum(z,upper),z)


def wf():
    # Same x=88..103 and 0.05 y spacing as build.py. The fuselage
    # is the constant section (69..121) including the C31 belly lift.
    x,y=np.meshgrid(np.arange(88.,104.),8.4+np.arange(1,61)*.05,indexing="ij")
    upper,f=skin(x,y)
    _,c,w=loft(x,y)
    q=(c-15.4)/(9.4+1.70/S)
    live=(y<w)&(f>=0)&(f<=1)&(y>9.1985*np.sqrt(np.maximum(0.,1-q*q)))
    def scan(z):
        return np.max(np.where(live,(z-upper)*S,-np.inf),axis=1)
    base=scan(c)
    new=scan(np.where(y*S>20.31,cap(x,y,c),c))
    wrong=scan(c+3.240/S)
    ok=np.isfinite(base)
    assert np.all(new[ok]<=base[ok])
    # Report the exposed, changed region separately. The maximum inside
    # the frozen centre section is unchanged by definition.
    live&=y*S>20.31
    base,new,wrong=scan(c),scan(cap(x,y,c)),scan(c+3.24/S)
    ok=np.isfinite(base)
    # Lowering FAIR_TOP would drag the lower contour with it. Even at
    # maximum half breadth, the y=24 decrease exceeds the .10 limit.
    loss=(12.3-10.647)*S/2*(1-np.sqrt(1-(24/(11.35*S))**2))
    return base[ok],new[ok],wrong[ok],loss


def rings(top=12.3):
    """Original Boolean operand in aircraft mm: build.py lines 986–991."""
    x=52+86*np.arange(73)/72
    w,b=station(x,1),station(x,2)-1.15/S
    a=np.arange(48)*np.pi/24
    return S*np.stack([np.broadcast_to(x[:,None],(73,48)),w[:,None]*np.cos(a),
                       ((b+top)[:,None]+(top-b)[:,None]*np.sin(a))/2],axis=-1)


def station_wf(hi):
    """AM31: maxima over the exposed part of each individual X section.
    Retain local growth as well, distinct from the per-station peak.
    """
    x,y=np.meshgrid(np.arange(128.,228.,2.),np.unique(np.r_[20.31+np.arange(96)*.05,
                                                           21.01893044,21.02,25.06]),indexing="ij")
    upper,f=skin(x/S,y/S)
    _,c,w=loft(x/S,y/S)
    live=(f>=0)&(f<=1)&(y<w*S)
    raw=np.where(live,(c-upper)*S,-np.inf)
    def protrusion(dz):
        return np.maximum(0.,raw-dz)
    source=protrusion(0.)
    actual=protrusion(hi(y,0.))
    # Restore the untrimmed ellipse over installed1's AM3 blade.
    wrong=protrusion(-3.65*np.clip((y-20.31)/(21.01893-20.31),0.,1.))
    return np.column_stack([x[:,0],source.max(1),actual.max(1),wrong.max(1),
                            actual.max(1)-source.max(1),(actual-source).max(1)])
