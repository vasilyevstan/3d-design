"""C2 stage C; local only. Slice actual signed print masters from the A toggle.

python c2_issue.py pre BUILD NEW_PRE_A6_JOB
python c2_issue.py BUILD NEW_C_DIR
python c2_issue.py repeat EXISTING_C_DIR NEW_REPEAT_JOB
Do not pass diagnostic display meshes, R96, the retired stand or T1 to Bambu.
"""
import hashlib
import re
import shutil
import struct
import subprocess
import sys
import time
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
import numpy as np
from c2_geometry import ISSUE, S, read, ref, write
from airborne import calibrate, holdouts, project
from airframe_plates import slice_plates
from r1012a_production import assembly
from r1012_issued import cost, names, stl


def hull_recast(root,frozen):
    sys.path.insert(0,str(ISSUE.parents[1]/"A380-R1012-12735012/run6/ft-audit"))
    from surface import Mesh
    with np.load(frozen["uncut"][0]) as g:h=Mesh(g["v"][g["f"]],"uncut")
    file=Path(frozen["windows_doors"][0]).parent/"uncut-fin.npz"
    with np.load(file) as g:fin=Mesh(g["v"][g["f"]],"fin")
    windows=read(frozen["windows_doors"][0]);glyph=read(frozen["glyphs"][0])
    groups=[]
    for sign,deck,loop in windows["windows"]:groups.append((sign,deck,loop,h))
    for row in windows["doors"]:
        for key in ["outer","inner"]:groups.append((row["side"],row["id"]+"-"+key,row[key],h))
    for r in glyph.values():
        for j,g in enumerate(r["loops"]):
            for k,loop in enumerate(g):groups.append((r["side"],r["word"]+f"/{j}/{k}",loop,h if r["word"]=="MERIDIAN" else fin))
    rows=[];probes=[]
    for sign,label,xz,m in groups:
        arr=np.array(xz)
        p=np.c_[arr[:,0],np.full(len(arr),sign*30.),arr[:,1]];q=p.copy();q[:,1]*=-1
        frac,ii=m.rays(p,q)
        if np.any(ii<0):raise ValueError(("missing recast",label,sign))
        P=p+frac[:,None]*(q-p);norm=m.n[ii];ds,_,_=m.points(P)
        rows.append([sign,label,len(P),ds.max()]);probes.append(np.c_[P,norm])
    # Native triangle checks on the actual printed halves through the source
    # area. A topology/shading certificate alone cannot replace this.
    c=np.load(ISSUE/"source-correspondence.npz");f=np.load(frozen["uncut"][0])
    ids=np.load(frozen["protected_faces"][0])["held"].any(axis=1)
    held=f["f"][:int(c["front_faces"])][ids];V=f["v"][held]
    P=np.concatenate([V[:,0],V[:,1],V[:,2],V.mean(1)])
    D=read(ISSUE/"airframe/layout.json")["groups"];dist={}
    for side,sg in [("L",-1),("R",1)]:
        n="Fuselage-"+side;g=D[n];t=stl(Path(frozen["bed"][n+"-1.stl"][0]))-g["offset"]
        world=t@np.array([[1,0,0],[0,0,-sg],[0,sg,0]])
        m=Mesh(world,n);pp=P[P[:,1]*sg>1e-5];ds,_,_=m.points(pp)
        kept=ds<.00004
        if not kept.any():raise ValueError("all protected faces considered absent")
        # Genuine removal of faces supporting one retained sample must fail.
        pt=pp[kept][0];q=m.part(~((m.lo<=pt+.02)&(m.hi>=pt-.02)).all(1))
        miss=q.points([pt])[0][0]
        if miss<.02:raise ValueError("inert protected-face control")
        dist[n]=dict(all_samples=len(pp),retained=len(ds[kept]),buried_or_cut=int((~kept).sum()),
                     max_retained_mm=ds[kept].max(),deleted_witness_mm=miss)
    with (root/"recast-loops.npz").open("xb") as f:np.savez_compressed(f,xyz_normal=np.vstack(probes),offsets=np.cumsum([0]+[len(v) for v in probes]))
    return dict(boundary_loops=rows,protected_native=dist,source_guard=ref(ISSUE/"faceguard.json"),
                native_cut=ref(*frozen["registered_cut_separate_from_legitimate_masks"]),
                protected_ROIs=frozen["masks"],no_claim="Invariance of the surfaces and cuts, not a pass of the known R96 installation.")


def plate_costs(path):
    rows=[];src={}
    with zipfile.ZipFile(path) as z:
        if z.testzip():raise ValueError("broken archive")
        cfg=ET.fromstring(z.read("Metadata/model_settings.config"));si=ET.fromstring(z.read("Metadata/slice_info.config"))
        for ob in cfg.findall("object"):
            for p in ob.findall("part"):src[names(p,"source_file")]=[names(ob,"name"),names(p,"extruder")]
        for j,pl in enumerate(si.findall("plate"),1):
            raw=z.read(f"Metadata/plate_{j}.gcode");c=cost(raw)
            c["spool_grams"]=list(map(float,re.search(rb"total filament weight \[g\]\s*:\s*([\d.,]+)",raw)[1].split(b",")))
            c["grams"]=round(sum(c["spool_grams"]),2)
            matches=list(re.finditer(rb"(?m)^T65535\s*$",raw));sent=[]
            for m in matches:
                context=raw[max(0,m.start()-120):m.end()+60];tail=raw[m.end():]
                if b"M620 S65535" not in context or b"M621 S65535" not in context or b"start printing object" in tail:
                    raise ValueError(("unclassified T65535",j,m.start()))
                sent.append([raw.count(b"\n",0,m.start())+1,"after object printing; pull back filament to AMS; M620/M621 S65535"])
            c["T65535"]=sent;c["objects"]={a.get("identify_id"):a.get("name") for a in pl.findall("object")}
            # P2S sends a firmware flush length, NOT a conventional G1.
            # A0/A1 describe the same transition. Cross-check against the
            # virtual slit-out E sequence and count the charge only once.
            batches=re.findall(rb"(?ms)^; FilamentChangeGCodeStart\s*\n(.*?)^; VFLUSH_END",raw)
            E=0.;by={};sequence=[]
            for b in batches:
                cmds=[float(x) for x in re.findall(rb"(?m)^M620\.10 A[01]\b[^\r\n]*?\bL([\d.]+)",b)]
                v=b.split(b"; VFLUSH_START")[-1]
                virt=sum(map(float,re.findall(rb"(?m)^;VG1 E([\d.]+)",v)))
                tool=re.findall(rb"(?m)^T([0-3])\s*$",b)
                if len(cmds)!=2 or not tool or max(abs(c0-virt) for c0 in cmds)>.002:
                    raise ValueError(("unclassified firmware flush",j,cmds,virt,tool))
                E+=cmds[-1];k=1+int(tool[-1]);by[k]=by.get(k,0)+cmds[-1];sequence.append(k)
            commands=[1+int(t) for t in re.findall(rb"(?m)^T([0-3])\s*$",raw)]
            if sequence!=commands or sum(x!=y for x,y in zip(sequence,sequence[1:]))!=c["transitions"]:
                raise ValueError(("incomplete purge",j,len(batches),c["transitions"]))
            factor=np.pi*(1.75/2)**2*1.26/1000
            c.update(flush_intervals=len(batches),first_explicit_select=sequence[:1],firmware_flush_E_mm=E,flush_grams=E*factor,
                     flush_g_by_destination_slot={k:v*factor for k,v in by.items()},
                     spool_map={q.get("id"):float(q.get("used_g")) for q in pl.findall("filament")})
            rows.append(c)
    return rows,src


def archive(path):
    rows,src=plate_costs(path)
    if len(src)!=27 or len(rows)!=3:raise ValueError("not a complete exterior archive")
    return rows,src


def main(D,C):
    tr=D/"trials1";f=read(tr/"frozen.json");A=read(D/"A-reopened.json")
    fn=D/"MERIDIAN-380-C2-exterior-finish.blend"
    if not(fn.exists() and A["unchanged_geometry_count"]==27 and A["smooth_max_deg"]<.0001
           and not A["hard_edges_with_identical_vectors"]):raise ValueError("A not validated")
    C.mkdir(parents=True,exist_ok=False)
    for k in ["production","layout","installation","protected_faces","guard","uncut"]:ref(*f[k])
    # Fit only the ORIGINAL reference pack once, then use its numeric matrix
    # for every point. No fitted pose uses a candidate part, held or rebuilt.
    cal=calibrate();photo=read(S.parent/"data/gear_reference.json")["photo_c"];M=np.array(cal["projection"])
    xyz=np.array([r[1] for r in photo["fit"]]);uv=np.array([r[2] for r in photo["fit"]]);ev=project(M,xyz)-uv
    rms=np.sqrt(np.mean(np.sum(ev**2,axis=1)))
    if max(abs(v) for v in cal["plan"]["holdout_mm"].values())>.131:raise ValueError("fixed drawing registration")
    literal_photo=bool(rms<=1.869278)
    if not literal_photo:
        print("G-W7 literal bound HELD: RMS",repr(float(rms)),"vs 1.869278; same registered parent; no rounding pass",flush=True)
    r=hull_recast(C,f)
    r.update(A=ref(fn),native_slots=ref(D/"A-reopened.json"),frozen=ref(tr/"frozen.json"),
        drawing=cal["plan"],photo_projection=M,landmarks=list(zip([q[0] for q in photo["fit"]],ev.tolist())),
        rms_px=rms,literal_G_W7_pass=literal_photo,holdouts=holdouts(M,photo),shift8px_fails=cal["shifted_camera_control_mm"],
        owner_camera=f["owner_camera"],no_gear_plate=True)
    write(C/"registration.json",r)
    print("C REGISTRATION: 27 unchanged print masters, RMS",rms,"holdouts",r["holdouts"],flush=True)
    print("NEGATIVE CONTROL OK fixed +8px",r["shift8px_fails"],"removed actual protected facets",r["protected_native"],flush=True)
    air=copy_print_masters(f,C)
    assembly(C)
    # An unchanged physical print source must NOT be artificially perturbed
    # to force different G-code. Fresh issue proves job/mesh identity; the
    # separate pre-normal toggle job below establishes what actually changed.
    t=time.monotonic();slice_plates(air);elapsed=time.monotonic()-t
    finish(D,C,air/"Exterior-trial.3mf",air/"slice.log",elapsed)


def copy_print_masters(f,C):
    air=C/"airframe";air.mkdir()
    for name,p in f["bed"].items():
        src=ref(*p);dst=air/name;shutil.copyfile(src[0],dst);ref(dst,src[1])
    for k in ("layout.json","objects.json"):shutil.copyfile(ISSUE/"airframe"/k,air/k)
    pl=read(ISSUE/"airframe/plates.json")
    for p in pl["plates"]:
        for obj in p["objects"]:obj["path"]=str(air/Path(obj["path"]).name)
    write(air/"plates.json",pl)
    return air


def pre(D,out):
    f=read(D/"trials1/frozen.json");b=D/"before-A6.json";owners=read(b)
    if {n.replace(" | AMS ","-")+".stl" for n in owners}!=set(f["bed"]):raise ValueError("unregistered pre-toggle masters")
    out.mkdir(exist_ok=False);air=copy_print_masters(f,out)
    t=time.monotonic();slice_plates(air)
    write(out/"provenance.json",dict(input=ref(b),frozen=ref(D/"trials1/frozen.json"),bed={k:ref(air/k,v[1]) for k,v in f["bed"].items()},
          elapsed=time.monotonic()-t,archive=ref(air/"Exterior-trial.3mf")))


def finish(D,C,af,log,elapsed):
    f=read(D/"trials1/frozen.json");fn=D/"MERIDIAN-380-C2-exterior-finish.blend";air=C/"airframe"
    rows,owners=archive(af)
    if set(owners)!=set(f["bed"]):raise ValueError("lost actual packed owner")
    base=read(ISSUE/"production.json")["plate_costs"]["issue"]
    caps=[(24050,281),(6377,0),(14661,141)] # 6:40:50, 1:46:17, 4:04:21
    ok=[q["seconds"]<=s and q["grams"]<=b["grams"]+1 and q["transitions"]<=n
        for q,b,(s,n) in zip(rows,base,caps)]
    if len(re.findall(rb"T65535",log.read_bytes()))!=sum(len(q["T65535"]) for q in rows):
        raise ValueError("G-code sentinel and log occurrences disagree")
    volume_counts=sum(struct.unpack_from("<I",(air/n).read_bytes(),80)[0] for n in owners)
    write(C/"slices.json",dict(archive=ref(af),layout=ref(air/"layout.json"),A=ref(fn),source_owners=owners,
        before_A6_native={k:p[1] for k,p in f["bed"].items()},after_A6_native={k:ref(air/k)[1] for k in f["bed"]},
        rows=rows,cap_pass=ok,cli_elapsed_seconds=elapsed,source_triangles=volume_counts,
        totals=[sum(q["seconds"] for q in rows),sum(q["grams"] for q in rows),sum(q["transitions"] for q in rows)],
        stand="Not sliced — held stand is not the retired comparator.",gear="Not sliced",full_kit_total=None))
    print("FRESH P2S slices",[(q["time"],q["grams"],q["transitions"]) for q in rows],"cap guards",ok,flush=True)
    if not all(ok):print("STOP C issue; per-plate guard exceeded",flush=True);return


def bounded_cli(src,out):
    from coupon_slice import BS
    out.mkdir(exist_ok=False);af=out/"Exterior-trial.3mf";t=time.monotonic()
    cmd=[str(BS),"--slice","0","--export-3mf",str(af),str(src)]
    run=subprocess.run(cmd,cwd=out,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=240)
    elapsed=time.monotonic()-t;(out/"slice.log").write_bytes(run.stdout);run.check_returncode()
    write(out/"job.json",dict(input=ref(src),CLI=cmd,elapsed_seconds=elapsed,output=ref(af)))
    return af,elapsed


def retry(D,C,out):
    r=read(C/"registration.json");ref(*r["A"])
    if (C/"slices.json").exists():raise ValueError("completed issue, no retry")
    af,elapsed=bounded_cli(C/"airframe/trial.3mf",out)
    finish(D,C,af,out/"slice.log",elapsed)


def repeat(C,out):
    r=read(C/"slices.json");ref(*r["archive"]);ref(*r["A"])
    bounded_cli(C/"airframe/trial.3mf",out)


if __name__=="__main__":
    args=sys.argv[1:];jobs={"retry":retry,"repeat":repeat,"pre":pre}
    job=jobs[args.pop(0)] if args[0] in jobs else main
    job(*(Path(p).resolve() for p in args))
