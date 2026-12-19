"""Reform the existing blind-key terminal with lateral and vertical bearing
faces and an integral backed snap heel. Caps and rotor are untouched.
Verify both assembly states; no press friction or glue carries F7."""
import sys,math
from pathlib import Path
import numpy as np
from n27_free_spin import put,read,sha,source_mesh,bounds,common,tf,d,archive,vol,block,contacts

def build(root,src,out,raised=False,roof=False,forward=False,*,pose=None,swept_tool=False):
    p=src/"result.json";j=read(p);s=j
    while "C" not in s:
        f,ss=s["source"];assert sha(f)==ss;s=read(f)
    C,L=map(np.asarray,(s["C"],s["L"]));g={k:source_mesh(*f) for k,f in j["assets"].items()}
    a,b=[read(root/n/"result.json") for n in ("drycap1","drycap2")];B=np.r_[C[0]+a["stats"]["dx"],0,a["stats"]["z"]]
    original=g["root"];body=original+block(B,[1.95,2.26,3.04]);fingers=[];free=[];roots=[];intermediate=[];tools=[]
    for sign,k in ((-1,"minus"),(1,"plus")):
        def ob(x,y,z,sz):return block(B+[x,sign*y,z],sz)
        # Exact terminal planes, not the clearance entrance. Head and neck
        # share a -X face, 2 mm tall, which receives the backed snap heel.
        entrance=ob(-.17,.92,0,[.88,1.56,2.]);stem=ob(-.165,.78,0,[.89,1.30,2.])
        well=ob(-.015,.37,0,[1.19,.46,2.])
        body-=entrance+stem+well
        # End finger bends up only during installation. A grounded cheek
        # directly backs its heel under service load rather than relying
        # on the stiffness of a free flexure in the restraint direction.
        heel=ob(-.58,.65,.88,[.56,.94 if raised else 1.00,.89])
        if roof:heel+=ob(-.58,.65,1.43,[.56,.94,.75])
        wall=ob(-1.08,.65,.89,[.44,.94 if raised else 1.00,.92])
        anchor=ob(3.35,.74,2.50 if raised else 1.41,[.72,.72,.90])
        via=d.md.Manifold.batch_hull([anchor,ob(.78,.68,1.87 if raised else 1.51,[.66,.72,.48])])
        if forward:
            # Place the finger forward of the key, not between the existing
            # upper fork cheeks. A lower web permanently backs its far end.
            anchor=ob(-4.46,.65,1.76,[.70,.96,.80])
            bend=ob(-4.34,.65,.79,[.72,.96,1.04])
            heelbase=ob(-1.06,.65,.45,[.80,.96,.90])
            via=d.md.Manifold.batch_hull([anchor,bend])+d.md.Manifold.batch_hull([bend,heelbase])
        # Allow the beam to flex: only the far end is a ground.
        w=3.88;zw=1.80 if roof else 1.42;rise=.60
        def beam(released):
            shapes=[]
            for t in np.linspace(0,1,16):
                shapes.append(ob(-4.46+t*w if forward else 3.30-t*w,.65,zw+(1.08*(1-t) if raised and not forward else 0)+float(released)*rise*t*t*(3-t)/2,[.18,.92,.46]))
            shaft=d.union([d.md.Manifold.batch_hull([u,v]) for u,v in zip(shapes,shapes[1:])])
            return shaft+(heel.translate([0,0,float(released)*rise]) if released else heel)
        no,yes=beam(False),beam(True);slot=d.md.Manifold.batch_hull([no,yes])
        if roof:
            samples=[]
            for t in np.linspace(0,1,16):
                slab=ob(-4.46+t*w if forward else 3.30-t*w,.65,zw+(0 if forward else 1.08*(1-t)),[.18,.92,.46])
                samples.append(d.md.Manifold.batch_hull([slab,slab.translate([0,0,rise*t*t*(3-t)/2])]))
            slot=d.union([d.md.Manifold.batch_hull([u,v]) for u,v in zip(samples,samples[1:])]+[d.md.Manifold.batch_hull([heel,heel.translate([0,0,rise])])])
        slot=slot.minkowski_sum(block([0,0,0],[.06]*3))
        if swept_tool:tools.append(slot)
        relief=slot^ob(-2.44 if forward else 1.10,.65,1.61,[4.18,1.24,2.23])
        body=((body+via)-relief)+wall+anchor
        fingers.append(no);free.append(yes);roots.append([vol(no),common(no,anchor),common(yes,anchor)])
        if pose is not None:intermediate.append(beam(pose))
    if swept_tool:return d.union(tools)
    if pose is not None:return body+d.union(intermediate)
    fixed=body+d.union(fingers);opened=body+d.union(free)
    out.mkdir(exist_ok=False,parents=True);fs={**j["assets"],"root":archive(out/"root.npz",fixed)}
    F=source_mesh(*fs["root"]);rec={}
    for side,k in ((-1,"minus"),(1,"plus")):
        press=source_mesh(*b["assets"][k])-source_mesh(*a["assets"][k]);cap=g[k]-press
        q,aa,pp,_=contacts(cap,F,C,True);other=opened+g["wheel"].translate(C-L)
        insertion=max(common(cap.translate([-.31,side*v,0]),other) for v in np.linspace(0,5,45))
        slide=max(common(cap.translate([-v,0,0]),other) for v in np.linspace(0,.31,33))
        rec[k]=dict(area=sum(aa),rank=np.linalg.matrix_rank(q),patch=pp,final_X=common(cap,F),
            released_insert_X=insertion,released_slide_X=slide,seat_pull_X=common(cap.translate([-.04,0,0]),F))
    put(out/"result.json",dict(source=[str(p),sha(p)],assets=fs,released=archive(out/"released.npz",opened),
        key_faces=rec,roots=roots,components=[len(d.bits(v)) for v in (fixed,opened)],strain=1.5*.46*.6/3.88**2,
        wheel_C_X=common(g["wheel"].translate(C-L),F),wheel_L_X=common(g["wheel"],F),
        scope="New root only. No credit for hidden overlap, unsupported snap heel, unverified beam stroke, upper leg or actual print."))
    print("NOSE key terminal",[(k,v["rank"],v["area"],v["final_X"],v["released_insert_X"],v["released_slide_X"]) for k,v in rec.items()],
          "pieces",len(d.bits(F)),len(d.bits(opened)),flush=True)

if __name__=="__main__":build(*(Path(v).resolve() for v in sys.argv[1:4]),"--raised" in sys.argv[4:],"--roof" in sys.argv[4:],"--forward" in sys.argv[4:])
