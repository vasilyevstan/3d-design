"""Portable replay of an actual nose retraction rejection (not a print).

collect PASSAGE.json CLOSURE.json FRESH_DIR   Copy the exact registered solids.
replay [DIR]                                Recalculate Booleans without the project.
Blender -b --factory-startup -P n27_bay_review.py -- blend DIR
"""
import hashlib
import json
import shutil
import sys
from pathlib import Path

import numpy as np


def digest(p):
    with Path(p).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()


def read(p):return json.loads(Path(p).read_bytes())


def indices(f,n):
    """Some native display files store exact integer indices as doubles."""
    f=np.asarray(f)
    if (f.ndim!=2 or f.shape[1]!=3 or not f.size or f.dtype.kind not in "iuf"
            or not np.isfinite(f).all() or f.min()<0 or f.max()>=n or n>np.iinfo(np.int32).max):
        raise ValueError("invalid indexed triangle mesh")
    i=np.ascontiguousarray(f,dtype=np.int32)
    if not np.array_equal(f,i):raise ValueError("nonintegral triangle index")
    return i


def checked(pair):
    p,h=pair
    if digest(p)!=h:raise ValueError(("changed evidence",p))
    return Path(p)


def put(p,x):
    with p.open("x") as f:json.dump(x,f,indent=2,allow_nan=False)


def turn(J,degrees):
    a=np.deg2rad(degrees);c,s=np.cos(a),np.sin(a)
    m=np.eye(4);m[:3,:3]=[[c,0,s],[0,1,0],[-s,0,c]];m[:3,3]=J-m[:3,:3]@J
    return m


def centre_saddle(src,book):
    """Make an actual alternative on the same installed root and rotor.
    No borrowing any cap support after removing both caps. This compares
    a straight central journal and parallel thrust faces; a newly inclined
    or self-aligning race is a different contact model.
    """
    import manifold3d as md
    C,L=(np.array(book[k]) for k in ("C","L"));X,Y,Z=np.eye(3)
    w,root=src["wheel"],src["root"];wc=w.translate(C-L)
    def cyl(r,half):
        return md.Manifold.cylinder(2*half,r,r,360).rotate([-90,0,0]).translate(C-half*Y)
    def shape(m):
        a=m.to_mesh64();return np.array(a.vert_properties[:,:3]),np.array(a.tri_verts)
    def box(p,d):return md.Manifold.cube(d,True).translate(p)
    def pieces(m):return [q for q in m.decompose() if q.volume()>1e-9]
    r=1.040;half=.325;ri=r+(L-C)[2];floor=.235
    hole=cyl(ri,.36)
    clip=(cyl(1.90,half)-hole).trim_by_plane(Z,floor)
    # One upper transfer bridge across the full width of the central
    # channel, running forward onto the existing root. It never uses the
    # empty volumes left by the two outboard caps as imaginary supports.
    web=box(C+[-.74,0,1.43],[4.54,2*half,1.00])-hole
    hub=root+clip+web
    if hub.status()!=md.Error.NoError or len(pieces(hub))!=1 or min((root^web).volume(),(root^clip).volume())<.05:
        raise ValueError("unrooted central saddle")
    if max(((hub-root)^src[k]).volume() for k in ("fork","keeper"))>1e-8:raise ValueError("new stop in the carrier")
    def chord(m):
        h=m.ray_cast(C+[-2.2,0,floor+.000001-C[2]],C+[2.2,0,floor+.000001-C[2]])
        if len(h)!=4:raise ValueError(("missing C jaws at floor",len(h)))
        return h[2].position[0]-h[1].position[0]
    mouth=chord(clip);oldroof=w.min_gap(root,1.)
    if mouth>2*r-.30 or oldroof<.04:raise ValueError("central capture/removed-saddle control")
    # The thinner floor of an open C-section is not a full ring protruding
    # below the table; measure real free-spin phases and contact travel.
    vs,ff=shape(w);table=[];peak=0.
    for ang in range(360):
        T=turn(L,ang);p=w.transform(np.ascontiguousarray(T[:3]))
        peak=max(peak,(p^hub).volume());table.append(p.bounding_box()[2])
    over=(w.translate(.01*Z)^hub).volume()
    if peak>1e-6 or np.ptp(table)>.2 or over<.0002:raise ValueError(("saddle roll controls",peak,over))
    # Find the first actual *parallel* thrust seat in either direction.
    # The r=1.58 outward edge is measured from all coplanar triangles on
    # the inboard shaft shoulders, not a ray to the outer tyres.
    v=vs-L;t=v[ff];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);sz=np.linalg.norm(n,axis=1)
    ys=t[:,0,1];ax=(sz>1e-12)&(n[:,1]*np.sign(ys)<-.99999999*sz)&(abs(ys)<.85)
    if not ax.any():raise ValueError("no rotor thrust material")
    arm=float(np.linalg.norm(t[ax][:,:,[0,2]],axis=2).max())
    seats={}
    for sg in (-1,1):
        def hits(dy):return (wc.translate(sg*dy*Y)^hub).volume()
        lo,hi=0.,.37
        if hits(hi)<1e-5:raise ValueError("unreached thrust face")
        for _ in range(36):
            mid=(lo+hi)/2
            if hits(mid)>1e-10:hi=mid
            else:lo=mid
        seats[str(sg)]=[lo,hits(lo+.005)]
    if min(v[0] for v in seats.values())<.30 or min(v[1] for v in seats.values())<.001:
        raise ValueError(("axial seat / through-face control",seats))
    case=book["pure_thrust"];Fx,Fy,Fz,Mx,My,Mz=case["wrench_about_axle_FS"]
    if abs(Fx)+abs(Fz)>1e-9 or Fy<=0 or case["occurrences"]<=0:raise ValueError("not a real handling row")
    require=Mx/Fy;residual=abs(Mx)-abs(Fy)*arm
    if abs(arm-1.58)>.0001 or residual<=.02:raise ValueError("incorrect measured thrust bound")
    # For single-direction axial pressure on one inboard wheel face,
    # |Mx/Fy| is a weighted mean of contact z offsets and cannot exceed
    # this bound. A parallel single round journal has no self-equilibrated
    # radial couple in a zero-net-radial-force row. No such restriction is
    # asserted for deliberately inclined thrust seats and two edge contacts.
    print(f"N rooted centre C-saddle: throat {mouth:.6f}, floor {floor:.3f}, roll {np.ptp(table):.6f} mm, "
          f"actual ± side travel {[round(v[0],6) for v in seats.values()]}",flush=True)
    print(f"N pure axial row {case['row']}: even the entire inboard face gives arm ≤ {arm:.6f} "
          f"vs {require:.6f} mm; missing ≥ {residual:.6f} N·mm. NEGATIVE CONTROL OK "
          f"remove the C-saddle: loaded shaft loses support ({oldroof:.6f} mm air); "
          f"advance loaded shaft .010: {over:.6f} mm³",flush=True)
    return hub,dict(root_purchase_mm3=(root^clip).volume(),web_purchase_mm3=(root^web).volume(),
        root_components=len(pieces(hub)),floor_mm=floor,throat_mm=mouth,shaft_diameter_mm=2*r,
        C_full_nearest_mm=wc.min_gap(hub,.50),side_seats_mm_and_overtravel_X=seats,spin_samples=360,
        roll_spread_mm=float(np.ptp(table)),roll_peak_mm3=peak,vertical_overtravel_mm3=over,
        absent_saddle_loaded_gap_mm=oldroof,source_case=case,required_roll_arm_mm=require,
        inboard_face_max_arm_mm=arm,roll_deficit_Nmm=residual,scope=
        "Cap-free, upright straight central bearing with parallel thrust faces. No pressure or load credit "
        "on a tilted edge; no claim about a different, deliberately inclined opposed-thrust assembly. "
        "Capture chord, sampled CAD roll and the centred axial stop do not certify assembly, free motion in all poses or deposition.")


def verify(out,book):
    """Uses the raw wheel, each separate owner and first principles. No
    repo imports, cached poses, voxel volumes or original filesystem paths.
    """
    import manifold3d as md

    def mesh(pair):
        p,h=pair
        if digest(out/p)!=h:raise ValueError(("changed packaged mesh",p))
        with np.load(out/p,allow_pickle=False) as g:
            m=md.Manifold(md.Mesh64(np.ascontiguousarray(g["v"],dtype=float),
                                    np.ascontiguousarray(g["f"],dtype=np.uint64)))
        if m.status()!=md.Error.NoError or m.volume()<=0:raise ValueError(("invalid body",p))
        return m

    def size(m):
        if m.status()!=md.Error.NoError or m.volume() < -1e-8:raise ValueError("invalid operation")
        return max(0.,m.volume())

    def near(v,w,tol=1e-7):
        if abs(v-w)>tol:raise ValueError(("replay mismatch",v,w,tol))

    src={k:mesh(p) for k,p in book["inputs"].items()}
    J,C,L=map(np.array,(book[k] for k in ("J","C","L")))
    portal,guard,side,wall=[book["limits_mm"][k] for k in ("portal","guard","side","wall")]
    band=lambda y:md.Manifold.cube([36.,2*y,49.],True).translate([13.,0.,11.])
    n=src["native"];air=src["hardL"]+src["hardR"]
    film=(n-n.translate([0.,0.,.03]))^air
    film0=film-band(portal);wide=film-band(3.)
    crop=md.Manifold.cube([24.,19.,23.],True).translate([10.,0.,11.])
    overlays={"underside":film0^crop};metrics={};corners={}
    v=src["wheel"].translate(C-L)
    def cyl(r,lo,hi):
        return md.Manifold.cylinder(hi-lo,r,r,192).rotate([-90,0,0]).translate(C+[0,lo,0])
    end=book["material_witness_half_mm"];rim=cyl(1.026,-end,end)-cyl(1.012,-end-.02,end+.02)
    plug=cyl(1.022,-.2,.2);bore=cyl(.67,-.85,.85)
    near(size(rim-v)+size(plug-v),0)
    if size(rim^plug)<.02 or size(plug-(v-bore))<.50:raise ValueError("blind-bore control")
    overlays["blind-cup"]=rim+plug
    metrics.update(required_half_mm=end+side+wall+guard,deficit_mm=end+side+wall+guard-portal,
                   rim_floor_loss_mm3=size((rim+plug)-v),drilled_floor_loss_mm3=size(plug-(v-bore)))
    if metrics["deficit_mm"]<=0:raise ValueError("wrong aperture datum for this rejection")
    for k in ("plus","minus"):
        cuts={}
        for label in ("installed","compact"):
            key=k if label=="installed" else k+"-compact"
            ang,expected=book["witnesses"][k][label]
            mat=turn(J,ang)
            moved=src[key].transform(np.ascontiguousarray(mat[:3]))
            hit=moved^film0;x=size(hit);near(x,expected)
            if x<.001:raise ValueError("skin witness vanished")
            overlays[label+"-hit-"+k]=hit
            cuts[label]=x
            if label=="compact":near(size(moved^wide),0)
        clean=src[k]^band(portal-guard)
        stub=md.Manifold.cube([.4]*3,True).translate(C+[0,1.6*(1 if k=="plus" else -1),0])
        parts=[m for m in clean.decompose() if size(m)>1e-8]
        # The real cap/root press fit gives a registration seed that is
        # independent of the stub. A disconnected cap is not a bearing.
        markers=[[size(p^stub),size(p^src["root"])] for p in parts]
        if len(parts)!=2 or max(x for x,_ in markers)<.063 or max(y for _,y in markers)<.01 or (
                any(x>.001 and y>.001 for x,y in markers)):raise ValueError(("disconnected-key control",markers))
        cuts["clipped_stub_and_key_mm3"]=markers;corners[k]=cuts
    metrics["caps"]=corners
    for k in ("hardL","hardR"):
        hit=src["A"]^src[k];overlays["toe-"+k]=hit
        a=size(hit);no=size((src["A"]-src["toe-stock"])^src[k])
        near(a,book["flight"][k]);near(no,0.)
        metrics["flight_"+k+"_mm3"]=a
    # Lack of outboard faces cannot silently be replaced by an ideal
    # bearing at C. The installed central carrier is still clear at L.
    central={k:src["wheel"].min_gap(src[k],2.) for k in ("root","fork","keeper")}
    if min(central.values())<=.04:raise ValueError(("different central support",central))
    metrics["uncapped_table_wheel_gap_mm"]=central
    hits=src["wheel"].ray_cast(L+[0,0,-3.],L+[0,0,3.])
    if len(hits)!=2:raise ValueError("unregistered centre shaft")
    radius=(hits[1].position[2]-hits[0].position[2])/2;g=L[2]-C[2]
    c_ring=cyl(radius+g+wall,-.325,.325)-cyl(radius+g,-.335,.335)
    table=md.Manifold.cube([20.,20.,5.],True).translate([C[0],0.,-2.5])
    if size(c_ring^table)<.1:raise ValueError("full replacement centre ring should hit table")
    metrics["full_central_ring_comparator"]={"radius_mm":radius,"floor_z_mm":c_ring.bounding_box()[2],
        "table_intersection_mm3":size(c_ring^table),"scope":"Full concentric ring only, NOT an open-saddle design."}
    if "pure_thrust" in book:
        saddle,trial=centre_saddle(src,book)
        overlays["centre-saddle-root"]=saddle;metrics["cap_free_trial"]=trial
    print("REPRODUCED HOLD: required half-opening %.5f, deficit %.5f mm;"%(
        metrics["required_half_mm"],metrics["deficit_mm"]), "cap peaks",corners,flush=True)
    print("NEGATIVE CONTROL OK drilled centre, severed keys, widened aperture and removed flight toes; "
          f"uncapped carrier gap {min(central.values()):.6f} mm, full central ring floor {c_ring.bounding_box()[2]:.6f} mm",flush=True)
    return metrics,overlays


def collect(pfile,cfile,out):
    p,c=map(read,(pfile,cfile));inst=read(checked(p["source"]));j=read(checked(p["geometry"]))
    if c["source"]!=p["source"] or c["article"]!=p["geometry"] or p["allowed_passage"]:
        raise ValueError("not the exact measured HOLD")
    rig=read(checked(inst["rig"]));dst=out/"mesh";out.mkdir(parents=True,exist_ok=False);dst.mkdir()
    files={k:v for k,v in inst["assets"].items() if k!="released_keeper"}
    files.update({k:v for k,v in p["parts"].items() if k.endswith("-compact")})
    r=j["guarded_repair"];hl=rig["owners"]["hardL"]["source"]
    # Flight is identity; never apply the hung-open A registration to
    # the file in the FLIGHT scene. Both hard owners stay world-fixed.
    if any(not np.array_equal(np.array(rig["initial_full_matrix"][k])@rig["owners"][k]["source"]["file_to_source_local_mm"],np.eye(4))
           for k in ("hardL","hardR")):raise ValueError("unexpected shell chart")
    files.update({"native":r["native"],"hardL":[hl["active"]["source_path"],hl["active"]["sha256"]],
                  "hardR":r["closure"]["hardR"]["file"],"A":r["closure"]["A"]["file"],"toe-stock":c["toe_control_stock"]})
    book={"inputs":{},"overlays":{},"witnesses":{},"lineage":{"installed":p["source"][1],"article":p["geometry"][1],
            "bay_gate":digest(pfile),"operating_bank":c["bank"]["sha256"],"closure_gate":digest(cfile)},
          "J":p["registered_J"],"limits_mm":dict(portal=p["widest_source_half_mm"],guard=p["airframe_guard_mm"],
              side=p["seated_side_min_mm"],wall=p["minimum_wall_mm"]),"material_witness_half_mm":p["barrier"]["end_abs_WS"],
          "flight":{k:c["flight_toe_control"][k][0] for k in ("hardL","hardR")}}
    if not np.array_equal(p["axis"],[0.,1.,0.]):raise ValueError("different retraction axis")
    roll=read(checked(p["roll"]));book.update(C=roll["C"],L=roll["L"])
    fields=checked_file=checked(roll["fields"])
    with np.load(fields,allow_pickle=False) as g:
        w,ix=g["wrench_about_axle_FS"],g["case_vertex"]
        if len(ix)!=3978326 or len(w)!=20716:raise ValueError("wrong source load bank")
        row=int(np.flatnonzero((w[:,1]>.10)&(abs(w[:,0])+abs(w[:,2])<1e-10))[0])
        book["pure_thrust"]=dict(row=row,occurrences=int(np.count_nonzero(ix==row)),
                                  field_sha256=digest(checked_file),wrench_about_axle_FS=w[row].tolist())
    for k in ("plus","minus"):
        q=p["repairs"][k]["compact"];o=p["operating"][k]
        book["witnesses"][k]={"compact":[q["at_deg"],q["sampled_peak_mm3"]],
                              "installed":[o["at_deg"],o["sampled_peak_mm3"]]}
    for k,pair in files.items():
        target=dst/(k+".npz");shutil.copyfile(checked(pair),target)
        book["inputs"][k]=[str(target.relative_to(out)),pair[1]]
    metrics,over=verify(out,book)
    for k,m in over.items():
        target=dst/(k+".npz");q=m.to_mesh64()
        with target.open("xb") as f:np.savez_compressed(f,v=np.asarray(q.vert_properties)[:,:3],f=q.tri_verts)
        book["overlays"][k]=[str(target.relative_to(out)),digest(target)]
    put(out/"manifest.json",book);put(out/"replay.json",metrics)
    shutil.copyfile(__file__,out/"n27_bay_review.py")
    (out/"README.txt").write_text("A380 Run 38: NOSE CAD REJECTION, not a printable assembly.\n"
        "python -m pip install numpy manifold3d\npython n27_bay_review.py replay .\n"
        "Replay exits 0 only for the reproduced rejection and its negative controls.\n"
        "The mesh directory contains independent owner surfaces in FS mm, not a print plate.\n"
        "Blender -b --factory-startup --python-exit-code 1 -P n27_bay_review.py -- blend .\n"
        "The Blender operation requires a new output .blend; it never touches an interactive scene.\n")


def show(out,book,layout=None):
    import bpy
    from mathutils import Matrix,Vector
    if not bpy.app.background:raise RuntimeError("headless only")
    target=out/("A380-N-Retraction-HOLD.blend" if layout is None else layout["filename"])
    if target.exists():raise FileExistsError(target)
    bpy.ops.wm.read_factory_settings(use_empty=True);cache={}
    sources={**book["inputs"],**book["overlays"]};I=np.eye(4);J=np.array(book["J"])
    scenes={}
    if layout is not None:
        scenes={name:[(k,np.asarray(T)) for k,T in obs] for name,obs in layout["scenes"].items()}
    else:
        Q=I.copy();Q[:3,3]=np.array(book["C"])-book["L"]
        for mode,title in (("compact","01 Refitted caps - skin strike"),("installed","02 Installed caps - skin strike")):
            R=turn(J,book["witnesses"]["plus"][mode][0])
            cap=lambda k:k+"-compact" if mode=="compact" else k
            scenes[title]=[("underside",I),("wheel",R@Q),*[(k,R) for k in ("root","fork","keeper",cap("plus"),cap("minus"))],
                           *[(mode+"-hit-"+k,I) for k in ("plus","minus")]]
        scenes["03 Closed flight pose - blocked"]=[(k,I) for k in ("hardL","hardR","A","toe-hardL","toe-hardR")]
        scenes["04 Wheel and blind cup at C"]=[("wheel",Q),("blind-cup",I)]
        if "centre-saddle-root" in sources:
            scenes["05 Centre saddle - load rejection"]=[("wheel",I),("centre-saddle-root",I),("fork",I),("keeper",I)]
    for i,(name,obs) in enumerate(scenes.items()):
        sc=bpy.context.scene if i==0 else bpy.data.scenes.new(name);sc.name=name
        sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=.001
        sc["evidence"]="Digital collision witness only; DO NOT PRINT";sc["manifest_sha256"]=digest(out/"manifest.json")
        for k,M in obs:
            if k not in cache:
                p,h=sources[k];checked([out/p,h])
                with np.load(out/p,allow_pickle=False) as g:v=g["v"];f=indices(g["f"],len(v))
                m=bpy.data.meshes.new(k);m.from_pydata(v.tolist(),[],f.tolist());m.update()
                m["input_SHA"]=h;cache[k]=m
            o=bpy.data.objects.new(k,cache[k]);sc.collection.objects.link(o);o.matrix_world=Matrix(M.tolist());o["owner"]=k
            hit="-hit-" in k or k.startswith("toe-")
            o.color=(1.,.04,.01,1.) if hit else (.10,.57,.34,1.) if k in ("blind-cup","A") else (
                .95,.58,.12,1.) if k.startswith(("plus","minus")) else (.38,.51,.63,1.)
            if k in ("hardL","hardR","underside") or (i==3 and k=="wheel") or (
                    layout is not None and k in layout["wire"]):o.display_type="WIRE"
            o.show_in_front=hit or k=="blind-cup"
    bpy.context.window.scene=bpy.data.scenes[next(iter(scenes))]
    for area in bpy.context.screen.areas:
        if area.type=="VIEW_3D":
            s=area.spaces.active;s.shading.color_type="OBJECT";s.shading.show_shadows=False
            s.overlay.show_floor=False
            s.region_3d.view_location=(8.,0.,9.) if layout is None else layout["view_at"]
            s.region_3d.view_distance=21. if layout is None else layout["view_distance"]
            s.region_3d.view_perspective="ORTHO";s.region_3d.view_rotation=Vector((.45,.78,.45)).to_track_quat("-Z","Y")
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(target));err=0.;wrong=float("inf")
    if bpy.data.libraries or set(scenes)!=set(bpy.data.scenes.keys()):raise ValueError("external or changed scene")
    for name,obs in scenes.items():
        # A non-active scene has unevaluated matrix_world after reopen even
        # when its local transform was saved. Read the actual depsgraph.
        sc=bpy.data.scenes[name];bpy.context.window.scene=sc;bpy.context.view_layer.update()
        found={o["owner"]:o for o in sc.objects}
        if set(found)!={k for k,M in obs}:raise ValueError(("missing witness",name))
        for k,M in obs:
            o=found[k];p,h=sources[k]
            if o.data["input_SHA"]!=h or digest(out/p)!=h:raise ValueError(("source changed",k))
            with np.load(out/p,allow_pickle=False) as g:raw=g["v"];faces=indices(g["f"],len(raw))
            mesh=o.data;v=np.empty(raw.shape,np.float32);mesh.vertices.foreach_get("co",v.ravel())
            mesh.calc_loop_triangles();tris=np.empty((len(mesh.loop_triangles),3),np.int32)
            mesh.loop_triangles.foreach_get("vertices",tris.ravel())
            if not np.array_equal(tris,faces):raise ValueError(("face mismatch",k))
            m=np.array(o.matrix_world);delta=(v@m[:3,:3].T+m[:3,3])-(raw@M[:3,:3].T+M[:3,3])
            err=max(err,float(np.linalg.norm(delta,axis=1).max()))
            wrong=min(wrong,float(np.linalg.norm(delta+[.125,0,0],axis=1).min()))
    if err>=.00003 or wrong<.12495:raise ValueError(("changed registration",err,wrong))
    put(out/"blend-reopen.json",dict(filename=target.name,sha256=digest(target),scenes=len(scenes),
        worst_FS_error_mm=err,wrong_registration_min_error_mm=wrong,external_libraries=0))
    print(f"BLEND REOPEN {len(scenes)} local scenes, {err:.8f} mm; NEGATIVE CONTROL OK wrong FS pose {wrong:.6f} mm")


if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:]
    op,*args=args
    if op=="collect":collect(*(Path(s).resolve() for s in args))
    elif op in ("replay","blend"):
        root=Path(args[0]).resolve() if args else Path(__file__).resolve().parent
        book=read(root/"manifest.json")
        if op=="replay":verify(root,book)
        else:show(root,book)
    else:raise ValueError("use collect, replay or blend")
