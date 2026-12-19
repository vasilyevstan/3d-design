"""Pay the last two R92 aft-drawer witnesses without moving a skin or a tooth.

python -B n108_pawl_course.py NOSE92 FRESH_OUT
Register all 12 actual fore-pawl shapes, including their deflected states,
and both direction commands. Do not equate centred CAD travel with a printed
guide-play, latch, spring-strength or aircraft acceptance.
"""
import sys
from pathlib import Path

import numpy as np

from gear_registered_five import check,put,read
from n104_lip_root import meshdata
from n65_index_tray import Bench
from n66_registered_drawer import allof,box,bounds,geom,glass,hit,law,load,tf,topo,turn,volume
from n83_conjugate_path import bound_gap
from w98_hidden_frame import ref,write_mesh


def port_tool(b,H):
    # A surviving fragment of the RETIRED aft seat, not the current fore
    # seat or the pressure skin. Do not use the already-clipped fragment as
    # its own boolean die: that leaves coincident zero-thickness fragments.
    y=-2.14;t=box([11.375,(y-1.6)/2,8.33],[.27,-1.6-y,.07])
    x=glass(H^t);lo,hi=bounds(x);v,f=meshdata(b.m["native"]);p=v[f]
    relevant=((p.min(1)<=hi+.62)&(p.max(1)>=lo-.62)).all(1)
    if not relevant.any():raise ValueError("unreferenced skin")
    for tri in p[relevant]:
        n=np.cross(tri[1]-tri[0],tri[2]-tri[0]);L=np.linalg.norm(n)
        if L<=1e-14:continue
        n/=L;t=t.trim_by_plane(-n,-n@tri[0]+.600001)
    t=glass(t);removed=glass(H^t)
    depth=removed.min_gap(b.outside,.8);foreign=volume(removed-b.get("seatAL"))
    if volume(removed)<1e-6 or depth<.60 or foreign>1e-9:raise ValueError(("unlicensed port relief",depth,foreign))
    return t,dict(removed_mm3=volume(removed),skin_depth_mm=depth,non_retired_stock_removed_mm3=foreign,
                  protected_fore_mm3=[hit(removed,b.get(k+h)) for k in ("guideF","seatF") for h in "LR"])


def pawl(raw,host):
    # The port pawl and forward starboard pawl already clear. Keep them
    # byte-geometrically; re-form ONLY the obstructing starboard aft blade
    # and its heel. Shift whole sections, not their inner surfaces, so blade
    # thickness is not spent to pay clearance. The working toe is unchanged.
    from n105_root_surface import end_section
    parts=[];buried=[];owner=[]
    for bit in raw.decompose():
        lo,hi=bounds(bit)
        if lo[0]<9. or lo[1]<0.:
            parts.append(bit);continue
        v,f=meshdata(bit);f=f.astype(int)
        for plane in (9.84,10.38):
            if v[:,0].min()<plane<v[:,0].max():v,f=end_section(v,f,np.ones(len(f),bool),plane)
        w=v.copy();w[:,1]+=.08*np.clip((v[:,0]-9.84)/.54,0.,1.)
        if not np.array_equal(v[v[:,0]<=9.84],w[v[:,0]<=9.84]):raise ValueError("working tooth changed")
        M=glass(geom().Manifold(geom().Mesh64(w,f.astype("u8"))));parts.append(M)
        buried.append(glass((M^host)-(bit^host)))
        # Retained entire triangles beyond X12.02; both old and newly bent
        # beam are tested. Registration must show zero flex in this clamp.
        use=v[f][:,:,0].max(1)>=12.02
        from stand_a_collar import triangle_hash
        owner.append((triangle_hash(v[f[use]]),triangle_hash(w[f[use]])))
    return glass(allof(parts)),glass(allof(buried)),sorted(owner)


def run(nose,out):
    out.mkdir(parents=True,exist_ok=False);(out/"mesh").mkdir()
    src=check(nose/"fit.json","95677f883b2eea25c358f6e1fcbb7c97ddc002f2416bae6e9831a652845409cd")
    r=read(src);b=Bench(check(*r["source"]["side"]).parent)
    if b.sources!=r["source"]:raise ValueError("changed datum")
    def get(n):
        p,h=r["assets"][n];return load([nose/p,h])
    a=get("A");F=get("F");course=r["law"];dt,pt=port_tool(b,get("bareL"))
    h0={h:get("hard"+h) for h in "LR"};hs={"L":glass(h0["L"]-dt),"R":h0["R"]}
    if max(pt["protected_fore_mm3"])>1e-10 or len(topo(hs["L"]))!=len(topo(h0["L"])):raise ValueError("protected N host")
    bm=check(*r["fore_bank"]);bb=read(bm)["materials"];j=b.names.index("pawlF");fj=b.names.index("F")
    assets={"port-hidden-die":write_mesh(out,"port-hidden-die",dt),"hardL":write_mesh(out,"hardL",hs["L"])}
    states={};old={};active={};fixed_port=get("port");fixed_star=get("star")
    split=box([11.3,2.7,9.52],[3.65,2.2,3.8]).trim_by_plane([-1,0,0],-9.84)
    # Check every changed shape. Unaltered tooth material is tested against
    # F at the actual closing/release command, not a pulled neutral proxy.
    static_overlap=[];fingerprints=[]
    for idx in np.unique(b.ids[:,j]):
        o=bb[int(idx)]["active"];old[idx]=q=load([bm.parent/o["path"],o["sha256"]])
        m,common,finger=pawl(q,hs["R"]);active[idx]=m
        # The source file stores three *overlapping* blade/heel pairs as six
        # objects. Count and volume on the UNION of each physical unit,
        # otherwise properly paying a heel looks like an amputated part.
        original_bonds=topo(glass(allof(q.decompose())))
        if len(original_bonds)!=3 or not np.allclose(topo(m),original_bonds,rtol=0.,atol=1e-8):
            raise ValueError(("N working part lost",idx,original_bonds,topo(m)))
        # A bigger root bond is not an allowed collision of the moving beam.
        # All new host-common stock must be invariant over the 12 ACTUAL
        # flexure states (therefore part of the fixed heel).
        static_overlap.append(common);fingerprints.append(finger)
        idstr=str(idx);assets["pawl-"+idstr]=write_mesh(out,"pawl-"+idstr,m)
        states[idstr]=dict(source=[str(bm.parent/o["path"]),o["sha256"]],new_heel_common_mm3=volume(common),
             new_heel_bounds=bounds(common),tooth_vertices_unchanged_through_x=9.84,source_toe_to_closed_F_mm=q.min_gap(F,.5),
             new_toe_to_closed_F_mm=m.min_gap(F,.5),components=topo(m))
    if any(f!=fingerprints[0] for f in fingerprints):raise ValueError("rooted heel material is not stationary")
    stray=max(volume(stock.trim_by_plane([-1,0,0],-12.02)) for stock in static_overlap)
    if stray>1e-7:raise ValueError(("moving leaf bound instead of rooted heel",stray))
    print("N registered pawl states",len(states),"unchanged tooth; changing host common outside shared invariant heel",stray,flush=True)
    # Cross-check history: both strokes have the same neighbors, the key
    # seated, and all 1,812 fore-law commands are retained. The rigid travel
    # bound below is only for the A stroke; diagnose existing F contacts.
    rows=[];touched={}
    for i,rec in enumerate(b.cmd):
        c=rec["command"];mid=int(b.ids[i,j]);mat=b.transforms[i,j]
        if not np.array_equal(mat,np.eye(4)):raise ValueError("pawl owner not in FS")
        ff=float(c["Afraction"])
        if 0.<ff<1.:
            if (float(c["phi"])!=119.15 or float(c["O1stroke"]) or mid!=72 or
                  not np.array_equal(b.transforms[i,fj],b.transforms[134,fj])):raise ValueError("different moving neighbor")
            rows.append(i)
        sig=mid,np.asarray(b.transforms[i,fj]).tobytes()
        if sig not in touched:
            fs=tf(F,b.transforms[i,fj])
            touched[sig]=(hit(fs,old[mid]),hit(fs,active[mid]))
    drift=max(abs(o-n) for o,n in touched.values())
    if drift>1e-7:raise ValueError(("changed fore operating contact",drift))
    G=turn(b.J,119.15);other=[get("spring0"),get("key"),tf(get("leg"),G),tf(get("wheelC"),G),
                              tf(get("wheel"),G),tf(F,b.transforms[134,fj]),fixed_port,fixed_star]
    other+=list(hs.values())+[active[72]]
    roi=box([18.,0.,12.],[30.,11.,16.]);lo,hi=bounds(roi)
    v,_=meshdata(a);rad=np.linalg.norm(v[:,[0,2]]-np.asarray(course["pivot"])[[0,2]],axis=1).max()
    for p,q in zip(np.array(course["knots"]),np.array(course["knots"])[1:]):
        aa,bb=bounds(tf(a,law(course,(p[0]+q[0])/2)))
        excursion=np.linalg.norm(q[1:3]-p[1:3])/2+2*rad*np.sin(np.deg2rad(abs(q[3]-p[3]))/4)
        if min(np.min(aa-lo),np.min(hi-bb))-excursion<=.61:raise ValueError("invalid moving ROI")
    # The sections of the crop boundary cannot be nearest at these limits.
    obs=glass(allof([m^roi for m in other]));report=bound_gap(a,obs,course,.00032)
    p=old[72].trim_by_plane([0,-1,0],0.);s=active[72].trim_by_plane([0,1,0],0.)
    hands={"unchanged_port_pawl":bound_gap(a,p,course),"corrected_starboard_pawl":bound_gap(a,s,course)}
    pre_p=tf(a,law(course,.24)).min_gap(old[72],.5);pre_h=tf(a,law(course,.19)).min_gap(h0["L"],.5)
    if max(pre_p,pre_h)>=.15:raise ValueError(("old nose controls failed to reject",pre_p,pre_h))
    print("NEGATIVE CONTROL OK restore old fore pawl %.6f or port substrate %.6f < .150"%(pre_p,pre_h),flush=True)
    print("N complete drawer centred lower/upper",report,"per hand",hands,"fore rows",len(b.cmd),"old/new contact delta",drift,flush=True)
    put(out/"fit.json",dict(parent=ref(src),registration=r["source"],law=course,assets=assets,port_relief=pt,
        states=states,heel_varying_common_mm3=stray,fore_command_rows=len(b.cmd),fore_state_pairs=len(touched),
        fore_max_contact_change_mm3=drift,drawer_transit_rows=len(rows),stroke=report,hands=hands,
        old_putback_mm=[pre_p,pre_h],nominal_eligible=bool(report["lower_mm"]>=.15),
        scope="Registered full centred N drawer only; exact historic A and F, L pawl preserved. No deposit, F7, "
              "unknown printed play, full-aircraft acceptance or additional part."))
    return int(report["lower_mm"]<.15)


if __name__=="__main__":sys.exit(run(*(Path(s).resolve() for s in sys.argv[1:])))
