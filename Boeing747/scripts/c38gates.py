"""L15 PG checks, on isolated or packed G-code. No Studio invocation."""
import base64
from collections import Counter, defaultdict
import hashlib
from itertools import combinations
import math
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import numpy as np
import shapely as sh
from scipy.spatial import cKDTree
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import maximum_bipartite_matching

from c38grey import LABELS, NAMES, LEDGER, DY, cli, original, read, sha, write
import c37roads as roads

TOWER = "Prime tower"
WALL = ("Inner wall","Outer wall","Overhang wall")
XY = re.compile(r"([XYZFIJE])(-?[0-9.]+)")
ROLE = ["Brim","Support","Support interface",*WALL,"Sparse infill","Internal solid infill",
        "Floating vertical shell","Bottom surface","Top surface","Bridge","Gap infill",
        "Gap fill",TOWER]
COLS = ("z","x","y","u","v","i","j","g","e","feed","tool","role","h","width","line","block","break")
Z,X,Y,U,V,I,J,G,E,F,T,R,H,W,L,B,BRK = range(len(COLS))
LINES = []
FAILED = []


def gate(name,ok,negs,detail):
    assert negs and not any(negs.values()),(name,negs)
    s = (f"GATE {name} {'PASS' if ok else 'FAIL'} / NEGATIVE CONTROL OK: {detail}; "
         +", ".join(negs)+" rejected")
    print(s,flush=True)
    LINES.append(s)
    if not ok:
        FAILED.append(name)


def data(path,index):
    with ZipFile(path) as z:
        raw = z.read(f"Metadata/plate_{index}.gcode")
        assert hashlib.md5(raw).hexdigest()==z.read(f"Metadata/plate_{index}.gcode.md5").decode().strip().lower()
        cfg = ET.fromstring(z.read("Metadata/slice_info.config"))
        p, = [p for p in cfg.findall("plate") if p.find("metadata[@key='index']").get("value")==str(index)]
        names = {int(o.get("identify_id")):o.get("name") for o in p.findall("object")}
    return raw.decode(),names


def parse(text,names):
    # Commands, not G-code lines with a particular wall label. A hop can
    # be a helical G3 with no XY endpoint. Preserve the modal F and net E.
    rows = defaultdict(list)
    trips,blocks = [],[]
    role = label = prev = None
    z = x = y = height = h = width = feed = retract = 0.
    mask = obj = 0
    moves = []
    brk = True
    pos = text.index("; Z_HEIGHT:")
    tool = int(re.findall(r"(?m)^\s*M620 S([0-3])A",text[:pos])[-1])
    for k,s in enumerate(text[pos:].splitlines(),text.count("\n",0,pos)+1):
        if s.startswith("; Z_HEIGHT:"):
            z = float(s.split()[-1])
        elif s.startswith("; FEATURE:"):
            role = s.split(":")[1].strip()
        elif s.startswith("; LAYER_HEIGHT:"):
            h = float(s.split()[-1])
        elif s.startswith("; LINE_WIDTH:"):
            width = float(s.split()[-1])
        elif s.startswith("; OBJECT_ID:"):
            obj = int(s.split()[-1])
        elif s.startswith("; start printing object, unique label id:"):
            label = int(s.split()[-1])
        elif s.startswith("; stop printing object"):
            label = None
        elif s.startswith("M624 "):
            mask = int.from_bytes(base64.b64decode(s.split()[1]),"little")
            blocks.append((z,obj,label,mask))
        elif s.startswith("M625"):
            mask = 0
        elif s.strip() in ("T0","T1","T2","T3"):
            tool = int(s.strip()[1])
        elif s.startswith(("G0 ","G1 ","G2 ","G3 ")):
            d = {a:float(b) for a,b in XY.findall(s.partition(";")[0])}
            u,v = d.get("X",x),d.get("Y",y)
            e = d.get("E",0.)
            feed = d.get("F",feed)
            moved = u!=x or v!=y
            if e>0 and moved and role!="Custom":
                name = TOWER if role==TOWER else names[obj]
                if prev and prev!=name:
                    assert moves,(k,prev,name)
                    trips.append((prev,name,moves,k))
                rows[name].append((z,x,y,u,v,d.get("I",0.),d.get("J",0.),int(s[1]),e,
                                   feed,tool,ROLE.index(role),h,width,k,mask,brk or prev!=name))
                prev = name
                height = d.get("Z",height)
                paid_z = height
                brk = False
                moves = []
                retract = 0.
            elif prev is not None:
                retract -= e
                if moved or e<0. or "Z" in d:
                    brk = True
                if moved and e==0.:
                    moves.append((k,retract,height-paid_z,x,y,u,v,d.get("Z",height)-paid_z))
            height = d.get("Z",height)
            x,y = u,v
    return {k:np.asarray(v) for k,v in rows.items()},trips,blocks


def reference(src):
    rows = {}
    for key in ("PW-L","PW-R","PT"):
        rec = LEDGER[key]
        t,names = data(src,rec["index"])
        assert hashlib.sha256(t.encode()).hexdigest()==rec["sha256"]
        a,_,_ = parse(t,names)
        assert set(a)==set(names.values())|({TOWER} if key!="PT" else set())
        rows.update(a)
    assert set(rows)==set(NAMES)|{TOWER}
    return rows


def radii(a):
    # Stadium equivalent, per paid move, as in roads_c26.
    length = np.hypot(a[:,X]-a[:,U],a[:,Y]-a[:,V])
    w = a[:,E]*np.pi*.875**2/length/a[:,H]+a[:,H]*(1.-np.pi/4)
    return np.where(length>.02,w,a[:,W]).clip(.05,2.)/2


def bbox(a):
    assert not np.any(a[:,G]>1), "paid arc requires capsule subdivision"
    p,q = a[:,X:Y+1],a[:,U:V+1]
    r = radii(a)[:,None]
    return np.r_[(np.minimum(p,q)-r).min(0),(np.maximum(p,q)+r).max(0)]


def translate(box,dy):
    return np.array(box)+[0.,dy,0.,dy]


def spacing(boxes):
    shapes = {k:sh.box(*a) for k,a in boxes.items()}
    gaps = {f"{k}/{j}":shapes[k].distance(shapes[j]) for k,j in combinations(shapes,2)}
    edge = min(min(a[0],a[1],256-a[2],256-a[3]) for a in boxes.values())
    least = min(gaps.values())
    return dict(gaps=gaps,boxes=boxes,edge=edge,minimum=least,ok=bool(edge>=5 and least>=10))


def check_space(boxes,opts,stage):
    def change(name,delta):
        return spacing({**boxes,name:translate(boxes[name],delta)})
    res = spacing(boxes)
    t,r = change(TOWER,-10.),change("Wing_R",3.-opts["dy"]["Wing_R"])
    gate("G-SPACE"+stage,res["ok"],{"tower Y186":t["ok"],"PW-R +3":r["ok"]},
         f"pair {res['minimum']:.4f}, edge {res['edge']:.4f} mm vs {t['minimum']:.4f}, {r['minimum']:.4f}")
    return res


def preflight(src,opts):
    rows = reference(src)
    boxes = {k:translate(bbox(a),opts["dy"].get(k,10.)) for k,a in rows.items()}
    # Include the true CAD outline in addition to the translated paid
    # supports, brims and tower. Do not expand the tip by the root brim.
    for k,pts in opts["cad"].items():
        b = boxes[k]
        boxes[k] = np.r_[np.minimum(b[:2],pts[:2]),np.maximum(b[2:],pts[3:5])]
    res = check_space(boxes,opts," CAD")
    def aligned(errors):
        return set(errors)==set(NAMES) and max(errors.values())<1.e-6
    gate("G-ID CAD",aligned(opts["errors"]),{"X+.01":aligned(dict(opts["errors"],Wing_R=.01))},
         "90 STL SHA; 4 unchanged objects, ΔX=0, ΔY="+str(opts["dy"]))
    res.update(lines=LINES.copy(),ok=not FAILED)
    return res


def shifted(a,dy):
    p = a.copy()
    p[:,[Y,V]] -= dy
    return p


def groups(a):
    return roads.groups(a[:,Z],np.arange(len(a)))


def same(a,b):
    """Bijection including direction, arc sense, role, tool and E.
    Use the original order if possible, else a sparse perfect matching.
    """
    if len(a)!=len(b):
        return False
    cols = [X,Y,U,V,I,J,E,G,R,T]
    tol = np.array([.0015]*6+[.00002,.1,.1,.1])
    u,v = a[:,cols],b[:,cols]
    if np.all(abs(u-v)<=tol+1.e-12):
        return True
    pairs = cKDTree(u/tol).sparse_distance_matrix(cKDTree(v/tol),1.+1.e-8,p=np.inf,
                                                   output_type="coo_matrix")
    if pairs.nnz<len(a):
        return False
    pairs.data[:] = 1.
    return bool((maximum_bipartite_matching(csr_matrix(pairs))>=0).all())


class Object(roads.Replay):
    """Use C37's chain, whole-air and contact code in single-plate XY."""
    def __init__(self,a):
        self.t,self.R,self.lift = np.zeros(3),np.eye(3),0.
        self.r = {key:a[:,j] for key,j in zip(("x0","y0","x1","y1","h","ztop","tool","E"),
                                              (X,Y,U,V,H,Z,T,E))}
        self.r.update(w=2*radii(a),feats=ROLE,feat=a[:,R].astype(int),brk=a[:,BRK].astype(bool),
                      line=a[:,L].astype(int))
        self.index_moves()


def scan(a,levels):
    result = []
    for z in levels:
        if z==a.levels[0]:
            continue
        ids = a.sets[z]
        ids = ids[a.ext[ids]]
        if not len(ids):
            continue
        free = roads.gaps(a,ids,roads.under(a,z))
        i = 0
        for seq in a.chains(ids):
            for x,y in roads.intervals(a,seq,free[i:i+len(seq)]):
                if y-x>=4.8:
                    result.append(roads.span_info(a,seq,x,y))
            i += len(seq)
        assert i==len(ids)
    return result


def differential(a,b,changed):
    # Include the next course and the second course above the changed
    # support interface (one-layer support gap), not just the changed Z.
    new,old = Object(a),Object(b)
    assert np.array_equal(new.levels,old.levels)
    focus = sorted({z for h in changed for z in new.levels if h<=z<=h+.32001})
    compare = sorted({z for h in focus for z in old.levels if abs(h-z)<=.30})
    test,ref = scan(new,focus),scan(old,compare)
    checks = []
    for r in test:
        path = sh.LineString(r["coords"])
        near = [(path.hausdorff_distance(sh.LineString(q["coords"])),q) for q in ref
                if abs(q["z"]-r["z"])<=.30 and q["family"]==r["family"]]
        dist,q = min(near,key=lambda pair:pair[0],default=(2.,None))
        growth = r["run"]-q["run"] if dist<=1 else None
        fail = r["run"]>5. if growth is None else growth>.05
        checks.append(dict(z=r["bed"],lines=r["gap_lines"],run=r["run"],growth=growth,fail=bool(fail)))
    return dict(ok=not any(q["fail"] for q in checks),levels=len(focus),checks=checks)


def register(a,b):
    # An erroneous rigid shift is not a re-seamed/re-split layer.
    # Establish the registration against all four model extrema.
    def limits(p):
        xy = p[p[:,R]>=3,X:V+1].reshape(-1,2)
        return np.r_[xy.min(0),xy.max(0)]
    return bool(np.max(abs(limits(a)-limits(b)))<=.0015)


def identity(a,b,name):
    ga,gb = groups(a),groups(b)
    grid = np.round(.20+np.arange(991 if name.startswith("Wing") else 423)*.16,4)
    levels = list(ga)==list(gb)==list(grid)
    assert levels
    changes = [z for z in ga if not same(a[ga[z]],b[gb[z]])]
    error = max(abs(a[q,E].sum()/b[gb[z],E].sum()-1) for z,q in ga.items())
    diff = differential(a,b,changes)
    lights = a[a[:,T]==0]
    lamps = len(lights)==(234 if name.startswith("Wing") else 0) and same(lights,b[b[:,T]==0])
    ok = levels and register(a,b) and error<=.005 and diff["ok"] and lamps
    return dict(ok=bool(ok),count=len(a),layers=len(ga),changed=changes,max_E_fraction=error,
                lamps=len(lights),differential=diff)


def id_gate(pg,ref):
    tests = {n:identity(pg[n],ref[n],n) for n in NAMES}
    a,b = pg["Wing_R"],ref["Wing_R"]
    z = 79.24
    d = np.linalg.norm(a[:,1:3]-a[:,3:5],axis=1)
    i = np.argmax(d*((a[:,Z]==z)&(a[:,R]==ROLE.index("Outer wall"))))
    assert d[i]>=5.
    cut = np.delete(a,i,axis=0)
    cut[i,BRK] = 1
    defect = identity(cut,b,"Wing_R")
    negs = {"registration +.01":register(shifted(a,-.01),b),
            "PW-L vs 54d7ebc9":register(pg["Wing_L"],b),
            "cut identity":z not in defect["changed"] or defect["ok"],
            "cut differential":defect["differential"]["ok"]}
    bare = max((q["run"] for q in defect["differential"]["checks"] if q["fail"]),default=0.)
    cases = ", ".join(f"{n} {len(t['changed'])}/{t['layers']}" for n,t in tests.items())
    gate("G-ID",all(t["ok"] for t in tests.values()),negs,
         f"changed {cases}; ΔE ≤ {max(t['max_E_fraction'] for t in tests.values()):.5%}; "
         f"{sum(t['lamps'] for t in tests.values())} lamps; cut {d[i]:.3f} mm → {bare:.3f} air")
    return dict(objects=tests,cut=defect,cut_line=int(a[i,L]),cut_length=d[i])


def speed(a,b):
    # For a residual 1 µm split segment use the matching same-tool,
    # same-role wall at the same point. No wall move goes unmeasured.
    def walls(p):
        return p[np.isin(p[:,R],[ROLE.index(s) for s in WALL])]
    a,b = walls(a),walls(b)
    ga,gb = groups(a),groups(b)
    assert list(ga)==list(gb)
    below,high,meds = [],[],[]
    unmatched = 0
    for z,idx in ga.items():
        c,r = a[idx],b[gb[z]]
        if not (len(c)==len(r) and np.array_equal(c[:,[R,T]],r[:,[R,T]]) and
                np.max(abs(c[:,X:V+1]-r[:,X:V+1]))<=.0015):
            match = []
            for row in c:
                cand = r[(r[:,T]==row[T])&(r[:,R]==row[R])]
                path = sh.LineString(row[X:V+1].reshape(2,2))
                axes = sh.linestrings(cand[:,X:V+1].reshape(-1,2,2))
                distance = sh.hausdorff_distance(path,axes)
                j = np.argmin(distance)
                if distance[j]>.0022:
                    # A split endpoint can coincide with a longer wall.
                    d = np.maximum(*(sh.distance(sh.Point(p),axes) for p in path.coords))
                    j = np.argmin(d)
                    unmatched += int(d[j]>.0022)
                match.append(cand[j])
            r = np.asarray(match)
        ratio = c[:,F]/r[:,F]
        if z>=67.88:
            high.extend(ratio)
            meds.append((np.median(ratio),z))
        else:
            below.extend(ratio)
    def dist(ratios):
        return np.percentile(ratios,[0,50,95,100]) if ratios else []
    median,z = max(meds,default=(0.,None))
    peak = max(high,default=0.)
    return dict(ok=bool(not unmatched and median<=1.05 and peak<=1.15),
                wall_moves=len(a),unmatched=unmatched,max_median=median,at=z,peak=peak,
                below=dist(below),above=dist(high),over=sum(int(m>1.05) for m,z in meds))


def spd_gate(pg,ref):
    result = {n:speed(pg[n],ref[n]) for n in NAMES}
    bad = pg["Wing_R"].copy()
    bad[bad[:,Z]>100,F] *= 1.10
    neg = speed(bad,ref["Wing_R"])
    wings = [result["Wing_"+s] for s in "LR"]
    gate("G-SPD",all(r["ok"] for r in result.values()),{"F × 1.10":neg["ok"]},
         "L/R maximum median, peak "+", ".join(f"{r['max_median']:.6f}/{r['peak']:.6f}" for r in wings)
         +f"; control {neg['max_median']:.6f}")
    return dict(objects=result,negative=neg)


def adhesion(a,segments=24):
    first = a[a[:,Z]==.2]
    brim = first[:,R]==ROLE.index("Brim")
    assert brim.sum()==(a[:,R]==ROLE.index("Brim")).sum()
    def caps(q):
        return sh.union_all(sh.buffer(sh.linestrings(q[:,1:5].reshape(-1,2,2)),radii(q),
                                      quad_segs=segments))
    ring = caps(first[brim])
    base = caps(first[first[:,R]>=3])
    perimeter = max(sh.get_parts(base),key=lambda p:p.area).exterior
    def contact(poly):
        return perimeter.intersection(poly).length/perimeter.length
    loose = ring.difference(base.buffer(.222,quad_segs=32))
    assert not loose.is_empty
    return dict(contact=contact(ring),perimeter=perimeter.length,gap=base.distance(ring),
                brim_area=ring.area,base_area=base.area,negative=contact(loose))


def brim_gate(pg,ref):
    from c38grey import BASE
    c36 = read(BASE/"data/c36-gates.json")["PT"]["results"]
    results = {}
    negs = {}
    def part(a):
        # Already registered in the single's bed frame. Use the emitted
        # micron grid for XY/IJ and preserve direction, tool and paid E.
        return {role:Counter(map(tuple,np.round(a[a[:,R]==ROLE.index(role)][:,[X,Y,U,V,I,J,G,T,E]],
                                                8))) for role in ("Outer wall","Inner wall","Bottom surface")}

    def cut_root(first):
        # Remove a real contacting inner-loop brim move, not a detached
        # outer loop or a coincident section of the model wall.
        def caps(q):
            return sh.buffer(sh.linestrings(q[:,1:5].reshape(-1,2,2)),radii(q),quad_segs=24)
        base = sh.union_all(caps(first[first[:,R]>=3]))
        outer = max(sh.get_parts(base),key=lambda p:p.area).exterior
        ids = np.flatnonzero(first[:,R]==ROLE.index("Brim"))
        touch = sh.length(sh.intersection(caps(first[ids]),outer))
        i = ids[np.argmin(np.where(touch>=1.,touch,np.inf))]
        return int(first[i,L]),adhesion(np.delete(first,i,axis=0))

    for n in NAMES:
        cur,old = adhesion(pg[n]),adhesion(ref[n])
        if n.startswith("Tail"):
            # The cached C36 areas and both contact values pin the
            # 24-segment-per-quadrant swept-perimeter calculation.
            assert all(abs(old[k]-c36[n[-1]][k])<1.e-9 for k in ("brim_area","base_area","contact"))
            first,single = [p[p[:,Z]==.2] for p in (pg[n],ref[n])]
            def relative(value):
                return value>=old["contact"]-.00010
            def absolute(value):
                return value>=.9940
            def brim_e(a):
                return a[a[:,R]==ROLE.index("Brim"),E].sum()
            delta = brim_e(first)/brim_e(single)-1
            def intact(a):
                return part(a)==part(single) and all(part(a).values())
            ok = (relative(cur["contact"]) and absolute(cur["contact"]) and cur["gap"]==0.
                  and intact(first) and abs(delta)<=.005)
            cur.update(delta_pp=100*(cur["contact"]-old["contact"]),brim_E_fraction=delta,
                       identical={k:sum(v.values()) for k,v in part(first).items() if v==part(single)[k]})
            assert cur["negative"]==0.
            negs["N1 "+n+" +.222"] = relative(cur["negative"]) and absolute(cur["negative"])
            if n=="Tail_L":
                line,cut = cut_root(first)
                lost = (cur["contact"]-cut["contact"])*cur["perimeter"]
                assert lost>=.50
                negs[f"N2 cut {lost:.4f} mm relative"] = relative(cut["contact"])
                negs["N2 absolute"] = absolute(cut["contact"])
                negs["N3 −.011 pp"] = relative(old["contact"]-.00011)
                assert relative(old["contact"]-.00009) and absolute(old["contact"]-.00009)
                off = first.copy()
                for col in (X,U):
                    off[off[:,R]==ROLE.index("Outer wall"),col] += .01
                negs["N4 outer X+.01"] = intact(off)
                cur.update(cut_line=line,cut_contact=cut["contact"],lost_mm=lost)
            cur["convergence_only"] = {str(s):adhesion(pg[n],s)["contact"] for s in (64,128)}
        else:
            def valid(gap):
                return round(gap,3)==.222 and abs(old["gap"]-gap)<1.e-6
            ok = valid(cur["gap"])
            negs["N5 "+n+" bonded"] = valid(0.)
        results[n] = dict(current=cur,original=old,ok=bool(ok))
    c = {k:r["current"] for k,r in results.items()}
    gate("G-BRIM′",all(r["ok"] for r in results.values()),negs,
         f"PT R/L {c['Tail_R']['contact']:.9%}/{c['Tail_L']['contact']:.9%}, "
         f"Δ {c['Tail_R']['delta_pp']:+.6f}/{c['Tail_L']['delta_pp']:+.6f} pp; −.009 pp accepted; "
         f"PW gaps {c['Wing_R']['gap']:.6f}/{c['Wing_L']['gap']:.6f}")
    return results


def travels(trips,boxes):
    def inside(n,x,y):
        x0,y0,x1,y1 = boxes[n]
        return x0<=x<=x1 and y0<=y<=y1
    result = []
    for src,dst,moves,end in trips:
        # Auto Lift may ramp entirely within the departing footprint.
        # Measure BEFORE the first XY move leaving that footprint, never
        # at the arrival point. Include indirect flights via the AMS chute.
        for k,e,h,x,y,u,v,post in moves:
            if inside(src,x,y) and not inside(src,u,v):
                result.append(dict(src=src,dst=dst,line=k,net=e,lift=h,
                                   direct=bool(inside(dst,u,v)),ok=bool(e>=.79 and h>=.39)))
                break
        else:
            raise AssertionError((src,dst,end,"unaccounted crossing"))
    return result


def str_gate(trips,boxes):
    fly = travels(trips,boxes)
    def valid(rows):
        return bool(rows) and all(r["ok"] for r in rows)
    def mutate(column):
        # Zero the actual net retraction or pre-XY hop for one whole
        # inter-object trip, including any departure ramp.
        a,b,moves,k = next(r for r in trips if TOWER not in r[:2])
        mod = [list(row) for row in moves]
        for row in mod:
            row[column] = 0.
        return valid(travels([(a,b,mod,k)],boxes))
    n = sum(r["direct"] for r in fly)
    retract,hop = min(r["net"] for r in fly),min(r["lift"] for r in fly)
    gate("G-STR",valid(fly),{"no retract":mutate(1),"no lift":mutate(2)},
         f"{len(fly)} flights ({n} direct, {len(fly)-n} via chute); min {retract:.5f} / {hop:.5f} mm")
    return dict(count=len(fly),direct=n,net=retract,hop=hop,failures=[f for f in fly if not f["ok"]],
                routes=dict(Counter(r["src"]+" → "+r["dst"] for r in fly)))


def labels(text,names,pg,blocks,path=None,index=12):
    """L15b: replay the actual nested masks at each paid line, including lamps."""
    from io import BytesIO
    from PIL import Image
    from c38grey import BASE

    bits = dict(Wing_L=1,Tail_R=2,Tail_L=4,Wing_R=8)
    expected = {v:k for k,v in LABELS.items()}
    header = re.findall(r"(?m)^; model label id: ([0-9,]+)",text)
    with ZipFile(path or BASE/"Boeing747.gcode.3mf") as z:
        cfg = ET.fromstring(z.read("Metadata/slice_info.config"))
        plate, = [p for p in cfg.findall("plate") if p.find("metadata[@key='index']").get("value")==str(index)]
        enabled = plate.find("metadata[@key='label_object_enabled']").get("value")=="true"
        rgb = np.asarray(Image.open(BytesIO(z.read(f"Metadata/pick_{index}.png"))).convert("RGBA"),dtype=np.int32)
    # A set comparison alone would accept two swapped IDs. Each opaque
    # pixel must also land in its owner's all-height bed rectangle.
    iy,ix = np.nonzero(rgb[:,:,3])
    pick = rgb[iy,ix,:3] @ np.array([1,256,65536])
    x,y = (ix+.5)/2,256-(iy+.5)/2
    bounds = {n:bbox(pg[n]) for n in NAMES}
    def mapped(ids):
        if rgb.shape!=(512,512,4) or set(np.unique(ids))!=set(expected):
            return False
        for uid,n in expected.items():
            m = ids==uid
            x0,y0,x1,y1 = bounds[n]
            if not np.all((x[m]>=x0)&(x[m]<=x1)&(y[m]>=y0)&(y[m]<=y1)):
                return False
        return True
    pixels = {n:int(np.sum(pick==uid)) for uid,n in expected.items()}
    lines = {n:a[:,L].astype(int) for n,a in pg.items()}
    counts = {n:len(np.unique(pg[n][:,Z])) for n in NAMES}
    def decode(s):
        return int.from_bytes(base64.b64decode(s.split()[1],validate=True),"little")
    commands = {}
    witness = None
    z = None
    for k,s in enumerate(text.splitlines(),1):
        s = s.strip()
        if s.startswith("; Z_HEIGHT:"):
            z = float(s.split()[-1])
        elif s.startswith(("M624 ","M625")):
            commands[k] = s.partition(";")[0].strip()
            if z==2.44 and s=="M624 AQAAAAAAAAA=" and witness is None:
                witness = k
    nlines = k
    def replay(events):
        # M625 restores the enclosing mask, not necessarily zero.
        stack = []
        depth = pairs = 0
        balanced = True
        active = np.zeros(nlines+2,dtype=np.uint64)
        singleton = np.zeros(nlines+2,dtype=bool)
        start = 0
        for line,cmd in sorted(events.items()):
            if stack:
                active[start:line] = stack[-1]
                singleton[start:line] = any(v.bit_count()==1 for v in stack)
            if cmd.startswith("M624 "):
                stack.append(decode(cmd))
                depth = max(depth,len(stack))
            elif cmd=="M625" and stack:
                stack.pop()
                pairs += 1
            else:
                balanced = False
            start = line
        wrong = missing = 0
        bad_lines = []
        layers = {}
        for n,bit in bits.items():
            mask = active[lines[n]]
            good = mask==bit
            missing += int((mask==0).sum())
            wrong += int(((mask!=0)&~good).sum())
            layers[n] = len(np.unique(pg[n][good,Z]))
            bad_lines.extend(lines[n][~good][:3].tolist())
        tower = lines[TOWER][singleton[lines[TOWER]]]
        return dict(pairs=pairs,balanced=balanced and not stack,depth=depth,wrong=wrong,
                    unlabelled=missing,tower_wrong=len(tower),counts=layers,
                    witness_lines=bad_lines+tower[:3].tolist())
    objects = sum(len(lines[n]) for n in bits)
    tower = len(lines[TOWER])
    individual = defaultdict(set)
    for z,i,label,mask in blocks:
        if i==label and i in expected and mask==bits[expected[i]]:
            individual[expected[i]].add(z)
    def valid(r,ids):
        return (r["wrong"]==r["unlabelled"]==r["tower_wrong"]==0 and r["balanced"]
                and r["pairs"]==len(blocks)==3891 and r["depth"]<=2 and objects==906646 and tower==5232
                and r["counts"]==counts==dict(zip(NAMES,(991,423,423,991)))
                and all(individual[n]==set(pg[n][:,Z]) for n in NAMES)
                and enabled and names==expected and header==["3801,3802,3803,3804"]
                and mapped(ids))
    live = replay(commands)
    if not valid(live,pick):
        raise SystemExit(f"G-LBL FAIL: {live}; pick {pixels}, mapped={mapped(pick)}")
    # The first Wing_L block at Z2.44 is followed by another valid
    # block there: this corruption passes the former layer-only check.
    assert witness==50497
    n1 = replay({**commands,witness:"M624 AgAAAAAAAAA="})
    n2 = replay({})
    # Wrap just the first tower block with a singleton. Check (b)
    # independently so a changed pair count cannot satisfy the control.
    first = int(lines[TOWER][0])
    last = int(lines[TOWER][lines[TOWER]<min(lines[n][0] for n in NAMES)][-1])
    n3 = replay({**commands,first-1:"M624 CAAAAAAAAAA=",last+1:"M625"})
    swapped = np.where(pick==3802,3803,np.where(pick==3803,3802,pick))
    assert n1["pairs"]==3891 and n1["counts"]==counts and n1["wrong"]==688
    assert n2["unlabelled"]==objects and n3["balanced"] and n3["tower_wrong"]>0
    assert not mapped(swapped)
    gate("G-LBL",valid(live,pick),{"N1 L50497 1→2 (688 wrong)":valid(n1,pick),
         "N2 stripped":valid(n2,pick),"N3 tower bit 8":valid(n3,pick),
         "N4 swapped tail IDs":valid(live,swapped)},
         f"0 wrong/unlabelled of {objects}, 0 singleton of {tower} tower, {live['pairs']} pairs "
         f"depth {live['depth']}, layers {list(counts.values())}, pick pixels {list(pixels.values())}")
    return dict(live,paid=objects,tower=tower,pixels=pixels,controls=dict(N1=n1,N2=n2,N3=n3,N4=False))


def colour(text,tower):
    def values(t):
        actual = cli.colour_changes(t)[0]
        return actual,actual+1
    def valid(pair,z):
        return pair[0]<=25 and pair[1]<=26 and abs(z-8.52)<=.1600001
    pair,z = values(text),tower[:,Z].max()
    # Insert two actual changes immediately before unload, returning
    # to the last loaded slot. Never count the machine start twice.
    stop = text.index("; MACHINE_END_GCODE_START")
    last = int(cli.M620_LOAD.findall(text[:stop])[-1])
    fault = values(text[:stop]+f"\nM620 S{2-last}A\nM620 S{last}A\n"+text[stop:])
    assert fault[0]==pair[0]+2
    singles = tuple(sum(LEDGER[n][k] for n in ("PW-L","PW-R")) for k in ("changes","seeded"))
    gate("G-CLR",valid(pair,z),{"singles 48/50":valid(singles,z),
         "two extra M620":valid(fault,z),"tower +.32":valid(pair,8.84)},
         f"{pair[0]} actual / {pair[1]} seeded, tower Z{z:.2f}")
    return dict(actual=pair[0],seeded=pair[1],tower=z,extra=fault)


KIT = ("P1L","P1U","P2","PG","PE","P4","P5")
PROOFS = ("PJ-T32","PJ-S31")
REPRINT = ("PW-R","PW-L","PT")
CAPS = {"PG":(21682,101.34,26),"kit":(151589,881.40,924),"print_set":(156600,930.,1050)}


def totals(rows,names):
    q = {k:round(sum(rows[n][k] for n in names),2) for k in ("seconds","grams","seeded","changes")}
    return dict(q,hms=cli.hms(q["seconds"]))


def cost_gate(row):
    rows = dict(LEDGER,PG=row)
    scopes = dict(PG=("PG",),kit=KIT,print_set=KIT+PROOFS,all_plates=tuple(rows))
    ledger = {k:totals(rows,scope) for k,scope in scopes.items()}
    def fits(rec,cap):
        return all(rec[k]<=v for k,v in zip(("seconds","grams","seeded"),cap,strict=True))
    for scope,limits in CAPS.items():
        r = ledger[scope]
        negs = {}
        for k,delta,limit in zip(("seconds","grams","seeded"),(1,.01,1),limits,strict=True):
            negs[k] = fits(dict(r,**{k:limit+delta}),limits)
        if scope=="kit":
            negs["PG + 4/5/9"] = fits(totals(rows,KIT+REPRINT),limits)
        gate("G-CAP "+scope,fits(r,limits),negs,
             f"{r['hms']} / {r['grams']:.2f} g / {r['seeded']} seeded; +1 s/.01 g/1")
    return ledger


def run(out,packed=False):
    opts = read(out/"recipe.json")
    assert sha(out/"input.3mf")==opts["project"] and opts["preflight"]["ok"]
    src = original(out)
    path = out/"Boeing747.gcode.3mf" if packed else out/"sliced.3mf"
    cost = read(out/"cost.json")
    assert sha(out/"sliced.3mf")==cost["archive"]
    text,names = data(path,12 if packed else 1)
    assert cli.header(text)["sha256"]==cost["sha256"]
    expect = {"slow_down_layer_time":",".join([str(opts["seconds"])]*4),"wipe_tower_y":"196",
              "wipe_tower_x":"200.5","print_sequence":"by layer","retraction_length":"0.8",
              "z_hop":"0.4","exclude_object":"1","flush_into_support":str(opts["flush"]),
              "flush_into_infill":"0","flush_into_objects":"0","fan_max_speed":"100,100,100,100",
              "fan_min_speed":"100,100,100,100"}
    for key,value in expect.items():
        assert f"\n; {key} = {value}\n" in text,(key,value)
    raw,trips,blocks = parse(text,names)
    assert set(raw)==set(NAMES)|{TOWER}
    results = dict(archive=sha(path),stream=cost["sha256"],recipe=opts)
    boxes = {k:bbox(a) for k,a in raw.items()}
    space = check_space(boxes,opts,"")
    if not space["ok"]:
        # The two Y separations for which a shift is authorized.
        fixes = {}
        for w,d in (("Wing_L",-1),("Wing_R",1)):
            gap = min(sh.box(*boxes[w]).distance(sh.box(*boxes[t])) for t in ("Tail_L","Tail_R"))
            if gap<10:
                fixes[w] = d*(12-gap)
        space["corrections"] = fixes
    results.update(space=space,travel=str_gate(trips,boxes),labels=labels(text,names,raw,blocks,path,12 if packed else 1),
                   colour=colour(text,raw[TOWER]),totals=cost_gate(cost))
    pg = {k:shifted(raw[k],opts["dy"][k]) for k in NAMES}
    ref = reference(src)
    purge = sum(int(np.sum((a[:,T]!=2)&np.isin(a[:,R],[1,2]))) for a in pg.values())
    results.update(support_purge=purge,identity=id_gate(pg,ref),speed=spd_gate(pg,ref),
                   brim=brim_gate(pg,ref),failed=FAILED,lines=LINES)
    write(out/("packed-gates.json" if packed else "gates.json"),results)
    print("All 12",results["totals"]["all_plates"])
    if FAILED:
        raise SystemExit("Failed: "+", ".join(FAILED))


if __name__=="__main__":
    run(Path(sys.argv[1]).resolve(),"--packed" in sys.argv)
