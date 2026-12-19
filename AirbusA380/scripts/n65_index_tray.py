"""Coordinated installed N: inboard positive J1 index and upward-stowing aft leaf.

python -B n65_index_tray.py SIDE56 NEW_DIR
Assemblies are built in one aircraft frame. The donor wheel and both full
native WET skins (including the seam) are preserved. No production export.
"""
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from shapely.geometry import LineString,Polygon
from shapely.ops import unary_union

from n27_side_tracks import (I,Y,Z,allof,box,checked,counts,digest,fileset,geom,
                              hull,load,mv,put,read,tf,turn,volume,xroll)
from n27_centre_clevis import cyl,X
from n27_lock_skin import patch,write_mesh
from n27_draw_course import complete


TH=119.54


def glass(m):
    if m.status()!=geom().Error.NoError:raise ValueError(("invalid body",m.status()))
    return geom().Manifold(m.to_mesh64())


def hit(a,b):
    u,v=np.array(a.bounding_box()).reshape(2,3);p,q=np.array(b.bounding_box()).reshape(2,3)
    if np.any(u>=q) or np.any(p>=v):return 0.
    return volume(a^b)


def die_prism(poly,x,thick):
    if poly.geom_type!="Polygon":raise ValueError("disconnected bearing blank")
    rings=[np.asarray(z.coords)[:-1] for z in (poly.exterior,*poly.interiors)]
    cs=geom().CrossSection(rings,geom().FillRule.EvenOdd)
    return cs.extrude(thick).transform(np.array([[0,0,1,x],[1,0,0,0],[0,1,0,0]],float))


class Bench:
    def __init__(self,src):
        source=checked([src/"fit.json","9817886ca670a5596313b347cb746f2885822d2a862ba6f0d4803129ecaae64d"])
        d=read(source);p=checked(d["source"]);m=self.m=fileset(p.parent,read(p)["inputs"])
        q=checked(d["lower"]);low=read(q);self.l=fileset(q.parent,low["assets"])
        self.J,self.C,self.L=map(np.asarray,(low["J"],low["C"],low["L"]))
        self.travel=low["first_contacts"]["hanging"][0]
        v=checked(d["stop_fit"]);V=fileset(v.parent,read(v)["assets"])
        ii=checked(d["inputs"][0]);ix=read(ii)["files"]
        def part(k):return load([ii.parent/(k+".npz"),ix[k]["npz_sha"]])
        self.get=part;self.A=part("Askin")^m["A"];self.Fs=part("Fskin")^m["F"]
        self.H={};self.cuts={}
        outside=box([13.,0,9.],[45.,25.,32.])-m["native"];self.outside=outside
        for s in "LR":
            # Remove only legacy aft-guide and aft-seat stock in the donor
            # cheeks. Keep a positive guard around the pre-attachment shell.
            host=V["base"+s];bare=part("bare"+s)
            stock=allof([part("guideA"+s),part("seatA"+s)])^box([16.,0.,13.],[16.,13.,18.])
            # A local stencil leaves every protected OML vertex alone.
            roi=box([16.,0.,13.],[20.,15.,20.])
            cutter=stock.minkowski_sum(box([0,0,0],[.034]*3))
            shield=(bare^roi).minkowski_sum(box([0,0,0],[.040]*3))
            proposed=glass(cutter-shield);removed=host^proposed
            depth=removed.min_gap(outside,5.) if volume(removed)>1e-8 else 5.
            fore=allof([part("guideF"+s),part("seatF"+s)])
            can=depth>=.60 and hit(removed,fore)<=1e-7
            self.H[s]=glass(host-proposed) if can else host
            self.cuts[s]=dict(attempt_mm3=volume(removed),depth_mm=depth,fore_stock_mm3=hit(removed,fore),
                              applied=can)
        self.bare={s:part("bare"+s) for s in "LR"}
        self.skin=self.bare["L"]+self.bare["R"];self.hard=self.H["L"]+self.H["R"]
        T=checked(d["inputs"][1]);cp=checked(d["inputs"][2]);self.cmd=read(cp)
        with np.load(T,allow_pickle=False) as t:
            self.rows=t["row0"];self.names=list(t["owner_names"]);self.transforms=t["active_local_to_FS_mm"]
            self.ids=t["active_material_id"]
        complete(self.rows,[v["command"]["phase"] for v in self.cmd])
        self.sources=dict(side=[str(source),digest(source)],skin=d["source"],lower=d["lower"],stop=d["stop_fit"],
                          native_index=d["inputs"][0],table=d["inputs"][1],commands=d["inputs"][2])


def index(b,clock,cy,phase):
    """Replace the old upper and its reaction yoke, not the visible spool.

    Two permanent opposed tangential end faces work on an axial lane. A
    separate sliding return with four opposing dogs enters ONLY after the
    fold, and withdraws in Y to make the full sector available.
    """
    J=b.J; r0,r1,half=.92,1.89,.355;wt=.88
    centre=J+cy*Y
    O=turn(J,clock);P=turn(J,TH)
    def at(x,y,z,sz):return box(J+[x,y,z],sz)
    def rotor_face(sg,which,storage=False):
        # which=+1 blocks increasing angle, -1 decreasing. A finite flat
        # on the rotating bar, not a circle tangent on a tyre.
        n=-which*sg*Z
        p=centre+sg*((r0+r1)/2)*X+half*n
        body=box(p+.40*n,[r1-r0,wt+.10,.80]);return body,p,n
    shaft=cyl(J,.66,-2.14,1.72)
    bar=tf(at(0,cy,0,[2*r1,wt,2*half]),O)
    native_lower=b.l["leg"].trim_by_plane(-Z,-7.42)
    take=native_lower^box([13.37,.16,7.23],[1.68,1.13,.40])
    hub=cyl(J,.82,.02,1.04)
    gland=box(J+[.12,.53,-.42],[1.03,.82,.62])
    stem=hull(take,gland)
    # Keep both ends integral with the rotating bar and stem. The stem is
    # opposite the clock lane; do not retain the old O1 shaft under it.
    leg=allof([native_lower,stem,hub,shaft,bar])
    fixed=[];lock=[];probe=[];points=[]
    for ang,sgn in ((0.,-1),(TH,1)):
        base=turn(J,ang)@O
        for s in (-1,1):
            blank,p,n=rotor_face(s,sgn);face=tf(blank,base);fixed.append(face)
            points.append(((base@np.r_[p,1.])[:3],base[:3,:3]@n))
            # Four lock teeth oppose return at the DOWN and nominal UP
            # commands. They are integral to one keyed sliding plate.
            Q=turn(J,0. if ang==0 else 119.15)@O
            q,_,_=rotor_face(s,-sgn);lock.append(tf(q,Q))
    # Back the grounded stops on the +Y side of the working bar; no full
    # disk on that side, since the *visible leg* genuinely needs its arc.
    web=[]
    for f in fixed:
        foot=f.translate((0,wt*.88,0))
        web.append(hull(f,foot))
    def washer(y0,y1,rad,inner):
        return cyl(J,rad,y0,y1)-cyl(J,inner,y0-.01,y1+.01)
    # Locate bearing cheeks immediately on either side of the two dogs,
    # and tie each to actual local host material, not to an ideal ground.
    pos=washer(1.19,1.99,1.33,.92);neg=washer(-2.41,-1.69,1.35,.92)
    def grounded(w,s):
        pin=J+[.26,s*1.83,.92];p=J+[.56,s*4.68,1.08]
        root=b.H["R" if s>0 else "L"]^box(p,[1.34,1.18,1.44])
        if volume(root)<.08:raise ValueError("no wall root for J1 journal")
        return w+hull(w^box(pin,[1.21,.53,.77]),root)
    pos=grounded(pos,1);neg=grounded(neg,-1)
    # A peripheral Y-side carrier connects tips to the stationary port
    # cheek. A C-shaped arc rather than a blanket disc through the stem.
    # It lies to +Y of working arm; account for every bit when testing.
    axle_side=cy+wt*.92
    ring=washer(axle_side-.31,axle_side+.31,2.01,.92)
    st=allof([*web,ring])
    land=st^box(J+[0,axle_side,1.55],[1.14,.55,.72])
    near=pos^box(J+[.3,1.58,1.00],[1.38,.55,.78])
    carry=hull(land,near)
    groundpos=allof([pos,st,carry])
    # Integral sliding lock plate with a through clearance on the shaft.
    # its outer spoke and T-handle work in a *separate* higher sector.
    by=cy-wt*.83
    back=washer(by-.25,by+.25,2.02,.91)
    teeth=allof([hull(q,q.translate((0,by-cy,0))) for q in lock])
    stemkey=box(J+[0,by,2.43],[.92,.86,1.74])
    handle=box(J+[0,by,3.18],[1.85,.94,.71])
    key=allof([teeth,back,stemkey,handle]);stroke=-1.24
    # Guide and closed end keepers, attached to actual port bearing cheek.
    # The hole for the T-neck is over the stroke, not a fixed y coordinate.
    carrier=box(J+[0,by+stroke*.5,2.72],[2.52,abs(stroke)+1.62,1.20])
    channel=box(J+[0,by+stroke*.5,2.90],[1.29,abs(stroke)+.90+2*.18,2.05])
    guide=carrier-channel
    toe=guide^box(J+[-.98,by+stroke*.76,2.80],[.47,.65,1.0])
    foot=neg^box(J+[-.56,-2.05,.88],[.97,.45,.79])
    neg=allof([neg,guide,hull(foot,toe)])
    fixed_only=allof(fixed)
    parts=dict(leg=glass(leg),bar=glass(bar),shaft=glass(shaft),stem=glass(stem),return_key=glass(key),
               port_mount=glass(neg),star_mount=glass(groundpos),tips=glass(fixed_only),
               grounded_back=glass(groundpos-fixed_only))
    # phase is a whole-package rotation about unchanged J, held zero for
    # the datum run; no coordinate shift of the gear, door or wheel.
    if phase:raise ValueError("undeclared clock/hinge phase")
    common=[]
    for t,pn in zip((0,0,TH,TH),points):
        p,n=pn;e=Y;f=np.cross(n,e)
        a=patch(tf(parts["leg"],turn(J,t)),p,n,e,f,1)&patch(parts["star_mount"],p,n,e,f,-1)
        common.append(a.area)
    return parts,dict(clock_deg=clock,cy=cy,stroke_y=stroke,up_stop=TH,
                     full_stem_bonds=[volume(take),hit(stem,hub+shaft)],
                     actual_working_faces_mm2=common,parts_components={k:len(counts(parts[k])) for k in
                     ("leg","return_key","star_mount","port_mount")})


def qdoor(r,f):
    s,y,z,lift,ang=r
    return mv(lift*min(1.,f/.34)*Z)@xroll(np.array([0.,s*y,z]),-s*ang*np.clip((f-.34)/.66,0.,1.))


def shutter(b,r):
    """Both real take-offs lie inside the A panel length. Closed followers
    constrain a straight inward-unseat followed by an inward side swing.
    """
    s,y,z,dh,phi=r;metal=[];frames=[];stems=[];grab=[]
    for x,dy,dz in ((14.52,0.,0.),(15.72,-.68,.64)):
        p=np.array([x,s*(y+dy),z+dz]);rad=.465
        def rod(rr,lo,hi):return geom().Manifold.cylinder(hi-lo,rr,rr,80).rotate([0,90,0]).translate(p+[lo,0,0])
        # Foot at a real interior-fibre height of the R39 A skin, never
        # attached to a box at a guessed OML station.
        yfoot=s*(1.15 if dy else 1.42);xfoot=x-.40
        rays=b.A.ray_cast((xfoot,yfoot,5.),(xfoot,yfoot,10.))
        if not len(rays):raise ValueError("no real skin under take-off")
        hb=max(q.position[2] for q in rays)
        root=b.A^box([xfoot,yfoot,hb-.15],[.94,.76,.35])
        shaft=rod(rad,-.73,.79);head=rod(.84,.59,.97);heel=rod(.84,-.81,-.43)
        seat=heel^box(p+[-.62,0,0],[.30,.76,.71]);link=hull(root,seat)
        if min(hit(root,b.A),hit(link,heel))<.035:raise ValueError("unrooted take-off")
        metal.extend([shaft,head,heel,link]);stems.append(link)
        pts=np.asarray([(qdoor(r,f)@np.r_[p,1])[1:3] for f in np.r_[0.,.34,np.linspace(.34,1.,45)[1:]]])
        line=LineString(pts);outer=line.buffer(rad+.225+.74,quad_segs=18);inner=line.buffer(rad+.225,quad_segs=18)
        rail=die_prism(outer-inner,x-.25,.56)
        # Place a root at the positive-y outboard edge, high up enough to
        # avoid the rotating panel. Route it all the way to native stock.
        end=np.array([x,s*(y+.89),z+dh+.57])
        inside=np.array([x+.10,s*4.59,z+dh+1.05])
        B=rail^box(end,[.58,.95,1.25])
        if volume(B)<.075:
            V=rail.to_mesh64().vert_properties[:,:3]
            i=np.argmin(np.linalg.norm(V-end,axis=1));B=rail^box(V[i],[.73,1.02,1.03])
        bite=b.H["R" if s>0 else "L"]^box(inside,[1.24,1.47,1.37])
        if min(volume(bite),volume(B))<.04:raise ValueError("outside of real starboard frame")
        frames.extend([rail,hull(B,bite)])
        grab.append(hit(head.translate([-.46,0.,0.]),rail))
    return dict(A=glass(b.A+allof(metal)),A_hardware=glass(allof(metal)),
                A_rail=glass(allof(frames)),A_takeoff=glass(allof(stems))),grab


def screen(b,ix,door,r,cmd,exact=False):
    hinge=b.J;g=ix["leg"];key=ix["return_key"];N=ix["port_mount"]+ix["star_mount"]
    G=b.hard;A=door["A"];fr=door["A_rail"];rot=b.l["twin_wheel"].translate(b.C-b.L)
    pairs=[("leg","ground"),("leg","key"),("bar","tips"),("leg","H"),("key","H"),("key","ground"),
           ("A","leg"),("A","wheel"),("A","H"),("A","rail"),("A","ground"),("A","key"),
           ("A","F"),("F","leg"),("F","rail"),("F","key"),("F","ground"),("rail","leg"),
           ("rail","wheel"),("wheel","H"),("wheel","ground")]
    obj={"leg":g,"bar":ix["bar"],"ground":N,"tips":ix["tips"],"key":key,"H":G,"A":A,"rail":fr,
         "F":b.m["F"],"wheel":rot}
    @lru_cache(maxsize=None)
    def measure(a,c,flat):
        Q=np.frombuffer(flat,dtype=float).reshape(4,4)
        return hit(tf(obj[a],Q),obj[c])
    data=[];j=b.names.index("F")
    for i in cmd:
        c=b.cmd[i]["command"];f=float(c["Afraction"]);deg=float(c["phi"]);w=float(c["O1stroke"])/.75
        B=turn(hinge,deg);Q=qdoor(r,f);M={"leg":B,"bar":B,"wheel":B,"A":Q,"F":b.transforms[i,j],
                                              "key":mv(-1.24*w*Y)}
        vals=[]
        for a,k in pairs:
            T=M.get(a,I);S=M.get(k,I)
            R=np.linalg.solve(S,T) if S is not I else T
            vals.append(measure(a,k,np.ascontiguousarray(R).tobytes()))
        data.append(vals)
    return np.array(data),[a+"/"+k for a,k in pairs]


def run(ref,out):
    out.mkdir(exist_ok=False,parents=True);(out/"mesh").mkdir()
    b=Bench(ref);W=b.l["twin_wheel"];J=b.J;short=[0,17,93,107,117,129,148,173,199,214,245,323,452,570,688,736,763,905]
    opts=[]
    for deg in (18.,52.,87.,125.):
        p,m=index(b,deg,-.98,0);mx=p["port_mount"]+p["star_mount"]
        up=[turn(J,a) for a in (0.,25.,55.,80.,110.,119.15)]
        folds=max(hit(tf(p["leg"],Q),mx) for Q in up);bare=max(hit(tf(p["bar"],Q),b.hard) for Q in up)
        outside=volume((p["star_mount"]+p["port_mount"])-b.m["native"])
        k=p["return_key"];shift=k.translate(-1.24*Y)
        cost=20*folds+10*bare+15*outside+5*max(hit(k,mx),hit(shift,mx))
        opts.append((cost,deg,p,m,folds,bare,outside))
    _,_,ix,meta,_,_,_=min(opts,key=lambda x:x[0]);choices=[]
    for r in [(1,y,z,lift,a) for y,z,lift,a in [(1.52,8.07,.62,88.),(1.78,8.13,.84,91.),
             (1.90,7.89,1.10,89.),(2.00,7.94,.91,87.),(1.62,7.74,.94,86.)]]:
        dd,grab=shutter(b,r);A=dd["A"];rail=dd["A_rail"];Q=qdoor(r,1.)
        flight=tf(ix["leg"]+W.translate(b.C-b.L),turn(J,119.15))
        qs=[qdoor(r,f) for f in (0.,.17,.34,.48,.68,.86,1.)]
        sh=max(hit(tf(b.A,q),b.skin) for q in qs)
        body=max(hit(tf(A,q),b.hard) for q in qs)
        rig=max(hit(tf(A,q),flight) for q in qs)
        gate=max(hit(tf(A,q),rail) for q in qs)
        lower=max(hit(tf(A,Q),tf(ix["leg"],turn(J,t))) for t in (0.,50.,90.,119.15))
        score=50*sh+12*body+6*rig+3*gate+9*lower
        choices.append((score,r,dd,grab,[sh,body,rig,gate,lower]))
    _,r,door,grab,_=min(choices,key=lambda a:a[0])
    assets={}
    for name,obj in {**ix,**door,"hardL":b.H["L"]+ix["port_mount"],
          "hardR":b.H["R"]+ix["star_mount"]+door["A_rail"],"wheel":W,"F":b.m["F"],
          "A.skin":b.A,"F.skin":b.Fs}.items():
        assets[name]=write_mesh(out,name,obj)
    im=fileset(out,assets);ix={k:im[k] for k in ix};door={k:im[k] for k in door}
    vals,labels=screen(b,ix,door,r,b.rows)
    raw=out/"nose-course.npz";np.savez_compressed(raw,row0=b.rows,labels=labels,common_mm3=vals)
    summary={k:dict(first=(int(v[0]) if len(v) else None),peak_mm3=float(vv.max()),at=int(vv.argmax()),
                    count=len(v)) for k,vv in zip(labels,vals.T) for v in [np.flatnonzero(vv>1e-7)]}
    wheel_free=hit(tf(ix["leg"],turn(J,119.70)),ix["tips"])
    om=hit(tf(ix["leg"]-ix["bar"],turn(J,119.70)),ix["tips"])
    # Prove actual nominal contacted solids, not only the threshold crossing
    # of virtual planes. Return a hold status even on clean samples.
    ports=[len(counts(im[k])) for k in ("hardL","hardR")]
    print("N inboard opposed index",meta,"119.70 wheel removed/tips vs bar removed",wheel_free,om,flush=True)
    print("N attached inward shutter",r,"headed pull",grab,"root components",ports,flush=True)
    print("Installed N necessary complete rows",summary,flush=True)
    put(out/"fit.json",dict(sources=b.sources,assets=assets,host_cuts=b.cuts,clock=meta,door=r,
        J=J.tolist(),C=b.C.tolist(),L=b.L.tolist(),raw=[raw.name,digest(raw)],rows=len(b.rows),
        clock_options=[[d,fo,ba,ou] for sc,d,p,m,fo,ba,ou in opts],
        shutter_options=[[list(v),metrics] for sc,v,dd,g,metrics in choices],
        head_escape_mm3=grab,host_components=ports,stop_11970_no_wheel_mm3=wheel_free,
        bar_deleted_mm3=om,interference=summary,
        scope="Registered nose subassembly of five-unit build, not a release. Actual attached "
              "cam-slot takeoffs; no independent seat, return preload, deposited play, press or "
              "load credit from CAD samples. Door couples only on its own independent mechanism.",
        qualifies=False))
    return 1 if vals.max()>1e-7 else 2


if __name__=="__main__":sys.exit(run(*(Path(s).resolve() for s in sys.argv[1:])))
