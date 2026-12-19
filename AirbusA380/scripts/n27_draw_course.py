"""Reopen an indexed aft shutter and test necessary installed N-F3 pairs.

python -B n27_draw_course.py DRAW_FIT_DIRECTORY INDEX23 NEW_DIRECTORY
Returns 1 on a physical obstruction, 2 if these necessary checks find none.
This is the registered command table, not a claim that commanded collisions
can be traversed. The new guide has its own declared cam law, not the
obsolete rear bridge's transform. All units aircraft FS millimetres.
"""
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

from n27_aft_drawpivot import (I, Z, allof, box, boxpair, checked, counts, digest, fileset,
                               gear_vectors, load, mv, put, read, tf, turn, volume, write_mesh)


def motion(r,f):
    if not 0<=f<=1:raise ValueError(("bad door fraction",f))
    V,park=gear_vectors(r);P=np.array([r["x"],0.,r["z"]])
    if f<=.25:q,h=4*f*V,0.
    elif f<=.75:q,h=V,(2*f-.5)*r["angle"]
    else:q,h=V+(4*f-3)*(park-V),r["angle"]
    S=mv(q);return S@turn(P,h) if h else S,S


def complete(index,phase):
    if (len(index)!=1812 or not np.array_equal(index,np.arange(1812))
            or phase[0]!="flight" or phase[-1]!="reverse F release"
            or phase[905]!="F close after downlock" or phase[906]!="F unseat before downlock release"):
        raise ValueError("incomplete or misregistered forward/reverse course")


def run(ref,sub,out):
    out.mkdir(exist_ok=False,parents=True);(out/"mesh").mkdir()
    d=read(ref/"fit.json")
    if "park_xyz" not in d["selected"]:raise ValueError("expected indexed two-stop rear shutter")
    p=checked(d["source"]);b=read(p);m=fileset(p.parent,b["inputs"])
    p=checked(d["lower"]);n=read(p);l=fileset(p.parent,n["assets"])
    p=checked(d["upper"]);u=fileset(p.parent,read(p)["assets"])
    if d["upper"]!=n["upper"]:raise ValueError("foreign indexed lock")
    a=fileset(ref,d["assets"]);nom=load([sub/"Askin.npz",d["indexed"]])
    # The installed donor is the ORIGINAL R39 skin, not the pre-scarf tool.
    # Enforce both production checks used in the draw-pivot construction.
    skin=m["A"]^nom;donor_delta=volume(nom-skin)
    if donor_delta>5e-6:raise ValueError(("foreign pre-scarf tool",donor_delta))
    if volume(skin-a["A"])>1e-7:raise ValueError("replacement lacks the complete closed panel")
    tp=checked(d["forward_table"]);bp=checked([tp.parents[1]/"manifest.json",
        "ad82cde577ab697a84b960043e2ae25bb45f92cc3125c61d90665ec2d7f7db5c"]);bk=read(bp)
    series=bk["series"]["native/O"];cp=checked([bp.parent/series["commands"]["path"],series["commands"]["sha256"]])
    if digest(tp)!=series["table"]["sha256"]:raise ValueError("different command and pose source")
    cmds=read(cp);phase=[r["command"]["phase"] for r in cmds]
    with np.load(tp,allow_pickle=False) as t:
        names=list(t["owner_names"]);ids=t["active_material_id"];T=t["active_local_to_FS_mm"]
        rows=t["row0"];complete(rows,phase)
    complete([r["row0"] for r in cmds],phase)
    try:complete(rows[:906],phase[:906])
    except ValueError:pass
    else:raise ValueError("omitted return was accepted")
    print("NEGATIVE CONTROL OK omit the 906 reverse commands: refused",flush=True)
    C,L,J=map(np.asarray,(b["C"],b["L"],b["J"]));r=d["selected"]
    solids={"A":a["A"],"shoe":a["A_shuttle"],"frame":a["A_frame"],"A.skin":skin,
            "A.fitting":a["door_hardware"],"leg":l["leg"],"F":m["F"],
            "hardL":a["hardL"],"hardR":a["hardR"],"wheel.C":l["twin_wheel"].translate(C-L)}
    for k in ("F","hardL","hardR"):
        if len(np.unique(ids[:,names.index(k)]))!=1:raise ValueError(("unmodelled material switch",k))
    materials={}
    for k in ("pawlF","camL","camR"):
        i=names.index(k);materials[k]={}
        start=bk["materials"][int(ids[0,i])]["active"]["sha256"]
        if b["inputs"][k][1]!=start:raise ValueError(("new fore mechanism needs a new deformation bank",k))
        for mid in np.unique(ids[:,i]):
            rec=bk["materials"][int(mid)]
            if rec["role"]!=k or rec["format"]!="npz":raise ValueError(("wrong active stock",k,mid))
            path=rec["active"];name=f"{k}.{mid}"
            solids[name]=load([bp.parent/path["path"],path["sha256"]]);materials[k][int(mid)]=name
    pair=[("A.skin","hardL"),("A.skin","hardR"),("A","frame"),("shoe","frame"),("A","shoe"),
          ("A","leg"),("A.fitting","leg"),("A.skin","leg"),("shoe","leg"),("frame","leg"),
          ("A","F"),("A","pawlF"),("A","camL"),("A","camR"),("A","wheel.C"),
          ("wheel.C","hardL"),("wheel.C","hardR")]
    def poses(i):
        c=cmds[i]["command"];f=float(c["Afraction"]);phi=float(c["phi"]);Q,S=motion(r,f);B=turn(J,phi)
        loc={k:(k,M) for k,M in (("A",Q),("A.skin",Q),("A.fitting",Q),("shoe",S),
             ("frame",I),("leg",B),("wheel.C",B))}
        for k in ("F","hardL","hardR","pawlF","camL","camR"):
            j=names.index(k);loc[k]=(materials[k][int(ids[i,j])] if k in materials else k,T[i,j])
        return loc
    def separate(g,h):
        a,b=np.array(g.bounding_box()).reshape(2,3);c,d=np.array(h.bounding_box()).reshape(2,3)
        return bool(np.any(b<c) or np.any(d<a))
    @lru_cache(maxsize=None)
    def measured(k,j,M):
        Q=np.frombuffer(M,dtype=np.float64).reshape(4,4);o=tf(solids[k],Q);h=solids[j]
        return 0. if separate(o,h) else volume(o^h)
    def intersection(i,k,j):
        loc=poses(i);a,M=loc[k];b,N=loc[j]
        return tf(solids[a],M)^tf(solids[b],N)
    vals=np.empty((len(rows),len(pair)),float)
    for i in rows:
        loc=poses(i)
        for j,(k,h) in enumerate(pair):
            s,M=loc[k];v,N=loc[h]
            Q=np.linalg.solve(N,M) if not np.array_equal(N,I) else M
            vals[i,j]=measured(s,v,np.ascontiguousarray(Q,dtype=np.float64).tobytes())
    if np.max(abs(vals[0]-vals[-1]))>1e-7:raise ValueError("first and last flights differ")
    raw=out/"registered-course.npz";names2=["/".join(z) for z in pair]
    np.savez_compressed(raw,row0=rows,phase=phase,pair=names2,common_mm3=vals,
                        Afraction=[float(r["command"]["Afraction"]) for r in cmds],
                        J1_deg=[float(r["command"]["phi"]) for r in cmds])
    exterior=box([13.,0,9.],[45.,25.,32.])-m["native"]
    summ={};examples={}
    for j,(k,h) in enumerate(pair):
        name=names2[j];ix=np.flatnonzero(vals[:,j]>1e-7);high=int(vals[:,j].argmax())
        rec=dict(colliding_rows=len(ix),worst_row0=high,peak_mm3=float(vals[high,j]))
        for label,i in ([("first",int(ix[0])),("worst",high)] if len(ix) else []):
            hit=intersection(i,k,h);v=volume(hit)
            if abs(v-vals[i,j])>1e-6:raise ValueError(("relative-frame mismatch",name,i,v,vals[i,j]))
            rec[label]=dict(row0=i,phase=phase[i],command=cmds[i]["command"],common_mm3=v,
                            xyz_FS=boxpair(hit),depth_to_OML_mm=hit.min_gap(exterior,5.))
            if (k,h) in (("A.skin","hardR"),("A.fitting","leg"),("A.skin","leg"),("wheel.C","hardR")):
                token=(k+"-"+h+"-"+label).replace(".","_");examples[token]=write_mesh(out,token,hit)
        summ[name]=rec
    # Compare directly against the failed, reopened endpoint. This is a
    # real source-state check, not an arbitrary minimum on an unfrozen trial.
    park=summ["A/leg"];park0=float(vals[905,names2.index("A/leg")])
    if abs(park0-d["peaks"]["parked door/operating leg"]["mm3"])>1e-6:raise ValueError("wrong deployed endpoint")
    for k in ("A.skin/hardR","A/leg","A/pawlF","wheel.C/hardR"):
        q=summ[k];print(f"N-F3 {k}: {q['colliding_rows']}/1812 colliding; peak {q['peak_mm3']:.7f} mm³ at {q['worst_row0']}",flush=True)
    badsk=summ["A.skin/hardR"].get("first");w=summ["wheel.C/hardR"]["first"]
    if not badsk or w["row0"]!=0 or w["common_mm3"]<.2:raise ValueError("missing intact sheet or hard-side control")
    print(f"NEGATIVE CONTROL OK intact stowed tyre meets hardR {w['common_mm3']:.6f} mm³; "
          f"sheet alone hits hardR by row {badsk['row0']}, {badsk['common_mm3']:.7f} mm³",flush=True)
    fx=a["A_frame"];hand="hardR" if d["hand"]==1 else "hardL"
    fixed_component_counts=dict(frame_only=len(counts(fx)),frame_union_host=len(counts(fx+a[hand])))
    put(out/"course.json",dict(candidate=[str(ref/"fit.json"),digest(ref/"fit.json")],
        bank=[str(bp),digest(bp)],table=[str(tp),digest(tp)],commands=[str(cp),digest(cp)],rows=len(rows),
        material_shapes={k:len(v) for k,v in materials.items()},raw=[raw.name,digest(raw)],summaries=summ,
        pre_scarf_to_installed_skin_mm3=donor_delta,installed_skin_loss_mm3=volume(skin-a["A"]),
        guide_attachment=fixed_component_counts,overlaps=examples,qualifies=False,
        scope="Indexed trial: withdraw on Afraction [0,.25], rotate [.25,.75], return [.75,1]. "
        "Actual active fore cams and spring. Wheel is concentric only in this comparison. "
        "Distinct live J1 uses the registered phi about the trial J, not the donor gear matrix. "
        "Positive collisions reject N-F3; absence at sampled rows cannot prove continuous clearance. "
        "No relocated housing deformation, guide play, pocket machining, load or deposition credit."))
    return 1 if np.any(vals>1e-7) else 2


if __name__=="__main__":sys.exit(run(*(Path(s).resolve() for s in sys.argv[1:])))
