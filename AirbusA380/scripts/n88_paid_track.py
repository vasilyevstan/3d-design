"""Pay the R83 drawer corridor in permitted hidden host stock; never cut the OML or a working seat.

python -B n88_paid_track.py R56_SIDE R83_NOSE FRESH_OUT
Reports, rather than waiving, residual N-F3 shortfalls to the index/leg.
"""
import sys
from itertools import product
from pathlib import Path

import numpy as np

from n66_registered_drawer import (I,allof,box,bounds,checked,digest,drawer,geom,glass,hit,hull,
    law,load,read,run,spring_foot,tf,topo,turn,volume)
from n83_conjugate_path import bound_gap


PIN="f369482261dd40e92237218c53fca09d4fe8d9773a76472b9c7d63d7a6922338"


def corridor(A,r):
    a,b=bounds(A);a-=.001;b+=.001
    axis=[np.linspace(a[0],b[0],8),[a[1],-1.10,1.10,b[1]],[a[2],8.3,9.95,11.55,b[2]]]
    cells=[]
    for i,j,k in product(*[range(len(g)-1) for g in axis]):
        lo=np.array([axis[0][i],axis[1][j],axis[2][k]])
        hi=np.array([axis[0][i+1],axis[1][j+1],axis[2][k+1]])
        piece=A^box((lo+hi)/2,hi-lo)
        if volume(piece)>1e-10:cells.append(piece)
    if abs(sum(volume(c) for c in cells)-volume(A))>1.e-7:raise ValueError("unaccounted fitted drawer material")
    # Each convex home cell encloses its own material only. For a linearly
    # moving Y pivot, the maximum true-arc/chord deviation is r(1-cos(q/2)).
    # Build the Minkowski cube by convex hull of the translated/end vertices.
    corners=np.array(list(product((-1,1),repeat=3)));P=np.array(r["pivot"])[[0,2]]
    mat=[law(r,q[0]) for q in r["knots"]];made=[];maxsag=0.
    for cell in cells:
        v=np.asarray(geom().Manifold.hull_points(np.array(cell.to_mesh64().vert_properties)[:,:3]).to_mesh64().vert_properties)[:,:3]
        rad=np.linalg.norm(v[:,[0,2]]-P,axis=1).max();parts=[]
        for i,(l,h) in enumerate(zip(mat,mat[1:])):
            da=np.deg2rad(abs(r["knots"][i+1][3]-r["knots"][i][3]))
            sag=rad*(1-np.cos(da/2));maxsag=max(maxsag,sag)
            ends=np.vstack([v@m[:3,:3].T+m[:3,3] for m in (l,h)])
            parts.append(geom().Manifold.hull_points((ends[:,None,:]+(.18+sag)*corners[None,:,:]).reshape(-1,3)))
        made.append(glass(allof(parts)))
    return glass(allof(made)),dict(cells=len(cells),max_sag_mm=maxsag,paid_mm=.18)


def main(side,prior,out,registered=False):
    digest0="c5d627a3adac2b7cfadfa1c448356ac988b5975ea675d53ed1c2a61cf6aefb35" if registered else PIN
    src=checked([prior/"fit.json",digest0]);j=read(src)
    def get(k):
        p,h=j["assets"][k];return load([prior/p,h])
    def build(b,ix):
        if b.sources!=j["source"]:raise ValueError("foreign skin, leg or table")
        r=j["law"];dr,dm=drawer(b,r,True);A=dr["A"];homes={h:get("bare"+h) for h in "LR"}
        oldA=get("A")
        if volume(A-oldA)+volume(oldA-A)>1e-7:raise ValueError("old fitted door no longer matches")
        tool,meta=corridor(A,r)
        shell=box([17.,0.,12.],[28.,16.,22.]);wall_gauge=box([0,0,0],[1.206]*3)
        if registered:
            # The old 1.206 cube pays its *corner* even where the nearest
            # exposed face is oblique. Use a circumscribed ball gauge whose
            # SMALLEST facet offset pays the same .603 in every direction.
            b0=geom().Manifold.sphere(1.,16);mesh=b0.to_mesh64()
            v=np.asarray(mesh.vert_properties)[:,:3][mesh.tri_verts]
            nn=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);nn/=np.linalg.norm(nn,axis=1)[:,None]
            off=np.einsum("ni,ni->n",nn,v[:,0])
            if off.min()<=0:raise ValueError("nonconvex gauge orientation")
            radius=.6030001/off.min();wall_gauge=b0.scale([radius]*3)
            meta["minimum_gauge_inradius_mm"]=float(off.min()*radius)
            meta["max_gauge_circumradius_mm"]=float(radius)
        saf=(b.m["native"]^shell).minkowski_difference(wall_gauge)
        fixed_preserve=[b.get(k+h) for k in ("seatF","guideF") for h in "LR"]+[
            ix["port"],ix["star"],dr["railL"],dr["railR"],get("cam_rootL"),get("cam_rootR"),get("spring_root")]
        keep=allof(fixed_preserve)
        die=glass((tool^saf)-keep);hosts={};rec={}
        M=law(r,1.);end=tf(A,M)
        for h,host in homes.items():
            remove=glass(die^host);depth=remove.min_gap(b.outside,5.)
            if volume(remove)<.001 or depth<.60 or hit(remove,keep)>1e-7:raise ValueError(("unlicensed/empty host pocket",h,volume(remove),depth))
            new=glass(host-die)
            if len(topo(new))!=len(topo(host)):raise ValueError(("new detached host stock",h,topo(host),topo(new)))
            hosts[h]=new;rec[h]=dict(prior=j["cuts"][h],new_hidden_removed_mm3=volume(remove),minimum_depth=depth,
                protected_stock_loss=hit(remove,keep),old_parked_mm=end.min_gap(host,.6),new_parked_mm=end.min_gap(new,.6))
        if not registered:
            if rec["R"]["old_parked_mm"]>.0686 or rec["R"]["new_parked_mm"]<.15:
                raise ValueError(("R83 park relief ineffective",rec))
            print("NEGATIVE CONTROL OK restore starboard host: parked clearance",rec["R"]["new_parked_mm"],"->",rec["R"]["old_parked_mm"],flush=True)
        else:
            q=tf(A,law(r,j["drawer"]["full_stroke_bound"]["witness_fraction"]))
            before,after=[q.min_gap(m,.5) for m in (homes["L"],hosts["L"])]
            if before>.079 or after<.15:raise ValueError(("R88 oblique wall witness not fixed",before,after))
            meta["restore_R88_at_transit"]=[after,before]
            print("NEGATIVE CONTROL OK restore cube-trimmed R88 port substrate",after,"->",before,"mm",flush=True)
        G=turn(b.J,119.15);k=134;P=read(checked(j["fore_bank"]));nn=b.names.index("pawlF")
        po=P["materials"][int(b.ids[k,nn])]["active"];pawl=load([Path(j["fore_bank"][0]).parent/po["path"],po["sha256"]])
        if registered:
            from n27_lock_skin import patch
            # Re-profile the concealed upper on the actual UP command; no
            # loss at the original lower, integral flag or captive bearing.
            # The small fixed tip relief is allowed ONLY with its surviving
            # working planes, material bonds, suppression controls re-measured.
            lc=tf(tool,np.linalg.inv(G));removed=(ix["leg"]^lc);pold=ix["port"];pnew=glass(pold-tool)
            legs=glass(ix["leg"]-lc);trips=[hit(removed,ix[k]) for k in ("lower","flag","runner")]
            if max(trips)>1e-7 or len(topo(legs))!=1 or len(topo(pnew))!=len(topo(pold)):
                raise ValueError(("paid pocket amputates protected N gear",trips,topo(legs),topo(pold),topo(pnew)))
            if hit(ix["key_sleeve"],tool)>1e-7:raise ValueError("changed keyed sleeve")
            tips=glass(ix["stop_faces"]-tool);areas={}
            bonds=[hit(x,hosts["L"]) for x in pnew.decompose() if volume(x)>1e-8]
            if not bonds or min(bonds)<=.06:raise ValueError(("unbacked port index after profiling",bonds))
            for name in j["index"]["faces"]:
                P0,n=np.array(name["plane_point"]),np.array(name["normal"]);e=np.array([0.,1.,0.]);f=np.cross(n,e)
                op=pnew if name["name"].endswith("stop") else ix["key"]
                m=tf(legs,turn(b.J,name["deg"]));area=(patch(m,P0,n,e,f,1)&patch(op,P0,n,e,f,-1)).area
                areas[name["name"]]=area
            if min(areas.values())<.50:raise ValueError(("lost seated N working area",areas))
            meta["hidden_N_package"]=dict(leg_removed_mm3=volume(removed),removed_lower_flag_runner=trips,
                fixed_tip_removed_mm3=hit(ix["stop_faces"],tool),port_remaining_root_bonds=bonds,
                updated_contact_planes_mm2=areas,source_graft_faces_are_before_and_not_a_load_basis=True)
            ix.update(leg=legs,port=pnew,stop_faces=tips,upper_bridge=glass(ix["upper_bridge"]-lc))
        objects={**hosts,**{"guide"+h:dr["rail"+h] for h in "LR"},
            "stowed-leg":tf(ix["leg"],G),"port-index":ix["port"],"star-race":ix["star"],"returned-key":ix["key"],
            "actual-fore":tf(get("F"),b.transforms[k,b.names.index("F")]),"actual-fore-pawl":tf(pawl,b.transforms[k,nn]),
            "stowed-C-wheel":tf(get("wheelC"),G),"table-wheel-comparator":tf(get("wheel"),G),
            "spring":get("spring0"),"spring-root":spring_foot(hosts,-.15),"old-cam-roots":get("cam_rootL")+get("cam_rootR")}
        # Crop + margin from R83: this run changes neither the moving solid
        # nor its law. Recheck the whole path on the complete un-cropped
        # hosts for the purchased gap; the broad ROI is just for the rest.
        hbound=bound_gap(A,hosts["L"]+hosts["R"],r)
        other=allof(objects.values())^box([18.,0.,12.],[30.,11.,16.])
        bnd=bound_gap(A,other,r);q=tf(A,law(r,bnd["witness_fraction"]))
        values={n:q.min_gap(m,.6) for n,m in objects.items()}
        # If hidden working hardware is next, locate the stock; do NOT cut
        # its stop or its native lower silhouette to make our gate turn green.
        leg=glass(ix["leg"]^tf(tool,np.linalg.inv(G)));port=glass(ix["port"]^tool)
        conflict=dict(leg_mm3=volume(leg),leg_on_original_lower=hit(leg,ix["lower"]),leg_on_flag=hit(leg,ix["flag"]),
                      leg_on_runner=hit(leg,ix["runner"]),leg_FS_box=leg.bounding_box() if volume(leg)>1e-10 else None,port_mm3=volume(port),
                      port_on_stop=hit(port,ix["stop_faces"]),port_on_key_guide=hit(port,ix["key_sleeve"]))
        dm.update(**{("R88" if registered else "R83"):[str(src),digest(src)]},cut=rec,paid_tool=meta,host_stroke_bound=hbound,full_stroke_bound=bnd,
            at_witness=values,hardware_classification=conflict,unchanged_door_loss_mm3=volume(oldA-A),
            scope="Continuous centred-shutter bounds only. No F7 or closure/clearance/play credit on other owners.")
        print("N88 uncut moving parts; both fixed shells",hbound,"all owners",bnd,values,"next stock",conflict,flush=True)
        return [(0.,r,dict(only_ranking=True))],r,dr,dm,hosts,rec
    return run(side,out,build,spring_foot_dy=-.15)


if __name__=="__main__":
    a=sys.argv[1:]
    if len(a)>3 and a[3]!="registered":raise ValueError("unrecognized N wall trial")
    sys.exit(main(*(Path(p).resolve() for p in a[:3]),len(a)>3))
