"""Export current signed-FS material and its two display poses for CG work.

python -B gear_cg_inventory.py FIVE_DIR COUPLED VERIFIED OUT
No total CG, slicer or stand geometry. Missing wing closures are NOT zero-mass
parts; no earlier liner, protected skin outline or B leaf substitutes for them.
"""
import sys
from pathlib import Path

import numpy as np

from gear_registered_five import I,check,put,read,sha
from f9_pair import Fixture
from n66_registered_drawer import allof,box,bounds,glass,hit,load,mv,tf,topo,turn,volume,Y


def properties(m):
    p=m.to_mesh64();v=np.asarray(p.vert_properties)[:,:3]
    o=(v.min(0)+v.max(0))/2;v=v-o;v=v[p.tri_verts]
    det=np.einsum("ni,ni->n",v[:,0],np.cross(v[:,1],v[:,2]))
    vol=det.sum()/6;cg=o+np.sum((v.sum(1)/4)*det[:,None],axis=0)/det.sum()
    if vol<=0 or abs(vol-volume(m))>1.e-6:raise ValueError("signed tetrahedra do not reproduce the solid")
    return dict(volume_mm3=vol,centroid_fs_mm=cg,components=topo(m))


def run(five,root,verified,out):
    out.mkdir(exist_ok=False,parents=True);(out/"stock").mkdir()
    f=five/"article.json";article=read(f);m,n=[check(*a) for a in article["sources"]]
    mains,nose=read(m),read(n);read5=lambda k:load([five/article["meshes"][k][0],article["meshes"][k][1]])
    readN=lambda k:load([n.parent/nose["assets"][k][0],nose["assets"][k][1]])
    dspec=Path(__file__).resolve().parents[1]/"diagnostics/stand-roof-cad/installation/stand.json"
    display=np.asarray(read(dspec)["display_matrix"])
    assets={};modes={};raws={};roots={};sources={"article":[str(f),sha(f)],"mains":[str(m),sha(m)],"nose":[str(n),sha(n)],
        "display_matrix_source":[str(dspec),sha(dspec)]}
    def store(name,solid):
        if name in assets:return name
        h=out/"stock"/(name+".npz");v=solid.to_mesh64()
        with h.open("xb") as file:np.savez_compressed(file,v=v.vert_properties[:,:3],f=v.tri_verts)
        p=[str(h.relative_to(out)),sha(h)];assets[name]=dict(mesh=p,**properties(load([h,p[1]])))
        return name
    for mode in ("FLIGHT","DOWN_AIR"):
        sc=article["scenes"]["01 Flight" if mode=="FLIGHT" else "05 Ground after return"]
        rows={};modes[mode]=rows
        for z in sc:
            owner=z["owner"];k=z["mesh"]
            if owner.startswith("shared"):continue
            if mode=="DOWN_AIR" and owner.startswith(("WR-","WL-","BR-","BL-")) and not any(
                name in owner for name in ("attached-cover","-jaw","crosskey")):continue
            if owner in ("N-wheel","N-wheelC"):continue
            if owner=="N-key-return":
                # This flexure is physically joined to the key and its host.
                # Supply the free stock without either bonded overlap.
                free=read5(k)-readN("key")-readN("hardL")
                asset=store("N-return-free",free)
            else:asset=store(k,read5(k))
            rows[owner]=dict(asset=asset,local_to_FS=z["T"])
    bdatum={k:np.asarray(p) for k,p in nose["datum"].items()};C,L,J=(bdatum[k] for k in ("C","L","J"))
    wheel=readN("wheelC");leg=readN("leg");wcode=store("N-wheel-centred",wheel)
    seats={}
    for mode,phi in (("FLIGHT",119.15),("DOWN_AIR",0.)):
        G=turn(J,phi)
        g=G[:3,:3].T@display[:3,:3].T@[0.,0.,-1.];g/=np.linalg.norm(g)
        # A reproducible representative first gravity seat, not a 6-DOF
        # wheel contact proof. Export C & level-hanging comparators as well.
        l=0.;h=None
        for d in np.arange(.01,.95,.01):
            if hit(wheel.translate(g*d),leg)>1e-9:h=d;break
            l=d
        if h is None:raise ValueError(("unbounded wheel translation",mode))
        for _ in range(24):
            mid=(l+h)/2
            if hit(wheel.translate(g*mid),leg)>1e-9:h=mid
            else:l=mid
        M=G@mv(l*g);modes[mode]["N-wheel"]=dict(asset=wcode,local_to_FS=M,
              note="spin 0, centred Y, no cock; representative first gravity seat on actual R70 leg")
        seats[mode]=dict(C_to_first_mm=[l,h],axis_local=g,commanded_C_matrix=G,level_hanging_matrix=G@mv([0,0,-.4485141794369223]),
                       loaded_table_only_matrix=G@mv(L-C),C_FS=C,L_FS=L,J_FS=J)
    fixed={};bases=[]
    def fixedstock(k,solid):
        raws[k]=store(k,solid);return solid
    Nlist=[fixedstock("N-fixed-"+k,readN(k)) for k in
           ("port","star","railL","railR","spring_root","cam_rootL","cam_rootR")]
    base=readN("bareL")+readN("bareR");bases.append(base)
    # Surviving original forward-seat and forward-guide stock is already
    # in the machined donor host; expose both the tool and the baseline.
    pack=nose["source"]["native_index"];ip=check(*pack);idx=read(ip)["files"]
    fore=[]
    for h in "LR":
        for q in ["guideF"+h,"seatF"+h]:
            orig=load([ip.parent/(q+".npz"),idx[q]["npz_sha"]])
            actual=orig^readN("bare"+h)
            fore.append(fixedstock("N-inherited-"+q,actual))
    roots["N-licensed-machined-substrate"]=store("N-licensed-machined-substrate",base)
    fixed["N"]=allof(Nlist)
    states={}
    for h in "LR":
        s=Fixture(root,verified,h);M=s.M;w=s.wing(0,s.wtop,True);body=s.body(0.,s.btop)
        mount=w.pop("mount");rets=[body.pop("return"+str(i)) for i in (0,1)]
        for unit,parts in (("W",w),("B",body)):
            for name,solid in parts.items():
                k=f"{unit}{h}-{name}";a=store(k+"-airborne-datum",tf(solid,M))
                modes["DOWN_AIR"][k]=dict(asset=a,local_to_FS=I,note="baked signed FS")
        # The registered B gear in the airborne J2 and the W released J2
        # fork are not the table bodies at row 905.
        states[h]=dict(air_W=dict(J1_c=0.,J2_deg=s.wtop,fork="fork_air",J2_chart=s.wj,hand_chart_to_FS=M),
            air_B=dict(J1_c=0.,J2_deg=s.btop,fork="fork_air",J2_chart=s.bj),
            flight_W=dict(J1_c=1.,J2_deg=0.,fork="fork_table",note="indexed stow, exactly R71/R72; not airborne extended"),
            flight_B=dict(J1_c=1.,J2_deg=s.bench.centre(1.),fork="fork_air"),
            down_dock="returned jaws and seated crosskey for the J1 DOWN position; J2 separately released",
            flight_dock="jaws ±1.42 X and crosskey +2.49 Z",inputs=s.sources)
        wp=Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-Run41.2ymGQz")/("wing-"+h)/"fit.json"
        bp=Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-Run42.Jk2rmH")/("body-"+h)/"fit.json"
        W=read(check(wp,mains["report"][h]["wing"]));B=read(check(bp,mains["report"][h]["body"]))
        z=load(W["files"]["fixed_dock"])
        ws=[fixedstock("W"+h+"-fixed-mount",tf(mount,M)),fixedstock("W"+h+"-fixed-dock",tf(z,M))]
        bs=[fixedstock(f"B{h}-fixed-return{i}",tf(q,M)) for i,q in enumerate(rets)]
        for nm in ("fore","aft"):
            bs.append(fixedstock(f"B{h}-fixed-{nm}-bearing",tf(load(B["panels"][nm]["files"]["bearing"]),M)))
        fixed["W"+h]=allof(ws);fixed["B"+h]=allof(bs)
        delta=load(mains["report"][h]["W_pocket"])
        substrate=tf(s.H,M)-delta;roots["main-"+h]=store("main-"+h+"-machined-substrate",substrate);bases.append(substrate)
    # Exact unique positive fittings on top of the selected machined base,
    # never the multi-thousand-mm³ coupon itself. Shared bonds are charged
    # only once, in the declared deterministic N,WL,BL,WR,BR order.
    base=glass(allof(bases));charged=base;net={};seen=set()
    mid=allof([read5("mid-L-locked"),read5("mid-R-locked")])
    for unit in ("N","WL","BL","WR","BR"):
        solid=fixed[unit] if unit=="N" else fixed[unit]^mid
        add=glass(solid-charged);tag=store(unit+"-unique-fixed-gain",add);net[unit]=tag
        charged=glass(charged+add)
    for mode,r in modes.items():
        if not {"N-A","N-F","N-pawlF","N-key-return","N-wheel"}.issubset(r) or len(r)!=53:
            raise ValueError(("incomplete inventory",mode,len(r),sorted(r)))
    put(out/"inventory.json",dict(sources=sources,chart="aircraft FS mm, signed Y; apply each local_to_FS ONCE",
        modes=modes,stationary_unique_over_local_substrate=net,stationary_source_tools_not_additive=raws,
        excluded_local_substrates=roots,assets=assets,display_FS_to_nominal=display,separate_deposited_seat_dz=-.08360729071807782,
        wheel=seats,J2_and_dock=states,W_closure=dict(issued=False,
          as_built_owners=[],scope="Neither R41/F9 nor R71/72 issues a moving W flight sheet. R14 bay/W/{inner,outer} are liner tools. R5 six door labels are B only, replaced by R42. Do not book a zero-mass W closure as finished or borrow the B skins."),
        exclusions="Stand, glue, material-change auxiliaries, bare and shared host volumes excluded. Unique fixed gains are "
            "relative to already MACHINED selected substrates; if starting from the untouched R1012a exterior allowance, "
            "the substrate removal/replacement is separate. N inherited forward guide/seat in substrate; never add gross "
            "mounts, aggregate halves, raised-seat stock, witnesses, source controls or both wheel configurations. "
            "Use matched sliced masses only with identity, else CAD volume × .00124 × [.80,1.00].",
        caveat="Current commanded mechanisms, not a print/clearance/load signoff. W closure not issued, WL key split, B sheets obstructed. "
            "Endpoint pitch at the ruled airborne faces is not a gravity-equilibrium proof."))
    print("AIRBORNE/FLIGHT signed inventory",len(modes["DOWN_AIR"]),len(modes["FLIGHT"]),states["R"]["air_W"]["J2_deg"],
          states["R"]["air_B"]["J2_deg"],"separate W closure NOT ISSUED",flush=True)


if __name__=="__main__":run(*(Path(p).resolve() for p in sys.argv[1:]))
