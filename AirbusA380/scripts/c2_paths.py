"""C2: read-only G-code audit of the actual three-plate archive.

python c2_paths.py BUILD FRESH_PATH_DIR
Test the topmost deposited colour, not a triangle, purge line, bed preview,
or the mere existence of the object's tool. Width is inferred from net E.
Report a failed gate rather than a green full-aircraft print claim.
"""
import math
import re
import sys
import zipfile
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
import shapely as sh
from scipy.spatial import cKDTree
from shapely.ops import polylabel
from c2_geometry import ISSUE, read, ref, solid, write
from coupon_paths import arc_points
from r10_type import geometry


FEATS=("Outer wall","Inner wall","Overhang wall","Bottom surface","Top surface","Internal solid infill",
       "Sparse infill","Gap infill","Bridge","Floating vertical shell","Internal bridge","Solid infill")
FIELDS=re.compile(r"([XYZEFIJRSD])([-+]?(?:\d+(?:\.\d*)?|\.\d+))")


def parse(raw,owners,layout,plate,tip_bed_min=96.7):
    a=raw.decode().splitlines();digest=__import__("hashlib").sha256(raw).hexdigest()
    initial=re.search(rb"(?m)^; filament:\s*([\d,]+)",raw)[1];tool=int(initial.split(b",")[0])
    xyz=np.zeros(3);origin=np.zeros(3);E=debt=0.;absxyz=abse=True;relcentre=True;flow=1.;h=.2;z=0.;n=0;owner=None;feat="";out=defaultdict(list);counts=Counter()
    for line,txt in enumerate(a,1):
        if txt.startswith(";"):
            if txt.startswith("; start printing object, unique label id:"):owner=owners[txt.rsplit(":",1)[1].strip()]
            elif txt.startswith("; stop printing object"):owner=None
            elif txt.startswith("; Z_HEIGHT:"):
                z=float(txt.split(":")[1]);n+=1
                if n==1:debt=0
            elif txt.startswith("; LAYER_HEIGHT:"):h=float(txt.split(":")[1])
            elif txt.startswith("; FEATURE:"):feat=txt.partition(":")[2].strip()
            continue
        cmd=txt.partition(";")[0].strip();tokens=cmd.split(None,1)
        if not tokens:continue
        g=tokens[0];arg=tokens[1] if len(tokens)>1 else ""
        if g.startswith("T") and g[1:].isdigit():tool=1+int(g[1:]);continue
        if g in ("G90","G91"):absxyz=abse=g=="G90";continue
        if g in ("M82","M83"):abse=g=="M82";continue
        if g in ("G90.1","G91.1"):relcentre=g=="G91.1";continue
        if g not in ("G0","G1","G2","G3","G92","M221"):continue
        args={k:float(v) for k,v in FIELDS.findall(arg)}
        if g=="M221":
            if "S" in args:flow=args["S"]/100
            continue
        if g=="G92":
            for i,k in enumerate("XYZ"):
                if k in args:origin[i]=xyz[i]-args[k]
            if "E" in args:E=args["E"]
            continue
        p=xyz.copy()
        for i,k in enumerate("XYZ"):
            if k in args:xyz[i]=origin[i]+args[k] if absxyz else xyz[i]+args[k]
        if "E" not in args:continue
        e=args["E"]-E if abse else args["E"];E+=e;paid=min(max(e,0),debt);debt=max(0.,debt-e)
        if not owner or n==0 or e-paid<.0000001 or feat not in FEATS or abs(xyz[2]-z)>.002 or abs(p[2]-z)>.002:continue
        counts[owner,tool]+=1
        if plate==3 or plate==2 and (not owner.startswith("Wing-") or z<tip_bed_min):continue
        if g in ("G2","G3"):path,length,err=arc_points(p[:2],xyz[:2],args,g=="G2",not relcentre,origin,1.,paid/e)
        else:
            length=np.linalg.norm(xyz[:2]-p[:2]);path=[p[:2]+(xyz[:2]-p[:2])*paid/e,xyz[:2]];err=0.
        if length<1e-6:continue
        area=e*math.pi*.875**2*flow/length
        w=area/h+h*(1-math.pi/4) if area>=math.pi*h*h/4 else (4*area/math.pi)**.5
        if w<=0:raise ValueError("unassigned flow")
        sg=1 if owner.endswith("R") else -1
        xy=(np.asarray(path)-layout[owner]["offset"][:2])*[1,-sg]
        for P,Q in zip(xy,xy[1:]):
            out[owner].append((P[0],P[1],Q[0],Q[1],w/2,err,z,h,tool,line,FEATS.index(feat),n))
    return {k:np.array(v) for k,v in out.items()},sorted([o,t,c] for (o,t),c in counts.items()),digest


def cap_borders(m,sg,reg):
    parts=sorted([p for p in m.decompose() if p.volume()>1e-6 and p.bounding_box()[0]<13 and
                  (p.bounding_box()[1]+p.bounding_box()[4])*sg>0],key=lambda p:p.bounding_box()[0])
    assert len(parts)==3;out=[]
    v=np.array([-1.,reg["pane1_plane"][0]*sg,reg["pane1_plane"][1]]);v/=np.linalg.norm(v)
    for j,p in enumerate(parts):
        g=p.to_mesh64();V=g.vert_properties[:,:3];F=g.tri_verts;tri=V[F]
        nn=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);nn/=np.maximum(np.linalg.norm(nn,axis=1)[:,None],1e-25)
        F=F[(nn@v>.999) if j==0 else nn[:,1]*sg>.015]
        edges=Counter(tuple(sorted((int(a),int(b)))) for t in F for a,b in zip(t,np.roll(t,-1)))
        pts=[]
        for (i,k),n in edges.items():
            if n==1:pts.extend(np.linspace(V[i],V[k],1+max(1,math.ceil(np.linalg.norm(V[i]-V[k])/.012))))
        out.append(np.asarray(pts))
    return out


def targets(f,tag):
    sg=1 if tag=="R" else -1;reg=read(f["windows_doors"][0]);z=read(f["glyphs"][0])
    rows=[];guide={}
    def add(p,kind,n,slot,**kw):
        ix=len(rows);rows.append(dict(xz=np.asarray(p).tolist(),kind=kind,label=n,slot=slot,**kw));return ix
    for sign,deck,loop in reg["windows"]:
        if sign!=sg:continue
        poly=sh.Polygon(loop);p=np.array(poly.centroid.coords[0]);add(p,"window",f"{deck}{len(rows)+1}",2,deck=deck)
    for rec in z.values():
        if rec["side"]!=sg:continue
        word=rec["word"];slot,bg=(2,1) if word=="MERIDIAN" else (1,4)
        for ith,loops in enumerate(rec["loops"]):
            g=geometry(loops);p=polylabel(g,tolerance=.012)
            add(p.coords[0],"stroke",word+f"/{ith}",slot)
            for j,ring in enumerate(g.interiors):
                p=polylabel(sh.Polygon(ring),tolerance=.005)
                add(p.coords[0],"counter",word+f"/{ith}/{j}",bg,wrong=slot)
    m=solid(Path(next(p[0] for k,p in f["world"].items() if "Cockpit_and_cabin_glazing" in k)))
    bb=cap_borders(m,sg,reg)
    for j,(A,B) in enumerate(zip(bb,bb[1:])):
        d,ii=cKDTree(B).query(A);i=d.argmin();a,b=A[i],B[ii[i]];vec=(b-a)/d[i]
        # A side projection may hide a front pane; never give a positive
        # interval credit without a measured graphite boundary on BOTH sides.
        ids=[add((a+t*vec)[[0,2]],"side-rail",f"{j+1}/{k}",0,t_mm=t)
             for k,t in enumerate(np.arange(-.50,d[i]+.501,.01))]
        guide[str(j+1)]=dict(ids=ids,nominal_gap_mm=d[i],a=a,b=b)
    for h in (19.15,19.40,19.65,19.90):
        for x in np.arange(2.5,10.501,.035):add([x,h],"front-row",str(h),0)
    return rows,guide


def crossings(seg,rows):
    Q=np.array([r["xz"] for r in rows]);tree=sh.STRtree(sh.points(Q));parts=[]
    for st in range(0,len(seg),15000):
        data=seg[st:st+15000];a,b=data[:,:2],data[:,2:4];r=data[:,4];eps=data[:,5]
        lo=np.minimum(a,b)-(r+eps)[:,None];hi=np.maximum(a,b)+(r+eps)[:,None]
        i,j=tree.query(sh.box(lo[:,0],lo[:,1],hi[:,0],hi[:,1]));ab=b[i]-a[i];delta=Q[j]-a[i]
        t=np.clip(np.einsum("ij,ij->i",ab,delta)/np.maximum(np.einsum("ij,ij->i",ab,ab),1e-30),0.,1.)
        dist=np.linalg.norm(delta-t[:,None]*ab,axis=1)
        keep=dist<=r[i]+eps[i]
        # q, layer, slot, source line, actual strand radius, Z top / bottom,
        # certain intersection (including the arc approximation uncertainty).
        parts.append(np.c_[j[keep],data[i,11][keep],data[i,8][keep],data[i,9][keep],
            r[i][keep],data[i,6][keep],(data[i,6]-data[i,7])[keep],(dist<=r[i]-eps[i])[keep]])
    return np.concatenate(parts)


def occupied(H):
    if not len(H):return {},{}
    H=H[np.argsort(H[:,0],kind="stable")];ix=np.r_[0,np.flatnonzero(np.diff(H[:,0]))+1,len(H)]
    tops={};allhits={}
    for l,r in zip(ix,ix[1:]):
        v=H[l:r];k=int(v[0,0]);top=v[v[:,1]==v[:,1].max()];allhits[k]=v
        slots=set(map(int,top[:,2]))
        tops[k]=dict(tool=next(iter(slots)) if len(slots)==1 and top[:,7].any() else 0,
            layer=int(top[0,1]),top_mm=top[0,5],lines=sorted(set(map(int,top[:,3]))))
    return tops,allhits


def side(seg,f,tag,out):
    rows,guide=targets(f,tag);H=crossings(seg,rows);tops,allhits=occupied(H)
    np.savez_compressed(out/("actual-crossings-"+tag+".npz"),crossings=H)
    groups=defaultdict(list);ctr=None
    for i,r in enumerate(rows):
        if r["slot"]:
            ok=tops.get(i,{}).get("tool")==r["slot"]
            groups[r["kind"]+(r.get("deck",""))].append(dict(**r,pass_=ok,actual=tops.get(i)))
            if r["kind"]=="counter" and ok:ctr=i
    # Suppress the actual, line-identified glazing deposition. For a filled
    # counter add a real same-hand stroke bead translated onto the centre,
    # at the counter's outer slab. Recompute intersection, not flag toggles.
    ids={i for i,r in enumerate(rows) if r.get("deck")=="U"}
    lines=np.unique(H[np.isin(H[:,0],list(ids))&(H[:,2]==2),3])
    no,_=occupied(H[~np.isin(H[:,3],lines)]);remaining=sum(no.get(i,{}).get("tool")==2 for i in ids)
    if remaining or not len(lines):raise ValueError("missing row control ineffective")
    if ctr is None:raise ValueError("no valid original counter for the control")
    wrong=rows[ctr]["wrong"];top=tops[ctr];rec=next(v for v in rows if v["kind"]=="stroke" and v["slot"]==wrong)
    idx=rows.index(rec);orig=allhits[idx];r0=orig[(orig[:,2]==wrong)&(orig[:,7]>0)][-1];seg0=seg[seg[:,9]==r0[3]][:1].copy()
    off=np.array(rows[ctr]["xz"])-(seg0[0,:2]+seg0[0,2:4])/2
    seg0[:,:2]+=off;seg0[:,2:4]+=off;seg0[:,6]=top["top_mm"];seg0[:,11]=top["layer"]
    extra=crossings(seg0,[rows[ctr]]);extra[:,0]=ctr
    altered,_=occupied(np.vstack([allhits[ctr],extra]))
    if not len(extra) or altered[ctr]["tool"]==rows[ctr]["slot"]:raise ValueError("filled counter control ineffective")
    rail={}
    for k,g in guide.items():
        ids=g["ids"];ch=np.array([tops.get(i,{}).get("tool",0) for i in ids]);ts=np.array([rows[i]["t_mm"] for i in ids])
        a=np.flatnonzero((ch==2)&(ts<g["nominal_gap_mm"]/2));b=np.flatnonzero((ch==2)&(ts>g["nominal_gap_mm"]/2))
        observed=None
        if len(a) and len(b):
            ia,ib=a[-1],b[0];observed=dict(dark_to_dark_witness_mm=ts[ib]-ts[ia],
                certain_white_chord_mm=max(0.,ts[ib]-ts[ia]-.02) if np.all(ch[ia+1:ib]==1) else 0.,
                endpoints=[tops[ids[ia]],tops[ids[ib]]])
        rail[k]=dict(nominal_gap_mm=g["nominal_gap_mm"],registered_FS=[g["a"],g["b"]],actual=observed,
            scope="sampled top-side projection at the closest native border; missing a neighbouring visible panel is not a pass")
    fronts={}
    for z in ("19.15","19.4","19.65","19.9"):
        ids=[i for i,r in enumerate(rows) if r["kind"]=="front-row" and r["label"]==z];sub=H[np.isin(H[:,0],ids)&(H[:,6]<2.)&(H[:,7]>0)]
        vals=[]
        for lay in np.unique(sub[:,1]):
            a=sub[sub[:,1]==lay];xs=np.array([rows[int(q)]["xz"][0] for q in a[:,0]])
            b=a[xs==xs.min()];vals.append(dict(layer=int(lay),x=xs.min(),lo=b[0,6],hi=b[0,5],slots=sorted(set(map(int,b[:,2])))))
        fronts[z]=vals
    return dict(feature_witnesses=groups,path_counts={k:[sum(q["pass_"] for q in v),len(v)] for k,v in groups.items()},
        side_mullion=rail,centre_pillar_front_layers=fronts,controls=dict(upper_centres_still_glazed_after_deletion=remaining,
        suppressed_actual_upper_lines=len(lines),upper_count=sum(r.get("deck")=="U" for r in rows),filled_counter=rows[ctr],
        injected_source_line=int(r0[3]),counter_result=altered[ctr],positive_baseline=top))


def fence(seg,src,layout,tag):
    sg=1. if tag=="R" else -1.
    # Rotating about X by +90 moves Y to slice Z and Z to −slice Y.
    m=src.rotate((90.,0,0));layers=[];old=None
    for lay in np.unique(seg[:,11]):
        s=seg[seg[:,11]==lay];Y=sg*(s[0,6]-.5*s[0,7]-layout["offset"][2]);pol=m.slice(Y).to_polygons()
        if not pol:continue
        region=geometry([np.c_[v[:,0],-v[:,1]] for v in pol]);parts={}
        for key in ("Outer wall","Inner wall"):
            a=s[s[:,10]==FEATS.index(key)]
            if not len(a):parts[key]=sh.Polygon();continue
            pads=sh.buffer(sh.linestrings(a[:,:4].reshape(-1,2,2)),np.maximum(0.,a[:,4]-a[:,5]),quad_segs=12)
            parts[key]=sh.union_all(pads).intersection(region)
        allwall=sh.union_all(list(parts.values()));backed=None if old is None else old.intersection(allwall).area
        old=allwall
        layers.append(dict(layer=int(lay),FS_Y=Y,perimeter_area_mm2={k:v.area for k,v in parts.items()},
            positive_connected_wall_components=sum(x.area>1e-5 for x in sh.get_parts(allwall)),
            preceding_shell_overlap_mm2=backed,outer_inner_contact_mm2=parts["Outer wall"].intersection(parts["Inner wall"]).area))
    def check(v):
        return bool(v) and all(min(x["perimeter_area_mm2"].values())>0 and x["positive_connected_wall_components"]==1
               and x["outer_inner_contact_mm2"]>0 and (x["preceding_shell_overlap_mm2"] is None or x["preceding_shell_overlap_mm2"]>0) for x in v)
    if not layers:raise ValueError("no slice at actual tip fence")
    control=[dict(x,perimeter_area_mm2={"Outer wall":x["perimeter_area_mm2"]["Outer wall"],"Inner wall":0.}) for x in layers]
    return dict(layers=layers,checked_wall_pair_pass=check(layers),suppress_inner_fails=not check(control),
        scope="continuous union of actual tagged outer/inner strand envelopes in each native fence section; not a strength guarantee")


def main(D,out):
    out.mkdir(exist_ok=False);f=read(D/"trials1/frozen.json");C=read(D/"C1/slices.json")
    name,hash_=ref(*C["archive"]);lay=read(C["layout"][0])["groups"];recs={};sizes={};results={};wings={}
    with zipfile.ZipFile(name) as z:
        for p,row in enumerate(C["rows"],1):
            data=z.read(f"Metadata/plate_{p}.gcode");seg,counts,dig=parse(data,row["objects"],lay,p)
            if dig!=row["gcode_sha256"]:raise ValueError("stale plate")
            recs[p]=counts;sizes[p]=len(data)
            if p==1:
                for t in "LR":results[t]=side(seg["Fuselage-"+t],f,t,out)
            if p==2:
                for t in "LR":
                    src=solid(Path(next(p[0] for k,p in f["world"].items() if "Fence_"+t+".stl" in k)))
                    wings[t]=fence(seg["Wing-"+t],src,lay["Wing-"+t],t)
    stale=read(ISSUE/"production.json")["plate_costs"]["run6"][0]["gcode_sha256"]
    if C["rows"][0]["gcode_sha256"]==stale:raise ValueError("stale P1 control ineffective")
    pre=read(D/"C-preA6-physical/provenance.json");ref(*pre["archive"]);import hashlib
    with zipfile.ZipFile(pre["archive"][0]) as z:before=[hashlib.sha256(z.read(f"Metadata/plate_{j}.gcode")).hexdigest() for j in (1,2,3)]
    after=[r["gcode_sha256"] for r in C["rows"]]
    regions={k:v["path_counts"] for k,v in results.items()}
    write(out/"paths.json",dict(archive=ref(name,hash_),spool_and_totals=ref(D/"C1/slices.json"),
         feature_gates=results,fence=wings,actual_model_positive_segments=recs,raw_gcode_bytes=sizes,
         stale_P1_rejected=stale,before_A6=before,after_A6=after,raw_equal=[a==b for a,b in zip(before,after)],
         per_STL_equal=C["before_A6_native"]==C["after_A6_native"],scope="airframe only, no gear/stand/full-kit signoff"))
    print("C ACTUAL topmost own-colour intersections",regions,"FENCE",[(t,v["checked_wall_pair_pass"]) for t,v in wings.items()],flush=True)
    print("NEGATIVE CONTROL OK actual row-line suppression, filled counter, stale P1; A6 raw G-code equal",[a==b for a,b in zip(before,after)],flush=True)


if __name__=="__main__":main(*(Path(p).resolve() for p in sys.argv[1:]))
