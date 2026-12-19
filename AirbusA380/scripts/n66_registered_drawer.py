"""Installed N trial: upper-sector flag, returning catch and a full aft drawer.

python -B n66_registered_drawer.py SIDE56 NEW_DIR
Axes, press travel, wheel and both actual door skins are in aircraft FS, mm.
No donor shutter fitting or tyre is used as the new J1 stop. No print output.
"""
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from shapely.geometry import LineString

from n65_index_tray import Bench, I, TH, X, Y, Z, allof, box, checked, complete, cyl, digest, geom, glass, hit, hull, load, mv, patch, put, read, tf, turn, volume, write_mesh


def radial(J,ang,xx,yy,zz,dx,dy,dz):
    return tf(box(J+[xx,yy,zz],[dx,dy,dz]),turn(J,ang))


def arc(J,r1,r2,y1,y2,a,b):
    a0=np.radians(np.linspace(a,b,int(np.ceil((b-a)/.65))+1))
    cs=np.column_stack([np.sin(a0),np.cos(a0)])
    ring=np.vstack([r2*cs,r1*cs[::-1]])
    sec=geom().CrossSection([ring],geom().FillRule.EvenOdd)
    return sec.extrude(y2-y1).transform(np.array([[1.,0,0,J[0]],[0,0,-1.,y2],[0,1.,0,J[2]]]))


def journal(b):
    J=b.J
    def rod(r,l,h):return cyl(J,r,l,h)
    def fil(s,x,y,z,sz):return box(J+[x,s*y,z],sz)
    def block(x,y,z,sz):return box(J+[x,y,z],sz)
    al=-TH/2;au=al+TH;ys=-2.14;t=.98;w=.46;r0,r1=1.74,2.77
    flag=radial(J,al,0.,ys,1.77,.92,t,2.00)
    # Keep the J1 axis WITHOUT a shaft or crossmember in the shutter or
    # withdrawn-catch corridors. A finite annular T-runner on starboard
    # sweeps through a closed coaxial bearing; its headed runner never
    # leaves the conforming rails. A single port flag takes both stops.
    # The complete Run67 flyover crossed the released catch by 1.06772 mm³.
    l0,l1=1.77,2.71
    neck_arc=arc(J,l0,l1,.49,2.48,al-12.,al+12.)
    runner=arc(J,1.02,3.44,2.235,3.105,al-12.,al+12.)
    crossbar=radial(J,al,0.,-.48,2.24,.85,3.94,.88)
    # Preserve the native lower to above all 15 camera sections. Only the
    # hidden graft is built anew. Its foot is cut from real existing stock.
    lower=b.l["leg"].trim_by_plane(-Z,-7.42)
    foot=lower^box([13.40,.08,7.23],[1.68,1.15,.42])
    head=block(.05,.13,-.34,[1.26,1.22,.72])
    attachment=crossbar^block(-1.94,.12,1.16,[1.40,1.23,1.12])
    neck=hull(foot,head)+hull(head,attachment)
    leg=glass(allof([lower,neck,neck_arc,runner,flag,crossbar]))
    bonds=[hit(neck,lower),hit(neck,crossbar),hit(flag,crossbar),
           hit(crossbar,neck_arc),hit(neck_arc,runner)]
    if min(bonds)<=.07:raise ValueError(("missing shaft or lower bond",bonds))

    aa,bb=al-20.,au+20.
    tr=lambda r,R,y,Y:arc(J,r,R,y,Y,aa,bb)
    front=tr(.53,1.52,1.13,1.975)+tr(2.965,4.58,1.13,1.975)
    radial_walls=tr(.13,.775,1.75,3.73)+tr(3.69,4.58,1.75,3.75)
    back=tr(.13,4.58,3.355,4.19)
    endcaps=[arc(J,.16,4.55,1.18,3.60,lo,hi) for lo,hi in ((aa,aa+2.10),(bb-2.10,bb))]
    bed=allof([front,radial_walls,back,*endcaps])
    land=bed^block(0.,3.84,3.96,[1.45,.64,1.02])
    rear=b.H["R"]^block(.12,4.80,4.08,[1.35,1.40,1.25])
    if min(volume(land),volume(rear))<.09:raise ValueError("floating J1 race")
    right=glass((bed+hull(land,rear))^b.m["native"])
    def working(angle,sg,y,dy):
        return radial(J,angle,sg*(w+.45),y,(r0+r1)/2,.90,dy,r1-r0)
    fixed=[];backs=[];keys=[];keybacks=[]
    for ang,sg,ka in ((al,-1,al),(au,1,al+119.15)):
        # The opposing faces live on opposite sides of ONE flag. There is
        # no second end of a diametric bar entering an occupied sector.
        f=working(ang,sg,ys,t).trim_by_plane(Z,9.74);fixed.append(f)
        # Separate the load path from the swept lane before turning it
        # radially inward. Finished faces are not extended circumferentially.
        end=f.translate([0.,-.93,0.])
        xx,yy,zz=bounds(f).mean(0)
        root=b.H["L"]^box([xx+sg*.21,-4.71,zz+.19],[1.08,1.42,1.13])
        outboard=working(ang,sg,-3.44,.80).trim_by_plane(Z,9.74)
        if volume(root)<.06:raise ValueError(("tip root",volume(root)))
        backs.extend([hull(f,end),hull(outboard,root)])
        # .58 mm of engagement, then .75 mm of *actual direct* release in
        # -Y. Full-thickness body/leg on either side of the contacted lane.
        q=working(ka,-sg,-2.53,.96);keys.append(q)
        tail=q.translate([0.,-.73,0.])
        keybacks.append(hull(q,tail))
    bridge=block(0.,-3.42,2.79,[4.96,.89,.92])
    for q in keys:
        end=q.translate([0.,-.79,0.])
        side=np.sign((end.bounding_box()[0]+end.bounding_box()[3])*.5-J[0])
        boss=bridge^block(side*1.76,-3.46,2.79,[1.16,.85,.82])
        keybacks.append(hull(end,boss))
    key=glass(allof([bridge,*keybacks]))
    # Actual stiff slide with a square X/Z guide. The fork moves .75 in
    # the sleeve; both axial shoulders stay outside it at both commands.
    # The long receiver is offset upward, never through the rotating flag.
    axis=4.75
    pillar=block(0.,-3.42,3.77,[1.06,.90,2.23])
    stem=block(0.,-2.25,axis,[.92,3.04,.92])
    head=block(0.,-.69,axis,[1.72,.60,1.73])
    blocker=block(0.,-3.44,axis,[1.72,.58,1.73])
    key=glass(allof([key,pillar,stem,head,blocker]))
    sleeve=block(0.,-2.27,axis,[2.65,.91,2.68])-block(0.,-2.27,axis,[1.36,1.14,1.36])
    anchor=sleeve^block(0.,-2.27,axis+1.10,[1.48,.72,.65])
    take=b.H["L"]^block(0.,-2.27,6.12,[1.28,.82,.79])
    guide=sleeve+hull(anchor,take)
    port=glass(allof([*backs,guide]));star=right
    contact=[]
    for deg,a,sg,face,op,k in [(0.,al,-1,fixed[0],port,"down-stop"),(TH,au,1,fixed[1],port,"up-stop"),
                (0.,al,1,keys[0],key,"down-return"),(119.15,al+119.15,-1,keys[1],key,"up-return")]:
        R=turn(J,a);P=(R@np.r_[J+[sg*w,ys,(r0+r1)/2],1.])[:3];n=sg*R[:3,0]
        plane=lambda m,d:patch(m,P,n,Y,np.cross(n,Y),d)
        area=(plane(tf(leg,turn(J,deg)),1)&plane(op,-1)).area
        contact.append(dict(name=k,deg=deg,area_mm2=area,plane_point=P.tolist(),normal=n.tolist()))
    return dict(leg=leg,flag=flag,runner=runner,lower=lower,port=port,star=star,
                stop_faces=allof(fixed),return_faces=allof(keys),key=key,
                key_sleeve=guide,upper_bridge=crossbar),dict(graft_bonds=bonds,faces=contact,stroke=-.75,
                concentric_J1_T_guide=dict(radius_mm=[1.02,3.44],axial_gap=.25,throat_mm=[1.52,2.965]))


def law(r,f):
    """Unseat the aft edge IN first, then slide the intact panel aft."""
    if isinstance(r,dict):
        if r["type"]!="registered conjugate slots":raise ValueError("unrecognized shutter command")
        knots=np.asarray(r["knots"]);x,z,a=[np.interp(f,knots[:,0],knots[:,i]) for i in (1,2,3)]
        return mv([x,0.,z])@turn(np.asarray(r["pivot"]),a)
    dx,dz,lift,ang,pivot=r
    u=min(1.,f/.30);v=np.clip((f-.30)/.70,0.,1.)
    return mv([dx*v,0.,lift*u+dz*v])@turn(np.array([pivot,0.,7.75]),ang*u)


def drawer(b,r,vertical_takeoff=False):
    # One central load spine and two oppositely facing captive journals.
    # The two 2-D slots are conjugate paths of their *particular* pins;
    # never use one generic slot rotated on the second cheek.
    root=b.A^box([15.49,.07,7.37],[1.04,1.14,.73])
    first=box([17.14,-.16,8.64],[.91,.92,.86])
    if vertical_takeoff:
        # A low diagonal from the old aft root crosses BOTH uncut halves
        # at x16.27. Rise inside the door outline before travelling aft.
        root=b.A^box([15.12,.02,7.48],[.96,1.02,1.28])
        post=box([15.11,.02,8.48],[.91,.94,.87])
        spine=glass(hull(root,post)+hull(post,first))
    else:spine=hull(root,first)
    moving=[spine]
    carriers={};heads={};pins={};centres={};traps={}
    for s,x,h in ((-1,17.92,11.38),(1,18.85,12.23)):
        side="L" if s<0 else "R"
        P=np.array([x,0.,h])
        def part(rr,l,u):
            low,high=sorted([s*l,s*u]);return cyl(P,rr,low,high)
        pin=part(.50,.26,2.73);heel=part(.99,.31,.89);outer=part(.99,2.29,2.86)
        hub=box([x,s*.59,h],[.94,.76,.94]);arm=hull(first,hub)
        moving.extend([arm,heel,outer,pin]);pins[side]=pin;heads[side]=outer
        if isinstance(r,dict):
            ff=np.unique(np.r_[np.linspace(0,1,121),np.asarray(r["knots"])[:,0]])
        else:ff=np.r_[np.linspace(0,.30,17),1.]
        c=np.array([(law(r,f)@np.r_[P,1])[[0,2]] for f in ff])
        line=LineString(c);outer2=line.buffer(1.62,quad_segs=20);slot=line.buffer(.755,quad_segs=20)
        track=outer2-slot
        if track.geom_type!="Polygon" or len(track.interiors)!=1:raise ValueError("lost head capture")
        section=geom().CrossSection([np.array(t.coords)[:-1] for t in (track.exterior,*track.interiors)],geom().FillRule.EvenOdd)
        # Extrude into -Y from the upper Y plane (positive determinant).
        hi=max(s*1.185,s*2.015)
        rail=section.extrude(.830).transform(np.array([[1.,0,0,0],[0,0,-1.,hi],[0,1.,0,0]]))
        # Top edge of the rail roots independently to its real ceiling on
        # the matching side. Backing never crosses a head's axial lane.
        rx=c[-1,0]-.55; rz=c[-1,1]+1.25
        toe=rail^box([rx,s*1.62,rz],[1.12,.73,.77])
        cap=b.H[side]^box([24.62,s*1.62,rz+1.25],[.97,.79,.91])
        if min(volume(toe),volume(cap))<.06:raise ValueError(("unrooted rail",side,rx,rz,volume(toe),volume(cap)))
        carriers[side]=glass(rail+hull(toe,cap))
        centres[side]=P.tolist();traps[side]=hit(outer.translate(-s*.65*Y),rail)
    metal=glass(allof(moving));A=glass(b.A+metal)
    return dict(A=A,A_metal=metal,railL=carriers["L"],railR=carriers["R"]),dict(
          centres=centres,head_pull_mm3=traps,skin_root_mm3=hit(root,spine))


def bounds(m):return np.array(m.bounding_box()).reshape(2,3)


def spring(w):
    """Fixed-guided return, active solid at this *particular* key stroke."""
    x0,x1=14.75,23.41;yc=-3.46;zc=12.40;wid=.84;ht=.93
    ts=np.linspace(0.,1.,25)
    v=[[x0+t*(x1-x0),yc-w*(1-3*t*t+2*t**3)+j*wid/2,zc+k*ht/2]
       for t in ts for j,k in ((-1,-1),(1,-1),(1,1),(-1,1))]
    f=[(0,2,1),(0,3,2)];n=4*(len(ts)-1)
    for i in range(len(ts)-1):
        for j in range(4):
            a=4*i+j;d=4*i+(j+1)%4;f.extend([(a,d,d+4),(a,d+4,a+4)])
    f.extend([(n,n+1,n+2),(n,n+2,n+3)])
    return glass(geom().Manifold(geom().Mesh64(np.array(v),np.array(f,dtype=np.uint64))))


def skin_cells(m):
    lo,hi=bounds(m);arr=[]
    for yl,yh in zip(np.linspace(lo[1]-.001,hi[1]+.001,5)[:-1],np.linspace(lo[1]-.001,hi[1]+.001,5)[1:]):
        for xl,xh in zip(np.linspace(lo[0]-.001,hi[0]+.001,5)[:-1],np.linspace(lo[0]-.001,hi[0]+.001,5)[1:]):
            c=m^box([(xl+xh)/2,(yl+yh)/2,8.0],[xh-xl,yh-yl,9.0])
            if volume(c)>1e-8:arr.append(c)
    return arr


def trimmed_hosts(b,A,r,met):
    """Only alter material proven deep enough; NEVER use a clamp to make a cut pass."""
    cells=skin_cells(b.A)+[met]
    Q=[law(r,f) for f in np.r_[0.,.10,.20,.30,1.]]
    allowance=.165
    # For rotation Δθ, every material point stays inside the convex hull of
    # the endpoints plus r(1−cos(Δθ/2)); for the later translation sag=0.
    a=np.deg2rad(abs(r[3])/3)
    vs=A.to_mesh64().vert_properties[:,:3]
    rad=np.linalg.norm(vs[:,[0,2]]-np.array([r[-1],7.75]),axis=1).max()
    sag=float(rad*(1-np.cos(a/2)));pay=allowance+sag
    pocket=[]
    for cell in cells:
        vv=[tf(cell,t) for t in Q]
        for l,h in zip(vv,vv[1:]):
            c=hull(l,h);pocket.append(c.minkowski_sum(box([0,0,0],[2*pay]*3)))
    # The upper ring of the new carriage also needs a pocket in the
    # original INTERNAL bridge at X11.3/Z12.42. This is the entire bounded
    # axial/radial runner sweep, not its midstroke intersection alone.
    runner_tool=arc(b.J,.79,3.69,2.035,3.305,-85.,85.)
    tool=glass(allof(pocket+[runner_tool]));hosts={};rec={}
    win=box([16.0,0.,11.0],[27.,17.,20.])
    # A cube contains the required .60-mm ball; the allowed removal is
    # conservative at the rolled skin. Any residual obstruction in the
    # UNcut material still fails the real operating test below.
    safe=(b.m["native"]^win).minkowski_difference(box([0,0,0],[1.206]*3))
    if safe.is_empty():raise ValueError("no licensed internal stock")
    guarded=allof([b.get(k+s) for s in "LR" for k in ("guideF","seatF")])
    die=glass((tool^safe)-guarded.minkowski_sum(box([0,0,0],[.010]*3)))
    for s in "LR":
        # Old aft-guide/seat islands must be classified before removal.
        # Empty and cavity shells are not discarded or silently selected.
        H=b.H[s];islands=[];extra=[];large=max(H.decompose(),key=lambda m:m.volume())
        old=allof([b.get("guideA"+s),b.get("seatA"+s)])
        if s=="R":
            # R39's actual scarfed right seat was installed .126 lower.
            # Its residual .00557232 mm³ is wholly in that translated
            # seat, wholly in the donor, and has zero common with bareR.
            old+=b.get("seatAR").translate(-.126*Z)^box([11.62,1.79,8.7],[1.40,1.23,1.3])
        for c in H.decompose():
            v=c.volume()
            if v<=1e-8 or v>=large.volume()-1e-8:continue
            gap=c.min_gap(b.outside,5.);miss=volume(c-old.minkowski_sum(box([0,0,0],[.12]*3)))
            if gap<.60 or miss>1e-7 or hit(c,guarded)>1e-7:raise ValueError(("nonretired island",s,v,gap,miss))
            islands.append([v,gap]);extra.append(c.minkowski_sum(box([0,0,0],[.002]*3)))
        H=glass(H-allof(extra)) if extra else H
        original_hit=H^tool
        removal=H^die;depth=removal.min_gap(b.outside,4.) if volume(removal)>1e-8 else 4.
        fore=hit(removal,guarded)
        allowed=depth>=.60 and fore<=1e-7
        hosts[s]=glass(H-die) if allowed else H
        rec[s]=dict(attempt_mm3=volume(removal),depth=depth,fore_hit=fore,applied=allowed,
                    unlicensed_tool_stock_not_cut_mm3=volume(original_hit-die),removed_obsolete_islands=islands,
                    angular_sag=sag,paid=pay)
    return hosts,rec


def decide(b,ix):
    # Reject by actual registered article, not volume of a box/ellipse.
    H=b.hard;up=tf(ix["leg"],turn(b.J,119.15))
    W=b.l["twin_wheel"].translate(b.C-b.L);Uw=tf(W,turn(b.J,119.15))
    ground=ix["port"]+ix["star"]
    trials=[]
    for a,l in ((-6.,.27),(-9.,.17),(-7.,.45),(-4.,.55),(-4.,.75),(-3.,.84),
                (-2.,.95),(-1.,1.04),(0.,1.13),(-5.,.85),(-3.,.94)):
        for dz in (-.28,0.,.14):
            r=(6.18,dz,l,a,10.96);ss=[tf(b.A,law(r,f)) for f in (0.,.12,.24,.30,.38,.48,.58,.64,.70,.77,.90,1.)]
            ixhit=max(hit(o,up)+hit(o,ground)+hit(o,ix["key"])+hit(o,Uw) for o in ss)
            ming=min(min(o.min_gap(up,.4),o.min_gap(ground,.4)) for o in ss)
            intersections=[o^H for o in ss]
            wall=min([i.min_gap(b.outside,3.) for i in intersections if volume(i)>1e-8] or [3.])
            score=100*ixhit+15*max(0.,.78-wall)+max(0.,.24-ming)+.005*max(map(volume,intersections))
            trials.append((score,r,dict(gear_or_lock=ixhit,gap=ming,wall=wall)))
    return sorted(trials,key=lambda t:t[0])


def topo(m):
    return sorted([float(p.volume()) for p in m.decompose() if abs(p.volume())>1e-8],reverse=True)


def spring_foot(hosts,offset_y=0.):
    root=box([23.39,-3.46+offset_y,12.40],[.63,1.10,1.21])
    target=hosts["L"]^box([23.62,-4.43,12.54],[.92,1.42,1.20])
    if volume(target)<.09:raise ValueError("unrooted J1 return spring")
    return glass(root+hull(root,target))


def run(ref,out,substitute=None,spring_foot_dy=0.):
    out.mkdir(parents=True,exist_ok=False);(out/"mesh").mkdir()
    b=Bench(ref);ix,meta=journal(b)
    print("Index faces and bonds",meta,flush=True)
    if substitute is None:
        choices=decide(b,ix);print("Door laws (rank only)",choices[:3],flush=True)
        _,r,_=choices[0];dr,dm=drawer(b,r);hosts,mach=trimmed_hosts(b,dr["A"],r,dr["A_metal"])
    else:choices,r,dr,dm,hosts,mach=substitute(b,ix)
    # The *stow* cams opposed the now-retired tyre V. The rear J1 flag and
    # returned key take both signs instead. Preserve each donor's own real
    # integrated root, explicitly account for the original struck geometry,
    # and keep the independent forward shutter pawl and its register intact.
    cams={s:b.m["cam"+s].trim_by_plane((-1 if s=="L" else 1)*Y,2.88) for s in "LR"}
    for s in "LR":
        if len(topo(cams[s]))!=1 or hit(cams[s],hosts[s])<.08:raise ValueError("unrooted retired cam boss "+s)
    root=spring_foot(hosts,spring_foot_dy);flex={};srec={}
    L=23.41-14.75;t=np.linspace(0.,1.,1001)
    slope=.75*6*t*(1-t)/L;curv=.75*abs(12*t-6)/L**2
    strain=np.sqrt(1+slope**2)-1+.42*curv
    bound=float(max(strain)+(.75**2*9/L**2+.42*.75*12/L**2)*.0005)
    if bound>.03:raise ValueError(("return leaf exceeds 3%",bound))
    for q in sorted(set(float(c["command"]["O1stroke"]) for c in b.cmd)):
        m=spring(q);key=ix["key"].translate(-q*Y);flex[q]=m
        # A bonded end is not a forbidden collision. The rest of the beam
        # must clear the actual fixed structural stock, not an empty scene.
        vals=[hit(key,m),hit(root,m),hit(m-root,hosts["L"]+ix["port"]),
              hit(m,dr["railL"]+dr["railR"])]
        if min(vals[:2])<=.04:raise ValueError(("disconnected return",q,vals))
        srec[str(q)]=vals
    fs={s:glass(hosts[s]+ix["port" if s=="L" else "star"]+dr["rail"+s]+cams[s]+
          (root if s=="L" else geom().Manifold())) for s in "LR"}
    O={**ix,**dr,"hardL":fs["L"],"hardR":fs["R"],"skin":b.A,"F":b.m["F"],
       "bareL":hosts["L"],"bareR":hosts["R"],"wheel":b.l["twin_wheel"],
       "wheelC":b.l["twin_wheel"].translate(b.C-b.L),"spring_root":root,"spring0":flex[0.],
       "spring075":flex[.75],**{"cam_root"+s:m for s,m in cams.items()}}
    assets={k:write_mesh(out,k,m) for k,m in O.items()};O={k:load([out/p,h]) for k,(p,h) in assets.items()}
    print("Paid machining and signed components",mach,{k:topo(O[k]) for k in ("hardL","hardR","leg","key","A")},flush=True)
    p=checked(b.sources["table"]);bm=checked([p.parents[1]/"manifest.json","ad82cde577ab697a84b960043e2ae25bb45f92cc3125c61d90665ec2d7f7db5c"])
    mats=read(bm)["materials"];bank={}
    for n in ("pawlF","camL","camR"):
        j=b.names.index(n);bank[n]={}
        for mid in np.unique(b.ids[:,j]):
            z=mats[int(mid)];a=z["active"];name=f"{n}.{mid}"
            if z["role"]!=n:raise ValueError("wrong material")
            O[name]=load([bm.parent/a["path"],a["sha256"]]);bank[n][int(mid)]=name
    pairs=[(k,g) for k in ("leg","wheelC","key","A") for g in ("hardL","hardR","F","pawlF","spring")]
    # The original full bank is a comparator, never silently included as a
    # second working spring after transferring the reaction to the new key.
    pairs=[z for z in pairs if z!=("key","spring")]+[("wheelC","camL"),("wheelC","camR")]
    pairs+=[("leg","key"),("A","leg"),("A","wheelC"),("key","A"),("key","wheelC"),
            ("leg","stop_faces"),("leg","return_faces"),("A","railL"),("A","railR"),
            ("A","bareL"),("A","bareR"),("A","port"),("A","star")]
    @lru_cache(maxsize=None)
    def intersect(n,k,qs):
        return hit(tf(O[n],np.frombuffer(qs,float).reshape(4,4)),O[k])
    def pose(i):
        c=b.cmd[i]["command"];G=turn(b.J,float(c["phi"]))
        active={k:(k,T) for k,T in [("leg",G),("wheelC",G),("A",law(r,float(c["Afraction"]))),
                ("key",mv(-float(c["O1stroke"])*Y)),("return_faces",mv(-float(c["O1stroke"])*Y))]}
        w=float(c["O1stroke"]);sname="active-flex-"+str(w);O[sname]=flex[w];active["spring"]=(sname,I)
        for n in ("F",*bank):
            j=b.names.index(n);active[n]=(bank[n][int(b.ids[i,j])] if n in bank else n,b.transforms[i,j])
        return active
    vals=np.empty((len(b.rows),len(pairs)),float)
    for i in b.rows:
        state=pose(i)
        for j,(n,k) in enumerate(pairs):
            m,M=state.get(n,(n,I));g,G=state.get(k,(k,I))
            rel=np.linalg.solve(G,M) if not np.array_equal(G,I) else M
            vals[i,j]=intersect(m,g,np.ascontiguousarray(rel).tobytes())
    if np.max(abs(vals[-1]-vals[0]))>1e-7:raise ValueError("changed complete return pose")
    raw=out/"registered.npz";names=["/".join(z) for z in pairs]
    np.savez_compressed(raw,row0=b.rows,labels=names,common_mm3=vals)
    report={}
    for j,k in enumerate(names):
        v=vals[:,j];idx=np.flatnonzero(v>1e-7);i=int(v.argmax());rec=dict(
            peak=float(v[i]),at=i,phase=b.cmd[i]["command"]["phase"],first=int(idx[0]) if len(idx) else None,
            n=len(idx),flight=float(v[0]),down=float(v[905]))
        if len(idx):
            a,c=pairs[j];state=pose(i);a,T=state.get(a,(a,I));c,V=state.get(c,(c,I))
            witness=tf(O[a],T)^tf(O[c],V)
            rec.update(box_FS=list(witness.bounding_box()),depth=witness.min_gap(b.outside,5.))
        if k in ("wheelC/camL","wheelC/camR"):k="retired-control/"+k
        report[k]=rec
    p=O["port"];tips=O["stop_faces"];flag=O["flag"];leg=O["leg"];key=O["key"]
    probe={}
    for theta in (-.25,0.,.25,119.15,119.40,TH,119.70):
        g=tf(leg,turn(b.J,theta));f=tf(flag,turn(b.J,theta))
        probe[str(theta)]=dict(stop=hit(g,tips),whole_port=hit(g,p),key=hit(g,key),
            stop_without_flag=hit(tf(leg-flag,turn(b.J,theta)),tips),
            after_face_delete=hit(g,p-tips),flag_only=hit(f,tips))
    for k in ("-0.25","119.7"):
        if probe[k]["stop"]<=1e-5 or probe[k]["stop_without_flag"]>1e-7:raise ValueError(("false stop attribution",k,probe[k]))
    if min(dm["head_pull_mm3"].values())<.05:raise ValueError(("head escapes",dm))
    old=[report["retired-control/wheelC/cam"+s]["peak"] for s in "LR"]
    if min(old)<.04:raise ValueError(("missing original trapped wheel control",old))
    print("NEGATIVE CONTROL OK restore old tyre-stow tips, both strike same wheel",old,flush=True)
    print("NEGATIVE CONTROL OK beyond both fixed stops, wheel absent; flag suppressed",probe["-0.25"],probe["119.7"],flush=True)
    print("NEGATIVE CONTROL OK withdrawing actual heads sideways blocks travel",dm["head_pull_mm3"],flush=True)
    print("Interfering pairs",[(k,v["peak"],v["at"]) for k,v in report.items() if v["n"]],flush=True)
    receipt=dict(source=b.sources,fore_bank=[str(bm),digest(bm)],assets=assets,datum={k:getattr(b,k).tolist() for k in ("J","C","L")},
        body_components={k:topo(O[k]) for k in ("hardL","hardR","leg","key","A")},
        cuts=mach,old_cuts=b.cuts,law=r,laws=[[a,c,m] for a,c,m in choices],
        index=meta,drawer=dm,angle_controls=probe,return_leaf=dict(stroke_mm=.75,upper_strain_bound=bound,
            wrong_15mm_stroke_strain=3*.84*1.5/L**2,rows=srec,
            columns=["key_bond","root_bond","unintended_base","guide_hit"]),
        course=[raw.name,digest(raw)],rows=len(vals),
        pairs=report,qualifies=False,scope="Nominal registered solid course and stop attribution; not a clearance, "
        "seat, accessible release, load, deposited bearing, return spring, or five-unit production acceptance.")
    put(out/"fit.json",receipt)
    return 1 if any(v["n"] for k,v in report.items() if not k.startswith("retired-control")) or max(v[2] for v in srec.values())>1e-7 else 2


if __name__=="__main__":sys.exit(run(*(Path(z).resolve() for z in sys.argv[1:])))
