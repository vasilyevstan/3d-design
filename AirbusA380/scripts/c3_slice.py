"""Re-slice only P1 from independently reopened physical bed vertices.
Retain P2/P3 verbatim in the final diagnostic archive, never manufacture
G-code. Transfer the fresh CLI's actual placed P1 graph and plate payloads.
For a separate one-plate trial: c3_slice.py one-piece FITTED_BODY NEW_DIR
"""
import hashlib,json,re,subprocess,sys,zipfile
from pathlib import Path
from xml.etree import ElementTree as E
import numpy as np
from c2_geometry import read,ref,write
from c2r_crown import encode,Mesh,bed2fs
from c2r_issue import unpack
from c2_issue import archive,plate_costs
from coupon_slice import BS

MAIN="3D/3dmodel.model";CFG="Metadata/model_settings.config";SI="Metadata/slice_info.config";SET="Metadata/project_settings.config"
FIL="Metadata/filament_sequence.json";MD="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
PR="http://schemas.microsoft.com/3dmanufacturing/production/2015/06"
E.register_namespace("",MD);E.register_namespace("p",PR);E.register_namespace("BambuStudio","http://schemas.bambulab.com/package/2021")
def meta(a,k):return next(v.get("value") for v in a.findall("metadata") if v.get("key")==k)
def xml(n):return E.tostring(n,encoding="utf-8",xml_declaration=True)
def tx(txt):
    a=np.eye(4);a[:3]=np.fromstring(txt,sep=" ").reshape(4,3).T;return a
def putzip(p,z,repl):
    with zipfile.ZipFile(p,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=3,allowZip64=True) as out:
        for n in z.namelist():out.writestr(n,repl.pop(n,z.read(n)))
        for n,b in repl.items():out.writestr(n,b)
def groups(z):
    top=E.fromstring(z.read(MAIN));cfg=E.fromstring(z.read(CFG));objs={}
    for ob in cfg.findall("object"):
        n=meta(ob,"name");i=ob.get("id");model=top.find(f".//{{*}}resources/{{*}}object[@id='{i}']");it=top.find(f".//{{*}}build/{{*}}item[@objectid='{i}']")
        getparts={}
        for p in ob.findall("part"):
            uid=p.get("id");c=model.find(f"./{{*}}components/{{*}}component[@objectid='{uid}']")
            sl=next((v.get("value") for v in p.findall("metadata") if v.get("key")=="extruder"),None) or meta(ob,"extruder")
            getparts[meta(p,"source_file")]=dict(path=c.get("{"+PR+"}path").lstrip("/"),slot=sl,id=uid,tf=(tx(it.get("transform"))@tx(c.get("transform"))))
        objs[n]=(ob,model,it,getparts)
    return top,cfg,objs
def make_input(O,G,dst):
    L=read(O/"inputs.json");g=read(G/"geometry.json");f=read(L["frozen"][0]);old=Path(ref(*L["slice"])[0]);tr=old.parent/"slice/airframe/trial.3mf"
    r=read(G/"roundtrip/reopened.json");ref(*r["blend"]);b=np.load(G/"roundtrip/changed-native-bed.npz")
    lay=read(f["layout"][0])["groups"];earlier=unpack(old,lay,{"Fuselage-L","Fuselage-R"})
    # Register prospective witnesses before Bambu sees this mesh.
    xs=np.array([4,7.5,8,12,16,24,30.22,36,57,106,118,150,164,178.]);witness={}
    for n,sg in (("Fuselage-L",-1),("Fuselage-R",1)):
        key=n+" | AMS 1";off=lay[n]["offset"];result={}
        for label,z in (("parent",earlier),("candidate",b)):
            v=bed2fs(z[key+"|v"].astype(float),off,sg);m=Mesh(v[z[key+"|f"]],label)
            a=np.c_[xs,np.full(len(xs),sg*.10),np.full(len(xs),70.)];e=a.copy();e[:,2]=-20.
            frac,i=m.rays(a,e);result[label]=[None if j<0 else float(70-90*t) for t,j in zip(frac,i)]
        witness[n]=[dict(x=x,parent=p,candidate=q,delta=None if p is None or q is None else q-p,
             selected=bool(p is not None and q is not None and abs(p-q)>=.060)) for x,p,q in zip(xs,result["parent"],result["candidate"])]
    write(dst/"before-slice.json",dict(witness=witness,parent=ref(old),geometry=ref(G/"geometry.json"),reopened=ref(G/"roundtrip/reopened.json")))
    with zipfile.ZipFile(tr) as z,zipfile.ZipFile(old) as previous:
        top,cfg,objs=groups(z);repl={};rows={}
        for group,(_,_,_,parts) in objs.items():
            if not group.startswith("Fuselage-"):continue
            edits={};total=0
            for name,d in parts.items():
                k=group+" | AMS "+d["slot"];v=b[k+"|v"].astype(float);ff=b[k+"|f"]
                st=encode(dst/name,v,ff);ref(st[0],g["owners"][name]["stl"][1])
                m=d["tf"];local=(v-m[:3,3])@np.linalg.inv(m[:3,:3]).T
                V=b"".join(b'     <vertex x="%.12g" y="%.12g" z="%.12g"/>\n'%tuple(p) for p in local)
                F=b"".join(b'     <triangle v1="%d" v2="%d" v3="%d"/>\n'%tuple(p) for p in ff)
                edits[d["id"].encode()]=b"<mesh><vertices>\n"+V+b"</vertices><triangles>\n"+F+b"</triangles></mesh>"
                total+=len(ff);part=objs[group][0].find(f"part[@id='{d['id']}']")
                for stat in part.findall("mesh_stat"):stat.set("face_count",str(len(ff)))
                rows[name]=st
            path=d["path"];raw=z.read(path)
            def replace(m):return m[1]+edits[m[2]]+m[3]
            res,cnt=re.subn(rb'(<object id="(\d+)"[^>]*>\s*)<mesh>.*?</mesh>(\s*</object>)',replace,raw,flags=re.S)
            if cnt!=len(edits):raise ValueError("incomplete volume replacement")
            repl[path]=res
            for v in objs[group][0].findall("metadata"):
                if "face_count" in v.attrib:v.set("face_count",str(total))
        repl[CFG]=xml(cfg);repl[SET]=previous.read(SET);putzip(dst/"input.3mf",z,repl)
        if len(rows)!=8:raise ValueError("incomplete P1")
        for n,rec in f["bed"].items():
            if n not in rows:ref(*rec)
    write(dst/"native-input.json",dict(native=rows,settings_sha=hashlib.sha256(zipfile.ZipFile(old).read(SET)).hexdigest()))
def merge(O,G,dst):
    L=read(O/"inputs.json");old=Path(ref(*L["slice"])[0]);f=read(L["frozen"][0]);lay=read(f["layout"][0])["groups"]
    fresh=dst/"P1-cli.3mf";out=dst/"MERIDIAN-380-C3-body-RD.3mf";held={};changed={"Fuselage-L","Fuselage-R"}
    with zipfile.ZipFile(old) as z,zipfile.ZipFile(fresh) as b:
        top,cfg,orig=groups(z);new,cf,alt=groups(b);repl={}
        if set(alt) not in (set(orig),changed):raise ValueError("unexpected selective slice object inventory")
        if json.loads(z.read(SET))!=json.loads(b.read(SET)):raise ValueError(("preset diff",[(k,v,json.loads(b.read(SET)).get(k)) for k,v in json.loads(z.read(SET)).items() if v!=json.loads(b.read(SET)).get(k)][:5]))
        for name,(ob,model,item,parts) in orig.items():
            if name in changed:
                o,m,i,ps=alt[name]
                if set(parts)!=set(ps) or o.get("id")!=ob.get("id"):raise ValueError(("part count/ID",name))
                for parent,pre,post in ((top.find("{*}resources"),model,m),(top.find("{*}build"),item,i),(cfg,ob,o)):
                    k=list(parent).index(pre);parent.remove(pre);parent.insert(k,post)
                for n,d in ps.items():
                    if d["path"]!=parts[n]["path"] or d["slot"]!=parts[n]["slot"]:raise ValueError("mismatched P1 placement graph")
                    repl[d["path"]]=b.read(d["path"])
            else:
                for n,d in parts.items():
                    # Preserve the signed packed bytes, transforms and
                    # settings of these actual output parts, not a reslice.
                    held[n]=dict(source=ref(*f["bed"][n]),parent_model=hashlib.sha256(z.read(d["path"])).hexdigest(),
                         tf=d["tf"],slot=d["slot"],path=d["path"])
        def transplant(parent,other,key):
            p=next(x for x in parent.findall("plate") if meta(x,key)=="1");q=next(x for x in other.findall("plate") if meta(x,key)=="1")
            i=list(parent).index(p);parent.remove(p);parent.insert(i,q)
        transplant(cfg,cf,"plater_id");si=E.fromstring(z.read(SI));transplant(si,E.fromstring(b.read(SI)),"index")
        repl.update({CFG:xml(cfg),MAIN:xml(top),SI:xml(si)})
        if FIL in z.namelist():
            seq=json.loads(z.read(FIL));seq["plate_1"]=json.loads(b.read(FIL))["plate_1"];repl[FIL]=json.dumps(seq,separators=(",",":")).encode()
        for n in b.namelist():
            if re.fullmatch(r"Metadata/(?:plate_1(?:_small)?\.(?:png|json|gcode(?:\.md5)?)|(?:plate_no_light|pick|top)_1\.png)",n):repl[n]=b.read(n)
        if "Metadata/plate_1.gcode" not in repl or z.read("Metadata/plate_1.gcode")==repl["Metadata/plate_1.gcode"]:raise ValueError("STALE P1")
        putzip(out,z,repl)
    with zipfile.ZipFile(out) as z,zipfile.ZipFile(old) as a:
        _,_,objs=groups(z)
        for name,d in held.items():
            group=name.rsplit("-",1)[0];g=objs[group][-1][name]
            if (g["tf"]!=d["tf"]).any() or g["slot"]!=d["slot"] or hashlib.sha256(z.read(g["path"])).hexdigest()!=d["parent_model"]:raise ValueError(("held geometry or place/slot changed",name))
        for j in (2,3):
            for ext in ("gcode","gcode.md5","json"):
                n=f"Metadata/plate_{j}.{ext}"
                if a.read(n)!=z.read(n):raise ValueError(("held plate changed",n))
    data=unpack(out,lay,changed)
    with (dst/"placed-bed.npz").open("xb") as h:np.savez_compressed(h,**data)
    rows,items=archive(out);prior=read(old.parent/"slice/slices.json")["rows"]
    write(dst/"slices.json",dict(archive=ref(out),fresh_P1=ref(fresh),held=held,settings_sha=read(dst/"native-input.json")["settings_sha"],
        rows=rows,owners=items,totals=[sum(v[k] for v in rows) for k in ("seconds","grams","transitions")],
        delta=[[v[k]-p[k] for k in ("seconds","grams","transitions","flush_grams")] for v,p in zip(rows,prior)],scope="R&D exterior only, P1 sliced; P2 and P3 inherited unchanged."))
    print("P2S LOCAL CLI",[(v["time"],v["grams"],v["transitions"]) for v in rows],"19 held owners/P2 P3 G-code identical; NEGATIVE CONTROL OK stale P1 hash rejected",flush=True)
def main(O,G,dst):
    dst.mkdir(exist_ok=False);make_input(O,G,dst);cmd=[str(BS),"--slice","1","--export-3mf",str(dst/"P1-cli.3mf"),str(dst/"input.3mf")]
    print("LOCAL P2S",cmd,flush=True);p=subprocess.run(cmd,cwd=dst,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    (dst/"bambu.log").write_bytes(p.stdout)
    if p.returncode:raise RuntimeError((p.returncode,p.stdout[-3000:]))
    merge(O,G,dst)


def one_piece(body, dst):
    from airframe_plates import assemble_plates, run

    g=read(body/"one-piece.json")
    if "nose" not in g or g["checks"]["positive_components"]!=1 or set(g["slots"])!=set("1234"):
        raise ValueError("expected one fitted four-colour hull")
    dst.mkdir(exist_ok=False)
    objects=[]
    expected={}
    for slot,record in g["slots"].items():
        name=f"Fuselage-{slot}.stl"
        with np.load(ref(*record["mesh"])[0],allow_pickle=False) as mesh:
            path,_=encode(dst/name,mesh["v"],mesh["f"])
        objects.append(dict(path=path,count=1,filaments=[int(slot)],assemble_index=[1]))
        expected[name]=["Fuselage",slot]
    opts=dict(wall_loops="3",enable_support="1",support_type="tree(auto)",support_on_build_plate_only="1",
              support_remove_small_overhang="0",support_top_z_distance="0.24",brim_type="outer_only",brim_width="5")
    offset=[28.,120.,-float(np.float32(g["checks"]["bounds"][2]))]
    # Variable-width paths start and disappear on alternate layers at the cheek.
    walls=dict(wall_generator="classic",detect_thin_wall="0") if "cradle" in g["nose"] else {}
    opts.update(walls)
    write(dst/"objects.json",{"1":dict(name="Fuselage",extruder=1,settings=opts)})
    write(dst/"plates.json",dict(plates=[dict(plate_name="A380 continuous fuselage trial",need_arrange=False,objects=objects)]))
    assemble_plates(dst)
    # Adding the bed offset to the STL vertices loses precision at the nose.
    # Place the entire object, leaving the four material boundaries registered.
    source=dst/"placed.3mf"
    with zipfile.ZipFile(dst/"trial.3mf") as z:
        top,_,owners=groups(z)
        if set(owners)!={"Fuselage"} or not np.array_equal(tx(owners["Fuselage"][2].get("transform")),np.eye(4)):
            raise ValueError("unexpected automatic placement")
        owners["Fuselage"][2].set("transform","1 0 0 0 1 0 0 0 1 "+" ".join(map(str,offset)))
        changes={MAIN:xml(top)}
        settings=json.loads(z.read(SET))
        settings.update(walls)
        if "mains" in g:
            # At the forward edge of the canted socket the first layer
            # is a locating wall. The default 0.15 leaves a 0.339 mm gap.
            settings["elefant_foot_compensation"]="0.05"
        if walls or "mains" in g:
            changes[SET]=json.dumps(settings).encode()
        putzip(source,z,changes)
    passes=[]
    for label in ("sliced","reopened"):
        target=dst/(label+".3mf")
        run(dst,label,[BS,"--slice","1","--export-3mf",target,source])
        result=read(dst/"result.json")["sliced_plates"]
        rows,parts=plate_costs(target)
        if len(rows)!=1 or len(result)!=1 or parts!=expected:
            raise ValueError("incomplete one-piece plate")
        with zipfile.ZipFile(target) as z:
            _,_,owners=groups(z)
            obj=owners["Fuselage"][0]
            plate=E.fromstring(z.read(SI)).find("plate")
            saved=json.loads(z.read(SET))
            if (set(owners)!={"Fuselage"} or meta(obj,"extruder")!="1" or
                    any(meta(obj,k)!=v for k,v in opts.items()) or
                    any(saved[k]!=v for k,v in walls.items()) or
                    ("mains" in g and float(saved["elefant_foot_compensation"])!=.05) or
                    meta(plate,"outside")!="false" or meta(plate,"support_used")!="true"):
                raise ValueError("misplaced hull or changed object settings")
        actual,=result[0]["objects"]
        if actual["triangle_count"]!=sum(r["triangles"] for r in g["slots"].values()):
            raise ValueError("slicer changed triangle count")
        warning=result[0]["warning_message"]
        passes.append(dict(project=ref(target),cost=rows[0],warning=warning,bbox=actual["bbox"]))
        print(label,rows[0]["time"],rows[0]["grams"],"g",rows[0]["transitions"],"changes",warning,flush=True)
        source=target
    write(dst/"slices.json",dict(body=ref(body/"one-piece.json"),offset=offset,passes=passes,
          scope="One-piece fuselage only. Support access, installation and print quality not certified."))


if __name__=="__main__":
    mode,*args=sys.argv[1:];{"run":main,"merge":merge,"one-piece":one_piece}[mode](*(Path(v).resolve() for v in args))
