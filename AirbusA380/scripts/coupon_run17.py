"""Section 14.8–9, all dimensions mm. Cut groove floor in each leg's print frame."""
import math
import manifold3d as md
from coupon_run15 import specimens as base,section
from coupon_wheels import box,prism

def terraced(cutter,first_only=False):
    a=cutter.bounding_box();answer=cutter
    for k in range(1,70):
        lo=0 if k==1 else .20+.12*(k-2); hi=.20+.12*(k-1)
        if hi<=a[2]+1e-8 or lo>=a[5]-1e-8:continue
        slab=cutter.trim_by_plane((0,0,1),lo).trim_by_plane((0,0,-1),-hi)
        if not slab.is_empty():
            answer+=slab.project().extrude(hi-lo).translate((0,0,lo))
            if first_only:break
    return answer

def specimens(args):
    t=args.mortise
    if t=="bigpin":args.pin_test="oversize"
    for name,_,p,m in base(args):
        z=4.286 if t=="low" else 4.586 if t=="lowthick" else 4.636
        g={"spaced":.18,"short":.125}.get(t,.08); roof=5.60 if t=="short" else 6.65
        top=z+2.84 if t!="short" else roof+.826
        thick=.85 if t=="thin" else .92; w=2.9 if t=="removed" else 1.38+g
        outer=prism([(-.622,3.2),(.622,3.2),(1.38,3.958),(1.38,roof),(-1.38,roof),(-1.38,3.958)],1,0,0,0)
        if args.crown_radius:
            R=args.crown_radius;zt=args.fillet_end
            pts=[]
            for h in sorted({3.20,min(zt,3.958),zt}):
                w0=min(1.38,.622+h-3.20)
                for j in range(4):
                    for n in range(17):
                        a=math.pi*(j+n/16)/2
                        pts.append([(1 if j in (0,3) else -1)*(w0-R)+R*math.cos(a),
                                    (1 if j<2 else -1)*(.5-R)+R*math.sin(a),h])
            outer=md.Manifold.hull_points(pts)+outer.trim_by_plane((0,0,1),zt)
        hole=prism(section(.08),1.2,0,0,z)
        p["host"]=p["host"].trim_by_plane((0,0,-1),-3.20)+(outer-(terraced(hole) if args.terrace_bore else hole))
        fork=box(-2.4,-1.95,0,4.8,3.9,thick)-box(-w,-.60,-.1,2*w,1.20,thick+.2)
        groove=prism(section(.05),5,0,0,thick)
        p["fork"]=(fork-(groove if t=="thin" else terraced(groove,True))).translate((11,0,0))
        # An inverted keeper: start the 45-degree transition above the untouched pin seat.
        height=top-z
        yz=[(-1.05,0),(1.05,0),(1.05,max(0,height-1.8)),(1.95,height-.90),
            (1.95,height),(-1.95,height),(-1.95,height-.90),(-1.05,max(0,height-1.8))]
        k=prism(yz,4.8,0,0,0).rotate((0,0,90))-box(-w,-.60,top-roof-.25,2*w,1.20,height+.1)
        groove=prism(section(.05),5 if t=="through" else 3,0,0,height)
        p["keeper"]=(k-terraced(groove,True)).translate((18,0,0))
        m["pin15"]["axis_z"]=z
        m["mortise"]=dict(control=t,g=g,roof=roof,z=z,leg_x=2.40,top=top,thick=thick,shift=.05,terrace_bore=args.terrace_bore)
        m["corner_fillet"]={"radius":args.crown_radius,"z_end":args.fillet_end}
        rib=getattr(args,"rib",None)
        if getattr(args,"aft_trim",False) or rib:
            for key,origin in (("fork",11),("keeper",18)):
                orig=p[key];clip=orig.trim_by_plane((-1,0,0),-(origin+1.50))
                if rib:
                    end={"long":2.40,"short":1.80,"flare-long":2.40,"flare-short":1.80}.get(rib,1.93)
                    deepfork=rib in ("flare-ramp","wedge","wedge-deep","wedge686","square-deepfork")
                    if deepfork and key=="fork":end=2.25
                    if rib=="wedge-deep" and key=="keeper":end+=.05
                    ymax=.62 if rib=="narrow" else .65
                    zmax=top if rib in ("tall","flare-tall") else 6.55 if rib=="low" else 6.60
                    if key=="keeper" and rib.startswith("wedge"):zmax=6.86 if rib=="wedge686" else 7.25
                    lo,hi=(0,thick) if key=="fork" else (top-zmax,top-z)
                    # Intersect pre-existing stock: never fill the 1.46 mortise.
                    if rib.startswith("flare") or deepfork:
                        ymax=.90 if rib=="flare90" else 1.07
                        flat=ymax-.25
                        poly=[(1.46,-ymax),(end-.25,-ymax),(end,-flat),(end,flat),(end-.25,ymax),(1.46,ymax)]
                        ribstock=md.CrossSection([poly]).extrude(hi-lo).translate((origin,0,lo))
                        if rib=="flare-ramp" and key=="keeper":
                            # print-frame X advance .08 per .12 Z. Never add
                            # stock above the ruled installed Z6.60 ceiling.
                            ramp=prism([(1.46,lo),(1.50,lo),(end,lo+(end-1.50)*1.5),
                                        (end,hi),(1.46,hi)],2*ymax,origin,0,0)
                            ribstock=ribstock^ramp
                        if rib.startswith("wedge") and key=="keeper":
                            # Same 45° plan flanks, clipped by the moving X cap
                            # and by the actual tapered keeper, not an AABB.
                            ramp=prism([(1.46,lo),(1.50,lo),(end,top-6.60),
                                        (end,hi),(1.46,hi)],2*ymax,origin,0,0)
                            ribstock=ribstock^ramp
                    else:ribstock=box(origin+1.30,-ymax,lo,end-1.30,2*ymax,hi-lo)
                    clip+=orig^ribstock
                oc=getattr(args,"outer_cheek",None)
                if key=="keeper" and oc:
                    assert rib=="wedge"
                    # Add only the ruled outer skin, not a new mortise face.
                    wide=1.09 if oc=="109" else 1.10
                    zh=7.25 if oc=="extended" else 6.60
                    for side in (-1,1):
                        yz=[(side*1.05,top-6.30),(side*wide,top-6.30),
                            (side*wide,top-zh),(side*1.05,top-zh-(wide-1.05))]
                        band=md.CrossSection([yz if side<0 else yz[::-1]]).extrude(4.33).rotate((90,0,90)).translate((-2.40+origin,0,0))
                        assert band.volume()>0
                        clip+=band
                    m["outer_cheek"]=dict(limit=wide,z0=6.30,z1=zh,transition=wide-1.05)
                    if args.vertical_foot:
                        foot=clip.trim_by_plane((0,0,-1),-.44).project().extrude(.44)
                        clip+=foot;m["outer_cheek"]["vertical_bed_foot_to"]=.44
                    if args.bed_lip:
                        assert not args.vertical_foot
                        a=args.bed_lip
                        lip=md.CrossSection([[(1.35,-1.05),(a-.23,-1.05),(a,-.82),(a,.82),
                                               (a-.23,1.05),(1.35,1.05)]]).extrude(.12).translate((origin,0,0))
                        clip+=lip;m["outer_cheek"]["L1_only_lip"]=[a,.12,.82,1.05]
                        if args.lateral_bed_lip:
                            assert a==1.70
                            # Same 45° aft flare; full-width side support confined
                            # to layer one, no change to L2 or the loaded mortise.
                            front=args.forward_lip if args.forward_lip is not None else -2.40
                            profile=[(front,-1.10),(a-.28,-1.10),(a,-.82),
                                     (a,.82),(a-.28,1.10),(front,1.10)]
                            clip+=md.CrossSection([profile]).extrude(.12).translate((origin,0,0))
                            m["outer_cheek"]["L1_only_y"]=1.10
                            if args.forward_lip is not None:m["outer_cheek"]["L1_only_x_front"]=front
                p[key]=clip
            m["aft_trim"]=dict(max_x=1.50,shoe_aft_x=[.80,1.30],
                fork_to_keeper_bond_rectangles_xy=[
                    [-2.40,-1.90,-1.95,1.95],[.56,1.30,-1.95,-.60],[.56,1.30,.60,1.95]],
                pin_seat="existing x=0 seat retained; no offset aft seat")
            if rib:m["aft_trim"]["rib"]=dict(variant=rib,x_end=end,y_half=ymax,z_top=zmax,
                                             fork_end=2.25 if deepfork else end)
        yield name,"U",p,m
