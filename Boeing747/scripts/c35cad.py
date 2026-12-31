"""C35 §3, pre-slice G1 and G2. Run on exported meshes, never on the loft.

Compile c33distance.cpp as OUT/distance.dylib first. The two open edges
of the recessed joint are part of the pocket wall: check them even where
the original spherical sample discarded a radius-wide band at the bed.
"""
import ctypes as c
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from shapely.ops import nearest_points
import trimesh

from c32b import outline
from c32fair import station
from c32shape import P28
import c33surface
from c35wing import (BASE, C, CHEEK, FORE, HANDS, S, SHELL, X, XC, S0, HX, HE,
                     DEPTH, FLARE, box,
                     frame, key_frame, load, local, mesh, restore, sha,
                     wing_pocket, seat_relief, SEATS, union, out_mouth_chamfer,
                     MOUTH_X, MOUTH_Y, DATUM)

lines = []


def check(name, result, negative, msg):
    line = (f"GATE {name} {'PASS' if result else 'FAIL'} / "
            f"{'CONTROL BROKEN' if negative else 'NEGATIVE CONTROL OK'}: {msg}")
    lines.append(line)
    print(line, flush=True)


def original_inventory(d, geo):
    ref = json.loads((BASE/"data/sha256.json").read_text())["installed"]
    changed = {SHELL, "Wing_L_1_Alloy.stl", "Wing_R_1_Alloy.stl"}
    moves = geo["c35"]["lights"]
    wanted = {moves.get(k, k):v for k,v in ref.items() if k not in changed}
    got = {k:sha(d/k) for k in wanted}
    engine = next(k for k in wanted if k.startswith("Engine_"))
    fault = bytearray((d/engine).read_bytes())
    fault[0] ^= 1
    bad = dict(got)
    bad[engine] = hashlib.sha256(fault).hexdigest()
    check("G1 frozen", got==wanted and len(got)==84 and len(moves)==4, bad==wanted,
          "80 untouched + 4 moved light hashes; one-byte edit in "+engine)


def section(m, z):
    return sorted((sh.LinearRing(p) for p in m.slice(z).to_polygons()),
                  key=lambda q:q.length, reverse=True)


def profile(old, panel, wing, cheek, h):
    def edges(*solids):
        a = [mesh(m) for m in solids]
        return np.vstack([m.vertices[m.edges_unique] for m in a])
    grid = np.unique(np.r_[np.arange(25., 66.01, .25), P28[:,0]])
    ys = np.r_[26.,34.375,44.,52.,60.,66.,95.,140.]
    t = outline(edges(old, panel), h*ys)[:,0]
    e = edges(wing, cheek)
    v = outline(e, h*ys)[:,0]
    rms = np.sqrt(np.mean((outline(e,h*grid)[:,0]-np.interp(grid,*P28.T))**2))
    def valid(u):
        return np.max(abs(t-u))<=.15 and abs(u[1]-7.-13.38)<=.15 and rms<=.40
    bad = v.copy()
    bad[ys==44] += .20
    check(f"G1 S01 {h}", valid(v), valid(bad),
          f"lower table {v.round(5).tolist()}, max Δ {max(abs(v-t)):.7f}, "
          f"strut {v[1]-7:.5f}, p28 RMS {rms:.5f}; Y44 +.20")


def fairing_vertices(m):
    x, y, z = mesh(m).vertices.T
    w = S*station(x/S,1)
    mid = (S*station(x/S,2)-1.15+12.3*S)/2
    domain = (x>=115)&(x<=305)&(z<=mid)
    return (domain & (abs(y)<=w-.05), domain & (abs(y)<=w+.01))


def root(old, wing, cheek, geo, side, d):
    o, r = frame(side)
    a = section(local(wing,o,r),1e-6)[0]
    b = section(local(cheek,o,r),-1e-6)[0]
    step = a.hausdorff_distance(b)
    lamps = np.vstack([mesh(load(d/l["stl"])).vertices
                       for l in geo["parts"]["Wing_"+side] if l["feature"]=="Landing light"])
    doors = np.vstack([np.asarray(row["points"])*S for row in geo["gear_doors"]
                       if row["name"]=="Wing gear door outline"])
    fair = mesh(old).vertices[fairing_vertices(old)[1]]
    def probe(k, c):
        def f(v):
            return (abs(v[:,1])+k*v[:,2]-c)/np.hypot(1,k)
        # Bound the groove from outside its actual .53 mm half-width.
        return max(0.,max(f(fair))), -max(f(doors))-.53, min(f(lamps))
    def passes(q):
        return q[0]<=.05 and q[1]>=2.0 and q[2]>=1.0 and step<=.15
    q = probe(.4,C)
    faults = [probe(0.,w) for w in (21.02,25.10)]
    check(f"G1 S02 {side}",passes(q),any(map(passes,faults)),
          f"clip/door/lamp {np.round(q,6)}, step {step:.7f}; vertical {np.round(faults,4).tolist()}")
    gray = fairing_vertices(wing)[0].sum()
    prev = fairing_vertices(old)[0].sum()
    white = [p["slot"] for p in geo["parts"][FORE] if p["stl"]==CHEEK]
    check(f"G1 S05 {side}",gray==0 and white==[1],prev==0,
          f"{gray} grey lower fairing vertices; C34 {prev}")


def join(old, panel, wing, side):
    h = HANDS[side]
    def single(parts):
        if len(parts)!=1:
            return False
        solid, = parts
        band = solid.trim_by_plane((0,h,0),65.999).trim_by_plane((0,-h,0),-66.001)
        t = mesh(solid)
        # Enclosed negative cavities are not detached pieces.
        return (t.is_volume and len(solid.decompose())==len(band.decompose())==1
                and sum(q.volume>0 for q in t.split(only_watertight=False))==1
                and min(abs(t.vertices[:,1]))<=26 and max(abs(t.vertices[:,1]))>=186.37)
    check(f"G1 S03 solid {side}",single([wing]),single([old,panel]),
          "one positive shell, one through Y66; C34 two parts")
    axes = np.array([X,[0.,0.,1.],[0.,h,0.]])
    def rim(m,s):
        return section(local(m,np.zeros(3),axes),66+s*1e-8)[0]
    inner,outer = rim(wing,-1),rim(wing,1)
    last,first = rim(old,-1),rim(panel,1)
    # L2: bound the step *change* including grooves. The sum of the
    # Hausdorff motions of both limits bounds the change by triangle
    # inequality; check continuous containment, not only extrema.
    step = inner.hausdorff_distance(outer)
    def covered(a,b,tol):
        return a.buffer(tol,quad_segs=32).covers(b) and b.buffer(tol,quad_segs=32).covers(a)
    introduced = inner.hausdorff_distance(last)+outer.hausdorff_distance(first)
    p = sh.points(sh.get_coordinates(inner))
    x,z = sh.get_coordinates(p[np.argmax(sh.distance(p,outer))])[0]
    wrong = sh.LinearRing(sh.get_coordinates(outer)+[0.,.10])
    data=json.loads((BASE/"data/c33-y66-facet.json").read_text())
    cuts=[]
    for lo,hi,base in data["hands"][side]["grooves"]:
        a,b=np.interp([lo,hi],[0.,1.],data["x"])
        cuts.append(sh.box(a,base-.05,b,base+1.))
    grooves=sh.union_all(cuts)
    a,b=[s.difference(grooves) for s in (inner,outer)]
    # Only trim the *source* of each directed test. Trimming the other
    # target too invents an open endpoint at vertical notch walls.
    off_ok=outer.buffer(.001,quad_segs=32).covers(a) and inner.buffer(.001,quad_segs=32).covers(b)
    absolute=max(max(sh.distance(sh.points(sh.get_coordinates(i)),j)) for i,j in ((a,outer),(b,inner)))
    def unchanged(i,j):
        return covered(i,last,.0005) and covered(j,first,.0005)
    check(f"G1 S03 step {side}",unchanged(inner,outer) and off_ok,
          unchanged(inner,wrong),f"groove {step:.9f} at X{x:.5f} Z{z:.5f}, "
          f"C34 {last.hausdorff_distance(first):.9f}, introduced ≤{introduced:.9f}, "
          f"off groove {absolute:.8f}; +.10 step")
    # A physical filling patch on the upper surface, not a deleted
    # sample in the metrology. Check it with the same .02 cover test.
    x0,z0,x1,z1=cuts[1].bounds
    filled=sh.Polygon(inner).union(sh.box(x0,z0-.2,x1,z0+.35)).exterior
    check(f"G1 groove {side}",covered(last,inner,.02),covered(last,filled,.02),
          f"frozen section Hausdorff {inner.hausdorff_distance(last):.8f}; "
          f"filled X{x0:.3f}..{x1:.3f} Δ {last.hausdorff_distance(filled):.5f}")


def seats(out,g,wing,side):
    """L3: preserve the installed locating faces (not the nominal legacy
    void) and land. Compare to the actual fitted L2 export in both hands."""
    d=out/"stl"
    prior=load(out.parent/"run2/stl"/f"Wing_{side}_1_Alloy.stl")
    loss=prior-wing
    added=abs((wing-prior).volume())
    h=HANDS[side]
    def mirror(s):
        return s if h==1 else s.mirror((0,1,0))
    t=mesh(wing)
    x,y,z=t.triangles_center.T
    alignment=t.face_normals@frame(side)[1][2]
    legal=[]
    for key,x0,y0,level in SEATS:
        # Actual lower rim, stopping AT (never through) the land.
        # The exposure of the aft fillet can extend past the box in X.
        low=(x0-6.2)*S
        high=(x0+2.77)*S
        boxx=(x0+2.02)*S
        boxy=(y0+1.09)*S
        land=level-1e-6
        legacy=box([low,y0*S,level-1.],[boxx-.00002,boxy-.00002,level+3.])
        region=mirror(box([low,y0*S,level-1.],[high,boxy+1.,level])-legacy)
        legal.append(region)
        pr=mirror(box([low,y0*S,level],[high,boxy+1.,level+3.])+legacy)
        meet=abs((loss^pr).volume())
        bad=mirror(box([x0*S,boxy-.1,level],[x0*S+1,boxy+.25,level+.2]))
        neg=abs((prior^bad^pr).volume())
        band=(x>=low)&(x<=high)&(abs(y)>y0*S)&(abs(y)<boxy+1)&(z<land)&(z>level-1.)
        ang=t.area_faces[band&(abs(alignment+np.sqrt(.5))<1.e-6)].sum()
        end=t.area_faces[band&(alignment< -np.sqrt(.5)-1.e-6)].sum()
        volume=(loss^region).volume()
        def valid(v,a,u):
            return v>0 and a>0 and u<1e-8
        check(f"G1 relief {side} {key}",valid(volume,ang,meet),
              valid(volume,ang,neg) or valid(0.,0.,0.),
              f"removed {volume:.7f} mm³, 45° {ang:.6f} mm², boundary returns {end:.6f} mm², "
              f"land/locator Δ {meet:.9f}; unchanged and overcut {neg:.5f}")
        motor=union([load(d/p["stl"]) for p in g["parts"][f"Engine_{side}_{key}"]])
        def fit(m,dx=0.):
            return np.array([abs((m^motor.translate((dx,0.,-z))).volume())
                             for z in np.linspace(0.,2.7,28)])
        before,after=fit(prior),fit(wing)
        fault=fit(wing,.60)[0]
        check(f"G1 pylon sweep {side} {key}",max(after-before)<=1.e-8 and max(after[1:])<1.e-8,
              fault<=before[0]+1.e-8,
              f"28 positions; transit {max(after[1:]):.8f}, seated L2/L3 {before[0]:.9f}/{after[0]:.9f} "
              f"mm³; +.60 X {fault:.5f}")
    outside=abs((loss-union(legal)).volume())
    check(f"G1 relief containment {side}",outside<1e-8 and added<1e-8,
          abs((loss.translate((.1,0,1.))-union(legal)).volume())<1e-8,
          f"outside seats {outside:.9f} mm³ added {added:.9f}; +1 Z, +.1 X")


def mouth(out,prior,wing,side):
    """L4: difference the reimported STLs, not just the cutter volumes."""
    h=HANDS[side]
    def report(changed):
        removed=prior-changed
        # The original solid supplies the two axial ends and the datum
        # and wall faces; clip by each half-space independently.
        inside=removed
        for normal,limit in [((1,0,0),MOUTH_X[0]),((-1,0,0),-MOUTH_X[1]),
                             ((0,h,0),MOUTH_Y),((0,0,1),DATUM)]:
            inside=inside.trim_by_plane(normal,limit)
        excess=abs((removed-inside).volume())
        tri=mesh(removed).vertices
        err=np.max(h*tri[:,1]+tri[:,2]-(DATUM+MOUTH_Y+.30))
        return removed.volume(),abs((changed-prior).volume()),excess,err
    def volume(q):
        return .37<=q[0]<=.39 and q[1]<1e-8
    def contained(q):
        return q[2]<1.e-8 and q[3]<1.e-8
    live=report(wing)
    large=report(prior-out_mouth_chamfer(side,.40))
    wrong=report(prior-out_mouth_chamfer(side,inboard=True))
    check(f"G1 mouth volume {side}",volume(live),volume(large),
          f"removed {live[0]:.9f}, added {live[1]:.9f} mm³; .40 removes {large[0]:.6f}")
    check(f"G1 mouth prism {side}",contained(live),contained(wrong),
          f"outside {live[2]:.9f} mm³, diagonal excess {live[3]:.9f}; inboard {wrong[2]:.6f}")
    motor=load(out/"stl"/f"Engine_{side}_Out_8_Alloy.stl")
    male=motor.trim_by_plane((0,0,1),DATUM)
    swept=union([male,male.translate((0,0,-2.7))]).hull().trim_by_plane((0,0,1),DATUM)
    good=abs((swept^wing).volume())
    fault=abs((swept.translate((0,h*.6,0))^wing).volume())
    check(f"G2 out key sweep {side}",good<1.e-8,fault<1.e-8,
          f"continuous from -2.7 to seated {good:.9f} mm³; +.60 outboard {fault:.5f}")

    def datum_faces(m,sign):
        t=mesh(m)
        q=t.triangles[(np.max(abs(t.triangles[:,:,2]-DATUM),axis=1)<1.e-8)&
                      (t.face_normals[:,2]*sign>.999999)]
        return sh.union_all(sh.polygons(q[:,:,:2]*[1.,h]))
    top=datum_faces(motor,1)
    limit=top.bounds[3]
    def bearing(m):
        track=datum_faces(m,-1).intersection(sh.box(MOUTH_X[0],MOUTH_Y,MOUTH_X[1],limit))
        common=track.intersection(top)
        # Reject point/line-only intersections. Require a *filled* strip,
        # including at intervening triangulation vertices.
        def rectangle(a):
            parts=[p for p in sh.get_parts(a) if p.area>0.]
            poly=max(parts,key=lambda p:p.area)
            coords=sh.get_coordinates(poly)
            _,lo,_,hi=poly.bounds
            x=coords[:,0]
            x0,x1=min(x),max(x)
            rect=sh.box(x0+.00002,lo,x1-.00002,hi)
            assert rect.difference(poly).area<1.e-8
            return hi-lo,x1-x0-.00004
        return rectangle(track),rectangle(common)
    _,original=bearing(prior)
    track,contact=bearing(wing)
    negtrack,negcontact=bearing(prior-out_mouth_chamfer(side,.60))
    def valid(v):
        # L4.2b': the upper pad starts aft of the wing-side mouth edge.
        return v[0]>=.50 and v[1]>=6.48 and abs(v[1]-original[1])<=.001
    check(f"G2 out land {side}",valid(contact),
          valid(negcontact) or valid((contact[0],original[1]-.005)) or valid((contact[0],6.47)),
          f"actual {contact[0]:.6f} × {contact[1]:.6f}, wing track {track[0]:.6f} × {track[1]:.6f}; "
          f"pre-cut {original[1]:.6f}, Δ {abs(original[1]-contact[1]):.8f}; "
          f".60 contact {negcontact[0]:.6f}, track {negtrack[0]:.6f}; length -.005 / 6.47")


def exterior(old, panel, wing, cheek, side, l4):
    """Two-way full triangle cover against the archived exterior.

    Remove buried FB1 surfaces on the reference only. On the release
    remove only the internal pocket, not a box extended through the skin.
    Compare the same half-spaces on each side of the .35-wide bevel.
    """
    h = HANDS[side]
    o, r = frame(side)
    n = r[2]
    p, k = key_frame(side)
    mid = old.trim_by_plane((0,h,0),0.)
    # Only the exact ruled subtractive tool is allowed, not a mask
    # across the seat boxes. Its containment is independently gated.
    ref = ((mid+restore(side))+panel.trim_by_plane((0,h,0),66.))-seat_relief(side)
    if l4:
        ref=ref-out_mouth_chamfer(side)
    delta = []
    for sign,body in [(1,wing),(-1,cheek.trim_by_plane((0,h,0),0.))]:
        def cut(m):
            return mesh(m).slice_plane(o+sign*.175*n,sign*n).triangles
        a,b = cut(ref),cut(body)
        if sign==1:
            t = (b-p)@k.T
            faces = ((abs(t[:,:,0])<=HX+.151+FLARE)&(abs(t[:,:,1])<=HE+.151+FLARE)
                     &(t[:,:,2]<=DEPTH+.601)).all(1)
            assert faces.any()
            b = b[~faces]
        delta.extend(c33surface.directed(u,v)[0] for u,v in ((a,b),(b,a)))
    fault = c33surface.directed(a+[0.,0.,.10],b)[0]
    check(f"G1 exterior {side}",max(delta)<=1.e-6,fault<=.02,
          f"bidirectional mm {np.round(delta,8).tolist()}, +.10 Z {fault:.5f}")


def gauge(solid, side):
    loops = section(local(solid,*key_frame(side)),2.)
    return np.asarray(min(loops,key=lambda q:sh.Point(0.,0.).distance(q.centroid)).bounds)


def key(wing, cheek, side):
    o,r = frame(side)
    p,k = key_frame(side)
    shank = gauge(cheek,side)
    def clear(b):
        return (b-shank)*[-1,-1,1,1]
    gaps = clear(gauge(wing,side))
    fault = clear(gauge(wing_pocket(side,0.),side))
    def valid(v):
        return max(abs(v-.15))<1e-6
    data = []
    for m in (cheek,wing):
        q = (mesh(m).vertices-p)@k.T
        q = q[(abs(q[:,0])<=HX+.151)&(abs(q[:,1])<=HE+.151)&(q[:,2]<5.)]
        data.append(max(q[:,2]))
    spare = data[1]-data[0]
    engagement = data[0]-shank[[1,3]]*(k[1]@r[2])/(k[2]@r[2])
    check(f"G2 CAD fit {side}",valid(gaps) and spare>=.30 and
          np.allclose(np.sort(engagement).round(2),[2.86,4.14]),valid(fault),
          f"clear {gaps.round(6)}, engagement {np.sort(engagement).round(5)}, roof {spare:.5f}; zero {fault.round(6)}")
    # A reversed aperture must miss the whole tenon. The opposite hand
    # turned about Z reverses X. A roll about X reverses the cant in Z.
    def index(x,s):
        return 2*abs(178.85-x)-2*(HX+.15)>=1 or 2*abs(24.95-s)-2*(HE+.15)>=1
    flip = np.diag([1.,-1.,-1.])
    mismatch = 2*abs(178.85-p[0])-2*(HX+.15)
    check(f"G2 index {side}",index(p[0],(p-o)@r[1]) and mismatch>=1
          and (frame("L" if side=="R" else "R")[1][2]@flip@r[2])<.999,
          index(178.85,24.95),f"reversed X separation {mismatch:.4f}; centred key")
    # Cheek is the only contact outside |Y|=21.01893. Other fore parts
    # never enter that open halfspace. Check the full relative travel.
    def clash(dx):
        return max(abs((wing.translate(tuple(k[2]*z+dx*X))^cheek).volume())
                   for z in np.arange(0.,5.001,.125))
    good,bad = clash(0.),clash(.5)
    check(f"G2 sweep {side}",good<1e-7 and k[2]@r[2]>0,bad<1e-7,
          f"41 stations max intersection {good:.9f} mm3, .50 offset {bad:.4f}")


def wall(wing, side, evidence, previous):
    o,r = frame(side)
    w = local(wing,o,r)
    def rings(z):
        # The closed lamp recesses can contribute two more inner contours.
        outer,*holes = section(w,z)
        bore, = [h for h in holes if sh.Polygon(h).contains(sh.Point(XC,S0))]
        return outer,bore
    def measure(z):
        outer, aperture = rings(z)
        inner, skin = nearest_points(aperture,outer)
        return dict(z=z,wall=inner.distance(skin),mouth=list(inner.coords[0]),skin=list(skin.coords[0]))
    samples = [measure(z) for z in (1e-6,.10,.175,.20,.30,.50,.80,1.,1.60,2.50)]
    evidence[side] = samples
    lip = samples[0]["wall"]
    def gap(solid):
        # The complement inside the wing half-space has an isolated
        # pocket and exterior regions. Their closed triangle boundaries
        # include every bevel, lip, roof and side face. The bed-plane
        # closure faces lie only in air, never on the mating material.
        lo,hi=np.array([149.,10.,1e-8]),np.array([183.,39.,10.])
        regions=(box(lo,hi)-solid).decompose()
        pocket,=[m for m in regions if m.bounding_box()[0]>150 and m.bounding_box()[3]<182]
        bounds=np.array(pocket.bounding_box()).reshape(2,3)
        assert min(*(bounds[0,:2]-lo[:2]),*(hi-bounds[1]))>4 and bounds[0,2]<2e-8
        return min(pocket.min_gap(m,4.) for m in regions if m is not pocket)
    width=gap(w)
    bad=gap(local(previous,o,r))
    evidence[side+"_wall"]=width
    assert abs(bad-.822857)<.0001
    check(f"G2 wall {side}",min(width,lip,samples[3]['wall'])>=1.60,bad>=1.60,
          f"all surfaces {width:.6f}, lip {lip:.6f}, Z.20 {samples[3]['wall']:.6f}; L1 {bad:.6f}")


def main(out):
    lib = c.CDLL(str((out/"distance.dylib").resolve()))
    solver = c33surface.solver = lib.directed
    array = np.ctypeslib.ndpointer(dtype=np.float64,flags=("C_CONTIGUOUS",))
    solver.argtypes = [array,c.c_int,array,c.c_int,c.c_double,array]
    solver.restype = c.c_int
    g = json.loads((out/"geometry.json").read_text())
    d = out/"stl"
    original_inventory(d,g)
    before=json.loads((out.parent/"run2/sha256.json").read_text())["installed"]
    changed={n for n,v in before.items() if sha(d/n)!=v}
    allowed={f"Wing_{s}_1_Alloy.stl" for s in HANDS}
    check("G1 versus L2",changed==allowed,changed|{CHEEK}==allowed,
          f"{len(before)-len(changed)} unchanged STL digests, only {sorted(changed)}; cheek edit")
    l4=g["c35"]["revision"]=="L4"
    prev=out.parent/"run3"
    if l4:
        pins=json.loads((prev/"sha256.json").read_text())["installed"]
        assert all(sha(prev/"stl"/n)==v for n,v in pins.items())
        def identical_except_wings(got):
            return (len(got)==87 and got.keys()==pins.keys() and
                    {n for n in got if got[n]!=pins[n]}==allowed)
        inventory={str(f.relative_to(d)):sha(f) for f in d.rglob("*.stl")}
        check("G1 versus L3",identical_except_wings(inventory),
              identical_except_wings({**inventory,CHEEK:"fault"}),
              f"{sum(inventory[n]==v for n,v in pins.items())} unchanged digests, only {sorted(allowed)}; cheek edit")
    old,cheek = load(BASE/"stl"/SHELL),load(d/CHEEK)
    evidence = {}
    for side,h in HANDS.items():
        name = f"Wing_{side}_1_Alloy.stl"
        wing,panel = load(d/name),load(BASE/"stl"/name)
        profile(old,panel,wing,cheek,h)
        root(old,wing,cheek,g,side,d)
        join(old,panel,wing,side)
        if l4:
            prior=load(prev/"stl"/name)
            seats(out,g,prior,side)  # L3 replay before its one authorised exception
            mouth(out,prior,wing,side)
        else:
            seats(out,g,wing,side)
        exterior(old,panel,wing,cheek,side,l4)
        key(wing,cheek,side)
        wall(wing,side,evidence,load(out.parent/"run1/stl"/name))
    (out/"cad-gates.json").write_text(json.dumps(dict(gates=lines,wall=evidence),indent=1))
    if any("PASS / NEGATIVE CONTROL OK" not in line for line in lines):
        raise SystemExit("§7 STOP: do not slice or pack")


if __name__=="__main__":
    main(Path(sys.argv[1]))
