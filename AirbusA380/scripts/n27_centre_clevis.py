"""N-L1..4: replace the complete lower by a single central leg and spool.

python -B n27_centre_clevis.py RUN39_INSTALLED REINDEXED_UPPER NEW_DIR
The rotor remains one connected twin-wheel part. No outer shaft cap, fork,
keeper or forward root is hidden for display.  All parts are in aircraft mm.
"""
import sys
from pathlib import Path

import numpy as np

from airborne import calibrate,project,unproject
import nose_profile
from n27_inboard_lock import I,Y,Z,apply,box,counts,digest,geom,load,put,read,shift,tf,turn,volume,write_mesh

X=np.array([1.,0.,0.])
# Design input only. Side widths, even on all fifteen bands, cannot verify
# this geometry against the registered perspective. The top three targets
# in the shared API are design limits, not photo observations.
CHORDS=np.array(nose_profile.OBSERVED)


def cyl(C,r,lo,hi):
    return geom().Manifold.cylinder(hi-lo,r,r,360).rotate([-90,0,0]).translate(C+lo*Y)


def xroll(O,degrees):
    a=np.deg2rad(degrees);c,s=np.cos(a),np.sin(a);M=I.copy()
    M[:3,:3]=[[1,0,0],[0,c,-s],[0,s,c]];M[:3,3]=O-M[:3,:3]@O
    return M


def slabz(m,lo,hi):return m.trim_by_plane(Z,lo).trim_by_plane(-Z,-hi)


def limb(C):
    """Elliptical sections, flared above the moving tyre crowns, bilaterally
    symmetric at every exposed WL. Keep each actual band for readback."""
    zz=np.arange(3.50,7.26,.25)
    widths=np.r_[CHORDS[0],.5*(CHORDS[:-1]+CHORDS[1:]),2.00,2.03,2.08,2.11]
    def station(z,w,wy):
        x=C[0]-.11*np.clip(z-3.5,0,4)
        a=np.arange(64)*np.pi/32
        p=np.c_[x+.5*w*np.cos(a),.5*wy*np.sin(a),np.full(64,z)]
        return geom().Manifold.hull_points(np.vstack([p-.009*Z,p+.009*Z]))
    rings=[station(2.40,1.25,.646),station(2.68,1.98,.646),station(3.25,1.82,.646)]
    for z,w in zip(zz,widths):
        wy=np.interp(z,[3.50,3.8,4.35,6.6,7.25],[.65,1.19,1.83,1.98,2.08])
        rings.append(station(z,w,wy))
    rings.append(station(7.59,2.19,2.06))
    return geom().Manifold.batch_boolean([geom().Manifold.batch_hull([a,b]) for a,b in zip(rings,rings[1:])],geom().OpType.Add)


def spool(w,L):
    # Give the old blind holes an integral wheel-owned hub face, with a
    # shallow scale rim recess, not a nonrotating plug. Keep tread/sidewall
    # stock and the two LOADED stations. Make a Ø1.20 central male journal.
    hub=cyl(L,.990,-2.047,2.047)
    for sg in (-1,1):
        a,b=sorted([sg*1.894,sg*2.15])
        hub-=cyl(L,.7683,a,b)
    whole=w+hub
    tool=cyl(L,1.115,-.627,.627)-cyl(L,.600,-.66,.66)
    result=whole-tool
    live=cyl(L,.601,-.55,.55)
    if volume(live^result)<1.23 or len(counts(result))!=1:raise ValueError("unconnected twin wheelset")
    # The original shallow dish was open; the change above belongs to the
    # wheel and is strictly inside the old bore. The tread is never shrunk.
    guard=cyl(L,2.,-2.2,2.2)-cyl(L,1.115,-2.3,2.3)
    if volume((result^guard)-(w^guard))+volume((w^guard)-(result^guard))>1.e-7:
        raise ValueError("changed original tyre or tyre width")
    return result


def carriage(C,L,high,spool_body):
    md=geom();h=.326;R=.955
    ring=cyl(C,1.490,-h,h)-cyl(C,R,-.38,.38)
    # Remove only the bottom of the rim. At the two surviving tips the
    # throat is narrower than the shaft. There is NO floor under the shaft
    # credited as a support. The hanging pose must find the real two lips.
    slot=box([C[0],0.,.49],[.99,2.,1.30])
    ring=(ring-slot).trim_by_plane(Z,.09)
    ring=ring^cyl(L,1.724,-1.,1.)
    # Remove tiny isolated bottom wedges only by construction, never pick
    # the largest component after the fact. Two inclined opposing facets
    # on EACH side are cut for positive/negative cock under axial loads.
    # The extension of a bounding slab is not a pressure surface: only the
    # intersected wheel and carrier planes count below.
    rod=limb(C);base=ring+rod
    # A bottom tip which could never be reached except by passing through
    # a tyre is not an allowed load face. Work directly in the centre lane.
    base-=cyl(C,R,-.40,.40)
    theta=21.5;poses={}
    for sg in (-1,1):
        Q=xroll(C,sg*theta);poses[str(sg)]=Q
        # Limit the cutting planes to where real wheel material can reach.
        # Do not slice the entire upper strut to the width of the hub lane.
        rotor=tf(spool_body.translate(C-L),Q)
        base-=rotor
    stump=slabz(rod,7.32,7.56)
    top=high^box([13.52,-.30,8.43],[2.12,1.13,.53])
    if volume(top)<.09:raise ValueError(("missing indexed shaft",volume(top)))
    join=md.Manifold.batch_hull([stump,top])
    if min(volume(join^base),volume(join^high))<.09:raise ValueError("unbacked strut")
    leg=base+join+high
    if len(counts(leg))!=1:raise ValueError(("disconnected centre leg",counts(leg)))
    return leg,rod,ring,poses


def gap_volume(m,obs):return volume(m^obs)


def register_leg(parts,original):
    """Include *every* gear owner passed by the installation. Some versions
    of Manifold return a bad second trim on an entirely empty first trim.
    A valid on-disk owner strictly above the cap cannot be exposed. Nothing
    crossing that plane is dropped (not even a tiny positive island).
    """
    report=calibrate()
    def measure(owners):
        bounds={}
        for n,m in owners.items():
            if volume(m)<=0:raise ValueError(("empty leg owner",n))
            bounds[n]=list(m.bounding_box())
        exposed={n:m for n,m in owners.items() if bounds[n][2]<=7.15}
        out=nose_profile.compare(report,exposed)
        out["above_cap"]={n:bounds[n][2] for n in owners.keys()-exposed.keys()}
        return out
    new,old=measure(parts),measure(original)
    if old["caps_passed"] or any(b["passed"] for b in old["bands"]):
        raise ValueError("the Run 39 hardware no longer fails both parts of N-L4")
    cam=dict(report,projection=[[1.,0.,0.,0.],[0.,0.,1.,0.],[0.,0.,0.,1.]])
    try:nose_profile.compare(cam,parts)
    except ValueError as exc:
        if "registered photo-C perspective" not in str(exc):raise
    else:raise ValueError("side ortho accepted instead of registered camera C")
    n=sum(v["passed"] for v in new["bands"]);worst=max(new["bands"],key=lambda v:abs(v["delta_mm"]))
    print(f"N-L4 complete gear: {n}/15; caps {new['dx_mm']:.5f}/{new['width_mm']:.5f}/"
          f"{new['asymmetry_mm']:.5f} mm, worst band {worst['z_mm']:.3f}: {worst['delta_mm']:+.3f} "
          f"({worst['source']}); upper three 1.99 mm DESIGN LIMITS, not observations",flush=True)
    print(f"NEGATIVE CONTROL OK N-L4 Run 39: 0/15 and caps {old['dx_mm']:.5f}/{old['width_mm']:.5f} mm; "
          f"side-ortho projection refused",flush=True)
    return new,old


def first_seat(m,obs,v,limit,offset=0):
    v=np.asarray(v,dtype=float);v/=np.linalg.norm(v)
    x=lambda s:gap_volume(m.translate(v*s),obs)
    l,r=0.,limit
    if x(l)>1e-8 or x(r)<1e-6:raise ValueError(("unbracketed seat",v,l,r,x(l),x(r)))
    # Use contact gap rather than a volume threshold to locate first touch.
    for _ in range(34):
        t=(l+r)/2
        if m.translate(v*t).min_gap(obs,.01)>1.e-8:l=t
        else:r=t
    return (l+r)/2,x(r+.010)


def rays(camera,O,ortho=0):
    """One finite ray per equal-image-area sample in the registered annulus.
    Limit the ray target to the actual tyre before considering other owners.
    Also report the count so an empty/incorrectly masked wheel cannot pass."""
    yy=O[1]
    mins=O[[0,2]]-1.76
    if ortho:
        xx,zz=np.meshgrid(*(np.arange(i,i+3.52,.025) for i in mins))
        p=np.c_[xx.ravel(),np.full(xx.size,yy),zz.ravel()]
        start=p.copy();end=p.copy();start[:,1]=ortho*7.;end[:,1]=-ortho*7.
    else:
        a=np.arange(180)*np.pi/90;rim=O+1.7462*(np.cos(a)[:,None]*X+np.sin(a)[:,None]*Z)
        uv=project(camera,rim);u,v=np.meshgrid(*(np.arange(l-.16,h+.16,.16) for l,h in zip(uv.min(0),uv.max(0))))
        uv=np.c_[u.ravel(),v.ravel()]
        def at(y):
            xz=unproject(camera,uv,y);return np.c_[xz[:,0],np.full(len(xz),y),xz[:,1]]
        p,start,end=(at(y) for y in (yy,-7.,7.))
    r=np.linalg.norm((p-O)[:,[0,2]],axis=1);use=(r>=.7685)&(r<=1.7462)
    return start[use],end[use]


def see(w,obs,control,O,camera,sg):
    a,b=rays(camera,O,sg);cnt=hits=ref=0
    for p,q in zip(a,b):
        wh=w.ray_cast(p,q)
        if not wh:continue
        pt=wh[0].position
        # Exclude rays which only hit the far wheel / central bridge.
        if np.sign(pt[1])!=np.sign(O[1]) or abs(pt[1])<.77:continue
        cnt+=1;hits+=bool(obs.ray_cast(p,pt));ref+=bool(control.ray_cast(p,pt))
    if cnt<6000:raise ValueError(("empty wheel metrology",cnt))
    return dict(count=cnt,obscured=hits,reference_obscured=ref,visible_fraction=1-hits/cnt,
                reference_fraction=1-ref/cnt)


def run(src,upper,out):
    out.mkdir(exist_ok=False,parents=True);(out/"mesh").mkdir()
    b=read(src/"manifest.json");p=read(upper/"package.json")
    if p["source"][1]!=digest(src/"manifest.json") or not p["depth_and_area_pass"]:raise ValueError("foreign upper package")
    m={k:load([src/f,h]) for k,(f,h) in b["inputs"].items()}
    u={k:load([upper/f,h]) for k,(f,h) in p["assets"].items()}
    C,L,J=map(np.asarray,(b["C"],b["L"],b["J"]))
    spool_body=spool(m["wheel"],L)
    leg,rod,ring,poses=carriage(C,L,u["O1-moving"],spool_body)
    fs={k:write_mesh(out,k,m0) for k,m0 in (("twin_wheel",spool_body),("centre_leg",leg),
                                         ("reference_strut",rod),("unfaced_collar",ring))}
    rw,g,envelope=[load([out/fs[k][0],fs[k][1]]) for k in ("twin_wheel","centre_leg","reference_strut")]
    wc=rw.translate(C-L);floors=[];roll_peak=0.
    for angle in range(360):
        z=tf(rw,turn(L,angle));floors.append(z.bounding_box()[2]);roll_peak=max(roll_peak,gap_volume(z,g))
    seats={}
    for name,v,dist in (("table",Z,.385),("hanging",-Z,.72),("port",-Y,.36),("starboard",Y,.36)):
        seats[name]=first_seat(wc,g,v,dist)
    if not abs(seats["table"][0]-.355)<.005:raise ValueError(("not at the original loaded station",seats))
    print(f"N split-lane spool: loaded {seats['table'][0]:.6f} mm, ±Y {seats['port'][0]:.6f}/{seats['starboard'][0]:.6f}, "
          f"actual freely hanging axle WL {C[2]-seats['hanging'][0]:.6f}; 360° X={roll_peak:.3g}, "
          f"heave {np.ptp(floors):.6f} mm",flush=True)
    # Gravity direction tilted 15° in aircraft coords is a diagnostic only.
    # A constrained straight-line probe is not the final seated tripod state.
    free_drop=seats["hanging"][0];hang=C-free_drop*Z
    cam=np.asarray(calibrate()["projection"]);vis={};old_c=geom().Manifold.batch_boolean(
        [m[n] for n in ("root","fork","keeper","minus","plus")],geom().OpType.Add)
    zero_speed=[]
    for label,ax in (("L",L),("C",C)):
        w=rw.translate(ax-L)
        for side in (-1,1,0):
            cy=1 if side==1 else -1;O=ax+cy*2.069*Y
            k=f"{label}:{side}";z=see(w,g,envelope,O,cam,side)
            vis[k]=z
            if side and z["obscured"]:zero_speed.append(k)
            if side==0:
                old=see(m["wheel"].translate(ax-L),old_c,envelope,O,cam,side)
                z["old_camera"]=old
                if old["visible_fraction"]>=old["reference_fraction"]-.02:raise ValueError("old cap control passed")
                print(f"N-L2 camera C/{label}: {z['visible_fraction']:.5%} vs reference {z['reference_fraction']:.5%}; "
                      f"NEGATIVE CONTROL OK old lower {old['visible_fraction']:.5%}",flush=True)
    def measure(leg):
        lo=leg.trim_by_plane(-Z,-7.15);bb=np.asarray(lo.bounding_box());zlow=slabz(lo,-10.,3.50)
        sd=cyl(L,1.7462,-8,8);rest=volume((zlow-sd)-envelope)
        mid=slabz(lo,3.5,7.15);mb=np.asarray(mid.bounding_box());bands=[]
        for i in range(15):
            a=3.50+.25*i;v=np.array(slabz(leg,a,min(a+.25,7.15)).bounding_box())
            bands.append([a,min(a+.25,7.15),v[3]-v[0],v[4]-v[1],v[4]+v[1]])
        return dict(width_outboard=float(abs(bb[[1,4]]).max()),outside_disc_envelope_mm3=rest,
            xwidth=mb[3]-mb[0],width=mb[4]-mb[1],symmetry=mb[4]+mb[1],bands=bands)
    sh=measure(g);old=measure(old_c)
    profile,old_profile=register_leg({"centre_leg":g,"indexed_housing":u["O1-fixed"]},
                  {k:m[k] for k in ("root","fork","keeper","minus","plus","crosspin","O1-fixed")})
    if old["width_outboard"]<3.65 or old["outside_disc_envelope_mm3"]<1 or old["xwidth"]<7.:
        raise ValueError("missing actual N-L1/3/4 controls")
    visible_ok=(not zero_speed and min(z["visible_fraction"]-z["reference_fraction"] for z in vis.values())>=-.02
        and sh["width_outboard"]<=2.119 and sh["outside_disc_envelope_mm3"]<=1e-7 and sh["xwidth"]<=4.0
        and sh["width"]<=4.14 and max(abs(r[4]) for r in sh["bands"])<=.25)
    miderr=np.abs(np.array(sh["bands"])[:12,2]-CHORDS)
    print(f"N-L1 |y| {sh['width_outboard']:.4f}; N-L3 outside side disc/strut {sh['outside_disc_envelope_mm3']:.7g} mm³; "
          f"N-L4 ΔX/W {sh['xwidth']:.4f}/{sh['width']:.4f}; known 12 max chord delta {max(miderr):.4f} mm. "
          f"NEGATIVE CONTROL OK Run39 |y| {old['width_outboard']:.3f}, outside {old['outside_disc_envelope_mm3']:.4f}, ΔX {old['xwidth']:.3f}",flush=True)
    foreign={};pose=turn(J,119.15)
    for key,q in (("DOWN",I),("UP",pose)):
        stat={k:tf(m[k],np.array(b["down_curtain"].get(k,I)) if key=="DOWN" else I)
              for k in ("A","F","hardL","hardR","pawlA","pawlF","guard","bridge","camL","camR")}
        stat["indexed_housing"]=u["O1-fixed"]
        foreign[key]={k:{n:gap_volume(tf(v,q),o) for n,o in stat.items()} for k,v in (
                      ("leg",g),("wheel",rw if key=="DOWN" else wc))}
    fit=dict(source=p["source"],upper=[str(upper/"package.json"),digest(upper/"package.json")],
        assets=fs,C=C.tolist(),L=L.tolist(),J=J.tolist(),spool_radius=.60,bore_radius=.955,side_gap=.301,
        axial_cock_deg=21.5,roll_peak_mm3=roll_peak,roll_heave_mm=float(np.ptp(floors)),parallel_first_contacts=seats,
        free_hanging_level_axle=hang.tolist(),free_hanging_near_px=project(cam,hang-2.069*Y).tolist(),
        visibility=vis,shape=sh,controls=old,side_extent_vs_first_12_targets=miderr.tolist(),
        side_extent_cap_and_visibility_conditions=bool(visible_ok),
        upper_three_photo_bands="1.99 mm design limit, not a photo observation",
        registered_band_gate=profile,registered_Run39_control=old_profile,
        attached=foreign,
        scope="One actual leg and twin-wheel spool. Straight withdrawal seats and roll, banded exterior and opening endpoint "
              "intersections. No inherited cap loads, tilt equilibrium, release, strength, deposition or five-unit pass.")
    fit["endpoint_max_common_mm3"]=max(v for pose in foreign.values() for ob in pose.values() for v in ob.values())
    fit["passes_measured"]=bool(visible_ok and profile["passed"] and roll_peak<=1e-6 and np.ptp(floors)<=.20
                                and fit["endpoint_max_common_mm3"]<=1e-7)
    put(out/"fit.json",fit)
    return fit["passes_measured"]


if __name__=="__main__":sys.exit(0 if run(*(Path(q).resolve() for q in sys.argv[1:])) else 1)
