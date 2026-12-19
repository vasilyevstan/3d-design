"""Extend the installed cap rails into the moving leg. The keeper and
O1-moving are ONE printed body, with four integral spring heels under
real fork ears. Do not ground the split fork by a glue/tension reaction."""
import sys
from pathlib import Path
import numpy as np
from n27_free_spin import put,read,sha,source_mesh,bounds,common,tf,d,archive,vol,block,contacts,vv

def build(root,src,out,low=False,deep=False,side=False,guides=False,draw=False,*,pose=None,heel_rise=0.):
    p=src/"result.json";j=read(p);g={k:source_mesh(*f) for k,f in j["assets"].items()};fork=g["fork"];K=g["keeper"]
    f,ss=read(root/"nkey42-installed/result.json")["rig"];assert sha(f)==ss;r=read(f);obs={}
    for k,obj in r["owners"].items():
        if k in ("host","rotor0","keeper","fork"):continue
        M=np.asarray(r["initial_full_matrix"][k])
        if "source" in obj:
            z=obj["source"];a=z["active"];m=source_mesh(a["source_path"],a["sha256"]);M=M@z["file_to_source_local_mm"]
        else:
            a=obj["active"];m=source_mesh(a["npz"],a["npz_sha"])
        obs[k]=tf(m,M)
    upper=obs.pop("O1-moving");other=d.union(list(obs.values()));caps=d.union([g["minus"],g["plus"]]);length=4.05;delta=.67;th=.46
    legs=upper+K;roots=[];rest=[];opened=[];ears=[];bonds=[];intermediate=[]
    # Base the integral neck on the actual registered attachment patch,
    # not a guessed centred sheet coincident with an air gap.
    # This plane match is a locator only. A 1.5e-6 mm gap is NOT a
    # pressure seat; require positive weld penetration into both members.
    ancestor=j
    while "L" not in ancestor:
        fn,digest=ancestor["source"];assert sha(fn)==digest;ancestor=read(fn)
    datum=np.asarray(ancestor["L"])
    q,area,_,pts=contacts(K,upper,datum,True);sel=q[2]>.999;assert area[sel].sum()>=1.5
    neck=d.union([block(pt+datum,[.36,.40,.55]) for pt in pts[sel][::4]])
    purchase=[common(neck,m) for m in (K,upper)];assert min(purchase)>.05,purchase
    roots.append(neck)
    for x0 in ((14.46,) if low else (11.94,14.87)):
        for sg in (-1,1):
            B=lambda y,z,sz:block([x0,sg*y,z],sz)
            # Move the purchased fork tab and its working heel together.
            # Relieving only the bottom of the .51 heel would leave a thin
            # strip. The cap/fork load lands and rotor assets do not move.
            ew=1.74 if low else 1.34
            ear=B(2.07,4.23+heel_rise,[ew,.92,.62])
            if heel_rise and low:
                # The native upper ends at |WS|=1.95. Raising the whole
                # ear collides with that roof. Leave its purchased root at
                # the original height and step up OUTSIDE the upper, before
                # the spring's first contact at 2.01. No loss of .62 stock.
                def band(y0,y1,z0,z1):
                    return B((y0+y1)/2,(z0+z1)/2,[ew,y1-y0,z1-z0])
                ear=band(1.61,2.005,3.92,4.54)+band(1.974,2.005,3.92,4.54+heel_rise)+band(1.974,2.530,3.92+heel_rise,4.54+heel_rise)
            ears.append(ear)
            ztop=4.23+heel_rise-.31;yt=2.53;ytip=yt+.23
            tip=B(2.385,ztop-.255,[1.34,.75,.51])
            # Heel outer edge overlaps the tension strap; the underside
            # touches the ear, on >= .50 mm². No coin-flip point contact.
            def finger(df):
                if low:
                    pieces=[block([x0-length*(1-t),sg*((3.28 if side else 3.10)+df*t*t*(3-t)/2),ztop+(.60 if deep else -.255)],[.17,.46,2.22 if deep else .51]) for t in np.linspace(0,1,16)]
                    nose=B(2.665+df,ztop-.255,[1.54,1.31,.51])
                    return d.union([d.md.Manifold.batch_hull([v,w]) for v,w in zip(pieces,pieces[1:])])+nose
                slices=[]
                for t in np.linspace(0,1,14):
                    loc=ytip+df*t*t*(3-t)/2
                    slices.append(B(loc,ztop+length*(1-t)-.20,[1.34,th,.28]))
                return d.union([d.md.Manifold.batch_hull([v,w]) for v,w in zip(slices,slices[1:])])+tip.translate([0,sg*df,0])
            no,yes=finger(0),finger(delta)
            if pose is not None:intermediate.append(finger(delta*pose))
            if low:
                # The installation spring deflects sideways, not in the
                # service-force direction. An outer shelf and roof back
                # its aft heel against vertical load and prying. Both
                # clear the fork ear during the vertical insertion.
                a0=np.r_[x0-length,sg*(3.28 if side else 3.10),ztop+(.60 if deep else -.255)];anchor=block(a0,[.72,.72,2.22 if deep else .72])
                pt=np.r_[x0-length,sg*3.10,5.72];at=block(pt,[.83,.76,.76])
                nearest=vv(K);q=nearest[np.argmin(np.linalg.norm(nearest-pt,axis=1))]
                ret=d.md.Manifold.batch_hull([anchor,at])+d.md.Manifold.batch_hull([at,block(q,[.84]*3)])
                shelf=B(2.96,ztop-.765,[1.55,.76,.51]);roof=B(2.96,ztop+.255,[1.55,.76,.51])
                outer=B(4.18,ztop-.255,[1.55,.47,1.54])
                rim=d.md.Manifold.batch_hull([shelf,B(4.12,ztop-.765,[1.55,.48,.51])])+outer+d.md.Manifold.batch_hull([roof,B(4.12,ztop+.255,[1.55,.48,.51])])
                land=B(3.12,5.43,[.76,.76,.76]);q=nearest[np.argmin(np.linalg.norm(nearest-bounds(land).mean(0),axis=1))]
                if not deep:ret+=rim+d.md.Manifold.batch_hull([roof,land])+d.md.Manifold.batch_hull([land,block(q,[.83]*3)])
                if guides:
                    # The rigid fork has no lateral ground in nupper55.
                    # Seat each ear's actual OUTER Y face, not the
                    # spring's movable side. The two fixed cheeks lower
                    # beside the ears and leave the spring its full stroke.
                    cheek=B(2.755,4.52+heel_rise,[1.70,.45,1.10])
                    land=B(2.54,4.98+heel_rise,[1.52,.62,.56])
                    v=vv(K);loc=bounds(land).mean(0);q=v[np.argmin(np.linalg.norm(v-loc,axis=1))]
                    jaw=cheek+land+d.md.Manifold.batch_hull([land,block(q,[.70,.75,.70])])
                    if draw:
                        # Limit the cutting die to the added cheek. Leave
                        # both the native fork and its load tab unchanged.
                        l,h=bounds(jaw);roi=block((h+l)/2,h-l+[.4,.4,9.4])
                        sub=fork^roi;keep=d.md.Manifold.batch_hull([ear,ear.translate([0,0,-4.5])])
                        jaw-=keep+d.union([sub.translate([0,0,-t]) for t in np.linspace(0,4.5,55)])
                    ret+=jaw
                roots.append(ret);rest.append(no);opened.append(yes);bonds.append([common(ear,fork),common(legs,ret),common(anchor,no),common(anchor,yes)])
                continue
            anchor=B(ytip,ztop+length-.20,[1.36,.72,.72]);v=vv(legs);centre=bounds(anchor).mean(0)
            near=v[np.argmin(np.linalg.norm(v-centre,axis=1))]
            ret=d.md.Manifold.batch_hull([anchor,block(near,[.92,.8,.82])]);roots.append(ret);rest.append(no);opened.append(yes)
            bonds.append([common(ear,fork),common(legs,ret),common(anchor,no),common(anchor,yes)])
    F=fork+d.union(ears);fixed=legs+d.union(roots);closed=fixed+d.union(rest);release=fixed+d.union(opened)
    if pose is not None:return fixed+d.union(intermediate)
    # Real spring is manually displaced for lowering; preserve all moving
    # material. Original keeper/body installation may itself be obstructed.
    work=caps+F+g["root"]+g["wheel"]+obs["crosspin"]
    approach=[common(release.translate([0,0,t]),work) for t in np.linspace(0,4.5,61)]
    swept=max(common(a,F) for a in opened)
    original=upper+K;added=closed-original
    out.mkdir(exist_ok=False,parents=True)
    fs={k:archive(out/(k+".npz"),m) for k,m in (("fork",F),("keeper",closed),("released_keeper",release))}
    F,closed,release=[source_mesh(*f) for f in fs.values()]
    q,ar,pp,xyz=contacts(F,closed,np.zeros(3),True)
    pz=sum(p[-1] for p in pp if p[2]<-.99999 and p[-1]>=.50)
    nohooks=contacts(F,fixed,np.zeros(3))[2];nc=sum(p[-1] for p in nohooks if p[2]<-.99999 and p[-1]>=.50)
    v=dict(source=[str(p),sha(p)],rig=[f,ss],assets={**j["assets"],**fs},parts=[len(d.bits(m)) for m in (F,closed,release)],
        bonds=bonds,neck_purchase=purchase,hook_area=pz,omit_hook_area=nc,section_nominal_strain=1.5*th*delta/length**2,seat_X=common(F,closed),open_ear_X=swept,
        approach_X=max(approach),approach=approach,added_foreign_X=common(added,other)+common(F-fork,other),
        heel_rise=heel_rise,scope="One upper keeper + moving leg; real fork tension hooks. Does not confer a motion, installation, fatigue or section pass.")
    put(out/"result.json",v);print("NOSE one upper leg",v["parts"],"hook/removed",pz,nc,"seat/open/install/fixed",v["seat_X"],swept,max(approach),v["added_foreign_X"],flush=True)

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("coupled","source","output"):p.add_argument(k,type=Path)
    for k in ("low","deep","side","guides","draw"):p.add_argument("--"+k,action="store_true")
    p.add_argument("--heel-rise",type=float,default=0.)
    a=p.parse_args()
    build(a.coupled.resolve(),a.source.resolve(),a.output.resolve(),a.low,a.deep,a.side,a.guides,a.draw,heel_rise=a.heel_rise)
