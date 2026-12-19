"""R10.10, in world mm; no dependence on Blender or on measured acceptance."""
import math
import numpy as np

END=1.39
def profile(rows,x):
    a=np.asarray(rows)
    return [float(np.interp(x,a[:,0],a[:,j])) for j in (1,2,3)]
def point(row,c,datum):
    t,b,w=row
    return np.array([w*math.sin(c),datum+(t+b+(t-b)*math.cos(c))/2])
def positions(rows,x,c,datum):
    tr=point(profile(rows,x),c,datum)
    old=point(profile([rows[0],rows[-1]],x),c,datum)
    return tr,old
def held(rows,x,c,datum):
    t,h=positions(rows,x,c,datum)
    # One mm in vertical height spans at least one mm of meridian arc.
    # Preserve the cone inside either closed lip box.
    u=max(0.,min(1.,(min(h[1],t[1])-13.37)/1.))
    return (h-t)*(1-u*u*(3-2*u))
def yz(rows,x,c,datum,start=.40,control=None):
    t,h=positions(rows,x,c,datum)
    if control=="cone":return h
    if x>=END:return t+held(rows,x,c,datum)
    if x<=start or control=="kink":return t
    v=held(rows,END,c,datum);d=(held(rows,END+.00001,c,datum)-held(rows,END-.00001,c,datum))/.00002
    u=(x-start)/(END-start)
    return t+u*u*(3-2*u)*v + u*u*(u-1)*(END-start)*d
