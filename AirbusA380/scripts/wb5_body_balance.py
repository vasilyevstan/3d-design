"""Reopened actual B force+moment balance and physical, not labelled, load paths.

Usage: coupon-python -B wb5_body_balance.py GEOMETRY_DIR FRESH_RECEIPT_DIR R|L
No feature, surface, constraint, fixture, force row, or moment row is omitted
to pass a screen. Section/F7 is a favorable CAD calculation, not print proof.
"""
import sys, itertools
from pathlib import Path
import numpy as np
from wb5_body import (HOME,SRC,OUT,BANK,BANK_SHA,FE,J,Handed,source,spec,bt,block,
    I,MIR,tf,tr,xyz,vv,vol,common,distance,union,bits,read,sha,put,archive,md)

def slit(poly,T,th=.05,margin=.035):
    rings=[np.array(loop.coords)[:-1] for po in FE.shapely.get_parts(poly.buffer(margin,quad_segs=3))
           if po.geom_type=="Polygon" for loop in [po.exterior,*po.interiors]]
    sec=md.CrossSection(rings,md.FillRule.EvenOdd)
    return tf(sec.extrude(th).translate([0,0,-.5*th]),T)

def assess(m,markers,cut):
    comp=[q for q in (m-cut).decompose() if vol(q)>1e-7]
    frac=np.array([[common(q,v)/vol(v) for v in markers] for q in comp])
    return dict(piece_volumes_mm3=list(map(vol,comp)),idx=frac.argmax(0),minimum_marker=frac.max(0).min())

def prop(g,xyz0,axis,e):
    return FE.secprop(g,xyz0,axis,e)

def orient(s,mat):
    return dict(s,K=xyz(s["K"],mat),**{n:mat[:3,:3]@s[n] for n in ("e","v","n")})

def sections(h,geo,p,f,j,dest):
    G=np.array(geo["native_to_canonical"]);inv=np.linalg.inv(G);K=MIR[h]
    principal=tf(max(source().host(h).decompose(),key=vol),K)
    mount=tf(p["mount"],inv);rr=[tf(f["ground-return-"+str(i)],inv) for i in range(2)]
    markers=[tf(f["terminal-"+str(i)]^principal,inv) for i in range(2)]
    markers.extend(tf(f["ground-eye-marker-"+str(i)],inv) for i in range(4))
    assert min(map(vol,markers[:2]))>.5 and min(map(vol,markers[2:]))>.1
    se={"both":[], "only 0":[], "only 1":[], "crown":[]};tests=[];proof=None
    for z in sorted(set([24.12,24.40,24.72,25.04,25.36,*np.arange(23.78,28.2,.20)])):
        gs=[FE.polys(r.slice(z)) for r in rr]
        if min(g.area for g in gs)<.45 or gs[0].intersects(gs[1]):continue
        cuts=[slit(g,tr([0,0,z])) for g in gs]
        tab={}
        for label,idx,live in (("both",[0,1],[0,1]),("only 0",[1],[0]),("only 1",[0],[1])):
            hit=union(cuts[i] for i in idx); row=assess(mount,markers,hit);ix=row["idx"]
            ok=row["minimum_marker"]>.997 and np.all(ix[2:]==ix[2]) and all((ix[i]!=ix[2])==(i in idx) for i in range(2))
            if len(idx)==2:ok=ok and ix[0]!=ix[1]
            row["demonstrated"]=bool(ok);tab[label]=row
            if not ok:continue
            # Only material actually in the issued connected body. The source
            # return labels alone can contain phantom cheek stock removed by a bore.
            actual=FE.polys(mount.slice(z))
            pg=FE.shapely.union_all([gs[i]&actual for i in live])
            q=orient(prop(pg,[0,0,z],FE.Z,FE.X),G)
            q["z"]=z
            if len(live)==2:q["arms"]=[orient(prop(g&actual,[0,0,z],FE.Z,FE.X),G) for g in gs]
            se[label].append(q)
        tests.append(dict(z=z,cases=tab))
        if all(r["demonstrated"] for r in tab.values()) and (proof is None or abs(z-25.04)<abs(proof[0]-25.04)):
            proof=(z,cuts)
    assert min(len(se[n]) for n in ("both","only 0","only 1"))>=2 and proof
    z,cuts=proof
    saw=[archive(dest/(h+f"-cut-{i}.npz"),tf(c,K@G)) for i,c in enumerate(cuts)]
    wrong=assess(mount,markers,cuts[0].translate([40,0,0]))
    assert len(set(wrong["idx"]))==1 and wrong["minimum_marker"]>.997
    # A true slit above complete unchanged fork stock and below BOTH carried
    # journals. No horizontal slice through the eye can stand in for its web.
    r=j["route"];ax=np.array(r["axis"]);off=j["offset"];rad=j["config"]["shaft"];Y=p["yoke"]
    low=f["protected-lower"];wr=[Y^bt.disc(np.array(r[n]),ax,1.15+off,2.14+off,rad+.72) for n in ("B1","B2")]
    assert min(map(vol,wr))>1.
    V=vv(low);ev=np.vstack([vv(v) for v in wr]);pc=V.mean(0)
    dirs=[bt.unit(ev.mean(0)-pc)]
    for ii in range(550):
        x=1-2*(ii+.5)/550;q=ii*np.pi*(3-np.sqrt(5));dirs.append(np.array([np.sqrt(1-x*x)*np.cos(q),np.sqrt(1-x*x)*np.sin(q),x]))
    n=max(dirs,key=lambda n:min(ev@n)-max(V@n));lo=max(V@n);hi=min(ev@n)
    crow=[];e,v=FE.basis(n)
    if hi>lo+.1:
        for l in np.linspace(lo+.03,hi-.03,21):
            pt=pc+(l-pc@n)*n;T=FE.Tframe(pt,e,v,n);tool=tf(block([0,0,0],[90,90,.045]),T)
            row=assess(Y,[low,*wr],tool);ix=row["idx"];ok=row["minimum_marker"]>.997 and ix[0]!=ix[1]==ix[2]
            crow.append(dict(row,plane_dot=l,good=bool(ok)))
            if ok:
                q=prop(FE.polys(tf(Y,np.linalg.inv(T)).slice(0.)),pt,n,e);q["z"]=l;se["crown"].append(q)
    return se,dict(lands_in_principal_mm3=list(map(vol,markers[:2])),ground_tests=tests,off_stock_saw=wrong,
                   FS_saws=saw,used_ground_z=z,crown_span_mm=hi-lo,crown_tests=crow,
                   complete_crown=bool(len(se["crown"])>=2))

def stress(s,w):
    w=np.atleast_2d(w);F=w[:,:3];M=w[:,3:]+np.cross(J-s["K"],F)
    sigma=FE.applied(s,w); avg_shear=np.linalg.norm(np.cross(F,s["n"]),axis=1)/s["A"]
    torsion=abs(M@s["n"])*s["rmax"]/np.trace(s["area_moment_matrix"])
    return np.maximum.reduce([sigma,avg_shear,torsion])

def arm_forces(s,w):
    # Integrate the normal stress, mean shear and torsion fields over each
    # actual arm section. Their net six-vector must reproduce the input about J2.
    F=w[:3];M=w[3:]+np.cross(J-s["K"],F);n,e,v=[s[k] for k in ("n","e","v")]
    mat=s["area_moment_matrix"];grad=np.linalg.solve(mat,[-M@v,M@e])
    spin=M@n/np.trace(mat);out=[]
    for a in s["arms"]:
        k=a["K"];d=k-s["K"];xy=np.array([d@e,d@v]);A=a["A"];aa=a["area_moment_matrix"]
        normal=F@n/s["A"]+grad@xy
        f=A*(normal*n+(F-(F@n)*n)/s["A"]+spin*np.cross(n,d))
        mm=aa@grad;couple=e*mm[1]-v*mm[0]+n*spin*np.trace(aa)
        out.append(dict(force_N=f,moment_about_J2_Nmm=couple+np.cross(k-J,f),area_mm2=A,centroid_canonical=k))
    tot=sum((np.r_[r["force_N"],r["moment_about_J2_Nmm"]] for r in out))
    assert np.max(abs(tot-w))<2e-7,(tot,w)
    return dict(arms=out,sum_wrench=tot,applied=w,max_residual=np.max(abs(tot-w)))

def solve(path,dest,h):
    dest.mkdir(parents=True,exist_ok=True);aa=Handed(source(),path);geo=aa.hand[h];K=MIR[h];d=np.array(geo["canonical_shift_mm"])
    _,_,j,_,_=spec(h);j.update(route=aa.route(h),canonical_device_matrix=tr(d)@np.asarray(j["canonical_device_matrix"]))
    p={n:tf(z,K) for n,z in aa.parts(h).items()};f={n:tf(z,K) for n,z in aa.features(h).items()}
    section,proof=sections(h,geo,p,f,j,dest)
    put(dest/(h+"-sections.json"),dict(source=sha(path/h/"geometry.json"),proof=proof,sections=section))
    print("B",h,"measured",[(k,len(v)) for k,v in section.items()],"principal",proof["lands_in_principal_mm3"],flush=True)
    # The full owner must clear up to the loaded opposed face. If non-feature
    # stock blocks seating, do not credit fictional heads or run with old areas.
    try: head={n:bt.measure(j,p,n) for n in ("drive","slave")}
    except (ValueError,AssertionError) as err:
        put(dest/(h+"-F7.json"),dict(pass_screen=False,load_bank_run=False,reason="whole-owner opposed faces cannot seat",error=str(err),ground=proof))
        print("B",h,"NONFEATURE TAKE-UP FAIL",repr(err));return
    j["measured_carry_head"]=head;eq={};meta={};nc={}
    for face in ("DOWN-stop","DOWN-pawl"):
        E,C,labels,cols,valid,journ=FE.system(j,p,f,face)
        eq[face]=FE.Solver(E,C);m=np.array([z["loc"]!="lock" for z in cols]);nc[face]=FE.Solver(E[:,m],C[:,m])
        meta[face]=dict(labels=labels,sections=valid,bearings=journ,equations=len(E),pressure_columns=E.shape[1])
        om="down-stop" if face=="DOWN-stop" else "dog"
        lost=vol(aa.mount(h,0)-aa.mount(h,0,om))
        assert lost>.08
        meta[face]["physical_omission_mm3"]=lost
    A,B,G,H,a=FE.axes(j["route"]);tau=np.cross(a,B-A);out={};values={};peak=0;bad=0;above=0;count=0
    maxsec={n:None for n in section}
    with np.load(BANK,allow_pickle=False) as ba:
        for name in sorted(s for s in ba if s.startswith("B"+h)):
            data=ba[name];w=data[:,-6:];faces=np.where(w[:,:3]@tau<0,"DOWN-stop","DOWN-pawl")
            vs=values[name]=np.array([eq[fc].solve(v) for fc,v in zip(faces,w)])
            for n,ss in section.items():
                if not ss:continue
                v=np.stack([stress(z,w) for z in ss]);q,i=np.unravel_index(v.argmax(),v.shape);sec=ss[q]
                if not maxsec[n] or maxsec[n]["MPa"]<v[q,i]:
                    maxsec[n]=dict(MPa=v[q,i],station=sec["z"],area_mm2=sec["A"],name=name,row=int(i),w=w[i])
                    if n=="both":maxsec[n]["split_six_component_reactions"]=arm_forces(sec,w[i])
            sols={}
            for fc,system in eq.items():
                pick=np.flatnonzero((faces==fc)&np.isfinite(vs))
                if not len(pick):continue
                idx=pick[vs[pick].argmax()];val,z=system.solve(w[idx],True);E,C=system.E,system.C
                rhs=np.r_[w[idx],np.zeros(E.shape[0]-6)];m=E.shape[1]
                cold=FE.linprog(np.r_[np.zeros(m),1.],A_ub=FE.csc_matrix(np.c_[C,-np.ones(len(C))]),b_ub=np.zeros(len(C)),
                     A_eq=FE.csc_matrix(np.c_[E,np.zeros(len(E))]),b_eq=rhs,bounds=(0,None),method="highs")
                assert cold.success and abs(cold.fun-val)<3e-6 and not np.isfinite(nc[fc].solve(w[idx]))
                sols[fc]=dict(MPa=val,w=w[idx],row=int(idx),pressure_or_section=meta[fc]["labels"][z["peak_row"]],
                        equilibrium_inf=z["equilibrium_inf"],cold_error=abs(cold.fun-val),load_source=data[idx,:-6],
                        named_contact_deleted="no equilibrium",solution=z["solution"])
                peak=max(peak,val)
            count+=len(vs);inf=int(np.sum(~np.isfinite(vs)));bad+=inf;hi=int(np.sum(vs>10));above+=hi
            out[name]=dict(rows=len(vs),above10_pressure=hi,infeasible=inf,worst=sols)
    ar=dest/(h+"-signed.npz")
    with ar.open("xb") as file:np.savez_compressed(file,**values)
    full=max([peak,*[maxsec[k]["MPa"] for k in ("both","crown") if maxsec[k]]])
    out=dict(geometry=sha(path/h/"geometry.json"),source_bank=BANK_SHA,scores_sha256=sha(ar),force_basis_g=86,
         normal_N=1.68732,handling_N=.168732,configurations=14807,patches=22,rows=count,infeasible=bad,
         pressure_rows_over10=above,peak_pressure_MPa=peak,section_peak=maxsec,full_peak_MPa=full,
         pass_screen=bool(not bad and full<=10 and proof["complete_crown"]),load_bank_run=True,measured_faces=head,
         real_single_return_cuts=True,sections_sha256=sha(dest/(h+"-sections.json")),equilibrium_cases=out,matrices=meta,
         scope="Canonical signed full F/M on opened CAD; double integral/fused host landings only. No spring, adhesive, stand, foreign stock or accidental host reaction. No elastic/deposited or assembly proof.")
    put(dest/(h+"-F7.json"),out)
    print("F7",h,count,"signed rows",bad,"infeasible; pressure",peak,"sections",[(k,round(v["MPa"],5) if v else None) for k,v in maxsec.items()],
          "full",full,"pass",out["pass_screen"],"NEGATIVE CONTROL OK both real kerfs, missed saw, unique lock contact off",flush=True)

if __name__=="__main__":solve(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
