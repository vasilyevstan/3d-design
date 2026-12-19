"""§18.1 retained A380 gear. All construction is in installed millimetres.

X aft, Y along each axle, Z up; pitch positive aft axle up. Neither a
print-in-place journal nor an imported truck. The only sacrificial bodies
are in the SAME print volume as their rotor, not in the installed parts.
"""
import math
import manifold3d as md
import numpy as np
from coupon_wheels import box, prism, ref, scale

M, C = md.Manifold, md.CrossSection
H, J = 1.880, 5.
KEY = [(-.622,-1.436),(.622,-1.436),(1.38,-.678),(1.38,2.014),
       (-1.38,2.014),(-1.38,-.678)]


def block(x, X, y, Y, z, Z):
    return box(x,y,z,X-x,Y-y,Z-z)


def circle(r,n=160):
    return [(r*math.cos(t*math.tau/n),r*math.sin(t*math.tau/n)) for t in range(n)]


def shaft(r,y,Y,x=0.,z=J):
    return prism(circle(r),Y-y,x,(Y+y)/2,z)


def section(p,y,Y,x=0.,z=0.):
    return prism(p,Y-y,x,(Y+y)/2,z)


def octagon():
    a=.60; b=a*(math.sqrt(2)-1)
    return [(-b,-a),(b,-a),(a,-b),(a,b),(b,a),(-b,a),(-a,b),(-a,-b)]


def sector(r,R,a,b,y,Y):
    ang=np.deg2rad(np.linspace(a,b,math.ceil(b-a)+1))
    pts=[(d*math.cos(t),d*math.sin(t)) for d,angles in ((R,ang),(r,ang[::-1])) for t in angles]
    return section(pts,y,Y,z=J)


def tyre(w,r,p,x,sign):
    # Inherit the turned R.25 shoulder, .045 ground flat, 8..20 dish
    # sections and .30 deep floor. Do not rotate the dish relative to the tyre.
    pts=[(0,-w/2)]
    for s in (-1,1):
        for i in range(13):
            a=(12-i if s<0 else i)*math.pi/24
            pts.append((r-.25+.25*math.cos(a),s*(w/2-.25+.25*math.sin(a))))
    wheel=C([pts+[(0,w/2)]]).revolve(120).rotate((-90,0,0)).translate((x,sign*p/2,H))
    face=(p+w)/2
    cut=M()
    for k in range(8,21):
        lo=(20+12*(k-2))/100; hi=lo+.12
        v=max(abs(lo-1.70),abs(hi-1.70))
        c=round(min(.721,math.sqrt(.855**2-v*v)-.0867),4)
        cut+=block(x-c,x+c,face-.30,face+.02,lo,hi+.0000001)
    cut+=shaft(.70,face-.29999,face-.25997,x,H)
    return (wheel-(cut if sign>0 else cut.mirror((0,1,0)))).trim_by_plane((0,0,1),0)


def rotor(w,r,p,x,pose,defect):
    lane=p-w
    ax=shaft(.60,-lane/2-.10,lane/2+.10,x,H) if pose=="C-O2" else \
        section(octagon(),-lane/2-.10,lane/2+.10,x,H)
    model=ax+tyre(w,r,p,x,-1)+tyre(w,r,p,x,1)
    if defect=="cutaxle":
        model-=block(x-2,x+2,-.60,.60,-1,5)
    if defect=="flat":
        model=model.trim_by_plane((1,0,0),x-r+.22)
    supports={}
    if pose=="C-O2":
        # Installed -Y tyre goes down on its OUTER face; two opposed
        # straight breaks cross the annulus. +X and -X draw straight out.
        l,u=-lane/2+.12,lane/2-.12
        ring=shaft(1.65,l,u,x,H)-shaft(.98,l-.01,u+.01,x,H)
        if defect=="closedring":
            supports["ring"]=ring
        else:
            for name,xx,X in (("plus",x+.27,x+2),("minus",x-2,x-.27)):
                supports["ring_"+name]=ring^block(xx,X,-4,4,H-2,H+2)
    elif defect!="nopost":
        supports["post"]=block(x-.42,x+.42,-.40,.40,0,H-.60-.24)+ \
                         block(x-.10,x+.10,-.24,.24,H-.60-.241,H-.60-.12)
    return model,supports


def build(unit,pose,defect="nominal",web=False,planar=None,control="master",lane_fit="band",fix=None):
    B=unit=="B1"
    phase187=lane_fit in ("phase68","phase68-x")
    f=ref["loaded_footprint"]["body" if B else "wing"]
    r,w=np.array(f["nominal_tyre_od_width"])*scale; r/=2
    step=f["axle_pitch"]*scale
    pitches=[p*scale for p in (f["wheel_centre_spacing_front_middle_rear"] if B else [f["wheel_centre_spacing"]]*2)]
    xs=[-step,0.,step] if B else [-step/2,step/2]
    angles=[-3.44,95. if B else 17.50]
    lug=.75 if B else .45
    beam=lug
    if planar:
        assert pose=="C-O1" and (web==B) and defect=="nominal"
        assert B or lane_fit=="band"
        if lane_fit=="narrow":lug=.59
        if lane_fit=="centre67" or phase187:lug=.67
    if fix:
        assert planar=="lever" and fix in (("plus06","twowall") if B else ("depth","short"))
    if lane_fit in ("ruled","centre67") or phase187:
        assert B and fix in ("plus06","twowall") and planar=="lever"
    if phase187:assert B and fix=="twowall" and web
    if control in ("old-lug","thin-cheek","weak-lug","starve-short"):assert phase187
    if control=="starved":assert B and fix and planar=="lever"
    if control=="no-datum":assert B and lane_fit=="centre67" and fix
    inner=lug/2+.25
    lane=1.125 if B else .877
    correction=defect in ("corrected","overrotated","corrected-nostops","cheek-inner","eye-boss")
    if correction and B:
        if defect!="eye-boss":
            inner+=.080
            if defect!="cheek-inner":lane+=.080
    # Entire beam fits the P-A central lug lane, including the saddle.
    face=beam/2
    stock_lane=lane;stock_inner=inner
    if planar and B:
        if lane_fit=="band":inner,lane=.705,1.205
        elif lane_fit=="narrow":inner,lane=.545,1.045
        elif lane_fit=="cantilever":inner,lane=lug/2+.25,lug/2+.25+.80
        elif lane_fit=="ruled":inner,lane=.690,1.155
        elif lane_fit=="centre67" or phase187:inner,lane=.640,1.125
        if control=="lane1300":inner,lane=.800,1.300
    ra=.60 if pose=="C-O2" else .60/math.cos(math.pi/8)
    rb=ra+(.0 if defect=="zero" else .20)
    # Host carries ground reaction through the U crown; the lower common
    # saddle is continuous. Both print side-flat. No support inside a bore.
    xmin,xmax=xs[0]-rb-.52,xs[-1]+rb+.52
    host=block(xmin,xmax,-face,face,H,H+rb+.54)
    ret=block(xmin,xmax,-face,face,H-rb-.50,H)
    for x in xs:
        void=shaft(rb,-face-.05,face+.05,x,H)
        host-=void;ret-=void
    # One asymmetric press tongue on the single retainer. +X shoulder
    # carries the .050 interference; the opposed sloped lead has clearance.
    tx=(xs[0]+xs[1])/2
    slot=[(-.68,-.01),(.49,-.01),(.49,.94),(-.39,.94),(-.68,.56)]
    tab=[(-.59,-.02),(.54,-.02),(.54,.79),(.47,.86),(-.32,.86),(-.59,.48)]
    host-=section(slot,-face-.05,face+.05,tx,H)
    ret+=section(tab,-face,face,tx,H)
    ef=lug/2
    host+=block(-.75,.75,-ef,ef,H+rb+.49,J)
    if defect=="keyed":
        host+=section(KEY,-face,face,z=J)
    elif planar:
        host+=shaft(1.64,-ef,ef)
    else:
        host+=shaft(1.56 if defect=="eye-boss" and B else 1.64,-face,face)+sector(1.54,2.74,74,106,-face,face)
    host-=shaft(.80,-face-.05,face+.05)
    # For B1 the central journal must not be filled by the lug/stem union.
    planar_rows=[];members={}
    if planar:
        from wc_planar import recipe,members as make
        planar_rows=recipe(B,planar=="lever",control,face,inner,lane)
        if fix:
            from wc186_geometry import configure
            configure(planar_rows,B,fix,control)
        for i,row in enumerate(planar_rows):
            if lane_fit=="cantilever":row["fixed"]="leg_plus"
            dog,root,active=make(row,ef,abs(xs[-1])+rb+.52,H,rb,control)
            host+=dog
            members[i]=(root,active)
    cutface=max(face,.8) if planar else face+.05
    for x in xs:host-=shaft(rb,-cutface,cutface,x,H)
    if planar and ((lane_fit=="centre67" and control!="no-datum") or
                   (phase187 and control=="old-lug")):
        # A real, integral 31 µm side-flat datum on the inter-journal beam.
        # Without it the .75 beam sets bed Y=-.375 and the .67 lug is NOT
        # centred in the issued layers. Other running faces and all journals
        # are untouched. It is not a virtual bed offset or a new loose part.
        host+=block(1.63,2.52,-.406,-.360,H+.28,H+.86)
    if phase187 and control!="old-lug":
        # Five layers including L1 = .68. The unchanged ±.375 beam/stop
        # cannot bed at -.300. Lay the truck on the opposite flat (+Y)
        # using an integral +.005 land on the SAME inter-journal beam.
        # Bed Z=.380-Y: lug CAD faces at .045/.715, mids .10/.74.
        host+=block(1.63,2.52,.360,.380,H+.28,H+.86)
    if control=="weak-lug":
        # Negative for the actual continuous eye, projected bearing and
        # net ligament. Keep beam, landing datum, stop roots and bolt hole.
        for l,u in ((-.45,-.060),(.060,.45)):
            host-=block(-1.65,1.65,l,u,H+rb+.54,J+1.65)
    parts={"truck":host}
    if defect!="noret":parts["retainer"]=ret
    sup={};wheels={}
    for i,(p,x) in enumerate(zip(pitches,xs)):
        name=f"rotor{i}";parts[name],ss=rotor(w,r,p,x,pose,defect if not i else "nominal")
        sup[name]=ss
        wheels[name]=dict(x=x,pitch=p,width=float(w),radius=float(r),lane=p-w)
    # Radial stop wedges mate with the two radial faces of the moving dog.
    # Side cheeks carry these wedges; their bridge is ABOVE the swept beam.
    # Round Ø1.20 J2 rides in the Ø1.60 truck eye. No key on rotating side.
    p0=74+angles[0]; p1=106+angles[1]
    if correction:
        p0-=(1.628 if B else 1.635)+(1 if defect=="overrotated" else 0)
        p1+=(1.708 if B else 1.475)+(1 if defect=="overrotated" else 0)
    cap=J+(math.hypot(abs(xs[-1])+rb+.52,J-H+rb+.50)+.28 if B else 3.28)
    if web:
        assert B
        pts=np.concatenate([np.asarray(v.to_mesh64().vert_properties)[:,[0,2]]
                            for v in (host,ret)])
        t=np.deg2rad(np.linspace(angles[0],angles[1],2000))
        # Entire central lane, not just an end axle; conservative angular
        # interpolation bound. The tyres never enter this central lane.
        v=pts-[0,J]; h=(v@np.stack((np.sin(t),np.cos(t)))).max()
        cap=J+h+np.linalg.norm(v,axis=1).max()*(1-math.cos((t[1]-t[0])/2))+.25
    depth=3.36 if B else 3.10
    # Narrow section control reproduces just the old two cheeks, not a
    # W-M2 rotor/host or the old print-in-place journal.
    if defect=="thinsection":depth=1.10
    shift=-.40 if defect=="thinsection" else 0.
    armL,armR=shift-depth/2,shift+depth/2
    stop_solids={}
    # Tyres stay lateral to both legs, but the axle crosses both cheeks.
    # Directly relieve its signed swept disk (including PC2 overtravel).
    # Bound unsampled arc error by R*(1-cos(.25deg)), < .0001 mm.
    relief=C()
    for x in xs:
        a=np.deg2rad(np.linspace(angles[0]-1.5,angles[1]+1.5,
                    math.ceil((angles[1]-angles[0]+3)/.5)+1))
        vx=x*np.cos(a)-(H-J)*np.sin(a); vz=J+x*np.sin(a)+(H-J)*np.cos(a)
        disks=[C.circle(ra+.22,96).translate((xx,zz)) for xx,zz in zip(vx,vz)]
        relief+=C.batch_boolean([C.batch_hull([u,v]) for u,v in zip(disks,disks[1:])],md.OpType.Add)
    relief_solid=relief.extrude(4.).rotate((90,0,0)).translate((0,2.,0))
    bandlo=J+min(q[1] for q in KEY)
    # Upper limit of the allowed cheek band: actual 95° swept tyre-top + .10
    # (spinning circular envelope). It is NOT permission to move the web/key.
    theta_hi=np.deg2rad(angles[1])
    bandhi=J+max(x*math.sin(theta_hi)+(H-J)*math.cos(theta_hi) for x in xs)+r+.10
    for s,n in ((-1,"leg_minus"),(1,"leg_plus")):
        if planar and lane_fit=="cantilever" and s<0:continue
        y,Y=sorted((s*inner,s*lane))
        # A nonrotating pin end is flush to each fixed cheek, outside the
        # moving slot. Print each leg half on its OUTSIDE face, pads upwards.
        cheek=block(-2.87,2.87,y,Y,J-1.98,J+2.72)
        cheek+=block(armL,armR,y,Y,J+2.69,cap if web and s>0 else cap+.85)
        cy,cY=sorted((0,s*lane))
        if not web:cheek+=block(armL,armR,cy,cY,cap,cap+.85)
        elif s<0:
            # One actually continuous wide web attached to the minus cheek;
            # not two nominally touching half-webs or a glued centre seam.
            # The other cheek lands against its underside. The roof remains
            # open until the maximum swept Z + .25.
            cheek+=block(armL,armR,-lane,lane,cap,cap+.85)
        if planar and B and (lane_fit in ("band","ruled","centre67") or phase187):
            # Only the .50 cheek in the pin/tyre band translates. The cap,
            # web, fixed key and spindle retain their original lateral datum.
            bare=block(-2.87,2.87,y,Y,J-1.98,J+2.72)+block(armL,armR,y,Y,J+2.69,cap)
            zone=block(-12,12,-2,2,bandlo,min(bandhi,cap))
            if phase187 and s<0:
                # Full cheek, INCLUDING the former uncompensated shoulder
                # below z=3.564. Do not move the web, key, stops or + cheek.
                yi=.640 if control=="thin-cheek" else .595
                cheek=block(-2.87,2.87,-1.125,-yi,J-1.98,J+2.72)
                cheek+=block(armL,armR,-1.125,-yi,J+2.69,cap)
            elif lane_fit=="band":
                cheek=(bare^zone)+(bare-zone).translate((0,s*(stock_lane-lane),0))
            else:
                # The .465 or .485 cheek applies ONLY to the specified band.
                # Reconstruct the original .625..1.125 shell outside it.
                yl,yh=sorted((s*.625,s*1.125))
                orig=block(-2.87,2.87,yl,yh,J-1.98,J+2.72)+block(armL,armR,yl,yh,J+2.69,cap)
                cheek=(bare^zone)+(orig-zone)
            if s<0:cheek+=block(armL,armR,-stock_lane,stock_lane,cap,cap+.85)
        if planar and lane_fit=="cantilever":
            cheek=block(-2.87,2.87,y,Y,J-1.98,J+2.72)+block(armL,armR,y,Y,J+2.69,cap+.85)
        if planar:
            for i,row in enumerate(planar_rows):
                if row["fixed"]==n:
                    root,active=members[i]
                    if B and (lane_fit in ("band","ruled","centre67") or phase187):
                        zone=block(-12,12,-2,2,bandlo,min(bandhi,cap))
                        root=(root^zone)+(root-zone).translate((0,s*(stock_lane-lane),0))
                    cheek+=root+active
        if planar and lane_fit=="cantilever":
            cheek-=shaft(.575,y-.1,Y+.1)
        elif s>0:
            # §14.2 crown shape/width; only Y scaled. Four side lands
            # are stationary: the spindle and this seat do not articulate.
            cs=C([KEY]).offset(.08,md.JoinType.Miter)
            extra=.2 if planar else .01
            for contour in cs.to_polygons():cheek-=section(contour,y-extra,Y+extra,z=J)
        else:
            cheek-=shaft(.68,-2.,0.) if B and (lane_fit in ("ruled","centre67") or phase187) else shaft(.68,y-.01,Y+.01)
        if s==-1 and not planar:
            for lab,aa,bb in (("lower",p0-15,p0),("upper",p1,p1+15)):
                # Most of each root sits in the -Y cheek. Pad does not
                # cross the fixed crown/key at +Y.
                pad=sector(1.76,2.74,aa,bb,y,face+.02)
                stop_solids[lab]=pad
                if defect not in ("nostops","keyed","corrected-nostops"):cheek+=pad
            if defect=="keyed":
                for xx,X in ((-1.94,-1.46),(1.46,1.94)):
                    cheek+=block(xx,X,y,face+.02,J-.92,J+2.264)
        parts[n]=cheek-relief_solid
    pin_i,pin_o=(.625,1.125) if planar and B and (lane_fit in ("ruled","centre67") or phase187) else \
        (stock_inner,stock_lane) if planar and B and lane_fit=="band" else (inner,lane)
    parts["keypin"]=section(KEY,pin_i,pin_o,z=J)+shaft(.60,-pin_o+.05,pin_i+.02)
    if planar and lane_fit=="cantilever":parts["keypin"]=shaft(.60,-ef-.04,lane)
    if planar and control=="cutloop":
        assert B and lane_fit=="narrow"
        # A physical slit in a Y suffix of the eye only, stopping at a
        # surviving narrow axial prefix. No cutter crosses a tyre or journal.
        parts["truck"]-=block(-1.90,-.68,-ef+.14,.9,J-.25,J+.25)
    if planar and control=="thinpin":
        assert B and lane_fit=="cantilever"
        # Measured weak-root control: retain the original press surfaces,
        # notch the shaft JUST on the free side, Ø.68 over .34 mm.
        region=shaft(.75,inner-.36,inner-.02)-shaft(.34,inner-.37,inner-.01)
        parts["keypin"]-=region
    # Every active part and every breakaway mask has one explicit map, from
    # installed coordinates to this bed. No shared-build registration edits.
    trans={}
    def mount(n,angle,x,y,z=None):
        a=math.radians(angle)
        R=np.array([[1.,0,0],[0,round(math.cos(a),12),-round(math.sin(a),12)],
                    [0,round(math.sin(a),12),round(math.cos(a),12)]])
        if planar and B and (n=="leg_plus" or (lane_fit=="phase68-x" and n=="leg_minus")):
            from wc_planar import top_rotation
            R=top_rotation(planar_rows[1]["beta"] if n=="leg_plus" else 90.)
        b=parts[n].transform(np.c_[R,[0,0,0]]).bounding_box()
        T=np.eye(4);T[:3,:3]=R
        T[:3,3]=[x-(b[0]+b[3])/2,y-(b[1]+b[4])/2,-b[2] if z is None else z]
        trans[n]=T.tolist()
    for i,n in enumerate(wheels):mount(n,90 if pose=="C-O2" else 0,10*i,0)
    for n,aa,xx,yy in (("truck",90,2,12),("retainer",90,18,12),
                        ("leg_minus",90,0,26),("leg_plus",-90,15,26),("keypin",-90,25,24)):
        if n=="truck" and phase187 and control!="old-lug":aa=-90
        if n in parts:mount(n,aa,xx,yy)
    more={} if not planar else dict(stop_design=planar,stop_control=control,lane_fit=lane_fit,
        stop_faces=planar_rows,beam_width=beam,cheek_only_z=[bandlo,min(bandhi,cap)])
    if fix:more["ruling_186_fix"]=fix
    if phase187:
        more["ruling_187"]=dict(truck_bed="minusY" if control=="old-lug" else "plusY",
            land_y=-.406 if control=="old-lug" else .380,lug_CAD=[-ef,ef],
            minus_cheek_abs_Y=[.640 if control=="thin-cheek" else .595,1.125],
            minus_full_z=[J-1.98,cap],minus_bed="minusX" if lane_fit=="phase68-x" else "minusY",
            plus="unchanged centre67 including its reliefs and original shoulder")
    return parts,sup,dict(unit=unit,pose=pose,defect=defect,web=web,axle_z=H,trunnion_z=J,**more,
        wheels=wheels,range=angles,lug=lug,slot_half_width=inner,lane_limit=lane,arm_depth=depth,
        cap_z=cap,tab_x=tx,bore_r=rb,swept_axle_r=ra,stop_r=[1.76,2.74],print_transforms=trans,
        pose_sign="positive = aft axle up = rotation about negative installed Y",
        glue="No adhesive in truck, wheel race or moving J2. Asymmetric press tongue; +X face .050 fit.",
        scope="One entire retained truck and split lower leg; not the N1/upper lock or the aircraft bay.")


def bedspec(unit,pose,defect,web,planar=None,control="master",lane_fit="band",fix=None):
    p,s,meta=build(unit,pose,defect,web,planar,control,lane_fit,fix)
    result={}
    for n,v in p.items():
        T=np.asarray(meta["print_transforms"][n])[:3,:]
        assembly=v
        for q in s.get(n,{}).values():assembly+=q
        result[n]=assembly.transform(T)
        assert len(v.decompose())==(2 if defect=="cutaxle" and n=="rotor0" else 1),(n,v.volume(),len(v.decompose()))
        assert abs(result[n].bounding_box()[2])<1e-5,(n,result[n].bounding_box())
    return result, dict(kind="WC-retained",wc=meta)
