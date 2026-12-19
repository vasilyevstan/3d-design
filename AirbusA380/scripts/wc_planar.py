"""§18.5 stop members in installed mm. No mutation of the §18.4 donors."""
import math
import numpy as np
from wc_geometry import J, block, section


def prism_rt(a, r, R, t, T, y, Y):
    a=math.radians(a); c,s=math.cos(a),math.sin(a)
    return section([(u*c-v*s,u*s+v*c) for u,v in
                    ((r,t),(R,t),(R,T),(r,T))],y,Y,z=J)


def recipe(B,leverage,control,face,inner,lane):
    # W1's .80 dog starts on the truck's original bed face. Its extra
    # width is *away* from the bed and beyond the unchanged cheek in X.
    # B1 +: stationary front face points in +X; this half prints on -X.
    if B:
        dims=[(198.,3.72,5.22),(-5.2,3.72,5.22)] if leverage else \
             [(149.,2.12,3.62),(-5.2,2.12,3.62)]
    else:
        dims=[(196.,3.88,5.08),(-6.,3.36,4.56)] if leverage else \
             [(145.,3.92,5.12),(165.,3.92,5.12)]
    width=(.75 if B else .80) if control!="thin" else .24
    lo=-width/2 if B or control=="thin" else -face
    hi=lo+width
    rows=[]
    for k,(a,r,R) in enumerate(dims):
        sign=(-1,1)[k];end=(-3.44,95. if B else 17.50)[k]
        # Late defect: displace each STATIONARY contact member away from
        # the moving member. In particular do not rotate both in one sense.
        rel=control=="late-mate"
        b=a+end+sign*(.20+(1. if control=="late" or (rel and not k) else 0.))
        if rel and k:
            # Equivalent single-defect separation at +95: rotate the truck
            # member away; the strut and its exact face-up bed stay unchanged.
            a-=sign
        fixed="leg_plus" if B and k else "leg_minus"
        rows.append(dict(end=end,sign=sign,alpha=a,beta=b,r=r,R=R,width=width,
                         y=[lo,hi],fixed=fixed,thick=1.28 if B else 1.12,
                         lever=leverage,top=bool(B and k),lane=lane,inner=inner))
    return rows


def members(d,face,beam_end,axle_h,bore,control):
    a,b,r,R=d["alpha"],d["beta"],d["r"],d["R"]
    lo,hi=d["y"];sg=d["sign"];h=d["thick"];inner=d["inner"];lane=d["lane"]
    s=1 if d["fixed"]=="leg_plus" else -1
    fy,fY=(lo,lane) if s>0 else (-lane,hi)
    ry,rY=sorted((s*inner,s*lane))
    def slab(angle,r0,r1,u,v,l,Y):
        return prism_rt(angle,r0,r1,min(u,v),max(u,v),l,Y)
    # Only the outer radial band has the broad active plane. A recessed
    # throat grows out of the round eye in the original truck width.
    dog=slab(a,r,R,0,-sg*h,lo,hi)
    stem=slab(a,1.26,r+.11,-sg*.20,-sg*(h-.10),-face,face)
    if d["lever"]:
        # Leverage is a different load path: the face grows DIRECTLY out
        # of the front/rear BEAM ROOF. No skinny eye arm in parallel.
        from scipy.spatial import ConvexHull
        th=math.radians(a);cs,sn=math.cos(th),math.sin(th)
        side=math.copysign(1.,cs)
        x1,x2=sorted((side*(beam_end-.04),side*(beam_end-2.22)))
        bot=axle_h+bore+.38
        points=[[x1,bot],[x2,bot],[x1,bot+.14],[x2,bot+.14]]
        for rr in (r+.015,R-.015):
            for tt in (-sg*.10,-sg*(h-.10)):
                points.append([rr*cs-tt*sn,J+rr*sn+tt*cs])
        points=np.array(points);stem=section(points[ConvexHull(points).vertices],-face,face)
        stem=stem^slab(a,.42,R+.05,-sg*.065,-sg*12,-face,face)
    # The recessed back of the pad is integral to its cheek. The structural
    # root persists in a pad-deletion control but does not occupy the slot.
    if d.get("root_stretch"):
        from wc186_geometry import grow_root
        stem+=grow_root(d,stem,dog,face)
    if "recessed_original_root" in d:
        old=dict(d);old["r"],old["R"]=old.pop("recessed_original_root")
        base=members(old,face,beam_end,axle_h,bore,control)[0]
        stem+=base^slab(a,.42,old["R"]+.05,-sg*.24,-sg*12,lo,hi)
    fh=h+d.get("fixed_back_add",0.)
    root=slab(b,1.46,R,sg*.21,sg*(fh+.10),ry,rY)
    fixed=slab(b,r,R,0,sg*fh,fy,fY)
    if d["top"]:
        # A bed-founded continuation of the strut's back wall. Bed -> face
        # is 2.96 = .20 + 23*.12. This is a physical root, not a Z offset.
        root+=slab(b,r,R,0,2.96,ry,rY)
        # A printed ramp from the back foundation to the projecting face,
        # so the first level of the projection is not a bridged underside.
        # Cross-section in (backset, y), extruded along the radial member.
        import manifold3d as md
        phi=math.radians(b); c,ss=math.cos(phi),math.sin(phi)
        poly=[(0,fy),(0,rY),(2.96,rY),(2.96,ry),(h,fy)]
        ramp=md.CrossSection([poly[::-1]]).extrude(R-r)
        fixed+=ramp.transform([[-ss,0,c,r*c],[0,1,0,0],[c,0,ss,J+r*ss]])
    if "starve" in d:
        # Leave one narrow radial land. Recess BOTH its backing and its
        # projecting face elsewhere: retain the bed and structural member.
        l,u=d["starve"]
        for rr,RR in ((r-.04,l),(u,R+.04)):
            cut=slab(b,rr,RR,-sg*.20,sg*.56,-2,2)
            fixed-=cut
            root-=cut
    return dog+stem,root,(fixed if control!="removed" else fixed-fixed)


def top_rotation(beta):
    # bed X points radially inwards, bed Y along axle, bed Z along the
    # OUTWARD normal of the fixed positive stop, never into its material.
    a=math.radians(beta);c,s=math.cos(a),math.sin(a)
    return np.round([[-c,0,-s],[0,1,0],[s,0,-c]],12)
