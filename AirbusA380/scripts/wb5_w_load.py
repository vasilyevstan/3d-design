"""Re-meter the issued run5 W and solve the sealed six-component load bank.

Existing cuts are seeds, not accepted stresses. Repartition actual whole-fork
planes and root cuts with the new strike and the independently rooted guide.
Finite patches on the new blade use equal and opposite action/reaction; the
two backed guide faces balance its own free body without aid from the flexure.
"""
import itertools
from collections import Counter

from wb5_w_adapter import *

W4 = FOUR/"W"
sys.path.insert(0,str(W4))
jj = filemod(W4/"junction.py","_wb5_ground_metrology")
ld = sys.modules["load"]
lk, ls, ff, sh = ld.lk, ld.ls, ld.ff, ld.shapely
assert Path(jj.issued.__code__.co_filename).resolve() == W4/"adapter.py"
vec = lambda v: np.asarray(v,float)
planes = ("stop","cam-stop","cam-dog","guide-plus","guide-minus","fork-toe","cross-front","cross-rear","fork-anvil")
sides = ("drive","slave","root-drive","root-slave")


def withterm(sec, tag, terms):
    return dict(sec,role=tag,terminals=terms)


class Bench:
    def __init__(self,h):
        self.h=h; a=self.a=load(source()); self.M=M=o.MIR[h]
        self.P=P={n:o.tf(m,M) for n,m in a.parts(h).items()}
        self.F=F={n:o.tf(m,M) for n,m in a.features(h).items()}
        self.G=G=o.union(F[k] for k in STATIC)
        self.Y=Y=P["yoke"]
        self.blade=F["selector"]+F["dog"]
        self.old=old=o.read(W4/"F7-qualified"/h/"sections.json")
        self.patches=[]; self.faces={}; self.tiles={}; self.mask={};self.bear={};self.eye={};self.shaft={}
        self.neg={};self.cuts={};self.junc={};self.stats={};self.rejected=Counter()
        def face(n,left,right,p,norm,force,terminal):
            poly,tiles,T,depths=ls.face_pair(left,right,vec(p),vec(norm))
            st=ls.section_slit(poly,T,.095)^terminal
            assert min(depths)>.50 and o.vol(st)>.01,(n,depths)
            self.mask[n]=st
            x0,y0,x1,y1=poly.bounds; xs=(x0,(x0+x1)/2,x1);ys=(y0,(y0+y1)/2,y1)
            gs=[g for i,j in itertools.product(range(2),repeat=2)
                if (g:=poly&lk.rect(xs[i],ys[j],xs[i+1],ys[j+1])).area>1e-6]
            assert len(gs)==len(tiles)
            self.tiles[n]=[]
            for i,((area,ctr),g) in enumerate(zip(tiles,gs)):
                assert abs(area-g.area)<1e-8
                v=vec(force)*area
                self.tiles[n].append((len(self.patches),g,T,vec(force)))
                self.patches.append(dict(role=n,kind="loaded-plane",index=[i],area=area,point=ctr,
                                         wrench=np.r_[v,np.cross(ctr-lk.J["W"],v)]))
            self.faces[n]=dict(point=p,normal=norm,traction_on_model=force,areas_mm2_at_three_depths=depths,
                               original_area_mm2=old["plane_coordinates"].get(n,{}).get("actual_raw_area"))
        for n,left,right,mat in (
                ("stop",F["passive-seat"]^G,F["carried-seat"]^Y,F["passive-seat"]),
                ("cam-stop",P["drive"],F["down-stop"]^G,F["down-stop"]),
                ("cam-dog",P["drive"],F["cam-dog"]^self.blade,F["cam-dog"]),
                ("guide-plus",self.blade,F["down-guide-land"]^G,F["down-guide-land"]),
                ("guide-minus",self.blade,F["up-guide-land"]^G,F["up-guide-land"])):
            q=old["plane_coordinates"][n]
            face(n,left,right,q["point"],q["normal"],q["traction_on_model"],mat)
        x,y=a.x0,a.y; ux=a.H[:3,0]
        def xyz(q):return o.xyz(q,a.H)
        jaw=F["cross-guide"]^G
        face("fork-toe",Y^F["strike"],self.blade^F["cross-toe"],xyz([x,y,a.lug_top]),ux,-ux,F["strike"])
        for n,k,sg in (("cross-front","cross-front",1),("cross-rear","cross-rear",-1)):
            face(n,self.blade^F["cross-toe"],F[k]^jaw,xyz([x+(a.side if sg>0 else 0.),y,a.gz]),sg*ux,-sg*ux,F[k]^jaw)
        face("fork-anvil",F["fork-anvil"]^G,F["strike"]^Y,xyz([x-a.side,y,a.lug_top]),ux,ux,F["fork-anvil"]^G)
        # Contact loss measured on ACTUAL physically removed material, in the
        # very same section as the intact positive pressure face.
        for n,targ,what in (("fork-toe","cross-toe","dog"),("fork-toe","cross-toe","cross-toe"),
                             ("stop","passive-seat","passive-seat"),("cam-dog","cam-dog","dog"),
                             ("cam-stop","down-stop","down-stop"),("cross-front","cross-front","cross-guide"),
                             ("cross-rear","cross-rear","cross-guide"),("fork-anvil","fork-anvil","fork-anvil"),
                             ("fork-anvil","fork-anvil","down-stop"),("fork-anvil","fork-anvil","down-all")):
            i,g,T,_=self.tiles[n][0]; old_face=sh.union_all([z[1] for z in self.tiles[n]])
            clipped=o.tf(a.mount(h,0.,what),M)^F[targ]
            z=-.000025 if n in ("stop","fork-anvil") else .000025
            aa=(lk.polys(o.tf(clipped,np.linalg.inv(T)).slice(z))&old_face).area
            report=dict(actual_omitted_mm3=o.vol(P["mount"]-o.tf(a.mount(h,0.,what),M)),contact_remaining_mm2=aa)
            if n=="cam-stop":
                # The unmodified run4 purchase post actually occupies BOTH
                # sides of this nominal mating plane. A named-land omission
                # is not permission to pretend that material was removed.
                inside=lk.polys(o.tf(F["post"],np.linalg.inv(T)).slice(-.000025))
                outside=lk.polys(o.tf(F["post"],np.linalg.inv(T)).slice(.000025))
                exposed=(old_face-(inside&outside)).area
                assert exposed<.50 and aa>.50,(aa,exposed)
                report.update(exposed_actual_mm2=exposed,required_active_mm2=.5,
                              buried_in_post_mm2=(old_face&inside&outside).area,
                              material_common_drive_post_mm3=o.common(P["drive"],F["post"]),
                              disposition="inherited post obstruction; zero pressure allowed in every solve")
            else:assert aa<.0001,(n,what,aa)
            self.neg[n+"/"+what]=report
        r=a.r;u=vec(r["axis"]);cfg=a.ax.c
        for role,ax,n,lo,hi,ri,ro,near,far in (
                ("drive","B1",u,1.,2.24,1.48,2.12,.765,2.45),
                ("root-drive","A1",u,*cfg["ring"],cfg["ri"],cfg["ro"],cfg["ring"][0]-.22,cfg["ring"][1]+.22),
                ("slave","B2",u,1.,2.24,1.48,2.12,.765,2.45),
                ("root-slave","A2",-u,1.,2.24,.91,1.57,.765,2.45)):
            s=P[role.split("-")[-1]];eye=G if ax[0]=="A" else Y;pt=vec(r[ax])
            pp,meas=ls.bearing(role,pt,n,lo,hi,ri,ro,s,eye,.049,near,far)
            self.patches.extend(pp); self.bear[role]=meas
            assert .12<meas["bore_gap"]<.25 and min(meas["bearing_patch_areas"].values())>.5
            self.shaft[role]=ld.cyl(pt,n,lo+.08,hi-.08,ri-.24)^s
            self.eye[role]=(ld.cyl(pt,n,lo-.012,hi+.012,ro+.016)-ld.cyl(pt,n,lo-.04,hi+.04,ri-.026))^eye
        self.leg=a.src.lower_and_eyes()["leg"]
        self.anchor=self.leg.trim_by_plane([0,0,-1.],-6.3088692753588145)^Y
        self.ys={"drive":self.eye["drive"],"slave":self.eye["slave"],
                 "stop":ls.section_slit(sh.union_all([z[1] for z in self.tiles["stop"]]),self.tiles["stop"][0][2],.095)^F["carried-seat"]^Y,
                 "fork-toe":self.mask["fork-toe"],
                 "fork-anvil":ls.section_slit(sh.union_all([z[1] for z in self.tiles["fork-anvil"]]),self.tiles["fork-anvil"][0][2],.095)^F["strike"]^Y}
        # Old exact eye/thrust masks are reusable only with proven matching
        # physical eye/pin surfaces. The masks themselves are clipped anew.
        G4,fixed,key,gs,rings,_,_=jj.canonical_sources(h)
        self.key=key;self.fixed=fixed;self.rings=rings
        self.gs=gs={k:v^G for k,v in gs.items()}
        for k,m in gs.items():
            if k.startswith("root-"):
                assert o.vol(m-G4)<1e-6 and o.vol((m^G4)-G)<1e-6
        for n in ("stop","cam-stop","guide-plus","guide-minus","cross-front","cross-rear","fork-anvil"):
            gs[n+"/loaded-plane"]=self.mask[n]^G
        for role,met in self.bear.items():
            diff=max(abs(v-old["bearing_measurements"][role]["bearing_patch_areas"][k])
                     for k,v in met["bearing_patch_areas"].items())
            assert diff<.0001,(role,diff)
        self.gmarkers={n:self.eye[n] for n in ("root-drive","root-slave")}
        self.gmarkers.update({n:gs[n+"/loaded-plane"] for n in ("stop","cam-stop","guide-plus","guide-minus","cross-front","cross-rear","fork-anvil")})

    def junctions(self):
        F,G,key,src=self.F,self.G,self.key,self.gs
        @lru_cache(None)
        def shell(w):return self.fixed.minkowski_sum(md.Manifold.cube([2*w]*3,True))
        aux=(F["cross-guide"]+F["fork-anvil"]).minkowski_sum(md.Manifold.cube([.19]*3,True))
        # Independent actual saws: leave the opposite path attached, not a
        # fictional cap on all reactions that happen to carry a 'guide' label.
        cages={"post-and-parallel-core":lambda t:shell(.010+.060*t)+aux,
               "cross-guide-foot":lambda t:aux-shell(.070-.060*t)}
        for n,(p,v,l,h,ro) in self.rings.items():
            def cage(t,p=p,v=v,l=l,h=h,ro=ro):
                az=.033+.038*t
                return ld.cyl(p,v,l-az,h+az,ro+.024+.038*t)-shell(.045-.035*t)
            cages[n]=cage
        for n,make in cages.items():
            inner,outer=make(0),make(1); assert o.vol(inner-outer)<1e-7
            cut=outer-inner; ds=[q for q in (G-cut).decompose() if o.vol(q)>1e-6]
            keep=max(ds,key=lambda v:sum(o.common(k,v) for k in key))
            km=[o.common(k,keep)/o.vol(k) for k in key]
            frac={k:o.common(m,keep)/o.vol(m) for k,m in src.items()}
            assert len(ds)>=2 and min(km)>1-1e-6 and all(q<1e-7 or q>1-1e-5 for q in frac.values()),(n,km,frac)
            gone=[k for k,q in frac.items() if q<1e-7]
            if n=="cross-guide-foot":assert set(gone)=={"cross-front/loaded-plane","cross-rear/loaded-plane","fork-anvil/loaded-plane"}
            elif n=="post-and-parallel-core":
                assert all(k in gone for k in src if not k.startswith(("cross-","stop/","fork-anvil/"))) and all(frac[k]>.99999 for k in src if k.startswith(("cross-","stop/","fork-anvil/")))
            else:assert all(n+"/"+k in gone for k in ("radial","proximal-thrust","distal-head"))
            self.junc[n]=dict(removed_mm3=o.common(cut,G),pieces_mm3=list(map(o.vol,ds)),retained_key=km,
                              fraction_by_source=frac,lost=gone,sections=[jj.transfer(make(t),G,key,src) for t in (.1,.5,.9)])
        print("Physical junctions",self.h,[(k,len(v["lost"]),round(v["removed_mm3"],6)) for k,v in self.junc.items()],flush=True)

    def direct(self):
        """Re-cut old source-loaded primitive rows and qualified slits.

        For physically separable cuts test every added terminal rather than
        presuming the cross-toe always returns to the near side.
        """
        P,F,Y,G=self.P,self.F,self.Y,self.G; rows=[]
        ms={"new-rocker":P["drive"],"cam-transfer":P["drive"],"spindle-at-cam":P["drive"],
            "rocker-slave":P["slave"],"free-follower-ground-pin":P["slave"],
            "selector-throat":self.blade,"bounded-hardstop-backbone":F["down-stop"],
            "pad-root/carried":F["carried-seat"]^Y, "pad-root/fixed":F["passive-seat"]^G,
            "pad-root/buttress":F["passive-seat"]^G}
        oldP={n:o.tf(z,self.M) for n,z in self.a.src.parts(self.h).items()}
        oldF={n:o.tf(z,self.M) for n,z in self.a.src.features(self.h).items()}
        young={"new-yoke-plane"}
        wk={};pad=self.F["carried-seat"]
        for z in self.old["sections"]:
            tag=z["role"];K=vec(z["K"]);n=vec(z["n"]);e=vec(z["e"])
            if tag in young:continue # whole-fork planes completely regenerated below
            if tag.startswith("wrist/"):
                role=tag.split("/")[1];M=P[role];root=self.shaft["root-"+role];end=self.shaft[role]
                u=ld.recut(M,z,np.zeros(3),tag); assert abs(u["A"]-z["A"])<.00002
                T=lk.basis(u["K"],n,e);g=min(sh.get_parts(lk.polys(o.tf(M,np.linalg.inv(T)).slice(0))),key=lambda p:abs(p.area-u["A"]))
                tool=ls.section_slit(g,T); ds=[v for v in (M-tool).decompose() if o.vol(v)>1e-6]
                keep=max(ds,key=lambda v:o.common(root,v)); assert len(ds)==2
                # The actual proximal shoulder, radial cylinder and head masks
                # are wholly unchanged by the relief on both sides of each cut.
                r=self.a.r;pt=r["B1" if role=="drive" else "B2"];u0=vec(r["axis"])
                around=ld.cyl(pt,u0,.72,2.50,2.14)
                change=o.common(oldP[role]-M,around)+o.common(M-oldP[role],around)
                assert change<1e-7 and o.common(keep,end)<1e-7 and o.vol(root-keep)<1e-7
                wk.setdefault(role,[]).append(dict(separated_mm3=list(map(o.vol,ds)),kerf_mm3=o.common(M,tool),
                    area_mm2=u["A"],pressure_region_change_mm3=change,retained_running_mm3=o.common(keep,end)))
                u["source_kinds"]=z["source_kinds"];rows.append(u);continue
            if tag in ms:
                # These sections terminate at a named physical pad, cam, shaft
                # or blade; never replace the whole-fork slit by its nearest sliver.
                u=ld.recut(ms[tag],z,np.zeros(3),tag);assert u,(self.h,tag,K)
                if tag in ("new-rocker","cam-transfer","spindle-at-cam","pad-root/carried","pad-root/fixed","pad-root/buttress","bounded-hardstop-backbone"):
                    assert abs(u["A"]-z["A"])<.00015,(tag,u["A"],z["A"])
                rows.append(u);continue
            fork=tag.startswith("new-yoke")
            M=Y if fork else G;anchor=self.anchor if fork else o.union(self.key)
            terms=self.ys if fork else self.gmarkers
            prior=oldP["yoke"] if fork else o.union(oldF[nm] for nm in STATIC)
            T=lk.basis(K,n,e)
            po=min(sh.get_parts(lk.polys(o.tf(prior,np.linalg.inv(T)).slice(0))),key=lambda p:abs(p.area-z["A"])+np.linalg.norm(p.centroid.coords[0]))
            p=o.xyz([*po.representative_point().coords[0],0.],T)
            u=ls.cut(M,p,n,e,tag,anchor,terms)
            if not u:
                self.rejected[tag]+=1;continue
            if fork:u["terminals"]={k:(-1. if k in ("drive","slave") else 1.) for k in u["terminals"]}
            rows.append(u)
        # Extract the real torso, including the relieved A2 crank and the fork
        # strike. Each accepted planar cut disconnects the declared source.
        self.cuts["wrists"]=wk
        for role,z in wk.items():assert len(z)==4
        a=self.a;w=a.H[:3,:3]
        def path(local):return o.xyz(local,a.H)
        roi=o.tf(oldP["slave"]-P["slave"],a.U);lo,hi=o.bounds(roi)
        ylevels=np.linspace(lo[1]-.12,hi[1]+.12,12)
        sb=self.eye["slave"]; sb0=self.shaft["slave"]
        # Protect the *entire* pin and both thrust shoulders, not a point on A2.
        def pin(ax,n,l,h,ro,role):
            p=a.r[ax];return ld.cyl(p,n,l-.24,h+.24,ro+.3)^P[role]
        root=pin("A2",-w[:,2],1.,2.24,1.57,"slave");tip=pin("B2",w[:,2],1.,2.24,2.12,"slave")
        relief=[]
        for yy,tilt in itertools.product(ylevels,(-.24,0.,.24)):
            K=path([1.5,yy,5.9]);n=unit(w[:,1]+tilt*w[:,2]);T=lk.basis(K,n)
            for po in sh.get_parts(lk.polys(o.tf(P["slave"],np.linalg.inv(T)).slice(0))):
                if po.area<.05:continue
                p=o.xyz([*po.representative_point().coords[0],0.],T)
                u=ls.cut(P["slave"],p,n,T[:3,0],"A2-relieved-web",root,{"slave":tip})
                if u:relief.append(u)
        assert relief;rows+=relief
        self.stats["relief"]=dict(removed_mm3=o.vol(roi),slit_stations=len(relief),
                                   areas_mm2=[v["A"] for v in relief])
        strike=ls.owner_slabs(Y,path([self.a.start,[a.x0-a.side*.5,a.y,a.lug_top-a.bite*.46]]),
                  "cross-strike-root",self.anchor,self.ys,fracs=(.08,.22,.35,.47,.59,.72,.86),tilts=(0.,-.24,.24))
        for z in strike:z["terminals"]={k:(-1. if k in ("drive","slave") else 1.) for k in z["terminals"]}
        rows+=strike
        # Returning cheeks, rear tie and keyed foot: keep only true separating
        # slits. Also test the possibly multi-contour rail junction above.
        gl=[];x,y,d=self.a.x0,self.a.y,self.a.side
        trails=[[[x+d+.43,y, self.a.gt-.5],[x+d+.42,y,self.a.gz+.6],[-2.90,-11.55,11.44]],
                [[x-.52,y+.5,self.a.gt-.6],[x-.52,y-.5,self.a.gz+.55],[x-.52,y-1.60,self.a.gz+1.]],
                [[x-.55,y-1.60,self.a.gz+1.],[x+d+.52,y-1.60,self.a.gz+1.],[x+d+.52,y,self.a.gz+1.]],
                [[x-.50,y,self.a.gz+1.5],[x-.50,y-1.60,self.a.gz+1.5]],
                [[x+d+.5,y-1.60,self.a.gz+1.5],[x+d+.5,y+.2,self.a.gz+1.5]]]
        for trail in trails:gl+=ls.owner_slabs(G,path(trail),"cross-receiver",o.union(self.key),self.gmarkers)
        rows+=gl
        # Backstop loads go directly to ground (not to the sliding blade).
        # Saw between lug top and the start of its keyed bridge; this opens
        # exactly the counterface while the original passive and dog stay.
        anvil=[]
        for zz in np.linspace(a.lug_top+.069,a.gz-.034,7):
            p=path([x-1.5*d,y,zz]);q=ls.cut(G,p,w[:,2],w[:,0],"opposed-anvil-root",o.union(self.key),self.gmarkers)
            assert q and q["terminals"]=={"fork-anvil":1.},(zz,q)
            anvil.append(q)
        rows+=anvil
        print("Fresh separating slits",self.h,"old seeds inapplicable",self.rejected,"strike",len(strike),"guide",len(gl),"relief",len(relief),flush=True)
        return rows

    def whole_fork(self):
        M=self.Y;terms={"leg":self.anchor,**self.ys}
        dirs=[v for v in itertools.product((-1,0,1),repeat=3) if any(v) and next(a for a in v if a)!=-1]
        dirs += [[1,.22,-.16],[1,-.38,.22],[.72,-.16,.65],[.40,.75,.30],[.10,.86,-.38],[-.35,.17,1.],[.22,.10,1.],[.46,-.22,1.]]
        dirs += [self.a.H[:3,2],self.a.H[:3,1]]
        comp=[];one=[]
        for direction in dirs:
            n=unit(direction);T=lk.secframe([0,0,0],n);e,v=T[:3,:2].T; Z=o.tf(M,np.linalg.inv(T))
            rng={k:(float(t.min()),float(t.max())) for k,q in terms.items() for t in [o.vv(q)@n]}
            stops=sorted(set(x for r in rng.values() for x in r))
            for lo,hi in zip(stops,stops[1:]):
                if hi-lo<.025:continue
                for x in np.linspace(lo+.011,hi-.011,max(1,int(np.ceil((hi-lo)/.33)))+1):
                    sg={k:(-1 if l>x+.009 else 1 if h<x-.009 else 0) for k,(l,h) in rng.items()}
                    if 0 in sg.values():continue
                    lab={k:(-1. if k in ("drive","slave") else 1.) for k in self.ys if sg[k]!=sg["leg"]}
                    if not lab:continue
                    p=lk.polys(Z.slice(x));gs=[g for g in sh.get_parts(p) if g.area>1e-10]
                    if not gs or p.area<.01:continue
                    ctr=p.centroid;K=o.xyz([ctr.x,ctr.y,x],T);shape=sh.affinity.translate(p,-ctr.x,-ctr.y);Q=[]
                    for t in np.arange(12)*np.pi/12:
                        u=np.cos(t)*e+np.sin(t)*v;f=np.cross(n,u)
                        g=sh.affinity.affine_transform(shape,[u@e,u@v,f@e,f@v,0.,0.])
                        aa=g&lk.rect(-100,0,100,100);bb=g&lk.rect(-100,-100,100,0)
                        Q.append(dict(u=u,Q_abs=aa.area*aa.centroid.y-bb.area*bb.centroid.y))
                    comp.append(dict(K=K,n=n,A=p.area,components=len(gs),terminals=lab,Q=Q))
                    if len(gs)==1:
                        z=lk.section(M,o.xyz([*p.representative_point().coords[0],x],T),n,e)
                        one.append(withterm(z,"new-yoke-plane",lab))
        return comp,one

    def blade_sections(self):
        # Measured actual constant-x faces are subdivided on the SAME
        # uniform-pressure tiles as the LP. At each transverse station retain
        # just their polygon below the cut, including its true first moment.
        a=self.a;axis=a.H[:3,2];e=a.H[:3,0]
        h0=a.lug_top-a.bite;top=a.gt+.10;out=[]
        for level in sorted(set([*np.linspace(h0+.025,top,29),a.lug_top+.001,a.gz-.001,a.gt-.001])):
            p=o.xyz([a.x0+a.side*.5,a.y,level],a.H);s=lk.section(self.F["cross-toe"],p,axis,e)
            parts={}
            for n,sign in (("fork-toe",-1.),("cross-front",1.),("cross-rear",1.)):
                for i,g,T,force in self.tiles[n]:
                    # Intersect the actual planar tile with z<=level using a
                    # half-space polygon. In-plane z is affine in tile coords.
                    n2=T[:3,:2].T@axis;v=np.array([-n2[1],n2[0]])
                    pt=n2*(axis@(p-T[:3,3]))/(n2@n2)
                    clip=sh.Polygon([pt+v*80,pt-v*80,pt-v*80-n2*80,pt+v*80-n2*80])
                    sub=g&clip
                    if sub.area<1e-8:continue
                    f=sign*force*sub.area;pos=o.xyz([*sub.centroid.coords[0],0.],T)
                    parts[str(i)]=np.r_[f,np.cross(pos-lk.J["W"],f)]
            out.append(dict(section=s,wrenches=parts,z=level))
        return out

    def build(self):
        self.junctions(); rows=self.direct();comp,one=self.whole_fork();rows+=one
        return dict(tag=TAG,hand=self.h,route=self.a.r,patches=self.patches,sections=rows,compound=comp,
                    blade_sections=self.blade_sections(),junctions=self.junc,physical_controls=self.neg,
                    wrist_cuts=self.cuts["wrists"],source_section_stats=self.stats,inapplicable_old_cuts=dict(self.rejected),
                    minimum_effective_face_mm2={n:.5 for n in planes},bearing=self.bear,faces=self.faces,
                    section_classes=dict(Counter(v["role"] for v in rows)),key_band_mm3=list(map(o.vol,self.key)),
                    baseline_sections_sha=o.sha(W4/"F7-qualified"/self.h/"sections.json"),
                    baseline_junction_sha=o.sha(W4/"F7-final"/self.h/"junction.json"))


def system(s):
    partial=[z for z in s["sections"] if "source_kinds" in z]
    ss=dict(s,sections=[z for z in s["sections"] if "source_kinds" not in z])
    pp,E,C,L,_=ff.matrices(dict(fourbar=s["route"]),ss)
    n=len(pp);aux=E.shape[1]-n; PC=vec([v["wrench"] for v in pp]);u=unit(s["route"]["axis"])
    role=np.array([v["role"] for v in pp]);mask=np.array([v["role"]+"/"+v["kind"] for v in pp])
    for k,at in zip(("drive","slave","root-drive","root-slave"),("B1","B2","A1","A2")):
        j=role==k;mom=PC[j,3:]+np.cross(lk.J["W"]-s["route"][at],PC[j,:3]);PC[j,3:]-=(mom@u)[:,None]*u
    j=np.flatnonzero(role=="fork-toe");both=np.flatnonzero(np.isin(role,("fork-toe","fork-anvil")))
    E[:6,both]=-PC[both].T
    # Equal/opposite force and full moment on tooth vs yoke. Two independent
    # moments + one force suffice only because ALL three normals are parallel.
    # No axial contact, axial clamp, spring torque, or ghost return.
    ux=unit(PC[j[0],:3]);T=lk.secframe(lk.J["W"],ux)
    v=PC*((role=="cross-front").astype(float)+(role=="cross-rear")-(role=="fork-toe"))[:,None]
    assert np.max(np.abs(np.cross(v[:,:3],ux)))<1e-10 and np.max(np.abs(v[:,3:]@ux))<1e-10
    a=np.vstack([v[:,:3]@ux,v[:,3:]@T[:3,0],v[:,3:]@T[:3,1]])
    E=np.vstack((E,np.c_[a,np.zeros((3,aux))]))
    nc=[];nl=[]
    def add(d,name):
        nc.append(np.c_[d,np.zeros((len(d),aux))]);nl.extend([name]*len(d))
    for i,z in enumerate(partial):
        x=z["source_kinds"];vs=PC*np.isin(mask,[x["role"]+"/"+k for k in x["kinds"]])[:,None]
        d=lk.moment_der(z,vs);add(np.vstack([d,-d]),"section/source-split-wrist/"+x["role"]+"/"+str(i))
    for n0,b in s["junctions"].items():
        for i,z in enumerate(b["sections"]):
            vs=PC*np.isin(mask,z["free_source_kinds"])[:,None];f=vs[:,:3];mom=vs[:,3:]+np.cross(lk.J["W"]-z["centroid"],f)
            uu=vec(z["axis"]);fn=uu@f.T/z["cut_face_mm2"];mn=(uu@mom.T)/vec(z["upper_arm_integral_mm3"])[:,None]
            add(np.vstack([fn,-fn,mn,-mn]),"net-traction/ground-"+n0+"/"+str(i))
    for i,z in enumerate(s["blade_sections"]):
        vs=np.zeros_like(PC)
        for j,w in z["wrenches"].items():vs[int(j)]=w
        d=lk.moment_der(z["section"],vs);add(np.vstack([d,-d]),"section/transverse-tooth/"+str(i))
    for i,z in enumerate(s.get("source_split_old_fork",[])):
        vs=PC*np.array([z["terminals"].get(k,0.) for k in role])[:,None]
        for j,w in z["partial_strike"].items():vs[int(j)]=w
        sec=z["section"]
        if "xy" in sec:d=lk.moment_der(sec,vs)
        else:
            f=vs[:,:3];mom=vs[:,3:]+np.cross(lk.J["W"]-sec["K"],f)
            d=np.array([f@sec["n"]/sec["A"],*[mom@q["u"]/q["Q_abs"] for q in sec["Q"]]])
        add(np.vstack([d,-d]),"section/old-fork-partial-strike/"+str(i))
    C=np.vstack([C,*nc]);L=np.r_[L,np.array(nl)]
    area=[]
    for k in sides:
        for kind in ("radial","proximal-thrust","distal-head"):
            ix=np.flatnonzero(mask==k+"/"+kind);aa=vec([pp[i]["area"] for i in ix]);assert sum(aa)>.5
            for i in ix:
                row=np.zeros(E.shape[1]);row[ix]=aa;row[i]-=.50;area.append(row)
    m=len(area);E=np.block([[E,np.zeros((len(E),m))],[np.array(area),-np.eye(m)]])
    return pp,E,np.c_[C,np.zeros((len(C),m))],L


def qualify(h):
    """Specifically falsify a cosmetic strike. Keep original plane stations
    even when the new finite pressure patch straddles the original cut.
    """
    b=Bench(h);a=b.a;Y=b.Y;Y4=o.tf(a.src.parts(h)["yoke"],b.M)
    base=OUT/h/"sections.json";s=o.read(base)
    assert [v["role"] for v in b.patches]==[v["role"] for v in s["patches"]]
    d=max(abs(vec(p["wrench"])-q["wrench"]).max() for p,q in zip(b.patches,s["patches"]))
    assert d<.00001
    # Re-open the actual shipping adapter, not just annotated solids.
    actual=o.tf(a.mount(h,0.),b.M)
    esc={k:o.vol(m-actual) for k,m in b.gs.items()}
    assert max(esc.values())<.000001,(h,esc)
    src={"fork-toe/loaded-plane":b.ys["fork-toe"],"fork-anvil/loaded-plane":b.ys["fork-anvil"],"stop/loaded-plane":b.ys["stop"],
         "drive/all":b.ys["drive"],"slave/all":b.ys["slave"]}
    def cage(w):return Y4.minkowski_sum(md.Manifold.cube([2*w]*3,True))
    inner,outer=cage(.010),cage(.070);saw=outer-inner
    rough=[v for v in (Y-saw).decompose() if o.vol(v)>1e-6]
    rough_note=dict(pieces_mm3=list(map(o.vol,rough)),removed_mm3=o.common(Y,saw),
                    accepted_as_two_piece_sever=len(rough)==2,
                    reason="conformal cage shell also releases a small non-load-bearing sliver; use the two-piece planar saw below")
    lost=["fork-toe/loaded-plane","fork-anvil/loaded-plane"]
    gauges=[jj.transfer(cage(t),Y,[b.anchor],src) for t in (.016,.04,.064)]
    assert all(set(z["free_source_kinds"])==set(lost) for z in gauges)
    # Between the highest actual crown bond and the first applied pressure
    # there is a positive, finite axial interval. Slit physical sections there.
    strike=a.stock()["strike"];axis=a.H[:3,2];e=a.H[:3,0]
    high=max(o.vv(strike^Y4)@axis);low=min(min(o.vv(b.ys[k])@axis) for k in ("fork-toe","fork-anvil"))
    zs=np.linspace(high+.032,low-.032,7);assert min(zs)>high and max(zs)<low
    orig=a.H[:3,3]@axis
    add=[]
    for z in zs:
        p=o.xyz([a.x0-.8,a.y,z-orig],a.H)
        q=ls.cut(Y,p,axis,e,"cross-strike-root",b.anchor,b.ys)
        assert q and q["terminals"]=={"fork-toe":1.,"fork-anvil":1.},(z,q is None)
        add.append(q)
    m=add[len(add)//2];T0=lk.basis(m["K"],m["n"],m["e"])
    po=min(sh.get_parts(lk.polys(o.tf(Y,np.linalg.inv(T0)).slice(0))),key=lambda p:abs(p.area-m["A"]))
    saw=ls.section_slit(po,T0);bits=[v for v in (Y-saw).decompose() if o.vol(v)>1e-6]
    keep=max(bits,key=lambda v:o.common(v,b.anchor))
    survive={k:o.common(keep,m)/o.vol(m) for k,m in src.items()}
    assert len(bits)==2 and [k for k,q in survive.items() if q<1e-7]==lost and o.vol(b.anchor-keep)<1e-7
    assert min(q for k,q in survive.items() if k not in lost)>1-1e-7
    j=dict(removed_mm3=o.common(Y,saw),pieces_mm3=list(map(o.vol,bits)),fraction_by_source=survive,
           retained_key=[o.common(keep,b.anchor)/o.vol(b.anchor)],lost=lost,sections=gauges,rejected_shell=rough_note,
           scope="whole real strike separated from lower fork; original J2, passive pad and both eyes retained")
    # The seven old pad seed planes which ceased isolating a terminal on
    # the complete assembly are retained as a conservative check on the
    # old key/stop branch with the dedicated new cross receiver absent.
    # The independent cross-foot / old key cages above take the new branch.
    orig_s=s["sections"];seeds=[]
    for v in b.old["sections"]:
        if v["role"]!="installed-fixed-pad":continue
        if any(q["role"]==v["role"] and np.linalg.norm(vec(q["K"])-v["K"])<1.e-5 for q in orig_s):continue
        assert v["terminals"]=={"stop":1.}
        oldG=o.union(o.tf(a.src.features(h)[n],b.M) for n in STATIC)
        q=ld.recut(oldG,v,np.zeros(3),"original-passive-branch")
        assert q and abs(q["A"]-v["A"])<.00005
        seeds.append(q)
    # Re-cut all original whole-fork planes. Integrate exactly the portion
    # of each real strike pressure tile on the free side, including moment.
    extra=[]
    for v in b.old["compound"]:
        n=vec(v["n"]);x=v["whole_plane_offset"];T=lk.secframe([0,0,0],n);e0,e1=T[:3,:2].T
        g=lk.polys(o.tf(Y,np.linalg.inv(T)).slice(x));ctr=g.centroid
        K=o.xyz([ctr.x,ctr.y,x],T);shape=sh.affinity.translate(g,-ctr.x,-ctr.y);Q=[]
        for q in v["Q"]:
            u=vec(q["u"]);w=np.cross(n,u)
            p=sh.affinity.affine_transform(shape,[u@e0,u@e1,w@e0,w@e1,0.,0.])
            aa=p&lk.rect(-100,0,100,100);bb=p&lk.rect(-100,-100,100,0)
            Q.append(dict(u=u,Q_abs=aa.area*aa.centroid.y-bb.area*bb.centroid.y))
        sec=dict(K=K,n=n,A=g.area,Q=Q);partial={}
        anchor_high=v["protected_extents"]["leg"][0]>x
        for i,p,A,force in b.tiles["fork-toe"]+b.tiles["fork-anvil"]:
            f2=A[:3,:2].T@n;rhs=x-n@A[:3,3];norm=np.linalg.norm(f2)
            signed=(np.asarray(p.exterior.coords)@f2-rhs)*(-1 if anchor_high else 1)
            if signed.min()>=-1e-10:sub=p
            elif signed.max()<=1e-10:sub=sh.Polygon()
            else:
                pt=f2*rhs/(norm*norm);perp=np.array([-f2[1],f2[0]])/norm*120
                side=f2/norm*(-120 if anchor_high else 120)
                sub=p&sh.Polygon([pt+perp,pt-perp,pt-perp+side,pt+perp+side])
            if sub.area>1e-8:
                f=force*sub.area;pos=o.xyz([*sub.centroid.coords[0],0.],A)
                partial[str(i)]=np.r_[f,np.cross(pos-lk.J["W"],f)]
        row=dict(section=sec,terminals=v["terminals"],partial_strike=partial)
        extra.append(row)
        if len(list(sh.get_parts(g)))==1:
            q=lk.section(Y,o.xyz([*g.representative_point().coords[0],x],T),n,e0)
            extra.append(dict(row,section=q))
    o.put(OUT/h/"qualification.json",dict(source_sections_sha=o.sha(base),adapter_sha=o.sha(OUT/"adapter.py"),
          original_old_fork_planes=len(b.old["compound"]),split_actual_sections=extra,new_strike_slits=add,
          new_strike_cage=j,retained_original_passive_branch=seeds,updated_physical_controls=b.neg,
          source_wrench_max_change=d,actual_terminal_escape_from_whole_mm3=esc))
    print("NEGATIVE CONTROL OK",h,"closed strike removal loses only",lost,"7 strike-only slits mm2",[round(q["A"],4) for q in add],
          "all original fork planes restored",len(b.old["compound"]),"original passive branch checks",len(seeds),flush=True)


def solve(h, probe=False, exposed=False):
    sourcefile=OUT/h/"sections.json";s=o.read(sourcefile)
    qual=OUT/h/"qualification.json"
    if not probe or qual.is_file():
        q=o.read(qual);assert q["source_sections_sha"]==o.sha(sourcefile) and q["adapter_sha"]==o.sha(OUT/"adapter.py")
        s["sections"]+=q["new_strike_slits"]+q["retained_original_passive_branch"]
        s["junctions"]["strike-crown"]=q["new_strike_cage"]
        s["source_split_old_fork"]=q["split_actual_sections"]
    pp,E,C,L=system(s)
    baseline=o.read(W4/"F7-final"/h/"loads.json")["signed_families"]
    rejected=OUT/h/"loads.json";audit=OUT/h/"contact-audit.json"
    caproles=["cam-stop"]
    if exposed:
        physical=o.read(audit)
        assert physical["section_sha"]==o.sha(sourcefile) and physical["adapter_sha"]==o.sha(OUT/"adapter.py")
        assert physical["nominal_loads_sha"]==o.sha(rejected) and not physical["independent_released_mesh_motion"]
        caproles=physical["cap_roles"]
    blocked=[i for i,z in enumerate(pp) if z["role"] in caproles]
    assert s["physical_controls"]["cam-stop/down-stop"]["exposed_actual_mm2"]<.50
    lp=ff.CheckedLP(E,C,L,cap=blocked)
    if probe:
        for k in ("current-CAD-end/contact","finite-flat","donor-end/obstruction"):
            b=baseline["W"+h+"|"+k];v,z=lp.solve(vec(b["wrench"]),True)
            print("same-run4-wrench",h,k,v,z.get("residual"),ff.detail(pp,L,z,vec(b["wrench"]),b["source_id"]).get("peak"),flush=True)
        return
    rows={};values={};favour=("level","deployed","finite-flat")
    for k,data in ff.banks():
        if not k.startswith("W"+h+"|"):continue
        vs=[];bad=[]
        for raw in data:
            v,z=lp.solve(raw[-6:])
            if not np.isfinite(v) and len(bad)<2:bad.append(dict(row=raw,diagnosis=z))
            vs.append(v)
        V=values[k]=np.array(vs);ix=np.flatnonzero(np.isfinite(V));row=dict(rows=len(V),nonfinite=len(V)-len(ix),examples=bad)
        if len(ix):
            at=ix[V[ix].argmax()];rec=data[at];v,z=lp.solve(rec[-6:],True)
            row.update(ff.detail(pp,L,z,rec[-6:],rec[:-6]))
        rows[k]=row
        print("W5",h,k,len(V),"nonfinite",row["nonfinite"],"peak",row.get("upper_MPa"),row.get("peak"),flush=True)
    best=max((r["upper_MPa"],k) for k,r in rows.items() if "upper_MPa" in r and k.split("|")[1] in favour)[1]
    cur="W"+h+"|current-CAD-end/contact"
    groups={"original-passive-off":["stop"],"full-dog-off":["cam-dog","fork-toe","cross-front","cross-rear"],
            "cross-toe-off":["fork-toe","cross-front","cross-rear"],"new-anvil-off":["fork-anvil"],
            "all-new-fork-faces-off":["fork-anvil","fork-toe","cross-front","cross-rear"],
            "actual-down-stop-off":["cam-stop","fork-anvil"],"actual-down-all-off":["cam-stop","fork-anvil","stop"]}
    gs={k:[i for i,z in enumerate(pp) if z["role"] in roles] for k,roles in groups.items()}
    for k,v in s["junctions"].items():
        gs["physical-"+k]=[i for i,z in enumerate(pp) if z["role"]+"/"+z["kind"] in v["lost"]]
    for k in ("drive","slave"):
        gs["physical-"+k+"-wrist"]=[i for i,z in enumerate(pp) if z["role"]==k and z["kind"] in ("radial","distal-head")]
    first=o.read(OUT/"first-shoe"/h/"loads.json")["signed_families"]
    probes={"favorable":rows[best],"current":rows[cur],"run4-critical-current":baseline[cur],
            "first-shoe-critical-current":first[cur],
            "run4-finite-flat":baseline["W"+h+"|finite-flat"]}
    controls={}
    for cap,idx in gs.items():
        test=ff.CheckedLP(E,C,L,cap=sorted(set(idx+blocked)));controls[cap]={}
        for name,src in probes.items():
            w=vec(src["wrench"]);v,z=test.solve(w,True);o0=ff.detail(pp,L,z,w,src["source_id"])
            controls[cap][name]={k:v for k,v in o0.items() if k not in ("sectors","dual","by_surface","stress_peaks_MPa")}
    vv=OUT/h/("all-signed-rows-exposed.npz" if exposed else "all-signed-rows.npz")
    with vv.open("xb") as f:np.savez_compressed(f,**values)
    out=dict(tag=TAG,hand=h,sections_sha=o.sha(sourcefile),qualification_sha=o.sha(qual),pressure_bank_sha=o.sha(M85/"load_inputs/receipt.json"),
             pressure_columns=len(pp),nonreacting_area_slacks=E.shape[1]-len(pp),inequalities=len(C),equations=len(E),
             total=sum(len(v) for v in values.values()),nonfinite=sum(v["nonfinite"] for v in rows.values()),
             zero_capped_pressure_columns_for_buried_hard_land=[i for i,z in enumerate(pp) if z["role"]=="cam-stop"],
             zero_capped_pressure_roles=caproles,all_zero_capped_pressure_columns=blocked,
             rows_sha=o.sha(vv),signed_families=rows,physical_same_wrench_controls=controls,solver_max_KKT_residual=lp.lp.margin,
             signed_force_moment_order="Fx Fy Fz N; Mx My Mz about original W J2 in N mm, each hand in its canonical solve frame",
             boundary="Actual DOWN seated CAD, two keyed rail bands, four free journal axes, unilateral finite patches, no spring/foreign reaction or installation approval")
    if exposed:
        out.update(actual_contact_audit_sha=o.sha(audit),nominal_rejected_loads_sha=o.sha(rejected),
                   boundary="Diagnostic signed stresses on remaining real seated reaction sources only. The issued assembly still interferes and the slider does not separate at full release; no operational pass.")
    o.put(OUT/h/("loads-exposed.json" if exposed else "loads.json"),out)
    print("NEGATIVE CONTROL",h,"old critical with cross-toe physically absent",controls["cross-toe-off"]["run4-critical-current"],flush=True)


if __name__=="__main__":
    h,stage=sys.argv[1:];assert h in ("R","L")
    if stage=="measure":
        b=Bench(h);s=b.build();o.put(OUT/h/"sections.json",s)
        print("W5 metrology",h,len(s["sections"]),len(s["compound"]),s["section_classes"],flush=True)
    elif stage=="qualify":qualify(h)
    elif stage in ("probe","solve","exposed"):solve(h,stage=="probe",stage=="exposed")
    else:raise SystemExit("use R|L measure|qualify|probe|solve|exposed")
