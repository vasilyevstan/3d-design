"""C3 wing-body fairing in the continuous section, not a union of lofts."""
import numpy as np
from scipy.interpolate import BPoly,PchipInterpolator


def smooth_rows(rows):
    a=np.asarray(rows,float);x=a[:,0];y=a[:,1:];m=PchipInterpolator(x,y).derivative()(x)
    return BPoly.from_derivatives(x,[[v,d,np.zeros_like(v)] for v,d in zip(y,m)])


ROWS=[[45,2,9.2,12.4],[50,6.1,7.3,14.4],[60,9.3,5.38,15.7],
      [75,10.45,4.62,16.05],[93,11.44,4.565,16],[106,11.55,4.93,15.92],
      [115,11.05,5.56,15.3],[124,9.93,6.67,14.98],[133,7.03,8.23,14.77],[139,2.4,10.56,13.43]]
FAIR=smooth_rows(ROWS)


def blend(x,y,z,section=None,low=None):
    """Use a common polar centre inside both operands. Smooth positive
    part is C2 at both limits. No singular intersection curve, no separate
    shell, no application of smoothing across a cut or a root datum."""
    x,y,z=np.broadcast_arrays(x,y,z);ok=(x>45)&(x<139)
    if not ok.any():return y.copy(),z.copy()
    w,lo,hi=FAIR(x[ok]).T
    if low is not None:lo=low(x[ok])
    zc=(lo+hi)/2;rz=(hi-lo)/2
    Y=y.copy();Z=z.copy();v=y[ok];h=z[ok]-zc;rb=np.hypot(v,h)
    rf=rb/np.maximum(np.hypot(v/w,h/rz),1e-14)
    # Local overhang over the primary lobe at the fairing equator.
    if section is None:base=8.5
    else:
        t,b,hw,hc=section
        frac=(zc-b[ok])/(t[ok]-b[ok]);base=hw[ok]*np.sqrt(np.maximum(0,1-((frac-hc)/hc)**2))
    k=np.clip(.5*(w-base),.3,1.5)
    new=np.maximum(rb,rf)+np.maximum(k-abs(rb-rf),0)**3/(6*k*k)
    Y[ok]=v*new/rb;Z[ok]=zc+h*new/rb
    return Y,Z
