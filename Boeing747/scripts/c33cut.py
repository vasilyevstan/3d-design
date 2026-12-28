"""C33 F1d installed solids from native C29 space and SHA-pinned inputs.

Usage: c33cut.py BLENDER_OUT RESULT
Qualify this geometry before slicing. The published gear pose is for
camera registration only; no deposited travel is certified at this stage.
"""
import json
import os
from pathlib import Path
import sys
import hashlib
import shutil
import subprocess

import numpy as np
import trimesh
from c32base import BASE


def release(path):
    return subprocess.check_output(["git","-C",Path(__file__).resolve().parents[2],
                                    "show","5a2a2c6:Boeing747/"+path])


def frozen(name):
    return name.startswith(("Fuselage_Aft","Engine_","Gear_Nose","Tail","Stand")) or "_Body_" in name


def transplant(native,dest,expected):
    import manifold3d as mf
    from c32seam import load
    from c32b import check,lines,sha
    side=dest.name[5]
    s=1 if side=="R" else -1
    model=Path(__file__).resolve().parents[1]
    src=BASE/"stl"/dest.name
    section=json.loads((model/"data/c33-y66-facet.json").read_text())["hands"][side]
    assert sha(src)==expected==section["sha256"]
    blade=load(src).trim_by_plane((0,s,0),66.)
    tongue=native.trim_by_plane((0,-s,0),-66.)
    fused=blade+tongue
    assert fused.status()==mf.Error.NoError
    out=fused.to_mesh64()
    m=trimesh.Trimesh(out.vert_properties[:,:3],out.tri_verts,process=False)
    # Avoid rounding the new cut points by up to 8 microns/1000 in X:
    # the released face planes have a 1e-6 mm tolerance after re-import.
    dest.write_text(trimesh.exchange.stl.export_stl_ascii(m))
    m=trimesh.load(dest)
    residual=abs(m.volume-blade.volume()-tongue.volume())
    components=len(tongue.decompose())
    fault=blade+tongue.translate((0,-s*1.,0))
    # trimesh.body_count counts sealed negative-volume cavities too.
    # Count connected *solids* and require the release voids unchanged.
    def cavities(t):
        return sorted(k.volume for k in t.split(only_watertight=False) if k.volume<0)
    voids=cavities(m)
    reread=load(dest)
    connected=(m.is_volume and m.is_watertight and len(reread.decompose())==1
               and len(fused.decompose())==1 and m.body_count==1+len(voids)
               and voids==cavities(trimesh.load(src)))
    check("AM2 B1 "+side,components==1 and connected and residual<=.001,
          len(fault.decompose())==1 or abs(blade.volume()-m.volume)<=.001,
          f"tongue components {components}, volume Δ {residual:.9g}, single manifold {connected}, release voids {voids}; "
          f"displaced tongue components {len(fault.decompose())}, missing Δ {abs(blade.volume()-m.volume):.6f}")
    (dest.parents[1]/"panels.txt").write_text("\n".join(lines)+"\n")
    assert components==1 and connected and residual<=.001
    return m


def leg(old,hand):
    """B7: disprove a prismatic interval using the actual drag stay.

    The constant post is not the whole part. Section X maxima are linear
    envelopes of the mesh edges; bound them at all interval endpoints.
    """
    from c32wing import shorten
    from c33root import TABLE
    z0,z1=14.04375,21.94375
    a,b=old.vertices[old.edges_unique].transpose(1,0,2)
    za,zb=a[:,2]-TABLE,b[:,2]-TABLE
    def xmax(z):
        keep=(np.minimum(za,zb)<=z)&(np.maximum(za,zb)>=z)&(za!=zb)
        return max(a[keep,0]+(b[keep,0]-a[keep,0])*(z-za[keep])/(zb[keep]-za[keep]))
    # Every interval of length 3.2 inside this band includes part of
    # the sloped drag stay. Its outer edge is a section lower bound.
    i=np.where((np.minimum(za,zb)<15.56)&(np.maximum(za,zb)>22.64))[0]
    i=i[np.argmax(a[i,0]+b[i,0])]
    edge=lambda z:a[i,0]+(b[i,0]-a[i,0])*(z-za[i])/(zb[i]-za[i])
    v=old.vertices
    cuts=np.unique(np.r_[z0,z1-3.2,v[:,2]-TABLE])
    cuts=cuts[(cuts>=z0)&(cuts<=z1-3.2)]
    miss=min(edge(z+3.2)-xmax(z) for z in cuts)
    assert miss>.001, ("check slab before invoking B7 fallback",miss)
    print("B7",hand,"no full prismatic slab, section H >=",miss,"using item 4 shorten()",flush=True)
    return shorten(old),dict(method="shorten",band=[z0,z1],minimum_section_miss=miss)


def export(src,dst):
    os.environ.update(C31_K="1.25", C31_BASE_GEO=str(src/"geometry.json"), C32_WING="1")
    import c30kit as K
    import c31stand as T
    from c33root import S,SEAT
    G=K.G
    ref=json.loads(release("data/geometry.json"))
    manifest=json.loads(release("data/sha256.json"))["installed"]
    assert json.loads((src/"skin.json").read_text())["variant"]=="F1d"
    d,kit=K.load_kit(src)
    for name in ("Gear_L_Wing","Gear_R_Wing"):
        assert abs(d["gear"][name]["seat"]-SEAT)*S<1e-9
        assert G.UNITS[name]["seat"]==SEAT
    for j in d["joints"]:
        # The wing liner already has its absolute fit in the native loft.
        if j["part"].startswith("Engine"):
            K.recut_key(kit,j,K.measure_c29_fit(src,d,j))
    for name in G.UNITS:
        K.recut_gear(kit,name)
    fore,aft=K.split(kit)
    del kit["Fuselage"]
    K.fore_trim(fore)
    shell=max(fore,key=lambda p:p["m"].volume())
    shell["m"] += G.key_male()-G.union([p["m"] for p in fore if p is not shell])
    rv=G.receiver_void(vent_to_z=min(p["m"].bounding_box()[2] for p in aft))
    for p in aft:
        p["m"]-=rv
    kit["Fuselage_Aft"],_=K.fin_trim(aft,G.TABLE_Z)
    kit["Fuselage_Aft"],_=K.fin_ramp(kit["Fuselage_Aft"])
    kit["Fuselage_Fore"]=fore
    stand=ref["stand31"]
    pivot=np.array(stand["pivot"])
    out=dst/"stl"
    out.mkdir(parents=True,exist_ok=False)
    parts=ref["parts"]
    pinned={}
    methods={}
    for name,sha in sorted(manifest.items()):
        if not (frozen(name) or name.startswith(("Gear_","mod/"))): continue
        source=BASE/"stl"/name
        assert hashlib.sha256(source.read_bytes()).hexdigest()==sha
        if name.startswith(("Gear_L_Wing_1_","Gear_R_Wing_1_")):
            group=name[:11]
            m,methods[group]=leg(trimesh.load(source),name[5])
            assert m.is_volume and m.body_count==1
            m.export(out/name)
            parts[group][0]["volume_mm3"]=m.volume
            continue
        (out/name).parent.mkdir(exist_ok=True)
        shutil.copyfile(source,out/name)
        assert hashlib.sha256((out/name).read_bytes()).hexdigest()==sha
        if frozen(name): pinned[name]=sha
    assert len(pinned)==52 and len(methods)==2
    (dst/"reuse.json").write_text(json.dumps(dict(source="5a2a2c6",frozen=pinned,legs=methods),indent=1))
    for grp,ps in kit.items():
        if grp not in ("Fuselage_Fore","Wing_L","Wing_R"): continue
        for p,row in zip(ps,parts[grp],strict=True):
            assert p.get("slot",row["slot"])==row["slot"]
            if grp.startswith("Wing_"):
                m=transplant(p["m"],out/row["stl"],manifest[row["stl"]])
            else:
                m=K.to_tri(p["m"])
                m.export(out/row["stl"])
            row["volume_mm3"]=m.volume
    # C31stand refill and re-cut operate on scaled float32 shell triangles.
    mf={}
    for row in parts["Fuselage_Fore"]:
        m=trimesh.load(out/row["stl"])
        mf[row["stl"]]=G.from_arrays(m.vertices,m.faces)
    fu=G.union(list(mf.values()))
    old=T.post(T.T.old_socket(),T.OLD_PIVOT)
    a,b,c,u,v,w=old.bounding_box()
    loc=fu^G.box(a-4,u+4,b-4,v+4,c-2,w+2)
    hull=T.M.hull_points([tuple(map(float,p)) for p in G.mesh_arrays(loc)[0]])
    host=stand["refill_host"]
    mf[host]+= (old^hull)-fu
    new=T.post(T.socket(),pivot)
    for row in parts["Fuselage_Fore"]:
        k=row["stl"]
        m=trimesh.Trimesh(*G.mesh_arrays(mf[k]-new))
        m.export(out/k)
        row["volume_mm3"]=m.volume
    assert {p.relative_to(out).as_posix() for p in out.rglob("*.stl")}==manifest.keys()
    d.update(parts=parts,scale=S,stand31=stand,c32_wing=True,diagnostic_only=True,
             pose_reference=ref["c32_gear"])
    (dst/"geometry.json").write_text(json.dumps(d,indent=1,default=str))


if __name__=="__main__":
    export(*[Path(p).resolve() for p in sys.argv[1:]])
