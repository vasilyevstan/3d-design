"""Section 16.1b CAD preflight: paired tilted-axis surfaces of revolution.

Not a packed/sliced door clearance test. Reject interference before committing
hardware to a coupon. Coordinates in mm; the negative-Y leaf is a reflection.
"""
import json,sys,math
from pathlib import Path
import numpy as np
import manifold3d as md
from scipy.spatial.transform import Rotation
from coupon_je_v2 import bottom,sec

def inner(x,y,dz):
    c,b,a=sec(x,dz)
    return c-(b-.60)*np.sqrt(np.maximum(0,1-(y/(a-.60))**2))

def skin(dz):
    xs=np.unique(np.r_[np.linspace(2.65,11.50,121),4.,8.])
    # Mesh the lower half-ring in y. Truncate outboard of the working seam,
    # inside the inner ellipse even at the foremost end station.
    xx,t=np.meshgrid(xs,np.linspace(0,1,55),indexing="ij")
    _,_,a=sec(xx,dz); yy=.075+t*(np.minimum(4.0,a-.62)-.075)
    z=bottom(xx,yy,dz)
    xyz=np.vstack([np.c_[xx.ravel(),yy.ravel(),w.ravel()] for w in (z,inner(xx,yy,dz))])
    I=np.arange(len(z.flat)).reshape(z.shape);n=I.size;faces=[]
    for a,b,c,d in zip(I[:-1,:-1].flat,I[1:,:-1].flat,I[1:,1:].flat,I[:-1,1:].flat):
        faces.extend([[a,c,b],[a,d,c],[n+a,n+b,n+c],[n+a,n+c,n+d]])
    edge=np.r_[I[:,0],I[-1,1:],I[-2::-1,-1],I[0,-2:0:-1]]
    for a,b in zip(edge,np.roll(edge,-1)):faces.extend([[a,b,b+n],[a,b+n,a+n]])
    m=md.Manifold(md.Mesh64(xyz,np.asarray(faces,dtype=np.uint64)))
    assert m.status()==md.Error.NoError and m.volume()>0
    return m

def axis(xf,xs,dz,h2):
    a,b,c,d=(.40,1.80,1.,1.40) if h2 else (.70,.40,.70,.40)
    P=np.array([xf,2.75+a,inner(xf,2.75,dz)+b])
    Q=np.array([xs,2.75+c,inner(xs,2.75,dz)+d]);u=Q-P;u/=np.linalg.norm(u)
    return P,u

def panels(xf,xs,dz,planar=False,h2=False,gap=.15):
    P,u=axis(xf,xs,dz,h2)
    x=np.unique(np.r_[np.linspace(2.52,11.7,161),xf,xs,4.,8.])
    E=np.column_stack([x,np.full(len(x),2.75),bottom(x,2.75,dz)])-P
    s=E@u;r=np.linalg.norm(E-s[:,None]*u,axis=1)
    sf,sa=s[np.searchsorted(x,[xf,xs])]
    def lathe(offset):
        prof=np.vstack(([0,s[0]],np.c_[r+offset,s],[0,s[-1]]))
        solid=md.CrossSection([prof]).revolve(256)
        y=np.array([0,1.,0])-u*u[1];y/=np.linalg.norm(y)
        basis=np.column_stack((y,np.cross(u,y),u,P))
        return solid.transform(basis)
    shell=skin(dz);d=P@u
    in_span=lambda m,f,a:m.trim_by_plane(u,d+f).trim_by_plane(-u,-d-a)
    core=in_span(shell,sf,sa)
    if planar:
        leaf=core.trim_by_plane((0,-1,0),-2.75)
        fixed=in_span(shell,sf-.15,sa+.15).trim_by_plane((0,1,0),2.75+gap)
    else:
        leaf=(core-lathe(0)).trim_by_plane((0,-1,0),-3.45)
        fixed=in_span(shell,sf-.15,sa+.15)^lathe(-gap)
    # Do not subtract a coplanar clipped copy from the original mesh: Boolean
    # slivers with near-zero volume can have a spurious finite reach.
    frames=[shell.trim_by_plane(-u,-d-sf+.15),shell.trim_by_plane(u,d+sa+.15)]
    ends=md.Manifold.batch_boolean(frames,md.OpType.Add)
    projected=lambda m:(np.asarray(m.to_mesh64().vert_properties)-P)@u
    assert projected(frames[0]).max()<=sf-.14999 and projected(frames[1]).min()>=sa+.14999
    assert all(v.status()==md.Error.NoError and v.volume()>0 for v in [leaf,fixed,ends])
    return P,u,leaf,fixed,ends

def run(p,xf,xs,h2=False,gap=.15):
    out=[]
    for dz in (0.,.30):
        for control in (False,True):
            P,u,leaf,fixed,ends=panels(xf,xs,dz,control,h2,gap)
            vs=np.asarray(leaf.to_mesh64().vert_properties)-P
            err=np.linalg.norm(vs-np.outer(vs@u,u),axis=1).max()*math.radians(.5)/2
            closed=leaf.mirror((0,1,0));mins={};inter={}
            for beta in np.arange(0.,95.001,.5):
                rot=Rotation.from_rotvec(math.radians(beta)*u).as_matrix()
                w=leaf.transform(np.column_stack((rot,P-rot@P)))
                for k,v,m in [("edge",fixed,1),("end",ends,1),("other_closed",closed,1),("both",w.mirror((0,1,0)),2)]:
                    gap=w.min_gap(v,.70);volume=(w^v).volume() if gap<1e-6 else 0
                    mins[k]=min(mins.get(k,(float("inf"),)),(gap-m*err,beta,gap))
                    inter[k]=max(inter.get(k,(0,0)),(volume,beta))
            out.append(dict(dz=dz,planar=control,xf=xf,xs=xs,half_step=err,
                            axis=P.tolist(),direction=u.tolist(),minimum=mins,intersection=inter))
            print("CAD seam preflight",dz,control,mins,inter,flush=True)
            fn=f"door_H2_g{gap:.2f}.json" if h2 else "door_preflight.json"
            (p/fn).write_text(json.dumps(out,indent=2)+"\n")
if __name__=="__main__":run(Path(sys.argv[1]),float(sys.argv[2]),float(sys.argv[3]),"--h2" in sys.argv,.20 if "--g20" in sys.argv else .15)
