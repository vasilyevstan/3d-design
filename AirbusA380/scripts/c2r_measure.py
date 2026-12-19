"""C2-R2: section actual triangles; compare with AC34 path 1, not a render.
Usage: c2r_measure.py RUN2 G OUT [REOPENED_NATIVE_FS.npz]
"""
import sys
from pathlib import Path
import numpy as np
from c2r_crown import Graft,Mesh,bed2fs,read,ref,write


def crown_section(v,f,x):
    """Exact upper envelope at X: triangle/plane extrema lie on edges."""
    t=v[f];lo,hi=t.min(1),t.max(1);t=t[(lo[:,0]<=max(x))&(hi[:,0]>=min(x))&(hi[:,2]>20.)]
    e=np.vstack((t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]))
    e=np.where((e[:,0,0]>e[:,1,0])[:,None,None],e[:,::-1],e)
    a,b=e[:,0],e[:,1];out=[]
    for X in x:
        ix=(a[:,0]<=X)&(X<=b[:,0]);u=a[ix];w=b[ix];dx=w[:,0]-u[:,0]
        zz=np.maximum(u[:,2],w[:,2]);good=dx>0
        zz[good]=u[good,2]+(X-u[good,0])/dx[good]*(w[good,2]-u[good,2])
        out.append(float(zz.max()))
    return np.array(out)


def upper(x,z):
    h=[]
    for i,(X,Z) in enumerate(zip(x,z)):
        while len(h)>=2:
            a,b=h[-2:]
            if (z[b]-z[a])*(X-x[b])>(Z-z[b])*(x[b]-x[a]):break
            h.pop()
        h.append(i)
    return np.interp(x,x[h],z[h])


def angles(x,z):
    return np.degrees(np.arctan2(np.diff(z),np.diff(x)))


def profile(x,par,z,goal):
    mask=(x>=9)&(x<=44)&(np.abs(20*x-np.round(20*x))<1e-8)
    X=x[mask];E=z[mask]-goal[mask];P=par[mask]-goal[mask]
    core=X>=12;collar=X<=12
    j=np.where(collar,abs(E)-abs(P),-np.inf).argmax();k=np.where(collar,abs(E),-np.inf).argmax()
    b=collar&(abs(E)>.10)
    spans=[]
    for idx in np.split(np.flatnonzero(b),np.flatnonzero(np.diff(np.flatnonzero(b))!=1)+1):
        if not len(idx):continue
        i,h=int(idx[0]),int(idx[-1]);spans.append([float(X[i]),float(X[h])])
    ri=(8.875<=x)&(x<=44.125)&(abs(8*x-np.round(8*x))<1e-8)
    rx=x[ri];rz=z[ri];dz=abs(np.diff(angles(rx,rz)));c=(rx>=9)&(rx<=12);sag=upper(rx[c],rz[c])-rz[c]
    smax=int(sag.argmax())
    return dict(max_core_abs=float(max(abs(E[core]))),max_core_at=X[core][abs(E[core]).argmax()],
       rows_X9_X12=np.c_[X[collar],E[collar],P[collar]],
       **{"F-6_every_sample_over_010":np.c_[X[b],E[b],P[b]],"F-6_sampled_ranges":spans},
       worst_collar=[X[k],E[k]],largest_regression=[X[j],abs(E[j])-abs(P[j])],collar_nonreg_pass=bool(abs(E[j])-abs(P[j])<=1.e-6),
       through_knots={str(x0):dz[np.where(rx==x0)[0][0]-1] for x0 in (12,16,24)},collar_hull_sag=[rx[c][smax],sag[smax]],
       max_crown_pitch_turn=float(dz[(rx[1:-1]>=12)&(rx[1:-1]<44)].max()),
       max_005_crown_turn=float(np.max(abs(np.diff(angles(X[core],z[mask][core]))))),
       witnesses={str(x0):dict(parent=np.interp(x0,x,par),candidate=np.interp(x0,x,z),change=np.interp(x0,x,z-par),
          target=np.interp(x0,x,goal)) for x0 in (9,9.85,10.5,12,16,24,30.22,43.75,44)})


def main(r,g,out,reopened=None):
    out.mkdir(exist_ok=False);d=r.parent;reg=read(d/"trials1/frozen.json");lay=read(reg["layout"][0])["groups"]
    a=read(r/"ac34-RD1.json");x=np.array(a["x"]);mask=(x>=8.875)&(x<=44.125);x=x[mask];goal=np.array(a["top"])[mask]
    base=np.load(r/"signed-native-bed.npz");data=read(g/"crown.json");res={}
    z=np.load(reopened) if reopened else None
    for tag,sg in (("L",-1),("R",1)):
        fn="Fuselage-"+tag;owner=fn+" | AMS 1";off=np.array(lay[fn]["offset"])
        q=np.load(ref(*data["owners"][fn+"-1.stl"]["mesh"])[0])
        if z is None:
            old=bed2fs(base[owner+"|v"].astype(float),off,sg)
            new=bed2fs(q["v"].astype(float),off,sg);ff=q["f"]
        else:
            old=np.load(d/"native-fs.npz")[owner+"|v"]
            new=z[owner+"|v"];ff=z[owner+"|f"]
        orig=crown_section(old,base[owner+"|f"],x);actual=crown_section(new,ff,x)
        p=profile(x,orig,actual,goal);neg=profile(x,orig,orig,goal);res[tag]=p
        if neg["max_core_abs"]<=.10 or min(neg["through_knots"].values())<=1:
            raise ValueError(("parent swap not rejected",tag,neg))
        p["control_parent_swapped"]={k:neg[k] for k in ("through_knots","max_core_abs","witnesses")}
        with (out/("samples-"+tag+".npz")).open("xb") as h:np.savez_compressed(h,x=x,AC34=goal,parent=orig,graft=actual)
        print("G-F1",tag,p["max_core_abs"],"F-6 range",p["F-6_sampled_ranges"],"worst",p["worst_collar"],"regression",p["largest_regression"],
            "G-F2",p["through_knots"],"collar hull",p["collar_hull_sag"],"; NEGATIVE CONTROL OK parent",neg["through_knots"],flush=True)
    write(out/"profile.json",dict(samples="actual physical triangle/plane upper envelopes, RD1 path 1; counts include both ends",hands=res))


if __name__=="__main__":main(*(Path(v) for v in sys.argv[1:]))
