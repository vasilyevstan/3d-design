"""Fit the opposite radial return to the EXISTING sliding N27 yoke.

The arc slides off its collar with the dog. It is not a permanent tight
bore or a row of fictitious reactions around an open journal. Coordinates
inside this file are measured in the reached upper-J1 chart, in mm.
"""
import sys
from pathlib import Path

import numpy as np

from n27_free_spin import archive, block, bounds, common, contacts, d, put, read, sha, source_mesh, tf, vol, vv
from n27_seated_transfer import checked, registered


Y=np.array([0.,1.,0.])


def arc(y,w,lo,hi):
    a=np.deg2rad(np.arange(lo,hi+1)*360/256)
    em=np.c_[np.cos(a),np.sin(a)]
    poly=np.vstack([em*.793,em[::-1]*1.32])
    # XY polygon → XZ; extrusion points toward -Y.
    return d.md.CrossSection([poly],d.md.FillRule.EvenOdd).extrude(w).rotate([90,0,0]).translate([0,y+w,0])


def sector_field(leg,shoe,yy,w):
    q,area,p,P=contacts(leg,shoe,np.zeros(3),True,precision=6);n=-q[:3].T
    c=P[:,0]*n[:,0]+P[:,2]*n[:,2]
    keep=((n[:,2]>.01)&(abs(n[:,1])<1e-7)&(abs(c+.793*np.cos(np.pi/256))<3.e-6)
            &(P[:,1]>yy-1e-6)&(P[:,1]<yy+w+1e-6))
    # All measured cells on ONE facet share its zero twisting moment
    # equation; a partial sliver may not create a braking torque.
    angles=np.mod(np.arctan2(-n[:,2],-n[:,0])*256/(2*np.pi),256)
    return P[keep],n[keep],area[keep],np.floor(angles[keep]+1e-4).astype(int)


def swept(m,v):
    """Translation of an actual nonconvex solid, not a hull across its bore."""
    v=np.asarray(v);tri=vv(m)[m.to_mesh64().tri_verts]
    use=(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])@v)>1e-12
    return d.union([m,*[d.md.Manifold.hull_points(np.vstack([s,s+v])) for s in tri[use]]])


def run(child,field,out):
    out.mkdir(exist_ok=False,parents=True);p=child/"result.json";z=read(p)
    r=registered(checked(z["rig"]));s=read(field/"strict-minus/RESULT.json")
    T=np.array(s["work_to_FS"]);U=np.linalg.inv(T)
    leg=tf(source_mesh(*z["assets"]["keeper"]),U)
    base={k:source_mesh(f["npz"],f["npz_sha"]) for k,f in s["members"].items()}
    fixed=tf(r["O1-fixed"],U);yoke=base["yoke"]
    obs=d.union([tf(r[n],U) for n in ("A","F","bridge","hardL","hardR","guard","pawlA","pawlF","camL","camR")])
    lower=d.union([tf(source_mesh(*z["assets"][k]),U) for k in ("plus","minus","fork","root","wheel")])
    obs+=lower
    def avoid(q,mov,side,down):
        l,h=bounds(q);v=np.array([0,.75,0])
        box=block((l+h+v)/2,h-l+v+.70)
        # Cutter occupies the whole relative axial stroke plus ≥.15 each
        # side for non-working material. Do not remove the actual collar.
        n=(obs+base["ground"])^box
        if not n.is_empty():
            q-=n.minkowski_sum(block(-v/2,[.31,1.06,.31]))
        # The real shutter rises away, but no credit is taken for its timing;
        # bracket its full swept shape against the proposed extra stock.
        shutter=base["shutter"]^block((l+h+v-[0,0,2])/2,h-l+v+[.7,.7,2.7])
        if not shutter.is_empty():
            q-=shutter.minkowski_sum(block((-v+[0,0,2.])/2,[.31,1.06,2.31]))
        return q
    chosen=[];recs=[];arows=[]
    for y0,w in ((-2.67,.58),(1.52,.58)):
        y=y0+.016;w-=.032
        best=None
        for ab in ((-59,41),(80,193),(-48,43),(83,181),(-64,52),(77,203)):
            raw=arc(y,w,*ab);shoe=avoid(raw,leg,y,0.)
            if shoe.is_empty():continue
            # Only material positively connected to the existing yoke is
            # eligible. The actual drawing/whole-body checks use that shoe.
            joins=[q for q in d.bits(shoe) if common(q,yoke)>.025]
            if not joins:continue
            shoe=d.union(joins);pared=shoe-leg
            if vol(shoe)-vol(pared)>1e-7:continue
            gearX=common(swept(shoe,.75*Y),leg)
            P,n,A,t=sector_field(leg,shoe,y,w)
            score=0 if not len(A) else min(3.,sum(A))*max(0.,np.percentile(n[:,2],80))
            if gearX>1e-7:score=-1-gearX
            recs.append([y,ab,score,sum(A),gearX,common(raw,yoke),common(shoe,yoke)])
            if best is None or score>best[0]:best=(score,shoe,P,n,A,t)
        if best and best[0]>0:
            _,q,P,n,A,t=best;chosen.append(q);arows.append((P,n,A,np.char.add(f"Vnew{len(chosen)}_",t.astype(str))))
    if not chosen:raise ValueError(("no underside return",recs))
    # Extend the real end of the dog toward increasing moment arm. Do not
    # change the face normal, gear registration or add a new locked axis.
    with np.load(s["traction"]["path"]) as f:
        t=f["tag"];n=f["n"][t=="dog"][0];O=f["p"][t=="dog"][0]
    tangent=np.r_[n[2],0,-n[0]]
    def brick(lo,hi):
        return d.md.Manifold.hull_points(np.array([O+x*tangent+y*Y+b*n for x in (lo[0],hi[0])
                           for y in (lo[1],hi[1]) for b in (lo[2],hi[2])]))
    toe=brick([.235,-.25,-.53],[.78,.245,0.])
    toe=avoid(toe,leg,0,0)
    # Some heel side stock behind the end of the previous working face
    # lies below the original inclined contact plane. Cut the EXACT slide
    # prism from the new toe. No vanishing pressure face used as a tool.
    l,h=bounds(toe);clip=block((l+h)/2+[0,.375,0],h-l+[.06,.81,.06])
    loc=leg^clip
    if not loc.is_empty():toe-=swept(loc,-.75*Y)
    if toe.is_empty() or common(toe,yoke)<.01:raise ValueError("unrooted dog extension")
    ext=d.union([*chosen,toe]);new=yoke+ext
    if len(d.bits(new))!=1:raise ValueError("severed new lock yoke")
    aset={k:archive(out/(k+".npz"),tf(v,T)) for k,v in (("yoke",new),("extra",ext),("extra-released",ext.translate(.75*Y)),
              ("fixed",fixed+ext),("dog-tip",toe))}
    ynew=tf(source_mesh(*aset["yoke"]),U);xf=source_mesh(*aset["extra"]);qe=tf(xf,U)
    hull=swept(qe,.75*Y);cl=dict(installed=common(qe,leg),real_full_stroke=common(hull,leg),
                stroke_fixed_neighbours=common(hull,obs+base["ground"]),
                released_to_leg=qe.translate(.75*Y).min_gap(leg,.50))
    # Determine the union of ACTUAL opposed dog planes after installation.
    q,A,_,P=contacts(leg,ynew,np.zeros(3),True,precision=5)
    sel=(((-q[:3].T)@n>.9999999)&(abs((P-O)@n)<3e-5))
    Aa=A[sel].sum();K=np.average(P[sel],axis=0,weights=A[sel]) if Aa else O
    ar=abs(np.cross(K,n)[1])*Aa
    # Recompute arc patches on re-opened owners (do not reuse search
    # samples). New contacts include only the bounded attached additions.
    fields=[]
    for i,(yy,w) in enumerate(((-2.654,.548),(1.536,.548))):
        P1,n1,A1,t1=sector_field(leg,qe,yy,w)
        fields.extend(zip(P1,n1,A1,np.char.add(f"Vnew{i}_",t1.astype(str))))
    arr=out/"contact.npz"
    np.savez_compressed(arr,p=[v[0] for v in fields],n=[v[1] for v in fields],a=[v[2] for v in fields],
                        tags=[v[3] for v in fields],dog_p=K,dog_n=n,dog_area=Aa)
    # Newly faced area must disappear from the actual receiving yoke when
    # restored to its old print. No area of the added boss is assumed.
    old=s["area"]["dog"]
    print("NOSE opposite return",len(fields),"cells, total",sum(v[2] for v in fields),
          "dog",Aa,"area × arm",ar,"latched/release",cl,flush=True)
    print(f"NEGATIVE CONTROL old applied dog area {old:.6f} mm² and "
          f"no lower-facing radial normals; new required ≥ .50",flush=True)
    ok=max(cl[k] for k in ("installed","real_full_stroke","stroke_fixed_neighbours"))<1e-7 and Aa>=.50 and old<.50
    put(out/"return.json",dict(source=[str(p),sha(p)],strict_field=[str(field/"strict-minus/RESULT.json"),
          sha(field/"strict-minus/RESULT.json")],assets=aset,measured=[str(arr),sha(arr)],stroke=cl,fit_trials=recs,
          dog_area= Aa,old_dog_area=old,measured_moment_area=ar,local_fit=bool(ok),
          scope="Yoke-stroke and local positive contacts only. No credit for suppressed-lock arcs or regular N retraction."))
    if ok:print("NEGATIVE CONTROL OK original upper dog cannot meet .50 mm²; original radial faces all face downward.")
    return ok


if __name__=="__main__":sys.exit(0 if run(*(Path(v).resolve() for v in sys.argv[1:])) else 1)
