"""L8: run with the audit's review/ and evidence/ alongside build/.

Use A1's line reader, labels, extrusion width and whole-bead definition.
All cache and replay writes are in OUT. Never substitute settings for
deposited brim contact, never count interior groove walls as outer brim.
"""
from pathlib import Path
import hashlib
import json
import shutil
import sys
from xml.etree import ElementTree as ET
import zipfile

import numpy as np
import shapely as sh
from c35pack import BASE, FROZEN, read, sha, cli
from c36slice import LIMITS, PT_RELEASE
from c36tail import gate, STATUS, SHELL, STL, read_mesh, AFT


def audit(out):
    global FROZEN
    review = out.parents[1]/"review"
    sys.path.insert(0,str(review))
    import measure as a
    import exact
    a.REPO = BASE.parent
    FROZEN = a.ROOT/"kit/Boeing747.gcode.3mf"
    cache = out/"a1"
    cache.mkdir(exist_ok=True)
    a.HERE = exact.HERE = cache
    assert sha(FROZEN)==read(BASE/"data/c35-manifest.json")["pack_sha256"]
    return a,exact


def controls(out):
    a,exact = audit(out)
    refs = read(out/"c35/data/pack_manifest.json")["plates"]
    vals = {}
    for plate,res in (("P1",.08), ("P2",.075), ("P5",.07), ("C34",.06)):
        src = out.parents[1]/"review"/f"{plate}-{res:.3f}.json"
        shutil.copyfile(src,a.HERE/src.name)
        _,info,_ = a.load(plate)
        if plate=="C34":
            assert info["sha"].startswith("530928e7")
        else:
            assert info["sha"]==refs[str(a.PLATES.index(plate)+1)]["sha256"]
        if plate=="P2":
            # Regenerate the flat-tail A45 and pitch on the original
            # stream, not from the historical audit's numerical verdict.
            a.run(plate,res,summary=False,refine=True)
        scan = read(a.HERE/src.name)
        exact.check(plate,res)
        rec = read(a.HERE/f"{plate}-exact.json")
        def value(tag,name):
            return rec[tag][name]["longest_run"]["whole_bead_air"]
        if plate=="C34":
            vals["wing"] = [value("Fore","C34 "+s+" inner") for s in "LR"]
        elif plate=="P1":
            vals["keel"] = value("Fore","Belly fine")
        elif plate=="P2":
            vals["flat"] = [scan["Aft"]["regions"][s+" tailplane"]["apron_air"] for s in "LR"]
            vals["aft"] = [value("Aft",n) for n in ("Aft belly","Tailcone belly")]
            vals["pitch"] = scan["Aft"]["regions"]["Tailcone belly"]["interface_pitch"][2]
        else:
            name, = [n for n,d in rec["Nose"].items() if d.get("longest_run")
                      and d["longest_run"]["z"]==.36 and d["longest_run"]["axis_air_direct"]>2.]
            vals["nose"] = value("Nose",name)
    assert np.allclose(vals["aft"], [34.50,22.82], atol=.006)
    assert abs(vals["keel"]-102.64)<.006 and abs(vals["pitch"]-.868)<.002
    assert min(vals["wing"])>70 and vals["nose"]==0.
    gate("G3 A1", vals["nose"]<=5., [t<=5. for t in vals["wing"]+vals["aft"]]+
         [vals["keel"]<=1.,vals["pitch"]<=.42],
         f"nose {vals['nose']:.3f}; C34 {np.round(vals['wing'],3)}, C35 aft {np.round(vals['aft'],3)}, "
         f"pitch {vals['pitch']:.4f}, keel {vals['keel']:.4f}")
    with zipfile.ZipFile(FROZEN) as z:
        for k,r in refs.items():
            if r["name"] in ("P2","PB-C35"):
                continue
            b = z.read(f"Metadata/plate_{k}.gcode")
            def valid(data):
                return hashlib.sha256(data).hexdigest()==r["sha256"]
            gate("G7 "+r["name"],valid(b),[valid(b[:-1]+bytes([b[-1]^1]))],
                 f"{r['sha256']}; mutated last byte")
            if r["name"]=="P1":
                cost_gate("P1",a.A.ledger(b.decode()))
    import trimesh
    def inventory(parts):
        # Preserve directed faces, independent of component ordering and
        # vertex numbering. Cyclically rotate each face to its least vertex.
        def canon(t):
            a,b,c = map(tuple,t)
            return min((a,b,c),(b,c,a),(c,a,b))
        return sorted(canon(t) for p in parts for t in p.triangles)
    before = trimesh.load(out/"c35/stl"/SHELL).split(only_watertight=False)
    after = read_mesh(out/"stl"/SHELL).split(only_watertight=False)
    orig = inventory([before[i] for i in (1,2,4)])
    fixed = [p for p in after if p.bounds[0,0]<370.]
    assert len(fixed)==3 and len(after)==5
    gate("G7 retained Alloy", inventory(fixed)==orig,[inventory(fixed[1:])==orig],
         f"3 uncut components, {len(orig)} identical triangles; one omitted")
    (out/"controls.json").write_text(json.dumps(dict(values=vals, lines=STATUS),indent=1))


def load(a,w):
    job = w/"sliced.3mf"
    cost = read(w/"cost.json")
    assert sha(job)==cost["archive"]
    with zipfile.ZipFile(job) as z:
        b = z.read("Metadata/plate_1.gcode")
        assert hashlib.md5(b).hexdigest()==z.read("Metadata/plate_1.gcode.md5").decode().strip().lower()
        assert hashlib.sha256(b).hexdigest()==cost["sha256"]
        objs = ET.fromstring(z.read("Metadata/slice_info.config")).findall("plate/object")
        ids = {ob.get("name"):int(ob.get("identify_id")) for ob in objs}
    text = b.decode()
    roads,names,_,err = a.A.parse(text)
    assert all(float(n.rsplit(":",1)[1])==0. for n in err)
    model,support = a.A.masks(roads,names)
    return roads,np.array(names)[roads["role"]],ids,model,support,a.A.ledger(text)


def cost_gate(name,ledger):
    caps = LIMITS[name]
    vals = (ledger["seconds"],ledger["grams"],ledger["seed"])
    def fits(v):
        return all(c is None or a<=c for a,c in zip(v,caps))
    bad = []
    for k,cap in enumerate(caps):
        if cap is not None:
            v = [0.,0.,0.]
            v[k] = cap+(.01 if k==1 else 1)
            bad.append(fits(v))
    gate("G6 "+name,fits(vals),bad,
         f"{cli.hms(vals[0])} / {vals[1]:.2f} g / {vals[2]} seeded; limits {caps}, +1s/.01g/1")


def ledger(out):
    """Pre-pack sum. A passing sum does NOT release failing plates."""
    from c36slice import X,old,CFG
    audit(out)
    rows = {}
    with zipfile.ZipFile(FROZEN) as z:
        for k,d in read(out/"c35/data/pack_manifest.json")["plates"].items():
            name = d["name"]
            if name in ("P2","PB-C35"):
                continue
            raw = z.read(f"Metadata/plate_{k}.gcode")
            assert hashlib.sha256(raw).hexdigest()==d["sha256"]
            rows[name] = d
    body_stop = any(" FAIL " in s for s in read(out/"P2/primary/gates.json")["lines"])
    rejected = []
    omitted = {}
    for name in (("P2","PT") if body_stop else ("P2","PT","PB-C36","PC-T")):
        w = out/name/"primary"
        if name in ("PB-C36","PC-T") and (w.parent/"corrected").is_dir():
            w = w.parent/"corrected"
        row = read(w/"cost.json")
        gates = read(w/"gates.json")
        src = w/"sliced.3mf"
        assert sha(src)==row["archive"] and gates["stream"]==row["sha256"]
        assert (row["seconds"],row["grams"],row["changes"],row["seeded"])==tuple(
            gates["ledger"][k] for k in ("seconds","grams","transitions","seed"))
        if name=="PC-T" and w.name=="corrected":
            # L8b: this known, measured rejection is the only permitted
            # omission. Never turn a failed stream into a passing proof.
            grid = gates["grid"]
            def mismatch(actual,expected):
                return (len(actual)==101 and len(expected)==100 and
                        sorted(set(actual)&set(expected))==[.20,.50,1.22]
                        and 23.06 in expected and 23.06 not in actual)
            failed = [s.split(" FAIL ")[0] for s in gates["lines"] if " FAIL " in s]
            assert failed==["GATE G3 PC-T grid","GATE G3 PC-T S2 grid"]
            assert gate("G3 L8b omission",mismatch(grid["actual"],grid["expected"]),
                        [mismatch(grid["expected"],grid["expected"]),
                         mismatch(grid["actual"][:-1],grid["expected"])],
                        "exclude PC-T: 3/100, missing Z23.06; exact parent, missing level")
            omitted[name] = dict(cost=row,gates=gates,inspection="P2")
            continue
        if not gates["lines"] or not all(" PASS / NEGATIVE CONTROL OK:" in s for s in gates["lines"]):
            rejected.append(name)
        rows[name] = row
        if name!="P2":
            continue
        # In Studio the four coloured components are grouped by AMS
        # extruder, NOT by the sequential numbering in the STL names.
        slots,_ = X.kit_slots(out,AFT)
        rot,off = old.frame(AFT)
        obj, = X.plate_objects(src,1)
        err = {}
        with zipfile.ZipFile(src) as z:
            cfg = ET.fromstring(z.read(CFG)).find(f"object[@id='{obj['oid']}']")
            for c in obj["comps"]:
                if c["subtype"]!="normal_part" or c["part"].startswith("C36_"):
                    continue
                tag = cfg.find(f"part[@id='{c['cid']}']")
                n = int(X.meta(tag,"extruder"))
                assert n not in err
                v,f = X.read_part(z,c["path"],c["cid"])
                bed = X.to_bed(v,c["T"],obj["T"],obj["org"])
                def mismatch(k):
                    ve,fe = slots[k]
                    if not np.array_equal(fe,f) or len(ve)!=len(v):
                        return np.inf
                    return np.linalg.norm(ve@rot.T+off-bed,axis=1).max()
                err[n] = mismatch(n)
                if n==3:
                    wrong = mismatch(4)
        gate("G7 P2 sliced colours",set(err)==set(slots) and max(err.values())<.0001,
             [wrong<.0001],f"faces exact, max vertex error {max(err.values()):.8f}, "
             f"Alloy {len(slots[3][1])} facets; swapped with slot 4")
    kit = ("P1","P2","PT","PW-R","PW-L","PE","P4","P5")
    def total(plates):
        d = {k:round(sum(rows[p][k] for p in plates),2)
             for k in ("seconds","grams","changes","seeded")}
        return dict(d,hms=cli.hms(d["seconds"]))
    totals = total(kit)
    cost_gate("kit",dict(totals,seed=totals["seeded"]))
    if rejected:
        assert not (out/"Boeing747.gcode.3mf").exists()
        if body_stop:
            assert not any((out/k).exists() for k in ("PB-C36","PC-T"))
        result = dict(plates=rows,kit=totals,lines=STATUS,selection="STOP — not packed",rejected=rejected)
        dest = "stopped-ledger.json" if body_stop else "coupon-stop-ledger.json"
        (out/dest).write_text(json.dumps(result,indent=1))
        raise SystemExit(f"STOP {rejected}, kit sum only {totals}")
    result = dict(plates=rows,kit=totals,all_plates=total(rows),lines=STATUS,omitted=omitted)
    print("Pre-pack",totals,result["all_plates"])
    (out/"ledger.json").write_text(json.dumps(result,indent=1))


def margin(base,p):
    return base.boundary.distance(p)*(1. if base.covers(p) else -1.)


def j1(out,w):
    """Repeat the full C35 inventory on frozen fore and the new P2."""
    audit(out)
    import c35paths as c
    import proof_gates as Q
    def installed(r,name=None):
        return c.model(r,name)&(r["ztop"]>.74001)
    def datum(r):
        zmin = r["ztop"][installed(r)].min()
        height = np.median(r["h"][installed(r)&(r["ztop"]==zmin)])
        assert np.isclose(zmin-height,.74)
        return float(zmin-height)
    Q.zshift, Q.model_mask, Q.KEY_INV = datum,installed,(6,68)
    p1,p2 = FROZEN,out/"P2/primary/sliced.3mf"
    a,b = c.P.load(p1,1),c.P.load(p2,1)
    f,t = c.upright(a),c.upright(b,AFT)
    k = Q.key_measure(a,c.FORE,None,f,None)
    k.update(Q.key_measure(b,None,AFT,None,t))
    v = Q.clearance_verdict(k,lo=.10)
    def tops(r):
        return np.round(np.unique(r["ztop"][installed(r)]),5)
    def original(n):
        q = out/"a1"
        data = dict(np.load(q/f"P{n}-roads.npz"))
        names = read(q/f"P{n}-stream.json")["roles"]
        return np.unique(data["run_z"][~np.isin(np.array(names)[data["role"]],c.P.SKIP_TEST)])
    old1,old2 = original(1),original(2)
    new1,new2 = tops(a),tops(b)
    early = np.round(np.r_[.74+.1*np.arange(1,91),9.74+.18*np.arange(1,7),
                           old2[old2>10.82001]],5)
    fine = np.round(np.r_[.74+.10*np.arange(1,347),35.34+.1925*np.arange(1,17),
                          old2[old2>38.42001]],5)
    def same(u,r):
        return len(u)==len(r) and np.max(abs(u-r))<1.e-5
    gate("G4 grids",same(old1,new1) and same(old2,new2),
         [same(old2,fine),same(old2,early),same(old1,new1[1:])],
         f"C35 P1 {len(new1)}, P2 {len(new2)}; "
         f"whole-belly {len(fine)}, run2 {len(early)}, missing P1 course")
    ref = read(out.parents[1]/"evidence/build/run4/seam-gates.json")["key"]
    def passed(inv,male,receiver):
        return (inv["ok"] and inv["n"]==inv["n_exp"]==816 and inv["courses"]==68
                and inv["min"]>=.10 and inv["max"]<=.15
                and same(np.asarray(male),np.asarray(ref["male_courses"]))
                and same(np.asarray(receiver),np.asarray(ref["rec_courses"])))
    def shifted(z):
        h = np.diff(np.r_[.74,z])
        return np.round(z-h*.5-.74-t[2],4)
    fc = shifted(fine)
    fc = fc[(fc>=min(k["rec_courses"]))&(fc<=max(k["rec_courses"]))]
    missing = dict(k,rec={p:val for p,val in k["rec"].items()
                          if not (p[0]==8. and abs(p[1]-Q.G.KEY_Z)<.22)})
    miss = Q.clearance_verdict(missing,lo=.10)
    rec = k["rec_courses"]
    male = k["male_courses"]
    # C35 run 2 is a recorded rejected result, not a fresh slice.
    # Replay the recorded minimum in isolation as well as the stale count.
    old = read(out.parents[1]/"evidence/build/run4/seam-gates.json")
    assert any("67 courses, 804 sides min 0.0606" in s for s in old["lines"])
    gate("G4 J1",passed(v,male,rec),
         [passed(v,male,fc),passed(miss,male,rec),passed(v,male[1:],rec),
          passed(dict(v,min=.0606),male,rec),passed(dict(v,n=804,courses=67),male,rec)],
         f"{Q.clearance_msg(v)}; whole .10 receiver {len(fc)} vs {len(rec)}; "
         f"filled receiver gaps {miss['rec_gaps']}; deleted male course; C35 .0606, stale 804/67")
    y = np.round(b["ztop"],5)-datum(b)-t[2]
    mask = ((np.minimum(b["x0"],b["x1"])<Q.G.X_CUT+19.6)
            &(np.maximum(b["x0"],b["x1"])>=Q.G.X_CUT)
            &(np.minimum(abs(b["y0"]),abs(b["y1"]))<7.1)
            &(y>Q.G.KEY_Z-Q.G.KEY_H/2.)&(y<Q.G.KEY_Z+Q.G.KEY_H/2.))
    sup = c.P.feat_mask(b,c.P.SUPPORT_FEATS)
    def uncovered(s):
        return not np.any(mask&s)
    gate("G4 receiver",uncovered(sup),[uncovered(sup|mask)],
         f"{np.sum(mask&sup)} support roads inside J1; filled ROI")
    def supported(bins,hw,overlap):
        return (bins==[1]*10 or (bins==[1]*9+[0] and hw>=.40)) and hw<=.55 and overlap==0
    gate("G4 fore support",supported(k["support_bins"],k["support_contact_hw"],k["support_overlap_male"])
         and k["support_maxgap"]<=1.5 and k["support_above_bottom"]==k["support_butt_area"]==0,
         [supported([0]*10,0.,0.),supported([1]*10,.60,0.)],Q.sup_msg(k)+"; none, .60 wide")
    return dict(inventory=v,receiver=rec,male=male,grid=new2.tolist(),
                fore="C35" if p1==FROZEN else "C36")


def pt(out,w):
    assert w.name=="primary"
    pin = read(w/"cost.json")["sha256"]
    fallback = read(w.parent/"fallback"/"cost.json")["sha256"]
    gate("L7b PT release",pin==PT_RELEASE,[fallback==PT_RELEASE],
         f"{pin}; rejected 12 mm {fallback[:8]}")
    a,exact = audit(out)
    old = read(out/"controls.json")["values"]
    r,role,ids,model,support,ledger = load(a,w)
    z = np.round(r["run_z"],5)
    rad = r["width"]/2
    v = np.stack([np.c_[r["x"+s],r["y"+s]] for s in "01"],axis=1)
    brim = role=="Brim"
    assert not np.any(brim & (z!=.20))
    assert set(r["tool"][model|brim])=={2}
    assert set(np.unique(r["obj"][model]))==set(ids.values())
    assert np.allclose(np.diff(np.unique(z[model])),.16)
    def cap(i):
        return exact.disks(v[i],rad[i])
    def cg(i):
        return sh.Point(np.average(v[i].mean(axis=1),weights=r["e"][i],axis=0))
    ans = {}
    layout = read(w/"recipe.json")["layout"]
    right, left = layout["R"]["bounds"][2], layout["L"]["bounds"][0]
    assert right < left
    divider = (right+left)/2.
    for h in "RL":
        m = model & (r["obj"]==ids["Tail_"+h])
        j = brim & ((v[:,0,0]<divider)==(h=="R"))
        assert j.any() and all(((v[j,:,0]<divider)==(h=="R")).ravel())
        base = cap(m & (z==.2))
        ring = cap(j)
        outer = max(sh.get_parts(base),key=lambda p:p.area).exterior
        # Intersection length on the true swept perimeter. Close no
        # gaps; overlaps count, tangencies of isolated points do not.
        def contact(poly):
            return outer.intersection(poly).length/outer.length
        ratio = contact(ring)
        loose = ring.difference(base.buffer(.222,quad_segs=32))
        neg = contact(loose)
        assert neg==0 and not loose.is_empty
        fused = base.union(ring).convex_hull
        bare = margin(base.convex_hull,cg(m))
        total = margin(fused,cg(m|j))
        part = margin(fused,cg(m))
        gate("G5 "+h+" adhesion",ratio>=.90,[neg>=.90],
             f"{100*ratio:.4f}% of {outer.length:.4f} mm touching; .222 gap {100*neg:.1f}%")
        gate("G5 "+h+" stance",min(total,part)>=2.,[bare>=2.],
             f"deposited incl/excl brim mass {total:+.5f}/{part:+.5f}, bare {bare:+.5f} mm")
        # A1 visible role union minus previous model expanded by .45;
        # the bed backs course one. Root groove and elevator included.
        last = None
        air = {}
        for top,ii in a.groups(z,np.flatnonzero(m)).items():
            if last is not None:
                shell = cap(ii[np.isin(role[ii],a.VIS)])
                area = shell.difference(last.buffer(.45,quad_segs=24)).area
                if area>1.e-10:
                    air[top] = area
            last = cap(ii)
        a45 = sum(air.values())
        flat = old["flat"]["LR".index(h)]
        def backed(area,s):
            return area<=.75 and not s.any()
        fault = support.copy()
        fault[np.flatnonzero(m)[0]] = True
        gate("G3 PT "+h,backed(a45,support),[backed(flat,support),backed(0.,fault)],
             f"A45 {a45:.6f} mm², support {support.sum()}; C35 flat {flat:.3f}, injected support")
        ans[h] = dict(bare=bare,total=total,part=part,contact=ratio,base_area=base.area,
                      brim_area=ring.area,model_cg=list(cg(m).coords[0]),a45=a45,air=air)
    cost_gate("PT",ledger)
    return dict(results=ans,ledger=ledger)


if __name__=="__main__":
    out = Path(sys.argv[1]).resolve()
    name = sys.argv[2]
    if name=="controls":
        controls(out)
    elif name=="ledger":
        ledger(out)
        sys.exit(int(any(" FAIL " in s for s in STATUS)))
    else:
        w = out/name/(sys.argv[3] if len(sys.argv)>3 else "primary")
        if name=="j1":
            w = out/sys.argv[3]/(sys.argv[4] if len(sys.argv)>4 else "primary")
            result = j1(out,w)
            result["lines"] = STATUS
            (w/"seam.json").write_text(json.dumps(result,indent=1,default=lambda q:q.tolist()))
            sys.exit(int(any(" FAIL " in s for s in STATUS)))
        if name=="PT":
            result = pt(out,w)
        else:
            from c36backing import screen
            result = screen(out,w,audit(out),load,gate)
            cost_gate(name,result["ledger"])
        result.update(lines=STATUS,stream=read(w/"cost.json")["sha256"])
        (w/"gates.json").write_text(json.dumps(result,indent=1,default=lambda q:q.tolist()))
        if any(" FAIL " in s for s in STATUS):
            raise SystemExit(f"{name} failed")
