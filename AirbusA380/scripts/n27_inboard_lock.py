"""Re-index the complete J1 cartridge, not just its pressure-face markers.

python -B n27_inboard_lock.py RUN39_INSTALLED FRESH_DIR [CLOCK Y_SHIFT]
All dimensions are aircraft mm. The Y shift is *along* the original J1
line; it does not change the folding axis, the commanded stops or any wheel
station. The lower leg is grafted to the actual relocated shaft. The fixed
yoke, shutter and housing move with their mates. No inherited LP result.
"""
import sys
from pathlib import Path

import numpy as np

from n27_lock_skin import (
    I, apply, checked, digest, geom, latched_float, load, patch, polygons,
    put, read, tf, triangles, turn, volume, write_mesh,
)


Y=np.array([0.,1.,0.])
Z=np.array([0.,0.,1.])


def shift(v):
    a=I.copy();a[:3,3]=v;return a


def box(p,d):return geom().Manifold.cube(d,True).translate(p)


def counts(m):return [volume(x) for x in m.decompose() if volume(x)>1e-8]


def pressure_surface(a,shaft,leg,counter,fixed,chart):
    """Reacquire both opposed real faces AFTER the join and the NPZ reopen."""
    U=np.linalg.inv(chart);shaft,leg,counter,fixed=(tf(x,U) for x in (shaft,leg,counter,fixed))
    P=np.asarray(a["p"]);n=np.array(a["n"]);n/=np.linalg.norm(n)
    tr,nn=triangles(shaft);near=tr[((nn@n)<-.99999999)&(abs((tr-P)@n).max(1)<3.e-5)]
    if not len(near) or np.ptp(near@n)>2e-7:raise ValueError("ambiguous counterface plane")
    P=P+n*(np.median(near@n)-P@n)
    e=np.cross(n,np.eye(3)[np.argmin(abs(n))]);e/=np.linalg.norm(e);f=np.cross(n,e)
    face=patch(shaft,P,n,e,f,-1)&patch(leg,P,n,e,f,-1)&patch(counter,P,n,e,f,1)&patch(fixed,P,n,e,f,1)
    if face.is_empty:raise ValueError("missing opposed seat")
    F=I.copy();F[:3,:3]=np.column_stack((e,f,n));F[:3,3]=P
    solids=[]
    for w in polygons(face):
        loops=[np.asarray(z.coords)[:-1] for z in (w.exterior,*w.interiors)]
        solids.append(geom().CrossSection(loops,geom().FillRule.EvenOdd).extrude(.0005))
    layer=geom().Manifold.batch_boolean(solids,geom().OpType.Add)
    return face,chart@F,tf(layer,chart@F)


def join_lower(m,rigid):
    """Machine only the top of the original LOWER interface. The old indexed
    upper shaft is replaced in full. Loft a positive ligament from the real
    scarf web to the new moving plate; the ear is not grounded to the shell.
    """
    shaft=tf(m["O1-moving"],rigid)
    low=m["keeper"].trim_by_plane(-Z,-7.60)
    # Use actual material on the two ends of the bridge; separate the
    # spring fingers from the stiff stem at the attachment section.
    a=low^box([13.57,-.06,7.44],[2.30,1.05,.32])
    start=m["O1-moving"]^box([13.48,0.,8.18],[2.58,1.04,.64])
    b=tf(start,rigid)
    if min(volume(a),volume(b))<.10:raise ValueError(("empty ligament purchase",volume(a),volume(b)))
    stem=geom().Manifold.batch_hull([a,b])
    leg=low+stem+shaft
    bonds=[volume(stem^low),volume(stem^shaft)]
    if min(bonds)<.10 or len(counts(leg))!=1:raise ValueError(("disconnected lower",bonds,counts(leg)))
    return leg,stem,bonds


def depth(face,fm,slab,outer,J,float_mm,required):
    # A finite, conservative solid containing the FULL opposed polygon,
    # not just its centroid. Distance to the complement of the entire
    # pressure body includes ANY other exterior face near its boundary.
    rr=max(np.linalg.norm(np.cross(apply(fm,np.c_[p.exterior.coords,np.zeros(len(p.exterior.coords))])-J,Y),axis=1).max()
           for p in polygons(face))+.001
    def band(lo,hi,n):
        q=np.linspace(lo,hi,n);vals=[tf(slab,turn(J,t)).min_gap(outer,9.) for t in q]
        k=int(np.argmin(vals))
        return [float(vals[k]-rr*np.deg2rad(q[1]-q[0])/2-.000001),float(q[k])]
    a,at=band(118.90,119.40,21);b,bt=band(115.20,119.70,46)
    return dict(face_mm2=face.area,minimum_UP_depth_mm=a,min_at_deg=at,minimum_broad_depth_mm=b,broad_at_deg=bt,
                coupled_paid_depth_mm=a-float_mm,required_depth_mm=required,
                running_lower_bound_mm=a-float_mm-(required-.15))


def run(src,out,angle,along):
    out.mkdir(exist_ok=False,parents=True);(out/"mesh").mkdir()
    b=read(src/"manifest.json");m={k:load([src/p,h]) for k,(p,h) in b["inputs"].items()}
    J=np.asarray(b["J"]);Jc=J+along*Y;D=shift(along*Y)@turn(J,angle)
    chart=D@b["work_to_FS"];home=turn(J,119.15)
    if max(abs((D@home-home@D).ravel()))>1e-11:raise ValueError("moved the hinge line")
    leg,stem,bonds=join_lower(m,D)
    current={k:tf(m[k],D) for k in ("O1-moving","O1-fixed","yoke","shutter")}
    current.update(keeper=leg,leg_bridge=stem)
    fs={k:write_mesh(out,k,z) for k,z in current.items()};g={k:load([out/p,h]) for k,(p,h) in fs.items()}
    fixed=g["O1-fixed"];rotor=g["O1-moving"];gear=g["keeper"]
    poses={"down":I,"up":home}
    neutral={k:volume(tf(rotor,v)^fixed) for k,v in poses.items()}
    if max(neutral.values())>1e-7:raise ValueError(("relocated mating set not seated",neutral))
    play=latched_float(tf(rotor,home),fixed,Jc,.25)
    if len(play["witnesses_FS"])<59 or not play["escape_shell_empty"]:
        raise ValueError(("coupled latched play not certified",len(play["witnesses_FS"]),play["escape_shell_empty"]))
    rad=float(np.linalg.norm(np.abs(np.asarray(play["enclosed_bbox_mm"])).max(axis=0)))
    outer=box(J,[80.,80.,90.])-m["native"]
    report={};controls={};old=read(src/"replay.json")
    for name,q in b["contacts"].items():
        face,loc,slab=pressure_surface(q,rotor,gear,g[q["mate"]],fixed,chart)
        req=.75 if name=="dog" else .60
        if name=="thrust":
            # Entire face swept about Y. Guard against the *widest*
            # p62/63 aperture, not just its starboard half at the centroid.
            if slab.bounding_box()[1]-rad-2.75<.15: req=.75
        r=depth(face,loc,slab,outer,J,rad,req);report[name]=r
        # Remove actual mating material and reacquire. Use a straight cut
        # through THIS seat and adjust the edge station to .49 mm².
        l,_,h,_=face.bounds
        from shapely.geometry import box as rect
        for _ in range(40):
            mid=(l+h)/2
            if (face&rect(-100.,-100.,mid,100.)).area>.49:h=mid
            else:l=mid
        # Remove u > mid from the finite pressure land, in its own chart.
        die=tf(box([mid+10.,0.,0.],[20.,35.,.40]),loc)
        rem,_,_=pressure_surface(q,rotor,gear,g[q["mate"]]-die,fixed,chart)
        if not .48999<rem.area<.49001 or face.area<.50:raise ValueError(("weak-seat control",name,rem.area,face.area))
        controls[name+"_cut_area_mm2"]=rem.area
        print(f"N {name}: both new faces {face.area:.6f} mm²; {r['minimum_UP_depth_mm']:.6f} mm UP depth, "
              f"{r['running_lower_bound_mm']:.6f} mm running after coupled play and paid wall; "
              f"NEGATIVE CONTROL OK machined mate {rem.area:.6f} < .500",flush=True)
    def evidence(rows,play_evidence):
        return bool(play_evidence and len(play_evidence.get("witnesses_FS",[]))>=59
                    and play_evidence["escape_shell_empty"] and all(z["running_lower_bound_mm"]>=.15
                    and z["face_mm2"]>=.50 for z in rows.values()))
    if evidence(report,None):raise ValueError("state without float approved")
    print("NEGATIVE CONTROL OK N no float proof is inadmissible",flush=True)
    # Full ATTACHED lower and actual closure owners, not the metrology slabs.
    attached={k:m[k] for k in ("wheel","root","fork","crosspin","minus","plus")}
    attached["keeper"]=gear
    closed={**{k:m[k] for k in ("A","F","hardL","hardR","bridge","guard","pawlA","pawlF","camL","camR")},
            "fixed upper mechanism":fixed}
    down={k:tf(z,np.array(b["down_curtain"].get(k,I))) for k,z in closed.items()}
    strike={}
    for key,pose in poses.items():
        obs=closed if key=="up" else down
        for k,z in attached.items():
            Q=pose
            if key=="up" and k=="wheel":Q=pose@shift(np.array(b["C"])-b["L"])
            strike[key+"/"+k]={o:volume(tf(z,Q)^t) for o,t in obs.items()}
        strike[key+"/housing to other stock"]={o:volume(fixed^t) for o,t in obs.items() if o!="fixed upper mechanism"}
    positive=evidence(report,play)
    ctl_old={n:v["coupled_upper_bound_to_wall_mm"] for n,v in old["results"].items()}
    if max(ctl_old.values())>=.15:raise ValueError("old pair no longer a rejection")
    p=out/"package.json"
    put(p,dict(source=[str(src/"manifest.json"),digest(src/"manifest.json")],inputs=b["inputs"],assets=fs,
        J=J.tolist(),chart=chart.tolist(),rigid=D.tolist(),angle=angle,axial_shift_mm=along,purchases_mm3=bonds,
        play=play,face_gates=report,depth_and_area_pass=positive,attached_intersections_mm3=strike,
        controls={**controls,"no_float":False,"original_pair":ctl_old},neutral=neutral,
        scope="New upper cartridge, actual source lower and both native closures. Face depth and seated area only; "
              "there is no release, F7, inner-panel or five-unit credit from this receipt."))
    print(f"N cartridge {angle:+.1f}° / {along:+.3f} mm on same axis: working depth/area {positive}; "
          f"lower bridge purchases {np.round(bonds,5).tolist()}; "
          f"UP keeper/closed {strike['up/keeper']}",flush=True)
    return positive


if __name__=="__main__":
    v=sys.argv[1:];sys.exit(0 if run(Path(v[0]).resolve(),Path(v[1]).resolve(),
                                   float(v[2]) if len(v)>2 else -16.,float(v[3]) if len(v)>3 else -.40) else 1)
