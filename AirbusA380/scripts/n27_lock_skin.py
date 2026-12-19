"""Reproduce the N-F1 flight-wall check on the actual installed lock.

collect nose-native-closure2/closure.json FRESH_DIR
gate [DIR]        Exit 1 for a reproduced geometric rejection, 2 if inconclusive.
replay [DIR]      Exit 0 only for the documented rejection and its controls.
Blender -b --factory-startup --python-exit-code 1 -P n27_lock_skin.py -- blend DIR

The portable check needs numpy, shapely and manifold3d. No Blender session,
prior trial directory, reference photograph, slicer or cloud service is used.
"""
import shutil
import sys
from itertools import product
from pathlib import Path

import numpy as np

if __name__=="__main__":
    sys.dont_write_bytecode=True
    sys.path.insert(0,str(Path(__file__).resolve().parent))
from n27_bay_review import checked, digest, indices, put, read, show, turn


I=np.eye(4)


def geom():
    import manifold3d as md
    return md


def load(pair):
    with np.load(checked(pair),allow_pickle=False) as g:
        v=np.ascontiguousarray(g["v"],dtype=float)
        m=geom().Manifold(geom().Mesh64(v,np.ascontiguousarray(indices(g["f"],len(v)),dtype=np.uint64)))
    if m.status()!=geom().Error.NoError or m.volume()<=0:raise ValueError(("invalid body",pair))
    return m


def volume(m):
    if m.status()!=geom().Error.NoError or m.volume() < -1e-8:raise ValueError(("invalid Boolean",m.status(),m.volume()))
    return max(0.,m.volume())


def oriented_mesh(mesh):
    """Canonical positions and oriented triangle multiset, including duplicates."""
    v=np.asarray(mesh.vert_properties)[:,:3]
    points,ids=np.unique(v,axis=0,return_inverse=True)
    t=ids.reshape(-1)[np.asarray(mesh.tri_verts)]
    start=t.argmin(axis=1)
    t=np.take_along_axis(t,(start[:,None]+np.arange(3))%3,axis=1)
    return points,t[np.lexsort(t.T[::-1])]


def write_mesh(out,name,m):
    p=out/"mesh"/(name+".npz")
    if volume(m)<=1e-10:raise ValueError(("empty output",name))
    b=m.to_mesh64()
    with p.open("xb") as f:np.savez_compressed(f,v=b.vert_properties[:,:3],f=b.tri_verts)
    row=[str(p.relative_to(out)),digest(p)];re=load([p,row[1]])
    # Do not Boolean-subtract identical faces: on native hardR, even A-A
    # reports -0.010695 mm³. Compare the actual *oriented* material boundary.
    with np.load(p,allow_pickle=False) as g:
        if not (np.array_equal(g["v"],b.vert_properties[:,:3]) and np.array_equal(g["f"],b.tri_verts)):
            raise ValueError(("archive changed input triangles",name))
    if not all(np.array_equal(a,b) for a,b in zip(oriented_mesh(b),oriented_mesh(re.to_mesh64()))):
        # Mesh64 sometimes triangulates nearly coplanar facets differently on
        # import. Only then require the independently checked two-sided ΔV.
        if volume(m-re)+volume(re-m)>1e-7 or abs(volume(re)-volume(m))>1e-7:
            raise ValueError(("archive changed material",name))
    return row


def tf(m,T):return m.transform(np.ascontiguousarray(T[:3],dtype=float))


def apply(T,p):return np.asarray(p)@T[:3,:3].T+T[:3,3]


def triangles(m):
    b=m.to_mesh64();p=np.asarray(b.vert_properties)[:,:3][b.tri_verts]
    n=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]);a=np.linalg.norm(n,axis=1)
    keep=a>1e-12
    return p[keep],n[keep]/a[keep,None]


def polygons(shape):
    if shape.is_empty:return []
    if shape.geom_type=="Polygon":return [shape] if shape.area>1e-12 else []
    return [p for a in getattr(shape,"geoms",()) for p in polygons(a)]


def patch(m,P,n,e,f,sign):
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    tri,ns=triangles(m);rel=tri-P
    take=(sign*(ns@n)>.99999999)&(abs(rel@n).max(1)<2e-7)
    return unary_union([Polygon(np.c_[v@e,v@f]) for v in rel[take]])


def outer_tiles(native,body,side):
    """Portions of the *same* external surface on native and retained part.
    No credit for a bounding box, open aperture, engraved groove or triangle
    spanning a seam. The two affine heights agree at every clipped vertex.
    """
    from shapely.geometry import Polygon
    def pick(m):
        pp,nn=triangles(m);l,h=pp.min(1),pp.max(1)
        i=(nn[:,2]<-.55)&(l[:,0]<17.5)&(h[:,0]>12.5)&(l[:,1]<4.7)&(h[:,1]>-.6)&(l[:,2]<9.1)
        return pp[i],nn[i]
    a,n=pick(native);p,g=pick(body);l,h=p[:,:,:2].min(1),p[:,:,:2].max(1);tiles=[]
    z=lambda v,k,xy:v[0,2]-(xy-v[0,:2])@k[:2]/k[2]
    for tri,v in zip(a,n):
        poly=Polygon(tri[:,:2]);lo=tri[:,:2].min(0);hi=tri[:,:2].max(0)
        for i in np.flatnonzero(((lo<h)&(hi>l)).all(1)&((g@v)>.99999)):
            for hit in polygons(poly.intersection(Polygon(p[i,:,:2]))):
                xy=np.asarray(hit.exterior.coords)[:-1]
                if max(abs(z(tri,v,xy)-z(p[i],g[i],xy)))>.00005:continue
                if side and np.min(xy[:,1])<3.05:
                    from shapely.geometry import box
                    clipped=polygons(hit&box(0,3.05,28,12))
                    if not clipped:continue
                    hit,=clipped;xy=np.array(hit.exterior.coords)[:-1]
                tiles.append((hit,np.c_[xy,z(tri,v,xy)],-v))
    if not tiles:raise ValueError("no actual paired OML triangles")
    return tiles


def clip_depth(rect,b,c,d):
    """Intersection of a bounding rectangle with b·uv+c <= d."""
    from shapely.geometry import Polygon
    p=np.asarray(rect);a=p@b+c-d;q=[]
    for i,x in enumerate(p):
        j=(i+1)%len(p)
        if a[i]<=0:q.append(x)
        if (a[i]<0<a[j]) or (a[j]<0<a[i]):q.append(x+(p[j]-x)*a[i]/(a[i]-a[j]))
    return Polygon(q) if len(q)>=3 else Polygon()


def allowance(face,frame,tiles,levels):
    """Clip the original area on the *moving* face, not its foreshortened
    projection. Use distance along each finite physical skin triangle's
    normal. Ignoring gaps between normal prisms favours the candidate.
    """
    from shapely.affinity import affine_transform
    from shapely.ops import unary_union
    O=frame[:3,3];V=frame[:3,:2];x,y,X,Y=face.bounds
    rect=[[x-.01,y-.01],[X+.01,y-.01],[X+.01,Y+.01],[x-.01,Y+.01]]
    excluded=[[] for k in levels];best=None
    for poly,verts,n in tiles:
        b=n@V;c=(O-verts[0])@n
        # Orthogonal projection onto this plane, then its actual XY chart.
        A=(V-n[:,None]*b)[:2];o=(O-n*c)[:2]
        if abs(np.linalg.det(A))<1e-12:continue
        a=np.linalg.inv(A);off=-a@o
        reg=affine_transform(poly,[*a[0],*a[1],*off])&face
        for f in polygons(reg):
            uv=np.asarray(f.exterior.coords)[:-1];k=np.argmin(uv@b)
            # Take a material point *inside* the face, rather than a vertex
            # merely coincident with an edge on both the seat and the skin.
            inner=f.representative_point()
            pt=.98*uv[k]+.02*np.array([inner.x,inner.y])
            from shapely.geometry import Point
            if not f.covers(Point(*pt)):continue
            distance=float(pt@b+c)
            if distance<-.005:raise ValueError("unexpected registration: lock outside pressure body")
            q=O+V@pt
            if best is None or distance<best["normal_mm"]:
                best=dict(normal_mm=distance,point_FS=q.tolist(),foot_FS=(q-distance*n).tolist(),
                          inward_normal=n.tolist(),pressure_uv=pt.tolist())
            for j,d in enumerate(levels):
                if min(uv@b)+c<=d:excluded[j].append(f&clip_depth(rect,b,c,d))
    if best is None:raise ValueError("no common projection of actual lock and outer skin")
    return [float(unary_union(q).area) for q in excluded],best


def latched_float(rotor,fixed,J,angle=0.):
    """Conservative continuous translation space at the issued UP orientation.

    Every p is inside an actual fixed material cube. If p-d is in the shaft,
    translating the shaft by d penetrates the fixed owner. Subtract p-shaft
    in *displacement space*, not six independently sampled movement limits.
    """
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    md=geom()
    def cube(p,d):return md.Manifold.cube(d,True).translate(p)
    def axial(m):
        pp,nn=triangles(m);groups={}
        for t,n in zip(pp,nn):
            if abs(n[1])<.99999999 or np.ptp(t[:,1])>1e-8:continue
            k=(int(np.sign(n[1])),round(float(t[0,1]),7))
            groups.setdefault(k,[]).append(Polygon(t[:,[0,2]]))
        return {k:unary_union(v) for k,v in groups.items()}
    # Real shaft end faces and fixed returns, including both axial signs.
    shaft_ax=axial(rotor);points=[]
    for (sg,y),faces in axial(fixed).items():
        for (sh,z),other in shaft_ax.items():
            if sh==sg or abs(y-z)>.045:continue
            for inset in (0.,.012,.025):
                inner=faces.buffer(-inset) if inset else faces
                for f in polygons(inner&other.buffer(.012)):
                    if f.area<.0002:continue
                    for p in (f.representative_point(),f.centroid):
                        points.append((np.array([p.x,y,p.y]),np.array([0.,-sg,0.])))
    # Radial stop material at two distinct, actually occupied collar stations.
    for y in (-2.36,1.8):
        o=J+[0,y,0]
        for t in np.radians(np.arange(0,360,10.)):
            u=np.array([np.cos(t),0,np.sin(t)])
            for h in fixed.ray_cast(o+.75*u,o+.85*u):
                if np.dot(h.normal,u)<-.1:points.append((np.array(h.position),u))

    span=.36;domain=cube([0.]*3,[2*span]*3);allowed=domain;witnesses=[];seen=set()
    swing=2*np.sin(np.radians(angle)/2)
    for base,direction in points:
        # A registered J1 turn through β does not move Y. Pay its entire
        # possible XZ movement (including d) to a box of actual fixed
        # material. There is no assumption of independent axis-wise play.
        radius=np.linalg.norm((base-J)[[0,2]])+np.sqrt(2)*span+.2
        embed=.0035+(2.0*swing*radius if abs(direction[1])<.9 else 0.)
        p=base+embed*direction
        key=tuple(np.round(p,9))
        if key in seen:continue
        seen.add(key)
        half=.0005+swing*(np.linalg.norm((p-J)[[0,2]])+np.sqrt(2)*span)
        bead=cube(p,[2*half,.001,2*half])
        if volume(bead-fixed)>1e-14 or abs(volume(bead^fixed)-bead.volume())>1e-14:continue
        roi=cube(p,[2*span+.012]*3)
        piece=rotor^roi
        if volume(piece)<1e-9:continue
        M=-I.copy();M[3]=I[3];M[:3,3]=p
        allowed=allowed-tf(piece,M);witnesses.append(p.tolist())
    if not witnesses or allowed.is_empty():raise ValueError("lost registered latched pose or no material witnesses")
    # Verify a finite neighbourhood of home is not removed by the certificate.
    seed=cube([0]*3,[.0004]*3)
    if volume(seed-allowed)>1e-13:raise ValueError("wrong sign in configuration-space subtraction")
    box=np.asarray(allowed.bounding_box()).reshape(2,3)
    bits=[v for v in allowed.decompose() if v.volume()>0 and volume(seed-v)<1e-13]
    if len(bits)!=1:raise ValueError("ambiguous component containing the registered pose")
    home=np.asarray(bits[0].bounding_box()).reshape(2,3)
    width=float(np.linalg.norm(np.max(np.abs(home),axis=0)))
    inner=cube([0.]*3,[.11]*3);outer=cube([0.]*3,[.12]*3)
    rim=allowed^(outer-inner);inner_box=np.asarray((allowed^outer).bounding_box()).reshape(2,3)
    probe=np.array([0.,0.,.15]);paid=volume(rotor.translate(probe)^fixed)
    if paid<=.01 or volume(cube(probe,[.001]*3)-domain)>1e-14:raise ValueError("insensitive missing housing control")
    print(f"N UP ±{angle:.2f}° rotation, ±{span:.2f} mm translation search cube: {len(witnesses)} fixed material witnesses; "
          f"home-component bounds {home.round(6).tolist()}. NEGATIVE CONTROL OK remove housing: "
          f"+.150 Z admitted, installed common {paid:.6f} mm³.")
    return dict(search_half_mm=span,J1_half_angle_deg=angle,translation_bbox_mm=box.tolist(),home_bbox_mm=home.tolist(),
                escape_shell_empty=bool(rim.is_empty()),escape_shell_mm=[.055,.060],
                enclosed_bbox_mm=inner_box.tolist(),
                trapped=bool(abs(home).max()<span-1e-5),home_norm_upper_mm=width,witnesses_FS=witnesses,
                restored_dz_0150_common_mm3=paid,
                scope="Component at registered UP, original latched housing; not a separately located or disengaged lock.")


def collect(closure,out):
    from n27_cartridge_install import registered_install
    c=read(closure);ins=read(checked(c["source"]));article=read(checked(ins["remachined_j1"]))
    if ins["remachined_j1"]!=c["article"]:raise ValueError("different door/gear build")
    ret=read(checked(article["upper_return"]["source"]));s=read(checked(ret["strict_field"]))
    if ret["strict_field"]!=article["original_lock_fields"]["-1"]:raise ValueError("different lock register")
    T=np.asarray(s["work_to_FS"]);reg=registered_install(ins);repair=article["guarded_repair"]
    # The bank matrices are for file-space geometry; the down leg is already
    # in FS coordinates. Never misapply the old bank's pivot to the new J1.
    rig=read(checked(ins["rig"]));geometry=read(checked([rig["geometry"]["path"],rig["geometry"]["sha256"]]))
    if geometry["parent"]["8"]!=c["bank"] or not np.array_equal(T[:3,3],article["J"]):
        raise ValueError("unregistered J1 or operating bank")
    p=checked([c["bank"]["path"],c["bank"]["sha256"]]);bank=read(p);man=bank["series"]["native/O"]
    if man["table"]!=c["table"] or man["commands"]!=c["commands"]:raise ValueError("foreign native course")
    f=lambda m:checked([p.parent/m["path"],m["sha256"]])
    cmd=read(f(man["commands"]))[0]["command"]
    with np.load(f(man["table"]),allow_pickle=False) as a:
        names=list(a["owner_names"]);M=a["active_local_to_FS_mm"][0];ids=a["active_material_id"][0]
    ii=names.index("O1-fixed")
    if (cmd["phase"]!="flight" or float(cmd["phi"])!=119.15 or float(cmd["O1stroke"])!=0.
        or not np.array_equal(M[ii],I) or bank["materials"][int(ids[ii])]["active"]["sha256"]!=geometry["parent"]["11"]["sha256"]):
        raise ValueError("wrong closed A pose")
    owners={k:reg[k] for k in ("O1-moving","O1-fixed","crosspin")}
    owners.update(keeper=load(ins["assets"]["keeper"]),native=load(repair["native"]),
                  yoke=load(article["assets"]["yoke"]))
    curtain={};down={}
    for k in ("A","F","bridge","hardL","hardR","guard","pawlA","pawlF","camL","camR"):
        i=names.index(k);mat=bank["materials"][int(ids[i])];src=rig["owners"][k]["source"]
        if (mat["role"]!=k or mat["format"]!="npz" or not np.array_equal(M[i],I)
                or mat["active"]["sha256"]!=src["active"]["sha256"]):raise ValueError(("foreign flight material",k))
        pair=[str(f(mat["active"])),mat["active"]["sha256"]]
        if k in repair["closure"]:
            row=repair["closure"][k]
            if row["original"][1]!=pair[1]:raise ValueError(("foreign reworked closure",k))
            pair=row["file"]
        curtain[k]=pair;owners[k]=load(pair)
        down[k]=(np.array(rig["initial_full_matrix"][k])@src["file_to_source_local_mm"]).tolist()
    # In the down field these include the shutter attached to the opposite
    # return and the two separate footprint owners before the dog extension.
    for name,key in (("shutter","shutter"),("old-yoke","yoke")):
        obj=s["members"][key];owners[name]=tf(load([obj["npz"],obj["npz_sha"]]),T)
    for k in ("wheel","root","fork","plus","minus"):owners[k]=load(ins["assets"][k])
    with np.load(checked(ret["measured"]),allow_pickle=False) as d:
        dog=dict(n=d["dog_n"].tolist(),p=d["dog_p"].tolist(),area=float(d["dog_area"]),mate="yoke",skin="A")
    traction=s["traction"]
    with np.load(checked([traction["path"],traction["sha256"]]),allow_pickle=False) as d:
        ix=d["tag"]=="thrust1";norm=d["n"][ix];P=d["p"][ix];ar=d["a"][ix]
        if not len(P) or abs(norm-norm[0]).max()>1e-8:raise ValueError("missing thrust working plane")
        tab=dict(n=norm[0].tolist(),p=np.average(P,weights=ar,axis=0).tolist(),
                 area=float(sum(ar)),mate="shutter",skin="hardR")
    out.mkdir(exist_ok=False,parents=True);(out/"mesh").mkdir()
    # Identity-FS inputs already have a source mesh, including both caps.
    # Carry their exact bytes rather than tessellating them a second time.
    identity={k:ins["assets"][k] for k in ("wheel","root","fork","plus","minus","keeper")}
    identity.update(native=repair["native"],yoke=article["assets"]["yoke"],**curtain)
    inputs={}
    for k,m in owners.items():
        if k not in identity:
            inputs[k]=write_mesh(out,k,m)
        else:
            p=out/"mesh"/(k+".npz");shutil.copyfile(checked(identity[k]),p)
            checked([p,identity[k][1]])
            inputs[k]=[str(p.relative_to(out)),identity[k][1]]
    roll=read(checked(article["roll_source"]))
    return dict(inputs=inputs,overlays={},work_to_FS=T.tolist(),J=article["J"],C=roll["C"],L=roll["L"],
        down_curtain=down,
        contacts={"dog":dog,"thrust":tab},old_area=ret["old_dog_area"],lineage={
        "closure": [closure.name,digest(closure)],"installed":c["source"][1],"original_rig":ins["rig"][1],
        "moving_shaft":rig["owners"]["O1-moving"]["active"]["npz_sha"],"roll":article["roll_source"][1],
        "article":c["article"][1],"return":article["upper_return"]["source"][1],"original_field":ret["strict_field"][1],
        "flight_table":man["table"]["sha256"],"native":repair["native"][1]},
        scope="N-F1 necessary flight clearance of the registered working lock, independent of the lower. "
              "Not a changed flight stop, deposited wall, F7 transfer on machined faces, or full aircraft.")


def audit(out,book,pack=False):
    md=geom();m={k:load([out/p,h]) for k,(p,h) in book["inputs"].items()}
    T=np.asarray(book["work_to_FS"]);U=np.linalg.inv(T);J=np.asarray(book["J"]);angles=np.linspace(118.90,119.40,21)
    shots={};results={};B=turn(J,119.15);L=tf(m["O1-moving"],U);K=tf(m["keeper"],U)
    # The two original fixed owners are distinct bodies. Deliberately keep
    # ONLY the part common to the issued lock and the installed keeper.
    rotor=m["O1-moving"]^m["keeper"];flight=tf(rotor,B)
    neutral=volume(flight^m["O1-fixed"])
    if neutral>1e-7:raise ValueError(("latched shaft not attained even without skin",neutral))
    # Score the actual attached owners as well as the necessary lock-only
    # subset. No sums across potentially overlapping pairs; no contact or
    # sweep credit from this one commanded (rejected) position.
    attached={k:tf(m[k],B) for k in ("keeper","root","fork","crosspin","plus","minus")}
    attached["wheel_C"]=tf(m["wheel"].translate(np.array(book["C"])-book["L"]),B)
    closed={k:{s:volume(body^m[s]) for s in ("A","F","hardL","hardR")} for k,body in attached.items()}
    float_book=latched_float(flight,m["O1-fixed"],J,.25)
    if not float_book["escape_shell_empty"]:raise ValueError("coupled play not enclosed in the UP range")
    floating=np.array(list(product(*np.asarray(float_book["enclosed_bbox_mm"]).T)))
    skin=.45;gap=.15;outward=.05
    for tag,a in book["contacts"].items():
        P=np.asarray(a["p"]);n=np.asarray(a["n"]);n/=np.linalg.norm(n)
        # dog_p is a pressure centroid reconstructed in a rounded chart,
        # not a vertex of the installed shaft (1.89e-6 mm normal offset).
        # Recover ONE actual plane before the original 2e-7 face test;
        # the wider search range never enrolls area in the pressure patch.
        pp,nn=triangles(L)
        seed=pp[((nn@n)<-.99999999)&(abs((pp-P)@n).max(1)<3e-5)]
        if not len(seed) or np.ptp(seed@n)>2e-7:raise ValueError(("ambiguous physical lock plane",tag))
        shift=float(np.median(seed@n)-P@n);P=P+n*shift
        e=np.cross(n,np.eye(3)[np.argmin(abs(n))]);e/=np.linalg.norm(e);f=np.cross(n,e)
        target=patch(L,P,n,e,f,-1)&patch(K,P,n,e,f,-1)
        other=patch(tf(m[a["mate"]],U),P,n,e,f,1)&patch(tf(m["O1-fixed"],U),P,n,e,f,1)
        face=target&other
        if abs(face.area-a["area"])>2e-7 or face.area<.50:raise ValueError(("unreproduced down patch",tag,face.area,a))
        if tag=="dog":
            old=target&patch(tf(m["old-yoke"],U),P,n,e,f,1)
            if abs(old.area-book["old_area"])>2e-7 or old.area>=.50:raise ValueError(("old dog",old.area))
            print(f"NEGATIVE CONTROL OK remove dog extension: {face.area:.6f} -> {old.area:.6f} < .500000 mm²")
        installed_skin=m[a["skin"]]
        tiles=outer_tiles(m["native"],installed_skin,tag=="thrust")
        core=I.copy();core[:3,:3]=np.column_stack([e,f,n]);core[:3,3]=P
        F=T@core
        # Check both the nominal wall and the more favourable case where
        # *all* the skin is .05 mm farther out. Even the fixed side gets this
        # extra concession for diagnosis, never as a production permission.
        levels=[skin-outward,skin,skin+gap-outward,skin+gap]
        radius=max(np.linalg.norm(np.cross(apply(F,np.c_[np.array(p.exterior.coords),
                         np.zeros(len(p.exterior.coords))])-J,[0,1,0]),axis=1).max() for p in polygons(face))
        rows=[]
        for deg in angles:
            excl,w=allowance(face,turn(J,deg)@F,tiles,levels)
            rows.append(dict(deg=float(deg),excluded_mm2=excl,witness=w))
        mid=rows[len(rows)//2];w=mid["witness"];q=np.array(w["point_FS"]);foot=np.array(w["foot_FS"]);inside=np.array(w["inward_normal"])
        if tag=="thrust" and min(q[1],foot[1])<=3.05:raise ValueError("tab proof inside possible aperture")
        # A specific real wall point, not "distance to arbitrary skin minus
        # thickness". Even if the exterior moves out by .05, normal depths
        # .051 to .399 remain inside the required wall along this material
        # column. The fixed side is outside even the widest allowed opening.
        hold=foot+np.clip(w["normal_mm"],.051,skin-outward-.001)*inside
        allowed_change=2*np.sin(np.radians(.25)/2)*np.linalg.norm((q-J)[[0,2]])
        guarded_upper=float(np.max(np.linalg.norm(q-hold+floating,axis=1))+allowed_change+.00005)
        if tag=="dog":
            old_excl,_=allowance(old,B@F,tiles,levels)
            print(f"N old dog subset: {old.area:.6f} mm², of which {old_excl[-1]:.6f} mm² is in the "
                  "nominal wall/guard cut; the rest of the loss is newly engaged, not old area.")
        # Euclidean distance to a nonempty fixed surface is 1-Lipschitz. An
        # actual material point can move by at most R*dtheta between samples.
        scatter=float(radius*np.radians(np.max(np.diff(angles)))/2)
        bound=max(x["witness"]["normal_mm"] for x in rows)+scatter+.00005
        # Broad stop-only comparator, not authorisation to move the stop.
        wider=np.linspace(115.20,119.70,46)
        wider_bound=max(allowance(face,turn(J,t)@F,tiles,[])[1]["normal_mm"] for t in wider)
        wider_bound+=radius*np.radians(np.max(np.diff(wider)))/2+.00005
        # Real relief in the closed article. Unrestricted comparator:
        # remove even the skin, but do not move the gear or the panel. Then
        # restore ONLY a certified subset of its original .45-mm normal wall.
        local=m["native"]^md.Manifold.cube([5.6,6.6,5.1],True).translate([15.1,1.8,8.35])
        tool=(flight^local).minkowski_sum(md.Manifold.sphere(gap,32))
        minwall=md.Manifold.batch_boolean([md.Manifold.hull_points(np.vstack([verts-.00006*ni,
                          verts+(skin+.00006)*ni])) for _,verts,ni in tiles],md.OpType.Add)
        # Compare *local* material, not coincident Booleans on the entire
        # fuselage (the remote triangulated seam has a nonzero A-A volume).
        # The archived full fixed owner stays untouched. The trim box must
        # contain the complete tool, with >.20 mm to every artificial face.
        l=np.array(tool.bounding_box()[:3]);h=np.array(tool.bounding_box()[3:])
        lo=np.minimum(l,np.minimum(q,foot)-1.9)-.30;hi=np.maximum(h,np.maximum(q,foot)+1.9)+.30
        roi=md.Manifold.cube(hi-lo,True).translate((hi+lo)/2)
        skin_owner=installed_skin^roi
        free=skin_owner-tool;paid=free+(skin_owner^minwall)
        bits=lambda s:[p for p in s.decompose() if volume(p)>1e-8]
        if max(volume(free-skin_owner),volume(paid-skin_owner))>1e-7:raise ValueError("relief moved the source exterior")
        def wall(s):
            hits=s.ray_cast(foot-.10*inside,foot+1.50*inside)
            if not hits or abs(np.dot(np.array(hits[0].position)-foot,inside))>.00015:return 0.
            if len(hits)<2:return 1.50
            return float(np.dot(np.array(hits[1].position)-hits[0].position,inside))
        money=[wall(v) for v in (skin_owner,free,paid)]
        raw=[volume(tool^v) for v in (skin_owner,free,paid)]
        bare=[volume(flight^v) for v in (installed_skin,paid)]
        if abs(raw[0]-volume(tool^installed_skin))>1.e-7 or abs(wall(installed_skin)-money[0])>1.e-7:
            raise ValueError(("local cut changed the source witness",tag))
        if raw[0]<=.0001 or raw[1]>1e-7 or raw[2]<.0001 or money[2]<skin-.0002 or money[1]>=skin-.005:
            raise ValueError(("unpaid pocket control did not discriminate",tag,money,raw))
        # Attack the optimistic wall-only repair: even shaving ALL working
        # tooth material down to the actual tool side cannot count the same
        # down pressure face. Don't infer strength either way from lost area.
        print(f"N {tag}: original earned {face.area:.6f} mm²; {w['normal_mm']:.6f} mm between working face "
              f"and {a['skin']} OML at 119.15°. Need {skin+gap:.3f}. Across UP band available ≤ {bound:.6f}.")
        print(f"N {tag} including latched float throughout UP: ≤ {guarded_upper:.6f} mm to a protected "
              f"wall point vs {gap:.3f} required. Stop only, 115.20–119.70°: OML distance ≤ {wider_bound:.6f} mm.")
        print(f"NEGATIVE CONTROL OK N {tag} unrestricted pocket: tool common {raw[0]:.6f} -> {raw[1]:.6f} mm³, "
              f"but wall {money[1]:.6f} < .450. Fund the wall: {money[2]:.6f} mm, tool common {raw[2]:.6f} mm³.")
        expected_tip=face.area-mid["excluded_mm2"][-1]
        print(f"N {tag} UP normal-prism cut removes ≥ {mid['excluded_mm2'][-1]:.6f} mm² of real DOWN face; "
              f"at most {expected_tip:.6f} mm² before paying any backing. No transferred load credit.")
        print(f"N {tag}, no wheel, caps, fork or added keeper stock: issued shaft in installed "
              f"{a['skin']} = {bare[0]:.6f} mm³, restored-wall section = {bare[1]:.6f} mm³ (no guard).")
        # A simple *included* witness survives portable round trips; the
        # complete slivery Boolean is computed afresh above, not re-imported
        # as proof from a visual overlay. The red block is not the whole hit.
        center=q-.060*inside
        for size in (.12,.10,.08,.06,.04,.03,.02):
            marker=md.Manifold.cube([size]*3,True).translate(center)
            if max(volume(marker-paid),volume(marker-tool))<1e-11:break
        else:raise ValueError(("no interior collision marker",tag))
        if pack:
            shots.update({tag+"-paid":paid,tag+"-unrestricted":free,tag+"-hit-paid":marker})
            facebody=[]
            for poly in polygons(face):
                # This coloured film marks a real face on the mover, not
                # a new pad. The source solid, not the marker, was measured.
                loops=[np.asarray(z.coords)[:-1] for z in (poly.exterior,*poly.interiors)]
                sec=md.CrossSection(loops,md.FillRule.EvenOdd).extrude(.015)
                facebody.append(tf(sec,B@F))
            shots[tag+"-hit-face"]=md.Manifold.batch_boolean(facebody,md.OpType.Add)
        results[tag]=dict(down_area_mm2=face.area,centroid_normal_correction_mm=shift,
            levels_mm=levels,rows=rows,pose_halfstep_bound_mm=scatter,
            band_upper_bound_on_min_OML_distance_mm=bound,normal_deficit_nominal_mm=skin+gap-w["normal_mm"],
            broad_stop_only_OML_bound_mm=wider_bound,protected_wall_point_FS=hold.tolist(),
            coupled_upper_bound_to_wall_mm=guarded_upper,
            remaining_face_upper_bound_mm2=expected_tip,source_free_paid_wall_mm=money,tool_common_mm3=raw,
            bare_shaft_source_and_paid_mm3=bare,
            included_marker_mm=[*center.tolist(),size],
            removed_mm3=volume(skin_owner-paid),source_paid_components=[len(bits(skin_owner)),len(bits(paid))])
        if tag=="dog":results[tag]["pre_extension_area_and_lost_mm2"]=[old.area,old_excl[-1]]
    conflicts=[tag for tag,v in results.items() if v["coupled_upper_bound_to_wall_mm"]<gap]
    return {"fixed_lock_conflict_reproduced":bool(conflicts),"conflicts":conflicts,"results":results,
            "latched_translation":float_book,"uncurtained_shaft_housing_common_mm3":neutral,
            "commanded_UP_attached_vs_closed_mm3":closed,"scope":book["scope"]},shots


def layout(book):
    B=turn(np.array(book["J"]),119.15);b=B.tolist();i=I.tolist()
    Q=I.copy();Q[:3,3]=np.array(book["C"])-book["L"]
    rotor=("root","fork","plus","minus","keeper","crosspin")
    skin=book["down_curtain"]
    return dict(filename="A380-N-Up-Lock-HOLD.blend",wire=["A","F","hardR","hardL","dog-paid","thrust-paid"],
        view_at=[15.0,1.1,8.7],view_distance=9.,scenes={
        "01 Down - installed N":[*skin.items(),*[(k,i) for k in (*rotor,"wheel","O1-fixed")]],
        "02 UP command - installed N":[*[(k,i) for k in (*skin,"O1-fixed")],*[(k,b) for k in rotor],
                                        ("wheel",(B@Q).tolist()),("dog-hit-face",i),("thrust-hit-face",i)],
        "03 UP - wall restored":[("keeper",b),*[(k,i) for k in
            ("dog-paid","thrust-paid","dog-hit-paid","thrust-hit-paid","dog-hit-face","thrust-hit-face")]],
        "04 UP - remove whole lower":[("O1-moving",b),*[(k,i) for k in
            ("A","hardR","dog-hit-face","thrust-hit-face")]]})


def compare(a,b):
    if type(a)!=type(b) and not (isinstance(a,float) and isinstance(b,float)):return False
    if isinstance(a,dict):return a.keys()==b.keys() and all(compare(a[k],b[k]) for k in a)
    if isinstance(a,list):return len(a)==len(b) and all(compare(x,y) for x,y in zip(a,b))
    if isinstance(a,float):return abs(a-b)<=1e-8
    return a==b


if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:]
    op,*args=args
    if op=="collect":
        src,out=map(lambda s:Path(s).resolve(),args);book=collect(src,out)
        report,shots=audit(out,book,True)
        for k,m in shots.items():book["overlays"][k]=write_mesh(out,k,m)
        put(out/"manifest.json",book);put(out/"replay.json",report)
        for fn in ("n27_lock_skin.py","n27_bay_review.py"):
            shutil.copyfile(Path(__file__).with_name(fn),out/fn)
        (out/"README.txt").write_text(
            "Run 39 — A380 nose lock, rejected installed geometry, not for printing.\n"
            "From this directory: python -B n27_lock_skin.py replay .\n"
            "Expected exit 0 only for the reproduced rejection and its controls.\n"
            "python -B n27_lock_skin.py gate .   # expected exit 1, never a kit pass\n"
            "Tested with Python 3.12, numpy 2.5.5, shapely 2.2.0 and manifold3d 3.5.5.\n"
            "The review .blend has no external links. To rebuild it, use a fresh copy without the\n"
            ".blend and blend-reopen.json; Blender -b --factory-startup --python-exit-code 1 "
            "-P n27_lock_skin.py -- blend .\n"
            "Scenes 1–2: installed N and real skin at DOWN and at the rejected UP command.\n"
            "Scene 3: local retained skin, red working-face markers and red cubes INSIDE "
            "the wall/guard intersection, not substitute collision volumes. Scene 4 removes the lower.\n"
            "The scorer reopens the original triangles. No alternative lock, slice or fabricated item.\n",
            encoding="utf-8")
    elif op in ("gate","replay","blend"):
        out=Path(args[0]).resolve() if args else Path(__file__).resolve().parent
        if op=="blend":
            book=read(out/"manifest.json")
            show(out,book,layout(book))
        else:
            try:
                book=read(out/"manifest.json");report,_=audit(out,book)
                if not compare(report,read(out/"replay.json")):raise ValueError("different replay")
            except Exception as err:
                print("UNVERIFIED (not a measured rejection):",err,file=sys.stderr)
                sys.exit(2)
            hold=report["fixed_lock_conflict_reproduced"]
            if op=="gate":
                print("N-F1 / N-F3 HOLD" if hold else "INCONCLUSIVE",report["conflicts"])
                sys.exit(1 if hold else 2)
            if set(report["conflicts"])!={"dog","thrust"}:sys.exit("documented HOLD not reproduced")
            print("REPRODUCED HOLD (not a geometry pass)")
    else:raise ValueError("use collect, gate, replay or blend")
