"""J-E v2 installation specimen, in mm: registered bonded foot, strut and J1.
Not a load-accepted latch or a complete bay. +X aft; origin at the axle.
"""
import math
from coupon_joints import _xz,_box,_circle

REG=[(.50,10.75),(.40,10.65),(.40,10.85),(.60,10.65),(.60,10.85)]
REG7=[(.475,10.90),(.40,10.80),(.40,11.),(.55,10.80),(.55,11.)]
REG16=[(e,h) for e in (.40,.475,.55) for h in (9.50,9.60,9.70)]

def build(e,h,trim=False):
    top=7.476
    end=1.30 if trim else 2.40
    pads=_box(-2.40,-1.90,-.80,.80,top,top+.32)+_box(end-.50,end,-.80,.80,top,top+.32)
    span=_box(-2.40,end,-.80,.80,top+.24,top+.80)
    leg=pads+span+_xz([(-1.65,top+.79),(min(end,1.65),top+.79),(.55-e,h+.05),(-.55-e,h+.05)],-.47,.47)
    # Moving centre eye with integral pin; two stationary cheek races,
    # joined behind the pivot, stay in the cassette frame during the sweep.
    leg+=_xz(_circle(.88,h).translate((-e,0)),-.47,.47)
    leg+=_xz(_circle(.50,h).translate((-e,0)),-1.38,1.38)
    ring=_circle(1.25,h).translate((-e,0))-_circle(.80,h).translate((-e,0))
    boss=_xz(ring,-1.37,-.77)+_xz(ring,.77,1.37)
    for a,b in [(-1.37,-.77),(.77,1.37)]:
        boss+=_box(-e+1.10,-e+1.89,a,b,h-.40,h+.40)
    boss+=_box(-e+1.47,-e+1.89,-1.37,1.37,h-.40,h+.40)
    assert len(leg.decompose())==len(boss.decompose())==1
    return {"strut":leg,"J1boss":boss}

def specimens(args):
    # Lay flat side on bed. Record EXACT inverse transforms for packed check.
    for i,(e,h) in enumerate(REG16 if args.je16 else REG7 if args.je7 else REG):
        pp={};tf={}
        for j,(k,v) in enumerate(build(e,h,args.je16).items()):
            v=v.rotate((90,0,0));box=v.bounding_box()
            xyz=(7*j,h,-box[2]);pp[k]=v.translate(xyz);tf[k]=xyz
        yield "JEreg"+str(i),"E",pp,dict(kind="J-E",e=e,h=h,print_shift=tf)
