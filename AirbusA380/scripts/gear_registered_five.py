"""Rebuild one registered gear inspection assembly. No slicer or live Blender.

mains COUPLED VERIFIED R41 R42 R14_SCENES_JSON OUT
join MAINS_OUT N_DRAWER_OUT OUT
Blender -b --factory-startup --python-exit-code 1 -P gear_registered_five.py -- blend OUT
Physical failures are retained and named. A snapshot is not a continuous sweep.
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np


I=np.eye(4)
PINS={"WL":"b0144ceb95c23b30a13a8f95b18ab84342d1f9f1c31fda027aacdf8f6b987bbe",
      "WR":"6f39f1aa4adf0b9a62707b0240c8fd28c9ff72e72250573aa39301cf572724e1",
      "BL":"29f28b282eb87b5a2c5f2e32805f92d30a4b58527710bd803a9e197c2ec0b6b2",
      "BR":"67c9cdc367d9767cb0ca7eab915c2b665c3a9e7d0a9af448ca29f87870c3ff35",
      "air":"e817f50dcf0a06267ae7ab1b54e0d0412104b2d3ce3b22cc7f20cd4b4037e76c"}


def sha(p):
    with Path(p).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()


def check(p,h):
    if sha(p)!=h:raise ValueError(("changed registered input",str(p)))
    return Path(p)


def read(p):return json.loads(Path(p).read_bytes())


def put(p,v):
    def cv(a):return a.tolist() if isinstance(a,np.ndarray) else a.item()
    with p.open("x") as f:json.dump(v,f,allow_nan=False,indent=2,default=cv)


class Store:
    def __init__(self,out):
        self.out=out;(out/"meshes").mkdir(parents=True,exist_ok=False)
        self.assets={};self.scenes={}
    def add(self,k,m):
        from n66_registered_drawer import volume
        if volume(m)<=1e-8:raise ValueError(("missing installed solid",k))
        q=m.to_mesh64();p=self.out/"meshes"/(k+".npz")
        # A given content is stored once even when it is on every pose.
        with p.open("xb") as f:np.savez_compressed(f,v=q.vert_properties[:,:3],f=q.tri_verts)
        self.assets[k]=[str(p.relative_to(self.out)),sha(p)]
        return k
    def pose(self,sc,n,k,T=I):
        self.scenes.setdefault(sc,[]).append(dict(owner=n,mesh=k,T=T.tolist()))


def release(key,stationary,jaws,fork,h):
    """Reprofile only obstructed W crosskey stock in its own material frame.
    Require a connected returned key AND a real obstruction at both jaw backs.
    Do not promote an amputated jaw face or a fragmented key to production.
    """
    from n66_registered_drawer import box,bounds,glass,hit,topo,volume
    from n27_upper_return import swept
    z=np.array([0.,0.,2.49]);lo,hi=bounds(key);roi=box((lo+hi+z)/2,hi-lo+z+.60)
    obstacles=stationary+fork+jaws[0]+jaws[1]
    c=obstacles^roi
    if volume(c)<=0:raise ValueError("empty W release obstacle")
    tool=swept(c,-z)
    raw=swept(key,z);baseline=hit(raw,obstacles);variants=[]
    for pay in (.0,.026,.08,.15):
        die=tool if pay==0 else tool.minkowski_sum(box([0,0,0],[2*pay]*3))
        q=glass(key-die)
        if volume(q)<.1:continue
        neg=[hit(j.translate([sg*.20,0.,0.]),q) for j,sg in zip(jaws,(-1,1))]
        course=swept(q,z);bad=hit(course,obstacles);components=topo(q)
        good=bad<=1e-7 and min(neg)>.02 and len([n for n in components if n>0])==1
        variants.append((good,pay,q,dict(paid=pay,remaining_hit=bad,wrong_order=neg,components=components)))
    if not variants:raise ValueError("no W key after trim")
    good,pay,q,row=min(variants,key=lambda v:(not v[0],v[3]["remaining_hit"]>1e-7,-min(v[3]["wrong_order"]),v[1]))
    print("W"+h,"returned crosskey, full vertical withdrawal",baseline,"->",row,flush=True)
    return q,dict(source_interference=baseline,variants=[r for g,p,q,r in variants],selected=pay,
                  nominal_key_release=good,scope="Real W crosskey only; jaw release, positive retention, fork grounding and loads remain separate.")


NAMES=["01 Flight","02 Both-cover release","03 Shared transit","04 Down, before lock","05 Ground after return"]
AIR_SCENE="06 Down airborne on stand"


def mains(root,verify,w41,b42,air,out):
    from f9_pair import Fixture
    from n65_index_tray import allof,box,glass,hit,tf,volume
    from n27_lock_skin import load
    from n66_registered_drawer import topo
    from n27_upper_return import swept
    from stand_lift import load as stl
    S=Store(out);manifest=read(check(air,PINS["air"]));fixtures={};raw={};rpts={};native={}
    META=Path(__file__).resolve().parents[1]/"diagnostics/stand-roof-cad/installation/stand.json"
    display=np.asarray(read(META)["display_matrix"]);work=np.linalg.inv(display)
    # This is the NOMINAL CAD socket reservation, not the stand or its
    # deposited seating translation. Preserve the actual keyed source faces.
    win=tf(box([95.5,0.,32.9],[7.56,3.98,9.40]),work)
    collar=tf(box([95.5,0.,32.9],[7.64,4.06,9.48]),work)
    for h in "LR":
        s=fixtures[h]=Fixture(root,verify,h);mirror=lambda v:tf(v,s.M)
        W=read(check(w41/("wing-"+h)/"fit.json",PINS["W"+h]));B=read(check(b42/("body-"+h)/"fit.json",PINS["B"+h]))
        if W["inputs"]!=s.sources or B["inputs"]!=s.sources:raise ValueError("W/B geometry not on this common host")
        w={k:load(z) for k,z in W["files"].items()}
        b={k:{n:load(v) for n,v in spec["files"].items()} for k,spec in B["panels"].items()}
        ap="native Fuselage-"+h+"-1";p,z=manifest["assets"][ap]
        M=next(q["M"] for q in manifest["scenes"][0]["objects"] if q["n"]==ap)
        native[h]=tf(stl(check(p,z)),np.array(M))
        site=read(root/"socket26"/h/"result.json")["host"];purchase=read(check(*site))["removed"]
        # The W pocket was issued in signed FS. The B host is +|WS|.
        base=s.H-mirror(load(purchase))
        joins=[base,w["fixed_dock"],s.wx["mount"],s.bo["return0"],s.bo["return1"]]
        # A B catch is a deforming fixed owner. Use its actual neutral
        # or withdrawn material; do not keep both in one fixed envelope.
        raw[h]=dict(w=w,b=b,W=W,B=B,neutral=[b[k]["bearing"] for k in ("fore","aft")],
                    out=[b[k]["released"] for k in ("fore","aft")],fixed=joins)
        rpts[h]=dict(sources=s.sources,body=PINS["B"+h],wing=PINS["W"+h],native=[p,z],W_pocket=purchase,
                    actual_W_removed=hit(s.H,mirror(load(purchase))),mount_bond=hit(s.wx["mount"],base))
    shell=native["L"]+native["R"]
    # Genuine, connected inter-station fuselage, taking purchase at both
    # ends. Retain the registered native post-bay continuation as well.
    link=shell^box([45.95,0.,16.],[39.24,29.,35.])
    S.add("interstation",link)
    aft=shell^box([162.8,0.,16.],[66.72,29.,36.]);S.add("aft",aft)
    cut=win-shell;roof=win^shell
    if volume(cut)<15 or volume(roof)<4:raise ValueError("registered socket window missing its negative or its roof")
    hosts={}
    for cap,mode in (("locked","neutral"),("released","out")):
        groups={h:tf(allof(raw[h]["fixed"]+raw[h][mode]),fixtures[h].M) for h in "LR"}
        union=glass(allof(groups.values()))
        # Never charge interpenetrating cross-seam mount stock twice. The
        # nominal issued socket occupies the local volume, including roof.
        old=hit(union,cut);opts=[]
        # Try an overlapping transverse scarf, then cut only the true
        # socket negative. Every variant is measured; don't hide a missing
        # roof with a sampled clearance or a switched CAD/deposit datum.
        for label,formed in (("overlapped-window",(union-win)+(shell^collar)),
                             ("reserve-and-reinstate",(union-cut)+(shell^collar)),
                             ("cut-after-stock",(union+(shell^collar))-cut)):
            fixed=glass(formed);rem=hit(fixed,cut);roof_err=volume(roof-fixed)
            opts.append([label,rem,roof_err]);print("shared socket",cap,opts[-1],flush=True)
            if max(rem,roof_err)<=1e-6:break
        else:raise ValueError(("nominal socket stock did not close",opts))
        hosts[cap]=fixed
        for h,sg in (("L",-1),("R",1)):
            part=fixed.trim_by_plane([0.,sg,0.],0.)
            S.add("mid-"+h+"-"+cap,part)
            rpts[h][cap+"_host"]=dict(overlap_removed_socket=old,final_negative_hit=rem,missing_roof=roof_err,
                components=topo(part),original_cross_seam_overlap=hit(groups["L"],groups["R"]))
    for h in "LR":
        s=fixtures[h];r=raw[h];w=r["w"];B=r["B"];ms=r["b"];R=s.M
        fixed=tf(hosts["locked"],R);jaw=[w["jaw0"],w["jaw1"]];wing=s.wing(0)
        q,rr=release(w["crosskey"],fixed,jaw,wing["fork"],h);rpts[h]["key"]=rr
        end=q.translate([0.,0.,2.49]);ends=[m.translate([sg*1.42,0.,0.]) for m,sg in zip(jaw,(-1,1))]
        route=[];wparts={}
        for i,(m,sg) in enumerate(zip(jaw,(-1,1))):
            st=swept(m,np.array([sg*1.42,0.,0.]))
            route.append({k:hit(st,g) for k,g in {"fixed":fixed,"withdrawn-key":end,
                         "opp-returned":jaw[1-i],"opp-withdrawn":ends[1-i],**{k:v for k,v in wing.items() if k!="mount"}}.items()})
            wparts[f"W{h}-jaw{i}"]=S.add(f"W{h}-jaw{i}",tf(m,R))
        rpts[h]["full_jaw_release_return"]=route
        wparts[f"W{h}-crosskey"]=S.add(f"W{h}-crosskey",tf(q,R))
        for n in ("fore","aft"):S.add(f"B{h}-{n}-attached-cover",tf(ms[n]["leaf"],R))
        for it,(sc,i,park,unlock,keylift,op) in enumerate(zip(NAMES,[49,49,24,0,0],[0,1,1,1,1],[1,1,1,1,0],[1,1,1,1,0],[0,1,0,0,0])):
            cap="released" if op else "locked"
            for h0 in "LR":
                root_name="mid-"+h0+"-"+cap
                if h=="L":S.pose(sc,"main shared "+h0,root_name)
            W=s.wing(i);body=s.body(float(s.knots[i]));del W["mount"];del body["return0"],body["return1"]
            for unit,parts in (("W",W),("B",body)):
                for n,m in parts.items():
                    name=f"{unit}{h}-{n}";asset=name+f"-{i}"
                    if asset not in S.assets:S.add(asset,tf(m,R))
                    S.pose(sc,name,asset)
            for n in wparts:
                v=I.copy()
                if n.endswith("crosskey"):v[2,3]=2.49*keylift
                else:v[0,3]=(-1 if n.endswith("0") else 1)*1.42*unlock
                S.pose(sc,n,wparts[n],v)
            for n in ("fore","aft"):
                name=f"B{h}-{n}-attached-cover";T=R@np.asarray(B["panels"][n]["metrics"]["from_closed"])@R if park else I
                S.pose(sc,name,name,T)
            # Distinct signed units, not an independence proof.
            actual_w=allof(W.values());actual_b=allof(body.values());merged=tf(hosts[cap],R)
            panels={n:tf(ms[n]["leaf"],np.asarray(B["panels"][n]["metrics"]["from_closed"]) if park else I) for n in ms}
            jaws_here=allof((ends if unlock else jaw)+[end if keylift else q])
            rpts[h].setdefault("poses",{})[sc]=dict(W_B=hit(actual_w,actual_b),W_withdrawal_B=hit(jaws_here,actual_b),
                W_withdrawal_W=hit(jaws_here,actual_w),cover_cover=hit(panels["fore"],panels["aft"]),
                covers={n:dict(host=hit(m,merged),W=hit(m,actual_w),B=hit(m,actual_b),
                               W_return=hit(m,jaws_here),floor=m.bounding_box()[2]) for n,m in panels.items()})
        for n,ss in ms.items():
            # Reproduce the actual positive indexed B park-and-release challenge.
            from b_register_pair import pose
            z=B["panels"][n]["metrics"];old=z["original"]
            m=tf(ss["leaf"],pose(old,z["draw_mm"]-.12,z["park_deg"]))
            vals=[hit(m,ss[k]) for k in ("bearing","released")]
            if vals[0]<.003 or vals[1]>1e-7:raise ValueError(("missing B held/release control",h,n,vals))
            print("NEGATIVE CONTROL OK B"+h,n,"parked catch .12 withdrawal, engaged/released:",vals,flush=True)
    put(out/"article.json",dict(assets=S.assets,scenes=S.scenes,report=rpts,chart="signed aircraft FS, mm",
        socket="structural nominal CAD only; no deposited stand shift or loading",scope="Five commanded snapshots for later N join; not an independently swept or printable assembly."))


def join(main,nose,out):
    from n66_registered_drawer import allof,bounds,checked,glass,hit,law,mv,tf,turn,volume,Y
    from n27_lock_skin import load
    S=Store(out);m=read(main/"article.json");n=read(nose/"fit.json")
    use=lambda dir,d,k:load([dir/d["assets"][k][0],d["assets"][k][1]])
    import shutil
    for k,(p,h) in m["assets"].items():
        src=check(main/p,h);dst=out/p;shutil.copyfile(src,dst);S.assets[k]=[p,h]
    S.scenes=m["scenes"];J=np.asarray(n["datum"]["J"]);book=read(checked(n["sources"]["commands"] if "sources" in n else n["source"]["commands"]))
    has_return="return_leaf" in n
    for k in ("leg","wheel","wheelC","key","A","F","hardL","hardR",*(("spring0","spring075") if has_return else ())):
        S.add("N-"+k,use(nose,n,k))
    P=checked(n["source"]["table"]);B=read(checked(n["fore_bank"]));combined={}
    with np.load(P,allow_pickle=False) as t:
        names=list(t["owner_names"]);T=t["active_local_to_FS_mm"];ids=t["active_material_id"]
        for sc,i in zip(NAMES,(0,212,489,736,905)):
            c=book[i]["command"];G=turn(J,float(c["phi"]))
            poses={"leg":G,"wheel" if i==905 else "wheelC":G,"key":mv(-float(c["O1stroke"])*Y),
                   "A":law(n["law"],float(c["Afraction"])),"F":T[i,names.index("F")]}
            for k,M in poses.items():S.pose(sc,"N-"+k,"N-"+k,M)
            if has_return:
                w=float(c["O1stroke"])
                if w not in (0.,.75):raise ValueError("unregistered intermediate spring for snapshot")
                S.pose(sc,"N-key-return","N-spring075" if w else "N-spring0")
            for k in (("pawlF",) if has_return else ("pawlF","camL","camR")):
                j=names.index(k);mid=int(ids[i,j]);owner=f"N-{k}-{mid}"
                if owner not in S.assets:
                    o=B["materials"][mid]["active"];S.add(owner,load([Path(n["fore_bank"][0]).parent/o["path"],o["sha256"]]))
                S.pose(sc,"N-"+k,owner,T[i,j])
            cap="released" if sc==NAMES[1] else "locked"
            combined.setdefault(cap,{})
            for h,sg in (("L",-1),("R",1)):
                key="fixed-"+h+"-"+cap
                if key not in S.assets:
                    nose_half=use(nose,n,"hard"+h);lr=use(main,m,"interstation").trim_by_plane([0,sg,0],0.)
                    aft=use(main,m,"aft").trim_by_plane([0,sg,0],0.);mid=use(main,m,"mid-"+h+"-"+cap)
                    bonds=[hit(nose_half,lr),hit(lr,mid),hit(mid,aft)]
                    if min(bonds)<=.1:raise ValueError(("not a continuous native interstation bridge",h,bonds))
                    S.add(key,glass(allof([nose_half,lr,mid,aft])));combined[cap][h]=bonds
                q=next(z for z in S.scenes[sc] if z["owner"]=="main shared "+h)
                q.update(owner="shared N-W-B host "+h,mesh=key)
    put(out/"article.json",dict(meshes=S.assets,scenes=S.scenes,joins=combined,
        sources=[[str(main/"article.json"),sha(main/"article.json")],[str(nose/"fit.json"),sha(nose/"fit.json")]],
        scope="Registered diagnostic, collisions deliberately retained. Interstation and aft are actual white stock. Other airframe colours, stand and loads not part of this CAD check. No production."))


def blend(out):
    import bpy
    from mathutils import Matrix
    j=read(out/"article.json");assets=j["meshes"];meshes={}
    for name in j["scenes"]:
        sc=bpy.data.scenes.new(name)
        for z in j["scenes"][name]:
            k=z["mesh"]
            if k not in meshes:
                p,h=assets[k]
                with np.load(check(out/p,h),allow_pickle=False) as a:
                    mesh=bpy.data.meshes.new(k);mesh.from_pydata(a["v"].tolist(),[],a["f"].tolist());mesh.update()
                meshes[k]=mesh
            o=bpy.data.objects.new(z["owner"],meshes[k]);sc.collection.objects.link(o);o.matrix_world=Matrix(z["T"])
            # Blender display names are not owner IDs. In particular, real
            # source owner suffixes and Blender's global .001 suffix can
            # coincide. Persist the scene-local bill of material instead.
            o["a380_owner"]=z["owner"];o["a380_mesh"]=k
            n=z["owner"];o.color=((.78,.78,.8,1) if n.startswith("shared") else (.27,.32,.38,1) if "rotor" in n or "wheel" in n else
                (.18,.58,.77,1) if n.startswith("N") else (.88,.55,.18,1) if n.startswith("W") else (.43,.68,.39,1))
        sc["evidence_status"]=j["scope"];sc.display.shading.color_type="OBJECT";sc.display.shading.show_shadows=False
    for sc in list(bpy.data.scenes):
        if sc.name not in j["scenes"]:bpy.data.scenes.remove(sc)
    expected_order=NAMES+[AIR_SCENE] if AIR_SCENE in j["scenes"] else NAMES
    if set(expected_order)!=set(j["scenes"]):raise ValueError("unregistered assembly scene set")
    bpy.context.window.scene=bpy.data.scenes[expected_order[-1]];f=out/"A380-installed-gear-HOLD.blend"
    if f.exists():raise FileExistsError(f)
    bpy.ops.wm.save_as_mainfile(filepath=str(f));bpy.ops.wm.open_mainfile(filepath=str(f))
    err=0.;layout={};cache={};controls={}
    def owner_table(rows):
        labels=[name for name,obj in rows]
        if len(set(labels))!=len(labels):raise ValueError("duplicate reopening owner")
        return dict(rows)
    def registration(o,z,material,offset=None):
        v,export=material
        M=np.array(o.matrix_world,dtype=float);T=np.asarray(z["T"])
        if offset is not None:M[:3,3]+=offset
        return float(np.linalg.norm((v@M[:3,:3].T+M[:3,3])-(export@T[:3,:3].T+T[:3,3]),axis=1).max())
    for sc in bpy.data.scenes:
        # A non-active scene retains matrix_basis, but Blender may return a
        # stale identity matrix_world until that scene's depsgraph evaluates.
        bpy.context.window.scene=sc;sc.view_layers[0].update()
        layout[sc.name]=len(sc.objects);expect=j["scenes"][sc.name]
        rows=[(q["a380_owner"],q) for q in sc.objects];by_owner=owner_table(rows)
        if set(by_owner)!={z["owner"] for z in expect} or len(rows)!=len(expect):raise ValueError("missing installed object after reopen")
        for z in expect:
            o=by_owner[z["owner"]];k=z["mesh"];mesh=o.data
            if o["a380_mesh"]!=k:raise ValueError(("wrong reopened stock",sc.name,z["owner"]))
            if k not in cache:
                p,h=assets[k]
                with np.load(check(out/p,h),allow_pickle=False) as g:
                    v=g["v"];tri=g["f"]
                actual=np.empty(3*len(mesh.vertices),np.float32);mesh.vertices.foreach_get("co",actual);actual=actual.reshape(-1,3)
                loops=np.empty(len(mesh.loops),np.int32);mesh.loops.foreach_get("vertex_index",loops)
                lengths=np.empty(len(mesh.polygons),np.int32);mesh.polygons.foreach_get("loop_total",lengths)
                if not(np.array_equal(v.astype(np.float32),actual) and np.all(lengths==3)
                       and np.array_equal(tri,loops.reshape(-1,3))):raise ValueError(("archive vs reopened mesh",k))
                cache[k]=(mesh.as_pointer(),(actual.astype(float),v))
            ptr,pair=cache[k]
            if mesh.as_pointer()!=ptr:raise ValueError(("asset exchanged after reopen",k))
            err=max(err,registration(o,z,pair))
        if not controls:
            try:owner_table(rows+[rows[0]])
            except ValueError:controls["duplicate_owner_rejected"]=True
            else:raise ValueError("duplicate owner accepted")
            z=expect[0];o=by_owner[z["owner"]]
            d=registration(o,z,cache[z["mesh"]][1],np.array([.020,0,0]))
            if d<.0199:raise ValueError(("registration control failed to detect a shifted part",d))
            controls["one_owner_shift_0020_mm"]=d
            print("NEGATIVE CONTROL OK duplicate owner rejected; .020 mm shifted owner measured",d,flush=True)
    if err>.00005 or set(layout)!=set(expected_order):raise ValueError(("scene registration lost",err,layout))
    put(out/"reopen.json",dict(blend=[f.name,sha(f)],scenes=layout,registration_mm=err,
        source=[str(out/"article.json"),sha(out/"article.json")],checks="All posed vertices against unrounded archives, actual triangle loops and exact scene-local owner IDs.",controls=controls))
    print("Reopened installed poses",layout,err,flush=True)


if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:]
    {"mains":mains,"join":join,"blend":blend}[args[0]](*(Path(p).resolve() for p in args[1:]))
