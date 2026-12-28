"""AM1: post-export identity, rigidity, wall, seat and mechanical checks."""
import sys,os,json
from pathlib import Path
import numpy as np
import trimesh
from scipy.spatial import cKDTree
from c32b import check,lines,sha
from c32shape import mesh
from c32fair import rings,station_wf
from c33root import S,TABLE,from_json,ROT,TRANS,rec
from c32wing import WINGS,FIVE,insert_masks,BASE


def farthest(points,other):
    # A vertex farther than the bound from every target triangle
    # disproves the Hausdorff bound. A small result alone is not a proof.
    if not len(points): return (0.,[])
    d=cKDTree(other.vertices).query(points)[0]
    subset=points[d>.00001]
    if not len(subset): return (d.max(),points[d.argmax()].tolist())
    ds=np.concatenate([trimesh.proximity.closest_point(other,q)[1]
                       for q in np.array_split(subset,(len(subset)+499)//500)])
    return (ds.max(),subset[ds.argmax()].tolist())


def frozen(old,new,build):
    import zipfile,hashlib
    from c33cut import release,frozen as pinned
    def hashes(d):
        return {f.name:sha(f) for f in sorted((d/"stl").glob("*.stl"))}
    a,b=hashes(old),hashes(new)
    assert a.keys()==b.keys()
    (new/"identity.json").write_text(json.dumps(dict(reference=a,native=b),indent=1))
    release_stl=json.loads(release("data/sha256.json"))["installed"]
    fixed={k:v for k,v in release_stl.items() if pinned(k)}
    assert fixed==json.loads((new/"reuse.json").read_text())["frozen"] and len(fixed)==52
    archive=old/"Boeing747.gcode.3mf"
    pack=json.loads(release("data/pack_manifest.json"))
    assert sha(archive)==pack["pack_sha256"]
    streams={}
    with zipfile.ZipFile(archive) as z:
        for i in (2,4,7):
            data=z.read(f"Metadata/plate_{i}.gcode")
            streams[i]=hashlib.sha256(data).hexdigest()
            if i==2: corrupt=hashlib.sha256(data[:-1]+bytes([data[-1]^1])).hexdigest()
    def identity(hashes,gcodes):
        return all(hashes[n]==v for n,v in fixed.items()) and all(
            gcodes[i]==pack["plates"][str(i)]["sha256"] for i in (2,4,7))
    name="Fuselage_Aft_1_Alloy.stl"
    fault=sha(build/"c33-f1/installed/stl"/name)
    check("G-FROZEN",identity(b,streams),identity({**b,name:fault},streams) or identity(b,{**streams,2:corrupt}),
          f"{sum(b[k]==v for k,v in fixed.items())}/52; source streams {streams}; F1 Aft_1 {fault} vs {fixed[name]}, "
          f"separate P2 byte control {corrupt}; no reslice")
    top=0.
    fore=[]
    for name in a:
        if not name.startswith("Fuselage_Fore_"): continue
        m=trimesh.load(new/"stl"/name)
        fore.append(m.is_volume and m.is_watertight and m.is_winding_consistent)
        if a[name]==b[name]: continue
        n=trimesh.load(old/"stl"/name)
        for p,q in ((m,n),(n,m)):
            v=p.vertices
            exposed=(v[:,0]<95)|(v[:,0]>262)|(abs(v[:,1])<9.5)
            top=max(top,farthest(v[exposed],q)[0])
    m=mesh(new,5)
    hole=trimesh.Trimesh(m.vertices,m.faces[1:],process=False)
    check("Body manifold",all(fore),hole.is_watertight,
          f"closed oriented colour volumes {sum(fore)}/{len(fore)}, F5 minus triangle closed={hole.is_watertight}")
    orig=json.loads((old/"data/geometry.json").read_text())
    current=json.loads((new/"geometry.json").read_text())
    detail=all(orig[k]==current[k] for k in ["gear_doors","windows","door_windows"])
    n=mesh(old,22)
    tip=n.vertices[n.vertices[:,0].argmin()]
    wrong=farthest(np.array([tip-[.01,0.,0.]]),n)[0]
    check("Fore exterior vertex screen",detail and top<=.001,wrong<=.001,
          f"bidirectional vertex/face {top:.8f}, doors + panes identical {detail}; nose -.01 {wrong:.6f}")
    for name in WINGS:
        m,n=[trimesh.load(d/"stl"/name) for d in (old,new)]
        hand=name[5]
        key="Gear_"+hand+"_Wing"
        seat=(orig["gear"][key]["seat"]-current["gear"][key]["seat"])*S
        m,n,f1=[trimesh.load(d/"stl"/orig["parts"][key][0]["stl"]) for d in (old,new,build/"c33-f1/installed")]
        def err(q):
            station=[]
            for high,dz in ((False,0.),(True,-3.2)):
                def select(v,t):
                    z=v[:,2]-t-TABLE
                    return v[z>=21.94375 if high else z<=14.04375]
                want=select(m.vertices,0.)+[0,0,dz]
                live=select(q.vertices,dz)
                station.append(max(cKDTree(q.vertices).query(want)[0].max(),cKDTree(m.vertices).query(
                    live-[0,0,dz])[0].max()))
            return np.array(station)
        e=err(n)
        v=m.vertices.copy()
        v[:,2]-=3.2*np.clip((v[:,2]-TABLE-14.04375)/7.9,0.,1.)
        out=(m.vertices[:,2]-TABLE<=14.04375)|(m.vertices[:,2]-TABLE>=21.94375)
        ctl=farthest(v[out],f1)
        same=all(a[r["stl"]]==b[r["stl"]] for r in orig["parts"][key][1:])
        check("G-LEG "+hand,abs(seat-3.2)<=.001 and max(e)<=.001 and same,
              max(err(m))<=.001 or max(err(f1))<=.001 or ctl[0]<=.001,
              f"B7 shorten; seat −{seat:.8f}; below/above vertex Δ {e}; moving SHA {same}; "
              f"stock {max(err(m)):.6f}; F1 vertex-to-face {ctl[0]:.6f} at {np.round(ctl[1],5)}")


def normal_stock(host,blade,s,hand,overcut):
    from c33root import SLOT
    rot=np.array(ROT)*np.array([1,s,1])[:,None]
    rng=np.random.default_rng(33017)
    grid=np.array([(x,y) for x in (162.35,171.91,181.46) for y in (30.2,35.,39.2)])
    measures=[]
    crossing=[]
    # Exterior skin excludes the two coincident INTERNAL butt caps at
    # Y=66. A ray through the open mouth is not a mortise-face sample.
    shell=trimesh.util.concatenate([host,blade])
    seam=np.all(abs(s*shell.triangles[:,:,1]-66.)<.00001,axis=1)
    shell.update_faces(~seam)
    for side in (-1,1):
        # The box is open at the seam. Map the 9 named stations and
        # 200 independent points on each closed roof / floor face.
        plane=SLOT[4 if side<0 else 5]
        ymax=min(SLOT[3],(66.-TRANS[1]-ROT[1][2]*plane)/ROT[1][1])
        sample=rng.uniform([SLOT[0],SLOT[2]],[SLOT[1],ymax],(200,2))
        xy=np.vstack((grid,sample))
        origins=np.c_[xy,np.full(len(xy),plane-side*.001)]@rot.T+np.array(TRANS)*[1,s,1]
        dirs=np.tile(side*rot[:,2],(len(xy),1))
        pts,ix,faces=shell.ray.intersects_location(origins,dirs)
        rows=[]
        for i in range(len(xy)):
            h=pts[ix==i]
            t=np.sort((h-origins[i])@dirs[i])
            assert len(t)>=2 and abs(t[0]-.001)<.00005,(i,t,origins[i])
            if (origins[i]+t[1]*dirs[i])[1]*s>66.: crossing.append(i)
            rows.append([*(origins[i]+t[0]*dirs[i]),t[1]-t[0],t[0]])
        measures.append(np.array(rows))
    floor,roof=measures
    # Translate the mortise face in world Z; project onto its own normal.
    shifted=floor[:,3]-.15/rot[2,2]
    values=[q[:9,3].min() for q in measures]+[q[9:,3].min() for q in measures]
    check("MW' "+hand,min(values)>=.60,overcut<5e-7 or min(shifted)>=.60,
          f"seed 33017, floor/roof 9+200 each {np.round(values,7)}; "
          f"+.35 air {overcut:.6f} mm³, −.15 floor {min(shifted):.6f}; rays across internal cap {crossing}")
    return np.vstack(measures)


def fb1(old,new,build):
    import c31hostfit as H
    import c32seam as F
    # Measure the slot from the actual as-cut faces in both replay and
    # reference. The box lies fully within the root except at the mouth.
    box=F.box([162.,29.6,21.60],[181.8,41.,26.80]).transform(np.c_[ROT,TRANS]).trim_by_plane([0,-1,0],-66.)
    ball=H.md.Manifold.sphere(.60/np.cos(np.pi/16)**2+.001,16)
    src=mesh(old,5)
    host=mesh(new,5)
    skin=from_json(new.parent/"native/skin.json")
    ref=mesh(build/"b28",5)
    stub=H.kern(host.vertices,host.faces)
    prev=H.kern(ref.vertices,ref.faces)
    srcbody=H.kern(src.vertices,src.faces)
    for s,hand,name in zip((-1,1),"LR",WINGS):
        def void(body):
            raw=F.handed(box,s)-body
            assert len(raw.decompose())==1 and raw.volume()>880
            return raw
        sl,known=void(stub),void(prev)
        def faces(k):
            q=k.to_mesh64()
            return trimesh.Trimesh(q.vert_properties,q.tri_verts,process=False)
        def both(a,b):
            return [farthest(i.vertices,j)[0] for i,j in ((a,b),(b,a))]
        err=both(faces(sl),faces(known))
        wall=(sl.minkowski_sum(ball)-sl).trim_by_plane((0,-s,0),-65.4)
        air=H.vol(wall-stub)
        bad=H.vol(wall-(stub-sl.translate((0.,0.,.35))))
        key="Gear_"+hand+"_Wing"
        socket=H.C.socket_cut(key)[0]
        roof=(socket.minkowski_sum(ball)-socket).trim_by_plane((0,0,1),H.seat_z(key)+.60)
        lost=H.vol(roof-stub)
        neg=H.vol(roof-srcbody)
        points=src.vertices[insert_masks(src.vertices)[0]&(s*src.vertices[:,1]>0)]
        moved=points+[0.,0.,-3.2]
        reverse=host.vertices+[0,0,3.2]
        # AM2: classify by local skin height, not proximity to a surface
        # we are testing. Include the REC extension below the old opening.
        x,y,z=reverse.T
        inside=(x>=194.69)&(x<=202.826)&(s*y>=31.195)&(s*y<=37.556)&(z<=26.255)
        boxpoints=reverse[inside]
        def interior(p):
            floor=np.array([skin.root_skin(x/S,abs(y)/S,None,"lower")*S for x,y,z in p])
            return p[:,2]-floor>=.30
        active=interior(moved)
        core=interior(boxpoints-[0,0,3.2])
        assert active.any() and core.any()
        rev=boxpoints[core]
        faceerr=farthest(moved[active],host)
        back=farthest(rev,src)
        shift=farthest(moved[active]+[0,0,.05],host)[0]
        nonrigid=points.copy()
        nonrigid[:,2]+=[rec(abs(y)) for y in points[:,1]]
        deform=farthest(nonrigid[active],host)[0]
        spread=np.ptp([rec(abs(p[1])) for p in points])
        # Extrude only the actual eight opening edges downwards. Distance
        # to the finite projected segments rejects the infinite-plane trick.
        wallmask=(insert_masks(src.triangles)[0].all(1)&(s*src.triangles[:,:,1]>0).all(1)
                  &(abs(src.face_normals[:,2])<1e-6)&(src.triangles[:,:,2].min(1)<22.67))
        seg=src.triangles[wallmask,:,:2]
        assert len(seg)==16
        a,b=seg.min(1),seg.max(1)
        def wall_error(p):
            err=np.maximum(0.,np.maximum(a-p[:,None,:2],p[:,None,:2]-b))
            return np.linalg.norm(err,axis=2).min(1).max()
        # Mouth ends at the first shoulder plane; evaluate the remaining
        # shallow seat/key points against their original triangles as well.
        mouth=boxpoints[(~core)&(boxpoints[:,2]<22.696)]
        shallow=boxpoints[(~core)&(boxpoints[:,2]>=22.696)]
        assert len(mouth)>=8
        gap=wall_error(mouth)
        ledge=farthest(shallow,src)[0]
        i=np.argmax(np.linalg.norm(b-a,axis=1))
        mid=(a[i]+b[i])/2.
        normal=src.face_normals[wallmask][i,:2]
        chamfer=np.array([[*(mid-.10*normal),0.],[*mid,.10]])
        chamfer_err=wall_error(chamfer)
        check("G-B4r physical wall "+hand,max(air,lost)<.0000005,min(bad,neg)<.0000005,
              f".60 slot/socket air {air:.8f}/{lost:.8f}; +.35 overcut {bad:.5f}, dropped into old {neg:.5f}")
        check("G-B4r "+hand,max(air,lost)<.0000005 and max(*err,faceerr[0],back[0],gap,ledge)<=.005,
              min(bad,neg)<.0000005 or min(shift,deform,chamfer_err)<=.005,
              f"slot V/F {np.round(err,7)}; ≥.30 n {active.sum()}/{core.sum()} forward/reverse "
              f"{faceerr[0]:.8f}/{back[0]:.8f}; mouth n {len(mouth)} wall {gap:.8f} ledge {ledge:.8f}; "
              f"REC spread {spread:.6f}, deformation {deform:.6f}, +.05 {shift:.6f}, chamfer {chamfer_err:.6f}")
        np.savetxt(new/f"wall-{hand}.csv",normal_stock(host,trimesh.load(new/"stl"/name),s,hand,bad),delimiter=",",
                   header="X,Y,Z,normal_stock,ray_to_face")
        blade=F.load(new/"stl"/name)
        tongue=blade.trim_by_plane((0,-s,0),-66.)
        reference=F.load(build/"b28/stl"/name).trim_by_plane((0,-s,0),-66.)
        tol=max(both(faces(tongue),faces(reference)))
        axis=np.array(ROT)[:,1]*[1,s,1]
        swept=(tongue.hull()+tongue.translate(12*axis)).hull()
        clash=H.vol(swept^stub)
        seated=H.vol(blade^stub)
        ctrl=H.vol(tongue.translate((0.,0.,.5))^stub)
        check("FB1 insertion "+hand,max(clash,seated)<.0000005 and tol<=.005,ctrl<.0000005,
              f"tongue Δ {tol:.7f}, swept/seated {clash:.9f}/{seated:.9f}; +.50 clash {ctrl:.5f}")


def fair(native,new):
    skin=from_json(native/"skin.json")
    r=np.array(json.loads((native/"fairing.json").read_text()))*S
    ref=rings()
    assert r.shape==ref.shape==(73,48,3)
    fault=rings(top=12.20)
    wf=station_wf(lambda y,_:np.vectorize(lambda u:skin.pinned(u)[0])(y))
    np.savetxt(new/"wf.csv",wf,delimiter=",",header="X,old,live,control,excess,local_growth")
    check("AM31 native fairing",abs(r-ref).max()<=1e-9 and max(wf[:,4])<=.05,
          abs(r-fault).max()<=1e-9 or max(wf[:,3]-wf[:,1])<=.05,
          f"73x48 Δ {abs(r-ref).max():.3g}, station excess {wf[:,4].max():.6f}; top 12.2 Δ {abs(r-fault).max():.5f}, old cliff excess {max(wf[:,3]-wf[:,1]):.6f}")


if __name__=="__main__":
    native,new,build=[Path(k).resolve() for k in sys.argv[1:]]
    old=BASE
    os.environ.update(C31_BASE_GEO=str(new/"geometry.json"),C31_K="1.25")
    fair(native,new)
    fb1(old,new,build)
    frozen(old,new,build)
    (new/"audit.txt").write_text("\n".join(lines)+"\n")
    assert all("PASS / NEGATIVE CONTROL OK" in row for row in lines)
