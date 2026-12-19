"""Rebuild the four-pad stand for the isolated §18.13p CAD handoff only.

python -B stand_a_collar.py BEARING_RUN2 NEW_DIR R1012A_ISSUE1

Preserve the loaded pad roofs and keyed flats. Build material DOWN from
the donor's actual undersides; do not lower or offset the aircraft seats.
No process edits or slicing. Output NEW_DIR/installation is for the
conductor's independent fixed/classic repeats only if the CAD gate passes.
"""
import sys
from pathlib import Path

import manifold3d as md
import numpy as np
import trimesh

from stand_a_lip import (RINGS,SOURCE_MESH,SOURCE_META,checked,decode,digest,
                         layer_islands,load,profile_gates,put,read,reprofile)


def xyz(t):
    p=t.reshape(-1,3)
    return np.unique(p,axis=0)


def triangle_hash(t):
    """Canonical positions; STL normals, face order and cyclic starts are not geometry."""
    import hashlib
    a=np.asarray(t,dtype="<f4").copy()
    a[a==0]=0
    records=sorted(b"".join(sorted(p.tobytes() for p in tri)) for tri in a)
    return hashlib.sha256(b"".join(records)).hexdigest()


def normals(t):
    return np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])


def part(t,c,s):
    return (abs(t[:,:,0]-c).max(1)<.556)&((s*t[:,:,1]).min(1)>1.10)


def buttresses(t):
    n=normals(t);h=t[:,:,2];N=np.linalg.norm(n,axis=1)
    horizontal=n[:,2]<-.99999*N
    collar=[];info={}

    def foot(xy,z,low,sx,sy):
        # A short straight land at the top ensures the support is already
        # at full width at the junction, not a few microns shy of it.
        xy=np.unique(xy,axis=0);inside=(xy-[95.5,0])*[sx,sy]+[95.5,0]
        def ring(p,H):return np.c_[p,np.full(len(p),H)]
        collar.append(md.Manifold.hull_points(np.vstack([ring(inside,low),ring(xy,z-.015),ring(xy,z+.005)])))
        return dict(start_z=low,reach_z=z,vertices=len(xy),xy_bounds=[xy.min(0).tolist(),xy.max(0).tolist()])

    ledge=horizontal&(abs(h-29.19).max(1)<.00001)
    peg=xyz(t[ledge])
    if len(peg)<5:raise ValueError("missing peg underside")
    info["key_root"]=foot(peg[:,:2],peg[:,2].max(),27.34,.50,.55)
    for c in (94.5,96.5):
        for s in (-1,1):
            name=f"{c:g}/{s:+d}";site=part(t,c,s)
            ledge=horizontal&site&(abs(h-29.32).max(1)<.00002)
            floor=xyz(t[ledge])
            if not len(floor):raise ValueError(("missing pad root",name))
            # Only the horizontal FOOT of each original web needs a
            # return. Do not fill the sides of the upper pad or its corners.
            info[name]=foot(floor[:,:2],floor[:,2].min(),27.75,.71,.52)
            info[name]["horizontal_faces_carried"]=int(ledge.sum())
    return md.Manifold.batch_boolean(collar,md.OpType.Add),info


def outward_binary_vertices(v,t):
    """Keep the original neck when writing a Boolean intersection to float STL.
    Nearest rounding at new edge/face splits removes microscopic shavings.
    New points on the donor skin must round OUT of each incident donor face.
    Original coordinates are kept; this is never an offset of the whole part.
    """
    from itertools import product
    v=np.asarray(v,dtype=float);f=np.asarray(v,dtype=np.float32).copy()
    existing={tuple(a) for a in xyz(t)}
    lo=t.min(1);hi=t.max(1);e=np.roll(t,-1,axis=1)-t
    n=normals(t);h=np.linalg.norm(n,axis=1);live=h>0;n[live]/=h[live,None]
    fixes=0;shift=0.
    for i,p in enumerate(v):
        if tuple(f[i]) in existing:continue
        use=np.flatnonzero(live&np.all((lo-2e-8<=p)&(p<=hi+2e-8),axis=1))
        if not len(use):continue
        nn=n[use];q=t[use];edge=e[use]
        half=np.einsum("ijk,ik->ij",np.cross(edge,p-q),nn)
        hit=(abs(np.einsum("ij,ij->i",p-q[:,0],nn))<2e-8)&np.all(half>=-2e-8*np.linalg.norm(edge,axis=2),axis=1)
        nn=nn[hit]
        if not len(nn) or np.min(nn@(f[i].astype(float)-p))>=-1.e-13:continue
        for r in (1,2,4):
            low=high=f[i];opts=[[a] for a in f[i]]
            for _ in range(r):
                low=np.nextafter(low,np.float32(-np.inf));high=np.nextafter(high,np.float32(np.inf))
                for j in range(3):opts[j].extend([low[j],high[j]])
            qq=np.array(list(product(*opts)));err=qq.astype(float)-p
            good=(err@nn.T>=-1.e-13).all(1)
            if good.any():
                k=np.argmin(np.where(good,np.linalg.norm(err,axis=1),np.inf))
                f[i]=qq[k];fixes+=1;shift=max(shift,float(np.linalg.norm(err[k])));break
        else:raise ValueError(("failed outward binary rounding",p,nn))
    return f,dict(new_vertices_outward_rounded=fixes,maximum_rounding_mm=shift)


def interface(t):
    n=normals(t);N=np.linalg.norm(n,axis=1);z=t[:,:,2]
    top={}
    for c in (94.5,96.5):
        for s in (-1,1):
            # The loaded surface is the actual high, shallow donor roof,
            # not the tall sloping web running out from the neck below it.
            f=part(t,c,s)&(n[:,2]>.90*N)&(z.min(1)>30.23)
            if not f.any():raise ValueError(("missing loaded roof",c,s))
            q=t[f];top[f"{c}/{s}"]={"hash":triangle_hash(q),"faces":len(q),
                "projected_mm2":float(n[f,2].sum()/2)}
    for name,q in (("peg_above_lands",t[z.min(1)>=31.04]),("bed",t[z.max(1)==0])):
        if not len(q):raise ValueError(("empty interface partition",name))
        top[name]={"hash":triangle_hash(q),"faces":len(q)}
    return top


def assembly_delta(run,meta,addition):
    from scipy.spatial.transform import Rotation
    from stand_lift import T
    ar=run/"airframe"
    layout=checked([ar/"layout.json","c4d4f5f7fc7d4b60ff56b6048ae534ab19a1cea56b9c6a2422779d6521ea77e1"])
    groups=read(layout)["groups"];hosts=[]
    sources={}
    for h in "LR":
        name="Fuselage-"+h;r=groups[name]
        f=checked([ar/(name+"-1.stl"),r["sha256"]["1"]]);sources[name]=[str(f),digest(f)]
        q=np.asarray(meta["display_matrix"])@np.linalg.inv(T(Rotation.from_euler("xyz",r["rotation"],degrees=True).as_matrix(),r["offset"]))
        hosts.append(load(f).transform(q[:3]))
    samples=[]
    for aft in (0.,.1999):
        for lift in (0.,.25,1.0,6.6):
            body_shift=(aft,0,lift-.23832*aft)
            vals=[max(0.,(addition^m.translate(body_shift)).volume()) for m in hosts]
            samples.append(dict(aft_mm=aft,lift_mm=lift,added_vs_halves_mm3=vals))
    return dict(sources=sources,samples=samples,scope="Only new underside material and partial white halves. "
                "Not a loaded seat, continuous corridor, gear fit, removal, or tip proof.")


def run(donor,out,air):
    out.mkdir(exist_ok=False,parents=True);dest=out/"installation";(dest/"stl").mkdir(parents=True)
    p0=checked([donor/"installation/stl/Stand.stl",SOURCE_MESH])
    p1=checked([donor/"installation/stand.json",SOURCE_META]);meta=read(p1)
    raw=p0.read_bytes();lip=reprofile(raw,RINGS);ctrl=out/"base-only-control.stl";ctrl.write_bytes(lip)
    old,base=load(p0),load(ctrl);bt=decode(lip)["v"].astype(float)
    supports,recipe=buttresses(bt);result=base+supports
    if result.status()!=md.Error.NoError:raise ValueError("invalid stand union")
    v=result.to_mesh64();p=dest/"stl/Stand.stl"
    binary,rounding=outward_binary_vertices(v.vert_properties[:,:3],bt)
    trimesh.Trimesh(binary,v.tri_verts,process=False).export(p)
    # No fit or geometry assertion relies on a stale in-memory CSG.
    final=load(p);wire=trimesh.load(p)
    connected=bool(wire.is_watertight and wire.is_winding_consistent and wire.body_count==1 and wire.volume>0 and
                   len(final.decompose())==1)
    t=decode(p.read_bytes())["v"].astype(float);src=decode(raw)["v"].astype(float)
    before,after=interface(src),interface(t);kept={k:before[k]==after[k] for k in before}
    n=normals(t);z=t[:,:,2];area=np.linalg.norm(n,axis=1)/2
    angles=np.rad2deg(np.arctan2(-n[:,2],np.linalg.norm(n[:,:2],axis=1)))
    active=(area>0)&(z.max(1)>0);bad=active&(angles>45.)
    worst=int(np.where(active,angles,-np.inf).argmax());nc=profile_gates(decode(lip))
    if nc["positive_area_over45_mm2"]<6.14:raise ValueError("removing the collar no longer fails")
    ledge=profile_gates(decode(reprofile(raw,(RINGS[0],(.64,47.8,42.5),*RINGS[2:]))))
    if ledge["downward_base_deg"]<=60:raise ValueError("2-mm artificial ledge passed")
    shape=profile_gates(decode(p.read_bytes()));islands=layer_islands(final)
    actual=final-base;lost=base-final
    report=assembly_delta(air,meta,actual)
    # Translation must be observable as a changed high mating surface,
    # even with the same or a larger nominal roof area.
    moved=interface(t+[.001,0,0])
    if any(v["hash"]==moved[k]["hash"] for k,v in after.items()):raise ValueError("displaced interface not detected")
    pose_ok=all(max(row["added_vs_halves_mm3"])<=1e-8 for row in report["samples"])
    ok=connected and not bad.any() and all(kept.values()) and shape["lip_ok"] and shape["top_ok"] and islands["ok"] and pose_ok and lost.volume()<1e-6
    print(f"Stand A: {int(bad.sum())} facets >45°, worst {angles[worst]:.6f}°, "
          f"one watertight solid {connected}; CAD islands {islands['levels']} planes, "
          f"min underlying area {islands['minimum_positive_overlap_mm2']:.9g} mm²",flush=True)
    print(f"Foot growth to .32: {shape['lower_growth_mm']} mm; top retreat "
          f"{max(shape['upper_retreat_rate_mm_mm']):.6f} mm/mm; unchanged triangles {kept}",flush=True)
    print(f"NEGATIVE CONTROL OK no collar {nc['positive_area_over45_mm2']:.6f} mm² at >45°; "
          f"2-mm ledge {ledge['downward_base_deg']:.3f}°; floating island {islands['floating_control_mm2']}; "
          f"displaced-mate hashes refused",flush=True)
    print(f"ADDED stock {actual.volume():.7f} mm³; removed from base-only {lost.volume():.8g} mm³; "
          f"local stock bounds {actual.bounding_box()}; mesh {digest(p)}; CAD handoff {bool(ok)}",flush=True)
    meta.update(stl_sha256=digest(p),source_stand_sha256=SOURCE_MESH,status="Isolated corrected-geometry trial ONLY. "
        "No G9, deposit, cost, cap freeze, loaded tip, removal, occlusion, or integrated gear credit.")
    put(dest/"stand.json",meta)
    put(out/"cad-proof.json",dict(cad_handoff_ok=bool(ok),source=[str(p0),SOURCE_MESH],registration=[str(p1),SOURCE_META],
        mesh=["installation/stl/Stand.stl",digest(p)],metadata_sha256=digest(dest/"stand.json"),base_recipe=RINGS,
        buttress_recipe=recipe,binary_STL=rounding,connected=connected,positive_area_facets=int(active.sum()),over45_count=int(bad.sum()),
        over45_area_mm2=float(area[bad].sum()),max_downward_deg=float(angles[worst]),worst_triangle_mm=t[worst].tolist(),
        interface_before=before,interface_after=after,exact_mate_triangles=kept,original_R43_no_collar=nc,
        bad_2mm_ledge=ledge,base_profile=shape,layer_components=islands,
        source_lip_final_volume_mm3=[old.volume(),base.volume(),final.volume()],added_to_lip_mm3=actual.volume(),
        removed_from_lip_mm3=lost.volume(),changed_upper_bounds_mm=actual.bounding_box(),
        added_stock_check=report,scope=meta["status"]))
    return ok


if __name__=="__main__":sys.exit(0 if run(*(Path(s).resolve() for s in sys.argv[1:])) else 1)
