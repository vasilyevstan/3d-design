"""Section 16.1u: internal hook and fixed bore on the H2 tilted axis.

Lengths in mm. Bore centres specified by world x, all bearings coaxial.
Print frame axes: bed X outboard, bed Y toward bay, bed Z along hinge.
"""
import math
import numpy as np
import manifold3d as md
from scipy.optimize import brentq
from coupon_door_seam import axis,panels,inner,bottom

class NoSkinRoot(ValueError): pass

def axes(dz):
    p,u=axis(3.04,10.40,dz,True)
    ey=np.array([0,1.,0])-u*u[1];ey/=np.linalg.norm(ey)
    ez=np.cross(u,ey)
    return p,u,ey,ez,np.column_stack((ey,ez,u,p))

def unit(x,dz,bore=1.16,length=.80,straight=False,angle=92.,vfit=False):
    p,u,ey,ez,T=axes(dz);s=(x-p[0])/u[0];rb=bore/2;ro=rb+(.60 if vfit else .49)
    if vfit:assert bore==1.20
    c=lambda r:md.CrossSection.circle(r,96)
    cyl=lambda r,h,z:c(r).extrude(h).translate((0,0,z))
    cone=lambda r1,r2,z:md.Manifold.cylinder(abs(r2-r1),r1,r2,96).translate((0,0,z))
    def at_skin(plane,y,fun):
        def q(t):return np.array([t,y,fun(t,y,dz)])
        residual=lambda t:(q(t)-p)@u-plane
        if residual(.65)*residual(14.)>0:raise NoSkinRoot(f"axial plane {plane:.6f}, y={y}: no root station in stock")
        t=brentq(residual,.65,14.)
        return np.array([(q(t)-p)@ey,(q(t)-p)@ez])
    lo=s-length/2;hi=s+length/2
    # Shared conical faces z = K-r. Normal separation .20; intersections
    # with the cylindrical journal terminate at r=rb and r=.42.
    K=lo+rb;normal_gap=.28 if vfit else .20;gap=normal_gap*math.sqrt(2);zrim=K-ro-gap
    def shoulder(z,core=.42):return cone(ro,core,z)
    boss=(cyl(ro,hi-(lo+rb-ro),lo+rb-ro)-shoulder(lo+rb-ro,rb))-cyl(rb,4,lo-1.)
    top=shoulder(zrim);plate=cyl(ro,.64,zrim-.64)+top
    # A full 45-degree apex (v) prevents a flat Ø.84 ceiling appearing on
    # the underside. The top still has a Ø.84 flat founding the trunnion.
    inner_tip=0. if vfit else .42
    plate-=shoulder(zrim-.64,inner_tip)
    pin=cyl(.42,hi-(zrim+ro-.42),zrim+ro-.42-.001)+cone(.42,.32,hi-.001)
    # Radial spoke and arcuate hook lead away from the closed fixed skin;
    # only attach to the leaf after passing beyond its revolution radius.
    mid=zrim-.32;target=at_skin(mid,1.15,lambda t,y,d:inner(t,y,d)-.15)
    radius=np.linalg.norm(at_skin(mid,2.75,bottom))+.39
    a0=math.radians(angle);a1=math.atan2(target[1],target[0])%(2*math.pi)
    hw=.275
    def stroke(pts):
        nodes=[c(hw).translate(q) for q in pts]
        return md.CrossSection.batch_boolean([md.CrossSection.batch_hull([a,b]) for a,b in zip(nodes,nodes[1:])],md.OpType.Add)
    direction=lambda t:np.array([math.cos(t),math.sin(t)])
    if straight: pts=[target/np.linalg.norm(target)*.92,target]
    else:
        pts=[direction(a0)*.92]+[direction(t)*radius for t in np.linspace(a0,a1,32)]+[target]
    arm=stroke(pts).extrude(.64).translate((0,0,zrim-.64))
    throat=md.CrossSection.batch_hull([c(.42),c(hw).translate(pts[0] if straight else direction(a0)*ro)])
    # Only the trunnion circles the axis. The conical spoke is a sector,
    # not a moving annulus requiring an exterior cavity.
    plate = plate ^ throat.extrude(3).translate((0,0,zrim-.7))
    # The hook root lies on the same ruled underside as the spoke. Do not
    # leave a square heel poking down through the 45-degree male stop.
    arm-=shoulder(zrim-.64,inner_tip)
    moving=plate+pin+arm
    # Fixed male stop, separated normal to the spoke underside.
    zbase=zrim-.64-gap
    stop=shoulder(zbase,inner_tip)+cyl(ro,.24,zbase-.24)
    def root(z,ht):
        # Side-skin root embedded only from the interior; exterior is never cut.
        xy=at_skin(z+ht/2,3.55,lambda t,y,d:inner(t,y,d)-.15)
        return md.CrossSection.batch_hull([c(.30).translate(xy),c(.52)]).extrude(ht).translate((0,0,z))
    stop+=root(zbase-.24,.24)
    boss+=root(hi-.35,.35)-cyl(rb,1.,hi-.50)
    pieces={k:v.transform(T) for k,v in dict(boss=boss,stop=stop,hook=moving).items()}
    return pieces,dict(x=x,s=s,axial_length=length,pin=.84,bore=bore,outer=2*ro,
                       hook_radius=radius,spoke_angle=angle,spoke_z=zrim-.64,cone_K=K,cone_normal_gap=normal_gap)

def build(dz,xs,bore,long_first,straight,angle,vfit,bed_tilt,split):
    p,u,ey,ez,T=axes(dz);_,_,leaf,fixed,ends=panels(3.04,10.40,dz,False,True,.15)
    notes=[]
    for i,x in enumerate(xs):
        t,m=unit(x,dz,bore,1.20 if i==0 and long_first else .80,straight,angle,vfit)
        m["overlaps"]={k:(v^(leaf if k=="hook" else fixed)).volume() for k,v in t.items()}
        leaf+=t["hook"];fixed+=t["boss"]+t["stop"];notes.append(m)
    # Refuse to export detached print members.
    print("H3 bond witnesses",[(v["x"],v["overlaps"]) for v in notes],flush=True)
    assert all(v["overlaps"]["hook"]>=.02 and min(v["overlaps"].values())>0 for v in notes)
    assert len(leaf.decompose())==len(fixed.decompose())==1
    lap=None
    if split:
        from coupon_h3_lap import pieces,certify
        assert not bed_tilt
        boundary,_,_,_=pieces(dz);lap=certify(dz)
        # A station where this cut would truncate the functional hardware
        # is NOT eligible for the split-bed implementation.
        for i,x in enumerate(xs):
            t,_=unit(x,dz,bore,1.20 if i==0 and long_first else .80,straight,angle,vfit)
            for k,v in t.items():
                assert v.trim_by_plane(-u,-boundary).volume()<1e-7,(x,k,"off module bed")
        fixed=fixed.trim_by_plane(u,boundary)
        leaf=leaf.trim_by_plane(u,boundary)
    R=T[:,:3].T;to_bed=np.column_stack((R,-R@p))
    bodies={"leaf":leaf.transform(to_bed),"frame":fixed.transform(to_bed)}
    tilt=0.
    if bed_tilt:
        def diff(t):
            return bodies["leaf"].rotate((0,t,0)).bounding_box()[2]-bodies["frame"].rotate((0,t,0)).bounding_box()[2]
        tilt=brentq(diff,-5.,0.)
        bodies={k:v.rotate((0,tilt,0)) for k,v in bodies.items()}
    z=min(v.bounding_box()[2] for v in bodies.values())
    if bed_tilt or split:assert all(abs(v.bounding_box()[2]-z)<.001 for v in bodies.values())
    return {k:v.translate((0,0,-z)) for k,v in bodies.items()},dict(axis=p.tolist(),u=u.tolist(),ey=ey.tolist(),
             ez=ez.tolist(),bed_z=z,bed_tilt=tilt,lap=lap,knuckles=notes,dz=dz,scope="one leaf; fixed bore; internal hook; two conical stops")

def specimens(args):
    b,s=build(args.belly_offset,args.h3_x,args.h3_bore,args.h3_long,args.h3_straight,args.h3_angle,args.h3_v,args.h3_bed_tilt,args.h3_split)
    yield "H3_trunnion_leaf","H",b,s
