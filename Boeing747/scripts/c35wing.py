"""C35 L4 post-loft operation. Input: the SHA-pinned L3 installed kit.

All units are installed STL mm; local root coordinates are X, s, normal.
Use build.py -- OUT --c35 with C35_PYTHON pointing at the geometry venv.
"""
import hashlib
import json
from pathlib import Path
import shutil
import sys

import manifold3d as mf
import numpy as np
from shapely.geometry import Polygon
import trimesh

from c32seam import load

BASE = Path(__file__).resolve().parents[1]
FORE = "Fuselage_Fore"
SHELL = FORE + "_5_Alloy.stl"
CHEEK = FORE + "_5_Porcelain.stl"
C = 32.6484
TABLE = -1.429040625
S = 2.20821875
X = np.array([1., 0, 0])
M = mf.Manifold
HANDS = {"R": 1, "L": -1}
XC, S0, HX, HE, DEPTH, FLARE = 168., 23.75, 9., 1.5, 3.5, .30


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def frame(side):
    h = HANDS[side]
    n = np.array([0., h, .4])/np.hypot(1, .4)
    t = np.array([0., -.4*h, 1])/np.hypot(1, .4)
    return np.array([0., h*C, 0.]), np.stack([X, t, n])


def key_frame(side, xc=XC, s=S0):
    o, (_, t, _) = frame(side)
    h = HANDS[side]
    d = np.array([0., h, 1.])/np.sqrt(2.)
    e = np.array([0., h, -1.])/np.sqrt(2.)
    return o+xc*X+s*t, np.stack([X, e, d])


def local(m, o, r):
    return m.transform(np.c_[r, -r@o])


def world(m, o, r):
    return m.transform(np.c_[r.T, o])


def union(bodies):
    return M.batch_boolean(bodies, mf.OpType.Add)


def mesh(m):
    assert m.status() == mf.Error.NoError, m.status()
    q = m.to_mesh64()
    return trimesh.Trimesh(q.vert_properties[:, :3], q.tri_verts, process=False)


def box(lo, hi):
    return M.cube(np.subtract(hi, lo)).translate(lo)


def rect(hx, he, z):
    return [[i*hx, j*he, z] for i in (-1, 1) for j in (-1, 1)]


def body_tenon(side):
    # The rear portion is buried in the white core. No bevel on the shank.
    m = M.hull_points(np.array(rect(HX, HE, -3)+rect(HX, HE, DEPTH-.30)
                                +rect(HX-.30, HE-.30, DEPTH)))
    return world(m, *key_frame(side))


def wing_pocket(side, clearance=.15):
    o, r = key_frame(side)
    _, (_, t, n) = frame(side)
    hx, he = HX+clearance, HE+clearance
    core = world(box([-hx, -he, -3.], [hx, he, DEPTH+.6]), o, r)
    # On the canted bed the aperture is elongated by 1/(n.d). Four
    # 45-degree planes run from its .30 offset to the individual walls.
    w = he/(n@r[2])
    flare = M.hull_points(np.array(rect(hx+FLARE+.01, w+FLARE+.01, -.01)
                                    +rect(hx-.5, w-.5, FLARE+.5)))
    return core + world(flare, o, np.stack([X, t, n]))


def bevel(section):
    """Sweep a .175 x 45 degree V around the entire non-convex perimeter.

    Exact diamond section on each straight run, circular mitres at
    corners. Preserve the original faces beyond either edge of the cut.
    """
    ring, = section.to_polygons()
    p = np.asarray(Polygon(ring).simplify(.00001).exterior.coords)
    tools = []
    for a, b in zip(p, p[1:]):
        d = b-a
        d = np.array([-d[1], d[0]])/np.linalg.norm(d)
        cross = np.array([[*d, 0.], [0., 0., 1.], [*(-d), 0.], [0., 0., -1.]])*.175
        tools.append(M.hull_points(np.vstack((cross+[*a, 0.], cross+[*b, 0.]))))
    cone = M.cylinder(.175, .175, 0., 32)
    tip = cone + cone.mirror((0, 0, 1))
    tools += [tip.translate((*a, 0.)) for a in p[:-1]]
    return union(tools)


def restore(side):
    """Inverse of the archived cutters, not a new tongue or new loft.
    M2's .002 mm oversize is buried on all faces; stop exactly at 66.
    """
    from c33root import ROT, TRANS, SLOT, MOUTH
    h = HANDS[side]
    tr = np.diag([1., h, 1.]) @ np.c_[ROT, TRANS]
    fills = []
    for b in (SLOT, MOUTH):
        lo, hi = np.array(b).reshape(3, 2).T
        fills.append(box(lo-.002, hi+.002).transform(tr))
    return union(fills).trim_by_plane((0, -h, 0), -66.)


def complete_wing(side):
    """Use both C34 releases unreflected, retaining their surface facets."""
    h = HANDS[side]
    shell = load(BASE/"stl"/SHELL).trim_by_plane((0, h, 0), 0.)
    panel = load(BASE/"stl"/f"Wing_{side}_1_Alloy.stl")
    blade = panel.trim_by_plane((0, h, 0), 66.)
    filled = shell + restore(side)
    restored = filled + blade
    removed, added = panel.volume()-blade.volume(), filled.volume()-shell.volume()
    assert abs(removed-700.12)<.02 and abs(added-882.71)<.02
    o, r = frame(side)
    section = local(shell, o, r).slice(0.)
    cutter = world(bevel(section), o, r)
    wing, cheek = restored.split_by_plane(r[2], o@r[2])
    key = body_tenon(side)
    # Fore_22 already occupies the inboard end of the buried shank.
    # Do not author overlapping material regions or change the seam.
    cheek = (cheek-cutter) + key.trim_by_plane((0, h, 0), abs(shell.bounding_box()[1 if h>0 else 4]))
    final = (wing-cutter)-wing_pocket(side)
    stats = dict(trimmed=removed, filled=added, face=section.area(), perimeter=Polygon(section.to_polygons()[0]).length,
                 normal=r[2].tolist(), origin=o.tolist(), key_center=key_frame(side)[0].tolist(),
                 height=local(final, o, r).bounding_box()[5], volume=final.volume(),
                 center=mesh(final).center_mass.tolist(), cheek_mm3=cheek.volume())
    print(side, stats, flush=True)
    return final, cheek, stats


def export(m, path):
    tr = mesh(m)
    assert tr.is_volume, path
    # Resolve precision at the old 66 mm facet junction, like the installed
    # outer panels. No float32 STL round-trip at a boolean coincidence.
    path.write_text(trimesh.exchange.stl.export_stl_ascii(tr))
    reread = trimesh.load(path)
    assert reread.is_volume and reread.is_watertight, (path, reread.is_volume, reread.is_watertight)
    return float(reread.volume)


def build_l2(out):
    original = BASE/"stl"
    ref = json.loads((BASE/"data/sha256.json").read_text())["installed"]
    assert len(ref)==87 and all(sha(original/n)==v for n,v in ref.items())
    g = json.loads((BASE/"data/geometry.json").read_text())
    assert g["c33"]=="F1d AM4"
    stl = out/"stl"
    stl.mkdir(parents=True, exist_ok=False)
    rows = g["parts"][FORE]
    lamps = [p for p in rows if p["feature"]=="Landing light"]
    assert len(lamps)==4 and rows[4]["stl"]==SHELL
    g["parts"][FORE] = rows[5:]
    stats, cheeks, moves = {}, [], {}
    for side,h in HANDS.items():
        wing, cheek, stats[side] = complete_wing(side)
        cheeks.append(cheek)
        group = "Wing_"+side
        row, = g["parts"][group]
        row["volume_mm3"] = export(wing, stl/row["stl"])
        row["feature"] = "Complete wing"
        for light in lamps:
            if mesh(load(original/light["stl"])).center_mass[1]*h<=0:
                continue
            dst = f"{group}_{len(g['parts'][group])+1}_Porcelain.stl"
            moves[light["stl"]] = dst
            shutil.copyfile(original/light["stl"], stl/dst)
            g["parts"][group].append(dict(light,stl=dst))
        assert len(g["parts"][group])==3
        joint, = [a for a in g["joints"] if a["part"]==group]
        joint.clear()
        o, r = key_frame(side)
        joint.update(part=group,host=FORE,axis=r[2].tolist(),travel=5.,key=[2*HX,2*HE],
                     opening=[2*HX+.3,2*HE+.3],depth=DEPTH+.6,engage=DEPTH,
                     center=(o/S).tolist(),tenon_on=FORE)
    volume = export(union(cheeks), stl/CHEEK)
    g["parts"][FORE].insert(0,dict(stl=CHEEK,slot=1,feature="Fairing cheeks and tenons",volume_mm3=volume))
    frozen = {n:v for n,v in ref.items() if n not in moves and n!=SHELL and not n.startswith("Wing_")}
    for name in frozen:
        (stl/name).parent.mkdir(exist_ok=True)
        shutil.copyfile(original/name, stl/name)
    installed = {str(p.relative_to(stl)):sha(p) for p in sorted(stl.rglob("*.stl"))}
    g["c35"] = dict(base="e6381b4",hands=stats,lights=moves,plane=C,
                    key=dict(x=XC,s=S0,length=2*HX,width=2*HE,depth=DEPTH,flare=FLARE))
    (out/"geometry.json").write_text(json.dumps(g,indent=1))
    (out/"sha256.json").write_text(json.dumps(dict(installed=installed,frozen=frozen),indent=1))
    print("C35 L2 loft complete",len(installed),"STLs",len(frozen),"unchanged and four relocated lights")


# Exposed seat lips below the land. c30kit.recut_key refilled the nominal
# build.py mortise and cut *new* locators inside it. The tall walls of
# those locators and the sealed void above the refill are NOT seat faces.
SEATS=(("In",85.2,34.247,28.289143),("Out",109.,60.286,34.742001))


def seat_relief(side):
    """Hinge the clearance wall at each segment of its actual mouth.
    In coordinates X,|Y|,Z require (normal · n)^2 = 1/2. A horizontal
    hinge has dY/dZ = 3/7. Solve also for the swept/sloping hinges.
    """
    src=mesh(load(BASE/"stl"/f"Wing_{side}_1_Alloy.stl"))
    tri=src.triangles.copy()
    tri[:,:,1]*=HANDS[side]
    x,y,z=tri.mean(axis=1).T
    steep=(src.face_normals@frame(side)[1][2])< -np.sqrt(.5)
    tools=[]
    for name,kx,yc,level in SEATS:
        # Nominal lateral box edge; the CAD is float32 in this region.
        lip=(yc+1.09)*S
        band=steep&(abs(y-lip)<.0001)&(z<level)&(abs(x-kx*S)<2.021*S)
        pts=np.unique(tri[band].reshape(-1,3),axis=0)
        ledge=pts[:,2].max()
        assert abs(ledge-level)<.00001 and np.ptp(pts[:,1])<1e-7
        hinge=pts[np.unique(pts[:,0],return_index=True)[1]]
        for a,b in zip(hinge,hinge[1:]):
            slope=(b[2]-a[2])/(b[0]-a[0])
            dy=.84/(.8+np.sqrt(.64+1.68*(.42+.58*slope*slope)))
            cap=np.array([a,b]).copy()
            cap[:,2]=ledge
            far=cap.copy()
            far[:,1]+=dy*(ledge-np.array([a[2],b[2]]))
            tools.append(M.hull_points(np.vstack(([a,b],cap,far))))
        if name!="In": continue
        # The inboard rounded_section() also exposes the last two arc
        # facets of the clearance loft. Clip every ramp to its own XY
        # projection: do not extend into the adjoining exterior.
        arc=steep&(x>(kx-6.2)*S)&(x<(kx+2.77)*S)&(y>yc*S)&(y<lip+.4)&(z<ledge)&~band
        for mask in (arc&(x<pts[:,0].max()),arc&(x>pts[:,0].max())):
            faces=tri[mask]
            ends=np.unique(faces.reshape(-1,3),axis=0)
            # Piecewise lowest-print crease; the trailing pair form a
            # continuous rounded wall across the same two stations.
            edge=ends[abs(ends[:,1]-lip)<.0001] if np.min(ends[:,0])<pts[:,0].max() else ends[ends[:,2]==ends[:,2].max()]
            for a,b in zip(edge,edge[1:]):
                sy,sz=(b[1:]-a[1:])/(b[0]-a[0])
                coeff=[.42-.58*sy**2,-.8+1.16*sy*sz,-.42-.58*sz**2]
                slope=min(np.roots(coeff))
                for f in faces:
                    if min(f[:,0])<a[0] or max(f[:,0])>b[0]: continue
                    q=f.copy()
                    q[:,2]=a[2]+(f[:,0]-a[0])*(sz-slope*sy)+(f[:,1]-a[1])*slope
                    assert min(q[:,2]-f[:,2])> -1.e-7
                    tools.append(M.hull_points(np.vstack([f,q])))
    cutter=union(tools)
    return cutter if side=="R" else cutter.mirror((0,1,0))


# L4.1 coordinates are the rounded descriptions of these *existing*
# float32 vertices. Using decimal literals at the seam would leave a
# 4-micron/1000 sliver on the wall, and change the end strips.
MOUTH_X=(236.5010528564453,244.89064025878906)
MOUTH_Y=134.2146759033203
DATUM=34.742000579833984


def out_mouth_chamfer(side, size=.30, *, inboard=False):
    """Only the triangular prism between the two original end faces."""
    y=132.03466796875 if inboard else MOUTH_Y
    delta=-size if inboard else size
    return M.hull_points(np.array([(x,HANDS[side]*(y+dy),DATUM+dz)
                                   for x in MOUTH_X
                                   for dy,dz in ((0.,0.),(delta,0.),(0.,size))]))


def build(out,inventory_only=False,*,l3=False):
    prev=out.parent/("run2" if l3 else "run3")
    hashes=json.loads((prev/"sha256.json").read_text())
    g=json.loads((prev/"geometry.json").read_text())
    if not l3:
        assert g["c35"]["revision"]=="L3"
    assert g["c35"]["key"]==dict(x=XC,s=S0,length=2*HX,width=2*HE,depth=DEPTH,flare=FLARE)
    dest=out/"stl"
    dest.mkdir(exist_ok=inventory_only)
    wings={f"Wing_{s}_1_Alloy.stl":s for s in HANDS}
    for name,pin in hashes["installed"].items():
        source=prev/"stl"/name
        assert sha(source)==pin
        target=dest/name
        if name not in wings:
            target.parent.mkdir(exist_ok=True)
            if not target.exists():
                shutil.copyfile(source,target)
            assert sha(target)==pin
            continue
        side=wings[name]
        before=load(source)
        if inventory_only:
            after=load(target)
            volume=after.volume()
        else:
            # Run 3 already contains seat_relief: do not repeat the cut.
            after=before-(seat_relief(side) if l3 else out_mouth_chamfer(side))
            volume=export(after,target)
        stats=g["c35"]["hands"][side]
        stats.update(volume=volume,center=mesh(after).center_mass.tolist(),source=pin)
        field="seat_removed" if l3 else "chamfer_removed"
        stats[field]=before.volume()-volume
        g["parts"]["Wing_"+side][0]["volume_mm3"]=volume
        hashes["installed"][name]=sha(target)
        print(side,field,stats[field],"mm³",flush=True)
    g["c35"]["revision"]="L3" if l3 else "L4"
    (out/"geometry.json").write_text(json.dumps(g,indent=1))
    (out/"sha256.json").write_text(json.dumps(hashes,indent=1))


if __name__=="__main__":
    root=Path(sys.argv[1]).resolve()
    if "--l2" in sys.argv:
        build_l2(root)
    else:
        build(root,"--resume-inventory" in sys.argv,l3="--l3" in sys.argv)
