"""Captive two-follower side-opening rear N shutter, installed with both refaced V shoes.

python -B n27_side_tracks.py DRAW49_DIR V54_DIR INDEX23 NEW_DIR
Test the same original full panel and three scarfed flight locators. A
remote centre is realized by two separate, closed, backed slot cheeks, not
by suppressing the mechanism below the photo crop. CAD rejection, no slice.
"""
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from shapely.geometry import LineString

from n27_aft_drawpivot import (I,Y,Z,allof,box,boxpair,checked,clipped_z,counts,digest,fileset,
                               geom,hull,load,mv,put,read,root_frame,tf,turn,volume,write_mesh)
from n27_centre_clevis import xroll
from n27_draw_course import complete
from airborne import calibrate
from nose_profile import compare


def pose(r,f):
    s,y,z,D,a=r
    P=np.array([0.,s*y,z]);u=np.clip(f/.30,0.,1.);t=np.clip((f-.30)/.70,0.,1.)
    return mv(-D*u*Z)@xroll(P,s*t*a)


def rail(x,curve,R,r):
    # Local XY are aircraft YZ; extrusion +Z is +FS X.
    region=LineString(curve);c=region.buffer(R,quad_segs=24)-region.buffer(r,quad_segs=24)
    if c.geom_type!="Polygon" or len(c.interiors)!=1:raise ValueError("not a closed guide slot")
    sec=geom().CrossSection([np.array(b.coords)[:-1] for b in (c.exterior,*c.interiors)],geom().FillRule.EvenOdd)
    q=sec.extrude(.84)
    return q.transform(np.array([[0,0,1,x-.42],[1,0,0,0],[0,1,0,0]],float))


def pinskin(r,skin,locators):
    s,y,z,D,a=r
    root=skin^box([15.49,s*1.52,7.36],[.92,.76,1.12])
    shoulder=box([15.49,s*1.50,9.59],[.94,.76,.93]);neck=hull(root,shoulder)
    moving=[neck];guides=[];pins=[];cs=[];ends=[]
    for X,off,up in ((16.97,1.98,2.00),(19.13,2.95,1.38)):
        P=np.array([X,s*(y+off),z+up])
        def rod(rad,lo,hi):
            return geom().Manifold.cylinder(hi-lo,rad,rad,96).rotate([0,90,0]).translate(P+[lo,0.,0.])
        shank=rod(.57,-1.23,1.24);flange=rod(1.13,-1.27,-.69);head=rod(1.13,.69,1.27)
        land=box(P+[-1.02,0,0],[.54,.87,.87]);arm=hull(shoulder,land)
        pts=[(pose(r,float(f))@np.r_[P,1])[1:3] for f in np.r_[0.,.30,np.linspace(.30,1.,65)[1:]]]
        guide=rail(X,pts,1.72,.84)
        moving.extend([arm,flange,head,shank]);guides.append(guide);pins.append(shank);ends.append(head)
        cs.append(dict(axis=P.tolist(),arm_shoulder=volume(arm^flange),shaft_flange=volume(shank^flange),
                       shaft_head=volume(shank^head),closed_pin_in_guide=volume(shank^guide),
                       head_pull_070=volume(head.translate([-.70,0,0])^guide)))
    metal=allof(moving)+locators
    return dict(A=skin+metal,metal=metal,raw_guides=allof(guides)),cs


def run(ref,stops,sub,out):
    out.mkdir(exist_ok=False,parents=True);(out/"mesh").mkdir()
    d=read(ref/"fit.json");sdata=read(stops/"fit.json");ip=checked(d["source"]);b=read(ip);m=fileset(ip.parent,b["inputs"])
    lp=checked(d["lower"]);n=read(lp);l=fileset(lp.parent,n["assets"]);up=checked(n["upper"]);u=fileset(up.parent,read(up)["assets"])
    ii=checked([sub/"article.json","d6ada6c86570d42f02c2275eb45a55f8cc87a8ed8659ba1bfb102332d1b0bcd7"])
    if sdata["inputs"][:2]!=[[str(ip),digest(ip)],[str(ii),digest(ii)]] or sdata["inputs"][3]!=d["lower"]:
        raise ValueError("different hard sides, lower or scarf")
    V=fileset(stops,sdata["assets"]);H=V["hardL"]+V["hardR"]
    ix=read(ii)["files"];nom=load([sub/"Askin.npz",ix["Askin"]["npz_sha"]]);skin=nom^m["A"]
    # Use the actual indexed R39 closure rather than the unshifted tool,
    # especially the right ball at X11.62 lowered with its mate by .126.
    windows=[box([x,s*1.48,8.17],[.72,1.12,2.45]) for s,x in ((-1,11.81),(-1,14.35),(1,11.62))]
    patches=[m["A"]^q for q in windows];loc=allof(patches);stud=(m["A"]-nom)^allof(windows)
    if min(volume(v^skin) for v in patches)<.065 or min(volume(v-skin) for v in patches)<.15:
        raise ValueError("missing retained locator or unbonded skin")
    C,L,J=map(np.asarray,(b["C"],b["L"],b["J"]));g=l["leg"];w=l["twin_wheel"].translate(C-L)
    upgear=tf(g+w,turn(J,119.15));fx=u["O1-fixed"];fixed=fx+upgear
    trials=[]
    for s in (-1,1):
        for y,z,D,a in ((1.50,9.40,1.78,94.),(1.90,9.20,1.90,92.),
                         (2.10,9.10,1.55,87.),(2.65,9.35,1.60,83.)):
            r=(s,y,z,D,a);ms,cs=pinskin(r,skin,loc)
            Qs=[pose(r,f) for f in (0.,.15,.30,.45,.60,.78,1.)];A=ms["A"];frame=ms["raw_guides"]
            sep=max(volume(tf(skin,Q)^H) for Q in Qs);legvol=volume(tf(A,Qs[-1])^g)
            passage=max(volume(tf(A,Q)^fixed) for Q in Qs);stocc=max(volume(tf(A,Q)^H) for Q in Qs)
            outer=volume(frame-m["native"]);track=max(volume(tf(A,Q)^frame) for Q in Qs)
            local=clipped_z(tf(ms["metal"],Qs[-1]),0.,7.15)
            rank=100*sep+10*legvol+4*passage+stocc+8*outer+6*track+2*volume(local)
            trials.append((rank,r,ms,cs,dict(sheet_halves=sep,down_leg=legvol,closing_bank=passage,
                    hard=stocc,rail_outside=outer,track=track,low_metal=volume(local))))
    _,r,ms,cs,_=min(trials,key=lambda p:p[0]);Q=pose(r,1.);side="hardL" if r[0]<0 else "hardR"
    fr,bonds=root_frame(ms.pop("raw_guides"),V[side]);ms["guide"]=fr
    asset={k:write_mesh(out,k,p) for k,p in ms.items()};ms=fileset(out,asset);frame=ms["guide"];A=ms["A"]
    # Export whole articles, not fragile coincident interfaces as if they
    # were separate printable bodies. Derive and check the physical
    # non-panel stock from the reopened article and the pinned cutter.
    hardware=A-skin
    if abs(volume(A)-volume(skin)-volume(hardware))>1e-7:raise ValueError("unclosed hardware/skin volume ledger")
    head_min=min(z["head_pull_070"] for z in cs)
    if max(z["closed_pin_in_guide"] for z in cs)>1e-7 or head_min<.05:raise ValueError(("unproved head trap",cs))
    print(f"NEGATIVE CONTROL OK pull actual headed followers .70: ≥ {head_min:.6f} mm³ into closed slot cheek",flush=True)
    def profile(owners):
        return compare(calibrate(),{k:v for k,v in owners.items() if not v.is_empty() and v.bounding_box()[2]<7.15})
    fore=load([sub/"Fskin.npz",ix["Fskin"]["npz_sha"]])^m["F"]
    parts={"strut":g,"attached":tf(hardware,Q),"guide":frame,"O1":fx,"fore_hardware":m["F"]-fore,
           **{k:m[k] for k in ("pawlA","pawlF","camL","camR")}}
    comp=profile(parts);bare=profile(dict(strut=g));without=profile({**parts,"attached":tf(hardware-stud,Q)})
    print(f"N side guide camera-C: {sum(v['passed'] for v in comp['bands'])}/15; "
          f"caps {comp['dx_mm']:.5f}/{comp['width_mm']:.5f}/{comp['asymmetry_mm']:.5f}; "
          "top three 1.99 mm DESIGN LIMITS, not observations",flush=True)
    tp=checked(d["forward_table"]);bp=checked([tp.parents[1]/"manifest.json","ad82cde577ab697a84b960043e2ae25bb45f92cc3125c61d90665ec2d7f7db5c"])
    co=read(bp)["series"]["native/O"]["commands"];cp=checked([bp.parent/co["path"],co["sha256"]]);c=read(cp)
    phase=[v["command"]["phase"] for v in c];rows=np.array([v["row0"] for v in c]);complete(rows,phase)
    with np.load(tp,allow_pickle=False) as t:
        if not np.array_equal(rows,t["row0"]):raise ValueError("missing return commands")
        nms=list(t["owner_names"]);T=np.array(t["active_local_to_FS_mm"])[:,nms.index("F")]
        if len(np.unique(t["active_material_id"][:,nms.index("F")]))!=1:raise ValueError("unknown deforming fore panel")
    objs={"A":A,"skin":skin,"metal":hardware,"studs":stud,"guide":frame,"leg":g,
          "F":m["F"],"hardL":V["hardL"],"hardR":V["hardR"],"wheel.C":w}
    pairs=[("skin","hardL"),("skin","hardR"),("A","hardL"),("A","hardR"),("A","guide"),
           ("A","leg"),("skin","leg"),("studs","leg"),("guide","leg"),("A","F"),("A","wheel.C"),
           ("wheel.C","hardL"),("wheel.C","hardR")]
    @lru_cache(maxsize=None)
    def hit(k,h,T0):return volume(tf(objs[k],np.frombuffer(T0,dtype=np.float64).reshape(4,4))^objs[h])
    vals=np.empty((len(c),len(pairs)));posed=pose(r,0.)
    for i,rec in enumerate(c):
        b0=rec["command"];A0=pose(r,float(b0["Afraction"]));B=turn(J,float(b0["phi"]))
        M=dict(A=A0,skin=A0,metal=A0,studs=A0,guide=I,leg=B,F=T[i],hardL=I,hardR=I)
        M["wheel.C"]=B
        for j,(k,h) in enumerate(pairs):
            R=M[k] if np.array_equal(M[h],I) else np.linalg.solve(M[h],M[k])
            vals[i,j]=hit(k,h,np.ascontiguousarray(R).tobytes())
    if np.max(abs(vals[-1]-vals[0]))>1e-7:raise ValueError("mismatched return flight")
    names=["/".join(a) for a in pairs];peaks={}
    for j,k in enumerate(names):
        v=vals[:,j];idx=np.flatnonzero(v>1e-7);first=int(idx[0]) if len(idx) else None
        peaks[k]=dict(peak_mm3=float(v.max()),at_row0=int(v.argmax()),colliding_rows=len(idx),first=first,
                      down_mm3=float(v[905]),flight_mm3=float(v[0]))
    raw=out/"registered-course.npz";np.savez_compressed(raw,row0=rows,phase=phase,pair=names,common_mm3=vals)
    # Compare zero contact to actual *clearance*, at the same row. The
    # best-looking sheet-only motion can still miss the .150 nominal gate.
    swing=[tf(skin,pose(r,f)) for f in np.linspace(0,1,41)]
    fold=[tf(g+w,turn(J,t)) for t in np.linspace(0.,119.15,61)]
    effective=dict(sheet_halves_mm=min(v.min_gap(H,1.) for v in swing),
                   parked_sheet_gear_mm=min(swing[-1].min_gap(v,1.) for v in fold),
                   sheet_latched_gear_mm=min(v.min_gap(upgear,1.) for v in swing))
    closed={"A_vs_fixed":volume(A^fx),"guide_vs_fixed":volume(frame^fx),
            "A_vs_neutral_pawlA":volume(A^m["pawlA"]),"guide_vs_fore_pawl":volume(frame^m["pawlF"])}
    for key in ("skin/hardR","A/guide","A/leg","A/hardR"):
        print(f"N side tracks {key}: {peaks[key]}",flush=True)
    print("Side-guide retained sheet, nominal sampled distances",effective,flush=True)
    put(out/"fit.json",dict(source=d["source"],lower=d["lower"],upper=d["upper"],course_parent=[str(ref/"fit.json"),digest(ref/"fit.json")],
        stop_fit=[str(stops/"fit.json"),digest(stops/"fit.json")],inputs=[[str(p),digest(p)] for p in (ii,tp,cp)],
        assets=asset,r=r,best_faces=cs,per_hand=[dict(rank=v[0],r=v[1],metrics=v[4]) for v in trials],
        frame_bonds=bonds,frame_union_host_components=len(counts(frame+V[side])),door_components=len(counts(A)),
        locator_purchases_mm3=[volume(v^skin) for v in patches],closed_skin_lost_mm3=volume(skin-A),
        raw=[raw.name,digest(raw)],peaks=peaks,parked_pose=Q.tolist(),closed=closed,registered_profile=comp,
        omit_mechanism_control=bare,omit_studs_only=without,sampled_gaps=effective,qualifies=False,
        scope="CAD rejection. 1812 commands use the declared .30 unseat/.70 side swing and the real returned F "
        "panel. Recessed spool and refaced V cheeks both installed. Neutral latch is NOT an actuated-spring "
        "course; open lock, N-F2 positive seating/release, V backdrive, play, all-spin, continuous clearance, "
        "deposits and loads not accepted. No geometry omitted from the camera measurement by nominal OML."))
    return 1


if __name__=="__main__":sys.exit(run(*(Path(s).resolve() for s in sys.argv[1:])))
