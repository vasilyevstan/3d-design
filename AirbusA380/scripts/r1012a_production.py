"""Verify re-opened Bambu geometry, actual cap G-code and inherited join fits.
No roof, gear or stand plate is imported into the production package.
"""
import hashlib,re,sys,zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
import numpy as np
import manifold3d as md
from scipy.spatial import cKDTree
from r1012_issued import dump,stl,packed,emitted,cost,names
from r1012_downstream import project_volume,shared_edge
from r1012a_radome import read,sha
from r1012_radome import solid,components

def slices(B,D,suppress=False):
    L=read(D/"airframe/layout.json")["groups"]
    a={"run6":B/"airframe/Exterior-trial.3mf","issue":D/"airframe/Exterior-trial.3mf","reload":D/"airframe/reload.3mf"}
    rows={};ports={};pr={};parts={}
    core='{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}'
    prod='{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}'
    for role,fn in a.items():
        if suppress and role!="issue":continue
        with zipfile.ZipFile(fn) as z:
            assert z.testzip() is None
            si=ET.fromstring(z.read("Metadata/slice_info.config"))
            owner={v.get("identify_id"):v.get("name") for v in si.find("plate").findall("object")}
            raw=z.read("Metadata/plate_1.gcode");pr[role]=emitted(raw,owner,L,suppress)
            if suppress:
                assert all(not q["positive_segments"] and not q["sections"] for q in pr[role].values())
                print("NEGATIVE CONTROL OK suppressed model-cap extrusion yields zero segments in both owners; path gate FAIL")
                return 1
            rows[role]=[]
            for i in [1,2,3]:
                b=z.read(f"Metadata/plate_{i}.gcode");c=cost(b)
                c["grams"]=round(sum(map(float,re.search(rb"total filament weight \[g\]\s*:\s*([\d.,]+)",b)[1].split(b","))),2)
                rows[role].append(c)
                if role=="issue":(D/"views"/f"plate-{i}.png").write_bytes(z.read(f"Metadata/plate_{i}.png"))
            cfg=ET.fromstring(z.read("Metadata/model_settings.config"));main=ET.fromstring(z.read("3D/3dmodel.model"));dic={}
            for obj in cfg.findall("object"):
                oid=obj.get("id");label=names(obj,"name")
                root=main.find(f".//{core}object[@id='{oid}']/{core}components")
                item=main.find(f".//{core}build/{core}item[@objectid='{oid}']")
                for part in obj.findall("part"):
                    vid=part.get("id");ref=root.find(f"./{core}component[@objectid='{vid}']")
                    mesh=ET.fromstring(z.read(ref.get(prod+"path").lstrip("/"))).find(f".//{core}object[@id='{vid}']/{core}mesh")
                    digest=hashlib.sha256(ET.tostring(mesh)).hexdigest()
                    dic[names(part,"source_file")]=dict(owner=label,slot=names(part,"extruder"),build=item.get("transform"),component=ref.get("transform"),mesh=digest)
            parts[role]=dic
        ports[role]=sha(fn)
    sets=set(parts["run6"]);assert len(sets)==27 and set(parts["reload"])==set(parts["issue"])==sets
    change=[n for n in sorted(sets) if parts["run6"][n]!=parts["issue"][n]]
    assert set(change)=={"Fuselage-L-1.stl","Fuselage-R-1.stl"},change
    for n in change:
        for key in ["slot","owner","build","component"]:assert parts["run6"][n][key]==parts["issue"][n][key]
    assert parts["issue"]==parts["reload"]
    assert rows["issue"][0]["gcode_sha256"]!=rows["run6"][0]["gcode_sha256"]
    assert [r["gcode_sha256"] for r in rows["issue"][1:]]==[r["gcode_sha256"] for r in rows["run6"][1:]]
    prof={}
    for name in pr["issue"]:
        data={role:{(x["layer"],x["x"]):x for x in dd[name]["sections"]} for role,dd in pr.items()}
        vals=[]
        for k,r in data["issue"].items():
            if k not in data["run6"] or k not in data["reload"]:continue
            a0=data["run6"][k];ar=data["reload"][k]
            vals.append(dict(layer=k[0],x_mm=k[1],bed_z=r["bed_z"],bottom_issue=r["bottom"],bottom_run6=a0["bottom"],
                    delta_bottom_mm=r["bottom"]-a0["bottom"],delta_top_mm=r["top"]-a0["top"],
                    issue_line=r["bottom_line"],reload_bottom=ar["bottom"],reload_line=ar["bottom_line"]))
        assert vals and pr["issue"][name]["positive_segments"]>0
        prof[name]=max(vals,key=lambda q:max(abs(q["delta_top_mm"]),abs(q["delta_bottom_mm"])))
        assert max(abs(prof[name][k]) for k in ("delta_top_mm","delta_bottom_mm"))>.002
    pk={k:packed(a[k],D) for k in ("issue","reload")}
    assert all(r["radome_registration"]["within_00006"] for p in pk.values() for r in p.values())
    dump(D/"production.json",dict(archive_shas=ports,plate_costs=rows,packed_volumes=parts,two_changed=change,
         native_packed=pk,model_cap_deposits=pr,sampled_path_change=prof,stale_plate1_control=True))
    print("BAMBU 25/27 externally frozen mesh + transforms, 27/27 issue/reload; costs",rows["issue"])
    print("NEGATIVE CONTROL OK stale run6 plate 1 rejected; actual deposited profile",prof)
    return 0

def post(B,D):
    sys.path.insert(0,str(B/"ft-audit"))
    from surface import kit
    base,_=kit("sealed run6",B);new,_=kit("issue",D)
    source=np.load(D/"source-correspondence.npz");v0=source["v"];p=source["meridian"]
    z=np.load(D/"installation/uncut-pressure-body.npz");V=z["v"];F=z["f"][:int(source["front_faces"])]
    held=F[np.load(D/"protected-face-ids.npz")["held"].any(axis=1)]
    tr=v0[held];probes=np.vstack([tr[:,j] for j in range(3)]+[tr.mean(axis=1)]+[(tr[:,j]+tr[:,(j+1)%3])/2 for j in range(3)])
    G={};negative={}
    for own in ["pressure","L","R"]:
        q=probes if own=="pressure" else probes[probes[:,1]*(-1 if own=="L" else 1)>1e-5]
        a,I,Q=base[own].points(q);b,J,R=new[own].points(q);kept=a<.00003
        k=np.where(kept)[0][np.argmax(b[kept])]
        G[own]=dict(probes=len(q),donor_retained=int(kept.sum()),cut_or_buried=int((~kept).sum()),maximum_mm=b[k],point=q[k],
                    new_missing=int((kept&(b>=.00004)).sum()))
        assert kept.any() and G[own]["new_missing"]==0
        m=new[own];inside=((m.lo<=q[k]+.02)&(m.hi>=q[k]-.02)).all(axis=1)
        bad=m.part(~inside).points([q[k]])[0][0];assert bad>=.02
        negative[own]=dict(deleted_actual_facets=inside.sum(),missing_mm=bad)
    def key3(ix):
        x=np.sort(ix.astype("i8"),axis=1)
        return (x[:,0]*len(V)+x[:,1])*len(V)+x[:,2]
    orig_ids=np.unique(F);tree=cKDTree(V[orig_ids]);allfaces=key3(F)
    def edges(t):
        # Compare actual normals ONLY on connected actual exterior face pairs
        # corresponding to source facets. This excludes the newly cut bay wall,
        # lip components and y=0 mate. Never substitute ideal native normals.
        use=np.flatnonzero((t[:,:,0].min(axis=1)>=-.00002)&(t[:,:,0].max(axis=1)<=2.00002))
        tt=t[use];dist,ii=tree.query(tt.reshape(-1,3));idx=orig_ids[ii].reshape(-1,3)
        ok=(dist.reshape(-1,3).max(axis=1)<.00003)&np.isin(key3(idx),allfaces)
        nonzero=np.linalg.norm(np.cross(tt[:,1]-tt[:,0],tt[:,2]-tt[:,0]),axis=1)>0
        indices=use[ok&nonzero];tt=t[indices]
        U,P=np.unique(tt.reshape(-1,3),axis=0,return_inverse=True);f=P.reshape(-1,3)
        e=np.vstack((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]));g=np.tile(np.arange(len(f)),3);e.sort(axis=1)
        k=np.lexsort(e.T);e=e[k];g=g[k];ii=np.flatnonzero((e[:-1]==e[1:]).all(axis=1))
        mid=U[e[ii],0].mean(axis=1);ii=ii[(mid>=.4-.00002)&(mid<2-.00002)];a=g[ii];b=g[ii+1]
        n=np.cross(tt[:,1]-tt[:,0],tt[:,2]-tt[:,0]);n/=np.linalg.norm(n,axis=1)[:,None]
        ang=np.degrees(np.arctan2(np.linalg.norm(np.cross(n[a],n[b]),axis=1),(n[a]*n[b]).sum(axis=1)))
        imax=ang.argmax()
        return dict(all_forward_facets=len(use),matched_native_exterior_facets=len(indices),examined_native_exterior_edges=len(ang),
            max_deg=ang[imax],actual_faces=indices[[a[imax],b[imax]]],actual_edge_xyz=U[e[ii[imax]]],over_18_83=int((ang>18.83).sum()))
    L=read(D/"airframe/layout.json")["groups"];out={};ref=read(D/"station-proof.json")["angles"];folds={}
    owntri={k:m.t for k,m in new.items()}
    for tag,s in (("L",-1),("R",1)):
        la=L["Fuselage-"+tag];M=np.array([[1,0,0],[0,0,-s],[0,s,0]])
        for name in ("Exterior-trial.3mf","reload.3mf"):
            t=(project_volume(D/"airframe"/name,tag)-la["offset"])@M
            owntri[tag+"-"+name]=t
    for label,t in owntri.items():
        out[label]=edges(t)
        if label=="pressure":tag="L"
        else:tag=label[0]
        mark=ref["run6_fold_m"+("70" if tag=="L" else "26")]["endpoints"]
        record=shared_edge(t,np.array(mark),18.83)
        assert record is not None and record["within_ruled_limit"],(label,record)
        folds[label]=record
    # Float32 STL and the packed archive are metered too; no rounding the
    # construction pass down to cover a downstream crease.
    ok=all(row["over_18_83"]==0 for row in out.values())
    negative["near_unjoined"]=True
    fake=new["L"].t[folds["L"]["native_faces"]].copy();fake[1,:,2]+=.00001
    assert shared_edge(fake,np.asarray(ref["run6_fold_m70"]["endpoints"]),18.83) is None
    dump(D/"postboolean.json",dict(protected=G,actual_native_exterior_edges=out,old_fold_in_actual_owners=folds,
             actual_angle_pass=ok,negative=negative))
    print("ACTUAL COLLAR",[(k,round(v["max_deg"],7),v["over_18_83"]) for k,v in out.items()],flush=True)
    print("POSTBOOLEAN held",G,"NEGATIVE CONTROL OK removed native witness / separate near-edge",negative)
    assert ok

def assembly(D):
    L=read(D/"airframe/layout.json")["groups"];s={};vol={}
    for name,g in L.items():
        parts=[solid(D/"airframe"/(name+"-"+k+".stl")).translate(-np.asarray(g["offset"])).rotate(-np.asarray(g["rotation"])) for k in g["sha256"]]
        m=md.Manifold.batch_boolean(parts,md.OpType.Add);c=components(m);assert len(c)==1,(name,c)
        s[name]=m;vol[name]=c[0]
    rows=[]
    def sweep(n,host,start,bias):
        m,h=s[n],s[host];ts=np.linspace(0,1,1+int(np.ceil(np.linalg.norm(start)/.25)))
        vals=[max(0,(m.translate(t*np.array(start))^h).volume()) for t in ts]
        ctl=(m.translate(bias)^h).volume()
        rows.append(dict(part=n,host=host,samples=len(vals),max_mm3=max(vals),control_mm3=ctl))
        assert max(vals)<.00001 and ctl>.001
    for sign,tag in [(-1,"L"),(1,"R")]:
        for lab in ["In","Out"]:sweep("GP7270-"+lab+tag,"Wing-"+tag,[0,0,-5],[1.5,0,.7])
        for lab in ["Forward-spar","Aft-spar","Tail-spar"]:
            host="Stabilizer-" if lab=="Tail-spar" else "Wing-"
            sweep(lab,host+tag,[0,-sign*12,0],[0,0,.8]);sweep(lab,"Fuselage-"+tag,[0,-sign*32,0],[0,0,.8])
    dump(D/"issued-assembly.json",dict(positive_connected_physical_group_volumes_mm3=vol,sweeps=rows))
    print("13/13 joined physical groups;",len(rows),"sweeps; NEGATIVE CONTROL OK offset intersections",min(r["control_mm3"] for r in rows))

if __name__=="__main__":
    mode=sys.argv[1];b,d=map(Path,sys.argv[2:4])
    if mode=="paths":sys.exit(slices(b,d,"--suppress-features" in sys.argv))
    if mode=="post":post(b,d)
    if mode=="assembly":assembly(d)
