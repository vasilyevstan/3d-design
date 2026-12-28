"""C32 hosts: copy 6118e3d unchanged by default (AM34).

Only the explicit C32_WING=1 research path displaces the finished cuts.

The inboard wing includes the stub, both mortises, all four landing lights
and the roots of the gear sockets. Split spans at displacement knots first:
moving just the ends of long triangles leaves the old root almost straight.
"""
from pathlib import Path
import os,sys,json,shutil,math
from functools import lru_cache
import numpy as np
import trimesh

# Point at a git archive of 6118e3d:Boeing747 after replacing the shipped kit.
BASE=Path(os.environ.get("C32_BASE",Path(__file__).resolve().parents[1])).resolve()
S=2.20821875
TABLE=-1.429040625
FIVE="Fuselage_Fore_5_Alloy.stl"
WINGS=("Wing_L_1_Alloy.stl","Wing_R_1_Alloy.stl")
DROP=3.200
ACTIVE=os.environ.get("C32_WING","0")!="0"
PROFILE=os.environ.get("C32_PROFILE","REC")
KNOTS={
    "original":((40.5,-3.24,0),(50,-1.6,.120),(66.,0.,0.)),
    "REC":((25.,-3.65,.045),(30.,-3.40,.055),(34.375,-3.24,.09),
           (40.,-2.55,.13),(50.,-1.25,.115),(60.,-.30,.065),(66.,0.,0.)),
    "ALT":((37.2,-DROP,0),(45.,-2.1,.16),(55.,-.75,.105),(66.,0.,0.))
}
JOINT={"original":-DROP,"REC":-2.583,"ALT":-3.04}[PROFILE]
BREAK=float(np.float32(18*S))
# The AM6 control uses the same displacement on both skins and the LE.
# Independent overrides are functions of |Y| and the original surface
# height above the tyre plane (both in final mm); return a displacement.
FIX2=ACTIVE and PROFILE=="REC" and os.environ.get("C32_TOP","AM3")=="Fix2"
BLEND=FIX2 and os.environ.get("C32_RIM","blend")=="blend"
FAIR_MODE=os.environ.get("C32_FAIR","12.3" if FIX2 else "trim")
assert FAIR_MODE in ("trim","12.3","FB1")
ROOT=os.environ.get("C32_ROOT","b28")
assert ROOT in ("b28","S05-1","S05-2","narrow","hard")


def hermite(y,a,b,h,k,m,n):
    t=np.clip((y-a)/(b-a),0,1)
    return h+(k-h)*t*t*(3-2*t)+(b-a)*t*(1-t)*(m*(1-t)-n*t)


def delta(y,profile=PROFILE):
    y=np.abs(y)
    if not ACTIVE: return 0.*y
    knots=KNOTS[profile]
    out=np.full_like(y,knots[0][1],dtype=float)
    for (a,h,m),(b,k,n) in zip(knots,knots[1:]):
        out=np.where(y>=a,hermite(y,a,b,h,k,m,n),out)
    return np.where(y>=66,0.,out)


@lru_cache(None)
def upper_ref():
    # AM27: sample the original boolean surfaces, not a fitted fillet.
    from c32b import outline
    meshes=[trimesh.load(BASE/"stl"/k) for k in (FIVE,*WINGS)]
    edges=np.vstack([m.vertices[m.edges_unique] for m in meshes])
    edges=edges[edges[:,:,1].max(1)>20]
    stations=np.unique(np.r_[21.02,np.arange(421,1321)*.05,68.])
    z=outline(edges,stations)[:,1]
    return stations,z,(z[-1]-z[-2])/2.


def target(y):
    return np.where(y<=58.,30.72+.091819*(y-21.02),
                    hermite(y,58.,66.,34.115,34.85,.091819,upper_ref()[2]))


def upper_dz(y,z):
    stations,old,_=upper_ref()
    dz=target(stations)-old
    dz[0]=dz[-2]=dz[-1]=0.
    return np.interp(y,stations,dz)


def leading_dz(y,z):
    # LE is a single shared vertex with coincident upper and lower skin.
    # Use the straight chord between the two pinned LE elevations.
    ys=np.array([21.02,66.])
    th=S*np.interp(ys/S,[9,13,18,34.247],[3.9,5.4-.8*4/9,4.6,3.65])
    h=10.35*S+(ys-18*S)*math.tan(math.radians(7))-.10*S*np.clip((13-ys/S)/4,0,1)+.34*th-TABLE
    return np.where((y>21.02)&(y<66),np.interp(y,ys,h)-z,0.)


def lower_dz(y):
    rec=delta(y)
    if not BLEND: return rec
    lip=delta(37.555)+DROP
    return np.where(y<37.555,np.minimum(rec,-DROP),
                    rec-hermite(y,37.555,43.,lip,0.,0.,0.))


UPPER_DZ=upper_dz if FIX2 else None
LE_DZ=leading_dz if FIX2 else None


def split(t,levels):
    """Clip original triangles to consecutive strips. Don't recursively split
    diagonals: that creates a fan of needles where the panel spans are long."""
    f=np.asarray(t.triangles)
    chunks=[]
    levels=np.sort(levels)
    lo=np.searchsorted(levels,f[:,:,1].min(axis=1),side="right")
    hi=np.searchsorted(levels,f[:,:,1].max(axis=1),side="left")
    def clip(poly,y,sign):
        out=[]
        for a,b in zip(poly,poly[1:]+poly[:1]):
            if (a[1]-y)*sign>=0: out.append(a)
            if min(a[1],b[1])<y<max(a[1],b[1]):
                u,v=(a,b) if a[1]<b[1] else (b,a)
                c=u+(v-u)*((y-u[1])/(v[1]-u[1]))
                c[1]=y
                out.append(c)
        return out
    def fan(poly):
        # Give both sides of every split lamp wall the same diagonal,
        # even when the two triangles have opposite winding.
        if FIX2 and all(132<p[0]<141 for p in poly):
            j=min(range(len(poly)),key=lambda i:tuple(poly[i]))
            poly=poly[j:]+poly[:j]
        chunks.extend((poly[0],a,b) for a,b in zip(poly[1:],poly[2:]))
    for i in np.flatnonzero(hi>lo):
        poly=list(f[i])
        for y in levels[lo[i]:hi[i]]:
            lower=clip(poly,y,-1)
            fan(lower)
            poly=clip(poly,y,1)
        fan(poly)
    if not chunks: return f.copy()
    return np.concatenate([f[hi<=lo],np.asarray(chunks)])


def insert_masks(v):
    """Socket, mortise and tongue boundaries in the source frame (mm)."""
    x,y,z=v[...,0],abs(v[...,1]),v[...,2]
    sk=(x>=194.69)&(x<=202.826)&(y>=31.195)&(y<=37.556)&(z>=21.804)&(z<=26.255)
    slot=(x>=162.038)&(x<=181.782)&(y>=29.70)&(y<=BREAK+.00001)&(z>=24.246)&(z<=29.37)
    key=(x>=162.524)&(x<=181.295)&(y>=30.473)&(y<=BREAK+.00001)&(z>=24.732)&(z<=28.707)
    return sk,slot,key


def rim(v):
    """AM9. Euclidean distance to the union of both mouth rectangles."""
    x,y=v[...,0],abs(v[...,1])
    def rect(a,b,c,d):
        return np.hypot(np.maximum(0,np.maximum(a-x,x-b)),np.maximum(0,np.maximum(c-y,y-d)))
    return np.minimum(rect(194.87531,202.82489,31.19551,37.55518),rect(194.69112,202.10909,33.51534,37.28937))


def skin_dz(v,upper=UPPER_DZ,leading=LE_DZ):
    """Same coordinate-based field on every colour and both sides of the
    old panel joint. Resolve upper and leading-edge heights separately;
    the gear seat and key surfaces are rigid overrides in the caller.
    """
    y=np.abs(v[...,1])
    lower=lower_dz(y)
    if upper is None and leading is None:
        return lower
    from c32fair import UPPER
    # build.py root_data, then wing_data to the first station past 66 mm.
    s=y/S
    spans=(9.,13.,18.,18.5,34.247)
    le=np.interp(s,spans,[58.,58+8*4/9,66.,66+14.5*.5/16.247,80.5])
    te=np.interp(s,spans,[103.,103-2.2*4/9,100.8,100.8+7*.5/16.247,107.8])
    f=np.clip((v[...,0]/S-le)/(te-le),0.,1.)
    base=10.35*S+(y-18*S)*math.tan(math.radians(7))-.10*S*np.clip((13-s)/4,0,1)
    common=[3.9,5.4-.8*4/9,4.6,4.6-.95*.5/16.247]
    th=S*np.interp(s,spans,common+[2.85])
    th_lo=S*np.interp(s,spans,common+[3.65])
    hi=lower if upper is None else upper(y,base+th-TABLE)
    nose=lower if leading is None else leading(y,base+.34*th_lo-TABLE)
    # Use the foil's shared LE and B7 fade, including its thinner
    # upper contour. The blade outside 66 mm is always frozen.
    fade=np.clip(1-f/.13,0,1)
    crown=base+th*np.interp(f,*UPPER.T)+.34*(th_lo-th)*fade
    belly=base+th_lo*np.interp(f,[0,.012,.045,.13,.28,1],[.34,.22,.11,.025,0,0])
    t=np.clip((v[...,2]-belly)/np.maximum(crown-belly,1e-6),0.,1.)
    # At the singular LE, smoothly join the belly to the swept edge.
    # On the upper contour use full Δ_hi except at the common LE.
    w=np.clip(f/.018,0.,1.)
    l=nose+(lower-nose)*np.clip(f/.13,0.,1.)
    u=nose+(hi-nose)*w
    return np.where(y>=66,0.,l+t*(u-l))


def root_dz(v,root=False):
    y=np.abs(v[...,1])
    # The outer cheek of the barrel is the colour interface at 21.01893.
    # Match the adjoining two colours there; nothing inboard of 20.31 moves.
    weight=np.clip((y-20.31)/(21.01893-20.31),0.,1.)
    # Bare root underside (build.py root_data): at and outboard of row
    # 13 the 0.1 base-unit relief at row 9 has completely faded out.
    floor=10.35*S+(y-18*S)*math.tan(math.radians(7))-.10*S*np.clip((13-y/S)/4,0,1)
    if PROFILE!="original":
        from c32fair import cap
        # AM4 fallback. Keep the underside of the existing fairing and
        # merge it into the dropped blade at the new floor. Preserve the
        # old upper silhouette *relative* to the wing at the welded edge.
        # Keep a 0.2% slope through the clipped zone so the STL remains
        # injective (at most .0073 mm below the new floor).
        dz=skin_dz(v)*weight
        base=np.minimum(0.,dz+.998*np.maximum(floor-v[...,2],0.))
        trim=(y>20.31)&(y<11.35*S)&(v[...,0]>87*S)&(v[...,0]<104*S)
        if FAIR_MODE!="trim":
            # AM31: leave the whole welded fairing band unchanged, not
            # just individual ring vertices. A different shift at the two
            # sides of its curved return would fold the bottom back on
            # itself. The .5 mm runout ends at the first REC station.
            x,z=v[...,0],v[...,2]
            body=np.clip((x-136.)/10.,0.,1.)*np.clip((27.5-z)/3.25,0.,1.)
            fade=np.clip((25.-y)/.5,0.,1.)
            old=np.where(y<=21.02,0.,base*(1.-body*fade))
            if root and ROOT!="b28":
                # AM33. Do not apply the ramp to the upper or the LE.
                # This is only F5 below the landing light apertures.
                from c32fair import station
                assert FIX2 and FAIR_MODE=="12.3"
                w=station(x/S,1)*S
                belly=(y<=w)&(z-TABLE<=18.73)
                def ease(t):
                    q=np.clip(t,0.,1.)
                    return q*q*(3.-2.*q)
                if ROOT=="S05-2":
                    f=ease((y-np.maximum(21.02,w))/8.50)
                    g=ease((x-185.)/10.)
                    limit=np.maximum(21.02,w)+8.50
                else:
                    f=ease((y-21.02)/(4. if ROOT=="narrow" else 8.50))
                    g=(x>=155.) if ROOT=="hard" else ease((x-150.)/10.)
                    limit=29.52
                forward=np.minimum(0.,dz*f+.998*np.maximum(floor-z,0.))
                contour=old if ROOT=="S05-2" else base
                blend=np.where(belly,0.,forward+(contour-forward)*g)
                # Keep the b28 singular edge and its lamp wall. Only
                # the lower contribution to the common LE is ramped.
                # The first inboard lens plane is z=23.75188, the last
                # point on the colour-matched LE is at f=0.
                fraction=(x-(58*S+(y-9*S)*8/9))/(45*S-(y-9*S)*10.2/9)
                blade=np.clip((fraction-.012)/.033,0.,1.)
                clear=np.clip((23.75188-z)/1.5,0.,1.)
                lower=(y>21.02)&(y<limit)&(x<103*S)
                base=np.where(lower,old+(blend-old)*blade*clear,old)
            else:
                base=old
            if FAIR_MODE=="FB1":
                from c32fair import skin
                top,f=skin(v[...,0]/S,y/S)
                fall=upper_dz(y,0.)
                crown=(f>=0)&(f<=1)&(body==1)&(v[...,2]>=top*S)&(fall<-.05)
                base=np.where(crown,fall,base)
        elif np.any(trim):
            x,y0,z=(v[trim]/S).T
            base=np.asarray(base)
            base[trim]+=S*(cap(x,abs(y0),z)-z)*weight[trim]
        sk,slot,_=insert_masks(v)
        return np.where(sk,-DROP,np.where(slot,JOINT,base))
    df=-DROP*np.clip((y-20.31)/(30-20.31),0,1)
    # Only the lower fairing protruding below the dropped wing remains
    # exposed; clip at their new common skin, without raising the wing.
    # Keep the transition injective where the two formerly separate
    # skins have already been welded by the base boolean.
    return np.minimum(df,.8*np.maximum(floor-v[...,2],0)-DROP*weight)


def change(t,panel=False):
    if not ACTIVE: return t
    if panel:
        # Insert a real seam on crossing edges at the exact clamp plane.
        # The control mesh gets the identical, zero-displacement seam when
        # comparing frozen geometry (no original vertex may be dropped).
        k=np.unique(np.r_[np.arange(40.,66,.5),[r[0] for r in KNOTS[PROFILE] if r[0]>40]])
        tris=split(t,k if t.centroid[1]>0 else -k)
        tris[...,2]+=np.where(insert_masks(tris)[2],JOINT,skin_dz(tris))
    else:
        # The first representable STL coordinate outside 20.31. Keep the
        # clipping edge exactly on the old plane, even after float32 export.
        lip=float(np.nextafter(np.float32(20.31),np.float32(21.)))
        cuts=np.array([lip])
        if PROFILE!="original" and abs(t.bounds[:,1]).max()>21.019:
            cuts=np.unique(np.r_[22.5,23.5,24.,np.linspace(24.25,25.05,17),
                                 25.125,np.arange(25.5,39.75,.5),30.90,34.375,37.5553,37.86])
            if FIX2:
                cuts=np.unique(np.r_[cuts,21.25,21.5,21.75,22.])
        tris=split(t,np.r_[-cuts,cuts])
        if PROFILE!="original" and t.bounds[1,0]>194 and abs(t.bounds[:,1]).max()>30.9:
            # F5 is entirely outside the frozen fuselage. Continue each
            # split to the mesh boundary to avoid T-junctions.
            assert abs(tris[:,:,1]).min()>20.31
            class Triangles: pass
            chunk=Triangles()
            chunk.triangles=tris[:,:,[1,0,2]]
            tris=split(chunk,[194.52,203.06])[:,:,[1,0,2]]
            if FIX2 and FAIR_MODE!="trim":
                # AM30c. The original fore alloy has one vertex on each
                # side .04149 proud of the Evergreen edge. Conform its Z
                # to that segment; neither silhouette nor LE is here.
                p=tris.reshape(-1,3)
                u=(abs(abs(p[:,1])-21.01893044)<1e-5)&(abs(p[:,0]-135.35714722)<1e-5)
                assert set(np.sign(p[u,1]))=={-1,1} and np.allclose(p[u,2],27.82092857)
                p[u,2]=np.interp(p[u,0],[134.48840332,136.90956116],[27.60434151,28.09001732])
                tris=p.reshape(tris.shape)
        under=FIX2 and ROOT!="b28" and abs(t.bounds[:,1]).max()>30.9 and t.bounds[1,0]>194
        if under:
            # Sample the g transition on the actual shell, including
            # long diagonals crossing the fairing. Subdivide after the
            # old displacement so that inactive faces stay coplanar.
            chunk.triangles=np.concatenate((tris[:,:,[1,0,2]],root_dz(tris)[...,None]),axis=2)
            add=split(chunk,np.arange(142.5,197.5 if ROOT=="S05-2" else 162.5,2.5))[:,:,[1,0,2,3]]
            tris=add[:,:,:3].copy()
            dz=root_dz(tris,True)
            prior=root_dz(tris)
            tris[...,2]+=np.where(dz==prior,add[:,:,3],dz)
        else:
            tris[...,2]+=np.where(abs(tris[...,1])<=lip,0.,root_dz(tris))
    tris=tris.astype(np.float32)
    v,f=np.unique(tris.reshape(-1,3),axis=0,return_inverse=True)
    f=f.reshape(-1,3)
    good=(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,2]!=f[:,0])
    m=trimesh.Trimesh(v,f[good],process=False)
    assert m.is_volume and t.body_count==m.body_count,(m.is_volume,t.body_count,m.body_count)
    return m


def shorten(m):
    # Cut straight post between the collar and the seat, not the foot/key.
    v=m.vertices.copy()
    lo=TABLE+2.49375+11.55
    hi=TABLE+2.49375+19.45
    v[:,2]-=DROP*np.clip((v[:,2]-lo)/(hi-lo),0.,1.)
    return trimesh.Trimesh(v,m.faces,process=False)


def conform_lamp(t):
    """Use the same tessellation in the light and in its finished recess.
    Different triangulations of the original planar mating faces would
    cause slivers when displaced by the non-affine chordwise field.
    """
    host=trimesh.load(BASE/"stl"/FIVE)
    a,b=t.bounds
    wall=host.triangles
    picked=np.all((wall>a-.001)&(wall<b+.001),axis=(1,2))
    contact=host.submesh([np.flatnonzero(picked)],append=True)
    exposed=trimesh.proximity.closest_point_naive(contact,t.triangles_center)[1]>.00001
    tri=np.concatenate((t.triangles[exposed],wall[picked,::-1]))
    m=trimesh.Trimesh(tri.reshape(-1,3),np.arange(3*len(tri)).reshape(-1,3))
    # On lamps 3 and 4 the source lens has one extra vertex on a straight
    # edge. Complete its one triangular boundary before applying the field.
    assert len(contact.faces)==78 and m.fill_holes() and m.is_volume and abs(t.volume-m.volume)<1e-7
    return m


def build(out):
    out=Path(out)
    geo=json.loads((BASE/"data/geometry.json").read_text())
    assert "c32_profile" not in geo,"Set C32_BASE to the archived 6118e3d Boeing747 directory"
    out.mkdir(parents=True,exist_ok=False)
    stl=out/"stl"
    shutil.copytree(BASE/"stl",stl)
    if ACTIVE:
        for g,rows in geo["parts"].items():
            for row in rows:
                name=row["stl"]
                src=BASE/"stl"/name
                if name in WINGS or (g=="Fuselage_Fore" and int(name.split("_")[2]) in (1,2,3,4,5,19,22)):
                    mesh=trimesh.load(src)
                    if FIX2 and name not in WINGS and int(name.split("_")[2])<=4:
                        mesh=conform_lamp(mesh)
                    m=change(mesh,name in WINGS)
                elif g in ("Gear_L_Wing","Gear_R_Wing") and row["feature"]=="Leg":
                    m=shorten(trimesh.load(src))
                else: continue
                m.export(stl/name)
                row["volume_mm3"]=round(m.volume,5)
                print(name,len(m.faces),row["volume_mm3"],flush=True)
        for g in ("Gear_L_Wing","Gear_R_Wing"):
            geo["gear"][g]["seat"]-=DROP/S
            geo["gear"][g]["roof"]-=DROP/S
        for j in geo["joints"]:
            if j["part"] in ("Gear_L_Wing","Gear_R_Wing"):
                j["center"][2]-=DROP/S
            elif j["part"] in ("Wing_L","Wing_R"):
                j["center"][2]+=JOINT/S
        for g in geo["grooves"]+geo["fg1"]["samples"]:
            if g["group"].startswith("Wing_"):
                for p in g["points"] if "points" in g else [g["p"]]:
                    p[2]+=float(skin_dz(np.array(p[:3])*S))/S
            elif g["feature"]=="Wing gear door outline":
                for p in g["points"] if "points" in g else [g["p"]]:
                    p[2]+=float(root_dz(np.array(p[:3])*S))/S
    geo["c32_wing"]=ACTIVE
    if FIX2:
        geo["c32_top"]=dict(profile="Fix2",frozen_tangent=upper_ref()[2],rim=BLEND,fair=FAIR_MODE)
        if ROOT!="b28": geo["c32_top"]["root"]=ROOT
    geo["c32_profile"]=PROFILE
    geo["c32_knots"]=KNOTS[PROFILE]
    (out/"geometry.json").write_text(json.dumps(geo,indent=1))
    shutil.copyfile(BASE/"data/stand31.json",out/"stand31.json")


if __name__=="__main__": build(sys.argv[1])
