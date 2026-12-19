"""N1-B §12 isolated variants. No change to other gear or release gates."""
import math
import manifold3d as m
from coupon_nose import specimens as lower, rect
from coupon_wheels import box,prism

C,M=m.CrossSection,m.Manifold
def dish_tyres(w,d,depth,lip,chamfer):
    r,width,pitch,h=w["radius"],w["width"],w["pitch"],w["axis_origin"][2]
    pin=[(.5*math.cos(j*math.pi/4),.5*math.sin(j*math.pi/4)) for j in range(8)]
    rotor=prism(pin,pitch-width+.20,0,0,h)
    for side in (-1,1):
        pp=[(0,-width/2)]
        for s in (-1,1):
            if chamfer and s==side:
                pts=[(r,s*(width/2-.20)),(r-.20,s*width/2)]
                pp.extend(pts[::-1] if s<0 else pts)
            else:
                for j in range(13):
                    a=(12-j if s<0 else j)*math.pi/24
                    pp.append((r-.25+.25*math.cos(a),s*(width/2-.25+.25*math.sin(a))))
        blank=C([pp+[(0,width/2)]]).revolve(120)
        cut=M.cylinder(depth+.02,d/2,d/2,80).translate((0,0,width/2-depth)) if d else M()
        if lip:cut+=M.cylinder(.11,d/2,d/2+.11,80).translate((0,0,width/2-.10))
        if side<0:cut=cut.mirror((0,0,1))
        rotor+=(blank-cut).rotate((-90,0,0)).translate((0,side*pitch/2,h))
    return rotor.trim_by_plane((0,0,1),0)

def host_design(parts,meta,wid,shift,ramp,crown=False):
    old=parts["host"];rows=meta["N1_B"]["rows"];Y=.518094
    # Replace H12 lower terraces on the same overlapping grid, retain its void
    # and the L7+ width. Cut only original material in the ruled edit region.
    cut=box(-2.5,-.6,.31,5,1.2,.8005-.31);new=old-cut
    for k in range(3,7):
        x=wid+(rows[4]["host_halfwidth"]-wid)*(k-3)/4
        rr=.236 if wid==.295 and k==3 else .30
        s=rect(x,Y).offset(-rr,m.JoinType.Round,2.,64).offset(rr,m.JoinType.Round,2.,64)
        z=.20+.12*(k-2);lo=z-(.01 if k==3 else .0005)
        new+=s.extrude(z+.1205-lo).translate((shift if k==3 else 0,0,lo))
    h=meta["wheels"][0]["axis_origin"][2]+2.6;R=.6;rf=.30
    pts=[(0,-1.5)]
    for sign in (-1,1):
        for j in range(17):
            a=(j-16 if sign<0 else j)*math.pi/32
            pts.append((R-rf+rf*math.cos(a),sign*(1.5-rf)+rf*math.sin(a)))
    pin=C([pts+[(0,1.5)]]).revolve(80).rotate((-90,0,0)).translate((0,0,h))
    ends=box(-.8,1.2,h-.8,1.6,.5,1.6)+box(-.8,-1.7,h-.8,1.6,.5,1.6)
    new=(new-ends)+(pin^ends)
    if crown:
        rect0=rect(.45,.40)
        corners=rect0-rect0.offset(-.2,m.JoinType.Round,2.,64).offset(.2,m.JoinType.Round,2.,64)
        new-=corners.extrude(1.10).translate((0,0,h-1.06))-pin
    # Short crown ramp under the end of each pivot; no addition to the pin's
    # bearing OD. Requires a separate clearance recheck, never an automatic pass.
    if ramp:
        for side in (-1,1):
            y0=.38
            yz=[(side*y0,h-.6-.36),(side*(y0+.36),h-.6),(side*(y0+.36),h-.55),(side*y0,h-.55)]
            new+=C([yz if side>0 else yz[::-1]]).extrude(.42).rotate((90,0,90)).translate((-.21,0,0))
    parts["host"]=new

def specimens(args):
    for name,_,parts,meta in lower():
        w=meta["wheels"][0]
        if args.host_width:host_design(parts,meta,args.host_width,args.shift,args.ramp,args.crown)
        if args.mouth:
            parts["rotor0"]=dish_tyres(w,args.mouth,args.depth,args.lip,args.chamfer)
            w["dish_d"]=args.mouth
        if args.dish_table:
            from coupon_run14 import dish_table
            parts["rotor0"],meta["dish_table"]=dish_table(dish_tyres(w,0,.30,False,True),w,args.dish_table,args.retarget)
            w["dish_d"]=1.55
        if args.launch:
            # Replace only the break-neck interval. Shape the small footprint as
            # two pads beneath the two needed Y ends, with an X-running web:
            # total break area <= 0.12384. Extract out of the open lane after break.
            h=w["axis_origin"][2]-.86-.55
            z=h-.07
            tips=box(-.28,-.255,z,.56,.065,.11)+box(-.28,.19,z,.56,.065,.11)
            web=box(-.055,-.20,z,.11,.4,.11)
            parts["host"]=(parts["host"]-box(-.25,-.32,z,.50,.64,.11))+(tips+web)
        if args.pad:
            # Sidewall only, +55°/-55°, radius 1.18, outside the recess and
            # 0.566 radial mm inside the tread. Exit along the outward axle.
            h=w["axis_origin"][2]; yf=(w["pitch"]+w["width"])/2
            for side in (-1,1):
                for sign in (-1,1):
                    x=sign*1.18*math.sin(math.radians(55));z=h-1.18*math.cos(math.radians(55))
                    pad=box(x-.26,yf+.38,0,.52,.52,z+.05)+box(x-.046,yf-.01,z-.046,.092,.46,.092)
                    parts[f"sidepad{side}_{sign}"]=pad if side>0 else pad.mirror((0,1,0))
        meta["trial13"]={k:getattr(args,k) for k in ("mouth","depth","lip","chamfer","host_width","shift","ramp","pad","d100")}
        yield name,"Q",parts,meta
