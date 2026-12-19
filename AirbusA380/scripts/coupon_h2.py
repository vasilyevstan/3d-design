"""Section 16.1t, discrete full-size H2 hardware and representative door leaf.

The ring and gooseneck are one solid with their leaf; the two pins, their
lugs and the side skin are one fixed member. The exact posed solids are
recovered from the exported meshes by undoing the recorded print transform.
"""
import math
import numpy as np
import manifold3d as md
from scipy.optimize import brentq
from coupon_door_seam import panels,inner,bottom

def build(dz,pin=.80,slots=True):
    p,u,leaf,fixed,ends=panels(3.04,10.40,dz,False,True,.15)
    ey=np.array([0,1.,0])-u*u[1];ey/=np.linalg.norm(ey);ez=np.cross(u,ey)
    frame=np.column_stack((ey,ez,u,p))
    def at(m,s):return m.translate((0,0,s)).transform(frame)
    def anchor(s,y,depth):
        def q(x):return np.array([x,y,inner(x,y,dz)-depth])
        xx=brentq(lambda x:(q(x)-p)@u-s,2.7,11.5)
        v=q(xx)-p;return (v@ey,v@ez)
    circle=lambda r:md.CrossSection.circle(r,128)
    ring=circle(.99)-circle(.53)
    records=[]
    # Ends of the .80 mm axial-long rings remain inside the ruled X intervals.
    for x in (4.80,9.00):
        s=(x-p[0])/u[0]; a=anchor(s,1.75,.16);a=np.asarray(a)
        neck=md.CrossSection.batch_hull([circle(.30).translate(a),circle(.30).translate(a/np.linalg.norm(a)*.80)])-circle(.53)
        mov=at((ring+neck).extrude(.80),s-.40)
        overlap=(mov^leaf).volume()
        assert overlap>1e-4,(x,"detached arm",overlap)
        leaf+=mov
        if slots:
            # Cut only swept hardware, not the leaf or fixed lugs. The slot's
            # angular approximation is conservative: maximum radial sag at
            # the measured arm radius for a 1-degree segment is < .001 mm.
            hull=md.CrossSection.batch_hull([circle(.99),neck])
            stepped=[hull.rotate(i) for i in range(96)]
            cutter=md.CrossSection.batch_boolean(
                [md.CrossSection.batch_hull([a,b]) for a,b in zip(stepped,stepped[1:])],md.OpType.Add)
            cutter=cutter.offset(.151,md.JoinType.Round)
            fixed-=at(cutter.extrude(1.10),s-.55)
        # Two .50 long bosses supporting an integral pin, .16 axial running gap.
        lugs=at(circle(pin/2).extrude(2.12),s-1.06)
        for offset in (-.81,.81):
            yy=3.55 if x<6 else 3.78
            a=anchor(s+offset,yy,.18)
            arm=md.CrossSection.batch_hull([circle(.45),circle(.30).translate(a)])
            lugs+=at(arm.extrude(.50),s+offset-.25)
        overlap=(lugs^fixed).volume()
        assert overlap>1e-4,(x,"detached fixed lug",overlap)
        fixed+=lugs
        records.append(dict(x=x,s=s,axial_length=.80,arm_width=.60,pin=pin,bore=1.06,outer=1.98))
    assert len(leaf.decompose())==len(fixed.decompose())==1
    return p,u,ey,ez,leaf,fixed,ends,records

def specimens(args):
    p,u,ey,ez,l,f,e,kn=build(args.belly_offset,args.door_pin,not args.no_door_slots)
    # Flush on an actual end face, not translated independently: preserve the
    # axial and transverse relationships of the moving/fixed PIP members.
    R=np.stack([ey,ez,u]);T=np.column_stack((R,-R@p))
    bodies={"leaf":l.transform(T),"frame":f.transform(T)}
    z=min(m.bounding_box()[2] for m in bodies.values())
    bodies={k:m.translate((0,0,-z)) for k,m in bodies.items()}
    yield "H2_knuckle_leaf","D",bodies,dict(axis=p.tolist(),u=u.tolist(),ey=ey.tolist(),ez=ez.tolist(),
          bed_z=z,knuckles=kn,dz=args.belly_offset,scope="one leaf and hinged side frame; no detent/end frames on this print")
