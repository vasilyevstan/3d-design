"""C37. All lengths in installed mm unless explicitly labelled bed."""
import hashlib
import math
from pathlib import Path
import sys
import zipfile

import numpy as np
import shapely as sh
from shapely import affinity
from scipy.optimize import linprog
from scipy.spatial import ConvexHull

from c37split import (BASE, FORE, UP, LOW, SRC, X, Z, POCKET, body, box, dump,
                      gear, mesh, poly, read, sha, source, stand, stand_pocket, yz)

LINES = []
UPPER_PIN = "279604ed1fe7207fd1a0b1222a70df7b5c6c87772208c21f9dd7f4fa04ce38a9"
LOWER_PIN = "88bc45327f6999f8ea3532a897f6b088451dfdb4df1761b52a900e4c5155d3a1"
UPPER_TRIAL = "fallback"


def gate(name, ok, neg, detail):
    bad = [k for k,v in neg.items() if v]
    assert neg and not bad, (name,"FALSE PASS",bad)
    line = f"GATE {name} {'PASS' if ok else 'FAIL'} / NEGATIVE CONTROL OK ({', '.join(neg)}): {detail}"
    LINES.append(line)
    print(line, flush=True)
    return bool(ok)


def save(out,section,extra):
    dest = out/"c37-gates.json"
    rows = read(dest) if dest.exists() else {}
    rows[section] = dict(lines=LINES,measurements=extra)
    dump(dest,rows)
    with (out.parent/"implement.txt").open("a") as f:
        print("\n".join(LINES),file=f)
    if not LINES or any(" FAIL " in s for s in LINES):
        raise SystemExit(1)


def digest(b):
    return hashlib.sha256(b).hexdigest()


def stream_pins():
    return {n:r for n,r in read(BASE/"data/c36-ledger.json")["plates"].items()
            if n not in ("P1","PB-C36")}


def g1_identity(out,g,u,l,f,job=None):
    a,b = f.split_by_plane((0.,0.,1.),Z)
    cut = stand_pocket()
    target = a-cut
    def diff(m,n):
        return [abs((m-n).volume()),abs((n-m).volume())]
    def valid(m,n):
        return max(diff(target,m)+diff(b,n))<.001 and abs((m^n).volume())<.001
    cube = box([183,-1,14],[184,0,15])
    add = box([183,-1,9.8],[184,0,10.8])
    pad = box([190,-.8,10.25],[199,.8,12.])
    key = box([X,-9,20],[285,9,Z+.001])
    overlap = box([148,-5,Z-.12],[150,5,Z+.12])
    assert abs((l^cube).volume()-1)<1.e-6 and (l^pad).volume()>.5
    removed = (a-u).volume()
    gate("G1 sets",valid(u,l) and abs(removed-8.483)<=.02 and
         all(len(m.decompose())==1 for m in (u,l)), {
             "belly -1":valid(u,l-cube),"±1":valid(u,l-cube+add),
             "J1 plane":valid(u,l-key),"overlap":valid(u+overlap,l),
             "merged 9 mm pad":valid(u,l+pad)},
         f"removed {removed:.6f}, U/L missing/add {diff(target,u)} {diff(b,l)}, "
         f"overlap {(l^u).volume():.6g}, parts {len(u.decompose())}/{len(l.decompose())}")
    pins = read(BASE/"data/sha256.json")["installed"]
    frozen = {k:v for k,v in pins.items() if not k.startswith(FORE+"_")}
    new = read(out/"sha256.json")
    stls = {str(p.relative_to(out/"stl")):sha(p) for p in (out/"stl").rglob("*.stl")}
    same = lambda d: all(d.get(k)==v for k,v in frozen.items()) and d==new["installed"]
    standname = g["parts"]["Stand"][0]["stl"]
    with zipfile.ZipFile(job or SRC) as src:
        refs = stream_pins()
        ids = {k:v["index"] for k,v in refs.items()}
        if job:
            from c37kit import ORDER
            ids = {k:ORDER.index(k)+1 for k in refs}
        streams = {k:src.read(f'Metadata/plate_{i}.gcode') for k,i in ids.items()}
    flip = lambda d: digest(bytes([d[0]^1])+d[1:])
    correct = lambda d: d=={k:r["sha256"] for k,r in refs.items()}
    values = {k:digest(v) for k,v in streams.items()}
    gate("G1 pins",same(stls) and correct(values),{
        "stand byte":same(dict(stls,**{standname:flip((out/"stl"/standname).read_bytes())})),
        "P2 byte":correct(dict(values,P2=flip(streams["P2"])))},
         f"{len(frozen)} protected STLs; {len(values)} C36 stream pins by name, P2 {values['P2'][:12]}")
    original = read(out.parent/"run1/sha256.json")["installed"]
    gate("G1′ no rebuild",original==stls,{"lower removed":original=={k:v for k,v in stls.items()
         if not k.startswith(LOW)}},f"{sum(original[k]==v for k,v in stls.items())}/{len(original)} run 1 STLs")


def g2_stand(g,u,f):
    pivot = np.asarray(g["stand31"]["pivot"])
    peg = stand.post(stand.peg(),pivot)
    roi = box((204,-10,Z),(225,10,33))
    native = f^roi
    def distance(m):
        return min(peg.translate(stand.RQ[:,0]*dx).min_gap(m,2.) for dx in (-.2,0.,.2))
    patch = box((212.4,-2.4,27.26),(215.554,2.4,27.36))
    clear = distance(u^roi)
    old = distance(native)
    flat = distance(native-stand_pocket(False))
    overlap = (peg^patch).volume()
    gate("G2 CAD",clear>=.3 and overlap>0 and POCKET[2]-POCKET[1]<=2.5,
         {"no pocket":old>=.3,"Z27.26 cap":distance((u^roi)+patch)>=.3,
          "no taper":flat>=.3},
         f"peg min at qX −.20/0/+.20 {clear:.6f}; no pocket {old:.5g}, flat {flat:.6f}, cap clash {overlap:.5f} mm³")


def nose():
    cutter = gear.socket_cut("Gear_Nose")[0]
    top = cutter.bounding_box()[5]
    return top,poly(cutter.slice(top-.0001)).buffer(.20,join_style=2)


def g3_nose(l):
    top,patch = nose()
    def stock(z):
        return z-top>=.55 and all(poly(l.slice(z-d)).covers(patch) for d in (.1,.3,.5))
    gate("G3 CAD",stock(Z),{"Z26.60":stock(26.6)},
         f"projection +.20 {patch.bounds}, ligament {Z-top:.6f} vs {26.6-top:.6f}")


def g4_colour(out,g,u,l):
    rows = g["parts"][UP]
    crest, = [r for r in rows if "crest" in r["feature"]]
    green, = [r for r in rows if r["feature"]=="Lower green band"]
    edge = body(out/"stl",[green]).bounding_box()[2]
    orig, = [r for r in source()["parts"][FORE] if "_5_" in r["stl"]]
    ref = body(BASE/"stl",[orig]).trim_by_plane((0,0,1),Z)
    slip = body(out/"stl",[crest])
    def valid(row):
        return row["slot"]==2 and abs((slip^ref).volume()-ref.volume())<.001 and abs(slip.volume()-59.52)<.02
    gaps = {}
    for i,r in enumerate(g["grooves"]):
        if "door" in r["feature"].lower():
            z = np.asarray(r["points"])[:,2]*g["scale"]
            gaps[r["feature"]+" "+str(i)] = [z.min(),z.max()]
    for side,doors in g["door_window_outlines"].items():
        for i,p in enumerate(doors):
            z = np.asarray(p)[:,2]*g["scale"]
            gaps[side+str(i+1)] = [z.min(),z.max()]
    for i,r in enumerate(rows+g["parts"]["Fuselage_Aft"]):
        if "window" in r["feature"].lower() or "glazing" in r["feature"].lower():
            gaps["glass"+str(i)] = body(out/"stl",[r]).bounding_box()[2::3]
    def crosses(z):
        return [n for n,(a,b) in gaps.items() if a-.2<z<b+.2]
    def seam(z,dy):
        return abs(z-edge)<=.05 and abs(dy)<=.10
    win = next(r for r in rows if "Cabin windows"==r["feature"])
    def glass(row):
        return row["slot"]==3 and sha(out/"stl"/row["stl"])==sha(BASE/"stl"/row["stl"])
    gate("G4 CAD",valid(crest) and glass(win) and seam(Z,0) and not crosses(Z) and
         {p["slot"] for p in g["parts"][LOW]}=={1} and
         abs(l.bounding_box()[5]-u.bounding_box()[2])<.0001,{
             "F5-B":valid(dict(crest,slot=1)),"Z28.94":seam(28.94,0),
             "Z26.50":not crosses(26.50),"filled window":glass(dict(win,slot=1)),
             "stand seam +.25":seam(Z,.25)},
         f"edge Δ{edge-Z:.6f}, crest {slip.volume():.5f} Evergreen, "
         f"{len(gaps)} outlines min {min(max(a-Z,Z-b) for a,b in gaps.values()):.4f}, NEG crosses {crosses(26.50)}")


def roll(mouth,section):
    # Relax the actual receiver to its convex hull. Minimise the maximum
    # violated supporting halfspace over BOTH free translations. This is
    # a lower bound on wrong-way insertion error, not a fixed-centre test.
    hull = ConvexHull(sh.get_coordinates(mouth))
    normals = hull.equations[:,:2]
    rhs = -hull.equations[:,2]
    mat = np.c_[-normals,-np.ones(len(rhs))]
    xy = sh.get_coordinates(section.convex_hull)-[0,33.16]
    rad = np.linalg.norm(xy,axis=1).max()
    def probe(angle):
        c,s = math.cos(math.radians(angle)),math.sin(math.radians(angle))
        support = (normals@(xy@[[c,s],[-s,c]]).T).max(axis=1)
        opt = linprog([0,0,1],A_ub=mat,b_ub=rhs-support,bounds=(None,None))
        assert opt.success
        return float(opt.fun)
    samples = {a:probe(a) for a in range(0,361,5)}
    low = min(v for a,v in samples.items() if 20<=a<=340)
    bounds = []
    for a in range(20,340,5):
        if min(samples[a],samples[a+5])<=low+1:
            samples.update({a+j*.5:probe(a+j*.5) for j in range(1,10)})
            bounds.append(min(samples[a+j*.5] for j in range(11))-rad*math.radians(.25))
        else:
            bounds.append(min(samples[a],samples[a+5])-rad*math.radians(2.5))
    return dict(bound=min(bounds),samples=samples,radius=rad)


def g8_j1(out,g,u,l,f):
    aft = body(out/"stl",g["parts"]["Fuselage_Aft"])
    section = yz(aft,X+.05)
    mouth, = [sh.Polygon(h) for p in sh.get_parts(section) for h in p.interiors
              if sh.Polygon(h).covers(sh.Point(0,33.16))]
    a,b = yz(u,X+.05),yz(l,X+.05)
    sweeps = [roll(mouth,a.union(affinity.translate(b,xoff=d))) for d in (-.14,0.,.14)]
    bounds = [s["bound"] for s in sweeps]
    spun = affinity.translate(affinity.rotate(a,90,origin=(0,33.16)),1.74548,2.79995)
    fits = mouth.buffer(.650,quad_segs=128).covers(spun)
    symmetric = sh.Point(0,33.16).buffer(4.)
    native = yz(f,X+.05)
    gate("G8 CAD",min(bounds)>=1. and abs(mouth.area-209.686)<.002 and fits and
         abs(b.area-8.84)<.001 and native.symmetric_difference(a|b).area<.001,
         {"trimmed 90°":roll(mouth,a)["bound"]>=1.,
          "symmetric":roll(mouth,symmetric)["bound"]>=1.},
         f"mouth {mouth.area:.5f}, J1 {a.area:.5f}+{b.area:.5f}; certified {np.round(bounds,5)}, trimmed fits .650 at 90°={fits}")
    return sweeps


def assembly(out):
    g = read(out/"geometry.json")
    f = body(BASE/"stl",source()["parts"][FORE])
    u,l = [body(out/"stl",g["parts"][k]) for k in (UP,LOW)]
    g1_identity(out,g,u,l,f)
    g2_stand(g,u,f)
    g3_nose(l)
    g4_colour(out,g,u,l)
    save(out,"assembly",g8_j1(out,g,u,l,f))


def clipped(t,level):
    """Clip a triangle to z <= level, preserving all three coordinates."""
    v = []
    for p,q in zip(t,np.roll(t,-1,axis=0)):
        if p[2]<=level:
            v.append(p)
        if (p[2]<=level)!=(q[2]<=level):
            v.append(p+(q-p)*((level-p[2])/(q[2]-p[2])))
    return np.asarray(v)


def paint_geometry(a):
    import c31m3f as mf
    from xml.etree import ElementTree as ET
    p = a.w/"input.3mf"
    obj, = mf.plate_objects(p,1)
    assert not any("support" in c["subtype"] for c in obj["comps"])
    c, = [c for c in obj["comps"] if c["subtype"]=="normal_part"]
    with zipfile.ZipFile(p) as z:
        v,f = mf.read_part(z,c["path"],c["cid"])
        root = ET.fromstring(z.read(c["path"]))
        row, = [q for q in root.iter(mf.NS3+"object") if q.get("id")==c["cid"]]
        state = np.array([t.get("paint_supports","") for t in row.iter(mf.NS3+"triangle")])
    tr = ((mf.to_bed(v,c["T"],obj["T"],obj["org"])-a.t)@a.R)[f]
    y = abs(tr[:,:,1])
    sel = ((tr[:,:,0].max(1)>157.0001)&(tr[:,:,0].min(1)<178.9999)&
           (y.max(1)>19.0001)&(y.min(1)<29.9999)&(tr[:,:,2].max(1)>Z-2.9999))
    assert np.all(np.isin(state[sel],("4","8")))
    return tr[state=="4"]


def g5_tenon(a,lower):
    from c35wing import body_tenon, HANDS, key_frame
    from c37roads import Roads,under
    painted = paint_geometry(a)
    run1 = Roads(a.w.parents[2]/"run1","P1L")
    details = {}
    settings = a.layout["settings"]
    tight = settings.get("raft_first_layer_expansion")=="0"
    name = a.name+" "+a.recipe["trial"]
    for side,h in HANDS.items():
        both = painted[painted[:,0,1]*h>0]
        triangles = both[both[:,:,0].max(1)<179.]
        o,r = key_frame(side)
        coords = (triangles-o)@r.T
        tip = np.all(abs(coords[:,:,2]-3.5)<.0001,axis=1)
        lead = np.all(abs(coords[:,:,2]-coords[:,:,1]-4.7)<.0001,axis=1)
        inward = (np.all(abs(coords[:,:,1]+1.5)<.0001,axis=1)&
                  (coords[:,:,2].min(1)>=2.92-.0001))
        assert np.all(tip|lead|inward) and all(k.any() for k in (tip,lead,inward))
        def footprint(z):
            rings = [clipped(t,Z-z) for t in both]
            return sh.union_all([sh.Polygon(p[:,:2]) for p in rings if len(p)>=3]).buffer(.00002)
        # Support is allowed beneath, not above, the painted face. Test
        # each entire slab against the smallest permitted XY section.
        ids = np.flatnonzero(a.support&(a.v[:,0,1]*h>=0))
        spread = [0.,0.]
        violation = []
        clear = 100.
        cut = body_tenon(side)
        rest = lower-cut
        for z in np.unique(a.z[ids]):
            j = ids[a.z[ids]==z]
            paths = a.caps(j)
            area = footprint(z)
            bed = z<=.2
            limit = 3 if bed and not tight else 1
            excess = paths.difference(area.buffer(limit,quad_segs=32))
            if not excess.is_empty:
                violation.append([z,excess.area,excess.bounds])
            n = int(not bed)
            spread[n] = max(spread[n],sh.distance(sh.points(sh.get_coordinates(paths)),area).max()
                            if not area.is_empty else 1.e3)
            if bed:
                distance = paths.distance(a.caps(a.sets[z]))
                continue
            # Exact minimum over the swept non-tenon outline in this band
            # by clipping the solid and projecting all its boundary facets.
            z0 = max(0.,z-a.r["h"][j].max()-.30)
            band = rest^box((150,min(17*h,32*h),Z-z-.30),(179,max(17*h,32*h),Z-z0))
            if not band.is_empty():
                clear = min(clear,a.caps(j[a.v[j,0,0]<179]).distance(poly(band.project())))
        region = (158.5,min(23.6*h,26.5*h),177.5,max(23.6*h,26.5*h))
        first,rows = next((z,m) for z,k in a.sets.items() if len(m:=a.near(k,region)))
        k = under(a,first)
        k = k[(a.role[k]=="Support interface")&(a.v[k,0,1]*h>0)&(a.v[k,0,0]<179)]
        j = next((k[a.z[k]==z] for z in np.unique(a.z[k])[::-1]
                  if a.caps(k[a.z[k]==z]).intersects(a.caps(rows))),np.array([],dtype=int))
        mat = a.caps(j)
        # Query the whole two 18-mm sweeps, even if an endpoint has no
        # sliced move. Also query every paid return and short diagonal.
        lead_y = np.mean(triangles[lead,:,1].min()),np.mean(triangles[lead,:,1].max())
        axes = [sh.LineString([(159,y),(177,y)]) for y in lead_y]
        checks = [(x,.17) for x in axes]+[(sh.LineString(a.v[i]),a.rad[i]) for i in rows]
        def unbacked(plane):
            return max((part.length for line,rad in checks
                        for part in sh.get_parts(line-plane.buffer(rad-.03,quad_segs=24))),default=0.)
        gap = unbacked(mat)
        stripe = sh.box(164,25.24*h-.8,172,25.24*h+.8)
        removed = unbacked(mat-stripe)
        missing = unbacked(sh.Polygon())
        # Pitch perpendicular to the interface raster (ignore turnarounds).
        v = a.v[j]
        pitch = 1.e3
        if len(v):
            delta = v[:,1]-v[:,0]
            longest = np.linalg.norm(delta,axis=1).argmax()
            direction = delta[longest]/np.linalg.norm(delta[longest])
            normal = np.array([-direction[1],direction[0]])
            sel = (abs(delta@normal)<.002)&(abs(delta@direction)>.4)
            positions = np.sort(v[sel].mean(1)@normal)
            if len(positions)>1:
                pitch = np.diff(positions).max()
        width = np.ptp((mesh(cut).vertices-o)@r[1])
        def fits(residue):
            return width+residue<=3.05 and width+residue<3.3
        def confined(p,z):
            return footprint(z).buffer(1).covers(p)
        cross = sh.LineString([(166,25*h),(166,21*h)]).buffer(.2)
        outside = sh.LineString([(165,27.15*h+1.5*h),(167,27.15*h+1.5*h)]).buffer(.20)
        bed0 = run1.sup[.2]
        foot = run1.caps(bed0[run1.v[bed0,0,1]*h>0])
        # V1 C01's .855 witness is the XY projection of the first
        # three courses (.20 through .60), not just the .20 bed skin.
        model = run1.caps(np.concatenate([run1.sets[z] for z in run1.levels[:3]]))
        moved = affinity.translate(foot,yoff=-h*.60).distance(model)
        manual = lambda t:t=="normal(manual)"
        ok = (len(ids)>0 and not violation and clear>=.30 and distance>=.35 and pitch<=.42 and gap<=.50 and
              settings["support_interface_spacing"]=="0" and settings["support_top_z_distance"]=="0.20" and
              settings["support_interface_top_layers"]=="2" and settings["independent_support_layer_height"]=="0" and
              fits(0) and manual(settings["support_type"]) and
              len(rows)>0 and np.ptp(a.v[rows,:,0])>=17.)
        gate("G5 "+name+" "+side,ok,{
            "8×1.6 stripe":removed<=.5,side+" omitted 18 mm":missing<=.5,
            "pocket crossing":confined(cross,.4),".16 nub":fits(.16),"auto":manual("normal(auto)"),
            "run1 −.60":moved>=.35,"Z.40 +1.5":confined(outside,.40)},
            f"isolated Z{first:.2f} (not model bridge), paid interface {len(j)} "
            f"Z{np.unique(a.z[j])}, pitch {pitch:.4f}, "
            f"gap {gap:.4f} (stripe {removed:.3f}, absent {missing:.2f}); "
            f"bed/above spread {np.round(spread,5)} / {1 if tight else 3},1; bed clearance {distance:.5f} "
            f"(run1 {foot.distance(model):.5f}→{moved:.5f}), non-tenon XY {clear:.4f}, "
            f"outside {len(violation)} layers; {width:.4f} mm")
        details[side] = dict(first=first,pitch=pitch,gap=gap,spread=spread,clear=clear,bed=distance,
                             violations=violation,width=width)
    return details


def tenons(out,trial):
    from c37roads import Roads
    g = read(out/"geometry.json")
    lower = body(out/"stl",g["parts"][LOW])
    save(out,"tenons-"+trial,g5_tenon(Roads(out,"P1L",trial),lower))


def fairing(out,a,result):
    from c37roads import Roads,under,gaps,intervals
    from shapely.ops import substring
    g = read(out/"geometry.json")
    l,u = [body(out/"stl",g["parts"][k]) for k in (LOW,UP)]
    f = body(BASE/"stl",source()["parts"][FORE]).split_by_plane((0.,0.,1.),Z)[1]
    # The actual split and C36 are identical solids below the cut.
    # Also inspect the fairing profiles and one-sided limits at the
    # seam. A difference at Z±.02 is not a ledge on a sloped cheek.
    roi = box((180,-35,0),(258,35,Z))
    lost,extra = ((f-l)^roi).volume(),((l-f)^roi).volume()
    xx = np.r_[np.linspace(128,133,101),np.linspace(186,258,1441)]
    ln = sh.linestrings(np.stack((np.c_[xx,xx*0-35],np.c_[xx,xx*0+35]),1))
    def seam(m,z):
        return sh.bounds(sh.intersection(ln,poly(m.slice(z))))[:,1::2]
    ledge = abs(seam(l,Z-1.e-5)-seam(u,Z+1.e-5)).max()
    heights = np.linspace(14.,Z-1.e-5,1317)
    rays = sh.linestrings(np.stack([np.c_[heights*0,heights],np.c_[heights*0+36,heights]],1))
    def profile(x):
        return sh.bounds(sh.intersection(rays,yz(l,x)))[:,2]
    def fill(x):
        r = profile(x)
        return np.maximum.accumulate(r+heights)-heights-r
    bloat = fill(208).max()
    shelf = fill(185)[-1]
    haus = max(yz(l,x).hausdorff_distance(yz(f,x)) for x in np.arange(180.,258.01,1.))
    def shape(d,e):
        return d<=.05 and e<=.05
    gate("G-S6-FAIR-SHAPE",abs(lost)+abs(extra)<1.e-6 and shape(haus,ledge),
         {"45° fill":shape(bloat,shelf)},f"Δ sets {lost:.7g}/{extra:.7g}, "
         f"H {haus:.6f}, ledge {ledge:.6f}; fill {bloat:.3f}/{shelf:.3f}")
    contacts = []
    for z,j in a.sup.items():
        ids = j[(a.role[j]=="Support interface")&(a.v[j,0,0]>179)]
        if not len(ids):
            continue
        mat = a.caps(ids)
        for w in a.levels[(a.levels>z)&(a.levels<=z+.5)]:
            if w-a.h[w]-z>.25001:
                continue
            contacts.append(mat&a.caps(a.near(a.sets[w],mat.bounds)))
    contact = sh.union_all(contacts)
    aft = sh.box(226.5,-35,258,35)
    z3_area = (contact&aft).area
    # Run 1 has exactly the coarse-grid counterexample. Clip the bare
    # intervals to the canoe instead of charging all of Zone 2 to it.
    def longest(s):
        z = s.levels[np.searchsorted(s.levels,3.2)]
        ids = s.sets[z]
        ids = ids[s.ext[ids]]
        free = gaps(s,ids,under(s,z))
        peak,offset = 0.,0
        for seq in s.chains(ids):
            open_spans = intervals(s,seq,free[offset:offset+len(seq)])
            offset += len(seq)
            if not open_spans:
                continue
            path = sh.LineString(np.vstack((s.v[seq,0],s.v[seq[-1],1])))
            for lo,hi in open_spans:
                peak = max(peak,(substring(path,lo,hi)&aft).length)
        return peak
    z3_old = longest(Roads(out.parent/"run1","P1L"))
    z3 = longest(a)
    r = profile(230.)
    coarse,fine = [(r[:-i]-r[i:]).max() for i in (20,8)]
    def clean(area,span,step):
        return area==0 and span<=5 and step<=.412
    bad = [q for q in result["faults"] if a.v[(a.r["line"]>=q["lines"][0])&
            (a.r["line"]<=q["lines"][1]),:,0].max()>=226.5]
    gate("G-S6-Z3-CLEAN",clean(z3_area,z3,fine) and not bad,
         {"run1 .20 below Z6":clean(0.,z3_old,coarse)},
         f"support {z3_area:.6f}, faults {len(bad)}, X230 step {fine:.4f} vs {coarse:.4f}, "
         f"Z3.24/3.20 air {z3:.3f} vs {z3_old:.3f}")
    m = mesh(l)
    x,y,z = m.triangles_center.T
    paint = paint_geometry(a)
    camera = np.array([-368.80,-900.28,26.18])
    angle = a.layout["paint"]["angle"]
    cap,vis = (85.,0.) if angle==75. else (175.,.50)
    scars = {}
    for sign,side in ((-1,"L"),(1,"R")):
        tr = paint[(paint[:,0,1]*sign>0)&(paint[:,:,0].min(1)>179)]
        n = np.cross(tr[:,1]-tr[:,0],tr[:,2]-tr[:,0])
        areas = .5*np.linalg.norm(n,axis=1)
        # XML decimal roundoff can invert sub-micron slivers. Bound
        # their total separately and include them in the area.
        slivers = areas[n[:,2]<2*areas*np.sin(np.radians(angle))].sum()
        window = sh.box(180.,min(18.4*sign,23.8*sign),226.5,max(18.4*sign,23.8*sign))
        assert window.buffer(1.e-6).covers(sh.multipoints(tr[:,:,:2].reshape(-1,2)))
        wing = body(out/"stl",g["parts"]["Wing_"+side])
        centres = tr.mean(1)
        front = np.einsum("ij,ij->i",n,camera-centres)>0.
        visible = sum((area for area,p in zip(areas[front],centres[front])
                      if not wing.ray_cast(p,camera) and not l.ray_cast(p+1.e-6*(camera-p),camera)
                      and not u.ray_cast(p,camera)),0.)
        auto = ((x>128)&(x<258)&(y*sign>14)&(z<27.11)&
                (m.face_normals[:,2]>np.sqrt(.5))&~((x>158)&(x<178)&(abs(y)>23.8)))
        total = m.area_faces[auto].sum()
        steep = m.area_faces[auto&(m.face_normals[:,2]>np.sin(np.radians(angle)))].sum()
        touch = contact&sh.box(0,min(0.,40*sign),300,max(0.,40*sign))
        valid = lambda area,seen:area<=cap and seen<=vis
        gate("G-S6-Z2-SCAR-CAP "+side,slivers<1.e-6 and valid(areas.sum(),visible) and
             touch.area>0 and window.covers(touch),{"auto >45°":valid(total,0.)},
             f"paint {areas.sum():.4f} (unclipped {steep:.3f}), paid contact XY {touch.area:.4f}, "
             f"Stand visible {visible:.6f}, auto {total:.2f}")
        scars[side] = dict(paint=areas.sum(),contact=touch.area,visible=visible,auto=total,slivers=slivers)
    return dict(hausdorff=haus,ledge=ledge,fill=[bloat,shelf],canoe=z3_area,coarse=z3_old,scar=scars)


def g6_backing(out,plate,trial="primary"):
    from c37roads import Roads, screen, cut_control, witness, differential,g6_nose
    a = Roads(out,plate,trial)
    if plate=="P1":
        result = witness(a)
    elif plate=="P1U":
        lip = g6_nose(out,a)
        result = differential(out,a)
        result["nose"] = lip
    else:
        if plate=="P1L":
            cut_control(a)
        result = screen(a)
        if plate=="P1L":
            result["fairing"] = fairing(out,a,result)
        print("Largest:",sorted(result["faults"],key=lambda x:-x["run"])[:2])
    save(out,"G6-"+plate+"-"+trial,result)


def nose_paid(a):
    top,patch = nose()
    layers = []
    for z in a.levels[:6]:
        j = a.near(a.sets[z],patch.bounds)
        layers.append(a.caps(j[a.role[j]!="Sparse infill"]))
    def ok(floors,cut=Z):
        return (np.allclose(a.levels[:6],.20+.08*np.arange(6)) and cut-top>=.55 and
                all(x.covers(patch) for x in floors))
    hole = sh.box(48.1,-.3,48.7,.3)
    open_region = patch.buffer(-.4)
    clear = [a.caps(a.near(a.sets[z],patch.bounds)).intersection(open_region).area
             for z in a.levels[6:] if z<Z-top+4]
    gate("G3 paid",ok(layers) and max(clear)<.00001,{
        "Z26.60":ok(layers,26.6),"missing course 2 patch":ok([layers[0],layers[1]-hole,*layers[2:]])},
        f"{patch.area:.5f} mm² × 6 whole paid layers, stock {Z-top:.5f}, fill {max(clear):.6f}")


def colour_paid(u,l):
    from c30paths import feat_mask
    def white(a):
        return set(a.r["tool"][a.model|a.support])=={0} and a.cost["changes"]==0
    def occupancy(tool):
        return all(set(tool[j])=={1} for j in witnesses)
    witnesses = []
    for z in u.levels:
        if u.inst(z)-.5*u.h[z]>=28.939:
            break
        for side in (-1,1):
            j = u.near(u.sets[z],(133.78,min(21.02*side,21.78*side),184.22,max(21.02*side,21.78*side)))
            j = j[feat_mask(u.r,("Outer wall","Overhang wall"))[j]]
            if len(j):
                witnesses.append(j)
    tool = u.r["tool"]
    bad = tool.copy()
    bad[witnesses[0]] = 0
    count = 2*sum(u.inst(z)-.5*u.h[z]<28.939 for z in u.levels)
    gate("G4 paid",white(l) and len(witnesses)==count and occupancy(tool)
         and set(tool[u.model])=={0,1,2,3},{"F5-B packed":occupancy(bad),
         "lost side/course":len(witnesses[:-1])==count},
         f"crest {sum(len(j) for j in witnesses)} moves / {len(witnesses)} sides×layers, "
         f"tools {sorted(map(int,set(tool[np.concatenate(witnesses)])))}; lower mono")


def band(lower):
    # M5 fixed denominator. Clip partially covered triangles along the
    # true h/Z boundary, never by the height of just their centroid.
    m = mesh(lower)
    x,y,z = m.triangles_center.T
    visible = (m.face_normals[:,2]<-math.cos(math.radians(15)))&(x<X-.005)&~(
        ((abs(x-48.44)<4.1)&(abs(y)<3.4)&(z>15.65))|
        ((x>=208.5)&(x<=224)&(abs(y)<4)&(z>13.55))|
        ((abs(x-218.06)<4)&(abs(abs(y)-12)<4)&(z>12.65)))
    t = m.triangles[visible]
    area = m.area_faces[visible]
    assert abs(area.sum()-4513.658)<.01,area.sum()
    def ratio(start):
        level = Z-start
        all_in = t[:,:,2].max(1)<=level
        n = area[all_in].sum()
        for tri in t[(~all_in)&(t[:,:,2].min(1)<level)]:
            polygon = clipped(tri,level)
            n += .5*np.linalg.norm(np.cross(polygon[1:-1]-polygon[0],polygon[2:]-polygon[0]),axis=1).sum()
        return n/4513.658
    return {s:ratio(s) for s in (13.20,13.40,14.17,16.57)}


def dome_grid(out):
    import trimesh
    m = trimesh.load(out/"stl/Fore_Lower_1_Porcelain.stl",force="mesh")
    xy = np.array(np.meshgrid(np.arange(8,283,.5),np.arange(-27,27.01,.5))).reshape(2,-1).T
    p,i,face = m.ray.intersects_location(np.c_[xy,np.full(len(xy),-5.)],
        np.tile([0.,0.,1.],(len(xy),1)),multiple_hits=False)
    keep = (Z-p[:,2]>=13.24)&(abs(m.face_normals[face,2])>np.cos(np.radians(15)))
    return xy[i[keep]],Z-p[keep,2]


def solid_top(a,xy,skin,erase=False,prototype=False):
    # L12: zero-tolerance anchor first, independent of role. Only solid
    # bead edges within .20 count below it; sparse infill never counts.
    witness = [234.58974573,1.81231468]
    pts = sh.points(np.vstack((xy,witness)))
    tree = sh.STRtree(pts)
    top = np.zeros(len(pts))
    stock = np.zeros(len(pts))
    done = np.zeros(len(pts),bool)
    solid = np.isin(a.role,("Top surface","Internal solid infill","Bridge","Outer wall",
                     "Inner wall","Overhang wall","Bottom surface","Gap infill","Floating vertical shell"))
    old_stock,old_active,removed = 0.,True,0
    for z in a.levels[::-1]:
        if z<11.:
            break
        ids = a.sets[z]
        if erase and abs(z-16.3291)<.0001:
            x,y = a.v[ids].mean(1).T
            cut = (x>=165.5)&(x<=173.5)&(abs(y)<=.8)
            removed = int(cut.sum())
            ids = ids[~cut]
        axes = sh.linestrings(a.v[ids])
        r = a.rad[ids]
        ii,jj = tree.query(axes,predicate="dwithin",distance=r+.20)
        distance = sh.distance(axes[ii],pts[jj])-r[ii]
        anchor = distance<=0
        closed = distance<.20
        if prototype:
            # Cross-check L12's inscribed four-segments-per-quadrant
            # end caps as well as the analytic distance to the segment.
            anchor = sh.contains(sh.buffer(axes,r,quad_segs=4)[ii],pts[jj])
            closed = sh.contains(sh.buffer(axes,r+.20,quad_segs=4)[ii],pts[jj])
        top[jj[anchor&(top[jj]==0)]] = z
        hit = np.zeros(len(pts),bool)
        hit[jj[closed&solid[ids[ii]]]] = True
        done |= (top>0)&~hit
        stock[(top>0)&~done] += a.h[z]
        if z<=15.5268:
            old_active &= bool(hit[-1])
            if old_active:
                old_stock += a.h[z]
    if erase:
        assert removed
    depth = stock[:-1]
    thin = depth<.80
    return dict(sha256=a.cost["sha256"],samples=len(xy),missing=int((top[:-1]==0).sum()),
                low_surfaces=int((skin-top[:-1]>.5*.080233+.02).sum()),
                thin80=int(thin.sum()),thin72=int((depth<.72).sum()),minimum=depth.min(),
                thin_at=np.c_[xy[thin],skin[thin],top[:-1][thin],depth[thin]],removed=removed,
                witness=dict(at=witness,old_anchor=15.5268,old_stock=old_stock,
                             anchor=top[-1],stock=stock[-1]))


def upper_grid(out,u):
    from c36slice import retained_profile
    from c37roads import Roads,OLD_UPPER
    from c37slice import upper_profile,UPPER_PROJECT
    old = Roads(out.parent/"run3","P1U")
    assert old.cost["sha256"]==OLD_UPPER and old.recipe["project"]==UPPER_PROJECT
    trial = u.recipe["trial"]
    target = np.insert(old.levels,1,[.32] if trial=="primary" else [.28,.36])
    kept = retained_profile(u.w,upper_profile(trial))
    def correct(zs,retained):
        return retained and np.array_equal(zs,target)
    shift = target.copy()
    shift[-2] += .0001
    exact = np.array_equal(u.levels[u.levels>.44],old.levels[old.levels>.44])
    first = [z for z in u.levels if z<=.44]
    heights = np.asarray([u.h[z] for z in first])
    settings = u.layout==old.layout and u.recipe["primary"]==old.recipe["project"]
    valid = (correct(u.levels,kept) and exact and settings and not u.support.any() and
             np.allclose(heights,np.diff([0.,*first]),atol=1.e-6))
    return gate("G7 grid P1U",valid,{"Z shift":correct(shift,True),"discarded":correct(target,False),
        "retained metadata only":correct(old.levels,True)},
        f"{len(u.levels)}/{len(target)} Zs incl bed; {np.asarray(first)}; "
        f"above .44 identical={exact}, retained={kept}, paid {u.cost['sha256'][:8]}")


def g7_recipe(out,u,l,lower,upper):
    from c36slice import retained_profile
    from c37slice import GRID, PROFILE
    from c37roads import Roads
    upper_grid(out,u)
    coverage = band(lower)
    def check(a,grid,kept,start):
        return (kept and len(grid)==149 and np.max(abs(grid-GRID))<.00011 and
                all(abs(a.h[z]-.080)<.00001 for z in grid[1:69]) and
                all(a.h[z]<=.085 for z in grid[107:]) and coverage[start]>=.8)
    for a in (l,):
        settings = a.layout["settings"]
        kept = retained_profile(a.w,PROFILE)
        ok = check(a,a.levels,kept,13.2)
        gate("G7 grid "+a.name,ok and float(settings["top_shell_thickness"])==.88
             and settings["top_shell_layers"]=="5"
             and settings["ironing_type"]=="no ironing" and settings["brim_type"]=="no_brim"
             and settings["raft_layers"]=="0" and settings["enable_prime_tower"]=="0"
             and settings["support_type"]=="normal(manual)"
             and a.R[2,2]==-1 and a.inst(0)==Z and not set(a.role)&{"Ironing","Brim","Raft","Prime tower"},
             {"14.17":coverage[14.17]>=.8,"13.40":coverage[13.4]>=.8,
              "flat .20":check(a,np.arange(1,84)*.20,True,16.57),
              "discarded":check(a,a.levels,False,13.2)},
             f"{len(a.levels)}/149 Zs, fine h max {max(a.h[z] for z in a.levels[107:]):.7f}, "
             f"{100*coverage[13.2]:.3f}% of 4513.658 vs {100*coverage[14.17]:.3f}/{100*coverage[13.4]:.3f}%")
    assert u.R[2,2]==1 and not u.support.any() and u.layout["settings"]["enable_prime_tower"]=="1"
    for a,m in ((u,upper),(l,lower)):
        skin = poly(m.slice(a.inst(.1)))
        j = a.sets[.2]
        paid = a.caps(j[a.role[j]=="Outer wall"])
        data = []
        for x in (155,195,220,235,250,270):
            axis = sh.LineString([(x,-30),(x,30)])
            d = np.subtract((skin&axis).bounds,(paid&axis).bounds)
            data.extend([-d[1],d[3]])
        def inset(v):
            return np.all(np.abs(np.asarray(v)-.10)<=.02)
        gate("G7 inset "+a.name,inset(data) and abs(float(a.layout["settings"]["elefant_foot_compensation"])-.10)<1.e-6,
             {".15":inset(np.array(data)+.05),"zero":inset(np.array(data)-.1)},
             f"same Z {a.inst(.1):.2f}, 12 edges incl male {min(data):.4f}–{max(data):.4f}, "
             f"nose X{paid.bounds[0]:.4f} vs {m.bounding_box()[0]:.4f}")
    xy,skin = dome_grid(out)
    def valid(r):
        return (r["samples"]==14680 and not r["missing"] and not r["thin72"] and
                (not r["thin80"] or (r["thin80"]==1 and np.array_equal(r["thin_at"][0,:2],[142.,0.]))))
    rows = solid_top(l,xy,skin)
    run1 = Roads(out.parent/"run1","P1L","fallback")
    old = solid_top(run1,xy,skin)
    cut = solid_top(l,xy,skin,True)
    assert old["sha256"].startswith("5f7bc676")
    w = rows["witness"]
    gate("G7 top P1L L12",valid(rows) and "; top_shell_thickness = 0.88" in l.text,
         {"run1 5f7bc676":valid(old),"8×1.6 at Z16.3291":valid(cut)},
         f"{len(xy)-rows['thin80']}/{len(xy)} ≥.80, {rows['thin72']} <.72, min {rows['minimum']:.6f}; "
         f"thin {np.round(rows['thin_at'][:2],5).tolist()}; X234.59 {w['old_stock']:.5f}→{w['stock']:.5f}; "
         f"NEG run1 {old['thin80']} thin min {old['minimum']:.5f}, erase {cut['thin80']} thin min {cut['minimum']:.5f}")
    proto = [solid_top(a,xy,skin,remove,True) for a,remove in ((l,False),(run1,False),(l,True))]
    gate("G7 L12 prototype",valid(proto[0]),{"run1":valid(proto[1]),"erase":valid(proto[2])},
         f"quad_segs=4 thin {[r['thin80'] for r in proto]}, <.72 {[r['thin72'] for r in proto]}")
    return dict(current=rows,run1=old,erase=cut,prototype=proto)


def g9_caps(out,u,l,job=None):
    import c30slice_lib as cli
    def row(raw):
        k = cli.header(raw.decode())
        return [k["seconds"],k["grams"],k["changes"]+int(sum(v>0 for v in k["slots"])>1)]
    streams = {a.name:a.text.encode() for a in (u,l)}
    pins = {a.name:a.cost["sha256"] for a in (u,l)}
    assert pins=={"P1U":UPPER_PIN,"P1L":LOWER_PIN}
    with zipfile.ZipFile(job or SRC) as z:
        for k,v in stream_pins().items():
            i = v["index"]
            if job:
                from c37kit import ORDER
                i = ORDER.index(k)+1
            streams[k] = z.read(f'Metadata/plate_{i}.gcode')
            pins[k] = v["sha256"]
    with zipfile.ZipFile(SRC) as z:
        old = z.read("Metadata/plate_1.gcode")
    with zipfile.ZipFile(out.parent/"run3"/SRC.name) as z:
        stale = z.read("Metadata/plate_2.gcode")
    rows = {k:row(v) for k,v in streams.items()}
    def match(data):
        return set(data)==set(pins) and all(digest(v)==pins[k] and row(v)==rows[k] for k,v in data.items())
    gate("G9 ledger",match(streams),{"stale P1":match(dict(streams,P1U=old)),
        "stale 1d3e4128":match(dict(streams,P1U=stale))},str(rows))
    def total(names):
        x = np.array([rows[k] for k in names]).sum(axis=0)
        return [int(x[0]),round(x[1],2),int(x[2])]
    kit = [k for k in rows if not k.startswith(("PB-","PJ-"))]
    ledger = dict(plates=rows,pins=pins,kit=total(kit),all=total(rows),pair=total(["P1U","P1L"]))
    for label,v,limit in (("P1U",rows[u.name],[18900,162,110]),
                          ("pair",ledger["pair"],[37800,275,140]),("P1L",rows[l.name],[10800,65,0]),
                          ("kit",ledger["kit"],[151589,881.40,924])):
        def under(value,caps=limit):
            return all(x<=y for x,y in zip(value,caps))
        controls = {name:under(np.array(limit)+np.eye(3)[i]*d)
                    for i,(name,d) in enumerate(zip(("+1 s","+.01 g","+1 seed"),(1,.01,1)))}
        controls["measured −1 s"] = under(v,[v[0]-1,*limit[1:]])
        gate("G9 "+label,under(v),controls,f"{cli.hms(v[0])} / {v[1]:.2f} g / {v[2]} seeded")
    dest = out/("c37-ledger-"+l.recipe["trial"]+".json")
    if job:
        assert read(dest)==ledger
    else:
        dump(dest,ledger)


def recipes(out,trial):
    from c37roads import Roads
    u = Roads(out,"P1U",UPPER_TRIAL)
    l = Roads(out,"P1L",trial)
    g = read(out/"geometry.json")
    lower,upper = [body(out/"stl",g["parts"][k]) for k in (LOW,UP)]
    nose_paid(l)
    colour_paid(u,l)
    g9_caps(out,u,l)
    save(out,"recipe-"+trial,g7_recipe(out,u,l,lower,upper))


def extraction(out,g,pivot,lower,upper,shift):
    from c35wing import union
    import trimesh
    # The neck terminates in a horizontal cut. Recover its height from
    # the mating STL instead of importing a previous seat/gap report.
    complete = body(out/"stl",g["parts"]["Stand"])
    v = mesh(complete).vertices
    near = v[(abs(v[:,0]-pivot[0])<8)&(abs(v[:,1])<6)&(v[:,2]<10.)]
    neck = near[:,2].max()
    base = complete.trim_by_plane((0.,0.,-1.),-neck)
    assert abs((base-complete).volume())<.01
    base = base.translate(shift*stand.AX)
    obst = [lower,upper]
    trucks = []
    for name,parts in g["parts"].items():
        if name not in ("Stand",LOW,UP):
            for part in parts:
                # C31's shared-edge colour meshes need its topology reader.
                m = trimesh.load(out/"stl"/part["stl"])
                obst.append(stand.G.from_arrays(m.vertices,m.faces))
        if name.startswith("Gear_") and "Nose" not in name:
            trucks.append(stand.swept_envelope(out,g,name)[0])
    static = base.min_gap(union(obst),4.)
    swept = min(base.min_gap(s,10.)-.35 for s in trucks)
    obst.extend(trucks)
    target = union(obst)
    tip = stand.belly_min(mesh(lower),pivot,neck)[0]
    origin = pivot+stand.AX*(tip-stand.PZ)/stand.AX[2]
    paths = []
    for axis,degrees in [((0,1,0),0),((0,1,0),5),((0,1,0),-5),((1,0,0),5),((1,0,0),-5)]:
        R = stand.rot_about(np.zeros(3),np.zeros(3),axis,degrees)[1]
        posed = base.transform(np.c_[R,origin-R@origin])
        vals = [posed.translate(-d*(R@stand.AX)).min_gap(target,4.) for d in np.arange(0,18.001,.05)]
        paths.append(min(vals)-.025)
        if axis==(0,1,0) and degrees==5:
            injected = min(posed.translate((.1-d)*(R@stand.AX)).min_gap(target,4.)
                           for d in np.arange(0,18.001,.05))-.025
    return np.asarray(paths),static,swept,injected


def g2_paid(out,g,upper,lower,u,l,job=None):
    from c35wing import local,union
    from c36stock import prism
    from c37roads import Roads
    pivot = np.array(g["stand31"]["pivot"])
    p = Roads(out,"P4",pack=job,index=7)
    qp = p.inst(p.levels[-1])
    top = p.caps(p.sets[p.levels[-1]])
    from scipy.optimize import brentq
    def layers(a,levels,rect,divisions=16):
        cells = []
        for z in levels:
            ids = a.near(a.sets[z],rect.bounds)
            edges = np.linspace(*a.slab[z],divisions+1)
            for start,end in zip(edges,edges[1:]):
                area = a.rounded(ids,(start+end)/2)&rect
                cells.extend(prism(poly,start,end) for poly in sh.get_parts(area) if poly.area>1.e-7)
        return union(cells)
    tool = layers(p,p.levels[-5:],sh.box(-3,-2.5,3,2.5))
    bounds = sh.box(209,-3.5,218,3.5)
    roof = local(layers(l,l.levels[l.levels<=1.4],bounds),pivot,stand.RQ.T)
    crown = layers(u,u.levels[u.levels<=1.40],bounds)
    shift = brentq(lambda d:(roof^tool.translate((0.,0.,d))).volume()-1.e-8,-.15,.20,xtol=1.e-6)
    seat = qp+shift
    def area(s):
        return max((h.area for h in sh.get_parts(poly(s.project()))),default=0.)
    shelf = roof^tool.translate((0.,0.,shift+.20))
    bearing = area(shelf)
    close = area(roof^tool.translate((0.,0.,shift+.05)))
    clipped_area = area(shelf.trim_by_plane((-1,0,0),.5))
    def sufficient(v):
        return v>=7.2
    def sign(m,n):
        overlap = (m^n).volume()
        if overlap>1.e-7:
            return -overlap**(1./3)
        # A large radius makes the exact triangle search quadratic on
        # these rounded tessellations. Always expand if the bound clips.
        near = m.min_gap(n,.55)
        return near if near<.55-1.e-8 else m.min_gap(n,3.)
    gaps = [sign(stand.post(tool.translate((dx,0,shift)),pivot),crown) for dx in (-.2,0,.2)]
    # Replace the stale C31 seat by the actual first enclosed ring.
    qbody = local(lower,pivot,stand.RQ.T)
    rim = sh.box(-3.1,-2.6,3.1,2.6).boundary
    bottom = next(q for q in np.arange(-3*stand.S,4.0,.05) if poly(qbody.slice(q)).covers(rim))
    rock = math.degrees(math.atan2(.40,seat-bottom))
    paths,static,swept,injected = extraction(out,g,pivot,lower,upper,shift)
    released = np.array([1.36474,1.08334,1.15563,1.17670,1.17670])
    # Inject the extra advance into the original run 1 +5° witness,
    # independently from whether a new seat moved in either direction.
    original = stand.post(stand.stand_body_q(9.326743762446965),pivot)
    mouth = pivot+stand.AX*(stand.belly_min(mesh(lower),pivot,9.326743762446965)[0]-stand.PZ)/stand.AX[2]
    R = stand.rot_about(np.zeros(3),np.zeros(3),(0,1,0),5)[1]
    fault = original.transform(np.c_[R,mouth-R@mouth]).translate((.03193+.10)*(R@stand.AX))
    bad5 = fault.min_gap(lower,4.)-.025
    # Floor bridge is tested for actual endpoints, not just paths that
    # happen to pass over some part of the pocket.
    z = next(z for z in u.levels if u.inst(z)>=POCKET[-1])
    j = u.near(u.sets[z],(213.578,-2.4,215.554,2.4))
    j = j[(u.role[j]=="Bridge")&(u.v[j,:,0].min(1)<213.578)&(u.v[j,:,0].max(1)>215.554)]
    prior = u.sets[u.levels[np.searchsorted(u.levels,z)-1]]
    mat = u.caps(u.near(prior,bounds.bounds))
    def bite(foot):
        return min((u.rad[i]-foot.distance(sh.Point(end)) for i in j for end in u.v[i]),default=-1.)
    no_land = mat-sh.box(209,-3,213.6,3)
    gate("G2 paid stand",min(gaps)>=.30 and sufficient(bearing) and abs(qp-15.34687)<.0001
         and abs(top.area-13.8)<.01 and rock<=2 and min(static,swept,min(paths))>=1. and
         np.all(abs(paths-released)<=.04) and bite(mat)>=.03,{
             "qX ≥−.5 removed":sufficient(clipped_area),"landing deleted":bite(no_land)>=.03,
             "run1 +.10 q +5°":bad5>=1.,"current +.10 q +5°":injected>=1.},
         f"q {qp:.6f}→{seat:.6f}, gaps {np.round(gaps,5)}, projection +.20 (not load proof) "
         f"{bearing:.4f}/{top.area:.4f} (within .05: {close:.4f}; clipped {clipped_area:.4f}), "
         f"rock {rock:.4f}°, static/swept {static:.5f}/{swept:.5f}, extraction {np.round(paths,5)}, "
         f"+.10 q NEG {bad5:.5f} (new {injected:.5f}), "
         f"{len(j)} bridges bite {bite(mat):.5f}")
    return dict(seat=seat,shift=shift,areas=[bearing,top.area,close,clipped_area],rock=rock,
                min_gap=gaps,static=static,swept=swept,extraction=paths,released=released,bite=bite(mat))


def fit(out,trial):
    from c37roads import Roads
    g = read(out/"geometry.json")
    upper,lower = [body(out/"stl",g["parts"][k]) for k in (UP,LOW)]
    u,l = Roads(out,"P1U",UPPER_TRIAL),Roads(out,"P1L",trial)
    save(out,"stand-"+trial,g2_paid(out,g,upper,lower,u,l))


def paid_key(out,trial,job=None):
    from c37roads import Roads
    g = read(out/"geometry.json")
    aft = Roads(out,"P2",pack=job,index=3)
    legacy = trial=="legacy"
    u = Roads(out.parent/"run3","P1U") if legacy else Roads(out,"P1U",UPPER_TRIAL,job,2)
    l = Roads(out.parent/"run1","P1L") if legacy else Roads(out,"P1L",trial,job,1)
    assert abs(aft.levels[0]-aft.h[aft.levels[0]]-.74)<.00001
    bounds = (X+.0001,-8.5,X+21,8.5)
    window = sh.box(*bounds)
    stations = (1.,4.,8.,12.,16.,17.5)
    def cross(p,x):
        return (p&sh.LineString([(X+x,-8.3),(X+x,8.3)])).bounds[1::2]
    def footprint(a,z):
        return a.caps(a.near(a.sets[z],bounds))&window
    def center(a,z):
        return np.mean(a.slab[z])
    # Derive the expected male inventory from the registered CAD on the
    # actual global layer schedule, never from discovered male roads.
    male,expected,intervals,owner = {},{},{},{}
    moves,receiver = {},{}
    vertices = set()
    for a,k in ((u,UP),(l,LOW)):
        cad = body(out/"stl",g["parts"][k])
        v = mesh(cad).vertices
        vertices.update(v[v[:,0]>X+.0001,2])
        for z in a.levels:
            mid = center(a,z)
            ref = poly(cad.slice(mid))&window
            if ref.area<=.01:
                continue
            expected[mid] = ref
            male[mid] = footprint(a,z)
            owner[mid] = a.name
            intervals[mid] = a.slab[z]
            moves[mid] = (a,a.near(a.sets[z],bounds))
    rec,levels = {},{}
    vent = sh.Point(X+18.9,0)
    bore = []
    for z in aft.levels:
        h = center(aft,z)
        if h<24.56:
            here = footprint(aft,z)
            if not here.is_empty:
                bore.append(here.distance(vent))
        if 23.5<h<43.:
            rec[h] = footprint(aft,z)
            levels[h] = aft.slab[z]
            receiver[h] = aft.near(aft.sets[z],bounds)
    def whole(data):
        return set(data)==set(expected) and all(
            data[k].area>0 and data[k].bounds[2]-X>=18.0 and
            data[k].bounds[2]>=expected[k].bounds[2]-.15 and
            data[k].bounds[0]<=X+.15 and
            all(np.isfinite(cross(data[k],x)).all() for x in stations) for k in expected)
    def vent_ok(rec):
        return min(bore)>0 and all(
            not q.intersects(sh.box(X+.3,-.30,X+19.4,.30)) for h,q in rec.items() if 24.1<h<42.25)
    rows = {x:[] for x in stations}
    for h,plane in rec.items():
        if 24.<h<42.35:
            for x in stations:
                outer = window-plane
                path = sh.LineString([(X+x,-8.3),(X+x,8.3)])
                span, = [p for p in sh.get_parts(outer&path) if p.bounds[1]<0<p.bounds[3]]
                rows[x].append([h,*span.bounds[1::2]])
    branches = {}
    for x,row in rows.items():
        ht,A,B = np.array(row).T
        flanks = np.c_[A,-B]
        flat = np.median(flanks[(ht>=40.22)&(ht<=40.72)],axis=0)
        top = (ht>=40.90)&(ht<=41.24)
        slope = np.median(flanks[top]-ht[top,None],axis=0)
        assert np.max(abs(flat-slope-40.80131))<.001
        branches[x] = (flat,slope)
    def measure(data,intrusion=0.):
        results = []
        for h in sorted(expected):
            if h not in data:
                continue
            first = abs(h-Z)<.101
            for x in stations:
                left,right = cross(data[h],x)
                ht,A,B = np.array(rows[x]).T
                i = np.searchsorted(ht,h)
                assert 0<i<len(ht) and ht[i]-ht[i-1]<.241
                if 40.60<=h<=41.24:
                    flat,slope = branches[x]
                    ext = flat if h<=40.80131 else slope+h
                else:
                    ext = [np.interp(h,ht,A),-np.interp(h,ht,B)]
                factor = 1 if 31.16<=h<=40.80131 else 1/math.sqrt(2)
                for index,d in enumerate((np.array([left,-right])-ext)*factor):
                    if abs(h-40.92)<1.e-5:
                        d -= intrusion
                    ok = d>=.15 if first else .10<=d<=.15
                    results.append([owner[h],h,x,index,d,ok])
        return results
    results = measure(male)
    # Full footprint sweep. Include both sides of every CAD vertex
    # and every layer boundary, not just the six bearing stations.
    planes = sorted({float(z)+d for z in [*vertices,*[b for span in
                 [*levels.values(),*intervals.values()] for b in span]] for d in (-.0001,0,.0001)})
    def occupied(a,b):
        hits = []
        for z in planes:
            for h,(m,n) in intervals.items():
                if m<=z<=n:
                    for k,(r,s) in levels.items():
                        if r<=z<=s:
                            hits.append((z,h,k))
        clashes = []
        injected = 0.
        tiles = 0
        # A full slab is only an early OUT. For every overlapping slab,
        # subdivide the shared Z band, including vertex planes ±.0001.
        # Either rounded envelope contains its bead over the whole tile.
        for h,(start,end) in intervals.items():
            m,j = moves[h]
            for k,(bottom,top) in levels.items():
                lo,hi = max(start,bottom),min(end,top)
                if hi<lo or (a[h]&b[k]).area<=1.e-6:
                    continue
                edges = np.unique(np.r_[np.linspace(lo,hi,41),[p for p in planes if lo<p<hi]])
                for z0,z1 in zip(edges,edges[1:] if hi>lo else edges):
                    tiles += 1
                    pa = m.rounded(j,z0,z1)&window
                    pb = aft.rounded(receiver[k],z0,z1)&window
                    q = pa&pb
                    if q.area>1.e-6:
                        clashes.append([h,k,q.area,q.bounds,z0,z1])
                    mid = (z0+z1)*.5
                    q = affinity.translate(m.rounded(j,mid)&window,yoff=.20)&aft.rounded(receiver[k],mid)
                    injected = max(injected,q.area)
        return len(hits),clashes,tiles,injected
    n,clash,tiles,injected = occupied(male,rec)
    end = max(p.bounds[2] for p in male.values())
    spare = min((q&sh.LineString([(X+18.,0.),(X+21.,0.)])).bounds[0] for h,q in rec.items()
                if 24.6<h<41.7)-end
    mids = sorted(male)
    neg = {}
    for part in (u.name,l.name):
        hs = sorted([h for h in mids if owner[h]==part],key=lambda h:abs(h-Z))
        for label,h in (("first",hs[0]),("middle",hs[len(hs)//2]),("tip",hs[-1])):
            neg[part+" "+label] = whole({k:v for k,v in male.items() if k!=h})
    fill = dict(rec)
    k = min(rec,key=lambda h:abs(h-41.6))
    fill[k] |= sh.box(X+5,-4,X+6,4)
    neg["roof filled"] = vent_ok(fill)
    intruder = dict(male)
    h = min(mids,key=lambda h:abs(h-(Z-.10)))
    intruder[h] = affinity.translate(male[h],yoff=.20)
    neg["+.20 bed"] = all(v[-1] for v in measure(intruder) if v[1]==h)
    neg["+.20 Y rounded"] = injected<=1.e-6
    corner = [v for v in measure(male,.010) if abs(v[1]-40.92)<1.e-5]
    assert len(corner)==12
    neg["chamfer +.010"] = all(v[-1] for v in corner)
    old = Roads(out,"P1")
    def register(job):
        from c37roads import OLD_UPPER
        return (abs(job.inst(0)-Z)<.0001 and job.lift==0 and
                job.cost["sha256"]==(OLD_UPPER if legacy else UPPER_PIN))
    neg["renamed 90694a13"] = register(old)
    expected_n = len(expected)*len(stations)*2
    good = sum(bool(v[-1]) for v in results)
    failed = [row for row in results if not row[-1]]
    # Also replay the 1,104 L11 side checks. A station in the old
    # .20–.44 slab passes only if ALL new subcourses at that station pass.
    # The full unsimplified sweep below still visits every bead and plane.
    if not legacy:
        def rolled(rows):
            bins = {}
            for name,h,x,side,d,ok in rows:
                split = name=="P1U" and Z+.20<h<Z+.44
                bins.setdefault((name,Z+.32 if split else h,x,side),[]).append(bool(ok))
            return sum(all(v) and len(v)==(3 if k[1]==Z+.32 else 1) for k,v in bins.items())
        nominal = rolled(results)
        count = 1104+2*len(stations)*2
        neg["lost .28 subcourse"] = rolled([r for r in results if abs(r[1]-Z-.24)>.0001])==1104
    else:
        nominal,count = good,888
    distances = [v[4] for v in results if abs(v[1]-Z)>.101]
    gate("G8 paid "+trial,good==expected_n==count and (legacy or nominal==1104)
         and whole(male) and vent_ok(rec) and register(u) and
         spare>0 and not clash,neg,f"{good}/{expected_n} sides, "
         f"{nominal}/{888 if legacy else 1104} reference, {len(expected)} CAD courses, "
         f"{n} plane pairs, {tiles} tiles, {len(clash)} rounded overlaps; "
         f"range {min(distances):.6f}–{max(distances):.6f}, +.010→{corner[0][4]:.6f}, +.20 Y→{injected:.5f}; "
         f"spare {spare:.5f}, vent r {min(bore):.5f}, bad rows {failed[:1]}")
    report = dict(rows=results,reference=nominal,clash=clash,planes=planes,spare=spare,vent=min(bore))
    if job:
        return report
    save(out,"J1-"+trial,report)


if __name__=="__main__":
    sys.modules["c37gates"] = sys.modules[__name__]
    from c37roads import inherited
    out = Path(sys.argv[1]).resolve()
    {"assembly":assembly,"tenons":tenons,"backing":g6_backing,"recipes":recipes,
     "fit":fit,"key":paid_key,"inherited":inherited}[sys.argv[2]](out,*sys.argv[3:])
