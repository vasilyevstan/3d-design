"""Prepare independent inspection targets for a four-main Blender rig, FS mm."""
import sys
from option_a_four import *
from option_a_installed import axes


def build(k, filename=None, source_book=None):
    dest=k.out/"inspection"
    issued=read(k.out/"issued.json"); lk=read(k.out/"locks.json")
    ax,source,digest=axes(); limits=read(SRC/"pitch-motion.json")
    assets=k.assets.copy(); group={}; station={}
    locks=lk["stroke_solids"]
    for g,r in k.R.items():
        u,h=g; F=MIR[h];D=F[:3,:3]
        # Reflections act on joint origins as polar vectors, but on a rotation axis
        # as an axial vector. W's route is already handed; don't reflect it twice.
        K=D if u=="B" else np.eye(3);s=np.linalg.det(K);a=s*K@np.asarray(r["axis"]);a/=np.linalg.norm(a)
        A,B,C,H=[K@r[n] for n in ("A1","B1","A2","B2")]
        j,axles=ax[u];normal=np.linalg.det(D)*D
        group[g]=dict(A1=A,B1=B,A2=C,B2=H,axis=a,angle=r["angle"],J2=D@j,J2axis=normal@limits["canonical_pitch_axis"],
                      axles={n:D@v for n,v in axles.items()},spin_axis=normal@[0.,1.,0.],pitch_limits=limits["range_deg"][u])
        states=[]
        for i in range(5):
            name=(k.rows[g+":mount"]["n"] if i==0 else k.rows[g+":mount"]["released"]["n"] if i==4 else g+f" release {i}/4")
            row=locks[g+" "+str(i*.25)]["mount"]
            if name not in assets:assets[name]=row
            ref=source_mesh(*assets[name]);cmp=k.ap[u].mount(h,i*.25)
            assert vol(ref-cmp)+vol(cmp-ref)<.00004
            states.append(name)
        assert len(set(states))==5
        station[g]=states
    door={}
    for lab,z in k.doors.items():
        F=np.array(z["transforms"]["flight"]);H=F[:3,:3];m=z["motion"]
        door[lab]=dict(asset="B-"+z["id"],T=F,axis_origin=xyz(m["axis"],F),axis=np.linalg.det(H)*H@m["direction"],
                       angle=m["opening_deg"],fixed=not z["role"].startswith("moving"))
    fixed={};display=np.asarray(read(SRC/"tip.json")["display"])
    for n,z in k.frozen.items():
        key="fixed A: "+n; assets[key]=[z["path"],z["sha256"]];fixed[key]=dict(asset=key,T=I)
    def case(name,values,fore,aft):
        opts={};rows=[]
        for g,v in values.items():
            u,h=g;t,ph,sp,gidx=v;phase={n:float(sp*(int(n[-1])+1)) for n in ax[u][1]}
            opts[g]=dict(crank=t,pitch_deg=ph,**{n+"_spin_deg":f for n,f in phase.items()},release_station=gidx)
            J,xx=ax[u]
            for n in k.P[g]:
                lab=g+":"+n;entry=k.rows[lab];N=k.motion_matrix(lab,t);A=np.asarray(entry["T"]);key=entry["n"]
                if n=="mount":
                    key=station[g][gidx];M=I
                elif n in ("truck","retainer","keypin") or n in xx:
                    Q=rot(J,limits["canonical_pitch_axis"],ph)
                    if n in xx:Q=Q@rot(xx[n],[0,1,0],phase[n])
                    M=N@MIR[h]@Q@MIR[h]@A
                else:M=N@A
                rows.append(dict(owner=lab,asset=key,M=M))
        doors={}
        for n,z in k.doors.items():
            hand=z["hand"];fr=fore[hand] if "fore-" in n else aft[hand] if "aft-" in n else 0.
            if not door[n]["fixed"]:doors[n]=fr
            rows.append(dict(owner=n,asset=door[n]["asset"],M=k.door_matrix(n,fr,1.)))
        return dict(name=name,commands=opts,doors=doors,objects=rows)
    common=lambda v:{g:v for g in k.P}
    both=lambda x:{h:x for h in "RL"}
    cases=[
        case("DOWN display",common([0.,0.,0.,0]),both(1.),both(0.)),
        case("FLIGHT display",common([1.,0.,0.,0]),both(0.),both(0.)),
        case("Shared transit",common([.5,0.,0.,4]),both(1.),both(1.)),
        case("B front at the fore flight skin",common([1.,45.,0.,0])|{g:[1.,0.,0.,0] for g in ("WR","WL")},both(0.),both(0.)),
        case("B rear at the aft down leaf",common([0.,45.,29.,0])|{g:[0.,0.,0.,0] for g in ("WR","WL")},both(1.),both(0.)),
        case("Crossed clocks",{"WR":[.137,17.5,87.,1],"WL":[.927,-3.44,12.3,3],"BR":[1/3,95.,-67.,2],"BL":[.625,-3.44,87.,4]},
             {"R":.25,"L":.875},{"R":.73,"L":.11}),
        case("Different releases",{"WR":[.123,-3.,11.,2],"WL":[.875,3.8,53.,4],"BR":[.875,-3.44,87.,1],"BL":[1/7,45.,85.,3]},
             {"R":5/12,"L":.968},{"R":.9,"L":1/9}),
        case("Opposed endpoints",{"WR":[1.,0.,19.,3],"WL":[0.,0.,90.,1],"BR":[0.,0.,12.,4],"BL":[1.,75.,0.,2]},
             {"R":1.,"L":0.},{"R":0.,"L":1.}),
        case("W drive / B front transit",common([0.,0.,0.,4])|{g:[1/3,-3.44,87.,2] for g in ("BR","BL")},both(1.),both(1.)),
    ]
    motion=read(k.out/"motion.json");matched=read(k.out/"matched-travel.json");extra=[]
    def comparison(name,key1,key2,case0,asset,val):
        nm="actual common "+name;assets[nm]=asset
        extra.append(dict(name=name,rows=[next(z for z in case0 if z["owner"]==key1),
                                          next(z for z in case0 if z["owner"]==key2),
                                          dict(owner="intersection",asset=nm,M=I)],common_mm3=val))
    for h in "RL":
        ev=matched["endpoint_certificates"][h+" fore FLIGHT"]
        comparison("Fore skin "+h,ev["wheel"],ev["leaf"],cases[3]["objects"],ev["witness"],ev["current"]["common_mm3"])
    for cat,q in motion["witness"].items():
        a,b=q["label"].split(" / ");cmd=q["hit_pose"]
        rr=k.placements(*cmd);by={z["id"]:n for n,z in k.doors.items()}
        row=[dict(owner=by.get(z["owner"],z["owner"]),asset=z["n"],M=z["M"]) for z in rr]
        comparison(cat,a,b,row,q["solid"],q["peak_mm3"])
    # Show the actual incomplete excursions: removed owner and colliding hard
    # stock at zero offset, not a fictional free demonstration.
    for g in ("WR","BR","WL","BL"):
        tag=g+"/DOWN/LC1";q=lk["cases"][tag];pose=q["trace"][0]
        # Show the largest measured zero-excursion *host* contact, not
        # necessarily the largest contact between parts on a later WB4 rig.
        hh=[x for x in pose["unintended"] if x.endswith(" opened host")]
        label=max(hh,key=pose["unintended"].get)
        a,b=label.split(" / ");assert b.endswith(" opened host")
        key=g+" minus actual DOWN stops";assets[key]=lk["suppressed_solids"][tag]
        h=b[0];m=k.part(a,0.);host=k.host(h);info=k.hosts[h]["opened"]
        hk=h+" opened host";assets[hk]=[info["path"],info["sha256"]]
        inter=m^host;value=vol(inter);assert abs(value-pose["unintended"][label])<.00001
        cut="zero-excursion "+g;assets[cut]=archive(k.out/"witness"/(g+"-zero-excursion.npz"),inter)
        e=next(z for z in cases[0]["objects"] if z["owner"]==a)
        extra.append(dict(name=g+" LC1 suppressed",rows=[e,dict(owner=hk,asset=hk,M=I),dict(owner="suppressed ground",asset=key,M=I),
            dict(owner="intersection",asset=cut,M=I)],common_mm3=value,command="DOWN, 0° overtravel; non-stop material at the release origin"))
    src=source_book or OLD/"inspection/A380-five-unit-OptionA-correction-HOLD.blend"
    assert sha(src)==read(src.parent/"reopened.json")["sha256"]
    put(dest/"native-index.json",dict(issued_sha=sha(k.out/"issued.json"),locks_sha=sha(k.out/"locks.json"),travel_sha=sha(k.out/"matched-travel.json"),
        fork_axes=[source,digest],assets=assets,groups=group,mount_stations=station,doors=door,fixed=fixed,main_rows=k.rows,
        checks=cases,inspection_only=extra,display=display,source_book=[str(src),sha(src)],
        **({"filename":filename} if filename else {}),
        scope="One four-main rig, FS mm. A native stand/socket/wall as original assets, no nose issued. Independent crank, allowed J2, separate rotors, independent leaves; native selects exact whole release states; adapter covers intermediate fractions."))
    print("NATIVE TARGETS",len(k.rows),"main owners;",len(door),"doors;",len(cases),"actual command sets;",len(extra),"counterfactual/witness scenes",
          "unchanged A stand, socket, wall.",flush=True)


if __name__=="__main__":build(Four(sys.argv[1]))
