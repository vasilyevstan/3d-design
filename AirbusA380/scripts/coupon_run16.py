"""Section 14 nose mortise. Geometry in assembly coordinates until placement."""
from coupon_run15 import specimens as base,section,pin
from coupon_wheels import box,prism

def build(low,g=.08,roof=6.60,z=4.586,lx=2.40,control=""):
    w=2.9 if control=="removed" else 1.38+g
    c=prism([(-.622,3.2),(.622,3.2),(1.38,3.958),(1.38,roof),(-1.38,roof),(-1.38,3.958)],1,0,0,0)
    h=low.trim_by_plane((0,0,-1),-3.20)+(c-prism(section(.08),1.2,0,0,z))
    f=box(-lx,-1.95,z-.85,2*lx,3.90,.85)-box(-w,-.60,z-1,2*w,1.20,2)-prism(section(.05),5,0,0,z)
    k=box(-lx,-1.95,z,2*lx,3.9,roof+.8-z)-box(-w,-.60,z-1,2*w,1.2,roof+.25-z+1)
    k-=prism(section(.05),5 if control=="through" else 3,0,0,z)
    return h,f,k

def specimens(args):
    t=args.mortise
    if t=="bigpin":args.pin_test="oversize"
    for name,_,p,m in base(args):
        g={"spaced":.18,"short":.125}.get(t,args.slot); roof=5.60 if t=="short" else args.roof
        z=4.286 if t=="low" else args.zc
        h,f,k=build(p["host"],g,roof,z,args.leg_x,t)
        p.update(host=h,fork=f.translate((11,0,.85-z)),keeper=k.rotate((180,0,0)).translate((18,0,roof+.80)))
        m["pin15"]["axis_z"]=z
        m["mortise"]=dict(control=t,g=g,roof=roof,z=z,leg_x=args.leg_x)
        yield name,"M",p,m
